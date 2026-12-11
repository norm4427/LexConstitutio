"""Lower-court direction, second opinion from the local model (qwen3:8b, num_ctx 8192, think false, JSON schema).
The classifier in build_models.lc_estimates guesses the direction of the decision under review from issue and party types.
Here the model reads the case name, the lower court and the question presented and says who most likely won below and whether
that ruling was liberal or conservative by the Supreme Court Database's rules (Spaeth). Tested first on the decided cases of
2022 on (SCDB's own coding is the answer key), then run on the pending docket. Nothing here goes on the site by itself: the
text-features thread decides how to blend it in, after `--eval` shows it helps.

Output (review store, NOT live): data/raw/lcdir/llm.json  {"dec:<SCDB caseId>" | "pend:<docket no.>": {won, dir, why}}.
Resumable; data/raw/lcdir/PAUSED stops it; waits while another local_llm_*.py job holds the GPU.
  python scripts/local_llm_lcdir.py            # run (test-era decided cases first, then pending)
  python scripts/local_llm_lcdir.py --eval     # accuracy against SCDB, alone and blended with the classifier
"""
import json, os, re, sys, time, urllib.request, subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = 'data/raw/lcdir'
P, PAUSED = f'{OUT}/llm.json', f'{OUT}/PAUSED'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')

SYSTEM = """You help code Supreme Court cases. You get a case name, the lower court and the question presented. Say who most \
likely WON in the lower court (the court whose decision the Supreme Court is reviewing), then whether that lower-court ruling \
was LIBERAL or CONSERVATIVE under the Supreme Court Database's rules:
- Criminal procedure, habeas, prisoners' rights: liberal = for the accused, convicted person or prisoner; conservative = for the government.
- Civil rights, equal protection, voting, discrimination, privacy, First Amendment speech, due process: liberal = for the person claiming a \
right against the government or employer; conservative = against.
- Economic activity, torts, labor: liberal = for the individual against business or government, for the employee, union, consumer or \
environmental claim, and for the government's regulation of business; conservative = for business and against regulation.
- Immigration: liberal = for the noncitizen. Federal taxation: liberal = for the government (for the IRS). Federalism: liberal = for the national government.
- Judicial power: liberal = for the party seeking access to court and against the court's restraint.
The petitioner is the party that asked the Supreme Court to review, so the petitioner almost always LOST below; if so, the lower court ruled \
for the respondent. Judge the ruling from the respondent's side then. Answer "unclear" only if you truly cannot tell. why: one short sentence."""
SCHEMA = {'type': 'object', 'properties': {
    'won': {'type': 'string', 'enum': ['petitioner', 'respondent', 'unclear']},
    'dir': {'type': 'string', 'enum': ['liberal', 'conservative', 'unclear']},
    'why': {'type': 'string'}}, 'required': ['won', 'dir', 'why']}


def ask(user):
    body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.loads(r.read())['message']['content'])


def gpu_busy():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          "(Get-CimInstance Win32_Process -Filter \"name='python.exe'\").CommandLine -join \"`n\""], capture_output=True, text=True).stdout
    return bool(re.search(r'local_llm_(?!lcdir)\w+\.py|doctrine_stances\.py|enrich_case_tags\.py', out))


def items():
    import build_models as B
    d, C, *_ = B.build_frames()
    sid = B.site_ids(d)
    Q = {c['id']: (c.get('q') or '') for c in B.load_js('scotus')['cases']}    # the question only: the description holds the outcome
    C = C[(C.term >= B.TEST[0]) & C.lcDirNum.isin([1, 2])]
    for cid, r in C.sort_index().iterrows():
        q = Q.get(sid.get(cid, ''), '')
        if len(q) > 30:
            yield f'dec:{cid}', f"Case: {r.caseName.title()}\nLower court: {r.srcGroup}\nQuestion presented: {q[:2500]}"
    K = B.load_js('docket')
    seen = set()
    for c in K['cases']:
        if c['d'] in seen:
            continue
        seen.add(c['d'])
        f, ok = B.docket_features(c)
        yield f"pend:{c['d']}", f"Case: {c.get('n') or c['d']}\nLower court: {f['lowerCourt'] or f['srcGroup']}\nQuestion presented: {(c.get('q') or c.get('ds') or '')[:2500]}"


def run():
    os.makedirs(OUT, exist_ok=True)
    res = json.load(open(P, encoding='utf-8')) if os.path.exists(P) else {}
    todo = [(k, u) for k, u in items() if k not in res]
    print(f'{len(todo)} to read, {len(res)} done', flush=True)
    for k, u in todo:
        while os.path.exists(PAUSED) or gpu_busy():
            if os.path.exists(PAUSED):
                print('paused', flush=True); return
            time.sleep(300)
        for attempt in range(5):
            try:
                res[k] = ask(u); break
            except Exception as e:      # timeouts and connection errors are retried, never recorded
                print('retry', k, e, flush=True); time.sleep(30)
        else:
            continue
        json.dump(res, open(P, 'w', encoding='utf-8'), ensure_ascii=False)
        print(k, res[k]['won'], res[k]['dir'], flush=True)
    print(f'finished {len(res)}', flush=True)


def evaluate():
    import numpy as np, pandas as pd
    import build_models as B
    d, C, *_ = B.build_frames()
    res = json.load(open(P, encoding='utf-8'))
    rows = [(int(k[4:]), v['dir']) for k, v in res.items() if k.startswith('dec:') and v['dir'] != 'unclear']
    ids = [int(k[4:]) if k[4:].isdigit() else k[4:] for k, v in res.items() if k.startswith('dec:')]
    print('decided cases read', len(ids), 'with a direction', len(rows))
    sub = pd.DataFrame([(k[4:], v['dir']) for k, v in res.items() if k.startswith('dec:') and v['dir'] != 'unclear'], columns=['id', 'dir']).set_index('id')
    C.index = C.index.astype(str)
    sub = sub[sub.index.isin(C.index)]
    c = C.loc[sub.index]
    y = (c.lcDirNum == 2).astype(int)
    m = (sub.dir == 'liberal').astype(int)
    p = c.lcLibD.clip(.02, .98)
    lg = np.log(p / (1 - p))
    print(f'n={len(sub)}  local model alone {float((m == y).mean()):.3f}  classifier alone {float(((p > .5).astype(int) == y).mean()):.3f}')
    for w in (0.5, 1, 2):
        b = lg + w * (2 * m - 1)
        print(f'  classifier + {w} x model vote: {float(((b > 0).astype(int) == y).mean()):.3f}')


if __name__ == '__main__':
    evaluate() if '--eval' in sys.argv else run()
