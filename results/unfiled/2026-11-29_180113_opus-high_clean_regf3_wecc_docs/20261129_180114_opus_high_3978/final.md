I've saved the model to `submission.json`, and `check_submission.py` passes it on every file I checked: it starts at rest to within about 1e-15. Every fit and check was open-loop replay driven by the measured V and θ. I couldn't test the model inside the real grid. My own closed-loop tests used a simple fixed source behind a reactance and found two risks, set out after the results.

## What the data show
- **The voltage setpoint has no effect.** Stepping it by ±1–2 % changed Q by less than 5e-5 pu, and the model's error doesn't change at the step times. The small blips at those instants come from background load steps, which happen every 0.5 s. The setpoint is left out of the model.
- **Q returns exactly to its starting value.** After every event, Q settles back to Q0 even when V stays 4 % lower (generator trip). So Q is held by an integrator and the steady-state dQ/dV is about 0.
- **P follows a frequency droop.** In steady state dP/dω is about −17.5 pu per pu frequency (16.7 to 18.6 across events). There is no measurable inertia and no measurable filter on P.
- **The fast response is not that of a plain voltage source behind a reactance.** Over 3–20 ms after big events, the change in terminal voltage relates to the change in current through a roughly constant impedance of about 1.2–1.5 pu that is mostly resistive. This holds for the fault, the generator trip, the line trip and the load step. A source with fixed internal voltage behind a reactance fit worse: the reactance ran to its 2.0 pu bound and the fit error was higher (1.53 against 1.21 for the 3-parameter resistive model).
- **I couldn't use a black-box fit.** The equation-error (ARX) fits looked almost perfect one step ahead but failed when simulated forward. In closed-loop data they mix the network's equations with the device's, so I fitted physical structures by forward simulation instead.

## The model
Internal source Eint∠dl behind a resistance R, with a = dl − θ:
- P = V·(Eint·cos a − V)/R
- Q = −V·Eint·sin a / R
- Eint = (xE + kv·(Vm − V0) + kpq·Q0) / (1 − kpq·V·sin(a)/R). This is the algebraic loop Eint = xE + kv·(Vm−V0) + kpq·(Q0−Q) solved exactly.
- d(dl)/dt = w0·[mp·(P0 − P) + kqd·(Q − Q0)] (frequency droop)
- d(xE)/dt = kq·(Q0 − Q) (integral control of Q)
- d(Vm)/dt = (V − Vm)/TVf
- Starting values come from E = V0 + R·(P0 − jQ0)/V0, so the model starts at rest at any operating point.

## How well it fits
Error as a fraction of each signal's standard deviation, in replay:

| Recording | P | Q |
|---|---|---|
| Ambient | 0.06–0.07 | 0.39–0.47 |
| Generator trip | 0.11 | 0.79 |
| Fault | 0.28–0.31 | 0.25–0.29 |
| Validation, load step | 0.12 | 0.34–0.36 |
| Validation, setpoint test | 0.07 | 0.42 |

Q is the weak part, mostly slow drift below 0.3 Hz, which is small in absolute terms (about 2e-4 pu). Fits I rejected:
- **Reactance-only voltage source:** fit error 1.53.
- **Minimal 3-parameter resistive model:** 1.21.
- **Same plus the voltage term (kv):** 0.83.
- **Frequency droop that also depends on V:** 1.07.
- **Forcing extra damping (kqd = 0.08):** 0.98, and the other parameters drifted badly.

The final model scores 0.65.

## How well each parameter is pinned down
- **mp = 0.0571** (1/mp ≈ 17.5): well identified.
- **R = 2.16 and kq = 28.7:** reasonably identified, but they trade off against each other (kq·R ≈ 60).
- **kv = −2.24, TVf = 0.45 s:** moderately identified. This is a slow path that raises Eint when V falls; it only acts during transients.
- **kpq = −0.14, kqd = 0.012:** poorly identified small corrections.

## Risks
- **Damping depends on Q0.** The model has a lightly damped mode near 3 Hz, which matches oscillations seen after the trip and the fault. Its damping grows with Q0: it is well damped for Q0 from 0.17 to 0.27, as in all the recordings. With V and θ held fixed the mode becomes unstable once Q0 drops to about −0.2, and in my simple closed-loop test it was already marginal at Q0 = −0.1. Every recording had Q0 > 0, so the data can't show whether the real unit shares this.
- **Severe faults.** In my test the model stayed stable after voltage dips of up to 40 % lasting 100 ms, and with grid reactance up to 0.9 pu. It lost synchronism after a 50 % dip, because the large droop lets the internal angle run ahead during the fault.

```json
{
 "params": {
  "R": 2.1555124991821684,
  "mp": 0.057142725209786485,
  "kq": 28.709276016139867,
  "kpq": -0.1403759329230183,
  "kv": -2.238424353776169,
  "TVf": 0.44810454532738336,
  "kqd": 0.011760669497948318,
  "w0": 376.99111843077515
 },
 "defs": {
  "a": "dl - theta",
  "ca": "cos(a)",
  "sa": "sin(a)",
  "q1": "-V*sa/R",
  "Eint": "(xE + kv*(Vm - V0) + kpq*Q0)/(1 + kpq*q1)",
  "Pe": "V*(Eint*ca - V)/R",
  "Qe": "-V*Eint*sa/R"
 },
 "states": {
  "dl": {"rhs": "w0*(mp*(P0 - Pe) + kqd*(Qe - Q0))", "init": "theta0 + atan2(-R*Q0/V0, V0 + R*P0/V0)"},
  "xE": {"rhs": "kq*(Q0 - Qe)", "init": "sqrt((V0 + R*P0/V0)**2 + (R*Q0/V0)**2)"},
  "Vm": {"rhs": "(V - Vm)/TVf", "init": "V0"}
 },
 "outputs": {"P": "Pe", "Q": "Qe"}
}
```