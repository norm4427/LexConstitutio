"""Legislative history for the public laws behind each U.S. Code section, all from GovInfo (no API key).

Starts from data/raw/usc-history/pl-map.json (scripts/build_usc_history.py --build), which lists every law the source
credits of each section name. For each law it gathers what GovInfo publishes without a key:

  public laws, 104th Congress on   https://www.govinfo.gov/metadata/pkg/PLAW-<c>publ<n>/mods.xml
                                   title, short titles, the bill, committees, committee reports, the slip law's printed
                                   legislative history (reports and Congressional Record dates) and the sections it cites
  Statutes at Large, every volume  https://www.govinfo.gov/metadata/pkg/STATUTE-<vol>/mods.xml (one file per volume)
                                   the law's own entry: title, short title, bill, committees, pages and the PDF
  bill status, 108th Congress on   https://www.govinfo.gov/bulkdata/BILLSTATUS/<c>/<type>/BILLSTATUS-<c><type><n>.xml
                                   sponsor, cosponsor count, introduced date, committees, actions, committee reports and
                                   the latest CRS summary (congress.gov is not used)

    python scripts/build_leg_history.py --fetch      # download what is missing into data/raw/usc-history/leg/
    python scripts/build_leg_history.py --build      # write data/raw/uscode/leg/<law>.js
    python scripts/build_leg_history.py --upload     # gzip and copy to r2:statutes/usc/leg/

Output: window.USC_LEG["104-186"] = {id, pl, date, title, short: [...], stat: ["110 Stat. 1718"], pdf, bill: {c, type, n,
  cite, sponsor, intro, cosp, committees: [...], actions: [[date, text]], summary}, reports: [[cite, congress, chamber,
  number]], cr: [[date, text]], lh: "printed legislative history", secs: ["2/2a", ...]}. Links are built in the page
(docs/app-leghist.js) from these fields. Any 403 or 429 stops the run.
"""
import gzip, html, json, os, re, subprocess, sys, time
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'usc-history')
CACHE = os.path.join(RAW, 'leg')
OUT = os.path.join(ROOT, 'data', 'raw', 'uscode', 'leg')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_usc_history as H
PAUSE = 0.4
M = '{http://www.loc.gov/mods/v3}'


failed = []


def fetch(url, path, recent=False):
    """Save url to path once. GovInfo's "not there" (400, 404, its error page) is remembered in <path>.missing, except for
    recent laws, whose records are still coming; a timeout or server error is only counted, so the next run asks again."""
    if os.path.exists(path):
        return True
    if os.path.exists(path + '.missing') and not recent:
        return False
    code, body = H.fetch(url)
    time.sleep(PAUSE)
    H.stop_if_blocked(code, url)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if code == 200 and (body.lstrip().startswith(b'<?xml') or b'<mods' in body[:2000] or b'<billStatus' in body[:2000]):
        with open(path + '.part', 'wb') as f:
            f.write(body)
        os.replace(path + '.part', path)
        return True
    if code in (200, 400, 404):
        with open(path + '.missing', 'w') as f:
            f.write(str(code))
    else:
        failed.append(url)
    return False


def load_map():
    p = os.path.join(RAW, 'pl-map.json')
    if not os.path.exists(p):
        sys.exit('Run scripts/build_usc_history.py --build first (it writes pl-map.json).')
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def pl_parts(lid):
    m = re.match(r'(\d+)-(\d+)$', lid)
    return (int(m.group(1)), int(m.group(2))) if m else None


def stat_parts(cite):
    m = re.match(r'(\d+) Stat\. (\d+)', cite or '')
    return (int(m.group(1)), int(m.group(2))) if m else None


# ------------------------------------------------------------------ fetch
def fetch_all():
    mp = load_map()
    vols, n = set(), 0
    newest = max((p[0] for p in map(pl_parts, mp['laws']) if p), default=0)
    for lid, e in sorted(mp['laws'].items()):
        p = pl_parts(lid)
        if p and p[0] >= 104:
            fetch(f'https://www.govinfo.gov/metadata/pkg/PLAW-{p[0]}publ{p[1]}/mods.xml', os.path.join(CACHE, 'plaw', f'{p[0]}-{p[1]}.xml'), p[0] >= newest - 1)
            n += 1
            if n % 500 == 0:
                print(f'  {n} public laws', flush=True)
        for s in e['stat'][:1]:
            sp = stat_parts(s)
            if sp:
                vols.add(sp[0])
    for v in sorted(vols):
        fetch(f'https://www.govinfo.gov/metadata/pkg/STATUTE-{v}/mods.xml', os.path.join(CACHE, 'statute', f'{v}.xml'))
    print(f'public law records: {n}; Statutes at Large volumes: {len(vols)}')
    # bills come from the public law and Statutes at Large records, so read them after those are cached
    bills = set()
    for lid in mp['laws']:
        b = law_record(lid, mp['laws'][lid]).get('bill')
        if b and b['c'] >= 108:
            bills.add((b['c'], b['type'], b['n']))
    for i, (c, ty, num) in enumerate(sorted(bills)):
        if i % 500 == 0:
            print(f'  {i} of {len(bills)} bills', flush=True)
        fetch(f'https://www.govinfo.gov/bulkdata/BILLSTATUS/{c}/{ty}/BILLSTATUS-{c}{ty}{num}.xml', os.path.join(CACHE, 'billstatus', f'{c}{ty}{num}.xml'), c >= newest - 1)
    print(f'bill status files: {len(bills)}')
    if failed:
        sys.exit(f'{len(failed)} records not downloaded, run --fetch again: ' + ', '.join(failed[:10]))


