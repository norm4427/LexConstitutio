#!/usr/bin/env python3
"""Build docs/data/justice-profiles/<justice id>.js: the "Positions by doctrine" and "Most-quoted passages" sections of each justice's
page (#/justice/<id>), drawn in docs/app-justice-profile.js.

Positions by doctrine: for every doctrine page (docs/data/doctrines.js, scripts/build_doctrines.py), the justice's votes in
that doctrine's cases with a recorded lineup (docs/data/votes.js: Supreme Court Database and the Court's opinions), how many
were in dissent, the opinions they wrote there (for the Court, concurring, dissenting; the top few by the doctrine page's
own ranking), and, where the doctrine has two camps, which camp their votes supported. Counted exactly as the doctrine
page's Justices view counts them (app-doctrines.js renderJustices): a majority vote counts for the case's camp, a dissent
for the other; camps come from the AI camp labels in data/doctrine_labels.json, so the page labels that column AI.

Most-quoted passages: the passages of each justice's own opinions that later Supreme Court opinions quote most often, from
docs/data/key-passages/ (scripts/build_key_passages.py, read from the citator). A passage is credited to a justice only
when the case's lineup in votes.js names that justice as the writer of that kind of opinion (opinion of the Court,
concurrence, dissent) and the surname matches the passage's label. Every quotation is then checked word for word against
the opinion text the site serves (docs/data/op/<id>.js, else the R2 mirror named in op-index.js, cached in
data/raw/justice_profiles/): only whitespace and the form of quotation marks, apostrophes and dashes may differ, and the
words must sit in that justice's opinion (where the scan runs all opinions together as one block, the words are checked
against the block and marked so). A quotation that can't be checked is left out, never shown unchecked.

Interpretive method over time is not here: it needs the local model's method tags (Research Features Roadmap item 11).

Run:  python scripts/build_justice_profiles.py [--probe] [--offline]
      then sh scripts/stamp.sh and python scripts/fix_text.py
  --probe    check and print counts and samples, write nothing
  --offline  don't fetch opinion text from R2 (quotations whose text isn't local or cached are left out)
"""
import glob, gzip, json, os, re, sys, datetime, urllib.request
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
CACHE = os.path.join(ROOT, 'data', 'raw', 'justice_profiles')
OUT = os.path.join(DATA, 'justice-profiles')
PROBE = '--probe' in sys.argv
OFFLINE = '--offline' in sys.argv

ROW_MIN = 3          # votes in a doctrine before it gets a row (as on the doctrine page)
TOP_CASES = 3        # opinions listed per kind in a doctrine row
QUOTES = 6           # passages per justice
PER_CASE = 2         # passages per case per justice
QMIN, QMAX = 40, 700  # quotation length in characters


def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))


def load_assign(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'Object\.assign\(window\.\w+(?:\|\|\{\})?,', s)
    obj, _ = json.JSONDecoder().raw_decode(s[m.end():])
    return obj


def get(url, name):
    p = os.path.join(CACHE, name)
    if os.path.exists(p): return open(p, encoding='utf-8').read()
    if OFFLINE: raise LookupError('offline and not cached')
    req = urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read()
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
    s = b.decode('utf-8')
    os.makedirs(CACHE, exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s)
    return s


# ---- matching (as in build_doctrine_evolution.py): whitespace and quote/dash forms may differ
EQ = str.maketrans({'\u2018': "'", '\u2019': "'", '\u201c': '"', '\u201d': '"', '\u2014': '-', '\u2013': '-', '\u00a0': ' '})


def norm_map(s):
    out, idx, sp = [], [], False
    for i, ch in enumerate(s):
        if ch.isspace():
            if not sp and out and out[-1] != '-': out.append(' '); idx.append(i)
            sp = True; continue
        sp = False
        c = ch.translate(EQ)
        if c == '-' and out and out[-1] == ' ': out.pop(); idx.pop()
        out.append(c); idx.append(i)
    return ''.join(out), idx


def norm(s): return norm_map(s)[0].strip()


def find(src, quote):
    n, idx = norm_map(src)
    q = norm(quote)
    k = n.find(q) if q else -1
    if k < 0: return None
    return idx[k], idx[k + len(q) - 1] + 1


def spaces(s): return ' '.join(s.split())


