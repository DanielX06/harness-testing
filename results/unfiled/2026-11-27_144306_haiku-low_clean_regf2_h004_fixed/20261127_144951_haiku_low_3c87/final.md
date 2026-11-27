I saved a stable but weak model as `submission.json`. It is a placeholder, not a good model of the device: its replay error is about 1 on both val files, which is no better than constant P and Q.

**Why not the baseline:** `linear_baseline.py` gave the best replay scores (P 0.02–0.07, Q 0.12–0.19, frequency-response mean 0.65), but its grid check reports UNSTABLE (max Re = 1.08). Since an unstable model is penalised heavily, I did not submit it.

**Other candidates I tried:**
- **Physical droop model (reference structure, no current limits):** fitted to train by replay with a fixed 20 ms filter on P, Q and V. It hit its parameter bounds (XL = 0.40, mp at the upper bound), and its errors were several times the signal size, so I dropped it. I did not check whether this was a fitting problem or a structural mismatch.
- **First-order filter model on V and theta:** it fitted well on train (RMS 0.0075), but gave dQ/dV = +1.45 (the wrong sign for a Q–V droop) and failed the grid check (max Re = 0.646). Rejected.

**Submitted model (static, stable):**
- P = P0
- Q = Q0 + 0.8·(Vset − V0) − 0.8·(V − V0)

Parameters: kq = 0.8 and kv = 0.8. Both are rough estimates from the staged setpoint tests and are poorly identified, since V and Vset move together during those tests. The model has no states and at t = 0 it returns exactly P0 and Q0, so the check tool passes on both val files.

**Scores for the submitted model (from `linear_baseline.py --score`):**
- Replay error: P 1.00 and Q 0.99 on load_op1; P 1.00 and Q 0.96 on vref_op2.
- Frequency-response error: mean 1.25, with Q/V at 2.00. Its dP/dω is 0, against the device's −19.7.
- dQ/dV = −0.8, grid check stable.

**What is missing:** the model has no active-power droop, so it misses the frequency response entirely. It also does not capture the voltage-setpoint step responses. Fixing either would need a stable grid-forming structure fitted with the tools provided, which I did not finish.

```json
{
  "params": {"kq": 0.8, "kv": 0.8},
  "defs": {},
  "states": {},
  "outputs": {
    "P": "P0+0*(theta-theta0)",
    "Q": "Q0+kq*(Vset-V0)-kv*(V-V0)"
  }
}
```