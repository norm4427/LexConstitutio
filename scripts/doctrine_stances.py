"""Doctrine pages, stance sorting (PLANS/doctrines.md): the local model (qwen3:8b, num_ctx 8192, think false, JSON schema)
sorts each doctrine's cases and articles into the doctrine's camps (scripts/doctrine_taxonomy.py), and each article into an
interpretive approach (originalist / living / other).

Inputs: docs/data/doctrines.js (the cases and articles on each page; run build_doctrines.py first), the case's summary as the
site shows it (supremecourt.gov holding, Oyez description and question; docs/data/scotus.js) and the article's title and
abstract (site-data/articles/articles.js). Cases with none of those texts are skipped. Only those texts go to the model.

Mechanical checks before a label is kept (otherwise the item is stored as "none" so it is not asked again):
  - camp must be one of the doctrine's camp ids, method one of originalism / living / other;
  - confidence must be "high";
  - the quote (>= 25 characters) must occur verbatim (case/whitespace-insensitive) in the input text.
A case's camp is the camp its HOLDING supports (the majority's side), not the dissent's.

A label that names a camp is then checked by a second yes/no request and dropped unless confirmed.
Cache (review store): data/raw/doctrine_stances/cache.json {"<doctrine>|c|<case id>" or "|a|<article id>": result}.
Output: data/raw/doctrine_stances/labels.json, read by build_doctrines.py: {doctrine: {"c": {case: camp}, "a": {article:
camp}, "m": {article: method}}}. Written every 50 items. Resumable; data/raw/doctrine_stances/PAUSED stops the job.
  python scripts/doctrine_stances.py [--limit N] [--only DOCTRINE] [--show]
"""
import json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'raw', 'doctrine_stances')
CACHE, LABELS, PAUSED = os.path.join(OUT, 'cache.json'), os.path.join(OUT, 'labels.json'), os.path.join(OUT, 'PAUSED')
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
MAXCHARS = 5000

def load(name):
    s = open(os.path.join(ROOT, 'docs', 'data', name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))

SYSTEM = """You sort constitutional law material by the position it takes on one doctrine: {doctrine}.
The camps:
{camps}
You get either a Supreme Court case summary or a law review article's title and abstract.
- For a CASE: camp is the camp the Court's holding (the majority) supports. Use "none" if the holding does not clearly take \
one camp's side on this doctrine (for example a narrow, procedural or unrelated ruling).
- For an ARTICLE: camp is the camp the article argues for. Use "none" if it is descriptive, empirical, historical without \
taking a side, critical of both, or about something else. Also give method: "originalism" if the article argues from \
original meaning, original understanding or founding-era history as binding; "living" if it argues from evolving values, \
precedent-driven development, consequences or the common good; "other" for another clear method; "none" if unclear or \
not applicable. Writing ABOUT originalism is not the same as arguing FROM it.
Fill "thesis" first: one sentence saying what this text itself argues or holds. Then "takes_side": true only if that thesis is an answer to the question the camps disagree about. It is false for: a different subject that only mentions the doctrine (for example the rights of one group, one statute or one treaty); a history of a debate or of how people have talked about it; a survey, description or empirical study; a book review that reports another author's view. When takes_side is false, camp is "none". Most articles are "none"; do not force a camp.
- Never pick a camp because the text criticizes or describes it. The quote must be the author's (or the Court's) own position, not a view they report in order to answer it.
- confidence: "high" only if the text itself makes the position plain; otherwise "low".
- quote: one phrase of at least six words copied exactly from the text that shows the position, or "" for none."""

def schema(camp_ids, article):
    p = {'thesis': {'type': 'string'}, 'takes_side': {'type': 'boolean'}, 'camp': {'type': 'string', 'enum': camp_ids + ['none']}, 'confidence': {'type': 'string', 'enum': ['high', 'low']},
         'quote': {'type': 'string'}}
    if article: p['method'] = {'type': 'string', 'enum': ['originalism', 'living', 'other', 'none']}
    return {'type': 'object', 'properties': p, 'required': list(p)}

def ask(system, text, sch):
    body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False, 'format': sch, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': text}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    for attempt in range(5):   # timeouts are retried, never recorded as skips
        try:
            with urllib.request.urlopen(req, timeout=3600) as r:
                return json.loads(json.load(r)['message']['content'])
        except urllib.error.HTTPError as e:
            # junk input (e.g. an "abstract" that is just the title) makes the model loop; Ollama then aborts with this
            # error on every retry. Treat it as no answer, which check() records as camp "none".
            if e.code == 500 and b'repeat limit' in e.read(): print('model looped; recorded as none', flush=True); return {}
            print('retry', attempt + 1, e, flush=True); time.sleep(30 * (attempt + 1))
        except Exception as e:
            print('retry', attempt + 1, e, flush=True); time.sleep(30 * (attempt + 1))
    raise SystemExit('model unreachable; rerun to resume')

