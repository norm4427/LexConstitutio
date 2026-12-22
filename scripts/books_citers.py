"""'Cited on Lex Constitutio': which of the site's articles cite each book (docs/data/books.js `sc` = article ids).

The site's articles carry no reference lists, so this goes through OpenAlex from the book's side:
  1. the OpenAlex book records that books_cites.py matched to the book (cache data/raw/books/<id>.oa3.json);
  2. every work OpenAlex says cites any of those records (filter=cites:W1|W2, cursor paging, cached at
     data/raw/books/<id>.citers.json as [id, title, year]);
  3. citing works are matched to the site's articles by normalized title (14+ letters, not 'Introduction'/'Foreword' etc.) AND publication year within 1, only when exactly one article fits; articles flagged
     as book reviews (rv) are left out (the book's reviews have their own section); a citer whose title equals the
     book's own title is skipped (OpenAlex files reviews under the book).
Resumable (cached per book); stops cleanly when the OpenAlex budget is spent. Run from the repo root:
  python scripts/books_citers.py [--fetch N]      (re-run books_cites.py afterwards to keep `cites`; both write books.js)
"""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_keys  # noqa: F401,E402
from books_enrich import load_js, nt  # noqa: E402
import books_cites as bc  # noqa: E402

RAW = 'data/raw/books'
MAXPAGES = 6
GENERIC = {'introduction', 'foreword', 'preface', 'symposiumintroduction', 'editorsnote', 'conclusion', 'epilogue', 'prologue', 'response', 'tribute', 'afterword', 'forward', 'comment', 'note', 'bookreview', 'bookreviews', 'recentcases', 'recentbooks', 'invitationtoparticipate'}


def fetch_citers(b, recs):
    path = f'{RAW}/{b["id"]}.citers.json'
    if os.path.exists(path):
        return True
    ids = [r['id'].rsplit('/', 1)[-1] for r in recs[:50]]
    out, cursor = [], '*'
    for _ in range(MAXPAGES):
        p = {'filter': 'cites:' + '|'.join(ids), 'per_page': 200, 'select': 'id,title,publication_year', 'cursor': cursor,
             'api_key': os.environ.get('OPENALEX_KEY', '')}
        try:
            with urllib.request.urlopen('https://api.openalex.org/works?' + urllib.parse.urlencode(p), timeout=90) as r:
                d = json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            print('http', e.code, b['id'])
            return None if e.code in (402, 403, 429) else False
        except Exception as e:
            print('error', type(e).__name__, b['id'])
            return False
        out += [[w['id'].rsplit('/', 1)[-1], w.get('title') or '', w.get('publication_year')] for w in d.get('results') or []]
        cursor = d.get('meta', {}).get('next_cursor')
        if not cursor or not d.get('results'):
            break
        time.sleep(0.1)
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    return True


def main():
    limit = int(sys.argv[sys.argv.index('--fetch') + 1]) if '--fetch' in sys.argv else 10 ** 9
    B = load_js('docs/data/books.js')
    arts = load_js('site-data/articles/articles.js')['articles']
    by_title = {}
    for a in arts:
        if a.get('rv') or a.get('cx'):
            continue
        by_title.setdefault(nt(a['t']), []).append(a)
    yr = {a['id']: a.get('y') for a in arts}
    fetched = matched_books = links = 0
    for b in B['books']:
        p = f'{RAW}/{b["id"]}.oa3.json'
        if not os.path.exists(p):
            continue
        recs = [r for r in bc.match(b, json.load(open(p, encoding='utf-8'))) if (r.get('cited_by_count') or 0) > 0]
        b.pop('sc', None)
        if not recs:
            continue
        if not os.path.exists(f'{RAW}/{b["id"]}.citers.json'):
            if fetched >= limit:
                continue
            r = fetch_citers(b, recs)
            if r is None:
                break
            fetched += bool(r)
            if not r:
                continue
        bk = nt(b['title'].split(':')[0])
        hit = []
        for _id, t, y in json.load(open(f'{RAW}/{b["id"]}.citers.json', encoding='utf-8')):
            k = nt(t)
            if len(k) < 14 or k in GENERIC or k == bk or k == nt(b['title']):
                continue   # 'Introduction', 'Foreword', ... are shared by hundreds of articles
            cand = [a for a in by_title.get(k, []) if y and a.get('y') and abs(a['y'] - y) <= 1]
            if len(cand) == 1 and cand[0]['id'] not in hit:   # ambiguous titles are skipped, never guessed
                hit.append(cand[0]['id'])
        if hit:
            b['sc'] = sorted(hit, key=lambda i: yr.get(i) or 0, reverse=True)
            matched_books += 1
            links += len(hit)
    open('docs/data/books.js', 'w', encoding='utf-8').write('window.BOOKS=' + json.dumps(B, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + ';')
    print(f'fetched {fetched} citer lists; books with site citers {matched_books}; links {links}')


if __name__ == '__main__':
    main()
