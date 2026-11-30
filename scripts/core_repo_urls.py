"""Re-query CORE hits for their repository identity (OAI id + data provider) and derive a repository landing URL.
Output: data/raw/core/repo_urls.jsonl, one line per article id (resumable). Only URLs derivable with certainty are
stored in 'url' (eScholarship ark ids; DOI when present). Others keep oai/provider for later routes. Rate: ~1 call/3 s."""
import sys, os, json, re, time, glob, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_keys
K = os.environ.get('CORE_API_KEY', '')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data/raw/core/repo_urls.jsonl')
done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding='utf-8'):
        try: done.add(json.loads(l)['id'])
        except Exception: pass
todo = []
for f in sorted(glob.glob(os.path.join(ROOT, 'data/raw/core/meta*.jsonl'))):
    for l in open(f, encoding='utf-8'):
        try: m = json.loads(l)
        except Exception: continue
        if m.get('core') and m['id'] not in done: todo.append(m)
print(len(todo), 'to query', flush=True)
def derive(d):
    for o in d.get('oaiIds') or []:
        m = re.match(r'oai:escholarship\.org:ark:/13030/qt(\w+)', o)
        if m: return 'https://escholarship.org/uc/item/' + m.group(1)
    if d.get('doi'): return 'https://doi.org/' + d['doi']
with open(OUT, 'a', encoding='utf-8') as out:
    for m in todo:
        for attempt in range(3):
            try:
                req = urllib.request.Request('https://api.core.ac.uk/v3/works/%s' % m['core'], headers={'Authorization': 'Bearer ' + K, 'User-Agent': 'LexConstitutio-harvest/1.0'})
                d = json.load(urllib.request.urlopen(req, timeout=60)); break
            except Exception as e:
                d = None; time.sleep(30 if '429' in str(e) else 5)
        if d is None: continue
        rec = {'id': m['id'], 'oai': (d.get('oaiIds') or [None])[0], 'prov': [p.get('name') for p in d.get('dataProviders') or []][:1], 'url': derive(d)}
        out.write(json.dumps(rec) + '\n'); out.flush(); time.sleep(3)
print('finished', flush=True)
