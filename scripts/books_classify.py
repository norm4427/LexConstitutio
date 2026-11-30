"""Local model (Ollama qwen3:8b) decides which Open Library candidates (books_harvest.py) are books on constitutional law and
sorts the keepers into the Books sections. Only title, authors, year, publisher and subject headings go to the model; it can
only choose among fixed labels, so nothing it writes reaches the site. Existing books are skipped.
Writes data/raw/books_cands/classified.json {key: {cat}}; resumable.   python scripts/books_classify.py"""
import json, os, re, sys, time, urllib.request
OUT = 'data/raw/books_cands'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
CATS = ['Introductions & Primers', 'Theory & Interpretation', 'History & Founding', 'The Supreme Court', 'Structure & Powers', 'Rights & Liberties', 'Democracy & Elections', 'Comparative & International']
SCHEMA = {'type': 'object', 'properties': {'items': {'type': 'array', 'items': {'type': 'object', 'properties': {
    'i': {'type': 'integer'}, 'cat': {'type': 'string', 'enum': CATS + ['not constitutional law']}}, 'required': ['i', 'cat']}}}, 'required': ['items']}
SYSTEM = """You help build a library of books on constitutional law for a law-school study site focused on the United States. For each numbered book
(title, authors, year, publisher, subject headings) choose ONE section:
- Introductions & Primers: short or beginner-friendly overviews of the Constitution and constitutional law
- Theory & Interpretation: constitutional theory, originalism, interpretation, judicial philosophy, jurisprudence of the Constitution
- History & Founding: the framing, ratification, early republic, Civil War and Reconstruction amendments, constitutional history
- The Supreme Court: the Court as an institution, justices, biographies of justices, histories of the Court, landmark-case studies
- Structure & Powers: separation of powers, federalism, presidency, Congress, commerce, war powers, administrative state, judicial review
- Rights & Liberties: speech, religion, privacy, equal protection, due process, criminal procedure, civil rights, gun rights, abortion
- Democracy & Elections: voting, elections, representation, political parties, electoral college, democracy and the Constitution
- Comparative & International: constitutional law of other countries, comparative or international constitutionalism
Original writings of the framers (e.g. The Federalist) and texts or studies of the U.S. Constitution belong in History & Founding. Answer "not constitutional law" (when allowed) only for textbooks of other fields, general history or politics without a constitutional-law focus, fiction, state
or local practice guides, bar-exam outlines of other subjects, and anything you cannot tell is about constitutional law.
Return one item per book, in order, with i = the book's number."""
BATCH = 15
nt = lambda s: re.sub(r'[^a-z0-9]+', '', (s or '').lower())

STRONG = re.compile(r'constitution|supreme court|civil rights|civil liberties|judicial review|bill of rights|first amendment|freedom of (?:speech|religion|the press)|due process|equal protection|separation of powers|federalism|legislation|election|voting', re.I)

def schema(strong):
    sc = json.loads(json.dumps(SCHEMA)); en = sc['properties']['items']['items']['properties']['cat']
    en['enum'] = CATS if strong else CATS + ['not constitutional law']
    return sc

def plausible(v):
    t = v['title']
    if sum(ord(ch) > 127 for ch in t) > 3: return False
    if any(a.rstrip().endswith('.') and ' ' not in a.strip().rstrip('.') for a in v['authors']): return False     # "Poland.", "Germany"
    if re.search(r'\((?:1[5-9]|20)\d\d\)$', t.strip()) or re.search(r'^(?:Treaties|Constituci|Constitu[iy]|Grundgesetz|Kodeks|Legisla)', t): return False
    return True

def ask(model, rows, strong):
    lines = [f"[{i}] {r['title']} | {', '.join(r['authors'])} | {r['year']} | {r['publisher']} | {'; '.join(r['subjects'][:8])}" for i, r in enumerate(rows)]
    body = json.dumps({'model': model, 'stream': False, 'think': False, 'format': schema(strong), 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': f'{len(rows)} books.\n' + '\n'.join(lines)}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content']).get('items', [])

def main():
    model = sys.argv[sys.argv.index('--model') + 1] if '--model' in sys.argv else 'qwen3:8b'
    cands = json.load(open(f'{OUT}/ol_cands.json', encoding='utf-8'))
    s = open('docs/data/books.js', encoding='utf-8').read(); have = {nt(b['title']) for b in json.loads(s[s.index('{'):s.rindex('}') + 1])['books']}
    path = f'{OUT}/classified.json'
    cl = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    todo = [(k, v) for k, v in cands.items() if k not in cl and nt(v['title']) not in have and (v['editions'] >= 3 or v['ratings'] >= 2) and plausible(v)]
    todo.sort(key=lambda kv: not bool(STRONG.search(' '.join(kv[1]['subjects']))))
    print(len(todo), 'to classify', flush=True)
    for b in range(0, len(todo), BATCH):
        chunk = todo[b:b + BATCH]
        strong = all(STRONG.search(' '.join(v['subjects'])) for _, v in chunk)   # the sort puts these first
        try: items = ask(model, [v for _, v in chunk], strong)
        except Exception as e: print('model error', e, flush=True); time.sleep(30); continue
        got = {it['i']: it['cat'] for it in items if isinstance(it.get('i'), int)}
        for i, (k, v) in enumerate(chunk):
            if i in got: cl[k] = {'cat': got[i]}
        json.dump(cl, open(path, 'w', encoding='utf-8'))
        if (b // BATCH) % 10 == 0: print(b + len(chunk), sum(1 for x in cl.values() if x['cat'] != 'not constitutional law'), 'kept', flush=True)
    print('finished', len(cl), flush=True)
main()
