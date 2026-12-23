"""Bills that did not become law (Storyboard: New feature ideas 3; PLANS/duet-failed-bills.md).

Every bill and joint resolution introduced in the 108th through 119th Congresses (2003-2026) that never became a public
or private law, from GovInfo's official BILLSTATUS bulk XML (U.S. government work, public domain; no API key):

    https://www.govinfo.gov/bulkdata/BILLSTATUS/<congress>/<type>/BILLSTATUS-<congress>-<type>.zip
    types: hr (House bills), s (Senate bills), hjres, sjres (joint resolutions). Simple and concurrent resolutions are
    left out: they never go to the President, so "did not become law" means nothing for them.

The zips are cached in data/raw/billstatus/ (shared with build_authority_statements.py; gitignored).

    python scripts/build_failed_bills.py --fetch          download the zips that are missing (about 480 MB)
    python scripts/build_failed_bills.py --build          write data/raw/uscode/bills/ and docs/data/failed-bills.js
    python scripts/build_failed_bills.py --upload         gzip and copy data/raw/uscode/bills to r2:statutes/usc/bills/
                                                          (r2_statutes_sync.py bills), then mark the summary live
    python scripts/build_failed_bills.py --check          print a few test bills and counts

Each bill is marked as a proposal: what it would have done, how far it got, and why the record says it stopped is
GovInfo's (the Library of Congress's bill status data and the Congressional Research Service's summaries and subject
terms), never the site's own judgment.

Outputs (all files are single-line `window.X = ...;` scripts):
  docs/data/failed-bills.js           window.LC_BILLS_SUM: counts by Congress, stage, policy area and the clause the
                                      sponsor's constitutional authority statement cites; "live" is false until the
                                      R2 upload has run (the pages and the act-page panel stay hidden until then).
  data/raw/uscode/bills/idx/<c>.js    window.LC_BILLS_IDX["<c>"]: one row per bill of that Congress, for the list and
                                      search: [id, title, stage, policy area #, introduced, sponsor, cosponsors,
                                      [clause ids], [subject #s], flags]; pa and sj hold the names.
  data/raw/uscode/bills/rec/<c>/<b>.js window.LC_BILLS["<c>/<b>"] = {id: record}; a bill's file is fnv1a(id) % 64
                                      (docs/app-failed-bills.js mirrors it). Record fields are listed in record().
  data/raw/uscode/bills/bylaw/<b>.js  window.LC_BILLS_BYLAW["<b>"] = {law id: [[congress, id, title, relationship,
                                      stage]]}: the bills that CRS marks as identical or related to the bill that became
                                      that law (act ids as on #/act/<id>: pl-117-58); fnv1a(law id) % 64.
Hearings (PLANS/duet-bill-hearings.md): when scripts/build_bill_hearings.py --fetch has filled data/raw/chrg/, each
record gets "hear": {"on": hearings that name the bill on their cover, "in": the first 30 that name it, number and
title, only in their text, "nin": how many do}, each hearing [GovInfo package, title, first day held, committees, pages,
last day held if another]. A bill named on a
hearing's cover gets the flag "heard" (index letter h); one whose actions show no committee step is counted as
committee action and gets "stage-from-hearing" too (letter s).
Bill ids: "<congress>-<type>-<number>", e.g. 118-hr-2, 117-sjres-4.
"""
import argparse, collections, datetime, gzip, html, json, os, re, shutil, subprocess, sys, time, urllib.request, zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_authority_statements as AS
import build_bill_hearings as BH

RAW = os.path.join(ROOT, 'data', 'raw', 'billstatus')
OUT = os.path.join(ROOT, 'data', 'raw', 'uscode', 'bills')
SUM = os.path.join(ROOT, 'docs', 'data', 'failed-bills.js')
CONGRESSES = list(range(108, 120))
TYPES = ['hr', 's', 'hjres', 'sjres']
CURRENT = 119                    # still sitting (ends Jan. 3, 2027): its bills are "not enacted so far"
NB = 64
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
CITE = {'hr': 'H.R.', 's': 'S.', 'hjres': 'H.J.Res.', 'sjres': 'S.J.Res.'}
CG = {'hr': 'house-bill', 's': 'senate-bill', 'hjres': 'house-joint-resolution', 'sjres': 'senate-joint-resolution',
      'hres': 'house-resolution', 'sres': 'senate-resolution', 'hconres': 'house-concurrent-resolution',
      'sconres': 'senate-concurrent-resolution'}
