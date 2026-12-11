"""Frozen forecasts and the forecast scorecard (storyboard: prediction scorecard).

Every forecast the site has published lives in the git history of docs/data/models.js. This script freezes the forecast
that was public at fixed points in each case's life and scores it once the Court decides:

  grant    the day certiorari was granted
  briefs   the day the respondent's merits brief was filed (both sides' main briefs in)
  preArg   the day before argument
  postArg  the first published forecast that uses the argument (models.js marks the case "arg")
  final    the day before the decision

For each stage the forecast is the last committed version of models.js on or before that day (no stage gets a forecast
from before the model existed, and no later version is ever used). Snapshots are appended to data/forecasts/OT<term>.jsonl,
one JSON object per line, never rewritten: each line carries the commit it was read from and the SHA-256 of the line
before it, so a changed or deleted line breaks the chain (`verify` checks this, and re-reads every snapshot from git).

Outcomes, in order of preference: data/forecasts/outcomes.tsv (hand corrections), the Supreme Court Database
(data/raw/scdb/csv, partyWinning) once a release covers the case, then the judgment line of the slip opinion cached by
build_votes.py (data/raw/slip/<term>_<docket>.txt: "..., reversed and remanded." before "delivered the opinion of the
Court"). Each justice's vote comes from docs/data/votes.js. Dismissed cases (DIGs) are not scored.

Output: docs/data/forecasts.js (window.FORECASTS: every case with its frozen snapshots, the outcome, and the scorecard by
stage against always-reverse and the past-split guess, plus calibration bins) for the Forecast record page (#/forecasts).

Run from the repo root:
  python scripts/forecasts.py            # snapshot (append new snapshots), then score
  python scripts/forecasts.py snapshot   # only append snapshots
  python scripts/forecasts.py score      # only rebuild docs/data/forecasts.js
  python scripts/forecasts.py verify     # check the hash chain and re-read every snapshot from git
scotus_daily.py runs it after each refresh. Plain script: no network, no model calls, standard library only.
"""
import csv, datetime, glob, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
MODELS, DOCKET, SCOTUS, VOTES = 'docs/data/models.js', 'docs/data/docket.js', 'docs/data/scotus.js', 'docs/data/votes.js'
OUTDIR, OUTCOMES, OUT = 'data/forecasts', 'data/forecasts/outcomes.tsv', 'docs/data/forecasts.js'
STAGES = [('grant', 'When the Court granted review'), ('briefs', 'When the merits briefs were in'),
          ('preArg', 'The day before argument'), ('postArg', 'First forecast after argument'),
          ('final', 'The day before the decision')]
STAGE_KEYS = [k for k, _ in STAGES]
TODAY = datetime.date.today()