# ------------------------------------------------------------------ parse
def txt(el):
    return re.sub(r'\s+', ' ', ''.join(el.itertext())).strip() if el is not None else ''


_vol_cache = {}


def statute_entries(vol):
    """Volume mods -> list of law entries: {start, end, congress, number, title, short, bill, committees, pdf}."""
    if vol in _vol_cache:
        return _vol_cache[vol]
    path = os.path.join(CACHE, 'statute', f'{vol}.xml')
    out = []
    if os.path.exists(path):
        root = ET.parse(path).getroot()
        for ri in root.iter(M + 'relatedItem'):
            if ri.get('type') != 'constituent':
                continue
            ext = ri.find(M + 'extension')
            if ext is None:
                continue
            start = ri.find(f'{M}part/{M}extent/{M}start')
            end = ri.find(f'{M}part/{M}extent/{M}end')
            law = ext.find(M + 'law')
            bill = ext.find(M + 'bill')
            title = ''
            for ti in ri.findall(M + 'titleInfo'):
                if ti.get('type') is None:
                    title = txt(ti.find(M + 'title'))
            st = txt(ext.find(M + 'searchTitle'))
            if not title and ';' in st:
                title = st.split(';')[2].strip() if st.count(';') >= 2 else ''
            pdf = ''
            for u in ri.iter(M + 'url'):
                if (u.get('displayLabel') or '').startswith('PDF'):
                    pdf = (u.text or '').strip()
            out.append({
                'start': int(re.sub(r'\D', '', start.text or '0') or 0) if start is not None else 0,
                'end': int(re.sub(r'\D', '', end.text or '0') or 0) if end is not None else 0,
                'c': int(law.get('congress')) if law is not None and (law.get('congress') or '').isdigit() else 0,
                'n': int(law.get('number')) if law is not None and (law.get('number') or '').isdigit() else 0,
                'title': title, 'short': [txt(s) for s in ext.findall(M + 'shortTitle')],
                'bill': {'c': int(bill.get('congress')), 'type': bill.get('type', '').lower(), 'n': int(bill.get('number'))}
                        if bill is not None and (bill.get('number') or '').isdigit() and (bill.get('congress') or '').isdigit() else None,
                'committees': [txt(c.find(M + 'name')) for c in ext.findall(M + 'congCommittee') if c.find(M + 'name') is not None],
                'pdf': pdf, 'cls': txt(ext.find(M + 'granuleClass')), 'date': txt(ext.find(M + 'granuleDate'))})
    _vol_cache[vol] = out
    return out


def from_statute(lid, e):
    sp = stat_parts((e.get('stat') or [''])[0])
    if not sp:
        return {}
    pl = pl_parts(lid)
    ents = statute_entries(sp[0])
    hit = None
    if pl:
        hit = next((x for x in ents if x['c'] == pl[0] and x['n'] == pl[1]), None)
    if hit is None:
        cand = [x for x in ents if x['start'] and x['start'] <= sp[1] <= (x['end'] or x['start']) and x['cls'] != 'FRONTMATTER']
        cand.sort(key=lambda x: (x['end'] or x['start']) - x['start'])
        hit = cand[0] if cand else None
    return hit or {}


LH_CR = re.compile(r'CONGRESSIONAL RECORD,? (?:Vol\. (\d+) )?\((\d{4})\):(.*?)(?=CONGRESSIONAL RECORD|WEEKLY COMPILATION|DAILY COMPILATION|$)', re.S | re.I)
MONTHS = {m: i + 1 for i, m in enumerate('jan feb mar apr may june july aug sept oct nov dec'.split())}
MONTHS.update({'sep': 9, 'jun': 6, 'jul': 7})


