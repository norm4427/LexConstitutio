"""State appellate case law (PLANS/duet-state-cases.md, PLANS/duet-state-courts-more.md): a state high court's constitutional
decisions from CourtListener's public bulk files (Free Law Project; data CC0, opinions public domain), in the circuit-case
format: index entries per decade, a case page with the opinion in the site's reader, the Supreme Court cases and decisions of
the same court it cites, and the later decisions of that court that cite it. Illinois first; Massachusetts, New Hampshire,
Vermont, New Jersey, Virginia, Georgia, South Carolina and Delaware are set up in STATES below, every other state in
state_court_settings.py (ST is the key: il, ma, ... and txcr, okcr for the separate criminal high courts).
.github/workflows/state-courts.yml runs all of this without the PC.

  python scripts/circuit_bulk.py download             the quarterly dumps (dockets, opinion-clusters, opinions; ~63 GB, resumable)
                                                      into data/raw/cl-bulk/, shared with the circuit pages; skip when present
  python scripts/build_state_cases.py --extract ST    dockets + clusters + citations + opinions dumps -> the court's decisions,
                                                      data/raw/statecourts/cl/ST/cases-<decade>.jsonl.gz (one pass over each dump)
  python scripts/build_state_cases.py --flag ST       constitutional filter -> data/raw/statecourts/ST/flags.json
  python scripts/build_state_cases.py --sample ST 60  random flagged / unflagged decisions with snippets -> data/raw/statecourts/ST/flag_sample.md
  python scripts/build_state_cases.py --shards ST     opinion reader shards for flagged decisions -> data/raw/statecourts/shards/ST/<year>/<id>.js
  python scripts/build_state_cases.py --index ST      docs/data/state-courts.js, site-data/state-court-index/ST-<decade>.js,
                                                      docs/data/state-court-cite/ST-<decade>.js (cited-by lists)
  python scripts/build_state_cases.py --upload        gzip the shards to r2:opinions/state/op/ (r2_opinions_sync.py state; PC only)
  python scripts/build_state_cases.py --all ST        extract, flag, shards, index

No web requests: everything is read from the bulk files circuit_bulk.py downloads (storage.courtlistener.com, the Free Law
Project's documented bulk-data host). Only the opinions are used: CourtListener's syllabus, headnote and summary fields are
not read, so no reporter's or West editorial material reaches the site. Ids are CourtListener cluster ids. Run from the
repo root.
"""
import argparse, array, collections, functools, glob, gzip, html, json, os, random, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import state_court_settings  # noqa: E402  (every state after the first nine)
from state_filings import is_filing  # noqa: E402

ROOT = 'data/raw/statecourts'
DOCS = 'docs/data'
INDEX = 'site-data/state-court-index'          # served from R2 (scripts/r2_site_data.py), not from GitHub Pages
MOVED = 'site-data/state-court-moved'
SRC = 'CourtListener (Free Law Project); opinions public domain'
RULES = 4                     # bump when the filter changes (3: CourtListener text; 4: jurisdiction recitals don't count)

# One entry per state high court. cl_court: CourtListener court id (checked against www.courtlistener.com/api/rest/v4/courts/
# on 2026-12-19). bb: Bluebook abbreviation, used for the constitution ("Mass. Const.") and, when a decision has only a regional
# reporter cite, the court parenthetical ("(Del. 1999)"). rep: the official reporters, whose cite names the court by itself.
# pd: the public-domain citation's court code ("2011 VT 12"), if the state has one. years: the state's constitutions; current:
# the one in force, whose year provisions don't carry (Illinois always names its year: "Ill. Const. 1970").
# polity: how opinions name the state ("constitution of this Commonwealth"). PLANS/duet-state-courts-more.md has the sources.
STATES = {
    'il': {'name': 'Illinois', 'court': 'Supreme Court of Illinois', 'short': 'Illinois Supreme Court', 'bb': 'Ill.', 'cl_court': 'ill',
           'rep': ['Ill.', 'Ill. 2d'], 'pd': 'IL', 'years': ['1818', '1848', '1870', '1970']},
    'ma': {'name': 'Massachusetts', 'court': 'Supreme Judicial Court of Massachusetts', 'short': 'Massachusetts SJC', 'bb': 'Mass.', 'cl_court': 'mass',
           'rep': ['Mass.'], 'years': ['1780'], 'current': '1780', 'polity': 'Commonwealth'},
    'nh': {'name': 'New Hampshire', 'court': 'Supreme Court of New Hampshire', 'short': 'New Hampshire Supreme Court', 'bb': 'N.H.', 'cl_court': 'nh',
           'rep': ['N.H.'], 'years': ['1776', '1784'], 'current': '1784'},
    'vt': {'name': 'Vermont', 'court': 'Supreme Court of Vermont', 'short': 'Vermont Supreme Court', 'bb': 'Vt.', 'cl_court': 'vt',
           'rep': ['Vt.'], 'pd': 'VT', 'years': ['1777', '1786', '1793'], 'current': '1793'},
    'nj': {'name': 'New Jersey', 'court': 'Supreme Court of New Jersey', 'short': 'New Jersey Supreme Court', 'bb': 'N.J.', 'cl_court': 'nj',
           'rep': ['N.J.'], 'years': ['1776', '1844', '1947'], 'current': '1947'},
    'va': {'name': 'Virginia', 'court': 'Supreme Court of Virginia', 'short': 'Virginia Supreme Court', 'bb': 'Va.', 'cl_court': ['va', ('vactapp', '', '1985-01-01')],
           'rep': ['Va.'], 'years': ['1776', '1830', '1851', '1864', '1870', '1902', '1971'], 'current': '1971', 'polity': 'Commonwealth'},
    'ga': {'name': 'Georgia', 'since': '1845-01-01', 'court': 'Supreme Court of Georgia', 'short': 'Georgia Supreme Court', 'bb': 'Ga.', 'cl_court': 'ga',
           'rep': ['Ga.'], 'years': ['1777', '1789', '1798', '1861', '1865', '1868', '1877', '1945', '1976', '1983'], 'current': '1983'},
    'sc': {'name': 'South Carolina', 'court': 'Supreme Court of South Carolina', 'short': 'South Carolina Supreme Court', 'bb': 'S.C.', 'cl_court': 'sc',
           'rep': ['S.C.'], 'years': ['1776', '1778', '1790', '1861', '1865', '1868', '1895'], 'current': '1895'},
    'de': {'name': 'Delaware', 'court': 'Supreme Court of Delaware', 'short': 'Delaware Supreme Court', 'bb': 'Del.', 'cl_court': 'del',
           'rep': ['Del.'], 'years': ['1776', '1792', '1831', '1897'], 'current': '1897'},
}
STATES.update({k: {'short': v['court'], **v} for k, v in state_court_settings.COURTS.items()})


# Federal courts read with --extract only; scripts/federal_claims.py and scripts/district_courts.py build their pages. Not in STATES,
# which other scripts walk. unpub: keep decisions of every status, with the status ('st'), what the docket says of the case
# ('dk'), whether CourtListener keeps the record from search engines ('hide'), and the head of the printed report ('hm', only to read
# the numbers of the cases appealed; never shown).
FEDERAL = {
    'uscfc': {'court': 'United States Court of Federal Claims', 'cl_court': 'uscfc', 'anycourt': True, 'rep': ['Fed. Cl.', 'Cl. Ct.']},
    'cc': {'court': 'United States Court of Claims', 'cl_court': 'cc', 'anycourt': True, 'rep': ['Ct. Cl.', 'Cl. Ct.']},
    'armfor': {'court': 'United States Court of Appeals for the Armed Forces', 'cl_court': 'armfor', 'anycourt': True, 'rep': ['M.J.', 'C.M.A.']},
    'cma': {'court': 'United States Court of Military Appeals', 'cl_court': 'cma', 'anycourt': True, 'rep': ['C.M.A.', 'M.J.']},
    'cit': {'court': 'United States Court of International Trade', 'cl_court': 'cit', 'anycourt': True, 'unpub': True, 'rep': ["Ct. Int'l Trade", 'C.I.T.']},
    'cusc': {'court': 'United States Customs Court', 'cl_court': 'cusc', 'anycourt': True, 'unpub': True, 'rep': ['Cust. Ct.']},
    'ccpa': {'court': 'United States Court of Customs and Patent Appeals', 'cl_court': 'ccpa', 'anycourt': True, 'unpub': True, 'rep': ['C.C.P.A.']},
    'fisc': {'court': 'United States Foreign Intelligence Surveillance Court', 'cl_court': 'fisc', 'anycourt': True, 'unpub': True, 'rep': ['F. Supp. 2d']},
    'fiscr': {'court': 'United States Foreign Intelligence Surveillance Court of Review', 'cl_court': 'fiscr', 'anycourt': True, 'unpub': True, 'rep': ['F.3d', 'F.4th']},
    'dcd': {'court': 'United States District Court for the District of Columbia', 'cl_court': 'dcd', 'anycourt': True, 'unpub': True, 'rep': []},
    'cadc': {'court': 'United States Court of Appeals for the District of Columbia Circuit', 'cl_court': 'cadc', 'anycourt': True, 'unpub': True, 'rep': []},
    'nysd': {'court': 'United States District Court for the Southern District of New York', 'cl_court': 'nysd', 'anycourt': True, 'unpub': True, 'rep': []},
    'cand': {'court': 'United States District Court for the Northern District of California', 'cl_court': 'cand', 'anycourt': True, 'unpub': True, 'rep': []},
    'mad': {'court': 'United States District Court for the District of Massachusetts', 'cl_court': 'mad', 'anycourt': True, 'unpub': True, 'rep': []},
    'ca1': {'court': 'United States Court of Appeals for the First Circuit', 'cl_court': 'ca1', 'anycourt': True, 'unpub': True, 'rep': []},
    'vaed': {'court': 'United States District Court for the Eastern District of Virginia', 'cl_court': 'vaed', 'anycourt': True, 'unpub': True, 'rep': []},
    'ca4': {'court': 'United States Court of Appeals for the Fourth Circuit', 'cl_court': 'ca4', 'anycourt': True, 'unpub': True, 'rep': []},
    'paed': {'court': 'United States District Court for the Eastern District of Pennsylvania', 'cl_court': 'paed', 'anycourt': True, 'unpub': True, 'rep': []},
    'mdd': {'court': 'United States District Court for the District of Maryland', 'cl_court': 'mdd', 'anycourt': True, 'unpub': True, 'rep': []},
    'njd': {'court': 'United States District Court for the District of New Jersey', 'cl_court': 'njd', 'anycourt': True, 'unpub': True, 'rep': []},
    'ded': {'court': 'United States District Court for the District of Delaware', 'cl_court': 'ded', 'anycourt': True, 'unpub': True, 'rep': []},
    'nyed': {'court': 'United States District Court for the Eastern District of New York', 'cl_court': 'nyed', 'anycourt': True, 'unpub': True, 'rep': []},
    'nywd': {'court': 'United States District Court for the Western District of New York', 'cl_court': 'nywd', 'anycourt': True, 'unpub': True, 'rep': []},
    'nynd': {'court': 'United States District Court for the Northern District of New York', 'cl_court': 'nynd', 'anycourt': True, 'unpub': True, 'rep': []},
    'ilnd': {'court': 'United States District Court for the Northern District of Illinois', 'cl_court': 'ilnd', 'anycourt': True, 'unpub': True, 'rep': []},
    'pamd': {'court': 'United States District Court for the Middle District of Pennsylvania', 'cl_court': 'pamd', 'anycourt': True, 'unpub': True, 'rep': []},
    'pawd': {'court': 'United States District Court for the Western District of Pennsylvania', 'cl_court': 'pawd', 'anycourt': True, 'unpub': True, 'rep': []},
    'ca7': {'court': 'United States Court of Appeals for the Seventh Circuit', 'cl_court': 'ca7', 'anycourt': True, 'unpub': True, 'rep': []},
    'ca3': {'court': 'United States Court of Appeals for the Third Circuit', 'cl_court': 'ca3', 'anycourt': True, 'unpub': True, 'rep': []},
    'ca2': {'court': 'United States Court of Appeals for the Second Circuit', 'cl_court': 'ca2', 'anycourt': True, 'unpub': True, 'rep': []},
    'ca9': {'court': 'United States Court of Appeals for the Ninth Circuit', 'cl_court': 'ca9', 'anycourt': True, 'unpub': True, 'rep': []},
}
CLUSTER_MORE = ('blocked', 'posture', 'procedural_history', 'disposition', 'headmatter')
DOCKET_MORE = ('assigned_to_str', 'nature_of_suit', 'cause', 'appeal_from_str', 'appeal_from_id', 'originating_court_information_id', 'date_filed', 'blocked')


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def atomic_write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(path + '.tmp', path)