# ------------------------------------------------------------------ helpers
def git(*args):
    r = subprocess.run(['git'] + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        raise SystemExit(f'git {" ".join(args)} failed: {r.stderr.strip()[-400:]}')
    return r.stdout


def parse_js(text):
    i = text.index('=')
    return json.loads(text[i + 1:].strip().rstrip(';'))


def load_js(path):
    return parse_js(open(path, encoding='utf-8').read()) if os.path.exists(path) else None


def save_js(path, name, data):
    open(path, 'w', encoding='utf-8', newline='').write(f'window.{name}=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')


def day(s):
    return datetime.date.fromisoformat(s[:10]) if s else None


_hist = {}


def versions(path):
    """[(commit, commit date as a date, author time ISO)] for a file, oldest first (committed versions only)."""
    if path not in _hist:
        rows = []
        for line in git('log', '--format=%H %cI', '--', path).splitlines():
            h, iso = line.split(' ', 1)
            rows.append((h, day(iso), iso))
        _hist[path] = rows[::-1]
    return _hist[path]


_blob = {}


def at(commit, path):
    key = (commit, path)
    if key not in _blob:
        try:
            _blob[key] = parse_js(git('show', f'{commit}:{path}'))
        except SystemExit:
            _blob[key] = None
    return _blob[key]


def version_on(dt):
    """The last committed models.js on or before date dt (end of that day), or None."""
    best = None
    for h, d, iso in versions(MODELS):
        if d <= dt:
            best = (h, d, iso)
    return best


def snapshot_of(M, cid, commit, cdate):
    """The forecast for one case in one models.js version, in a stable compact form."""
    c = next((x for x in M.get('cases', []) if x.get('id') == cid), None)
    if not c:
        return None
    votes = {}
    for jid, j in (M.get('j') or {}).items():
        p = next((v for k, v in j.get('pred') or [] if k == cid), None)
        if p is not None:
            votes[jid] = round(float(p), 4)
    s = {'commit': commit, 'asOf': cdate.isoformat(), 'model': M.get('generated'), 'ver': M.get('version'), 'votes': votes}
    if isinstance(c.get('pRev'), (int, float)):
        s['pRev'] = c['pRev']
    if isinstance(c.get('pUnan'), (int, float)):
        s['pUnan'] = c['pUnan']
    if c.get('dist'):
        s['dist'] = c['dist']
        s['top'] = c.get('top') or [max(range(len(c['dist'])), key=lambda r: c['dist'][r]), max(c['dist'])]
    elif isinstance(c.get('rev'), int) and isinstance(c.get('aff'), int):   # first model (Nov. 14, 2026): vote counts only
        s['top'] = [c['rev'], None]
    s['arg'] = bool(c.get('arg'))
    return s


# ------------------------------------------------------------------ case facts (current docket, else its last version in git)
_dk_cur = None


def docket_entry(cid):
    global _dk_cur
    if _dk_cur is None:
        D = load_js(DOCKET) or {'cases': []}
        _dk_cur = {c['id']: c for c in D['cases']}
    if cid in _dk_cur:
        return _dk_cur[cid]
    for h, _, _ in reversed(versions(DOCKET)):   # newest first; decided cases drop off the docket
        D = at(h, DOCKET)
        for c in (D or {}).get('cases', []):
            if c.get('id') == cid:
                _dk_cur[cid] = c
                return c
    _dk_cur[cid] = None
    return None


_decided = None


def decision_date(cid, dk):
    global _decided
    if _decided is None:
        S = load_js(SCOTUS) or {'cases': []}
        _decided = {}
        for c in S['cases']:
            if c.get('dec'):
                _decided[c['id']] = c
                if c.get('d'):
                    _decided.setdefault(('d', str(c['d']).lower()), c)
    c = _decided.get(cid) or _decided.get(('d', (dk or '').lower()))
    return (c or {}).get('dec'), c


def triggers(cid):
    """{stage: date} for the stages this case has reached, plus the decided scotus.js record if any."""
    e = docket_entry(cid) or {}
    t = {}
    if e.get('granted'):
        t['grant'] = day(e['granted'])
    resp = [b['date'] for b in e.get('briefs') or [] if b.get('k') == 'respondent' and b.get('date')]
    if resp:
        t['briefs'] = day(max(resp))
    arg = e.get('argued') or e.get('sched')
    if arg:
        t['preArg'] = day(arg) - datetime.timedelta(days=1)
    dk = e.get('d') or cid.split('/')[-1]
    dec, rec = decision_date(cid, dk)
    if dec:
        t['final'] = day(dec) - datetime.timedelta(days=1)
    # only stages whose day is over can be frozen
    t = {k: v for k, v in t.items() if v < TODAY}
    return t, e, dec, rec


# ------------------------------------------------------------------ the append-only log
def line_hash(line):
    return hashlib.sha256(line.encode('utf-8')).hexdigest()


def read_log(path):
    rows, prev = [], '0' * 64
    if os.path.exists(path):
        for n, line in enumerate(open(path, encoding='utf-8').read().splitlines(), 1):
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get('prev') != prev:
                raise SystemExit(f'{path} line {n}: hash chain broken (a line was changed, removed or reordered). Restore it from git; never edit this file.')
            prev = line_hash(line)
            rows.append(r)
    return rows, prev


def snapshot():
    cases = {}
    for h, d, _ in versions(MODELS):
        for c in (at(h, MODELS) or {}).get('cases', []):
            cases.setdefault(c['id'], c.get('n'))
    by_term = {}
    for cid in sorted(cases):
        by_term.setdefault(cid.split('/')[0], []).append(cid)
    os.makedirs(OUTDIR, exist_ok=True)
    added = 0
    for term, ids in sorted(by_term.items()):
        path = f'{OUTDIR}/OT{term}.jsonl'
        rows, prev = read_log(path)
        have = {(r['id'], r['stage']) for r in rows}
        new = []
        for cid in ids:
            t, e, dec, _ = triggers(cid)
            for stage, dt in t.items():
                if (cid, stage) in have:
                    continue
                v = version_on(dt)
                if not v:
                    continue   # the model did not exist yet on that day: no frozen forecast for this stage
                s = snapshot_of(at(v[0], MODELS), cid, v[0], v[1])
                if s:
                    new.append((dt.isoformat(), cid, stage, s))
            # postArg: the first version after the argument whose forecast uses it
            arg = e.get('argued')
            if arg and (cid, 'postArg') not in have:
                for h, d, _ in versions(MODELS):
                    if d > day(arg) and d < TODAY and (not dec or d < day(dec)):
                        s = snapshot_of(at(h, MODELS), cid, h, d)
                        if s and s['arg']:
                            new.append((d.isoformat(), cid, 'postArg', s))
                            break
        new.sort(key=lambda x: (x[0], x[1], STAGE_KEYS.index(x[2])))
        if not new:
            continue
        with open(path, 'a', encoding='utf-8', newline='') as f:
            for trig, cid, stage, s in new:
                rec = {'id': cid, 'n': cases[cid], 'stage': stage, 'trigger': trig, 'taken': TODAY.isoformat(), **s, 'prev': prev}
                line = json.dumps(rec, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
                f.write(line + '\n')
                prev = line_hash(line)
                added += 1
    print(f'snapshots: {added} new')
    return added


def verify():
    bad = 0
    for path in sorted(glob.glob(f'{OUTDIR}/OT*.jsonl')):
        rows, _ = read_log(path)   # raises on a broken chain
        for r in rows:
            M = at(r['commit'], MODELS)
            s = snapshot_of(M, r['id'], r['commit'], day(r['asOf'])) if M else None
            keep = {k: r.get(k) for k in ('pRev', 'pUnan', 'dist', 'votes', 'top')}
            if not s or any(s.get(k) != v for k, v in keep.items() if v is not None):
                bad += 1
                print(f'MISMATCH {path}: {r["id"]} {r["stage"]} (commit {r["commit"][:8]})')
        print(f'{path}: {len(rows)} snapshots, chain intact')
    print('verify:', 'all snapshots match git' if not bad else f'{bad} mismatches')
    return bad


# ------------------------------------------------------------------ outcomes
DISP = re.compile(r'\b(reversed|vacated|affirmed|dismissed)\b([^.]{0,120})\.', re.I)


def disposition(text):
    """'rev', 'aff', 'mixed' (affirmed in part, reversed or vacated in part: the petitioner won something) or 'dig',
    from the judgment line of a slip opinion's syllabus or, for a per curiam with no syllabus, its last paragraphs."""
    if not text:
        return None
    t = re.sub(r'\s+', ' ', text)
    i = t.find('delivered the opinion of the Court')
    window = t[max(0, i - 600):i] if i > 0 else ''
    if not window:   # per curiam: "The judgment of the ... is reversed ... It is so ordered."
        j = t.find('It is so ordered')
        window = t[max(0, j - 900):j] if j > 0 else t[-1500:]
    hits = [m.group(0).lower() for m in DISP.finditer(window)]
    if not hits:
        return None
    last = hits[-1]
    if 'dismissed' in last and not re.search(r'revers|vacat|affirm', last):
        return 'dig'
    rv, af = bool(re.search(r'revers|vacat', last)), 'affirm' in last
    return 'mixed' if rv and af else 'rev' if rv else 'aff' if af else None


def scdb_outcomes():
    """{(term, docket): partyWinning} from the Supreme Court Database files build_votes.py uses, when present."""
    out = {}
    for f in sorted(glob.glob('data/raw/scdb/csv/SCDB_*_justiceCentered_Docket.csv')):
        with open(f, encoding='latin-1', newline='') as h:
            for r in csv.DictReader(h):
                if r.get('partyWinning') in ('0', '1'):
                    out[(r.get('term'), (r.get('docket') or '').strip().lower())] = int(r['partyWinning'])
    return out


def outcomes():
    """{case id: outcome} for decided cases with a scorable result."""
    hand = {}
    if os.path.exists(OUTCOMES):
        with open(OUTCOMES, encoding='utf-8', newline='') as h:
            for r in csv.DictReader((l for l in h if not l.startswith('#')), delimiter='\t'):
                if r.get('id'):
                    hand[r['id'].strip()] = r
    V = load_js(VOTES) or {'j': [], 'c': {}}
    names = V['j']
    sc = scdb_outcomes()
    res = {}
    S = load_js(SCOTUS) or {'cases': []}
    for c in S['cases']:
        if not c.get('dec'):
            continue
        cid, src, kind = c['id'], None, None
        h = hand.get(cid)
        if h:
            kind, src = {'petitioner': 'rev', 'respondent': 'aff', 'mixed': 'mixed', 'dig': 'dig'}.get(h.get('winner', '').strip()), 'hand correction'
        if not kind and (str(c.get('t')), str(c.get('d') or '').lower()) in sc:
            kind, src = ('rev' if sc[(str(c.get('t')), str(c.get('d')).lower())] == 1 else 'aff'), 'Supreme Court Database'
        if not kind:
            p = f"data/raw/slip/{cid.replace('/', '_')}.txt"
            if os.path.exists(p):
                kind, src = disposition(open(p, encoding='utf-8', errors='replace').read()), 'slip opinion'
        if not kind:
            continue
        o = {'kind': kind, 'src': src, 'dec': c['dec']}
        v = V['c'].get(cid)
        if kind != 'dig' and v:
            maj, mnr = [names[i][1] for i, _ in v[2]], [names[i][1] for i, _ in v[3]]
            pet_won = kind in ('rev', 'mixed')
            o['votes'] = {j: int(pet_won) for j in maj} | {j: int(not pet_won) for j in mnr}
            o['r'] = len(maj) if pet_won else len(mnr)   # justices voting for the petitioner
            o['n'] = len(maj) + len(mnr)
        res[cid] = o
    return res


# ------------------------------------------------------------------ scoring
def score():
    snaps = {}
    for path in sorted(glob.glob(f'{OUTDIR}/OT*.jsonl')):
        rows, _ = read_log(path)
        for r in rows:
            snaps.setdefault(r['id'], {'n': r.get('n'), 's': {}})['s'][r['stage']] = r
    out = outcomes()
    M = load_js(MODELS) or {}
    emp = (M.get('calib') or {}).get('emp')        # past split frequencies, index = votes to reverse
    rev_base = (M.get('calib') or {}).get('revBase') or 2 / 3
    cases, per = [], {k: [] for k in STAGE_KEYS}
    for cid, x in sorted(snaps.items(), key=lambda kv: kv[0]):
        o = out.get(cid)
        e = docket_entry(cid) or {}
        row = {'id': cid, 'n': (decision_date(cid, e.get('d'))[1] or {}).get('n') or e.get('n') or x['n'],   # the Court's name, not the model file's
               'd': e.get('d') or cid.split('/')[-1], 'dec': (o or {}).get('dec') or decision_date(cid, e.get('d'))[0],
               'snaps': {k: {f: s[f] for f in ('trigger', 'taken', 'commit', 'asOf', 'model', 'pRev', 'pUnan', 'top', 'dist', 'votes', 'arg') if f in s} for k, s in x['s'].items()}}
        for s in row['snaps'].values():
            s['commit'] = s['commit'][:10]
        if o:
            row['out'] = {k: o[k] for k in ('kind', 'src', 'r', 'n', 'votes') if k in o}
        cases.append(row)
        if not o or o['kind'] == 'dig':
            continue
        y = 1 if o['kind'] in ('rev', 'mixed') else 0
        for k, s in x['s'].items():
            per[k].append((s, o, y))

    def summarize(items):
        if not items:
            return {'n': 0}
        z = {'n': len(items)}
        pr = [(s['pRev'], y) for s, o, y in items if s.get('pRev') is not None]
        if pr:
            z['win'] = round(sum((p >= 0.5) == bool(y) for p, y in pr) / len(pr), 4)
            z['brier'] = round(sum((p - y) ** 2 for p, y in pr) / len(pr), 4)
            z['nP'] = len(pr)
        sp = [(s, o) for s, o, y in items if s.get('top') and o.get('r') is not None and o.get('n') == 9]
        if sp:
            z['split'] = round(sum(s['top'][0] == o['r'] for s, o in sp) / len(sp), 4)
            pd = [s['dist'][o['r']] for s, o in sp if s.get('dist')]
            if pd:
                z['pSplit'] = round(sum(pd) / len(pd), 4)
            z['nSplit'] = len(sp)
        un = [(s['pUnan'], o) for s, o, y in items if s.get('pUnan') is not None and o.get('r') is not None]
        if un:
            z['unanBrier'] = round(sum((p - (o['r'] in (0, o['n']))) ** 2 for p, o in un) / len(un), 4)
        vv = [(p, o['votes'][j]) for s, o, y in items for j, p in (s.get('votes') or {}).items() if j in (o.get('votes') or {})]
        if vv:
            z['votes'] = round(sum((p >= 0.5) == bool(v) for p, v in vv) / len(vv), 4)
            z['voteBrier'] = round(sum((p - v) ** 2 for p, v in vv) / len(vv), 4)
            z['nVotes'] = len(vv)
        # baselines on the same cases
        ys = [y for s, o, y in items]
        z['base'] = {'reverse': {'win': round(sum(ys) / len(ys), 4), 'brier': round(sum((rev_base - y) ** 2 for y in ys) / len(ys), 4)}}
        if emp and sp:
            g = max(range(len(emp)), key=lambda r: emp[r])
            z['base']['past'] = {'split': round(sum(o['r'] == g for s, o in sp) / len(sp), 4), 'pSplit': round(sum(emp[o['r']] for s, o in sp) / len(sp), 4), 'guess': g}
        return z

    board = {k: summarize(v) for k, v in per.items()}
    # calibration of the headline stage: each case's latest frozen forecast before the decision
    head = []
    for cid, x in snaps.items():
        o = out.get(cid)
        if not o or o['kind'] == 'dig':
            continue
        s = next((x['s'][k] for k in reversed(STAGE_KEYS) if k in x['s'] and x['s'][k].get('pRev') is not None), None)
        if s:
            p, y = s['pRev'], 1 if o['kind'] in ('rev', 'mixed') else 0
            head.append((max(p, 1 - p), int((p >= 0.5) == bool(y))))
    bins = []
    for lo in (0.5, 0.6, 0.7, 0.8, 0.9):
        b = [(p, h) for p, h in head if lo <= p < lo + 0.1 or (lo == 0.9 and p == 1)]
        if b:
            bins.append([lo, round(lo + 0.1, 1), len(b), round(sum(p for p, _ in b) / len(b), 4), round(sum(h for _, h in b) / len(b), 4)])
    board['latest'] = summarize([(next(x['s'][k] for k in reversed(STAGE_KEYS) if k in x['s']), out[cid], 1 if out[cid]['kind'] in ('rev', 'mixed') else 0)
                                 for cid, x in snaps.items() if cid in out and out[cid]['kind'] != 'dig'])
    first = min((h[1] for h in versions(MODELS)), default=None)
    data = {'updated': TODAY.isoformat(), 'firstModel': first.isoformat() if first else None, 'stages': STAGES, 'order': M.get('order'),
            'src': 'Forecasts: this site’s vote model. Outcomes: the Supreme Court Database and the Court’s slip opinions.',
            'emp': emp, 'revBase': rev_base, 'cases': cases, 'score': board, 'calib': bins}
    old = load_js(OUT)   # keep the old date when nothing else changed, so a daily run commits nothing
    if old and {k: v for k, v in old.items() if k != 'updated'} == json.loads(json.dumps({k: v for k, v in data.items() if k != 'updated'})):
        data['updated'] = old.get('updated') or data['updated']
    save_js(OUT, 'FORECASTS', data)
    dec = sum(1 for c in cases if c.get('out') and c['out']['kind'] != 'dig')
    print(f'wrote {OUT}: {len(cases)} cases with frozen forecasts, {dec} decided and scored; latest-forecast record {board["latest"]}')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if cmd in ('snapshot', 'all'):
        snapshot()
    if cmd in ('score', 'all'):
        score()
    if cmd == 'verify':
        sys.exit(1 if verify() else 0)
