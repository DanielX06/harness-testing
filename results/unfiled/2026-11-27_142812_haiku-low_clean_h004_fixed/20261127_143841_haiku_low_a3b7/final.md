I submitted the linear baseline without trying a physical model, so the submitted model is a black-box fit rather than an identified control structure.

**Submitted model (`submission.json`, copied from `baseline_submission.json`)**

P and Q are the operating-point values plus a sum of linear filtered responses to V, theta and Vset:

- Nine filter states at fixed time constants T = 0.005, 0.015, 0.04, 0.1, 0.25, 0.6, 1.5, 4, 10 s. Each one is a first-order lag of V (`xV`), of theta (`xT`) and of Vset (`xS`), all starting at rest.
- P = P0 + P_aV·(V−V0) + P_aS·(Vset−V0) + Σₖ [P_bVk·(xVk−V0) + P_bTk·(theta−xTk) + P_bSk·(xSk−V0)]
- Q = Q0 + Q_aV·(V−V0) + Q_aS·(Vset−V0) + Σₖ [Q_bVk·(xVk−V0) + Q_bTk·(theta−xTk) + Q_bSk·(xSk−V0)]
- Coefficients are in `params` (67 in total). Direct terms: P_aV = 0.16, P_aS = 0.34, Q_aV ≈ 0, Q_aS = 0.04. The slow Q-voltage terms at the longest time constants are large and partly cancel (Q_bV7 ≈ −11.1, Q_bV8 ≈ −18.8, Q_bS8 ≈ 16.0). Those coefficients should be treated as a fit, not as physical gains.

**Scores reported by the tools**

- Open-loop replay error on val/: `A_val_load_op1` P 0.006, Q 0.128; `A_val_vref_op2` P 0.042, Q 0.172.
- Frequency-response error: mean 0.26 (P/V 0.21, P/θ 0.22, Q/V 0.32, Q/θ 0.29).
- Steady-state droop: dP/dω = −16.95 pu/pu against the device estimate of −17.01. dQ/dV = −28.37 pu/pu, which I did not check against a device estimate.
- Grid check against a simple source through 0.05–0.8 pu: stable.
- `check_submission.py` passes on both validation files, with the model at rest at t = 0 (mismatch about 1e-15).

**Identification quality**

- Well identified: the active-power droop. Its steady-state value matches the device estimate closely, and the P replay error is small on both validation files.
- Moderately identified: the active-power response to voltage and angle, and the reactive response in the mid-frequency band. These are where the frequency-response errors of about 0.2–0.3 sit.
- Poorly identified: the reactive-power response at low frequency, which depends on a few large opposing slow coefficients. The Q replay error of 0.13–0.17 is the weakest part of the model, and the dQ/dV value is not checked against the device.
- I did not fit any physical candidate (droop or VSM structure from the reference section). Its gains could not be checked against the data this session, so the baseline remains the submitted model.