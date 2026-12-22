"""Build docs/data/issues.js: the "Legal issues" chips on case pages (a free analogue of headnote topics).

Source: Supreme Court Database (Spaeth et al.), variables `issue` (about 280 detailed issue codes) and `issueArea` (14 broad
areas), labels from the SCDB codebook cached in data/raw/scdb/codebook/. SCDB codes one issue per case.
Output: window.ISSUES = {src, a: {area code: label}, i: {issue code: label}, c: {site case id: [issueArea, issue]}}
Run from the repo root:  python scripts/build_issues.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import scdb_lib as L


def main():
    frames = [pd.read_csv(L.path(p), encoding='latin-1', low_memory=False) for p in L.CSV]
    d = pd.concat(frames, ignore_index=True)
    ids = L.site_ids(d)
    first = d.drop_duplicates('caseId')
    iss, area = L.codebook('issue'), L.codebook('issueArea')
    if not iss:   # the codebook isn't cached here (cloud): the labels already published
        old = L.load_js('issues')
        iss, area = old['i'], old['a']
    out, used, usedA = {}, set(), set()
    for r in first.itertuples():
        sid = ids.get(r.caseId)
        if not sid or r.issue != r.issue or r.issueArea != r.issueArea:
            continue
        i, a = int(r.issue), int(r.issueArea)
        if str(i) not in iss or str(a) not in area:
            continue
        out[sid] = [a, i]
        used.add(i)
        usedA.add(a)
    data = {'src': L.SRC, 'a': {str(a): area[str(a)] for a in sorted(usedA)}, 'i': {str(i): iss[str(i)] for i in sorted(used)}, 'c': out}
    n = L.write_js('issues', 'ISSUES', data)
    print(f'{len(out)} cases with an issue code, {len(used)} issues, {len(usedA)} areas, {n} bytes')


if __name__ == '__main__':
    main()
