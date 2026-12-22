"""Build docs/data/survival.js: how long Supreme Court precedents last before the Court overrules, repudiates or limits
them (#/survival, docs/app-survival.js). Storyboard: NEW FEATURE IDEAS 2, "precedent survival".

Every decision on the site is followed from the year it was decided until the first later treatment of the chosen kind
("the event"), or until the end of the data (END) if none came: a Kaplan-Meier estimate with right censoring. A precedent
that has not been overruled yet is not counted as one that never will be; it is counted for the years it has stood so far.
Three endpoints, each including the one before:
  o    overruled, in whole or in part: the site's verified list (docs/data/overruled.js "pairs": Constitution Annotated,
       Wikipedia's list, and a later opinion's own words; scripts/build_overruled.py). Time: the first overruling decision.
  od   ... or repudiated or abandoned without being expressly overruled (overruled.js "rep", when it names the later
       decision that did it; an entry with no later decision, such as Dred Scott, superseded by an amendment, is left out).
  odl  ... or limited: the first later Supreme Court opinion whose sentence about the case the citator reads as overruling
       or limiting language (docs/data/citator/*.js labels o and l). Those labels are kept only when the local AI model
       confirmed them twice (build_citator.py), so this endpoint is AI-checked and shown with that mark.
Groups: every decision; the Court that decided it (Chief Justice of its Term, docs/data/stats.js); its Supreme Court Database
issue area (docs/data/issues.js); and the site's doctrine pages (docs/data/doctrine-lists/*.js), counting a case in a
doctrine only when a curated list, the Database issue code or a reviewed citation puts it there (source bits 1, 4, 128),
not when the AI topic tag is its only source.
The numbers describe patterns. They say nothing about whether any one decision is still good law.

Pure Python, no downloads. Run from the repo root after build_overruled.py, build_citator.py and build_doctrines.py:
    python scripts/build_survival.py
"""
import glob, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_citator_extras import load_js  # noqa: E402

END = 2026                       # last year the data covers (overruled list and citator rebuilt in Dec 2026)
MILESTONES = (10, 25, 50, 100)   # years after the decision, for the table
MIN_EVENTS_CURVE = 3             # a group needs this many events for a drawn curve
OUT = 'docs/data/survival.js'
ENDPOINTS = ('o', 'od', 'odl')
KIND_IN = {'o': {'r', 'p'}, 'od': {'r', 'p', 'd'}, 'odl': {'r', 'p', 'd', 'l'}}
DOC_BITS = 1 | 4 | 128           # curated list, Supreme Court Database issue code, reviewed citation


def term_of(cid, year):
    """The Term a decision belongs to: the id's own Term where it has one (1972/71-5139, scdb/1886-306), else the year
    before the decision year (opinions are mostly handed down between January and June)."""
    m = re.match(r'^scdb/(\d{4})-', cid) or re.match(r'^(\d{4})/', cid)
    if m:
        return int(m.group(1))
    return year - 1


def kaplan_meier(rows):
    """rows: [(time in years, 1 event / 0 censored)]. Returns the steps [[t, S, low, high, at risk]] at each event time,
    with a 95% interval from Greenwood's variance on the log-log scale (stays within 0 and 1)."""
    rows = sorted(rows)
    n = len(rows)
    steps, S, gw, i = [], 1.0, 0.0, 0
    while i < len(rows):
        t = rows[i][0]
        d = c = 0
        while i < len(rows) and rows[i][0] == t:
            d += rows[i][1]
            c += 1 - rows[i][1]
            i += 1
        if d:
            S *= 1 - d / n
            if n > d:
                gw += d / (n * (n - d))
            lo = hi = S
            if 0 < S < 1 and gw > 0:
                se = math.sqrt(gw) / abs(math.log(S))
                lo = S ** math.exp(1.96 * se)
                hi = S ** math.exp(-1.96 * se)
            steps.append([t, S, lo, hi, n])
        n -= d + c
    return steps


def at(steps, t):
    """S(t) from the steps (1 before the first event)."""
    s = 1.0
    for st in steps:
        if st[0] > t:
            break
        s = st[1]
    return s


def at_risk(rows, t):
    return sum(1 for x in rows if x[0] >= t)


def summarize(rows, events):
    """One group: counts, share with the event within each milestone, the curve, and the spread of lifespans among the
    precedents that did meet the event (median and quartiles)."""
    steps = kaplan_meier(rows)
    ev = sorted(x[0] for x in rows if x[1])
    bp = lambda x: round(10000 * x)   # basis points: hundredths of a percent
    # past the longest follow-up of the group (no precedent still at risk) the estimate is not defined: null
    out = {'n': len(rows), 'e': len(ev),
           'm': [[t, bp(1 - at(steps, t)) if at_risk(rows, t) else None, at_risk(rows, t)] for t in MILESTONES]}
    if ev:
        q = lambda p: ev[max(0, math.ceil(p * len(ev)) - 1)]   # nearest rank
        out['q'] = [q(.25), q(.5), q(.75)]
    if len(ev) >= MIN_EVENTS_CURVE:
        out['k'] = [[t, bp(1 - s), bp(1 - hi), bp(1 - lo)] for t, s, lo, hi, r in steps]
        out['t'] = max(x[0] for x in rows)
    return out