# ---------------------------------------------------------------- extract from the CourtListener bulk files

def cl_courts(st):
    """The CourtListener courts that make up a state's high court (Kentucky's has two: before and since 1976)."""
    c = STATES[st]['cl_court']
    return [x if isinstance(x, str) else x[0] for x in ([c] if isinstance(c, str) else c)]


def takes(st, crt, date):
    """Is a decision CourtListener files under court crt on this date one of st's? (cl_court's year limits, `since` and `until`.)"""
    cfg = STATES[st]
    if not cfg.get('since', '') <= date < cfg.get('until', '9999'):
        return False
    for x in cfg['cl_court'] if isinstance(cfg['cl_court'], list) else [cfg['cl_court']]:
        if x == crt or not isinstance(x, str) and x[0] == crt and x[1] <= date and (not x[2] or date < x[2]):
            return True
    return False


def cl_dir(st):
    return os.path.join(ROOT, 'cl', st)


def decade(d):
    return (d or '0000')[:3] + '0'


RX_CLLINK = re.compile(r'href="/opinion/(\d+)/')
# CourtListener citation types: 1 federal, 2 state, 3 state regional, 4 specialty, 5 Supreme Court early, 6 Lexis, 7 West, 8 neutral
CITE_ORDER = {'8': 0, '2': 1, '5': 2, '1': 3, '3': 4, '4': 5, '7': 6, '6': 7}
RX_REPORTER = re.compile(r'^(\S+) (.+) (\S+)$')


# reporters that only repeat a decision printed elsewhere: advance sheets, bar journals, unofficial series
RX_SIDE = re.compile(r"Rptr|Adv\.|Weekly|O\.B\.A\.J|Law\. Abs|Slip Op|N\.Y\.S|St\. Rep|L\. ?R(?:ep)?\.|Digest|D\. Rep|Dec\.$|J\. ?C\.A\.R|Sup\. Ct\. J|Ohio Op|Discipl|Super\. Ct\. Jud")
_flat = lambda x: re.sub(r'[ .]', '', x)  # noqa: E731


def best_cite(cs, rep=(), pd='', hyphen='', alias=None, pdrx='', pdalias=''):
    """The Bluebook-preferred citation: the public-domain one ("2011 IL 110000"), else the official state reporter (of several
    of the same type, one named in the state's `rep`: "21 Mass. 1" before the nominative "4 Pick. 1"), else the regional one.
    A LEXIS or WL number is never shown (they are the vendors' own), and side reporters only when there is nothing else.
    pd: the public-domain code (pdalias: CourtListener's spelling of it; pdrx: a pattern, "IL App (1st)"); hyphen: such a code written "2013-NMSC-009"; alias: CourtListener's spelling -> the usual one."""
    out = []
    for c, typ in cs:
        m = RX_REPORTER.match(c)
        if not m or re.search(r'\bLEXIS\b|\bWL\b', c):
            continue
        v, r, p = m.groups()
        r = (alias or {}).get(r, r)
        if re.match(r'^(?:18|19|20)\d\d$', v) and typ in ('2', '8'):
            if hyphen and _flat(r) == _flat(hyphen):
                out.append(((-1, 0), f'{v}-{hyphen}-{p.zfill(3)}'))
                continue
            if pdrx and re.fullmatch(pdrx, r):
                out.append(((-1, 0), f'{v} {r} {p}'))
                continue
            if pd and _flat(r) in (_flat(pd), _flat(pdalias)):
                out.append(((-1, 0), f'{v} {pd} {p}'))
                continue
        out.append(((8 if RX_SIDE.search(r) and r not in rep else CITE_ORDER.get(typ, 9), 0 if r in rep else 1), f'{v} {r} {p}'))
    return min(out, key=lambda x: x[0])[1] if out else ''


# A few of CourtListener's records sit under the high court but were decided below it (its Pennsylvania Supreme Court holds
# some 4,700 decisions reported only in "Pa. Super."). The reporters tell: a lower court's, and none of the high court's own.
RX_LOWER = re.compile(r"\b(?:App|Super|Civ|Commw|Cir|Ch|Misc|C\.P|Co\. Ct|D\. & C)\b\.?|\bNMCA\b|\bUT App\b|\bCOA\b")


def wrong_court(cfg, cites):
    if cfg.get('anycourt'):
        return False
    low = own = False
    for c in cites:
        m = RX_REPORTER.match(c)
        r = m.group(2) if m else ''
        r = (cfg.get('alias') or {}).get(r, r)
        if r in cfg.get('rep', ()) or r in (cfg.get('pd'), cfg.get('hyphen')):
            own = True
        elif 'Unpub' not in r and 'U.S. App.' not in r and RX_LOWER.search(r):
            low = True
        elif 'LEXIS' in r:
            own = True
    return low and not own


