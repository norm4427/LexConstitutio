"""Citation extraction from the full texts harvested from CORE (core_harvest.py -> data/raw/core/txt/<id>.txt) for articles that
fulltext_cites.py has no result for. Writes data/raw/fulltext/<id>.json in the same format (src 'core'), so
`python scripts/fulltext_cites.py build` includes them. The text itself is not copied. Rerunnable; --loop polls for new texts.
   python scripts/core_cites.py [--loop]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fulltext_cites as F  # noqa: E402

def run():
    _, arts, matcher, cbc, _ = F.setup()
    A = {a['id']: a for a in arts}
    n = 0
    for fn in os.listdir('data/raw/core/txt'):
        aid = fn[:-4]; out = f'{F.RAW}/{aid}.json'
        if aid not in A: continue
        if os.path.exists(out):
            try:
                if json.load(open(out, encoding='utf-8')).get('a') is not None: continue
            except Exception: pass
        text = open(f'data/raw/core/txt/{fn}', encoding='utf-8', errors='replace').read()
        r = {'src': 'core', 'kind': 'core', 'status': 200}
        r.update(F.citations(text, A[aid], matcher, cbc))
        json.dump(r, open(out, 'w', encoding='utf-8')); n += 1
    print('extracted', n, flush=True)

if '--loop' in sys.argv:
    while True:
        run(); time.sleep(900)
else:
    run()
