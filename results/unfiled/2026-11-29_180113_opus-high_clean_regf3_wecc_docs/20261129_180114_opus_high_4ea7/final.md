I've saved the model to `submission.json`, and it passes `check_submission.py` on both validation files: it starts at rest (largest initial rate about 2e-15, P and Q match at t = 0). It reproduces active power well, but reactive power only partly. Its internal coupling is fitted rather than physical (a negative reactance), and the best-fit parameters shift between operating points. Treat it as a stable surrogate, not the unit's actual control law.

**How well it fits.** These are open-loop replays: the model is driven by the measured V, θ and Vset. Errors are RMS error divided by the RMS of the signal's change from its starting value, so a model whose output never moves would score 1.

| Data | P error | Q error |
|---|---|---|
| Validation: load change, op1 | 0.074 | 0.28 |
| Validation: voltage-reference test, op2 | 0.078 | 0.63 |
| Training (excluding the fault) | 0.035–0.075 | 0.32–0.82 |
| Training fault | 0.25 | 0.62 |

**What the data show**
- **P:** it settles on a frequency droop, P = P0 − ω/mp with 1/mp ≈ 17–18 pu power per pu frequency. This number is the same in every recording.
- **Q:** it returns to its starting value Q0 within about 0.3–0.5 s, with a small steady voltage droop (dQ/dV ≈ −0.014).
- **Voltage setpoint:** stepping it had no measurable effect on P or Q in any test (±1, ±1.5 and ±2 %). The model ignores Vset.
- **Response within ~10 ms and up to 10 Hz:** the unit behaves like a source behind a mostly resistive impedance of about 1.5 pu, not like a voltage source behind a small reactance. Both P and Q show a lightly damped mode at about 2.5–3 Hz.

**Model equations** (θ is the live angle; E0 and ψ0 come from V0, P0, Q0)
- Initial internal voltage: E0∠ψ0 = V0 + (R + jX)(P0 − jQ0)/V0
- Phase-locked loop: vq = V·sin(θ − φ); ω = kp·vq + xi; dφ/dt = w0·ω; dxi/dt = ki·vq; φ starts at θ0, xi at 0
- Filters: dPm/dt = (P − Pm)/TPf; dQm/dt = (Q − Qm)/TQf; dVm/dt = (V − Vm)/TQf
- Errors: eP = P0 − ω/mp − Pm; eQ = Qm − Q0 + kqv·(Vm − V0)
- Internal voltage: Em = E0 + xE + kpE·eP, with dxE/dt = kE·eP
- Angle: a = φ + ψ0 + xψ + kppsi·eQ − θ, with dxψ/dt = kpsi·eQ
- Outputs: P = V·(R(Em·cos a − V) + X·Em·sin a)/(R² + X²) and Q = V·(X(Em·cos a − V) − R·Em·sin a)/(R² + X²)

The model has 7 states. All derivatives are zero at t = 0, so it starts at rest at any operating point. The steady-state droops are dP/dω = −1/mp ≈ −17.2 and dQ/dV = −kqv ≈ −0.014.

**How well each parameter is identified**
- **Well identified:** mp (0.0574–0.0583 in every fit) and kqv (about 0.013–0.016).
- **Moderately identified:** TPf ≈ 0.08 s, TQf ≈ 0.13–0.22 s and kpsi ≈ 23–46. These set the 2.5–3 Hz mode.
- **Poorly identified and strongly traded off:** R, X, kE, kpE, kppsi, and the phase-locked loop gains kp and ki. Fitted to one operating point at a time, (R, X) came out at about (1.32, −1.34) for op1, (1.46, −0.51) for op3 and (0.75, +0.12) for op2. That is why op2 reactive power fits worst, and it is the main risk at an unseen operating point.

**Candidates I rejected**
- **Standard droop and inertia-based grid-forming structures, as in the WECC reference:** their response in the first 10 ms (inductive) contradicts the data, and they fit poorly or diverged in open-loop replay.
- **A variant with cross-coupled P/Q integrators:** it fit better (validation Q error 0.27 / 0.42), but went unstable on faults in a simple closed-loop test against a grid equivalent.

**Closed-loop check.** The chosen model stayed stable in my own test against a weak synchronous-machine grid equivalent. I used grid reactances of 0.25–1.0 pu, starting powers P0 from 0.3 to 0.9, load steps, and faults as deep as about 0.2 pu voltage. At zero voltage its current is naturally limited to about 1.2 pu.

```json
{"params": {"R": 1.448891676301605, "X": -1.092013912752359, "kp": 0.022678946692091487, "ki": 0.01952362295678669, "kE": 72.96643525733127, "kpE": 0.2990235562253716, "mp": 0.058138218753021415, "TPf": 0.07892456383106679, "TQf": 0.16798948580337525, "kpsi": 34.23379787817611, "kppsi": 0.4584661765187037, "kqv": 0.013563675796962039, "w0": 376.99111843077515}, "defs": {"Er": "V0 + (R*P0 + X*Q0)/V0", "Ei": "(X*P0 - R*Q0)/V0", "E0": "sqrt(Er**2 + Ei**2)", "psi0": "atan2(Ei, Er)", "vq": "V*sin(theta - phi)", "wp": "kp*vq + xi", "eP": "P0 - wp/mp - Pm", "eQ": "Qm - Q0 + kqv*(Vm - V0)", "Em": "E0 + xE + kpE*eP", "a": "phi + psi0 + xpsi + kppsi*eQ - theta", "c": "Em*cos(a) - V", "sn": "Em*sin(a)", "z2": "R**2 + X**2", "Pout": "V*(R*c + X*sn)/z2", "Qout": "V*(X*c - R*sn)/z2"}, "states": {"phi": {"rhs": "w0*wp", "init": "theta0"}, "xi": {"rhs": "ki*vq", "init": "0"}, "xE": {"rhs": "kE*eP", "init": "0"}, "xpsi": {"rhs": "kpsi*eQ", "init": "0"}, "Pm": {"rhs": "(Pout - Pm)/TPf", "init": "P0"}, "Qm": {"rhs": "(Qout - Qm)/TQf", "init": "Q0"}, "Vm": {"rhs": "(V - Vm)/TQf", "init": "V0"}}, "outputs": {"P": "Pout", "Q": "Qout"}, "notes": "Empirical source-behind-impedance surrogate: PLL-derived frequency drives P droop (1/mp), E integrates P error, angle offset integrates Q error (with small V droop kqv). Fitted on train/, checked on val/ and in closed-loop Thevenin tests."}
```