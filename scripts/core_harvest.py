"""Private copies of article texts from CORE (core.ac.uk), for analysis: never put on the site, on R2 or in the repository.

Articles are looked up twenty titles at a time (CORE's search takes a list of quoted titles), those never read before first. A record is
taken only if its title matches closely, its year is within 1 and, where both name authors, a surname agrees (required for titles of four
words or fewer). When the search answer holds no text, the record's own copies are asked for it by number, after all searches.
Written under data/raw/core (git ignores it):
    meta<shard>.jsonl   one line per article looked up: CORE id, doi, dl, src (addresses), ratio, chars, title (share of the title's words
                        seen in the text's first pages). A request that failed is not recorded, so the next run asks again.
    txt/<id>.txt        the text, when CORE has one of over 3,000 characters
Links on the site must use the repository's or publisher's address, never core.ac.uk.

    python scripts/core_harvest.py [limit] [shard nshards]     # resumable; add --minutes N to stop early
                                                               # --unread: only articles whose footnotes were never read
    python scripts/core_harvest.py list                        # core-list.csv and zips of the texts, in data/raw/core/bundles
The key is CORE_API_KEY in .keys.env. In a cloud session it is a network secret for api.core.ac.uk, added on the way out, so none is needed
here. CORE allows 150 requests in five minutes, and going over costs five more.
"""
import csv, difflib, glob, http.client, json, os, re, sys, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import article_copies as copies  # noqa: E402
import local_keys  # noqa: E402,F401  (loads .keys.env)

OUT = 'data/raw/core'
TXT = os.path.join(OUT, 'txt')
KEY = os.environ.get('CORE_API_KEY') or 'placeholder'
API = 'https://api.core.ac.uk/v3/'
SIZE, WORKERS, SHORT = 20, 8, 3000
GAP, LIMIT, WINDOW = 2.1, 130, 310
TRACE = os.environ.get('CORE_TRACE')
_left = [99]
_lock, _next, _sent = threading.Lock(), 0.0, []


class Failed(Exception):
    """No usable answer this time: ask again in a later run."""


def norm(s):
    s = re.sub(r'\\u[0-9a-f]{4}|<[^>]+>', ' ', s or '', flags=re.I)
    s = unicodedata.normalize('NFKD', re.sub("['\u2018\u2019]", '', s)).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


def hold(until):
    global _next
    try:
        t = datetime.strptime(until, '%Y-%m-%dT%H:%M:%S%z').timestamp()
    except (TypeError, ValueError):
        t = 0
    with _lock:
        _next = max(_next, min(max(t, time.time() + 30), time.time() + 900))
    print('over the limit, waiting', round(_next - time.time()), 's', flush=True)


def get(path, **params):
    global _next
    url = API + path + ('?' + urllib.parse.urlencode(params) if params else '')
    for att in range(5):
        with _lock:                                      # all workers together: GAP seconds apart, and at most LIMIT in any WINDOW
            t = max(time.time(), _next + GAP, _sent[-LIMIT] + WINDOW if len(_sent) >= LIMIT else 0)
            _next = t
            _sent.append(t)
            wait = t - time.time()
        time.sleep(max(0, wait))
        began = time.time()
        try:
            req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + KEY, 'User-Agent': 'LexConstitutio-harvest/1.0', 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=90) as r:
                _left[0] = int(r.headers.get('X-Ratelimit-Remaining') or 99)
                if _left[0] < 20:                        # close to the limit: let it recover
                    with _lock:
                        _next = max(_next, time.time() + 45)
                j = json.load(r)
                if TRACE:
                    print(path[:9], f'{time.time() - began:.0f}s', 'left', _left[0], 'found', j.get('totalHits'), flush=True)
                return j
        except urllib.error.HTTPError as e:
            if TRACE:
                print(path[:9], f'{time.time() - began:.0f}s', 'HTTP', e.code, flush=True)
            if e.code in (401, 403):
                print('CORE refused the key:', e.code, flush=True)
                os._exit(2)
            if e.code == 404:
                return {}
            if e.code == 429:                            # over the limit: every worker waits until the time CORE names
                hold(e.headers.get('X-Ratelimit-Retry-After'))
            else:
                time.sleep(3)
        except (OSError, ValueError, http.client.HTTPException) as e:      # a timeout or a dropped line
            if TRACE:
                print(path[:9], f'{time.time() - began:.0f}s', repr(e)[:80], flush=True)
            time.sleep(3)
    raise Failed(path)


