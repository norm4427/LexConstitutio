"""Local model (Ollama, qwen3:8b) writes a structured summary of an article from the article's own text: thesis, main arguments,
method and the objections it answers, each with the sentence of the article it rests on, plus its key authorities
(ops/Research Features Roadmap.md, B7).

Which articles: the TOP most-cited articles with a full text in the CORE cache data/raw/core/txt/<id>.txt, most cited first.
Review store (NOT live): data/raw/summaries/local_summaries.jsonl, one line per article:
  {"id", "th": [line, quote], "ar": [[line, quote], ...], "me": [line, quote], "ob": [line, quote], "au": [names], "m", "d"}
  or {"id", "skip": reason}
Checks before anything is stored: every quote is 6 to 45 words and occurs word for word in the article; the line and its quote
share content words; no name, case or number in a line that the article lacks; every authority named occurs in the article. A line
that fails is dropped; an article without a checked thesis and at least one checked argument is asked once more, then skipped.
Resumable. data/raw/summaries/PAUSED stops the job at the next article. Requests use num_ctx 8192, think false, a JSON
schema and a 3600 s timeout; a model or connection error is retried on the next run, never stored.

  python scripts/local_llm_summaries.py --generate 100000 [--ids id1,id2]
  python scripts/local_llm_summaries.py --stats
  python scripts/local_llm_summaries.py --sample 10     print random stored summaries with their quotes, for a hand check
"""
import json, os, random, re, sys, time
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abstract_quality as Q
from local_llm_abstracts import article_text, words, OLLAMA

OUT = 'data/raw/summaries'
STORE = f'{OUT}/local_summaries.jsonl'
PAUSE = f'{OUT}/PAUSED'
MODEL = 'qwen3:8b'
TOP = 5000          # the most-cited articles only; raise it for a later pass
LINE = {'type': 'object', 'properties': {'line': {'type': 'string'}, 'quote': {'type': 'string'}}, 'required': ['line', 'quote']}
SCHEMA = {'type': 'object', 'properties': {
    'thesis': LINE, 'arguments': {'type': 'array', 'items': LINE, 'maxItems': 4}, 'method': LINE, 'objection': LINE,
    'authorities': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 6}},
    'required': ['thesis', 'arguments', 'method', 'objection', 'authorities']}
SYSTEM = (
    "You summarize U.S. constitutional-law journal articles for a research index. Use only the article text given. For each item write "
    "\"line\": one plain sentence of 12 to 35 words in the third person, and \"quote\": one passage of 8 to 40 words copied exactly, "
    "character for character, from the article's own prose, that says what the line says.\n"
    "- thesis: the author's main claim.\n"
    "- arguments: two to four separate reasons the author gives for the thesis.\n"
    "- method: how the author argues (for example historical sources, reading of case law, constitutional text, theory, empirical data).\n"
    "- objection: a counterargument the author discusses and how the author answers it. Leave both strings empty if there is none.\n"
    "- authorities: up to six cases, statutes or books the argument relies on most, named exactly as in the text.\n"
    "Do not start a line with 'The article' or 'The author' every time. Never quote a footnote, a heading, a table of contents or another "
    "writer's words. If the text is garbled or makes no argument, leave every string empty.")


def flat(s):
    s = re.sub(r'[‘’`´]', "'", re.sub(r'[“”«»]', '"', s or ''))
    return re.sub(r'\s+', ' ', re.sub(r'[‐-―]', '-', s)).strip()


def clean(t):
    t = re.sub(r'(?<=[a-z])- (?=[a-z]{2})', '', re.sub(r'\s+', ' ', t))      # words the PDF broke at a line end
    return t


def pick(t, first=14000, last=4000):
    return t if len(t) <= first + last else t[:first] + ' [...] ' + t[-last:]


def locate(quote, text, low):
    """The article's own words for a quote (case and quotation marks aside), or ''."""
    q = flat(quote).strip(' "\'.…')
    if not 6 <= len(q.split()) <= 45 or '[...]' in q:
        return ''
    i = low.find(q.lower())
    return text[i:i + len(q)] if i >= 0 else ''


CITED = re.compile(r'\b\d+ [A-Z][A-Za-z.& ]{2,40} \d+|\bsupra note|\beds?\.,? \d{4}|\(\d{4}\)$')


def line_problem(line, quote, low):
    if CITED.search(quote):
        return 'quote is a citation'
    if not 6 <= len(line.split()) <= 50:
        return 'length'
    if re.search(r'\b(I|we|my|our)\b', line) or re.search(r'\bthe (provided )?(text|excerpt|passage)\b', line, re.I):
        return 'voice'
    for n in re.findall(r'\b\d{3,}\b', line):
        if n not in low:
            return 'number ' + n
    for w in re.findall(r"(?<=[a-z,;:] )([A-Z][a-z]{2,})", line):
        if w.lower() not in low:
            return 'name ' + w
    stems = lambda s: {w[:6] for w in words(s)}
    return '' if len(stems(line) & stems(quote)) >= 2 else 'quote does not match line'


