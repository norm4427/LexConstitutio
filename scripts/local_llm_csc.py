"""Local-model check of the court of appeals treatment candidates for Supreme Court cases (build_circuit_sc_citator.py writes
data/raw/citator_csc/candidates.jsonl).

A court of appeals majority opinion has a sentence citing a Supreme Court decision next to questioning or limiting words. Pattern
matching alone is too loose (the words often report what the Supreme Court itself later did, or concern another case, a party's
argument or a statute), so the local model (Ollama qwen3:8b, num_ctx 8192, think off, JSON schema) reads each sentence. A candidate
counts only when the model confirms it AND the mechanical checks pass: the words it quotes occur in the sentence and contain a
treatment term. Confirmed treatments show on the case page as AI-checked "possibly questioned" or "possibly limited" rows.
Resumable: verdicts in data/raw/citator_csc/llm_verdicts.json keyed by candidate key ({'ok', 't': 'q'|'l', 'w'}).
Rerun build_circuit_sc_citator.py afterwards (the Monday circuit refresh does).

    python scripts/local_llm_csc.py            # check every candidate not yet done
    python scripts/local_llm_csc.py --count    # how many are queued
"""
import json, os, re, sys, time, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw', 'citator_csc')
CANDS = os.path.join(RAW, 'candidates.jsonl')
STORE = os.path.join(RAW, 'llm_verdicts.json')
PAUSED = os.path.join(RAW, 'LLM_PAUSED')
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
MODEL = 'qwen3:8b'
SCHEMA = {'type': 'object', 'properties': {'about_supreme_court_case': {'type': 'boolean'}, 'by_this_court': {'type': 'boolean'},
                                           'treatment': {'type': 'string', 'enum': ['limited', 'questioned', 'none']},
                                           'words': {'type': 'string'}}, 'required': ['about_supreme_court_case', 'by_this_court', 'treatment', 'words']}
SYSTEM = ('You check one sentence from an opinion of a U.S. federal court of appeals that cites a U.S. Supreme Court decision. Decide '
          'whether THIS sentence says that the named Supreme Court decision ITSELF (its holding or reasoning) has been limited, narrowed, '
          'confined to its facts or superseded, or is questioned, criticized, doubted or in tension with later law. '
          'about_supreme_court_case = true only if that Supreme Court decision is the grammatical subject or object of those words, not a '
          'statute, another case, a doctrine in general, a lower court ruling, a party or a procedure. by_this_court = true if the court '
          'writing the sentence says it, or reports that a later Supreme Court decision did it; false if a party, a dissent, a commentator '
          'or a hypothetical says it. Describing, quoting, applying, following or distinguishing the decision on its facts = none. '
          '"words" = the exact words copied from the sentence that show the treatment, or an empty string. When unsure, treatment none.')
TERMS = re.compile(r'overrul|abrogat|supersed|disapprov|confin|narrow|limit|question|doubt|criticiz|undermin|no longer|irreconcilable|'
                   r'inconsistent|declin|disagree|reject|part ways|not persuaded|unpersuasive|erroneous|wrongly|mistaken', re.I)


def ask(case, cite, sentence):
    body = json.dumps({'model': MODEL, 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'Supreme Court decision: {case}, {cite}\nSentence: {sentence}'}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


def main():
    cands = [json.loads(l) for l in open(CANDS, encoding='utf-8')] if os.path.exists(CANDS) else []
    done = json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}
    todo = [c for c in cands if c['vk'] not in done]
    print(f'{len(cands)} candidates, {len(done)} checked, {len(todo)} to check', flush=True)
    if '--count' in sys.argv:
        return
    for n, c in enumerate(todo, 1):
        if os.path.exists(PAUSED):
            print('paused by flag', flush=True)
            break
        for attempt in range(6):        # timeouts are retried, never recorded as a verdict
            try:
                v = ask(c['case'], c.get('cite') or '', c['sent'])
                break
            except Exception as ex:
                print('retry', c['vk'], ex, flush=True)
                time.sleep(30 * (attempt + 1))
        else:
            continue
        w = (v.get('words') or '').strip()
        ok = bool(v.get('about_supreme_court_case') and v.get('by_this_court') and v.get('treatment') in ('limited', 'questioned')
                  and w and w.lower().strip('. ') in c['sent'].lower() and TERMS.search(w))
        done[c['vk']] = {'ok': ok, 't': {'limited': 'l', 'questioned': 'q'}.get(v.get('treatment'), ''), 'w': w[:160]}
        if n % 10 == 0 or n == len(todo):
            json.dump(done, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False)
            print(f'{n}/{len(todo)}', flush=True)
    json.dump(done, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'finished {sum(1 for v in done.values() if v["ok"])} confirmed of {len(done)}', flush=True)


if __name__ == '__main__':
    main()
