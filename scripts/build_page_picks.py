"""The records a page names, so it need not load the lists they come from (the article list alone is 3 MB gzipped).

  docs/data/picks/guide.js     window.PICKS_guide: for the Guide topics, {a: articles, c: cases, b: books, k: clauses}
  docs/data/picks/<page>.js    window.PICKS_<page> = {a: articles} for outlines (course outlines; also c: cases, b: books), doctrine (the Advanced
                               doctrine parts)
  docs/data/books-list.js      window.BOOKS_LIST: what the Books page shows of each book (books.js without its links and reviews)
  docs/data/book/<0-63>.js     window.BOOK_<n> = {book id: {b: the book, a: articles, by: how
                               many articles of the index an author wrote, {name as normName() in app.js gives it: [name, articles]}}}; book/more.js has the first books of each category (c) and how many books have a citation count (n)
  docs/data/corner-index.js    window.CORNER_INDEX: corner.js without its passages (n: how many); docs/data/corner/<topic>.js has each topic's
  docs/data/commentary/<part>.js   the Constitution Annotated essays of one Advanced doctrine part
  docs/data/clause-text.js     window.CLAUSE_TEXT: constitution.js with only the name, place and words of each clause (a tenth of it)
  docs/data/clause/<id>.js     window["CLAUSE_<id>"]: one clause of the Annotated Constitution in full, with "cr", its leading cases [id, name, citation,
                               year, later citations], and "a", its articles
  docs/data/picks/games.js     window.PICKS_games: {c: the cases the games ask about, with the fields the games show}
  docs/data/statute-cases/<id>.js   window["STATUTE_CASES_<id>"]: "c", [case id, name, citation, year, start of the summary, later
                               citations] for each case on a major statute's page, and "o" the cases whose opinions name it
  docs/data/statute-refs.js    window.STATUTE_REFS = {statutes: [{id, n, rx, blurb, nc: number of cases, u: U.S. Code link, w: Wikipedia article}]}: what a page needs to
                               name and link the major statutes, a tenth of statutes.js

  docs/data/justice-cases/<id>.js   window["JUSTICE_CASES_<id>"] = {V, S, I}: votes.js, scotus-lite.js and case_impact.js cut to the cases one justice
                               wrote in or the justice's profile names; V.n = [votes, in dissent] counts all the votes
  docs/data/doctrine-cases.js  window.DOCTRINE_CASES = {d: [[doctrine id, name], ...], c: {case id: [places in d, ...]}}
  docs/data/split-ids.js       window.SPLIT_IDS: the appeals decisions that are part of a circuit split in splits.js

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


def us_cite(c):   # as usCit() in app.js
    cit = c.get('citUS') or ''
    return cit if re.fullmatch(r'\d+ U\.S\. \d+', cit) else c.get('cit') or ''


def shard(i):   # as bookShard() in app.js
    h = 0
    for ch in i:
        h = (h * 31 + ord(ch)) & 0xffff
    return h % 64


def folder(name, keep=None):
    os.makedirs(f'{DATA}/{name}', exist_ok=True)
    for f in set(os.listdir(f'{DATA}/{name}')) - keep if keep else ():
        os.remove(f'{DATA}/{name}/{f}')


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
    courses = load_js('syllabi')['courses']
    weeks = [w for c in courses for w in c['weeks']]
    used = {b for c in courses for b in c['books']} | {r['b'] for w in weeks for r in w.get('r') or []}
    changed += save('outlines', {'a': records((x for w in weeks for x in w['a'] + (w.get('k') or [])), FULL),
                                 'c': [{k: cases[i][k] for k in ('id', 'n', 'cit', 'citUS', 'y') if cases[i].get(k)} for i in dict.fromkeys(x for w in weeks for x in w['c']) if i in cases],
                                 'b': [{k: b.get(k) for k in ('id', 'title', 'authors', 'cover')} for b in books if b['id'] in used]})
    changed += save('doctrine', {'a': records((x for p in load_js('advanced')['parts'] for s in p['sections'] for x in s['articles']), LINE)})
    con = load_js('constitution')
    changed += write(f'{DATA}/clause-text.js', f'window.CLAUSE_TEXT={dumps({**con, "clauses": [{k: c[k] for k in ("id", "name", "unit", "loc", "hl")} for c in clauses]})};\n')
    folder('clause', {c['id'] + '.js' for c in clauses})
    for c in clauses:
        cr = [[i, cases[i]['n'], us_cite(cases[i]), cases[i].get('y') or 0, (impact.get(i) or [0, 0, 0])[2]] for i in c['cases'] if i in cases]
        changed += write(f'{DATA}/clause/{c["id"]}.js', f'window["CLAUSE_{c["id"]}"]={dumps({**c, "cr": cr, "a": records(c["articles"], LINE)})};\n')
    writers, by = {norm(n) for b in books for n in b['authors']}, {}
    for a in arts.values():
        for n in a.get('a') or []:
            if norm(n) in writers:
                by.setdefault(norm(n), [n, 0])[1] += 1
    # the Books page: what a tile shows, and the note its search reads
    B, inlist = load_js('books'), {}
    for b in books:
        x = inlist[b['id']] = {k: b[k] for k in ('id', 'title', 'authors', 'cat', 'year', 'essential', 'intro', 'note', 'cover') if b.get(k) is not None}
        x['nr'] = len(b['reviews'])
        if b.get('gr'):
            x['gr'] = {k: b['gr'][k] for k in ('rating', 'count')}
        if b.get('cites'):
            x['cites'] = {k: b['cites'][k] for k in ('n', 'src')}
    changed += write(f'{DATA}/books-list.js', f'window.BOOKS_LIST={dumps({"books": list(inlist.values()), "categories": B["categories"]})};\n')
    # one book's page: 64 files, by a hash of its id (bookShard() in app.js)
    shards, bycat = [{} for _ in range(64)], {}
    for b in books:
        bycat.setdefault(b['cat'], []).append(b['id'])
    for b in books:
        shards[shard(b['id'])][b['id']] = {'b': b, 'by': {norm(n): by[norm(n)] for n in b['authors'] if norm(n) in by},
                                           'a': records(b['reviews'] + (b.get('sc') or []), FULL)}
    folder('book')
    tile = {i: {k: v for k, v in x.items() if k not in ('note', 'cat', 'essential', 'intro')} for i, x in inlist.items()}
    changed += write(f'{DATA}/book/more.js', f'window.BOOK_MORE={dumps({"n": B["citedBooks"], "c": {c: [tile[i] for i in ids[:7]] for c, ids in bycat.items()}})};\n')
    for i, o in enumerate(shards):
        changed += write(f'{DATA}/book/{i}.js', f'window.BOOK_{i}={dumps(o)};\n')

    # the Originalist's Corner: its topics and sources, then the passages of each topic
    corner = load_js('corner')
    changed += write(f'{DATA}/corner-index.js', f'window.CORNER_INDEX={dumps({**{k: v for k, v in corner.items() if k != "passages"}, "n": len(corner["passages"])})};\n')
    folder('corner', {i + '.js' for i in corner['index']})
    for i, srcs in corner['index'].items():
        ps = {x: corner['passages'][x] for xs in srcs.values() for x in xs if x in corner['passages']}
        changed += write(f'{DATA}/corner/{i}.js', f'window["CORNER_{i}"]={dumps(ps)};\n')

    # the Constitution Annotated essays on each part of the Advanced doctrine
    essays, parts = load_js('commentary')['sections'], load_js('advanced')['parts']
    folder('commentary', {p['id'] + '.js' for p in parts})
    for p in parts:
        changed += write(f'{DATA}/commentary/{p["id"]}.js', f'window["COMMENTARY_{p["id"]}"]={dumps({"sections": {s["id"]: essays[s["id"]] for s in p["sections"] if s["id"] in essays}})};\n')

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
        ds = c.get('ds') or ''
        return [i, c['n'], us_cite(c), c.get('y') or 0,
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
    # for a justice's page: votes.js, scotus-lite.js and case_impact.js cut to the cases the justice wrote in or the profile names
    V, I = load_js('votes'), load_js('case_impact')
    who = [j['id'] for j in load_js('justices')['justices']]
    folder('justice-cases', {j + '.js' for j in who})
    seat = {}
    for n, x in enumerate(V['j']):
        seat.setdefault(x[1], set()).add(n)
    mine = {j: ({}, [0, 0]) for j in who}
    owner = {n: j for j in who for n in seat.get(j, ())}
    for cid, r in V['c'].items():
        for side in (2, 3):
            for n, f in r[side]:
                if n not in owner:
                    continue
                c, votes = mine[owner[n]]
                votes[0] += 1
                votes[1] += side == 3
                if f:
                    c.setdefault(cid, [r[0], r[1], [], []])[side].append([0, f])
    for j, (c, votes) in mine.items():
        named = set(c)
        try:
            t = open(f'{DATA}/justice-profiles/{j}.js', encoding='utf-8').read()
            named |= {x for x in re.findall(r'"([^"]+)"', t) if x in cases}
        except FileNotFoundError:
            pass
        o = {'V': {'src': V['src'], 'j': [['', j]], 'c': c, 'n': votes},
             'S': {'cases': [{k: cases[i][k] for k in ('id', 'n', 'cit', 'dec', 'y', 'citUS') if cases[i].get(k)} for i in sorted(named) if i in cases]},
             'I': {'c': {i: I['c'][i] for i in sorted(named) if i in I['c']}}}
        changed += write(f'{DATA}/justice-cases/{j}.js', f'window["JUSTICE_CASES_{j}"]={dumps(o)};\n')
    # for the current docket's "Who may be writing each opinion": this term's argued cases already decided, their votes, the sitting justices
    K = load_js('docket')
    argued = {n for s in K.get('sittings') or [] for d in s['days'] for n in d['cases']}
    term = [c for c in cases.values() if str(c.get('t')) == str(K['term']) and c.get('d') in argued]
    now = {'S': {'cases': [{k: c[k] for k in ('id', 'n', 't', 'd', 'dec') if c.get(k)} for c in term]},
           'V': {'j': V['j'], 'c': {c['id']: V['c'][c['id']][:3] for c in term if c['id'] in V['c']}},
           'J': {'justices': [{k: j[k] for k in ('id', 'name', 'last', 'roles') if k in j} for j in load_js('justices')['justices'] if any(not r.get('end') for r in j.get('roles') or [])]}}
    changed += write(f'{DATA}/term-opinions.js', f'window.TERM_OPINIONS={dumps(now)};\n')
    # for an appeals decision's page: the doctrines each Supreme Court case it cites is filed under, and the decisions in a circuit split
    D, of = load_js('doctrines')['d'], {}
    for n, d in enumerate(D):
        for c in d['cases']:
            of.setdefault(c[0], []).append(n)
    changed += write(f'{DATA}/doctrine-cases.js', f'window.DOCTRINE_CASES={dumps({"d": [[d["id"], d["name"]] for d in D], "c": of})};\n')
    changed += write(f'{DATA}/split-ids.js', f'window.SPLIT_IDS={dumps(sorted({str(d[0]) for x in load_js("splits")["s"] for d in x["ds"]}))};\n')
    print(f'page picks: {len(ids)} statutes; {changed} files changed')


if __name__ == '__main__':
    main()
