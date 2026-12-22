"""Phase 4: link free copies from data/raw/core/repo_urls.jsonl. Only institutional landing URLs derived with certainty
(eScholarship), only CORE hits whose title ratio >= 0.95, only articles with no oa/pdf/pub. Sets `oa` (+ `oav`=publishedVersion
is NOT set: CORE does not say). Run --dry-run first. Run stamp.sh then fix_text.py afterwards."""
import json, glob, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, 'site-data/articles/articles.js')
dry = '--dry-run' in sys.argv
ratio = {}
for f in glob.glob(os.path.join(ROOT, 'data/raw/core/meta*.jsonl')):
    for l in open(f, encoding='utf-8'):
        try: m = json.loads(l)
        except Exception: continue
        if m.get('core'): ratio[m['id']] = m.get('ratio') or 0
urls = {}
for l in open(os.path.join(ROOT, 'data/raw/core/repo_urls.jsonl'), encoding='utf-8'):
    try: r = json.loads(l)
    except Exception: continue
    if r.get('url') and r['url'].startswith('https://escholarship.org/') and ratio.get(r['id'], 0) >= 0.95: urls[r['id']] = r['url']
raw = open(ART, encoding='utf-8', newline='').read()
i = raw.index('{'); j = raw.rindex('}') + 1
d = json.loads(raw[i:j]); n = 0
for a in d['articles']:
    u = urls.get(a['id'])
    if u and not (a.get('oa') or a.get('pdf') or a.get('pub')) and 'review' not in (a.get('t') or '').lower()[:20]:
        a['oa'] = u; n += 1
print('candidates', len(urls), 'linked', n)
if not dry and n:
    open(ART, 'w', encoding='utf-8', newline='').write(raw[:i] + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + raw[j:])