def cr_dates(lh):
    out = []
    for m in LH_CR.finditer(lh):
        y = int(m.group(2))
        for d in re.finditer(r'([A-Z][a-z]{2,4})\.? (\d{1,2}),? ([^.]*?(?:\.|$))', m.group(3)):
            mon = MONTHS.get(d.group(1).lower().rstrip('.'))
            if mon:
                out.append([f'{y:04d}-{mon:02d}-{int(d.group(2)):02d}', d.group(3).strip(' .').strip()])
    return out


def from_plaw(c, n):
    path = os.path.join(CACHE, 'plaw', f'{c}-{n}.xml')
    if not os.path.exists(path):
        return {}
    root = ET.parse(path).getroot()
    ext_all = list(root.iter(M + 'extension'))
    r = {'title': '', 'short': [], 'bill': None, 'reports': [], 'committees': [], 'lh': '', 'stat': [], 'usc': []}
    for ti in root.findall(M + 'titleInfo'):
        if ti.get('type') is None:
            r['title'] = txt(ti.find(M + 'title'))
    for ext in ext_all:
        for b in ext.findall(M + 'bill'):
            if b.get('priority') == 'primary' and r['bill'] is None and (b.get('number') or '').isdigit():
                r['bill'] = {'c': int(b.get('congress')), 'type': (b.get('type') or '').lower(), 'n': int(b.get('number'))}
        for s in ext.findall(M + 'shortTitle'):
            if txt(s) and txt(s) not in r['short']:
                r['short'].append(txt(s))
        lh = ext.find(M + 'legislativeHistory')
        if lh is not None and not r['lh']:
            raw = html.unescape(html.unescape(lh.text or ''))
            r['lh'] = re.sub(r'[ \t]+', ' ', re.sub(r'<br/?>', '\n', raw)).strip()
        for cr in ext.findall(M + 'congReport'):
            item = [cr.get('congress'), cr.get('type'), cr.get('number')]
            if item not in r['reports'] and all(item):
                r['reports'].append(item)
        for cc in ext.findall(M + 'congCommittee'):
            nm = cc.find(M + 'name')
            lab = ('House ' if cc.get('chamber') == 'H' else 'Senate ' if cc.get('chamber') == 'S' else '') + txt(nm)
            if nm is not None and lab not in r['committees']:
                r['committees'].append(lab)
        for u in ext.findall(M + 'USCode'):
            for s in u.findall(M + 'section'):
                k = f"{u.get('title')}/{s.get('number')}"
                if k not in r['usc']:
                    r['usc'].append(k)
    for ident in root.findall(M + 'identifier'):
        if ident.get('type') == 'Statute citation' and txt(ident) not in r['stat']:
            r['stat'].append(txt(ident))
    return r


def from_billstatus(b):
    path = os.path.join(CACHE, 'billstatus', f"{b['c']}{b['type']}{b['n']}.xml")
    if not os.path.exists(path):
        return {}
    root = ET.parse(path).getroot()
    bill = root.find('bill')
    if bill is None:
        return {}
    sp = bill.find('sponsors/item')
    sponsor = txt(sp.find('fullName')) if sp is not None else ''
    acts = []
    for a in bill.findall('actions/item'):
        d, t = txt(a.find('actionDate')), txt(a.find('text'))
        typ = txt(a.find('type'))
        if d and t and typ in ('IntroReferral', 'Floor', 'President', 'BecameLaw', 'Veto', 'ResolvingDifferences', 'Calendars', 'Committee', 'Discharge'):
            if [d, t] not in acts:
                acts.append([d, t])
    acts.sort()
    seen, keep = set(), []
    for d, t in acts:      # the House and Senate clerks often log the same step twice
        k = (d, re.sub(r'\W+', ' ', t.lower())[:60])
        if k not in seen:
            seen.add(k)
            keep.append([d, t])
    reps = [txt(c.find('citation')) for c in bill.findall('committeeReports/committeeReport')] or \
           [txt(c) for c in bill.findall('committeeReports/item/citation')]
    sm = bill.findall('summaries/summary') or bill.findall('summaries/billSummaries/item')
    summary = ''
    if sm:
        last = sm[-1]
        raw = txt(last.find('cdata/text')) or txt(last.find('text'))
        summary = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(raw))).strip()
    comms = []
    for c in bill.findall('committees/item') or bill.findall('committees/billCommittees/item'):
        nm = txt(c.find('name'))
        ch = txt(c.find('chamber'))
        lab = f'{ch} {nm}'.strip()
        if nm and lab not in comms:
            comms.append(lab)
    return {'sponsor': sponsor, 'intro': txt(bill.find('introducedDate')),
            'cosp': len(bill.findall('cosponsors/item')), 'committees': comms, 'actions': keep,
            'reports': [r for r in reps if r], 'summary': summary[:2400] + ('…' if len(summary) > 2400 else '')}


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


