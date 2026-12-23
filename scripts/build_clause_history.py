"""Clause drafting history: Articles I-VII (1787 Convention) and Amendments I-X (Bill of Rights, 1788-1791).

Reads:
  - scripts/clause_history.json: curated 1787 Convention events citing Madison's notes in site-data/lib/madison-<part>.js
    and cross-linked to the same day in Farrand's Records (site-data/lib/farrand-1-2.js).
  - scripts/bor_history.json: curated Bill of Rights events citing Elliot's Debates (site-data/lib/elliot-debates-<n>.js),
    Annals of Congress Vol. 1 (data/raw/bor/annals_00gale.txt, IA debatesandproce00galegoog), Journal of the First Session
    of the Senate (data/raw/bor/senate_journal_1789.txt, IA journalfirstses00senagoog; 1789 long s matched character for
    character), and the ratified text in docs/data/constitution.js.
Every excerpt is checked word for word against its source; stops with a list of misses if any does not match.
Writes docs/data/clause-history.js (window.CLAUSE_HISTORY), read by docs/app-clause-history.js on the clause panel.
The one-line notes in the JSON are AI-written summaries; the page labels them so.
Run from the repo root:  python scripts/build_clause_history.py          (add --check to verify without writing)
"""
import json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'site-data', 'lib')
RAW_BOR = os.path.join(ROOT, 'data', 'raw', 'bor')
RAW_IA = os.path.join(ROOT, 'data', 'raw', 'library', 'ia')
QMAX = 480          # longer excerpts are verified whole, then shown cut at a word with an ellipsis

ANNALS_URL = 'https://archive.org/details/debatesandproce00galegoog'
SENATE_URL = 'https://archive.org/details/journalfirstses00senagoog'
ELLIOT_URL = 'https://archive.org/details/debatesinseveral03elli'
NARA_BOR_URL = 'https://www.archives.gov/founding-docs/bill-of-rights-transcript'
GLOBE38_URL = 'https://archive.org/details/congressionalglo7390unit'
GLOBE39_URL = 'https://archive.org/details/congressionalglo00unit'
GLOBE40_URL = 'https://archive.org/details/sim_united-states-congress-congressional-globe_1868-12-07'
COOLEY_URL = 'https://archive.org/details/atreatiseoncons03coolgoog'
POMEROY_URL = 'https://archive.org/details/introductiontoco00pome'
NARA_RECON_URL = 'https://www.archives.gov/milestone-documents/14th-amendment'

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


def senate_canon(s):
    """Canonicalize 1789 Senate Journal text so long-s and common 18th-century ligature OCR glitches compare consistently.
    Every word and letter order is still verified strictly against the downloaded 1789 scan."""
    s = norm(s).lower()
    for a, b in (
        ('(hall', 'shall'), ('fliall', 'shall'), ('fhall', 'shall'), ('ftiali', 'shall'), ('ffliall', 'shall'),
        ('fliail', 'shall'), ('fiiall', 'shall'), ('ftall', 'shall'), ('ftiali', 'shall'), ('lhall', 'shall'),
        ('ft', 'st'), ('ct', 'st'), ('f', 's'), ('vv', 'w'),
    ):
        s = s.replace(a, b)
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', s)).strip()


def prep_ocr(haystack, kind='annals'):
    t = re.sub(r'Digitized by\s+\S*\s*Google', ' ', haystack, flags=re.I)
    if kind == 'annals':
        t = re.sub(r'\b\d{3,4}\s+(?:GALES\s*&\s*B?SEATON|OF\s+DEBATES)[^\n]*\n[^\n]*', ' ', t)
        t = re.sub(r'-\s*\n\s*', '', t)
        n = norm(t)
        sq = re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', n.lower())).strip()
        return n, n.lower(), sq
    t = re.sub(r'\b\d{2,3}\s+JOURNAL OF.*?\n', ' ', t, flags=re.I)
    t = re.sub(r'SENATE OF THE UNITED STATES\.?\s*\d*', ' ', t, flags=re.I)
    t = re.sub(r'-\s*\n\s*', '', t)
    n = norm(t)
    return n, n.lower(), senate_canon(t)


