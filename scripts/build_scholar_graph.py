"""Nearest neighbours and "articles its neighbours cite" for the scholarship map (docs/data/snb/, docs/data/snb-index.js).

Reads only data already on the site, so it needs no network:
  site-data/articles/articles.js       the index (years; book reviews `rv` and Court-cited stubs `cx` are left out)
  docs/data/ft/art-*.js       works cited in each article's footnotes (scripts/fulltext_cites.py): articles `a`, cases `c`
  docs/data/oa-refs.js        articles cited in OpenAlex reference lists (scripts/oa_article_refs.py)

Two articles are neighbours when they cite the same things (bibliographic coupling): each cited article or Supreme Court
case is weighted by how rare it is (log of articles / articles citing it, so Marbury v. Madison counts for little and a
narrow article for a lot), and the similarity is the cosine of the two weighted reference sets. A pair must share at least
MIN_SHARED cited works and reach MIN_SIM. Each article keeps its K nearest neighbours.

"Articles its neighbours cite that it doesn't": articles of the index cited by at least MIN_VOTES of those neighbours that
the article itself does not cite (in its footnotes or its reference list), published no later than the article (so it could
have cited them), ranked by the summed similarity of the neighbours that cite them. Each article keeps the top RECS.

Output, one file per decade of the article (docs/data/snb/art-1990.js, ...), loaded only when an article page or the map
needs it:  window.SNB = {id: {"n": [[neighbour id, shared works], ...], "r": [[suggested id, neighbours citing it], ...]}}
and docs/data/snb-index.js:  window.SNB_INDEX = {"asof", "k": neighbours that vote, "d": [decades with a file]}
Also docs/data/snb-clauses.js, so the map can join clauses and cases without loading the 2 MB constitution.js:
  window.SNB_CLAUSES = {clause id: [name, location, [leading case ids]]}   (from docs/data/constitution.js)
Run from the repo root:  python scripts/build_scholar_graph.py [--sample N]
Then:                    node tests/scholar-graph.cjs
Re-run after the footnote links (ft) or OpenAlex reference lists (oa-refs) are rebuilt.
"""
import datetime, glob, json, math, random, sys
from collections import defaultdict

OUT_DIR = 'docs/data/snb'          # one file per decade of the article, like docs/data/ft/
OUT_INDEX = 'docs/data/snb-index.js'
OUT_CLAUSES = 'docs/data/snb-clauses.js'
K = 6            # neighbours kept per article
CAND = 15        # neighbours used to vote for suggestions
MIN_SHARED = 3   # cited works two neighbours must share
MIN_SIM = 0.15   # cosine floor
MIN_VOTES = 2    # neighbours that must cite a suggestion
RECS = 5         # suggestions kept per article
DF_CAP = 600     # works cited by more articles than this still count in the similarity but don't generate candidates


def load_js(path):
    s = open(path, encoding='utf-8').read()
    if 'Object.assign(' in s:
        i = s.index('Object.assign(')
        s = s[s.index(',', i) + 1:].rstrip().rstrip(';').rstrip().rstrip(')')
        return json.loads(s)
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))


