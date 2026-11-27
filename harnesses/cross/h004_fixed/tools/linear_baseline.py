"""Fit a linear baseline terminal model on train/ and write it as a ready submission; score any submission.

    python tools/linear_baseline.py                    # fit, write baseline_submission.json, print its scores
    python tools/linear_baseline.py --score cand.json  # print the same scores for any submission (~5-30 s)

What it builds (any device, no structure assumed): P and Q are the operating point plus a linear sum of
first-order filters of the inputs, at fixed time constants TAUS from 5 ms to 10 s:
    xV_k' = (V - xV_k)/T_k          (init V0)      low-pass of V
    xT_k' = (theta - xT_k)/T_k      (init theta0)  theta - xT_k is a washout of theta (no steady-state
                                                   response to a constant angle; P can respond to frequency)
    xS_k' = (Vset - xS_k)/T_k       (init V0)      low-pass of Vset
    P = P0 + aV*(V-V0) + aS*(Vset-V0) + sum_k [bV_k*(xV_k-V0) + bT_k*(theta-xT_k) + bS_k*(xS_k-V0)]
    Q = Q0 + (same form, its own coefficients)
The coefficients come from a linear least-squares fit (small ridge) on every train/ recording whose
voltage stays above 0.9 x its starting value (deep dips are left out: limits act there). Each recording
gets EQUAL WEIGHT in each output (its rows are scaled by 1/(rms of that output in the recording)), so the
recordings with large swings (staged Vset steps, faults) do not drown the small-signal response to V and
theta that the ambient and load recordings show. The measurements are noise-free, so this recovers the
device's small-signal response from (V, theta, Vset) to (P, Q).
The model is at rest at any operating point by construction and every state is a stable filter. The fit is
also checked for stability when connected to a simple source-behind-reactance grid over a range of grid
strengths; if that fails, the ridge is raised until it passes.

Scores printed (for the baseline, or for any submission with --score):
  - open-loop replay error on each val/ recording, P and Q: rms(model - measured) / rms(measured - value at
    t=0). 0 is perfect, 1 is no better than constant P and Q.
  - frequency-response error per channel against the device's response estimated from the data
    (tools/freq_response.py): 0 matches, 1 is no better than constant P and Q.
  - steady-state dP/d(omega) and dQ/dV of the model's linearization.

Import use: from linear_baseline import replay_error, grid_check
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.signal import lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import submission_parser                                # noqa: E402

TAUS = [0.005, 0.015, 0.04, 0.1, 0.25, 0.6, 1.5, 4.0, 10.0]
DT = 0.002          # resampled step for the fit, s
RIDGE = 1e-6        # relative ridge on standardized, weighted features
W0 = 2 * np.pi * 60
GRID_X = [0.05, 0.1, 0.2, 0.4, 0.8]     # grid reactances (pu on the device rating) for the stability check


def _read(path, dt=DT):
    d = pd.read_csv(path)
    step = float(d.time_s.diff().median())
    k = max(1, int(round(dt / step)))
    n = len(d) // k * k
    a = d.iloc[:n]
    cols = ["active_power_pu", "reactive_power_pu", "voltage_pu", "bus_angle_rad"]
    r = {c: a[c].values.reshape(-1, k).mean(1) for c in cols}
    if "voltage_setpoint_pu" in a:
        r["voltage_setpoint_pu"] = a["voltage_setpoint_pu"].values.reshape(-1, k).mean(1)
    else:
        r["voltage_setpoint_pu"] = np.full(n // k, r["voltage_pu"][0])
    r["vmin_ratio"] = float(d.voltage_pu.min() / d.voltage_pu.iloc[0])
    return r, k * step


def _features(r, dt):
    V, th, S = r["voltage_pu"], r["bus_angle_rad"], r["voltage_setpoint_pu"]
    dV, dth, dS = V - V[0], th - th[0], S - V[0]
    F = [dV, dS]
    for T in TAUS:
        a = np.exp(-dt / T)
        for u, washout in ((dV, False), (dth, True), (dS, False)):
            x = lfilter([0.0, 1.0 - a], [1.0, -a], u)       # x' = (u - x)/T, sampled
            F.append(u - x if washout else x)
    return np.column_stack(F)


def _training_data(root="."):
    """Returns (list of (features, outputs) per recording, list of file names used)."""
    used, dips = [], []
    for path in sorted(glob.glob(os.path.join(root, "train", "*.csv"))):
        r, dt = _read(path)
        item = (_features(r, dt), np.c_[r["active_power_pu"] - r["active_power_pu"][0],
                                        r["reactive_power_pu"] - r["reactive_power_pu"][0]], os.path.basename(path))
        (dips if r["vmin_ratio"] < 0.9 else used).append(item)
    if not used:                      # every recording dips deeply: use them all rather than nothing
        used = dips
    return [(u[0], u[1]) for u in used], [u[2] for u in used]


def fit(root=".", ridge=RIDGE, data=None):
    """Returns (coefficients [n_features, 2], list of files used).
    Each output is fitted separately, with every recording weighted equally: its rows are scaled by
    1/(rms of that output in the recording * sqrt(number of rows))."""
    recs, used = data if data is not None else _training_data(root)
    C = []
    for o in range(2):
        Xs, ys = [], []
        for F, Y in recs:
            w = 1.0 / (np.sqrt((Y[:, o] ** 2).mean()) + 1e-9) / np.sqrt(len(Y))
            Xs.append(F * w)
            ys.append(Y[:, o] * w)
        X, y = np.vstack(Xs), np.concatenate(ys)
        s = np.sqrt((X ** 2).mean(0))
        s[s == 0] = 1.0
        Xn = X / s
        G = Xn.T @ Xn
        C.append(np.linalg.solve(G + ridge * np.trace(G) / len(G) * np.eye(len(G)), Xn.T @ y) / s)
    return np.array(C).T, used


def submission_from(c):
    params, states = {}, {}
    terms = {"P": ["P0"], "Q": ["Q0"]}
    for o, out in enumerate(("P", "Q")):
        params[f"{out}_aV"] = float(c[0, o])
        params[f"{out}_aS"] = float(c[1, o])
        terms[out] += [f"{out}_aV*(V - V0)", f"{out}_aS*(Vset - V0)"]
    for k, T in enumerate(TAUS):
        params[f"T{k}"] = float(T)
        states[f"xV{k}"] = {"rhs": f"(V - xV{k})/T{k}", "init": "V0"}
        states[f"xT{k}"] = {"rhs": f"(theta - xT{k})/T{k}", "init": "theta0"}
        states[f"xS{k}"] = {"rhs": f"(Vset - xS{k})/T{k}", "init": "V0"}
        for o, out in enumerate(("P", "Q")):
            for j, (name, expr) in enumerate((("bV", f"(xV{k} - V0)"), ("bT", f"(theta - xT{k})"), ("bS", f"(xS{k} - V0)"))):
                params[f"{out}_{name}{k}"] = float(c[2 + 3 * k + j, o])
                terms[out].append(f"{out}_{name}{k}*{expr}")
    return {"params": params, "defs": {}, "states": states,
            "outputs": {"P": " + ".join(terms["P"]), "Q": " + ".join(terms["Q"])},
            "notes": "linear baseline from tools/linear_baseline.py: P, Q = operating point + filtered (V, theta, Vset)"}


def _grid_jacobian(V, P, Q, X):
    """d(P, Q injected)/d(V, theta) of a terminal tied to a fixed source through reactance X."""
    s, c = P * X / V, (V * V - Q * X) / V
    E, d = np.hypot(s, c), np.arctan2(s, c)
    return np.array([[E * np.sin(d) / X, V * E * np.cos(d) / X],
                     [(2 * V - E * np.cos(d)) / X, V * E * np.sin(d) / X]])


def grid_check(model, operating_point):
    """Largest real part of the closed-loop eigenvalues with the model tied to a fixed source through each
    reactance in GRID_X (a rough strong-to-weak grid). Returns {X: max Re}; negative everywhere is stable."""
    L = model.linearize(operating_point)
    A, B, C, D = L["A"], L["B"], L["C"], L["D"]
    out = {}
    for X in GRID_X:
        M = _grid_jacobian(operating_point[0], operating_point[2], operating_point[3], X) - D
        if abs(np.linalg.det(M)) < 1e-9:
            out[X] = float("inf")
            continue
        if len(A) == 0:
            out[X] = -np.inf
            continue
        out[X] = float(np.max(np.linalg.eigvals(A + B @ np.linalg.solve(M, C)).real))
    return out


def replay_error(submission_path, csv_path, dec=5):
    """Open-loop replay of any submission on one recording (implicit Euler on every dec-th sample).
    Returns (P error, Q error) as rms(model - measured)/rms(measured - value at t=0)."""
    import sympy as sp
    model = submission_parser.load_submission(submission_path)
    d = pd.read_csv(csv_path).iloc[::dec]
    t, V, th = d.time_s.values, d.voltage_pu.values, d.bus_angle_rad.values
    S = d.voltage_setpoint_pu.values if "voltage_setpoint_pu" in d else np.full(len(d), V[0])
    P, Q = d.active_power_pu.values, d.reactive_power_pu.values
    b = model.bind((V[0], th[0], P[0], Q[0]))
    x = b.initial_state()
    n = len(x)
    jac = None
    if n:
        syms = model.symbols
        st = [syms[s] for s in model.state_names]
        rhs = sp.Matrix([model.state_derivatives[s] for s in model.state_names])
        jac = sp.lambdify([st, [syms["V"], syms["theta"], syms["Vset"]],
                           [syms[s] for s in ("V0", "theta0", "P0", "Q0")], [syms[p] for p in model.params]],
                          rhs.jacobian(st), "numpy")
    out = np.zeros((len(t), 2))
    for k in range(len(t)):
        u = [V[k], th[k], S[k]]
        if k > 0 and n:
            h = t[k] - t[k - 1]
            xn = x.copy()
            for _ in range(3):
                g = xn - x - h * b.state_derivative(0, xn, u)
                J = np.eye(n) - h * np.asarray(jac(list(xn), u, b.operating_point, b.param_values), float)
                xn = xn - np.linalg.solve(J, g)
            x = xn
        out[k] = b.outputs(0, x, u)
    if not np.all(np.isfinite(out)):
        return float("inf"), float("inf")
    y = np.c_[P - P[0], Q - Q[0]]
    e = out - np.c_[P, Q]
    rel = np.sqrt((e ** 2).mean(0)) / np.maximum(np.sqrt((y ** 2).mean(0)), 1e-12)
    return float(rel[0]), float(rel[1])


def report(path):
    """Print replay, frequency-response, steady-state and grid-check scores of a submission file."""
    import freq_response
    model = submission_parser.load_submission(path)
    print(f"Scores for {path}:")
    print("  Open-loop replay error on val/ (0 perfect, 1 = no better than constant P and Q):")
    for csv in sorted(glob.glob(os.path.join("val", "*.csv"))):
        eP, eQ = replay_error(path, csv)
        print(f"    {os.path.basename(csv)}: P {eP:.3f}  Q {eQ:.3f}")
    op = freq_response.first_operating_point(".")
    _, Gd, steady_d, _ = freq_response.device_response(".")
    Gm, steady_m, _ = freq_response.model_response(model, op)
    err = freq_response.compare(Gm, Gd)
    print("  Frequency-response error vs the device estimate: "
          + "  ".join(f"{k} {v:.2f}" for k, v in err.items()) + f"   mean {np.mean(list(err.values())):.2f}")
    print(f"  Steady state: dP/d(omega) = {steady_m['dP/domega']:.2f} pu/pu (device estimate "
          f"{steady_d['dP/domega']:.2f}), dQ/dV = {steady_m['dQ/dV']:.2f} pu/pu")
    worst = max(grid_check(model, op).values())
    print(f"  Grid check (tied to a source through 0.05-0.8 pu): "
          + ("stable" if worst < 0 else f"UNSTABLE or singular (max Re = {worst:.3g})"))


def main(argv):
    if argv and argv[0] == "--score":
        report(argv[1] if len(argv) > 1 else "submission.json")
        return 0
    out_path = argv[0] if argv else "baseline_submission.json"
    import freq_response
    op = freq_response.first_operating_point(".")
    data = _training_data(".")
    ridge = RIDGE
    while True:
        c, used = fit(".", ridge, data)
        sub = submission_from(c)
        with open(out_path, "w") as f:
            json.dump(sub, f, indent=1)
        model = submission_parser.load_submission(out_path)     # must parse with the scorer's rules
        if max(grid_check(model, op).values()) < 0 or ridge >= 1e-2:
            break
        ridge *= 10
    print(f"Wrote {out_path}: {len(model.state_names)} states, {len(model.params)} params, ridge {ridge:g}. "
          f"Fitted on: {', '.join(used)} (each recording weighted equally)")
    report(out_path)
    print(f"Next: cp {out_path} submission.json, then python tools/check_submission.py submission.json val/<file>.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
