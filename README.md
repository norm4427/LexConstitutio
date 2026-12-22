# duet/failed-bills-data

The built data for "Bills that did not become law" (PLANS/duet-failed-bills.md on main), made by
`python scripts/build_failed_bills.py --build` on Dec 22, 2026 from GovInfo's BILLSTATUS bulk data (public domain).
Each archive unpacks into data/raw/uscode/ (bills/rec/<congress>/, bills/idx/<congress>.js, bills/bylaw/).

On the PC, from the repo root (Git Bash):

    git fetch origin duet/failed-bills-data
    git archive origin/duet/failed-bills-data bills-data | tar -x
    for f in bills-data/*.tar.gz; do tar -xzf "$f" -C data/raw/uscode; done
    rm -r bills-data
    python scripts/build_failed_bills.py --upload

Then check the preview, run `sh scripts/stamp.sh code`, commit and push (PLANS/duet-failed-bills.md, PC steps).
Delete this branch afterwards.
