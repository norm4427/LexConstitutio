"""Local model (Ollama, qwen3:8b) writes a 2-4 sentence abstract for articles that have no real one, from the article's own text.

Which articles: site-data/articles/articles.js `ab` is empty, a citation/review header, JSTOR boilerplate or under 150 characters
(scripts/abstract_quality.py), and the full text is in the CORE text cache data/raw/core/txt/<id>.txt. Most-cited first.
Review store (not live): data/raw/abstracts/local_abstracts.json {id: {"ab": text, "model", "date"} | {"skip": reason}}.
Mechanical checks before an abstract is kept: 2-7 sentences, 35-130 words, no first person or "the text/excerpt" talk, every
"X v. Y" appears in the article text, every number of 3+ digits (years, sums) appears in the text, most of its content words
occur in the text. Resumable. A flag file data/raw/abstracts/PAUSED stops the job at the next article.
Requests use num_ctx 8192, think false, a JSON schema and a 3600 s timeout, and queue behind the other jobs on the shared GPU.

  python scripts/local_llm_abstracts.py --generate 5000 [--ids id1,id2] [--model qwen3:8b]
  python scripts/local_llm_abstracts.py --publish        writes docs/data/ab-ai.js {id: abstract} for every kept abstract
                                                         whose article still has no real abstract
  python scripts/local_llm_abstracts.py --stats
"""
import json, os, re, sys, time, urllib.request
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abstract_quality as Q

OUT = 'data/raw/abstracts'; STORE = f'{OUT}/local_abstracts.json'; PAUSE = f'{OUT}/PAUSED'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
SCHEMA = {'type': 'object', 'properties': {'abstract': {'type': 'string'}}, 'required': ['abstract']}
SYSTEM = ("You write abstracts for U.S. constitutional-law journal articles. Read the article text and write a 2-4 sentence abstract "
          "(60-110 words) in the third person: the question or problem, the author's thesis or argument, and the main legal sources "
          "or cases the argument turns on. Use only what the text says. Do not invent cases, dates or holdings, do not quote, and do "
          "not mention 'the text', 'the excerpt' or 'the passage'. If the text is garbled or has no discernible argument, return an empty abstract.")
STOP = set('the of and a to in for on that this with as by is are was be it its from an or at which not their his her has have had but'.split())


def words(s): return [w for w in re.findall(r'[a-z]{4,}', s.lower()) if w not in STOP]
def norm(s): return re.sub(r'[^a-z0-9 ]', '', re.sub(r'\s+', ' ', s.lower().replace('’', "'")))


def article_text(aid):
    t = open(f'data/raw/core/txt/{aid}.txt', encoding='utf-8', errors='ignore').read()
    t = re.sub(r'\s+', ' ', t)
    i = t.find('Available at:')                    # Digital Commons cover page: the article starts after it
    if 0 <= i < 3000: t = t[i + 120:]
    return t


def pick(t):
    """~8,500 characters: the opening (introduction, thesis) and the end (conclusion), which fits the 8k context."""
    if len(t) <= 8500: return t
    return t[:6700] + ' [...] ' + t[-1800:]


def check(ab, text):
    ab = re.sub(r'\s+', ' ', ab or '').strip()
    if not ab: return 'empty'
    n = len(ab.split())
    if not 35 <= n <= 130: return f'length {n}'
    sents = [s for s in re.split(r'(?<=[a-z0-9\)\"”]\.)\s+(?=[A-Z])', ab) if s.strip()]
    if not 2 <= len(sents) <= 7: return f'{len(sents)} sentences'   # 5 rejected ~10% of good abstracts (Dec 4); 130 words still caps length
    if re.search(r'\b(I|we|my|our)\b', ab) or re.search(r'\b(the (provided )?(text|excerpt|passage)|this (excerpt|passage))\b', ab, re.I): return 'voice'
    nt = norm(text)
    for m in re.finditer(r"([A-Z][\w.'&-]*(?: [A-Z][\w.'&-]*){0,4}) v\. ([A-Z][\w.'&-]*(?: [A-Z][\w.'&-]*){0,4})", ab):
        if norm(m.group(0)) not in nt and norm(m.group(1)) + ' v ' + norm(m.group(2)) not in nt: return 'case not in text: ' + m.group(0)
    for num in re.findall(r'\b\d{3,}\b', ab):
        if num not in text.replace(',', ''): return 'number not in text: ' + num
    # proper names (capitalised words not opening a sentence) must occur in the text: catches invented scholars, cases and statutes
    tl = text.lower()
    for sent in sents:
        for w in re.findall(r"(?<=[a-z,;:] )([A-Z][a-z]{2,})", sent):
            if w.lower() not in tl: return 'name not in text: ' + w
    tw = set(words(text)); aw = words(ab)
    if aw and sum(1 for w in aw if w in tw) / len(aw) < .85: return 'content words not in text'
    return None


