"""Local model (Ollama, qwen3:8b) marks the interpretive method of opinion passages: constitutional or statutory text, history,
structure, precedent, or consequences (ops/Research Features Roadmap.md, B8). Later uses: method over time and by justice on
the justice profiles, and the same kinds as the argument maps.

Which opinions: the cases with on-site opinions (docs/data/op, the landmarks) first, then the most-cited other cases with text in
data/raw/op_r2, up to CASES in all. Every opinion of a case is read in full, in chunks of numbered paragraphs.
Review store (NOT live): data/raw/methods/local_methods.jsonl, one line per case:
  {"id", "ops": [{"k": majority|concurrence|dissent|part, "a": heading, "n": paragraphs, "t": [[paragraph, method, quote], ...]}], "m", "d"}
How: a word search (CUES) picks the paragraphs that may use a method, and the model only confirms or rejects each one: is it the
writing justice's own reasoning, a description of someone else's argument, or a passing mention? Only "own" is kept. (Asked to
find the passages by itself, the model called nearly every rule statement "text": trial of Dec 21, 2026.)
Checks: the quote is 5 to 40 words, occurs word for word in its paragraph and contains one of the method's own cue words; one tag
per method and paragraph.
Resumable per case. data/raw/methods/PAUSED stops the job at the next request. Same request settings as the other local-model jobs;
a case with a model error is left for the next run.

  python scripts/local_llm_methods.py --generate 100000 [--ids id1,id2]
  python scripts/local_llm_methods.py --generate2 100000 --model gemma4:26b [--ids id1,id2]
  python scripts/local_llm_methods.py --stats | --sample 20

--generate2 is the replacement (Dec 2026): one passage at a time, asked two different ways (scripts/lab_methods.py), and a tag is kept only
when both answers say yes and the quote passes the checks above. Before the quote gate, on 115 hand-labelled passages
Gemma 4 26B with both prompts was right on 48 of the 51 tags it gave and found
48 of 56; the first method with qwen3:8b had about 3 in 10 wrong. Own review store: data/raw/methods/two_checks.jsonl (same shape; older rows may lack evidence).
"""
import glob, json, os, random, re, sys, time
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local_llm_summaries import ask, flat, MODEL

OUT = 'data/raw/methods'
STORE = f'{OUT}/local_methods.jsonl'
PAUSE = f'{OUT}/PAUSED'
CASES = 1500
CHUNK = 12000
METHODS = ['text', 'history', 'structure', 'precedent', 'consequences']
SCHEMA = {'type': 'object', 'properties': {'checks': {'type': 'array', 'items': {
    'type': 'object', 'properties': {'p': {'type': 'integer'}, 'method': {'type': 'string', 'enum': METHODS},
                                     'verdict': {'type': 'string', 'enum': ['own', 'described', 'passing']}, 'quote': {'type': 'string'}},
    'required': ['p', 'method', 'verdict', 'quote']}}}, 'required': ['checks']}
