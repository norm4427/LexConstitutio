"""Committee hearings for the bills that did not become law (PLANS/duet-bill-hearings.md; follows PLANS/duet-failed-bills.md).

GovInfo publishes every printed congressional hearing (collection CHRG) with a MODS record (U.S. government work,
public domain; no API key, allowed by GovInfo's robots.txt):

    https://www.govinfo.gov/sitemap/CHRG_sitemap_index.xml          one sitemap per year, listing every package
    https://www.govinfo.gov/metadata/pkg/<package>/mods.xml         the package's MODS record

GPO's MODS lists each bill the hearing names, as <bill congress= type= number= context=>: context "COVER" means the
bill is named on the hearing's cover or title page (the hearing was on that bill, or the markup took it up); "BODY"
means it is named somewhere in the printed text. The site uses the two separately and says which is which.

Both readings are checked before they are used. A cover number that is really the committee's serial number ("Serial
No. 113-HR2" of the Ways and Means Human Resources subcommittee), or that sits on an appropriations volume for another
year or another agency, doesn't count (cover_ok). A number in the text is read as the hearing's own Congress even where
the speaker meant an older bill, so a mention counts only where the bill's own title stands next to the number in the
printed text (says_title); --mentions fetches the text and keeps the words around each number.

    python scripts/build_bill_hearings.py --fetch      read the sitemaps and fetch the MODS records that are new or
                                                       changed since the last run (about 31,000 for the 108th-119th
                                                       Congresses; a few hours the first time, minutes after that)
    python scripts/build_bill_hearings.py --mentions   fetch the text of the hearings that name a bill only in their text
                                                       and keep the words around each number (about 14,000 the first time)
    python scripts/build_bill_hearings.py --check      counts, and a few bills with their hearings

The fetch keeps only what the pages need, one JSON line per hearing, in data/raw/chrg/hearings.jsonl (gitignored,
about 25 MB). scripts/build_failed_bills.py --build reads it (by_bill() below) and adds the hearings to each bill.
"""
import argparse, collections, html, json, os, re, sys, threading, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'chrg')
CACHE = os.path.join(RAW, 'hearings.jsonl')
MENTIONS = os.path.join(RAW, 'mentions.jsonl')
INDEX = 'https://www.govinfo.gov/sitemap/CHRG_sitemap_index.xml'
MODS = 'https://www.govinfo.gov/metadata/pkg/{}/mods.xml'
HTM = 'https://www.govinfo.gov/content/pkg/{0}/html/{0}.htm'
FIRST, LAST = 108, 119              # the Congresses of the bills collection (BILLSTATUS starts with the 108th)
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
NS = '{http://www.loc.gov/mods/v3}'
TYPES = {'HR': 'hr', 'S': 's', 'HJRES': 'hjres', 'SJRES': 'sjres', 'HRES': 'hres', 'SRES': 'sres',
         'HCONRES': 'hconres', 'SCONRES': 'sconres'}
WORKERS = 3                          # polite: three requests at a time, each followed by a short pause
PAUSE = 0.25
WS = re.compile(r'\s+')


def get(url, tries=5):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 403:
                raise SystemExit(f'{url}: HTTP 403; stopping (GovInfo refused the request)')
            wait = 30 * (i + 1) if e.code in (429, 503) else 5 * (i + 1)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            wait = 5 * (i + 1)
        time.sleep(wait)
    return None


def sitemap_packages():
    """{package id: lastmod} for every hearing of the 108th-119th Congresses that GovInfo lists."""
    idx = get(INDEX).decode('utf-8')
    out = {}
    for loc in re.findall(r'<loc>([^<]+)</loc>', idx):
        s = get(loc.strip())
        if not s:
            print(f'{loc}: not read', flush=True)
            continue
        for pkg, lm in re.findall(r'<loc>https://www\.govinfo\.gov/app/details/(CHRG-[^<]+)</loc>\s*<lastmod>([^<]*)</lastmod>', s.decode('utf-8')):
            m = re.match(r'CHRG-(\d+)', pkg)
            if m and FIRST <= int(m.group(1)) <= LAST:
                out[pkg] = lm
        time.sleep(PAUSE)
    return out


def text(el):
    return WS.sub(' ', ''.join(el.itertext())).strip() if el is not None else ''


