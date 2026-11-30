"""Step 3: for law review citations the Court printed that Crossref/OpenAlex could not resolve (case_cites_resolve.py: miss),
the local model (Ollama qwen3:8b) reads the text printed before the citation and returns the authors and the title.
Every answer is checked against that text: the title's words must appear in it in order (>= 85%) and each author's surname
must appear in it; anything else is dropped. Accepted entries are stored in data/raw/casecites/parsed.json
{key: {authors, title}} (resumable) and later become index entries marked as taken from the Court's citation.
   python scripts/case_cites_parse.py [--model qwen3:8b]"""
import json, os, re, sys, time, urllib.request
OUT = 'data/raw/casecites'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
SCHEMA = {'type': 'object', 'properties': {'items': {'type': 'array', 'items': {'type': 'object', 'properties': {
    'i': {'type': 'integer'}, 'authors': {'type': 'array', 'items': {'type': 'string'}}, 'title': {'type': 'string'}},
    'required': ['i', 'authors', 'title']}}}, 'required': ['items']}
SYSTEM = """Each numbered snippet is the end of a sentence in a U.S. Supreme Court opinion, ending just before a law review citation
(volume, journal, page). The text immediately before that citation normally gives the article's author(s) and title, e.g.
'See generally Pierce, Distinguishing Legislative Rules From Interpretative Rules,' -> authors ["Pierce"], title
"Distinguishing Legislative Rules From Interpretative Rules". Copy the author surname(s) (with first names or initials if
printed) and the title EXACTLY as printed, without quotation marks or trailing punctuation. Skip signals such as See, see
also, Cf., Comment, Note, Developments in the Law. If the snippet does not name an article, return authors [] and title "".
Return one item per snippet, in order, with i = the snippet's number."""
BATCH = 15
def norm(s): return re.sub(r'[^a-z0-9 ]+', ' ', (s or '').lower().replace('’', "'")).split()

def ask(model, texts):
    body = json.dumps({'model': model, 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'{len(texts)} snippets.\n' + '\n'.join(f'[{i}] {t}' for i, t in enumerate(texts))}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content']).get('items', [])

def check(pre, authors, title):
    pw, tw = norm(pre), [w for w in norm(title) if w]
    if len(tw) < 2: return False
    # words in order
    pos, hit = 0, 0
    for w in tw:
        try: pos = pw.index(w, pos) + 1; hit += 1
        except ValueError: pass
    if hit < 0.85 * len(tw): return False
    for a in authors:
        sn = norm(a)
        if not sn or sn[-1] not in pw: return False
    return True

def main():
    model = sys.argv[sys.argv.index('--model') + 1] if '--model' in sys.argv else 'qwen3:8b'
    path = f'{OUT}/parsed.json'
    parsed = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    while True:
        res = json.load(open(f'{OUT}/resolved.json', encoding='utf-8'))
        todo = [(k, v) for k, v in res.items() if v.get('miss') and k not in parsed and len(v.get('pre', '')) > 12]
        print(len(todo), 'to parse', flush=True)
        if not todo: break
        for b in range(0, len(todo), BATCH):
            chunk = todo[b:b + BATCH]
            try: items = ask(model, [v['pre'] for _, v in chunk])
            except Exception as e:
                print('model error', e, flush=True); time.sleep(30); continue
            got = {it['i']: it for it in items if isinstance(it.get('i'), int)}
            for i, (k, v) in enumerate(chunk):
                it = got.get(i) or {}
                ok = check(v['pre'], it.get('authors') or [], it.get('title') or '')
                parsed[k] = {'authors': it.get('authors') or [], 'title': it.get('title') or ''} if ok else {'skip': True}
            json.dump(parsed, open(path, 'w', encoding='utf-8'))
            print(b + len(chunk), 'done,', sum(1 for x in parsed.values() if not x.get('skip')), 'accepted', flush=True)
        time.sleep(60)
        break   # rerun the script after case_cites_resolve.py adds more
main()
