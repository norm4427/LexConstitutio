"""Article-to-article citations from OpenAlex reference lists (docs/data/oa-refs.js).

The footnote links in docs/data/ft/ come from the free full texts (scripts/fulltext_cites.py). Journals with no free full
text on the site (Harvard, Yale, Columbia, Stanford and others reached only through JSTOR or the publisher) have no
footnote links at all. OpenAlex records the reference lists that publishers and JSTOR deposit with Crossref, so it can link
those articles to the other articles in the index that they cite.

Steps (run from the repo root; each step is resumable and caches its answers in data/raw/oa_refs/):
  python scripts/oa_article_refs.py fetch [journal ids]   # every OpenAlex work in each journal of scripts/oa_refs_sources.tsv
                                                          # (id, title, year, volume, first page, author surnames, references);
                                                          # one request per 200 works (page numbers, in runs of years
                                                          # under OpenAlex's 10,000-result limit, since cursor paging
                                                          # now needs a key)
  python scripts/oa_article_refs.py refs [--max N]        # looks up the works those references point to outside the fetched
                                                          # journals (100 ids a request), so citations of articles in other
                                                          # journals of the index can be matched too
  python scripts/oa_article_refs.py citers [--max N]      # every work in OpenAlex that cites a matched article (50 cited
                                                          # ids a query); citers that are articles of the index, in any
                                                          # journal, give 'cited by' links
  python scripts/oa_article_refs.py build [--sample N]    # matches OpenAlex works to the index and writes docs/data/oa-refs.js;
                                                          # --sample prints N random links to check by hand
  python scripts/oa_article_refs.py sources               # proposes OpenAlex source ids for index journals not yet in the
                                                          # sources file (exact name matches only, written to
                                                          # data/raw/oa_refs/sources_proposed.tsv for review; nothing is added
                                                          # to the sources file automatically)

Matching (a wrong link is worse than a missing one):
  - a work in a fetched journal is matched only to an article of the same journal: same normalized title (or the article's
    full printed heading, `tf`), publication year within 1, volume equal when both have one, and exactly one article fits;
  - a referenced work outside the fetched journals is matched to any article in the index the same way, and must also
    share an author surname when both list authors;
  - titles shorter than 14 letters, or generic ones ("Foreword", "Comment", "Recent Cases", ...), are never matched;
  - a link from an article to one published more than a year after it is dropped (a sign of a bad match).
OpenAlex is called without a key (the shared free budget) and without an email address; a 403 stops the run.
"""
import json, os, random, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request

RAW = 'data/raw/oa_refs'
SOURCES = 'scripts/oa_refs_sources.tsv'
OUT = 'docs/data/oa-refs.js'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
KEY = os.environ.get('OPENALEX_KEY', '')
GENERIC = {'introduction', 'foreword', 'preface', 'symposiumintroduction', 'editorsnote', 'conclusion', 'epilogue', 'prologue',
           'response', 'reply', 'tribute', 'tributes', 'afterword', 'forward', 'comment', 'comments', 'note', 'notes',
           'bookreview', 'bookreviews', 'recentcases', 'recentbooks', 'recentlegislation', 'recentpublications',
           'invitationtoparticipate', 'inmemoriam', 'dedication', 'index', 'contents', 'frontmatter', 'backmatter',
           'mastheads', 'masthead', 'erratum', 'errata', 'letters', 'letter', 'leadingcases', 'developmentsinthelaw',
           'booknotes', 'briefreviews', 'thesupremecourtleadingcases', 'issueinformation', 'editorialboard'}
STOP_YEAR_GAP = 1
# Working-paper records (SSRN, the bepress Legal Repository) often carry a series' list of other papers in place of
# references; citers there are skipped, and a fetched article's list made up largely of them is checked in build.
PAPER_SOURCES = {'S4210172589', 'S7407064349'}
# Citers are limited to the subjects law reviews are filed under in OpenAlex (Law, Political Science and International
# Relations, Sociology and Political Science, Economics: about 93% of Yale and Michigan's works), which keeps the
# queries small, and working-paper records are left out.
CITER_FILTER = ',primary_topic.subfield.id:3308|3320|3312|2002' + ''.join(f',primary_location.source.id:!{x}' for x in sorted(PAPER_SOURCES))


def nt(t):
    """Compact title key: letters and digits only, lower case, accents removed, leading 'the' dropped."""
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower().replace('&', 'and')
    t = re.sub(r'<[^>]+>', '', t)
    t = re.sub(r'^\s*(the|a|an)\s+', '', t)
    return re.sub(r'[^a-z0-9]', '', t)


