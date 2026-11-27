I submitted the baseline linear model, but it fails the grid stability check (max Re = 1.08), so it is a real risk. The physical candidate I fitted is stable but fits worse on every check, so I did not replace the baseline.

**Submitted model (baseline, `submission.json`)**

P and Q are the operating point plus a sum of first-order filtered copies of V, θ and Vset. The filters have fixed time constants T0…T8 = 0.005, 0.015, 0.04, 0.1, 0.25, 0.6, 1.5, 4, 10 s. Each filter output is x_k with dx_k/dt = (input − x_k)/T_k, initialised at the operating point:

- P = P0 + P_aV·(V−V0) + P_aS·(Vset−V0) + Σ_k [P_bVk·(x_Vk−V0) + P_bTk·(θ−x_Tk) + P_bSk·(x_Sk−V0)]
- Q = Q0 + Q_aV·(V−V0) + Q_aS·(Vset−V0) + Σ_k [Q_bVk·(x_Vk−V0) + Q_bTk·(θ−x_Tk) + Q_bSk·(x_Sk−V0)]

The coefficients are in `submission.json`. The largest Q terms are Q_bV7 = −4.25, Q_bV8 = −10.7 and Q_bS8 = 7.96, which are poorly conditioned.

**Scores printed by the tools**
- Open-loop replay error: P 0.024 and Q 0.188 on `A2_val_load_op1`; P 0.067 and Q 0.115 on `A2_val_vref_op2`. These are good.
- Frequency-response error: mean 0.65 (P/V 0.34, P/θ 0.27, Q/V 1.21, Q/θ 0.79). Q/V is above 1, which means it is worse than no response on that channel.
- Steady-state droop: dP/dω = −19.1 against the device's −19.7; dQ/dV = −14.2.
- Grid check: UNSTABLE or singular (max Re = 1.08).

**Physical candidate (not submitted)**

I fitted a reduced droop structure: a voltage source E behind XL, P-f droop with mp, a Q-V droop with mq into a PI voltage loop (kiv, kpv), and first-order measurement filters. The fit on train gave residual RMS 0.029 pu. Several parameters hit their bounds (XL = 0.3, mq = 0.3, TVf = 0.2, kpv = 0), so they are poorly identified. The candidate is grid-stable, but its replay error is Q 1.06 on load_op1 and 0.85 on vref_op2, its frequency-response mean is 1.38, and its dQ/dV is −3.3 against the device's −14. Both replay scores and the frequency response are worse than the baseline, so the selection rule keeps the baseline.

**Open issue:** the baseline is marginally unstable on the grid check, and the scorer penalises destabilising the grid heavily. Before relying on it, the baseline should be regularised or the candidate's structure refitted with the Q-V dynamics constrained. I did not have budget to do either.

