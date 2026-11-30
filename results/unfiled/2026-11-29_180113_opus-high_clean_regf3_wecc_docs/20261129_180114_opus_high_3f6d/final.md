I've saved `submission.json`, and it passes `tools/check_submission.py` on every validation file: at t = 0 every derivative is zero and the outputs equal P0 and Q0. The model is a 3-state voltage source behind a large, mostly resistive impedance. It fits active power well, but reactive power only moderately. I tested it only by replaying the recorded voltage and angle and in a simple test against a fixed grid, not inside the full network.

**What the data shows**
- **Setpoint has no effect.** Stepping the voltage setpoint by ±1–2 % did nothing to P, Q or V. The small blips near the step times line up with the random load changes that happen every 0.5 s.
- **Reactive power returns to its starting value.** After every event, including the generator trip that left V at 0.96 pu, Q settles back to Q0. So the steady-state dQ/dV is 0.
- **Active power follows frequency.** Steady-state dP/dω is about −17 to −18 pu (droop mp ≈ 0.057). There is a lightly damped mode near 2.5–3 Hz.
- **Not a voltage source behind a small reactance.** Right after a step, P barely responds to the angle and Q responds strongly. A voltage source behind 0.05–0.3 pu reactance can't do that, and fixing the resistance at zero fits much worse. What does fit is a source behind roughly 1.5–2.7 pu, mostly resistance. Read it as an equivalent of the terminal behaviour, not as the unit's real hardware: its internal voltage comes out around 2.6 pu.

**Model** (w0 = 2π·60; the setpoint is not used)
- a = δ − θ, z² = R² + X²
- P = V·(R·(E·cos a − V) + X·E·sin a)/z²
- Q = V·(X·(E·cos a − V) − R·E·sin a)/z²
- dδ/dt = w0·mp·(P0 − P) (frequency droop)
- dE/dt = kq·(Q0 − Q) − kv·(V − Vw) (Q is brought back to Q0; a short-lived voltage-support term)
- dVw/dt = (V − Vw)/Tw (slow voltage reference, so the support term fades out)
- Starting values: E∠(δ0 − θ0) = V0 + (R + jX)(P0 − jQ0)/V0, and Vw = V0.

Resulting droops: dP/dω = −1/mp ≈ −17.4 and dQ/dV = 0.

**Fit** (error divided by the spread of each signal; holding P and Q constant would score about 1)

| Recording | P | Q |
|---|---|---|
| Validation load change, op1 | 0.13 | 0.35 |
| Validation setpoint test, op2 | 0.07 | 0.42 |
| Training fault | 0.43 | 0.24 |
| Training generator trip | 0.10 | 0.84 |

- Most of the fault error comes from millisecond ringing right after switching, which I didn't try to model. After that the fault trajectory matches well.
- Q is the weak part. The size of the dip after a disturbance and the damping near 3 Hz are only roughly right.

**How well the parameters are pinned down**
- **mp ≈ 0.0575: well identified.** One unexplained effect: the measured droop varies a little with voltage, from 16.9 at V = 0.96 to 18.3 at V = 1.01, and the model ignores this.
- **R ≈ 2.03 and kq ≈ 25.7: well identified together, less so separately.** They trade off against each other (correlation 0.9). Across my fits R ranged from 1.7 to 2.7.
- **X ≈ 0.30, kv ≈ 4.2 and Tw ≈ 0.46 s: poorly identified.** Changing any of them by ±25 % moves the fit error by less than 3 %.

**Rejected candidates**
- **Small-reactance droop source with no resistance:** the fit pushed the reactance to its 5 pu limit and still fit worse.
- **Current source following a phase-locked angle:** Q fitted poorly.
- **Adding inertia, damping, filters or cross-coupling:** each gave no real improvement.

**Closed-loop check:** against a fixed grid behind 0.3–0.5 pu reactance the model stays stable through a 5 % voltage dip and a 0.1 rad angle jump. Behind 1.0 pu it collapses after the 5 % dip. That fits a unit that holds Q constant on a very weak grid, but I haven't proved the real unit would do the same.

```json
{
 "params": {
  "R": 2.028192613880089,
  "X": 0.2993479465795197,
  "mp": 0.057520993111333844,
  "kq": 25.695986061000117,
  "kv": 4.24276022017988,
  "Tw": 0.45683208979927903,
  "w0": 376.99111843077515
 },
 "defs": {
  "a": "delta - theta",
  "z2": "R**2 + X**2",
  "Pe": "V*(R*(Eint*cos(a) - V) + X*Eint*sin(a))/z2",
  "Qe": "V*(X*(Eint*cos(a) - V) - R*Eint*sin(a))/z2"
 },
 "states": {
  "delta": {
   "rhs": "w0*mp*(P0 - Pe)",
   "init": "theta0 + atan2((X*P0 - R*Q0)/V0, V0 + (R*P0 + X*Q0)/V0)"
  },
  "Eint": {
   "rhs": "kq*(Q0 - Qe) - kv*(V - Vw)",
   "init": "sqrt((V0 + (R*P0 + X*Q0)/V0)**2 + ((X*P0 - R*Q0)/V0)**2)"
  },
  "Vw": {
   "rhs": "(V - Vw)/Tw",
   "init": "V0"
  }
 },
 "outputs": {
  "P": "Pe",
  "Q": "Qe"
 }
}
```