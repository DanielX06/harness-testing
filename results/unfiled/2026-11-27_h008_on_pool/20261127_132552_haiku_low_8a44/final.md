I saved a submission, but it is a rough model. Its mean validation error is 0.345 on the scorer's scale, and I could not complete the refit I wanted.

**What I submitted:** the WECC-style droop structure, fitted without bounds on the training recordings (`submission.json`, from `droop_fit.json`). It passes the checker on both validation files: it is at rest at t = 0 and its outputs match P0 and Q0.

**Model equations**
- Internal angle: `d(delta)/dt = w0*mp*(P0 - Pm)`, so the angle follows active-power droop.
- Internal voltage: `Ei = xv + kpv*(Vcmd - Vm) + kff*(Vset - V0)`, with `Vcmd = Vset + mq*(Q0 - Qm)`, `d(xv)/dt = kiv*(Vcmd - Vm)`, and `kpv ≈ 0`.
- Coupling: Re ≈ 0 and XL = 2.09 pu, with `P = V*XL*Ei*sin(delta - theta)/XL²` and `Q = V*(XL*Ei*cos(delta - theta) - V)/XL²`.
- Filters: Pm and Qm are first-order lags with TPf ≈ 0.001 s (at the floor, so not identified) and TQf effectively infinite, so Qm is inert. Vm has TVf ≈ 0.095 s.
- Parameters: mp = 0.068, mq = 0.0024, kiv = 1.70, kff = 2.18.

**Identification**
- The active-power droop mp and the voltage integrator kiv are the most clearly determined. Q responds almost one-for-one to a setpoint step, which is what the feed-forward kff captures.
- XL = 2.09 pu is far outside the documented 0.05–0.25 range. It is probably absorbing the stiffness of the real device's voltage path, not a physical reactance, so the fitted coupling should not be read as a real impedance.
- mq is near zero, so the Q-V droop is effectively absent in this fit. That is a suspect result and may contribute to the poor Q errors.
- TPf and TQf are not identified.

**Errors:** P is 0.13–0.21 on validation and Q is 0.37–0.68. Q is the weak channel, and the model is the main thing to improve.

**What I did not finish:** I tried a second start point with XL = 0.15 pu, Re = 0, a lower voltage-loop gain and a feed-forward initial guess. Its fit exceeded the 120 s tool limit, and a background run was killed when the call returned. I did not get a result from it, so it is not in the submission.