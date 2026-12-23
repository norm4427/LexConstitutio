"""Private copies of the free versions of the site's articles, for analysis on the owner's own computer or Drive.

The files are in copyright unless their licence says otherwise: they are never put on the site, on R2 or in the repository.
Everything is written under OUT (data/raw/article_copies, which git ignores).

What is fetched: the free copy an article already links to (`pdf`, `oa`), or the one PDF of the piece on the article's own page.
What is not: a host whose robots.txt bars the address or can't be read; a host that answers with a 401, 403, 429 or a bot check (it is
stopped for the run, at the first one); JSTOR, SSRN, HathiTrust, Boston College. A site's crawl delay is kept, with one request
at a time per host and at least GAP seconds between them. Digital Commons files (.../viewcontent/...) refuse scripts, so those
articles are left to `wayback`: the Wayback Machine's raw copy of the same file (the owner's approved exception), one every 5 seconds.

    python scripts/article_copies.py plan                          # what each article's route is -> OUT/plan.tsv, with counts
    python scripts/article_copies.py fetch [--max-delay 60] [--minutes 9] [--host H]   # resumable; --max-delay skips hosts
                                                                   # that ask for longer waits (Stanford: 600 seconds)
    python scripts/article_copies.py wayback [--minutes 600]       # Digital Commons articles, those without a text on this PC first
    python scripts/article_copies.py list                          # OUT/list.csv: every file, its article, source and checks
    python scripts/article_copies.py bundle [--mb 24]              # OUT/bundles/: zips of the texts and of the PDFs
On the PC, articles with a text in data/raw/core/txt are skipped. Elsewhere that folder is missing, so the list marks an article as a
possible duplicate when its footnotes have already been read (docs/data/ft).
"""
import argparse, csv, glob, hashlib, html, json, os, re, subprocess, sys, threading, time, unicodedata, urllib.error, urllib.parse, zipfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import robots_ok  # noqa: E402

UA = 'LexConstitutio/1.0 (static site build)'
ART = 'site-data/articles/articles.js'
OUT = 'data/raw/article_copies'
LOG = os.path.join(OUT, 'log.jsonl')
CORE = 'data/raw/core/txt'
GAP = 1.5
NEVER = re.compile(r'(^|\.)(jstor\.org|ssrn\.com|hathitrust\.org|bc\.edu|scholar\.google\.com|doi\.org|handle\.net|nrs\.harvard\.edu|paperity\.org)$')
DC = re.compile(r'/viewcontent|/cgi/viewcontent')
_lock = threading.Lock()


class Stop(Exception):
    """The site turned the script away: nothing more is asked of it in this run."""


def articles():
    s = open(ART, encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])['articles']


def host(u):
    return urllib.parse.urlsplit(u).netloc.lower()


def read_before():
    ids = set()
    for f in glob.glob('docs/data/ft/art-*.js'):
        s = open(f, encoding='utf-8').read()
        ids |= {k for k, v in json.loads(s[s.index('FT_ART,') + 7:s.rindex('}') + 1]).items() if v.get('n')}
    return ids


def route(a):
    """(route, address): direct = a file, page = look for the PDF on the page, dspace, archive, wayback, or none (with the reason)."""
    urls = [a[k] for k in ('pdf', 'oa') if a.get(k)]
    for u in urls:
        if 'archive.org/details/' in u and host(u) == 'archive.org':
            return 'archive', u
    for u in urls:
        h = host(u)
        if NEVER.search(h) or DC.search(u) or h in ('web.archive.org', 'openyls.law.yale.edu'):
            continue
        if '/bitstream/' in u:
            return 'dspace', u
        if re.search(r'\.pdf($|[?#])|/download/|/download$', u):
            return 'direct', u
    h = host(a['u'])
    dc_page = re.search(r'/(vol\d[\w.-]*|iss\d+)/|/\d+/?$', a['u']) and not re.search(r'law\.harvard|gwlr|lawreview', h)
    if not NEVER.search(h) and not dc_page and not any(DC.search(u) for u in urls + [a['u']]):
        return ('direct' if re.search(r'\.pdf($|[?#])', a['u']) else 'page'), a['u']
    for u in urls + [a['u']]:
        if DC.search(u) and not NEVER.search(host(u)):
            return 'wayback', u
    hs = [host(u) for u in urls] + [h]
    for pat, why in (('hathitrust', 'HathiTrust refuses scripts'), ('openyls', "Yale's archive bars the lookup scripts need"),
                     (r'bc\.edu', 'Boston College bars scripts'), ('ssrn', 'SSRN refuses scripts')):
        if any(re.search(pat, x) for x in hs):
            return 'none', why
    if urls:
        return 'none', 'free page with no file a script may take'
    if re.search(r'doi\.org|jstor|scholar\.google', h):
        return 'none', 'no free copy known (JSTOR, DOI or Google Scholar link only)'
    return 'none', 'free page with no file a script may take'


