"""Supreme Court opinions that cite founding-era sources in the library (Federalist, Blackstone,
Story, Farrand, Elliot). Modeled on scripts/article_statutes.py.

    python scripts/founding_cites.py scan [--local] [--limit N]   # resumable; writes data/raw/founding_cites/hits.jsonl
    python scripts/founding_cites.py build                         # writes docs/data/founding-cites/

On the owner's PC (full opinion corpus): reads data/raw/cap/scotus_compact.json if present.
With --local (or when scotus_compact.json is absent): scans docs/data/op/*.js so the script and UI
can be verified locally without the bulk corpus.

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
CAP_COMPACT = 'data/raw/cap/scotus_compact.json'
MAX_CITES_PER_KEY = 40

# Founding-era citation patterns (strict, conservative to minimize false positives)
PATTERNS = [
    ('federalist', re.compile(r'\b(?:The\s+)?Federalist\s+(?:No\.\s*)?(\d{1,2})\b(?:,?\s*(?:at\s+|pp?\.\s*)?(\d{1,4}))?', re.I)),
    ('blackstone', re.compile(r'\b([1-4])\s+(?:W\.\s+)?(?:Blackstone|Bl\.?\s*Comm\.?)(?:,\s*Commentaries)?(?:[^.;\n]{0,30}?(\*\d{1,4}|\bp\.\s*\d{1,4}|\b\d{2,4}))?', re.I)),
    ('story', re.compile(r'\b(?:[1-3]\s+)?(?:J\.\s+)?Story,?\s+Commentaries(?:\s+on\s+the\s+Constitution)?(?:[^.;\n]{0,35}?§§?\s*(\d{1,4}))', re.I)),
    ('farrand', re.compile(r'\b([1-4])\s+(?:M\.\s+)?Farrand,?\s+Records(?:\s+of\s+the\s+Federal\s+Convention)?(?:[^.;\n]{0,25}?\b(?:at\s+|pp?\.\s*)?(\d{1,4}))?', re.I)),
    ('elliot', re.compile(r'\b([1-5])\s+(?:J\.\s+)?Elliot(?:\'s|s)?,?\s+Debates(?:[^.;\n]{0,25}?\b(?:at\s+|pp?\.\s*)?(\d{1,4}))?', re.I)),
]


def sentence_at(text, start, end):
    """Extract a clean verbatim sentence snippet around [start, end]."""
    lo = max(0, text.rfind('. ', 0, start) + 2 if text.rfind('. ', 0, start) >= 0 else max(0, start - 140))
    hi_dot = text.find('. ', end)
    hi = hi_dot + 1 if 0 <= hi_dot <= end + 220 else min(len(text), end + 180)
    snip = re.sub(r'\s+', ' ', text[lo:hi]).strip()
    return snip[:360]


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
    j_author = {}
    vp = 'docs/data/votes.js'
    if os.path.exists(vp):
        vs = open(vp, encoding='utf-8').read()
        V = json.loads(vs[vs.index('=') + 1:].rstrip().rstrip(';'))
        jnames = [x[0] for x in V.get('j') or []]
        for cid, row in (V.get('c') or {}).items():
            for ji, flag in (row[2] or []):
                if flag == 1 and ji < len(jnames):
                    j_author[cid] = jnames[ji]
                    break
    return by_id, j_author


def iter_local_ops():
    for fp in sorted(glob.glob('docs/data/op/*.js')):
        raw = open(fp, encoding='utf-8').read()
        try:
            idx = raw.index('=', raw.index(']'))
            d = json.loads(raw[idx + 1:].rstrip().rstrip(';'))
        except Exception:
            continue
        cid = os.path.basename(fp)[:-3].replace('_', '/', 1)
        txt = '\n'.join(p[0] for o in d.get('ops') or [] for p in o.get('p') or [] if p and isinstance(p[0], str))
        yield cid, txt


def iter_cap_ops():
    """Full corpus on the owner's PC."""
    with open(CAP_COMPACT, encoding='utf-8') as f:
        for line in f:
            try:
                r = json.loads(line)
            except Exception:
                continue
            cid = r.get('id') or r.get('cid') or ''
            txt = r.get('text') or r.get('txt') or ''
            if cid and txt:
                yield cid, txt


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
    src = iter_local_ops() if (use_local or not os.path.exists(CAP_COMPACT)) else iter_cap_ops()
    done = done_ids()
    n = 0
    hits_total = 0
    with open(HITS, 'a', encoding='utf-8') as out:
        for cid, text in src:
            if cid in done:
                continue
            res = scan_text(text)
            if res:
                hits_total += len(res)
                out.write(json.dumps({'id': cid, 'h': res}, ensure_ascii=False, separators=(',', ':')) + '\n')
            n += 1
            if limit and n >= limit:
                break
            if n % 250 == 0:
                out.flush()
                print(f'scanned {n} opinions ({hits_total} hits)', flush=True)
    print(f'finished scanning {n} opinions ({hits_total} citation hits)')


def build():
    if not os.path.exists(HITS):
        sys.exit('No hits file yet. Run: python scripts/founding_cites.py scan')
    by_id, j_author = case_meta()
    os.makedirs(OUT, exist_ok=True)
    works = collections.defaultdict(lambda: collections.defaultdict(list))
    cases_seen = set()
    for line in open(HITS, encoding='utf-8'):
        try:
            rec = json.loads(line)
        except Exception:
            continue
        cid = rec['id']
        c = by_id.get(cid) or {}
        yr = int(str(c.get('y') or (c.get('dec') or '')[:4] or 0) or 0)
        just = j_author.get(cid, '')
        nm = c.get('n') or cid
        cit = c.get('cit') or ''
        cases_seen.add(cid)
        for work, key, pin, sent in rec.get('h') or []:
            works[work][key].append([cid, nm, cit, yr, just, pin, sent])

    counts = {}
    for work, kmap in sorted(works.items()):
        out_w = {}
        tot = 0
        for key, rows in kmap.items():
            # deduplicate per case keeping first match
            dedup, seen = [], set()
            for r in rows:
                if r[0] in seen:
                    continue
                seen.add(r[0])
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
           'src': 'Local docs/data/op/ sample (run scripts/founding_cites.py scan on PC for full corpus)' if not os.path.exists(CAP_COMPACT) else 'Full Supreme Court opinion corpus'}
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
