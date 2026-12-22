"""The word index behind "Find authority for a point" (#/authority): every description of a decision that later courts give when they
cite it (scripts/build_parentheticals.py), so a legal point finds the cases courts cite for it.

    python scripts/build_points_index.py [--in FILE]     # data/raw/paren/points.json -> site-data/points and docs/data/points-meta.js

The words are split, weighted and stored as in the search inside opinions (scripts/build_fulltext_index.py explains the format):
  p-<n>.js  PT_P[n] = {"word": [descriptions with it, "postings"]}
  d-<n>.js  PT_D[n] = [[description, "Case, 475 U.S. 469 (1986)", decisions saying so, case id, prior, [the first of them]], ...]
"""
import argparse, collections, hashlib, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
from build_fulltext_index import words, fnv, LEVELS, K1, B, DOCBLOCK  # noqa: E402  one tokenizer for every index
from build_article_text_search import postings  # noqa: E402
from build_case_passages import load_js  # noqa: E402

OUT, META, SHARDS = 'site-data/points', 'docs/data/points-meta.js', 256


# one form for "liable" and "liability", "search" and "searches"; must match stem() in docs/app-search-text.js
SUFFIX = re.compile(r'^(.{3,}?)(?:izations?|ations?|atory|ating|ated|ates?|itions?|ements?|ments?|ities|ity|ingly|edly|ings?|ives?|ions?|ies|ied|ees?|ers?|ors?|ally|ly|ed|es|s|al|e|y)$')


def stem(w):
    if len(w) < 5 or w == 'police':
        return w[:-1] if len(w) == 4 and w[-1] == 's' and w[-2] != 's' else w
    w = re.sub(r'bilit(?:y|ies)$', 'bl', w)
    m = SUFFIX.match(w)
    return m.group(1) if m else w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', default='data/raw/paren/points.json')
    a = ap.parse_args()
    S = load_js('docs/data/scotus-lite.js')['cols']
    case = {i: (n, u or c, str(y or '')[:4]) for i, n, c, u, y in zip(S['id'], S['n'], S['cit'], S['citUS'], S['y'])}
    P, D, sizes = collections.defaultdict(list), [], []
    for cid, (_, rows) in sorted(json.load(open(a.src, encoding='utf-8')).items()):
        if cid not in case:
            continue
        n, cite, y = case[cid]
        total = sum(r[1] for r in rows)
        for text, count, src in rows:
            ws = [stem(w) for w in words(text)]
            for w, c in collections.Counter(ws).items():
                P[w].append((len(D), c, [0]))
            sizes.append(len(ws))
            # how often courts cite the case, and how often for this
            prior = round(min(1, math.log10(1 + total) / 5 + math.log10(1 + count) / 4), 2)
            D.append([text, f'{n}, {cite} ({y})' if cite else f'{n} ({y})', count, cid, prior, src[0] if src else None])
    avg = sum(sizes) / len(sizes)
    norm = [K1 * (1 - B + B * x / avg) for x in sizes]
    files, shards = {}, collections.defaultdict(dict)
    for w, L in P.items():
        shards[fnv(w) % SHARDS][w] = [len(L), postings(L, norm, len(D))]
    say = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    for k in range(SHARDS):
        files[f'p-{k}.js'] = f'window.PT_P=window.PT_P||{{}};PT_P[{k}]={say(shards.get(k, {}))};'
    for b in range(0, len(D), DOCBLOCK):
        files[f'd-{b // DOCBLOCK}.js'] = f'window.PT_D=window.PT_D||{{}};PT_D[{b // DOCBLOCK}]={say(D[b:b + DOCBLOCK])};'
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f not in files:
            os.remove(f'{OUT}/{f}')
    seen = hashlib.md5()
    for f, s in files.items():
        seen.update(s.encode())
        with open(f'{OUT}/{f}', 'w', encoding='utf-8', newline='\n') as h:
            h.write(s)
    meta = {'v': seen.hexdigest()[:10], 'N': len(D), 'cases': len({d[3] for d in D}), 'avgdl': round(avg, 1), 'cap': len(D), 'shards': SHARDS, 'block': DOCBLOCK,
            'levels': LEVELS, 'k1': K1, 'b': B, 'generated': time.strftime('%Y-%m-%d')}
    with open(META, 'w', encoding='utf-8', newline='\n') as h:
        h.write(f'window.POINTS_META={say(meta)};')
    big = [len(s.encode()) for f, s in files.items() if f[0] == 'p']
    print(f"{len(D):,} descriptions of {meta['cases']:,} cases, {len(P):,} words; {sum(len(s.encode()) for s in files.values()) / 1e6:.0f} MB, largest word file {max(big) // 1000} KB")


if __name__ == '__main__':
    main()
