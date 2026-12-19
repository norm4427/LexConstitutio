"""Small per-case data files so a Supreme Court case page shows before the full case list arrives.

The case page needs data/scotus.js (about 1.4 MB gzipped, some 14 s on a slow phone connection) before it can draw
anything. This writes what the page header, the Overview tab and the Details box show (name, citation, dates, docket,
description, holding, links, areas, impact) for every case in docs/data/scotus.js into 256 small files,
docs/data/case/<xx>.js, so app.js can draw that part at once and fill in the rest (Precedents, citing decisions, lists,
tabs) when scotus.js arrives. A case goes to the file named by the FNV-1a hash of its id (the same function is in
docs/app.js, casePreview, and the preload in docs/index.html), so the page knows which small file to ask for.

Each file is one line, window.CASE_S_<xx> = {"<case id>": {...}, ...}; values are copied unchanged from scotus.js and
case_impact.js (no new text). Writes only files whose content changed. Run from the repo root after scotus.js or
case_impact.js changes (scotus_daily.py does this):
    python scripts/build_case_shards.py
"""
import json, os

SRC, IMPACT, OUT, N = 'docs/data/scotus.js', 'docs/data/case_impact.js', 'docs/data/case', 256
KEYS = ('n', 'cit', 'dec', 't', 'd', 'y', 'ds', 'h', 'pdf', 'tr', 'ju', 's', 'tg')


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
    print(f'case shards: {len(S["cases"])} cases in {N} files, {total / 1e6:.1f} MB; {changed} files changed')


if __name__ == '__main__':
    main()
