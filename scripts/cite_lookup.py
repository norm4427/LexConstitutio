"""Look up OpenAlex citation counts for harvested articles that arrived without one (Digital Commons and WordPress
journals), by title. Many law review articles are in OpenAlex but not attributed to their journal, so a title search
finds them. Titles are searched 10 at a time with OR'd phrase filters (one request = 10 credits; the shared free
budget is 1,000 credits a day, an API key gives 10,000). Results are cached in data/raw/lrc/cites2.json, so the script
can be re-run each day until done (cites.json holds counts matched by an older, looser rule and is no longer read).
cite_match.py decides whether a record is the article.
Usage: python scripts/cite_lookup.py [data/raw/new_articles.js]   (set OPENALEX_KEY to use a key)
"""
import json, os, sys, time, urllib.parse, urllib.request
import local_keys  # noqa: F401  (loads API keys from .keys.env)
import cite_match

SRC = sys.argv[1] if len(sys.argv) > 1 else 'data/raw/new_articles.js'
CACHE = 'data/raw/lrc/cites2.json'
KEY = os.environ.get('OPENALEX_KEY', '')
BATCH = 10


def main():
    s = open(SRC, encoding='utf-8').read()
    d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    arts, journals = d['articles'], {j['id']: j['name'] for j in d['journals']}
    index = json.loads(open('site-data/articles/articles.js', encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    ids = {a['id'] for a in arts}
    repeats = cite_match.recurring(arts + [a for a in index['articles'] if a['id'] not in ids])
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    todo = [a for a in arts if a.get('c') is None and a['id'] not in cache and cite_match.search_phrase(a.get('tf', a['t']))]
    print(f'{len(todo)} articles to look up ({len(cache)} cached)', flush=True)
    remaining = None
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        phrases = sorted({'"' + cite_match.search_phrase(a.get('tf', a['t'])) + '"' for a in batch})
        params = {'filter': 'title.search:' + '|'.join(phrases), 'per_page': 200, 'select': cite_match.SELECT}
        if KEY:
            params['api_key'] = KEY
        works = []
        try:
            for page in (1, 2, 3):            # a common title can fill a page with other works
                url = 'https://api.openalex.org/works?' + urllib.parse.urlencode(dict(params, page=page))
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio/1.0'}), timeout=90) as r:
                    remaining = int(r.headers.get('X-RateLimit-Remaining') or 0)
                    got = json.load(r)
                works += got.get('results', [])
                if len(works) >= got['meta']['count']:
                    break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print('daily OpenAlex budget used up; re-run tomorrow (or set OPENALEX_KEY)', flush=True); break
            print('error', e.code, flush=True); time.sleep(10); continue
        except Exception as e:
            print('error', e, flush=True); time.sleep(10); continue
        for a in batch:                       # None = searched, not found
            cache[a['id']] = cite_match.best_count(a, works, journals.get(a['j']), repeats)
        json.dump(cache, open(CACHE, 'w', encoding='utf-8'))
        found = sum(1 for v in cache.values() if v is not None)
        print(f'{min(i + BATCH, len(todo))}/{len(todo)} searched; matched so far {found}; credits left {remaining}', flush=True)
        if remaining is not None and remaining < 35:
            print('stopping before the daily budget runs out; re-run tomorrow (or set OPENALEX_KEY)', flush=True); break
        time.sleep(0.3)


if __name__ == '__main__':
    main()
