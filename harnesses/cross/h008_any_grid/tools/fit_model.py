"""Fit the parameters of a candidate model written in submission format, fast, on all recordings at once.

    python tools/fit_model.py --template droop > cand.json      # print a starter template (WECC droop form)
    python tools/fit_model.py cand.json                          # fit all params, write cand_fit.json
    python tools/fit_model.py cand.json --fix w0,Emax --out fitted.json --maxfev 300
    python tools/fit_model.py cand.json --eval                   # no fitting: just score the file as it is
    python tools/fit_model.py cand.json --files train/A_vref_op1.csv,train/A_amb_op1.csv
    python tools/fit_model.py cand.json --all                    # also fit large-disturbance recordings

What it does
- Parses cand.json with the scorer's parser (tools/submission_parser.py), so the structure you fit is
  exactly the structure that gets scored. Every param in "params" is fitted unless listed in --fix
  (names starting with w0/W0 are fixed by default). Its values are the starting point.
- Replays the model's LINEARIZATION at each recording's own t = 0 operating point, driven by the measured
  V, theta and Vset at full 1 ms resolution (the same linearization the scorer's frequency-response and
  droop checks use). One replay of all recordings takes a fraction of a second, so the whole fit takes
  seconds to a minute.
- Recordings with a large disturbance (the terminal voltage moves more than 0.1 pu from its t = 0 value,
  e.g. a nearby fault) are LEFT OUT of the fit, because the linear replay cannot follow them and fitting them
  pulls every param away from what the small and medium events need. Their error is still printed, marked
  "(not fitted)". --all fits them too; --vmax 0.2 changes the threshold.
- Time constants (params whose names start with T or tau, positive) cannot go below the sample period
  (they are not identifiable there and make the model stiff): the fit keeps them at or above it.
- No other bounds: a param that starts positive stays positive (it is fitted in log space), one that starts
  negative stays negative, one that starts at 0 is fitted linearly. Do not restrict params to the
  "normal ranges" of the generic models; let the data decide, then judge whether the result is plausible.
- Each recording and channel (P, Q) is weighted by 1/(RMS of its deviation from t = 0), so the fit counts
  P and Q, small and large events alike, roughly the way the scorer does.

What it prints
- the fitted params;
- for every train/ and val/ recording: normalized error of P and Q = RMS(model - measured deviation) /
  RMS(measured deviation). 0 is perfect, 1 is no better than a constant output (the scorer's scale);
- stability: the slowest-decaying eigenvalue of the model on its own, and with the model tied to a
  voltage source behind 0.3 and 0.6 pu reactance. UNSTABLE there means the model will likely fail in a grid.
It writes the fitted model (same structure, new params) to --out (default <cand>_fit.json). Run
python tools/check_submission.py on it before submitting.
"""
import argparse
import glob
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import sympy as sp
from scipy.optimize import least_squares
from scipy.signal import lfilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import submission_parser  # noqa: E402

TEMPLATES = {
    # WECC generic droop model (system.md), Re + jXL coupling, VFlag = 1, limits left out,
    # plus a direct setpoint feed-forward gain kff (how Vset enters the control is not documented).
    "droop": {
        "params": {"XL": 0.3, "Re": 0.02, "mp": 0.03, "mq": 0.05, "kpv": 0.05, "kiv": 5.0, "kff": 0.0,
                   "TPf": 0.02, "TQf": 0.02, "TVf": 0.02, "w0": 376.99111843077515},
        "defs": {
            "Vcmd": "Vset + mq*(Q0 - Qm)",
            "Ei": "xv + kpv*(Vcmd - Vm) + kff*(Vset - V0)",
            "dl": "delta - theta",
            "Pe": "V*(Re*(Ei*cos(dl) - V) + XL*Ei*sin(dl))/(Re**2 + XL**2)",
            "Qe": "V*(XL*(Ei*cos(dl) - V) - Re*Ei*sin(dl))/(Re**2 + XL**2)"
        },
        "states": {
            "delta": {"rhs": "w0*mp*(P0 - Pm)",
                      "init": "theta0 + atan2((XL*P0 - Re*Q0)/V0, V0 + (Re*P0 + XL*Q0)/V0)"},
            "xv": {"rhs": "kiv*(Vcmd - Vm)",
                   "init": "sqrt((V0 + (Re*P0 + XL*Q0)/V0)**2 + ((XL*P0 - Re*Q0)/V0)**2)"},
            "Pm": {"rhs": "(Pe - Pm)/TPf", "init": "P0"},
            "Qm": {"rhs": "(Qe - Qm)/TQf", "init": "Q0"},
            "Vm": {"rhs": "(V - Vm)/TVf", "init": "V0"}
        },
        "outputs": {"P": "Pe", "Q": "Qe"}
    },
}