def vet(r, text):
    low = text.lower()
    why = []

    def one(x, name):
        line, quote = flat((x or {}).get('line')), (x or {}).get('quote')
        line = re.sub(r'^(?:The|This) (?:article|author|paper|essay|note)(?: also)? (?:argues|claims|contends|asserts|maintains|suggests|states|explains) that (\w)', lambda m: m.group(1).upper(), line)
        if not line:
            return None
        q = locate(quote, text, low)
        bad = 'quote not in text' if not q else line_problem(line, q, low)
        if bad:
            why.append(f'{name}: {bad}')
            return None
        return [line, q]
    out = {'th': one(r.get('thesis'), 'thesis'), 'ar': [], 'me': one(r.get('method'), 'method'), 'ob': one(r.get('objection'), 'objection')}
    seen = {out['th'][1]} if out['th'] else set()
    for x in r.get('arguments') or []:
        v = one(x, 'argument')
        if v and v[1] not in seen:
            seen.add(v[1]); out['ar'].append(v)
    au = []
    for a in r.get('authorities') or []:
        a = flat(a).strip(' .')
        if 4 <= len(a) <= 120 and a.lower() in low and a not in au and not re.search(r'repository|law review|scholarship', a, re.I):
            au.append(a)
    out['au'] = au
    return out, why


def ask(system, user, schema):
    import urllib.request
    body = json.dumps({'model': MODEL, 'stream': False, 'think': False, 'format': schema, 'options': {'num_ctx': 8192, 'temperature': 0.2},
                       'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


def load():
    st = {}
    if os.path.exists(STORE):
        for line in open(STORE, encoding='utf-8'):
            try:
                r = json.loads(line)
                st[r['id']] = r
            except ValueError:
                pass
    return st


def put(r):
    os.makedirs(OUT, exist_ok=True)
    with open(STORE, 'a', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')


def generate(n, ids=None):
    st = load()
    have = {f[:-4] for f in os.listdir('data/raw/core/txt')}
    top = sorted((a for a in Q.load() if a['id'] in have and not a.get('rv')), key=lambda a: -int(a.get('c') or 0))
    todo = [a for a in (top if ids else top[:TOP]) if a['id'] not in st and (not ids or a['id'] in ids)]
    print(len(todo), 'articles to summarize', flush=True)
    done = errors = 0
    for a in todo[:n]:
        if os.path.exists(PAUSE):
            print('paused', flush=True); return
        text = flat(clean(article_text(a['id'])))
        if len(text) < 4000 or len(re.findall(r'[A-Za-z]{3,}', text)) < 0.5 * len(text.split()):
            put({'id': a['id'], 'skip': 'no usable text'}); continue
        note, best, failed = '', None, False
        t0 = time.time()
        for _ in range(2):
            try:
                r = ask(SYSTEM, f"Title: {a['t']}\n\n<article>\n{pick(text)}\n</article>\n\nSummarize it as asked.{note}", SCHEMA)
            except Exception as e:
                print('  model error', a['id'], e, flush=True); failed = True; time.sleep(30); break
            v, why = vet(r, text)
            if best is None or (bool(v['th']), len(v['ar'])) > (bool(best['th']), len(best['ar'])):
                best = v
            if best['th'] and best['ar']:
                break
            note = ('\n\nYour previous answer failed checks (' + '; '.join(why[:4]) + '). Copy each quote exactly from the article text above.')
        if failed:
            errors += 1
            continue
        if best and best['th'] and best['ar']:
            put({'id': a['id'], **{k: v for k, v in best.items() if v}, 'm': MODEL, 'd': date.today().isoformat()})
            done += 1
            print(f"ok {a['id']} {len(best['ar'])} arguments ({time.time() - t0:.0f}s)", flush=True)
        else:
            put({'id': a['id'], 'skip': 'checks failed: ' + '; '.join(why[:4])})
            print('  skipped', a['id'], '; '.join(why[:4]), flush=True)
    # "finished" keeps the launcher from starting the job again, so it is not printed when some articles still need a retry
    print(f'stopped with {errors} model errors, {done} summaries' if errors else f'finished {done} summaries this run', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--generate' in a:
        generate(int(a[a.index('--generate') + 1]), set(a[a.index('--ids') + 1].split(',')) if '--ids' in a else None)
    elif '--stats' in a:
        st = load()
        print(len(st), 'in store;', sum('th' in v for v in st.values()), 'kept;', sum('ob' in v for v in st.values()), 'with an objection')
    elif '--sample' in a:
        T = {x['id']: x['t'] for x in Q.load()}
        ok = [v for v in load().values() if 'th' in v]
        for v in random.sample(ok, min(len(ok), int(a[a.index('--sample') + 1]))):
            print('\n##', v['id'], T.get(v['id']))
            for k in ('th', 'me', 'ob'):
                if v.get(k): print(f'  {k}: {v[k][0]}\n      “{v[k][1]}”')
            for x in v['ar']: print(f'  ar: {x[0]}\n      “{x[1]}”')
            print('  au:', '; '.join(v.get('au', [])))
    else:
        print(__doc__)