def parse(pkg, raw):
    """The fields the pages use, from one MODS record."""
    root = ET.fromstring(raw)
    title = text(root.find(f'{NS}titleInfo/{NS}title'))
    held, chamber, cong, comms, bills, nom, pages = [], '', 0, [], [], False, 0
    for ext in root.findall(f'{NS}extension'):
        for d in ext.findall(f'{NS}heldDate'):
            if d.text and d.text.strip() not in held:
                held.append(d.text.strip())
        chamber = chamber or (ext.findtext(f'{NS}chamber') or '').strip()
        cong = cong or int((ext.findtext(f'{NS}congress') or '0').strip() or 0)
        for cm in ext.findall(f'{NS}congCommittee'):
            name = ''
            for n in cm.findall(f'{NS}name'):
                if n.get('type') == 'authority-standard':
                    name = text(n)
            subs = [text(s.find(f'{NS}name')) for s in cm.findall(f'{NS}subCommittee')]
            subs = [s for s in subs if s]
            row = [cm.get('chamber') or '', name or text(cm.find(f'{NS}name')), '; '.join(subs)]
            if row[1] and row not in comms:
                comms.append(row)
        for b in ext.findall(f'{NS}bill'):
            t = TYPES.get((b.get('type') or '').upper())
            c, n, ctx = (b.get('congress') or '').strip(), (b.get('number') or '').strip(), (b.get('context') or '').upper()
            if t and c.isdigit() and n.isdigit():
                row = [int(c), t, int(n), 'C' if ctx == 'COVER' else 'B']
                if row not in bills:
                    bills.append(row)
        if (ext.findtext(f'{NS}isNomination') or '').strip() == 'true':
            nom = True
    ext_ = root.findtext(f'{NS}physicalDescription/{NS}extent') or ''
    m = re.match(r'(\d+)', ext_.strip())
    pages = int(m.group(1)) if m else 0
    if not cong:
        cong = int(re.match(r'CHRG-(\d+)', pkg).group(1))
    return {'id': pkg, 'c': cong, 't': title, 'd': sorted(held), 'ch': chamber, 'cm': comms, 'b': bills,
            'nom': nom, 'pg': pages}


def load_cache():
    out = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    r = json.loads(line)
                    out[r['id']] = r
    return out


def fetch():
    os.makedirs(RAW, exist_ok=True)
    have = load_cache()
    listed = sitemap_packages()
    todo = [p for p, lm in sorted(listed.items()) if p not in have or have[p].get('lm') != lm]
    print(f'{len(listed):,} hearings listed for the {FIRST}th-{LAST}th Congresses; {len(have):,} cached; '
          f'{len(todo):,} to fetch', flush=True)
    lock = threading.Lock()
    done = [0, 0]
    out = open(CACHE, 'a', encoding='utf-8', newline='\n')

    def one(pkg):
        raw = get(MODS.format(pkg))
        time.sleep(PAUSE)
        if not raw:
            with lock:
                done[1] += 1
            return
        try:
            rec = parse(pkg, raw)
        except ET.ParseError:
            with lock:
                done[1] += 1
            return
        rec['lm'] = listed[pkg]
        with lock:
            out.write(json.dumps(rec, ensure_ascii=False, separators=(',', ':')) + '\n')
            done[0] += 1
            if done[0] % 500 == 0:
                out.flush()
                print(f'{done[0]:,} fetched, {done[1]} not read', flush=True)

    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    out.close()
    # rewrite once: newest line per package wins, and packages GovInfo no longer lists are dropped
    recs = load_cache()
    with open(CACHE + '.part', 'w', encoding='utf-8', newline='\n') as f:
        for p in sorted(recs):
            if p in listed:
                f.write(json.dumps(recs[p], ensure_ascii=False, separators=(',', ':')) + '\n')
    os.replace(CACHE + '.part', CACHE)
    print(f'done: {done[0]:,} fetched, {done[1]} not read; {sum(1 for p in recs if p in listed):,} hearings cached', flush=True)


# ------------------------------------------------------------------ the words around each bill number in the text
NUMBER = {'hr': r'H\.?\s?R\.?', 's': r'S\.?', 'hjres': r'H\.?\s?J\.?\s?Res\.?', 'sjres': r'S\.?\s?J\.?\s?Res\.?'}
AROUND, KEEP = 220, 6                # characters kept on each side of a number; places kept per bill


def windows(txt, t, n):
    """The text around the first few places that name bill type t number n. Whether they mean this bill is says_title's to judge."""
    out, end = [], -1
    for m in re.finditer(rf'(?<![A-Za-z.\-]){NUMBER[t]}\s?(?:No\.?\s?)?{n}(?![\d-])', txt, re.I):
        if m.start() < end:
            continue
        out.append(txt[max(0, m.start() - AROUND):m.end() + AROUND])
        end = m.end() + AROUND
        if len(out) == KEEP:
            break
    return out