STAGES = ['Introduced', 'Committee action', 'Passed one chamber', 'Passed both chambers', 'Vetoed']
TAG_RE = re.compile(r'<[^>]+>')
WS = re.compile(r'\s+')


def fnv(s):
    h = 0x811c9dc5
    for b in s.encode('utf-8'):
        h = ((h ^ b) * 0x01000193) & 0xffffffff
    return h


def bucket(key):
    return fnv(key) % NB


def clean(s):
    return WS.sub(' ', html.unescape(TAG_RE.sub(' ', html.unescape(s or '')))).strip()


def clip(s, n):
    s = s or ''
    return s if len(s) <= n else s[:n - 1].rsplit(' ', 1)[0] + '\u2026'


def write_js(path, var, obj, key=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.{var}={s};' if key is None else
                f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]={s};')


# ------------------------------------------------------------------ fetch
def fetch():
    os.makedirs(RAW, exist_ok=True)
    for c in CONGRESSES:
        for t in TYPES:
            path = os.path.join(RAW, f'BILLSTATUS-{c}-{t}.zip')
            if os.path.exists(path) and os.path.getsize(path) > 10000 and c != CURRENT:
                continue
            url = f'https://www.govinfo.gov/bulkdata/BILLSTATUS/{c}/{t}/BILLSTATUS-{c}-{t}.zip'
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600).read()
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    sys.exit(f'{url}: HTTP {e.code}; stopping (GovInfo refused the request)')
                print(f'{url}: HTTP {e.code}, skipped', flush=True)
                continue
            with open(path + '.part', 'wb') as f:
                f.write(data)
            os.replace(path + '.part', path)
            print(f'{c} {t}: {len(data) / 1048576:.1f} MB', flush=True)
            time.sleep(1)


# ------------------------------------------------------------------ parse
PASS_H = re.compile(r'passed/agreed to in house|^passed house|passed house (?:\(amended\) )?by|on passage passed', re.I)
PASS_S = re.compile(r'passed/agreed to in senate|passed senate', re.I)
REPORTED = re.compile(r'reported (?:by|to|in|with|favorably|an original|without)|ordered to be reported|reported \(amended\)', re.I)
COMMITTEE = re.compile(r'hearings? held|subcommittee hearings|mark-?up|committee consideration|discharged|motion to report', re.I)
VETO = re.compile(r'vetoed by (?:the )?president|pocket vetoed|veto message received', re.I)
OVERRIDE_FAIL = re.compile(r'(?:failed of passage|not sustained|override).*(?:objections of the president|veto)|veto.*(?:failed|not overridden|sustained)', re.I)
FAILED_VOTE = re.compile(r'failed of passage|motion .* defeated|cloture .* not invoked|on passage failed|not agreed to by', re.I)
AMEND_CONST = re.compile(r'amendments? to the constitution', re.I)


def law_of(b):
    for it in b.findall('laws/item'):
        t, n = (it.findtext('type') or '').strip(), (it.findtext('number') or '').strip()
        if n:
            return t, n
    return None


def stage_of(b, texts):
    tv = [(v.findtext('type') or '') for v in b.findall('textVersions/item')]
    h = any(PASS_H.search(t) for t in texts) or any(x.startswith(('Engrossed in House', 'Received in Senate', 'Referred in Senate')) for x in tv)
    s = any(PASS_S.search(t) for t in texts) or any(x.startswith(('Engrossed in Senate', 'Received in House', 'Referred in House')) for x in tv)
    if any(VETO.search(t) for t in texts):
        return 4
    if h and s:
        return 3
    if h or s:
        return 2
    if any(REPORTED.search(t) or COMMITTEE.search(t) for t in texts) or any('Reported' in x or 'Placed on Calendar' in x for x in tv):
        return 1
    return 0


