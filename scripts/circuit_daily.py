"""Daily circuit-court refresh (PLANS/circuit-courts.md, Phase 2): same-week freshness from the courts' own RSS feeds.

For each circuit with an official feed of published opinions: fetch the feed (robots.txt obeyed, crawl-delay honoured), take the
items not yet in data/raw/circuits/daily/seen.json that are published (precedential), download the opinion PDF from the court
(public domain) into data/raw/circuits/daily/pdf/<court>/, extract text with pypdf, run the SAME constitutional filter as
build_circuits.py (analyze/finalize, non-precedential markers), and for flagged opinions write
  - a reader shard data/raw/circuits/shards/<court>/<year>/<id>.js   (window.OPINIONS["c/<id>"], same format as build_circuits)
  - an index entry in data/raw/circuits/daily/entries.json  {"<court>-<year>": [entry, ...]}  (do_index fields plus "src":"court")
Ids are strings "d<court><docket>" (e.g. dca1241279) so they never collide with CourtListener cluster ids. Nothing is written
to docs/ and nothing is committed or uploaded; the Fourth Circuit (ca4) is never fetched (its robots.txt disallows Claude crawlers),
and courts without a feed (ca2 stub feed, ca3, ca6) are skipped.

  python scripts/circuit_daily.py --dry-run         fetch feeds, list items per court, nothing else
  python scripts/circuit_daily.py --limit 6         process at most 6 new published items (round-robin over courts)
  python scripts/circuit_daily.py                   process everything new
  python scripts/circuit_daily.py --court ca9       restrict to one court (repeatable)
Timeouts and server errors are retried with backoff and never recorded as seen. A 403/429/captcha page makes the run skip that
court and log it. Needs: pip install pypdf. Run from anywhere (it changes into the repo root).
"""
import hashlib
import argparse, collections, datetime, email.utils, html, io, json, os, re, sys, time
import urllib.error, urllib.parse, urllib.request, urllib.robotparser
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_circuits as bc  # noqa: E402
import build_opinions as b  # noqa: E402

UA = 'LexConstitutio-daily/1.0'
ROBOT_AGENT = 'LexConstitutio-daily'
CIRC = os.path.join('data', 'raw', 'circuits')
DAILY = os.path.join(CIRC, 'daily')
SEEN = os.path.join(DAILY, 'seen.json')
ENTRIES = os.path.join(DAILY, 'entries.json')
SRC = "Opinion PDF from the court's website (public domain)"
MIN_DELAY = 2.0
NEVER = ('ca4.uscourts.gov',)          # robots.txt disallows Claude crawlers: never fetch anything from this host

# Official feeds of published opinions, verified Dec 5, 2026. None = no usable feed (do not scrape HTML pages).
FEEDS = {
    # First Circuit: Drupal site, "First Circuit Opinions" feed linked from /sign-opinions-and-oral-argument-feed; description says [ Published ] or not.
    'ca1': 'https://www.ca1.uscourts.gov/opn/feed',
    # Second Circuit: /rss/opinions.xml on ww3.ca2.uscourts.gov is a stub with one "Recent Opinions" item linking to decisions.html; no per-opinion feed found.
    'ca2': None,
    # Third Circuit: only a news feed (www.ca3.uscourts.gov/rss.xml); no opinions feed found.
    'ca3': None,
    # Fourth Circuit: never fetched (ca4.uscourts.gov robots.txt disallows Claude-Web/ClaudeBot).
    'ca4': None,
    # Fifth Circuit: /feeds/opinions (published and unpublished mixed; description says "Published Opinion", link under /opinions/pub/).
    'ca5': 'https://www.ca5.uscourts.gov/feeds/opinions',
    # Sixth Circuit: only a news feed (www.ca6.uscourts.gov/rss.xml); opinions are on opn.ca6.uscourts.gov with no feed found.
    'ca6': None,
    # Seventh Circuit: the "recent opinions" RSS button on media.ca7.uscourts.gov/opinion.html (a GET form); items typed FinalOpinion vs NonprecedentialDisposition.
    'ca7': 'https://media.ca7.uscourts.gov/cgi-bin/OpinionsWeb/processWebInputExternal.pl?Rubmit=RssRecent',
    # Eighth Circuit: ecf.ca8.uscourts.gov/rss/ca8opns_rss.xml (linked from /eighth-circuit-rss-feeds); published PDFs end in P.pdf, unpublished in U.pdf.
    'ca8': 'https://ecf.ca8.uscourts.gov/rss/ca8opns_rss.xml',
    # Ninth Circuit: /decisions/opinions/index.xml lists published opinions (memoranda are a separate list).
    'ca9': 'https://www.ca9.uscourts.gov/decisions/opinions/index.xml',
    # Tenth Circuit: "Daily Decisions" feed linked from the home page; published and unpublished mixed, empty outside posting days; text checked for PUBLISH.
    'ca10': 'https://www.ca10.uscourts.gov/opinions/new/daily_decisions.rss',
    # Eleventh Circuit: published opinions only (pubopnsfeed.php, issued in the last 7 days; NEW and REH types).
    'ca11': 'https://media.ca11.uscourts.gov/opinions/rss/pubopnsfeed.php',
    # D.C. Circuit: media.cadc.uscourts.gov/opinions/rss.xml (opinions; judgments/unpublished are listed elsewhere).
    'cadc': 'https://media.cadc.uscourts.gov/opinions/rss.xml',
    # Federal Circuit: WordPress category feed; titles end in Precedential or Nonprecedential, with [OPINION] / [ORDER] / [JUDGMENT].
    'cafc': 'https://www.cafc.uscourts.gov/category/opinion-order/feed/',
}
ORDER = ['ca1', 'ca2', 'ca3', 'ca5', 'ca6', 'ca7', 'ca8', 'ca9', 'ca10', 'ca11', 'cadc', 'cafc']


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