CUES = {
    'text': r"plain (?:meaning|language|text|words|terms)|ordinary (?:meaning|sense|usage|understanding)|natural (?:reading|meaning)|by its (?:own |plain |express )?terms|"
            r"(?:the|constitutional|statutory|statute's|amendment's|clause's) text\b|text of the|textual|dictionar(?:y|ies)|the (?:word|words|phrase|term|language)\b|grammatical|literal(?:ly)? ",
    'history': r"\bframers?\b|\bfounders?\b|founding[- ]era|\bfounding\b|ratif(?:ied|ication|iers)|constitutional convention|\bconvention of 1787|federalist no|the federalist|blackstone|"
               r"at common law|common[- ]law (?:rule|tradition|history)|historical(?:ly)?|history and tradition|our (?:nation's )?(?:history|tradition)|long[- ]?standing practice|first congress|"
               r"originally understood|original (?:meaning|understanding)|thirty-ninth congress|drafting history|legislative history",
    'structure': r"separation of powers|federalism|structur(?:e|al)\b|checks and balances|dual sovereign|state sovereignty|sovereignty of the states|enumerated powers?|"
                 r"co-?equal branch|coordinate branch|balance of power|division of (?:power|authority)|police power|tenth amendment|limited powers|vertical|read (?:together|as a whole)|statutory scheme",
    'precedent': r"stare decisis|our (?:precedents?|prior (?:cases|decisions)|previous (?:cases|decisions)|earlier (?:cases|decisions)|cases|decisions)|precedents?\b|"
                 r"we (?:have )?(?:long|consistently|repeatedly|previously|recently|squarely)? ?(?:held|recognized|rejected)|distinguish(?:ed|able|es)?\b|"
                 r"(?:controlled|governed|foreclosed|compelled) by|overrul(?:e|ed|ing)|reaffirm|adhere to|this court (?:has )?(?:held|rejected)",
    'consequences': r"workab(?:le|ility)|unworkable|administrab|practical (?:effect|consequence|matter|problem|difficult)|consequences|absurd|chill(?:ing|s|ed)?\b|floodgates|"
                    r"incentive|deter(?:s|rence|rent)?\b|would (?:lead|open|invite|encourage|discourage|undermine|frustrate|impair|cripple|paralyze|permit|allow|enable|leave|create|result|defeat|nullify)|"
                    r"\bpolicy (?:considerations|reasons)|slippery slope|serious (?:burden|problem)s?|costs? (?:of|outweigh)",
}
CUES = {k: re.compile(r'(?<!\w)(?:' + v + ')', re.I) for k, v in CUES.items()}
SYSTEM = (
    "You check how a Supreme Court opinion reasons. Each numbered paragraph is followed by one or more methods it may use. For every "
    "paragraph and listed method decide the verdict:\n"
    "- own: in this paragraph the writing justice uses that method as a reason for the conclusion.\n"
    "- described: the paragraph only reports what a party, a lower court, another justice or an earlier case argued.\n"
    "- passing: the words appear but no reasoning of that kind is made (procedural history, a rule statement, a bare citation).\n"
    "The methods:\n"
    "- text: argues from the wording or ordinary meaning of a constitutional or statutory provision. Stating a legal test is not text.\n"
    "- history: argues from founding-era, ratification, drafting or common-law history, or long tradition. A case's own background is not history.\n"
    "- structure: argues from federalism, separation of powers, or how the parts of a constitution or statute fit together.\n"
    "- precedent: argues that earlier decisions control, extend, are distinguished, or should be overruled. Merely citing a case is not precedent.\n"
    "- consequences: argues from the practical results or workability of a rule.\n"
    "Be strict: when in doubt answer passing. quote: for own, 6 to 35 words copied exactly from that paragraph that show the reasoning; "
    "otherwise an empty string. Give one entry for every paragraph and listed method.")


def parse(path):
    raw = open(path, encoding='utf-8').read()
    m = re.search(r'window\.OPINIONS\["([^"]+)"\]\s*=', raw)
    return (m.group(1), json.loads(raw[m.end():].rstrip().rstrip(';'))) if m else (None, None)


def queue():
    """[(case id, file)]: landmarks, then the rest by citations received (scotus.js impact counts)."""
    first = sorted(glob.glob('docs/data/op/*.js'))
    key = lambda p: os.path.basename(p)[:-3]
    seen = {key(p) for p in first}
    s = open('docs/data/case_impact.js', encoding='utf-8').read() if os.path.exists('docs/data/case_impact.js') else ''
    imp = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';')).get('c', {}) if s else {}
    n = {k.replace('/', '_', 1): (v[0] or 0) for k, v in imp.items() if isinstance(v, list) and v}
    rest = sorted((p for p in glob.glob('data/raw/op_r2/*.js') if key(p) not in seen), key=lambda p: -n.get(key(p), 0))
    order = sorted(first, key=lambda p: -n.get(key(p), 0)) + rest
    return order[:CASES]


def candidates(ps):
    """[(paragraph number, text, [methods whose cue words it has])], for paragraphs of some length."""
    out = []
    for i, p in enumerate(ps, 1):
        ms = [m for m in METHODS if CUES[m].search(p)]
        if ms and len(p) >= 200:
            out.append((i, p, ms))
    return out


def chunks(cands):
    out, cur, size = [], [], 0
    for c in cands:
        L = min(len(c[1]), 4000)
        if cur and (size + L > CHUNK or sum(len(x[2]) for x in cur) + len(c[2]) > 16):
            out.append(cur); cur, size = [], 0
        cur.append(c); size += L
    return out + [cur] if cur else out


def vet(checks, part):
    out, seen = [], set()
    by = {i: (p, ms) for i, p, ms in part}
    for t in checks or []:
        i, m = t.get('p'), t.get('method')
        if t.get('verdict') != 'own' or i not in by or m not in by[i][1] or (i, m) in seen:
            continue
        para = by[i][0]
        q = flat(t.get('quote')).strip(' "\'.…')
        at = para.lower().find(q.lower())
        if not 5 <= len(q.split()) <= 40 or at < 0 or not CUES[m].search(q):
            continue
        seen.add((i, m))
        out.append([i, m, para[at:at + len(q)]])
    return out


def load():
    st = {}
    if os.path.exists(STORE):
        for line in open(STORE, encoding='utf-8'):
            try:
                r = json.loads(line)
                st[r['id']] = r
            except ValueError:
                pass
    return st


