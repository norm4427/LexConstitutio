"""Federal agency decisions for the site (#/code/agency): GAO decisions from GovInfo, and a directory of the other agencies.

Storyboard: ADMINISTRATIVE LAW EXPANSION, "Higher effort" item 2 (federal administrative adjudications). The first
collection is the one the cloud session could reach: Comptroller General decisions in GovInfo's GAOREPORTS collection
(Government Accountability Office; U.S. government works, public domain). GovInfo holds about 4,000 of them, released
1995 to 2008: bid protests, appropriations-law opinions and civilian pay and travel claims. It is a selection, not GAO's
complete output; GAO's own site (www.gao.gov) has the rest and everything since 2008. Also listed: GovInfo's scans of
the printed "Decisions of the Comptroller General" volumes (GOVPUB, SuDocs GA 1.5), which hold the decisions GAO chose to
publish as precedent.

The other agencies the storyboard names (NLRB, SEC, FTC, BIA/EOIR, HHS DAB, FCC, MSPB, EPA EAB, FLRA, OSHRC, SSA, PTAB)
are listed with their official decision pages and the host a future build needs, as link-only records.

Sources (all on www.govinfo.gov, no key):
    sitemap/GAOREPORTS_<year>_sitemap.xml   package list per year (only B-numbered packages are decisions)
    metadata/pkg/<package>/mods.xml         title, date, digest (abstract), document class
    content/pkg/<package>/html/<package>.htm  the decision's text (plain text in <pre>)
    sitemap/GOVPUB_<year>_sitemap.xml + metadata/pkg/<GOVPUB package>/mods.xml   printed volumes (SuDocs GA 1.5)
Cache: data/raw/agency/gao/{sitemap,mods,html}/, data/raw/agency/govpub/. Fetched once; a decision never changes.

Output, data/raw/agency/out/, uploaded gzip-encoded to r2:statutes/agency/ and read by docs/app-agency.js:
    index.js        window.AG_INDEX = {built, gao: {first, last, total, years: {year: [n, sustained, denied, dismissed]},
                    types: {...}, outcomes: {...}, agencies: [[id, name, n]], volumes: [[vol, years, pdf, details]]},
                    directory: [...]}
    gao/<year>.js   window.AG_GAO[year] = [[package, [B-numbers], party, date, type, outcome, [agency ids], digest,
                    [cited GAO decisions in this set, by first B-number], [FAR sections], redacted, [Comp. Gen. citations], has text]]
                    (has text 0: GovInfo serves only the PDF; about 30 of the 1995-96 packages)
    gao/bnum.js     window.AG_BNUM = {B-number: [year, package]} (so any page can link a GAO citation)

    python scripts/build_agency_decisions.py               # fetch what is missing, build, upload
    python scripts/build_agency_decisions.py --no-upload   # build only
    python scripts/build_agency_decisions.py --offline     # build from the cache only
"""
import argparse, datetime as dt, gzip, html, json, os, re, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency')
GAO = os.path.join(RAW, 'gao')
OUT, STAGE = os.path.join(RAW, 'out'), os.path.join(RAW, 'gz')
RCLONE = os.path.join(os.path.dirname(ROOT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
GI = 'https://www.govinfo.gov/'
UA = {'User-Agent': 'LexConstitutio-build/1.0'}
YEARS = range(1989, 2009)   # GAOREPORTS sitemaps run 1989-2008

TYPES = {'protest': 'Bid protest', 'recon': 'Request for reconsideration (bid protest)', 'approp': 'Appropriations law',
         'claim': 'Pay, travel and other claims', 'other': 'Other decision or letter'}
OUTCOMES = {'sustained': 'Sustained', 'denied': 'Denied', 'dismissed': 'Dismissed', 'mixed': 'Mixed result',
            'affirmed': 'Prior decision affirmed', 'modified': 'Prior decision modified', 'reversed': 'Prior decision reversed',
            'costs': 'Protest costs recommended'}

# The other adjudicating agencies in the storyboard's order: what they decide, where the official decisions are, and the
# hosts a build would need. 'state' is what the site has: 'link' = link only (not collected yet).
DIRECTORY = [
    ['nlrb', 'National Labor Relations Board', 'Unfair labor practice and representation cases (Board decisions, ALJ decisions)',
     'https://www.nlrb.gov/cases-decisions/decisions/board-decisions', 'www.nlrb.gov, apps.nlrb.gov', 'link'],
    ['sec', 'Securities and Exchange Commission', 'Commission opinions and ALJ initial decisions in administrative proceedings',
     'https://www.sec.gov/litigation/opinions', 'www.sec.gov (asks automated clients to declare a contact in the User-Agent)', 'link'],
    ['ftc', 'Federal Trade Commission', 'Commission opinions and final orders in adjudicative proceedings',
     'https://www.ftc.gov/legal-library/browse/cases-proceedings', 'www.ftc.gov', 'link'],
    ['eoir', 'Board of Immigration Appeals (EOIR)', 'Precedent decisions (I&N Dec.) and Attorney General decisions',
     'https://www.justice.gov/eoir/ag-bia-decisions', 'www.justice.gov (has refused automated access before)', 'link'],
    ['dab', 'HHS Departmental Appeals Board', 'Board and ALJ decisions (Medicare, grants, civil money penalties)',
     'https://www.hhs.gov/about/agencies/dab/decisions/index.html', 'www.hhs.gov', 'link'],
    ['fcc', 'Federal Communications Commission', 'Commission orders and Bureau decisions (EDOCS)',
     'https://www.fcc.gov/edocs', 'www.fcc.gov, docs.fcc.gov', 'link'],
    ['mspb', 'Merit Systems Protection Board', 'Precedential and nonprecedential Board decisions',
     'https://www.mspb.gov/decisions/decisions.htm', 'www.mspb.gov', 'link'],
    ['eab', 'EPA Environmental Appeals Board', 'Published and unpublished Board decisions (E.A.D.)',
     'https://yosemite.epa.gov/oa/eab_web_docket.nsf', 'yosemite.epa.gov', 'link'],
    ['flra', 'Federal Labor Relations Authority', 'Authority decisions (F.L.R.A.), ALJ and Federal Service Impasses Panel',
     'https://www.flra.gov/decisions', 'www.flra.gov', 'link'],
    ['oshrc', 'Occupational Safety and Health Review Commission', 'Commission and ALJ decisions',
     'https://www.oshrc.gov/decisions/', 'www.oshrc.gov', 'link'],
    ['ssa', 'Social Security Administration', 'Social Security Rulings and Acquiescence Rulings',
     'https://www.ssa.gov/OP_Home/rulings/', 'www.ssa.gov', 'link'],
    ['ptab', 'Patent Trial and Appeal Board (USPTO)', 'Precedential and informative decisions; trial decisions (API)',
     'https://www.uspto.gov/patents/ptab/precedential-informative-decisions', 'www.uspto.gov, developer.uspto.gov / data.uspto.gov', 'link'],
    ['gao', 'Government Accountability Office', 'Bid protest and appropriations-law decisions of the Comptroller General',
     'https://www.gao.gov/legal', 'www.gao.gov (decisions since 2008)', 'partial'],
]

# agency names as counsel lines give them -> short id; the label is the first name in the tuple
AGENCY_PATTERNS = [
    ('army', 'Department of the Army', r'Department of the Army|\bArmy Corps of Engineers|U\.\s?S\. Army|Army Materiel Command|Army\b'),
    ('navy', 'Department of the Navy', r'Department of the Navy|Naval\b|\bNavy\b|Marine Corps'),
    ('af', 'Department of the Air Force', r'Air Force'),
    ('dla', 'Defense Logistics Agency', r'Defense Logistics Agency'),
    ('dod', 'Department of Defense (other)', r'Department of Defense|Defense (?:Information Systems|Contract|Finance|Commissary|Intelligence|Threat)[A-Za-z ]*Agency|Missile Defense|TRICARE|Defense Health'),
    ('va', 'Department of Veterans Affairs', r'Veterans Affairs'),
    ('gsa', 'General Services Administration', r'General Services Administration'),
    ('nasa', 'NASA', r'National Aeronautics and Space Administration|\bNASA\b'),
    ('hhs', 'Department of Health and Human Services', r'Health and Human Services|National Institutes of Health|Centers for (?:Disease|Medicare)|Food and Drug Administration|Indian Health Service'),
    ('dhs', 'Department of Homeland Security', r'Homeland Security|Coast Guard|Customs and Border|Transportation Security|Federal Emergency Management|Immigration and Customs'),
    ('doj', 'Department of Justice', r'Department of Justice|Bureau of Prisons|Federal Bureau of Investigation|Drug Enforcement|Marshals Service|Immigration and Naturalization'),
    ('doe', 'Department of Energy', r'Department of Energy'),
    ('dot', 'Department of Transportation', r'Department of Transportation|Federal Aviation Administration|Federal Highway|Maritime Administration'),
    ('interior', 'Department of the Interior', r'Department of the Interior|Bureau of (?:Land Management|Reclamation|Indian Affairs)|National Park Service|Fish and Wildlife|Geological Survey'),
    ('usda', 'Department of Agriculture', r'Department of Agriculture|Forest Service|Agricultural|Natural Resources Conservation'),
    ('commerce', 'Department of Commerce', r'Department of Commerce|Census Bureau|Bureau of the Census|National Oceanic|Patent and Trademark|National Institute of Standards'),
    ('treasury', 'Department of the Treasury', r'Department of the Treasury|Internal Revenue Service|Bureau of Engraving|U\.\s?S\. Mint|Financial Management Service'),
    ('state', 'Department of State', r'Department of State'),
    ('labor', 'Department of Labor', r'Department of Labor|Occupational Safety and Health Administration|Job Corps'),
    ('hud', 'Department of Housing and Urban Development', r'Housing and Urban Development'),
    ('ed', 'Department of Education', r'Department of Education'),
    ('epa', 'Environmental Protection Agency', r'Environmental Protection Agency'),
    ('sba', 'Small Business Administration', r'Small Business Administration'),
    ('usps', 'U.S. Postal Service', r'Postal Service'),
    ('gpo', 'Government Printing Office', r'Government Printing Office'),
    ('ssa', 'Social Security Administration', r'Social Security Administration'),
    ('opm', 'Office of Personnel Management', r'Office of Personnel Management'),
]
AGENCY_NAME = {a: n for a, n, _ in AGENCY_PATTERNS}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        time.sleep(5 * (i + 1))


def cached(path, url):
    if os.path.exists(path) and os.path.getsize(path) > 200:
        with open(path, 'rb') as f:
            return f.read()
    data = get(url)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return data


# ------------------------------------------------------------------ parsing (pure functions, tested)
def mods_fields(xml):
    """title, issue date, digest and document class from a GovInfo MODS record."""
    t = lambda pat: (lambda m: html.unescape(m.group(1)).strip() if m else '')(re.search(pat, xml, re.S))
    return {'title': ' '.join(t(r'<titleInfo>\s*<title>(.*?)</title>').split()),
            'date': t(r'<dateIssued[^>]*>([^<]*)'),
            'digest': ' '.join(t(r'<abstract>(.*?)</abstract>').split()),
            'cls': t(r'<docClass>([^<]*)'),
            'sudocs': t(r'authority="sudocs">([^<]*)')}


def page_text(raw):
    """The decision's text: GovInfo serves it in one <pre>."""
    s = raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw
    m = re.search(r'<pre>(.*)</pre>', s, re.S)
    return html.unescape(m.group(1) if m else re.sub(r'<[^>]+>', ' ', s)).replace('\r', '')


def bnumbers(s):
    """B-numbers as written in a File line or title ('B-297215.2') -> ['B-297215.2', ...]."""
    return list(dict.fromkeys(re.findall(r'\bB-\d{6}(?:\.\d+)?', s)))


def party(text, title):
    m = re.search(r'Matter of:\s*(.+?)\s*\n\s*\n', text, re.S)
    if m:
        return ' '.join(m.group(1).split())
    # the title is "B-123456; B-123456.2, Party Name, Month D, YYYY"
    t = re.sub(r'^(?:B-\d+(?:\.\d+)?[;,]?\s*)+', '', title)
    return re.sub(r',\s*[A-Z][a-z]+\.? \d{1,2},? \d{4}\s*$', '', t).strip(' ,')


def section(text, name):
    m = re.search(r'\n\s*' + name + r'\s*\n(.*?)(?=\n\s*(?:DECISION|DIGEST)\s*\n|\Z)', text, re.S)
    return m.group(1) if m else ''


def decision_type(text, digest):
    body = section(text, 'DECISION')[:3000] or text[:4000]
    d = (digest + ' ' + body).lower()
    if re.search(r'\bprotest', d):
        if re.search(r'request(?:s|ed)? (?:for )?(?:that we )?reconsider|reconsideration', d[:1500]):
            return 'recon'
        return 'protest'
    if re.search(r'appropriation|antideficiency|purpose statute|obligat(?:e|ion)|augment|miscellaneous receipts|bona fide needs', d):
        return 'approp'
    if re.search(r'\bclaim|travel|relocation|per diem|reimburs|overpayment|waiver|salary|\bpay\b|annual leave|transferred employee', d):
        return 'claim'
    return 'other'


VERB = {'deny': 'denied', 'denied': 'denied', 'sustain': 'sustained', 'sustained': 'sustained',
        'dismiss': 'dismissed', 'dismissed': 'dismissed', 'affirm': 'affirmed', 'affirmed': 'affirmed',
        'modify': 'modified', 'modified': 'modified', 'reverse': 'reversed', 'reversed': 'reversed'}


def outcome(text, kind):
    """What GAO did, from its own words ('We deny the protest', 'The protest is sustained', 'denied in part and dismissed
    in part'). Only for protests and reconsideration requests; '' when the text doesn't say it plainly."""
    if kind not in ('protest', 'recon'):
        return ''
    body = section(text, 'DECISION') or text
    found = []
    pats = [r'\b[Ww]e (deny|sustain|dismiss|affirm|modify|reverse)\b[^.]{0,80}?\b(?:protests?|requests?|decision|it|them)',
            r'\b(?:protests?|requests?)(?: [^.]{0,40})? (?:is|are) (?:therefore |accordingly |hereby )?(denied|sustained|dismissed)',
            r'\b(denied|sustained|dismissed) in part']
    for p in pats:
        for m in re.finditer(p, body):
            found.append((m.start(), VERB[m.group(1).lower()]))
    if not found:
        # a decision on a request for protest costs ('We recommend that the agency reimburse ... its protest costs')
        return 'costs' if re.search(r'recommend[^.]{0,80}\breimburse', body) else ''
    kinds = list(dict.fromkeys(v for _, v in sorted(found)))
    if kind == 'recon':
        for k in ('reversed', 'modified', 'affirmed'):
            if k in kinds:
                return k
        return 'denied' if 'denied' in kinds else kinds[0]
    if re.search(r'\b(?:denied|sustained|dismissed) in part\b', body):
        return 'mixed'
    main = [k for k in kinds if k in ('sustained', 'denied', 'dismissed')]
    if not main:
        return ''
    # a sustained protest is what matters even if a side ground was dismissed
    if 'sustained' in main and len(main) > 1:
        return 'mixed'
    return main[0]


def agencies(text):
    """The contracting agencies, from the counsel lines ('..., Department of the Army, for the agency.')."""
    head = section(text, 'DIGEST')
    pre = text.split('DIGEST')[0] if 'DIGEST' in text else text[:3000]
    lines = ' '.join(m.group(0) for m in re.finditer(r'[^.]*?(?:Esq\.,|\.)[^.]*?for the agenc(?:y|ies)', ' '.join(pre.split())))
    if not lines:
        body = ' '.join(section(text, 'DECISION')[:1200].split())
        m = re.search(r'issued by (?:the )?(.{5,120}?)(?:,|\(| for | to )', body)
        lines = m.group(1) if m else ''
    out = []
    for a, _, pat in AGENCY_PATTERNS:
        if re.search(pat, lines):
            out.append(a)
    # 'Army' also matches inside 'Army Corps' etc.; drop the generic DoD bucket when a service is named
    if 'dod' in out and any(x in out for x in ('army', 'navy', 'af', 'dla')):
        out.remove('dod')
    return out[:3]


def far_sections(text):
    """FAR citations ('FAR § 15.404-1(a)', 'FAR 52.212-2') -> ['15.404-1', '52.212-2'] (48 C.F.R. chapter 1)."""
    s = ' '.join(text.split())
    return sorted(set(re.findall(r'\bFAR\s*(?:§§?|secs?\.|sections?|subpart|part)?\s*(\d{1,2}\.\d{3,4}(?:-\d+)?)', s)),
                  key=lambda x: [int(p) for p in re.split(r'[.-]', x)])


def compgen(text):
    s = ' '.join(text.split())
    return list(dict.fromkeys(re.findall(r'\b\d{1,2} Comp\. Gen\. \d{1,4}', s)))


def parse_decision(pkg, mods_xml, page):
    m = mods_fields(mods_xml)
    text = page_text(page) if page else ''
    file_line = re.search(r'(?:File|BNUMBER):\s*([^\n]+)', text)
    bn = bnumbers(file_line.group(1) if file_line else '') or bnumbers(m['title']) or [re.sub(r'^(B-\d+)-(\d+)$', r'\1.\2', pkg.replace('GAOREPORTS-', ''))]
    kind = decision_type(text, m['digest'])
    cites = [b for b in bnumbers(text) if b.split('.')[0] not in {x.split('.')[0] for x in bn}]
    return {
        'pkg': pkg, 'bn': bn, 'party': party(text, m['title']) or m['title'], 'date': m['date'][:10],
        'type': kind, 'outcome': outcome(text, kind), 'agencies': agencies(text) if text else [],
        'digest': m['digest'] or ' '.join(section(text, 'DIGEST').split())[:1200],
        'cites': cites, 'far': far_sections(text), 'redacted': bool(re.search(r'Protective\s+Order', text[:2500])),
        'cg': compgen(text), 'title': m['title'], 'cls': m['cls'], 'html': bool(text.strip()),
    }


# ------------------------------------------------------------------ fetch
def gao_packages(offline=False):
    pk = []
    for y in YEARS:
        p = os.path.join(GAO, 'sitemap', f'{y}.xml')
        if offline and not os.path.exists(p):
            continue
        xml = cached(p, f'{GI}sitemap/GAOREPORTS_{y}_sitemap.xml').decode('utf-8', 'replace')
        pk += re.findall(r'details/(GAOREPORTS-B-[^<\s]+)', xml)
    return sorted(set(pk))


def fetch_gao(pkgs, offline=False):
    def one(p):
        mp, hp = os.path.join(GAO, 'mods', p + '.xml'), os.path.join(GAO, 'html', p + '.htm')
        if offline:
            r = lambda x: open(x, 'rb').read() if os.path.exists(x) else b''
            return p, r(mp), r(hp)
        try:
            mods = cached(mp, f'{GI}metadata/pkg/{p}/mods.xml')
        except urllib.error.HTTPError:
            return p, b'', b''
        try:
            page = cached(hp, f'{GI}content/pkg/{p}/html/{p}.htm')
        except urllib.error.HTTPError:
            page = b''
        return p, mods, page
    with ThreadPoolExecutor(6) as ex:
        return list(ex.map(one, pkgs))


def cg_volumes(offline=False):
    """The printed Decisions of the Comptroller General (SuDocs GA 1.5) that GovInfo has scanned (GOVPUB)."""
    d = os.path.join(RAW, 'govpub')
    idx = os.path.join(d, 'index.xml')
    if offline and not os.path.exists(idx):
        return []
    sm = cached(idx, f'{GI}sitemap/GOVPUB_sitemap_index.xml').decode()
    pk = []
    for u in re.findall(r'<loc>([^<]+)</loc>', sm):
        y = re.search(r'GOVPUB_(\d+)_sitemap', u)
        if not y or not 1920 <= int(y.group(1)) <= 1999:
            continue
        p = os.path.join(d, 'sitemap', y.group(1) + '.xml')
        if offline and not os.path.exists(p):
            continue
        pk += re.findall(r'details/(GOVPUB-GA1?-[^<\s]+)', cached(p, u).decode('utf-8', 'replace'))
    vols = []
    for p in sorted(set(pk)):
        mp = os.path.join(d, 'mods', p + '.xml')
        if offline and not os.path.exists(mp):
            continue
        m = mods_fields(cached(mp, f'{GI}metadata/pkg/{p}/mods.xml').decode('utf-8', 'replace'))
        v = re.match(r'GA 1\.5:(\d+)$', m['sudocs'])
        if not v or 'Decisions of the Comptroller General' not in m['title']:
            continue
        yrs = re.search(r'(\w+ \d+, \d{4}) to (\w+ \d+, \d{4})', m['title'])
        vols.append([int(v.group(1)), f'{yrs.group(1)} to {yrs.group(2)}' if yrs else m['date'][:4],
                     f'{GI}content/pkg/{p}/pdf/{p}.pdf', f'{GI}app/details/{p}'])
    return sorted(vols)


# ------------------------------------------------------------------ build
def js(path, var, key, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'w', encoding='utf-8') as f:
        if key is None:
            f.write(f'window.{var}={body};')
        else:
            f.write(f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]={body};')


def build(records, volumes, out=OUT, built=None):
    recs = [r for r in records if r and r['date']]
    seen, uniq = set(), []
    for r in sorted(recs, key=lambda r: (r['date'], r['pkg'])):
        if r['pkg'] not in seen:
            seen.add(r['pkg'])
            uniq.append(r)
    bmap = {}
    for r in uniq:
        for b in r['bn']:
            bmap.setdefault(b, [int(r['date'][:4]), r['pkg']])
            bmap.setdefault(b.split('.')[0], [int(r['date'][:4]), r['pkg']])
    first_bn = {r['pkg']: r['bn'][0] for r in uniq}
    years, types, outs, agc = {}, {}, {}, {}
    by_year = {}
    for r in uniq:
        y = int(r['date'][:4])
        cited = list(dict.fromkeys(first_bn[bmap[c][1]] for c in r['cites'] if c in bmap and bmap[c][1] != r['pkg']))
        by_year.setdefault(y, []).append([r['pkg'], r['bn'], r['party'], r['date'], r['type'], r['outcome'], r['agencies'],
                                          r['digest'], cited, r['far'], 1 if r['redacted'] else 0, r['cg'], 1 if r['html'] else 0])
        c = years.setdefault(y, [0, 0, 0, 0])
        c[0] += 1
        for i, k in ((1, 'sustained'), (2, 'denied'), (3, 'dismissed')):
            c[i] += r['outcome'] == k
        types[r['type']] = types.get(r['type'], 0) + 1
        if r['outcome']:
            outs[r['outcome']] = outs.get(r['outcome'], 0) + 1
        for a in r['agencies']:
            agc[a] = agc.get(a, 0) + 1
    for y, rows in by_year.items():
        js(os.path.join(out, 'gao', f'{y}.js'), 'AG_GAO', y, rows)
    js(os.path.join(out, 'gao', 'bnum.js'), 'AG_BNUM', None, bmap)
    index = {
        'built': built or dt.date.today().isoformat(),
        'gao': {'first': min(by_year) if by_year else None, 'last': max(by_year) if by_year else None, 'total': len(uniq),
                'years': {str(y): years[y] for y in sorted(years)}, 'types': {k: [TYPES[k], types.get(k, 0)] for k in TYPES},
                'outcomes': {k: [OUTCOMES[k], outs.get(k, 0)] for k in OUTCOMES},
                'agencies': sorted([[a, AGENCY_NAME[a], n] for a, n in agc.items()], key=lambda x: -x[2]),
                'volumes': volumes},
        'directory': DIRECTORY,
    }
    js(os.path.join(out, 'index.js'), 'AG_INDEX', None, index)
    return index


def upload(out=OUT, stage=STAGE, remote='r2:statutes/agency/'):
    n = 0
    for d, _, names in os.walk(out):
        for fn in names:
            a = os.path.join(d, fn)
            b = os.path.join(stage, os.path.relpath(a, out))
            with open(a, 'rb') as f:
                data = gzip.compress(f.read(), 9, mtime=0)
            if os.path.exists(b):
                with open(b, 'rb') as f:
                    if f.read() == data:
                        continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            with open(b, 'wb') as f:
                f.write(data)
            n += 1
    print(f'{n} files changed', flush=True)
    subprocess.run([RCLONE, 'copy', stage, remote, '--include', '*.js', '--checksum', '--s3-no-check-bucket',
                    '--transfers', '16', '--checkers', '16',
                    '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--no-upload', action='store_true')
    ap.add_argument('--offline', action='store_true', help='build from the cache only')
    args = ap.parse_args()
    pkgs = gao_packages(args.offline)
    print(f'{len(pkgs)} GAO decision packages', flush=True)
    got = fetch_gao(pkgs, args.offline)
    recs, nomods, notext = [], 0, 0
    for p, mods, page in got:
        if not mods:
            nomods += 1
            continue
        if len(page) < 300:
            notext += 1
            page = b''
        recs.append(parse_decision(p, mods.decode('utf-8', 'replace'), page))
    vols = cg_volumes(args.offline)
    I = build(recs, vols)
    g = I['gao']
    print(f"{g['total']} decisions {g['first']}-{g['last']} ({nomods} without a record, {notext} without text); "
          f"{len(vols)} printed volumes", flush=True)
    print('types', {k: v[1] for k, v in g['types'].items()}, 'outcomes', {k: v[1] for k, v in g['outcomes'].items()}, flush=True)
    if not args.no_upload:
        upload()


if __name__ == '__main__':
    sys.exit(main())
