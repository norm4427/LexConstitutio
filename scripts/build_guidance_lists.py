"""Agencies' own guidance lists (#/code/guidance/lists): documents an agency lists on its website as guidance, many of them
never announced in the Federal Register, which is where scripts/build_guidance.py looks. Titles, dates, offices and links only;
the documents stay on the agency's site.

Sources (federal government works, public domain; each allows it in robots.txt; no key):
    epa    www.epa.gov/guidance              Environmental Protection Agency, one CSV file for each program office
    fda    www.fda.gov, guidance search      Food and Drug Administration, the list behind its guidance search, one JSON file
    nlrb   www.nlrb.gov/guidance             National Labor Relations Board, General Counsel memos, paged
    hud    www.hud.gov/hudclips              Housing and Urban Development, notices and mortgagee letters by office and years
    eeoc   www.eeoc.gov/eeoc-guidance        Equal Employment Opportunity Commission, one table
Justice, Labor, the IRS, Health and Human Services, Education, Transportation, the FDIC and the Federal Trade Commission turn
this script away (403, checked Dec 29, 2026), so they are left out.
A 401, 403 or 429 stops that agency, and what was published for it before stays.

Pages are cached in data/raw/guidance-lists/<agency>/. Output (docs/data/guidance-lists/):
    index.js        window.GL_INDEX = {agency: {name, list, n, checked, says, offices: [[name, count]], kinds: [[name, count]]}}
                    `says` is the agency's own sentence about the force of its guidance, checked to be on its page
    <agency>.js     window.GL_ROWS[agency] = [[title, address, office, date, kind, number, topics, status]], newest first, undated last
                    (an address starting with "~" is on the agency's own site; several offices are joined by "; ";
                    status: "d" draft, "w" the list says it was withdrawn, rescinded or superseded)
    refs.js         window.GL_REFS = {"c:40:85": {agency: [row, ...]}, "u:42:7401": ...}: rows whose title, topics or description
                    name a CFR part or Code section
    <agency>-<k>.js window.GL_NOTES["agency-k"] = {row: the agency's description}, for rows k*400 to k*400+399

    python scripts/build_guidance_lists.py                 # fetch and build every agency (about ten minutes)
    python scripts/build_guidance_lists.py --only epa,eeoc # some of them
    python scripts/build_guidance_lists.py --offline       # build from the cached pages
Tests: python -m unittest tests.test_guidance_lists
"""
import argparse, collections, concurrent.futures, csv, datetime as dt, html, io, json, os, re, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'guidance-lists')
OUT = os.path.join(ROOT, 'docs', 'data', 'guidance-lists')
UA = {'User-Agent': 'LexConstitutio-build/1.0'}
STEP = 400
AGENCIES = {
    'epa': ('Environmental Protection Agency', 'https://www.epa.gov', '/guidance/guidance-documents-managed-program-offices',
            "EPA's guidance documents generally lack the force and effect of law."),
    'fda': ('Food and Drug Administration', 'https://www.fda.gov', '/regulatory-information/search-fda-guidance-documents', ''),
    'nlrb': ('National Labor Relations Board', 'https://www.nlrb.gov', '/guidance/memos-research', ''),
    'hud': ('Department of Housing and Urban Development', 'https://www.hud.gov', '/guidance',
            'Guidance documents, except when based on statutory or regulatory authority or law, do not have the force and effect of law and are not meant to bind the public in any way.'),
    'eeoc': ('Equal Employment Opportunity Commission', 'https://www.eeoc.gov', '/eeoc-guidance', ''),
}
EPA_OFFICES = [('administrator', 'Research and Development'), ('air-and-radiation', 'Air and Radiation'),
               ('chemical-safety-and-pollution-prevention-ocspp', 'Chemical Safety and Pollution Prevention'),
               ('enforcement-and-compliance-assurance-oeca', 'Enforcement and Compliance Assurance'), ('general-counsel-ogc', 'General Counsel'),
               ('international-and-tribal-affairs-oita', 'International and Tribal Affairs'),
               ('land-and-emergency-management-olem', 'Land and Emergency Management'), ('water', 'Water')]
