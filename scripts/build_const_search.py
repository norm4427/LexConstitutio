"""Search inside the 50 state constitutions (#/code/constitutions, docs/app-const-search.js): "right to fish" finds every state's section
on it, in its own words.

    python scripts/build_const_search.py --fetch    # the constitutions as the reader shows them (#/code/<st>cons, R2) -> data/raw/state-const-text/
    python scripts/build_const_search.py            # -> site-data/const-search/ (R2) and docs/data/const-search-meta.js
    python scripts/build_const_search.py --check    # the built index holds every state, and known sections are where they should be

Run both after a state constitution is rebuilt. A section is cut into pieces of whole paragraphs, so a result shows the words that
match; repealed and empty sections are left out. The words are split, shortened to a stem and stored as in scripts/build_points_index.py:
  p-<n>.js  SC_P[n] = {"word": [pieces with it, "postings"]}
  d-<n>.js  SC_D[n] = [[text, "Art. I, § 28", state, section key, 0, heading, decisions of the state's high court citing it], ...]
"""
import argparse, collections, concurrent.futures, hashlib, html, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
from build_fulltext_index import words, fnv, LEVELS, K1, B  # noqa: E402  one tokenizer for every index
from build_article_text_search import postings  # noqa: E402
from build_points_index import stem  # noqa: E402
from build_case_passages import load_js  # noqa: E402
import build_state_const_cites as cc  # noqa: E402

RAW, OUT, META = 'data/raw/state-const-text', 'site-data/const-search', 'docs/data/const-search-meta.js'
SHARDS, BLOCK, PIECE = 256, 8, 900
GONE = re.compile(r'^\W*(?:repealed|reserved|omitted|expired|deleted|vacant|blank|superseded|\[?no text)\b', re.I)


def states():
    with open('data/state-const/reader-keys.json', encoding='utf-8') as f:
        return sorted(json.load(f))


def fetch(st):
    def obj(url):
        return json.loads(re.search(r'\]\s*=\s*(\{.*\});?\s*$', cc.get(url).decode('utf-8'), re.S).group(1))
    O, keys = obj(f'{cc.R2_CODE}t{st}cons.js'), []

    def walk(nodes, part):
        for n in nodes:
            if isinstance(n[3], list):
                walk(n[3], n[2] or part)
            else:
                keys.append((n[0], n[3], part))
    walk(O['tree'], '')
    T = {}
    for i in sorted({k[1] for k in keys}, key=str):
        T.update(obj(f'{cc.R2_TEXT}{st}cons/{i}.js'))
    rows = [{'k': k, 'part': part, 'n': T[k].get('n') or '', 'h': T[k].get('h') or '', 'st': T[k].get('st') or '', 'b': [x[2] or '' for x in T[k].get('b') or []]} for k, _, part in keys if k in T]
    os.makedirs(RAW, exist_ok=True)
    with open(f'{RAW}/{st}.json', 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False)
    return st, len(rows)


