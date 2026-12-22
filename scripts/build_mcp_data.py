"""Builds the small lookup files the MCP server (workers/mcp, Cloudflare Worker "lex-mcp") reads.

The Worker answers AI apps over the Model Context Protocol from the site's own public data. Most of what it needs is
already in small files (data/case/<xx>.js, data/citator/<year>.js, data/doctrine-lists/<id>.js, ...). Two things are
not: a way to find a case by name, citation or docket number without loading the 2.8 MB case list (data/caseindex.js
costs a Worker about 20 ms of CPU to decode and parse, over the free plan's 10 ms), and a light copy of the
Constitution's text. This script writes them, copying values unchanged:

  docs/data/mcp/rows/<k>.json    [[id, year, name, citation], ...]: every decision in caseindex.js in order of impact (the
                                 citation count caseindex.js gives), highest first, 250 to a file; a case's row is its
                                 position in that order
  docs/data/mcp/years.json       [year, ...] by row, for searches limited to some years
  docs/data/mcp/terms/<hh>.json  {term: [row, ...]} search terms in 128 files picked by the FNV-1a hash of the term. Terms
                                 are the words of the case name (lower case, accents removed), its U.S. Reports citation
                                 written as e.g. 347us483, and its docket number (e.g. 25-332)
  docs/data/mcp/constitution.json  the Constitution's text by clause (id, label, group, text) from data/constitution.js,
                                 without the commentary
  docs/data/mcp/meta.json        build date and counts

Run from the repo root after caseindex.js or constitution.js change:  python scripts/build_mcp_data.py
"""
import collections, datetime, json, os, re, unicodedata

SRC = 'docs/data'
OUT = 'docs/data/mcp'
BUCKETS = 128   # term files; the Worker must use the same number
CHUNK = 250     # rows per file; the Worker must use the same number
STOP = {'v', 'vs', 'of', 'the', 'and', 'a', 'an', 'in', 'on', 'for', 'to', 'at', 'by', 'et', 'al', 'al.', 'co', 'inc',
        'u', 's'}


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def fnv(s):
    h = 0x811c9dc5
    for ch in s:
        # the site hashes UTF-16 code units (charCodeAt); ids are ASCII
        h ^= ord(ch)
        h = (h * 0x01000193) & 0xffffffff
    return h


def fold(s):
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s.lower().replace('’', "'").replace('‘', "'")


def words(name):
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9'.&-]*", fold(name)):
        w = w.strip(".'-&").replace("'s", '').replace("'", '')
        if len(w) < 2 or w in STOP:
            continue
        out.append(w)
    return out


def cite_key(cit):
    m = re.match(r'\s*(\d+)\s*U\.\s*S\.\s*(\d+)', cit or '')
    return f'{m.group(1)}us{m.group(2)}' if m else ''


def docket(cid):
    tail = cid.split('/', 1)[-1]
    return tail.lower() if re.fullmatch(r'\d{1,2}-\d{1,5}', tail) else ''


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        f.write('\n')


def main():
    ci = load_js(f'{SRC}/caseindex.js')
    rows = sorted(ci['n'], key=lambda r: (-(r[5] or 0), -(r[3] or 0), r[0]))   # by impact, highest first
    terms = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, r in enumerate(rows):
        cid, name = r[:2]
        keys = set(words(name))
        ck = cite_key(r[7] if len(r) > 7 and r[7] else r[2])   # the U.S. cite when the case is listed by its S. Ct. one
        if ck and not (len(r) > 8 and r[8]):   # r[8]: another case on the page, which the cite alone does not mean
            keys.add(ck)
        dk = docket(cid)
        if dk:
            keys.add(dk)
        for k in keys:
            terms['%02x' % (fnv(k) % BUCKETS)][k].append(i)
    for sub in ('terms', 'rows'):
        d = f'{OUT}/{sub}'
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.endswith('.json'):
                    os.remove(os.path.join(d, fn))
    for b, obj in terms.items():
        write(f'{OUT}/terms/{b}.json', obj)
    for k in range(0, len(rows), CHUNK):
        write(f'{OUT}/rows/{k // CHUNK}.json', [[r[0], r[3] or 0, r[1], r[2] or ''] for r in rows[k:k + CHUNK]])
    write(f'{OUT}/years.json', [r[3] or 0 for r in rows])
    nterms = sum(len(v) for v in terms.values())

    con = load_js(f'{SRC}/constitution.js')
    units = [{'id': u['id'], 'label': u['label'], 'group': u['group'], 'text': u.get('text', ''),
              **({'alias': u['alias']} if u.get('alias') else {})} for u in con['units']]
    write(f'{OUT}/constitution.json', {'src': 'Text: National Archives.', 'units': units})

    write(f'{OUT}/meta.json', {'generated': datetime.date.today().isoformat(), 'cases': len(rows), 'terms': nterms})
    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
    print(f'mcp data: {len(rows)} cases, {nterms} terms, '
          f'{len(units)} Constitution units, {total / 1e6:.2f} MB in {OUT}')


if __name__ == '__main__':
    main()
