# duet/bill-hearings-data

The rebuilt data for "Bills that did not become law", now with printed committee hearings (PLANS/duet-bill-hearings.md
on duet/bill-hearings), made on Dec 23, 2026 by `python scripts/build_bill_hearings.py --fetch` and
`python scripts/build_failed_bills.py --fetch --build`, from GovInfo's BILLSTATUS bulk data and its Congressional
Hearings (CHRG) MODS records (public domain). Each rec-<c> archive unpacks into data/raw/uscode/ (bills/rec/<c>/ and
bills/idx/<c>.js); bylaw.tar.gz holds bills/bylaw/. failed-bills.js is the matching docs/data/failed-bills.js (live,
with the hearing counts); hearings.jsonl.gz is the hearing cache for data/raw/chrg/.

On the PC, from the repo root (Git Bash), after duet/bill-hearings is merged and pulled:

    git fetch origin duet/bill-hearings-data
    git archive origin/duet/bill-hearings-data bills-data | tar -x
    rm -rf data/raw/uscode/bills
    for f in bills-data/*.tar.gz; do tar -xzf "$f" -C data/raw/uscode; done
    cp bills-data/failed-bills.js docs/data/failed-bills.js
    mkdir -p data/raw/chrg && gunzip -c bills-data/hearings.jsonl.gz > data/raw/chrg/hearings.jsonl
    rm -r bills-data
    python scripts/build_failed_bills.py --upload

Then check the preview, run `sh scripts/stamp.sh code`, commit docs/data/failed-bills.js and docs/index.html, push
(PLANS/duet-bill-hearings.md, PC steps). Delete this branch afterwards.