def actions_of(b):
    """The Library of Congress's own action lines (the steps a bill took), oldest first; the chambers' floor-by-floor
    lines (debate, postponed proceedings) only where the Library has none."""
    seen, out = set(), []
    items = b.findall('actions/item')
    loc = [a for a in items if (a.findtext('sourceSystem/name') or '') == 'Library of Congress']
    for a in reversed(loc or items):
        d, t = (a.findtext('actionDate') or '').strip(), clean(a.findtext('text'))
        if not d or not t:
            continue
        k = (d, t.lower())
        if k in seen:
            continue
        seen.add(k)
        out.append([d, clip(t, 300)])
    out.sort(key=lambda x: x[0])   # stable: same-day lines keep the record's order
    return out


def titles_of(b):
    disp = clean(b.findtext('title'))
    short, official = '', ''
    for it in b.findall('titles/item'):
        tt, t = it.findtext('titleType') or '', clean(it.findtext('title'))
        if not short and tt.startswith('Short Title'):
            short = t
        if not official and tt.startswith('Official Title'):
            official = t
    return disp, short, official


def text_versions(b, bid):
    out = []
    for v in b.findall('textVersions/item'):
        typ, d = (v.findtext('type') or '').strip(), (v.findtext('date') or '')[:10]
        code = ''
        for u in v.findall('formats/item/url'):
            m = re.search(r'/BILLS-(\d+[a-z]+\d+[a-z0-9]+)/', u.text or '')
            if m:
                code = m.group(1)
                break
        if typ and code:
            out.append([typ, d, code])
    out.sort(key=lambda x: x[1])
    return out


def reports(b):
    out = []
    for r in b.findall('committeeReports/committeeReport'):
        cite = clean(r.findtext('citation'))
        if cite and cite not in out:
            out.append(cite)
    return out


def cbo(b):
    seen, out = set(), []
    for it in b.findall('cboCostEstimates/item'):
        u = (it.findtext('url') or '').strip().replace('http://', 'https://')
        if not u.startswith('https://www.cbo.gov/') or u in seen:
            continue
        seen.add(u)
        out.append([(it.findtext('pubDate') or '')[:10], u, clip(clean(it.findtext('description')), 200)])
    return out


def amendments(b):
    out = []
    for a in b.findall('amendments/amendment'):
        t, n = (a.findtext('type') or '').strip().lower(), (a.findtext('number') or '').strip()
        if not t or not n:
            continue
        what = clean(a.findtext('purpose')) or clean(a.findtext('description'))
        sp = a.find('sponsors/item/fullName')
        la = a.find('latestAction')
        out.append([t, n, clip(what, 240), clean(sp.text) if sp is not None else '',
                    (la.findtext('actionDate') or '') if la is not None else '',
                    clip(clean(la.findtext('text')), 200) if la is not None else ''])
    return out


def summary(b):
    best = None
    for s in b.findall('summaries/summary') + b.findall('summaries/billSummaries/item'):
        d = s.findtext('actionDate') or s.findtext('updateDate') or ''
        if best is None or d >= best[0]:
            best = (d, clean(s.findtext('text')), clean(s.findtext('actionDesc')))
    if not best or not best[1]:
        return None
    return {'d': best[0][:10], 'v': best[2], 't': clip(best[1], 4000)}


def related(b):
    out = []
    for it in b.findall('relatedBills/item'):
        t, n, c = (it.findtext('type') or '').lower(), (it.findtext('number') or '').strip(), (it.findtext('congress') or '').strip()
        if not t or not n or not c:
            continue
        rels = sorted({(d.findtext('type') or '').strip() for d in it.findall('relationshipDetails/item')} - {''})
        out.append([int(c), f'{t}-{n}', clip(clean(it.findtext('title')), 160), '; '.join(rels)])
    return out


