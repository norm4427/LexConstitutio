"""Circuit splits, phase 3 step 2 (PLANS/circuit-courts.md): the local model (qwen3:8b, num_ctx 8192, think false, JSON schema)
reads each decision that build_splits.py --scan flagged and says whether the passage really describes a split among the
federal courts of appeals, what the legal question is, and which circuits hold which position.

Input: data/raw/splits/hits.jsonl (one row per decision; up to 3 flagged passages, each the matched sentence's paragraph and
two on each side, about 7,000 characters in all). Only the opinions' own words go to the model.
Mechanical checks before a result is kept:
  - the quote must be in the input text: word for word (punctuation, quote marks and spacing ignored), or else one sentence
    of the text must hold 85% of its words, and that sentence, copied from the text, becomes the quote. (The strict check
    of the first run rejected 38% of decisions, mostly for curly quotes, ellipses and dropped citations.)
  - the quote must itself show a disagreement among courts (build_splits.quote_shows_split: "split", "divided", "sister
    circuits", "conflict" ...) and not deny one ("would create a split where none exists");
  - every circuit the model places on a side must be one of the thirteen courts AND be named in the input text (words such as
    "Fifth Circuit", a "(5th Cir. 2015)" parenthetical, or the deciding court itself);
  - a real split needs at least two different circuits across at least two sides;
  - kind is one of constitutional / statutory / procedural (statutory and procedural splits are kept: owner's choice, Dec 7 2026).
A decision that fails the checks is stored as {"split": false, "why": ...} so it is not asked again.

Output (review store, NOT live): data/raw/splits/llm.json {decision id: result}. Resumable; data/raw/splits/PAUSED stops the
job at the next decision and keeps it from starting. Order: most recent decisions first.
  python scripts/local_llm_splits.py [--limit N] [--show] [--hits PATH] [--out PATH]
"""
import json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_splits as bs  # noqa: E402

OUT = 'data/raw/splits'
HITS, P, PAUSED = f'{OUT}/hits.jsonl', f'{OUT}/llm.json', f'{OUT}/PAUSED'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
MAXCHARS = 7000
COURT_WORDS = {'ca1': 'First Circuit', 'ca2': 'Second Circuit', 'ca3': 'Third Circuit', 'ca4': 'Fourth Circuit', 'ca5': 'Fifth Circuit',
               'ca6': 'Sixth Circuit', 'ca7': 'Seventh Circuit', 'ca8': 'Eighth Circuit', 'ca9': 'Ninth Circuit', 'ca10': 'Tenth Circuit',
               'ca11': 'Eleventh Circuit', 'cadc': 'D.C. Circuit', 'cafc': 'Federal Circuit'}
WORD_TO_COURT = {v.lower(): k for k, v in COURT_WORDS.items()}

SYSTEM = """You read passages from a United States court of appeals opinion. Decide whether they describe a circuit split: \
federal courts of appeals that have reached DIFFERENT answers to the same legal question. Disagreement with a district court, \
a state court, a party or a dissent is not a circuit split. A court merely agreeing with other circuits, with no circuit on the \
other side named or described, is not a split. Money "split between" parties is not a split.
If it is a split, give:
- question: the legal question the circuits disagree on, as one neutral sentence starting with "Whether";
- kind: "constitutional" if the question is about the meaning of the Constitution, "statutory" if about a federal statute or \
regulation, "procedural" if about a rule of procedure, evidence, jurisdiction or standard of review;
- sides: two or more positions, each a short neutral phrase, with the circuits that hold it. Name circuits exactly as \
"First Circuit" ... "Eleventh Circuit", "D.C. Circuit", "Federal Circuit". Use only circuits the passages name, plus the \
deciding court ({court}) if the opinion takes a side. Leave a side's circuits empty rather than guess;
- this_court: the position the deciding court takes, copied from one of the sides, or "" if it does not decide the question;
- quote: one sentence copied word for word from the passages that shows the split.
A passage that says no split exists, that the court avoids creating one, or that an old split was settled is not a split. \
Disagreement between a majority and a dissent of the same court is not a circuit split.
If it is not a split, set split to false and leave the other fields empty."""

SCHEMA = {'type': 'object', 'properties': {
    'split': {'type': 'boolean'},
    'question': {'type': 'string'},
    'kind': {'type': 'string', 'enum': ['constitutional', 'statutory', 'procedural', '']},
    'sides': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'position': {'type': 'string'}, 'circuits': {'type': 'array', 'items': {'type': 'string'}}}, 'required': ['position', 'circuits']}},
    'this_court': {'type': 'string'},
    'quote': {'type': 'string'}}, 'required': ['split', 'question', 'kind', 'sides', 'this_court', 'quote']}


def NORM(s):
    return re.sub(r'\s+', ' ', (s or '').replace('’', "'").replace('“', '"').replace('”', '"')).strip().lower()


def ALNUM(s):
    return re.sub(r'[^a-z0-9]+', '', (s or '').lower())


