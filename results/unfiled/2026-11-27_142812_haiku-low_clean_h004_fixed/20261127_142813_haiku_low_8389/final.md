I saved the baseline as `submission.json` and it passes the at-rest check on both validation files. I did not try a physical candidate, so this is the linear baseline, not a model of the unit's control structure.

**Submitted model (linear filter form, from `tools/linear_baseline.py`)**

- P = P0 + Σᵢ aᵢ·xVᵢ + Σᵢ bᵢ·xTᵢ + Σᵢ cᵢ·xSᵢ, where the three state families are first-order low-pass filters of the inputs at fixed time constants from 5 ms to 10 s. Each is driven as follows:
  - xVᵢ' = (V − xVᵢ)/τᵢ, with V − V0 entering the output.
  - xTᵢ' = (θ − xTᵢ)/τᵢ, with θ − θ0 entering the output as a washout.
  - xSᵢ' = (Vset − xSᵢ)/τᵢ, with Vset − V0 entering the output.
- Q has the same structure with its own coefficients.
- All states start at rest at t = 0, so P = P0 and Q = Q0 at the operating point.
- The coefficients are in `submission.json`: 27 states and 67 parameters in total.

**Scores printed by the tools**

- Open-loop replay error on val/: P 0.006 and Q 0.128 on the load recording; P 0.042 and Q 0.172 on the voltage-reference recording.
- Frequency-response error: P/V 0.21, P/θ 0.22, Q/V 0.32, Q/θ 0.29, mean 0.26.
- Steady-state droop: dP/dω = −16.95 pu/pu against the device estimate of −17.01, which is well matched. dQ/dV = −28.37 pu/pu.
- Grid check: stable.

**Identification assessment**

- Active power is well identified: its replay error is small and the droop matches the device estimate.
- Reactive power is the weak channel. Its replay error is about 0.13 to 0.17 and its Q/V and Q/θ frequency-response errors are 0.29 to 0.32. A linear filter bank does not capture the voltage-loop and Q-limiter nonlinearity, so this is where a physical model would most likely help.
- The dQ/dV value of −28 pu/pu is a fitted number, not checked against a device estimate. I did not verify it.