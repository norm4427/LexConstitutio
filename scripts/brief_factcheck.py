"""Fact-check local-model AI case briefs without Claude: database checks plus narrow local-model checks.

The Sonnet review of 269 local briefs (Dec 14 2026, data/raw/aibriefs/review/) found errors in about 2 of 3: wrong
outcome, wrong or invented dissents, wrong opinion author, misstated holdings and facts. This script tries to catch
those errors on the owner's PC:

  database checks (exact, instant), against the Supreme Court Database's justice-level rows:
    disposition  what the brief says the Court did (affirmed / reversed / vacated / dismissed) vs SCDB caseDisposition
    author       "Justice X delivered the opinion" vs SCDB majOpinWriter
    dissent      a justice the brief calls a dissenter who voted with the majority; a dissent in a unanimous case;
                 "unanimous" / "no dissent" where SCDB records dissenting votes; a concurrence by a dissenter
    bench        a "Justice X" in procedure/separate/disposition who did not sit on the case
    vote         a stated split ("5-4", "7 to 2") that differs from SCDB majVotes-minVotes
  local-model check (qwen3:8b, one narrow request per brief, answers must quote the opinion verbatim):
    holding, facts, procedure: each "supported" / "contradicted" / "not_found" against the opinion excerpt

Usage (repo root):
  python scripts/brief_factcheck.py --eval-db          database checks on the 269 reviewed briefs' original text;
                                                       prints how many bad briefs they catch and how many good ones
                                                       they wrongly flag
  python scripts/brief_factcheck.py --eval-model [N]   local-model check on the reviewed briefs (resumable cache
                                                       data/raw/aibriefs/factcheck/model_eval.json), then the same report
  python scripts/brief_factcheck.py --report           combined report from the caches (no model calls)
"""
import csv, glob, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import brief_disposition as BD

REVIEW = 'data/raw/aibriefs/review'
OUT = 'data/raw/aibriefs/factcheck'
MODEL_CACHE = f'{OUT}/model_eval.json'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
FIELDS = ['facts', 'procedure', 'question', 'holding', 'reasoning', 'separate', 'disposition']

# ---------------------------------------------------------------- SCDB (justice-centred rows -> case records)
_cases = None


def norm(s):
    return re.sub(r'[^a-z]', '', (s or '').lower())


def scdb_cases():
    global _cases
    if _cases is None:
        _cases = {}
        for f in BD.CSV:
            with open(f, encoding='latin-1', newline='') as fh:
                for r in csv.DictReader(fh):
                    cid = r['caseId']
                    c = _cases.get(cid)
                    if c is None:
                        c = _cases[cid] = {'disp': r['caseDisposition'], 'maj': r['majOpinWriter'], 'majVotes': r['majVotes'],
                                           'minVotes': r['minVotes'], 'decisionType': r['decisionType'], 'justices': {}}
                    elif c.get('src_done'):
                        continue
                    if r['justice']:
                        c['justices'][r['justice']] = {'name': r['justiceName'], 'vote': r['vote']}
            for c in _cases.values():   # the legacy file wins; skip duplicate rows from the modern file
                c['src_done'] = True
    return _cases


def surname_key(scdb_name):
    return norm(re.sub(r'\d+$', '', scdb_name))


def who(name, case):
    """SCDB justice id on this case's bench whose name ends with `name` (a surname from the brief), else None."""
    n = norm(name)
    if len(n) < 4:
        return None
    hits = [j for j, v in case['justices'].items() if surname_key(v['name']).endswith(n)]
    return hits[0] if len(hits) == 1 else None


def on_any_bench(name):
    n = norm(name)
    return any(surname_key(v['name']).endswith(n) for c in scdb_cases().values() for v in c['justices'].values())


