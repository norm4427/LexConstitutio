"""50-state surveys, more issues (owner, Dec 17 2026): the local model (qwen3:8b, num_ctx 8192, think false, JSON schema)
sorts each state into a stance on the issues queued in data/state_issues_queue.json, from the state's own code text.

Steps (all resumable):
  1. corpus: every state code section on the site (R2 bucket "statutes": data/states.js -> data/t<title>.js -> text/<t>/<n>.js)
     saved as plain text in data/raw/state_issues_llm/corpus/<title>.<shard>.jsonl.gz. About 700 MB, 14,000 shards; no GPU.
  2. candidates: for each issue, the issue's 'pattern' regex is run over the whole of each state's code (repealed sections
     skipped). Sections are ranked: a heading that matches the issue's 'rank' regex first, then other heading matches, then text that
     matches it, then number of matches. The top 6 go to the model as excerpts (windows around the matches, about 6,500 characters in all).
     A state with no matching section anywhere in its code is stored as "no match" without asking the model.
  3. the model reads the issue question, the stance definitions and the excerpts, and answers with a stance (or "unclear"),
     the section that shows it and one sentence copied from that section.
Mechanical checks before a result counts as "ok": the stance is one of the issue's stances; for any stance other than the
issue's "none" stance, the section must be one of the candidates and the quote (at least 30 characters) must appear in that
section's full text word for word (spacing, case and curly quotes aside). Anything else is kept with ok=false and a reason,
so it is not asked again; --retry-failed asks those again. A proposed absence always needs human review.

Output (review store, NOT live): data/raw/state_issues_llm/results.jsonl, one row per issue and state. Nothing reaches the
site from here: a session spot-checks the review (--report writes data/raw/state_issues_llm/review.md) and moves checked rows
into data/state_issues.json, then runs build_state_issues.py (which checks every quote against the code text again).
Caveat for the review: some state codes on the site are incomplete or historical editions, so "no match" or "none" can be
wrong for them (see the notes in data/state_issues.json); such states are left unclassified with a note.

data/raw/state_issues_llm/PAUSED stops the job at the next answer and keeps it from starting. Retries timeouts; never
records them as skips. The last log line "finished all issues" tells the local job watchdog it is done.
  python scripts/local_llm_state_issues.py [--issue ID] [--state XX] [--limit N] [--cands] [--report] [--retry-failed]
                                           [--corpus-dir DIR]
"""
import concurrent.futures as cf, gzip, html, json, os, re, sys, time, urllib.request
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_issues as bsi  # noqa: E402  (fetch from R2 with cache, outline helpers, norm, state names)

ROOT = bsi.ROOT
OUT = os.path.join(ROOT, 'data', 'raw', 'state_issues_llm')
QUEUE = os.path.join(ROOT, 'data', 'state_issues_queue.json')
RES, PAUSED, REVIEW = os.path.join(OUT, 'results.jsonl'), os.path.join(OUT, 'PAUSED'), os.path.join(OUT, 'review.md')
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
MAXCHARS, PER_SEC, TOPN, WIN = 6500, 1400, 6, 450
TAG = re.compile(r'<[^>]+>')

SYSTEM = """You read excerpts from one state's statutes and decide which stance the state's code takes on a policy question.
Use ONLY the excerpts. Do not use what you remember about the state's law.
Answer with:
- stance: the id of the one stance whose description the excerpts show, or "unclear" if the excerpts do not clearly show any
  stance (for example: the excerpts only mention the topic in passing, or describe a narrow exception, or conflict);
- key: the section number, exactly as written in brackets before the excerpt, that shows the stance;
- quote: one sentence or clause copied word for word from that excerpt that shows the stance (at least eight words);
- why: one short sentence explaining how the quote shows the stance.
{none}"""
NONE_HINT = 'If the excerpts show that the state has no such provision, use stance "{n}" and leave key and quote empty.'
SCHEMA = {'type': 'object', 'properties': {'stance': {'type': 'string'}, 'key': {'type': 'string'}, 'quote': {'type': 'string'},
                                           'why': {'type': 'string'}}, 'required': ['stance', 'key', 'quote', 'why']}


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def plain(s):
    return html.unescape(TAG.sub('', s))


