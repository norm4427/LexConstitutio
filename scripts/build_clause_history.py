"""Clause drafting history: how each clause of Articles I-VII took shape at the 1787 Convention.

Reads the curated events in scripts/clause_history.json. Each event names a paragraph of Madison's notes as the site's
library holds it (docs/data/lib/madison-<part>.js, Hunt ed. 1908, Project Gutenberg eBooks #40861 and #41095) and may give
an excerpt of it. This script:
  - checks that every excerpt appears word for word in that paragraph (quotes, dashes and spacing normalized) and
    stops with a list of misses if any does not
  - dates each event from the day heading above its paragraph
  - names the stage of the Convention the paragraph belongs to (Virginia Plan, Committee of Detail report, ...) from fixed
    paragraph ranges in Madison's notes, and links the same day in Farrand's Records (docs/data/lib/farrand-1-2.js)
  - writes docs/data/clause-history.js (window.CLAUSE_HISTORY), read by docs/app-clause-history.js on the clause panel
The one-line notes in the JSON are AI-written summaries; the page labels them so. Amendments are not covered (they were
drafted by the First Congress, not the Convention).
Run from the repo root:  python scripts/build_clause_history.py          (add --check to verify without writing)
"""
import json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'docs', 'data', 'lib')
QMAX = 480          # longer excerpts are verified whole, then shown cut at a word with an ellipsis

MONTHS = {'may': 5, 'june': 6, 'july': 7, 'aug': 8, 'sep': 9}
DAY = re.compile(r'\b(May|June|July|Aug\w*|Sep\w*)\W*\s*(\d{1,2})(?!\d)', re.I)

# Paragraph ranges of the Convention's formal drafts in Madison's notes (part, first paragraph, last paragraph)
STAGES = [
    (5, 25, 39, 'Virginia Plan'),
    (18, 19, 37, 'Committee of the Whole report'),
    (19, 5, 13, 'New Jersey Plan'),
    (53, 53, 77, 'Resolutions sent to the Committee of Detail'),
    (54, 3, 100, 'Committee of Detail report'),
    (79, 2, 12, 'Committee of Eleven report'),
    (80, 1, 7, 'Committee of Eleven report'),
    (85, 3, 100, 'Committee of Style report'),
    (89, 33, 127, 'Signed Constitution'),
]
KIND = {'plan': 'Plan', 'report': 'Committee report', 'motion': 'Motion', 'debate': 'Debate', 'vote': 'Vote',
        'style': 'Committee of Style report', 'final': 'Signed Constitution'}


def load(path):
    s = open(path, encoding='utf-8').read()
    i = s.index('"]=') + 3 if '"]=' in s[:200] else s.index('=') + 1      # window.X={...}; or window.X["id"]={...};
    return json.loads(s[i:].rstrip().rstrip(';'))


def norm(t):
    t = unicodedata.normalize('NFKC', t)
    for a, b in (('\u2018', "'"), ('\u2019', "'"), ('\u201c', '"'), ('\u201d', '"'), ('\u2013', '-'), ('\u2014', '-')):
        t = t.replace(a, b)
    return re.sub(r'\s+', ' ', t).strip()


def date_of(heads):
    for t in reversed(heads):
        m = DAY.search(t)
        if m:
            return f'1787-{MONTHS[key(m.group(1))]:02d}-{int(m.group(2)):02d}'
    return None


def key(mon):
    m = mon.lower()
    return m if m in ('may', 'june', 'july') else m[:3]


def stage(n, p, kind):
    for sn, a, b, label in STAGES:
        if n == sn and a <= p <= b:
            return label
    return KIND[kind]


def cut(t):
    if len(t) <= QMAX:
        return t
    s = t[:QMAX]
    return s[:s.rfind(' ')].rstrip(',;:–—- ') + ' …'


