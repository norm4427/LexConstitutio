"""Full texts of the articles whose licence clearly lets the site copy them, for "In article text" on the search page.

Only these are used; everything else in the index stays "listed and linked" (never copied):
  concomm  Constitutional Commentary: its repository marks every article CC BY-NC 4.0 (read on each
           article's own page there). Text: the University of Minnesota's Digital Conservancy copy.
  ejc      articles published in the United States before 1923 that JSTOR released as "Early Journal Content" (public
           domain; JSTOR's cover page allows posting and sharing for non-commercial purposes). Matched by the JSTOR
           article number in the article's own DOI, never by title. Text: the Internet Archive's copy.
  ojs      articles whose own page on the journal's site carries a Creative Commons licence that allows copies to be
           adapted (BY, BY-SA, BY-NC, BY-NC-SA; not the ND licences): Columbia's journals. Boston College Law
           Review (CC BY-NC) is left out: its robots.txt bars automated readers.
A licence that is missing, unclear or "no derivatives" leaves the article out. A page that its site's robots.txt bars is never read.

    python scripts/article_texts.py licences     # read the licences -> data/article_licences.tsv (id, licence, page, source)
    python scripts/article_texts.py fetch        # texts -> data/raw/arttext/<source>/ (resumable; 403 means stop)
    python scripts/article_texts.py build        # clean, cut to the article -> site-data/article-text/t/<id>.js
    python scripts/article_texts.py check [N]    # print N random articles' first and last words for a hand check
Then: python scripts/build_article_text_search.py

A scan starts and ends on whole pages, so it can hold the end of the piece before and the start of the piece after. The
article is cut out at its own title and at the next piece's title (from the volume's full list of pieces). When a page is
shared and the title can't be found, the article is left out rather than credited with someone else's words.
"""
import collections, concurrent.futures as cf, difflib, functools, glob, json, os, random, re, sys, time, unicodedata
import subprocess, tempfile, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text_check  # noqa: E402

ART = 'site-data/articles/articles.js'
RAW = 'data/raw/arttext'
TSV = 'data/article_licences.tsv'
OUT = 'site-data/article-text/t'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
EJC = ['harvardlawreview', 'yalelawj', 'colulawrevi', 'virglawrevi', 'michlawrevi', 'calilawrevi', 'univpennlawrevia',
       'amerlawregirevi', 'amerlawregi1898', 'amerlawregi1852']
CONS = 'https://conservancy.umn.edu/server/api'
CONCOMM = '5af03c90-2d6e-432d-818a-aa3936852677'          # the journal's community in the Digital Conservancy
OJS = ('cjgl', 'cjrl')
OPEN = re.compile(r'^(CC BY(-NC)?(-SA)? \d\.\d|CC0 1\.0|Public domain)$')


def load_js(p):
    s = open(p, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


@functools.lru_cache(None)
def robots(site):
    rp = urllib.robotparser.RobotFileParser()
    try:
        with urllib.request.urlopen(urllib.request.Request(site + '/robots.txt', headers=UA), timeout=30) as r:
            rp.parse(r.read().decode('utf-8', 'replace').splitlines())
    except urllib.error.HTTPError as e:
        rp.disallow_all, rp.allow_all = e.code in (401, 403) or e.code >= 500, 404 <= e.code < 500
    return rp


def allowed(url):
    if not robots('/'.join(url.split('/')[:3])).can_fetch(UA['User-Agent'], url):
        raise PermissionError('robots.txt bars ' + url)


class Redirects(urllib.request.HTTPRedirectHandler):       # a DOI or an old address can lead to a site that bars scripts
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(Redirects)


def get(url, tries=4):
    allowed(url)
    for n in range(tries):
        try:
            with OPENER.open(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return r.read()
        except PermissionError:
            raise
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):       # refused or gone: never work around it
                raise
            err = e
        except Exception as e:
            err = e
        time.sleep(3 * (n + 1))
    raise err


def year(a):
    m = re.match(r'\d{4}', str(a.get('y') or ''))
    return int(m[0]) if m else 0


def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in s if not unicodedata.combining(c))).strip()


# ---------------------------------------------------------------- licences

def cc_name(url):
    m = re.search(r'creativecommons\.org/licenses/([a-z-]+)/([\d.]+)', url.lower())
    return f'CC {m[1].upper()} {m[2]}' if m else 'CC0 1.0' if 'publicdomain/zero' in url.lower() else ''


