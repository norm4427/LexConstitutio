"""Circuit judge pages (#/circuits/judges, #/circuits/judge/<id>): one page per court of appeals judge, like the Supreme Court
justice pages. Reads CourtListener's people database (bulk CSV dumps in data/raw/cl-bulk, CC0) and the site's circuit index
(docs/data/circuit-index/*.js, authors and panels from circuit_people_audio.py), and writes

  docs/data/circuit-judges-info.js   window.CIRCUIT_JUDGE_INFO = {personId: {n, b, bp, d, pos, s, k, co, sj}}
      pos  federal judicial service (Federal Judicial Center; CourtListener's court of appeals rows when the FJC has no match):
           [court key, court name, commissioned, terminated, appointer, senior status, confirmed, vote, chief years, how it ended]
      edu, career, fjc   schools, professional career and the FJC directory node id (FJC only)
      s    counts in the index: a authored, p panels, c constitutional authored, r authored and reviewed by the Supreme
           Court, y0/y1 first and last year, ct panels per court
      k    constitutional provisions most often in the opinions they wrote [[clause, n]]
      co   most frequent panel colleagues [[personId, n]]
      sj   Supreme Court justice id on this site (#/justice/<id>), when the judge later joined the Court
  docs/data/circuit-judge/<personId>.js   the opinions they wrote, newest first:
      window.CIRCUIT_JUDGE_OPS[personId] = [[court, id, name, date, cite, constitutional, reviewed, [clauses]]]

Only judges already in docs/data/circuit-judges.js (build_circuits.py) get a page. Rerun after build_circuits.py --index
(circuit_daily.ps1 does).   python scripts/build_circuit_judges.py
With --counts it keeps the published biographies and only counts the circuit index again (needs no raw files).
"""
import bz2, collections, csv, glob, io, json, os, re, sys, unicodedata

csv.field_size_limit(2 ** 31 - 1)
DOCS = 'docs/data'
RAW = 'data/raw/cl-bulk'
CA = {f'ca{i}' for i in range(1, 12)} | {'cadc', 'cafc'}
JUD = {'jud', 'c-jud', 'jus', 'c-jus', 'ass-jus', 'ass-c-jud'}
FJC_BASE = 900000000   # same as circuit_people_audio.FJC_BASE


def rows(table):
    path = sorted(glob.glob(os.path.join(RAW, table + '-*.csv.bz2')))[-1]
    f = io.TextIOWrapper(bz2.open(path, 'rb'), encoding='utf-8', errors='replace', newline='')
    return csv.DictReader(f, escapechar='\\', doublequote=False)


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=', s.index('window.')) + 1:].rstrip().rstrip(';'))


def fold(s):
    return re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower())


def year(d):
    return (d or '')[:4]


def name_of(p):
    n = f"{p.get('name_first', '')} {p.get('name_last', '')}".strip()
    suf = {'jr': 'Jr.', 'sr': 'Sr.', '2': 'II', '3': 'III', '4': 'IV'}.get((p.get('name_suffix') or '').lower())
    return f'{n} {suf}' if suf else n


FJC_URL = 'https://www.fjc.gov/sites/default/files/history/judges.csv'   # public domain; cached, refreshed when a month old
ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh']


def court_key(name):
    m = re.match(r'U\.S\. Court of Appeals for the (\w+(?: of Columbia)?) Circuit$', name)
    if m:
        w = m.group(1)
        return 'cadc' if w.startswith('District') else 'cafc' if w == 'Federal' else f'ca{ORD.index(w) + 1}' if w in ORD else ''
    return 'scotus' if name == 'Supreme Court of the United States' else ''