def ask(model, user):
    body = json.dumps({'model': model, 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0.2},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r: return json.loads(json.load(r)['message']['content']).get('abstract', '')


def load(): return json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}
def save(st):
    os.makedirs(OUT, exist_ok=True); tmp = STORE + '.tmp'
    json.dump(st, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, STORE)


def queue(ids=None):
    A = Q.load(); have = {f[:-4] for f in os.listdir('data/raw/core/txt')}
    q = [a for a in A if a['id'] in have and Q.kind(a.get('ab')) != 'real' and (not ids or a['id'] in ids)]
    return sorted(q, key=lambda a: -int(a.get('c') or 0))


def generate(n, model, ids=None):
    st = load(); done = 0
    todo = [a for a in queue(ids) if a['id'] not in st]
    print(len(todo), 'articles to write', flush=True)
    for a in todo:
        if done >= n: break
        if os.path.exists(PAUSE): print('paused', flush=True); return
        text = article_text(a['id'])
        if len(text) < 2500 or len(re.findall(r'[A-Za-z]{3,}', text)) < 0.5 * len(text.split()):
            st[a['id']] = {'skip': 'no usable text'}; save(st); continue
        feedback = ''
        for attempt in range(2):
            try:
                t0 = time.time()
                ab = ask(model, f"Title: {a['t']}\nJournal: {a.get('j','')} ({a.get('y','')})\n\n<article>\n{pick(text)}\n</article>\n\nWrite the abstract.{feedback}")
            except Exception as e:
                print('  model error', a['id'], e, flush=True); time.sleep(30); ab = None; break
            bad = check(ab, text)
            if not bad:
                st[a['id']] = {'ab': re.sub(r'\s+', ' ', ab).strip(), 'model': f'{model} (local)', 'date': date.today().isoformat()}; save(st); done += 1
                print(f"ok {a['id']} ({time.time() - t0:.0f}s)", flush=True); break
            feedback = f'\n\nYour previous attempt failed a check ({bad}). Use only names, cases and numbers that appear in the article text.'
        else:
            st[a['id']] = {'skip': 'checks failed: ' + bad}; save(st); print('  skipped', a['id'], bad, flush=True)
    print('finished', done, 'abstracts this run', flush=True)


FIX = {'clr-3645': [("the New York Supreme Court's decision", "the New York Court of Appeals' decision")]}     # errors found by hand


def tidy(k, t):
    for a, b in FIX.get(k, []):
        t = t.replace(a, b)
    return re.sub(r'\*+(?=\S)([^*]+?)\*+', r'\1', t).strip()          # the page shows plain text, so *Roe v. Wade* showed its asterisks


def publish():
    st = load(); A = {a['id']: a for a in Q.load()}
    out = {k: tidy(k, v['ab']) for k, v in st.items() if 'ab' in v and k in A and Q.kind(A[k].get('ab')) != 'real'}
    open('docs/data/ab-ai.js', 'w', encoding='utf-8').write('window.AB_AI=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    print(len(out), 'abstracts -> docs/data/ab-ai.js')


if __name__ == '__main__':
    a = sys.argv[1:]
    model = a[a.index('--model') + 1] if '--model' in a else 'qwen3:8b'
    ids = set(a[a.index('--ids') + 1].split(',')) if '--ids' in a else None
    if '--generate' in a: generate(int(a[a.index('--generate') + 1]), model, ids)
    elif '--publish' in a: publish()
    elif '--stats' in a:
        st = load(); print(len(st), 'in store;', sum(1 for v in st.values() if 'ab' in v), 'kept;', len(queue()), 'in queue')
    else: print(__doc__)
