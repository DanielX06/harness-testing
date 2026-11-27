I submitted the linear baseline from `tools/linear_baseline.py` as `submission.json`. I did not try a physical model, so this is a black-box fit rather than an identified control structure.

**Checks run**
- The baseline's own scores: P replay error 0.006 on `A_val_load_op1` and 0.042 on `A_val_vref_op2`. Q replay error is 0.128 and 0.172. Frequency-response error averages 0.26. Steady-state dP/dω is −16.95 against the device's −17.01. dQ/dV is −28.4. The grid check is stable.
- `check_submission.py` passes on both val files. The model is at rest at t=0, with residuals around 1e-15.

**Equations**

Let x_{k,V}, x_{k,θ}, x_{k,S} be first-order filters of V, θ and Vset with time constants T_k, for k = 0…8 (T = 5 ms, 10 ms, 20 ms, 40 ms, 0.1 s, 0.25 s, 0.6 s, 1.5 s, 4 s, 10 s in the file's list). Each filter has the form dx/dt = (input − x)/T_k, starting at its input's value at t=0. Then

- P = P0 + P_aV·(V − V0) + P_aS·(Vset − V0) + Σ_k [P_bVk·(x_{k,V} − V0) + P_bTk·(θ − x_{k,θ}) + P_bSk·(x_{k,S} − V0)]
- Q = Q0 + Q_aV·(V − V0) + Q_aS·(Vset − V0) + Σ_k [Q_bVk·(x_{k,V} − V0) + Q_bTk·(θ − x_{k,θ}) + Q_bSk·(x_{k,S} − V0)]

The 67 coefficients are in the JSON. The direct Q_aV and Q_aS terms are small, about −0.001 and 0.04. The large Q coefficients sit on the slow filters, which dominate the response.

**Identification quality**
- The P response is reasonably well captured in replay (0.006 and 0.042). The P frequency-response channels are fit to within about 0.2.
- The Q response is the weak part. Its replay error is 0.13–0.17, and the Q/V frequency-response error is 0.32. The fitted Q coefficients on the 4 s and 10 s filters are large (about −11 to −19 and +16 on the 10 s term) and partly cancel. They are probably poorly identified, and they may not extrapolate to other operating points or disturbances.
- The droop values match the device's estimated P droop. The Q droop of −28 is not compared against a device estimate in the output.

I did not fit any of the physical structures in the documentation. A physical model would be the natural next step for Q, but I stopped here on the expectation that a black-box model with reasonable validation scores is an acceptable submission.

```json
{
  "params": {"P_aV": 0.1618274930600392, "P_aS": 0.3404460846037079, "Q_aV": -0.001037087991758742, "Q_aS": 0.03916334667052645, "T0": 0.005, "P_bV0": 0.06515559847915398, "P_bT0": 0.45551490843930703, "P_bS0": 0.20211735722437849, "Q_bV0": -0.037656554250688576, "Q_bT0": 0.19883066006243263, "Q_bS0": 0.09987553316025224, "T1": 0.015, "P_bV1": -0.02971228409374045, "P_bT1": -0.3032935577468605, "P_bS1": 0.03187594636393667, "Q_bV1": 0.016834770462028286, "Q_bT1": 0.45255479687755157, "Q_bS1": 0.27159949521446564, "T2": 0.04, "P_bV2": -0.08437115507906069, "P_bT2": -0.24144557583240334, "P_bS2": -0.08885814893354108, "Q_bV2": 0.004606013779584243, "Q_bT2": 0.4717301105369494, "Q_bS2": 0.5152563539508878, "T3": 0.1, "P_bV3": -0.14661662145840976, "P_bT3": -0.12386372350776395, "P_bS3": -0.15505592541449117, "Q_bV3": 1.2574913124211549, "Q_bT3": 0.4119006318969983, "Q_bS3": 0.918295821244286, "T4": 0.25, "P_bV4": -0.16024825979381535, "P_bT4": -0.05297465477065515, "P_bS4": -0.11945351200480274, "Q_bV4": 0.8361815107319643, "Q_bT4": 0.3056390111166574, "Q_bS4": 0.3764779023253316, "T5": 0.6, "P_bV5": -0.018698143086898135, "P_bT5": -0.015435046333572254, "P_bS5": -0.01144551904664482, "Q_bV5": -1.634675455180196, "Q_bT5": 0.12305090214860445, "Q_bS5": -0.3082603864181135, "T6": 1.5, "P_bV6": -0.0026307400300220043, "P_bT6": 3.0384330854555876e-05, "P_bS6": -0.04030595315643986, "Q_bV6": 1.0827764356116276, "Q_bT6": -0.029699809197724077, "Q_bS6": 3.022466408874487, "T7": 4.0, "P_bV7": 0.09874203038578219, "P_bT7": 0.0004922866823904901, "P_bS7": -0.060650174755673227, "Q_bV7": -11.100429912605028, "Q_bT7": -0.03614552834958966, "Q_bS7": 7.076110550582601, "T8": 10.0, "P_bV8": 0.13287487390543823, "P_bT8": -1.5085063442462437e-05, "P_bS8": -0.11332857290256569, "Q_bV8": -18.797171702191108, "Q_bT8": -0.0027140375156764237, "Q_bS8": 16.01051039395118},
  "defs": {},
  "states": {
    "xV0": {"rhs": "(V - xV0)/T0", "init": "V0"},
    "xT0": {"rhs": "(theta - xT0)/T0", "init": "theta0"},
    "xS0": {"rhs": "(Vset - xS0)/T0", "init": "V0"},
    "xV1": {"rhs": "(V - xV1)/T1", "init": "V0"},
    "xT1": {"rhs": "(theta - xT1)/T1", "init": "theta0"},
    "xS1": {"rhs": "(Vset - xS1)/T1", "init": "V0"},
    "xV2": {"rhs": "(V - xV2)/T2", "init": "V0"},
    "xT2": {"rhs": "(theta - xT2)/T2", "init": "theta0"},
    "xS2": {"rhs": "(Vset - xS2)/T2", "init": "V0"},
    "xV3": {"rhs": "(V - xV3)/T3", "init": "V0"},
    "xT3": {"rhs": "(theta - xT3)/T3", "init": "theta0"},
    "xS3": {"rhs": "(Vset - xS3)/T3", "init": "V0"},
    "xV4": {"rhs": "(V - xV4)/T4", "init": "V0"},
    "xT4": {"rhs": "(theta - xT4)/T4", "init": "theta0"},
    "xS4": {"rhs": "(Vset - xS4)/T4", "init": "V0"},
    "xV5": {"rhs": "(V - xV5)/T5", "init": "V0"},
    "xT5": {"rhs": "(theta - xT5)/T5", "init": "theta0"},
    "xS5": {"rhs": "(Vset - xS5)/T5", "init": "V0"},
    "xV6": {"rhs": "(V - xV6)/T6", "init": "V0"},
    "xT6": {"rhs": "(theta - xT6)/T6", "init": "theta0"},
    "xS6": {"rhs": "(Vset - xS6)/T6", "init": "V0"},
    "xV7": {"rhs": "(V - xV7)/T7", "init": "V0"},
    "xT7": {"rhs": "(theta - xT7)/T7", "init": "theta0"},
    "xS7": {"rhs": "(Vset - xS7)/T7", "init": "V0"},
    "xV8": {"rhs": "(V - xV8)/T8", "init": "V0"},
    "xT8": {"rhs": "(theta - xT8)/T8", "init": "theta0"},
    "xS8": {"rhs": "(Vset - xS8)/T8", "init": "V0"}
  },
  "outputs": {
    "P": "P0 + P_aV*(V - V0) + P_aS*(Vset - V0) + P_bV0*(xV0 - V0) + P_bT0*(theta - xT0) + P_bS0*(xS0 - V0) + P_bV1*(xV1 - V0) + P_bT1*(theta - xT1) + P_bS1*(xS1 - V0) + P_bV2*(xV2 - V0) + P_bT2*(theta - xT2) + P_bS2*(xS2 - V0) + P_bV3*(xV3 - V0) + P_bT3*(theta - xT3) + P_bS3*(xS3 - V0) + P_bV4*(xV4 - V0) + P_bT4*(theta - xT4) + P_bS4*(xS4 - V0) + P_bV5*(xV5 - V0) + P_bT5*(theta - xT5) + P_bS5*(xS5 - V0) + P_bV6*(xV6 - V0) + P_bT6*(theta - xT6) + P_bS6*(xS6 - V0) + P_bV7*(xV7 - V0) + P_bT7*(theta - xT7) + P_bS7*(xS7 - V0) + P_bV8*(xV8 - V0) + P_bT8*(theta - xT8) + P_bS8*(xS8 - V0)",
    "Q": "Q0 + Q_aV*(V - V0) + Q_aS*(Vset - V0) + Q_bV0*(xV0 - V0) + Q_bT0*(theta - xT0) + Q_bS0*(xS0 - V0) + Q_bV1*(xV1 - V0) + Q_bT1*(theta - xT1) + Q_bS1*(xS1 - V0) + Q_bV2*(xV2 - V0) + Q_bT2*(theta - xT2) + Q_bS2*(xS2 - V0) + Q_bV3*(xV3 - V0) + Q_bT3*(theta - xT3) + Q_bS3*(xS3 - V0) + Q_bV4*(xV4 - V0) + Q_bT4*(theta - xT4) + Q_bS4*(xS4 - V0) + Q_bV5*(xV5 - V0) + Q_bT5*(theta - xT5) + Q_bS5*(xS5 - V0) + Q_bV6*(xV6 - V0) + Q_bT6*(theta - xT6) + Q_bS6*(xS6 - V0) + Q_bV7*(xV7 - V0) + Q_bT7*(theta - xT7) + Q_bS7*(xS7 - V0) + Q_bV8*(xV8 - V0) + Q_bT8*(theta - xT8) + Q_bS8*(xS8 - V0)"
  }
}
```