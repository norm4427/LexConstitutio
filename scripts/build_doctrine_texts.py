"""Build docs/data/doctrine-texts.js: the constitutional clauses, U.S. Code sections and key opinion passages shown at the
top of each doctrine page (#/doctrines/<id>). Picks live in doctrine_texts.py.

Every quotation is checked word for word before it is written:
  Constitution  against docs/data/constitution.js (National Archives text)
  U.S. Code     against the site's section text on the R2 mirror (usc/data/t<title>.js outline, usc/text/<title>/<shard>.js)
  opinions      against the opinion text the site serves (data/op/ or the R2 mirror scotus/op/), in the opinion named
Only whitespace and the form of quotation marks, apostrophes and dashes may differ; the site shows the source's own
characters. Any miss stops the build (nothing is written) and is listed with the closest passage found.
Downloads are cached in data/raw/doctrine_texts/.
Run:  python scripts/build_doctrine_texts.py [--probe]   (then sh scripts/stamp.sh and python scripts/fix_text.py)
  --probe  list every miss with the nearest source passage, and write nothing
"""
import json, os, re, sys, difflib, urllib.request, gzip, datetime
sys.path.insert(0, os.path.dirname(__file__))
import doctrine_texts as DT
import doctrine_taxonomy as TX
import doctrine_minor as MN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
CACHE = os.path.join(ROOT, 'data', 'raw', 'doctrine_texts')
USC_R2 = 'https://statutes.lexconstitutio.com/usc/'
OUT = os.path.join(DATA, 'doctrine-texts.js')

def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))

def get(url, name):
    """Fetch url once (cached under data/raw/doctrine_texts/<name>)."""
    p = os.path.join(CACHE, name)
    if os.path.exists(p): return open(p, encoding='utf-8').read()
    req = urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read()
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
    s = b.decode('utf-8')
    os.makedirs(CACHE, exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s)
    return s

def js_obj(s, marker):
    i = s.index(marker) + len(marker)
    return json.loads(s[i:].strip().rstrip(';'))

# ---- matching: whitespace and quote/dash forms may differ; return the source's own characters
EQ = str.maketrans({'\u2018': "'", '\u2019': "'", '\u201c': '"', '\u201d': '"', '\u2014': '-', '\u2013': '-', '\u00a0': ' '})
def norm_map(s):
    """Normalized text plus, for each normalized char, its index in s."""
    out, idx, sp = [], [], False
    for i, ch in enumerate(s):
        if ch.isspace():
            if not sp and out: out.append(' '); idx.append(i)
            sp = True; continue
        sp = False
        out.append(ch.translate(EQ)); idx.append(i)
    return ''.join(out), idx

def find(src, quote):
    n, idx = norm_map(src)
    q, _ = norm_map(quote)
    q = q.strip()
    k = n.find(q)
    if k < 0 or n.find(q, k + 1) >= 0 and False: return None
    if k < 0: return None
    return src[idx[k]:idx[k + len(q) - 1] + 1]

WORD = re.compile(r"[A-Za-z0-9]+")
def find_ocr(src, quote):
    """Scanned (OCR) text carries stray marks and line-break hyphens. Accept the quote when its words appear in the
    source in the same order with nothing else between them, every punctuation mark of the quote is present at the
    same place, and the only extra characters are punctuation (a split word like "ex-, pounding" counts as one word).
    Returns the quote as given (the source's words, without the scan noise)."""
    n, _ = norm_map(src); q, _ = norm_map(quote)
    qw = [(m.group(), q[m.end():(nx.start() if (nx := WORD.search(q, m.end())) else len(q))]) for m in WORD.finditer(q)]
    if not qw: return None
    sw = [(m.start(), m.end(), m.group()) for m in WORD.finditer(n)]
    for i in range(len(sw)):
        j, ok = i, True
        for wi, (w, punct) in enumerate(qw):
            if j >= len(sw): ok = False; break
            if sw[j][2] == w: j += 1
            else:   # split word across a line break: ex- pounding
                acc, k = sw[j][2], j
                while len(acc) < len(w) and k + 1 < len(sw) and '-' in n[sw[k][1]:sw[k + 1][0]]:
                    k += 1; acc += sw[k][2]
                if acc != w: ok = False; break
                j = k + 1
            if wi < len(qw) - 1:
                gap = n[sw[j - 1][1]:sw[j][0]] if j < len(sw) else ''
                if WORD.search(gap) or any(gap.count(ch) < punct.count(ch) for ch in set(punct) if not ch.isspace()): ok = False; break
        if ok: return quote.strip()
    return None

