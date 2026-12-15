---
name: lex-prediction-model
description: "Lex Constitutio vote/split prediction model: how to run builds, dev tools, text-features work status (Dec 2026)"
metadata:
  node_type: memory
  type: project
  originSessionId: c7682ec6-4b70-41cc-b6a3-289e1200a48a
  modified: 2026-12-11T21:01:01.305Z
---

- build_models.py needs **Python310** (`%LOCALAPPDATA%\Programs\Python\Python310\python.exe`): Python312 has no pandas/sklearn. A full build takes ~25 min.
- Dev runs that never write models.js: `scripts/models_dump.py [--val-from 2010]` -> data/raw/models_dev/. `scripts/unanimity_model.py` (case-level P(unanimous), rolling origin from OT2006) and `scripts/unanimity_eval.py [npz]` (adoption test in the split step, paired bootstrap).
- Dec 11 2026: text-features plan (PLANS/prediction-text-features.md) got Jack's go. First result: oral-argument division features (spread, ideological alignment of questioning) drive unanimity; text flags/TF-IDF add little. "u only" kappa beat the shipped split model on unanimity Brier (CI excludes 0) but split log-lik CI just touched 0.
- Ownership: lc_estimates / lower-court direction (incl. plan item 11a local label) belongs to the "Improve lower-court direction guesses" thread; the unanimity/kappa hook belongs to the text-features thread. One combined models.js rebuild once both are in.
- Coordinator says vote-split forecasts are "on hold" per Jack (not found in repo docs); confirm with Jack before shipping a visible split change. [[usage-stewardship]]
