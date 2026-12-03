"""Local-model check of the citator's negative-treatment candidates (build_citator.py).

The citator proposes an orange or yellow flag when a later MAJORITY opinion has a sentence naming a case with overruling,
limiting or questioning language. Pattern matching alone is too loose (the verb may concern a statute, a lower court, a
different case or a party's argument), so each candidate sentence is read by the local model (Ollama qwen3:8b, num_ctx 8192,
think off, JSON schema). A flag is shown only when the model confirms it AND the mechanical checks pass: the quoted sentence
is verbatim from the opinion text (it is cut from it) and contains the case's cite or the first party's name.
Resumable: verdicts are stored in data/raw/citator/llm_verdicts.json (review store, not live) keyed "target|citing".

    python scripts/local_llm_citator.py            # classify every candidate not yet done
    python scripts/local_llm_citator.py --count    # how many are queued
"""
import gzip, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_citator as B  # noqa: E402

OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
STORE = 'data/raw/citator/llm_verdicts.json'
MODEL = 'qwen3:8b'
SCHEMA = {'type': 'object', 'properties': {'label': {'type': 'string', 'enum': ['overruled', 'limited', 'questioned', 'distinguished', 'followed', 'neutral']},
                                           'why': {'type': 'string'}}, 'required': ['label', 'why']}
SYSTEM = ('You read one sentence from a later U.S. Supreme Court majority opinion and say how that sentence itself treats an earlier case. '
          'Labels: overruled = the Court says the earlier case is (or is hereby) overruled or abrogated; '
          'limited = the Court says the earlier case has been narrowed, confined, superseded or is no longer good law in some respect; '
          'questioned = the Court itself doubts or criticizes the earlier case; '
          'distinguished = the Court says the earlier case does not control; followed = the Court relies on, applies or reaffirms it; '
          'neutral = anything else: the sentence only describes or quotes the earlier case, reports what a party, a dissent, a lower court, '
          'Congress or a commentator said, concerns a statute or a different case, or is hypothetical or negated ("we decline to overrule"). '
          'The label applies ONLY if the sentence says the EARLIER CASE ITSELF was overruled, limited, questioned etc. by the Court or by later law of this Court. '
          'Answer neutral when: the earlier case is the one doing the overruling ("overruled by X", "in X we overruled Y" where X is the earlier case); '
          'the sentence is about what a party or the Government argued, designed or wanted; the word concerns another case, a state court, a statute or a procedure '
          '(for example "the order was confined to the appointment of a receiver", "1 State repudiated the doctrine", "has been criticized" about a term, not the case); '
          'or the earlier case is only quoted or described. Examples: "Whitney, since overruled by Brandenburg" with earlier case Brandenburg = neutral; with earlier case Whitney = overruled. '
          '"According to the Government, the amendments were designed to overrule Bozza" = neutral. "To the extent Foo is inconsistent, it is overruled" with earlier case Foo = overruled. '
          'When unsure, answer neutral. "why" is one short phrase.')
CODE = {'overruled': 'o', 'limited': 'l', 'questioned': 'q', 'distinguished': 'd', 'followed': 'f', 'neutral': 'c'}


def ask(case_name, sentence):
    body = json.dumps({'model': MODEL, 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'Earlier case: {case_name}\nSentence: {sentence}'}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


def candidates():
    res = json.load(gzip.open(B.CACHE, 'rt', encoding='utf-8'))
    s = open('docs/data/scotus.js', encoding='utf-8').read()
    names = {c['id']: c['n'] for c in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['cases']}
    out = []
    for tid, d in res.items():
        for cid, (depth, lab, snip, labels) in d.items():
            if lab in ('o', 'l', 'q'):
                out.append((f'{tid}|{cid}', names[tid], snip))
    return out


def main():
    todo_all = candidates()
    done = json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}
    todo = [c for c in todo_all if c[0] not in done]
    print(f'{len(todo_all)} candidates, {len(todo)} to do', flush=True)
    if '--count' in sys.argv:
        return
    t0 = time.time()
    for i, (key, name, snip) in enumerate(todo):
        for attempt in range(5):
            try:
                v = ask(name, snip.strip('… '))
                break
            except Exception as e:   # timeouts and connection errors are retried, never recorded as a skip
                print('retry', key, e, flush=True)
                time.sleep(20)
        else:
            continue
        done[key] = {'label': CODE.get(v.get('label'), 'c'), 'why': (v.get('why') or '')[:120]}
        if i % 10 == 0 or i == len(todo) - 1:
            json.dump(done, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False)
            print(f'{i + 1}/{len(todo)}  {(time.time() - t0) / (i + 1):.1f}s each', flush=True)
    json.dump(done, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False)
    print('finished', len(done), flush=True)


if __name__ == '__main__':
    main()