def load_mentions():
    out = {}
    if os.path.exists(MENTIONS):
        with open(MENTIONS, encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    out[r['id']] = r
    return out


def fetch_mentions():
    recs, have = load_cache(), load_mentions()
    want = {}
    for h in recs.values():
        cover = {(c, t, n) for c, t, n, x in h['b'] if x == 'C'}
        b = sorted({(c, t, n) for c, t, n, x in h['b'] if t in NUMBER} - cover)
        if b and not h.get('nom'):
            want[h['id']] = b
    todo = [p for p in sorted(want) if p not in have or have[p].get('lm') != recs[p].get('lm')]
    print(f'{len(want):,} hearings name a bill only in their text; {len(todo):,} texts to fetch', flush=True)
    lock, done = threading.Lock(), [0, 0]
    with open(MENTIONS, 'a', encoding='utf-8', newline='\n') as out:
        def one(pkg):
            raw = get(HTM.format(pkg))
            time.sleep(PAUSE)
            if not raw:
                with lock:
                    done[1] += 1          # no text version, or not read: tried again on the next run
                return
            txt = WS.sub(' ', html.unescape(re.sub(r'<[^>]+>', ' ', raw.decode('utf-8', 'replace'))))
            m = {f'{c}-{t}-{n}': w for c, t, n in want[pkg] for w in [windows(txt, t, n)] if w}
            with lock:
                out.write(json.dumps({'id': pkg, 'lm': recs[pkg].get('lm'), 'm': m}, ensure_ascii=False, separators=(',', ':')) + '\n')
                done[0] += 1
                if done[0] % 500 == 0:
                    out.flush()
                    print(f'{done[0]:,} texts read, {done[1]} not read', flush=True)
        with ThreadPoolExecutor(WORKERS) as ex:
            list(ex.map(one, todo))
    print(f'done: {done[0]:,} texts read, {done[1]} not read', flush=True)


# words that say nothing about which bill is meant
COMMON = set("""act acts bill bills resolution joint amend amends amended amendment amendments title code united states other purposes
purpose provide provides providing require requires establish extend certain national federal american america americans
secretary department section congress house senate improve improvement reform protection protect program programs under this
that with from their which would shall more make making support better first second public service services relating respect
through into have been year fiscal authorize authorization reauthorization appropriations internal revenue 1986 health care
prohibit direct increase security veterans legislation committee introduced representative senator including include""".split())
OTHER_CONGRESS = re.compile(r'\b(\d{2,3})(?:st|nd|rd|th)\s+Cong', re.I)


def norm(s):
    return WS.sub(' ', re.sub(r'[^a-z0-9 ]+', ' ', re.sub(r"['\u2019]", '', s.lower()))).strip()


def title_forms(titles):
    """What to look for: each short title without its year ('newborn act'), and each title's telling words."""
    names, words = set(), []
    for t in titles:
        x = re.sub(r'^(?:the|a|an) ', '', re.sub(r' (?:of )?(?:19|20)\d\d$', '', norm(t)))
        if not x:
            continue
        if x.endswith(' act') and len(x) > 6:
            names.add(x)
        w = {y for y in x.split() if len(y) >= 4 and y not in COMMON}
        if w:
            words.append(w)
    return names, words


def says_title(c, forms, ctx):
    """True when one of the places names the bill by its own title as well as its number: the short title itself, or at
    least three of its telling words (two when it has only two). A place that cites another Congress doesn't count."""
    names, words = forms
    for w in ctx:
        if any(int(x) != c for x in OTHER_CONGRESS.findall(w)):
            continue
        n = f' {norm(w)} '
        if any(f' {x} ' in n for x in names):
            return True
        have = set(n.split())
        if any(len(x) >= 2 and len(x & have) >= min(3, len(x)) for x in words):
            return True
    return False


# ------------------------------------------------------------------ which cover numbers count
FY = re.compile(r'fiscal years? (?:ending september 30, )?(20\d\d)', re.I)
FY_OTHER = re.compile(r'appropriations act, (20\d\d)', re.I)
AGENCY = set("""agriculture rural food drug commerce justice science judiciary defense military construction veterans energy
water homeland interior environment labor education legislative branch foreign operations export transportation treasury
housing financial columbia""".split())


def cover_ok(bill, row_):
    """Whether a cover number really is this bill. bill: {'type', 'n', 'own': its titles in one string}."""
    title, comm, own = row_[1].lower(), row_[3].lower(), bill['own'].lower()
    if windows(title, bill['type'], bill['n']):
        return True                    # the hearing's title gives the number itself
    # Ways and Means numbered its Human Resources hearings "Serial No. 113-HR2": not H.R. 2
    if bill['type'] == 'hr' and int(bill['n']) <= 30 and 'ways and means' in comm:
        return False
    # GPO's cover reading slips most on the printed appropriations volumes, which name the year's spending bills: a digit
    # read wrong lands on an unrelated bill (S. 2836, a heritage area, for the D.C. bill S. 2826). Such a cover counts
    # only for a spending bill of the same year and agency.
    if 'committee on appropriations' in comm or re.search(r'appropriations (?:for|,)', title) and 'authorization' not in title and 'to authorize' not in title:
        if 'appropriation' not in own:
            return False
        a, b = set(FY.findall(title)), set(FY.findall(own)) | set(FY_OTHER.findall(own))
        if a and b and not a & b:
            return False
        x, y = AGENCY & set(norm(title).split()), AGENCY & set(norm(own).split())
        if x and y and not x & y:
            return False
    return True


def committee_label(h):
    """'House Committee on Natural Resources, Subcommittee on Indian and Insular Affairs' (several joined by '; ')."""
    ch = {'H': 'House', 'S': 'Senate', 'J': 'Joint'}
    out = []
    for c, name, sub in h.get('cm') or []:
        lab = name if name.startswith(('Joint', 'Special', 'Select')) or not ch.get(c) else f'{ch[c]} {name}'
        out.append(lab + (f', {sub}' if sub else ''))
    return '; '.join(out)


BREAK = re.compile(r'\b([A-Za-z]+)- ([A-Za-z]+)\b')


def mend(title, words=None):
    """Join words the printed cover broke at a line end ("REHABILI- TATION" -> "REHABILITATION"). The joined word is
    used when it appears whole in some hearing title (words); otherwise the hyphen stays ("AFRICAN- AMERICAN" ->
    "AFRICAN-AMERICAN")."""
    def join(m):
        w = m.group(1) + m.group(2)
        return w if words is not None and w.upper() in words else f'{m.group(1)}-{m.group(2)}'
    return BREAK.sub(join, title)


def vocabulary(recs):
    return {w for h in recs for w in re.findall(r'[A-Z]+', h['t'].upper())}


def row(h, words=None):
    """A hearing as the bill page shows it: [package, title, first day held, committees, pages, last day if another]."""
    t = mend(h['t'], words)
    t = t if len(t) <= 400 else t[:399].rsplit(' ', 1)[0] + '\u2026'
    d = h['d'] or ['']
    return [h['id'], t, d[0], committee_label(h), h.get('pg') or 0] + ([d[-1]] if d[-1] != d[0] else [])


def by_bill(path=CACHE):
    """{'118-hr-21': {'on': [rows], 'in': [rows]}}: 'on' = named on the cover (the hearing or markup was on the bill),
    'in' = named only in the printed text. Bills of every Congress the hearings name; the caller keeps the ones it has.
    Nomination hearings are left out of 'in' (they name bills only in passing)."""
    out = collections.defaultdict(lambda: {'on': [], 'in': []})
    if not os.path.exists(path):
        return {}
    recs = list(load_cache().values())
    words = vocabulary(recs)
    for h in recs:
        cover = {(c, t, n) for c, t, n, x in h['b'] if x == 'C'}
        for c, t, n, x in h['b']:
            key = f'{c}-{t}-{n}'
            if (c, t, n) in cover:
                if x == 'C':
                    out[key]['on'].append(row(h, words))
            elif not h.get('nom'):
                out[key]['in'].append(row(h, words))
    for v in out.values():
        for k in ('on', 'in'):
            v[k].sort(key=lambda r: (r[2], r[0]))
    return dict(out)


def check():
    recs = load_cache()
    by_c = collections.Counter(r['c'] for r in recs.values())
    cov = collections.Counter(r['c'] for r in recs.values() if any(b[3] == 'C' for b in r['b']))
    print('hearings by Congress (with a bill on the cover):', {c: f'{by_c[c]} ({cov[c]})' for c in sorted(by_c)})
    B = by_bill()
    print(f'{len(B):,} bills named; {sum(1 for v in B.values() if v["on"]):,} on a cover')
    for k in ['118-hr-1246', '118-hr-209', '118-hr-21']:
        print(k, json.dumps(B.get(k), ensure_ascii=False)[:600])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--mentions', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.fetch:
        fetch()
    if a.mentions:
        fetch_mentions()
    if a.check:
        check()