COLS = ["voltage_pu", "bus_angle_rad", "voltage_setpoint_pu", "active_power_pu", "reactive_power_pu"]


class Linearizer:
    """Numeric A, B, C, D (inputs V, theta, Vset) of a parsed model as functions of operating point and params."""

    def __init__(self, model):
        self.model = model
        self.pnames = list(model.params)
        st = [model.symbols[n] for n in model.state_names]
        inp = [model.symbols[n] for n in ("V", "theta", "Vset")]
        op = [model.symbols[n] for n in ("V0", "theta0", "P0", "Q0")]
        pr = [model.symbols[n] for n in self.pnames]
        f = sp.Matrix([model.state_derivatives[n] for n in model.state_names]) if st else sp.zeros(0, 1)
        g = sp.Matrix([model.outputs["P"], model.outputs["Q"]])
        args = [st, inp, op, pr]
        self.n = len(st)
        self.f_init = sp.lambdify([op, pr], [model.initial_values[n] for n in model.state_names] or [0], "numpy")
        self.f_rhs = sp.lambdify(args, list(f) or [0], "numpy")
        self.f_out = sp.lambdify(args, list(g), "numpy")
        if self.n:
            self.fA = sp.lambdify(args, f.jacobian(st), "numpy")
            self.fB = sp.lambdify(args, f.jacobian(inp), "numpy")
            self.fC = sp.lambdify(args, g.jacobian(st), "numpy")
        self.fD = sp.lambdify(args, g.jacobian(inp), "numpy")

    def at(self, opp, p):
        x0 = np.asarray(self.f_init(list(opp), list(p)), float).ravel()[: self.n]
        u0 = [opp[0], opp[1], opp[0]]
        a = [list(x0), u0, list(opp), list(p)]
        D = np.asarray(self.fD(*a), float).reshape(2, 3)
        if not self.n:
            return x0, np.zeros((0, 0)), np.zeros((0, 3)), np.zeros((2, 0)), D, 0.0
        A = np.asarray(self.fA(*a), float).reshape(self.n, self.n)
        B = np.asarray(self.fB(*a), float).reshape(self.n, 3)
        C = np.asarray(self.fC(*a), float).reshape(2, self.n)
        rest = float(np.max(np.abs(np.asarray(self.f_rhs(*a), float))))
        out = np.asarray(self.f_out(*a), float).ravel()
        rest = max(rest, float(np.max(np.abs(out - np.array(opp[2:4])))))
        return x0, A, B, C, D, rest


def load(path):
    d = pd.read_csv(path)
    X = d[COLS].to_numpy(float)
    t = d["time_s"].to_numpy(float)
    return {"name": os.path.basename(path)[:-4], "dt": float(np.median(np.diff(t))), "X": X,
            "op": [X[0, 0], X[0, 1], X[0, 3], X[0, 4]],
            "u": np.column_stack([X[:, 0] - X[0, 0], X[:, 1] - X[0, 1], X[:, 2] - X[0, 0]]),
            "y": X[:, 3:5] - X[0, 3:5]}