def snap_quote(q, text):
    """The model's quote as it stands in the text. Exact words win (punctuation, quote marks and spacing ignored); else the
    one sentence of the text that shares at least 85% of the quote's words, copied from the text. None if neither."""
    a = ALNUM(q)
    if len(a) < 25:
        return None
    sents = bs.sentences(re.sub(r'\s+', ' ', text))
    for s in sents:
        if a in ALNUM(s):
            return q.strip() if len(a) > 0.6 * len(ALNUM(s)) else s.strip()
    if a in ALNUM(text):
        return q.strip()
    qw = set(re.findall(r'[a-z0-9]+', q.lower()))
    best, score = None, 0.0
    for s in sents:
        sw = set(re.findall(r'[a-z0-9]+', s.lower()))
        if not sw:
            continue
        sc = len(qw & sw) / max(len(qw), 1)
        if sc > score and len(sw) <= 3 * len(qw):
            best, score = s, sc
    return best.strip() if best and score >= 0.85 else None


def passages(row):
    """Up to 3 distinct flagged passages from one decision (majority first), within MAXCHARS."""
    seen, out, n = set(), [], 0
    for h in sorted(row['hits'], key=lambda h: (h['op'] != 'majority', h['oi'], h['pi'])):
        key = (h['oi'], h['pi'] // 3)
        if key in seen:
            continue
        seen.add(key)
        t = h['ctx'][:MAXCHARS - n]
        if len(t) < 80:
            break
        out.append((h['op'] or 'opinion', t))
        n += len(t)
        if len(out) == 3:
            break
    return out


def ask(court, text):
    body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM.replace('{court}', COURT_WORDS[court])},
                                    {'role': 'user', 'content': text}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


def to_court(name):
    n = NORM(name).replace('the ', '').replace('court of appeals for ', '')
    n = re.sub(r'\bd\.\s?c\.', 'd.c.', n)
    return WORD_TO_COURT.get(n) or next((k for w, k in WORD_TO_COURT.items() if w in n), None)


def check(res, row, text):
    if not res.get('split'):
        return {'split': False, 'why': 'model: not a split'}
    named = set(bs.circuits_named(text)) | {row['court']}
    quote = snap_quote(res.get('quote') or '', text)
    if not quote:
        return {'split': False, 'why': 'quote not verbatim', 'mq': (res.get('quote') or '')[:300]}
    if not bs.quote_shows_split(quote):
        return {'split': False, 'why': 'quote shows no split', 'mq': quote[:300]}
    sides, used = [], set()
    for s in res.get('sides', []):
        cs = []
        for c in s.get('circuits', []):
            k = to_court(c)
            if k and k in named and k not in used and k not in cs:
                cs.append(k)
        used.update(cs)
        pos = (s.get('position') or '').strip()
        if pos:
            sides.append({'p': pos[:200], 'c': cs})
    if sum(1 for s in sides if s['c']) < 2 or len(used) < 2:
        return {'split': False, 'why': 'fewer than two circuits on two sides'}
    kind = res.get('kind') if res.get('kind') in ('constitutional', 'statutory', 'procedural') else 'statutory'
    mine = NORM(res.get('this_court'))
    me = next((i for i, s in enumerate(sides) if mine and NORM(s['p']) == mine), None)
    if me is not None and row['court'] not in sides[me]['c']:
        for s in sides:
            if row['court'] in s['c']:
                s['c'].remove(row['court'])
        sides[me]['c'].append(row['court'])
    return {'split': True, 'q': (res.get('question') or '').strip()[:300], 'kind': kind, 'sides': sides, 'me': me,
            'quote': quote[:600]}


def main():
    a = sys.argv
    hits = a[a.index('--hits') + 1] if '--hits' in a else HITS
    path = a[a.index('--out') + 1] if '--out' in a else P
    lim = int(a[a.index('--limit') + 1]) if '--limit' in a else 10**9
    if os.path.exists(PAUSED):
        print('paused by flag file', flush=True)
        return
    rows = [json.loads(l) for l in open(hits, encoding='utf-8')]
    rows.sort(key=lambda r: r.get('d', ''), reverse=True)
    done = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    n = kept = 0
    print(len(rows), 'flagged decisions;', len(done), 'already read', flush=True)
    for r in rows:
        if os.path.exists(PAUSED):
            print('paused by flag file', flush=True)
            break
        key = str(r['i'])
        # results from before the quote check was loosened (Dec 10) are asked again once
        if key in done and not (done[key].get('why') == 'quote not verbatim' and 'mq' not in done[key] and not done[key].get('retried')):
            continue
        ps = passages(r)
        if not ps:
            done[key] = {'split': False, 'why': 'no passage'}
            continue
        text = '\n\n'.join(f'[{k}] {t}' for k, t in ps)
        try:
            res = check(ask(r['court'], f'Opinion of the {COURT_WORDS[r["court"]]}, {r.get("n", "")} ({r.get("d", "")[:4]}).\n\n{text}'), r, text)
        except Exception as e:  # noqa: BLE001 - the model server can drop a request; retry later
            print('model error', e, flush=True)
            time.sleep(30)
            continue
        if key in done:
            res['retried'] = True
        done[key] = res
        n += 1
        kept += bool(res.get('split'))
        if '--show' in a:
            print(r['court'], r.get('d', '')[:4], r.get('n', '')[:60], '->', json.dumps(res, ensure_ascii=False)[:400], flush=True)
        if n % 10 == 0:
            json.dump(done, open(path, 'w', encoding='utf-8'))
            print(n, 'read this run,', kept, 'kept as splits', flush=True)
        if n >= lim:
            break
    json.dump(done, open(path, 'w', encoding='utf-8'))
    print(('finished' if n < lim else 'paused'), n, 'read this run,', kept, 'kept;', len(done), 'in store', flush=True)


if __name__ == '__main__':
    main()