# ---------------------------------------------------------------- polite fetching

class Blocked(Exception):
    pass


class Retry(Exception):
    pass


class Net:
    def __init__(self):
        self.last = {}
        self.robots = {}
        self.blocked = set()       # courts skipped for this run

    def _rp(self, host, scheme='https'):
        if host in self.robots:
            return self.robots[host]
        self._wait(host, 2.0)
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(f'{scheme}://{host}/robots.txt', headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                rp.parse(r.read().decode('utf-8', 'replace').splitlines())
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                rp.parse([])                     # no robots.txt: everything allowed
            else:
                rp = None                        # 401/403/5xx: treat as disallowed this run
                log('  robots.txt unavailable for', host, e.code)
        except Exception as e:
            rp = None
            log('  robots.txt unavailable for', host, type(e).__name__)
        self.last[host] = time.time()
        self.robots[host] = rp
        return rp

    def _wait(self, host, delay):
        w = self.last.get(host, 0) + delay - time.time()
        if w > 0:
            time.sleep(w)

    def get(self, url, retries=3):
        p = urllib.parse.urlparse(url)
        host = p.netloc.lower()
        if any(host.endswith(n) for n in NEVER):
            raise Blocked('never fetch ' + host)
        rp = self._rp(host, p.scheme)
        if rp is None or not rp.can_fetch(ROBOT_AGENT, url):
            raise Blocked('robots.txt disallows or is unreadable for ' + host)
        delay = max(MIN_DELAY, float(rp.crawl_delay(ROBOT_AGENT) or 0))
        for attempt in range(retries):
            self._wait(host, delay)
            try:
                req = urllib.request.Request(url, headers={'User-Agent': UA})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read(60_000_000)
                    self.last[host] = time.time()
                    return r.geturl(), r.headers.get('content-type', ''), data
            except urllib.error.HTTPError as e:
                self.last[host] = time.time()
                if e.code in (401, 403, 429):
                    raise Blocked(f'HTTP {e.code} from {host}')
                if e.code == 404 or e.code == 410:
                    raise FileNotFoundError(url)
                err = f'HTTP {e.code}'
            except Exception as e:           # timeouts, resets, DNS
                self.last[host] = time.time()
                err = type(e).__name__
            if attempt + 1 < retries:
                back = 5 * 3 ** attempt
                log(f'  retry {attempt + 1} for {url[:90]} after {err}, sleeping {back}s')
                time.sleep(back)
        raise Retry(f'{err} for {url}')


def looks_blocked(data):
    h = data[:3000].lower()
    return b'captcha' in h or b'cloudflare' in h or b'access denied' in h or b'just a moment' in h


# ---------------------------------------------------------------- feed parsing

def xml_items(data):
    s = data.decode('utf-8', 'replace')
    s = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', s).replace('�', ' ')
    s = re.sub(r'^\s*<\?xml[^>]*\?>', '', s)
    root = ET.fromstring(s)
    out = []
    for it in root.iter('item'):
        d = {}
        for ch in it:
            k = ch.tag.split('}')[-1]
            d.setdefault(k, (ch.text or '').strip())
        out.append(d)
    return out


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(s or '')))).strip()


