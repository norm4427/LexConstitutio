# Data for duet/circuit-cert-score (PR "Circuit decisions likely to reach the Supreme Court")

`data/raw/circuits/certscore/text.jsonl.gz`: phrase signals read from 101,938 circuit opinions on the R2 mirror (Dec 20, 2026),
the cache `scripts/build_cert_score.py --text` writes. Optional: on the PC, gunzip it to `data/raw/circuits/certscore/text.jsonl`
so `build_cert_score.py --fit` can refit without reading the opinions again. Nothing here goes to R2. Delete this branch after.
