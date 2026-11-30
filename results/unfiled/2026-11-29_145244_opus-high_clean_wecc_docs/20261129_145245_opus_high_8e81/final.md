I've saved the model to `submission.json`. The scorer's own checker accepts it on every validation file and confirms it starts at rest. Replayed through the scorer's parser it reproduces my own simulation. The active-power side fits almost exactly; the reactive-power side is a compromise and is the main weakness.

**How the device behaves**
- **Active power:** P follows a frequency droop very precisely. Across all recordings dP/dω ≈ −17 pu, i.e. mp ≈ 0.0588.
- **Reactive power:** an integral voltage loop with a reactive droop. A setpoint step of +0.02 settles at about ΔV ≈ +0.018 and ΔQ ≈ +0.05.
- **Fast response:** in the first 10–20 ms after a switching event or setpoint step, the device does not act like a voltage source behind a reactance. The data fit a voltage source behind a mostly *resistive* impedance of about 1.3–1.5 pu.
  - Its Q responds about 1.3 per rad of angle jump.
  - Its P barely responds to voltage.
  - A voltage-setpoint step moves P directly (about 0.64 per pu of setpoint) but hardly moves Q.
- **Rejected candidates:**
  - The WECC droop model with an inductive coupling fitted about 8 times worse.
  - A transient virtual-resistance variant also fitted worse.
  - Versions with extra cross-coupling terms fitted the training data better but did no better on validation.
  - A linear black-box model predicted one step ahead almost perfectly but drifted badly in Q when run forward.

**Model equations** (Z² = Re² + XL²)
- Initial internal voltage, from the starting point:
  - Er0 = V0 + (Re·P0 + XL·Q0)/V0
  - Ei0 = (XL·P0 − Re·Q0)/V0
  - E0 = √(Er0² + Ei0²)
- Internal voltage: E = E0 + kff·(Vset − V0) + kv·(V − V0) + xE
- Outputs, with a = δ − θ:
  - P = V·(Re·(E·cos a − V) + XL·E·sin a)/Z²
  - Q = V·(XL·(E·cos a − V) − Re·E·sin a)/Z²
- States:
  - dδ/dt = w0·mp·(P0 − P), starting at θ0 + atan2(Ei0, Er0)
  - dxE/dt = kiv·(Vset − Vm) − kq·(Qm − Q0), starting at 0
  - dQm/dt = (Q − Qm)/TQf, starting at Q0
  - dVm/dt = (V − Vm)/TVf, starting at V0
- Steady-state droops: dP/dω = −1/mp ≈ −17.0 and dQ/dV = −kiv/kq ≈ −25 (mq ≈ 0.040).
- With V and θ held, the model is stable (eigenvalues −13.8, −4.4 and −0.19 ± 0.33j). It also stayed stable in a simple closed-loop test against grid reactances of 0.5 and 1.0 pu, for load and setpoint steps.

**Fit quality**
- P error (rms) is about 0.0001–0.0005 pu, against signal spreads of 0.003–0.04 pu.
- Q error (rms) is about 0.002–0.005 pu on validation (spread 0.014–0.021) and up to about 0.01 on the training fault and generator-trip recordings.
- The remaining Q error is a slow drift over several seconds after events. I could not find its cause with any structure I tried.

**How well each parameter is identified**
- **Well identified:**
  - mp (0.0587–0.0589 in every fit).
  - kiv ≈ 1.4–1.6 and the reactive droop kq/kiv ≈ 0.035–0.045.
  - Re ≈ 1.3, which matches the impedance fitted directly to the fast responses (1.35).
  - kff ≈ 0.9–1.0.
- **Poorly identified:**
  - XL (≈ 0 to 0.05) trades off against Re.
  - kv (about −0.06 to +0.3) is small and unreliable.
  - TQf (1–2.4 s) and TVf (0.07–0.7 s) trade off against kq and kiv.
- **Known mismatch:** in the 1–10 Hz band the model's Q response to angle is probably too high, about 1.5 against an estimated 0.8–1.3.
- **Not modelled:** current limits. The recorded fault stays below rated current, and the large resistive impedance keeps fault currents bounded.

```json
{
 "params": {
  "XL": 0.04792101579740512,
  "Re": 1.2820729637911126,
  "mp": 0.05874019443569737,
  "kiv": 1.4359323512533941,
  "kq": 0.057324830863779506,
  "kff": 0.8891599706915039,
  "kv": 0.04174392750339712,
  "TQf": 2.3898421490034445,
  "TVf": 0.07272897236882864,
  "w0": 376.99111843077515
 },
 "defs": {
  "Z2": "Re**2 + XL**2",
  "Er0": "V0 + (Re*P0 + XL*Q0)/V0",
  "Ei0": "(XL*P0 - Re*Q0)/V0",
  "E0": "sqrt(Er0**2 + Ei0**2)",
  "Eint": "E0 + kff*(Vset - V0) + kv*(V - V0) + xE",
  "ang": "dl - theta",
  "Pd": "V*(Re*(Eint*cos(ang) - V) + XL*Eint*sin(ang))/Z2",
  "Qd": "V*(XL*(Eint*cos(ang) - V) - Re*Eint*sin(ang))/Z2"
 },
 "states": {
  "dl": {"rhs": "w0*mp*(P0 - Pd)", "init": "theta0 + atan2((XL*P0 - Re*Q0)/V0, V0 + (Re*P0 + XL*Q0)/V0)"},
  "xE": {"rhs": "kiv*(Vset - Vm) - kq*(Qm - Q0)", "init": "0"},
  "Qm": {"rhs": "(Qd - Qm)/TQf", "init": "Q0"},
  "Vm": {"rhs": "(V - Vm)/TVf", "init": "V0"}
 },
 "outputs": {"P": "Pd", "Q": "Qd"}
}
```