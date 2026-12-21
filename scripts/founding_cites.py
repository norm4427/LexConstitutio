"""Supreme Court opinions that cite founding-era sources in the library (Federalist, Blackstone,
Story, Farrand, Elliot). Modeled on scripts/article_statutes.py.

    python scripts/founding_cites.py scan [--local] [--limit N]   # resumable; writes data/raw/founding_cites/hits.jsonl
    python scripts/founding_cites.py build                         # writes docs/data/founding-cites/

On the owner's PC (full opinion corpus): reads the site's own opinion shards, data/raw/op_r2/ (build_opinions_r2.py) plus
docs/data/op/. With --local (or when data/raw/op_r2 is absent): only docs/data/op/, to check the script and the page.
Each citation is credited to the opinion it sits in: the writer of the Court's opinion comes from the vote data, the writer
of a concurrence or dissent from its heading, matched only against the justices who sat in the case (blank when unsure).
Citations to William Blackstone's Reports and to Story's other Commentaries (equity, conflict of laws) are not counted.

Outputs (docs/data/founding-cites/, loaded on demand by docs/app-founding-cites.js):
  index.js     window.FOUNDING_CITES_INDEX = {"built": "...", "cases": N, "counts": {...}}
  <work>.js    window.FOUNDING_CITES["<work>"] = {"<key>": {"n": N, "dec": [[decade, count], ...],
               "j": [[justice, count], ...], "c": [[caseId, name, cite, year, justice, pin, sentence], ...]}}
"""
import collections, glob, json, os, re, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)

RAW = 'data/raw/founding_cites'
HITS = f'{RAW}/hits.jsonl'
OUT = 'docs/data/founding-cites'
OP_FULL = 'data/raw/op_r2'
MAX_CITES_PER_KEY = 40

# Founding-era citation patterns (strict, conservative to minimize false positives)
PATTERNS = [
    ('federalist', re.compile(r'\b(?:The\s+)?Federalist,?\s+(?:Nos?\.\s*)?(\d{1,2})\b(?:,?\s*(?:at\s+|pp?\.\s*)(\d{1,4}))?', re.I)),
    ('blackstone', re.compile(r"\b([1-4])\s+(?:W(?:m|illiam)?\.?\s+)?(?:Blackstone(?:['’]?s)?,?\s*(?:Comm(?:entaries)?\b\.?|(?=\*))|Bl\.?\s*Comm?\b\.?)(?:[^.;\n]{0,30}?(\*\s?\d{1,4}|\bp\.\s*\d{1,4}|\b\d{2,3}\b))?", re.I)),
    ('story', re.compile(r"\bStory(?:['’]?s)?,?\s+(?:Commentaries|Comm\.)(?!\s+on\s+(?!the\s+Const))(?:\s+on\s+the\s+Const(?:itution|\.)(?:\s+of\s+the\s+United\s+States)?)[^.;\n]{0,35}?§§?\s*(\d{1,4})", re.I)),
    ('farrand', re.compile(r"\b([1-4])\s+(?:M(?:ax)?\.?\s+)?Farrand(?:['’]?s)?,?\s+(?:The\s+)?Records?\b(?:\s+of\s+the\s+Federal\s+Convention)?(?:[^.;\n]{0,25}?\b(?:at\s+|pp?\.\s*)?(\d{1,3})\b)?", re.I)),
    ('elliot', re.compile(r"\b([1-5])\s+(?:J(?:onathan)?\.?\s+)?Elliot(?:['’]?s)?,?\s+(?:The\s+)?Debates\b(?:[^.;\n]{0,25}?\b(?:at\s+|pp?\.\s*)?(\d{1,3})\b)?", re.I)),
]


ABBR = re.compile(r"(?:^|[\s(\[“\"])(?:[A-Z]|pp?|Nos?|e\.\s?g|i\.\s?e|cf|Cf|See|v|vs|Const|Comm?|Commentaries|Bl|U\.\s?S|S\.\s?Ct|Ct|ed|eds|rev|Id|id|Ibid|Mr|Mrs|Dr|Sess|Cong|Rec|Stat|Art|art|Amdt|cl|ch|c|n|nn|vol|Vol|Rep|Fed|L|Rev|supra|infra|al|etc|St|Jr|Sr|App|Ann|Cir|Cl|Ch)\.$")


