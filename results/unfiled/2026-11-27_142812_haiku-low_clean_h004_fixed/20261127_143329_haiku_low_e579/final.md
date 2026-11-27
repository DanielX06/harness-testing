I submitted the linear baseline from `tools/linear_baseline.py` as `submission.json`. I did not try a physical candidate (the WECC-style droop or virtual-synchronous-machine structures), so this is the safe option rather than an identified model of the inverter.

**Model form**

The device is a linear filter on the deviations from the operating point. Let x_V, x_θ, x_S be the states of a bank of first-order filters on V − V0, θ − θ0 and Vset − V0 at nine fixed time constants from 5 ms to 10 s (T0 to T8). Then:

- P = P0 + Σ_k [ P_aV,k·(filtered V) + P_bV,k·(V−V0) ] + Σ_k [ P_bθ,k·(filtered θ) + … ] + Σ_k [ P_bS,k·(filtered Vset) ]
- Q = Q0 + the analogous sums with Q coefficients

Every state starts at zero, so P = P0 and Q = Q0 at t = 0. The outputs are linear in the states, so the model is at rest at any operating point. The file has 27 states and 67 parameters, all listed in `submission.json`. The coefficient values are in that file and are not reproduced here.

**What the scores say**

- Open-loop replay error on val/: P 0.006 and Q 0.128 for the load recording; P 0.042 and Q 0.172 for the voltage-reference recording. Q is the weaker channel.
- Frequency-response error against the device estimate: P/V 0.21, P/θ 0.22, Q/V 0.32, Q/θ 0.29, mean 0.26. The Q channels are the least accurate.
- Steady-state droop: dP/dω = −16.95 pu/pu against the device estimate of −17.01, which is very close. dQ/dV = −28.37 pu/pu, which I did not compare against a reference value.
- Grid check: stable against a simple source through 0.05–0.8 pu of impedance.
- `check_submission.py` passes on both validation files, with the model at rest at t = 0 (output mismatch about 1e-15).

**Identification quality**

- The active-power response and its droop are well identified. The P replay error is small and the droop matches the device estimate.
- The reactive-power response is poorly identified. Its replay error is about 0.13–0.17 and its frequency-response error about 0.3. The fitted Q coefficients on the slowest filters are large and partly cancel (for example Q_bV8 ≈ −18.8 and Q_bS8 ≈ 16.0), which suggests overfitting to the staged tests rather than a clean physical structure.
- The fit is on a ten-bus network with a constant-impedance load, so the model reflects the device as seen through this grid at these three operating points. It may not transfer well to a different operating point or to disturbances of different type or size.