# ---------- 1. corpus ----------
def title_states():
    ST = bsi.js_obj(bsi.fetch('data/states.js'))
    t2s = {}
    for key, J in ST.items():
        for t in J.get('titles', []):
            t2s[t['t']] = key
    return ST, t2s


def corpus_job(cdir, t, n):
    out = os.path.join(cdir, f'{t}.{n}.jsonl.gz')
    if os.path.exists(out):
        return 1
    path = f'text/{t}/{n}.js'
    src = bsi.fetch(path)
    if src is None:
        return 0
    try:
        d = bsi.assign(src)
    except (ValueError, IndexError) as e:   # a truncated or odd shard must not kill the whole job; retried next run
        log(f'corpus: skipped unreadable shard {path} ({e.__class__.__name__}); will retry next run')
        try:
            os.remove(os.path.join(bsi.CACHE, path.replace('/', os.sep)))
        except OSError:
            pass
        return 0
    with gzip.open(out + '.tmp', 'wt', encoding='utf-8') as f:
        for k, s in d.items():
            body = ' '.join(plain(b[2]) for b in s.get('b', []) if len(b) > 2)
            f.write(json.dumps({'t': t, 'k': k, 'h': s.get('h', ''), 'st': s.get('st', ''), 'x': body}, ensure_ascii=False) + '\n')
    os.replace(out + '.tmp', out)
    try:  # the corpus keeps the text; the raw shard cache is not needed again
        os.remove(os.path.join(bsi.CACHE, path.replace('/', os.sep)))
    except OSError:
        pass
    return 1


def build_corpus(cdir, t2s):
    os.makedirs(cdir, exist_ok=True)
    jobs, missing_titles = [], []
    for t in t2s:
        src = bsi.fetch(f'data/t{t}.js')
        if not src:
            missing_titles.append(t)
            continue
        jobs += sorted({(t, x[-1]) for x in bsi.leaves(bsi.assign(src)['tree'], [])})
    todo = [j for j in jobs if not os.path.exists(os.path.join(cdir, f'{j[0]}.{j[1]}.jsonl.gz'))]
    if todo:
        log(f'corpus: {len(jobs) - len(todo)} of {len(jobs)} shards on disk, fetching {len(todo)}')
    done = 0
    with cf.ThreadPoolExecutor(6) as ex:   # r2.dev rate-limits above ~8 parallel requests
        for r in ex.map(lambda j: corpus_job(cdir, *j), todo):
            done += r
            if done % 1000 == 0:
                log(f'corpus: {done} of {len(todo)} fetched')
    missing = [j for j in jobs if not os.path.exists(os.path.join(cdir, f'{j[0]}.{j[1]}.jsonl.gz'))]
    if missing or missing_titles:
        raise RuntimeError(f'Incomplete corpus: {len(missing_titles)} missing outlines and {len(missing)} missing shards. Resume before classifying.')
    log(f'corpus ready: {len(jobs)} shards')


# ---------- 2. candidates ----------
def _scan_file(args):
    path, issues = args
    pats = {i: (re.compile(I['pattern'], re.I), re.compile(I.get('rank') or r'$^', re.I), I.get('kw') or []) for i, I in issues.items()}
    out = []
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            low = line.lower()
            want = [i for i, p in pats.items() if not p[2] or any(w in low for w in p[2])]
            if not want:
                continue
            r = None
            for i in want:
                P, R, _ = pats[i]
                if not P.search(line):
                    continue
                r = r or json.loads(line)
                if r['st']:   # repealed, reserved, expired
                    break
                hits = len(P.findall(r['x']))
                hh = bool(P.search(r['h']))
                if not hits and not hh:
                    continue
                score = (1000 if hh else 0) + (1500 if R.search(r['h']) else 0) + (100 if R.search(r['x']) else 0) + min(hits, 50)
                out.append((i, score, r['t'], r['k'], r['h'], r['x']))
    return out


