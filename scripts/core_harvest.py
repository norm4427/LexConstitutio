"""CORE harvest (key active to ~Dec 29, 2026). Resumable background job.
For each article (those without a cached full text first) search CORE by title, accept a hit only if the normalised
title matches closely and the year is within 1, and store: data/raw/core/meta.jsonl (one line per article: CORE id,
repository/publisher URLs, doi) and data/raw/core/txt/<id>.txt (CORE's full text when it has one).
Site links must use the repository/publisher URL (sourceFulltextUrls/downloadUrl host), never core.ac.uk.
Usage: python scripts/core_harvest.py [limit] [shard nshards]"""
import sys, os, json, re, time, difflib, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_keys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data/raw/core'); TXT = os.path.join(OUT, 'txt'); os.makedirs(TXT, exist_ok=True)
SH, NSH = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
META = os.path.join(OUT, 'meta%d.jsonl' % SH)
KEY = os.environ.get('CORE_API_KEY', '')
HB = os.path.join(ROOT, 'data/raw/core/harvest.log')

def norm(s):
    s = re.sub(r'[\\]u[0-9a-f]{4}', ' ', s or '', flags=re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()

def api(q, limit=5):
    url = 'https://api.core.ac.uk/v3/search/works/?q=%s&limit=%d' % (urllib.parse.quote(q), limit)
    for att in range(6):
        try:
            req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + KEY, 'User-Agent': 'LexConstitutio-harvest/1.0', 'Accept': 'application/json'})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(min(120, 15 * (att + 1))); continue
            if e.code in (401, 403) and att > 1:
                print('auth/forbidden', e.code, flush=True); sys.exit(2)
            if e.code >= 500:
                if att >= 1: return None
                time.sleep(2); continue
            return None
        except Exception:
            time.sleep(5)
    return None

def main():
    s = open(os.path.join(ROOT, 'site-data/articles/articles.js'), encoding='utf-8').read()
    arts = json.loads(s[s.index('{'):s.rindex('}') + 1])['articles']
    done = set()
    for fn in os.listdir(OUT):
        if fn.startswith('meta') and fn.endswith('.jsonl'):
            for l in open(os.path.join(OUT, fn), encoding='utf-8'):
                try: done.add(json.loads(l)['id'])
                except Exception: pass
    have = set(f.rsplit('.', 1)[0] for f in os.listdir(os.path.join(ROOT, 'data/raw/fulltext')) if f.endswith('.json'))
    todo = [a for a in arts if a.get('id') not in done and a.get('t') and len(a['t']) > 12 and not a.get('rv')]
    todo.sort(key=lambda a: a['id'] in have)
    todo = todo[SH::NSH]
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else len(todo)
    print('todo', len(todo), flush=True)
    f = open(META, 'a', encoding='utf-8')
    n = hit = ft = 0
    for a in todo[:lim]:
        t = ' '.join(re.sub(r'[^A-Za-z0-9 ]+', ' ', a['t']).split()[:14])
        j = api('title:"%s"' % t)
        rec = {'id': a['id']}
        if j:
            best = None
            for r in j.get('results', []):
                ratio = difflib.SequenceMatcher(None, norm(r.get('title')), norm(a['t'])).ratio()
                try: dy = abs(int(r.get('yearPublished') or 0) - int(a.get('y') or 0))
                except Exception: dy = 9
                if ratio >= 0.93 and dy <= 1 and (not best or ratio > best[0]) and (r.get('fullText') or r.get('downloadUrl') or r.get('sourceFulltextUrls')):
                    best = (ratio, r)
            if best:
                r = best[1]; hit += 1
                rec.update(core=r.get('id'), doi=r.get('doi'), dl=r.get('downloadUrl'), src=r.get('sourceFulltextUrls'), ratio=round(best[0], 3))
                tx = r.get('fullText') or ''
                if len(tx) > 3000:
                    open(os.path.join(TXT, a['id'] + '.txt'), 'w', encoding='utf-8').write(tx); rec['chars'] = len(tx); ft += 1
        f.write(json.dumps(rec) + '\n'); f.flush()
        n += 1
        if n % 100 == 0:
            print(time.strftime('%H:%M:%S'), n, 'hits', hit, 'texts', ft, flush=True)
        time.sleep(0.4)
    print('finished', n, hit, ft, flush=True)
main()
