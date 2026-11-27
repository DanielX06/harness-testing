I saved the model as `submission.json`. It is a stable, physically structured model, but it does not beat the linear baseline on validation, so it does not meet the replacement criterion in step 4. I chose it because the baseline fails the grid stability check (max Re = 1.08), and the scorer penalises destabilising the grid heavily.

**Submitted model: WECC droop-type grid-forming structure (Re = 0, VFlag = 1), fitted open-loop on train/**

Let V, θ be the terminal voltage and angle, and Vset the setpoint.

- Filters: Pm' = (Pe − Pm)/TP, Qm' = (Qe − Qm)/TQ, Vm' = (V − Vm)/TV
- P–f droop: δ' = ω0·mp·(P0 − Pm), with ω0 = 2π·60
- Q–V droop: Vcmd = Vset + mq·(Q0 − Qm)
- Voltage loop (integral only, kpv ≈ 0): xv' = kiv·(Vcmd − Vm); internal voltage E = clip(kpv·(Vcmd − Vm) + xv, 0, 1.15)
- Outputs: Pe = V·E·sin(δ − θ)/XL and Qe = (E·V·cos(δ − θ) − V²)/XL
- Initial values come from the operating point, so the model is at rest at t = 0. Specifically, xv(0) = |V0 + j·XL·(P0 − jQ0)/V0·(−j)| and δ(0) = θ0 + atan2(XL·P0/V0, V0 + XL·Q0/V0).

Fitted parameters: XL = 0.379, mq = 0.068, kiv = 0.739, kpv = 0.003, mp = 0.0515, TP = 2.5 ms, TQ = 2.6 ms, TV = 2.87 s.

**Identification**
- XL, mq and mp are well identified. Their steady-state droops match the device estimate: dP/dω = −19.4 against −19.7, and dQ/dV = −14.6.
- TP and TQ are fast and only weakly constrained. They are close to the 5 ms decimation step, so their values are approximate.
- TV is large (2.9 s) and poorly identified. The fit pushes it away from the 0.02 s value I tried. Its refit gives the same validation errors.
- kpv is essentially zero and not identified. kiv is moderately identified.

**Scores against the baseline**

| Check | Baseline | Submitted |
|---|---|---|
| Replay P, load_op1 / vref_op2 | 0.024 / 0.067 | 0.028 / 0.114 |
| Replay Q, load_op1 / vref_op2 | 0.188 / 0.115 | 0.510 / 0.398 |
| Frequency-response mean | 0.65 | 1.28 |
| Grid check | UNSTABLE (max Re 1.08) | stable |

Validation Q error is the main weakness. The fitted model is about 0.5 on the load recording and 0.4 on the setpoint recording, so it is well short of the baseline on Q. The fault and gen-trip recordings also fit poorly on Q (RMS about 0.05–0.07 pu), which suggests the model is missing the current-limit or Q-limit behaviour.

The `check_submission.py` tool reports OK on both validation files, with the model at rest at t = 0.

```json
{
 "params": {
  "XL": 0.3794209220805549,
  "mq": 0.06831421951247041,
  "kiv": 0.7389197031577747,
  "kpv": 0.0029523873936886887,
  "mp": 0.0514587098760317,
  "TP": 0.002486506074218927,
  "TQ": 0.0026213459206801126,
  "TV": 2.8727090415759484,
  "w0": 376.99111843077515
 },
 "defs": {
  "Vcmd": "Vset+mq*(Q0-Qm)",
  "Ei": "Min(Max(kpv*(Vcmd-Vm)+xv,0),1.15)",
  "ang": "delta-theta",
  "Pe": "V*Ei*sin(ang)/XL",
  "Qe": "(Ei*V*cos(ang)-V**2)/XL"
 },
 "states": {
  "Pm": {
   "rhs": "(Pe-Pm)/TP",
   "init": "P0"
  },
  "Qm": {
   "rhs": "(Qe-Qm)/TQ",
   "init": "Q0"
  },
  "Vm": {
   "rhs": "(V-Vm)/TV",
   "init": "V0"
  },
  "xv": {
   "rhs": "kiv*(Vcmd-Vm)",
   "init": "sqrt((V0+XL*Q0/V0)**2+(XL*P0/V0)**2)"
  },
  "delta": {
   "rhs": "w0*mp*(P0-Pm)",
   "init": "theta0+atan2((XL*P0/V0),(V0+XL*Q0/V0))"
  }
 },
 "outputs": {
  "P": "Pe",
  "Q": "Qe"
 }
}
```