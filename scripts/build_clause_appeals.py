"""Appeals decisions citing each federal clause that owns a unique key in clause-xwalk.js (item 36).

Modelled on scripts/build_doctrine_appeals.py, but reads each decision's cited constitutional
provisions (`"k"` in docs/data/circuit-index/*.js) instead of Supreme Court case lists.

Shared keys that cover several clauses are skipped (no list shown on those clause pages):
  am1, am5, am6, am14s1, a2s2c1, a2s2c2
Any other key mapped to more than one clause in CLAUSE_XWALK["u"] is also skipped.

Reads:
  - docs/data/clause-xwalk.js     (CLAUSE_XWALK.c and CLAUSE_XWALK.u)
  - docs/data/circuit-index/*.js  (federal court of appeals decisions with `"k"`)
  - site-data/ccit/*.js           (incoming citation counts `n` for "Most cited" sorting)

Outputs (compact & sharded, strictly under 1 MB total):
  - docs/data/clause-appeals/index.js   summary counts per clause (window.CLAUSE_APPEALS)
  - docs/data/clause-appeals/<id>.js    top decisions per clause (window.CLAUSE_APPEALS_D)

Run:  python3 scripts/build_clause_appeals.py
"""
import collections
import datetime
import glob
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'docs', 'data')
OUT_DIR = os.path.join(D, 'clause-appeals')
OUT_INDEX = os.path.join(OUT_DIR, 'index.js')

SHARED_KEYS = frozenset({'am1', 'am5', 'am6', 'am14s1', 'a2s2c1', 'a2s2c2'})
MAX_PER_CLAUSE = 50
HALF_PICK = 28
MAX_TOTAL_BYTES = 1_000_000


def load_assign(path):
    s = open(path, encoding='utf-8').read()
    i = s.index(']=') + 2 if ']=' in s[:250] else s.index('=') + 1
    return json.loads(s[i:].rstrip().rstrip(';'))


def load_ccit_counts():
    counts = {}
    rx = re.compile(r'Object\.assign\(window\.CCIT,d\);\}\)\((\{.*\})\);', re.S)
    for fp in glob.glob(os.path.join(ROOT, 'site-data', 'ccit', '*.js')):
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


def build_key_map(xwalk):
    key_to_clause = {}
    for cid, arr in (xwalk.get('c') or {}).items():
        if not arr:
            continue
        k = arr[0]
        if k in SHARED_KEYS:
            continue
        if len((xwalk.get('u') or {}).get(k) or []) != 1:
            continue
        key_to_clause[k] = cid
    return key_to_clause


def pick_rows(rows, cap=MAX_PER_CLAUSE, half=HALF_PICK):
    newest = sorted(rows, key=lambda r: (r[4], r[6]), reverse=True)[:half]
    most_cited = sorted(rows, key=lambda r: (r[6], r[4]), reverse=True)[:half]
    seen = set()
    kept = []
    for r in newest + most_cited:
        key = (r[0], r[1], r[2])
        if key in seen:
            continue
        seen.add(key)
        kept.append(r)
        if len(kept) >= cap:
            break
    return kept


def main():
    xwalk = load_assign(os.path.join(D, 'clause-xwalk.js'))
    key_to_clause = build_key_map(xwalk)
    ccit_n = load_ccit_counts()
    print(f'Eligible solo-key clauses: {len(key_to_clause)} (ccit counts: {len(ccit_n)})')

    by_clause = collections.defaultdict(list)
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
            ks = e.get('k') or []
            if not ks:
                continue
            hits = []
            seen_c = set()
            for k in ks:
                cid = key_to_clause.get(k)
                if cid and cid not in seen_c:
                    seen_c.add(cid)
                    hits.append(cid)
            if not hits:
                continue
            eid = e.get('i') or ''
            matched_decisions.add((court, year, eid))
            cites = ccit_n.get(eid, 0)
            date = e.get('d') or str(year)
            name = e.get('n') or ''
            cit = e.get('c') or (f"No. {e['no']}" if e.get('no') else '')
            row = [court, year, eid, name, date, cit, cites]
            for cid in hits:
                by_clause[cid].append(row)

    # Dedup per clause (same opinion rule as build_doctrine_appeals.py, plus same court+docket reissues)
    deduped = {}
    for cid, raw_rows in by_clause.items():
        uniq = {}
        for r in raw_rows:
            if (' F.' in r[5] and '___' not in r[5]) or r[5].startswith('No. '):
                k = (r[0], r[5])
            else:
                k = (r[0], r[1], r[2])
            if k not in uniq or (r[6], r[4]) > (uniq[k][6], uniq[k][4]):
                uniq[k] = r
        deduped[cid] = list(uniq.values())

    clause_keys = {cid: k for k, cid in key_to_clause.items()}

    # Write shards; tighten cap automatically if total ever exceeds 1 MB
    for cap, half in ((MAX_PER_CLAUSE, HALF_PICK), (40, 22), (32, 18), (24, 14)):
        if os.path.exists(OUT_DIR):
            shutil.rmtree(OUT_DIR)
        os.makedirs(OUT_DIR, exist_ok=True)
        summary = {}
        for cid in sorted(deduped.keys()):
            rows = deduped[cid]
            n_tot = len(rows)
            circuits = sorted(collections.Counter(r[0] for r in rows).items(), key=lambda x: -x[1])
            kept = pick_rows(rows, cap=cap, half=half)
            summary[cid] = {'n': n_tot, 'k': len(kept), 'ct': circuits}
            sp = os.path.join(OUT_DIR, f'{cid}.js')
            with open(sp, 'w', encoding='utf-8', newline='\n') as f:
                f.write(
                    f'window.CLAUSE_APPEALS_D=window.CLAUSE_APPEALS_D||{{}};window.CLAUSE_APPEALS_D["{cid}"]='
                    + json.dumps({'id': cid, 'key': clause_keys[cid], 'n': n_tot, 'rows': kept}, ensure_ascii=False, separators=(',', ':'))
                    + ';\n'
                )
        index_obj = {
            'v': 1,
            'built': datetime.date.today().isoformat(),
            'totalDecisions': len(matched_decisions),
            'totalScanned': total_scanned,
            'c': summary,
        }
        with open(OUT_INDEX, 'w', encoding='utf-8', newline='\n') as f:
            f.write('window.CLAUSE_APPEALS=' + json.dumps(index_obj, ensure_ascii=False, separators=(',', ':')) + ';\n')
        total_bytes = sum(os.path.getsize(os.path.join(OUT_DIR, fn)) for fn in os.listdir(OUT_DIR))
        if total_bytes < MAX_TOTAL_BYTES:
            break

    print(f'Scanned {total_scanned:,} circuit decisions; {len(matched_decisions):,} cite an eligible solo-key clause.')
    print(f'Top clauses: {[(k, v["n"]) for k, v in sorted(summary.items(), key=lambda kv: -kv[1]["n"])[:12]]}')
    print(f'Wrote {len(summary)} shards + index.js in docs/data/clause-appeals/ ({total_bytes:,} B total, cap={cap})')
    assert total_bytes < MAX_TOTAL_BYTES, f'Exceeded 1 MB budget: {total_bytes}'


if __name__ == '__main__':
    main()
