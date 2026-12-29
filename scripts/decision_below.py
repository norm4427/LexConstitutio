"""Resolve reviewed state and district decisions against CourtListener's public citations dump.

python scripts/decision_below.py             # everything (needs the dump)
python scripts/decision_below.py --routes    # only the links to decisions on this site; run it after state courts are added
"""
import argparse
import bz2
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs/data'
DUMP = 'citations-2026-09-30.csv.bz2'


def js(file):
    raw = file.read_text(encoding='utf8')
    # State shards initialize the shared object before assigning the decade.
    if raw.startswith(('window.STATE_IX=', 'window.DISTRICT_IX=')):
        raw = raw.split(';', 1)[1]
    return json.loads(raw.split('=', 1)[1].strip().rstrip(';'))


def canon(cite):
    return re.sub(r'[.\s]', '', cite).lower()


def reviewed():
    with (ROOT / 'data/decision-below.tsv').open(encoding='utf8') as f:
        for row in csv.reader(f, delimiter='|'):
            if row and not row[0].startswith('#'):
                us, court, cites, party = map(str.strip, row)
                yield us.replace('/', ' U.S. '), court, cites.split(';'), party


# Named entries in the reporter indexes, checked against the primary citation.
# /c/so-2d/135/ Gideon v. Cochran, No. 31116 (seven cases on the same page).
# /c/wash-2d/147/ State v. Crawford, No. 71683-8 (separate parallel record).
# Local state indexes: nj-1980 State in Interest of TLO (not Engerud),
# il-2000 People v. Caballes, No. 91547, November 20, 2003.
# /c/sw-3d/170/ Sorrell v. Norfolk Southern Railway Company, ED 84268, July 5, 2005.
# /c/f-supp/26/ United States v. Miller, No. 3926, Jan. 3, 1939 (not Food Machinery).
REVIEWED = {"135so2d746": 4968043, "147wash2d424": 4907835,
            "94nj331": 2372587, "207ill2d504": 3134982, "170sw3d35": 2352187,
            "26fsupp1002": 2593592}


# Hand matches (Dec 23, 2026) for decisions the dump can't settle: no citation (Mapp), several records (Blakely,
# Recuenco, Davenport, Danforth, Kentucky v. Davis) or none for the primary cite (Hillman, Lynch). Each is the site's own
# state court record (site-data/state-court-index), checked by court, caption, citation or date, and docket number.
# publish() requires each one to still be in that index.
HAND = {
    "170ohiost427": 8385700,    # oh-1960 State v. Mapp, 170 Ohio St. 427, Mar. 23, 1960, No. 36091
    "111washapp851": 2521309,   # waapp-2000 State v. Blakely, 47 P.3d 149, May 23, 2002, No. 19545-7-III
    "154wash2d156": 2546378,    # wa-2000 State v. Recuenco, 110 P.3d 188, Apr. 14, 2005, No. 74964-7
    "156wash2d543": 4908529,    # wa-2000 State ex rel. Public Disclosure Comm'n v. Washington Education Ass'n, Mar. 16, 2006
    "718nw2d451": 1232779,      # mn-2000 Danforth v. State, July 27, 2006, No. A04-1993 (not the Court of Appeals' 700 N.W.2d 530)
    "197sw3d557": 1399578,      # kyapp-2000 Davis v. Dept. of Revenue, Jan. 6, 2006, No. 2004-CA-001940-MR
    "283va34": 1057950,         # va-2010 Maretta v. Hillman, Jan. 13, 2012, Record No. 102042 (the index has no citation)
    "238ariz84": 2912870,       # az-2010 State v. Lynch, Sept. 10, 2015, No. CR-12-0359-AP
}


# 130 Nev. 662, No. 53264 (September 18, 2014). The two 2017 opinions
# sharing the docket number are on remand from the Supreme Court.
SOURCE_URLS = {
    '130nev662': 'https://law.justia.com/cases/nevada/supreme-court/2014/53264.html',
}


def local_matches():
    """Validate the additional named matches against the source shards."""
    groups = {}
    with (ROOT / 'data/decision-below-local.tsv').open(encoding='utf8') as f:
        for row in csv.reader(f, delimiter='|'):
            if row and not row[0].startswith('#'):
                cite, shard, cluster, date = row
                groups.setdefault(shard, []).append((cite, cluster, date))
    matches = {}
    for shard, rows in groups.items():
        folder = 'district' if shard.startswith(('cand-', 'dcd-', 'nysd-')) else 'state-court-index'
        data = js(ROOT / 'site-data' / folder / (shard + '.js'))
        entries = data if isinstance(data, list) else data['cases']
        indexed = {(str(x['i']), x['d'], x.get('c')) for x in entries}
        for cite, cluster, date in rows:
            key = canon(cite)
            if key in matches or key in REVIEWED or key in HAND or (cluster, date, cite) not in indexed:
                raise ValueError('Recheck lower decision: ' + cite)
            matches[key] = int(cluster)
    return matches


