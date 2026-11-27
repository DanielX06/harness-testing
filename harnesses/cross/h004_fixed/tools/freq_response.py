"""Frequency response of the device, estimated from the recordings, and how far your model's is from it.

    python tools/freq_response.py                     # print the device's estimated response only
    python tools/freq_response.py submission.json     # also compare your model's linearization with it

The scorer checks the model's linearization from (V, theta) to (P, Q) between 0.1 and 10 Hz against the real
device's (task prompt). This tool estimates the real device's response from train/: the measurements are
noise-free, so a linear ARX fit of (P, Q) on past (P, Q) and current/past (V, theta rate, Vset) recovers it.
Recordings whose voltage dips below 0.9 x its starting value are left out: limits act there.

With a submission it linearizes the model at the first ambient recording's operating point (as the scorer
does: V, theta and Vset held) and prints, for each channel P/V, P/theta, Q/V, Q/theta:
    err = mean over 0.1-10 Hz of |G_model - G_device| / |G_device|, capped at 2
0 means the model matches the device; 1 is what a model whose P and Q never move gets; above 1 is worse
than that. It also prints the low-frequency (steady-state) gains dP/d(omega) and dQ/dV of both.

Import use: from freq_response import device_response, model_response, compare, first_operating_point
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import submission_parser                                # noqa: E402

DT = 0.005                       # resampled step for the ARX fit, s
NA, NB = 4, 4                    # ARX orders
FREQS = np.logspace(-1, 1, 25)   # Hz
W0 = 2 * np.pi * 60
CHANNELS = [("P/V", 0, 0), ("P/theta", 0, 1), ("Q/V", 1, 0), ("Q/theta", 1, 1)]


def _load(path, dt=DT):
    d = pd.read_csv(path)
    step = float(d.time_s.diff().median())
    k = max(1, int(round(dt / step)))
    n = len(d) // k * k
    a = d.iloc[:n]

    def block(c):
        return a[c].values.reshape(-1, k).mean(1)
    P, Q, V, th = (block(c) for c in ["active_power_pu", "reactive_power_pu", "voltage_pu", "bus_angle_rad"])
    Vs = block("voltage_setpoint_pu") if "voltage_setpoint_pu" in a else V * 0 + V[0]
    y = np.c_[P - P[0], Q - Q[0]]
    u = np.c_[V - V[0], np.r_[0.0, np.diff(th)], Vs - Vs[0]]
    vmin = float(d.voltage_pu.min() / d.voltage_pu.iloc[0])
    return y, u, vmin, (float(d.voltage_pu.iloc[0]), float(d.bus_angle_rad.iloc[0]),
                        float(d.active_power_pu.iloc[0]), float(d.reactive_power_pu.iloc[0])), k * step


def _regressors(y, u):
    n = len(y)
    k0 = max(NA, NB)
    cols = [y[k0 - i:n - i] for i in range(1, NA + 1)] + [u[k0 - i:n - i] for i in range(0, NB + 1)]
    return np.hstack(cols), y[k0:]


def device_response(root=".", freqs=FREQS):
    """(freqs, G[f, out, in], steady-state gains, files used); out = P, Q and in = V, theta."""
    loaded = [(path, _load(path)) for path in sorted(glob.glob(os.path.join(root, "train", "*.csv")))]
    keep = [(p, l) for p, l in loaded if l[2] >= 0.9] or loaded
    XX, YY, used = [], [], []
    dt = DT
    for path, (y, u, _, _, dt) in keep:
        X, Y = _regressors(y, u)
        XX.append(X)
        YY.append(Y)
        used.append(os.path.basename(path))
    theta = np.linalg.lstsq(np.vstack(XX), np.vstack(YY), rcond=None)[0]

    def at(z):
        A = np.eye(2, dtype=complex)
        B = np.zeros((2, 3), dtype=complex)
        for i in range(1, NA + 1):
            A -= theta[(i - 1) * 2:i * 2].T * z ** -i
        for i in range(0, NB + 1):
            B += theta[NA * 2 + i * 3:NA * 2 + (i + 1) * 3].T * z ** -i
        return np.linalg.solve(A, B)
    G = []
    for f in freqs:
        z = np.exp(1j * 2 * np.pi * f * dt)
        H = at(z)
        H[:, 1] *= (1 - 1 / z)          # theta-rate input -> theta input
        G.append(H[:, :2])
    H0 = at(1.0).real                   # steady state
    # theta step per sample = omega deviation (rad/s) * dt, so dP/d(omega in pu) = gain * W0 * dt
    steady = {"dP/domega": H0[0, 1] * W0 * dt, "dQ/dV": H0[1, 0], "dQ/dVset": H0[1, 2]}
    return freqs, np.array(G), steady, used


def first_operating_point(root="."):
    files = (sorted(glob.glob(os.path.join(root, "train", "*amb*.csv")))
             or sorted(glob.glob(os.path.join(root, "train", "*.csv"))))
    return _load(files[0])[3]


def model_response(model, operating_point, freqs=FREQS):
    """(G[f, out, in], steady-state gains, eigenvalues of A) of a parsed submission's linearization."""
    L = model.linearize(operating_point)
    A, B, C, D = L["A"], L["B"], L["C"], L["D"]
    n = len(A)
    G = np.array([D + (C @ np.linalg.solve(2j * np.pi * f * np.eye(n) - A, B) if n else 0) for f in freqs])
    s = 2j * np.pi * 1e-4
    H = D + (C @ np.linalg.solve(s * np.eye(n) - A, B) if n else 0)
    steady = {"dP/domega": float((H[0, 1] / s * W0).real), "dQ/dV": float(H[1, 0].real)}
    eig = np.linalg.eigvals(A) if n else np.zeros(0)
    return G, steady, eig