def parse(c, t, raw, look):
    # some records wrap a text field in <cdata> (summaries, the authority statement); unwrap them so every path is the same
    raw = re.sub(rb'</?cdata>', b'', raw)
    root = ET.fromstring(raw)
    b = root.find('bill')
    b = root if b is None else b
    n = (b.findtext('number') or b.findtext('billNumber') or '').strip()
    if not n:
        return None
    bid = f'{c}-{t}-{n}'
    acts = actions_of(b)
    every = [clean(a.findtext('text')) for a in b.findall('actions/item')]
    disp, short, official = titles_of(b)
    sp = b.find('sponsors/item')
    sponsor = clean(sp.findtext('fullName')) if sp is not None else ''
    cos = b.findall('cosponsors/item')
    pa = clean(b.findtext('policyArea/name'))
    subj = [clean(x.findtext('name')) for x in b.findall('subjects/legislativeSubjects/item')]
    subj = [x for x in subj if x]
    if not subj:
        subj = [clean(x.findtext('name')) for x in b.findall('subjects/billSubjects/legislativeSubjects/item') if clean(x.findtext('name'))]
    stmt = AS.clean_stmt(b.findtext('constitutionalAuthorityStatementText') or '')
    clauses = sorted({look[u] for u in AS.cited_units(stmt) if u in look}) if stmt else []
    committees = []
    for cm in b.findall('committees/item') + b.findall('committees/billCommittees/item'):
        nm = clean(cm.findtext('name'))
        ch = clean(cm.findtext('chamber'))
        if nm:
            nm = f'{ch} {nm}' if ch and not nm.startswith(ch) else nm
            if nm not in committees:
                committees.append(nm)
    la = b.find('latestAction')
    latest = [(la.findtext('actionDate') or '').strip(), clip(clean(la.findtext('text')), 300)] if la is not None else (acts[-1] if acts else ['', ''])
    flags = []
    if t.endswith('jres') and AMEND_CONST.search(official or disp):
        flags.append('amend')
    if any(FAILED_VOTE.search(x) for x in every):
        flags.append('vote')
    if any(OVERRIDE_FAIL.search(x) for x in every):
        flags.append('override')
    rec = {
        'id': bid, 'c': c, 'type': t, 'n': n, 'cite': f'{CITE[t]} {n}',
        'title': disp, 'short': short if short and short != disp else '', 'official': official if official != disp else '',
        'sponsor': sponsor, 'intro': (b.findtext('introducedDate') or '').strip(), 'cosp': len(cos),
        'pa': pa, 'subj': subj, 'committees': committees, 'stage': stage_of(b, every), 'latest': latest,
        'actions': acts[-60:], 'nact': len(acts), 'text': text_versions(b, bid), 'reports': reports(b), 'cbo': cbo(b),
        'amdt': amendments(b), 'summary': summary(b), 'rel': related(b), 'clauses': clauses,
        'stmt': clip(re.sub(r'^.*?(?:pursuant\s*to\s*the\s*following:?)', '', stmt, flags=re.I | re.S).strip(), 1500) if stmt else '',
        'flags': flags,
    }
    return rec, law_of(b)


IN_MAX = 30


def add_hearings(rec, hear, said=None):
    """Attach the printed hearings GovInfo links to this bill (build_bill_hearings.by_bill()); said is load_mentions().
    Covers that don't fit the bill are left out, and a mention counts only where the text gives the bill's title too."""
    h = hear.get(rec['id'])
    if not h:
        return
    titles = [rec.get(k) or '' for k in ('title', 'short', 'official')]
    bill = {'type': rec['type'], 'n': rec['n'], 'own': ' '.join(titles)}
    last = lambda x: x[5] if len(x) > 5 else x[2]
    on = [x for x in h['on'] if BH.cover_ok(bill, x)]
    forms, ins = None, []
    for x in h['in']:
        ctx = ((said or {}).get(x[0]) or {}).get('m', {}).get(rec['id'])
        if not ctx or (last(x) and rec['intro'] and last(x) < rec['intro']):
            continue                   # held before the bill had its number: the speaker meant another one
        forms = forms or BH.title_forms(titles)
        if BH.says_title(rec['c'], forms, ctx):
            ins.append(x)
    if not on and not ins:
        return
    rec['hear'] = {'on': on, 'in': ins[:IN_MAX], 'nin': len(ins)}
    if on:
        rec['flags'].append('heard')
        # a hearing held before the bill was introduced isn't a step the bill took
        if rec['stage'] == 0 and any(last(x) >= rec['intro'] for x in on):
            rec['stage'] = 1
            rec['flags'].append('stage-from-hearing')


