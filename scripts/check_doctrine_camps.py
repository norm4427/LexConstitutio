"""Check the draft doctrine camps in data/doctrine_camps_draft.json (Duet doctrine-sides stream, Dec 21 2026).

Every case placed in a camp by quote must have that quote, word for word, in the text the site holds for the case:
the opinion text (docs/data/op/ or the R2 mirror named in op-index.js) or the official syllabus or headnote
(data/syllabi/, docs/data/summaries/). Whitespace, curly quotes, soft hyphens and fi/fl ligatures are normalized;
nothing else. Also checks that every camp's leading opinion resolves to a case and that every label names a camp.
Run:  python scripts/check_doctrine_camps.py      (reads opinions from the R2 mirror; caches them in data/raw/op_cache/;
      set OPINIONS_BASE to the bucket's r2.dev address where opinions.lexconstitutio.com is unreachable)
"""
import glob, json, os, re, sys, urllib.request, gzip

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
CACHE = os.path.join(ROOT, 'data', 'raw', 'op_cache')

def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))

def obj_after(s, pfx):
    return json.JSONDecoder().raw_decode(s[s.index(pfx) + len(pfx):])[0]

def norm(t):
    t = t.replace('\u00ad ', '').replace('\u00ad', '').replace('\ufb01', 'fi').replace('\ufb02', 'fl')
    t = t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    return re.sub(r'\s+', ' ', t).strip()

OPIX = load('op-index')
LOCAL, R2 = set(OPIX['ids']), set(OPIX.get('r2', []))
HEAD = {}
for d in ('../../data/syllabi', 'summaries'):
    for f in glob.glob(os.path.join(DATA, d, '*.js')):
        s = open(f, encoding='utf-8').read(); s = s[s.index('Object.assign(') + len('Object.assign('):]
        for k, v in json.JSONDecoder().raw_decode(s[s.index(',') + 1:])[0].items():
            HEAD.setdefault(k, []).append((d, v.get('h') or ''))

def opinion_text(cid):
    f = cid.replace('/', '_') + '.js'
    if cid in LOCAL and os.path.exists(os.path.join(DATA, 'op', f)): s = open(os.path.join(DATA, 'op', f), encoding='utf-8').read()
    elif cid in R2 or cid in LOCAL:
        os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, f)
        if not os.path.exists(p):
            req = urllib.request.Request(os.environ.get('OPINIONS_BASE', OPIX['base']) + f, headers={'User-Agent': 'Mozilla/5.0 (LexConstitutio build)', 'Accept-Encoding': 'gzip'})
            b = urllib.request.urlopen(req, timeout=60).read()
            if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
            open(p, 'wb').write(b)
        s = open(p, encoding='utf-8').read()
    else: return []
    d = obj_after(s, f'window.OPINIONS["{cid}"]=')
    return [(o['k'], ' '.join(x[0] if isinstance(x, list) else x for x in o['p'] if isinstance(x[0] if isinstance(x, list) else x, str))) for o in d['ops']]

def main():
    D = json.load(open(os.path.join(ROOT, 'data', 'doctrine_camps_draft.json'), encoding='utf-8'))
    byCit = {}
    for c in load('scotus')['cases']:
        if c.get('cit') and not c.get('sp'): byCit.setdefault(c['cit'], c['id'])
    bad = 0
    for did, d in D['doctrines'].items():
        ids = {c['id'] for c in d['camps']}
        for c in d['camps']:
            for o in c['ops']:
                if o.split('|')[0] not in byCit: print(f'{did}/{c["id"]}: no case for {o}'); bad += 1
        for cid, camp in D['labels'].get(did, {}).get('c', {}).items():
            if camp not in ids: print(f'{did}: {cid} labelled with unknown camp {camp}'); bad += 1
    for key, ev in D['evidence'].items():
        did, _, cid = key.split('|', 2)
        q = norm(ev['quote'])
        texts = [norm(t) for _, t in HEAD.get(cid, [])]
        try: texts += [norm(t) for k, t in opinion_text(cid) if k not in ('dissent',)]
        except Exception as e: print(f'{key}: opinion text unavailable ({e})')
        if not any(q in t for t in texts): print(f'{key}: quote not found: {ev["quote"][:90]}'); bad += 1
    print(f'{len(D["evidence"])} quotes checked, {bad} problems')
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