def rfc_date(s):
    try:
        return email.utils.parsedate_to_datetime(s).date().isoformat()
    except Exception:
        return ''


def nice_name(n):
    n = clean(n)
    letters = [c for c in n if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) > 0.6 * len(letters):
        W = r'(?<![A-Za-z])(?:%s)(?![A-Za-z])'
        n = n.title()
        n = re.sub(r'(?<=\w) (Of|The|And|For|In|On|To|At|By)(?![A-Za-z])', lambda m: ' ' + m.group(1).lower(), n)
        n = re.sub(r'(?<![A-Za-z])V\.', 'v.', n)
        n = re.sub(r',? Et Al\.?', ', et al.', n)
        n = re.sub(W % 'Llc|Llp|Lp|Usa|Us|Epa|Dhs|Irs|Sec|Fcc|Ftc|Ii|Iii|Iv|Nlrb|Fda|Hhs|Ice|Cbp', lambda m: m.group(0).upper(), n)
        n = re.sub(r'(?<![A-Za-z])Inc(?![A-Za-z.])', 'Inc.', n)
        n = re.sub(r"(?<=[a-z])'S(?![A-Za-z])", "'s", n)
        n = re.sub(r"(?<![A-Za-z])Mc([a-z])", lambda m: 'Mc' + m.group(1).upper(), n)
    return n


def mk(court, d, url, title, docket, name, date, pub, author=''):
    return {'court': court, 'url': url, 'title': title, 'docket': (docket or '').strip(), 'name': name, 'date': date, 'pub': pub, 'author': author}


def parse_feed(court, data, base):
    its = xml_items(data)
    out = []
    for d in its:
        link = urllib.parse.urljoin(base, d.get('link', '') or d.get('guid', ''))
        title = clean(d.get('title', ''))
        desc = html.unescape(d.get('description', ''))
        try:
            if court == 'ca1':
                m = re.match(r'(\S+)\s+(.*)', title)
                dk, nm = (m.group(1), m.group(2)) if m else ('', title)
                dm = re.search(r'Issued:(\d\d)/(\d\d)/(\d{4})', desc)
                date = f'{dm.group(3)}-{dm.group(1)}-{dm.group(2)}' if dm else d.get('pubDate', '')[:10]
                out.append(mk(court, d, link, title, dk, nm, date, bool(re.search(r'\[\s*Published\s*\]', desc))))
            elif court == 'ca5':
                m = re.match(r'(\S+)\s+(.*)', title)
                dk, nm = (m.group(1), m.group(2)) if m else ('', title)
                dm = re.search(r'Released (\w+ \d+, \d{4})', desc)
                date = datetime.datetime.strptime(dm.group(1), '%B %d, %Y').date().isoformat() if dm else rfc_date(d.get('pubDate', ''))
                out.append(mk(court, d, link, title, dk, nm, date, '/opinions/pub/' in link and 'Published Opinion' in desc))
            elif court == 'ca7':
                m = re.search(r'Path=Y(\d{4})/D(\d\d)-(\d\d)/C:([^:]+):J:([^:]*)', link)
                dm = re.search(r'case# \S+ (.*?) \(\w+\) \{', clean(desc))
                if not m:
                    continue
                a = m.group(5)
                out.append(mk(court, d, link, title, m.group(4), dm.group(1) if dm else title, f'{m.group(1)}-{m.group(2)}-{m.group(3)}',
                              title.startswith('FinalOpinion'), '' if a.lower() == 'percuriam' else a))
            elif court == 'ca8':
                title = re.sub(r'\s+', ' ', title)
                m = re.match(r'(\S+)\s+(.*)', title)
                dk, nm = (m.group(1), m.group(2)) if m else ('', title)
                dm = re.search(r'Filed Date: (\d\d)/(\d\d)/(\d{4})', desc)
                date = f'{dm.group(3)}-{dm.group(1)}-{dm.group(2)}' if dm else ''
                out.append(mk(court, d, link, title, dk, nm, date, bool(re.search(r'\d{2,}P\.pdf$', link))))
            elif court == 'ca9':
                m = re.search(r'/opinions/(\d{4})/(\d\d)/(\d\d)/([^/]+)\.pdf', link)
                if not m:
                    continue
                out.append(mk(court, d, link, title, m.group(4), nice_name(title), f'{m.group(1)}-{m.group(2)}-{m.group(3)}', True))
            elif court == 'ca10':
                dk = (re.search(r'\b\d{2}-\d{4}\b', title + ' ' + link) or [''])[0]
                nm = re.sub(r'^\s*' + re.escape(dk) + r'\W*', '', title) if dk else title
                dd = d.get('pubDate', '')
                date = rfc_date(dd) or (re.sub(r'(\d\d)/(\d\d)/(\d{4})', r'\3-\1-\2', dd[:10]) if re.match(r'\d\d/', dd) else dd[:10])
                out.append(mk(court, d, link, title, dk, nm, date, None))
            elif court == 'ca11':
                dk = (re.search(r'Case#:\s*([\w-]+)', desc) or [None, ''])[1]
                dm = re.search(r'Issued Date:\s*(\d\d)-(\d\d)-(\d{4})', desc)
                date = f'{dm.group(3)}-{dm.group(1)}-{dm.group(2)}' if dm else rfc_date(d.get('pubDate', ''))
                out.append(mk(court, d, link, title, dk, nm_ca11(title), date, True))
            elif court == 'cadc':
                m = re.match(r'(\S+)\s*\|\s*(.*)', title)
                dk, nm = (m.group(1), m.group(2)) if m else ('', title)
                out.append(mk(court, d, link, title, dk, nm, rfc_date(d.get('pubDate', '')), True))
            elif court == 'cafc':
                m = re.match(r'([\w-]+):\s*(.*?)\s*\[(\w+)\],\s*(\w+)\s*$', title)
                if not m:
                    continue
                href = re.search(r'href="([^"]+\.pdf)"', d.get('encoded', ''))
                if not href:
                    continue
                out.append(mk(court, d, urllib.parse.urljoin(base, href.group(1)), title, m.group(1), nice_name(m.group(2)), rfc_date(d.get('pubDate', '')),
                              m.group(3).upper() == 'OPINION' and m.group(4).lower() == 'precedential'))
        except Exception as e:
            log('  could not parse a', court, 'item:', repr(e)[:100], title[:60])
    return out