def main():
    sample = int(sys.argv[sys.argv.index('--sample') + 1]) if '--sample' in sys.argv else 0
    arts = {a['id']: a for a in load_js('site-data/articles/articles.js')['articles']}
    ok = lambda i: i in arts and not arts[i].get('rv') and not arts[i].get('cx')
    ft = {}
    for p in sorted(glob.glob('docs/data/ft/art-*.js')):
        ft.update(load_js(p))
    oa = load_js('docs/data/oa-refs.js')['r']

    refs = defaultdict(set)      # article -> cited works ('a:' articles, 'c:' cases)
    cites = defaultdict(set)     # article -> cited articles only
    for aid, r in ft.items():
        if not ok(aid):
            continue
        for b, _ in r.get('a') or []:
            if ok(b) and b != aid:
                refs[aid].add('a:' + b); cites[aid].add(b)
        for c, _ in r.get('c') or []:
            refs[aid].add('c:' + c)
    for aid, bs in oa.items():
        if not ok(aid):
            continue
        for b in bs:
            if ok(b) and b != aid:
                refs[aid].add('a:' + b); cites[aid].add(b)
    refs = {a: s for a, s in refs.items() if len(s) >= MIN_SHARED}
    N = len(refs)
    df = defaultdict(int)
    for s in refs.values():
        for x in s:
            df[x] += 1
    w = {x: math.log(N / d) for x, d in df.items()}
    norm = {a: math.sqrt(sum(w[x] ** 2 for x in s)) for a, s in refs.items()}
    post = defaultdict(list)
    for a, s in refs.items():
        for x in s:
            if 1 < df[x] <= DF_CAP:
                post[x].append(a)
    print(f'{N:,} articles with at least {MIN_SHARED} cited works; {len(df):,} distinct works; '
          f'{sum(1 for x in df if df[x] > DF_CAP)} works over the candidate cap')

    nbrs, recs = {}, {}
    for n_done, (a, s) in enumerate(refs.items()):
        cand = defaultdict(int)
        for x in s:
            for b in post.get(x, ()):
                if b != a:
                    cand[b] += 1
        scored = []
        for b, k in cand.items():
            if k < MIN_SHARED:
                continue
            shared = s & refs[b]
            sim = sum(w[x] ** 2 for x in shared) / (norm[a] * norm[b])
            if sim >= MIN_SIM:
                scored.append((sim, len(shared), b))
        if not scored:
            continue
        scored.sort(reverse=True)
        top = scored[:CAND]
        nbrs[a] = [[b, n] for _, n, b in top[:K]]
        ya = arts[a].get('y') or 9999
        votes, score = defaultdict(int), defaultdict(float)
        for sim, _, b in top:
            for x in cites.get(b, ()):
                if x != a and x not in cites.get(a, ()) and (arts[x].get('y') or 0) <= ya:
                    votes[x] += 1; score[x] += sim
        r = sorted((x for x in votes if votes[x] >= MIN_VOTES), key=lambda x: (-score[x], -votes[x], x))[:RECS]
        if r:
            recs[a] = [[x, votes[x]] for x in r]
        if n_done and n_done % 5000 == 0:
            print(f'  {n_done:,} done')

    import os
    os.makedirs(OUT_DIR, exist_ok=True)
    for f in glob.glob(OUT_DIR + '/art-*.js'):
        os.remove(f)
    shards = defaultdict(dict)
    for a in nbrs:
        rec = {'n': nbrs[a]}
        if a in recs:
            rec['r'] = recs[a]
        shards[str((arts[a].get('y') or 0) // 10 * 10)][a] = rec
    total = 0
    for d, m in sorted(shards.items()):
        s = 'window.SNB=window.SNB||{};Object.assign(window.SNB,' + json.dumps(m, ensure_ascii=False, separators=(',', ':')) + ');'
        open(f'{OUT_DIR}/art-{d}.js', 'w', encoding='utf-8', newline='\n').write(s)
        total += len(s.encode())
    idx = {'asof': datetime.date.today().isoformat(), 'k': CAND, 'd': sorted(shards, key=int)}
    open(OUT_INDEX, 'w', encoding='utf-8', newline='\n').write('window.SNB_INDEX=' + json.dumps(idx, separators=(',', ':')) + ';')
    K_ = load_js('docs/data/constitution.js')
    cl = {c['id']: [c['name'], c.get('loc', ''), c.get('cases') or []] for c in K_['clauses']}
    open(OUT_CLAUSES, 'w', encoding='utf-8', newline='\n').write('window.SNB_CLAUSES=' + json.dumps(cl, ensure_ascii=False, separators=(',', ':')) + ';')
    big = max(shards, key=lambda d: len(json.dumps(shards[d])))
    print(f'{len(nbrs):,} articles with neighbours; {len(recs):,} with suggestions '
          f'({sum(len(v) for v in recs.values()):,} in all); {len(shards)} files, {total / 1024:.0f} KB '
          f'(largest {big}s: {len(json.dumps(shards[big], separators=(",", ":"))) / 1024:.0f} KB)')
    if sample:
        random.seed(7)
        for a in random.sample(sorted(recs), min(sample, len(recs))):
            A = arts[a]
            print(f"\n{A['t'][:90]} ({A.get('y')})")
            for b, n in nbrs[a][:3]:
                print(f"   neighbour, {n} shared: {arts[b]['t'][:80]} ({arts[b].get('y')})")
            for x, v in recs[a][:3]:
                print(f"   suggests, {v} neighbours: {arts[x]['t'][:80]} ({arts[x].get('y')})")


if __name__ == '__main__':
    main()
