"""Law review articles that cite each statute section: reads the articles' CORE full texts (data/raw/core/txt/<id>.txt,
from core_harvest.py) for U.S. Code, federal rule and state code citations, with the same patterns, short-form rules and
year rules as the opinions (build_usc_cites.scan: "42 U.S.C. § 1983", "section 1983 of title 42", "Fed. R. Civ. P. 12";
a bare "§ 1983" only after a full cite of that number; the section must exist in the site's outlines). Regex only, no
model, no network. The text itself is never copied; only section keys and counts are kept.

    python scripts/article_statutes.py scan [--limit N]   # resumable; appends to data/raw/statute_art/hits.jsonl
    python scripts/article_statutes.py check [N]           # print N random article-section pairs with the citing words
    python scripts/article_statutes.py build               # writes docs/data/stat-art/ (below)

Outputs (docs/data/stat-art/, loaded by app-code.js on statute pages and by app.js on article pages)
  t-<title>.js   window.STAT_ART["42"] = {"1983": [[article id, citations, [subsections]], ...]}  most citations first
  a-<j>.js       window.STAT_ART_A["<journal>"] = {"<article id>": [["42/1983", citations], ...]}  one file per journal
  index.js       window.STAT_ART_INDEX = {"t": {"42": sections cited, ...}, "j": [journals with a file], "n": articles}
"""
import collections, glob, json, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_usc_cites as B  # noqa: E402  (chdirs to the repo root)

TXT = 'data/raw/core/txt'
RAW = 'data/raw/statute_art'
HITS = f'{RAW}/hits.jsonl'
OUT = 'docs/data/stat-art'


def articles():
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    return {a['id']: a for a in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['articles']}


def ocr_sub(p):
    """OCR reads a paragraph "(1)" as "(l)": the second level of a U.S. Code subsection path is always a number."""
    parts = p.split('/')
    if len(parts) > 1 and parts[1] == 'l' and re.fullmatch(r'[a-z]', parts[0]):
        parts[1] = '1'
    return '/'.join(parts)


def done_ids():
    ids = set()
    if os.path.exists(HITS):
        for line in open(HITS, encoding='utf-8'):
            try:
                ids.add(json.loads(line)['id'])
            except Exception:
                pass   # a line cut short by a stopped run: that article is scanned again
    return ids


def scan(limit):
    os.makedirs(RAW, exist_ok=True)
    A = articles()
    keys = B.code_keys()
    if len(keys) < 60000:
        sys.exit(f'Only {len(keys)} code sections in docs/data/usc: the outlines are missing.')
    done = done_ids()
    todo = sorted(f[:-4] for f in os.listdir(TXT) if f.endswith('.txt') and f[:-4] in A and f[:-4] not in done)
    if limit:
        todo = todo[:limit]
    print(f'{len(done)} articles already scanned, {len(todo)} to scan', flush=True)
    with open(HITS, 'a', encoding='utf-8') as out:
        for i, aid in enumerate(todo, 1):
            text = open(f'{TXT}/{aid}.txt', encoding='utf-8', errors='replace').read()
            y = A[aid].get('y')
            h = B.scan(text, int(y) if y else None, keys)
            rec = {'id': aid, 'h': {k: [v[0], sorted({ocr_sub(p) for p in v[1]})[:12]] for k, v in h.items()}}
            out.write(json.dumps(rec, separators=(',', ':')) + '\n')
            if i % 200 == 0:
                out.flush()
                print(f'{i}/{len(todo)}', flush=True)
    print(f'finished scanning {len(todo)} articles', flush=True)


def load_hits():
    H = {}
    for line in open(HITS, encoding='utf-8'):
        try:
            r = json.loads(line)
        except Exception:
            continue
        H[r['id']] = r['h']
    return H


def check(n):
    H = load_hits()
    pairs = [(aid, k) for aid, h in H.items() for k in h]
    random.seed(len(pairs))
    for aid, k in random.sample(pairs, min(n, len(pairs))):
        text = open(f'{TXT}/{aid}.txt', encoding='utf-8', errors='replace').read()
        t, sec = k.split('/', 1)
        m = re.search(re.escape(sec).replace(r'\-', '[-–‑]'), text)
        ctx = ' '.join(text[max(0, m.start() - 90):m.end() + 40].split()) if m else '(no literal match)'
        print(f'{aid}  {k}  x{H[aid][k][0]}\n    {ctx}\n')


def write(path, s):
    open(path, 'w', encoding='utf-8', newline='').write(s)


def build():
    A = articles()
    H = load_hits()
    os.makedirs(OUT, exist_ok=True)
    for p in glob.glob(f'{OUT}/*.js'):
        os.remove(p)
    by_title = collections.defaultdict(lambda: collections.defaultdict(list))
    by_j = collections.defaultdict(dict)
    for aid, h in H.items():
        if aid not in A or not h:
            continue
        for k, (n, subs) in h.items():
            t, sec = k.split('/', 1)
            by_title[t][sec].append([aid, n, subs])
        by_j[A[aid]['j']][aid] = sorted(([k, v[0]] for k, v in h.items()), key=lambda x: (-x[1], x[0]))
    year = lambda aid: -(A[aid].get('y') or 0)
    idx = {'t': {}, 'j': sorted(by_j), 'n': sum(len(v) for v in by_j.values())}
    for t, secs in by_title.items():
        o = {sec: sorted(rows, key=lambda r: (-r[1], year(r[0]), r[0])) for sec, rows in secs.items()}
        write(f'{OUT}/t-{t}.js', f'window.STAT_ART=window.STAT_ART||{{}};window.STAT_ART[{json.dumps(t)}]=' + json.dumps(o, separators=(',', ':')) + ';')
        idx['t'][t] = len(o)
    for j, arts in by_j.items():
        write(f'{OUT}/a-{j}.js', f'window.STAT_ART_A=window.STAT_ART_A||{{}};window.STAT_ART_A[{json.dumps(j)}]=' + json.dumps(arts, separators=(',', ':')) + ';')
    write(f'{OUT}/index.js', 'window.STAT_ART_INDEX=' + json.dumps(idx, separators=(',', ':')) + ';')
    pairs = sum(len(v) for t in by_title.values() for v in t.values())
    print(f'{idx["n"]} articles cite {sum(idx["t"].values())} sections ({pairs} article-section pairs) in {len(by_title)} titles; '
          f'{len(H)} articles scanned')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'scan':
        scan(int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 0)
    elif cmd == 'check':
        check(int(sys.argv[2]) if len(sys.argv) > 2 else 30)
    elif cmd == 'build':
        build()
    else:
        sys.exit(__doc__)