def do_extract(sts, dumps=None, stream=False):
    """One pass over each dump for every state in `sts` (a key or a list of keys). Dockets of the courts -> their clusters
    (published) -> their citations -> their opinions. Opinion rows are spooled per state and decade, then joined to their
    cluster and written as one JSON line per decision. Reading several states at once saves a pass over the 55 GB opinions dump
    for each extra state. stream: read the dumps from CourtListener's server as they download, keeping no copy."""
    import circuit_bulk as cb
    if dumps:
        cb.RAW = dumps
    if isinstance(sts, str):
        sts = [sts]
    court_st = collections.defaultdict(list)     # a court can belong to two keys, split by date (Kentucky before and since 1976)
    for st in sts:
        for c in cl_courts(st):
            court_st[c].append(st)
    missing = [] if stream else [cb.fname(t) for t in ('dockets', 'opinion-clusters', 'citations', 'opinions') if not os.path.exists(os.path.join(cb.RAW, cb.fname(t)))]
    if missing:
        sys.exit('missing in ' + cb.RAW + ': ' + ', '.join(missing) + '\n  python scripts/circuit_bulk.py download   (citations: the clusters stage of circuit_bulk.py fetches it)')
    dk = {}
    for r in cb.records('dockets', ('id', 'court_id', 'docket_number') + DOCKET_MORE, stream):
        st = court_st.get(r.get('court_id'))
        if st:
            more = {k: r[k] for k in DOCKET_MORE if r.get(k)} if any(STATES[x].get('unpub') for x in st) else None
            dk[r['id']] = (r['court_id'], r.get('docket_number') or '', more)
    if any(STATES[st].get('unpub') for st in sts):          # the number of the case below, for appeals
        below = {v[2]['originating_court_information_id']: v[2] for v in dk.values() if v[2] and v[2].get('originating_court_information_id')}
        for r in cb.records('originating-court-information', ('id', 'docket_number'), stream):
            if r['id'] in below and r.get('docket_number'):
                below[r['id']]['below'] = r['docket_number']
    log('extract: dockets', dict(collections.Counter(v[0] for v in dk.values())))
    cl, cl_st, skipped = {}, {}, collections.Counter()
    for r in cb.records('opinion-clusters', ('id', 'docket_id', 'precedential_status', 'date_filed', 'case_name', 'case_name_short', 'case_name_full', 'judges') + CLUSTER_MORE, stream):
        d = dk.get(r.get('docket_id'))
        if d is None:
            continue
        st = next((x for x in court_st[d[0]] if takes(x, d[0], r.get('date_filed') or '')), None)
        if st is None:
            skipped[d[0] + ':other years'] += 1
            continue
        if r.get('precedential_status') != 'Published' and not STATES[st].get('unpub'):
            skipped[d[0] + ':' + (r.get('precedential_status') or '?')] += 1
            continue
        cl[r['id']] = {'id': r['id'], 'date': r.get('date_filed') or '', 'name': r.get('case_name') or r.get('case_name_short') or '',
                       'full': r.get('case_name_full') or '', 'docket': d[1], 'judges': r.get('judges') or '', 'cites': [], 'ops': [], 'to': {}}
        if STATES[st].get('unpub'):
            cl[r['id']].update(st=r.get('precedential_status') or '', dk=dict(d[2] or {}, id=r['docket_id']))
            if 't' in (r.get('blocked'), (d[2] or {}).get('blocked')):
                cl[r['id']]['hide'] = 1
            hm = re.sub(r'<[^>]+>|\s+', ' ', ' '.join(r.get(k) or '' for k in CLUSTER_MORE[1:])).strip()
            if hm:
                cl[r['id']]['hm'] = hm[:6000]
        if d[0] in STATES[st].get('sub', {}):
            cl[r['id']]['crt'] = d[0]
        cl_st[r['id']] = st
    log('extract: published clusters', dict(collections.Counter(cl_st.values())), 'left out', dict(skipped))
    for r in cb.records('citations', ('cluster_id', 'volume', 'reporter', 'page', 'type'), stream):
        c = cl.get(r.get('cluster_id'))
        if c is not None:
            c['cites'].append([f"{r.get('volume')} {r.get('reporter')} {r.get('page')}", str(r.get('type') or '')])
    for st in sts:
        os.makedirs(cl_dir(st), exist_ok=True)
    spool = {}
    n = collections.Counter()
    try:
        for r in cb.records('opinions', ('id', 'cluster_id', 'type', 'author_str', 'per_curiam', 'joined_by_str', 'download_url') + cb.TEXT_FIELDS, stream):
            c = cl.get(r.get('cluster_id'))
            if c is None:
                continue
            st = cl_st[c['id']]
            fld = next((f for f in cb.TEXT_FIELDS if (r.get(f) or '').strip()), None)
            to = collections.Counter(RX_CLLINK.findall(r.get('html_with_citations') or ''))
            o = {'id': r.get('id'), 'cluster': c['id'], 'type': r.get('type'), 'author': r.get('author_str') or '', 'per_curiam': r.get('per_curiam'),
                 'joined': r.get('joined_by_str') or '', 'url': r.get('download_url') or '', 'fmt': fld, 'text': r.get(fld) if fld else '', 'to': to}
            dec = decade(c['date'])
            if (st, dec) not in spool:
                spool[st, dec] = gzip.open(os.path.join(cl_dir(st), f'spool-{dec}.jsonl.gz'), 'wt', compresslevel=1, encoding='utf-8')
            spool[st, dec].write(json.dumps(o, ensure_ascii=False) + '\n')
            n[st] += 1
    finally:
        for f in spool.values():
            f.close()
    log('extract: opinions', dict(n))
    for st in sts:
        by_dec = collections.defaultdict(list)
        for cid, c in cl.items():
            if cl_st[cid] == st:
                by_dec[decade(c['date'])].append(c)
        for old in glob.glob(os.path.join(cl_dir(st), 'cases-*.jsonl.gz')):
            os.remove(old)
        total = empty = 0
        for dec, cs in sorted(by_dec.items()):
            sp = os.path.join(cl_dir(st), f'spool-{dec}.jsonl.gz')
            if os.path.exists(sp):
                for line in gzip.open(sp, 'rt', encoding='utf-8'):
                    o = json.loads(line)
                    c = cl[o.pop('cluster')]
                    for k, v in o.pop('to').items():
                        if k != c['id']:
                            c['to'][k] = c['to'].get(k, 0) + v
                    c['ops'].append(o)
                os.remove(sp)
            cs.sort(key=lambda c: (c['date'], int(c['id']) if c['id'].isdigit() else 0))
            out = os.path.join(cl_dir(st), f'cases-{dec}.jsonl.gz')
            with gzip.open(out + '.tmp', 'wt', compresslevel=5, encoding='utf-8') as f:
                for c in cs:
                    c['ct'] = [x[1] for x in c['cites']]             # read_cases picks the citation, so the rule can change
                    c['cites'] = [x[0] for x in c['cites']]
                    c['ops'].sort(key=lambda o: (0 if o.get('type') in bc().LEAD else 1, o.get('type') or ''))
                    f.write(json.dumps(c, ensure_ascii=False) + '\n')
                    empty += not c['ops']
                    c['ops'], c['to'] = [], {}       # the text of every state at once would not fit in memory
            os.replace(out + '.tmp', out)
            total += len(cs)
        log(f'extract done {st}: {total} decisions in {len(by_dec)} decade files, {empty} without opinion text')


def case_files(st):
    return sorted(glob.glob(os.path.join(cl_dir(st), 'cases-*.jsonl.gz')))


def read_cases(path):
    st = os.path.basename(os.path.dirname(path))
    cfg = STATES[st]
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if is_filing(st, r['id']):         # a party's brief or motion the source calls an opinion
                continue
            if not cfg.get('since', '') <= (r.get('date') or '9') < cfg.get('until', '9999'):
                continue
            if 'ct' in r:                 # extracts made before Dec 22, 2026 hold the chosen citation only
                if wrong_court(cfg, r['cites']):
                    continue
                r['cite'] = best_cite(list(zip(r['cites'], r['ct'])), cfg.get('rep', ()), cfg.get('pd', ''), cfg.get('hyphen', ''), cfg.get('alias'),
                                      cfg.get('pdrx', ''), cfg.get('pdalias', ''))
            if not (r.get('name') or '').strip():
                r['name'] = caption_name(' '.join(' '.join((o.get('text') or '')[:6000] for o in r['ops']).split())) or \
                    (f"No. {r['docket']}" if r.get('docket') else '')
            yield r


ROLE = r'(?:,?\s*(?:§\s*)?\b(?:Appell(?:ant|ee)|Petitioner|Respondent|Relator|Plaintiff|Defendant)s?\b[^A-Za-z]*)'


def caption_name(t):
    """'Fox v. Brown' from the opinion's own caption, for the 1,200 records CourtListener has no name for (long captions, mostly Texas)"""
    t = re.sub(r'<[^>]+>|_{3,}|4{8,}|\bPANEL [A-F]\b', ' ', html.unescape(t or ''))
    t = re.sub(r'\s+', ' ', t.replace('·', ' '))
    m = re.match(r'([A-Z][\w.,&\' -]{2,50} v\. [A-Z][\w.,&\' -]{2,50}?) (?:TEXAS )?(?:IN THE )?COURT OF APPEALS\b', t)      # a short title above the heading
    if m:
        return m[1]
    m = re.search(r'\bIN RE:? ([A-Z][^§]{2,90}?)(?=,? (?:Relator|Appellant|§|From |Original |ORIGINAL |MEMORANDUM|O P I N))', t[:1500], re.I)
    v = re.search(r'\b[Vv](?:\.|[Ss]\.)\s', t[:2500])
    if m and not (v and v.start() < m.start()):
        return 'In re ' + party(m[1])
    if not v or re.search(r'\battorneys? for\b', t[:600], re.I):          # Indiana's opinions open with the lawyers: "John V. Sebring"
        return ''
    a, b = t[:v.start()], t[v.end():v.end() + 400]
    # the first side starts after the docket number (Texas), or after the last court heading
    k = [x.end() for x in re.finditer(r'\b\d{1,2}-\d{2}-\d{3,5}-C[RV]\b(?:\s*(?:,|and|&)?\s*\d{1,2}-\d{2}-\d{3,5}-C[RV]\b)*|\bCOURT OF APPEALS OF INDIANA\b|(?:AUSTIN|AMARILLO|TYLER, TEXAS)\b|\bIN THE SUPREME COURT OF TEXAS\W*(?:N[Oo] ?\. ?\d\d-\d{4}\W*)?|\bN[Oo] ?\. ?\d\d-\d{4}\b[\W4═]*|\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}', a, re.I)]
    a = a[k[-1]:] if k else ''
    e = re.search(ROLE + r'|§|\bFROM (?:THE|COUNTY)\b|\bOn Appeal\b|\bAppeal from\b', b, re.I)
    a, b = party(a), party(b[:e.start()] if e else b)
    return f'{a} v. {b}' if a and b else ''


def party(s):
    """One side of a caption: the first party named, without roles, capacities or the rest of the list"""
    s = re.sub(ROLE + '.*$', '', s.strip(' .,;:-–—/·§()'), flags=re.I)
    s = re.split(r';|/|§|, (?:in (?:his|her|its|their)|individually|as (?:next|representative|guardian)|and (?:his|her)|et al|by and through|acting by|f/k/a|d/b/a|n/k/a)\b| (?:d/b/a|f/k/a|n/k/a|Acting by) ', s, flags=re.I)[0].strip(' .,')
    ps = re.split(r', (?!Inc|LLC|L\.|LP|Ltd|P\.|N\.A|Jr|Sr|II)', s)
    s = ps[0].strip(' .,')
    if len(ps) == 1 and len(s) > 60:
        s = re.split(r' and ', s)[0]
    s = re.sub(r'(?:,? (?:and|et\.? al)\b\.?| &)+$', '', s, flags=re.I).strip(' .,')
    if re.search(r'\b(?:No\.|\d{4}$)|\d-\d|[)(\]\[]|\b(?:am|pm)\b', s):
        return ''
    if not 2 < len(s) <= 90 or not re.match(r'[A-Z]', s) or re.search(r'\b(?:court|district|appeals|opinion|judge|honorable|attorney for|attorneys for)\b', s, re.I) and not re.search(r'School|Appraisal|Water|Hospital|District Attorney', s):
        return ''
    s = re.sub(r'\b(Inc|Ltd|Co|Corp|Jr|Sr|L\.P|N\.A|L\.L\.P|L\.L\.C|P\.C)$', r'\1.', s)
    if sum(c.isupper() for c in s) > 0.6 * sum(c.isalpha() for c in s):
        small = {'of', 'the', 'and', 'for', 'in', 'to', 'a', 'by', 'on'}
        s = ' '.join(w if re.fullmatch(r'(?:[A-Z]\.)+|LLC|LP|II|III|IV|N\.A\.', w) else w.lower() if i and w.lower() in small else re.sub(r"[A-Z]+", lambda m: m[0].capitalize(), w).replace("'S", "'s").replace('’S', '’s') for i, w in enumerate(s.split()))
    return s


