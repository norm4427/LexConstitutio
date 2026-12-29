"""Case briefs from a local model, second method (Dec 2026). The first (local_llm_briefs.py) had an error in 182 of 269 checked briefs.

What the review of those briefs showed, and what this does about it:
  - 115 errors were about separate opinions, 46 about the outcome, many about authors. The model is no longer asked for any of that:
    author, vote, who dissented and what the Court did come from the Supreme Court Database.
  - The model saw 22,000 characters of a page scan that began in the previous case and had its middle cut out. It now gets the
    opinion of the Court only, by numbered paragraph, plus the reporter's headnote; each separate opinion is read by itself.
  - One request asked for seven fields. Now one request asks for one part, and every sentence names the paragraphs it rests on.
  - Nothing checked meaning. Now each sentence is compared with the opinion in a request of its own (by the same model, or better by
    a second one: --check). A sentence that fails is dropped, and a brief without a checked holding is not kept.
All requests about a case start with the same text, so the model server reads the opinion once and the extra questions are cheap.

Review store (NOT live): data/raw/brief2/<model>.jsonl, one line per case:
  {"id", "rec": {...}, "s": [[part, sentence, [paragraphs], problem or ""], ...], "sep": [[label, sentence, problem], ...], "sec", "m"}
Parts: facts, below, question, holding, reason. A sentence whose problem is not empty is not for use.
  python scripts/local_llm_casebrief.py --ids-file ids.json --model qwen3:8b
  python scripts/local_llm_casebrief.py --ids-file ids.json --part 1/4 --model qwen3:8b     every fourth case
  python scripts/local_llm_casebrief.py --check qwen3:8b --model gemma4:26b    second model checks the first one's sentences
  python scripts/local_llm_casebrief.py --show qwen3:8b [--ids a,b]            print the stored briefs
Tested Dec 22-23, 2026 (data/lab, "Local model lab" on GitHub). Gemma 4 26B was the best of four models. Its briefs were read against the
opinions: 1 of 16, 3 of 16 and 4 of 16 cases had a clear error as each cause was found and fixed, then 0 of 16 with this version (two loose
sentences). It guessed who sued whom, so that is never asked. Qwen3.5 9B as second checker caught 2 of 6 real errors: a help, not a guarantee.
Resumable. data/raw/brief2/PAUSED stops it at the next case. A connection error leaves the case for the next run.
"""
import csv, difflib, glob, gzip, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
OUT = os.environ.get('LAB_OUT', 'data/raw/brief2')
OLLAMA = os.environ.get('OLLAMA_HOST_URL', 'http://127.0.0.1:11434')
LLAMA = os.environ.get('LLAMA_SERVER_URL', '')
CTX = 16384
BUDGET = 42000      # characters of opinion given to the model (about 10,500 tokens)
THINK = '--think' in sys.argv

JUR = {'1': 'certiorari', '2': 'appeal', '6': 'certification', '8': 'mandamus', '9': 'original', '13': 'writ of error', '14': 'habeas corpus'}
DISP = {'2': 'affirmed the judgment below', '3': 'reversed the judgment below', '4': 'reversed the judgment below and sent the case back',
        '5': 'vacated the judgment below and sent the case back', '6': 'affirmed in part and reversed in part',
        '7': 'affirmed in part, reversed in part and sent the case back', '8': 'vacated the judgment below',
        '9': 'denied the petition or dismissed the appeal', '10': 'answered certified questions'}


# ---------------------------------------------------------------- the record, from the Supreme Court Database
_db = None


def db():
    global _db
    if _db is None:
        _db = {}
        for f in sorted(glob.glob('data/raw/scdb/csv/*justiceCentered_Citation.csv')):
            for r in csv.DictReader(open(f, encoding='latin-1', newline='')):
                c = _db.setdefault(r['caseId'], {'row': r, 'v': {}})
                _db.setdefault(r['term'] + '/' + r['docket'], c)
                if r['justice'] and r['justiceName']:
                    c['v'].setdefault(r['justice'], (r['justiceName'], r['vote']))
    return _db