JNAME = r"(?:Chief\s+)?Justices?\s+((?:Mc|Mac|O')?[A-Z][a-zA-Z'\-]+(?:(?:,\s*|\s+and\s+|,\s+and\s+)(?:Justice\s+)?(?:Mc|Mac|O')?[A-Z][a-zA-Z'\-]+)*)"
NAMES_IN = re.compile(r"(?:Mc|Mac|O')?[A-Z][a-zA-Z'\-]+")
NOT_NAMES = {'Justice', 'Justices', 'Chief', 'and', 'The', 'Court', 'Associate', 'Mr', 'Supreme'}


def names_after_justice(text):
    out = []
    for m in re.finditer(JNAME, text):
        for n in NAMES_IN.findall(m.group(1)):
            if n not in NOT_NAMES:
                out.append(n)
    return out


def clauses(text):
    return [c for c in re.split(r'(?<=[.;])\s+|\s+(?:while|whereas|but)\s+|,\s+with\s+', text) if c.strip()]


DISSENT = re.compile(r'\bdissent', re.I)
NO_DISSENT = re.compile(r'\bno (?:dissent|dissenting|separate opinion)|\bunanimous|\bwithout (?:a )?dissent', re.I)
CONCUR = re.compile(r'\bconcurr', re.I)
AUTHOR = re.compile(r'(?:Chief\s+)?Justice\s+((?:Mc|Mac|O\')?[A-Z][a-zA-Z\'\-]+)\s+(?:delivered|wrote|authored|announced)\b')
AUTHOR2 = re.compile(r'opinion(?: of the Court)?,?\s+(?:was\s+)?(?:written|delivered|authored)\s+by\s+(?:Chief\s+)?Justice\s+((?:Mc|Mac|O\')?[A-Z][a-zA-Z\'\-]+)')
SPLIT = re.compile(r'\b(\d)\s*(?:-|–|to)\s*(\d)\b(?=[^.]{0,30}\b(?:vote|decision|majority|ruling|margin|split)|)', re.I)
VOTE_CTX = re.compile(r'(?:vote of|by a|in a|decided)\s+(\d)\s*(?:-|–|to)\s*(\d)\b|\b(\d)\s*(?:-|–)\s*(\d)\s+(?:vote|decision|majority|ruling)', re.I)
DISMISS = re.compile(r'\b(?:dismiss(?:ed|es|ing)?|denied|deny|denies)\b', re.I)