def log(rec):
    with _lock, open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


def logged():
    d = {}
    if os.path.exists(LOG):
        for l in open(LOG, encoding='utf-8'):
            r = json.loads(l)
            if r.get('final'):
                d[r['id']] = r
    return d


class Host:
    def __init__(self, name, gap):
        self.name, self.gap, self.last = name, gap, 0.0

    def get(self, url, cap=120_000_000):
        url = urllib.parse.quote(url.split('#')[0], safe="/%:=&?~+!$,;'@()*[]")
        time.sleep(max(0, self.last + self.gap - time.time()))
        try:
            r = robots_ok.open_url(url, UA, 90)
            b = r.read(cap + 1)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429) or e.headers.get('cf-mitigated') or e.headers.get('x-amzn-waf-action'):
                raise Stop(f'{self.name} answered {e.code}')
            raise
        finally:
            self.last = time.time()
        if r.status == 202 or b'Just a moment...' in b[:600] or b'cf-challenge' in b[:3000]:
            raise Stop(f'{self.name} answered with a bot check')
        if len(b) > cap:
            raise ValueError('file too large')
        return b, r.geturl()


def pdf_on_page(page, base, own):
    """The one PDF on the page that sits on the same site, or None."""
    seen = {}
    m = re.search(r'citation_pdf_url"\s+content="([^"]+)"', page)
    if m:
        return urllib.parse.urljoin(base, html.unescape(m.group(1)))
    for u in re.findall(r'''(?:href|src)=["']([^"']+?\.pdf(?:[?#][^"']*)?)["']''', page):
        u = urllib.parse.urljoin(base, html.unescape(u))
        if host(u) == own:
            seen.setdefault(u.split('#')[0], u)
    return next(iter(seen.values())) if len(seen) == 1 else None


def page_text(page):
    m = re.search(r'(?s)<article\b.*?</article>', page) or re.search(r'(?s)<main\b.*?</main>', page)
    t = m.group(0) if m else page
    t = re.sub(r'(?s)<(script|style|nav|header|footer|form|noscript)\b.*?</\1>', ' ', t)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'</(p|h\d|li|div)>|<br[^>]*>', '\n', t)))
    return re.sub(r'\s*\n\s*', '\n', re.sub(r'[ \t\xa0]+', ' ', t)).strip()


