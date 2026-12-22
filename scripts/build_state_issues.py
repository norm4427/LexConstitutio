"""50-state surveys (#/states): build docs/data/state-issues.js from the hand-checked survey file data/state_issues.json.

Each state's stance in data/state_issues.json names the code sections it rests on and a short quotation from each.
This script checks every one against the statute text the site serves (R2 bucket "statutes"): the section must exist,
must not be repealed, and the quotation must appear in its text word for word (spacing and curly quotes aside).
If a check fails, report the problems and preserve the last successful map.

It then adds, for each classified state, the federal court of appeals decisions that cite those sections (the
citing references built by build_usc_cites.py), and for each circuit the decisions in docs/data/circuit-index that
cite the issue's leading Supreme Court cases ("anchors").

Usage:  python scripts/build_state_issues.py            (cache under data/raw/state_issues/)
        python scripts/build_state_issues.py --check    (verify only, write nothing)
"""
import gzip, html, json, os, re, sys, time, urllib.request, urllib.parse, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'state_issues.json')
OUT = os.path.join(ROOT, 'docs', 'data', 'state-issues.js')
CACHE = os.path.join(ROOT, 'data', 'raw', 'state_issues')
R2 = 'https://statutes.lexconstitutio.com/usc/'

STATES = {'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut',
          'DE': 'Delaware', 'DC': 'District of Columbia', 'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois',
          'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
          'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi', 'MO': 'Missouri', 'MT': 'Montana',
          'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
          'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania',
          'RI': 'Rhode Island', 'SC': 'South Carolina', 'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah',
          'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming'}
CIRCUIT = {'ca1': 'ME NH MA RI', 'ca2': 'NY VT CT', 'ca3': 'PA NJ DE', 'ca4': 'MD VA WV NC SC', 'ca5': 'TX LA MS', 'ca6': 'OH MI KY TN',
           'ca7': 'IL IN WI', 'ca8': 'MN IA MO AR NE SD ND', 'ca9': 'CA OR WA AZ NV ID MT AK HI', 'ca10': 'CO UT WY KS OK NM',
           'ca11': 'FL GA AL', 'cadc': 'DC'}
CIR_OF = {a: c for c, v in CIRCUIT.items() for a in v.split()}
CIR_STATES = {'ca1': 'Maine, Massachusetts, New Hampshire, Rhode Island and Puerto Rico', 'ca2': 'Connecticut, New York and Vermont',
              'ca3': 'Delaware, New Jersey, Pennsylvania and the Virgin Islands', 'ca4': 'Maryland, North Carolina, South Carolina, Virginia and West Virginia',
              'ca5': 'Louisiana, Mississippi and Texas', 'ca6': 'Kentucky, Michigan, Ohio and Tennessee', 'ca7': 'Illinois, Indiana and Wisconsin',
              'ca8': 'Arkansas, Iowa, Minnesota, Missouri, Nebraska, North Dakota and South Dakota',
              'ca9': 'Alaska, Arizona, California, Hawaii, Idaho, Montana, Nevada, Oregon, Washington, Guam and the Northern Mariana Islands',
              'ca10': 'Colorado, Kansas, New Mexico, Oklahoma, Utah and Wyoming', 'ca11': 'Alabama, Florida and Georgia', 'cadc': 'the District of Columbia'}
MAX_CC, MAX_CW = 12, 10


def fetch(path):
    dest = os.path.join(CACHE, path.replace('/', os.sep))
    if os.path.exists(dest):
        with open(dest, encoding='utf-8') as f:
            return f.read()
    err = None
    for i in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(R2 + path, headers={'Accept-Encoding': 'gzip', 'User-Agent': 'curl/8.5.0'}), timeout=60)
            b = r.read()
            if b[:2] == b'\x1f\x8b':
                b = gzip.decompress(b)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(b)
            return b.decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise
            if e.code == 404:
                return None
            err = e
        except Exception as e:
            err = e
        time.sleep(2 * (i + 1))
    raise RuntimeError(f'{path}: {err}')


def js_obj(src, marker='='):
    i = src.index(marker) + len(marker) if marker != '=' else src.rindex('=', 0, src.index('{')) + 1
    return json.loads(src[i:].rstrip().rstrip(';'))