def surname(n):
    """SCDB 'JHarlan1' -> 'Harlan', 'EDEWhite' -> 'White', 'WVanDevanter' -> 'Van Devanter'."""
    n = re.sub(r'^(?:WO(?=Douglas)|O(?=Ellsworth))', '', re.sub(r'\d+$', '', n))
    m = re.search(r"(Van ?Devanter|(?:Mc|O'?)[A-Z][a-z]+|[A-Z][a-z]+)$", n)
    s = m.group(1) if m else n
    return {'VanDevanter': 'Van Devanter', 'OConnor': "O'Connor"}.get(s, s)


def record(cid):
    c = db().get(cid.split('/', 1)[1] if cid.startswith('scdb/') else cid)
    if not c:
        return None
    r, v = c['row'], c['v']
    names = lambda *codes: [surname(n) for n, x in v.values() if x in codes]
    return {'name': r['caseName'], 'year': (r['dateDecision'] or '')[-4:], 'jur': JUR.get(r['jurisdiction'], ''),
            'disp': DISP.get(r['caseDisposition'], ''), 'dc': r['caseDisposition'], 'maj': surname(v[r['majOpinWriter']][0]) if r['majOpinWriter'] in v else '',
            'type': r['decisionType'], 'vote': [int(r['majVotes'] or 0), int(r['minVotes'] or 0)],
            'dissent': names('2', '6', '7'), 'concur': names('3', '4'), 'bench': [surname(n) for n, _ in v.values()]}


# ---------------------------------------------------------------- the text
def flat(s):
    s = re.sub(r'[‘’`´]', "'", re.sub(r'[“”«»]', '"', s or ''))
    return re.sub(r'\s+', ' ', re.sub(r'[‐-―]', '-', s)).strip()


def opinions(cid):
    key = cid.replace('/', '_') + '.js'
    for p in ('docs/data/op/' + key, 'data/raw/op_r2/' + key):
        if os.path.exists(p):
            s = open(p, encoding='utf-8').read()
            break
    else:
        req = urllib.request.Request('https://opinions.lexconstitutio.com/scotus/op/' + key, headers={'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0'})
        b = urllib.request.urlopen(req, timeout=60).read()
        s = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
        os.makedirs('data/raw/op_r2', exist_ok=True)
        open('data/raw/op_r2/' + key, 'w', encoding='utf-8').write(s)
    d = json.loads(s[re.search(r'window\.OPINIONS\["[^"]+"\]\s*=', s).end():].rstrip().rstrip(';'))
    return resplit([(o.get('k') or '', flat(o.get('a')), [flat(p[0]) for p in o.get('p') or [] if p and isinstance(p[0], str) and flat(p[0])]) for o in d['ops']])


JUSTICE = r"M(?:r|e)s?\.? ?(?:Chief )?Justice [A-Z][\w.' ]{2,24}?|(?:Chief )?Justice [A-Z][A-Za-z.' ]{2,24}?"
NEWOP = re.compile(rf"^(?:Separate opinion of (?:{JUSTICE})\b.{{0,120}}|(?:{JUSTICE}),? ?(?:\(?with whom .{{0,140}}?,? ?)?\(?(?:concurring|dissenting)\b.{{0,110}})$", re.I)


def resplit(ops):
    """Some opinion files run a separate opinion on into the one before it: cut at a line that is only 'Mr. Justice X, dissenting.'"""
    out = []
    for k, a, ps in ops:
        cuts = [(0, k, a)]
        for i, p in enumerate(ps):
            if i < 3:
                continue
            two = p + ' ' + ps[i + 1] if i + 1 < len(ps) and len(p) < 60 and len(ps[i + 1]) < 120 else ''
            head = next((h for h in (p, two) if h and len(h) < 260 and NEWOP.match(h)), '')
            if head and i > cuts[-1][0] + 1:
                low = head.lower()
                cuts.append((i, 'part' if 'concurring' in low and 'dissent' in low else 'dissent' if 'dissent' in low else 'concurrence', head))
        out += [(kk, aa, ps[i:j]) for (i, kk, aa), j in zip(cuts, [c[0] for c in cuts[1:]] + [len(ps)])]
    return out