def words(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return [w for w in re.findall(r'[a-z0-9]+', s) if len(w) > 3]


def title_seen(a, text):
    """Share of the title's words found in the text's first pages: a low share means the file may be another piece."""
    w = set(words(a['t']))
    have = set(words(re.sub(r'-\s*\n\s*', '', text[:15000])))
    return round(sum(x in have for x in w) / len(w), 2) if w else 1.0


def save_pdf(a, b, src):
    """One file per address (several articles can sit in one issue); returns what the log needs."""
    if b[:1024].find(b'%PDF') < 0:
        raise ValueError('not a PDF')
    name = hashlib.sha1(src.split('#')[0].encode()).hexdigest()[:12]
    p = os.path.join(OUT, 'pdf', name + '.pdf')
    with open(p + '.part', 'wb') as f:
        f.write(b)
    os.replace(p + '.part', p)
    return finish_pdf(a, name, src)


def finish_pdf(a, name, src):
    p, t = os.path.join(OUT, 'pdf', name + '.pdf'), os.path.join(OUT, 'txt', name + '.txt')
    if not os.path.exists(t):
        subprocess.run(['pdftotext', '-enc', 'UTF-8', p, t], check=False, timeout=180, stderr=subprocess.DEVNULL)
    text = open(t, encoding='utf-8', errors='replace').read() if os.path.exists(t) else ''
    m = re.search(r'#page=(\d+)', src)
    if m:
        text = '\f'.join(text.split('\f')[max(0, int(m.group(1)) - 1):])
    return {'file': name + '.pdf', 'bytes': os.path.getsize(p), 'chars': len(text), 'title': title_seen(a, text), 'page': int(m.group(1)) if m else None}


def fetch_one(h, a, kind, u):
    if kind == 'archive':
        item = re.search(r'/details/([^/?#]+)', u).group(1)
        page = re.search(r'/page/(\w+)', u)
        src = f"https://archive.org/download/{item}/{item.removeprefix('jstor-')}.pdf"
        name = hashlib.sha1(src.encode()).hexdigest()[:12]
        r = finish_pdf(a, name, src) if os.path.exists(os.path.join(OUT, 'pdf', name + '.pdf')) else save_pdf(a, h.get(src)[0], src)
        if page:
            r.update(printed_page=page.group(1), title=None)      # a whole issue: the piece starts at this printed page
        return dict(r, src=src)
    if kind in ('page', 'dspace'):
        if kind == 'dspace':
            u = re.sub(r'/bitstream/([^/]+/[^/]+)/.*', r'/handle/\1', u)
        b, base = h.get(u)
        page = b.decode('utf-8', 'replace')
        pdf = pdf_on_page(page, base, host(base))
        if not pdf:
            t = page_text(page)
            if len(t.split()) < 2500:
                raise ValueError('no single PDF and no full text on the page')
            name = hashlib.sha1(u.encode()).hexdigest()[:12]
            open(os.path.join(OUT, 'txt', name + '.txt'), 'w', encoding='utf-8').write(t)
            return {'file': name + '.txt', 'bytes': len(t.encode()), 'chars': len(t), 'title': title_seen(a, t), 'src': u}
        u = pdf
    if kind == 'wayback':
        u = 'https://web.archive.org/web/2id_/' + u
    name = hashlib.sha1(u.split('#')[0].encode()).hexdigest()[:12]
    if os.path.exists(os.path.join(OUT, 'pdf', name + '.pdf')):
        return dict(finish_pdf(a, name, u), src=u)
    return dict(save_pdf(a, h.get(u)[0], u), src=u)


def run_host(name, jobs, o, end, stopped):
    try:
        site = '/'.join(jobs[0][2].split('/')[:3]) if o.cmd == 'fetch' else 'https://web.archive.org'
        rp = robots_ok.robots(site, UA)
    except Exception as e:
        stopped[name] = f'{name}: robots.txt could not be read ({e})'
        return
    if rp.disallow_all:
        stopped[name] = f'{name} refuses scripts at robots.txt ({len(jobs)} articles)'
        return
    gap = 5 if o.cmd == 'wayback' else max(GAP, float(rp.crawl_delay(UA) or 0))
    if gap > o.max_delay:
        stopped[name] = f'{name} asks for {gap:.0f} seconds between requests; left for a longer run ({len(jobs)} articles)'
        return
    h = Host(name, gap)
    for a, kind, u in jobs:
        if time.time() > end:
            return
        rec = {'id': a['id'], 'route': kind}
        try:
            rec.update(fetch_one(h, a, kind, u), final=True, ok=True)
        except Stop as e:
            stopped[name] = str(e)
            log({'id': a['id'], 'route': kind, 'error': str(e), 'src': u})      # not final: tried again in a later run
            return
        except (ValueError, PermissionError) as e:
            rec.update(final=True, ok=False, error=str(e)[:200], src=u)
        except urllib.error.HTTPError as e:
            rec.update(final=e.code in (404, 410), ok=False, error=f'HTTP {e.code}', src=u)
        except Exception as e:                                                     # a timeout or a dropped line is tried again next run
            rec.update(final=False, ok=False, error=f'{type(e).__name__}: {e}'[:200], src=u)
        log(rec)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['plan', 'fetch', 'wayback', 'list', 'bundle'])
    p.add_argument('--minutes', type=float, default=1e6)
    p.add_argument('--max-delay', type=float, default=1e6)
    p.add_argument('--host')
    p.add_argument('--mb', type=float, default=24)
    o = p.parse_args()
    for d in ('pdf', 'txt'):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    A = articles()
    here = {f[:-4] for f in os.listdir(CORE)} if os.path.isdir(CORE) else set()
    plan = [(a, *route(a)) for a in A]
    if o.cmd == 'plan':
        before = read_before()
        n, rows = Counter(), []
        for a, r, u in plan:
            r2 = 'have' if a['id'] in here else r
            n[(r2, u if r == 'none' else host(u) if r not in ('wayback',) else 'Digital Commons')] += 1
            rows.append([a['id'], r2, u, 'yes' if a['id'] in before else ''])
        with open(os.path.join(OUT, 'plan.tsv'), 'w', encoding='utf-8') as f:
            f.write('id\troute\taddress or reason\tfootnotes read before\n' + ''.join('\t'.join(x) + '\n' for x in rows))
        for k, v in n.most_common():
            if v > 4:
                print(v, *k)
        w = [r for r in rows if r[1] == 'wayback']
        print('all', len(rows), dict(Counter(r[1] for r in rows)), 'wayback, not read before:', sum(not r[3] for r in w))
        return
    done = logged()
    if o.cmd in ('fetch', 'wayback'):
        end = time.time() + o.minutes * 60
        jobs, before = defaultdict(list), read_before()
        for a, r, u in plan:
            if a['id'] in here or a['id'] in done or r == 'none' or (r == 'wayback') != (o.cmd == 'wayback'):
                continue
            jobs['web.archive.org' if r == 'wayback' else host(u)].append((a, r, u))
        threads, stopped = [], {}
        for name, js in jobs.items():
            if o.host and name != o.host:
                continue
            js.sort(key=lambda x: (x[0]['id'] in before, -(x[0].get('c') or 0)))
            threads.append(threading.Thread(target=run_host, args=(name, js, o, end, stopped)))
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for k, v in stopped.items():
            print('stopped:', v)
        new = logged()
        print('saved', sum(r['ok'] for r in new.values()), 'no file', sum(not r['ok'] for r in new.values()),
              'left', sum(a['id'] not in new for js in jobs.values() for a, _, _ in js))
        return
    A, before = {a['id']: a for a in A}, read_before()
    rows = [r for r in done.values() if r['ok']]
    with open(os.path.join(OUT, 'list.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['file', 'text file', 'article id', 'title', 'authors', 'year', 'journal id', 'volume', 'first page', 'starts at PDF page',
                    'starts at printed page', 'downloaded from', 'article page', 'licence stated', 'share of title words found', 'text length',
                    'footnotes read before (its text may already be on the PC)'])
        for r in sorted(rows, key=lambda r: r['id']):
            a = A[r['id']]
            w.writerow([r['file'], r['file'].rsplit('.', 1)[0] + '.txt', a['id'], a['t'], '; '.join(a['a']), a['y'], a['j'], a.get('v', ''), a.get('fp', ''),
                        r.get('page') or '', r.get('printed_page') or '', r['src'], a['u'], a.get('license', ''), r.get('title', ''), r['chars'],
                        'yes' if a['id'] in before else ''])
    files = sorted({r['file'] for r in rows})
    print(len(rows), 'articles,', len(files), 'files')
    if o.cmd == 'bundle':
        bundle(files, o.mb * 1e6)