def main():
    cix = load_js('docs/data/caseindex.js')['CASE_INDEX']['n']
    O = load_js('docs/data/overruled.js')['OVERRULED']
    iss = load_js('docs/data/issues.js')['ISSUES']
    stats = load_js('docs/data/stats.js')['STATS']
    dix = load_js('docs/data/doctrines-index.js')['DOCTRINES_INDEX']
    citator = {}
    for f in sorted(glob.glob('docs/data/citator/*.js')):
        citator.update(load_js(f).get('CITATOR', {}))

    cases = {}
    for r in cix:
        cid, name, cite, year = r[0], r[1], r[2], r[3]
        if cid and isinstance(year, int) and 1789 < year <= END:
            cases[cid] = {'n': name, 'c': cite, 'y': year}

    # Court (Chief Justice) of each Term, and the span of years each Court sat
    chief = {t['t']: t['chief'] for t in stats['terms'] if t.get('chief')}
    t0, t1 = min(chief), max(chief)
    courts = []
    for t in sorted(chief):
        if not courts or courts[-1][0] != chief[t]:
            courts.append([chief[t], t, t])
        courts[-1][2] = t
    court_of = lambda term: chief.get(min(max(term, t0), t1), '')

    # first event of each kind for each case: [year, kind, later decision [id, name, cite, year]]
    first = {}
    def note(cid, year, kind, by):
        if cid not in cases or not year or year < cases[cid]['y']:
            return
        cur = first.setdefault(cid, {})
        if kind not in cur or year < cur[kind][0]:
            cur[kind] = [year, by]

    in_pairs = {}
    for p in O['pairs']:
        oid = p['o'][0]
        if oid:
            in_pairs.setdefault(oid, []).append(p)
    for oid, ps in in_pairs.items():
        part = all(x.get('p') for x in ps)
        e = min(ps, key=lambda x: x['g'][3] or x.get('y') or 9999)
        note(oid, e['g'][3] or e.get('y'), 'p' if part else 'r', e['g'])
    skipped_rep = []
    for r in O.get('rep', []):
        cid = r['c'][0]
        if not cid or cid in in_pairs or r['k'].startswith('Overruled'):
            continue
        ys = [b for b in r.get('by', []) if b and b[3]]
        if not ys:
            skipped_rep.append(r['c'][1])
            continue
        b = min(ys, key=lambda b: b[3])
        note(cid, b[3], 'd', b)
    for cid, rec in citator.items():
        for row in rec.get('l', []):
            if len(row) > 3 and row[3] in ('o', 'l') and row[1]:
                c = cases.get(row[0], {})
                note(cid, row[1], 'l', [row[0], c.get('n', ''), c.get('c', ''), row[1]])

    def event_for(cid, ep):
        """(year, kind, by) of the first event that counts for endpoint ep, or None."""
        best = None
        for kind, (y, by) in first.get(cid, {}).items():
            if kind in KIND_IN[ep] and (best is None or y < best[0]):
                best = (y, kind, by)
        return best

    # groups
    area = {cid: v[0] for cid, v in iss['c'].items() if v and v[0]}
    doctrines = []
    member = {}
    for d in dix['d']:
        did, dname = d[0], d[1]
        path = f'docs/data/doctrine-lists/{did}.js'
        if not os.path.exists(path):
            continue
        L = load_js(path).get('DOCL_' + did.replace('-', '_'), {})
        ids = [cid for cid, bits in L.get('c', []) if bits & DOC_BITS and cid in cases]
        if ids:
            doctrines.append([did, dname, d[2]])
            for cid in ids:
                member.setdefault(cid, []).append(did)

    groups = {'all': list(cases)}
    for cid, c in cases.items():
        groups.setdefault('court:' + court_of(term_of(cid, c['y'])), []).append(cid)
        if area.get(cid):
            groups.setdefault('area:' + str(area[cid]), []).append(cid)
        for did in member.get(cid, []):
            groups.setdefault('doc:' + did, []).append(cid)

    res = {}
    for g, ids in groups.items():
        res[g] = {}
        for ep in ENDPOINTS:
            rows = []
            for cid in ids:
                y0 = cases[cid]['y']
                e = event_for(cid, ep)
                rows.append((e[0] - y0, 1) if e else (END - y0, 0))
            res[g][ep] = summarize(rows, ep)

    # every case that met any event, for the lists under the chart
    # (later decisions are named once, in "by": id -> [name, cite])
    events, later = [], {}
    for cid in sorted(first, key=lambda c: (cases[c]['y'], c)):
        c = cases[cid]
        ev = {}
        for k, (y, by) in first[cid].items():
            ev[k] = [y, by[0] or '']
            if by[0]:
                later[by[0]] = [by[1] or '', by[2] or '']
            elif by[1]:
                ev[k].append(by[1])          # a later decision without a page on the site: its name only
        events.append([cid, c['n'], c['c'], c['y'], court_of(term_of(cid, c['y'])), area.get(cid, 0), member.get(cid, []), ev])

    out = {
        'gen': max((O.get('gen') or ''), ''),
        'end': END,
        'courts': [[name, a, b] for name, a, b in courts if 'court:' + name in groups],
        'areas': iss['a'],
        'docs': doctrines,
        'g': res,
        'ev': events,
        'by': later,
        # Terms after 2000 whose decisions have no citator record yet (their later treatment can't be read)
        'notes': {'repNoYear': skipped_rep, 'citatorCases': len(citator), 'cases': len(cases),
                  'citatorGap': [y for y in range(2000, END - 1) if not any(k.startswith(f'{y}/') for k in citator)]},
    }
    js = 'window.SURVIVAL=' + json.dumps(out, separators=(',', ':'), ensure_ascii=False) + ';\n'
    open(OUT, 'w', encoding='utf-8').write(js)
    a = res['all']
    print(f'{len(cases)} decisions; events: overruled {a["o"]["e"]}, +repudiated {a["od"]["e"]}, +limited {a["odl"]["e"]}; '
          f'{len(doctrines)} doctrines; {len(js) / 1000:.0f} KB')


if __name__ == '__main__':
    main()