def phrases(title):
    """The title as CORE may have indexed it: its first 14 words, and with its own apostrophes where it has any."""
    def cut(s):
        return ' '.join(s.split()[:14])
    plain = cut(re.sub(r'[^\w ]+', ' ', title))
    straight = cut(re.sub(r"[^\w' ]+", ' ', re.sub('[\u2018\u2019]', "'", title)))
    curly = straight.replace("'", '\u2019')
    return list(dict.fromkeys([plain, straight, curly]))


def surnames(names):
    out = set()
    for n in names:
        w = norm(n.split(',')[0] if ',' in n else n).split()
        while len(w) > 1 and w[-1] in ('jr', 'sr', 'ii', 'iii', 'iv', 'esq'):
            w.pop()
        out |= {w[-1]} if w and ',' not in n else set(w)
    return out


def fits(a, r):
    """How close the titles are (0.93 to 1), or 0 when the record is another work."""
    ratio = difflib.SequenceMatcher(None, norm(r.get('title')), norm(a['t'])).ratio()
    try:
        near = abs(int(r.get('yearPublished') or 0) - year(a)) <= 1
    except ValueError:
        near = False
    if ratio < 0.93 or not near:
        return 0
    ours, theirs = surnames(a.get('a') or []), {w for x in r.get('authors') or [] for w in norm(x.get('name')).split()}
    if ours and theirs:
        return ratio if ours & theirs else 0
    return ratio if len(norm(a['t']).split()) > 4 else 0


def year(a):
    m = re.search(r'\d{4}', str(a.get('y')))
    return int(m.group(0)) if m else 0


def short(a):
    return len(norm(a['t']).split()) <= 4


def query(arts):
    """A search for any of these titles. Thousands of works share a short one ("Introduction"), so those come sorted by year and the search keeps to it."""
    q = 'title:(' + ' OR '.join(f'"{p}"' for a in arts for p in phrases(a['t'])) + ')'
    years = [year(a) for a in arts]
    return q + f' AND yearPublished>={min(years) - 1} AND yearPublished<={max(years) + 1}' if short(arts[0]) else q


def search(arts):
    """{article id: matching records}. One answer holds 100 records; a list of titles with over 300 is asked again in halves."""
    q = query(arts)
    j = get('search/works/', q=q, limit=100)
    if 'results' not in j:
        raise Failed(q)
    total, got = j.get('totalHits') or 0, j['results']
    if total > 300 and len(arts) > 1:
        k = len(arts) // 2
        return {**search(arts[:k]), **search(arts[k:])}
    while len(got) < min(total, 300):
        more = get('search/works/', q=q, limit=100, offset=len(got)).get('results')
        if not more:
            break
        got += more
    return {a['id']: [(f, r) for r in got for f in [fits(a, r)] if f] for a in arts}


def save(a, rec, text):
    text = text.encode('utf-8', 'replace').decode()
    with open(os.path.join(TXT, a['id'] + '.txt'), 'w', encoding='utf-8') as f:
        f.write(text)
    rec.pop('ask', None)
    return dict(rec, chars=len(text), title=copies.title_seen(a, text))


def one(a, records):
    """What the log keeps. `ask` lists the copies whose text CORE has but left out of the search answer."""
    if not records:
        return {'id': a['id']}
    ratio, r = max(records, key=lambda x: (min(len(x[1].get('fullText') or ''), SHORT), x[0]))
    text = r.get('fullText') or ''
    rec = {'id': a['id'], 'core': r.get('id'), 'doi': r.get('doi'), 'dl': r.get('downloadUrl'), 'src': r.get('sourceFulltextUrls'), 'ratio': round(ratio, 3)}
    if len(text) > SHORT:
        return save(a, rec, text)
    ids = [str(o).rstrip('/').split('/')[-1] for _, x in records if x.get('downloadUrl') for o in x.get('outputs') or []]
    ids = [i for i in dict.fromkeys(ids) if i.isdigit()][:4]
    return dict(rec, ask=ids) if ids else rec


def ask(jobs):
    """The texts left out of the search answers: every listed copy of these articles in one request."""
    j = get('search/outputs/', q='id:(' + ' OR '.join(i for _, r in jobs for i in r['ask']) + ')', limit=100)
    if 'results' not in j:
        raise Failed('outputs')
    text = {str(o.get('id')): o.get('fullText') or '' for o in j['results']}
    for a, rec in jobs:
        best = max((text.get(i, '') for i in rec['ask']), key=len)
        yield save(a, rec, best) if len(best) > SHORT else {k: v for k, v in rec.items() if k != 'ask'}