# not its Operations-Management memos: mostly vacancies, conferences and forms
NLRB = [('general-counsel-memos', 'Office of the General Counsel', 'General Counsel memo')]
HUD = [('letters/mortgagee', 'Office of Housing', 'Mortgagee letter'), ('notices/hsg', 'Office of Housing', 'Housing notice'),
       ('notices/pih', 'Office of Public and Indian Housing', 'Public and Indian Housing notice'),
       ('notices/cpd', 'Office of Community Planning and Development', 'Community planning notice')]
MONTHS = {m: i + 1 for i, m in enumerate('january february march april may june july august september october november december'.split())}


class Closed(Exception):
    pass


def text(s):
    """Markup to plain text on one line."""
    s = html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', s or '')))
    s = re.sub(r'</?(?:a|b|br|em|i|p|span|strong|u)\b[^>]*(?:>|$)', ' ', s)          # markup typed into a title
    return re.sub(r'\s+([,.;:)])', r'\1', re.sub(r'\s+', ' ', re.sub('[\u200b\ufeff]', '', s))).strip()


def iso(s):
    """'10/25/2004', 'October 1, 2026', '2021-01-15', '2013' -> ISO, as much of it as is given; '' when it isn't a real date."""
    s = (s or '').strip()
    y = m = d = 0
    if g := re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', s):
        m, d, y = map(int, g.groups())
    elif g := re.fullmatch(r'(\d{4})(?:-(\d\d))?(?:-(\d\d))?', s):
        y, m, d = (int(x or 0) for x in g.groups())
    elif (g := re.fullmatch(r'([A-Za-z]+) (\d{1,2}), (\d{4})', s)) and g[1].lower() in MONTHS:
        m, d, y = MONTHS[g[1].lower()], int(g[2]), int(g[3])
    if not 1900 <= y <= dt.date.today().year:
        return ''
    if m and d:
        try:
            v = dt.date(y, m, d)
        except ValueError:
            return ''
        return v.isoformat() if v <= dt.date.today() else ''
    return f'{y}-{m:02d}' if 1 <= m <= 12 else str(y)


def get(url, tries=4):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return r.read().decode('utf-8-sig', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                raise Closed(f'{url}: {e.code}')
            err = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
        time.sleep(5 * (t + 1))
    raise err


def cached(key, name, url, offline, wait):
    p = os.path.join(RAW, key, name)
    if os.path.exists(p) and (offline or time.time() - os.path.getmtime(p) < 5 * 86400):
        return open(p, encoding='utf-8').read()
    if offline:
        raise FileNotFoundError(p)
    s = get(url)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s)
    time.sleep(wait)
    return s


def parse_fda(s):
    rows = []
    for r in json.loads(s):
        a = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', r['title'], re.S)
        if a:
            office = '; '.join(dict.fromkeys(text(x) for x in re.split(r'<br\s*/?>', r['field_issuing_office_taxonomy']) if text(x)))
            topics = '; '.join(dict.fromkeys(x for x in (text(r['field_regulated_product_field']), text(r['topics-product'])) if x))
            rows.append([text(a[2]), html.unescape(a[1]).strip(), office, iso(text(r['field_issue_datetime'])), text(r['field_communication_type']),
                         text(r['field_docket_number']), topics, '', 'd' if r['field_final_guidance_1'] == 'Draft' else ''])
    return rows


def parse_nlrb(s, office, kind):
    rows = []
    for tr in re.findall(r'<tr>(.*?)</tr>', s, re.S):
        c = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        a = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', c[1], re.S) if len(c) == 3 else None
        if a:
            rows.append([text(c[1]), html.unescape(a[1]).strip(), office, iso(text(c[2])), kind, text(c[0]), '', ''])
    return rows


def parse_hud(s, office, kind):
    """Rows of number, linked title and sometimes a status; the number gives the year."""
    rows = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        c = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        n = re.match(r'((?:19|20)?\d\d)-\d+', text(c[0])) if len(c) in (2, 3) else None
        a = re.search(r'<a [^>]*href="([^"]+)"[^>]*>', c[1]) if n else None
        if a:
            y = int(n[1]) if len(n[1]) == 4 else int(n[1]) + (1900 if int(n[1]) > 50 else 2000)
            gone = 'w' if len(c) == 3 and re.search(r'(rescinded|superseded|withdrawn)(?! in part)', text(c[2]), re.I) else ''
            rows.append([re.sub(r'^SUBJECT:\s*', '', text(c[1])), html.unescape(a[1]).strip(), office, iso(str(y)), kind, text(c[0]), '', '', gone])
    return rows