def load_cases(st, text=False):
    """Every extracted decision of the state's high court, oldest first (opinion text dropped unless asked for)."""
    out = []
    for p in case_files(st):
        for r in read_cases(p):
            if not text:
                r['ops'] = [{k: v for k, v in o.items() if k != 'text'} for o in r['ops']]
            out.append(r)
    out.sort(key=lambda r: (r.get('date') or '', r['id']))
    return out


def op_text(r):
    return bc().clean_text('\n'.join(o.get('text') or '' for o in r['ops']))


# ---------------------------------------------------------------- the constitutional filter

_BC = {}


def bc():
    """build_circuits (the federal filter, Supreme Court cite matching); imported late."""
    if 'm' not in _BC:
        import build_circuits
        _BC['m'] = build_circuits
    return _BC['m']


# The state's own constitution. Strong: a named reference to it. The federal tallies (U.S. Constitution, its clauses, the
# weak "unconstitutional" / "constitutional question" words) come from build_circuits.analyze.
def const_rx(st):
    """Named references to a state's constitution, from its STATES entry: "Mass. Const.", "N.H. CONST.", "Massachusetts
    Constitution", "Constitution of the Commonwealth of Massachusetts", "constitution of this Commonwealth", "State Constitution",
    "1902 Constitution", "Constitution of 1902", "Const. 1970"."""
    cfg = STATES[st]
    if cfg.get('nocon'):
        return re.compile(r'(?!)')
    bb = cfg.get('cbb') or cfg['bb']
    ab = '|'.join(r'\.? ?'.join(re.escape(x.strip()) for x in b.rstrip('.').split('.')) for b in dict.fromkeys((bb, bb.upper())))
    ab = rf'(?:{ab})\.?'
    nm = re.escape(cfg['name'])
    pol = 'State|' + cfg['polity'] if cfg.get('polity') else 'State'
    yr = '|'.join(cfg['years'])
    return re.compile(
        rf"\b{ab} ?(?:Const|CONST)(?:itution|ITUTION|\.)?(?![a-z])"
        rf"|\b{nm}(?:'s)? [Cc]onstitution\b"
        rf"|\b[Cc]onstitution of (?:the (?:{pol}) of )?{nm}\b"
        rf"|\b[Cc]onstitution of (?:this|the|our) (?:{pol})\b"
        rf"|\b(?:{pol}) [Cc]onstitution\b"
        rf"|\b(?:{yr}) [Cc]onstitution\b|\b[Cc]onstitution of (?:{yr})\b"
        rf"|\bConst\. (?:of )?(?:{yr})\b"
        + ''.join('|' + x for x in cfg.get('named', ())))


# Illinois keeps the pilot's hand-written list (PR #50; rules 3), which const_rx reproduces in substance.
RX_STCONST = {
    'il': re.compile(
        r"\bIll(?:inois|\.)? ?Const(?:itution|\.)?(?![a-z])"
        r"|\b[Cc]onstitution of (?:the State of )?Illinois\b"
        r"|\b[Cc]onstitution of (?:this|the) [Ss]tate\b"
        r"|\b[Ss]tate [Cc]onstitution\b"
        r"|\b(?:18(?:18|48|70)|1970) [Cc]onstitution\b"
        r"|\b[Cc]onstitution of 18(?:18|48|70)\b|\b[Cc]onstitution of 1970\b"
        r"|\bConst\. (?:of )?(?:18(?:18|48|70)|1970)\b"),
}
STATES['ma']['named'] = [r"\bDeclaration of Rights\b", r"\b[Aa]mendments to the (?:Massachusetts |State )?[Cc]onstitution\b"]
STATES['nh']['named'] = [r"\bNew Hampshire Bill of Rights\b"]
STATES['va']['named'] = [r"\bVirginia (?:Bill|Declaration) of Rights\b"]
STATES['de']['named'] = [r"\bDelaware Declaration of Rights\b"]
STATES.update(state_court_settings.appeals(STATES))       # after the states' own `named` lists
STPROV_MORE = state_court_settings.PROV
for _st in STATES:
    RX_STCONST.setdefault(_st, RX_STCONST.get(STATES[_st].get('base')) or const_rx(_st))