def metas():
    out = {}
    for fn in glob.glob(os.path.join(OUT, 'meta*.jsonl')):
        for line in open(fn, encoding='utf-8'):
            try:
                r = json.loads(line)
                out[r['id']] = r
            except (ValueError, KeyError):
                pass
    return out


def harvest(limit, sh, nsh, minutes, unread):
    global GAP, LIMIT
    GAP, LIMIT = GAP * nsh, LIMIT // nsh                 # shards running side by side share CORE's limit
    done = set(metas()) | {i for i, r in copies.logged().items() if r['ok']}
    before = copies.read_before()
    todo = [a for a in copies.articles() if a['id'] not in done and len(a.get('t') or '') > 12 and not a.get('rv')]
    todo = [a for a in todo if not short(a) or year(a) and surnames(a.get('a') or [])]      # a short title alone settles nothing
    if unread:
        todo = [a for a in todo if a['id'] not in before]
    todo.sort(key=lambda a: (a['id'] in before, copies.route(a)[0] != 'wayback', a['id'][::-1]))   # mixed, so one slow journal does not hold up the rest
    todo = todo[sh::nsh][:limit]
    print('todo', len(todo), flush=True)
    end, start = time.time() + minutes * 60, time.time()
    n = dict.fromkeys(('looked up', 'found', 'texts', 'to ask again'), 0)
    out = open(os.path.join(OUT, f'meta{sh}.jsonl'), 'a', encoding='utf-8')

    def write(rec):
        with _lock:
            out.write(json.dumps(rec) + '\n')
            out.flush()
            n['looked up'] += 1
            n['found'] += 'core' in rec
            n['texts'] += 'chars' in rec
            if n['looked up'] % 500 == 0:
                print(f'{time.time() - start:.0f}s', n, 'requests left', _left[0], flush=True)

    def first(arts):
        if time.time() < end:
            try:
                found = search(arts)
                for a in arts:
                    write(one(a, found[a['id']]))
            except Failed:
                n['to ask again'] += len(arts)

    def second(jobs):
        if time.time() < end:
            try:
                for rec in ask(jobs):
                    write(rec)
            except Failed:
                n['to ask again'] += len(jobs)

    with ThreadPoolExecutor(WORKERS) as t:
        for part in ([a for a in todo if not short(a)], sorted((a for a in todo if short(a)), key=year)):
            list(t.map(first, [part[i:i + SIZE] for i in range(0, len(part), SIZE)]))
        A = {a['id']: a for a in copies.articles()}
        more = [(A[i], r) for i, r in metas().items() if r.get('ask') and i in A]
        more.sort(key=lambda x: x[0]['id'] in before)
        print('texts to ask for by number', len(more), flush=True)
        list(t.map(second, [more[i:i + SIZE] for i in range(0, len(more), SIZE)]))
    left = time.time() >= end or n['to ask again']
    print('stopped' if left else 'finished', n['looked up'], n, flush=True)


def listing():
    arts = {a['id']: a for a in copies.articles()}
    # under 0.4 the text is another piece that CORE holds under this title
    rows = [r for i, r in sorted(metas().items()) if i in arts and r.get('title', 0) >= 0.4 and os.path.exists(os.path.join(TXT, i + '.txt'))]
    d = os.path.join(OUT, 'bundles')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'core-list.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['text file', 'title', 'authors', 'year', 'journal id', 'volume', 'first page', 'article page', 'CORE record', 'share of title words found', 'text length'])
        for r in rows:
            a = arts[r['id']]
            w.writerow([a['id'] + '.txt', a['t'], '; '.join(a['a']), a['y'], a['j'], a.get('v', ''), a.get('fp', ''), a['u'],
                        f"https://core.ac.uk/works/{r.get('core')}", r.get('title', ''), r.get('chars', '')])
    copies.OUT = OUT
    copies.pack([r['id'] + '.txt' for r in rows], 'txt', 'core-texts', 6.8e6, zipfile.ZIP_DEFLATED, d)
    zips = glob.glob(os.path.join(d, 'core-texts-*.zip'))
    print(len(rows), 'texts,', len(zips), 'zips, the largest', max(map(os.path.getsize, zips)), 'bytes')


if __name__ == '__main__':
    args = sys.argv[1:]
    os.makedirs(TXT, exist_ok=True)
    mins = float(args.pop(args.index('--minutes') + 1)) if '--minutes' in args else 1e6
    new = '--unread' in args
    args = [x for x in args if x not in ('--minutes', '--unread')]
    if args[:1] == ['list']:
        listing()
    else:
        nums = [int(x) for x in args]
        harvest(nums[0] if nums else 10 ** 9, *(nums[1:3] if len(nums) > 2 else (0, 1)), mins, new)