def nm_ca11(t):
    return clean(t)


# ---------------------------------------------------------------- PDF -> paragraphs

def pdf_text_pages(pdf_bytes):
    """Plain extraction: the layout mode keeps indentation but splits words around kerned small caps ("K Idd", "r eport")."""
    from pypdf import PdfReader
    rd = PdfReader(io.BytesIO(pdf_bytes))
    return [pg.extract_text() or '' for pg in rd.pages]


def norm_line(l):
    return re.sub(r'\d+', '#', re.sub(r'\s+', ' ', l.strip()))


def pdf_paras(pages):
    """Plain page text -> paragraph strings. A paragraph ends after a short line (under 60% of the usual line width: heading,
    caption line, last line of a paragraph) or after a sentence-ending line under 90% of it; end-of-line hyphenation is rejoined;
    running headers/footers (a digit-normalised line on 30%+ of the pages) and page numbers are dropped."""
    n = len(pages)
    plines = []
    freq = collections.Counter()
    for t in pages:
        ls = [l.rstrip() for l in bc.CTRL.sub('', t).replace('\r', '').split('\n') if l.strip()]
        plines.append(ls)
        for k in {norm_line(l) for l in ls}:      # any line, not only the page edge: pypdf sometimes emits headers after footnotes
            freq[k] += 1
    furniture = {k for k, c in freq.items() if n >= 3 and c >= max(3, 0.3 * n)}
    lines = []                                  # (indent, text)
    for ls in plines:
        keep = [l for l in ls if norm_line(l) not in furniture and not bc.JUNK_LINE.match(l) and not bc.PAGENO_LINE.match(l)]
        if not keep:
            continue
        lines += [(0, l.strip()) for l in keep]
    if not lines:
        return []
    lens = sorted(len(t) for _, t in lines)
    width = lens[int(len(lens) * 0.9)] if lens else 80
    out, cur, prev = [], [], ''
    for ind, t in lines:
        if cur and (len(prev) < 0.6 * width or (len(prev) < 0.9 * width and re.search(r'[.?!:;"”’)\]]$', prev))):
            out.append(' '.join(cur))
            cur = []
        if cur and re.search(r'[a-z]- ?$', cur[-1]) and re.match(r'[a-z]', t) and not re.match(r'(?:and|or|nor|to|but)\b', t):
            cur[-1] = cur[-1][:-1] + t          # end-of-line hyphenation ("dis-" / "missed"); real compounds at a line end lose the hyphen
        else:
            cur.append(t)
        prev = t
    if cur:
        out.append(' '.join(cur))
    lig = {'ﬀ': 'ff', 'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬃ': 'ffi', 'ﬄ': 'ffl', 'ﬅ': 'st', 'ﬆ': 'st', '­': ''}
    out = [re.sub(r'\s+', ' ', ''.join(lig.get(ch, ch) for ch in p)).strip() for p in out]
    out = [re.sub(r"([’'])\s+(s|t|re|ve|ll|d|m)(?![A-Za-z])", r"\1\2", p) for p in out]
    return [p for p in out if p]