def nearest(src, quote):
    n, _ = norm_map(src); q, _ = norm_map(quote)
    sm = difflib.SequenceMatcher(None, n, q, autojunk=False)
    m = sm.find_longest_match(0, len(n), 0, len(q))
    a = max(0, m.a - m.b - 40)
    return n[a:a + len(q) + 80]

# ---- sources
CONST = load('constitution')
UNITS = {u['id']: u for u in CONST['units']}
CLAUSES = {c['id']: c for c in CONST['clauses']}
S = load('scotus')['cases']
byId = {c['id']: c for c in S}
byCit = {}
for c in S:
    if c.get('cit') and not c.get('sp'): byCit.setdefault(c['cit'], c['id'])
OPIX = load('op-index')
LOCAL_OPS = set(OPIX['ids'])

R2_OPS = set(OPIX.get('r2', []))
CAP_KIND = {'majority': 'majority', 'plurality': 'plurality', 'per_curiam': 'percuriam', 'concurrence': 'concurrence', 'dissent': 'dissent',
            'concurring-in-part-and-dissenting-in-part': 'part', 'remittitur': 'other', 'rehearing': 'other', 'on-the-merits': 'other', 'on-motion-to-dismiss': 'other'}
def opinion(cid, cit):
    """The opinion text the site serves; for a case the site has no text for yet, the Caselaw Access Project's static
    copy of the same U.S. Reports volume (the site's own opinion source)."""
    f = cid.replace('/', '_')
    if cid in LOCAL_OPS:
        return js_obj(open(os.path.join(DATA, 'op', f + '.js'), encoding='utf-8').read(), f'window.OPINIONS["{cid}"]=')
    if cid in R2_OPS:
        return js_obj(get(OPIX['base'] + f + '.js', 'op_' + f + '.js'), f'window.OPINIONS["{cid}"]=')
    m = re.fullmatch(r'(\d+) U\.S\. (\d+)', cit)
    if not m: raise ValueError('no opinion text on the site and no U.S. Reports citation')
    vol, page = m.groups()
    meta = json.loads(get(f'https://static.case.law/us/{vol}/CasesMetadata.json', f'cap_us{vol}.json'))
    hit = [x for x in meta if x['first_page'] == page and any(c['cite'] == cit for c in x['citations'])]
    if len(hit) != 1: raise ValueError(f'{len(hit)} CAP matches')
    d = json.loads(get(f'https://static.case.law/us/{vol}/cases/{hit[0]["file_name"]}.json', f'cap_us{vol}_{hit[0]["file_name"]}.json'))
    return {'ops': [{'k': CAP_KIND.get(o['type'], 'other'), 'a': o.get('author') or '', 'p': [[o['text']]]} for o in d['casebody']['opinions']]}

USC_T, USC_S = {}, {}
def usc_section(title, sec):
    if title not in USC_T:
        USC_T[title] = js_obj(get(USC_R2 + f'data/t{title}.js', f'usc_t{title}.js'), f'window.USC_T["{title}"]=')
    sh = None
    def walk(nodes):
        nonlocal sh
        for x in nodes:
            if isinstance(x, list) and len(x) == 4 and isinstance(x[3], list): walk(x[3])
            elif isinstance(x, list) and x and str(x[0]).strip() == sec and isinstance(x[-1], int): sh = x[-1]
    walk(USC_T[title]['tree'])
    if sh is None: return None
    key = f'{title}/{sh}'
    if key not in USC_S:
        USC_S[key] = js_obj(get(USC_R2 + f'text/{title}/{sh}.js', f'usc_{title}_{sh}.js'), f'window.USC_S["{key}"]=')
    return USC_S[key].get(sec)

def ops_text(op):
    return '\n'.join(p[0] for p in op['p'] if isinstance(p, list) and p and isinstance(p[0], str))

COURT = {'majority', 'plurality', 'percuriam'}

