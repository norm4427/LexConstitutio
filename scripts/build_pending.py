"""Build docs/data/pending.js: Supreme Court cases still to come, linked to the doctrines and circuit splits they raise.

window.PENDING = {
  updated: 'YYYY-MM-DD',
  d: { <doctrine id>: [[docket, case name, stage, date, split id or null, link, via, detail], ...] },
  s: { <split id>:    [[docket, case name, stage, date, circuit decision id, link, detail], ...] }
}
stage   'argued'   argued, not decided (date: argument day)
        'granted'  review granted, not yet argued (date: grant day)
        'petition' petition for certiorari pending (date: docketed; detail: 'resp' waiting for a response,
                   'dist' set for conference, 'conf' considered at conference without action)
        'denied'   petition denied (split pages only; date: the order day)
link    the case page (#/case/<term>/<docket>) for docket.js cases; the Petitions page when docs/app-petitions.js
        exists, otherwise the Court's docket page, for petitions
via     (d only) 'q' matched from the question presented, 'split' through a circuit split the petition comes from

Sources and matching (strict; when unsure, no link):
  cases     docs/data/docket.js (granted and argued cases of the Term, with questions presented) and certwatch.js
            petitions marked granted that docket.js does not list yet; a case counts as decided once scotus.js lists
            its docket number. Doctrines come from data/pending_doctrines.json (assigned by Claude from the question
            presented; [] = none) or, for a docket number not listed there, from the phrase rules below, which name
            a constitutional provision or doctrine outright.
  splits    a petition belongs to a split when the circuit decision it seeks review of (certwatch-links.js, matched
            by the Court's docket record) is one of the split's decisions (splits.js). A split's doctrines come only
            from data/pending_doctrines.json "splits", so petitions reach doctrine pages only through a split checked
            by hand.
Run:  python scripts/build_pending.py   (then sh scripts/stamp.sh and python scripts/fix_text.py). scripts/scotus_daily.py
runs it after the docket and petitions refresh.
"""
import datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(DATA, 'pending.js')


def load(name, required=True):
    p = os.path.join(DATA, name + '.js')
    if not os.path.exists(p):
        if required: sys.exit(f'missing {p}')
        return None
    s = open(p, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))


# Phrase rules for questions presented not in the curated file: each names a provision or doctrine outright.
RULES = [
    (r'\bSecond Amendment\b', ['second-amendment']),
    (r'\bFree Exercise Clause\b', ['free-exercise']),
    (r'\bEstablishment Clause\b', ['establishment']),
    (r'\bFourth Amendment\b', ['fourth-amendment']),
    (r'\bExcessive Fines Clause\b|\bunconstitutionally excessive\b', ['excessive-fines']),
    (r'\bBivens\b', ['bivens']),
    (r'\bTakings Clause\b|\bjust compensation\b', ['takings']),
    (r'\bConfrontation Clause\b', ['confrontation']),
    (r'\bDouble Jeopardy\b', ['double-jeopardy']),
    (r'\bEqual Protection Clause\b', ['equal-protection']),
    (r'\bMiranda\b', ['self-incrimination']),
    (r'\bcruel and unusual\b', ['punishment']),
    (r'\bqualified immunity\b', ['qualified-immunity']),
    (r'\bEleventh Amendment\b|\bstate sovereign immunity\b', ['sovereign-immunity']),
    (r'\bAppointments Clause\b', ['appointments-removal']),
    (r'\bnondelegation\b', ['administrative-state']),
    (r'\bVoting Rights Act\b', ['voting']),
    (r'\bReligious Land Use\b|\bRLUIPA\b|\bReligious Freedom Restoration Act\b|\bRFRA\b', ['rfra']),
    (r'\bfree speech\b|\bfreedom of speech\b|\bFree Speech Clause\b', ['free-speech']),
    (r'\bDormant Commerce Clause\b', ['dormant-commerce']),
    (r'\bSupremacy Clause\b|\bpreempt', ['preemption']),
]


def rule_doctrines(q):
    out = []
    for pat, ds in RULES:
        if re.search(pat, q or '', re.I):
            out += [d for d in ds if d not in out]
    return out


