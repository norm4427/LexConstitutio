"""Check AI case briefs' outcome against the Supreme Court Database (SCDB caseDisposition).

The verbatim-quote check in build_ai_briefs.py catches invented quotations but not a wrong holding: a local-model brief
of Chew Heong v. United States (1884) said the Court affirmed when it reversed. This compares what the brief's
`disposition` says the Supreme Court did (affirmed / reversed / vacated) with SCDB's coding of the same case.

Only clear contradictions are flagged: a brief that says only "affirmed" where SCDB has reversed or vacated, or only
"reversed"/"vacated" where SCDB has affirmed. Mixed outcomes, dismissals, original-jurisdiction cases and briefs whose
wording is ambiguous are left unchecked (not held).

Usage (repo root):
  python scripts/brief_disposition.py            report only; writes data/raw/aibriefs/disposition_audit.json
  python scripts/brief_disposition.py --apply    also marks contradicting briefs `hold` in the site store (publish skips
                                                 them) and clears `hold` from briefs that now agree; then re-publish with
                                                 python scripts/build_ai_briefs.py --publish
build_ai_briefs.py --import calls check() and rejects contradicting briefs.
"""
import json, os, re, sys, csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = ['data/raw/scdb/csv/SCDB_Legacy_07_justiceCentered_Citation.csv',
       'data/raw/scdb/csv/SCDB_2026_01_justiceCentered_Citation.csv']
STORE = 'data/raw/aibriefs/briefs.json'
AUDIT = 'data/raw/aibriefs/disposition_audit.json'

# SCDB caseDisposition codes -> outcome class
SCDB = {2: 'affirmed', 3: 'reversed', 4: 'reversed', 5: 'vacated', 8: 'vacated', 6: 'mixed', 7: 'mixed'}
LABEL = {1: 'stay/petition granted', 2: 'affirmed', 3: 'reversed', 4: 'reversed and remanded', 5: 'vacated and remanded',
         6: 'affirmed and reversed in part', 7: 'affirmed and reversed in part, remanded', 8: 'vacated',
         9: 'petition denied or appeal dismissed', 10: 'certification', 11: 'no disposition'}

_disp = None


def scdb_dispositions():
    global _disp
    if _disp is None:
        _disp = {}
        for f in CSV:
            with open(os.path.join(ROOT, f), encoding='latin-1', newline='') as fh:
                for r in csv.DictReader(fh):
                    cid = r.get('caseId')
                    if not cid or cid in _disp:
                        continue
                    try:
                        v = int(float(r['caseDisposition']))
                    except (ValueError, TypeError, KeyError):
                        v = None
                    _disp[cid] = v
                    # Oyez-style site ids are "<term>/<docket>": index those too (first record per term+docket wins)
                    key = f"{r.get('term', '').strip()}/{r.get('docket', '').strip()}"
                    _disp.setdefault(key, v)
    return _disp


AFF = re.compile(r'\baffirm(?:ed|s|ing)?\b', re.I)
REV = re.compile(r'\brevers(?:ed|es|ing|al)\b', re.I)
VAC = re.compile(r'\bvacat(?:ed|es|ing)\b', re.I)
PART = re.compile(r'\bin part\b|\bmodified\b|\bas modified\b', re.I)
# phrases about what a lower court did, which must not count as the Supreme Court's own disposition
LOWER = re.compile(r'\b(?:which|that|who) (?:had )?(?:affirm|revers|vacat)\w*|\b(?:had|having) (?:been )?(?:affirm|revers|vacat)\w*'
                   r'|\b(?:court of appeals|circuit court|district court|state supreme court|appellate court|lower court|'
                   r'supreme court of [A-Z]\w+|court below)\s+(?:had\s+)?(?:affirm|revers|vacat)\w*', re.I)


def brief_outcome(brief):
    """'affirmed' | 'reversed' | 'vacated' | None (mixed or unclear), from the first sentence of the disposition."""
    t = (brief.get('disposition') or '').strip()
    if not t:
        return None
    first = re.split(r'(?<=[.;])\s', t, maxsplit=1)[0]
    first = LOWER.sub(' ', first)
    if PART.search(first):
        return None
    a, r, v = bool(AFF.search(first)), bool(REV.search(first)), bool(VAC.search(first))
    if a + r + v != 1:
        return None
    return 'affirmed' if a else 'reversed' if r else 'vacated'


def check(cid, brief):
    """Returns (status, detail): status 'ok' | 'contradiction' | 'unchecked'."""
    D = scdb_dispositions()
    code = D.get(cid.split('/', 1)[1]) if cid.startswith('scdb/') else D.get(cid)
    want = SCDB.get(code)
    got = brief_outcome(brief)
    detail = f'brief: {got or "unclear"}; SCDB: {LABEL.get(code, "none")}'
    if not want or want == 'mixed' or not got:
        return 'unchecked', detail
    agree = (got == 'affirmed') == (want == 'affirmed')     # reversed and vacated both count as "not affirmed"
    return ('ok' if agree else 'contradiction'), detail


def main():
    apply = '--apply' in sys.argv
    os.chdir(ROOT)
    st = json.load(open(STORE, encoding='utf-8'))
    res, counts = {}, {'ok': 0, 'contradiction': 0, 'unchecked': 0}
    held = cleared = 0
    for cid, b in st.items():
        if b.get('skip'):
            continue
        status, detail = check(cid, b)
        counts[status] += 1
        res[cid] = {'status': status, 'detail': detail, 'model': b.get('model')}
        if apply:
            if status == 'contradiction' and not b.get('hold'):
                b['hold'] = 'disposition contradicts SCDB (' + detail + ')'; held += 1
            elif status != 'contradiction' and str(b.get('hold', '')).startswith('disposition'):
                del b['hold']; cleared += 1
    json.dump(res, open(AUDIT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    by_model = {}
    for r in res.values():
        m = by_model.setdefault(r['model'] or '?', {'ok': 0, 'contradiction': 0, 'unchecked': 0})
        m[r['status']] += 1
    print('briefs:', sum(counts.values()), counts)
    for m, c in by_model.items():
        print(' ', m, c)
    if apply:
        json.dump(st, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('held', held, 'cleared', cleared, '-> run build_ai_briefs.py --publish')


if __name__ == '__main__':
    main()