def replay(lin, rec, p):
    """Linear replay: output deviations (N x 2), or None if the model cannot be linearized/replayed."""
    try:
        x0, A, B, C, D, rest = lin.at(rec["op"], p)
    except Exception:
        return None, None
    if not (np.all(np.isfinite(A)) and np.all(np.isfinite(B)) and np.all(np.isfinite(C)) and np.all(np.isfinite(D))):
        return None, None
    u = rec["u"]
    y = u @ D.T
    if lin.n:
        try:
            lam, W = np.linalg.eig(A)
            if np.linalg.cond(W) > 1e10:
                A = A + np.diag(1e-7 * np.arange(1, lin.n + 1))
                lam, W = np.linalg.eig(A)
            Bm = np.linalg.solve(W, B.astype(complex))
        except Exception:
            return None, None
        Cm = C @ W
        dt = rec["dt"]
        if np.max(lam.real) * dt * len(u) > 50:            # grows by more than e^50 over the recording
            return None, lam
        um = u[:-1] @ Bm.T                                   # modal inputs, zero-order hold
        z = np.zeros((len(u), lin.n), complex)
        for k, l in enumerate(lam):
            ad = np.exp(l * dt)
            g = dt if abs(l * dt) < 1e-9 else (ad - 1.0) / l
            z[1:, k] = lfilter([g], [1.0, -ad], um[:, k])
        y = y + (z @ Cm.T).real
    return y, (np.linalg.eigvals(A) if lin.n else np.zeros(0))


def weights(rec):
    return 1.0 / np.maximum(np.sqrt(np.mean(rec["y"] ** 2, axis=0)), 1e-4)


def nerr(rec, y):
    if y is None or not np.all(np.isfinite(y)):
        return [np.inf, np.inf]
    e = np.sqrt(np.mean((y - rec["y"]) ** 2, axis=0))
    return list(e * weights(rec))