# ---------------------------------------------------------------- filter + shard + entry

UNPUB2 = re.compile(r'not binding precedent|NONPRECEDENTIAL|NON-PRECEDENTIAL|NOT FOR PUBLICATION|UNPUBLISHED', re.I)
_STATE = {}


def valid_sc():
    if 'v' not in _STATE:
        _STATE['v'] = {c['id'] for c in b.load_js('docs/data/scotus.js', 'cases')}
    return _STATE['v']


def sanitize(s):
    return re.sub(r'[^0-9A-Za-z]', '', s)


def build_shard(it, paras, rec, cid):
    lk = bc.get_linker()
    year = int(it['date'][:4])
    pj, ps = [], []
    for t in paras:
        p = b.Para(0)
        p.add(t)
        p.ital, p.stars, p.notes = [], [], []
        j = bc.para_json(p, lk, year)
        pj.append(j)
    pj = bc.compact_caption(pj)
    head_a, head_j = bc.panel_author(pj)
    author = head_a or it.get('author') or ''
    ops = [{'k': 'majority', 'a': b.author_label(author), 'p': pj, 'fn': []}]
    d = {'v': 1, 'cite': it['docket'], 'first': None, 'src': SRC, 'ops': ops}
    __import__('opinion_cleanup').clean_doc(d, 'circuit')   # formatting fixes (PLANS/opinion-text-cleanup.md)
    s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS["c/' + cid + '"]=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
    p = bc.shard_path(CIRC, f"{it['court']}-{year}", cid)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(p + '.tmp', p)
    return p, head_j, author


def make_entry(it, cid, rec, head_j, author):
    sc = [i for i in rec[3] if i in valid_sc()]
    return {'i': cid, 'n': bc.short_name(it['name']), 'd': it['date'], 'c': '', 'no': it['docket'][:40], 'j': head_j[:120],
            'a': bc.short_author(author), 'x': '', 'k': rec[2], 'sc': sc[:12], 'op': ['majority'], 'u': it['url'], 'f': '', 'src': 'court',
            **({'cn': 1} if rec[0] else {})}


