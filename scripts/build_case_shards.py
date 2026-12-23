"""Small per-case data files so a Supreme Court case page shows before the full case list arrives.

The case page needs data/scotus.js (about 1.4 MB gzipped, some 14 s on a slow phone connection) before it can draw
anything. This writes what the page header, the Overview tab and the Details box show (name, citation, dates, docket,
description, holding, links, areas, impact) for every case in docs/data/scotus.js into 256 small files,
docs/data/case/<xx>.js, so app.js can draw that part at once and fill in the rest (Precedents, citing decisions, lists,
tabs) when scotus.js arrives. A case goes to the file named by the FNV-1a hash of its id (the same function is in
docs/app.js, casePreview, and the preload in docs/index.html), so the page knows which small file to ask for.

Each file is one line, window.CASE_S_<xx> = {"<case id>": {...}, ...}; values are copied unchanged from scotus.js and
case_impact.js (no new text).

It also writes docs/data/scotus-lite.js (window.SCOTUS_LITE): every case with only what a case page needs to name and
link the other cases it lists (id, name, citation, dates, docket, areas), without the descriptions, holdings, questions
and links, about half the size of scotus.js. A case page loads it and its own small file in place of scotus.js and
case_impact.js (app.js viewCaseLite).

docs/data/overruled-cases.js (window.OVERRULED_CASES) is that list cut to the cases on the Overruled precedents page.

Writes only files whose content changed. Run from the repo root after scotus.js or case_impact.js changes
(scotus_daily.py does this):
    python scripts/build_case_shards.py
"""
import json, os

from build_browse import cases_first

SRC, IMPACT, OUT, N = 'docs/data/scotus.js', 'docs/data/case_impact.js', 'docs/data/case', 256
KEYS = ('n', 'cit', 'dec', 't', 'd', 'y', 'ds', 'h', 'q', 'pdf', 'tr', 'ju', 's', 'tg', 'con', 'arg', 'citUS', 'sp', 'eq')
# what scotus-lite.js keeps of each case (the rest comes from the case's own small file)
LITE_KEYS = ('id', 'n', 'cit', 'dec', 't', 'd', 'y', 's', 'tg', 'con', 'arg', 'citUS', 'sp')
LITE = 'docs/data/scotus-lite.js'


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def bucket(cid):
    """FNV-1a over the id's UTF-16 code units (what JavaScript's charCodeAt gives), modulo N, as two hex digits."""
    h = 0x811c9dc5
    b = cid.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h ^= b[i] | (b[i + 1] << 8)
        h = (h * 0x01000193) & 0xffffffff
    return format(h % N, '02x')


def main():
    S = load_js(SRC)
    I = load_js(IMPACT).get('c', {}) if os.path.exists(IMPACT) else {}
    shards = {format(i, '02x'): {} for i in range(N)}
    for c in S['cases']:
        rec = {k: c[k] for k in KEYS if c.get(k) not in (None, '', [])}
        if c['id'] in I:
            rec['m'] = I[c['id']]
        shards[bucket(c['id'])][c['id']] = rec
    os.makedirs(OUT, exist_ok=True)
    changed = total = 0
    for k, recs in shards.items():
        text = f'window.CASE_S_{k}=' + json.dumps(dict(sorted(recs.items())), ensure_ascii=False, separators=(',', ':')) + ';\n'
        path = os.path.join(OUT, k + '.js')
        total += len(text.encode('utf-8'))
        try:
            if open(path, encoding='utf-8').read() == text:
                continue
        except FileNotFoundError:
            pass
        open(path, 'w', encoding='utf-8', newline='\n').write(text)
        changed += 1
    keep = {k + '.js' for k in shards}
    for f in os.listdir(OUT):
        if f.endswith('.js') and f not in keep:
            os.remove(os.path.join(OUT, f))
    # one list per field, which downloads about a quarter smaller than one record per case; 0 where a case has no value
    # (no field holds a real 0). app.js liteCases turns them back into records.
    cols = {k: [c.get(k) or 0 for c in S['cases']] for k in LITE_KEYS}
    lite = {'generated': S.get('generated'), 'cols': cols}
    text = 'window.SCOTUS_LITE=' + json.dumps(lite, ensure_ascii=False, separators=(',', ':')) + ';\n'
    try:
        same = open(LITE, encoding='utf-8').read() == text
    except FileNotFoundError:
        same = False
    if not same:
        open(LITE, 'w', encoding='utf-8', newline='\n').write(text)
    # the same for the few hundred cases on the Overruled precedents page
    O = load_js('docs/data/overruled.js')
    ids = {p[k][0] for p in O['pairs'] for k in 'og'} | set(O['flag'])
    over = 'window.OVERRULED_CASES=' + json.dumps({'cases': [{k: c[k] for k in ('id', 'n', 'cit', 'dec', 'y', 'citUS') if c.get(k)} for c in S['cases'] if c['id'] in ids]},
                                                  ensure_ascii=False, separators=(',', ':')) + ';\n'
    open('docs/data/overruled-cases.js', 'w', encoding='utf-8', newline='\n').write(over)
    cases_first()   # docs/data/scotus-first.js, the first page of the Cases list
    print(f'scotus-lite.js: {len(text.encode("utf-8")) / 1e6:.1f} MB{"" if same else " (written)"}')
    print(f'case shards: {len(S["cases"])} cases in {N} files, {total / 1e6:.1f} MB; {changed} files changed')


if __name__ == '__main__':
    main()
