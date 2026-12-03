"""Local-model check of the citator's negative-treatment candidates (build_citator.py).

The citator proposes an orange or yellow flag when a later MAJORITY opinion has a sentence naming a case with overruling,
limiting or questioning language. Pattern matching alone is too loose (the verb may concern a statute, a lower court, a
different case or a party's argument), so each candidate sentence is read by the local model (Ollama qwen3:8b, num_ctx 8192,
think off, JSON schema). A flag is shown only when the model confirms it AND the mechanical checks pass: the quoted sentence
is verbatim from the opinion text (it is cut from it) and contains the case's cite or the first party's name.
Resumable: verdicts are stored in data/raw/citator/llm_verdicts.json (review store, not live) keyed "target|citing".

    python scripts/local_llm_citator.py            # classify every candidate not yet done
    python scripts/local_llm_citator.py --count    # how many are queued
    python scripts/local_llm_citator.py --strict   # second, stricter pass over the negative verdicts (llm_strict.json); the export needs both
"""
import gzip, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_citator as B  # noqa: E402

OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
STORE = 'data/raw/citator/llm_verdicts.json'
STORE2 = 'data/raw/citator/llm_strict.json'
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
# Second, stricter pass (--strict): a yes/no question about the cited case plus the exact words that show it.
SCHEMA2 = {'type': 'object', 'properties': {'about_earlier_case': {'type': 'boolean'}, 'by_this_court': {'type': 'boolean'},
                                            'treatment': {'type': 'string', 'enum': ['overruled', 'limited', 'criticized', 'none']},
                                            'words': {'type': 'string'}}, 'required': ['about_earlier_case', 'by_this_court', 'treatment', 'words']}
SYSTEM2 = ('You check one sentence from a later U.S. Supreme Court majority opinion. Decide whether THIS sentence says that the named EARLIER CASE '
           'ITSELF (its holding or reasoning) has been overruled, limited/confined/superseded, or is criticized/doubted, and that the Court (not a party, '
           'a dissent, a lower court, Congress or a commentator) is the one saying or reporting it. about_earlier_case = true only if the grammatical subject or object '
           'of the overruling/limiting/criticizing words is the earlier case, not a statute, another case, a doctrine in general, a person, or a procedure. '
           'by_this_court = true only if the Court itself says it or states that an earlier Court decision did. Describing the earlier case, applying it, '
           'distinguishing it on its facts, or noting a party argued for overruling it = treatment none. Merely citing it as one case in a list = none. '
           '"words" = the exact words copied from the sentence that show the treatment, or an empty string. When unsure, treatment none.')


def ask2(case_name, sentence):
    body = json.dumps({'model': MODEL, 'stream': False, 'think': False, 'format': SCHEMA2, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM2},
                                    {'role': 'user', 'content': f'Earlier case: {case_name}\nSentence: {sentence}'}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


NEG = re.compile(r'overrul|overturn|abrogat|supersed|disapprov|repudiat|abandon|confin|narrow|limit|question|criticiz|critici[sz]m|undermin|erod|unsound|no longer|inconsistent|wrongly|incorrect|mistaken|discredit|reject|disavow|reconsider|retreat', re.I)


# A party's argument, a hypothetical, a statute or Congress doing the overruling, a question presented: not the Court's own treatment
NOT_COURT = re.compile(r"\b(argu\w+|urg\w+|ask\w*|contend\w*|appeal|whether|suggest\w*|propos\w*|amend\w*|Act of|NGPA|statute|Congress|legislat\w*|in its view|believed|reasoned|thought|Court of Appeals|Circuit|state court|The majority|the majority|calling for|concluded|pointed|either|if |should|would|might|could)\b", re.I)


def mech_ok(name, cit, text, words):
    """Mechanical check on top of the model: the negative wording must be close to the cited case's own name or cite
    (within 70 characters, no other case name between them) and the model's quoted words must contain a negative term."""
    if not NEG.search(words) or NOT_COURT.search(text):
        return False
    refs = [m.start() for m in re.finditer(re.escape(cit), text)] if cit else []
    k = B.party_key(name)
    if k:
        refs += [m.start() for m in re.finditer(r'\b' + re.escape(k) + r'\b', text)]
    if not refs:
        return False
    # the cited case as the one doing it ("Lynch overruled binding Arizona case law"): not a treatment OF the case
    if k and re.search(r'\b' + re.escape(k) + r"(?:,? [A-Za-z.']+){0,3} (?:overruled|limited|narrowed|abrogated|disapproved|rejected|questioned)\b(?!\s+by)", text):
        if not re.search(r'(?:was|been|is|were|are|expressly|since|later|now) (?:\w+ ){0,2}(?:overruled|limited|narrowed|abrogated|disapproved|rejected|questioned)', text):
            return False
    for n in NEG.finditer(text):
        for r in refs:
            a, b = sorted((n.start(), r))
            gap = text[a:b]
            if b - a <= 70 and not re.search(r"\bv\. ", gap.replace(name, '')):
                return True
    return False


def strict_pass():
    """Re-judge every negative verdict of the first pass; keep only those the stricter check also confirms (mechanically: the quoted words must occur in the sentence)."""
    first = json.load(open(STORE, encoding='utf-8'))
    out_p = STORE2
    done = json.load(open(out_p, encoding='utf-8')) if os.path.exists(out_p) else {}
    sent = {k: (n, sn) for k, n, sn in candidates()}
    cits = {}
    t = open('docs/data/scotus.js', encoding='utf-8').read()
    for c in json.loads(t[t.index('=') + 1:].rstrip().rstrip(';'))['cases']:
        cits[c['id']] = c.get('cit') or ''
    todo = [k for k, v in first.items() if v['label'] in ('o', 'l', 'q') and k not in done and k in sent]
    print(len(todo), 'to re-judge', flush=True)
    for i, k in enumerate(todo):
        n, sn = sent[k]
        text = sn.strip('… ')
        for attempt in range(5):
            try:
                v = ask2(n, text)
                break
            except Exception as e:
                print('retry', k, e, flush=True)
                time.sleep(20)
        else:
            continue
        w = (v.get('words') or '').strip()
        ok = bool(v.get('about_earlier_case') and v.get('by_this_court') and v.get('treatment') in ('overruled', 'limited', 'criticized')
                  and w and w.lower().strip('. ') in text.lower() and mech_ok(n, re.sub(r'(\d+) U\.S\. (\d+).*', r'\1 U. S. \2', cits[k.split('|')[0]]), text.replace('U.S.', 'U. S.'), w))
        done[k] = {'ok': ok, 'treatment': v.get('treatment'), 'words': w[:160]}
        if i % 10 == 0 or i == len(todo) - 1:
            json.dump(done, open(out_p, 'w', encoding='utf-8'), ensure_ascii=False)
            print(f'{i + 1}/{len(todo)}', flush=True)
    json.dump(done, open(out_p, 'w', encoding='utf-8'), ensure_ascii=False)
    print('strict ok', sum(1 for v in done.values() if v['ok']), 'of', len(done), flush=True)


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
    if '--strict' in sys.argv:
        return strict_pass()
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
