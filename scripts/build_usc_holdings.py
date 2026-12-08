"""Supreme Court holdings that name a code section, for the "Supreme Court holdings" box on each section's page.

Scans each decided case's holding as published by the Court (scotus.js field `h`, from supremecourt.gov) for U.S. Code
and state code citations, with the same patterns and year rules as build_usc_cites.py.

    python scripts/build_usc_holdings.py      # writes docs/data/usc/holdings.js (window.USC_HOLD)

Each key ("15/41") maps to [[site case id, case name, decision year, holding text]], newest first.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_usc_cites as B

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'data', 'usc', 'holdings.js')


def main():
    keys = B.code_keys()
    sc = B.load_js(os.path.join(ROOT, 'docs', 'data', 'scotus.js'))['cases']
    out, n = {}, 0
    for c in sc:
        h = (c.get('h') or '').strip()
        if not h:
            continue
        hits = B.scan(h.replace('U. S. C.', 'U.S.C.'), int(str(c.get('y') or 0)[:4] or 0) or None, keys)
        if not hits:
            continue
        n += 1
        for k in hits:
            out.setdefault(k, []).append([c['id'], c.get('n', ''), int(str(c.get('y') or 0)[:4] or 0), h])
    for v in out.values():
        v.sort(key=lambda r: -r[2])
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_HOLD=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{n} holdings name a section; {len(out)} sections; {sum(len(v) for v in out.values())} entries')


if __name__ == '__main__':
    main()