def compare(Gm, Gd):
    return {name: float(min(2.0, np.mean(np.abs(Gm[:, i, j] - Gd[:, i, j]) / np.abs(Gd[:, i, j]))))
            for name, i, j in CHANNELS}


def _fmt(g):
    return f"{abs(g):8.3f} {np.degrees(np.angle(g)):6.0f}deg"


def main(argv):
    freqs, Gd, steady_d, used = device_response(".")
    show = [0, 4, 8, 12, 16, 20, 24]
    print("Device response estimated from:", ", ".join(used))
    print("Gain and phase per channel (P, Q in pu on rating; V in pu; theta in rad):")
    print("   f(Hz) " + "".join(f"{name:>22s}" for name, _, _ in CHANNELS))
    for k in show:
        print(f"{freqs[k]:8.2f} " + "".join(f"{_fmt(Gd[k, i, j]):>22s}" for _, i, j in CHANNELS))
    print(f"Device steady state (rough): dP/d(omega) = {steady_d['dP/domega']:.2f} pu/pu, "
          f"dQ/dV = {steady_d['dQ/dV']:.2f} pu/pu (Vset held), dQ/dVset = {steady_d['dQ/dVset']:.2f}")
    if not argv:
        return 0
    try:
        model = submission_parser.load_submission(argv[0])
    except submission_parser.SubmissionError as error:
        print(f"INVALID: {error}")
        return 1
    op = first_operating_point(".")
    Gm, steady_m, eig = model_response(model, op)
    print(f"\nModel {argv[0]} linearized at V0={op[0]:.4f}, P0={op[2]:.4f}, Q0={op[3]:.4f}:")
    print("   f(Hz) " + "".join(f"{name:>22s}" for name, _, _ in CHANNELS))
    for k in show:
        print(f"{freqs[k]:8.2f} " + "".join(f"{_fmt(Gm[k, i, j]):>22s}" for _, i, j in CHANNELS))
    print(f"Model steady state: dP/d(omega) = {steady_m['dP/domega']:.2f} pu/pu, dQ/dV = {steady_m['dQ/dV']:.2f} pu/pu")
    if eig.size and np.max(eig.real) > 1e-9:
        print(f"WARNING: model has an unstable mode with V and theta held (max Re(eig) = {np.max(eig.real):.3g})")
    err = compare(Gm, Gd)
    print("Frequency-response error (0 = matches device, 1 = no better than constant P and Q, >1 worse):")
    print("  " + "  ".join(f"{k} {v:.2f}" for k, v in err.items()) + f"   mean {np.mean(list(err.values())):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