BILL_CITE = {'hr': 'H.R.', 's': 'S.', 'hjres': 'H.J. Res.', 'sjres': 'S.J. Res.', 'hconres': 'H. Con. Res.', 'sconres': 'S. Con. Res.', 'hres': 'H. Res.', 'sres': 'S. Res.'}


def law_record(lid, e):
    pl = pl_parts(lid)
    rec = {'id': lid, 'pl': f'Pub. L. {pl[0]}–{pl[1]}' if pl else lid, 'date': e.get('date', ''), 'title': '', 'short': [],
           'stat': list(e.get('stat') or []), 'pdf': '', 'bill': None, 'reports': [], 'cr': [], 'lh': '', 'committees': [],
           'secs': e.get('secs', [])}
    st = from_statute(lid, e)
    if rec['stat']:          # the law's first page: the Statutes at Large entry's, else the lowest page a section credit cites
        first = min(rec['stat'], key=lambda c: stat_parts(c) or (9999, 0))
        sp = stat_parts(first)
        rec['stat'] = [f"{sp[0]} Stat. {st['start']}" if st and st.get('start') and sp else first]
    if st:
        rec.update(title=st.get('title', ''), short=st.get('short', []), pdf=st.get('pdf', ''), committees=st.get('committees', []))
        if st.get('bill'):
            rec['bill'] = dict(st['bill'])
    if pl and pl[0] >= 104:
        pr = from_plaw(*pl)
        if pr:
            rec['title'] = pr['title'] or rec['title']
            rec['short'] = pr['short'] or rec['short']
            rec['committees'] = pr['committees'] or rec['committees']
            rec['bill'] = pr['bill'] or rec['bill']
            rec['lh'] = pr['lh']
            rec['cr'] = cr_dates(pr['lh'])
            rec['reports'] = [[f"{'H.' if t == 'H' else 'S.'} Rept. {c}-{n}", int(c), t, int(n)] for c, t, n in pr['reports']]
            if not rec['stat'] and pr['stat']:      # the slip law lists every page it fills; keep the first
                rec['stat'] = [min(pr['stat'], key=lambda c: stat_parts(c) or (9999, 0))]
    b = rec['bill']
    if b:
        b['cite'] = f"{BILL_CITE.get(b['type'], b['type'].upper())} {b['n']}, {ordinal(b['c'])} Cong."
        if b['c'] >= 108:
            bs = from_billstatus(b)
            if bs:
                b.update({k: v for k, v in bs.items() if k != 'reports'})
                for cite in bs['reports']:
                    m = re.match(r'(H|S)\. ?Rept\. (\d+)-(\d+)', cite)
                    if m and not any(r[0].replace(' ', '') == cite.replace(' ', '') for r in rec['reports']):
                        rec['reports'].append([f'{m.group(1)}. Rept. {m.group(2)}-{m.group(3)}', int(m.group(2)), m.group(1), int(m.group(3))])
    return rec


def write_js(path, var, key, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]=' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';')


def law_file(lid):
    """'104-186' -> '104-186'; '1929-06-18 ch. 28' -> '1929-06-18_ch_28'; 'R.S. §1979' -> 'RS__1979' (docs/app-leghist.js mirrors it)."""
    return re.sub(r'[^\w-]+', '', lid.replace(' ', '_').replace('§', '_')).strip('_')


def build():
    mp = load_map()
    n = full = 0
    for lid, e in sorted(mp['laws'].items()):
        rec = law_record(lid, e)
        if len(rec['secs']) > 300:          # an omnibus law: the page lists the first 300 and says how many
            rec['nsecs'], rec['secs'] = len(rec['secs']), rec['secs'][:300]
        write_js(os.path.join(OUT, law_file(lid) + '.js'), 'USC_LEG', lid, rec)
        n += 1
        full += bool(rec['title'])
    print(f'{n} law files in {OUT} ({full} with a GovInfo title)')


def upload():
    sys.path.insert(0, os.path.join(ROOT, 'scripts'))
    import r2_statutes_sync as R
    stage = os.path.join(ROOT, 'data', 'raw', 'uscode', 'gz', 'leg')
    for d, _, files in os.walk(OUT):
        for fn in files:
            a = os.path.join(d, fn)
            b = os.path.join(stage, os.path.relpath(a, OUT))
            if os.path.exists(b) and os.path.getmtime(b) >= os.path.getmtime(a):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            with open(a, 'rb') as f, open(b, 'wb') as g:
                g.write(gzip.compress(f.read(), 9, mtime=0))
    subprocess.run([R.RCLONE, 'copy', stage, R.REMOTE + 'leg/', '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8', '--checksum', '-v'], check=True)


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch_all()
    if '--build' in sys.argv:
        build()
    if '--upload' in sys.argv:
        upload()
    if not any(a in sys.argv for a in ('--fetch', '--build', '--upload')):
        print(__doc__)
