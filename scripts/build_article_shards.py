"""Small per-article data files so an article page shows before the full article list arrives.

An article page needs data/articles.js (about 11 MB gzipped, about a minute on a slow phone connection) before it can
draw anything. This writes each article's own record from site-data/articles/articles.js, with its citation percentile for its
decade (as app.js ensureArticles computes it) and a few more articles by its first author, into 256 small files,
docs/data/art/<xx>.js, picked by the FNV-1a hash of the article id (the same function as build_case_shards.py and app.js
articleShard). app.js draws the whole Summary tab from it: the record also carries its related articles (_rel, from
article_related.py, with the few fields the list shows), its AI tags and summary from data/enrich.js (_en) and its
AI abstract from data/ab-ai.js (_ai). _x marks a record built this way. Only the Citations tab still needs articles.js.

Each file is one line, window.ART_S_<xx> = {"<article id>": {...}, ...}; values are copied unchanged from articles.js
(no new text). Writes only files whose content changed. scripts/stamp.sh runs it, so it follows every change to
articles.js:
    python scripts/build_article_shards.py
"""
import collections, json, os, re, sys

from article_related import compute as related_articles

SRC, OUT, N = 'site-data/articles/articles.js', 'docs/data/art', 256


def bucket(aid):
    """FNV-1a over the id's UTF-16 code units (what JavaScript's charCodeAt gives), modulo N, as two hex digits."""
    h = 0x811c9dc5
    b = aid.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h ^= b[i] | (b[i + 1] << 8)
        h = (h * 0x01000193) & 0xffffffff
    return format(h % N, '02x')


def norm_name(s):
    return re.sub(r'\s+', ' ', re.sub(r'[.,]', '', s.lower())).strip()   # app.js normName


def main():
    s = open(SRC, encoding='utf-8').read()
    A = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['articles']
    # citation percentile within the decade, as app.js ensureArticles (stable sort by citations, in file order)
    by_dec = collections.defaultdict(list)
    for a in A:
        if a.get('c') is not None and a.get('y'):
            by_dec[a['y'] // 10 * 10].append(a)
    pct = {}
    for lst in by_dec.values():
        lst = sorted(lst, key=lambda a: a['c'])
        for i, a in enumerate(lst):
            # Math.round in app.js rounds halves up; Python's round() would round them to even
            pct[a['id']] = int(100 * i / (len(lst) - 1) + 0.5) if len(lst) > 1 else 50
    # more by the first author, in file order (app.js authorIndex), four at most
    by_author = collections.defaultdict(list)
    for a in A:
        for n in a.get('a') or []:
            by_author[norm_name(n)].append(a)
    def window_obj(path):
        try:
            t = open(path, encoding='utf-8').read()
        except FileNotFoundError:
            return {}
        return json.loads(t[t.index('=') + 1:].rstrip().rstrip(';'))
    enrich, ab_ai = window_obj('docs/data/enrich.js'), window_obj('docs/data/ab-ai.js')
    by_id = {a['id']: a for a in A}
    rel = related_articles(A)
    if rel is None:   # writing now would strip the related articles from every file
        sys.exit('article shards: not rebuilt, because the related articles need numpy (pip install numpy)')
    shards = {format(i, '02x'): {} for i in range(N)}
    for a in A:
        rec = dict(a)
        rec['_x'] = 1
        if a['id'] in enrich:
            rec['_en'] = enrich[a['id']]
        if a['id'] in ab_ai:
            rec['_ai'] = ab_ai[a['id']]
        rl = []
        for bid, why in rel.get(a['id'], []):
            b = by_id[bid]
            rl.append([bid, b['t'], ', '.join((b.get('a') or [])[:2]), b['j'], b.get('y'),
                       b.get('c') if b.get('c') is not None and not b.get('rv') and not b.get('cx') else None, why])
        if rl:
            rec['_rel'] = rl
        if a['id'] in pct:
            rec['_pct'] = pct[a['id']]
        if a.get('a'):
            more = [b for b in by_author[norm_name(a['a'][0])] if b is not a][:4]
            if more:
                rec['_mb'] = [[b['id'], b['t'], b['j'], b.get('y')] for b in more]
        shards[bucket(a['id'])][a['id']] = rec
    os.makedirs(OUT, exist_ok=True)
    changed = total = 0
    for k, recs in shards.items():
        text = f'window.ART_S_{k}=' + json.dumps(recs, ensure_ascii=False, separators=(',', ':')) + ';\n'
        path = os.path.join(OUT, k + '.js')
        total += len(text.encode('utf-8'))
        try:
            if open(path, encoding='utf-8').read() == text:
                continue
        except FileNotFoundError:
            pass
        open(path, 'w', encoding='utf-8', newline='\n').write(text)
        changed += 1
    print(f'article shards: {len(A)} articles in {N} files, {total / 1e6:.1f} MB; {changed} files changed')


if __name__ == '__main__':
    main()
