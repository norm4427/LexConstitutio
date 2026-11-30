"""Second, stricter local-model pass over books added by books_add.py (the classifier could not reject books in 'strong' batches).
Asks qwen3:8b (num_ctx 8192) yes/no: is this primarily a scholarly or general-audience book ABOUT constitutional law, constitutional
history/government, courts or civil-rights law? Writes data/raw/books_cands/verified.json {ol_key: bool}; resumable.
   python scripts/books_verify.py            verify new books
   python scripts/books_verify.py --prune    drop books judged 'no' from docs/data/books.js"""
import json, os, sys, time, urllib.request
OUT = 'data/raw/books_cands'; P = 'docs/data/books.js'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
SCHEMA = {'type': 'object', 'properties': {'items': {'type': 'array', 'items': {'type': 'object', 'properties': {'i': {'type': 'integer'}, 'ok': {'type': 'boolean'}}, 'required': ['i', 'ok']}}}, 'required': ['items']}
SYSTEM = """You check books for a law-school study site on constitutional law. For each numbered book (title, authors, year, subject headings) answer ok=true
ONLY if it is mainly about constitutional law, the U.S. or another country's constitution, constitutional history or theory, the courts and judicial review,
separation of powers/federalism, voting and elections law, or civil-rights/civil-liberties law. Answer ok=false for novels, memoirs, children's books, true crime,
journalism or biography that is not about constitutional law or the courts, general history, practice guides for other fields, museum/library guides, economics,
and anything you cannot tell. Return one item per book in order, i = its number."""
def load():
    s = open(P, encoding='utf-8').read(); return s, json.loads(s[s.index('{'):s.rindex('}') + 1])
def ask(rows):
    lines = [f"[{i}] {r['title']} | {', '.join(r['authors'][:2])} | {r['year']} | {'; '.join(r['subjects'][:8])}" for i, r in enumerate(rows)]
    body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': f'{len(rows)} books.\n' + '\n'.join(lines)}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r: return json.loads(json.load(r)['message']['content']).get('items', [])
def main():
    cands = json.load(open(f'{OUT}/ol_cands.json', encoding='utf-8')); vp = f'{OUT}/verified.json'
    ver = json.load(open(vp, encoding='utf-8')) if os.path.exists(vp) else {}
    s, D = load()
    keyed = [(b['ol'].replace('https://openlibrary.org', ''), b) for b in D['books'] if b.get('ol', '').startswith('https://openlibrary.org/works/')]
    if '--prune' in sys.argv:
        bad = {k for k, v in ver.items() if v is False}
        keep = [b for b in D['books'] if b.get('ol', '').replace('https://openlibrary.org', '') not in bad or b.get('essential')]
        print('dropping', len(D['books']) - len(keep), 'of', len(D['books']))
        D['books'] = keep; i = s.index('{'); j = s.rindex('}') + 1
        open(P, 'w', encoding='utf-8', newline='').write(s[:i] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + s[j:]); return
    todo = [k for k, b in keyed if k in cands and k not in ver and k in json.load(open(f'{OUT}/classified.json', encoding='utf-8'))]
    print(len(todo), 'to verify', flush=True)
    for n in range(0, len(todo), 15):
        ch = todo[n:n + 15]
        try: items = ask([cands[k] for k in ch])
        except Exception as e: print('model error', e, flush=True); time.sleep(30); continue
        for it in items:
            if isinstance(it.get('i'), int) and it['i'] < len(ch): ver[ch[it['i']]] = bool(it['ok'])
        json.dump(ver, open(vp, 'w', encoding='utf-8'))
        if (n // 15) % 10 == 0: print(n + len(ch), sum(1 for v in ver.values() if v), 'ok', flush=True)
    print('finished', len(ver), sum(1 for v in ver.values() if v), 'ok', flush=True)
main()