def assign(src):
    """value of the last `X[...]=` assignment in a data file"""
    m = list(re.finditer(r'\]\s*=\s*', src))[-1]
    return json.loads(src[m.end():].rstrip().rstrip(';'))


TAG = re.compile(r'<[^>]+>')


def norm(s):
    s = html.unescape(TAG.sub('', s))
    s = s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace(' ', ' ').replace('–', '-').replace('—', '-')
    return re.sub(r'\s+', ' ', s).strip().lower()


def leaves(nodes, out):
    for x in nodes:
        if len(x) == 4 and isinstance(x[3], list):
            leaves(x[3], out)
        else:
            out.append(x)
    return out


_outl = {}


def section(t, k):
    if t not in _outl:
        src = fetch(f'data/t{t}.js')
        _outl[t] = {x[0]: x for x in leaves(assign(src)['tree'], [])} if src else {}
    leaf = _outl[t].get(k)
    if not leaf:
        return None
    sh = fetch(f'text/{t}/{leaf[-1]}.js')
    return assign(sh).get(k) if sh else None


def cite_label(J, t, k):
    tt = next((x for x in J['titles'] if x['t'] == t), {})
    if t.endswith('cons'):
        m = re.match(r'^([IVXL]+[A-Z]?\d?)-(.+)$', k)
        base = J.get('const') or tt.get('cite') or (J['name'] + ' Const.')
        am = re.match(r'^AM(\d+)-(.+)$', k)   # Arkansas's amendments
        if am:
            return f'{base} amend. {am.group(1)}, § {am.group(2)}'
        return f'{base} art. {m.group(1)}, § {m.group(2)}' if m else f'{base} § {k}'
    if J.get('key') == 'me' or t.startswith('me') and J['short'] == 'M.R.S.':
        return f"{tt.get('num', '')} M.R.S. § {k}"
    if J.get('codes'):
        c = tt.get('cite') or J.get('cite')
        return re.sub(r' {2,}', ' ', f"{c} {'' if tt.get('bare') else '§'} {k}")
    return f"{J.get('cite', J['short'])} {k}"


def year_of(s):
    """year the section was last amended, from its history list where the source gives one"""
    ys = [int(h[1]) for h in (s.get('hist') or []) if len(h) > 1 and str(h[1]).isdigit()]
    return max(ys) if ys else ''


def circuit_index():
    rows = {}
    for f in glob.glob(os.path.join(ROOT, 'docs', 'data', 'circuit-index', '*.js')):
        court = os.path.basename(f).split('-')[0]
        with open(f, encoding='utf-8') as fh:
            for r in assign(fh.read()):
                rows.setdefault(court, []).append(r)
    return rows