def sentence_at(text, start, end):
    """The sentence around [start, end], word for word; one that runs long is cut at a word with an ellipsis."""
    ends = [m.end() for m in re.finditer(r'[.?!][”"’\'\])]*(?=\s+[“"‘\[(]?[A-Z])|\n', text[max(0, start - 1200):end + 1200])
            if text[max(0, start - 1200):][m.start()] == '\n' or not ABBR.search(text[max(0, start - 1200):][max(0, m.start() - 14):m.start() + 1])]
    base = max(0, start - 1200)
    lo = max([base + e for e in ends if base + e <= start], default=base)
    hi = min([base + e for e in ends if base + e >= end], default=min(len(text), end + 1200))
    pre = post = ''
    if start - lo > 200:
        lo = text.find(' ', start - 200) + 1
        pre = '… '
    if hi - end > 160:
        hi = text.rfind(' ', end, end + 160)
        hi = hi if hi > 0 else end
        post = ' …'
    return pre + re.sub(r'\s+', ' ', text[lo:hi]).strip() + post


def scan_text(text):
    """Return list of (work, key, pin, sentence)."""
    found = []
    seen = set()
    for work, rx in PATTERNS:
        for m in rx.finditer(text):
            if work == 'federalist':
                n = int(m.group(1))
                if not (1 <= n <= 85):
                    continue
                key = str(n)
                pin = m.group(2) or ''
            elif work == 'blackstone':
                vol = m.group(1)
                pin = (m.group(2) or '').strip()
                key = f'v{vol}'
            elif work == 'story':
                sec = m.group(1)
                key = f's{sec}'
                pin = f'§ {sec}'
            elif work == 'farrand':
                vol = m.group(1)
                pin = m.group(2) or ''
                key = f'v{vol}'
            elif work == 'elliot':
                vol = m.group(1)
                pin = m.group(2) or ''
                key = f'v{vol}'
            else:
                continue
            dk = (work, key, m.start() // 120)
            if dk in seen:
                continue
            seen.add(dk)
            found.append((work, key, pin, sentence_at(text, m.start(), m.end())))
    return found


def case_meta():
    s = open('docs/data/scotus.js', encoding='utf-8').read()
    sc = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    by_id = {c['id']: c for c in sc.get('cases') or []}
    author, sat = {}, {}
    vp = 'docs/data/votes.js'
    if os.path.exists(vp):
        vs = open(vp, encoding='utf-8').read()
        V = json.loads(vs[vs.index('=') + 1:].rstrip().rstrip(';'))
        jnames = [x[0] for x in V.get('j') or []]
        for cid, row in (V.get('c') or {}).items():
            sat[cid] = [jnames[ji] for ji, _ in (row[2] or []) + (row[3] or []) if ji < len(jnames)]
            for ji, flag in (row[2] or []):
                if flag == 1 and ji < len(jnames):
                    author[cid] = jnames[ji]
                    break
    return by_id, author, sat


CHIEFS = [(2005, 'Roberts'), (1986, 'Rehnquist'), (1969, 'Burger'), (1953, 'Warren'), (1946, 'Vinson')]


def surname(n):
    return re.sub(r',?\s+(Jr|Sr|II|III)\.?$', '', n).split()[-1]


def writer(heading, sitting, year):
    """The justice a separate opinion's heading names, among those who sat in the case; '' unless exactly one fits."""
    first = re.split(r'\bwith whom\b|\bjoin', heading or '', maxsplit=1, flags=re.I)[0]
    low = re.sub(r'[^a-z]+', ' ', first.lower().replace('’', '').replace("'", ''))
    fits = [n for n in sitting if re.sub(r'[^a-z]', '', surname(n).lower()) in low.split()]
    if not fits and re.search(r'\bchief justice\b', low):
        ch = next((c for y, c in CHIEFS if year >= y), '')
        # the Term in which the chief changed is left blank rather than guessed
        if not any(y == year for y, _ in CHIEFS):
            fits = [n for n in sitting if surname(n) == ch]
    return fits[0] if len(fits) == 1 else ''


def iter_ops(local):
    """(case id, [(kind, heading, text)]) for every opinion shard; a case in both places is read once."""
    seen = set()
    files = sorted(glob.glob('docs/data/op/*.js')) + ([] if local else sorted(glob.glob(f'{OP_FULL}/*.js')))
    for fp in files:
        raw = open(fp, encoding='utf-8').read()
        m = re.search(r'window\.OPINIONS\["([^"]+)"\]\s*=', raw)
        if not m or m.group(1) in seen:
            continue
        try:
            d = json.loads(raw[m.end():].rstrip().rstrip(';'))
        except ValueError:
            continue
        seen.add(m.group(1))
        yield m.group(1), [(o.get('k') or '', o.get('a') or '',
                            '\n'.join(p[0] for p in o.get('p') or [] if p and isinstance(p[0], str))) for o in d.get('ops') or []]


def done_ids():
    ids = set()
    if os.path.exists(HITS):
        for line in open(HITS, encoding='utf-8'):
            try:
                ids.add(json.loads(line)['id'])
            except Exception:
                pass
    return ids


def scan(use_local=False, limit=0):
    os.makedirs(RAW, exist_ok=True)
    local = use_local or not os.path.isdir(OP_FULL)
    done = done_ids()
    n = hits_total = 0
    with open(HITS, 'a', encoding='utf-8') as out:
        for cid, ops in iter_ops(local):
            if cid in done:
                continue
            res = [[k, a, *h] for k, a, text in ops for h in scan_text(text)]
            hits_total += len(res)
            # cases without a citation are recorded too, so a rerun reads only new opinions
            out.write(json.dumps({'id': cid, 'h': res}, ensure_ascii=False, separators=(',', ':')) + '\n')
            n += 1
            if limit and n >= limit:
                break
            if n % 1000 == 0:
                out.flush()
                print(f'scanned {n} cases ({hits_total} hits)', flush=True)
    print(f'finished scanning {n} cases ({hits_total} citation hits)')


def build():
    if not os.path.exists(HITS):
        sys.exit('No hits file yet. Run: python scripts/founding_cites.py scan')
    by_id, author, sat = case_meta()
    os.makedirs(OUT, exist_ok=True)
    works = collections.defaultdict(lambda: collections.defaultdict(list))
    cases_seen, scanned = set(), 0
    for line in open(HITS, encoding='utf-8'):
        try:
            rec = json.loads(line)
        except Exception:
            continue
        cid = rec['id']
        scanned += 1
        c = by_id.get(cid)
        if not c or not rec.get('h'):
            continue
        yr = int(str(c.get('y') or (c.get('dec') or '')[:4] or 0) or 0)
        nm = c.get('n') or cid
        cit = c.get('cit') or ''
        cases_seen.add(cid)
        for kind, head, work, key, pin, sent in rec['h']:
            who = author.get(cid, '') if kind == 'majority' else writer(head, sat.get(cid, []), yr)
            role = {'dissent': 'dissent', 'concurrence': 'concurrence', 'part': 'concurring and dissenting in part'}.get(kind, '')
            works[work][key].append([cid, nm, cit, yr, who, pin, sent, role])

    counts = {}
    for work, kmap in sorted(works.items()):
        out_w = {}
        tot = 0
        for key, rows in kmap.items():
            # one row per opinion (a case's majority and dissent count separately), keeping its first match
            dedup, seen = [], set()
            for r in rows:
                k = (r[0], r[4], r[7])
                if k in seen:
                    continue
                seen.add(k)
                dedup.append(r)
            dedup.sort(key=lambda r: (-(r[3] or 0), r[1]))
            dec_c = collections.Counter((r[3] // 10) * 10 for r in dedup if r[3])
            jus_c = collections.Counter(r[4] for r in dedup if r[4])
            out_w[key] = {
                'n': len(dedup),
                'dec': sorted([d, n] for d, n in dec_c.items()),
                'j': jus_c.most_common(12),
                'c': dedup[:MAX_CITES_PER_KEY],
            }
            tot += len(dedup)
        counts[work] = tot
        s = 'window.FOUNDING_CITES=window.FOUNDING_CITES||{};window.FOUNDING_CITES["%s"]=%s;' % (
            work, json.dumps(out_w, ensure_ascii=False, separators=(',', ':')),
        )
        open(os.path.join(OUT, f'{work}.js'), 'w', encoding='utf-8').write(s)

    idx = {'built': time.strftime('%Y-%m-%d'), 'cases': len(cases_seen), 'counts': counts,
           'src': f'Matched automatically in the text of {scanned:,} Supreme Court cases.'}
    open(os.path.join(OUT, 'index.js'), 'w', encoding='utf-8').write(
        'window.FOUNDING_CITES_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';'
    )
    print('built founding-cites:', counts, 'cases:', len(cases_seen))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'scan'
    if cmd == 'scan':
        lim = 0
        if '--limit' in sys.argv:
            lim = int(sys.argv[sys.argv.index('--limit') + 1])
        scan(use_local='--local' in sys.argv, limit=lim)
    elif cmd == 'build':
        build()
    else:
        sys.exit('usage: python scripts/founding_cites.py [scan [--local] [--limit N] | build]')