def db_checks(cid, b):
    """List of (kind, detail) problems found against SCDB. Empty list = nothing contradicts the database."""
    case = scdb_cases().get(cid.split('/', 1)[1] if cid.startswith('scdb/') else cid)
    if not case:
        return [('nodata', 'case not in SCDB')]
    issues = []
    # disposition
    st, detail = BD.check(cid, b)
    if st == 'contradiction':
        issues.append(('disposition', detail))
    else:
        try:
            code = int(float(case['disp']))
        except ValueError:
            code = None
        got = BD.brief_outcome(b)
        first = re.split(r'(?<=[.;])\s', (b.get('disposition') or '').strip(), maxsplit=1)[0]
        if code == 9 and got in ('affirmed', 'reversed') and not DISMISS.search(BD.LOWER.sub(' ', first)):
            issues.append(('disposition', f'brief: {got}; SCDB: petition denied or appeal dismissed'))
        if code in (2, 3, 4, 5, 8) and got is None and DISMISS.search(BD.LOWER.sub(' ', first)) and not re.search(r'revers|affirm|vacat', first, re.I):
            issues.append(('disposition', f'brief: dismissed/denied; SCDB: {BD.LABEL.get(code)}'))
    text_all = ' '.join(b.get(f) or '' for f in FIELDS)
    # author
    authors = set(AUTHOR.findall(text_all)) | set(AUTHOR2.findall(text_all))
    maj = case['maj']
    for a in authors:
        j = who(a, case)
        if maj and j and j != maj:
            issues.append(('author', f'brief: {a}; SCDB: {case["justices"].get(maj, {}).get("name", maj)}'))
        elif not maj and j and case['decisionType'] in ('2', '6'):
            issues.append(('author', f'brief: {a}; SCDB: per curiam'))
    # dissent / concurrence against each justice's vote
    try:
        minv = int(case['minVotes'] or 0)
    except ValueError:
        minv = 0
    narrative = ' '.join(b.get(f) or '' for f in ('procedure', 'separate', 'disposition', 'holding'))
    sep = b.get('separate') or ''
    claims_dissent = any(DISSENT.search(c) and not re.search(r'\bno\s+dissent|\bwithout\s+(?:a\s+)?dissent|\bnot?\s+dissent', c, re.I)
                         for c in clauses(narrative))
    if claims_dissent and minv == 0 and case['justices']:
        issues.append(('dissent', 'brief describes a dissent; SCDB records no dissenting votes'))
    if minv > 0 and NO_DISSENT.search(narrative) and not claims_dissent:
        issues.append(('dissent', f'brief says unanimous/no dissent; SCDB: {case["majVotes"]}-{case["minVotes"]}'))
    for c in clauses(narrative):
        names = names_after_justice(c)
        if not names:
            continue
        d, k = bool(DISSENT.search(c)), bool(CONCUR.search(c))
        for n in names:
            j = who(n, case)
            if not j:
                continue
            vote = case['justices'][j]['vote']
            if d and not k and vote in ('1', '3', '4') and not re.search(r'\bin part\b|\bfrom the part\b|\bpartial', c, re.I):
                issues.append(('dissent', f'{n} called a dissenter; SCDB: voted with the majority'))
            elif k and not d and vote == '2':
                issues.append(('dissent', f'{n} called concurring; SCDB: dissented'))
    # dissenters SCDB records that the brief never mentions as dissenting
    named = set()
    for c in clauses(narrative):
        if DISSENT.search(c):
            named |= {who(n, case) for n in names_after_justice(c)} - {None}
    scdb_diss = {j for j, v in case['justices'].items() if v['vote'] == '2'}
    if scdb_diss and not claims_dissent:
        issues.append(('dissent-missing', f'brief names no dissent; SCDB: {case["majVotes"]}-{case["minVotes"]}'))
    elif scdb_diss - named and named:
        issues.append(('dissent-missing', 'SCDB dissenters not named: ' + ', '.join(case['justices'][j]['name'] for j in scdb_diss - named)))
    # bench: names in procedure/separate/disposition who were not on the Court for this case
    for n in set(names_after_justice(' '.join(b.get(f) or '' for f in ('procedure', 'separate', 'disposition')))):
        if who(n, case) is None and on_any_bench(n) and not any(surname_key(v['name']).endswith(norm(n)) for v in case['justices'].values()):
            issues.append(('bench', f'Justice {n} did not sit on this case'))
    # stated vote split
    for m in VOTE_CTX.finditer(text_all):
        a, z = [int(x) for x in m.groups() if x is not None][:2]
        try:
            if (a, z) != (int(case['majVotes']), int(case['minVotes'])) and a + z <= 9 and a > z:
                issues.append(('vote', f'brief: {a}-{z}; SCDB: {case["majVotes"]}-{case["minVotes"]}'))
        except ValueError:
            pass
    # de-duplicate
    seen, out = set(), []
    for i in issues:
        if i not in seen:
            seen.add(i); out.append(i)
    return out


