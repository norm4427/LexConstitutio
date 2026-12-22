"""First pages for articles that have none (the article writer needs them for Bluebook citations), from OpenAlex.

About 28,000 of the 43,000 articles in site-data/articles/articles.js have no first page (`fp`): most come from the schools'
repositories, which give volume and issue but not pages. OpenAlex knows many of them (it merged Microsoft Academic's
records), with `biblio.first_page`.

    python scripts/first_page_backfill.py sources      # find each journal's OpenAlex source (cached in data/first_pages.json)
    python scripts/first_page_backfill.py fetch [j ..] # list every work of those sources (cached in data/raw/first_pages/)
    python scripts/first_page_backfill.py match        # match, write data/first_pages.json and docs/data/first-pages.js
    python scripts/first_page_backfill.py apply        # (on the PC) write the pages into articles.js; then rebuild the
                                                       # article shards (build_article_shards.py) and stamp

Matching errs toward leaving a page out. A work matches an article when its normalized title is the same (or, for titles
of 30 characters or more, one title is the other followed by a subtitle), the volume is the same where both have one, the
year is within one, and exactly one first page is left after that. First pages must be whole numbers from 1 to 4999, and
the page must not be the volume or the year (OpenAlex sometimes repeats those). Journals are matched to OpenAlex sources by
the ids already used in scripts/openalex.sh and scripts/sources_new.tsv, else by a name search whose display name must
equal the journal's name; the choices are kept in data/first_pages.json under "sources" so they can be checked or fixed.

docs/data/first-pages.js holds the pages found for articles that still have none in articles.js. The writer reads it
(app-writer.js), so citations are complete before `apply` runs; after `apply` it is rewritten (nearly empty).
Uses only api.openalex.org list calls with page numbers (about $0.0001 of the free daily budget each, no key).
"""
import glob, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

ART = 'site-data/articles/articles.js'
OUT = 'data/first_pages.json'
JS = 'docs/data/first-pages.js'
RAW = 'data/raw/first_pages'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
_last = [0.0]


def get(url):
    wait = 0.25 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for t in range(4):
        try:
            _last[0] = time.time()
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:  # network or rate limit: wait and try again
            print('  retry', t + 1, e, file=sys.stderr)
            time.sleep(5 * (t + 1))
    return None


def load_articles():
    raw = open(ART, encoding='utf-8').read()
    head, body = raw.split('=', 1)
    return raw, head, json.loads(body.rstrip().rstrip(';'))


def norm(t):
    t = unicodedata.normalize('NFKD', str(t or '')).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'[^a-z0-9]+', ' ', t).strip()
    return re.sub(r'^(the|a|an) ', '', t)


