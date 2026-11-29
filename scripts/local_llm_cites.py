"""Second pass over fulltext_cites.py's results with the local model (Ollama): the citation-like fragments the regular
patterns could not parse (saved as 'odd' snippets, mostly OCR digit errors like "9o HARV. L. REV. l23") are read by the
model, which returns the volume, reporter and page it can make out. Each answer is then held to the same tests as the
regex pass: the journal must be one build_crosslinks knows, the volume + first page (or title) must match an indexed
article dated no later than the citing one, and a U.S. Reports / S. Ct. cite must match a case's `cit`. Answers that
do not match are dropped, so the model can only add citations that check out.

Results are merged into data/raw/fulltext/<id>.json ('a', 'c', 'n'), marked 'llm' so reruns skip them; then run
`python scripts/fulltext_cites.py build`. Resumable; runs until every file with snippets is done, then polls for new
ones while the fetch is still running.
    python scripts/local_llm_cites.py [--model qwen3:8b] [--once]
"""
import collections, glob, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crosslinks as bc  # noqa: E402
import fulltext_cites as F  # noqa: E402

OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
BATCH = 25
SCHEMA = {'type': 'object', 'properties': {'items': {'type': 'array', 'items': {'type': 'object', 'properties': {
    'i': {'type': 'integer'}, 'kind': {'type': 'string', 'enum': ['law review', 'U.S.', 'S. Ct.', 'none']},
    'volume': {'type': 'integer'}, 'journal': {'type': 'string'}, 'page': {'type': 'integer'}},
    'required': ['i', 'kind', 'volume', 'journal', 'page']}}}, 'required': ['items']}
SYSTEM = """You read OCR text from law review footnotes. Each numbered snippet contains, near its end, one legal citation whose numbers
or letters may be garbled by OCR (e.g. o/O for 0, l/I for 1, S for 5, B for 8, Z for 2). For each snippet, give the
citation at its end: kind ("law review", "U.S." for United States Reports, "S. Ct." for Supreme Court Reporter, or
"none" if it is not a citation), the volume number, the journal's abbreviation as printed (e.g. "Harv. L. Rev."), and
the first page number. Correct only clear OCR misreadings; never guess a number you cannot read (use kind "none").
Return exactly one item per snippet, in order, with i = the snippet's number."""


def ask(model, snippets):
    body = json.dumps({'model': model, 'stream': False, 'think': False, 'format': SCHEMA,
                       'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'{len(snippets)} snippets; return {len(snippets)} items.\n' + '\n'.join(f'[{i}] {s}' for i, s in enumerate(snippets))}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.loads(json.load(r)['message']['content']).get('items', [])


def run(model, once):
    _, arts, matcher, cases_by_cit, _ = F.setup()
    A = {a['id']: a for a in arts}
    while True:
        files = [p for p in glob.glob(os.path.join(F.RAW, '*.json'))]
        todo = []
        for p in files:
            try:
                r = json.load(open(p, encoding='utf-8'))
            except Exception:
                continue
            if r.get('odd') and 'llm' not in r:
                todo.append((p, r))
        print(f'{len(todo)} articles with unparsed snippets', flush=True)
        for k, (p, r) in enumerate(todo):
            aid = os.path.basename(p)[:-5]
            a = A.get(aid, {'id': aid})
            arts_c, cs = collections.Counter(dict(map(tuple, r.get('a', [])))), collections.Counter(dict(map(tuple, r.get('c', []))))
            added = 0
            odd = r['odd']
            for b in range(0, len(odd), BATCH):
                chunk = odd[b:b + BATCH]
                try:
                    items = ask(model, chunk)
                except Exception as e:
                    print('  model error', aid, e, flush=True); time.sleep(30); items = []
                for it in items:
                    i = it.get('i')
                    if not isinstance(i, int) or not 0 <= i < len(chunk) or it.get('kind') == 'none':
                        continue
                    v, pg = it.get('volume'), it.get('page')
                    if not v or not pg:
                        continue
                    if it['kind'] in ('U.S.', 'S. Ct.'):
                        c = cases_by_cit.get(f"{int(v)} {it['kind']} {int(pg)}")
                        if c:
                            cs[c] += 1; added += 1
                        continue
                    for j, vv, pp, _ in bc.lr_cites(f"{v} {it.get('journal', '')} {pg}"):
                        m = matcher.find(j, vv, pp, chunk[i], (a.get('y') or 9999) + 1)
                        if m and m['id'] != aid:
                            arts_c[m['id']] += 1; added += 1
            r['a'] = sorted(arts_c.items(), key=lambda x: -x[1])
            r['c'] = sorted(cs.items(), key=lambda x: -x[1])
            r['llm'] = added
            tmp = p + '.tmp'
            json.dump(r, open(tmp, 'w', encoding='utf-8'))
            os.replace(tmp, p)
            print(f'  [{k + 1}/{len(todo)}] {aid}: {len(odd)} snippets, +{added} matched', flush=True)
        if once:
            break
        time.sleep(600)       # the fetch may still be adding files


if __name__ == '__main__':
    a = sys.argv[1:]
    run(a[a.index('--model') + 1] if '--model' in a else 'qwen3:8b', '--once' in a)
