"""Related articles for every article, worked out ahead of time (used by build_article_shards.py).

The same ranking as LexResearch.relatedArticles in docs/app-research.js, which an article page used to run in the
browser after downloading the whole article list:
  - shared topics (2 each) and keywords (1 each), counted only when they reach 4;
  - shared Supreme Court cases named in both articles (data/xl/art/), min(8, 3 * sum of 1 / ln(2 + how many articles
    name the case));
  - 5 for an article this one cites or is cited by (data/ft/art-<decade>.js);
  - for the 40 best so far, min(6, 2 * the number of later articles citing both).
Top 6 by score, then by citations. Ties further down can differ from the browser's order, which depended on load order.

Returns {article id: [[related id, reason], ...]}. Cached in data/raw/art_related.json, keyed by a hash of the input files,
so stamp.sh only recomputes it when articles.js or the citation files change (about a minute).
"""
import glob, hashlib, json, math, os, re

try:
    import numpy as np
except ImportError:   # without numpy only a cached result can be used; the caller then leaves related articles to the browser
    np = None

CACHE = 'data/raw/art_related.json'


def _load_assign(path):
    """window.X=window.X||{};Object.assign(window.X,{...}); -> the object"""
    s = open(path, encoding='utf-8').read()
    i = s.index('Object.assign(')
    i = s.index(',', i) + 1
    return json.loads(s[i:s.rindex(')')])


def _signature(files):
    h = hashlib.sha1()
    for f in files:
        with open(f, 'rb') as fh:
            h.update(f.encode())
            h.update(fh.read())
    return h.hexdigest()


def reason(why):
    parts = []
    if why.get('case'):
        n = why['case']
        parts.append(f'cites {n} of the same Supreme Court case{"" if n == 1 else "s"}')
    if why.get('cites'):
        parts.append('cites or is cited by this article')
    if why.get('citer'):
        n = why['citer']
        parts.append(f'{n} later article{"" if n == 1 else "s"} cite both')
    if why.get('topic'):
        parts.append('shared topics')
    return ' · '.join(parts)


def compute(A, data_dir='docs/data'):
    xl_files = sorted(glob.glob(os.path.join(data_dir, 'xl/art/*.js')))
    ft_files = sorted(glob.glob(os.path.join(data_dir, 'ft/art-*.js')))
    sig = _signature([os.path.join(data_dir, '../../site-data/articles/articles.js')] + xl_files + ft_files + [__file__])
    try:
        c = json.load(open(CACHE, encoding='utf-8'))
        if c.get('sig') == sig:
            return c['rel']
    except (OSError, ValueError):
        pass
    if np is None:
        print('article_related: numpy is not installed; related articles left to the browser')
        return None

    N = len(A)
    idx = {a['id']: i for i, a in enumerate(A)}
    cites = np.array([a.get('c') or 0 for a in A], dtype=np.float64)
    dec = [(a.get('y') or 0) // 10 * 10 for a in A]

    # topics and frequent keywords as dense count matrices, rare keywords through postings
    topics = sorted({t for a in A for t in a.get('tp') or []})
    tix = {t: k for k, t in enumerate(topics)}
    T = np.zeros((N, len(topics)), dtype=np.float32)
    kwl = [[k.lower() for k in a.get('kw') or []] for a in A]
    df = {}
    for ks in kwl:
        for k in ks:
            df[k] = df.get(k, 0) + 1
    common = sorted(k for k, n in df.items() if n >= 40)
    kix = {k: j for j, k in enumerate(common)}
    K = np.zeros((N, len(common)), dtype=np.float32)
    rare_post = {}
    for i, a in enumerate(A):
        for t in a.get('tp') or []:
            T[i, tix[t]] += 1
        for k in kwl[i]:
            if k in kix:
                K[i, kix[k]] += 1
            else:
                rare_post.setdefault(k, []).append(i)
    rare_post = {k: np.array(v, dtype=np.int64) for k, v in rare_post.items()}

    # Supreme Court cases each article names (XL_ART), with the weight 1 / ln(2 + df)
    case_of = {}
    for f in xl_files:
        for aid, r in _load_assign(f).items():
            case_of[aid] = {x[0] for x in r.get('c') or []}
    cdf = {}
    for cs in case_of.values():
        for c in cs:
            cdf[c] = cdf.get(c, 0) + 1
    case_post = {}
    for aid, cs in case_of.items():
        i = idx.get(aid)
        if i is None:
            continue
        for c in cs:
            case_post.setdefault(c, []).append(i)
    case_post = {c: np.array(v, dtype=np.int64) for c, v in case_post.items()}

    # footnote citations, by decade
    FT, ft_dec = {}, {}
    for f in ft_files:
        d = int(re.search(r'art-(\d+)\.js$', f).group(1))
        for aid, r in _load_assign(f).items():
            FT[aid] = r
            ft_dec[aid] = d

    rel = {}
    CH = 512
    for lo in range(0, N, CH):
        hi = min(N, lo + CH)
        ST = (T[lo:hi] > 0).astype(np.float32) @ T.T * 2 + (K[lo:hi] > 0).astype(np.float32) @ K.T
        for i in range(lo, hi):
            a = A[i]
            s = ST[i - lo].astype(np.float64)
            for k in set(kwl[i]):
                if k in rare_post:
                    np.add.at(s, rare_post[k], 1.0)
            s[i] = 0
            score = np.where(s >= 4, s, 0.0)
            why = {}
            for j in np.nonzero(score)[0]:
                why[int(j)] = {'topic': 1}
            mine = case_of.get(a['id'])
            if mine:
                cs = np.zeros(N)
                cn = np.zeros(N, dtype=np.int64)
                for c in mine:
                    p = case_post.get(c)
                    if p is None:
                        continue
                    np.add.at(cs, p, 1 / math.log(2 + cdf.get(c, 1)))
                    np.add.at(cn, p, 1)
                cs[i] = 0
                cn[i] = 0
                for j in np.nonzero(cn)[0]:
                    j = int(j)
                    score[j] += min(8, cs[j] * 3)
                    why.setdefault(j, {})['case'] = int(cn[j])
            r = FT.get(a['id'])
            mine_by = set()
            if r and ft_dec.get(a['id']) == dec[i]:
                mine_by = set(r.get('b') or [])
                for bid in [x[0] for x in r.get('a') or []] + list(r.get('b') or []):
                    j = idx.get(bid)
                    if j is None or j == i:
                        continue
                    score[j] += 5
                    w = why.setdefault(j, {})
                    w['cites'] = w.get('cites', 0) + 1
            cand = [j for j in why]
            if mine_by and cand:
                top = sorted(cand, key=lambda j: -score[j])[:40]
                decs = []
                for j in top:
                    if dec[j] not in decs:
                        decs.append(dec[j])
                loaded = set(decs[:3]) | {dec[i]}
                for j in top:
                    rb = FT.get(A[j]['id'])
                    if not rb or ft_dec.get(A[j]['id']) not in loaded:
                        continue
                    n = sum(1 for x in rb.get('b') or [] if x in mine_by)
                    if n:
                        score[j] += min(6, n * 2)
                        why[j]['citer'] = n
            if not cand:
                continue
            best = sorted(cand, key=lambda j: (-score[j], -cites[j], j))[:6]
            rel[a['id']] = [[A[j]['id'], reason(why[j])] for j in best]
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump({'sig': sig, 'rel': rel}, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return rel
