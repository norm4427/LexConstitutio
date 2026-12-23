"""The records a page names, so it need not load the lists they come from (the article list alone is 3 MB gzipped).

  docs/data/picks/guide.js     window.PICKS_guide: for the Guide topics, {a: articles, c: cases, b: books, k: clauses}
  docs/data/picks/<page>.js    window.PICKS_<page> = {a: articles} for outlines (course outline weeks), doctrine (the Advanced
                               doctrine parts), clauses (the Annotated Constitution) and books; books also has "by": how many
                               articles of the index a book's author wrote, {name as normName() in app.js gives it: [name, articles]}
  docs/data/picks/games.js     window.PICKS_games: {c: the cases the games ask about, with the fields the games show}
  docs/data/statute-cases/<id>.js   window["STATUTE_CASES_<id>"]: "c", [case id, name, citation, year, start of the summary, later
                               citations] for each case on a major statute's page, and "o" the cases whose opinions name it
  docs/data/statute-refs.js    window.STATUTE_REFS = {statutes: [{id, n, rx, blurb, nc: number of cases, u: U.S. Code link, w: Wikipedia article}]}: what a page needs to
                               name and link the major statutes, a tenth of statutes.js

Values are copied from site-data/articles/articles.js, scotus.js, case_impact.js, books.js, constitution.js, statutes.js and
statute-notes.js; an abstract is cut as on the article cards. app.js reads them (artRec(), viewGuideTopic, viewStatutes). Writes only files whose content changed. scripts/stamp.sh runs it:
    python scripts/build_page_picks.py
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_browse import DATA, cut, dumps, load_js, write

FULL = ('id', 't', 'a', 'j', 'y', 'c', 'tp', 'v', 'i', 'rv', 'u', 'fp', 'lp', 'doi', '_pct')   # what an article card shows
LINE = ('id', 't', 'a', 'j', 'y', 'c')                                                   # what a line in a list shows
SUM, NOTES = 220, 15     # characters of a summary and rows of the second list, as renderStatutePage shows them


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[.,]', '', s.lower())).strip()


def main():
    arts = {a['id']: a for a in load_js('../../site-data/articles/articles')['articles']}
    cases = {c['id']: c for c in load_js('scotus')['cases']}
    impact = load_js('case_impact')['c']
    books = load_js('books')['books']
    clauses = load_js('constitution')['clauses']
    guide, found = load_js('guide')['topics'], load_js('foundations')['topics']
    decades = {}      # each article's citation percentile in its decade, as rankDecades() in app.js works it out
    for a in arts.values():
        if a.get('c') is not None and a.get('y'):
            decades.setdefault(a['y'] // 10, []).append(a)
    for xs in decades.values():
        xs.sort(key=lambda a: a['c'])
        for i, a in enumerate(xs):
            a['_pct'] = int(100 * i / (len(xs) - 1) + .5) if len(xs) > 1 else 50
    changed = 0
    os.makedirs(f'{DATA}/picks', exist_ok=True)

    def records(ids, keys):
        out = {}
        for i in ids:
            a = arts.get(i)
            if a:
                r = out[i] = {k: a[k] for k in keys if a.get(k) is not None}
                if keys is FULL and a.get('ab'):
                    r['ab'] = cut(a['ab'])
        return out

    def save(name, o):
        return write(f'{DATA}/picks/{name}.js', f'window.PICKS_{name}={dumps(o)};\n')

    named = {c for t in found.values() for c in t.get('clauses') or []}
    k = []
    for c in clauses:
        if c['id'] in named:
            ov = (c.get('conan') or {}).get('overview')
            k.append({**{x: c[x] for x in ('id', 'name', 'loc', 'hl')}, **({'conan': {'overview': {'title': ov['title'], 'paras': ov['paras'][:3]}}} if ov else {})})
    used = {b for t in guide for b in t.get('books') or []}
    changed += save('guide', {'a': records((x for t in guide for x in t['articles']), FULL),
                              'c': [cases[i] for i in dict.fromkeys(x['id'] for t in guide for x in t['cases'] if x.get('id')) if i in cases],
                              'b': [b for b in books if b['id'] in used], 'k': k})
    weeks = [w for c in load_js('syllabi')['courses'] for w in c['weeks']]
    changed += save('outlines', {'a': records((x for w in weeks for x in w['a'] + (w.get('k') or [])), FULL)})
    changed += save('doctrine', {'a': records((x for p in load_js('advanced')['parts'] for s in p['sections'] for x in s['articles']), LINE)})
    changed += save('clauses', {'a': records((x for c in clauses for x in c['articles']), LINE)})
    writers, by = {norm(n) for b in books for n in b['authors']}, {}
    for a in arts.values():
        for n in a.get('a') or []:
            if norm(n) in writers:
                by.setdefault(norm(n), [n, 0])[1] += 1
    changed += save('books', {'a': records((x for b in books for x in b['reviews'] + (b.get('sc') or [])), FULL), 'by': by})

    # the cases the games ask about: the flashcard cases and every case id in games.js
    ids = set(load_js('flashcards')['cases'])

    def walk(o):
        if isinstance(o, str):
            ids.add(o)
        elif isinstance(o, (list, dict)):
            for x in o:
                walk(x)
            for x in o.values() if isinstance(o, dict) else ():
                walk(x)
    walk(load_js('games'))
    changed += save('games', {'a': {}, 'c': [{k: c[k] for k in ('id', 'n', 'cit', 'y', 'ds') if c.get(k)} for i, c in cases.items() if i in ids]})

    out = f'{DATA}/statute-cases'
    os.makedirs(out, exist_ok=True)
    notes, ids = load_js('statute-notes')['s'], set()

    def row(i):
        c = cases[i]
        ds, cit = c.get('ds') or '', c.get('citUS') or ''
        return [i, c['n'], cit if re.fullmatch(r'\d+ U\.S\. \d+', cit) else c.get('cit') or '', c.get('y') or 0,
                re.sub(r'\s+\S*$', '', ds[:SUM]) + '…' if len(ds) > SUM else ds, (impact.get(i) or [0, 0, 0])[2]]
    for s in load_js('statutes')['statutes']:
        ids.add(s['id'])
        named = [r for r in notes.get(s['id']) or [] if r[0] in cases]
        o = {'c': [row(i) for i in s['cases'] if i in cases], 'o': [[*row(r[0])[:4], r[1]] for r in named[:NOTES]], 'n': len(named)}
        changed += write(f'{out}/{s["id"]}.js', f'window["STATUTE_CASES_{s["id"]}"]={dumps(o)};\n')
    refs = [{**{k: s[k] for k in ('id', 'n', 'rx', 'blurb')}, 'nc': len(s['cases']), 'u': (s.get('link') or {}).get('url') or 0,
             'w': [(s.get('wiki') or {}).get('url') or '', (s.get('wiki') or {}).get('title') or '']} for s in load_js('statutes')['statutes']]
    changed += write(f'{DATA}/statute-refs.js', f'window.STATUTE_REFS={dumps({"statutes": refs})};\n')
    for f in os.listdir(out):
        if f.endswith('.js') and f[:-3] not in ids:
            os.remove(f'{out}/{f}')
    print(f'page picks: {len(ids)} statutes; {changed} files changed')


if __name__ == '__main__':
    main()