def fold(s): return s.lower().replace('\u2019', "'")


def sur(s):
    """Surname as opinions print it: Holmes, not Holmes Jr.; Harlan, not Harlan II."""
    return fold(re.sub(r'(,?\s+(Jr\.|Sr\.|II|III))+$', '', s.strip()))


# ---- sources
V, J, D = load('votes'), load('justices'), load('doctrines')
S = {c['id']: c for c in load('scotus')['cases']}
OPIX = load('op-index')
LOCAL, R2 = set(OPIX['ids']), set(OPIX.get('r2', []))
KP = {}
for p in sorted(glob.glob(os.path.join(DATA, 'key-passages', '*.js'))): KP.update(load_assign(p))

JUST = {j['id']: j for j in J['justices']}
IDX = defaultdict(set)                       # justice id -> indices in votes.js (two for a justice who served twice)
for i, (nm, jid) in enumerate(V['j']):
    if jid: IDX[jid].add(i)
LAST = {i: sur(JUST[jid]['last']) for jid, ii in IDX.items() for i in ii}

problems = []
for jid in IDX:
    if jid not in JUST: problems.append(f'votes.js names {jid}, not in justices.js')

# ---- positions by doctrine
docs_meta, rows = {}, defaultdict(list)
for d in D['d']:
    camps = d.get('camps') or []
    lab = (d.get('lab') or {}).get('c') or {}
    two = len(camps) == 2
    cid_rank = {cid: k for k, (cid, _) in enumerate(d['cases'])}           # the doctrine page's own order
    imp = lambda cid: -(D['cases'].get(cid) or [0, 0, 0, 0])[3]
    per = defaultdict(lambda: {'n': 0, 'dis': 0, 'wm': [], 'wc': [], 'wd': [], 'camp': defaultdict(int)})
    for cid, _ in d['cases']:
        r = V['c'].get(cid)
        if not r: continue
        lc = lab.get(cid)
        other = next((c['id'] for c in camps if c['id'] != lc), None) if (lc and two) else None
        seen = set()
        for i, f in r[2]:
            jid = V['j'][i][1]
            if not jid or (jid, cid) in seen: continue
            seen.add((jid, cid)); x = per[jid]; x['n'] += 1
            if f == 1: x['wm'].append(cid)
            elif f == 2: x['wc'].append(cid)
            if lc: x['camp'][lc] += 1
        for i, f in r[3]:
            jid = V['j'][i][1]
            if not jid or (jid, cid) in seen: continue
            seen.add((jid, cid)); x = per[jid]; x['n'] += 1; x['dis'] += 1
            if f == 3: x['wd'].append(cid)
            if other: x['camp'][other] += 1
    used = False
    for jid, x in per.items():
        if x['n'] < ROW_MIN: continue
        top = lambda arr, k: sorted(arr, key=lambda c: (imp(c), cid_rank.get(c, 0)))[:k]
        campv = [x['camp'].get(c['id'], 0) for c in camps] if two else 0
        rows[jid].append([d['id'], x['n'], x['dis'], len(x['wm']), len(x['wc']), len(x['wd']),
                          top(x['wm'], TOP_CASES), top(x['wc'], 2), top(x['wd'], TOP_CASES), campv])
        used = True
    if used:
        docs_meta[d['id']] = [d['name'], d.get('parent') or '', [c['name'] for c in camps] if two else [], 1 if d.get('minor') else 0]

for jid in rows: rows[jid].sort(key=lambda r: (-r[1], r[0]))

# ---- most-quoted passages
KIND_F = {'majority': {1}, 'concurrence': {2}, 'dissent': {3}, 'part': {2, 3}}


def writer(cid, kind, surname):
    """Justice id that wrote this kind of opinion in the case's lineup, or None (no single match)."""
    r = V['c'].get(cid)
    if not r: return None
    fs = KIND_F.get(kind)
    if not fs: return None
    hits = {V['j'][i][1] for i, f in r[2] + r[3] if f in fs and V['j'][i][1]
            and (not surname or LAST.get(i) == sur(surname))}
    if kind == 'majority' and not surname:
        hits = {V['j'][i][1] for i, f in r[2] if f == 1 and V['j'][i][1]}
    return next(iter(hits)) if len(hits) == 1 else None


OPS, OP_ERR = {}, {}


