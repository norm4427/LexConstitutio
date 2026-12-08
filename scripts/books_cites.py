"""Better citation counts for books (docs/data/books.js `cites`), resumable and cached.

Method (replaces the one-record OpenAlex lookup of books_impact.sh / books_enrich.oa_cites):
  * one OpenAlex query per book: type:book works whose title matches the book's main title words (cached at
    data/raw/books/<id>.oa3.json; delete a file to refetch). Needs OPENALEX_KEY in .keys.env.
  * a record counts only if (1) its main title (before the colon) equals the book's, or starts with it when that is
    long (>= 12 letters), AND (2) an author's surname matches (editors count; a book with only a corporate author
    needs an exact full-title match and no author), AND (3) it is not dated before the book's first year - 10.
  * all matching records are SUMMED: OpenAlex splits a book across editions/imprints, each with its own count.
  * type:book excludes journal articles, so book reviews titled like the book never add to the count.
  * existing counts from other sources (Semantic Scholar) are kept when larger.
Run from the repo root:  python scripts/books_cites.py [--fetch N] [--report]
  --fetch N   fetch at most N uncached books this run (default: all); stops cleanly when the daily budget is spent
  --reserve X stop when the OpenAlex daily allowance left falls to $X (default 0.3, kept for the 8 AM media job)
  --report    only rebuild/print coverage from the cache
"""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_keys  # noqa: F401,E402
from books_enrich import load_js, nt, surname, fold  # noqa: E402

RAW = 'data/raw/books'
STOP = {'the', 'a', 'an', 'of', 'and', 'in', 'on', 'to', 'for', 'or', 'by', 'at', 'with', 'from'}


def main_title(t):
    return re.split(r'\s*[:;]\s*|\s+[-–—]\s+', t or '')[0]


def query_words(t):
    w = [x for x in re.findall(r"[A-Za-z0-9']+", fold(main_title(t))) if x.lower() not in STOP]
    return ' '.join(w[:7])


def fetch(b):
    path = f'{RAW}/{b["id"]}.oa3.json'
    if os.path.exists(path):
        return True
    q = query_words(b['title'])
    if len(q) < 3:
        json.dump({'results': []}, open(path, 'w'))
        return True
    p = {'filter': 'title.search:' + q.replace(',', ' ') + ',type:book', 'per_page': 25,
         'select': 'id,title,publication_year,cited_by_count,authorships', 'api_key': os.environ.get('OPENALEX_KEY', '')}
    try:
        with urllib.request.urlopen('https://api.openalex.org/works?' + urllib.parse.urlencode(p), timeout=60) as r:
            d = json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        if e.code in (402, 403, 429):
            print('OpenAlex budget/limit reached:', e.code)
            return None
        print('  http', e.code, b['id'])
        return False
    except Exception as e:
        print('  error', type(e).__name__, b['id'])
        return False
    json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    time.sleep(0.1)
    return True


def match(b, d):
    """(sum, [records]) of OpenAlex book records that are this book"""
    mk = nt(main_title(b['title']))
    full = nt(b['title'])
    lasts = {surname(a) for a in b['authors'] if surname(a)}
    seen, out = set(), []
    for r in d.get('results') or []:
        t = nt(main_title(r.get('title')))
        if not (t == mk or (len(mk) >= 12 and t.startswith(mk))):
            continue
        names = [x['author']['display_name'] for x in r.get('authorships') or [] if x.get('author')]
        if lasts and names:
            if not any(surname(n) in lasts for n in names):
                continue
        elif nt(r.get('title')) != full:
            continue
        if r.get('publication_year') and b.get('year') and r['publication_year'] < b['year'] - 10:
            continue
        if r['id'] in seen:
            continue
        seen.add(r['id'])
        out.append(r)
    return out


def left_usd():
    """OpenAlex daily allowance left in USD, or None if it can't be read"""
    try:
        r = json.load(urllib.request.urlopen('https://api.openalex.org/rate-limit?api_key=' + os.environ.get('OPENALEX_KEY', ''), timeout=30))
        return r['rate_limit']['daily_remaining_usd']
    except Exception:
        return None


def main():
    args = sys.argv[1:]
    limit = int(args[args.index('--fetch') + 1]) if '--fetch' in args else 10 ** 9
    reserve = float(args[args.index('--reserve') + 1]) if '--reserve' in args else 0.3
    B = load_js('docs/data/books.js')
    books = B['books']
    if '--report' not in args:
        done = 0
        for b in books:
            if os.path.exists(f'{RAW}/{b["id"]}.oa3.json'):
                continue
            if done >= limit:
                break
            if done % 25 == 0:
                left = left_usd()
                if left is not None and left <= reserve:
                    print(f'OpenAlex allowance down to ${left:.2f} (reserve ${reserve}); stopping, rerun after 00:00 UTC')
                    break
            r = fetch(b)
            if r is None:
                break
            done += r
            if done % 100 == 0 and r:
                print('  fetched', done, flush=True)
        print('fetched this run:', done)
    before = sum(1 for b in books if b.get('cites'))
    cached = n_new = 0
    for b in books:
        path = f'{RAW}/{b["id"]}.oa3.json'
        if not os.path.exists(path):
            continue
        cached += 1
        recs = match(b, json.load(open(path, encoding='utf-8')))
        n = sum(r.get('cited_by_count') or 0 for r in recs)
        old = b.get('cites')
        if n > 0 and (not old or old.get('src') != 'OpenAlex' and n >= old['n'] or old.get('src') == 'OpenAlex'):
            c = {'n': n, 'src': 'OpenAlex', 'url': max(recs, key=lambda r: r.get('cited_by_count') or 0)['id']}
            if len(recs) > 1:
                c['recs'] = len(recs)
            if not old:
                n_new += 1
            b['cites'] = c
    ranked = sorted((b for b in books if b.get('cites')), key=lambda b: -b['cites']['n'])
    for i, b in enumerate(ranked):
        b['cites']['rank'] = i + 1
    B['citedBooks'] = len(ranked)
    open('docs/data/books.js', 'w', encoding='utf-8').write('window.BOOKS=' + json.dumps(B, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + ';')
    print(f'books {len(books)}; cached queries {cached}; with count before {before}, after {len(ranked)} (+{n_new} new)')


if __name__ == '__main__':
    main()