def to_roman(n):
    n, r = int(n), ''
    for v, s in ((1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while n >= v:
            r, n = r + s, n - v
    return r


def _num(x):
    """'IV' / '4' -> 4; 'First' -> 1."""
    x = x.strip().rstrip('.')
    w = {'first': 1, 'second': 2, 'third': 3}.get(x.lower())
    if w:
        return w
    return bc().roman(x.upper()) if re.match(r'^[IVXLivxl]+$', x) else int(x)


_ART = r"(?:[Aa]rt(?:icle|s?\.)?|ART(?:ICLE|\.)?)"
_SEC = r"(?:§|[Ss]ec(?:tion|s?\.)?|SEC(?:TION|\.)?)"
_PAR = r"(?:¶|[Pp]ar(?:agraph|a?\.)|PAR(?:AGRAPH|A?\.)|[Pp]ars?\.)"
_N = r"([IVX]{1,6}|\d{1,3})(?![A-Za-z0-9])"
# Constitutions not numbered by article and section: the provision forms their courts use, with a label in the state's citation
# form (the site prints "<bb> Const. <label>"). Each match also counts as a named reference: these forms are not federal ones.
STPROV = {
    'ma': [   # Declaration of Rights (pt. 1), Frame of Government (pt. 2), Articles of Amendment
        (re.compile(rf"\b{_ART} ?(\d{{1,3}}),? (?:of|in) (?:the )?(?:Massachusetts |Commonwealth's )?Declaration of Rights"), lambda m: f"pt. 1, art. {m.group(1)}"),
        (re.compile(rf"\bDeclaration of Rights,? {_ART} ?(\d{{1,3}})\b"), lambda m: f"pt. 1, art. {m.group(1)}"),
        (re.compile(rf"\b(?:[Pp]art|pt\.|PT\.) ?(?:(?:the )?[Ff]irst|I|1),? {_ART} ?(\d{{1,3}})\b"), lambda m: f"pt. 1, art. {m.group(1)}"),
        (re.compile(rf"\b(?:[Pp]art|pt\.|PT\.) ?(?:(?:the )?[Ss]econd|II|2),? (?:[Cc]h(?:apter|\.)|c\.) ?{_N},? {_SEC} ?{_N},? {_ART} ?{_N}"),
         lambda m: f"pt. 2, c. {_num(m.group(1))}, § {_num(m.group(2))}, art. {_num(m.group(3))}"),
        (re.compile(rf"\b{_ART} ?(\d{{1,3}}) of (?:the )?(?:[Aa]rticles of )?[Aa]mendments?\b"), lambda m: f"amend. art. {m.group(1)}"),
        (re.compile(rf"\b(?:[Aa]mend(?:ments?|s?\.)|AMEND\.),? {_ART} ?(\d{{1,3}})\b"), lambda m: f"amend. art. {m.group(1)}"),
    ],
    'nh': [   # Part I (Bill of Rights), Part II (Form of Government); articles like 2-a
        (re.compile(rf"\b(?:[Pp]art|PART|pt\.|PT\.) ?(I|II|1|2|[Ff]irst|[Ss]econd),? {_ART} ?(\d{{1,3}}(?:-[a-z])?)\b"),
         lambda m: f"pt. {to_roman(_num(m.group(1)))}, art. {m.group(2)}"),
    ],
    'vt': [   # Chapter I (Declaration of Rights) articles, Chapter II (Plan of Government) sections
        (re.compile(rf"\b(?:[Cc]hapter|CHAPTER|[Cc]h\.|CH\.) ?(I|II|1|2),? {_ART} ?(\d{{1,3}})\b"), lambda m: f"ch. {to_roman(_num(m.group(1)))}, art. {m.group(2)}"),
        (re.compile(rf"\b(?:[Cc]hapter|CHAPTER|[Cc]h\.|CH\.) ?(II|2),? {_SEC} ?(\d{{1,3}})\b"), lambda m: f"ch. II, § {m.group(2)}"),
    ],
    'nj': [   # article, (section,) paragraph: "art. I, ¶ 7", "Article VI, Section 2, Paragraph 3"
        (re.compile(rf"\b{_ART} ?{_N},? (?:{_SEC} ?(\d{{1,2}}),? )?{_PAR} ?(\d{{1,3}})\b"),
         lambda m: f"art. {to_roman(_num(m.group(1)))}, " + (f"§ {m.group(2)}, " if m.group(2) else '') + f"¶ {m.group(3)}"),
    ],
    'ga': [   # article, section, paragraph, all in Roman numerals: "Art. I, Sec. I, Par. XIII"
        (re.compile(rf"\b{_ART} ?{_N},? {_SEC} ?{_N},? {_PAR} ?{_N}"),
         lambda m: f"art. {to_roman(_num(m.group(1)))}, § {to_roman(_num(m.group(2)))}, ¶ {to_roman(_num(m.group(3)))}"),
    ],
}
STPROV.update(STPROV_MORE)
for _st, _cfg in STATES.items():
    if _cfg.get('base') in STPROV:
        STPROV[_st] = STPROV[_cfg['base']]
RX_ROM = re.compile(r"^[IVXL]+$")
# a section number with its suffix: 8.1, 3-b, 22a (Texas, California, Missouri)
_SFX = r"(\d{1,3}(?:\.\d{1,2}(?!\d))?(?:-[A-Za-z](?![A-Za-z])|[A-Ea-e](?![A-Za-z]))?)(?!\d)"

# "art. I, sec. 2" / "article II, section 6" / "Art. 4, § 22" within 90 characters after a reference to the state constitution
RX_STPROV = re.compile(rf"\bart(?:icle|s?\.)?,? ?([IVX]{{1,6}}|\d{{1,2}})\b,? (?:of the [^,.;]{{0,40}}?,? )?(?:§|sec(?:tion|s?\.)?) ?{_SFX}", re.I)
# the older form: "section 2 of article 2 of the constitution"; Ohio's and West Virginia's "Section 14, Article I"
RX_STPROV2 = re.compile(rf"(?<![\w§])(?:sec(?:tion|\.)?|§) ?{_SFX},? (?:of )?art(?:icle|\.)? ?([IVX]{{1,6}}|\d{{1,2}})\b", re.I)
_RX_YEAR = {}


def rx_year(st):
    if st not in _RX_YEAR:
        _RX_YEAR[st] = re.compile(r"\b(" + ('|'.join(STATES[st]['years']) or '(?!)') + r")\b")
    return _RX_YEAR[st]
# a provision cited to an unnamed "constitution" ("section 2 of article 2 of the constitution", "article IV, section 13, of our constitution")
RX_STCITE = re.compile(r"\b(?:sec(?:tion|\.)? ?\d{1,3} of art(?:icle|\.)? ?(?:[IVX]{1,5}|\d{1,2})|art(?:icle|\.)? ?(?:[IVX]{1,5}|\d{1,2}),? (?:§|sec(?:tion|\.)?) ?\d{1,3}),? of (?:the |our |this |said )?(?:[Ss]tate |present |new |old )?[Cc]onstitution\b")
# weak signals the federal list lacks in older state opinions (lowercase "the constitution", "constitutional guaranty")
RX_STWEAK = re.compile(r"\b(?:the|our) constitution\b(?! of the United States)|\bconstitutional (?:guarant(?:y|ies|ee|ees)|provisions?|requirements?|prohibitions?|mandates?|objections?|grounds?)\b|\b(?:in|is) (?:violation|contravention) of the constitution")
# the court sending a case on because it holds no constitutional question (Illinois's direct-appeal rule)
RX_STNEG = re.compile(r"\bno (?:fairly debatable )?constitutional question (?:is |was |being |has been )?(?:involved|presented|raised)|there being no constitutional question|does not (?:involve|present) a (?:fairly debatable )?constitutional question", re.I)


# "art. I, § 8, of the Constitution of the United States", "the Federal Constitution, art. I, § 8": a provision with a federal
# constitution named right beside it belongs to that one, not the state's, unless the state reference itself sits between them
RX_FEDCONST = re.compile(r"\b(?:Constitution of the United States|United States Constitution|U\.\s?S\.\s?Const\.?|Federal Constitution|"
                         r"federal constitution|Constitution of the U\.\s?S\.)", re.I)


# "We have jurisdiction pursuant to Ariz. Const. art. 6, § 5(3)", "Judge X was designated to sit under art. 6, § 3": a formal
# recital, not a constitutional question. Arizona's and Florida's courts open most opinions with one.
RX_RECITAL = re.compile(r"\b(?:jurisdiction(?:al)?|designated|assigned|sitting|authorized to sit|recus\w+|matter of right|retire(?:d|ment)|did not participate)\b", re.I)
RX_NEWSENT = re.compile(r"\.[”\"’)]? +(?=(?!See\b|Under\b|Pursuant\b|Article\b|Section\b)[A-Z][a-z]+ [a-z])")


def recital(t, a, b):
    before = RX_NEWSENT.split(t[max(0, a - 130):a])[-1]
    return bool(RX_RECITAL.search(before) or re.match(r"[^.;]{0,40}(?:gives|grants|vests|confers)[^.;]{0,25} jurisdiction", t[b:b + 90]))


_ARTS, _SERIES = {}, {}


def known_article(st, art):
    """Does the state's current constitution have this article? (data/state-const/reader-keys.json; True when not known.)"""
    if not _ARTS:
        p = 'data/state-const/reader-keys.json'
        d = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
        for k, v in d.items():
            _ARTS[k] = {x.split('-')[0] for x in v}
            if k in state_court_settings.SERIES:
                _SERIES[k] = {s: bc().roman(r) for r, _, s in (x.partition('-') for x in v) if s and RX_ROM.match(r)}
        _ARTS[''] = {}
    a = _ARTS.get(STATES[st].get('base', st))
    return not a or not str(art).isdigit() or to_roman(art) in a


def series_article(st, sec):
    """The article number that holds a section of the current constitution (states in SERIES), or None."""
    known_article(st, 1)
    return _SERIES.get(STATES[st].get('base', st), {}).get(sec)


class _Shift:
    """A match's position inside a window that starts at `by`."""
    def __init__(self, m, by):
        self.a, self.b = m.start() - by, m.end() - by

    def start(self):
        return self.a

    def end(self):
        return self.b


RX_OFTHE = re.compile(r"(?: ?\(\w{1,3}\))*,? (?:of|to|in|under) (?:the |our |this )?(?:state |present |current )?$", re.I)


def federal_prov(win, pm, own):
    """Is the provision pm cited to the U.S. Constitution, named within 40 characters in the same clause? Not when a reference
    to the state's constitution (a span in `own`) stands between them, or takes the provision itself: "the United States
    Constitution and Article I, § 6 of the Delaware Constitution"."""
    if any(0 <= s - pm.end() <= 30 and RX_OFTHE.match(win[pm.end():s]) for s, _ in own):
        return False
    for f in RX_FEDCONST.finditer(win):
        after = f.start() >= pm.end()
        a, b = (pm.end(), f.start()) if after else (f.end(), pm.start())
        # "§ 8, cl. 3, of the Constitution of the United States", but not "§ 7. Compare U.S. Const."
        if after and not re.search(r'(?:\b(?:of|to|in|under) (?:the |our )?|^[, (]*)$', win[a:b]):
            continue
        if 0 <= b - a <= 40 and ';' not in win[a:b] and not any(a <= s < b for s, _ in own):
            return True
    return False


# scanned Roman numerals in Georgia's three-part cites: "Par. Ill" is Par. III (same length, so positions hold)
RX_OCR = re.compile(r"(?<=\b(?:Art|Sec|Par|art|sec|par)\. )[IVXl1]*[IVX][IVXl1]*\b|(?<=\bpara\. )[IVXl1]*[IVX][IVXl1]*\b|(?<=[§¶] )[IVXl1]*[IVX][IVXl1]*\b")


def fix_numerals(text):
    return RX_OCR.sub(lambda m: re.sub('[l1]', 'I', m.group(0)), text)


def era(st, year):
    """The state's constitution in force when the decision came down, if it was not the current one: '1875' for a Missouri
    decision of 1914, '' for one decided after the current constitution's first year. An unnamed "Constitution, art. 4,
    § 28" is that one."""
    cfg = STATES[st]
    cur = cfg.get('same') or cfg.get('current')
    if not year or not cur or int(year) > int(cur):
        return ''
    old = [y for y in cfg['years'] if y < cur and int(y) < int(year)]
    return max(old) if old else ''


def st_analyze(st, t, year=None):
    """State-constitution tally: named references (and provisions cited to an unnamed "constitution"), the articles and
    sections they cite ('1970 1.2' = 1970 constitution, art. I, sec. 2; or a label such as 'pt. 1, art. 12' where the state's
    constitution is not numbered by article and section), extra weak signals, and the no-constitutional-question transfer
    language. The year of an old constitution is kept; the current one's is left off (except Illinois: "Ill. Const. 1970")."""
    cfg = STATES[st]
    cur = cfg.get('current')
    now = (cur, cfg.get('same'))      # 'same': an older constitution whose sections keep their numbers in the current one
    ry = rx_year(st)
    if cfg.get('base', st) == 'ga':
        t = fix_numerals(t)
    n = 0
    prov = collections.Counter()
    old = era(st, year)

    def pre(lo, hi):
        y = ry.search(t, max(0, lo), hi)
        return y.group(1) + ' ' if y and y.group(1) not in now else ''
    # the state's own provision forms first; their text is blanked so the article-and-section search doesn't count it again
    spans = []
    for rx, fmt in STPROV.get(st, ()):
        for m in rx.finditer(t):
            if any(a < m.end() and m.start() < b for a, b in spans):
                continue
            label = fmt(m)
            if label is None:             # the general search below reads it
                continue
            spans.append((m.start(), m.end()))
            if recital(t, m.start(), m.end()):
                continue
            n += 1
            ys = [(max(y.start() - m.end(), m.start() - y.end(), 0), y.group(1)) for y in ry.finditer(t, max(0, m.start() - 60), m.end() + 30)]
            y = min(ys)[1] if ys else cur
            prov[(y + ' ' if y and y not in now else '') + label] += 1
    if spans:
        tl = list(t)
        for a, b in spans:
            tl[a:b] = ' ' * (b - a)
        t2 = ''.join(tl)
    else:
        t2 = t
    hits = [m for m in RX_STCONST[st].finditer(t2)] + [m for m in RX_STCITE.finditer(t2)]
    formal = [m for m in hits if recital(t2, m.start(), m.end())]
    n -= len(formal)
    n += len(hits)
    own = [m.span() for m in hits]
    for rx, ia, isec in ((RX_STPROV, 1, 2), (RX_STPROV2, 2, 1)):
        for pm in rx.finditer(t2) if hits else ():
            # the nearest reference to the state's constitution, at most 90 characters away, says which constitution it is
            def gap(h):
                return pm.start() - h.end() if h.end() <= pm.start() else h.start() - pm.end() if h.start() >= pm.end() else 0

            def far(h):                      # a new citation in a string ("Const 1908, art 2, § 10; Const 1963, art 1, § 11") is farther
                x, y = min(h.end(), pm.end()), max(h.start(), pm.start())
                return gap(h) + (60 if x < y and ';' in t2[x:y] else 0)
            h = min(hits, key=far)
            if gap(h) > 90 or federal_prov(t2[max(0, pm.start() - 200):pm.end() + 200], _Shift(pm, max(0, pm.start() - 200)),
                                           [(a - max(0, pm.start() - 200), b) for a, b in own]):
                continue
            if h in formal or recital(t2, pm.start(), pm.end()):
                continue
            a = pm.group(ia).upper()
            a = str(bc().roman(a)) if RX_ROM.match(a) else a
            if not old and not known_article(st, a) and not pre(h.start(), h.end() + 20):
                continue
            prov[f"{pre(h.start(), h.end() + 20)}{a}.{pm.group(isec)}"] += 1
    for p in [p for p in prov if re.search(r'(?:^|\d{4} )§ ', p)]:      # "§ 14" is the "art. 3, § 14" named elsewhere in the opinion
        full = next((q for q in prov if q.endswith('.' + p.split('§ ')[1]) and q[:5].strip().isdigit() == p[:5].strip().isdigit()), None)
        if full:
            prov[full] += prov.pop(p)
    if old:
        for p in [p for p in prov if not re.match(r'\d{4} ', p)]:
            prov[f'{old} {p}'] += prov.pop(p)
    if cfg.get('base', st) in state_court_settings.SERIES:
        for p in [p for p in prov if p.startswith('§ ') and series_article(st, p[2:])]:
            prov[f'{series_article(st, p[2:])}.{p[2:]}'] += prov.pop(p)
    for p in state_court_settings.JURIS.get(cfg.get('base', st), ()):
        if 0 < prov[p] < 3:
            n = max(0, n - prov[p])
        if prov[p] < 3:
            del prov[p]
    weak = len(RX_STWEAK.findall(t))
    neg = bool(RX_STNEG.search(t))
    return n, prov, weak, neg


def flag_case(st, r):
    """[constitutional 0/1, score, U.S. clause ids, site Supreme Court ids, state-constitution provisions, state refs, federal 0/1]
    Federal: build_circuits' rule as for the courts of appeals. State: a named reference to the state constitution plus enough
    other signals (score >= 2), or many weak signals (state opinions often say only "unconstitutional" and "the constitution").
    A decision that says it holds no constitutional question is kept only on strong evidence."""
    B = bc()
    t = op_text(r)
    a = B.analyze(t)
    fed = B.finalize(a)
    n_st, prov, w_st, neg = st_analyze(st, t, (r.get('date') or '')[:4])
    weak = min(a['w'] + 0.5 * w_st, 2.5)
    st_score = round(n_st + weak, 1)
    yes = fed[0] or (n_st >= 1 and st_score >= B.THRESH) or weak >= 2.5
    if neg and n_st + a['s'] < 3:
        yes = False
    score = round(max(fed[1], st_score), 1)
    return [1 if yes else 0, score, fed[2], fed[3][:25], [k for k, _ in prov.most_common(8)], n_st, 1 if fed[0] and yes else 0]


def flag_worker(args):
    st, path = args
    out = {}
    for r in read_cases(path):
        out[str(r['id'])] = flag_case(st, r)
    return out


def do_flag(st, workers=4):
    from multiprocessing import Pool
    paths = case_files(st)
    flags = {}
    bc().load_sc()
    with Pool(workers) as p:
        for d in p.imap_unordered(flag_worker, [(st, x) for x in paths]):
            flags.update(d)
    out = os.path.join(ROOT, st, 'flags.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(os.path.join(ROOT, st, 'twins.json')):        # which records are compared depends on the flags
        os.remove(os.path.join(ROOT, st, 'twins.json'))
    json.dump({'rules': RULES, 'c': flags}, open(out, 'w', encoding='utf-8'), separators=(',', ':'))
    n = len(flags)
    nc = sum(1 for v in flags.values() if v[0])
    nf = sum(1 for v in flags.values() if v[6])
    log(f'flag: {n} decisions, {nc} constitutional ({nf} pass the federal filter; {nc - nf} on state-constitution or general constitutional signals only)')


def load_flags(st):
    p = os.path.join(ROOT, st, 'flags.json')
    return json.load(open(p, encoding='utf-8'))['c'] if os.path.exists(p) else {}


def do_sample(st, n, seed=1):
    """Hand-check file: n flagged and n/2 unflagged-but-close decisions, with the passages that triggered the filter."""
    B = bc()
    flags = load_flags(st)
    rnd = random.Random(seed)
    yes = [i for i, v in flags.items() if v[0]]
    near = [i for i, v in flags.items() if not v[0] and v[1] >= 1.0]
    pick = [('flagged', i) for i in rnd.sample(yes, min(n, len(yes)))] + [('not flagged, score >= 1', i) for i in rnd.sample(near, min(n // 2, len(near)))]
    want = {i for _, i in pick}
    cases = {str(r['id']): r for p in case_files(st) for r in read_cases(p) if str(r['id']) in want}
    lines = [f'# {STATES[st]["court"]}: constitutional filter sample (rules {RULES}, seed {seed})', '',
             'Mark each Y (turns on a constitutional question) or N. Flagged entries should be mostly Y; the others mostly N.', '']
    for lab, i in pick:
        r, v = cases[i], flags[i]
        t = op_text(r)
        snips = B.analyze(t, snip=True).get('snips', [])
        for m in list(RX_STCONST[st].finditer(t))[:2]:
            snips.append(t[max(0, m.start() - 100):m.end() + 100])
        lines += [f'## [{lab}] {r["name"]}, {r["cite"]} ({r["date"]})  score {v[1]}, U.S. {v[2][:4]}, state {v[4][:4]}', '']
        lines += ['> ' + s.replace('\n', ' ') for s in snips[:4]] + ['', '- [ ] Y  - [ ] N', '']
    p = os.path.join(ROOT, st, 'flag_sample.md')
    atomic_write(p, '\n'.join(lines))
    log('sample:', len(pick), '->', p)


# ---------------------------------------------------------------- reader shards

RX_FEDCTX = re.compile(r"United States|U\. ?S\.|[Ff]ederal")


def state_links(paras):
    """The site's linker reads "Art. II, § 2" as the U.S. Constitution; in a state opinion that is usually the state's own.
    Article links ('k' to a1..a7 units) are kept only when the sentence around them names the federal constitution."""
    for p in paras:
        keep = []
        for c in p[4]:
            if c[2] == 'k' and re.match(r'^a\d', str(c[3])):
                ctx = p[0][max(0, c[0] - 160):c[1] + 60]
                if not RX_FEDCTX.search(ctx):
                    continue
            keep.append(c)
        p[4] = keep


def shard_path(st, year, cid):
    return os.path.join(ROOT, 'shards', st, str(year), f'{cid}.js')


def do_shards(st, force=False):
    """Reader shards with build_circuits' CourtListener opinion parser; the lead opinion's author goes to meta.json for the index."""
    B = bc()
    lk = B.get_linker()
    cases, flags, _ = merge_twins(load_cases(st), load_flags(st), st)        # one file per decision the index lists, under its id there
    want = {str(r.get('text_from') or r['id']): r for r in cases if (flags.get(str(r['id'])) or [0])[0]}
    del cases
    meta_p = os.path.join(ROOT, st, 'meta.json')
    meta = json.load(open(meta_p, encoding='utf-8')) if os.path.exists(meta_p) else {}
    n = nbytes = skipped = 0
    for path in case_files(st):
        for r in read_cases(path):
            kept = want.get(str(r['id']))
            if not kept:
                continue
            cid = str(kept['id'])
            r['cite'] = kept.get('cite') or ''
            year = (kept.get('date') or '0000')[:4]
            out = shard_path(st, year, cid)
            if os.path.exists(out) and cid in meta and not force:
                continue
            parsed = []
            for o in r['ops']:
                try:
                    x = B.parse_opinion(o, lk, int(year) or None)
                except Exception as e:          # one malformed opinion must not stop the run
                    log('parse error', cid, o.get('id'), repr(e)[:120])
                    continue
                if x and x['p']:
                    parsed.append(x)
            if sum(len(q[0]) for x in parsed for q in x['p']) < 150:        # New York's memorandum decisions run to one paragraph
                skipped += 1
                continue
            parsed[0] = dict(parsed[0], p=B.compact_caption(parsed[0]['p']))
            for x in parsed:
                state_links(x['p'])
                for f in x.get('fn') or []:
                    state_links(f[1])
            key = f's/{st}/{cid}'
            m = re.match(r'^\d+ [A-Za-z. 0-9]+? (\d+)$', r.get('cite') or '')
            d = {'v': 1, 'cite': r.get('cite') or '', 'first': m.group(1) if m else None, 'src': SRC, 'ops': parsed}
            __import__('opinion_cleanup').clean_doc(d, 'circuit')
            s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(key) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
            atomic_write(out, s)
            head = ' '.join(p[0] for p in parsed[0]['p'][:12])[:3000]
            meta[cid] = {'a': author_of(r, head, STATES[st])}
            n += 1
            nbytes += len(s.encode('utf-8'))
    os.makedirs(os.path.dirname(meta_p), exist_ok=True)
    atomic_write(meta_p, json.dumps(meta, ensure_ascii=False, separators=(',', ':')))
    log(f'shards: {n} written, {nbytes / 1e6:.1f} MB; {skipped} flagged decisions without usable opinion text')


def do_upload():
    import subprocess
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r2_opinions_sync.py'), 'state'], check=True)


# ---------------------------------------------------------------- site index

def short_name(n):
    n = re.sub(r'\s+', ' ', n or '').strip()
    return n if len(n) <= 140 else n[:137].rstrip(' ,') + '…'


RX_AUTHOR = re.compile(r"\b(Justice|Judge|Commissioner)[;,]?\s+\"?([A-Z][A-Za-z'’\-]+)", re.I)
RX_AUTHOR2 = re.compile(r"^([A-Z][A-Za-z'’\-]+),\s+(C\.\s*)?(?:J\.|Justice|Judge)")
RX_CHIEF = re.compile(r"\bCh\w{1,3}\s+(?:Justice|Judge)\b|\bC\.\s*J\.", re.I)


def bench_title(cfg, date):
    """'Judge' or 'Justice': what the court's members were called on the date."""
    b = cfg.get('bench', 'Justice')
    return b if isinstance(b, str) else b[0] if (date or '') < b[1] else 'Justice'


def author_label(a, title='Justice'):
    """'Justice Name' / 'Chief Justice Name' / 'Per curiam' from a caption or author string ("MR. CHIEF JUSTICE CLARK",
    "Justice Thomas", "Carter, J.", OCR'd "Mr. Chiee Justice X"); '' when none is found. title: 'Judge' for a court of judges."""
    a = re.sub(r'\s+', ' ', a or '').strip()
    if re.search(r'per curiam', a, re.I):
        return 'Per curiam'
    m = RX_AUTHOR.search(a)
    if m and m.group(2).lower() not in ('delivered', 'justice', 'judge', 'chief', 'and', 'of', 'the'):
        role, name = m.group(1).title(), m.group(2)
    else:
        m = RX_AUTHOR2.match(a)
        if not m:
            return ''
        role, name = 'Justice', m.group(1)
    if name.isupper() or name.islower():
        name = name.title()
    if role != 'Commissioner':
        role = ('Chief ' if RX_CHIEF.search(a[:m.end()]) else '') + title
    return f'{role} {name}'


RX_DELIVERED = re.compile(r"((?:MR\.?|Mr\.?)? ?(?:CHIEF |Chief )?(?:JUSTICE|Justice|JUDGE|Judge) [A-Z][A-Za-z'’\-]+)(?:,)? (?:delivered|announced|filed)", re.I)


def author_of(r, text_head='', cfg=None):
    """The lead opinion's author: CourtListener's author field, else the 'JUSTICE X delivered the opinion' line of the text."""
    title = bench_title(cfg or {}, r.get('date'))
    for o in r['ops']:
        if o.get('type') not in bc().LEAD and o.get('type') != '025plurality':
            continue
        if str(o.get('per_curiam')).lower() in ('t', 'true', '1'):
            return 'Per curiam'
        a = author_label(o.get('author'), title)
        if a:
            return a
        break
    m = RX_DELIVERED.search(text_head or '')
    return author_label(m.group(1), title) if m else ''


def _name_key(n):
    return re.sub(r'[^a-z0-9]', '', (n or '').lower())


def same_texts(st, cases, flags, paths=None, num=None):
    """{id: kept id} for records the names and numbers alone don't settle: a slip copy and the reporter's under other names ("Orian Lee
    Scott v. State", "Scott v. State"), and appeals decided together, each filed under its own number. They share the day and also the
    docket number, a citation or the name, one of them is on the site, and their texts match (find_circuit_doubles.one_decision). paths, num: other files to read the texts from,
    another way to read a record's docket numbers (district_courts.py)."""
    from find_circuit_doubles import one_decision, same_name, words
    p = os.path.join(ROOT, st, 'twins.json')
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    by, meta = collections.defaultdict(list), {str(r['id']): r for r in cases}
    num = num or (lambda r: {x for x in (re.sub(r'\D', '', d) for d in re.split(r'[,|;&]| and ', r.get('docket') or '')) if len(x) >= 5})
    for i, r in meta.items():
        d = r.get('date') or ''
        if len(d) == 10:
            for k in {('n', _name_key(r.get('name')))} | {('d', x) for x in num(r)} | {('c', c) for c in r.get('cites') or []}:
                if k[1]:
                    by[d, k].append(i)
    on = lambda i: bool((flags.get(i) or [0])[0])  # noqa: E731
    pairs = set()
    for L in by.values():
        if len(L) < 40:
            pairs |= {tuple(sorted((a, b))) for n, a in enumerate(L) for b in L[n + 1:] if a != b and (on(a) or on(b))}
    need, text = {i for q in pairs for i in q}, {}
    for path in (paths or case_files(st)) if need else ():
        for r in read_cases(path):
            if str(r['id']) in need:
                w = words(op_text(r))
                text[str(r['id'])] = (len(w), array.array('q', {hash(tuple(w[k:k + 5])) for k in range(len(w) - 4)}))
    root = {}

    @functools.lru_cache(200)
    def runs(i):
        return set(text[i][1])

    def top(i):
        while root.get(i, i) != i:
            i = root[i]
        return i
    for a, b in sorted(pairs):
        m, n = (text.get(i, (0,))[0] for i in (a, b))
        if min(m, n) < 5:
            continue
        x, y = runs(a), runs(b)
        s = len(x & y)
        ra, rb = meta[a], meta[b]
        tied = bool(num(ra) & num(rb) or set(ra.get('cites') or []) & set(rb.get('cites') or []))
        named = same_name(ra.get('name'), rb.get('name'))
        if one_decision(True, named, s / len(x), s / len(y), m, n, tied) and (named or min(m, n) >= 100):
            root.setdefault(a, a), root.setdefault(b, b)
            root[top(a)] = top(b)
    sets = collections.defaultdict(list)
    for i in root:
        sets[top(i)].append(i)
    twin, own = {}, STATES[st].get('rep') or ()
    for L in sets.values():
        L.sort(key=lambda i: (not meta[i].get('cite'), not any(q in meta[i].get('cite', '') for q in own), -len(meta[i].get('ops') or []), -text[i][0], i))
        twin.update({i: L[0] for i in L[1:]})
    os.makedirs(os.path.dirname(p), exist_ok=True)
    atomic_write(p, json.dumps(twin))
    log(f'{st}: {len(pairs)} pairs compared by text, {len(twin)} second copies')
    return twin


def merge_twins(cases, flags, st='', **how):
    """CourtListener sometimes holds one decision twice: a Harvard (CAP) record and one from the court's own site
    ("90263" and "90263 Rel"), or the same reporter page in two scans. Two records are one decision when they share the
    date and the full case name and also a reporter citation or a docket number, or when one has no citation and no
    docket number disagrees. The record
    with a citation (then more opinion text) is kept; the other's citation links and constitutional flag move to it, and
    then its opinions too (`text_from`)."""
    groups = collections.defaultdict(list)
    for r in cases:
        groups[(r.get('date') or '', _name_key(r.get('name')))].append(r)
    twin = {}
    for (d, nk), rs in groups.items():
        if len(rs) < 2 or not d or not nk:
            continue
        rs = sorted(rs, key=lambda r: (0 if r.get('cite') else 1, -len(r.get('ops') or []),
                                       int(r['id']) if str(r['id']).isdigit() else 0))
        kept = []
        for r in rs:
            dk = re.sub(r'\D', '', r.get('docket') or '')
            for k in kept:
                kdk = re.sub(r'\D', '', k.get('docket') or '')
                # the same docket: equal digits, or one is the other with a prefix ("1220536" / "220536"); a record
                # with no citation joins only when the dockets don't disagree ("No. 285, 2024" and "327, 2024" are two cases)
                same_dk = bool(dk and kdk and (dk == kdk or (min(len(dk), len(kdk)) >= 5 and (dk.endswith(kdk) or kdk.endswith(dk)))))
                if (set(r.get('cites') or []) & set(k.get('cites') or [])) or same_dk or (not r.get('cites') and not (dk and kdk)):
                    twin[str(r['id'])] = str(k['id'])
                    break
            else:
                kept.append(r)
    if st:
        for i, k in same_texts(st, cases, flags, **how).items():
            if twin.setdefault(i, k) != k:        # i already joined to another record: k is that decision too
                twin.setdefault(k, twin[i])
        for i in list(twin):                  # chains and loops of the two passes: everything points to one kept record
            k, seen = twin[i], {i}
            while k in twin and k not in seen:
                seen.add(k)
                k = twin[k]
            if k in seen:
                k = min(seen, key=lambda x: (not next((r.get('cite') for r in cases if str(r['id']) == x), ''), x))
            twin[i] = k
        twin = {i: k for i, k in twin.items() if i != k}
    if not twin:
        return cases, flags, {}
    byid = {str(r['id']): r for r in cases}
    for t, k in twin.items():
        a, b = byid[k], byid[t]
        if not (a.get('name') or '').strip():
            a['name'] = b.get('name') or ''
        elif re.fullmatch(r'In Re [A-Z][A-Za-z]{1,4}', a['name']) and re.search(r'[A-Z]\. [A-Z]\.', b.get('name') or ''):     # "In Re Zk" is Z. K.
            a['name'] = b['name']
        if not a.get('docket') or re.sub(r'\D', '', b.get('docket') or '') not in re.sub(r'[^\d,|;]', '', a['docket']) and a.get('name') and b.get('docket') and len(a['docket']) < 30:
            a['docket'] = ' | '.join(x for x in (a.get('docket'), b.get('docket')) if x)
        if not a.get('cite') and b.get('cite'):
            a['cite'] = b['cite']
        to = a.setdefault('to', {})
        for x, c in (byid[t].get('to') or {}).items():
            to[x] = to.get(x, 0) + c
        ft, fk = flags.get(t), flags.get(k)
        if ft and ft[0] and not (fk and fk[0]):
            flags[k] = ft
            byid[k]['text_from'] = t          # its record is the one with the constitutional text (often the dissent too)
            byid[k]['ops'] = byid[t]['ops']
    out = []
    for r in cases:
        if str(r['id']) in twin:
            continue
        if r.get('to'):
            to = {}
            for x, c in r['to'].items():
                x = twin.get(x, x)
                if x != str(r['id']):
                    to[x] = to.get(x, 0) + c
            r['to'] = to
        out.append(r)
    return out, flags, twin


def docket_label(d):
    """A docket number short enough for a card: repeats dropped, cut between numbers, and no text that isn't a number
    (a few old records hold a headnote there)."""
    d = html.unescape(d or '').replace('No. ', '').replace('Nos. ', '')
    if '|' in d:
        ps = []
        for p in (x.strip() for x in d.split('|')):
            if p and not re.match(r'Case \d', p) and not any(q.endswith(p) for q in ps):
                ps.append(p)
        d = ', '.join(ps)
    d = d.strip()
    if re.search(r'\b(?:of|the|to|in|a|is|was) [a-z]{3,}\b.*\b[a-z]{3,}\b|SUPREME COURT OF|&?emdash', d) or not re.search(r'\d', d):
        return ''
    if len(d) <= 40:
        return d
    cut = max(d.rfind(s, 0, 38) for s in (', ', '; ', ' & '))
    return (d[:cut] if cut > 4 else d[:38].rsplit(' ', 1)[0]).rstrip(' ,;') + ' …'


def do_index(st):
    cfg = STATES[st]
    B = bc()
    flags = load_flags(st)
    cases = load_cases(st)
    meta_p = os.path.join(ROOT, st, 'meta.json')
    smeta = json.load(open(meta_p, encoding='utf-8')) if os.path.exists(meta_p) else {}
    cases, flags, twins = merge_twins(cases, flags, st)
    if twins:
        log(f'index: {len(twins)} duplicate records of the same decision merged')
    meta = {str(r['id']): r for r in cases}
    # old addresses of joined records: {id: "year/kept id"}, read when a decision is not in its decade's list. Every record joined
    # to a listed one is here, also one with no flag of its own: an earlier build may have kept that one.
    moved = {i: f"{(meta[k].get('date') or '')[:4]}/{k}" for i, k in twins.items() if k in meta and (flags.get(k) or [0])[0]}
    atomic_write(os.path.join(ROOT, st, f'moved-{st}.js'), 'window.STATE_MOVED=window.STATE_MOVED||{};window.STATE_MOVED["' + st + '"]=' + json.dumps(moved, separators=(',', ':')) + ';')
    # citation network among the court's own decisions (CourtListener's citation links in the opinion text)
    cited_by = collections.defaultdict(collections.Counter)
    outs = {}
    for r in cases:
        cid = str(r['id'])
        o = [k for k, _ in sorted((r.get('to') or {}).items(), key=lambda kv: -kv[1]) if k in meta and k != cid]
        for k in o:
            cited_by[k][cid] += r['to'][k]
        outs[cid] = o
    ix = collections.defaultdict(list)
    cite_files = collections.defaultdict(dict)
    years = collections.defaultdict(lambda: [0, 0])
    for r in cases:
        cid = str(r['id'])
        y = (r.get('date') or '0000')[:4]
        f = flags.get(cid) or [0]
        years[y][0] += 1
        if not f[0]:
            continue
        years[y][1] += 1
        ops = list(dict.fromkeys(B.TYPEMAP.get(o.get('type'), 'other') for o in r['ops']))
        if 'majority' in ops and any(str(o.get('per_curiam')).lower() in ('t', 'true', '1') for o in r['ops']):
            ops[ops.index('majority')] = 'percuriam'
        cb = cited_by.get(cid) or collections.Counter()
        e = {'i': cid, 'n': short_name(r['name']), 'c': r.get('cite') or '', 'd': r.get('date') or '', 'no': docket_label(r.get('docket')),
             'a': (smeta.get(cid) or {}).get('a') or author_of(r, '', cfg), 'op': ops}
        if r.get('crt'):
            e['x'] = cfg['sub'][r['crt']]
        if f[2]:
            e['k'] = f[2][:6]
        if f[4]:
            e['ik'] = f[4][:6]
        if f[3]:
            e['sc'] = f[3]
        if cb:
            e['cb'] = len(cb)
        ix[decade(r.get('date'))].append(e)
        later = sorted(cb.items(), key=lambda kv: (-(flags.get(kv[0]) or [0])[0], -kv[1], meta[kv[0]].get('date') or ''))
        out_l, seen = [], set()
        for tgt in outs.get(cid, []):                      # the court's own decisions it cites, most mentioned first
            if tgt not in seen:
                seen.add(tgt)
                out_l.append(tgt)
        rec = {}
        if later:
            rec['n'] = len(later)
            rec['l'] = [[k, c] for k, c in later[:30]]
        if out_l:
            rec['o'] = out_l[:40]
            if len(out_l) > 40:
                rec['on'] = len(out_l)
        if rec:
            cf = cite_files[decade(r.get('date'))]
            cf[cid] = rec
            g = cf.setdefault('_g', {})       # [year, name, cite, constitutional] of every decision the lists name, once per file
            for k in [x[0] for x in rec.get('l', [])] + rec.get('o', []):
                if k not in g:
                    t = meta[k]
                    g[k] = [(t.get('date') or '')[:4], short_name(t['name']), t.get('cite') or '', (flags.get(k) or [0])[0]]
    d_ix = INDEX
    d_ct = os.path.join(DOCS, 'state-court-cite')
    for d in (d_ix, d_ct):
        for old in glob.glob(os.path.join(d, f'{st}-*.js')):
            os.remove(old)
    size = 0
    for dec, ents in sorted(ix.items()):
        ents.sort(key=lambda e: (e['d'], e['i']), reverse=True)
        s = 'window.STATE_IX=window.STATE_IX||{};window.STATE_IX["' + f'{st}-{dec}' + '"]=' + json.dumps(ents, ensure_ascii=False, separators=(',', ':')) + ';'
        atomic_write(os.path.join(d_ix, f'{st}-{dec}.js'), s)
        size += len(s.encode('utf-8'))
    for dec, recs in sorted(cite_files.items()):
        s = 'window.STATE_CITE=window.STATE_CITE||{};window.STATE_CITE["' + f'{st}-{dec}' + '"]=' + json.dumps(recs, ensure_ascii=False, separators=(',', ':')) + ';'
        atomic_write(os.path.join(d_ct, f'{st}-{dec}.js'), s)
        size += len(s.encode('utf-8'))
    # counts per decade and year for the landing pages; merged with other states already built
    p = os.path.join(DOCS, 'state-courts.js')
    cur = {}
    if os.path.exists(p):
        raw = open(p, encoding='utf-8').read()
        cur = json.loads(raw[raw.index('=') + 1:].rstrip().rstrip(';'))
    dec = collections.defaultdict(lambda: [0, 0])
    for y, (n, nc) in years.items():
        dec[decade(y)][0] += n
        dec[decade(y)][1] += nc
    allc = sum(v[0] for v in years.values())
    con = sum(v[1] for v in years.values())
    fed = sum(1 for v in flags.values() if v[0] and v[6])
    first = min((y for y, v in years.items() if v[0]), default='')
    last = max((y for y, v in years.items() if v[0]), default='')
    entry = {'name': cfg['court'], 'state': cfg['name'], 'bb': cfg['bb'], 'n': allc, 'nc': con, 'nf': fed,
                                        'from': first, 'to': last, 'dec': {k: v for k, v in sorted(dec.items())},
                                        'src': SRC, 'cl': cl_courts(st)[0], 'rep': [x for x in cfg.get('rep', []) if x not in cfg.get('share', ())], 'pd': cfg.get('pd', '')}
    for k in ('cbb', 'base', 'hyphen', 'nocon', 'level', 'bbold', 'pdrx'):
        if cfg.get(k):
            entry[k] = cfg[k]
    cur.setdefault('courts', {})[st] = entry
    atomic_write(os.path.join(ROOT, st, 'court.json'), json.dumps(entry, ensure_ascii=False, separators=(',', ':')))
    cur['updated'] = time.strftime('%Y-%m-%d')
    atomic_write(p, 'window.STATE_COURTS=' + json.dumps(cur, ensure_ascii=False, separators=(',', ':')) + ';')
    size += os.path.getsize(p)
    log(f'index: {con} constitutional decisions of {allc} ({fed} federal) in {len(ix)} decade files; site data {size / 1e6:.2f} MB')


def do_collect(folder):
    """Bring in courts built elsewhere (.github/workflows/state-courts.yml): folder/<any>/court-<st>.json and index files."""
    p = os.path.join(DOCS, 'state-courts.js')
    raw = open(p, encoding='utf-8').read()
    cur = json.loads(raw[raw.index('=') + 1:].rstrip().rstrip(';'))
    for c in sorted(glob.glob(os.path.join(folder, '**', 'court-*.json'), recursive=True)):
        st = os.path.basename(c)[6:-5]
        files = glob.glob(os.path.join(os.path.dirname(c), '**', f'{st}-*.js'), recursive=True)
        if not files:
            sys.exit(f'{st}: no index files beside {c}')
        for old in glob.glob(os.path.join(INDEX, f'{st}-*.js')):
            os.remove(old)
        for f in files:
            atomic_write(os.path.join(INDEX, os.path.basename(f)), open(f, encoding='utf-8').read())
        cur['courts'][st] = json.load(open(c, encoding='utf-8'))
        for f in glob.glob(os.path.join(os.path.dirname(c), f'moved-{st}.js')):
            atomic_write(os.path.join(MOVED, f'{st}.js'), open(f, encoding='utf-8').read())
        log(f"collect {st}: {len(files)} index files, {cur['courts'][st]['nc']} of {cur['courts'][st]['n']} decisions")
    cur['updated'] = time.strftime('%Y-%m-%d')
    atomic_write(p, 'window.STATE_COURTS=' + json.dumps(cur, ensure_ascii=False, separators=(',', ':')) + ';')
    from decision_below import refresh_routes
    refresh_routes()   # Supreme Court case pages link to the decision below when its court is here


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--extract', metavar='ST', help='a state key, or several separated by commas (one pass over the dumps)')
    ap.add_argument('--dumps', help='folder of the CourtListener bulk files (default data/raw/cl-bulk)')
    ap.add_argument('--stream', action='store_true', help='with --extract: read the bulk files from the server without keeping them')
    ap.add_argument('--flag', metavar='ST')
    ap.add_argument('--sample', nargs=2, metavar=('ST', 'N'))
    ap.add_argument('--shards', metavar='ST')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--index', metavar='ST')
    ap.add_argument('--upload', action='store_true')
    ap.add_argument('--all', metavar='ST', help='extract, flag, shards and index; several states separated by commas share one extract pass')
    ap.add_argument('--collect', metavar='DIR', help='add the index files and counts of courts built on GitHub Actions')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    if a.extract and set(a.extract.split(',')) <= set(FEDERAL):
        STATES.update(FEDERAL)
        return do_extract(a.extract.split(','), a.dumps, a.stream)

    def states(v):
        return [x for x in (v or '').split(',') if x]
    for v in (a.extract, a.flag, a.shards, a.index, a.all, a.sample and a.sample[0]):
        for x in states(v):
            if x not in STATES:
                ap.error(f'unknown state {x!r}; known: {", ".join(STATES)}')
    if a.extract or a.all:
        do_extract(states(a.extract or a.all), a.dumps, a.stream)
    for st in states(a.flag or a.all):
        do_flag(st, a.workers)
    if a.sample:
        do_sample(a.sample[0], int(a.sample[1]))
    for st in states(a.shards or a.all):
        do_shards(st, a.force)
    for st in states(a.index or a.all):
        do_index(st)
    if a.collect:
        do_collect(a.collect)
    if a.upload:
        do_upload()
    if not any([a.extract, a.flag, a.sample, a.shards, a.index, a.collect, a.upload, a.all]):
        ap.print_help()


if __name__ == '__main__':
    main()
