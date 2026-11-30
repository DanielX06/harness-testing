I've saved the model as `submission.json`. The checker accepts it, and it starts exactly at rest on every recording (largest initial rate about 1e-14).

**Main finding:** the unit does not behave like a voltage source behind a reactance. The fit only works when its internal source sits behind a mostly **resistive** impedance (about 1.44 pu). That has a real consequence for scoring, explained under the risks below.

## Model (4 states; inputs V, θ, Vset)
```
Vcmd = Vset + mq·(Q0 − Qm)                      Q–V droop, from filtered Q
Eint = kpv·(Vcmd − Vm) + xv                     PI voltage control
a    = dl − θ
P = V·(Rc·(Eint·cos a − V) + Xc·Eint·sin a)/(Rc²+Xc²)
Q = V·(Xc·(Eint·cos a − V) − Rc·Eint·sin a)/(Rc²+Xc²)
d(dl)/dt = w0·mp·(P0 − P)                       P–f droop sets the internal angle
d(xv)/dt = kiv·(Vcmd − Vm)
d(Qm)/dt = (Q − Qm)/TQf,   d(Vm)/dt = (V − Vm)/TVf
```
The starting values of `dl` and `xv` are taken from P0, Q0, V0 and θ0, so the model is at rest at any operating point. With V, θ and Vset held, the steady-state droops are dP/dω = −1/mp ≈ −17.1 and dQ/dV = −1/mq ≈ −25.

## Why the coupling is resistive
- How strongly P reacts to the angle was estimated separately for each operating point, without assuming a model. It came out at about 0.19, 0.23 and 0.26–0.36 pu/rad, roughly equal to Q at the time (0.17, 0.22 and 0.27–0.35). A source behind a reactance would give about 3 regardless of Q. A resistive coupling gives exactly this "stiffness ≈ Q" behaviour.
- A Vset step makes P jump immediately while Q ramps up over about 1 s. A line trip that drops V by 2.5% leaves P almost unchanged. Both match resistive coupling.
- The fitted WECC-style model with a reactance (≈0.38) fit poorly (Q error 0.003–0.025 per recording). A version with inertia (virtual synchronous machine) fitted H ≈ 0, so I kept the simpler droop form.

## How well it replays the recordings
Driving the model with the measured V, θ and Vset, the error relative to the size of each recording's P or Q movement is:

| Recording | P | Q |
|---|---|---|
| Validation, load step (op1) | 0.01 | 0.09 |
| Validation, Vset test (op2) | 0.04 | 0.19 |
| Training, most recordings | 0.01–0.04 | 0.07–0.27 |
| Training, fault | 0.32 | 0.39 |

The rest of the Q error drifts slowly over several seconds, mostly after events. This model's internal angle doesn't fully match the measured one, and I didn't find a structural fix.

## Candidates I rejected
- **Slow P→Eint coupling (lag about 0.37 s):** lowered the training error from 0.0033 to 0.0026. But in a test against a stiff grid it lost synchronism when frequency fell 0.005 pu from P0 = 0.78. The real unit rode through a larger drop in the generator-trip recording, so I kept the simpler model.
- **Other additions** (power measured behind the impedance, a frequency term in the voltage loop, virtual impedance on filtered current, an extra lag on Eint): each gained under 10% or nothing.

## Which parameters are well identified
- **Well identified, consistent across separate per-recording fits:** mp = 0.0584 (range 0.0556–0.0594) and mq = 0.040 (0.0399–0.0421).
- **Moderately identified:** Rc ≈ 1.44 (1.1–1.6) and kiv ≈ 1.6 (1.3–1.8).
- **Poorly identified:**
  - Xc ≈ 0.03 (fits range from −0.17 to 0.09).
  - TQf ≈ 2.9 s (1.8–5.7).
  - TVf ≈ 0.66 s and kpv ≈ 1.0 trade off against each other; only the instant response to Vset (kpv ≈ 1) is clear.

## Risks
- **Negative Q0:** with this coupling the P–angle loop is stable only while the unit exports reactive power. With V and θ held, the model is stable at Q0 = +0.05 but unstable at Q0 = −0.05. If the scoring operating point has Q0 ≤ 0, it could destabilize the grid. That is only right if the real unit does the same; all the recordings have Q0 ≥ 0.17, so I couldn't check.
- **Near the power limit:** in the stiff-grid test the model also loses synchronism when pushed from 0.9 toward 0.93–0.99 pu.
- **Not modelled:** current limits and anything faster than about 10 ms. The ms-scale behaviour isn't identifiable from these recordings.

```json
{
 "params": {
  "Rc": 1.4396343496902113,
  "Xc": 0.03097812471170348,
  "mp": 0.05838636484705734,
  "mq": 0.0400283849897603,
  "TQf": 2.8605088688096205,
  "TVf": 0.6558432364769299,
  "kpv": 0.9923259429421079,
  "kiv": 1.6343366887532855,
  "w0": 376.99111843077515
 },
 "defs": {
  "Z2": "Rc**2 + Xc**2",
  "Vcmd": "Vset + mq*(Q0 - Qm)",
  "Eint": "kpv*(Vcmd - Vm) + xv",
  "ang": "dl - theta",
  "Pe": "V*(Rc*(Eint*cos(ang) - V) + Xc*Eint*sin(ang))/Z2",
  "Qe": "V*(Xc*(Eint*cos(ang) - V) - Rc*Eint*sin(ang))/Z2"
 },
 "states": {
  "dl": {
   "rhs": "w0*mp*(P0 - Pe)",
   "init": "theta0 + atan2(Rc*(-Q0/V0) + Xc*(P0/V0), V0 + Rc*(P0/V0) - Xc*(-Q0/V0))"
  },
  "xv": {
   "rhs": "kiv*(Vcmd - Vm)",
   "init": "sqrt((V0 + Rc*(P0/V0) - Xc*(-Q0/V0))**2 + (Rc*(-Q0/V0) + Xc*(P0/V0))**2)"
  },
  "Qm": {
   "rhs": "(Qe - Qm)/TQf",
   "init": "Q0"
  },
  "Vm": {
   "rhs": "(V - Vm)/TVf",
   "init": "V0"
  }
 },
 "outputs": {
  "P": "Pe",
  "Q": "Qe"
 },
 "notes": "Grid-forming source Eint at angle dl behind a mostly resistive coupling impedance Rc + j Xc; P-f droop on the internal angle, PI voltage control with filtered Q-V droop."
}
```