def licences():
    A = load_js(ART)['articles']
    rows = []
    # JSTOR Early Journal Content: the DOI's article number names the Internet Archive item
    want = {}
    for a in A:
        m = re.search(r'doi\.org/10\.2307/(\d+)$', a.get('u') or '')
        if m and 0 < year(a) < 1923 and not a['j'].startswith('x-'):
            want[m[1]] = a['id']
    ids = sorted(want)

    def have(chunk):
        q = urllib.parse.urlencode({'q': 'collection:jstor_ejc AND identifier:(' + ' OR '.join('jstor-' + i for i in chunk) + ')',
                                    'fl[]': 'identifier', 'rows': 500, 'output': 'json'})
        return [x['identifier'][6:] for x in json.loads(get('https://archive.org/advancedsearch.php?' + q))['response']['docs']]
    with cf.ThreadPoolExecutor(3) as ex:
        for r in ex.map(have, [ids[i:i + 80] for i in range(0, len(ids), 80)]):
            rows += [(want[i], 'Public domain', 'https://archive.org/details/jstor-' + i, 'ejc') for i in r]
    # journals that state the licence on each article's page
    cache = f'{RAW}/pages.json'
    pages = json.load(open(cache)) if os.path.exists(cache) else {}

    def journal(j):
        for a in A:
            if a['j'] != j or a['id'] in pages:
                continue
            try:
                x = get(a['u'], 2).decode('utf-8', 'replace')
            except Exception:
                continue
            pages[a['id']] = [sorted({cc_name(u) for u in re.findall(r'creativecommons\.org/[a-z]+/[a-z-]+/[\d.]+', x)} - {''}),
                              (re.findall(r'citation_pdf_url" content="([^"]+)', x) or [''])[0]]
            if len(pages) % 50 == 0:
                json.dump(pages, open(cache, 'w'))
            time.sleep(1)
    os.makedirs(RAW, exist_ok=True)
    with cf.ThreadPoolExecutor(3) as ex:
        list(ex.map(journal, OJS + ('concomm',)))
    json.dump(pages, open(cache, 'w'))
    for a in A:
        p = pages.get(a['id'])
        if p and len(p[0]) == 1 and (p[1] or a['j'] == 'concomm') and a['j'] in OJS + ('concomm',):   # exactly one licence on the page
            rows.append((a['id'], p[0][0], a['u'], 'concomm' if a['j'] == 'concomm' else 'ojs'))
    rows = sorted(r for r in rows if OPEN.match(r[1]))
    with open(TSV, 'w', encoding='utf-8', newline='\n') as f:
        f.write('id\tlicence\tpage\tsource\n' + ''.join('\t'.join(r) + '\n' for r in rows))
    print(collections.Counter((r[3], r[1]) for r in rows))


def rows(path=TSV):
    return [dict(zip(('id', 'lic', 'page', 'src'), l.rstrip('\n').split('\t'))) for l in open(path, encoding='utf-8')][1:]


# ---------------------------------------------------------------- texts

def save(path, data):
    with open(path + '.part', 'wb') as f:
        f.write(data)
    os.replace(path + '.part', path)


def volume_lists():
    """Every piece in the released volumes: {item number: {title, pagerange, volume, coll}}."""
    d = f'{RAW}/volumes'
    os.makedirs(d, exist_ok=True)
    out = {}
    for c in EJC:
        p = f'{d}/{c}.json'
        if not os.path.exists(p):
            q = [('q', 'collection:jstor_' + c)] + [('fl[]', f) for f in ('identifier', 'title', 'pagerange', 'volume', 'date')] + [('rows', 10000), ('output', 'json')]
            save(p, json.dumps(json.loads(get('https://archive.org/advancedsearch.php?' + urllib.parse.urlencode(q)))['response']['docs']).encode())
        for x in json.load(open(p)):
            out[x['identifier'][6:]] = {**x, 'coll': c}
    return out


def conservancy_items():
    p = f'{RAW}/concomm/items.json'
    if not os.path.exists(p):
        items, n = [], 0
        while True:
            s = json.loads(get(CONS + '/discover/search/objects?' + urllib.parse.urlencode({'scope': CONCOMM, 'dsoType': 'ITEM', 'size': 100, 'page': n})))
            s = s['_embedded']['searchResult']
            for o in s['_embedded']['objects']:
                i = o['_embedded']['indexableObject']

                def f(k):
                    return [x['value'] for x in i['metadata'].get(k, [])]
                items.append({'uuid': i['uuid'], 't': (f('dc.title') or [''])[0], 'a': f('dc.contributor.author'),
                              'y': (f('dc.date.issued') or [''])[0], 'cit': (f('dc.identifier.citation') or [''])[0]})
            n += 1
            if n >= s['page']['totalPages']:
                break
        save(p, json.dumps(items).encode())
    return json.load(open(p))