def plain(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xad', '')).strip()


def pieces(ps):
    """whole paragraphs together up to PIECE letters; a longer paragraph is cut at its sentences"""
    parts = []
    for p in ps:
        parts += [p] if len(p) <= PIECE else re.split(r'(?<=[.;:]) (?=[A-Z("“])', p)
    out = []
    for p in parts:
        if out and len(out[-1]) + len(p) < PIECE:
            out[-1] += ' ' + p
        else:
            out.append(p)
    return out


def label(st, r):
    if r['k'] == 'Preamble':
        return 'Preamble'
    n = r['n'].strip().rstrip('.')
    return re.sub(r'(§ \d+)0$', r'\1', n) if st == 'mt' else n      # the reader files Montana's § 17 as 170, as its code does


def build():
    cites = load_js('docs/data/state-const/index.js')
    P, D, sizes, span, secs = collections.defaultdict(list), [], [], {}, 0
    for st in states():
        with open(f'{RAW}/{st}.json', encoding='utf-8') as f:
            rows = json.load(f)
        first = len(D)
        for r in rows:
            ps, h = [x for x in map(plain, r['b']) if x], plain(r['h'])
            if not ps or GONE.match(h) or GONE.match(ps[0]) and len(' '.join(ps)) < 400:
                continue
            if h.endswith('…'):      # only the first words of the section, where a state prints no heading
                h = ''
            secs += 1
            n = cites.get(st, {}).get('k', {}).get(r['k'], 0)
            for x in pieces(ps):
                ws = [stem(w) for w in words(f'{h} {h} {x}')]
                for w, c in collections.Counter(ws).items():
                    P[w].append((len(D), c, [0]))
                sizes.append(len(ws))
                D.append([x, label(st, r), st, r['k'], 0, h, n])
        while len(D) % BLOCK:       # a state starts a new file, so one state's results need only its own
            D.append(['', '', st, '', 0, '', 0])
            sizes.append(0)
        span[st] = [first, len(D)]
    avg = sum(sizes) / sum(1 for x in sizes if x)
    norm = [K1 * (1 - B + B * x / avg) for x in sizes]
    files, shards = {}, collections.defaultdict(dict)
    for w, L in P.items():
        shards[fnv(w) % SHARDS][w] = [len(L), postings(L, norm, len(D))]
    say = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    for k in range(SHARDS):
        files[f'p-{k}.js'] = f'window.SC_P=window.SC_P||{{}};SC_P[{k}]={say(shards.get(k, {}))};'
    for b in range(0, len(D), BLOCK):
        files[f'd-{b // BLOCK}.js'] = f'window.SC_D=window.SC_D||{{}};SC_D[{b // BLOCK}]={say(D[b:b + BLOCK])};'
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f not in files:
            os.remove(f'{OUT}/{f}')
    seen = hashlib.md5()
    for f, s in files.items():
        seen.update(s.encode())
        with open(f'{OUT}/{f}', 'w', encoding='utf-8', newline='\n') as g:
            g.write(s)
    meta = {'v': seen.hexdigest()[:10], 'N': len(D), 'sections': secs, 'avgdl': round(avg, 1), 'cap': len(D), 'shards': SHARDS, 'block': BLOCK, 'levels': LEVELS, 'k1': K1, 'b': B,
            'generated': time.strftime('%Y-%m-%d'), 'states': span}
    with open(META, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.CONST_SEARCH_META={say(meta)};')
    print(f'{secs:,} sections of {len(span)} constitutions, {len(D):,} pieces, {len(files):,} files, {sum(len(s.encode()) for s in files.values()) / 1e6:.0f} MB')


KNOWN = {('mi', 'I-28'): 'reproductive freedom', ('ca', 'I-1'): 'privacy', ('mt', 'II-100'): 'right of individual privacy', ('tx', 'I-9'): 'unreasonable seizures',
         ('ny', 'I-19'): 'clean air', ('fl', 'I-23'): 'right to be let alone', ('va', 'I-8.A'): 'accused'}


def check():
    M, D = load_js(META), {}
    for f in os.listdir(OUT):
        if f[0] == 'd':
            with open(f'{OUT}/{f}', encoding='utf-8') as g:
                s = g.read()
            for r in json.loads(s[s.index(']=') + 2:].rstrip(';')):
                if r[0]:
                    D.setdefault((r[2], r[3]), []).append(r)
    bad = [k for k in KNOWN if k in D and KNOWN[k].lower() not in ' '.join(r[0] + ' ' + r[5] for r in D[k]).lower()]
    bad += [st for st in states() if sum(k[0] == st for k in D) < 60 or not M['states'].get(st)]
    print(len(D), 'sections;', 'problems: ' + str(bad) if bad else 'ok')
    return not bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.fetch:
        with concurrent.futures.ThreadPoolExecutor(12) as ex:
            print(', '.join(f'{st} {n}' for st, n in ex.map(fetch, states())))
    elif a.check:
        sys.exit(0 if check() else 1)
    else:
        build()
