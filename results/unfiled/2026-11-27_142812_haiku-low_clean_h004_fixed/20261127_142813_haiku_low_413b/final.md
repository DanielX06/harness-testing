I saved the linear baseline as `submission.json`. It is a data-fitted filter model, not a physical one. I did not try a physical candidate or look at the raw recordings in detail, so this is a safe submission rather than a tuned one.

**Model (linear filter form, from `tools/linear_baseline.py`)**

- Inputs are the deviations of the terminal voltage V, the angle theta (used as a washout relative to theta0), and the setpoint Vset, all relative to their operating-point values.
- Each input drives a bank of 9 first-order filters, with fixed time constants T0…T8 running from 5 ms to 10 s. The filter outputs are combined linearly.
- The outputs are P = P0 + Σ(filter-weighted V, theta and Vset terms) and Q = Q0 + the same structure for Q.
- All states start at zero, and P and Q equal P0 and Q0 at t = 0, so the model is at rest at any operating point.
- The file has 27 states and 67 parameters. Coefficients such as `P_aV`, `P_bV3` and `Q_bV3` are in `submission.json`. I did not write out every coefficient in this message.

**Scores (from the baseline run)**

- Open-loop replay on validation data: load op1 gives P 0.006 and Q 0.128; vref op2 gives P 0.042 and Q 0.172. Zero means perfect, and one means no better than constant P and Q.
- Frequency-response error against the device estimate: P/V 0.21, P/θ 0.22, Q/V 0.32, Q/θ 0.29, mean 0.26.
- Steady-state droop: dP/dω = −16.95 pu/pu against the device's −17.01. dQ/dV = −28.37 pu/pu, which I did not compare to a device value.
- Grid check: stable.
- `check_submission.py` passes on both validation files, with output mismatch at t = 0 of about 1e-15.

**Identification**

- The active-power droop is well identified: the model matches the device's estimated dP/dω closely.
- Active-power replay is good. The Q replay error is the weakest part of the fit, at 0.13 to 0.17.
- Reactive-power frequency response is the least accurate channel. I have not checked whether that reflects the voltage-loop structure or simply the linear filter basis.
- Because the model is not a physical one, its behaviour under held-out disturbances that differ in size or place from the training events is not guaranteed.

```json
{"note": "submission.json is the baseline linear filter model saved in the working directory. It contains 27 states, 67 params and 0 defs, and passes check_submission.py on both val files. The full JSON is too large to paste here, so it is not repeated in this message."}
```