def keys_of(title):
    """The full title and, when it has one, the main title before a colon or dash (if that part is long enough)."""
    out = {nt(title)}
    main = re.split(r'[:\u2014\u2013]| -- ', title or '')[0]
    if len(nt(main)) >= 20:
        out.add(nt(main))
    return {k for k in out if len(re.sub(r'[0-9]', '', k)) >= 14 and k not in GENERIC}


def surnames(names):
    out = set()
    for n in names or []:
        n = unicodedata.normalize('NFKD', n or '').encode('ascii', 'ignore').decode()
        parts = n.split(',')[0].split() if ',' in n else n.split()
        if parts:
            s = re.sub(r'[^a-z]', '', parts[-1].lower())
            if s and s not in {'jr', 'sr', 'ii', 'iii', 'iv'}:
                out.add(s)
            elif len(parts) > 1:
                out.add(re.sub(r'[^a-z]', '', parts[-2].lower()))
    return out - {''}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))


def sources():
    rows = []
    for line in open(SOURCES, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        j, src, wave = (line.split('\t') + ['', ''])[:3]
        rows.append((j, src, int(wave or 1)))
    return rows


def call(params, tries=6):
    """One OpenAlex list request; returns the parsed JSON, or None when the run should stop (403, budget spent)."""
    if KEY:
        params['api_key'] = KEY
    url = 'https://api.openalex.org/works?' + urllib.parse.urlencode(params)
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 403):
                print(f'  HTTP {e.code}: stopping (no retries on a refusal)', flush=True)
                return None
            if e.code == 429:
                left = e.headers.get('X-RateLimit-Remaining')
                if left is not None and int(left) <= 0:
                    print('  OpenAlex budget used up; re-run tomorrow', flush=True)
                    return None
                time.sleep(float(e.headers.get('Retry-After') or 0) + 2 * (n + 1))
                continue
            print(f'  HTTP {e.code}; retrying', flush=True)
            time.sleep(5 * (n + 1))
        except Exception as e:
            print(f'  request error {type(e).__name__}; retrying', flush=True)
            time.sleep(5 * (n + 1))
    return None


def compact(w):
    b = w.get('biblio') or {}
    return [w['id'].rsplit('/', 1)[-1], w.get('display_name') or w.get('title') or '', w.get('publication_year'),
            b.get('volume') or '', b.get('first_page') or '',
            sorted(surnames([(au.get('author') or {}).get('display_name') or '' for au in w.get('authorships') or []])),
            [r.rsplit('/', 1)[-1] for r in w.get('referenced_works') or []]]


def cmd_fetch(only):
    os.makedirs(f'{RAW}/works', exist_ok=True)
    for j, src, wave in sources():
        if only and j not in only:
            continue
        path = f'{RAW}/works/{j}.json'
        if os.path.exists(path) and '--refresh' not in sys.argv:
            continue
        # Without a key OpenAlex pages by page number only, up to 10,000 results a query, so a large journal is read in
        # runs of publication years that each hold fewer than that (counted first with one group_by request).
        g = call({'filter': f'primary_location.source.id:{src}', 'group_by': 'publication_year'})
        if g is None:
            print(f'{j}: stopped; nothing saved for this journal', flush=True)
            return
        years = sorted((int(x['key']), x['count']) for x in g.get('group_by') or [] if str(x.get('key', '')).isdigit())
        ranges, cur, n = [], None, 0
        for y, c in years:
            if cur and n + c > 9800:
                ranges.append(cur)
                cur, n = None, 0
            cur = (cur[0], y) if cur else (y, y)
            n += c
        if cur:
            ranges.append(cur)
        out, pages = [], 1
        for lo, hi in ranges:
            for page in range(1, 51):
                d = call({'filter': f'primary_location.source.id:{src},publication_year:{lo}-{hi}', 'per_page': 200,
                          'page': page, 'select': 'id,display_name,publication_year,biblio,authorships,referenced_works'})
                if d is None:
                    print(f'{j}: stopped after {pages} requests; nothing saved for this journal', flush=True)
                    return
                res = d.get('results') or []
                out += [compact(w) for w in res]
                pages += 1
                time.sleep(0.25)
                if len(res) < 200:
                    break
        json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(f'{j}: {len(out)} works, {sum(1 for w in out if w[6])} with references ({pages} requests)', flush=True)


def fetched():
    W = {}
    for j, src, wave in sources():
        path = f'{RAW}/works/{j}.json'
        if os.path.exists(path):
            W[j] = json.load(open(path, encoding='utf-8'))
    return W


