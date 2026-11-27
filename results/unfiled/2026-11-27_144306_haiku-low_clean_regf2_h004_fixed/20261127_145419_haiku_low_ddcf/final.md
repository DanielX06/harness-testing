I saved a stable but simple model as `submission.json`. It is not better than the baseline on replay. I chose it over the baseline because the baseline fails the grid stability check (max Re = 1.08), and a destabilizing model is penalized heavily.

**Model (equations):**
- State: `xw' = (theta − xw)/TW`, with `xw(0) = theta0`.
- Filtered frequency: `dth = (theta − xw)/TW`, which approximates dθ/dt (the device's frequency deviation in rad/s).
- Active power: `P = P0 − Kw·dth`
- Reactive power: `Q = Q0 − (V − Vset)/mq`

**Parameters:**
- `Kw = 0.0523` (≈ 19.7 / 376.99): set from the device's estimated dP/dω of −19.72 pu/pu. This matches the estimate by construction, so it is not independently identified.
- `TW = 0.05 s`: a fixed washout constant, not fitted.
- `mq = 0.0704`: set from dQ/dV = −14.2 pu/pu, which is the baseline's fitted value. Not separately identified.

**Scores from the tool:**
- Open-loop replay error, val load_op1: P 0.030, Q 2.918. The Q error is far worse than the baseline's 0.188.
- Open-loop replay error, val vref_op2: P 0.126, Q 0.917. Again worse than the baseline (P 0.067, Q 0.115).
- Frequency-response error: mean 1.14 (P/V 1.00, P/θ 0.56, Q/V 2.00, Q/θ 1.00). This is worse than the baseline's mean of 0.65, and the Q/V channel is above 1, meaning it is worse than no response.
- Steady-state droops match the device estimates by construction.
- Grid check: stable.
- `check_submission.py` passes on both val files, with zero residual at rest.

**What this means:** The static Q-V droop does not capture the device's reactive dynamics, which is why Q replay and Q frequency response are poor. The P droop is well matched to the steady-state estimate, but the dynamic P response is not validated. I did not fit a physical grid-forming structure (the droop or VSM models from the reference), so the device's voltage loop, filters and limits are unidentified. Fitting one of those structures to the vref and fault recordings is the next step, and it could recover the Q dynamics while staying stable.

```json
{
  "params": {"Kw": 0.0523, "TW": 0.05, "mq": 0.0704},
  "defs": {"dth": "(theta-xw)/TW"},
  "states": {"xw": {"rhs": "(theta-xw)/TW", "init": "theta0"}},
  "outputs": {"P": "P0-Kw*dth", "Q": "Q0-(V-Vset)/mq"}
}
```