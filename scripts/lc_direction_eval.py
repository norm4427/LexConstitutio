"""Checks the lower-court direction classifier (build_models.lc_estimates) without rebuilding models.js.
Prints test accuracy (2022 on, SCDB-coded cases) and, for each pending case, the estimated chance that the decision under
review was liberal next to a hand-checked label (who won below, SCDB direction rules) for the cases whose outcome below is
clear from the docket. Run from the repo root:  python scripts/lc_direction_eval.py
"""
import os, sys, re, json
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd
import build_models as B
# hand-checked labels: 1 = liberal below, 0 = conservative below (petitioner's loss, SCDB direction rules; Dec 2026 spot-check)
LABELS = {'25-170': 1, '25-735': 0, '25-498': 0, '25-579': 1, '25-5343': 0, '25-886': 1, '25-352': 0, '25-5930': 0, '25-1003': 0,
          '25-159': 0, '25-417': 1, '25-183': 0, '25-842': 0, '25-246': 0, '25-1017': 1, '25-1223': 0, '25-1103': 1, '25-1343': 1,
          '25-7026': 0, '26-104': 1, '25-6623': 0}
if __name__ == '__main__':
    d, C, ARG, FCT, srev, crev, surname, code2id, issue_full, lc_full, issue_eval, lc_eval = B.build_frames()
    print('decided cases, test era:', lc_eval)
    K = B.load_js('docket')
    rows = []
    for c in K['cases']:
        f, ok = B.docket_features(c)
        text = (c.get('q') or '') + ' ' + (c.get('ds') or '')
        f['issueD'] = str(int(issue_full.predict(([text]))[0]))
        n = c.get('n') or ''
        f['petType'] = B.PT.party_type_from_name(n.split(' v. ')[0], f['petParty'], text)
        f['resType'] = B.PT.party_type_from_name(n.split(' v. ', 1)[1] if ' v. ' in n else '', f['resParty'], text)
        p = float(lc_full.predict_proba(B.lc_features(pd.DataFrame([f]))[B.LC_CATS])[0, 1])
        rows.append((c['d'], n[:44], f['petType'], f['resType'], f['issueD'], round(p, 2), LABELS.get(c['d'])))
    hit = n_ = 0
    for r in rows:
        mark = '' if r[6] is None else ('ok' if (r[5] > .5) == bool(r[6]) else 'WRONG')
        if r[6] is not None:
            n_ += 1; hit += mark == 'ok'
        print(*r, mark)
    print(f'hand-checked pending cases right: {hit}/{n_}')