def known_sources():
    out = {}
    sh = open('scripts/openalex.sh', encoding='utf-8').read()
    for kind, jid, src in re.findall(r'\b(new|old):([a-z0-9_]+):(S\d+)', sh):
        out[jid] = src
    if os.path.exists('scripts/sources_new.tsv'):
        for line in open('scripts/sources_new.tsv', encoding='utf-8'):
            f = line.rstrip('\n').split('\t')
            if len(f) > 3 and f[1] == 'openalex' and re.match(r'^S\d+$', f[3]):
                out.setdefault(f[0], f[3])
    for line in open('scripts/oa_refs_sources.tsv', encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if len(f) > 1 and re.match(r'^S\d+$', f[1]):
            out.setdefault(f[0], f[1])
    return out


def state():
    if os.path.exists(OUT):
        return json.load(open(OUT, encoding='utf-8'))
    return {'_note': '', 'sources': {}, 'pages': {}}


def save_state(s):
    s['_note'] = ('First pages for articles without one, from OpenAlex (scripts/first_page_backfill.py). sources: journal id '
                  '-> OpenAlex source id and how it was chosen. pages: article id -> first page and the OpenAlex work.')
    json.dump(s, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)


def missing(d):
    return [a for a in d['articles'] if not a.get('fp') and not a.get('rv')]


def cmd_sources():
    _, _, d = load_articles()
    s = state()
    names = {j['id']: j['name'] for j in d['journals']}
    need = sorted({a['j'] for a in missing(d)})
    known = known_sources()
    for j in need:
        if j in s['sources']:
            continue
        if j in known:
            s['sources'][j] = {'id': known[j], 'how': 'scripts/openalex.sh or sources_new.tsv'}
            continue
        name = re.sub(r'&amp;', '&', names.get(j, ''))
        if not name or j.startswith('x-'):
            continue   # the x- journals are cited works, not harvested journals: a handful of articles each
        r = get('https://api.openalex.org/sources?search=' + urllib.parse.quote(name) + '&per_page=5&select=id,display_name,works_count')
        hit = None
        for x in (r or {}).get('results', []):
            if norm(x['display_name']) == norm(name):
                hit = x
                break
        if hit:
            s['sources'][j] = {'id': hit['id'].rsplit('/', 1)[1], 'how': 'name search: ' + hit['display_name']}
            print(j, '->', s['sources'][j])
        else:
            s['sources'][j] = {'id': '', 'how': 'no OpenAlex source with this name: ' + name}
            print(j, 'no source for', name)
    save_state(s)


def cmd_fetch(only):
    s = state()
    os.makedirs(RAW, exist_ok=True)
    for j, src in sorted(s['sources'].items()):
        if not src.get('id') or (only and j not in only):
            continue
        path = f'{RAW}/{j}.json'
        if os.path.exists(path) and not only:
            continue
        works = pages(j, 'primary_location.source.id:' + src['id'])
        if len(works) >= 10000:   # page paging stops at 10,000 results: fetch again a decade at a time
            works = []
            for y in range(1800, 2040, 10):
                works += pages(j, f"primary_location.source.id:{src['id']},publication_year:{y}-{y + 9}")
        json.dump(works, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
        print(j, len(works), 'works')


def pages(j, flt):
    """Every work for one filter, 200 a page (cursor paging needs an API key; page paging stops at 10,000 results)."""
    works, page = [], 1
    while page <= 50:
        r = get('https://api.openalex.org/works?filter=' + flt + f'&per_page=200&select=id,title,biblio,publication_year&page={page}')
        if not r:
            print(j, 'failed on page', page, '; kept', len(works))
            break
        works += [[w['id'].rsplit('/', 1)[1], w.get('title') or '', (w.get('biblio') or {}).get('volume'),
                   (w.get('biblio') or {}).get('first_page'), w.get('publication_year')] for w in r['results']]
        if len(r['results']) < 200:
            break
        page += 1
    return works


def page_ok(fp, vol, year):
    if not fp or not re.fullmatch(r'\d{1,4}', str(fp).strip()):
        return False
    n = int(fp)
    return 1 <= n <= 4999 and str(n) != str(vol or '').strip() and n != year


def index(works):
    """Works by normalized title, and by the first 30 characters for title + subtitle matches."""
    full, head = {}, {}
    for wid, title, vol, fp, year in works:
        w = norm(title)
        if not w:
            continue
        rec = (w, wid, vol, fp, year)
        full.setdefault(w, []).append(rec)
        if len(w) >= 30:
            head.setdefault(w[:30], []).append(rec)
    return full, head


def is_sequence(a, fp):
    """True when the "first page" is really the article's place in the issue: Digital Commons repositories number the articles
    of an issue in their addresses (.../vol66/iss1/7), and OpenAlex and Crossref often carry that number as the first page.
    A second or later issue that starts before page 20 is the same mistake. Page 1 stands for the first article of issue 1.
    Record numbers sent as pages (35 Ga. St. U. L. Rev. "15544") are caught by size, or by standing in the article's address."""
    n = int(fp) if str(fp).isdigit() else 0
    if n >= 5000 or (n >= 2000 and (a.get('j') in ('galr', 'gastlr') or f'/{n}-' in (a.get('u') or ''))):
        return True
    m = re.search(r'/(?:vol[^/]*/)?iss(\d+)[^/]*/(\d+)/?$', a.get('u') or '')
    if not m or not str(fp).isdigit():
        return False
    iss, pos, fp = int(m[1]), int(m[2]), int(fp)
    if iss == 1 and pos == 1 and fp == 1:
        return False
    return fp == pos or (iss > 1 and fp <= 20)


def match_one(a, ix):
    t = norm(a.get('t'))
    if len(t) < 8:
        return None
    full, head = ix
    cands = list(full.get(t, []))
    if len(t) >= 30:
        cands += [r for r in head.get(t[:30], []) if r[0] != t and (r[0].startswith(t + ' ') or t.startswith(r[0] + ' '))]
    hits = []
    for w, wid, vol, fp, year in cands:
        if a.get('v') and vol and str(vol).strip() != str(a['v']):
            continue
        if a.get('y') and year and abs(int(year) - int(a['y'])) > 1:
            continue
        if not page_ok(fp, vol, year):
            continue
        if is_sequence(a, fp):
            continue
        hits.append((int(fp), wid))
    pages = {p for p, _ in hits}
    if len(pages) != 1:
        return None
    return {'fp': hits[0][0], 'w': hits[0][1]}


def cmd_match():
    _, _, d = load_articles()
    s = state()
    by_j = {}
    for a in missing(d):
        by_j.setdefault(a['j'], []).append(a)
    found, tried = {}, 0
    report = []
    for j, arts in sorted(by_j.items()):
        path = f'{RAW}/{j}.json'
        if not os.path.exists(path):
            continue
        ix = index(json.load(open(path, encoding='utf-8')))
        n = 0
        for a in arts:
            tried += 1
            m = match_one(a, ix)
            if m:
                found[a['id']] = m
                n += 1
        report.append((j, len(arts), n))
    s['pages'] = found
    save_state(s)
    write_js(found, d)
    for j, k, n in sorted(report, key=lambda x: -x[1]):
        print(f'{j:14} {n:6} of {k:6} found')
    print('total', len(found), 'of', tried, 'tried;', len(missing(d)), 'without a first page')


def write_js(found, d):
    have = {a['id'] for a in d['articles'] if a.get('fp')}
    left = {k: v['fp'] for k, v in sorted(found.items()) if k not in have}
    open(JS, 'w', encoding='utf-8').write('window.FIRST_PAGES=' + json.dumps({'v': 1, 'fp': left}, separators=(',', ':')) + ';')
    print(JS, len(left), 'pages')


def cmd_apply():
    raw, head, d = load_articles()
    if head + '=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';' != raw.rstrip('\n'):
        sys.exit('articles.js does not round-trip with this serialization: nothing written')
    s = state()
    n = bad = 0
    for a in d['articles']:
        if a.get('fp') and is_sequence(a, a['fp']):
            del a['fp']
            bad += 1
        m = s['pages'].get(a['id'])
        if m and is_sequence(a, m['fp']):
            del s['pages'][a['id']]
            m = None
        if m and not a.get('fp'):
            a['fp'] = m['fp']
            n += 1
    open(ART, 'w', encoding='utf-8').write(head + '=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')
    save_state(s)
    write_js(s['pages'], d)
    print('article numbers taken out:', bad, '; first pages written:', n, '; now rebuild the article shards (scripts/build_article_shards.py) and stamp')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'sources':
        cmd_sources()
    elif cmd == 'fetch':
        cmd_fetch(set(sys.argv[2:]))
    elif cmd == 'match':
        cmd_match()
    elif cmd == 'apply':
        cmd_apply()
    else:
        print(__doc__)