def main():
    cur = json.load(open(os.path.join(ROOT, 'data', 'pending_doctrines.json'), encoding='utf-8'))
    D = load('doctrines')
    parent = {d['id']: d.get('parent') for d in D['d']}
    K = load('docket')
    S = load('scotus')
    CW = load('certwatch', False) or {'p': []}
    LINKS = load('certwatch-links', False) or {}
    SPL = load('splits')['s']
    allp = {}
    for f in sorted(os.listdir(DATA)):
        m = re.match(r'certwatch-(20\d\d)\.js$', f)
        if m:
            for p in load(f[:-3]): allp[p['d']] = p
    for p in CW['p']: allp.setdefault(p['d'], p)
    decided = {(c.get('d') or '').strip() for c in S['cases'] if c.get('d')}
    petitions_page = os.path.exists(os.path.join(ROOT, 'docs', 'app-petitions.js'))

    def plink(dk):
        p = allp.get(dk)
        if petitions_page and p:
            t = '20' + dk.split('-')[0] if re.match(r'\d\d-', dk) else ''
            return f'#/petitions?v=all&t={t}&q={dk}' if t else f'#/petitions?v=all&q={dk}'
        return f'https://www.supremecourt.gov/docket/docketfiles/html/public/{dk}.html'

    bad = []
    def expand(ids, where):
        out = []
        for i in ids:
            if i not in parent: bad.append(f'{where}: unknown doctrine {i}'); continue
            for x in (i, parent.get(i)):
                if x and x not in out: out.append(x)
        return out

    # ---- granted and argued cases, not yet decided
    cases = {}   # docket -> [name, stage, date, link, q]
    for c in K['cases']:
        dk = c['d'].strip()
        if dk in decided: continue
        stage, date = ('argued', c['argued']) if c.get('argued') else ('granted', c.get('granted') or '')
        cases[dk] = [c['n'], stage, date, '#/case/' + c['id'], c.get('q') or '']
    # grants newer than docket.js (its next refresh adds them); older grants missing from docket.js were decided, often
    # under another docket number of a consolidated case, so they are left out
    last = max((c.get('granted') or '' for c in K['cases']), default='')
    for p in allp.values():
        dk = p['d']
        if p.get('st') == 'G' and dk not in cases and dk not in decided and (p.get('sd') or '') > last:
            cases[dk] = [p['n'], 'granted', p.get('sd') or '', plink(dk), '']

    byDoc = {}
    def add(did, row):
        L = byDoc.setdefault(did, [])
        if not any(r[0] == row[0] for r in L): L.append(row)

    unmatched = []
    for dk, (n, stage, date, link, q) in cases.items():
        if dk in cur['cases']:
            ids = expand(cur['cases'][dk]['d'], dk)
        else:
            ids = expand(rule_doctrines(q), dk)
            if not ids: unmatched.append(f'{dk} {n[:60]}')
        for did in ids: add(did, [dk, n, stage, date, None, link, 'q', ''])

    # ---- petitions and grants from the decisions in each split
    # circuit decision id -> petitions from it: certwatch-links.js (one per decision) plus every petition whose record
    # names that decision (cx 'ca5-2026/10873790'), so consolidated petitions from one decision all count
    fromDec = {}
    for did, v in LINKS.items(): fromDec.setdefault(did, []).append(v[0])
    for p in allp.values():
        if p.get('cx'):
            L = fromDec.setdefault(p['cx'].split('/')[-1], [])
            if p['d'] not in L: L.append(p['d'])
    bySplit = {}
    for x in SPL:
        rows, seen = [], set()
        for dd in x['ds']:
          for dk in fromDec.get(str(dd[0]), []):
            if dk in seen: continue
            seen.add(dk)
            p = allp.get(dk, {})
            st = p.get('st') or (LINKS.get(str(dd[0])) or [0, ''])[1]
            v = LINKS.get(str(dd[0])) or []
            n = p.get('n') or (cases.get(dk) or [dk])[0]
            if dk in cases:
                c = cases[dk]
                rows.append([dk, c[0], c[1], c[2], dd[0], c[3], ''])
            elif st == 'P':
                rows.append([dk, n, 'petition', p.get('kd') or '', dd[0], plink(dk), p.get('stage') or ''])
            elif st == 'D':
                rows.append([dk, n, 'denied', p.get('sd') or (v[3] if len(v) > 3 and v[0] == dk else '') or '', dd[0], plink(dk), ''])
        if not rows: continue
        order = {'argued': 0, 'granted': 1, 'petition': 2, 'denied': 3}
        rows.sort(key=lambda r: (order[r[2]], r[3]), reverse=False)
        bySplit[x['id']] = rows
        live = [r for r in rows if r[2] in ('petition', 'granted', 'argued')]
        if live and x['id'] in cur['splits']:
            for did in expand(cur['splits'][x['id']]['d'], x['id']):
                for r in live:
                    add(did, [r[0], r[1], r[2], r[3], x['id'], r[5], 'split', r[6]])

    order = {'argued': 0, 'granted': 1, 'petition': 2}
    for L in byDoc.values():
        L.sort(key=lambda r: (order[r[2]], r[3]))
    if bad: sys.exit('\n'.join(bad))
    W = {'updated': datetime.date.today().isoformat(), 'd': dict(sorted(byDoc.items())), 's': bySplit}
    s = 'window.PENDING=' + json.dumps(W, ensure_ascii=False, separators=(',', ':')) + ';\n'
    old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    # keep the file unchanged when only the date would move
    if old and re.sub(r'"updated":"[^"]*"', '', old) == re.sub(r'"updated":"[^"]*"', '', s):
        print('pending.js: unchanged'); return
    open(OUT, 'w', encoding='utf-8', newline='\n').write(s)
    nd = sum(len(v) for v in byDoc.values())
    print(f'pending.js: {len(cases)} granted/argued cases, {len(byDoc)} doctrines ({nd} links), {len(bySplit)} splits '
          f'({sum(1 for v in bySplit.values() if any(r[2] == "petition" for r in v))} with a pending petition)')
    if unmatched: print('  no doctrine (not in data/pending_doctrines.json, no phrase rule):', '; '.join(unmatched))


if __name__ == '__main__':
    main()