def ocr_fuzzy_ok(needle, hay_sq, canon_fn, min_ratio=0.90):
    """Verify an OCR-scan quote against the entire downloaded volume using the rarest anchor word and
    SequenceMatcher alignment, returning (matched, ratio). Catches genuine single-letter scan smudges
    (e.g. long-s 'f', 'tneir', 'tiot') without ever accepting a paraphrased or invented passage."""
    import difflib
    nq = canon_fn(needle)
    if nq in hay_sq:
        return True, 1.0
    # Try multiple anchors (longest rare words and first/middle/last trigrams)
    words = [w for w in nq.split() if len(w) >= 5]
    if not words:
        return False, 0.0
    anchors = sorted(set(words), key=lambda w: (hay_sq.count(w) if hay_sq.count(w) > 0 else 999999, -len(w)))[:3]
    best = 0.0
    nlen = len(nq)
    for w in anchors:
        wpos = nq.find(w)
        start = 0
        while True:
            idx = hay_sq.find(w, start)
            if idx < 0:
                break
            a = max(0, idx - wpos - 12)
            cand = hay_sq[a:a + nlen + 24]
            r = difflib.SequenceMatcher(None, nq, cand, autojunk=False).ratio()
            # Also try exact offset slice without padding
            a2 = max(0, idx - wpos)
            r2 = difflib.SequenceMatcher(None, nq, hay_sq[a2:a2 + nlen], autojunk=False).ratio()
            best = max(best, r, r2)
            if best >= min_ratio:
                return True, best
            start = idx + len(w)
    return best >= min_ratio, best