VERIFY = """You check one label strictly. Position: "{name}: {desc}"
Read the text. Answer supports = true only if the text ITSELF argues for (for a case: the holding adopts) that exact position, so that a law professor would list it as an example of that position. Answer false if it is only on a related subject, applies the courts' power without arguing about it, concerns how some other legal question should be decided, or you have to infer the position."""

def confirmed(camp, text):
    sch = {'type': 'object', 'properties': {'why': {'type': 'string'}, 'supports': {'type': 'boolean'}}, 'required': ['why', 'supports']}
    return ask(VERIFY.replace('{name}', camp['name']).replace('{desc}', camp['desc']), text, sch).get('supports') is True

def NORM(s): return re.sub(r'\s+', ' ', (s or '').replace('â€™', "'").replace('â€˜', "'").replace('â€œ', '"').replace('â€', '"')).strip().lower()

def check(res, text, camp_ids, article):
    out = {'camp': 'none'}
    q = NORM(res.get('quote'))
    ok = res.get('confidence') == 'high' and len(q) >= 25 and q in NORM(text)
    if ok and res.get('takes_side') is True and res.get('camp') in camp_ids: out['camp'] = res['camp']
    if article: out['method'] = res.get('method') if ok and res.get('method') in ('originalism', 'living', 'other') else 'none'
    if ok: out['quote'] = res.get('quote')
    return out

def main():
    args = sys.argv[1:]
    limit = int(args[args.index('--limit') + 1]) if '--limit' in args else 10 ** 9
    only = args[args.index('--only') + 1] if '--only' in args else None
    os.makedirs(OUT, exist_ok=True)
    D = load('doctrines')
    S = {c['id']: c for c in load('scotus')['cases']}
    A = {a['id']: a for a in load('../../site-data/articles/articles')['articles']}
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    jobs = []
    for d in D['d']:
        if only and d['id'] != only: continue
        for cid, _ in d['cases']:
            c = S.get(cid, {})
            text = '\n'.join(x for x in [c.get('h') and 'Holding: ' + c['h'], c.get('ds') and 'Summary: ' + c['ds'], c.get('q') and 'Question: ' + c['q']] if x)
            if text: jobs.append((d, 'c', cid, f"Case: {c['n']} ({c.get('y', '')})\n{text}"))
        for aid in d['articles']:
            a = A.get(aid)
            if a and (a.get('ab') or '').strip(): jobs.append((d, 'a', aid, f"Article: {a['t']}\nAbstract: {a['ab'][:MAXCHARS]}"))
    todo = [j for j in jobs if f"{j[0]['id']}|{j[1]}|{j[2]}" not in cache]
    print(f'{len(jobs)} items, {len(todo)} to do', flush=True)
    n = 0
    for d, kind, iid, text in todo[:limit]:
        if os.path.exists(PAUSED): print('paused'); break
        ids = [c['id'] for c in d['camps']]
        camps = '\n'.join(f"- {c['id']}: {c['name']}. {c['desc']}" for c in d['camps'])
        res = ask(SYSTEM.replace('{doctrine}', d['name']).replace('{camps}', camps), text, schema(ids, kind == 'a'))
        r = check(res, text, ids, kind == 'a')
        if r['camp'] != 'none' and not confirmed(next(c for c in d['camps'] if c['id'] == r['camp']), text): r['camp'] = 'none'
        cache[f"{d['id']}|{kind}|{iid}"] = r
        n += 1
        if '--show' in args: print(d['id'], kind, iid, r, flush=True)
        if n % 50 == 0: save(cache); print(f'{n} done', flush=True)
    save(cache)
    print(f'finished {n}', flush=True)

def save(cache):
    tmp = CACHE + '.tmp'
    json.dump(cache, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, CACHE)
    lab = {}
    for k, r in cache.items():
        did, kind, iid = k.split('|', 2)
        L = lab.setdefault(did, {})
        if r.get('camp', 'none') != 'none': L.setdefault(kind, {})[iid] = r['camp']
        if kind == 'a' and r.get('method', 'none') != 'none': L.setdefault('m', {})[iid] = r['method']
    tmp = LABELS + '.tmp'
    json.dump(lab, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, LABELS)

if __name__ == '__main__':
    main()