_sum = None


def headnote(cid):
    global _sum
    if _sum is None:
        _sum = {}
        for p in glob.glob('docs/data/casesum/*.js'):
            s = open(p, encoding='utf-8').read()
            k = 'Object.assign(window.CASESUM,'
            _sum.update(json.loads(s[s.index(k) + len(k):].rstrip().rstrip(';').rstrip(')')))
    return ' '.join(flat(x[2]) for x in _sum.get(cid, []) if x[0] in ('Headnotes', 'Syllabus'))


STOP = set('the a an of to in and or that is was were be been by for on as it this which with not at from his her he they their its are had has have any such no may but if so said upon would court case'.split())
KEY = re.compile(r'\b(?:we (?:hold|think|conclude|are of (?:the )?opinion|find)|the question|question (?:is|presented)|it follows|therefore|accordingly|our conclusion|affirmed|reversed|vacated|dismissed)\b', re.I)


def content(s):
    return {w[:7] for w in re.findall(r'[a-z]{4,}', s.lower())} - {w[:7] for w in STOP}


def select(ps, note, budget=BUDGET):
    """Numbered paragraphs within the budget: all of them, or the opening, the end and the middle paragraphs closest to the headnote."""
    ps = [(i, p) for i, p in enumerate(ps, 1)]
    if sum(len(p) for _, p in ps) <= budget:
        return ps, False
    keep, size = set(), 0

    def add(seq, limit):
        nonlocal size
        start = size
        for i, p in seq:
            if i in keep:
                continue
            if size - start + len(p) > limit:
                break
            keep.add(i); size += len(p)
    add(ps, budget * .35)
    add(reversed(ps), budget * .2)
    nw = content(note)
    score = lambda p: (len(content(p) & nw) + 4 * len(KEY.findall(p))) / (len(p) + 400) ** .5
    for i, p in sorted(ps, key=lambda x: -score(x[1])):
        if i not in keep and size + len(p) <= budget:
            keep.add(i); size += len(p)
    return [(i, p) for i, p in ps if i in keep], True


# ---------------------------------------------------------------- the model
SYSTEM = ('You help write short, exact notes on U.S. Supreme Court opinions. Use only the text you are given, never what you remember about the case. '
          'Keep apart what the parties argued, what the court below did, and what the Supreme Court itself decided. If the text does not say something, leave it out.')
CALLS = [0, 0, 0]


