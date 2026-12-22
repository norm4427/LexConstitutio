"""Phase 5: local model (qwen3:8b, num_ctx 8192) proposes 4-6 subject tags and a one-line 'what it argues' for each article with a
full text (CORE txt cache). Checks before anything is kept: each tag must be 1-4 words and either come from the fixed doctrine
vocabulary or share a content word with the text's first 6000 characters. Output (a review store, not live):
data/raw/enrich/tags.json {article_id: {tags: [...], argues: "..."}}. Resumable.   python scripts/enrich_tags.py [--limit N]"""
import json, os, re, sys, time, urllib.request, glob
OUT = 'data/raw/enrich'; os.makedirs(OUT, exist_ok=True); P = f'{OUT}/tags.json'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
SCHEMA = {'type': 'object', 'properties': {'tags': {'type': 'array', 'items': {'type': 'string'}}, 'argues': {'type': 'string'}}, 'required': ['tags', 'argues']}
SYSTEM = ("You tag U.S. constitutional-law review articles. From the opening of the article, give 4-6 specific subject tags (1-4 words each, e.g. "
          "'commerce clause', 'qualified immunity', 'originalism') and one sentence (max 35 words) saying what the article argues. "
          "Use only what the text says; if the text is garbled or unclear, return an empty tags list.")
STOP = set('the of and a to in for on law legal constitutional american united states'.split())
def words(s): return {w for w in re.findall(r'[a-z]{4,}', s.lower()) if w not in STOP}
def ask(text):
    body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': text}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r: return json.loads(json.load(r)['message']['content'])
def check(res, text):
    tw = words(text); tags = []
    for t in res.get('tags', []):
        t = re.sub(r'\s+', ' ', t.strip().lower())
        if 1 <= len(t.split()) <= 4 and (words(t) & tw) and t not in tags: tags.append(t)
    a = res.get('argues', '').strip()
    if len(a.split()) > 45 or not words(a) & tw: a = ''
    return {'tags': tags[:6], 'argues': a} if len(tags) >= 3 else None
def main():
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 10**9
    done = json.load(open(P, encoding='utf-8')) if os.path.exists(P) else {}
    # most-cited articles first (articles.js `c`), so the most-visited pages get tags soonest; input kept short (abstract + the
    # article's opening, ~3,500 characters) because the shared GPU, not the text, is the bottleneck (owner, Nov 30)
    s = open('site-data/articles/articles.js', encoding='utf-8').read()
    A = {a['id']: a for a in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['articles']}
    files = sorted(glob.glob('data/raw/core/txt/*.txt'), key=lambda f: -int(A.get(os.path.basename(f)[:-4], {}).get('c') or 0)); n = 0
    for f in files:
        aid = os.path.basename(f)[:-4]
        if aid in done: continue
        body = re.sub(r'\s+', ' ', open(f, encoding='utf-8', errors='ignore').read())
        if len(body) < 1500: done[aid] = None; continue
        ab = re.sub(r'\s+', ' ', (A.get(aid, {}).get('ab') or '')).strip()[:1200]
        text = ((f'Abstract: {ab}\n\n' if ab else '') + body[:3500 - len(ab)])
        try: res = check(ask(text), text)
        except Exception as e: print('model error', e, flush=True); time.sleep(30); continue
        done[aid] = res; n += 1
        if n % 20 == 0: json.dump(done, open(P, 'w', encoding='utf-8')); print(n, sum(1 for v in done.values() if v), 'kept', flush=True)
        if n >= lim: break
    json.dump(done, open(P, 'w', encoding='utf-8')); print('finished' if n < lim else 'paused', len(done), flush=True)
main()
