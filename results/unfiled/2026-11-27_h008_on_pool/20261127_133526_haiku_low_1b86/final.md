The submission is saved as `submission.json` and passes the scorer's checker on both validation recordings (at rest at t=0, no output mismatch). Its mean validation error is 0.175, against 0.305 for the droop template fit.

**Model (phenomenological, not the WECC structure)**

- **Active power:** P-f droop with a synchronizing term.
  - `delta' = w0·mp·(P0 − Pm)`, with `delta(0) = theta0`.
  - `Pm' = (Pe − Pm)/TPf`, a measurement filter.
  - `Pe = P0 + Kc·(delta − theta)`.
- **Reactive power:** Q-V droop with an integral voltage term.
  - `Vm' = (V − Vm)/TVf`, a voltage filter.
  - `xq' = kiq·(Vset − Vm)`, an integrator that starts at 0.
  - `Qt = Q0 + kqv·(Vm − V0) + kqs·(Vset − V0) + xq`.
  - `Qm' = (Qt − Qm)/TQ`, a lag. Output is `Q = Qm`.

**Fitted values:** mp = 0.059, Kc = 0.355, kqv = 0.89, kqs = 1.48, kiq = 0.44, with TPf, TQ and TVf at their 0.001 s floor.

**Identification**

- **Well identified:** mp (about 0.059, consistent with the load-step angle drift) and kqs (the setpoint-test response, which gives the best val P error on vref recordings).
- **Poorly identified:** the three filter time constants all sit at the floor, so the data don't resolve them; they are effectively instantaneous. kqv and kiq are only moderately determined, and the Q error on the line-trip recording is still about 1.2, so the reactive model is the weakest part.
- **Stability:** the linear model has a zero eigenvalue from the integrator when V is held fixed; in the grid it is closed through V and is stable (max Re(eig) ≈ −0.18 behind 0.3 pu, −0.74 behind 0.6 pu).
- **Not modelled:** no current limit, no Q limiter and no inner loop. Fault recordings were excluded from the fit, so large-disturbance behaviour is unverified.

```json
{
 "params": {
  "mp": 0.059008798394153794,
  "TPf": 0.0009999999999994458,
  "Kc": 0.35475684487748527,
  "kqv": 0.8924277057209096,
  "kqs": 1.4785604412355138,
  "TQ": 0.0010000083768575319,
  "w0": 376.99111843077515,
  "TVf": 0.0009999999999994473,
  "kiq": 0.43508795452282145
 },
 "defs": {
  "Pe": "P0+Kc*(delta-theta)",
  "Qt": "Q0+kqv*(Vm-V0)+kqs*(Vset-V0)+xq"
 },
 "states": {
  "delta": {
   "rhs": "w0*mp*(P0-Pm)",
   "init": "theta0"
  },
  "Pm": {
   "rhs": "(Pe-Pm)/TPf",
   "init": "P0"
  },
  "Qm": {
   "rhs": "(Qt-Qm)/TQ",
   "init": "Q0"
  },
  "Vm": {
   "rhs": "(V-Vm)/TVf",
   "init": "V0"
  },
  "xq": {
   "rhs": "kiq*(Vset-Vm)",
   "init": "0"
  }
 },
 "outputs": {
  "P": "Pe",
  "Q": "Qm"
 }
}
```