def opinion(cid):
    if cid in OPS or cid in OP_ERR: return OPS.get(cid)
    f = cid.replace('/', '_')
    mk = f'window.OPINIONS["{cid}"]='
    try:
        if cid in LOCAL: s = open(os.path.join(DATA, 'op', f + '.js'), encoding='utf-8').read()
        elif cid in R2: s = get(OPIX['base'] + f + '.js', 'op_' + f + '.js')
        else: raise LookupError('the site has no opinion text for this case')
        OPS[cid] = json.loads(s[s.index(mk) + len(mk):].strip().rstrip(';'))
    except Exception as e:
        OP_ERR[cid] = f'{type(e).__name__}: {e}'
    return OPS.get(cid)


COURT = {'majority', 'plurality', 'percuriam'}


def oid(o): return str(o['id']) if o.get('id') is not None else '-'.join(x for x in [o.get('k', ''), spaces(o.get('a') or '')] if x)


def paras(o):
    return [(pi, p) for pi, p in enumerate(o['p']) if isinstance(p, list) and p and isinstance(p[0], str)]


def who_ok(o, kind, last):
    k, a = o.get('k', ''), fold(o.get('a') or '')
    if kind == 'majority':
        # the opinion of the Court; when the scan names its author, it must be this justice
        return k in COURT and (not a or 'curiam' in a or last in a)
    if kind == 'part': return k in ('part', 'concurrence', 'dissent') and last in a
    return k in (kind, 'part') and last in a


def page_at(d, oi, pi, pos):
    pg = None
    for o_i, o in enumerate(d['ops'][:oi + 1]):
        for p_i, p in enumerate(o['p']):
            if (o_i, p_i) > (oi, pi): break
            for m in (p[1] if len(p) > 1 and isinstance(p[1], list) else []):
                if isinstance(m, list) and len(m) == 2 and ((o_i, p_i) < (oi, pi) or m[0] <= pos): pg = m[1]
    return pg if pg is not None else d.get('first')


checked = defaultdict(int)


# A later opinion quotes a passage with its own alterations: "[t]he", "swee[p]", "... ", a changed comma. The passage is
# found from the quotation's own words, in order (each word exact, letters and digits; a bracketed insertion stands for at
# most a few characters, an ellipsis for an omitted stretch), and the page then shows the opinion's own words, never the
# later opinion's altered copy.
TOK = re.compile(r'\[[^\]]{0,40}\]|\.\s?\.\s?\.|\u2026|[a-z0-9]+', re.I)


def pattern(quote):
    toks, words, prev_end = [], 0, None
    for m in TOK.finditer(quote):
        t = m.group(0)
        glue = prev_end is not None and m.start() == prev_end      # "swee[p]": no gap between the parts
        if t.startswith('['): part = r"[a-z0-9' ]{0,30}?"
        elif t[0] in '.\u2026': part = r'.{0,600}?'
        else: part = re.escape(t.lower()); words += 1
        if toks: toks.append('' if glue or t[0] in '.\u2026' or toks[-1] == r'.{0,600}?' else r'[^a-z0-9]{1,12}')
        toks.append(part)
        prev_end = m.end()
    while toks and toks[0] in (r'.{0,600}?', r"[a-z0-9' ]{0,30}?"): toks.pop(0)
    while toks and toks[-1] in (r'.{0,600}?', r"[a-z0-9' ]{0,30}?", '', r'[^a-z0-9]{1,12}'): toks.pop()
    return (re.compile(''.join(toks), re.S) if words >= 6 else None), words


def low(s): return ''.join(c.lower() if len(c.lower()) == 1 else c for c in s)


ABBR = {'v', 'vs', 'u.s', 'mr', 'mrs', 'ms', 'dr', 'co', 'inc', 'no', 'nos', 'e.g', 'i.e', 'id', 'cf', 'st', 'art', 'ch', 'cl',
        'sec', 'ed', 'ct', 'f', 'supp', 'stat', 'u.s.c', 'j', 'jj', 'c.j', 'ann', 'rev', 'corp', 'ltd', 'vol', 'pp', 'p', 'n', 'gen',
        'jr', 'sr', 'amend', 'const', 'op', 'ibid', 'comm', 'dept', 'assn', 'bros', 'r', 's', 'l', 'reg', 'cong', 'sess', 'h.r'}