def parse_eeoc(s):
    rows = []
    for tr in re.findall(r'<tr class="text-top">(.*?)</tr>', s, re.S):
        c = re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', tr, re.S)
        a = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', c[1], re.S) if len(c) == 6 else None
        if a:
            laws = '; '.join(text(x) for x in re.split(r'<br\s*/?>', c[4]) if text(x))
            rows.append([text(c[1]), html.unescape(a[1]).strip(), '', iso(text(c[0])), '', '', '; '.join(x for x in (laws, text(c[5])) if x), text(c[2])])
    return rows


def parse_epa(s, office):
    r = list(csv.reader(io.StringIO(s)))
    if len(r[0]) != 7 or r[0][6] != 'URL':
        raise ValueError(f'EPA {office}: unexpected columns {r[0]}')
    rows = []
    for x in r[1:]:
        if len(x) == 7 and x[0].strip() and x[6].strip().startswith('http'):
            title = re.sub(r'(\s*\((pdf|docx?|xlsx?|\d+ pp?,[^()]*|[\d.,]+ [KM]B?)\))+\s*\*?$', '', text(x[0]), flags=re.I)
            d = iso(x[1].strip()[:-3] if x[1].strip().endswith('-00') else x[1])
            rows.append([title, x[6].strip(), office, d[:4] if d.endswith('-01-01') else d, '', text(x[3]), text(x[4]), text(x[5])])
    return rows


def collect(key, offline):
    site = AGENCIES[key][1]
    if key == 'eeoc':
        s = cached(key, '0.html', site + AGENCIES[key][2], offline, 1)
        return parse_eeoc(s), s
    if key == 'fda':
        return parse_fda(cached(key, 'list.json', site + '/files/api/datatables/static/search-for-guidance.json', offline, 2)), ''
    rows = []
    if key == 'nlrb':
        for path, office, kind in NLRB:
            url = f'{site}/guidance/memos-research/{path}'
            first = cached(key, path + '-0.html', url, offline, 2)
            last = max(int(x) for x in re.findall(r'href="\?page=(\d+)"', first))
            for p in range(last + 1):
                rows += parse_nlrb(cached(key, f'{path}-{p}.html', f'{url}?page={p}', offline, 2), office, kind)
        return rows, first
    if key == 'hud':
        for path, office, kind in HUD:
            first = cached(key, path.replace('/', '-') + '.html', f'{site}/hudclips/{path}', offline, 2)
            rows += parse_hud(first, office, kind)
            for old in sorted(set(re.findall(r'href="(?:https://www\.hud\.gov)?/hudclips/(%s-\d{4}-\d{4})"' % path, first))):
                rows += parse_hud(cached(key, old.replace('/', '-') + '.html', f'{site}/hudclips/{old}', offline, 2), office, kind)
        return rows, cached(key, 'front.html', site + '/guidance', offline, 2)
    rows = []
    for slug, office in EPA_OFFICES:
        page = cached(key, slug + '.html', f'https://www.epa.gov/guidance/guidance-documents-managed-office-{slug}', offline, 2)
        path = re.search(r'href="([^"]+\.csv)"', page)[1]
        rows += parse_epa(cached(key, slug + '.csv', path if path.startswith('http') else 'https://www.epa.gov' + path, offline, 2), office)
    return rows, page


GONE = re.compile(r'[\[(][^\])]*\b(rescinded|superseded|withdrawn|expired|no longer (active|in effect))\b(?! in part)[^\])]*[\])]', re.I)
CFR = re.compile(r'\b(\d{1,2})\s*C\.?\s?F\.?\s?R\.?\s*(?:Parts?|§+|Sections?|Sec\.?)?\s*(\d{1,4})\b', re.I)
USC = re.compile(r'\b(\d{1,2})\s*U\.?\s?S\.?\s?C\.?\s*(?:§+|Sections?|Sec\.?)?\s*(\d{1,5}[a-z]{0,2}(?:-\d+[a-z]?)?)\b', re.I)


def refs_of(s):
    """The CFR parts and Code sections a text names, as keys."""
    return {f'c:{int(t)}:{int(p)}' for t, p in CFR.findall(s) if 1 <= int(t) <= 50} | {f'u:{int(t)}:{x.lower()}' for t, x in USC.findall(s) if 1 <= int(t) <= 54}