def bare(t):
    """A title without the "Book Review of" the repositories put in front; the printed page shows the book's title."""
    return re.sub(r'^(book (reviews?|notes?)|review essay)\b\W*(of|on)?\b\W*', '', t, flags=re.I)


def cons_match(A):
    """{article id: conservancy item}: same title (the repository adds "Book review of: ..." after some), an author's surname in
    common and a year within 1; one to one only."""
    def same(x, y):
        x, y = sorted((x, y), key=len)
        return x == y or len(x) >= 12 and y.startswith(x) or len(x) >= 5 and y.startswith(x + ' by ')
    T = collections.defaultdict(list)
    for i in conservancy_items():
        i['h'] = norm(bare(i['t']))
        T[i['h'][:5]].append(i)
    out, used = {}, collections.Counter()
    for a in A:
        sur = {norm(x).split()[-1] for x in a['a'] if norm(x)} | {w for x in a['a'] for w in norm(x).split()}
        c = []
        h = norm(bare(a['t']))
        for i in T[h[:5]]:
            if not same(h, i['h']):
                continue
            iy = re.match(r'\d{4}', i['y'])
            isur = {norm(x.split(',')[0]).split()[-1] for x in i['a'] if norm(x.split(',')[0])}
            v = re.search(r'Volume (\d+)', i['cit'])
            if iy and abs(int(iy[0]) - year(a)) <= 1 and (not isur or not sur or isur & sur) and not (v and a.get('v') and int(v[1]) != int(a['v'])):
                c.append(i)
        if len(c) == 1:
            out[a['id']] = c[0]
            used[c[0]['uuid']] += 1
    return {k: i for k, i in out.items() if used[i['uuid']] == 1}


def fetch():
    A = {a['id']: a for a in load_js(ART)['articles']}
    R = rows()
    for s in ('ejc', 'concomm', 'ojs'):
        os.makedirs(f'{RAW}/{s}', exist_ok=True)
    jobs = []
    for r in R:
        if r['src'] == 'ejc':
            n = r['page'].rsplit('-', 1)[1]
            jobs.append((f'{RAW}/ejc/{n}.txt', lambda n=n: get(f'https://archive.org/download/jstor-{n}/{n}_djvu.txt')))
    M = cons_match([A[r['id']] for r in R if r['src'] == 'concomm' and r['id'] in A])

    def cons_text(u):
        b = {x['name']: x['_embedded']['bitstreams']['_embedded']['bitstreams'] for x in
             json.loads(get(CONS + f'/core/items/{u}/bundles?embed=bitstreams'))['_embedded']['bundles']}
        if len(b.get('TEXT') or []) != 1:
            raise ValueError('no single text file')
        return get(CONS + f"/core/bitstreams/{b['TEXT'][0]['uuid']}/content")
    jobs += [(f"{RAW}/concomm/{i['uuid']}.txt", lambda u=i['uuid']: cons_text(u)) for i in M.values()]
    pages = json.load(open(f'{RAW}/pages.json')) if os.path.exists(f'{RAW}/pages.json') else {}

    def pdf(u):
        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
            f.write(get(u))
            f.flush()
            t = subprocess.run(['pdftotext', '-q', '-enc', 'UTF-8', f.name, '-'], capture_output=True, timeout=180).stdout
        time.sleep(1)
        if len(t) < 2000:
            raise ValueError('no text in the PDF')
        return t
    jobs += [(f"{RAW}/ojs/{r['id']}.txt", lambda u=pages[r['id']][1]: pdf(u)) for r in R if r['src'] == 'ojs' and r['id'] in pages]
    jobs = [j for j in reversed(jobs) if not os.path.exists(j[0])]          # the slow Internet Archive last
    done = collections.Counter()

    def one(j):
        try:
            save(j[0], j[1]())
            return 'saved'
        except Exception as e:
            return f'{type(e).__name__} {str(e)[:40]}'
    with cf.ThreadPoolExecutor(6) as ex:
        for k, r in enumerate(ex.map(one, jobs)):
            done[r] += 1
            if k % 200 == 0:
                print(k, len(jobs), dict(done), flush=True)
    print('fetched', dict(done))


# ---------------------------------------------------------------- cleaning

HEAD = re.compile(r"^\W*(?:\d{1,4}\W+[A-Z][A-Z .,'’&:;\-—\[\]()\dVvolNo]*|[A-Z][A-Z .,'’&:;\-—\[\]()\d]*\W\d{1,4}|\d{1,4}|(?:19|20)\d\d\]?\s.{0,70}\s\d{1,4}|\d{1,4}\s.{0,60}\[Vol.*)\W*$")
END = re.compile(r'[.?!:;][\'"”’)\]]*\s*\d{0,3}$')