# ---------------------------------------------------------------- the reviewed briefs (ground truth)
def reviewed():
    """{cid: {'brief': original fields, 'excerpt': opinion excerpt, 'verdict': ok|fix|wrong, 'problems': str, 'fixed': [fields]}}"""
    out = {}
    for md in sorted(glob.glob(f'{REVIEW}/batch-*.md')):
        verdicts_f = md.replace('.md', '.out.json')
        if not os.path.exists(verdicts_f):
            continue
        verdicts = json.load(open(verdicts_f, encoding='utf-8'))
        text = open(md, encoding='utf-8').read()
        for block in re.split(r'^=== CASE ', text, flags=re.M)[1:]:
            cid = block.split(' ===', 1)[0].strip()
            if cid not in verdicts:
                continue
            brief_part, _, excerpt = block.partition('--- OPINION EXCERPT ---')
            brief_part = brief_part.split('--- BRIEF ---', 1)[1]
            b = {}
            for m in re.finditer(r'^\[(\w+)\] (.*?)(?=^\[\w+\] |\Z)', brief_part, flags=re.M | re.S):
                b[m.group(1)] = m.group(2).strip()
            v = verdicts[cid]
            out[cid] = {'brief': b, 'excerpt': excerpt.strip(), 'verdict': v['verdict'], 'problems': v.get('problems', ''),
                        'fixed': sorted((v.get('fix') or {}).keys())}
    return out


# ---------------------------------------------------------------- local-model check
SCHEMA = {
    'type': 'object',
    'properties': {
        'holding_verdict': {'type': 'string', 'enum': ['supported', 'contradicted', 'not_found']},
        'holding_quote': {'type': 'string'},
        'holding_problem': {'type': 'string'},
        'facts_verdict': {'type': 'string', 'enum': ['supported', 'contradicted', 'not_found']},
        'facts_problem': {'type': 'string'},
        'procedure_verdict': {'type': 'string', 'enum': ['supported', 'contradicted', 'not_found']},
        'procedure_problem': {'type': 'string'},
    },
    'required': ['holding_verdict', 'holding_quote', 'holding_problem', 'facts_verdict', 'facts_problem',
                 'procedure_verdict', 'procedure_problem'],
}
SYSTEM = ('You check a student case brief against the Supreme Court opinion it summarizes. Be strict and literal. '
          'Judge each claim only by the opinion text given. "contradicted" means the opinion says something different '
          '(wrong party, wrong court, wrong result, wrong rule). "not_found" means the opinion text given does not say it. '
          'Quote the opinion exactly, copying words character for character.')


def model_prompt(b, excerpt):
    return (f'<opinion>\n{excerpt[:11000]}\n</opinion>\n\n'
            f'Brief claims to check:\n'
            f'HOLDING: {b.get("holding", "")}\nDISPOSITION: {b.get("disposition", "")}\n'
            f'FACTS: {b.get("facts", "")}\nPROCEDURE: {b.get("procedure", "")}\n\n'
            'For HOLDING (with DISPOSITION): is it what the Court decided? holding_quote = the one sentence of the opinion '
            'that states what the Court decided or ordered, copied exactly. For FACTS and PROCEDURE: check who the parties '
            'were, which court decided what below, and how the case reached the Supreme Court. In each *_problem field say '
            'in one short sentence (under 30 words) what is wrong, or leave it empty.')


