"""Daily Supreme Court refresh: argument audio, new decisions and opinion PDFs for the current and prior Term.

Plain script, no model calls. Steps:
  1. scripts/docket.sh (Oyez lists for this Term and last, argument calendars, docket pages, transcript list), plus the
     Court's argument-audio list and slip-opinion lists, then perl scripts/build_docket.pl -> docs/data/docket.js
  2. docket.js: a case counts as argued (so the case page plays the Court's mp3) only once its audio is on the Court's
     argument-audio list; a case argued today whose audio is not posted yet waits for the next run
  3. scotus.js: decided cases from those two Terms that the site does not list yet are added (same fields as
     build_extras.pl); listed cases from those Terms get a missing decision date, opinion PDF, holding or transcript.
     Everything else in scotus.js is left exactly as it is.
  4. Frozen forecasts: scripts/forecasts.py appends any newly due snapshot to data/forecasts/OT<term>.jsonl and rebuilds
     docs/data/forecasts.js (the Forecast record page); run again after build_votes.py when there are new decisions.
     Then scripts/emergency_fetch.py: new and still-open emergency applications -> docs/data/emergency.js, and
     scripts/cert_watch.py --daily: order lists, new and acted-on petitions -> docs/data/certwatch*.js (the Petitions page; the header
     search is rebuilt when they change).
  5. If docket.js, scotus.js, the forecasts or the emergency docket changed: sh scripts/stamp.sh, python scripts/fix_text.py, commit only those files (and
     docs/index.html if it had no one else's edits) plus, when scotus.js changed, the rebuilt doctrine lists and Doctrines panels
     (build_doctrines.py, build_case_doctrines.py, build_article_doctrines.py), feeds and downloads (build_votes.py, build_feeds.py, build_downloads.py)
     and the case lookup (build_case_index.py); the header search (build_search_v2.py) whenever scotus.js or docket.js changed, so
     it lists new decisions and this Term's pending cases; opinion text for any decided case still without it
     (build_opinions_slip.py --all, which uploads to R2 and rewrites op-index.js); git pull --rebase, git push.
The case page reads opinions, dissents and opinion-announcement audio live from Oyez once a case is listed.
Run from anywhere:  python scripts/scotus_daily.py   (--no-commit to build only)
"""
import datetime, hashlib, html, json, os, re, subprocess, sys, urllib.request
import court_list   # the Court's own list of decisions

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
# One refresh at a time (a Windows task and a Claude task may both fire): an exclusive lock the OS drops when this process ends.
os.makedirs('data/raw/docket', exist_ok=True)
_lockf = open('data/raw/docket/refresh.lock', 'a+')
try:
    if os.name == 'nt':
        import msvcrt; _lockf.seek(0); msvcrt.locking(_lockf.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl; fcntl.flock(_lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    print('RESULT: another Supreme Court refresh is already running; skipped', flush=True); sys.exit(0)
SH = r'C:\Program Files\Git\bin\sh.exe' if os.name == 'nt' else 'sh'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
D = 'data/raw/docket'
DOCKET, SCOTUS, INDEX = 'docs/data/docket.js', 'docs/data/scotus.js', 'docs/index.html'
ASOF = 'docs/data/asof.js'   # "Data as of" dates, rewritten by stamp.sh
today = datetime.date.today()
TERM = today.year if today.month >= 10 else today.year - 1
TERMS = (TERM - 1, TERM)
log = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    log.append(s)
    print(s, flush=True)


def run(cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if check and r.returncode:
        raise SystemExit(f'FAILED: {" ".join(cmd)}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}')
    return r


failed = []   # steps that did not finish; the run ends with exit code 1 when there are any, after publishing what did work


def step(script, outputs, *args):
    """Run one builder. If it fails, its files go back to the published copies, so half-built data is never committed."""
    r = run([sys.executable, 'scripts/' + script, *args], check=False)
    if r.returncode:
        failed.append(script)
        for p in outputs:   # one at a time: git refuses the whole list when one path is not tracked
            run(['git', 'checkout', '--', p], check=False)
    return r


def finish():
    if failed:
        say('FAILED STEPS:', ', '.join(dict.fromkeys(failed)))
    sys.exit(1 if failed else 0)


def fetch(url, path):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            data = r.read()
        open(path, 'wb').write(data)
        return data.decode('utf-8', 'replace')
    except Exception as e:
        say('  fetch failed', url, type(e).__name__)
        return open(path, encoding='utf-8', errors='replace').read() if os.path.exists(path) else ''


def load_js(path):
    s = open(path, encoding='utf-8').read()
    i = s.index('=')
    return s[:i + 1], json.loads(s[i + 1:].rstrip().rstrip(';'))


def save_js(path, head, data):
    with open(path + '.part', 'w', encoding='utf-8', newline='') as f:
        f.write(head + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
    os.replace(path + '.part', path)


def digest(path):
    return hashlib.sha1(open(path, 'rb').read()).hexdigest() if os.path.exists(path) else ''


def strip(s):
    s = re.sub(r'<[^>]+>', ' ', s or '')
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


# ------------------------------------------------------------------ 1. fetch and build the docket
before = {p: digest(p) for p in (DOCKET, SCOTUS)}
index_dirty = bool(run(['git', 'status', '--porcelain', '--', INDEX]).stdout.strip())
asof_dirty = bool(run(['git', 'status', '--porcelain', '--', ASOF]).stdout.strip())
say(f'OT{TERM}: refreshing docket (docket.sh)')
run([SH, 'scripts/docket.sh'])
os.makedirs('data/raw/scotus', exist_ok=True)
audio_html = fetch(f'https://www.supremecourt.gov/oral_arguments/argument_audio/{TERM}', f'{D}/audio-{TERM}.html')
audio = {m.lower() for m in re.findall(rf'audio/{TERM}/([0-9A-Za-z-]+)', audio_html)}
slip = {}   # docket -> {pdf, h, dec}
for t in TERMS:
    page = fetch(f'https://www.supremecourt.gov/opinions/slipopinion/{t % 100:02d}', f'data/raw/scotus/slip-{t % 100:02d}.html')
    for row in re.findall(r'<tr>(.*?)</tr>', page, re.S):
        td = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        m = re.search(r"href='(/opinions/\d+pdf/[^']+\.pdf)'[^>]*?title=\"([^\"]*)\"", row, re.S)
        if len(td) < 4 or not m:
            continue
        dm = re.match(r'(\d\d)/(\d\d)/(\d\d)', strip(td[1]))
        slip.setdefault(strip(td[2]).lower(), {'pdf': 'https://www.supremecourt.gov' + m.group(1), 'h': strip(m.group(2)),
                                               'dec': f'20{dm.group(3)}-{dm.group(1)}-{dm.group(2)}' if dm else None})
tr = {}
for m in re.finditer(r"argument_transcripts/(\d{4})/([^'\"\s>]+\.pdf)['\"]?[^>]*>\s*([0-9A-Za-z-]+)\s*<", open(f'{D}/transcripts.html', encoding='utf-8', errors='replace').read()):
    tr.setdefault(m.group(3).lower(), f'https://www.supremecourt.gov/oral_arguments/argument_transcripts/{m.group(1)}/{m.group(2)}')
say(f'  audio posted for {len(audio)} OT{TERM} cases; {len(slip)} slip opinions; {len(tr)} transcripts')
r = run(['perl', 'scripts/build_docket.pl'])
say('  build_docket:', (r.stdout.strip().splitlines() or [''])[-1])

def add_cert_grants():
    """docket.js lists the Term's cases from Oyez, which adds a newly granted case days or weeks after the Court grants it. Petitions
    the cert watch (docs/data/certwatch.js, from the Court's docket pages and order lists) shows as granted since June 1 of this
    Term's year, not decided (scotus.js) and not listed yet are added as granted cases with the Court's docket and
    questions-presented links. Returns the dockets added."""
    try:
        cw = json.loads(open('docs/data/certwatch.js', encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
        sc = json.loads(open(SCOTUS, encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
    except Exception as e:
        say('  certwatch grants: not read:', e)
        return []
    h, K = load_js(DOCKET)
    have = {(c.get('d') or '').lower() for c in K['cases']} | {(c.get('d') or '').lower() for c in sc['cases']}
    added = []
    for x in cw.get('p', []):
        if x.get('st') != 'G' or (x.get('sd') or '') < f'{TERM}-06-01' or x['d'].lower() in have:
            continue
        page = f"data/raw/certwatch/dockets/{x['d']}.html"
        qp = None
        if os.path.exists(page):
            m = re.search(r'href="?(?:\.\./)*qp/([\w-]+qp\.pdf)', open(page, encoding='utf-8', errors='replace').read(), re.I)
            qp = 'https://www.supremecourt.gov/qp/' + m.group(1) if m else None
        e = {'amici': [], 'briefs': [], 'd': x['d'], 'docket': f"https://www.supremecourt.gov/docket/docketfiles/html/public/{x['d']}.html",
             'granted': x['sd'], 'id': f"{TERM}/{x['d']}", 'n': x['n'], 't': str(TERM)}
        if qp:
            e['qp'] = qp
        K['cases'].append(e)
        added.append(x['d'])
    if added:
        save_js(DOCKET, h, K)
    return added


_cg = add_cert_grants()
say('  granted on the Court\'s docket, not yet in the Oyez list (added from the cert watch):', ', '.join(_cg) or 'none')

# ------------------------------------------------------------------ 2. argued = audio posted
head, dk = load_js(DOCKET)
iso = today.isoformat()
for c in dk['cases']:
    d = (c.get('d') or '').lower()
    if d in audio and not c.get('argued') and (c.get('sched') or iso) <= iso:
        c['argued'] = c.get('sched') or iso
    elif c.get('argued') and c['argued'] >= iso and d not in audio:
        del c['argued']   # argued today (or not yet argued), recording not posted yet
argued_week = [c for c in dk['cases'] if c.get('argued') and (today - datetime.date.fromisoformat(c['argued'])).days < 7]
save_js(DOCKET, head, dk)
say('  argued in the last 7 days, audio on the case page:', ', '.join(f"{c['d']} ({c['argued']})" for c in argued_week) or 'none')

# ------------------------------------------------------------------ 3. scotus.js: new decisions, missing PDFs
# Area tags (same rules as scripts/build_extras.pl and CASE_TAGS in docs/app.js; keep the three identical). Words are matched
# whole where a longer word would mislead ("notwithstanding", "injury", "research", "races"), "privacy" inside a statute's name
# ("Video Privacy Protection Act") is not the constitutional right, removal of a case to federal court is not removal of an
# officer, and federal habeas alone is criminal procedure, not national security.
TAGS = [('speech', r'first amendment|free speech|freedom of speech|freedom of the press|expressive|\bspeech'),
        ('religion', r'establishment clause|free exercise|religio'), ('guns', r'second amendment|firearm|bear arms|\bguns?\b'),
        ('equality', r'equal protection|discriminat|\brac(?:es?|ial\w*)\b|segregat|affirmative action|sex-based|gender'),
        ('dueprocess', r'due process|privacy(?![\w ]{0,25}\bact\b)|abortion|marriage|liberty interest|parental'),
        ('crimpro', r'fourth amendment|fifth amendment|sixth amendment|eighth amendment|\bsearch|seizure|miranda|counsel|\bjury\b|cruel and unusual|death penalty|self-incrimination|confrontation|double jeopardy'),
        ('federalism', r'tenth amendment|sovereign immunity|eleventh amendment|commerce clause|preempt|federalism|state sovereignty'),
        ('seppowers', r'separation of powers|appointments clause|removal|executive power|president|nondelegation|delegat|congress(?:ional)? power'),
        ('admin', r'\bagency|administrative|chevron|environmental protection agency|federal communications commission|regulation'),
        ('article3', r'\bstanding\b|article iii|jurisdiction|\bmoot|justiciab'),
        ('voting', r'voting|election|ballot|redistricting|gerrymander|apportion|campaign'),
        ('takings', r'\btakings?\b|just compensation|eminent domain'),
        ('citizenship', r'immigra|citizenship|deport|\balien|asylum|tribal|\bindian'),
        ('security', r'war powers|military|detain|guantanamo|national security')]
CASE_REMOVAL = r'\bremov\w* (?:the |a |an |this |his |her |their )?(?:case|action|suit|claims?|lawsuit|proceeding)s?\b|\bremov\w* (?:it )?(?:to|from) (?:federal|state) court|federal[- ]officer removal|removal statute|notice of removal|28 U\.? ?S\.? ?C\.? §+ ?14(?:41|42|43|45|47|53)'


def area_tags(text):
    text = re.sub(CASE_REMOVAL, ' ', text, flags=re.I)
    return [k for k, rx in TAGS if re.search(rx, text, re.I)]


shead, S = load_js(SCOTUS)
by_id = {c['id']: c for c in S['cases']}
from_court = {((c.get('d') or '').lower(), c.get('dec')) for c in S['cases'] if c.get('s') == 1 and c['id'][:5] != 'scdb/'}   # added below, on an earlier run
added, filled = [], []
for t in TERMS:
    p = f'{D}/oyez-{t}.json'
    try:
        oy = json.load(open(p, encoding='utf-8'))
    except Exception:
        say('  no Oyez list for', t)
        continue
    for c in oy:
        m = re.search(r'/cases/(.+)$', c.get('href') or '')
        if not m:
            continue
        cid, dkt = m.group(1), (c.get('docket_number') or '').lower()
        ev = {e['event']: e['dates'][-1] for e in c.get('timeline') or [] if e and e.get('dates')}
        s = slip.get(dkt)
        dec = datetime.datetime.fromtimestamp(ev['Decided'], datetime.timezone.utc).date().isoformat() if ev.get('Decided') else None
        dec = (s or {}).get('dec') or dec   # the Court's own date first: Oyez had Trump v. Slaughter a month late
        old = by_id.get(cid)
        if old:   # fill what a later run can now supply; never overwrite, except a date the Court's own list contradicts
            ch = [k for k, v in (('dec', dec), ('pdf', s and s['pdf']), ('h', s and s['h']), ('tr', tr.get(dkt))) if v and not old.get(k)]
            if s and s['dec'] and old.get('dec') and old['dec'] != s['dec']:
                ch.append('dec')
            for k in ch:
                old[k] = {'dec': dec, 'pdf': s and s['pdf'], 'h': s and s['h'], 'tr': tr.get(dkt)}[k]
            if 'dec' in ch:
                old['y'] = int(dec[:4])
            if ch:
                srt = dict(sorted(old.items()))
                old.clear()
                old.update(srt)
                filled.append(f"{old['n']} (+{','.join(ch)})")
            continue
        if not dec:
            continue   # still pending: it is on the docket page
        if (dkt, dec) in from_court:
            continue   # listed already, under the other Term
        o = {'id': cid, 'n': strip(c.get('name')), 't': c.get('term'), 'd': c.get('docket_number'), 'dec': dec, 'y': int(dec[:4])}
        if c.get('question'):
            o['q'] = strip(c['question'])
        if c.get('description'):
            o['ds'] = strip(c['description'])
        if ev.get('Argued'):
            o['arg'] = 1
        cit = c.get('citation') or {}
        if cit.get('volume'):
            o['cit'] = f"{cit['volume']} U.S. {cit.get('page') or '___'}"
        if c.get('justia_url'):
            o['ju'] = c['justia_url']
        if s:
            o['pdf'], o['h'] = s['pdf'], s['h']
        if tr.get(dkt):
            o['tr'] = tr[dkt]
        text = ' '.join(x for x in (o['n'], o.get('q'), o.get('ds'), o.get('h')) if x)
        tg = area_tags(text)
        if tg:
            o['tg'] = tg
        if re.search(r'constitution|amendment|clause|bill of rights', text, re.I):
            o['con'] = 1
        o = dict(sorted(o.items()))
        S['cases'].insert(0, o)
        by_id[cid] = o
        added.append(f"{o['n']} ({dec})")
for t in TERMS:     # unsigned decisions Oyez leaves out, from the Court's own list
    p = f'data/raw/scotus/slip-{t % 100:02d}.html'
    page = open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''
    hold = (today - datetime.timedelta(days=14)).isoformat()   # give Oyez two weeks: its record has the question and the argument
    for o in court_list.missing(page, t % 100, S['cases']):
        if o['dec'] <= hold:
            S['cases'].insert(0, o)
            by_id[o['id']] = o
            added.append(f"{o['n']} ({o['dec']})")
    filled += [by_id[i]['n'] for i in court_list.fill(page, t % 100, S['cases']) if i in by_id]
if added or filled:
    S['cases'].sort(key=lambda c: c.get('dec') or '', reverse=True)
    save_js(SCOTUS, shead, S)
say('  new decisions added:', '; '.join(added) or 'none')
say('  cases updated:', '; '.join(filled) or 'none')

# ------------------------------------------------------------------ 4. frozen forecasts
FORECASTS = ['data/forecasts', 'docs/data/forecasts.js']


def run_forecasts():
    r = step('forecasts.py', FORECASTS)
    say('  forecasts.py:', ' | '.join(r.stdout.strip().splitlines()[-2:]) if r.returncode == 0 else 'FAILED ' + (r.stderr or r.stdout).strip()[-300:])
    return bool(run(['git', 'status', '--porcelain', '--'] + FORECASTS).stdout.strip())


EMERGENCY = 'docs/data/emergency.js'


def emergency_files():
    """emergency.js plus the per-Term files and their index (emergency_fetch.py writes all three for the current Term)."""
    import glob as _g
    return [EMERGENCY, 'docs/data/emergency-index.js'] + sorted(p.replace(os.sep, '/') for p in _g.glob('docs/data/emergency/*.js'))


def run_emergency():
    r = step('emergency_fetch.py', emergency_files())
    say('  emergency_fetch.py:', ' | '.join(r.stdout.strip().splitlines()[-2:]) if r.returncode == 0 else 'FAILED ' + (r.stderr or r.stdout).strip()[-300:])
    return os.path.exists(EMERGENCY) and bool(run(['git', 'status', '--porcelain', '--'] + emergency_files()).stdout.strip())


CERTWATCH = ['docs/data/certwatch.js', 'docs/data/certwatch-links.js']


def certwatch_files():
    import glob as _g
    return CERTWATCH + sorted(p.replace(os.sep, '/') for p in _g.glob('docs/data/certwatch-20*.js'))


def run_certwatch():
    """Cert watch (scripts/cert_watch.py --daily): new order lists, new petitions and the pending petitions they acted on, then
    the Petitions page data. Returns True if any certwatch file changed."""
    if not os.path.exists('data/raw/certwatch/state.json') or os.environ.get('LC_CERTWATCH_READY') == '0':   # 0: the GitHub Actions walk is unfinished
        say('  cert_watch.py: first walk not run yet; skipped')
        return False
    r = step('cert_watch.py', certwatch_files(), '--daily')
    say('  cert_watch.py:', ' | '.join(r.stdout.strip().splitlines()[-2:]) if r.returncode == 0 else 'FAILED ' + (r.stderr or r.stdout).strip()[-300:])
    return bool(run(['git', 'status', '--porcelain', '--'] + certwatch_files()).stdout.strip())


OPINDEX = 'docs/data/op-index.js'


def run_opinions():
    """Opinion text for the case page's Opinion tab: any decided case since 2014 whose Court PDF is linked but whose text is not
    in op-index.js yet (new decisions above, or one a previous run could not finish) is fetched from supremecourt.gov, parsed and
    uploaded to R2 by build_opinions_slip.py --all. Returns True if op-index.js changed."""
    sys.path.insert(0, os.path.join(ROOT, 'scripts'))
    try:
        import build_opinions_slip as bs
        todo = [c['id'] for c, u in bs.targets() if not os.path.exists(f"{bs.OUT}/{c['id'].replace('/', '_')}.js")]
    except Exception as e:
        say('  opinion text: could not list targets:', e)
        return False
    if not todo:
        return False
    old = digest(OPINDEX)
    r = run([sys.executable, 'scripts/build_opinions_slip.py', '--all'], check=False)
    tail = ' | '.join((r.stdout + r.stderr).strip().splitlines()[-3:])
    say(f'  opinion text for {len(todo)} case(s):', ('FAILED ' if r.returncode else '') + tail)
    return digest(OPINDEX) != old


RULINGS = 'site-data/rulings'


def run_rulings():
    """New opinions on orders (dissents from denials and the like), from the Court's own list, added to the Shorter rulings page."""
    if not os.path.exists(RULINGS + '/index.js'):
        return False
    r = step('short_rulings_pdf.py', [], '--new')
    if not r.returncode:
        r = step('build_short_rulings.py', [RULINGS], '--daily')
    say('  shorter rulings:', 'FAILED ' + (r.stderr or r.stdout).strip()[-300:] if r.returncode else (r.stdout.strip().splitlines() or [''])[-1])
    return bool(run(['git', 'status', '--porcelain', '--', RULINGS]).stdout.strip())


# ------------------------------------------------------------------ 5. stamp, fix, commit, push
changed = [p for p in (DOCKET, SCOTUS) if digest(p) != before[p]]
fc_changed = run_forecasts()
em_changed = run_emergency()
cw_changed = run_certwatch()
_cg2 = add_cert_grants()   # grants from today's order lists
if _cg2:
    say('  added after the cert watch run:', ', '.join(_cg2))
    if DOCKET not in changed:
        changed.append(DOCKET)
op_changed = run_opinions()
ru_changed = run_rulings()
if not changed and not fc_changed and not em_changed and not op_changed and not cw_changed and not ru_changed:
    say('RESULT: no changes; nothing committed')
    finish()
derived = []
if digest(SCOTUS) != before[SCOTUS]:   # new decisions: refresh the Atom feeds and open-data downloads that list them (README: build_feeds.py, build_downloads.py)
    # build_votes.py first: each new opinion's lineup (who joined, wrote, dissented) comes from its PDF, then Oyez
    # then the doctrine pages' lists (build_doctrines.py; a new decision keeps the doctrines matched to it at grant, from
    # data/pending_doctrines.json or the question presented) and the case and article pages' Doctrines panels, before the
    # feeds, whose doctrine feeds and follow alerts read the full lists
    for sc, out in (('build_votes.py', ['docs/data/votes.js']),
                    ('build_doctrines.py', ['docs/data/doctrines.js', 'docs/data/doctrines-index.js', 'docs/data/doctrine-lists']),
                    ('build_case_doctrines.py', ['docs/data/case-doctrines']),
                    ('build_article_doctrines.py', ['docs/data/art-doctrines']),
                    ('build_feeds.py', ['docs/feeds', 'docs/data/feeds.js', 'docs/data/follow']),
                    ('build_downloads.py', ['docs/downloads', 'docs/data/downloads.js']),
                    ('build_author_forecast.py', ['docs/data/authors.js'])):
        r = step(sc, out)
        if r.returncode:
            say(f'  {sc}: FAILED, published files kept:', (r.stderr or r.stdout).strip()[-300:])
            continue
        say(f'  {sc}:', ' | '.join(r.stdout.strip().splitlines()[-4:]) if sc == 'build_votes.py' else (r.stdout.strip().splitlines() or [''])[-1])
        derived += out
    vs = open('docs/data/votes.js', encoding='utf-8').read()
    vc = json.loads(vs[vs.index('=') + 1:].rstrip().rstrip(';'))['c']
    novote = [c['n'] for c in S['cases'] if c.get('dec', '') >= str(datetime.date.today() - datetime.timedelta(days=365)) and c['id'] not in vc]
    say('  decided cases still without votes:', '; '.join(novote) or 'none')
    fc_changed = run_forecasts() or fc_changed   # new decisions and lineups: score them
if changed or cw_changed:
    # the header search (docs/data/sx) lists every decided case (caseindex.js) and this Term's pending docket (docket.js),
    # so it is rebuilt whenever either changes. build_case_index.py needs the local Oyez cache (data/raw/oyez/cases) for
    # conclusions and facts; without it the summaries would thin out, so it is skipped there and only the search is rebuilt.
    steps = (['build_case_index.py', 'build_seo.py'] if SCOTUS in changed and os.path.isdir('data/raw/oyez/cases') else []) + ['build_search_v2.py']   # build_search_v2.py also lists notable petitions (certwatch.js)
    if SCOTUS in changed and 'build_case_index.py' not in steps:
        say('  no Oyez cache: caseindex.js not rebuilt, so new decisions stay out of search')
    for sc in steps:
        r = step(sc, ['docs/data/caseindex.js', 'docs/data/casesum'] if sc == 'build_case_index.py'
                 else ['docs/case', 'docs/sitemaps', 'docs/sitemap.xml'] if sc == 'build_seo.py' else ['docs/data/sx'])
        say(f'  {sc}:', 'FAILED ' + r.stderr.strip()[-300:] if r.returncode else (r.stdout.strip().splitlines() or [''])[0])
        if r.returncode:
            break
        derived += (['docs/data/caseindex.js', 'docs/data/casesum'] if sc == 'build_case_index.py'
                    else ['docs/case', 'docs/sitemaps', 'docs/sitemap.xml'] if sc == 'build_seo.py' else ['docs/data/sx'])   # build_seo.py: static case pages for search engines
    # the MCP server's case search (scripts/build_mcp_data.py, workers/mcp) is built from caseindex.js
    if 'docs/data/caseindex.js' in derived:
        r = step('build_mcp_data.py', ['docs/data/mcp'])
        say('  build_mcp_data.py:', 'FAILED ' + (r.stderr or r.stdout).strip()[-300:] if r.returncode else (r.stdout.strip().splitlines() or [''])[0])
        if not r.returncode:
            derived.append('docs/data/mcp')
# small per-case files (scripts/build_case_shards.py): a case page's header and Overview show before scotus.js arrives
if SCOTUS in changed:
    r = step('build_case_shards.py', ['docs/data/case', 'docs/data/scotus-lite.js', 'docs/data/scotus-first.js'])
    say('  build_case_shards.py:', 'FAILED ' + (r.stderr or r.stdout).strip()[-300:] if r.returncode else (r.stdout.strip().splitlines() or [''])[0])
    if not r.returncode:
        derived += ['docs/data/case', 'docs/data/scotus-lite.js', 'docs/data/scotus-first.js']
if op_changed or SCOTUS in changed:      # the Opinions box on case pages
    r = step('build_opinion_authors.py', ['docs/data/op-who'])
    say('  build_opinion_authors.py:', 'FAILED ' + (r.stderr or r.stdout).strip()[-300:] if r.returncode else r.stdout.strip())
    if not r.returncode:
        derived.append('docs/data/op-who')
# pending cases by doctrine and circuit split (scripts/build_pending.py): from docket.js, scotus.js and the petitions
PENDING = 'docs/data/pending.js'
if changed or cw_changed:
    r = step('build_pending.py', [PENDING])
    say('  build_pending.py:', 'FAILED ' + (r.stderr or r.stdout).strip()[-300:] if r.returncode else (r.stdout.strip().splitlines() or [''])[0])
    if not r.returncode and run(['git', 'status', '--porcelain', '--', PENDING]).stdout.strip():
        derived.append(PENDING)
# the home page's coming arguments (scripts/build_home_court.py), cut from docket.js
if DOCKET in changed:
    r = step('build_home_court.py', ['docs/data/home-court.js'])
    say('  build_home_court.py:', 'FAILED ' + (r.stderr or r.stdout).strip()[-300:] if r.returncode else r.stdout.strip())
    if not r.returncode:
        derived.append('docs/data/home-court.js')
st = run([SH, 'scripts/stamp.sh'], check=False)
if st.returncode:   # a list for another page could not be rebuilt: say so, but still publish the Court's news
    failed.append('stamp.sh')
    say('  stamp.sh:', (st.stderr or st.stdout).strip()[-300:])
run([sys.executable, 'scripts/fix_text.py'])
if SCOTUS in changed:      # stamp.sh rebuilt the cases that Guide, statute and game pages name (scripts/build_page_picks.py)
    derived += ['docs/data/picks', 'docs/data/statute-cases', 'docs/data/on-day']
changed = [p for p in (DOCKET, SCOTUS) if run(['git', 'status', '--porcelain', '--', p]).stdout.strip()]
cw_changed = cw_changed and bool(run(['git', 'status', '--porcelain', '--'] + certwatch_files()).stdout.strip())
if not changed and not fc_changed and not em_changed and not op_changed and not cw_changed and not ru_changed:
    say('RESULT: no changes after fix_text; nothing committed')
    finish()
if '--no-commit' in sys.argv:
    say('RESULT: built (not committed):', ', '.join(changed))
    finish()
files = changed + derived + ([RULINGS] if ru_changed else []) + (FORECASTS if fc_changed else []) + ([OPINDEX] if op_changed else []) + ([f for f in emergency_files() if os.path.exists(f)] if em_changed else []) + (certwatch_files() if cw_changed else []) + ([] if index_dirty else [INDEX]) + ([] if asof_dirty or not os.path.exists(ASOF) else [ASOF])
parts = (['audio for ' + ', '.join(c['d'] for c in argued_week)] if DOCKET in changed and argued_week else []) + \
        ([f'{len(added)} new decision(s)'] if added else []) + ([f'{len(filled)} case(s) updated'] if filled else []) + (['frozen forecasts'] if fc_changed else []) + (['emergency docket'] if em_changed else []) + (['petitions' ] if cw_changed else []) + (['opinion text'] if op_changed else []) + (['opinions on orders'] if ru_changed else [])
msg = f"Supreme Court daily refresh: {'; '.join(parts) or 'docket updates'}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
run(['git', 'add', '--'] + files)
run(['git', 'commit', '-m', msg, '--'] + files)
pull = run(['git', 'pull', '--rebase', '--autostash'], check=False)
if pull.returncode:
    run(['git', 'rebase', '--abort'], check=False)
    say('  git pull --rebase failed (other sessions may have uncommitted edits):', (pull.stderr or pull.stdout).strip()[-300:])
push = run(['git', 'push'], check=False)
say('RESULT: committed', ', '.join(files), '|', 'pushed' if push.returncode == 0 else 'PUSH FAILED: ' + push.stderr.strip()[-300:])
if push.returncode:
    failed.append('git push')
finish()
