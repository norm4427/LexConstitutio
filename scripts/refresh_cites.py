"""Refresh citation counts (`c`, OpenAlex's cited_by_count) across the article index, newest articles first.

1. Articles with a DOI: looked up 50 at a time by DOI (1 credit a request), so every DOI article's count is current.
2. Articles without a DOI (repository and journal-site entries): searched by title, 10 at a time with OR'd phrase
   filters (10 credits a request), newest first, until the day's budget is nearly spent. cite_match.py decides whether a
   record is the article (the rule cite_lookup.py uses too); counts cached under an older rule are looked up again.
OpenAlex's shared free budget is 1,000 credits a day (an API key, OPENALEX_KEY, gives more). Results are cached in
data/raw/cites_refresh.json with the date looked up; a count less than 30 days old is not looked up again, so the script
can be re-run daily until every article has been checked. A search that finds nothing leaves an existing count alone, unless
the title is unsigned, recurring or very short (cite_match.needs_proof): then the count is removed.
Run from the repo root (before fix_text.py):  python scripts/refresh_cites.py [--titles-only|--dois-only]
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import local_keys  # noqa: F401  (loads API keys from .keys.env)
import cite_match

CACHE = 'data/raw/cites_refresh.json'
KEY = os.environ.get('OPENALEX_KEY', '')
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
TODAY = datetime.date.today()
FRESH_DAYS = 30
RESERVE = 30            # credits left untouched


remaining = None


def call(params):
    global remaining
    if KEY:
        params['api_key'] = KEY
    url = 'https://api.openalex.org/works?' + urllib.parse.urlencode(params)
    for n in range(10):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                remaining = int(r.headers.get('X-RateLimit-Remaining') or 0)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # a 429 is either the per-second limit (credits remain: wait and retry) or the day's budget (none left)
                left = e.headers.get('X-RateLimit-Remaining')
                print('  429:', {k: v for k, v in e.headers.items() if 'ratelimit' in k.lower() or 'retry' in k.lower()}, flush=True)
                if left is not None and int(left) <= 0:
                    remaining = 0
                    return None
                time.sleep(float(e.headers.get("Retry-After") or 0) + 1 or 3 * (n + 1))
                continue
            time.sleep(5 * (n + 1))
        except Exception as e:
            print('  request error:', e, flush=True)
            time.sleep(5 * (n + 1))
    return None


def fresh(entry, by_doi=False):
    return entry and (by_doi or entry.get('r') == cite_match.RULE) and (TODAY - datetime.date.fromisoformat(entry['d'])).days < FRESH_DAYS


def main():
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    path = 'site-data/articles/articles.js'
    raw = open(path, encoding='utf-8').read()
    d = json.loads(raw.split('=', 1)[1].rstrip().rstrip(';'))
    journals = {j['id']: j['name'] for j in d['journals']}
    repeats = cite_match.recurring(d['articles'])
    arts = sorted(d['articles'], key=lambda a: -(a.get('y') or 0))
    doi_of = lambda a: (a.get('u') or '').split('doi.org/', 1)[1].lower() if 'doi.org/' in (a.get('u') or '') else None

    if '--titles-only' not in sys.argv:
        todo = [a for a in arts if doi_of(a) and not fresh(cache.get(a['id']), True)]
        print(f'{len(todo)} DOI articles to refresh', flush=True)
        for i in range(0, len(todo), 50):
            batch = todo[i:i + 50]
            res = call({'filter': 'doi:' + '|'.join(doi_of(a) for a in batch), 'per-page': 50, 'select': 'doi,cited_by_count'})
            if res is None:
                print('OpenAlex budget used up; re-run tomorrow', flush=True)
                break
            res = res.get('results', [])
            got = {(w.get('doi') or '').replace('https://doi.org/', '').lower(): w.get('cited_by_count') or 0 for w in res}
            for a in batch:
                cache[a['id']] = {'c': got.get(doi_of(a)), 'd': TODAY.isoformat()}
            if i % 1000 == 0:
                print(f'  {i + len(batch)}/{len(todo)} DOIs; credits left {remaining}', flush=True)
                json.dump(cache, open(CACHE, 'w', encoding='utf-8'))
            if remaining is not None and remaining < RESERVE:
                break
            time.sleep(0.2)

    if '--dois-only' not in sys.argv:
        todo = [a for a in arts if not doi_of(a) and not fresh(cache.get(a['id'])) and cite_match.search_phrase(a.get('tf', a['t']))]
        print(f'{len(todo)} articles without a DOI to search by title (newest first)', flush=True)
        for i in range(0, len(todo), 10):
            if remaining is not None and remaining < RESERVE + 30:
                print('stopping before the daily budget runs out; re-run tomorrow', flush=True)
                break
            batch = todo[i:i + 10]
            phrases = sorted({'"' + cite_match.search_phrase(a.get('tf', a['t'])) + '"' for a in batch})
            works = []
            for page in (1, 2, 3):            # a common title can fill a page with other works
                res = call({'filter': 'title.search:' + '|'.join(phrases), 'per_page': 200, 'page': page,
                            'select': cite_match.SELECT})
                if res is None:
                    break
                works += res.get('results', [])
                if len(works) >= res['meta']['count']:
                    break
            if res is None:
                print('OpenAlex budget used up; re-run tomorrow', flush=True)
                break
            for a in batch:
                cache[a['id']] = {'c': cite_match.best_count(a, works, journals.get(a['j']), repeats),
                                  'd': TODAY.isoformat(), 'r': cite_match.RULE}
            if (i // 10) % 20 == 0:
                print(f'  {i + len(batch)}/{len(todo)} searched; credits left {remaining}', flush=True)
                json.dump(cache, open(CACHE, 'w', encoding='utf-8'))
            time.sleep(1.0)

    json.dump(cache, open(CACHE, 'w', encoding='utf-8'))
    changed = removed = 0
    for a in d['articles']:
        e = cache.get(a['id'])
        if a.get('rv') or a.get('cx'):      # book reviews: the database's count belongs to the reviewed book (review_cites.py)
            continue
        if e and not doi_of(a) and e.get('r') != cite_match.RULE:
            continue                        # found under an older matching rule
        if e and e.get('c') is None and not doi_of(a) and a.get('c') is not None and cite_match.needs_proof(a, repeats):
            del a['c']
            removed += 1
        elif e and e.get('c') is not None and a.get('c') != e['c']:
            a['c'] = e['c']
            changed += 1
    open(path, 'w', encoding='utf-8').write(raw.split('=', 1)[0] + '=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')
    have = sum(1 for a in d['articles'] if a.get('c') is not None)
    print(f'{changed} citation counts updated, {removed} unconfirmed ones removed; {have} of {len(d["articles"])} articles now have a count')


if __name__ == '__main__':
    main()