def resolve(cites, clusters):
    """Require a unique intersection. A shared reporter page alone is insufficient."""
    primary = canon(cites[0])
    if primary in HAND:
        return HAND[primary]
    if primary in REVIEWED:
        if REVIEWED[primary] not in clusters.get(primary, set()):
            raise ValueError("Recheck named entry for " + cites[0])
        return REVIEWED[primary]
    hits = [clusters[canon(c)] for c in cites if clusters.get(canon(c))]
    if hits:
        ids = set.intersection(*hits)
        if len(ids) == 1:
            return next(iter(ids))
    return None


def lookup(path, wanted):
    hits = {}
    with bz2.open(path, 'rt', encoding='utf8', newline='') as f:
        rows = csv.reader(f, escapechar='\\', doublequote=False)
        fields = next(rows)
        assert fields[1:6] == ['volume', 'reporter', 'page', 'type', 'cluster_id']
        for row in rows:
            if row[1] not in wanted:
                continue
            key = canon(' '.join(row[1:4]))
            if key in wanted[row[1]]:
                hits.setdefault(key, set()).add(int(row[5]))
    return hits


def state_routes():
    routes = {}
    for file in (DATA.parent.parent / 'site-data' / 'state-court-index').glob('*.js'):
        st = file.stem.split('-')[0]
        entries = js(file)
        for entry in entries if isinstance(entries, list) else entries.get('cases', []):
            year = (entry.get('d') or '')[:4]
            if re.fullmatch(r'\d{4}', year):
                routes[str(entry['i'])] = f"#/state-court/{st}/{year}/{entry['i']}"
    # a second copy joined to another record of the same decision opens there (build_state_cases.py)
    for file in (DATA.parent.parent / 'site-data' / 'state-court-moved').glob('*.js'):
        for old, new in json.loads(re.search(r'\]=(\{.*\})', file.read_text(encoding='utf8'), re.S)[1]).items():
            if new.split('/')[-1] in routes:
                routes.setdefault(old, f'#/state-court/{file.stem}/{new}')
    for file in (ROOT / 'site-data/district').glob('*-[0-9]*.js'):
        district = file.stem.split('-')[0]
        for entry in js(file):
            routes[str(entry['i'])] = f"#/district-court/{district}/{entry['d'][:4]}/{entry['i']}"
    return routes


def destination(routes, cluster, citation):
    return routes.get(str(cluster)) or SOURCE_URLS.get(canon(citation))


def publish(hits):
    by_cite = {}
    for case in js(DATA / 'scotus.js')['cases']:
        if case.get('cit') and not case.get('sp'):
            by_cite.setdefault(canon(case['cit']), []).append(case)
    circuit = js(DATA / 'sc-lower.js')['c']
    state = js(DATA / 'sc-state.js')
    internal = state_routes()
    local = local_matches()
    out = {}
    for us, court, cites, party in reviewed():
        cases = [c for c in by_cite.get(canon(us), []) if canon(party) in canon(c['n'])]
        if len(cases) != 1:
            raise ValueError((us, party, [c['n'] for c in by_cite.get(canon(us), [])]))
        key = cases[0]['id']
        if key in circuit or key in state or key in out:
            raise ValueError('Overlapping link: ' + key)
        cid = local.pop(canon(cites[0]), None) or resolve(cites, hits)
        if canon(cites[0]) in HAND and str(cid) not in internal:
            raise ValueError('Hand match no longer in the state court index: ' + cites[0])
        if not cid and canon(cites[0]) not in SOURCE_URLS:
            print('Unresolved', us, cites)
        out[key] = [court, cites[0], cid, destination(internal, cid, cites[0])]
    if local:
        raise ValueError(f"Unreferenced local matches: {local}")
    payload = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    (DATA / 'sc-below.js').write_text('window.SC_BELOW=' + payload + ';\n', encoding='utf8')
    print(len(out), 'reviewed,', sum(bool(x[2]) for x in out.values()), 'unique clusters')


def refresh_routes():
    file = DATA / 'sc-below.js'
    out, internal = js(file), state_routes()
    for row in out.values():
        row[3] = destination(internal, row[2], row[1])
    file.write_text('window.SC_BELOW=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf8', newline='\n')
    print(sum((x[3] or "").startswith("#/") for x in out.values()), 'of', len(out), 'decisions below open on this site')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dump', type=Path, default=ROOT / 'data/raw/cl-bulk' / DUMP)
    parser.add_argument('--routes', action='store_true')
    args = parser.parse_args()
    if args.routes:
        refresh_routes()
        raise SystemExit
    wanted = {}
    for _, _, cites, _ in reviewed():
        for cite in cites:
            wanted.setdefault(cite.split()[0], set()).add(canon(cite))
    publish(lookup(args.dump, wanted))