def generate(n, ids=None):
    os.makedirs(OUT, exist_ok=True)
    st, done, errors = load(), 0, 0
    q = queue()
    print(len(q), 'cases in the queue,', len(st), 'in the store', flush=True)
    for path in q:
        if done >= n:
            break
        cid, d = parse(path)
        if not cid or cid in st or (ids and cid not in ids):
            continue
        t0, ops, calls, failed = time.time(), [], 0, False
        for o in d.get('ops') or []:
            ps = [flat(p[0]) for p in o.get('p') or [] if p and isinstance(p[0], str)]
            tags = []
            for part in chunks(candidates(ps)):
                if os.path.exists(PAUSE):
                    print('paused', flush=True); return
                body = '\n\n'.join(f'[{i}] {p[:4000]}\n(check [{i}] for: {", ".join(ms)})' for i, p, ms in part)
                try:
                    r = ask(SYSTEM, f"{o.get('k') or 'opinion'} opinion\n\n{body}\n\nCheck the paragraphs as asked.", SCHEMA)
                except ValueError:
                    r = {}          # cut-off JSON: nothing usable from this chunk
                except Exception as e:
                    print('  model error', cid, e, flush=True); failed = True; time.sleep(30); break
                calls += 1
                tags += vet(r.get('checks'), part)
            if failed:
                break
            ops.append({'k': o.get('k') or '', 'a': o.get('a') or '', 'n': len(ps), 't': tags})
        if failed:
            errors += 1
            continue
        with open(STORE, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'id': cid, 'ops': ops, 'm': MODEL, 'd': date.today().isoformat()}, ensure_ascii=False, separators=(',', ':')) + '\n')
        done += 1
        print(f"ok {cid} {sum(len(o['t']) for o in ops)} tags, {calls} requests ({time.time() - t0:.0f}s)", flush=True)
    print(f'stopped with {errors} model errors, {done} cases' if errors else f'finished {done} cases this run', flush=True)


def generate2(n, model, ids=None):
    """One passage and one method per request, two prompts, both must agree."""
    import lab_methods as L
    store, done, errors = f'{OUT}/two_checks.jsonl', 0, 0
    os.makedirs(OUT, exist_ok=True)
    have = {json.loads(x)['id'] for x in open(store, encoding='utf-8') if x.endswith('}\n')} if os.path.exists(store) else set()
    for path in queue():
        if done >= n:
            break
        cid, d = parse(path)
        if not cid or cid in have or (ids and cid not in ids):
            continue
        t0, ops, calls = time.time(), [], 0
        try:
            for k, a, ps in L.C.resplit([(o.get('k') or '', flat(o.get('a')), [flat(p[0]) for p in o.get('p') or [] if p and isinstance(p[0], str)]) for o in d.get('ops') or []]):
                tags = []
                for i, p, ms in candidates(ps):
                    for m in ms:
                        if os.path.exists(PAUSE):
                            print('paused', flush=True); return
                        g = {'m': m, 'k': k or 'opinion', 't': p[:4000], 'prev': ps[i - 2] if i > 1 else ''}
                        calls += 1
                        if not L.new(model, g)[0]:
                            continue
                        calls += 1
                        yes, r = L.old(model, g)
                        if yes:
                            # The old prompt numbers its single passage [1].
                            # Validate against exactly what the model saw before
                            # restoring the location in the original opinion.
                            q = vet(r.get('checks'), [(1, g['t'], [m])])
                            if q:
                                tags.append([i, m, q[0][2]])
                ops.append({'k': k, 'a': a, 'n': len(ps), 't': tags})
        except OSError as e:        # the model server is away or timed out: leave the case for the next run
            print('  model error', cid, e, flush=True); errors += 1; time.sleep(30); continue
        with open(store, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'id': cid, 'ops': ops, 'm': model, 'd': date.today().isoformat()}, ensure_ascii=False, separators=(',', ':')) + '\n')
        done += 1
        print(f"ok {cid} {sum(len(o['t']) for o in ops)} tags, {calls} requests ({time.time() - t0:.0f}s)", flush=True)
    print(f'stopped with {errors} model errors, {done} cases' if errors else f'finished {done} cases this run', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--generate2' in a:
        generate2(int(a[a.index('--generate2') + 1]), a[a.index('--model') + 1], set(a[a.index('--ids') + 1].split(',')) if '--ids' in a else None)
        sys.exit()
    if '--generate' in a:
        generate(int(a[a.index('--generate') + 1]), set(a[a.index('--ids') + 1].split(',')) if '--ids' in a else None)
    elif '--stats' in a or '--sample' in a:
        T = [(r['id'], o['k'], *t) for r in load().values() for o in r['ops'] for t in o['t']]
        import collections
        print(len(load()), 'cases;', len(T), 'tags;', dict(collections.Counter(t[3] for t in T)))
        if '--sample' in a:
            for t in random.sample(T, min(len(T), int(a[a.index('--sample') + 1]))):
                print(f'  {t[3]:12} {t[0]} {t[1]} ¶{t[2]}: “{t[4]}”')
    else:
        print(__doc__)