def load_fjc():
    """{FJC judge id: {b, bp, d, pos, edu, career, fjc}} from the Biographical Directory of Article III Federal Judges.
    pos rows: [court key ('' for other courts), court name, commissioned, terminated, appointing president, senior status,
    confirmed, Senate vote, chief judge years, how service ended]."""
    import time, urllib.request
    path = 'data/raw/fjc/judges.csv'
    if not os.path.exists(path) or time.time() - os.path.getmtime(path) > 30 * 86400:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(FJC_URL, headers={'User-Agent': 'LexConstitutio static site build'})
        data = urllib.request.urlopen(req, timeout=180).read()
        open(path, 'wb').write(data)
    out = {}
    for r in csv.DictReader(open(path, encoding='utf-8-sig', newline='')):
        g = lambda k: (r.get(k) or '').strip()
        rec = {'fjc': g('nid'), 'first': g('First Name'), 'last': g('Last Name'), 'middle': g('Middle Name'),
               'suffix': g('Suffix').replace('.', '').lower()}
        if g('Birth Year'):
            rec['b'] = g('Birth Year')
        bp = ', '.join(x for x in (g('Birth City'), g('Birth State')) if x)
        if bp:
            rec['bp'] = bp
        if g('Death Year'):
            rec['d'] = g('Death Year')
        pos = []
        for k in range(1, 7):
            name = g(f'Court Name ({k})')
            if not name:
                continue
            chief = '–'.join(x for x in (g(f'Service as Chief Judge, Begin ({k})'), g(f'Service as Chief Judge, End ({k})')) if x)
            vote = g(f'Ayes/Nays ({k})').replace('/', '–') or ('voice vote' if g(f'Senate Vote Type ({k})') == 'Voice' else '')
            pos.append([court_key(name), name, g(f'Commission Date ({k})') or g(f'Recess Appointment Date ({k})'), g(f'Termination Date ({k})'),
                        g(f'Appointing President ({k})'), g(f'Senior Status Date ({k})'), g(f'Confirmation Date ({k})'), vote, chief,
                        g(f'Termination ({k})')])
        rec['pos'] = pos
        edu = [[g(f'School ({k})'), g(f'Degree ({k})'), g(f'Degree Year ({k})')] for k in range(1, 6) if g(f'School ({k})')]
        if edu:
            rec['edu'] = edu
        career = [x.strip() for x in g('Professional Career').split(';') if x.strip()]
        if career:
            rec['career'] = career
        out[g('jid')] = rec
    return out


def biographies():
    """{person id: record without counts}, date of the people dump"""
    JD = load_js(os.path.join(DOCS, 'circuit-judges.js'))
    want = set(JD)
    people, alias = {}, {}
    for r in rows('people-db-people'):
        people[r['id']] = r
        if r.get('is_alias_of_id'):
            alias[r['id']] = r['is_alias_of_id']
    positions = list(rows('people-db-positions'))
    pos_person = {r['id']: r['person_id'] for r in positions}

    def appointer(r):
        """The appointing president, with middle initials (George H. W. Bush and George W. Bush both appointed judges)."""
        p = people.get(pos_person.get(r.get('appointer_id') or '', ''), {})
        if not p:
            return ''
        mid = ' '.join(w[0] + '.' for w in (p.get('name_middle') or '').replace('.', ' ').split())
        return ' '.join(x for x in (p.get('name_first'), mid, p.get('name_last')) if x)

    justices = load_js(os.path.join(DOCS, 'justices.js'))['justices']
    jby = {re.sub(r'[^a-z]', '', j['name'].lower()): j['id'] for j in justices}

    fjc = load_fjc()
    fjc_names = collections.defaultdict(list)
    for v in fjc.values():
        fjc_names[(fold(v['first']), fold(v['last']))].append(v)
    info, nfjc = {}, 0
    for pid in want:
        p = people.get(pid)
        if not p and int(pid) >= FJC_BASE:   # a judge only the FJC directory has (circuit_people_audio.add_fjc_seats)
            p = {'fjc_id': str(int(pid) - FJC_BASE)}
        if not p:
            continue
        rec = {'n': JD[pid][0]}
        F = fjc.get((p.get('fjc_id') or '').strip())
        if not F:   # newer judges often lack the FJC id in CourtListener: same first and last name, one FJC judge, a court of appeals seat
            hit = [v for v in fjc_names.get((fold(p.get('name_first')), fold(p.get('name_last'))), []) if any(x[0] in CA for x in v['pos'])]
            F = hit[0] if len(hit) == 1 else None
        if F:   # the Federal Judicial Center's directory is kept current (senior status, deaths); CourtListener's copy lags
            nfjc += 1
            rec.update({k: v for k, v in F.items() if k not in ('first', 'last', 'middle', 'suffix')})
        else:
            if p.get('date_dob'):
                rec['b'] = year(p['date_dob'])
            bp = ', '.join(x for x in (p.get('dob_city'), p.get('dob_state')) if x)
            if bp:
                rec['bp'] = bp
            if p.get('date_dod'):
                rec['d'] = year(p['date_dod'])
            rec['pos'] = []
        info[pid] = rec
    for r in positions:
        pid = alias.get(r['person_id'], r['person_id'])
        c = r.get('court_id')
        # judgeships only: clerkships and practice rows share the court id
        if pid not in info or 'fjc' in info[pid] or (c not in CA and c != 'scotus') or r.get('position_type') not in JUD:
            continue
        if not r.get('date_start'):
            continue
        yes, no = r.get('votes_yes') or '', r.get('votes_no') or ''
        vote = f'{yes}–{no or 0}' if yes.isdigit() else 'voice vote' if r.get('voice_vote') == 't' else ''
        info[pid]['pos'].append([c, '', r['date_start'], r.get('date_termination') or '', appointer(r), r.get('date_retirement') or '',
                                 r.get('date_confirmation') or '', vote, '', ''])
    # one row per court and start date (CourtListener sometimes lists the chief judgeship as its own position)
    for rec in info.values():
        seen, out = set(), []
        for x in sorted(rec['pos'], key=lambda x: (x[2], x[0])):
            k = (x[0] or x[1], x[2][:7])
            if k in seen:
                continue
            seen.add(k)
            out.append(x)
        rec['pos'] = out
        sc = [x for x in out if x[0] == 'scotus']
        if sc:
            sj = jby.get(re.sub(r'[^a-z]', '', rec['n'].lower()))
            if not sj:   # "Amy Barrett" here, "Amy Coney Barrett" there: same surname and the same year joining the Court
                last = rec['n'].split()[-1]
                hit = [j['id'] for j in justices if j.get('last') == last and any(year(sc[0][2]) in (r.get('start') or '') for r in j['roles'])]
                sj = hit[0] if len(hit) == 1 else None
            if sj:
                rec['sj'] = sj

    src = sorted(glob.glob(os.path.join(RAW, 'people-db-people-*.csv.bz2')))[-1]
    n_pos = sum(1 for r in info.values() if any(x[0] in CA for x in r['pos']))  # with court of appeals service on record
    print(f'{len(info)} judges ({nfjc} from the FJC directory, {n_pos} with court of appeals service on record); '
          f'justices linked: {sum(1 for r in info.values() if "sj" in r)}')
    return info, re.search(r'(\d{4}-\d{2}-\d{2})', src).group(1)


