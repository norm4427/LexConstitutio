"""AI case briefs written by a local model (Ollama), so they cost no Claude usage and keep running unattended.

Same queue, prompt, schema and quotation check as build_ai_briefs.py, but the model is local (default qwen3:8b) and
the results go to a separate review store, data/raw/aibriefs/local_briefs.json, NOT the live site. A smaller model is
less reliable than Claude, so spot-check them first, then publish the ones you accept with:
  python scripts/local_llm_briefs.py --export reviewed.json      (writes {"<case id>": brief} for every ok brief)
  python scripts/build_ai_briefs.py --import reviewed.json       (re-checks quotes, adds to the site store, publishes)

Usage (from the repo root; resumable, skips cases already in the store):
  python scripts/local_llm_briefs.py --generate 1000 [--model qwen3:8b]
Log: data/raw/aibriefs/local_llm.log when started by scripts/local_llm_worker.ps1.
"""
import json, os, sys, time, urllib.request
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
import build_ai_briefs as B

STORE = f'{B.RAW}/local_briefs.json'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
MAX_CHARS = 22000          # ~5.5k tokens of opinion: fits the 8k context every local-model job uses, so the shared
                           # GPU never reloads the model between jobs (mixed context sizes made requests time out)


def load():
    return json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}


def save(st):
    tmp = STORE + '.tmp'
    json.dump(st, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, STORE)


def chat(model, user):
    body = json.dumps({
        'model': model, 'stream': False, 'think': False, 'format': B.SCHEMA,
        'options': {'num_ctx': 8192, 'temperature': 0.2},
        'messages': [{'role': 'system', 'content': B.SYSTEM}, {'role': 'user', 'content': user}],
    }).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:   # waits behind the other jobs' requests
        return json.loads(json.load(r)['message']['content'])


def generate(n, model):
    st, live = load(), B.load_store()
    q, _ = B.queue()
    done = 0
    for c in q:
        if done >= n:
            break
        if os.path.exists('data/raw/aibriefs/PAUSED'):      # set by hand, or by the launcher while article work runs
            print('paused', flush=True); return
        if c['id'] in st or (c['id'] in live and 'skip' not in live[c['id']]):
            continue
        try:
            text = B.opinion_text(c)
        except Exception as e:
            print('  fetch failed', c['id'], e, flush=True); continue
        if c.get('_fetch_err'):     # download or conversion failed: leave it unrecorded so the next pass retries it
            continue
        if len(text) < 2000:
            st[c['id']] = {'skip': 'no opinion text'}; save(st); continue
        if len(text) > MAX_CHARS:   # keep syllabus/start and the end (disposition, separate opinions' tail)
            text_in = text[:int(MAX_CHARS * .75)] + '\n[...middle omitted...]\n' + text[-int(MAX_CHARS * .25):]
        else:
            text_in = text
        feedback, model_failed = '', False
        for attempt in range(2):
            try:
                t0 = time.time()
                brief = chat(model, f'{B.context_for(c)}\n\n<opinion>\n{text_in}\n</opinion>\n\nWrite the case brief.{feedback}')
            except Exception as e:
                print('  model error', c['id'], e, flush=True); model_failed = True; time.sleep(30); continue
            bad = B.check_quotes(brief, text)
            if not bad:
                brief.update({'model': f'{model} (local)', 'date': date.today().isoformat(), 'src': c.get('pdf')})
                st[c['id']] = brief; save(st); done += 1
                print(f'ok {c["id"]} {c["n"]} ({time.time() - t0:.0f}s)', flush=True)
                break
            feedback = '\n\nThese quotations were not found verbatim in the opinion; quote exactly or paraphrase without quotation marks: ' + ' | '.join(bad[:5])
        else:
            if model_failed and not feedback:      # the model never answered (timeout): leave it for a later pass
                print('  no answer, left for later', c['id'], flush=True); continue
            st[c['id']] = {'skip': 'quotes not verified'}; save(st)
            print('  quotes not verified, skipped', c['id'], flush=True)
    print('DONE', done, 'briefs this run', flush=True)


def export(path):
    out = {k: {f: v.get(f, '') for f in B.FIELDS} | {'model': v['model'], 'date': v['date'], 'src': v['src']}
           for k, v in load().items() if 'skip' not in v}
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(out), 'briefs ->', path)


if __name__ == '__main__':
    a = sys.argv[1:]
    model = a[a.index('--model') + 1] if '--model' in a else 'qwen3:8b'
    if '--generate' in a:
        generate(int(a[a.index('--generate') + 1]), model)
    elif '--export' in a:
        export(a[a.index('--export') + 1])
    else:
        print(__doc__)