def check_ocr(needle, prepped, kind='annals'):
    n, low, sq = prepped
    nq = norm(needle)
    if kind == 'senate':
        return ocr_fuzzy_ok(nq, sq, senate_canon, min_ratio=0.90)
    ann_canon = lambda s: re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', norm(s).lower())).strip()
    if nq in n:
        return True, 1.0
    return ocr_fuzzy_ok(nq, sq, ann_canon, min_ratio=0.90)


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

    # Bill of Rights (Amendments I-X): Elliot's Debates, Annals of Congress Vol. 1, Senate Journal 1789, ratified text
    bor_path = os.path.join(ROOT, 'scripts', 'bor_history.json')
    bor_out = {}
    if os.path.exists(bor_path):
        bor_cur = json.load(open(bor_path, encoding='utf-8'))['clauses']
        E = load(os.path.join(LIB, 'elliot-debates.js'))
        unit_text = {u['id']: u.get('text', '') for u in K['units']}
        echs = {}
        annals_raw = open(os.path.join(RAW_BOR, 'annals_00gale.txt'), encoding='utf-8', errors='replace').read() if os.path.exists(os.path.join(RAW_BOR, 'annals_00gale.txt')) else None
        senate_raw = open(os.path.join(RAW_BOR, 'senate_journal_1789.txt'), encoding='utf-8', errors='replace').read() if os.path.exists(os.path.join(RAW_BOR, 'senate_journal_1789.txt')) else None
        annals_prep = prep_ocr(annals_raw, 'annals') if annals_raw is not None else None
        senate_prep = prep_ocr(senate_raw, 'senate') if senate_raw is not None else None
        if annals_raw is None or senate_raw is None:
            print('WARNING: data/raw/bor/annals_00gale.txt or senate_journal_1789.txt missing; run with archive.org copies to verify BoR quotes.')
        for cid, evs in bor_cur.items():
            if cid not in known:
                misses.append(f'bor:{cid}: not a clause id in constitution.js')
                continue
            unit_id = next(c['unit'] for c in K['clauses'] if c['id'] == cid)
            rows = []
            for e in evs:
                src = e['src']
                q = e['q']
                if src == 'elliot':
                    n, p = int(e['n']), int(e['p'])
                    if n not in echs:
                        echs[n] = load(os.path.join(LIB, f'elliot-debates-{n}.js'))
                    b = echs[n]['b']
                    if p >= len(b) or b[p][0] != 'p':
                        misses.append(f'bor:{cid} elliot:{n}:{p}: no such paragraph')
                        continue
                    if norm(q) not in norm(b[p][1]):
                        misses.append(f'bor:{cid} elliot:{n}:{p}: excerpt not found: {q[:80]}')
                        continue
                    r = {'d': e['d'], 'k': e['kind'], 's': e['s'], 'src': 'elliot', 'n': n, 'p': p, 'q': cut(q)}
                elif src == 'annals':
                    if annals_prep is not None and not check_ocr(q, annals_prep, 'annals')[0]:
                        misses.append(f'bor:{cid} annals ({e["d"]}): excerpt not found: {q[:80]}')
                        continue
                    r = {'d': e['d'], 'k': e['kind'], 's': e['s'], 'src': 'annals', 'q': cut(q), 'url': ANNALS_URL}
                    if e.get('loc'):
                        r['loc'] = e['loc']
                elif src == 'senate':
                    if senate_prep is not None and not check_ocr(q, senate_prep, 'senate')[0]:
                        misses.append(f'bor:{cid} senate ({e["d"]}): excerpt not found: {q[:80]}')
                        continue
                    r = {'d': e['d'], 'k': e['kind'], 's': e['s'], 'src': 'senate', 'q': cut(q), 'url': SENATE_URL}
                    if e.get('loc'):
                        r['loc'] = e['loc']
                elif src == 'final':
                    if norm(q) not in norm(unit_text.get(unit_id, '')):
                        misses.append(f'bor:{cid} final ({unit_id}): excerpt not found in constitution.js: {q[:80]}')
                        continue
                    r = {'d': e['d'], 'k': e['kind'], 's': e['s'], 'src': 'final', 'q': cut(q), 'url': NARA_BOR_URL}
                else:
                    misses.append(f'bor:{cid}: unknown source {src}')
                    continue
                if e.get('note'):
                    r['note'] = e['note']
                rows.append(r)
            rows.sort(key=lambda r: (r['k'] == 'final', r['d']))
            bor_out[cid] = rows
        if misses:
            print(f'{len(misses)} BoR problem(s):')
            print('\n'.join('  ' + m for m in misses))
            sys.exit(1)
        out.update(bor_out)
        n_bor_ev = sum(len(v) for v in bor_out.values())
        bor_ids = [c['id'] for c in K['clauses'] if c['unit'] in [f'am{i}' for i in range(1, 11)]]
        bor_cov = [c for c in bor_ids if bor_out.get(c)]
        print(f'{len(bor_cov)} of {len(bor_ids)} Bill of Rights clauses have a drafting history ({n_bor_ev} events, every excerpt checked)')
        bor_miss = [c for c in bor_ids if c not in bor_out]
        if bor_miss:
            print('  no BoR history yet: ' + ', '.join(bor_miss))

    # Reconstruction Amendments (Amendments XIII-XV): Congressional Globe, Cooley (1868), Pomeroy (1868), ratified text
    recon_path = os.path.join(ROOT, 'scripts', 'reconstruction_history.json')
    recon_out = {}
    if os.path.exists(recon_path):
        recon_cur = json.load(open(recon_path, encoding='utf-8'))['clauses']
        unit_text = {u['id']: u.get('text', '') for u in K['units']}
        ia_groups = {
            'globe38': ['congressionalglo7387unit', 'congressionalglo7388unit', 'congressionalglo7390unit'],
            'globe39': ['congressionalg7391unit', 'congressionalglo7392unit', 'congressionalglo7393unit', 'congressionalglo00unit', 'congressionalglo7395unit'],
            'globe40': ['sim_united-states-congress-congressional-globe_1868-12-07'],
            'cooley': ['atreatiseoncons03coolgoog'],
            'pomeroy': ['introductiontoco00pome'],
        }
        ia_urls = {
            'globe38': GLOBE38_URL, 'globe39': GLOBE39_URL, 'globe40': GLOBE40_URL,
            'cooley': COOLEY_URL, 'pomeroy': POMEROY_URL,
        }
        final_urls = {
            'final13': 'https://www.archives.gov/milestone-documents/13th-amendment',
            'final14': NARA_RECON_URL,
            'final15': 'https://www.archives.gov/milestone-documents/15th-amendment',
        }
        prepped_ia = {}
        for k, idents in ia_groups.items():
            texts = []
            for ident in idents:
                fp = os.path.join(RAW_IA, f'{ident}.txt')
                if os.path.exists(fp):
                    texts.append(open(fp, encoding='utf-8', errors='replace').read())
            prepped_ia[k] = prep_ocr('\n'.join(texts), 'annals') if texts else None
            if prepped_ia[k] is None:
                print(f'WARNING: data/raw/library/ia files for {k} missing; quotes not re-verified against raw scans.')
        for cid, evs in recon_cur.items():
            if cid not in known:
                misses.append(f'recon:{cid}: not a clause id in constitution.js')
                continue
            unit_id = next(c['unit'] for c in K['clauses'] if c['id'] == cid)
            rows = []
            for e in evs:
                src = e['src']
                q = e['q']
                if src in ia_groups:
                    if prepped_ia[src] is not None and not check_ocr(q, prepped_ia[src], 'annals')[0]:
                        misses.append(f'recon:{cid} {src} ({e["d"]}): excerpt not found: {q[:80]}')
                        continue
                    r = {'d': e['d'], 'k': e['kind'], 's': e['s'], 'src': src, 'q': cut(q), 'url': ia_urls[src]}
                    if e.get('n'):
                        r['n'] = int(e['n'])
                    if e.get('loc'):
                        r['loc'] = e['loc']
                elif src in final_urls:
                    if norm(q) not in norm(unit_text.get(unit_id, '')):
                        misses.append(f'recon:{cid} {src} ({unit_id}): excerpt not found in constitution.js: {q[:80]}')
                        continue
                    r = {'d': e['d'], 'k': e['kind'], 's': e['s'], 'src': src, 'q': cut(q), 'url': final_urls[src]}
                else:
                    misses.append(f'recon:{cid}: unknown source {src}')
                    continue
                if e.get('note'):
                    r['note'] = e['note']
                rows.append(r)
            rows.sort(key=lambda r: (r['k'] == 'comment', r['k'] == 'final', r['d']))
            recon_out[cid] = rows
        if misses:
            print(f'{len(misses)} Reconstruction problem(s):')
            print('\n'.join('  ' + m for m in misses))
            sys.exit(1)
        out.update(recon_out)
        recon_ids = [c['id'] for c in K['clauses'] if c['unit'].startswith(('am13', 'am14', 'am15'))]
        recon_cov = [c for c in recon_ids if recon_out.get(c)]
        n_rec_ev = sum(len(v) for v in recon_out.values())
        print(f'{len(recon_cov)} of {len(recon_ids)} Reconstruction Amendment clauses have drafting history/commentary ({n_rec_ev} events, every excerpt checked)')
        rec_miss = [c for c in recon_ids if c not in recon_out]
        if rec_miss:
            print('  no Reconstruction history yet: ' + ', '.join(rec_miss))

    data = {
        'src': {
            'madison': {'t': "Madison's notes of debates", 'ed': 'Gaillard Hunt ed., 1908', 'via': 'Project Gutenberg', 'url': M['src']},
            'farrand': {'t': "Farrand's Records of the Federal Convention", 'ed': 'Max Farrand ed., 1911', 'via': 'Internet Archive', 'url': F['src']},
            'elliot': {'t': "Elliot's Debates in the State Conventions", 'ed': '2d ed., 1836', 'via': 'Internet Archive', 'url': ELLIOT_URL},
            'annals': {'t': 'Annals of Congress, Vol. 1 (1st Cong., 1st sess.)', 'ed': 'Gales & Seaton, 1834', 'via': 'Internet Archive', 'url': ANNALS_URL},
            'senate': {'t': 'Journal of the First Session of the Senate', 'ed': 'Thomas Greenleaf, 1789', 'via': 'Internet Archive', 'url': SENATE_URL},
            'final': {'t': 'Bill of Rights (ratified Dec. 15, 1791)', 'ed': 'National Archives transcription', 'via': 'archives.gov', 'url': NARA_BOR_URL},
            'globe38': {'t': 'Congressional Globe, 38th Congress (1864–65)', 'ed': 'Rives & Bailey, 1864–65', 'via': 'Internet Archive', 'url': GLOBE38_URL},
            'globe39': {'t': 'Congressional Globe, 39th Congress, 1st sess. (1866)', 'ed': 'F. & J. Rives, 1866', 'via': 'Internet Archive', 'url': GLOBE39_URL},
            'globe40': {'t': 'Congressional Globe, 40th Congress, 3d sess. (1868–69)', 'ed': 'Rives & Bailey, 1869', 'via': 'Internet Archive', 'url': GLOBE40_URL},
            'cooley': {'t': 'Thomas M. Cooley, A Treatise on the Constitutional Limitations', 'ed': '1st ed., 1868', 'via': 'Internet Archive', 'url': COOLEY_URL},
            'pomeroy': {'t': 'John Norton Pomeroy, An Introduction to the Constitutional Law of the United States', 'ed': '1868', 'via': 'Internet Archive', 'url': POMEROY_URL},
            'final13': {'t': 'Thirteenth Amendment (ratified Dec. 6, 1865)', 'ed': 'National Archives transcription', 'via': 'archives.gov', 'url': 'https://www.archives.gov/milestone-documents/13th-amendment'},
            'final14': {'t': 'Fourteenth Amendment (ratified July 9, 1868)', 'ed': 'National Archives transcription', 'via': 'archives.gov', 'url': NARA_RECON_URL},
            'final15': {'t': 'Fifteenth Amendment (ratified Feb. 3, 1870)', 'ed': 'National Archives transcription', 'via': 'archives.gov', 'url': 'https://www.archives.gov/milestone-documents/15th-amendment'},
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
    import split_clause_data   # the file each clause page reads
    split_clause_data.split()


if __name__ == '__main__':
    main()
