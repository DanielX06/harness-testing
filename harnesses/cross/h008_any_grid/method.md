HOW TO WORK
1. Read runs.json and dataset.json, then look at the data briefly: what moves after each event and on what time scales, and how P and Q relate to V, theta and the voltage setpoint.
2. Do not write your own simulator or optimizer loop: it is slow (120 s limit) and easy to get wrong. Use the fitting tool, which fits any model written in submission format on all recordings in seconds:
       python tools/fit_model.py --template droop > cand.json
       python tools/fit_model.py cand.json --fix w0
   It writes cand_fit.json (same structure, fitted params) and prints, for every train and val recording, the normalized error of P and Q (0 perfect, 1 = no better than a constant output, the scorer's scale) and a stability check. Its docstring explains the options (--fix, --eval, --files, --out, --maxfev, --all).
   The tool leaves recordings with a large voltage excursion (faults) out of the fit and marks them "(not fitted)". The linear replay cannot follow them, and fitting them distorts every other param. Keep that default: do not use --all, and do not judge candidates by the not-fitted recordings' errors.
3. Start from the template, fit it, and read the per-recording errors. Then revise the structure in cand.json (add or remove states, filters, a resistance, a feed-forward, a limiter) to fix what the errors show, and refit. Keep a candidate only if the mean val error goes down. Compare candidates by that number, not by intuition.
4. Do not bound params to the "normal ranges" of the generic models in system.md: the tool fits without bounds so the data decide. After fitting:
   - time constants (params named T... or tau...) are kept at or above the sample period by the tool; a value at the floor means not identified;
   - never submit a candidate the tool marks UNSTABLE;
   - a simpler candidate within about 0.02 of the best val error is preferred.
5. The tool replays the model's linearization. Limits and saturations (current limit, Emax, Q limits) only matter in large events such as faults; add them only if the fitted model is already good, and keep them inactive at the operating point.
6. Inits must put the model at rest at any operating point: take every setpoint from V0, theta0, P0, Q0, and use theta only relative to theta0 or to an angle state that starts at theta0. Init expressions cannot use defs; write them out. Names P, Q, E, I, S, N, O are reserved.
7. Copy the best fitted file to submission.json. Run python tools/check_submission.py submission.json val/<file>.csv on each validation file, fix anything it reports, and then submit. In your final message, say which params are well or poorly identified.
