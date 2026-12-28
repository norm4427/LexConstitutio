"""Build docs/data/issues.js: the "Legal issues" chips on case pages (a free analogue of headnote topics).

Source: Supreme Court Database (Spaeth et al.), variables `issue` (about 280 detailed issue codes) and `issueArea` (14 broad
areas), labels from the SCDB codebook cached in data/raw/scdb/codebook/. SCDB codes one issue per case.
The codebook's labels carry notes for the people coding cases ("... Note: ...", "(cf. state tax)"); issue_names.py takes those
out of the name, and the issue page shows them in small text under it.
Output: window.ISSUES = {src, a: {area code: label}, i: {issue code: name}, n: {issue code: note, where there is one},
                         c: {site case id: [issueArea, issue]}}
Run from the repo root:  python scripts/build_issues.py
                         python scripts/build_issues.py --labels   # only split the labels already published (no SCDB files needed)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import scdb_lib as L
from issue_names import split_labels


def relabel():
    d = L.load_js('issues')
    names, notes = split_labels(d['i'], d.get('n'))
    L.write_js('issues', 'ISSUES', {'src': d['src'], 'a': d['a'], 'i': names, 'n': notes, 'c': d['c']})
    print(f'{len(names)} issue names, {len(notes)} with a note')


def main():
    if '--labels' in sys.argv:
        return relabel()
    frames = [pd.read_csv(L.path(p), encoding='latin-1', low_memory=False) for p in L.CSV]
    d = pd.concat(frames, ignore_index=True)
    ids = L.site_ids(d)
    first = d.drop_duplicates('caseId')
    iss, area, had = L.codebook('issue'), L.codebook('issueArea'), None
    if not iss:   # the codebook isn't cached here (cloud): the labels already published
        old = L.load_js('issues')
        iss, area, had = old['i'], old['a'], old.get('n')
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
    names, notes = split_labels({str(i): iss[str(i)] for i in sorted(used)}, had)
    data = {'src': L.SRC, 'a': {str(a): area[str(a)] for a in sorted(usedA)}, 'i': names, 'n': notes, 'c': out}
    n = L.write_js('issues', 'ISSUES', data)
    print(f'{len(out)} cases with an issue code, {len(used)} issues, {len(usedA)} areas, {n} bytes')


if __name__ == '__main__':
    main()
