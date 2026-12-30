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

Two kinds of key are not proof enough, so --check reads those decisions (R2) at the words the key came from and keeps the
answer in data/clause_appeals_checked.json; a decision not yet checked is left out:
  - a citation to a whole section ("art. I, § 9") is filed under the section's first clause: it counts only when the words
    around it are about that clause
  - "Third Amendment" and "Second Amendment" can be a contract's, a complaint's or the Second Amendment Foundation's

Run:  python3 scripts/build_clause_appeals.py [--check]     --check first after new decisions; about a minute from scratch
"""
import collections
import concurrent.futures
import datetime
import glob
import gzip
import json
import os
import re
import shutil
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'docs', 'data')
OUT_DIR = os.path.join(D, 'clause-appeals')
OUT_INDEX = os.path.join(OUT_DIR, 'index.js')

SHARED_KEYS = frozenset({'am1', 'am5', 'am6', 'am14s1', 'a2s2c1', 'a2s2c2'})
MAX_TOTAL_BYTES = 1_000_000
CHECKED = os.path.join(ROOT, 'data', 'clause_appeals_checked.json')
OPINIONS = 'https://opinions.lexconstitutio.com/circuit/op/'

# --check: words that show the clause itself is meant, for the first clause of a section
ABOUT = {k: re.compile(v, re.I) for k, v in {
    'a1s2c1': r'elect|people|one.person|one man|Wesberry|vot(?:e|ing)|equal (?:population|representation)',
    'a1s3c1': r'two Senators|equal suffrage|Senate of the United States shall be',
    'a1s4c1': r'elections?\b|times, places|time, place|manner',
    'a1s5c1': r'judge of|quorum|elections, returns',
    'a1s6c1': r'speech (?:or|and|&) debate|privileged from arrest|compensation|legislative immunity|questioned in any other|going to and returning',
    'a1s7c1': r'originat|revenue',
    'a1s8c1': r'\btax|\bspend|general welfare|duties|imposts|excises',
    'a1s9c1': r'migration|importation of',
    'a1s10c1': r'contracts? clause|obligations? of contract|impair|ex post facto|attainder|treaty|coin|tender|retroactive|contracts',
    'a2s1c1': r'executive power|\bvest|remov|separation of powers|unitary',
    'a3s3c1': r'treason',
    'a4s2c1': r'privileges (?:and|or|&) immunities|comity',
    'a4s3c1': r'admi(?:t|ssion)|new states?|equal footing',
}.items()}
FIRST = re.compile(r'\bcls?\.? ?1\b|\bclause (?:1|one)\b', re.I)
OTHER = re.compile(r'\bcls?\.? ?(?:[2-9]|1\d)|\bclause (?:[2-9]|1\d)', re.I)
PAPER = (r'(?:Agreements?|Lease|Contract|Plan|Loan|Note|Declaration|Trust|Complaint|Petition|Policy|PSPAs?|Indenture|Credit|Compact|APA|'
         r'Foundation|Found\b)')
NOT_CONST = re.compile(r"^\W{0,3}(?:to|of) (?:(?:the|that|this|our|its|their|his|her|each) )?(?:[\w&.,'’-]+ ){0,4}" + PAPER + '|^ ' + PAPER + r'|^ Extended|^, Inc\b|^ \w+ \d\d?, \d{4}', re.I)
DEAL = re.compile(r'FHFA|Treasury|\bAgency\b|\bGSE|Stock Agreement|Purchase Agreement|signed by both|shall call the ,|to the APA|Plan’s ,|allowed the amendment|add the language', re.I)
RIGHT = {   # words beside the amendment that show the Constitution's is meant
    'am2': re.compile(r"\barms\b|\bgun|firearm|rifle|Heller|Bruen|McDonald|Rahimi|militia|weapon|\bConst|(?:First|Fourth|Fourteenth) Amendment|self-defense|handgun|felon", re.I),
    'am3': re.compile(r'quartering|quartered|soldier|troops|Griswold|penumbra|Fourth Amendment|First Amendment'),
}


def meant(key, here):
    """does the opinion mean this clause? here: (words before, the words, words after) of each mark"""
    if key in RIGHT:
        if any('Const' in w for _, w, _ in here) or any(RIGHT[key].search(b + ' ' + a) and not NOT_CONST.search(a) for b, _, a in here):
            return True
        return key == 'am2' and not any(NOT_CONST.search(a) or DEAL.search(b + a) for b, _, a in here)
    for b, w, a in here:
        if FIRST.search(w + a[:8]) or (not OTHER.search(w + a[:8]) and ABOUT[key].search(b + ' ' + a)):
            return True
    return False


def marks(x):
    """(key, words before, the words, words after) of each constitutional citation marked in an opinion file"""
    if isinstance(x, dict):
        x = list(x.values())
    if not isinstance(x, list):
        return
    if x and isinstance(x[0], str):
        for part in x[1:]:
            for m in part if isinstance(part, list) else ():
                if isinstance(m, list) and len(m) > 3 and m[2] == 'k':
                    yield m[3], x[0][max(0, m[0] - 110):m[0]], x[0][m[0]:m[1]], x[0][m[1]:m[1] + 110]
    for y in x:
        yield from marks(y)


def read_opinion(place):
    req = urllib.request.Request(OPINIONS + place + '.js', headers={'User-Agent': 'Mozilla/5.0', 'Accept-Encoding': 'gzip'})
    for attempt in range(3):
        try:
            b = urllib.request.urlopen(req, timeout=20).read()
            s = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
            for m in re.finditer(r'=(?=[\[{])', s):
                try:
                    o = json.JSONDecoder().raw_decode(s[m.end():])[0]
                except ValueError:
                    continue
                if o:
                    return list(marks(o))
            return []
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
        except OSError:
            pass
    return None


def risky(key):
    return key in ABOUT or key in RIGHT


def check():
    known = json.load(open(CHECKED, encoding='utf-8')) if os.path.exists(CHECKED) else {}
    want = collections.defaultdict(list)
    for court, year, e in decisions():
        for k in set(e.get('k') or ()):
            place = f"{court}/{year}/{e['i']}"
            if risky(k) and place not in known.get(k, {}):
                want[place].append(k)
    lost = 0
    with concurrent.futures.ThreadPoolExecutor(32) as pool:
        for place, found in zip(want, pool.map(read_opinion, want)):
            if found is None:
                lost += 1
                continue
            for k in want[place]:
                here = [m[1:] for m in found if m[0] == k]
                # no marked words: the key came from the clause's own name ("Spending Clause")
                known.setdefault(k, {})[place] = int(not here or meant(k, here))
    known = {k: dict(sorted(v.items())) for k, v in sorted(known.items())}
    with open(CHECKED, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v, separators=(",", ":"))}' for k, v in known.items()) + '\n}\n')
    print(f'{len(want)} decisions read, {lost} could not be; kept:', {k: f'{sum(v.values())} of {len(v)}' for k, v in known.items()})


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


def pick_rows(rows, each):
    """the newest and the most cited, `each` of them, from all circuits together and from every circuit, so the filter never comes up empty"""
    by = collections.defaultdict(list)
    for r in rows:
        by[r[0]].append(r)
    kept = {}
    for group in [rows, *by.values()]:
        for order in (lambda r: (r[4], r[6]), lambda r: (r[6], r[4])):
            for r in sorted(group, key=order, reverse=True)[:each]:
                kept[r[0], r[1], r[2]] = r
    return sorted(kept.values(), key=lambda r: (r[4], r[6]), reverse=True)


def one_per_opinion(rows):
    """the index sometimes holds an opinion twice: the same reporter citation, or the same docket number within a year (a reissued or
    amended opinion). The later decisions of a long case stay. Keeps the more cited, then the newer"""
    uniq, dockets = {}, collections.defaultdict(list)
    for r in sorted(rows, key=lambda r: (r[6], r[4]), reverse=True):
        if ' F.' in r[5] and '___' not in r[5]:
            uniq.setdefault((r[0], r[5]), r)
        elif r[5].startswith('No. '):
            day = datetime.date.fromisoformat(r[4]) if len(r[4]) == 10 else datetime.date(r[1], 7, 1)
            if all(abs((day - x).days) > 365 for x in dockets[r[0], r[5]]):
                dockets[r[0], r[5]].append(day)
                uniq[r[0], r[5], r[2]] = r
        else:
            uniq[r[0], r[1], r[2]] = r
    return list(uniq.values())


def decisions():
    """(court, year, index entry) of every appeals decision"""
    for fp in sorted(glob.glob(os.path.join(D, 'circuit-index', '*.js'))):
        s = open(fp, encoding='utf-8').read()
        m = re.search(r'CIRCUIT_IX\["([a-z0-9]+)-(\d{4})"\]=', s)
        if m:
            for e in json.loads(s[m.end():].rstrip().rstrip(';')):
                yield m.group(1), int(m.group(2)), e


def main():
    if '--check' in sys.argv:
        check()
    xwalk = load_assign(os.path.join(D, 'clause-xwalk.js'))
    key_to_clause = build_key_map(xwalk)
    ccit_n = load_ccit_counts()
    print(f'Eligible solo-key clauses: {len(key_to_clause)} (ccit counts: {len(ccit_n)})')

    by_clause = collections.defaultdict(list)
    matched_decisions = set()
    total_scanned = 0
    checked = json.load(open(CHECKED, encoding='utf-8'))
    for court, year, e in decisions():
        total_scanned += 1
        ks = e.get('k') or []
        if not ks:
            continue
        hits = []
        seen_c = set()
        for k in ks:
            if risky(k) and not checked.get(k, {}).get(f"{court}/{year}/{e.get('i')}"):
                continue
            cid = key_to_clause.get(k)
            if cid and cid not in seen_c:
                seen_c.add(cid)
                hits.append(cid)
        if not hits:
            continue
        eid = e.get('i') or ''
        matched_decisions.add((court, year, eid))
        cites = ccit_n.get(str(eid), 0)   # the index holds numbers, ccit text
        date = e.get('d') or str(year)
        name = e.get('n') or ''
        cit = e.get('c') or (f"No. {e['no']}" if e.get('no') else '')
        row = [court, year, eid, name, date, cit, cites]
        for cid in hits:
            by_clause[cid].append(row)

    deduped = {cid: one_per_opinion(rows) for cid, rows in by_clause.items()}
    clause_keys = {cid: k for k, cid in key_to_clause.items()}

    # Write shards; take fewer per circuit if total ever exceeds 1 MB
    for each in (12, 10, 8, 6):
        if os.path.exists(OUT_DIR):
            shutil.rmtree(OUT_DIR)
        os.makedirs(OUT_DIR, exist_ok=True)
        summary = {}
        for cid in sorted(deduped.keys()):
            rows = deduped[cid]
            n_tot = len(rows)
            circuits = sorted(collections.Counter(r[0] for r in rows).items(), key=lambda x: -x[1])
            kept = pick_rows(rows, each)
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
    print(f'Wrote {len(summary)} shards + index.js in docs/data/clause-appeals/ ({total_bytes:,} B total, {each} newest and {each} most cited per circuit)')
    assert total_bytes < MAX_TOTAL_BYTES, f'Exceeded 1 MB budget: {total_bytes}'


if __name__ == '__main__':
    main()