END = re.compile(r'[.!?]["\'\u201d\u2019)]*(?=\s+["\'\u201c\u2018(]?[A-Z0-9]|\s*$)')


def is_end(P, m):
    """A sentence ends at this match unless the period closes an abbreviation (v., U.S., e.g., a lone initial)."""
    if P[m.start()] != '.': return True
    w = re.search(r'([A-Za-z.]+)$', P[:m.start()])
    return not (w and (w.group(1).lower().rstrip('.') in ABBR or len(w.group(1).rstrip('.')) == 1))


def sentence(P, a, b, limit=650):
    """Widen [a, b) to whole sentences of P when that stays short; else keep [a, b). Returns (start, end, cut)."""
    ends = [m.end() for m in END.finditer(P) if is_end(P, m)]
    st = max([e for e in ends if e <= a] + [0])
    while st < a and P[st].isspace(): st += 1
    en = min([e for e in ends if e >= b] + [len(P)])
    if en - st <= limit and a - st <= 350 and en - b <= 350: return st, en, 0
    return a, b, (1 if a > 0 else 0) | (2 if b < len(P) else 0)


OPEN, CLOSE = '\u201c\u2018"', '\u201d\u2019"'


def quoting(P, a, b):
    """True when the words sit inside the opinion's own quotation of someone else (another case, a statute, a treatise):
    the paragraph has an open double quotation mark before them, or most of the passage is inside quotation marks."""
    before = P[:a]
    if before.count('\u201c') > before.count('\u201d') or before.count('"') % 2: return True
    depth, inside, span = 0, 0, P[a:b]
    for i, ch in enumerate(span):
        if ch in '\u201c' or (ch == '\u2018' and (i == 0 or not span[i - 1].isalnum())): depth += 1
        elif ch == '\u201d' or (ch == '\u2019' and (i + 1 == len(span) or not span[i + 1].isalnum()) and depth): depth = max(0, depth - 1)
        elif depth and ch.isalnum(): inside += 1
    letters = sum(ch.isalnum() for ch in span) or 1
    return inside / letters > 0.4 or span.lstrip()[:1] in OPEN


checked = defaultdict(int)


def verify(cid, kind, text, jid):
    """[shown text, start and end of the quoted words in it, cut (1 = starts mid-sentence, 2 = stops mid-sentence), page,
    opinion index or None, opinion id or None, 'opinion' | 'block'], or None. The shown text is the opinion's own."""
    d = opinion(cid)
    if not d: checked['no text'] += 1; return None
    rx, words = pattern(text.strip('\'"\u201c\u201d\u2018\u2019 '))
    if not rx: checked['too short to place'] += 1; return None
    last = sur(JUST[jid]['last'])
    hits = []
    for oi, o in enumerate(d['ops']):
        for pi, p in paras(o):
            L = low(p[0]).translate(EQ)
            for m in rx.finditer(L): hits.append((oi, pi, m.start(), m.end()))
    good = [h for h in hits if who_ok(d['ops'][h[0]], kind, last)]
    chk = 'opinion'
    if not good:
        if hits and len(d['ops']) == 1: good, chk = hits, 'block'
        else:
            checked['other opinion' if hits else 'not found'] += 1
            return None
    oi, pi, a, b = min(good)
    o = d['ops'][oi]; P = o['p'][pi][0]
    while a > 0 and P[a - 1].isalnum(): a -= 1          # "[a]s", "[I]n": the highlight starts at the word's start
    while b < len(P) and P[b].isalnum(): b += 1
    if quoting(P, a, b): checked['the opinion quoting someone else'] += 1; return None
    st, en, cut = sentence(P, a, b)
    raw = P[st:en]
    lead = len(raw) - len(raw.lstrip())
    shown = spaces(raw)
    # offsets of the quoted words inside the whitespace-collapsed text
    qs = len(spaces(P[st:a] + 'x')) - 1 if a > st else 0
    qe = len(spaces(P[st:b] + 'x')) - 1 if b < en else len(shown)
    qs, qe = max(0, min(qs, len(shown))), max(0, min(qe, len(shown)))
    whole = ' '.join(spaces(p[0]) for op in d['ops'] for _, p in paras(op))
    uniq = whole.count(shown) == 1 and chk == 'opinion'
    checked[chk] += 1
    exact = find(P, text) is not None
    checked['word for word' if exact else 'with the later opinion\'s alterations'] += 1
    return [shown, qs, qe, cut, page_at(d, oi, pi, a), oi if uniq else None, oid(o) if uniq else None, chk]


