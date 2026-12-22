"""Add the law review articles the Supreme Court cites but the index lacks (case_cites_resolve.py + case_cites_parse.py)
to site-data/articles/articles.js, and write data/raw/casecites/court_articles.json for build_crosslinks.py (which turns it into
the Court-cited links on case pages and article pages).

New entries: id ct-<hash>, journal x-<key> (count 0 and ext:1, so journal lists and the "law reviews" count skip it),
ct:1 (taken from a Court citation), topic 'general', link = DOI or a Google Scholar search. Idempotent: earlier ct- entries
and x- journals are removed first.   python scripts/build_court_articles.py
Run build_crosslinks.py afterwards, then stamp.sh and fix_text.py."""
import collections, hashlib, json, re, sys, urllib.parse

sys.path.insert(0, 'scripts')
from build_crosslinks import ABBR

DIR = 'data/raw/casecites'
ART = 'site-data/articles/articles.js'


def clean(s):
    s = (s or '').replace('�', "'").strip().strip(',;:').strip()
    return re.sub(r'\s+', ' ', s)


def main():
    res = json.load(open(f'{DIR}/resolved.json', encoding='utf-8'))
    par = json.load(open(f'{DIR}/parsed.json', encoding='utf-8'))
    kinds = {}
    for line in open(f'{DIR}/cites.jsonl', encoding='utf-8'):
        r = json.loads(line)
        k = re.sub(r"[\s.&']", '', r['j']).lower() + f"|{r['vol']}|{r['p']}"
        kinds.setdefault(k, {})[r['case']] = r['k']
    s = open(ART, encoding='utf-8').read()
    data = json.loads(s[s.index('{'):].rstrip().rstrip(';'))
    arts = [a for a in data['articles'] if not a['id'].startswith('ct-')]
    jr = [j for j in data['journals'] if not j['id'].startswith('x-')]
    have = collections.defaultdict(set)         # title -> years; "Trial by Jury" (1883) is not a 2008 piece of the same name
    for a in arts:
        have[re.sub(r'[^a-z0-9]', '', a['t'].lower())].add(a.get('y') or 0)
    by_jv = collections.defaultdict(list)       # an indexed journal's article cited by the Court: no stub (build_crosslinks links it)
    for a in arts:
        if a.get('v') is not None:
            by_jv[(a['j'], str(a['v']))].append(re.sub(r'[^a-z0-9]', '', a['t'].split(':')[0].lower()))
    new, jnew, links, seen = [], {}, {}, set()
    for k, v in res.items():
        jkey, vol, page = k.split('|')
        cases = v.get('cases') or []
        if v.get('miss'):
            p = par.get(k) or {}
            if not p.get('title'):
                continue
            title, authors, doi, url = clean(p['title']), [clean(x) for x in p.get('authors') or []], None, None
            jname, year = v.get('cj') or jkey, v.get('cy')
        else:
            title = clean(v.get('title'))
            authors = [clean(x) for x in (v.get('authors') or [])]
            doi, jname, year = v.get('doi'), v.get('journal') or v.get('cj') or jkey, v.get('year') or v.get('cy')
        try:
            year = int(year)
        except (TypeError, ValueError):
            year = 0
        norm = re.sub(r'[^a-z0-9]', '', title.lower())
        if len(title) < 8 or not year or norm in seen or norm in ('bookreview', 'bookreviews', 'booknotes', 'keynoteaddress') or (
                norm in have and (len(norm) >= 40 or any(not y or abs(y - year) <= 3 for y in have[norm]))):
            continue
        main = re.sub(r'[^a-z0-9]', '', title.split(':')[0].lower())
        if len(main) >= 15 and any(main in t or (len(t) >= 15 and t in norm) for t in by_jv.get((ABBR.get(jkey), str(vol)), [])):
            continue
        # a pinpoint cite ("28 Pepp. L. Rev. 723, 747") read as its own article: same journal, volume and first author
        # as one already added, with one title inside the other -> keep the first (the lower page wins below)
        twin = next((x for x in new if x['j'] == 'x-' + jkey and str(x.get('v')) == str(vol)
                     and (x['a'][:1] == authors[:1]) and (lambda n2: n2 in norm or norm in n2)(re.sub(r'[^a-z0-9]', '', x['t'].lower()))), None)
        if twin:
            try:
                if int(str(page).split('-')[0]) < twin.get('fp', 10 ** 9):
                    twin['fp'], twin['t'] = int(str(page).split('-')[0]), min(twin['t'], title, key=len)
            except ValueError:
                pass
            links.setdefault(twin['id'], [])
            links[twin['id']] += [[c, kinds.get(k, {}).get(c, 'opinion')] for c in cases if c not in {x[0] for x in links[twin['id']]}]
            continue
        seen.add(norm)
        aid = 'ct-' + hashlib.sha1(k.encode()).hexdigest()[:8]
        u = f'https://doi.org/{doi}' if doi else 'https://scholar.google.com/scholar?q=' + urllib.parse.quote(
            '"' + title + '" ' + ' '.join(authors[:1]))
        e = {'a': authors, 'ab': '', 'id': aid, 'j': 'x-' + jkey, 't': title, 'tp': ['general'], 'u': u, 'y': year, 'ct': 1}
        try:
            e['v'] = int(vol)
            e['fp'] = int(str(page).split('-')[0])
        except ValueError:
            pass
        new.append(e)
        jnew.setdefault('x-' + jkey, {'id': 'x-' + jkey, 'name': clean(jname), 'host': '', 'count': 0, 'specialist': False, 'ext': 1})
        links[aid] = [[c, kinds.get(k, {}).get(c, 'opinion')] for c in cases]
    data['articles'] = arts + new
    data['journals'] = jr + list(jnew.values())
    open(ART, 'w', encoding='utf-8').write('window.CL_DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
    json.dump(links, open(f'{DIR}/court_articles.json', 'w', encoding='utf-8'))
    print(len(new), 'articles added;', len(jnew), 'journals;', sum(len(x) for x in links.values()), 'case links')


main()
