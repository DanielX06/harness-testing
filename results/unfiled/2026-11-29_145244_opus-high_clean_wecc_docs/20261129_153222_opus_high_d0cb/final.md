I've saved the model to `submission.json`. It passes `tools/check_submission.py` on both validation files: it starts at rest, and P and Q at t = 0 match the operating point to about 1e‑15.

When I replay it on the held-out validation recordings, P error is about 0.0002–0.0003 pu, roughly 2–3 % of how much P moves. Q error is about 0.0016–0.0023 pu, roughly 8–16 % of how much Q moves. Q is the weak part: after large voltage events (the fault, the line trip) the model's Q sits about 0.01–0.02 pu low for several seconds, and none of the extra terms I tried closed that gap.

**One risk to know about.** I tested the model against a fixed grid source behind a reactance; I couldn't test it inside the real ten-bus grid. At SCR 2 (0.5 pu grid reactance) and the recorded dispatch, it is stable, with a lightly damped mode around 0.5 Hz. The recordings also show a lightly damped oscillation of about 0.5–0.65 Hz after the voltage-reference steps. At SCR 1 and high loading (P0 of 0.9–1.0 pu), the model goes unstable. Every model family I fitted showed the same thing. The cause is `kV`, the term that lets the internal voltage follow the terminal voltage: raising it by 10 % sharply destabilizes the weak-grid case. I don't know whether the real device behaves the same way.

**What the data showed.** The unit does not behave like the usual source behind a small reactance:
- Between about 1 and 50 Hz, P responds only weakly to terminal-angle changes (about −0.3 pu/rad, not about −6).
- A voltage-setpoint step changes P and Q instantly by similar amounts.
- Fits starting from the usual inductive structure all drifted to the same answer: an internal source behind a mostly resistive impedance, whose magnitude and angle partly follow the terminal voltage.
- Rejected along the way: the plain WECC droop model with inductive coupling (worse fit), the same with resistive coupling (Q about twice as bad), an added PLL, cross-coupling and lead terms (no real gain).

**Equations** (w0 = 2π·60; E0 and d0 are the source magnitude and angle that reproduce P0 and Q0):
- E = xv + kpv·(Vset − V0) + kV·(V − V0) + kpq·(Q0 − Qm)
- δ = dl + kP·(P0 − Pm) + cth·[(θ − θ0) − (dl − d0)]
- P = V·[Re·(E·cos(δ−θ) − V) + XL·E·sin(δ−θ)]/(Re² + XL²)
- Q = V·[XL·(E·cos(δ−θ) − V) − Re·E·sin(δ−θ)]/(Re² + XL²)
- dPm/dt = (P − Pm)/TPf
- dQm/dt = (Q − Qm)/TQf
- dVm/dt = (V − Vm)/TVf
- d(dl)/dt = w0·mp·(P0 − Pm)
- d(xv)/dt = kiv·(Vset + mq·(Q0 − Qm) − Vm)

Steady-state droops: dP/dω = −1/mp ≈ −17.0 pu, and dQ/dV = −1/mq ≈ −25.2 pu.

**How well the parameters are identified:**
- **Well identified:** `mp` = 0.0588 and `mq` = 0.0396. The settled responses to the generator trip, load changes, line trip and setpoint steps all give these values. `kV` (≈0.90) and `cth` (≈0.80) are also well pinned; two quite different starting points converged to the same optimum.
- **Poorly identified:** `Re`, `XL`, `kiv`, `kpv`, `kpq`, `kV` and `cth` trade off against each other (pairwise correlations of 0.9–0.99), moving together toward a current-source-like limit. `kP`, `TPf` and `TVf` are moderately identified. `kpq` is small but measurably improves the fit. Only the 1.7 s Q filter (`TQf`) and the 50 ms voltage filter (`TVf`) are slow, and they control the slow Q recovery, where the remaining error is.

```json
{"params": {"Re": 0.13943334334543336, "XL": 0.02249157234275672, "mp": 0.058769439784163206, "mq": 0.03963348594204716, "kiv": 0.15657614326063984, "kpv": 0.09270079430894114, "TPf": 0.04062175645533465, "kP": 0.4094311936252696, "TQf": 1.69906451389647, "kV": 0.9038072369446677, "cth": 0.8028788546146899, "TVf": 0.052928886697832904, "kpq": -0.008173938531435554, "w0": 376.99111843077515}, "defs": {"zz": "Re**2+XL**2", "Er0": "V0+(Re*P0+XL*Q0)/V0", "Ei0": "(XL*P0-Re*Q0)/V0", "d0": "theta0+atan2(Ei0,Er0)", "Ein": "xv+kpv*(Vset-V0)+kV*(V-V0)+kpq*(Q0-Qm)", "dlt": "dl+kP*(P0-Pm)+cth*((theta-theta0)-(dl-d0))", "cs": "cos(dlt-theta)", "sn": "sin(dlt-theta)", "Pe": "V*(Re*(Ein*cs-V)+XL*Ein*sn)/zz", "Qe": "V*(XL*(Ein*cs-V)-Re*Ein*sn)/zz", "verr": "Vset+mq*(Q0-Qm)-Vm"}, "states": {"Pm": {"rhs": "(Pe-Pm)/TPf", "init": "P0"}, "Qm": {"rhs": "(Qe-Qm)/TQf", "init": "Q0"}, "Vm": {"rhs": "(V-Vm)/TVf", "init": "V0"}, "dl": {"rhs": "w0*mp*(P0-Pm)", "init": "theta0+atan2((XL*P0-Re*Q0)/V0,V0+(Re*P0+XL*Q0)/V0)"}, "xv": {"rhs": "kiv*verr", "init": "sqrt((V0+(Re*P0+XL*Q0)/V0)**2+((XL*P0-Re*Q0)/V0)**2)"}}, "outputs": {"P": "Pe", "Q": "Qe"}, "notes": "Thevenin source E/delta behind Re+jXL; E,delta partly track terminal V,theta (kV,cth); P-f droop mp on filtered P, Q-V droop mq via PI on filtered V and slow-filtered Q."}
```