def join(lines):
    s = ''
    for l in lines:
        l = l.strip().replace('\xad', '-')
        if not l:
            continue
        m = re.search(r'([A-Za-z]+)-$', s)
        n = re.match(r'[a-z]+', l)
        if m and n:
            whole = (m[1] + n[0]).lower()
            keep = m[1].lower() in ('well', 'self', 'half', 'vice', 'quasi') and text_check.known(n[0])     # well-known, self-government
            s = s + l if keep else s[:-1] + l if text_check.known(whole) or not (text_check.known(m[1].lower()) and text_check.known(n[0])) else s + l
        else:
            s += (' ' if s else '') + l
    return re.sub(r'\s+', ' ', s).strip()


def paragraphs(text):
    """Paragraphs of a scan or PDF text: running heads and page numbers dropped, line-end hyphens closed."""
    text = text.replace('\r', '').replace('\f', '\n\n')
    lines = [l.rstrip() for l in text.split('\n')]
    full = sorted(len(l) for l in lines if len(l) > 30)
    width = full[len(full) // 2] if full else 60
    blank = sum(1 for l in lines if not l.strip()) > len(lines) * 0.04
    blocks, cur = [], []

    def flush():
        if cur:
            blocks.append(join(cur))
            cur.clear()
    for l in lines:
        s = l.strip()
        if not s:
            flush()
            continue
        if HEAD.match(s) and len(s) < 90 and not END.search(s.rstrip('0123456789 ')):
            continue
        if not blank and cur and re.match(r'\d{1,3}\. [A-Z]|\* ', s):      # a footnote starts
            flush()
        cur.append(s)
        if not blank and len(s) < width * 0.8 and END.search(s):
            flush()
    flush()
    out = []
    for b in blocks:                                    # a paragraph carried over a page break
        if out and not END.search(out[-1]) and re.match(r'[a-z]', b) and len(out[-1]) > 60:
            out[-1] = join([out[-1], b])
        else:
            out.append(b)
    fin = []
    for b in out:                                       # very long runs are cut at a sentence end
        while len(b) > 2200:
            k = max(b.rfind(x, 900, 1800) for x in ('. ', '? ', '." ', '.” '))
            if k < 0:
                k = b.find(' ', 1800)
                if k < 0:
                    break
            fin.append(b[:k + 1].strip())
            b = b[k + 1:].strip()
        fin.append(b)
    return [b for b in fin if len(b) > 1]


def find_title(ps, title, start=0, limit=None):
    """Where a title stands in the paragraphs: (paragraph, character) or None. The scan may misread a few letters."""
    tw = norm(title).split()[:9]
    if not tw or len(''.join(tw)) < 6:
        return None
    want, best = ' '.join(tw), (0, None)
    for i in range(start, min(len(ps), limit or len(ps))):
        toks = [(norm(m[0]), m.start()) for m in re.finditer(r"[^\s—–]+", ps[i])]
        toks = [(w, at) for w, at in toks if w]
        for k in range(len(toks)):
            w = ' '.join(t for t, _ in toks[k:k + len(tw)])
            if abs(len(w) - len(want)) > len(want) * .35 or w[0] != want[0] and w[1:4] != want[1:4]:
                continue
            m = difflib.SequenceMatcher(None, w, want, False)
            if m.quick_ratio() < 0.85:
                continue
            r = m.ratio()
            if r > best[0]:
                best = (r, (i, toks[k][1]))
    return best[1] if best[0] >= 0.85 else None


def pages_of(x):
    m = re.match(r'(\d+)(?:-(\d+))?$', str(x.get('pagerange') or ''))
    return (int(m[1]), int(m[2] or m[1])) if m else None


def cut(ps, x, title, by_page):
    """The article's own paragraphs, or (None, why). x: its entry in the volume's list of pieces."""
    p = x and pages_of(x)
    if not p:
        return None, 'no page range'
    key = (x['coll'], str(x.get('volume')))
    others = [y for y in by_page[key] if y is not x and pages_of(y)]
    shares_start = any(pages_of(y)[0] <= p[0] <= pages_of(y)[1] for y in others)
    after = [y for y in others if p[0] <= pages_of(y)[0] == p[1]]
    at = None
    for t in (x.get('title') or '', title):
        if not t.startswith('[untitled]'):
            at = at or find_title(ps, t, 0, 60)
    if at:
        ps = [ps[at[0]][at[1]:]] + ps[at[0] + 1:]
    elif shares_start:
        return None, 'title not found on a shared page'
    if after:
        cuts = [c for c in (find_title(ps, y['title'], max(0, len(ps) - 60)) for y in after if not y['title'].startswith('[untitled]')) if c and c > (0, 40)]
        if cuts:
            c = min(cuts)
            ps = ps[:c[0]] + ([ps[c[0]][:c[1]]] if c[1] else [])
        elif p[1] - p[0] < 3:
            return None, 'next title not found on a shared page'
        else:
            ps = ps[:-max(1, len(ps) // (2 * (p[1] - p[0] + 1)))]      # a long article: give up its last half page
    return ps, ''


_G = {}


def _init(V, by_page):
    _G.update(V=V, by_page=by_page)


def clean_one(job):
    """(article id, source, why it was left out or '', paragraphs)."""
    aid, title, src, n = job
    p = f'{RAW}/{src}/{n}.txt'
    if not os.path.exists(p):
        return aid, src, 'no text', None
    text = open(p, encoding='utf-8', errors='replace').read()
    if src == 'ejc':
        m = re.search(r'contact\s+support@jstor\.org\s*\.?', text)
        if not m:
            return aid, src, 'no cover page', None
        text = text[m.end():]
    ps = paragraphs(text)
    if src == 'ojs':                                    # one file per article, so nothing to cut but the cover
        at = find_title(ps, title, 0, 40)
        if not at:
            return aid, src, 'title not found', None
        ps = [ps[at[0]][at[1]:]] + ps[at[0] + 1:]
    else:
        ps, no = cut(ps, _G['V'].get(n), bare(title), _G['by_page'])
        if ps is None:
            return aid, src, no, None
    good = [q for q in ps if not text_check.is_garbled(q)]
    if sum(map(len, good)) < 300 or len(good) < len(ps) * .6:
        return aid, src, 'too short or unreadable', None
    return aid, src, '', good


def build():
    A = {a['id']: a for a in load_js(ART)['articles']}
    R = [r for r in rows() if r['id'] in A and OPEN.match(r['lic'])]
    V = volume_lists()
    for i in conservancy_items():
        v, q = re.search(r'Volume (\d+)', i['cit']), re.search(r'pages? (\d+)(?:\s*-\s*(\d+))?', i['cit'])
        V[i['uuid']] = {'coll': 'concomm', 'volume': v and v[1], 'title': bare(i['t']).split('. By ')[0], 'pagerange': q and q[1] + ('-' + q[2] if q[2] else '')}
    by_page = collections.defaultdict(list)
    for x in V.values():
        by_page[(x['coll'], str(x.get('volume')))].append(x)
    M = cons_match([A[r['id']] for r in R if r['src'] == 'concomm'])
    os.makedirs(OUT, exist_ok=True)
    jobs = []
    for r in R:
        a, src = A[r['id']], r['src']
        n = r['page'].rsplit('-', 1)[1] if src == 'ejc' else M[a['id']]['uuid'] if src == 'concomm' and a['id'] in M else a['id']
        jobs.append((a['id'], a['t'], src, n))
    why, keep, size = collections.Counter(), set(), 0
    with Pool(initializer=_init, initargs=(V, by_page)) as pool:
        for aid, src, no, good in pool.imap_unordered(clean_one, jobs, chunksize=8):
            why[src, no or 'built'] += 1
            if no:
                continue
            s = 'window.ART_TEXT=window.ART_TEXT||{};ART_TEXT[%s]=%s;' % (json.dumps(aid), json.dumps(good, ensure_ascii=False, separators=(',', ':')))
            with open(f'{OUT}/{aid}.js', 'w', encoding='utf-8', newline='') as f:
                f.write(s)
            keep.add(aid + '.js')
            size += len(s)
    for f in os.listdir(OUT):
        if f not in keep:
            os.remove(f'{OUT}/{f}')
    for k, v in sorted(why.items()):
        print(*k, v)
    print(f'{len(keep)} articles, {size / 1e6:.0f} MB')


def check(n):
    A = {a['id']: a for a in load_js(ART)['articles']}
    fs = sorted(glob.glob(OUT + '/*.js'))
    for f in random.sample(fs, min(n, len(fs))):
        i = os.path.basename(f)[:-3]
        s = open(f, encoding='utf-8').read()
        ps = json.loads(s[s.index(']=') + 2:-1])
        print(f"\n{i} | {A[i]['t'][:90]} | {A[i]['a'][:2]} {A[i]['y']} | {len(ps)} paragraphs\n  FIRST {ps[0][:170]}\n  LAST  {ps[-1][-170:]}")


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'check':
        check(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    elif cmd in ('licences', 'fetch', 'build'):
        globals()[cmd]()
    else:
        sys.exit(__doc__)