def build(only=None):
    K = json.loads(re.search(r'window\.\w+\s*=\s*(\{.*\});?\s*$',
                             open(os.path.join(ROOT, 'docs', 'data', 'constitution.js'), encoding='utf-8').read(), re.S).group(1))
    look = AS.clause_lookup(K['clauses'])
    clause_name = {cl['id']: cl.get('name') or cl['id'] for cl in K['clauses']}
    enacted = {}                       # (c, 'hr-2') -> ('Public Law', '118-5')
    failed = collections.defaultdict(list)
    totals = collections.defaultdict(lambda: collections.Counter())
    hear, said = BH.by_bill(), BH.load_mentions()
    print(f'hearings: {len(hear):,} bills named in GovInfo hearing records' if hear else
          'hearings: none (run scripts/build_bill_hearings.py --fetch to add them)', flush=True)
    for c in (only or CONGRESSES):
        for t in TYPES:
            path = os.path.join(RAW, f'BILLSTATUS-{c}-{t}.zip')
            if not os.path.exists(path):
                print(f'missing {path}; run --fetch', flush=True)
                continue
            with zipfile.ZipFile(path) as zf:
                for name in zf.namelist():
                    if not name.endswith('.xml'):
                        continue
                    try:
                        got = parse(c, t, zf.read(name), look)
                    except ET.ParseError:
                        totals[c]['unreadable'] += 1
                        continue
                    if not got:
                        continue
                    rec, law = got
                    totals[c]['all'] += 1
                    if law:
                        enacted[(c, f"{t}-{rec['n']}")] = law
                        totals[c]['enacted'] += 1
                        continue
                    add_hearings(rec, hear, said)
                    failed[c].append(rec)
            print(f'{c} {t}: {totals[c]["all"]} so far, {len(failed[c])} not enacted', flush=True)

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    bylaw = collections.defaultdict(lambda: collections.defaultdict(list))
    summ = {'v': 1, 'built': datetime.date.today().isoformat(), 'live': False, 'nb': NB, 'current': CURRENT,
            'src': 'https://www.govinfo.gov/bulkdata/BILLSTATUS', 'hsrc': BH.INDEX if hear else '', 'stages': STAGES, 'congress': [], 'pa': {}, 'clause': {}, 'names': {}}
    for c in sorted(failed):
        recs = sorted(failed[c], key=lambda r: (TYPES.index(r['type']), int(re.sub(r'\D', '', r['n']) or 0)))
        pa_names = sorted({r['pa'] for r in recs if r['pa']})
        sj_names = sorted({s for r in recs for s in r['subj']})
        pa_ix = {x: i for i, x in enumerate(pa_names)}
        sj_ix = {x: i for i, x in enumerate(sj_names)}
        rows, buckets = [], collections.defaultdict(dict)
        st = collections.Counter()
        heard = sum(1 for r in recs if 'heard' in r['flags'])
        for r in recs:
            for rb in r['rel']:
                law = enacted.get((rb[0], rb[1]))
                if law:
                    rb.append(f'pl-{law[1]}' if law[0] == 'Public Law' else f'pvtl-{law[1]}')
                    if law[0] == 'Public Law':
                        bylaw[bucket(f'pl-{law[1]}')][f'pl-{law[1]}'].append([c, r['id'].split('-', 1)[1], clip(r['short'] or r['title'], 160), rb[3], r['stage']])
            st[r['stage']] += 1
            for cl in r['clauses']:
                summ['clause'][cl] = summ['clause'].get(cl, 0) + 1
                summ['names'][cl] = clause_name.get(cl, cl)
            if r['pa']:
                summ['pa'][r['pa']] = summ['pa'].get(r['pa'], 0) + 1
            rows.append([r['id'].split('-', 1)[1], clip(r['short'] or r['title'], 200), r['stage'], pa_ix.get(r['pa'], -1),
                         r['intro'], re.sub(r'^(Rep|Sen|Del|Resident Commissioner)\.?\s*', '', r['sponsor']), r['cosp'],
                         r['clauses'], [sj_ix[s] for s in r['subj']], ''.join(f[0] for f in r['flags'])])
            buckets[bucket(r['id'])][r['id']] = r
        write_js(os.path.join(OUT, 'idx', f'{c}.js'), 'LC_BILLS_IDX', {'c': c, 'pa': pa_names, 'sj': sj_names, 'rows': rows}, key=str(c))
        for bk, recmap in buckets.items():
            write_js(os.path.join(OUT, 'rec', str(c), f'{bk}.js'), 'LC_BILLS', recmap, key=f'{c}/{bk}')
        summ['congress'].append({'c': c, 'all': totals[c]['all'], 'enacted': totals[c]['enacted'], 'failed': len(recs),
                                 'stage': [st[i] for i in range(len(STAGES))],
                                 **({'heard': heard, 'hstage': sum(1 for r in recs if 'stage-from-hearing' in r['flags'])} if hear else {})})
    for bk, m in bylaw.items():
        for k in m:
            m[k].sort(key=lambda x: (-x[4], x[0], x[1]))
        write_js(os.path.join(OUT, 'bylaw', f'{bk}.js'), 'LC_BILLS_BYLAW', m, key=str(bk))
    summ['pa'] = dict(sorted(summ['pa'].items(), key=lambda kv: -kv[1]))
    summ['clause'] = dict(sorted(summ['clause'].items(), key=lambda kv: -kv[1]))
    summ['nlaw'] = sum(len(m) for m in bylaw.values())
    old = read_summary()
    if old and old.get('live'):
        summ['live'] = True
    write_js(SUM, 'LC_BILLS_SUM', summ)
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs)
    print(f'\n{sum(len(v) for v in failed.values()):,} bills not enacted, {len(enacted):,} enacted; '
          f'{summ["nlaw"]:,} laws with related bills; data {size / 1048576:.0f} MB in {OUT}; summary {os.path.getsize(SUM) // 1024} KB')