def main():
    if '--counts' in sys.argv:
        old = load_js(os.path.join(DOCS, 'circuit-judges-info.js'))
        info, dump = old['j'], old['dump']
    else:
        info, dump = biographies()
    ops = collections.defaultdict(list)
    st = {pid: {'a': 0, 'p': 0, 'c': 0, 'r': 0, 'y0': '', 'y1': '', 'ct': collections.Counter()} for pid in info}
    kc = collections.defaultdict(collections.Counter)
    co = collections.defaultdict(collections.Counter)
    for path in glob.glob(os.path.join(DOCS, 'circuit-index', '*.js')):
        key = os.path.basename(path)[:-3]
        court = key.rsplit('-', 1)[0]
        s = open(path, encoding='utf-8').read()
        L = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
        for e in L:
            y = year(e.get('d'))
            panel = [str(i) for i in (e.get('pi') or []) if str(i) in st]
            for i in panel:
                t = st[i]
                t['p'] += 1
                t['ct'][court] += 1
                t['y0'] = min(t['y0'] or y, y)
                t['y1'] = max(t['y1'], y)
                for j in panel:
                    if j != i:
                        co[i][j] += 1
            a = str(e.get('ai') or '')
            if a in st:
                t = st[a]
                t['a'] += 1
                t['c'] += 1 if e.get('cn') else 0
                t['r'] += 1 if e.get('rv') else 0
                if a not in panel:
                    t['y0'] = min(t['y0'] or y, y)
                    t['y1'] = max(t['y1'], y)
                for k in e.get('k') or []:
                    kc[a][k] += 1
                ops[a].append([court, e['i'], e.get('n') or '', e.get('d') or '', e.get('c') or '', 1 if e.get('cn') else 0,
                               1 if e.get('rv') else 0, (e.get('k') or [])[:3]])
    for pid, rec in info.items():
        t = st[pid]
        t['ct'] = dict(t['ct'].most_common())
        rec['s'] = t
        rec['k'] = kc[pid].most_common(6)
        rec['co'] = [[j, n] for j, n in co[pid].most_common(5)]

    out_dir = os.path.join(DOCS, 'circuit-judge')
    os.makedirs(out_dir, exist_ok=True)
    keep = set()
    for pid, L in ops.items():
        L.sort(key=lambda x: (x[3], str(x[1])), reverse=True)
        fn = os.path.join(out_dir, pid + '.js')
        keep.add(fn)
        with open(fn, 'w', encoding='utf-8', newline='') as f:
            f.write('window.CIRCUIT_JUDGE_OPS=window.CIRCUIT_JUDGE_OPS||{};window.CIRCUIT_JUDGE_OPS["' + pid + '"]='
                    + json.dumps(L, ensure_ascii=False, separators=(',', ':')) + ';')
    for fn in glob.glob(os.path.join(out_dir, '*.js')):
        if fn not in keep:
            os.remove(fn)
    with open(os.path.join(DOCS, 'circuit-judges-info.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.CIRCUIT_JUDGE_INFO=' + json.dumps({'dump': dump, 'j': dict(sorted(info.items(), key=lambda x: int(x[0])))},
                                                          ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{len(ops)} judges with authored opinions, {sum(len(v) for v in ops.values())} authored opinions')


if __name__ == '__main__':
    main()