def scan(cdir, t2s, issues):
    """one pass over the corpus for all issues: {iid: {state: [(score, t, k, h, text)]}}"""
    found = {i: defaultdict(list) for i in issues}
    files = [os.path.join(cdir, f) for f in sorted(os.listdir(cdir))
             if f.endswith('.jsonl.gz') and t2s.get(f.rsplit('.', 3)[0], 'us') != 'us']
    import multiprocessing as mp
    with mp.Pool(max(1, min(4, (os.cpu_count() or 2) - 1))) as pool:   # CPU only; leaves a core free
        for rows in pool.imap_unordered(_scan_file, [(f, issues) for f in files], chunksize=40):
            for i, *c in rows:
                found[i][t2s[c[1]]].append(tuple(c))
    for i in found:
        for st in found[i]:
            found[i][st].sort(key=lambda c: (-c[0], c[1], c[2]))
    return found


def excerpt(P, text):
    spans = [m.span() for m in P.finditer(text)][:3]
    if not spans:
        return text[:PER_SEC]
    parts, last = [], -1
    for a, b in spans:
        s, e = max(0, a - WIN), min(len(text), b + WIN)
        if s <= last:
            continue
        s2 = text.rfind('. ', 0, s)    # start at a sentence where one is near
        s = s2 + 2 if s2 >= 0 and s - s2 < 200 else s
        parts.append(('…' if s > 0 else '') + text[s:e] + ('…' if e < len(text) else ''))
        last = e
    return ' '.join(parts)[:PER_SEC]


def prompt(I, state_name, P, cands):
    stances = '\n'.join(f'- "{s["id"]}": {s["d"]}' for s in I['st'])
    head = f'State: {state_name}\nQuestion: {I["q"]}\nStances:\n{stances}\n\nExcerpts from the state code:\n'
    body, used = '', []
    for c in cands[:TOPN]:
        piece = f'\n[{c[2]}] {c[3]}\n{excerpt(P, c[4])}\n'
        if len(head) + len(body) + len(piece) > MAXCHARS and used:
            break
        body += piece
        used.append(c)
    return head + body, used