def load_json(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--court', action='append')
    a = ap.parse_args()
    os.makedirs(DAILY, exist_ok=True)
    seen = load_json(SEEN, {})
    entries = load_json(ENTRIES, {})
    net = Net()
    pending = {}
    for court in ORDER:
        if a.court and court not in a.court:
            continue
        url = FEEDS.get(court)
        if not url:
            log(court, ': no feed, skipped')
            continue
        try:
            final, ctype, data = net.get(url)
            if looks_blocked(data) or not data.lstrip()[:5].startswith((b'<?xml', b'<rss', b'<feed', b'<?XML')):
                raise Blocked('not an XML feed (captcha/Cloudflare/HTML page?)')
            items = parse_feed(court, data, final)
        except Blocked as e:
            log(court, ': BLOCKED, skipping this court:', e)
            net.blocked.add(court)
            continue
        except Retry as e:
            log(court, ': feed unreachable, will retry next run:', e)
            continue
        except Exception as e:
            log(court, ': feed error', repr(e)[:150])
            continue
        pub = [i for i in items if i['pub'] is not False]
        new = [i for i in pub if i['url'] not in seen]
        pending[court] = new
        log(f'{court}: {len(items)} feed items, {sum(1 for i in items if i["pub"])} published, {len(pub) - sum(1 for i in items if i["pub"])} unknown, {len(new)} new')
        if a.dry_run:
            for i in new[:3]:
                log('    ', i['date'], i['docket'], '|', i['name'][:60], '|', i['pub'], i['url'][-60:])
    if a.dry_run:
        return
    # round-robin over courts so a --limit run touches several of them
    queue = []
    lists = [list(v) for v in pending.values()]
    while any(lists):
        for l in lists:
            if l:
                queue.append(l.pop(0))
    if a.limit:
        queue = queue[:a.limit]
    log('processing', len(queue), 'new items')
    stats = collections.Counter()
    for it in queue:
        court = it['court']
        if court in net.blocked:
            continue
        try:
            final, ctype, data = net.get(it['url'])
        except Blocked as e:
            log(court, ': BLOCKED on PDF, skipping this court:', e)
            net.blocked.add(court)
            continue
        except FileNotFoundError:
            log('  404, not marked seen:', it['url'])
            stats['404'] += 1
            continue
        except Retry as e:
            log('  unreachable, not marked seen:', e)
            stats['retry'] += 1
            continue
        k = data.find(b'%PDF-', 0, 1024)         # the Seventh Circuit prefixes a one-line metadata header
        if k > 0:
            data = data[k:]
        if not data.startswith(b'%PDF'):
            if looks_blocked(data):
                log(court, ': captcha/bot page instead of a PDF, skipping this court')
                net.blocked.add(court)
            else:
                log('  not a PDF (', ctype, ') not marked seen:', it['url'])
            stats['notpdf'] += 1
            continue
        cid = 'd' + court + sanitize(it['docket'])
        sha = hashlib.sha1(data).hexdigest()      # one PDF listed under two addresses is one decision
        if any(v.get('sha') == sha and v.get('court') == court for v in seen.values()):
            seen[it['url']] = {'id': cid, 'court': court, 'date': it['date'], 'status': 'duplicate'}
            stats['duplicate'] += 1
            continue
        if any(v.get('id') == cid for v in seen.values()):
            cid += 'r' + it['date'].replace('-', '')
        pdfp = os.path.join(DAILY, 'pdf', court, cid + '.pdf')
        os.makedirs(os.path.dirname(pdfp), exist_ok=True)
        with open(pdfp, 'wb') as f:
            f.write(data)
        try:
            pages = pdf_text_pages(data)
            paras = pdf_paras(pages)
        except Exception as e:
            log('  pypdf failed for', it['url'], repr(e)[:100])
            seen[it['url']] = {'id': cid, 'court': court, 'date': it['date'], 'status': 'pdf-error'}
            stats['pdf-error'] += 1
            continue
        txt = bc.clean_text('\n'.join(paras))
        if len(txt) < 1500:
            log('  no usable text (scanned?):', it['url'])
            seen[it['url']] = {'id': cid, 'court': court, 'date': it['date'], 'status': 'no-text'}
            stats['no-text'] += 1
            continue
        head = txt[:1500]
        unpub = bool(bc.UNPUB.search(head)) or (it['pub'] is None and (bool(UNPUB2.search(txt[:2500])) or court == 'ca10' and not re.search(r'\bPUBLISH\b', txt[:3000])))
        rec = bc.finalize(bc.analyze(txt))
        flagged = (bool(rec[0]) or bc.WIDE) and not unpub      # WIDE: every published decision, constitutional or not
        st = {'id': cid, 'court': court, 'sha': sha, 'date': it['date'], 'name': it['name'][:80], 'docket': it['docket'], 'flag': int(flagged),
              'score': rec[1], 'ncon': rec[4], 'unpub': int(unpub)}
        if flagged:
            p, head_j, author = build_shard(it, paras, rec, cid)
            key = f"{court}-{it['date'][:4]}"
            lst = [e for e in entries.get(key, []) if e['i'] != cid]
            lst.append(make_entry(it, cid, rec, head_j, author))
            lst.sort(key=lambda e: (e['d'], e['i']), reverse=True)
            entries[key] = lst
            st['shard'] = p.replace('\\', '/')
        seen[it['url']] = st
        bc.atomic_json(SEEN, seen)
        bc.atomic_json(ENTRIES, entries)
        stats['flagged' if flagged else 'rejected'] += 1
        log(f"  {court} {it['docket']} {it['name'][:50]!r}: {'FLAGGED' if flagged else ('unpublished' if unpub else 'rejected')} score {rec[1]} con-SC {rec[4]} clauses {rec[2][:4]} ({len(paras)} paragraphs)")
    bc.atomic_json(SEEN, seen)
    bc.atomic_json(ENTRIES, entries)
    log('done:', dict(stats), '| blocked courts:', sorted(net.blocked) or 'none')


if __name__ == '__main__':
    main()
