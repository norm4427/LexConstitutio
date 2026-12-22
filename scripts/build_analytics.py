"""Build docs/data/analytics.js: opinion length and citation patterns by Term and by justice (#/analytics, docs/app-analytics.js).

Uses only data already in the repo, so it runs anywhere in a second or two:
  docs/data/stcases-<decade>.js  the decisions counted: every Supreme Court Database case decided with a full opinion
                                 (the same set as the Statistics tab, build_stats.py), with Term and U.S. Reports citation
  docs/data/scotus.js            every decision on the site with its citation: the start pages that bound each decision
  docs/data/votes.js             who wrote the opinion of the Court, concurrences and dissents (build_votes.py)
  docs/data/precedents/<y>.js    cn = Supreme Court cases the opinion cites (CAP cites_to lists, which include cases cited
                                 only in a separate opinion); bn = later Supreme Court decisions citing it (one-line orders
                                 left out), both from build_precedents.py
  docs/data/op/*.js              only to check the page measure (each parsed opinion's last star page)

Measures (one record per decision, then summarised the same way for Terms and for justices):
  pages   length in the U.S. Reports: the next decision's first page in the same volume minus this one's. It counts the
          whole decision (syllabus, every opinion, appendices). Not measured for the last decision in a volume, for one
          followed by a gap of more than 250 pages before a decision that isn't a full-opinion case (the orders section at
          the back of a volume), or for decisions with no U.S. page yet (recent Terms, S. Ct. or slip cites only).
  solo    pages again, but only for decisions with no concurrence or dissent written: the opinion of the Court alone.
  conc, diss  concurrences and dissents written, per Term and per justice (stats.js; at most one opinion per justice per decision).
  cn, bn  as above.
A Term's median is published only when at least half its decisions have the measure (the page says so); counts are
kept for every Term so coverage can be shown. Medians and quartiles use the inclusive method of Python's statistics module.

Counts of opinions written (opinions of the Court, concurrences, dissents, per curiam) are taken from docs/data/stats.js,
the Statistics tab's own tables, so both pages show the same numbers; votes.js only says, per decision, who wrote for the
Court and whether anyone wrote separately (it differs from stats.js for about 0.3% of opinions, almost all before 1900).

Checks before writing (the build stops if any fails): the Term counts add up to the total; opinions of the Court,
concurrences and dissents by justice add up to the Term totals; decisions with a page count add up across justices and
unsigned decisions; votes.js and stats.js name different writers for at most 2% of opinions; the page measure agrees
within one page with the parsed opinions for at least 90% of the decisions that have both.

Output: window.ANALYTICS = {v, src, tot, val, t: [Term rows], j: [justice rows]} (field lists in "fields").
Run from the repo root:  python scripts/build_analytics.py
"""
import collections, glob, json, os, re, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda p: os.path.join(ROOT, p)
GAP = 250          # a longer gap before a non-full-opinion item is the orders section, not this decision
MIN_COVER = 0.5    # a Term's median is shown only when at least this share of its decisions has the measure
US = re.compile(r'^(\d+) U\.S\. (\d+)$')


def load_js(path):
    s = open(path, encoding='utf-8').read()
    if 'Object.assign(' in s:
        s = s[s.index('Object.assign('):]
        s = s[s.index(',') + 1:].rstrip().rstrip(';').rstrip()
        return json.loads(s[:-1])
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def med(xs):
    return round(statistics.median(xs), 1) if xs else None


def quart(xs):
    if len(xs) < 4:
        return None, None
    q = statistics.quantiles(xs, n=4, method='inclusive')
    return round(q[0], 1), round(q[2], 1)


