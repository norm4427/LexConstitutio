"""Small files that let the Articles, author, Most influential and Cases pages open without the full lists.

From site-data/articles/articles.js (11 MB gzipped):
  docs/data/art-browse.js    window.ART_BROWSE: one number per article for journal, year, topics and citations, in the
                             list's own order. Enough to filter, count and sort every article.
  docs/data/art-authors.js   window.ART_AUTHORS: each article's authors (numbers into a table of names) and the author
                             aliases, for author pages and the most-cited-authors list.
  docs/data/art-cards/<year>-<n>.js   window.ART_CARDS["<year>-<n>"]: what a card shows (title, authors, volume, start of
                             the abstract) and what My list exports (link, pages, DOI), 20 articles a file, by year and then list order, so a page of results loads
                             only the cards on screen. A new article changes only the files of its own year.
  docs/data/art-abs/<year>-<n>.js     window.ART_ABS["<year>-<n>"]: {place in the card file: the next part of the abstract, up to
                             LONG characters in all}, which the research assistant quotes from. Only files with a long abstract.
From docs/data/scotus.js, case_impact.js and case-tags.js:
  docs/data/scotus-first.js  window.SCOTUS_FIRST: the first page of the Cases list with its totals.
app.js (ensureBrowse, viewScotus) reads them; a word search in the Articles tab also reads scripts/build_article_search.py's files.

Values are copied unchanged, except that an abstract is cut at a word near AB characters (a card shows three lines).
Writes only files whose content changed. scripts/stamp.sh runs it; build_case_shards.py also writes scotus-first.js:
    python scripts/build_browse.py
"""
import collections, json, os

DATA, PER, AB, LONG = 'docs/data', 20, 560, 1400     # LONG: as build_research_index.py


def load_js(name):
    s = open(f'{DATA}/{name}.js', encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def dumps(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def write(path, text):
    try:
        if open(path, encoding='utf-8').read() == text:
            return 0
    except FileNotFoundError:
        pass
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
    return 1


def cut(s):
    return s if len(s) <= AB else s[:AB].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'


def articles():
    D = load_js('../../site-data/articles/articles')
    A = D['articles']
    js, tps, names = {}, {}, {}
    num = lambda table, k: table.setdefault(k, len(table))
    rows = {'j': [], 'y': [], 'tp': [], 'c': []}
    flags, by_author, seen, cards, more = [], [], collections.Counter(), collections.defaultdict(list), collections.defaultdict(dict)
    for i, a in enumerate(A):
        y = a.get('y') or 0
        rows['j'].append(num(js, a['j']))
        rows['y'].append(y)
        rows['tp'].append(num(tps, tuple(a.get('tp') or [])))
        rows['c'].append(-1 if a.get('c') is None else a['c'])
        if a.get('rv') or a.get('cx'):
            flags.append(i)      # left out of an author's citation total
        by_author.append([num(names, n) for n in a.get('a') or []])
        rec = {k: a[k] for k in ('id', 't', 'a', 'j', 'v', 'i', 'rv', 'u', 'fp', 'lp', 'doi') if a.get(k)}
        if a.get('ab'):
            rec['ab'] = cut(a['ab'])
            if len(a['ab']) > AB:
                more[f'{y}-{seen[y] // PER}'][seen[y] % PER] = a['ab'][len(rec['ab']) - 1:LONG]
        cards[f'{y}-{seen[y] // PER}'].append(rec)
        seen[y] += 1
    browse = {'n': len(A), 'per': PER, 'js': list(js), 'tps': [list(t) for t in tps], **rows, 'x': flags, 'long': list(more)}
    changed = write(f'{DATA}/art-browse.js', f'window.ART_BROWSE={dumps(browse)};\n')
    changed += write(f'{DATA}/art-authors.js',
                     f'window.ART_AUTHORS={dumps({"names": list(names), "a": by_author, "aliases": D.get("authorAliases") or {}})};\n')
    for folder, name, files in (('art-cards', 'ART_CARDS', cards), ('art-abs', 'ART_ABS', more)):
        out = f'{DATA}/{folder}'
        os.makedirs(out, exist_ok=True)
        for k, recs in files.items():
            changed += write(f'{out}/{k}.js', f'(window.{name}=window.{name}||{{}})["{k}"]={dumps(recs)};\n')
        for f in os.listdir(out):
            if f.endswith('.js') and f[:-3] not in files:
                os.remove(f'{out}/{f}')
    print(f'article browse files: {len(A)} articles, {len(cards)} card files; {changed} files changed')


def cases_first():
    S, impact, tags = load_js('scotus')['cases'], load_js('case_impact')['c'], load_js('case-tags')
    first = S[:PER]
    tg = collections.Counter(t for c in S for t in c.get('tg') or [])
    sub = collections.Counter(x[0] for c in S for x in tags.get(c['id']) or [])
    o = {'n': len(S), 'cases': first, 'imp': {c['id']: impact[c['id']] for c in first if c['id'] in impact},
         'tags': dict(tg), 'subs': dict(sub)}      # in order of first appearance, as app.js counts them
    print('scotus-first.js' + (' written' if write(f'{DATA}/scotus-first.js', f'window.SCOTUS_FIRST={dumps(o)};\n') else ' unchanged'))


if __name__ == '__main__':
    articles()
    cases_first()