# ---------- 3. model and checks ----------
def ask(I, text):
    sysmsg = SYSTEM.replace('{none}', NONE_HINT.replace('{n}', I['none']) if I.get('none') else '')
    schema = json.loads(json.dumps(SCHEMA))
    schema['properties']['stance']['enum'] = [s['id'] for s in I['st']] + ['unclear']
    body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False, 'format': schema,
                       'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': sysmsg}, {'role': 'user', 'content': text}]}).encode()
    wait = 30
    while True:   # retry timeouts and a busy server; never record them as skips
        try:
            req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=3600) as r:
                return json.loads(json.load(r)['message']['content'])
        except (TimeoutError, OSError, urllib.error.URLError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code == 500:
                err = e.read().decode('utf-8', 'replace')[:200]
                if 'repeat' in err:      # qwen loops on some inputs: record, don't spin
                    return {'stance': 'unclear', 'key': '', 'quote': '', 'why': 'model error: ' + err}
            log(f'  model not answering ({e}); retry in {wait}s')
            time.sleep(wait)
            wait = min(wait * 2, 600)
        except json.JSONDecodeError:
            return {'stance': 'unclear', 'key': '', 'quote': '', 'why': 'model returned bad JSON'}


def check(I, res, used):
    ids = {s['id'] for s in I['st']}
    s = res.get('stance', '')
    if s == 'unclear':
        return False, 'model: unclear'
    if s not in ids:
        return False, f'unknown stance {s!r}'
    if I.get('none') and s == I['none']:
        return False, 'absence needs review of the full code'
    cs = matching(res, used)
    if not cs:
        return False, 'section not among the excerpts'
    q = bsi.norm(res.get('quote') or '').strip(' .…"')
    if len(q) < 30:
        return False, 'quote too short'
    hits = [c for c in cs if q in bsi.norm(c[4])]
    if len({c[1] for c in hits}) > 1:
        return False, 'quote and section match multiple titles'
    if not hits:
        return False, 'quote not word for word'
    return True, ''


def matching(res, used):
    """candidates with the section number the model named (two titles of one code can share a number); the one holding
    the quote first"""
    k = (res.get('key') or '').strip().strip('[]').lstrip('§ ').strip()   # the prompt shows keys as [key]; the model echoes the brackets
    q = bsi.norm(res.get('quote') or '').strip(' .…"')
    cs = [c for c in used if c[2] == k]
    return sorted(cs, key=lambda c: not (q and q in bsi.norm(c[4])))


def load_results():
    R = {}
    if os.path.exists(RES):
        with open(RES, encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    R[(r['issue'], r['state'])] = r
    return R


REVIEW_FLAGS = {
    'MO': 'partial code', 'LA': 'partial code', 'PA': 'partial code',
    'CO': 'check 2025 changes', 'RI': 'check 2025 changes', 'AZ': 'check code coverage',
}


def research(iid):
    """Independent research leads. Never send these answers to the model."""
    path = os.path.join(ROOT, 'data', 'state_issue_review', iid + '.json')
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    rows = {row['state']: row for row in data['rows']}
    if data['issue'] != iid or len(rows) != len(data['rows']) or not rows.keys() <= bsi.STATES.keys():
        raise ValueError(f'Invalid research file: {path}')
    return rows


def find_sources(cdir, t2s, issues):
    """Offline independent search. Scan by jurisdiction and verbatim excerpt,
    including sections missed by the model's keyword search and top-six cutoff.
    """
    wanted = defaultdict(list)
    found = {i: defaultdict(list) for i in issues}
    for iid in issues:
        for state, lead in research(iid).items():
            if lead.get('quote'):
                wanted[state.lower()].append((iid, bsi.norm(lead['quote'])))
    for name in sorted(os.listdir(cdir)):
        if not name.endswith('.jsonl.gz'):
            continue
        title = name.rsplit('.', 3)[0]
        state = t2s.get(title)
        if not wanted.get(state):
            continue
        with gzip.open(os.path.join(cdir, name), 'rt', encoding='utf-8') as f:
            for line in f:
                record = json.loads(line)
                if record['t'] != title:
                    raise ValueError(f'Wrong title in {name}')
                if record.get('st'):
                    continue
                body = bsi.norm(record['x'])
                for iid, q in wanted[state]:
                    if q in body:
                        found[iid][state].append((0, title, record['k'], record['h'], record['x']))
    return found


def evidence(lead, candidates):
    """Report matching sections even if they fell outside the model prompt."""
    q = bsi.norm(lead.get('quote', ''))
    if not q:
        return ''
    hits = sorted({(c[1], c[2]) for c in candidates if q in bsi.norm(c[4])})
    if not hits:
        return 'check section manually (no candidate quote match)'
    links = ', '.join(f'{t} § {k}' for t, k in hits)
    return ('ambiguous matches ' if len(hits) > 1 else 'quote found in ') + links


def report(issues, found=None):
    R = load_results()
    out = ['# Local-model review of queued state issues', '',
           'These rows are unpublished. A text match checks wording only. Review the full section and effective date before assigning a stance.',
           'A missing row, an unsuccessful search or a suggested absence requires a manual check.', '']
    for iid, I in issues.items():
        leads = research(iid)
        rows = {st: row for (i, st), row in R.items() if i == iid}
        out += [f'## {I["n"]} ({iid})', '', I['q'], '',
                f'{len(rows)} model records for {len(bsi.STATES)} jurisdictions. {len(leads)} independent research leads.', '',
                '| State | Model | Check | Section | Quote or reason | Independent review |',
                '|---|---|---|---|---|---|']
        for state in sorted(bsi.STATES):
            r = rows.get(state, {'reason': 'not run'})
            q = ' '.join((r.get('quote') or '').replace('|', '/').split())
            why = r.get('reason') or ''
            stance = '' if why == 'no matching section' else r.get('stance', '')
            if stance and stance == I.get('none'):
                why = 'absence needs review of the full code'
            caution = REVIEW_FLAGS.get(state, '')
            if state == 'VT' and iid == 'permitless-carry':
                caution = 'review Vermont by hand'
            lead = leads.get(state)
            ref = ''
            if lead:
                if lead['stance'] == 'hold':
                    caution = ' / '.join(filter(None, [caution, 'hold for manual review']))
                elif stance and stance != lead['stance']:
                    caution = ' / '.join(filter(None, [caution, 'stance conflict']))
                ref = f"[{lead['cite']}]({lead['url']}) · {lead['stance']} · {lead['note']}"
                if lead.get('context'):
                    ref += f" [Context]({lead['context']})"
                if lead.get('quote'):
                    ref += ' “' + lead['quote'] + '”'
                    if found is not None:
                        candidates = found[iid].get(state.lower(), [])
                        result = evidence(lead, candidates)
                        ref += ' · ' + result
                        if not result.startswith('quote found in '):
                            caution = ' / '.join(filter(None, [caution, 'check match']))
                        elif r.get('ok') and not any(
                                c[1] == r.get('t') and c[2] == (r.get('key') or '').strip('[]§ ')
                                and bsi.norm(lead['quote']) in bsi.norm(c[4]) for c in candidates):
                            caution = ' / '.join(filter(None, [caution, 'different section']))
            why = ' / '.join(filter(None, [why, caution]))
            status = 'matched' if r.get('ok') and q and not why else 'review'
            out.append(f"| {state} | {stance} | {status} | {r.get('t', '')} {r.get('key', '')} | "
                       f"{q}{' — ' + why if why else ''} | {ref} |")
        out.append('')
    with open(REVIEW, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))
    log(f'review written: {REVIEW}')


def main():
    args = sys.argv[1:]

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default
    os.makedirs(OUT, exist_ok=True)
    with open(QUEUE, encoding='utf-8') as f:
        issues = json.load(f)['issues']
    if opt('--issue'):
        issues = {opt('--issue'): issues[opt('--issue')]}
    names = {a.lower(): n for a, n in bsi.STATES.items()}
    if '--report' in args and not opt('--corpus-dir'):
        report(issues)
        return
    if os.path.exists(PAUSED) and '--report' not in args:
        log('paused by flag', PAUSED)
        return
    if '--report' in args:
        # Recheck a local corpus without downloading anything or starting Ollama.
        with open(os.path.join(bsi.CACHE, 'data', 'states.js'), encoding='utf-8') as f:
            ST = bsi.js_obj(f.read())
        t2s = {t['t']: key for key, j in ST.items() for t in j.get('titles', [])}
        report(issues, find_sources(opt('--corpus-dir'), t2s, issues))
        return
    ST, t2s = title_states()
    cdir = opt('--corpus-dir', os.path.join(OUT, 'corpus'))
    if not opt('--corpus-dir'):
        build_corpus(cdir, t2s)
    log('scanning the corpus for candidate sections')
    found = scan(cdir, t2s, issues)
    states = sorted(ST)
    if opt('--state'):
        states = [opt('--state').lower()]
    if '--cands' in args:
        for iid in issues:
            for st in states:
                c = found[iid].get(st, [])
                print(iid, st.upper(), len(c), ' | '.join(f'{x[2]} {x[3][:50]}' for x in c[:4]))
        return
    R = load_results()
    retry = '--retry-failed' in args
    limit = int(opt('--limit', 10 ** 9))
    n = 0
    for iid, I in issues.items():
        P = re.compile(I['pattern'], re.I)
        for st in states:
            key = (iid, st.upper())
            if key in R:
                previous = R[key]
                positive = previous.get('ok') and previous.get('stance') != I.get('none')
                still_empty = previous.get('reason') == 'no matching section' and not found[iid].get(st)
                if not retry or positive or still_empty:
                    continue
            if n >= limit:
                log(f'stopped at --limit {limit}')
                return
            if os.path.exists(PAUSED):
                log('paused by flag', PAUSED)
                return
            cands = found[iid].get(st, [])
            row = {'issue': iid, 'state': st.upper(), 'ncand': len(cands), 'at': time.strftime('%Y-%m-%d')}
            if not cands:
                row.update(stance='', ok=False, reason='no matching section')
            else:
                text, used = prompt(I, names.get(st, st.upper()), P, cands)
                res = ask(I, text)
                ok, why = check(I, res, used)
                c = (matching(res, used) or [None])[0]
                row.update(stance=res.get('stance', ''), key=c[2] if c else res.get('key', ''), t=c[1] if c else '', quote=res.get('quote', ''),
                           why=res.get('why', ''), ok=ok, reason=why, cands=[[x[1], x[2]] for x in used])
            with open(RES, 'a', encoding='utf-8') as f:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
            R[key] = row
            n += 1
            log(f"{iid} {st.upper()}: {row['stance'] or '-'} {'ok' if row['ok'] else 'NOT OK: ' + row['reason']}")
    report(issues, found)
    log(f'finished all issues ({n} answers this run)')


if __name__ == '__main__':
    main()