def main():
    check = '--check' in sys.argv
    cur = json.load(open(os.path.join(ROOT, 'scripts', 'clause_history.json'), encoding='utf-8'))['clauses']
    K = load(os.path.join(ROOT, 'docs', 'data', 'constitution.js'))
    article_ids = [c['id'] for c in K['clauses'] if not c['unit'].startswith('am')]
    known = {c['id'] for c in K['clauses']}
    M = load(os.path.join(LIB, 'madison.js'))
    F = load(os.path.join(LIB, 'farrand-1-2.js'))
    fday = {}
    for i, (t, _) in enumerate(F['toc']):
        m = DAY.search(t)
        if m and '–' not in t:
            fday.setdefault(f'1787-{MONTHS[key(m.group(1))]:02d}-{int(m.group(2)):02d}', i + 1)
    chs, misses, out = {}, [], {}
    for cid, evs in cur.items():
        if cid not in known:
            misses.append(f'{cid}: not a clause id in constitution.js')
            continue
        rows = []
        for e in evs:
            book, n, p = e['ref'].split(':')
            n, p = int(n), int(p)
            if book != 'madison':
                misses.append(f'{cid}: unknown source {book}')
                continue
            if n not in chs:
                chs[n] = load(os.path.join(LIB, f'madison-{n}.js'))
            b = chs[n]['b']
            if p >= len(b) or b[p][0] != 'p':
                misses.append(f'{cid} {e["ref"]}: no such paragraph')
                continue
            text = b[p][1]
            q = e.get('q') or text
            if norm(q) not in norm(text):
                misses.append(f'{cid} {e["ref"]}: excerpt not found: {q[:80]}')
                continue
            d = e.get('d') or date_of([chs[n]['t']] + [t for k, t in b[:p + 1] if k == 'h'])
            if not d:
                misses.append(f'{cid} {e["ref"]}: no date heading')
                continue
            r = {'d': d, 'k': e['kind'], 's': stage(n, p, e['kind']), 'n': n, 'p': p, 'q': cut(q)}
            if e.get('note'):
                r['note'] = e['note']
            if d in fday:
                r['f'] = fday[d]
            rows.append(r)
        rows.sort(key=lambda r: (r['k'] == 'final', r['d'], r['n'], r['p']))
        out[cid] = rows
    if misses:
        print(f'{len(misses)} problem(s):')
        print('\n'.join('  ' + m for m in misses))
        sys.exit(1)
    data = {
        'src': {
            'madison': {'t': "Madison's notes of debates", 'ed': 'Gaillard Hunt ed., 1908', 'via': 'Project Gutenberg', 'url': M['src']},
            'farrand': {'t': "Farrand's Records of the Federal Convention", 'ed': 'Max Farrand ed., 1911', 'via': 'Internet Archive', 'url': F['src']},
        },
        'c': out,
    }
    n_ev = sum(len(v) for v in out.values())
    covered = [c for c in article_ids if out.get(c)]
    debated = [c for c in article_ids if any(r['k'] in ('motion', 'debate', 'vote') for r in out.get(c, []))]
    early = [c for c in article_ids if any(r['d'] < '1787-08-06' for r in out.get(c, []))]
    print(f'{len(covered)} of {len(article_ids)} Article clauses have a drafting history ({n_ev} events, every excerpt checked)')
    print(f'  {len(early)} trace back before the Committee of Detail report (Aug 6); {len(debated)} include floor motions, debate or votes')
    print(f'  {sum(1 for r in sum(out.values(), []) if "note" in r)} events carry an AI-written note')
    missing = [c for c in article_ids if c not in out]
    if missing:
        print('  no history yet: ' + ', '.join(missing))
    if check:
        return
    path = os.path.join(ROOT, 'docs', 'data', 'clause-history.js')
    open(path, 'w', encoding='utf-8', newline='\n').write('window.CLAUSE_HISTORY=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f'wrote {os.path.relpath(path, ROOT)} ({os.path.getsize(path) // 1024} KB)')


if __name__ == '__main__':
    main()