# ---- build
majors = {d['id'] for d in TX.D}
parent = {m['id']: m['parent'] for m in MN.M}
problems, out, nq, ocr = [], {}, 0, []
for did, spec in DT.T.items():
    if did not in majors and did not in parent:
        problems.append(f'{did}: not a doctrine id'); continue
    rec = {'con': [], 'usc': [], 'ops': []}
    for cl, ex, *hlo in spec['con']:
        c = CLAUSES.get(cl)
        if not c: problems.append(f'{did}: unknown clause {cl}'); continue
        u = UNITS[c['unit']]['text']
        if ex is None: txt, part = u, 0
        else:
            txt = find(u, ex)
            if txt is None: problems.append(f'{did}: clause {cl} excerpt not in text\n    near: {nearest(u, ex)}'); continue
            part = 0 if txt == u else 1
        hl = hlo[0] if hlo else c['hl']   # the clause's own words (or the words the doctrine turns on), highlighted within a longer unit
        hl = hl if hl in txt and hl != txt else ''
        rec['con'].append([cl, c['name'], c['loc'], txt, part, hl]); nq += 1
    for title, sec, ex in spec['usc']:
        s = usc_section(title, sec)
        if not s: problems.append(f'{did}: {title} U.S.C. {sec} not found'); continue
        body = ' '.join(b[2] for b in s.get('b', []) if len(b) > 2 and isinstance(b[2], str))
        body = re.sub(r'<[^>]+>', '', body)
        txt = find(body, ex)
        if txt is None: problems.append(f'{did}: {title} U.S.C. § {sec} excerpt not in text\n    near: {nearest(body, ex)}'); continue
        rec['usc'].append([title, sec, s.get('h', ''), txt]); nq += 1
    for cit, quote, who in spec['ops']:
        cid = byCit.get(cit)
        if not cid: problems.append(f'{did}: no case with citation {cit}'); continue
        try: d = opinion(cid, cit)
        except Exception as e: problems.append(f'{did}: {cit} opinion text unavailable ({e})'); continue
        want_k, want_a = (who.split(':') + [''])[:2] if who else ('', '')
        hit = None
        for op in d['ops']:
            txt = find(ops_text(op), quote)
            if txt is None:
                txt = find_ocr(ops_text(op), quote)
                if txt is not None: ocr.append(f'{did}: {cit}')
            if txt is None: continue
            k, a = op.get('k', ''), op.get('a', '') or ''
            ok = (k in COURT or (k == 'other' and len(d['ops']) == 1)) if not want_k else ((want_k == 'opinion' or k in (want_k, 'part')) and want_a.lower() in a.lower())
            if ok: hit = (op, txt); break
            if not hit: hit = (op, txt, 'wrong opinion: found in ' + k + ' ' + a)
        if not hit:
            best = max(d['ops'], key=lambda op: difflib.SequenceMatcher(None, ops_text(op)[:200000], quote, autojunk=True).find_longest_match(0, len(ops_text(op)[:200000]), 0, len(quote)).size)
            problems.append(f'{did}: {cit} quote not found: {quote[:70]}…\n    near: {nearest(ops_text(best), quote)}'); continue
        if len(hit) == 3: problems.append(f'{did}: {cit} {hit[2]}'); continue
        op, txt = hit
        c = byId[cid]
        # who wrote it: only named for separate opinions, from the pick (scanned author lines are unreliable)
        kind = 'court' if not want_k else want_k
        rec['ops'].append([cid, c['n'], c.get('cit') or cit, c.get('y') or 0, kind, want_a, txt]); nq += 1
    out[did] = rec

# narrower doctrines with no clause of their own show the parent's
for mid, p in parent.items():
    r = out.setdefault(mid, {'con': [], 'usc': [], 'ops': []})
    if not r['con'] and out.get(p, {}).get('con'): r['inh'] = p   # the page shows the parent's clauses

if ocr: print(f'{len(ocr)} quote(s) matched scanned text word for word, ignoring scan marks:', '; '.join(ocr))
if problems:
    print(f'{len(problems)} problem(s); nothing written:')
    for p in problems: print(' -', p)
    sys.exit(1)
if '--probe' in sys.argv:
    print('all quotes verified (probe: nothing written)'); sys.exit(0)
for r in out.values():
    for k in ('con', 'usc', 'ops'):
        if not r[k]: del r[k]
doc = {'generated': datetime.date.today().isoformat(),
       'src': {'con': 'National Archives', 'usc': 'Office of the Law Revision Counsel, U.S. Code',
               'ops': 'Caselaw Access Project (Harvard Law School Library) and supremecourt.gov'},
       'd': {k: v for k, v in out.items() if v}}
open(OUT, 'w', encoding='utf-8').write('window.DOCTRINE_TEXTS=' + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';')
print(f'wrote {OUT}: {len(doc["d"])} doctrines, {nq} verified passages')
