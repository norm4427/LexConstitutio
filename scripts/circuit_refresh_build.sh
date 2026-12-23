#!/bin/sh
# The build half of .github/workflows/circuit-refresh.yml: adds the opinions in data/raw/circuits/daily/entries.json to the published
# index, then the header search, the page versions and the Supreme Court review scores that depend on it. The workflow runs it
# again from a fresh copy of main when a push is refused, so it must only write files git tracks.
set -e
python -u scripts/build_circuits.py --merge-daily
python -u scripts/link_panels.py                    # the new opinions' judges, then the judge pages
python -u scripts/build_circuit_judges.py --counts
if [ -n "$(git status --porcelain -- docs/data/circuit-index docs/data/circuits.js docs/data/circuit-sc-cites.js)" ]; then
  python -u scripts/build_search_v2.py
  python -u scripts/build_circuit_sc.py
fi
# rescore #/circuits/watchlist with the model in docs/data/cert-score.js (the fit runs on the PC)
python -u scripts/build_cert_score.py --score || { echo "cert score skipped"; git checkout -q -- docs/data/cert-score.js; }
if [ -n "$(git status --porcelain -- docs/data)" ]; then
  sh scripts/stamp.sh
  python scripts/fix_text.py
fi