def read_summary():
    if not os.path.exists(SUM):
        return None
    s = open(SUM, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


MENU = 'docs/site-menu.js'
MENU_AFTER = "['acts', '#/acts', 'Acts of Congress',"
MENU_LINE = ("        ['bills', '#/bills', 'Bills that did not pass', 'Proposals that never became law, since 2003', "
             "{ on: /^#\\/bills?(\\/|\\?|$)/, words: 'failed bills proposals legislation congress' }],\n")


def add_menu_line(path=None):
    """Put the page in the Statutes menu (after Acts of Congress) once the data is on R2; until then it has no link."""
    path = path or os.path.join(ROOT, MENU)
    s = open(path, encoding='utf-8').read()
    if "'#/bills'" in s:
        return False
    i = s.index(MENU_AFTER)
    j = s.index('\n', i) + 1
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s[:j] + MENU_LINE + s[j:])
    return True


def upload():
    if os.environ.get('R2_ACCESS_KEY_ID'):          # the "Bills that did not become law" workflow
        import r2_statute_history as H
        files = lambda *parts: {'usc/bills/' + os.path.relpath(os.path.join(d, f), OUT).replace(os.sep, '/'): os.path.join(d, f)
                                for p in parts for d, _, fs in os.walk(os.path.join(OUT, p)) for f in fs if f.endswith('.js')}
        # the bills first, the lists that point to them last
        H.main([('usc/bills/rec/', files('rec')), ('usc/bills/bylaw/', files('bylaw')), ('usc/bills/idx/', files('idx'))])
    else:
        import r2_statutes_sync as R
        R.main(['bills'])
    summ = read_summary()
    summ['live'] = True
    write_js(SUM, 'LC_BILLS_SUM', summ)
    added = add_menu_line()
    print('docs/data/failed-bills.js marked live' + (' and the page added to the Statutes menu' if added else '') +
          '; now run sh scripts/stamp.sh code, then commit docs/data/failed-bills.js, docs/site-menu.js and docs/index.html and push')


def check():
    import glob
    for c in sorted(int(f[:-3]) for f in os.listdir(os.path.join(OUT, 'idx')))[:2]:
        p = os.path.join(OUT, 'idx', f'{c}.js')
        s = open(p, encoding='utf-8').read()
        idx = json.loads(s[s.index('=', s.index('"]')) + 1:].rstrip().rstrip(';'))
        print(c, len(idx['rows']), 'rows; first:', idx['rows'][0][:6])
    summ = read_summary()
    for x in summ['congress']:
        print(x)
    print(list(summ['clause'].items())[:6])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--upload', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--congress', type=int, nargs='*')
    a = ap.parse_args()
    if a.fetch:
        fetch()
    if a.build:
        build(a.congress)
    if a.upload:
        upload()
    if a.check:
        check()