def tidy(rows, site):
    """One row for each address and title, newest first; rows without a link that opens are dropped."""
    seen, out = set(), []
    for r in rows:
        u = r[1]
        u = site + u if u.startswith('/') else u
        k = (u, r[0].lower())
        if not r[0] or not re.match(r'https?://[^\s"<>]+$', u.replace(' ', '%20')) or k in seen:
            continue
        seen.add(k)
        u = u.replace(' ', '%20')
        out.append([r[0], '~' + u[len(site):] if u.startswith(site + '/') else u, *r[2:7], r[8] if len(r) > 8 and r[8] else 'w' if GONE.search(r[0]) else '', '' if r[7].rstrip('.').lower() == r[0].rstrip('.').lower() else r[7]])
    out.sort(key=lambda r: r[0].lower())
    out.sort(key=lambda r: r[3], reverse=True)
    return out


def write(path, js):
    tmp = path + '.tmp'
    open(tmp, 'w', encoding='utf-8', newline='\n').write(js + '\n')
    os.replace(tmp, path)


def read_js(p):
    if not os.path.exists(p):
        return {}
    s = open(p, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def build(key, rows, page, old):
    name, site, path, says = AGENCIES[key]
    if says and says.replace('’', "'") not in text(page).replace('’', "'"):
        print(f'  {key}: its sentence about binding force is no longer on the page; left out')
        says = ''
    rows = tidy(rows, site)
    if old and len(rows) < old['n'] * 0.95:
        raise ValueError(f'{key}: {len(rows)} documents, was {old["n"]}; the earlier list stays')
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    for f in os.listdir(OUT):
        if re.fullmatch(key + r'-\d+\.js', f):
            os.remove(os.path.join(OUT, f))
    for k in range(-(-len(rows) // STEP)):
        notes = {i: rows[i][8] for i in range(k * STEP, min(len(rows), (k + 1) * STEP)) if rows[i][8]}
        write(os.path.join(OUT, f'{key}-{k}.js'), f'(window.GL_NOTES=window.GL_NOTES||{{}})["{key}-{k}"]={dump(notes)};')
    write(os.path.join(OUT, key + '.js'), f'(window.GL_ROWS=window.GL_ROWS||{{}})["{key}"]={dump([r[:8] for r in rows])};')
    refs = collections.defaultdict(list)
    for i, r in enumerate(rows):
        for k in refs_of(' '.join((r[0], r[6], r[8]))):
            refs[k].append(i)
    p = os.path.join(OUT, 'refs.js')
    R = read_js(p)
    for k in list(R):
        R[k].pop(key, None)
    for k, v in refs.items():
        R.setdefault(k, {})[key] = v
    write(p, 'window.GL_REFS = ' + dump({k: R[k] for k in sorted(R) if R[k]}) + ';')
    count = lambda i: sorted(collections.Counter(x for r in rows for x in r[i].split('; ') if x).items(), key=lambda x: (-x[1], x[0]))
    return {'name': name, 'list': site + path, 'n': len(rows), 'checked': dt.date.today().isoformat(), 'says': says, 'offices': count(2), 'kinds': count(4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default=','.join(AGENCIES))
    ap.add_argument('--offline', action='store_true')
    a = ap.parse_args()
    keys = a.only.split(',')
    os.makedirs(OUT, exist_ok=True)
    index, bad = read_js(os.path.join(OUT, 'index.js')), []
    with concurrent.futures.ThreadPoolExecutor(len(keys)) as ex:       # different sites, so side by side
        jobs = {k: ex.submit(collect, k, a.offline) for k in keys}
        for k in keys:
            try:
                rows, page = jobs[k].result()
                index[k] = build(k, rows, page, index.get(k))
                print(f'{k}: {index[k]["n"]:,} documents', flush=True)
            except Exception as e:      # one agency's trouble must not lose the others
                bad.append(k)
                print(f'{k}: FAILED, earlier list kept: {e!r}', flush=True)
    write(os.path.join(OUT, 'index.js'), 'window.GL_INDEX = ' + json.dumps({k: index[k] for k in AGENCIES if k in index}, ensure_ascii=False, separators=(',', ':')) + ';')
    if len(bad) == len(keys):
        raise SystemExit('nothing could be read')


if __name__ == '__main__':
    main()