def main():
    check = '--check' in sys.argv
    with open(SRC, encoding='utf-8') as f:
        S = json.load(f)
    ST = js_obj(fetch('data/states.js'))
    with open(os.path.join(ROOT, 'docs', 'data', 'scotus.js'), encoding='utf-8') as f:
        sc = {c['id']: c for c in js_obj(f.read())['cases']}
    key_of = {}
    for a in STATES:
        k = a.lower()
        if k in ST:
            key_of[a] = k
    states = {}
    for a, n in STATES.items():
        J = ST.get(key_of.get(a, ''), {})
        e = {'n': n, 'cir': CIR_OF[a]}
        if J:
            e.update(key=key_of[a], short=J.get('short', ''), code=('the ' if not J.get('name', '').startswith('The') else '') + J.get('name', ''))
            if J.get('historical'):
                e['ed'] = f"This state's code on the site is a historical edition ({J.get('edition', '')}); later changes aren't reflected."
        states[a] = e
    cix = None
    out_issues, problems = {}, []
    for iid, I in S['issues'].items():
        o = {k: v for k, v in I.items() if k not in ('s', 'sc', 'anchors', 'pattern', 'u', 'kreq', 'minA')}
        o['u'] = dict(I.get('u') or {})   # left unclassified on purpose, with the reason shown to readers
        o['id'] = iid
        o['s'], o['cc'] = {}, {}
        stance_ids = {x['id'] for x in I['st']}
        for a, (sid, secs, *note) in I['s'].items():
            if sid not in stance_ids:
                problems.append(f'{iid} {a}: unknown stance {sid}')
                continue
            J = ST.get(key_of.get(a, ''))
            if not J:
                problems.append(f'{iid} {a}: no code on the site')
                continue
            none = any(st['id'] == sid and st.get('none') for st in I['st'])
            if not secs and not none:
                problems.append(f'{iid} {a}: positive stance without statutory evidence')
                continue
            rows, ok = [], True
            for t, k, q in secs:
                if not norm(q) or t not in {title['t'] for title in J.get('titles', [])}:
                    problems.append(f'{iid} {a}: missing quote or wrong title {t}/{k}')
                    ok = False
                    break
                s = section(t, k)
                if not s:
                    problems.append(f'{iid} {a}: {t}/{k} not found'); ok = False; break
                if s.get('st') in ('repealed', 'transferred', 'renumbered', 'omitted', 'reserved'):
                    problems.append(f'{iid} {a}: {t}/{k} is {s["st"]}'); ok = False; break
                body = norm(' '.join(b[2] for b in s.get('b', []) if len(b) > 2) + ' ' + ' '.join(
                    b[2] for v in (s.get('versions') or []) if isinstance(v, dict) for b in v.get('b', []) if len(b) > 2))
                if q and norm(q) not in body:
                    problems.append(f'{iid} {a}: quote not in {t}/{k}: {q[:80]}'); ok = False; break
                rows.append([t, k, cite_label(J, t, k), (s.get('h') or '').rstrip('.') if not (s.get('h') or '').endswith('…') else '', q, year_of(s)])
            if not ok:
                continue
            o['s'][a] = [sid, rows] + ([note[0]] if note and note[0] else [])
            # appeals decisions citing these sections
            seen, cc = set(), []
            for t, k, *_ in rows:
                c = fetch(f'cites/{t}/' + '/'.join(urllib.parse.quote(x.replace('~', '~~').replace(':', '~3A'), safe='') for x in k.split('/')) + '.js')
                if not c:
                    continue
                for r in assign(c).get('rows', []):
                    if r[0] == 'sc' or r[1] in seen:
                        continue
                    seen.add(r[1]); cc.append(r)
            cc.sort(key=lambda r: (-(r[5] or 0), r[2]), reverse=False)
            if cc:
                o['cc'][a] = [[r[0], r[1], r[2], r[3], r[4]] for r in cc[:MAX_CC]]
        # circuit decisions applying the anchor Supreme Court cases
        anchors = set(I.get('anchors') or [])
        o['cw'] = {}
        if anchors:
            if cix is None:
                cix = circuit_index()
            for court in CIRCUIT:
                kreq = I.get('kreq')   # constitutional provision the decision must involve (circuit-index 'k', e.g. am2)
                hits = [r for r in cix.get(court, []) if anchors & set(r.get('sc') or []) and len(anchors & set(r['sc'])) >= I.get('minA', 1) and (not kreq or any(str(x).startswith(kreq) for x in r.get('k') or []))]
                hits.sort(key=lambda r: (len(anchors & set(r['sc'])), r['d']), reverse=True)
                names, keep = set(), []
                for r in hits:   # one row per case name (rehearings and amended opinions repeat it)
                    nm = re.sub(r'\W+', ' ', r['n'].lower()).strip()
                    if nm not in names:
                        names.add(nm); keep.append(r)
                if keep:
                    o['cw'][court] = [[court, r['i'], r['d'], r['n'], r.get('c', '')] for r in keep[:MAX_CW]]
        o['sc'] = []
        for cid, why in I.get('sc', []):
            c = sc.get(cid)
            if not c:
                problems.append(f'{iid}: Supreme Court case {cid} not in scotus.js'); continue
            o['sc'].append([cid, c['n'], c.get('y') or (c.get('dec') or '')[:4], why])
        out_issues[iid] = o
        print(f'{iid}: {len(o["s"])} states classified; ' + ', '.join(f'{x["id"]} {sum(1 for v in o["s"].values() if v[0] == x["id"])}' for x in I['st']))
    for p in problems:
        print('  !', p)
    if problems:
        raise SystemExit(f'{len(problems)} survey check(s) failed. No output written.')
    if check:
        return
    D = {'built': datetime.date.today().isoformat(), 'cats': S['cats'], 'issues': out_issues, 'states': states, 'circuits': CIR_STATES}
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.STATE_ISSUES=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('wrote', OUT, os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