def closed_loop_eigs(lin, opp, p, X):
    """Model tied to a stiff voltage source behind reactance X (grid frequency fixed): eigenvalues."""
    x0, A, B, C, D, rest = lin.at(opp, p)
    V0 = opp[0]
    P0, Q0 = opp[2], opp[3]
    th0 = np.arctan2(P0 * X / V0, V0 ** 2 - Q0 * X)
    Eg = P0 * X / (V0 * np.sin(th0)) if abs(np.sin(th0)) > 1e-9 else V0 - Q0 * X / V0
    N = np.array([[Eg * np.sin(th0) / X, V0 * Eg * np.cos(th0) / X],
                  [(2 * V0 - Eg * np.cos(th0)) / X, V0 * Eg * np.sin(th0) / X]])
    M = N - D[:, :2]
    if abs(np.linalg.det(M)) < 1e-12:
        return np.array([np.inf])
    K = np.linalg.solve(M, C) if lin.n else np.zeros((2, 0))
    Acl = A + B[:, :2] @ K
    return np.linalg.eigvals(Acl) if lin.n else np.zeros(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cand", nargs="?")
    ap.add_argument("--template")
    ap.add_argument("--fix", default="")
    ap.add_argument("--out")
    ap.add_argument("--files", default="")
    ap.add_argument("--maxfev", type=int, default=200)
    ap.add_argument("--eval", action="store_true")
    ap.add_argument("--all", action="store_true", help="also fit recordings with large disturbances")
    ap.add_argument("--vmax", type=float, default=0.1, help="max |V - V0| (pu) of a recording used in the fit")
    a = ap.parse_args()
    if a.template:
        print(json.dumps(TEMPLATES[a.template], indent=1))
        return 0
    if not a.cand:
        ap.error("give a candidate json or --template droop")
    t_start = time.time()
    sub = json.load(open(a.cand))
    try:
        model = submission_parser.TerminalModel(sub)
    except submission_parser.SubmissionError as e:
        print("INVALID:", e)
        return 1
    lin = Linearizer(model)
    fix = {s.strip() for s in a.fix.split(",") if s.strip()}
    pn = lin.pnames
    free = [i for i, n in enumerate(pn) if n not in fix and not n.lower().startswith("w0")]
    p_start = np.array([model.params[n] for n in pn], float)
    sign = np.sign(p_start)
    all_trains = [load(f) for f in (a.files.split(",") if a.files else sorted(glob.glob("train/*.csv")))]
    vals = [load(f) for f in sorted(glob.glob("val/*.csv"))]
    big = {r["name"] for r in all_trains if np.max(np.abs(r["u"][:, 0])) > a.vmax}
    trains = all_trains if a.all else [r for r in all_trains if r["name"] not in big]
    if not trains:
        trains = all_trains
    fitted_names = {r["name"] for r in trains}
    left_out = [r["name"] for r in all_trains if r["name"] not in fitted_names]
    if left_out:
        print(f"left out of the fit (|V - V0| > {a.vmax} pu, linear replay not valid; --all includes them): "
              + ", ".join(left_out))
    if fix:
        print("held fixed:", ", ".join(sorted(fix)))
    tfloor = min(r["dt"] for r in all_trains)
    x0, A, B, C, D, rest = lin.at(all_trains[0]["op"], p_start)
    if rest > 1e-6:
        print(f"WARNING: model is not at rest at t = 0 of {all_trains[0]['name']} (max |rhs| or output mismatch {rest:.2e}). "
              "Fix the inits first.")

    floored = {i for i in free if (pn[i].startswith("T") or pn[i].lower().startswith("tau")) and sign[i] > 0}
    for i in floored:
        p_start[i] = max(p_start[i], 1.05 * tfloor)

    def to_p(z):
        p = p_start.copy()
        for j, i in enumerate(free):
            if i in floored:
                p[i] = tfloor + np.exp(z[j])
            else:
                p[i] = sign[i] * np.exp(z[j]) if sign[i] != 0 else z[j]
        return p

    z0 = np.array([np.log(p_start[i] - tfloor) if i in floored else
                   (np.log(abs(p_start[i])) if sign[i] != 0 else p_start[i]) for i in free])

    def resid(z):
        p = to_p(z)
        r = []
        for rec in trains:
            y, _ = replay(lin, rec, p)
            w = weights(rec) / np.sqrt(len(rec["y"]))
            if y is None or not np.all(np.isfinite(y)):
                r.append(np.full(2 * len(rec["y"][::10]), 10.0))
            else:
                r.append(((y - rec["y"]) * w)[::10].ravel() * np.sqrt(10))
        return np.concatenate(r)

    p = p_start
    if not a.eval and free:
        res = least_squares(resid, z0, method="trf", x_scale="jac", diff_step=1e-4, max_nfev=a.maxfev)
        p = to_p(res.x)
        print(f"fit: {res.nfev} evaluations, {time.time() - t_start:.1f} s, cost {res.cost:.4g} (start {0.5 * np.sum(resid(z0) ** 2):.4g})")
    print("params:", json.dumps({n: float(v) for n, v in zip(pn, p)}))
    print("normalized error (0 perfect, 1 = constant output); linear replay at full rate")
    tot, vals_e = [], []
    for tag, recs in (("train", all_trains), ("val", vals)):
        for rec in recs:
            y, lam = replay(lin, rec, p)
            e = nerr(rec, y)
            note = ""
            if tag == "val":
                vals_e.append(e)
            elif rec["name"] in fitted_names:
                tot.append(e)
            else:
                note = "   (not fitted: large disturbance)"
            print(f"  {tag:5s} {rec['name']:22s} P {e[0]:6.3f}  Q {e[1]:6.3f}{note}")
    if vals_e:
        print(f"  mean val error {np.mean(vals_e):.3f}   mean train error (fitted recordings) {np.mean(tot):.3f}")
    try:
        x0, A, B, C, D, rest = lin.at(all_trains[0]["op"], p)
        ev = np.linalg.eigvals(A) if lin.n else np.zeros(1)
        print(f"stability: model alone max Re(eig) = {np.max(ev.real):.3g} 1/s", end="")
        for X in (0.3, 0.6):
            cl = closed_loop_eigs(lin, all_trains[0]["op"], p, X)
            m = float(np.max(cl.real)) if len(cl) else -1.0
            print(f";  behind {X} pu: max Re(eig) = {m:.3g}{' UNSTABLE' if m > 1e-6 else ''}", end="")
        print()
    except Exception as e:  # noqa: BLE001
        print("stability check failed:", e)
    out = dict(sub)
    out["params"] = {n: float(v) for n, v in zip(pn, p)}
    path = a.out or (a.cand[:-5] if a.cand.endswith(".json") else a.cand) + "_fit.json"
    if not a.eval:
        json.dump(out, open(path, "w"), indent=1)
        print("wrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
