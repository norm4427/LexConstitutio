"""Fetch OpenAlex data for the author pages (resumable, cached under data/raw/authors/).

Step 1 (works): find each site article's OpenAlex work, to learn the OpenAlex author IDs on it.
  * articles with a DOI: looked up 50 at a time by DOI (cheap list queries);
  * articles without a DOI: searched by title, 20 at a time with OR'd phrase filters. A match needs the same title (or the main
    title before a colon), a publication year within 2 years, and a shared author surname (the rule refresh_cites.py uses).
    Only one unmatched article per author is searched in a pass (their most cited first), authors with 2+ articles first,
    because one confirmed work is enough to identify an author.
  Results (hits and misses) are cached in data/raw/authors/oa_works.json, so re-runs only do what is missing.
Step 2 (authors): the OpenAlex author records (affiliations with years, topics, works/citation counts) for every author ID
  found, 50 at a time, cached in data/raw/authors/oa_authors.json.
OpenAlex's free key allows USD 1 of requests a day (list queries 0.0001, searches 0.001); the script reads the remaining budget
from /rate-limit and stops with RESERVE left for the other jobs that share the key. Re-run on later days to continue.
Run from the repo root:  python scripts/author_openalex.py [--dois-only|--titles-only|--authors-only] [--passes N]
Then:  python scripts/build_authors.py
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import local_keys  # noqa: F401  (loads OPENALEX_KEY from .keys.env; never printed)

D = 'data/raw/authors'
WORKS, AUTH = f'{D}/oa_works.json', f'{D}/oa_authors.json'
KEY = os.environ.get('OPENALEX_KEY', '')
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
RESERVE = 0.15          # USD (15% of the day's budget) left untouched for the other jobs sharing the key
TODAY = datetime.date.today().isoformat()


def norm(t):
    return re.sub(r'[^a-z0-9 ]', '', re.sub(r'\s+', ' ', (t or '').lower().replace('&', 'and'))).strip()


def main_title(t):
    m = norm(re.split(r'[:?]', t)[0])
    return m if len(m.split()) >= 4 else norm(t)


def surnames(names):
    out = set()
    for n in names:
        parts = (n or '').split(',')[0].split()
        if parts:
            out.add(re.sub(r'[^a-z]', '', parts[-1].lower()))
    return out - {''}


def left_usd():
    try:
        with urllib.request.urlopen(urllib.request.Request('https://api.openalex.org/rate-limit?api_key=' + KEY, headers=UA), timeout=30) as r:
            return json.load(r)['rate_limit']['daily_remaining_usd']
    except Exception as e:
        print('  rate-limit check failed:', e, flush=True)
        return None


def get(endpoint, params):
    params = dict(params, api_key=KEY)
    url = 'https://api.openalex.org/' + endpoint + '?' + urllib.parse.urlencode(params)
    for n in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return json.load(r).get('results', [])
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(float(e.headers.get('Retry-After') or 0) + 2)
                if (left_usd() or 1) <= 0:
                    return None
                continue
            time.sleep(5 * (n + 1))
        except Exception as e:
            print('  request error:', e, flush=True)
            time.sleep(5 * (n + 1))
    return None


def load(p):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def save(p, o):
    os.makedirs(D, exist_ok=True)
    json.dump(o, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)


def slim(w):
    """-> {'w': work id, 'au': [[author id, name, [institution names]], ...]}"""
    return {'w': w['id'].rsplit('/', 1)[-1], 't': w.get('display_name') or '',
            'au': [[(((x.get('author') or {}).get('id')) or '').rsplit('/', 1)[-1], (x.get('author') or {}).get('display_name') or '',
                    [i.get('display_name') for i in x.get('institutions') or []]] for x in w.get('authorships') or []]}


def articles():
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])['articles']


def step_works(arts, works, dois, titles, passes):
    doi_of = lambda a: (a.get('u') or '').split('doi.org/', 1)[1].lower() if 'doi.org/' in (a.get('u') or '') else None
    if dois:
        todo = [a for a in arts if doi_of(a) and a['id'] not in works and a.get('a')]
        print(f'{len(todo)} DOI articles to look up', flush=True)
        for i in range(0, len(todo), 50):
            batch = todo[i:i + 50]
            res = get('works', {'filter': 'doi:' + '|'.join(doi_of(a) for a in batch), 'per_page': 50, 'select': 'id,doi,display_name,authorships'})
            if res is None:
                print('request failed / budget used up', flush=True)
                break
            got = {(w.get('doi') or '').replace('https://doi.org/', '').lower(): slim(w) for w in res}
            for a in batch:
                works[a['id']] = dict(got.get(doi_of(a)) or {'w': None}, d=TODAY)
            if (i // 50) % 20 == 0:
                print(f'  {i + len(batch)}/{len(todo)} DOIs', flush=True)
                save(WORKS, works)
            time.sleep(0.1)
        save(WORKS, works)
    if titles:
        for p in range(passes):
            cnt = {}
            for a in arts:
                for n in a.get('a') or []:
                    cnt[n] = cnt.get(n, 0) + 1
            # authors that already have a confirmed work need nothing more
            have = set()
            for a in arts:
                if works.get(a['id'], {}).get('w'):
                    have.update(a.get('a') or [])
            pick = {}
            for a in sorted(arts, key=lambda a: -(a.get('c') or 0)):
                if doi_of(a) or a['id'] in works or not a.get('a') or a.get('rv') or a.get('cx'):
                    continue
                if len(main_title(a['t']).split()) < 3:
                    continue
                for n in a['a']:
                    if n not in have and (p > 0 or cnt[n] >= 2) and n not in pick:
                        pick[n] = a
            todo = list({a['id']: a for a in pick.values()}.values())
            print(f'pass {p + 1}: {len(todo)} articles to search by title', flush=True)
            if not todo:
                break
            stop = False
            for i in range(0, len(todo), 20):
                left = left_usd()
                if left is not None and left < RESERVE + 0.01:
                    print(f'stopping: ${left} left of the day\'s budget; re-run tomorrow', flush=True)
                    stop = True
                    break
                batch = todo[i:i + 20]
                phrases = ['"' + ' '.join(main_title(a['t']).replace('"', '').split()[:12]) + '"' for a in batch]
                res = get('works', {'filter': 'title.search:' + '|'.join(phrases), 'per_page': 200, 'select': 'id,display_name,publication_year,authorships'})
                if res is None:
                    stop = True
                    break
                cand = [(norm(x.get('display_name')), x.get('publication_year'), slim(x), surnames([(au.get('author') or {}).get('display_name') or '' for au in x.get('authorships') or []])) for x in res]
                for a in batch:
                    mt, full, y, au = main_title(a['t']), norm(a['t']), a.get('y'), surnames(a.get('a') or [])
                    best = None
                    for t, py, sl, rau in cand:
                        if not (t == full or t.startswith(mt) or (full.startswith(t) and len(t) > 25)):
                            continue
                        if y and py and abs(py - y) > 2:
                            continue
                        if not (au & rau):
                            continue
                        best = best or sl
                    works[a['id']] = dict(best or {'w': None}, d=TODAY)
                if (i // 20) % 10 == 0:
                    print(f'  {i + len(batch)}/{len(todo)} searched', flush=True)
                    save(WORKS, works)
                time.sleep(1.0)
            save(WORKS, works)
            if stop:
                break


def step_authors(works, auth):
    ids = sorted({au[0] for w in works.values() for au in w.get('au', []) if au[0]} - set(auth))
    print(f'{len(ids)} OpenAlex author records to fetch', flush=True)
    for i in range(0, len(ids), 50):
        batch = ids[i:i + 50]
        res = get('authors', {'filter': 'openalex:' + '|'.join(batch), 'per_page': 50,
                              'select': 'id,display_name,orcid,works_count,cited_by_count,affiliations,topics'})
        if res is None:
            print('request failed / budget used up', flush=True)
            break
        for r in res:
            r['topics'] = [{'n': t['display_name'], 'c': t.get('count'), 'f': (t.get('field') or {}).get('display_name'), 's': (t.get('subfield') or {}).get('display_name')} for t in (r.get('topics') or [])[:8]]
            r['affiliations'] = [{'n': x['institution'].get('display_name'), 'ty': x['institution'].get('type'), 'cc': x['institution'].get('country_code'), 'y': x.get('years') or []} for x in r.get('affiliations') or []]
            auth[r['id'].rsplit('/', 1)[-1]] = dict(r, id=r['id'].rsplit('/', 1)[-1], d=TODAY)
        for b in batch:
            auth.setdefault(b, {'id': b, 'missing': True, 'd': TODAY})
        if (i // 50) % 20 == 0:
            print(f'  {i + len(batch)}/{len(ids)}', flush=True)
            save(AUTH, auth)
        time.sleep(0.1)
    save(AUTH, auth)


def main():
    args = sys.argv[1:]
    passes = int(args[args.index('--passes') + 1]) if '--passes' in args else 1
    arts = articles()
    works, auth = load(WORKS), load(AUTH)
    only = [x for x in ('--dois-only', '--titles-only', '--authors-only') if x in args]
    if not only or '--dois-only' in only or '--titles-only' in only:
        step_works(arts, works, not only or '--dois-only' in only, not only or '--titles-only' in only, passes)
    if not only or '--authors-only' in only:
        step_authors(works, auth)
    hit = sum(1 for w in works.values() if w.get('w'))
    print(f'{hit} of {len(works)} looked-up articles matched an OpenAlex work; {len(auth)} author records cached')


if __name__ == '__main__':
    main()