def cmd_refs():
    W = fetched()
    known = {w[0] for ws in W.values() for w in ws}
    path = f'{RAW}/refs.json'
    cache = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    todo = sorted({r for ws in W.values() for w in ws for r in w[6]} - known - set(cache))
    cap = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 10 ** 9
    print(f'{len(todo)} referenced works outside the fetched journals to look up ({len(cache)} cached)', flush=True)
    for n, i in enumerate(range(0, len(todo), 100)):
        if n >= cap:
            print('stopping at --max; re-run to continue', flush=True)
            break
        batch = todo[i:i + 100]
        d = call({'filter': 'openalex_id:' + '|'.join(batch), 'per_page': 100,
                  'select': 'id,display_name,publication_year,biblio,authorships,primary_location'})
        if d is None:
            break
        got = {}
        for w in d.get('results') or []:
            c = compact(w)
            src = (((w.get('primary_location') or {}).get('source')) or {}).get('id') or ''
            got[c[0]] = [c[1], c[2], c[3], c[4], c[5], src.rsplit('/', 1)[-1]]
        for r in batch:
            cache[r] = got.get(r)       # None: OpenAlex returned nothing (merged or deleted record)
        if n % 20 == 0:
            json.dump(cache, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print(f'  {min(i + 100, len(todo))}/{len(todo)}', flush=True)
        time.sleep(0.25)
    json.dump(cache, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def source_matches():
    """OpenAlex work id -> library article id, for the works of the fetched journals."""
    d, arts, by_key = library()
    wmap = {}
    for j, ws in fetched().items():
        for w in ws:
            a = pick(by_key, w[1], w[2], w[3], set(w[5]), journal=j)
            if a:
                wmap[w[0]] = a['id']
    return wmap


def cmd_citers():
    """Every OpenAlex work that cites a matched article, from any journal (filter cites:, 50 ids a query). A citer that
    is itself an article of the index (often one in a journal not fetched above) then gives a 'cited by' link."""
    path = f'{RAW}/citers.json'
    cache = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    known = {w[0] for ws in fetched().values() for w in ws}   # citers in the fetched journals are already covered
    ids = sorted(source_matches())
    batches = [ids[i:i + 50] for i in range(0, len(ids), 50)]
    cap = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 10 ** 9
    todo = [b for b in batches if f'{b[0]}+{len(b)}' not in cache]
    print(f'{len(todo)} of {len(batches)} batches of cited works to query', flush=True)
    calls = 0
    for n, batch in enumerate(todo):
        bset, rows, ok = set(batch), [], True
        for page in range(1, 51):
            if calls >= cap:
                ok = False
                break
            d = call({'filter': 'cites:' + '|'.join(batch) + CITER_FILTER, 'per_page': 200, 'page': page,
                      'select': 'id,display_name,publication_year,biblio,authorships,referenced_works'})
            calls += 1
            if d is None:
                ok = False
                break
            res = d.get('results') or []
            for w in res:
                c = compact(w)
                if c[0] in known:
                    continue
                hit = [r for r in c[6] if r in bset]
                if hit:
                    rows.append([c[0], c[1], c[2], c[3], c[5], hit])
            time.sleep(0.25)
            if len(res) < 200:
                break
        if not ok:
            print('stopping (budget, refusal or --max); re-run to continue', flush=True)
            break
        cache[f'{batch[0]}+{len(batch)}'] = rows
        if n % 25 == 0:
            json.dump(cache, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print(f'  {n + 1}/{len(todo)} batches, {calls} requests', flush=True)
    json.dump(cache, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def library():
    d = load_js('site-data/articles/articles.js')
    arts = [a for a in d['articles'] if not a.get('rv') and not a.get('cx')]
    by_key = {}
    for a in arts:
        for t in {a['t'], a.get('tf') or a['t']}:
            for k in keys_of(t):
                by_key.setdefault(k, []).append(a)
    for k in by_key:                     # an article reached through both its title and its full heading counts once
        seen, uniq = set(), []
        for a in by_key[k]:
            if a['id'] not in seen:
                seen.add(a['id'])
                uniq.append(a)
        by_key[k] = uniq
    return d, arts, by_key


def vol_ok(a, vol):
    v = re.sub(r'\D', '', str(vol or ''))
    return not (a.get('v') and v and str(a['v']) != v)


def pick(cands, title, year, vol, au, journal=None):
    """The one library article this work is, or None (no match or more than one)."""
    out = {}
    for k in keys_of(title):
        for a in cands.get(k, []):
            if journal and a['j'] != journal:
                continue
            if not (year and a.get('y') and abs(a['y'] - year) <= 1):
                continue
            if not vol_ok(a, vol):
                continue
            if journal is None and au and a.get('a') and not (au & surnames(a['a'])):
                continue
            out[a['id']] = a
    if len(out) > 1 and year:                       # two candidates: keep the one from the exact year, if only one is
        exact = [a for a in out.values() if a.get('y') == year]
        if len(exact) == 1:
            return exact[0]
    return next(iter(out.values())) if len(out) == 1 else None


def cmd_build():
    d, arts, by_key = library()
    byid = {a['id']: a for a in arts}
    W = fetched()
    refs = json.load(open(f'{RAW}/refs.json', encoding='utf-8')) if os.path.exists(f'{RAW}/refs.json') else {}
    wmap = {}                                   # OpenAlex work id -> library article id
    stats = {'journals': len(W), 'works': 0, 'works_with_refs': 0, 'matched_works': 0, 'library_articles_matched': 0,
             'refs_looked_up': len(refs), 'refs_matched': 0, 'dropped_later_target': 0}
    for j, ws in W.items():
        for w in ws:
            stats['works'] += 1
            stats['works_with_refs'] += bool(w[6])
            a = pick(by_key, w[1], w[2], w[3], set(w[5]), journal=j)
            if a:
                wmap[w[0]] = a['id']
    stats['matched_works'] = len(wmap)
    for r, m in refs.items():
        if not m or r in wmap:
            continue
        a = pick(by_key, m[0], m[1], m[2], set(m[4]))
        if a:
            wmap[r] = a['id']
            stats['refs_matched'] += 1
    stats['library_articles_matched'] = len(set(wmap.values()))
    lists = []                                  # (OpenAlex work, citing article id, cited article ids) per reference list
    def add(wid, src, refs):
        out = set()
        for r in refs:
            dst = wmap.get(r)
            if not dst or dst == src:
                continue
            if (byid[dst].get('y') or 0) > (byid[src].get('y') or 0) + STOP_YEAR_GAP:
                stats['dropped_later_target'] += 1
                continue
            out.add(dst)
        if out:
            lists.append((wid, src, out))
    known = {w[0]: w for ws in W.values() for w in ws}
    def ref_year(r):
        return known[r][2] if r in known else (refs.get(r) or [None, None])[1]
    stats['dropped_series_lists'] = 0
    for j, ws in W.items():
        for w in ws:
            if not (wmap.get(w[0]) and w[6]):
                continue
            # a working-paper series list: mostly SSRN or bepress records, nearly all from the year or two around the paper
            papers = sum(1 for r in w[6] if (refs.get(r) or [None] * 6)[5] in PAPER_SOURCES) / len(w[6])
            ys = [y for y in map(ref_year, w[6]) if y]
            near = sum(1 for y in ys if w[2] and w[2] - 2 <= y <= w[2] + 1) / len(ys) if ys else 0
            if len(w[6]) >= 10 and papers >= 0.3 and near >= 0.6:
                stats['dropped_series_lists'] += 1
                continue
            rl = w[6]
            if len(rl) >= 10 and papers >= 0.2:
                # a real reference list with a series list appended: the appended papers are all recent, so only the
                # references more than three years older than the paper are kept
                rl = [r for r in rl if (ref_year(r) or 9999) < (w[2] or 0) - 3]
                stats['trimmed_series_lists'] = stats.get('trimmed_series_lists', 0) + 1
            add(w[0], wmap[w[0]], rl)
    citers = json.load(open(f'{RAW}/citers.json', encoding='utf-8')) if os.path.exists(f'{RAW}/citers.json') else {}
    stats['citers_seen'] = stats['citers_matched'] = 0
    merged = {}                                 # a citer split over several batches: one reference list
    for rows in citers.values():
        for wid, title, year, vol, au, hits in rows:
            m = merged.setdefault(wid, [title, year, vol, au, set()])
            m[4].update(hits)
    for wid, (title, year, vol, au, hits) in merged.items():
        stats['citers_seen'] += 1
        a = byid.get(wmap.get(wid)) or pick(by_key, title, year, vol, set(au))
        if a:
            stats['citers_matched'] += 1
            add(wid, a['id'], hits)
    # Some OpenAlex reference lists are not the article's own: a working-paper series prints the list of its other papers
    # at the end of each one, and OpenAlex reads that list as references. Such lists repeat almost unchanged from paper to
    # paper, which a real reference list does not: a list sharing at least 5 articles and more than 45% of its articles
    # with another paper's list is dropped, both copies.
    big = [(i, x[2]) for i, x in enumerate(lists) if len(x[2]) >= 5]
    bad = set()
    for n, (i, A) in enumerate(big):
        for k, B in big[n + 1:]:
            if lists[i][1] == lists[k][1]:
                continue                        # two OpenAlex records of the same article
            sh = len(A & B)
            if sh >= 5 and sh / len(A | B) > 0.45:
                bad.update((i, k))
    stats['dropped_repeated_lists'] = len(bad)
    stats['dropped_repeated_list_links'] = sum(len(lists[i][2]) for i in bad)
    edges = {}
    for i, (wid, src, out) in enumerate(lists):
        if i not in bad:
            edges.setdefault(src, set()).update(out)
    r = {k: sorted(v) for k, v in sorted(edges.items())}
    # Cross-check: where the site also read the citing article's full text (docs/data/ft/, scripts/fulltext_cites.py),
    # how many of these links did the footnotes find too? (Footnote matching misses some, so this is a floor.)
    ft = {}
    for f in sorted(os.listdir('docs/data/ft')) if os.path.isdir('docs/data/ft') else []:
        if f.startswith('art-'):
            t = open(f'docs/data/ft/{f}', encoding='utf-8').read()
            ft.update(json.loads(t[t.index(',', t.index('Object.assign')) + 1:t.rindex(')')]))
    both = [(k, d) for k, v in r.items() if k in ft and 'n' in ft[k] for d in v]
    if both:
        found = sum(1 for k, d in both if d in {x[0] for x in ft[k].get('a') or []})
        stats['ft_checked_links'] = len(both)
        stats['ft_also_in_footnotes'] = found
    stats['citing_articles'] = len(r)
    stats['links'] = sum(len(v) for v in r.values())
    stats['cited_articles'] = len({x for v in r.values() for x in v})
    import datetime
    payload = {'asof': datetime.date.today().isoformat(), 'r': r}
    s = 'window.OA_REFS=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';'
    open(OUT, 'w', encoding='utf-8').write(s)
    stats['bytes'] = len(s.encode('utf-8'))
    json.dump(stats, open(f'{RAW}/report.json', 'w'), indent=1)
    print(json.dumps(stats, indent=1))
    if '--sample' in sys.argv:
        n = int(sys.argv[sys.argv.index('--sample') + 1])
        pairs = [(a, b) for a, v in r.items() for b in v]
        random.seed(18)
        for a, b in random.sample(pairs, min(n, len(pairs))):
            A, B = byid[a], byid[b]
            print(f'{a} ({A.get("y")}) {A["t"][:70]!r}\n   cites {b} ({B.get("y")}) {B["t"][:70]!r}')


def cmd_sources():
    d = load_js('site-data/articles/articles.js')
    have = {j for j, _, _ in sources()}
    cites = {}
    for a in d['articles']:
        cites[a['j']] = cites.get(a['j'], 0) + (a.get('c') or 0)
    todo = sorted((j for j in d['journals'] if j['id'] not in have and j.get('count')), key=lambda j: -cites.get(j['id'], 0))
    os.makedirs(RAW, exist_ok=True)
    out = open(f'{RAW}/sources_proposed.tsv', 'w', encoding='utf-8')
    out.write('# journal\topenalex_source\twave\topenalex_name\tworks\tour_citations\n')
    for j in todo:
        u = 'https://api.openalex.org/sources?' + urllib.parse.urlencode({'search': j['name'], 'per_page': 5, 'select': 'id,display_name,works_count'})
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                res = json.loads(r.read().decode('utf-8')).get('results') or []
        except urllib.error.HTTPError as e:
            print('HTTP', e.code, '- stopping')
            break
        hit = [s for s in res if nt(s['display_name']) == nt(j['name'])]
        if len(hit) == 1:
            s = hit[0]
            out.write(f"{j['id']}\t{s['id'].rsplit('/', 1)[-1]}\t2\t{s['display_name']}\t{s.get('works_count')}\t{cites.get(j['id'], 0)}\n")
        time.sleep(0.25)
    out.close()
    print(f'wrote {RAW}/sources_proposed.tsv (review it, then copy the rows you want into {SOURCES})')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'fetch':
        cmd_fetch([x for x in sys.argv[2:] if not x.startswith('--')])
    elif cmd == 'refs':
        cmd_refs()
    elif cmd == 'citers':
        cmd_citers()
    elif cmd == 'build':
        cmd_build()
    elif cmd == 'sources':
        cmd_sources()
    else:
        print(__doc__)