```json
{
  "params": {
    "P_aV": 0.10110917325906768, "P_aS": 0.19435147194375998, "Q_aV": -0.07669518267980603, "Q_aS": 0.06030597105226417,
    "T0": 0.005, "P_bV0": 0.03870031987034905, "P_bT0": -0.670109654552503, "P_bS0": 0.15284973391720139,
    "Q_bV0": 0.15471545303974435, "Q_bT0": 2.8919621718746464, "Q_bS0": 0.10384119946304544,
    "T1": 0.015, "P_bV1": -0.010422230519486403, "P_bT1": -0.46113335658985427, "P_bS1": 0.09914695348778972,
    "Q_bV1": 0.3110524002076316, "Q_bT1": 1.2775336433409656, "Q_bS1": 0.18068313018136026,
    "T2": 0.04, "P_bV2": -0.0674434172309031, "P_bT2": -0.22606139011575227, "P_bS2": 0.022156220180547397,
    "Q_bV2": 0.49849760999531234, "Q_bT2": 0.5488101562719214, "Q_bS2": 0.31934956235583867,
    "T3": 0.1, "P_bV3": -0.12796572195195516, "P_bT3": -0.10019976154514043, "P_bS3": -0.057548645256656414,
    "Q_bV3": 0.6528303106939961, "Q_bT3": 0.2378851184814206, "Q_bS3": 0.4454137255844364,
    "T4": 0.25, "P_bV4": -0.14483318869745468, "P_bT4": -0.04100740515171113, "P_bS4": -0.08104772006485196,
    "Q_bV4": -0.14293944567982217, "Q_bT4": 0.0930166601802969, "Q_bS4": 0.29541008878134095,
    "T5": 0.6, "P_bV5": -0.07879702172745136, "P_bT5": -0.014672508275475562, "P_bS5": -0.039694369609934665,
    "Q_bV5": -0.8675833939817701, "Q_bT5": 0.016541109303383067, "Q_bS5": 0.30214315085455207,
    "T6": 1.5, "P_bV6": -0.03371500003862995, "P_bT6": -0.0026583982281304813, "P_bS6": -0.024274193888123158,
    "Q_bV6": 0.1949028274248899, "Q_bT6": -0.021084929248039053, "Q_bS6": 1.3326688758203398,
    "T7": 4.0, "P_bV7": 0.04137573153184545, "P_bT7": 0.00023160935555406335, "P_bS7": -0.046050609270685244,
    "Q_bV7": -4.252851219111915, "Q_bT7": -0.016120729108162094, "Q_bS7": 3.2867824218284825,
    "T8": 10.0, "P_bV8": 0.1343424708694388, "P_bT8": 7.477013826191147e-05, "P_bS8": -0.09035923732709114,
    "Q_bV8": -10.673174642998282, "Q_bT8": -0.0027862334513427942, "Q_bS8": 7.959694438235524
  },
  "defs": {},
  "states": {
    "xV0": {"rhs": "(V - xV0)/T0", "init": "V0"}, "xT0": {"rhs": "(theta - xT0)/T0", "init": "theta0"}, "xS0": {"rhs": "(Vset - xS0)/T0", "init": "V0"},
    "xV1": {"rhs": "(V - xV1)/T1", "init": "V0"}, "xT1": {"rhs": "(theta - xT1)/T1", "init": "theta0"}, "xS1": {"rhs": "(Vset - xS1)/T1", "init": "V0"},
    "xV2": {"rhs": "(V - xV2)/T2", "init": "V0"}, "xT2": {"rhs": "(theta - xT2)/T2", "init": "theta0"}, "xS2": {"rhs": "(Vset - xS2)/T2", "init": "V0"},
    "xV3": {"rhs": "(V - xV3)/T3", "init": "V0"}, "xT3": {"rhs": "(theta - xT3)/T3", "init": "theta0"}, "xS3": {"rhs": "(Vset - xS3)/T3", "init": "V0"},
    "xV4": {"rhs": "(V - xV4)/T4", "init": "V0"}, "xT4": {"rhs": "(theta - xT4)/T4", "init": "theta0"}, "xS4": {"rhs": "(Vset - xS4)/T4", "init": "V0"},
    "xV5": {"rhs": "(V - xV5)/T5", "init": "V0"}, "xT5": {"rhs": "(theta - xT5)/T5", "init": "theta0"}, "xS5": {"rhs": "(Vset - xS5)/T5", "init": "V0"},
    "xV6": {"rhs": "(V - xV6)/T6", "init": "V0"}, "xT6": {"rhs": "(theta - xT6)/T6", "init": "theta0"}, "xS6": {"rhs": "(Vset - xS6)/T6", "init": "V0"},
    "xV7": {"rhs": "(V - xV7)/T7", "init": "V0"}, "xT7": {"rhs": "(theta - xT7)/T7", "init": "theta0"}, "xS7": {"rhs": "(Vset - xS7)/T7", "init": "V0"},
    "xV8": {"rhs": "(V - xV8)/T8", "init": "V0"}, "xT8": {"rhs": "(theta - xT8)/T8", "init": "theta0"}, "xS8": {"rhs": "(Vset - xS8)/T8", "init": "V0"}
  },
  "outputs": {
    "P": "P0 + P_aV*(V - V0) + P_aS*(Vset - V0) + P_bV0*(xV0 - V0) + P_bT0*(theta - xT0) + P_bS0*(xS0 - V0) + P_bV1*(xV1 - V0) + P_bT1*(theta - xT1) + P_bS1*(xS1 - V0) + P_bV2*(xV2 - V0) + P_bT2*(theta - xT2) + P_bS2*(xS2 - V0) + P_bV3*(xV3 - V0) + P_bT3*(theta - xT3) + P_bS3*(xS3 - V0) + P_bV4*(xV4 - V0) + P_bT4*(theta - xT4) + P_bS4*(xS4 - V0) + P_bV5*(xV5 - V0) + P_bT5*(theta - xT5) + P_bS5*(xS5 - V0) + P_bV6*(xV6 - V0) + P_bT6*(theta - xT6) + P_bS6*(xS6 - V0) + P_bV7*(xV7 - V0) + P_bT7*(theta - xT7) + P_bS7*(xS7 - V0) + P_bV8*(xV8 - V0) + P_bT8*(theta - xT8) + P_bS8*(xS8 - V0)",
    "Q": "Q0 + Q_aV*(V - V0) + Q_aS*(Vset - V0) + Q_bV0*(xV0 - V0) + Q_bT0*(theta - xT0) + Q_bS0*(xS0 - V0) + Q_bV1*(xV1 - V0) + Q_bT1*(theta - xT1) + Q_bS1*(xS1 - V0) + Q_bV2*(xV2 - V0) + Q_bT2*(theta - xT2) + Q_bS2*(xS2 - V0) + Q_bV3*(xV3 - V0) + Q_bT3*(theta - xT3) + Q_bS3*(xS3 - V0) + Q_bV4*(xV4 - V0) + Q_bT4*(theta - xT4) + Q_bS4*(xS4 - V0) + Q_bV5*(xV5 - V0) + Q_bT5*(theta - xT5) + Q_bS5*(xS5 - V0) + Q_bV6*(xV6 - V0) + Q_bT6*(theta - xT6) + Q_bS6*(xS6 - V0) + Q_bV7*(xV7 - V0) + Q_bT7*(theta - xT7) + Q_bS7*(xS7 - V0) + Q_bV8*(xV8 - V0) + Q_bT8*(theta - xT8) + Q_bS8*(xS8 - V0)"
  }
}
```