def chat(prompt, model='qwen3:8b'):
    body = json.dumps({'model': model, 'stream': False, 'think': False, 'format': SCHEMA,
                       'options': {'num_ctx': 8192, 'temperature': 0.1, 'num_predict': 1000},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': prompt}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


def squash(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', '', (s or '').lower())).strip()


def model_flags(res, excerpt):
    """Problems from one model answer. A holding quote not found verbatim in the excerpt counts as unsupported."""
    out = []
    q = squash(res.get('holding_quote'))
    quote_ok = len(q) >= 15 and q in squash(excerpt)
    if res.get('holding_verdict') == 'contradicted':
        out.append(('m-holding', res.get('holding_problem', '')))
    elif res.get('holding_verdict') != 'supported' or not quote_ok:
        out.append(('m-holding-unsupported', res.get('holding_problem', '') or 'no verbatim holding sentence'))
    for f in ('facts', 'procedure'):
        if res.get(f'{f}_verdict') == 'contradicted':
            out.append((f'm-{f}', res.get(f'{f}_problem', '')))
    return out


def eval_model(limit):
    os.makedirs(OUT, exist_ok=True)
    cache = json.load(open(MODEL_CACHE, encoding='utf-8')) if os.path.exists(MODEL_CACHE) else {}
    R = reviewed()
    done = 0
    for cid, r in R.items():
        if cid in cache or done >= limit:
            continue
        if os.path.exists(f'{OUT}/PAUSED'):
            print('paused'); break
        t = time.time()
        try:
            cache[cid] = chat(model_prompt(r['brief'], r['excerpt']))
        except Exception as e:      # a timeout or connection error is retried on the next run, never recorded
            print('  model error', cid, e, flush=True); time.sleep(30); continue
        json.dump(cache, open(MODEL_CACHE + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(MODEL_CACHE + '.tmp', MODEL_CACHE)
        done += 1
        print(f'ok {cid} ({time.time() - t:.0f}s) {len(cache)}/{len(R)}', flush=True)
    if len(cache) >= len(R):
        print('finished model eval', flush=True)


# ---------------------------------------------------------------- report
def report(use_model):
    R = reviewed()
    cache = json.load(open(MODEL_CACHE, encoding='utf-8')) if use_model and os.path.exists(MODEL_CACHE) else {}
    rows = []
    for cid, r in R.items():
        if use_model and cid not in cache:
            continue
        flags = db_checks(cid, r['brief'])
        flags = [f for f in flags if f[0] != 'nodata']
        mflags = model_flags(cache[cid], r['excerpt']) if use_model else []
        rows.append((cid, r, flags, mflags))
    bad = [x for x in rows if x[1]['verdict'] != 'ok']
    good = [x for x in rows if x[1]['verdict'] == 'ok']

    def rate(sel, pick):
        n = sum(1 for x in sel if pick(x))
        return f'{n}/{len(sel)} ({100 * n / max(1, len(sel)):.0f}%)'
    print(f'briefs: {len(rows)} ({len(bad)} with errors per the review, {len(good)} correct)')
    print('database checks: catch', rate(bad, lambda x: x[2]), 'of bad; wrongly flag', rate(good, lambda x: x[2]), 'of good')
    if use_model:
        print('model checks:    catch', rate(bad, lambda x: x[3]), 'of bad; wrongly flag', rate(good, lambda x: x[3]), 'of good')
        print('either:          catch', rate(bad, lambda x: x[2] or x[3]), 'of bad; wrongly flag', rate(good, lambda x: x[2] or x[3]), 'of good')
        print('wrong-holding (pulled) briefs caught:', rate([x for x in rows if x[1]['verdict'] == 'wrong'], lambda x: x[2] or x[3]))
    # by error type the reviewer named (keyword on the reviewer's note), how many the checks caught
    cats = {'outcome': r'affirm|revers|vacat|dismiss|disposition|outcome', 'dissent/concurrence': r'dissent|concurr',
            'author/justice': r'delivered|author|wrote the opinion', 'holding': r'holding|held', 'facts/procedure': r'facts?\b|parties|plaintiff|defendant|procedur|below'}
    for name, rx in cats.items():
        sel = [x for x in bad if re.search(rx, x[1]['problems'], re.I)]
        print(f'  reviewer named {name}: caught {rate(sel, lambda x: x[2] or x[3])}')
    kinds = {}
    for x in rows:
        for k, _ in x[2] + x[3]:
            kinds.setdefault(k, [0, 0])[x[1]['verdict'] == 'ok'] += 1
    print('flags by kind [on bad, on good]:', kinds)
    os.makedirs(OUT, exist_ok=True)
    with open(f'{OUT}/eval_detail.json', 'w', encoding='utf-8') as fh:
        json.dump({cid: {'verdict': r['verdict'], 'problems': r['problems'], 'db': f, 'model': m} for cid, r, f, m in rows},
                  fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--eval-db' in a:
        report(False)
    elif '--eval-model' in a:
        i = a.index('--eval-model')
        eval_model(int(a[i + 1]) if len(a) > i + 1 and a[i + 1].isdigit() else 10 ** 6)
        report(True)
    elif '--report' in a:
        report(True)
    else:
        print(__doc__)