def pack(names, folder, prefix, cap, method, d):
    """Zips of at most `cap` bytes; parts already made are never changed, new files go in new parts. A file over the cap gets a zip of its own."""
    parts = sorted(glob.glob(os.path.join(d, prefix + '-*.zip')))
    inside = {n for p in parts for n in zipfile.ZipFile(p).namelist()}
    n, z = len(parts), None
    for f in names:
        src = os.path.join(OUT, folder, f)
        if f'{folder}/{f}' in inside or not os.path.exists(src):
            continue
        size = os.path.getsize(src)
        size = size if method == zipfile.ZIP_STORED else size * 0.45          # a safe guess at what the text shrinks to
        if z and z.fp.tell() + size > cap:
            z.close()
            z = None
        if z is None:
            n += 1
            z = zipfile.ZipFile(os.path.join(d, f'{prefix}-{n:03d}.zip'), 'w', method, compresslevel=9)
        z.write(src, f'{folder}/{f}')
    if z:
        z.close()


def bundle(files, mb):
    """Zips to carry elsewhere: the texts in parts of 6.8 MB (the Drive connection takes about 7), the PDFs in parts of `mb`."""
    d = os.path.join(OUT, 'bundles')
    os.makedirs(d, exist_ok=True)
    pack([f.rsplit('.', 1)[0] + '.txt' for f in files], 'txt', 'texts', 6.8e6, zipfile.ZIP_DEFLATED, d)
    pack([f for f in files if f.endswith('.pdf')], 'pdf', 'pdfs', mb, zipfile.ZIP_STORED, d)
    for p in sorted(glob.glob(os.path.join(d, 'texts-*'))) + sorted(glob.glob(os.path.join(d, 'pdfs-*'))):
        print(os.path.basename(p), round(os.path.getsize(p) / 1e6, 1), 'MB')


if __name__ == '__main__':
    main()
