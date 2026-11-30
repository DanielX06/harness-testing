I've saved the model as `submission.json` and it passes `tools/check_submission.py`: it starts at rest (largest state derivative at t = 0 about 1e-14, P/Q mismatch about 2e-16). Two things to know first. The coupling impedance it identifies is almost pure resistance, not the reactance the WECC models use. And in a rough closed-loop test against an ideal stiff source, the model was stable behind 0.5 pu but lost synchronism after a 0.2 rad angle step behind 0.8 pu. That rough test had no rotating machines and differs from the scorer's grid, so I can't check stability in a weaker held-out grid.

**Structure.** It is a droop-controlled grid-forming source E∠δ behind an impedance Re + jXL, with φ = δ − θ and Z² = Re² + XL².
- **Outputs:** P = V·(Re(E cos φ − V) + XL·E sin φ)/Z², Q = V·(XL(E cos φ − V) − Re·E sin φ)/Z²
- **P–f droop:** dδ/dt = w0·mp·(P0 − P). No power filter or inertia: both fitted to about zero.
- **Voltage control:** E = xv + kpv·(Vset − Vm2 + mq·(Q0 − Q)), with dxv/dt = kiv·(Vset − Vm + mq·(Q0 − Q)). E appears on both sides through Q, so the model solves for it directly.
- **Voltage filters:** dVm/dt = (V − Vm)/TVf and dVm2/dt = (V − Vm2)/TVf2.
- **Initial values:** E0 and δ0 come from V0, θ0, P0 and Q0, with xv = E0 and Vm = Vm2 = V0.
- **Steady-state droops:** dP/dω = −1/mp ≈ −19.8 and dQ/dV = −1/mq ≈ −17.9.

**Why resistive coupling.** The data rules out the inductive coupling of both WECC models:
- When the fault made the bus angle jump 0.19 rad, P did not drop.
- After a voltage-setpoint step, P rises by about 0.64 × the step at once.
- Above about 3 Hz, the fitted response is resistive: dQ/dV ≈ 0 and dQ/dθ ≈ +1.4.

Replaying the recordings with the measured V, θ and Vset as inputs, inductive models with reactance 0.15–0.5 pu fit 20–140 times worse than the resistive one. The fitted model reproduces the lightly damped 0.6 Hz voltage oscillation seen in the recordings.

**Fit quality.** Error is shown as a fraction of how far P and Q actually move (0 is perfect; a model that never moves scores 1):
- **Training:** P 0.01–0.04 except the fault (0.32), and Q 0.08–0.30.
- **Validation:** P 0.012 and 0.032, Q 0.087 and 0.153.
- **Fault:** most of the P error is in the first few milliseconds. During the 100 ms fault the model gives too little Q (about 0.38 against 0.42).

**What I tried and dropped.**
- Inductive coupling with reactance 0.15 or 0.5 pu, with or without a current-loop lag: much worse.
- Virtual inertia, a lag on E, an extra angle term tied to E, and droops on internal-node power: no gain or unstable.
- One shared voltage filter instead of two: worse on training (1.74 against 1.63) and validation (0.166 against 0.141).

**How well each parameter is pinned down.**

| Parameter | Value | Confidence |
|---|---|---|
| mp | 0.0505 | Good; matches the steady state after the generator trip |
| mq | 0.056 | Fair; the setpoint-step plateaus give about 0.045–0.057 |
| Re | 1.52 | Good |
| XL | −0.096 | Weak; slightly negative, could be near 0 |
| kpv, kiv, TVf, TVf2 | 1.00, 1.77, 0.73 s, 0.61 s | Poor; these trade off against each other, and the two filters are probably one |

No current limit showed up in the data, so the model has none.

```json
{
 "params": {
  "Re": 1.5247640163941694,
  "XL": -0.09640160816566119,
  "mp": 0.05051511664595565,
  "mq": 0.05602021904036311,
  "kpv": 0.9950701957853485,
  "kiv": 1.7721176601415065,
  "TVf": 0.7300244524272306,
  "TVf2": 0.6055346898142774,
  "w0": 376.99111843077515
 },
 "defs": {
  "Z2": "Re**2 + XL**2",
  "phi": "delta - theta",
  "c": "cos(phi)",
  "s": "sin(phi)",
  "qa": "V*(XL*c - Re*s)/Z2",
  "qb": "-XL*V**2/Z2",
  "Eint": "(xv + kpv*(Vset - Vm2 + mq*(Q0 - qb)))/(1 + kpv*mq*qa)",
  "Pout": "V*(Re*(Eint*c - V) + XL*Eint*s)/Z2",
  "Qout": "V*(XL*(Eint*c - V) - Re*Eint*s)/Z2"
 },
 "states": {
  "delta": {
   "rhs": "w0*mp*(P0 - Pout)",
   "init": "theta0 + atan2(XL*P0/V0 - Re*Q0/V0, V0 + Re*P0/V0 + XL*Q0/V0)"
  },
  "xv": {
   "rhs": "kiv*(Vset - Vm + mq*(Q0 - Qout))",
   "init": "sqrt((V0 + Re*P0/V0 + XL*Q0/V0)**2 + (XL*P0/V0 - Re*Q0/V0)**2)"
  },
  "Vm": {
   "rhs": "(V - Vm)/TVf",
   "init": "V0"
  },
  "Vm2": {
   "rhs": "(V - Vm2)/TVf2",
   "init": "V0"
  }
 },
 "outputs": {
  "P": "Pout",
  "Q": "Qout"
 }
}
```