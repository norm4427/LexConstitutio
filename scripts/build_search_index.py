"""Build docs/data/search-index.js, the small index behind the site-wide smart search (docs/app-search.js).

window.SEARCH_INDEX = {J: justices, S: statutes, B: books, G: guide topics, T: Originalist's Corner topics,
                       C: constitutional clauses, W: library works}
Everything is read from data files already on the site (no new data). Cases come from data/caseindex.js at search time.
Run after rebuilding statutes, books, justices, guide, corner, constitution or the library index:
    python scripts/build_search_index.py
"""
import json, os, re

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'data')


def load(name):
    s = open(os.path.join(D, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def year(s):
    m = re.search(r'(\d{4})', s or '')
    return int(m.group(1)) if m else 0


out = {}
J = load('justices')['justices']
out['J'] = [[j['id'], j['name'], j.get('last', ''), year(j['roles'][0]['start']) if j.get('roles') else 0,
             max((year(r.get('end')) or 0 for r in j.get('roles', [])), default=0), j['roles'][0]['pos'] if j.get('roles') else ''] for j in J]

S = load('statutes')['statutes']
out['S'] = [[s['id'], s['n'], (s.get('wiki') or {}).get('title', ''), len(s.get('cases') or [])] for s in S]

B = load('books')['books']
out['B'] = [[b['id'], b['title'], b.get('authors') or [], str(b.get('year') or ''), (b.get('cites') or {}).get('n', 0)] for b in B if b.get('essential') is not False]

G = load('guide')['topics']
out['G'] = [[g['id'], g['title'], g.get('tagline', '')] for g in G]

C = load('corner')['topics']
out['T'] = [[t['id'], t['name'], t.get('desc', ''), t.get('n', 0)] for t in C]

K = load('constitution')['clauses']
out['C'] = [[c['id'], c['name'], c.get('loc', '')] for c in K]

W = json.loads(open(os.path.join(D, 'lib-index.js'), encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
out['W'] = [[w['id'], w['title'], w.get('author', ''), w.get('year', '')] for w in W]

s = 'window.SEARCH_INDEX = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';'
open(os.path.join(D, 'search-index.js'), 'w', encoding='utf-8').write(s)
print('search-index.js', len(s) // 1024, 'KB;', {k: len(v) for k, v in out.items()})