def ask(model, prefix, question, schema, predict=700):
    body = {'model': model, 'stream': False, 'format': schema, 'keep_alive': '2h', 'options': {'num_ctx': CTX, 'temperature': 0, 'num_predict': predict + (2500 if THINK else 0), 'seed': 1},
            'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': prefix + '\n\n' + question}]}
    body['think'] = ('low' if model.startswith('gpt-oss') else THINK)
    if LLAMA:       # a bare llama-server (used to test big models on a machine with little memory)
        b = {'messages': body['messages'], 'temperature': 0, 'seed': 1, 'max_tokens': body['options']['num_predict'], 'cache_prompt': True,
             'response_format': {'type': 'json_schema', 'json_schema': {'name': 'answer', 'schema': schema}}}
        req = urllib.request.Request(LLAMA + '/v1/chat/completions', json.dumps(b).encode(), {'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=3600) as r:
            d = json.load(r)
        t = d.get('timings') or {}
        CALLS[0] += 1; CALLS[1] += t.get('prompt_n') or 0; CALLS[2] += t.get('predicted_n') or 0
        try:
            return json.loads(d['choices'][0]['message']['content'])
        except (ValueError, TypeError):
            return {}
    req = urllib.request.Request(f'{OLLAMA}/api/chat', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        d = json.load(r)
    CALLS[0] += 1; CALLS[1] += d.get('prompt_eval_count') or 0; CALLS[2] += d.get('eval_count') or 0
    try:
        return json.loads(d['message']['content'])
    except ValueError:
        return {}


SENTS = {'type': 'object', 'properties': {'sentences': {'type': 'array', 'maxItems': 3, 'items': {'type': 'object', 'properties': {
    'paragraphs': {'type': 'array', 'items': {'type': 'integer'}, 'maxItems': 4}, 'sentence': {'type': 'string'}}, 'required': ['paragraphs', 'sentence']}}}, 'required': ['sentences']}
CHECK = {'type': 'object', 'properties': {'evidence': {'type': 'string'}, 'verdict': {'type': 'string', 'enum': ['supported', 'contradicted', 'not stated']}},
         'required': ['evidence', 'verdict']}
ONE = 'Write plain, complete sentences of 12 to 40 words in the past tense, without quotation marks. For each, first list the numbers of the paragraphs it rests on.'
ASK = {
    'facts': 'In two or three sentences: what happened between the parties that led to this case? Describe the events and the dispute. Do not say who sued whom, and say nothing about any court\'s decision. ',
    'below': 'In one sentence: what did the court whose judgment is under review decide, and in whose favor? Say nothing about who brought the case to the Supreme Court. Only if the text says so; otherwise return an empty list. ',
    'question': 'In one sentence beginning with "Whether": what is the main legal question the Supreme Court decides here? ',
    'holding': 'In one or two sentences beginning with "The Court held that": how did the Supreme Court itself answer the main question? State the rule no more broadly than the opinion does. Do not give an argument the Court rejected. ',
    'reason': 'In two or three sentences: what were the Supreme Court\'s own main reasons for that answer? Leave out the losing side\'s arguments unless you say the Court rejected them. ',
}


def lead(cid, rec, note, ps, cut):
    head = f"{rec['name']} ({rec['year']})."
    a, v, b = rec['name'].partition(' v. ')
    if v and rec['jur'] in ('certiorari', 'appeal', 'writ of error'):       # the database lists the party that came to the Supreme Court first
        head += f" {a} brought the case to the Supreme Court ({rec['jur']}); {b} is the other side here."
    if rec['disp']:
        head += f" The Supreme Court {rec['disp']}."
    if rec['maj']:
        head += f" Justice {rec['maj']} wrote the opinion of the Court."
    return (head + (f'\n\nHEADNOTE BY THE REPORTER:\n{note}' if note else '') + '\n\nOPINION OF THE COURT' + (' (some paragraphs left out)' if cut else '')
            + ':\n' + '\n'.join(f'[{i}] {p}' for i, p in ps))


# ---------------------------------------------------------------- checks without a model
NAMEW = re.compile(r"\b[A-Z][a-zA-Z'’\-]{2,}\b")
OKNAMES = set('the court supreme justice chief united states constitution congress state amendment due process clause federal whether fourteenth government act in a it because statute '
              'circuit district appeals held first second third fourth fifth sixth seventh eighth ninth tenth thirteenth fifteenth plaintiff plaintiffs defendant defendants'.split())


def rule_problem(part, s, text, rec):
    low = text.lower()
    n = len(s.split())
    if part == 'question' and not s.startswith('Whether') or part == 'holding' and not s.startswith('The Court held'):
        return 'not a ' + part
    if part == 'below' and re.search(r'(?:brought|appealed|took|carried) .{0,40}to (?:the|this) (?:Supreme )?Court', s):
        return 'who appealed comes from the database'
    if part == 'below' and re.search(r'(?:reversed|affirmed|vacated) by the Supreme Court|the Supreme Court (?:ultimately|subsequently|later|then)', s):
        return 'says nothing about the court below'
    if part == 'facts' and re.search(r'\bsued\b|\bsuits?\b|\blawsuit|\b(?:filed|brought|commenced|instituted) (?:an?|the|this|his|her|their|its) ', s):
        return 'who sued whom'        # an appeal opinion often leaves this unsaid, and the model then guesses (4 of 16 test cases)
    if part == 'holding' and n < 10 and re.search(r'(?:affirmed|reversed|vacated|dismissed)\.$', s):
        return 'only the outcome'
    if n < 6 or n > 70:
        return 'length'
    # Don't let "12" pass on the strength of "2012" or "12.5".
    # A comma before three digits is a thousands separator, not a decimal.
    def numbers(value):
        for match in re.finditer(r'\d{1,3}(?:,\d{3})+(?!\d)(?:\.\d+)?|\d+(?:\.\d+)?', value):
            yield match.group().replace(',', '')
    available = set(numbers(low))
    for y in numbers(s):
        if y not in available:
            return f'number not in the text: {y}'
    for w in NAMEW.findall(s)[1:]:
        k = re.sub(r"['’]s?$", '', w).lower()
        if k not in OKNAMES and k not in low and k[:5] not in low:
            return f'name not in the text: {w}'
    if part in ('holding', 'reason') and rec['dc'] in ('2', '3', '4', '5', '8'):
        m = re.search(r'\bCourt (affirmed|reversed|vacated)\b', s)
        if m and (m.group(1) == 'affirmed') != (rec['dc'] == '2'):
            return 'outcome differs from the database'
    if part != 'below' and re.search(r'\bJustice [A-Z]', s):
        return 'names a justice'
    if rec['jur'] in ('writ of error', 'appeal') and re.search(r'certiorari', s, re.I) and 'certiorari' not in low:
        return 'certiorari'
    return ''


def verify(model, prefix, part, s):
    what = {'facts': 'the facts', 'below': 'the proceedings before the case reached the Supreme Court', 'question': 'the question the Supreme Court decided',
            'holding': 'what the Supreme Court itself held', 'reason': 'the Supreme Court\'s own reasoning', 'sep': 'what this separate opinion argues'}[part]
    q = (f'Check this statement about {what} against the text above:\n"{s}"\n'
         'First copy the passage of the text that bears on it most directly (at most 40 words). Then give the verdict:\n'
         '- supported: the text says this, with the same parties, the same direction and no broader claim.\n'
         '- contradicted: the text says something different, for example the roles, the outcome or the rule are the other way round, or it is a rejected argument.\n'
         '- not stated: the text does not say it, or only part of it.\nMost mistakes are reversals and swapped parties, so compare who did what.')
    r = ask(model, prefix, q, CHECK, 200)
    return r.get('verdict') or 'no answer', flat(r.get('evidence'))


def match_justice(heading, rec, kind):
    """The SCDB surname an (often badly scanned) opinion heading names, or ''."""
    words = re.findall(r"[A-Za-z']{3,}", re.sub(r'(?i)with whom.*|joined.*|concurr.*', '', heading))
    pool = rec['dissent'] if kind == 'dissent' else rec['bench']
    best = max(((difflib.SequenceMatcher(None, w.lower(), n.split()[-1].lower()).ratio(), n) for w in words for n in pool), default=(0, ''))
    return best[1] if best[0] >= .74 else ''


def brief(model, cid):
    rec, ops, note = record(cid), opinions(cid), headnote(cid)
    if not rec:
        return {'id': cid, 'skip': 'not in the database'}
    main = next((o for o in ops if o[0] == 'majority'), None)
    if not main or sum(map(len, main[2])) < 1500:
        return {'id': cid, 'skip': 'no opinion of the Court'}
    ps, cut = select(main[2], note)
    prefix, text = lead(cid, rec, note, ps, cut), ' '.join(main[2]) + ' ' + note
    out, prior = [], ''
    for part, q in ASK.items():
        r = ask(model, prefix, (f'Already established: {prior}\n\n' if prior and part == 'reason' else '') + q + ONE, SENTS)
        for x in (r.get('sentences') or [])[:1 if part == 'question' else 3]:
            s = flat(x.get('sentence'))
            if not s:
                continue
            bad = rule_problem(part, s, text + ' ' + rec['name'], rec)
            out.append([part, s, x.get('paragraphs') or [], bad])
            if part == 'holding':
                prior += s + ' '
    for x in out:
        if not x[3]:
            v, ev = verify(model, prefix, x[0], x[1])
            x[3] = '' if v == 'supported' else v
    sep = []
    for kind, head, paras in ops:
        if kind == 'majority' or not sum(map(len, paras)) >= 400:
            continue
        who = match_justice(head, rec, kind)
        body, c2 = select(paras, note, BUDGET * .6)
        pre = f"{rec['name']} ({rec['year']}). A separate opinion ({ {'dissent': 'dissenting', 'concurrence': 'concurring', 'part': 'concurring in part and dissenting in part'}.get(kind, kind) }), not the opinion of the Court:\n" + '\n'.join(f'[{i}] {p}' for i, p in body)
        r = ask(model, pre, 'In one or two sentences beginning with "The opinion argues that": what is this separate opinion\'s own main point against, or in addition to, the Court\'s decision? ' + ONE, SENTS, 400)
        for x in (r.get('sentences') or [])[:2]:
            s = flat(x.get('sentence'))
            bad = rule_problem('sep', s, ' '.join(paras) + ' ' + note + rec['name'], rec) or ('' if who else 'writer not identified')
            if not bad:
                v, ev = verify(model, pre, 'sep', s)
                bad = '' if v == 'supported' else v
            sep.append([f'{kind}: {who or head}', s, bad])
    return {'id': cid, 'rec': rec, 's': out, 'sep': sep}


# ---------------------------------------------------------------- store
def path(model, by=''):
    name = lambda m: re.sub(r'[^A-Za-z0-9.]+', '_', m)
    return f"{OUT}/{name(model)}{'.by_' + name(by) if by else ''}{'_think' if THINK and (by or '--check' not in sys.argv) else ''}.jsonl"


def load(p):
    st = {}
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            try:
                r = json.loads(line); st[r['id']] = r
            except ValueError:
                pass
    return st


def run(model, ids, first=None):
    os.makedirs(OUT, exist_ok=True)
    p = path(first, model) if first else path(model)
    st, src = load(p), load(path(first)) if first else {}
    for cid in ids or list(src):
        if os.path.exists(OUT + '/PAUSED'):
            print('paused', flush=True); return
        if cid in st or (first and cid not in src):
            continue
        t, CALLS[:] = time.time(), [0, 0, 0]
        try:
            r = recheck(model, src[cid]) if first else brief(model, cid)
        except Exception as e:
            print('left for later', cid, type(e).__name__, e, flush=True); time.sleep(5); continue
        r.update(sec=round(time.time() - t), m=model, calls=CALLS[:])
        with open(p, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
        print('ok', cid, f"{r['sec']}s", sum(not x[3] for x in r.get('s', [])), 'of', len(r.get('s', [])), 'sentences kept', flush=True)
    left = [c for c in ids or src if c not in load(p) and (not first or c in src)]
    print(f'finished this run, {len(left)} left for later', flush=True)
    return len(left)


def recheck(model, r):
    """A second model's verdict on every sentence that passed so far."""
    if 'skip' in r:
        return dict(r)
    ops, note, rec = opinions(r['id']), headnote(r['id']), r['rec']
    main = next(o for o in ops if o[0] == 'majority')
    ps, cut = select(main[2], note)
    pre = lead(r['id'], rec, note, ps, cut)
    out = [[a, s, n, bad or ('' if (v := verify(model, pre, a, s)[0]) == 'supported' else 'second: ' + v)] for a, s, n, bad in r['s']]
    return {**r, 's': out}


def show(p, ids=None):
    for r in load(p).values():
        if ids and r['id'] not in ids:
            continue
        print('\n===', r['id'], r.get('rec', {}).get('name', ''), r.get('skip', ''), f"{r.get('sec')}s", r.get('calls'))
        for x in r.get('s', []):
            print(f"  {x[0]:8} {('X ' + x[3]) if x[3] else 'ok':14} {x[2]} {x[1]}")
        for x in r.get('sep', []):
            print(f"  SEP {x[0]} [{x[2] or 'ok'}] {x[1]}")


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    ids = json.load(open(opt('--ids-file'), encoding='utf-8')) if '--ids-file' in a else opt('--ids', '').split(',') if '--ids' in a else None
    if ids and '--part' in a:       # --part 2/4: the second quarter of the list
        i, n = map(int, opt('--part').split('/'))
        ids = ids[i - 1::n]
    if '--show' in a:
        show(path(opt('--show')), ids)
    elif '--model' in a and (ids or '--check' in a):
        sys.exit(1 if run(opt('--model'), ids, opt('--check')) else 0)
    else:
        print(__doc__)
