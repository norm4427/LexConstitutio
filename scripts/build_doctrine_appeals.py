"""Appeals decisions applying each doctrine (reverse of item 8 / mountDoctrines in app-circuits.js).

Uses the exact same matching basis as item 8 (circuit decision `sc` citing Supreme Court cases listed
in a doctrine's `d.cases`), requiring >= 2 leading Supreme Court cases of the same doctrine to avoid
tangential single-case mentions (matching the Storyboard's description: 11,185 decisions across doctrines).

Reads:
  - docs/data/doctrines.js         (d.id, d.cases)
  - docs/data/circuit-index/*.js   (106,000+ federal court of appeals decisions)
  - site-data/ccit/*.js            (incoming citation counts `n` for "Most cited" sorting)

Outputs (small & sharded):
  - docs/data/doctrine-appeals.js        summary counts per doctrine (window.DOC_APPEALS)
  - docs/data/doc-appeals/<id>.js        top decisions per doctrine (window.DOC_APPEALS_D)

Run:  python scripts/build_doctrine_appeals.py
"""
import collections
import datetime
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'docs', 'data')
OUT_INDEX = os.path.join(D, 'doctrine-appeals.js')
OUT_DIR = os.path.join(D, 'doc-appeals')
MAX_PER_DOCTRINE = 80  # keeps shards compact while powering Newest + Most cited + circuit filter


def load_assign(path):
    s = open(path, encoding='utf-8').read()
    i = s.index(']=') + 2 if ']=' in s[:250] else s.index('=') + 1
    return json.loads(s[i:].rstrip().rstrip(';'))


def load_ccit_counts():
    counts = {}
    rx = re.compile(r'Object\.assign\(window\.CCIT,d\);\}\)\((\{.*\})\);', re.S)
    for fp in glob.glob(os.path.join(D, '..', '..', 'site-data', 'ccit', '*.js')):
        s = open(fp, encoding='utf-8').read()
        m = rx.search(s)
        if not m:
            continue
        try:
            obj = json.loads(m.group(1))
        except Exception:
            continue
        for k, v in obj.items():
            if k == '_' or not isinstance(v, dict):
                continue
            counts[k] = int(v.get('n') or 0)
    return counts


def main():
    D_obj = load_assign(os.path.join(D, 'doctrines.js'))
    # Map sc_id -> list of doctrine ids (from d.cases, same source as app-circuits.js mountDoctrines)
    sc_to_docs = collections.defaultdict(list)
    doc_ids = []
    for d in D_obj.get('d') or []:
        did = d['id']
        doc_ids.append(did)
        for row in d.get('cases') or []:
            if row and row[0]:
                sc_to_docs[row[0]].append(did)

    ccit_n = load_ccit_counts()
    print(f'Loaded {len(doc_ids)} doctrines ({len(sc_to_docs)} unique SC cases) and {len(ccit_n)} ccit counts.')

    by_doc = collections.defaultdict(list)
    matched_decisions = set()
    total_scanned = 0
    for fp in sorted(glob.glob(os.path.join(D, 'circuit-index', '*.js'))):
        s = open(fp, encoding='utf-8').read()
        m = re.search(r'CIRCUIT_IX\["([a-z0-9]+)-(\d{4})"\]=', s)
        if not m:
            continue
        court, year = m.group(1), int(m.group(2))
        try:
            rows = json.loads(s[m.end():].rstrip().rstrip(';'))
        except Exception:
            continue
        for e in rows:
            total_scanned += 1
            sc = e.get('sc') or []
            if len(sc) < 2:
                continue
            hits = collections.Counter()
            for cid in sc:
                for did in sc_to_docs.get(cid, ()):
                    hits[did] += 1
            did_hits = [(did, cnt) for did, cnt in hits.items() if cnt >= 2]
            if not did_hits:
                continue
            eid = e.get('i') or ''
            matched_decisions.add((court, year, eid))
            cites = ccit_n.get(str(eid), 0)   # the index holds numbers, ccit text
            date = e.get('d') or str(year)
            name = e.get('n') or ''
            cit = e.get('c') or (f"No. {e['no']}" if e.get('no') else '')
            for did, cnt in did_hits:
                by_doc[did].append([court, year, eid, name, date, cit, cites, cnt])

    os.makedirs(OUT_DIR, exist_ok=True)
    summary = {}
    for did in sorted(by_doc.keys()):
        # one row per opinion: the index sometimes holds the same opinion twice under differently written names
        uniq = {}
        for r in by_doc[did]:
            k = (r[0], r[5]) if ' F.' in r[5] and '___' not in r[5] else (r[0], r[1], r[2])
            if k not in uniq or r[6] > uniq[k][6]:
                uniq[k] = r
        rows = list(uniq.values())
        n_tot = len(rows)
        circuits = sorted(collections.Counter(r[0] for r in rows).items(), key=lambda x: -x[1])
        # Keep union of top 45 newest + top 45 most cited (deduped, capped at MAX_PER_DOCTRINE)
        newest = sorted(rows, key=lambda r: (r[4], r[6], r[7]), reverse=True)[:45]
        most_cited = sorted(rows, key=lambda r: (r[6], r[7], r[4]), reverse=True)[:45]
        seen = set()
        kept = []
        for r in newest + most_cited:
            key = (r[0], r[1], r[2])
            if key in seen:
                continue
            seen.add(key)
            kept.append(r)
            if len(kept) >= MAX_PER_DOCTRINE:
                break
        summary[did] = {'n': n_tot, 'k': len(kept), 'ct': circuits}
        sp = os.path.join(OUT_DIR, f'{did}.js')
        with open(sp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(
                f'window.DOC_APPEALS_D=window.DOC_APPEALS_D||{{}};window.DOC_APPEALS_D["{did}"]='
                + json.dumps({'id': did, 'n': n_tot, 'rows': kept}, ensure_ascii=False, separators=(',', ':'))
                + ';\n'
            )

    index_obj = {
        'v': 1,
        'built': datetime.date.today().isoformat(),
        'totalDecisions': len(matched_decisions),
        'totalScanned': total_scanned,
        'd': summary,
    }
    with open(OUT_INDEX, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.DOC_APPEALS=' + json.dumps(index_obj, ensure_ascii=False, separators=(',', ':')) + ';\n')

    tot_kb = sum(os.path.getsize(os.path.join(OUT_DIR, fn)) for fn in os.listdir(OUT_DIR)) // 1024
    print(f'Scanned {total_scanned} circuit decisions; {len(matched_decisions)} cite >=2 leading cases of a doctrine.')
    print(f'Top doctrines: {[(k, v["n"]) for k, v in sorted(summary.items(), key=lambda kv: -kv[1]["n"])[:10]]}')
    print(f'wrote {os.path.relpath(OUT_INDEX, ROOT)} ({os.path.getsize(OUT_INDEX) // 1024} KB) and {len(summary)} shards ({tot_kb} KB total)')


if __name__ == '__main__':
    main()
