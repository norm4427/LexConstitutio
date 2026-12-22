"""Full-text search inside the articles the site may copy ("In article text" on the search page, docs/app-search-text.js
LexText.art). The texts and their licences come from scripts/article_texts.py; the words are split, weighted and stored as
in the search inside opinions (scripts/build_fulltext_index.py explains the format).

Outputs:
  site-data/article-text/ix/p-<n>.js  window.LA_P=window.LA_P||{};LA_P[n]={"word":[df,"postings"],...}   (place = paragraph number)
  site-data/article-text/ix/d-<n>.js  window.LA_D=window.LA_D||{};LA_D[n]=[[title, "authors · 11 Const. Comment. 227 (1994)", 3, article id, prior,
                                      licence, source], ...]
  docs/data/arttext-meta.js           window.ARTTEXT_META = {..., years: {year: [first article, end)}, counts: {source: articles}}
The articles are numbered in year order, so a span of years is a span of numbers. "Site data to R2" uploads site-data/ after
a push to main; the page reads https://opinions.lexconstitutio.com/site/article-text/.

    python scripts/build_article_text_search.py [--text DIR --out DIR --meta FILE]     # under a minute
"""
import argparse, collections, glob, hashlib, json, math, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_fulltext_index import words, fnv, b36, LEVELS, REFS, K1, B, DOCBLOCK  # noqa: E402  one tokenizer for every index
from article_texts import ART, TSV, load_js, rows, year  # noqa: E402


def postings(L, norm, cap):
    """[(article, times, places)] as "<impact>:<gap>/<place>...;..." with the strongest articles first, at most cap of them."""
    top = K1 + 1
    out = [(max(1, min(LEVELS, round(c * top / (c + norm[n]) / top * LEVELS))), n, rs) for n, c, rs in L]
    out.sort(key=lambda x: (-x[0], x[1]))
    groups = collections.OrderedDict()
    for q, n, rs in out[:cap]:
        groups.setdefault(q, []).append((n, rs))
    s = []
    for q, G in groups.items():
        prev, ents = 0, []
        for n, rs in G:
            ents.append('/'.join([b36(n - prev)] + [b36(r) for r in rs]))
            prev = n
        s.append(b36(q) + ':' + ','.join(ents))
    return ';'.join(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--text', default=os.path.join(ROOT, 'site-data', 'article-text', 't'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'site-data', 'article-text', 'ix'))
    ap.add_argument('--meta', default=os.path.join(ROOT, 'docs', 'data', 'arttext-meta.js'))
    ap.add_argument('--articles', default=os.path.join(ROOT, ART))
    ap.add_argument('--licences', default=os.path.join(ROOT, TSV))
    a = ap.parse_args()
    I = load_js(a.articles)
    names = {j['id']: j['name'] for j in I['journals']}
    A = {x['id']: x for x in I['articles']}
    lic = {r['id']: r for r in rows(a.licences)}
    have = [os.path.basename(f)[:-3] for f in glob.glob(os.path.join(a.text, '*.js'))]
    ids = sorted((i for i in have if i in A and i in lic), key=lambda i: (year(A[i]), i))
    N = len(ids)
    if not N:
        sys.exit('no article texts (run article_texts.py build first)')
    P, dls, seen = collections.defaultdict(list), [], hashlib.md5()
    for n, i in enumerate(ids):
        s = open(os.path.join(a.text, i + '.js'), encoding='utf-8').read()
        seen.update(i.encode() + s.encode())
        tf, refs, dl = collections.Counter(), collections.defaultdict(list), 0
        for k, p in enumerate(json.loads(s[s.index(']=') + 2:-1])):
            ws = words(p)
            dl += len(ws)
            for w in ws:
                tf[w] += 1
                r = refs[w]
                if len(r) < REFS and (not r or r[-1] != k):
                    r.append(k)
        dls.append(dl)
        for w, c in tf.items():
            P[w].append((n, c, refs[w]))
    avg = sum(dls) / N
    norm = [K1 * (1 - B + B * dl / avg) for dl in dls]
    cap = N                                  # small enough to keep every list whole, so no match is ever missed
    nb = 64
    size = sum(len(L) for L in P.values()) * 8
    while nb < 2048 and size > nb * 48000:
        nb *= 2
    B_ = collections.defaultdict(dict)
    for w, L in P.items():
        B_[fnv(w) % nb][w] = [len(L), postings(L, norm, cap)]
    files = {}
    for k in range(nb):
        files[f'p-{k}.js'] = 'window.LA_P=window.LA_P||{};LA_P[%d]=%s;' % (k, json.dumps(B_.get(k, {}), ensure_ascii=False, separators=(',', ':')))
    D = []
    years = {}
    for n, i in enumerate(ids):
        x = A[i]
        who = ', '.join(x['a'][:3]) + (' and others' if len(x['a']) > 3 else '')
        where = ' '.join(str(v) for v in (x.get('v'), names.get(x['j'], ''), x.get('fp')) if v)
        prior = round(min(1.0, math.log10((x.get('c') or 0) + 1) / 3), 2)
        D.append([x['t'], ' · '.join(v for v in (who, f"{where} ({x['y']})") if v), 3, i, prior, lic[i]['lic'], lic[i]['src']])
        years.setdefault(str(year(x)), [n, n])[1] = n + 1
    for b in range(0, N, DOCBLOCK):
        files[f'd-{b // DOCBLOCK}.js'] = 'window.LA_D=window.LA_D||{};LA_D[%d]=%s;' % (b // DOCBLOCK, json.dumps(D[b:b + DOCBLOCK], ensure_ascii=False, separators=(',', ':')))
    os.makedirs(a.out, exist_ok=True)
    for f in os.listdir(a.out):
        if f not in files:
            os.remove(os.path.join(a.out, f))
    for f, s in files.items():
        seen.update(s.encode())
        with open(os.path.join(a.out, f), 'w', encoding='utf-8', newline='') as h:
            h.write(s)
    meta = {'v': seen.hexdigest()[:10], 'N': N, 'avgdl': round(avg, 1), 'cap': cap, 'shards': nb, 'block': DOCBLOCK, 'levels': LEVELS, 'k1': K1, 'b': B,
            'built': time.strftime('%Y-%m-%d'), 'years': years, 'counts': dict(collections.Counter(d[6] for d in D))}
    with open(a.meta, 'w', encoding='utf-8', newline='') as h:
        h.write('window.ARTTEXT_META=%s;' % json.dumps(meta, separators=(',', ':')))
    sizes = [len(s.encode()) for f, s in files.items() if f[0] == 'p']
    print(f'{N} articles, {len(P)} words, {nb} word files: {sum(sizes) / 1e6:.0f} MB, largest {max(sizes) // 1000} KB; {meta["counts"]}')


if __name__ == '__main__':
    main()