def main():
    rows = []
    for f in glob.glob(P('docs/data/stcases-*.js')):
        rows += load_js(f)
    rows = [r for r in rows if r[1]]
    rows.sort(key=lambda r: (r[0], r[4] or '', r[1]))
    cohort = {r[1] for r in rows}
    scotus = load_js(P('docs/data/scotus.js'))['cases']
    votes = load_js(P('docs/data/votes.js'))
    J = votes['j']
    prec = {}
    for f in glob.glob(P('docs/data/precedents/*.js')):
        prec.update(load_js(f))

    # start pages per volume, and whether a full-opinion decision starts there
    starts = collections.defaultdict(dict)          # vol -> {page: has a cohort decision}
    def add(cite, cid):
        m = US.match(cite or '')
        if m:
            v, p = int(m[1]), int(m[2])
            starts[v][p] = starts[v].get(p, False) or cid in cohort
    for c in scotus:
        add(None if c.get('sp') else c.get('cit'), c['id'])
    for r in rows:
        add(r[3], r[1])
    order = {v: sorted(d) for v, d in starts.items()}

    def pages(cite):
        m = US.match(cite or '')
        if not m:
            return None
        v, p = int(m[1]), int(m[2])
        later = [x for x in order.get(v, []) if x > p]
        if not later:
            return None
        nxt = later[0]
        if nxt - p > GAP and not starts[v][nxt]:
            return None
        return nxt - p

    # check the page measure against the parsed opinions' star pages
    agree = tot_chk = 0
    for f in glob.glob(P('docs/data/op/*.js')):
        s = open(f, encoding='utf-8').read()
        d = json.loads(s[s.index('=', s.index('OPINIONS[')) + 1:].rstrip().rstrip(';'))
        m = US.match(d.get('cite', ''))
        pg = [int(x) for o in d.get('ops', []) for para in o['p'] for _, x in para[1] if str(x).isdigit()]
        if not m or not pg or max(pg) - int(m[2]) > 2000:   # star pages from another reporter
            continue
        est = pages(d['cite'])
        if est is None:
            continue
        tot_chk += 1
        agree += abs(est - (max(pg) - int(m[2]) + 1)) <= 1
    if not tot_chk or agree / tot_chk < 0.9:
        sys.exit(f'page check failed: {agree} of {tot_chk} within one page')

    # one record per decision
    recs = []
    for r in rows:
        term, cid, cite = r[0], r[1], r[3]
        v = votes['c'].get(cid)
        writer = conc = diss = None
        if v:
            both = v[2] + v[3]
            ws = [a for a, f in v[2] if f == 1]
            writer = ws[0] if ws else -1               # -1: unsigned (per curiam or seriatim)
            conc = [a for a, f in both if f == 2]
            diss = [a for a, f in both if f == 3]
        pg = pages(cite)
        solo = pg if (pg is not None and v and not conc and not diss) else None
        pr = prec.get(cid) or {}
        recs.append(dict(t=term, id=cid, w=writer, pg=pg, solo=solo, conc=conc, diss=diss,
                         cn=pr.get('cn') if pr else None, bn=pr.get('bn', 0) if pr else None))

    # Terms
    by_t = collections.defaultdict(list)
    for x in recs:
        by_t[x['t']].append(x)
    T = []
    for t in sorted(by_t):
        xs = by_t[t]
        n = len(xs)
        pg = [x['pg'] for x in xs if x['pg'] is not None]
        so = [x['solo'] for x in xs if x['solo'] is not None]
        cn = [x['cn'] for x in xs if x['cn'] is not None]
        bn = [x['bn'] for x in xs if x['bn'] is not None]
        nv = sum(1 for x in xs if x['conc'] is not None)
        ok = lambda k: len(k) >= MIN_COVER * n
        q1, q3 = quart(pg) if ok(pg) else (None, None)
        T.append([t, n, len(pg), med(pg) if ok(pg) else None, q1, q3, len(so), med(so) if len(so) >= 5 and ok(pg) else None,
                  len(cn), med(cn) if ok(cn) else None, len(bn), med(bn) if ok(bn) else None,
                  nv, sum(len(x['conc']) for x in xs if x['conc'] is not None), sum(len(x['diss']) for x in xs if x['diss'] is not None),
                  sum(1 for x in xs if x['w'] == -1)])

    # justices, keyed by page slug (a justice who served twice, like Hughes, has two entries in votes.js)
    slug = lambda i: J[i][1]
    agg = collections.defaultdict(lambda: dict(name='', att=0, pg=[], so=[], cn=[], bn=[], terms=set()))
    for x in recs:
        v = votes['c'].get(x['id'])
        if v:
            for a, _ in v[2] + v[3]:
                agg[slug(a)]['terms'].add(x['t'])
                agg[slug(a)]['name'] = agg[slug(a)]['name'] or J[a][0]
        if x['w'] is not None and x['w'] >= 0:
            a = agg[slug(x['w'])]
            a['att'] += 1
            for k in ('pg', 'cn', 'bn'):
                if x[k] is not None:
                    a[k].append(x[k])
            if x['solo'] is not None:
                a['so'].append(x['solo'])

    # Counts of opinions written come from the Statistics tab's own tables (stats.js, built from the full database by
    # build_stats.py), so Term totals and justice totals here match that tab exactly. votes.js is used only to say, per
    # decision, who wrote for the Court and whether anyone wrote separately.
    S = load_js(P('docs/data/stats.js'))
    sc = collections.defaultdict(lambda: [0, 0, 0])      # slug -> [opinions of the Court, concurrences, dissents]
    st_t = {}
    for t in S['terms']:
        row = [0, 0, 0]
        for a in t['A']:
            sl = t['roster'][a[0]][2]
            for k in range(3):
                sc[sl][k] += a[k + 1]
                row[k] += a[k + 1]
            if not agg[sl]['name']:
                agg[sl]['name'] = t['roster'][a[0]][1]
            agg[sl]['terms'].add(t['t'])
        st_t[t['t']] = row + [t['pc']]
    assert all(t[0] in st_t for t in T), 'a Term is missing from stats.js'
    for row in T:
        c = st_t[row[0]]
        row[12], row[13], row[14], row[15] = c[0], c[1], c[2], c[3]   # opinions of the Court, conc, diss, per curiam
    JR = []
    for sl, a in sorted(agg.items(), key=lambda kv: (min(kv[1]['terms']), kv[0])):
        c = sc.get(sl, [0, 0, 0])
        JR.append([sl, a['name'], min(a['terms']), max(a['terms']), c[0],
                   len(a['pg']), med(a['pg']), len(a['so']), med(a['so']), len(a['cn']), med(a['cn']), len(a['bn']), med(a['bn']),
                   c[1], c[2], a['att']])

    # consistency checks
    n_all = len(recs)
    assert sum(t[1] for t in T) == n_all
    assert sum(j[4] for j in JR) == sum(t[12] for t in T), 'opinions of the Court do not add up'
    assert sum(j[13] for j in JR) == sum(t[13] for t in T) and sum(j[14] for j in JR) == sum(t[14] for t in T), 'separate opinions do not add up'
    assert sum(t[2] for t in T) == sum(j[5] for j in JR) + sum(1 for x in recs if x['pg'] is not None and (x['w'] is None or x['w'] < 0))
    att = sum(j[15] for j in JR)
    att_diff = sum(abs(j[4] - j[15]) for j in JR)
    if att_diff > 0.02 * att:
        sys.exit(f'writer attribution in votes.js differs from stats.js for {att_diff} opinions')

    data = {
        'v': 1,
        'src': 'Supreme Court Database (Spaeth et al., 2026 Release 01 and Legacy 07) for the decisions counted and who wrote; '
               'U.S. Reports citations on the site for length; the Caselaw Access Project (Harvard Law School Library) citation graph, '
               'with CourtListener for decisions from October 2019, for citations',
        'fields': {'t': ['term', 'n', 'pagesN', 'pagesMed', 'pagesQ1', 'pagesQ3', 'soloN', 'soloMed', 'citesN', 'citesMed',
                         'citedByN', 'citedByMed', 'opc', 'conc', 'diss', 'perCuriam'],
                   'j': ['slug', 'name', 'firstTerm', 'lastTerm', 'majOpinions', 'pagesN', 'pagesMed', 'soloN', 'soloMed',
                         'citesN', 'citesMed', 'citedByN', 'citedByMed', 'conc', 'diss', 'attributed']},
        'gap': GAP, 'minCover': MIN_COVER,
        'tot': {'n': n_all, 'pages': sum(t[2] for t in T), 'cites': sum(t[8] for t in T), 'opc': sum(t[12] for t in T),
                'conc': sum(t[13] for t in T), 'diss': sum(t[14] for t in T), 'perCuriam': sum(t[15] for t in T),
                'attributed': att, 'attDiff': att_diff},
        'val': {'checked': tot_chk, 'within1': agree},
        't': T, 'j': JR,
    }
    out = 'window.ANALYTICS=' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';'
    open(P('docs/data/analytics.js'), 'w', encoding='utf-8', newline='\n').write(out)
    print(f'{n_all} decisions, Terms {T[0][0]}-{T[-1][0]}, {len(JR)} justices; pages for {data["tot"]["pages"]}, '
          f'citations for {data["tot"]["cites"]}; page check {agree}/{tot_chk} within one page; analytics.js {len(out) / 1024:.0f} KB')


if __name__ == '__main__':
    main()
