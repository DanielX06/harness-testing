I submitted the linear baseline from `tools/linear_baseline.py` as `submission.json`. I did not fit a physical grid-forming model, so this is a black-box submission.

**Checks**
- Replay error on validation (0 is perfect, 1 is no better than constant P and Q): load recording P 0.006, Q 0.128; vref recording P 0.042, Q 0.172.
- Frequency-response error vs the device estimate: P/V 0.21, P/θ 0.22, Q/V 0.32, Q/θ 0.29, mean 0.26.
- Steady-state droop: dP/dω = −16.95 pu/pu (device estimate −17.01). dQ/dV = −28.37 pu/pu, which I did not compare against a reference value.
- Grid check against a simple source through 0.05–0.8 pu: stable.
- `check_submission.py` passes on both validation files. The model is at rest at t = 0 with zero residual.

**Equations**
Each channel is the operating point plus a sum of first-order filtered inputs. The inputs are V, θ and Vset. There are nine filters, with time constants T0…T8 = 0.005, 0.015, 0.04, 0.1, 0.25, 0.6, 1.5, 4, 10 s. Each filter state x_k satisfies dx_k/dt = (input − x_k)/T_k, starting at the operating-point value. The inputs are V, θ and Vset for filters k with the same structure as in the JSON.

P = P0 + P_aV·(V−V0) + P_aS·(Vset−V0) + Σ_k [P_bVk·(x_Vk−V0) + P_bTk·(θ−x_Tk) + P_bSk·(x_Sk−V0)]

Q = Q0 + Q_aV·(V−V0) + Q_aS·(Vset−V0) + Σ_k [Q_bVk·(x_Vk−V0) + Q_bTk·(θ−x_Tk) + Q_bSk·(x_Sk−V0)]

The coefficients are in `submission.json`. The largest are Q_bV7 ≈ −11.1, Q_bV8 ≈ −18.8 and Q_bS8 ≈ 16.0, which produce the steady-state dQ/dV. The Q coefficients on the slow filters (T6–T8) are large and nearly cancel, so the individual values are poorly identified. The P coefficients are small and carry the droop.

**Identification quality**
- P is reproduced well on validation (replay 0.006 and 0.042).
- Q is the weak channel (replay 0.13 and 0.17), and its frequency-response error is 0.29–0.32. This is the part the physical structures in the reference (VSM or droop with Q–V droop and voltage PI loop) would most likely improve, but I did not test them.
- The parameters have no physical meaning, so they should not be read as the device's gains or time constants.