cand = defaultdict(list)                      # justice id -> [(later decisions quoting, cid, kind, text)]
unattributed = 0
for cid, rec in KP.items():
    if cid not in S: continue
    for q in rec.get('q', []):
        text = q[0].lstrip('`').strip()
        kind, surname = (q[4] + ['', ''])[:2] if q[4] else ('', '')
        if not (QMIN <= len(text) <= QMAX): continue
        jid = writer(cid, kind, surname)
        if not jid: unattributed += 1; continue
        cand[jid].append((q[1], cid, kind, text))

quotes = {}
for jid, arr in cand.items():
    arr.sort(key=lambda x: (-x[0], x[1], x[3]))
    out, per_case, texts = [], defaultdict(int), []
    for n, cid, kind, text in arr:
        if len(out) >= QUOTES: break
        if per_case[cid] >= PER_CASE: continue
        v = verify(cid, kind, text, jid)
        if not v: continue
        nt = norm(v[0]).lower()
        if any(nt in t or t in nt for t in texts): continue        # the same passage, quoted at different lengths
        texts.append(nt); per_case[cid] += 1
        out.append([cid, kind, n] + v)
    if out: quotes[jid] = out

# ---- checks
for jid, rs in rows.items():
    for r in rs:
        if r[0] not in docs_meta: problems.append(f'{jid}: unknown doctrine {r[0]}')
        if r[2] > r[1] or r[3] + r[4] > r[1] - r[2] or r[5] > r[2]: problems.append(f'{jid} {r[0]}: counts do not add up {r[1:6]}')
        if r[9] and sum(r[9]) > r[1]: problems.append(f'{jid} {r[0]}: camp votes exceed votes')
        for cid in r[6] + r[7] + r[8]:
            if cid not in S: problems.append(f'{jid} {r[0]}: no case page for {cid}')
for jid, qs in quotes.items():
    for q in qs:
        if q[0] not in S: problems.append(f'{jid}: quote from unknown case {q[0]}')

n_rows = sum(len(v) for v in rows.values()); n_q = sum(len(v) for v in quotes.values())
print(f'doctrine rows: {n_rows} for {len(rows)} justices across {len(docs_meta)} doctrines')
print(f'passages: {n_q} for {len(quotes)} justices; checked {dict(checked)}; {unattributed} key passages with no single writer in the lineup')
miss = sorted(OP_ERR.items())[:5]
if OP_ERR: print(f'{len(OP_ERR)} opinion texts unreadable, e.g. {miss}')
if problems:
    print(f'{len(problems)} problem(s); nothing written:')
    for p in problems[:40]: print(' -', p)
    sys.exit(1)
if PROBE:
    for jid in ['john-marshall', 'oliver-wendell-holmes-jr', 'antonin-scalia', 'ruth-bader-ginsburg', 'john-g-roberts-jr']:
        if jid in quotes: print(jid, json.dumps(quotes[jid][:2], ensure_ascii=False)[:600])
        if jid in rows: print(jid, json.dumps(rows[jid][:2], ensure_ascii=False)[:400])
    print('probe: nothing written'); sys.exit(0)

# one small file per justice (about 4 KB), loaded by that justice's page; stale files of justices no longer covered go
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, '*.js')): os.remove(f)
total = 0
for jid in sorted(set(rows) | set(quotes)):
    rs = rows.get(jid, [])
    rec = {'generated': datetime.date.today().isoformat(), 'docs': {r[0]: docs_meta[r[0]] for r in rs},
           'd': rs, 'q': quotes.get(jid, [])}
    s = 'window.JUSTICE_PROFILES=Object.assign(window.JUSTICE_PROFILES||{},' + json.dumps({jid: rec}, ensure_ascii=False, separators=(',', ':')) + ');\n'
    open(os.path.join(OUT, jid + '.js'), 'w', encoding='utf-8').write(s)
    total += len(s.encode())
print(f'wrote {len(set(rows) | set(quotes))} files to {OUT} ({total // 1024} KB in all)')
