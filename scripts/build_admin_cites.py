"""Who cites what in administrative law: the citation network behind the "Cited by" lists on agency decisions, regulations,
U.S. Code sections, Federal Register rules, rulings, executive orders and cases (docs/app-admin-cites.js), and the counts
the administrative search ranks by.

Read:   court opinions (data/raw/circuits/shards/ and data/raw/op_r2/ + docs/data/op/, as in optext_job.py), agency
        decisions, state regulations and the lists in scripts/admin_corpus.py.
Every link rests on a printed citation that names one record. When a citation could mean two records, it is left out:
  I&N Dec., M.S.P.R., M.S.P.B., MSPB, E.A.D., NLRB   volume and first page (or number); a later page ("27 I&N Dec. at 319")
        counts only when the same opinion also cites that decision in full; two decisions on one page need the name too
  OSHC  the docket number printed beside a BNA OSHC cite, when one decision has it
  PTAB  a case number and paper number the board lists as precedential or informative
  B-    a Comptroller General file number on the site's list
  Fed. Reg.   a page inside exactly one rule or proposed rule, or the first page of one guidance document or
        presidential document; a year printed after it must agree
  Exec. Order, SSR   the number
A decision can't cite a later one, so a match dated after the citing document is dropped (one year's grace).

Keys: "ag/<set>/<id>", "fr/<document number>", "cfr/<title>/<part>", "usc/<title>/<section>", "case/<id>".
Output: data/raw/admin/out/cites/<n>.json (n = FNV-1a of the key mod SHARDS): {key: {group: {n, rows}}}
  c   courts:   [court, id, date, name, cite, mentions, opinion bits (1 majority, 2 concurrence, 4 dissent), sentence]
  a   agency decisions: [set, id, date, name, cite, mentions, [sections]]
  s   state regulations: [state, chapter, section, heading]
  i   for agency decisions and Federal Register documents, what they are: [name, date, citation, kind, RIN or link]
n-fr.json, n-nlrb.json, n-gao.json: {document number or id: court decisions citing it}, for lists that show the count beside a row;
counts.json {key: [courts, agency decisions, state regulations]} and meta.json are for the search build.

    python scripts/build_admin_cites.py [--sample DIR] [--show N]      # DIR: opinions as <court>/<year>/<id>.js
Tests: python -m unittest tests.test_admin_law
"""
import argparse, bisect, collections, glob, json, os, random, re, sys, time
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import admin_corpus as A                                                      # noqa: E402
from build_fulltext_index import fnv                                          # noqa: E402
import build_cfr_links as L                                                    # noqa: E402
from build_cfr_links import bit, opinion_texts, scan as scan_cfr              # noqa: E402

OUT = os.path.join(A.RAW, 'out', 'cites')
SHARDS = 1024
CAP = {'c': 400, 'a': 300, 's': 400}
QUOTED = 60          # citing sentences kept per record

# where a full stop doesn't end the sentence: also "I. & N. Dec.", "Exec. Order No.", "Matter of A-B-, 27 I."
L.ABBR = re.compile(L.ABBR.pattern[:-1] + r"|\b(?:[A-Z]|Dec|Exec|Op|Comm'n|Dep't|Dept|Ass'n|Int'l|Nat'l|Servs?|Bros|Ltd|Mfg|Hosp|Univ|Ctr|Prods|Indus|Elec|Gen|Att'y|Comp|M\.S\.P|L\.R\.B)\.$")
sentence = L.sentence

DASH = str.maketrans({'–': '-', '—': '-', '‑': '-', '−': '-', '\xa0': ' '})
VOL = {
    'bia': re.compile(r'\b(\d{1,2}) I\.? ?(?:&|and) ?N\.? ?Dec\.?,? (at )?(\d{1,4})\b'),
    'mspr': re.compile(r'\b(\d{1,3}) M\. ?S\. ?P\. ?R\.,? (at )?(\d{1,4})\b'),
    'mspb': re.compile(r'\b(\d{1,2}) M\. ?S\. ?P\. ?B\.,? (at )?(\d{1,4})\b'),
    'mspn': re.compile(r'\b((?:19|20)\d\d) M\.?S\.?P\.?B\.?,? (at )?(\d{1,4})\b'),
    'eab': re.compile(r'\b(\d{1,2}) E\. ?A\. ?D\.,? (at )?(\d{1,4})\b'),
    'nlrb': re.compile(r'\b(\d{1,3}) N\. ?L\. ?R\. ?B\.,? (at |No\. ?)?(\d{1,4})\b|\b(\d{1,3}) NLRB,? (at |No\. ?)?(\d{1,4})\b')}
OSHC = re.compile(r'\bO\.?S\.?H\.?C\.?\b[^.;]{0,40}?\d{4}.{0,60}?\(?(?:OSHRC )?(?:Docket )?Nos?\. (\d{2}-\d{1,4}|\d{1,5})\b')
PTAB = re.compile(r'\b((?:IPR|PGR|CBM|DER)\d{4}-\d{5}),? (?:slip op\.|Paper (?:No\. ?)?(\d{1,3}))')
BNUM = re.compile(r'\bB-\d{6}(?:\.\d{1,2})?\b')
FR = re.compile(r'\b(\d{2,3}) (?:Fed\. ?Reg\.|F\. ?R\.|FR),? (?:at )?(\d{1,3},\d{3}|\d{1,6})\b((?:[-,] ?[\d,]+)*(?: \(([^()]{0,40}?)\))?)')
EO = re.compile(r'\b(?:Exec(?:\.|utive) ?Orders?|E\. ?O\.|EO)(?: Nos?\.)? ?(1[2-9],?\d{3})\b')
SSR = re.compile(r'\b(?:SSRs?|S\. ?S\. ?R\.|Soc(?:ial|\.) Sec(?:urity|\.) Rul(?:ings?|\.))(?: ?\(["“]?SSRs?["”]?\))?(?: Nos?\.)? ?(\d{2,4}-\d{1,2}) ?([pPcC]?)\b')
ANY = re.compile(r'Dec\.|M\. ?S\. ?P|MSPB|E\. ?A\. ?D|N\. ?L\. ?R\. ?B|NLRB|O\.?S\.?H\.?C|IPR2|PGR2|CBM2|B-\d{6}|Fed\. ?Reg|\bFR \d|F\. ?R\. \d|Order|E\. ?O\. ?\d|SSR|S\. ?S\. ?R|Rul')


# ---------------------------------------------------------------- the records a citation can name
class Records:
    def __init__(self):
        self.info = {}                                    # key -> (name, year)
        self.about = {}                                   # key -> [name, date, citation, kind, RIN or link]
        self.start = {k: collections.defaultdict(dict) for k in VOL}   # reporter -> volume -> page -> [keys]
        self.docket, self.ptab, self.bnum = collections.defaultdict(set), {}, {}
        self.pages, self.first = collections.defaultdict(list), collections.defaultdict(list)
        self.eo, self.ssr = {}, {}

    def add(self, rep, v, p, key):
        self.start[rep][int(v)].setdefault(int(p), []).append(key)

    def load(self):
        for s in A.sets():
            for i, n in A.read(f'agency/{s}/names.json').items():
                k = f'ag/{s}/{i}'
                self.info[k] = (n[0], int(n[2] or 0))
                cite = n[3] if len(n) > 3 and n[3] else re.sub(r'^(\d+)-(\d+)[a-z]?$', lambda m: f'{m.group(1)} {"I&N Dec." if s == "bia" else "E.A.D."} {m.group(2)}', i)
                self.about[k] = [n[0], str(n[2] or ''), cite, s, '']
                if s in ('bia', 'eab'):
                    v, p = re.sub(r'[a-z]$', '', i).split('-')
                    self.add(s, v, p, k)
                for c in n[3:5] if s == 'mspb' else []:
                    m = re.match(r'(\d+) (M\.S\.P\.R\.|M\.S\.P\.B\.|MSPB) (\d+)$', c or '')
                    if m:
                        self.add({'M.S.P.R.': 'mspr', 'M.S.P.B.': 'mspb', 'MSPB': 'mspn'}[m.group(2)], m.group(1), m.group(3), k)
                if s == 'oshrc':
                    for d in re.findall(r'\d{2}-\d{1,4}|\d{1,5}', n[3]):
                        self.docket[d].add(k)
                m = s == 'ptab' and re.match(r'((?:IPR|PGR|CBM|DER)\d{4}-\d{5}).*?Paper (\d+)', n[3])
                if m:
                    self.ptab[m.group(1), m.group(2)] = k
        for v, rows in A.read('agency/nlrb/find.json').items():
            for r in rows:
                num = r[0].startswith('No. ')
                k = f'ag/nlrb/{v}-{"n" if num else ""}{r[0].replace("No. ", "")}'
                self.info[k] = (r[2], int(r[1][:4]) if r[1] else 0)
                self.about[k] = [r[2], r[1], f'{v} NLRB {r[0]}', 'nlrb', r[4]]
                self.start['nlrb'][('n', int(v)) if num else int(v)].setdefault(int(r[0].replace('No. ', '')), []).append(k)
        for y in A.read('agency/gao/index.js')['gao']['years']:
            for r in A.read(f'agency/gao/{y}.js'):
                k = 'ag/gao/' + r[0]
                self.info[k] = (r[2], int(r[3][:4]))
                self.about[k] = [r[2], r[3], ', '.join(r[1][:2]), 'gao', r[1][0] if r[1] else '']
                for b in r[1]:
                    self.bnum[b] = None if b in self.bnum else k      # a file number two decisions share names neither
        for d in A.rules():
            k, m = 'fr/' + d['document_number'], re.match(r'(\d+) FR', d['citation'] or '')
            self.info[k] = (d['title'] or '', int(d['publication_date'][:4]))
            rin = [x for x in d['regulation_id_numbers'] or [] if re.match(r'\d{4}-[A-Z]{2}\d\d$', x)]
            self.about[k] = [d['title'] or '', d['publication_date'], d['citation'] or '', 'P' if d['type'] == 'Proposed Rule' else 'R', rin[0] if rin else '']
            if m and d['start_page']:
                self.pages[int(m.group(1))].append((d['start_page'], d['end_page'] or d['start_page'], k))
        for L in self.pages.values():
            L.sort()
        other = [(r[0], r[1], r[3], r[7], 'g', '') for r in A.guidance()[0]['rows']]
        for y in A.read('pres/index.js')['pres']:
            for r in A.read(f'pres/{y}.js'):
                other.append((r[0], r[3], r[5] or r[4], r[6], 'p', f'EO {r[2]}' if r[1] == 'eo' else ''))
                if r[1] == 'eo' and r[2]:
                    self.eo[int(r[2])] = 'fr/' + r[0]
        for doc, title, date, cite, kind, more in other:
            k, m = 'fr/' + doc, re.match(r'(\d+) FR (\d+)', cite or '')
            self.info.setdefault(k, (title, int(date[:4])))
            self.about.setdefault(k, [title, date, cite or '', kind, more])
            if m:
                self.first[int(m.group(1)), int(m.group(2))].append(k)
        for r in A.guidance()[0]['rows']:
            m = r[5] == 'f' and re.match(r'(?:Titles? [^:]*: )?Social Security Ruling\b.{0,12}?(\d{2,4}-\d{1,2})', r[1])
            if m:
                self.ssr.setdefault(ssr_no(m.group(1)), 'fr/' + r[0])
        return self


def ssr_no(s):
    y, n = s.split('-')
    return f'{int(y) % 100:02d}-{int(n)}'


STOPNAME = set('the and for inc llc corp company co matter of re in v united states department board commission secretary labor national'.split())


def named(name, before):
    """a distinctive word of the decision's name stands just before the citation"""
    w = [x for x in re.findall(r"[a-z][a-z'-]+", name.lower()) if len(x) > 2 and x not in STOPNAME]
    b = before.lower()
    return any(re.search(r'\b' + re.escape(x), b) for x in w[:4])


def cites(R, text, year):
    """{key: [mentions, (start, end) of the first]} for one text; `year` is when it was written"""
    hits, late = {}, []

    def hit(k, m, n=1):
        if not k or (year and R.info.get(k, ('', 0))[1] > year + 1):
            return
        h = hits.setdefault(k, [0, m.span()])
        h[0] += n
    for rep, rx in VOL.items():
        S, full = R.start[rep], collections.defaultdict(set)
        for m in rx.finditer(text):
            g = [x for x in m.groups()]
            if rep == 'nlrb' and g[0] is None:
                g = g[3:]
            v, how, p = int(g[0]), (g[1] or '').strip(), int(g[2])
            if how == 'at':
                late.append((rep, v, p, m, full))
                continue
            ks = S.get(('n', v) if how else v, {}).get(p) or []
            if len(ks) > 1:
                ks = [k for k in ks if named(R.info[k][0], text[max(0, m.start() - 90):m.start()])]
            if len(ks) == 1:
                full[v].add((p, ks[0]))
                hit(ks[0], m)
    for rep, v, p, m, full in late:          # "at 319": the decision cited in full that this page falls in
        S = R.start[rep].get(v, {})
        at = [x for x in S if x <= p]
        if at:
            for q, k in full[v]:
                if q == max(at) and k in hits:
                    hits[k][0] += 1
    for m in OSHC.finditer(text):
        ks = R.docket.get(m.group(1), ())
        if len(ks) == 1:
            hit(next(iter(ks)), m)
    for m in PTAB.finditer(text):
        hit(R.ptab.get((m.group(1), m.group(2) or '')), m)
    for m in BNUM.finditer(text):
        hit(R.bnum.get(m.group(0)), m)
    for m in FR.finditer(text):
        v, p = int(m.group(1)), int(m.group(2).replace(',', ''))
        if not 59 <= v <= 120:
            continue
        L = R.pages.get(v, [])
        i = bisect.bisect_right(L, (p, 10 ** 9, ''))
        ks = [k for a, b, k in L[max(0, i - 60):i] if a <= p <= b]
        starts = [k for a, b, k in L[max(0, i - 60):i] if a == p]
        ks = ks if len(ks) == 1 else starts if len(starts) == 1 else []
        first = R.first.get((v, p), [])
        k = ks[0] if ks else first[0] if len(first) == 1 and not starts else None
        y = re.search(r'\b(19[89]\d|20\d\d)\b', m.group(4) or '')
        if k and (not y or int(y.group(1)) == R.info[k][1]):
            hit(k, m)
    for m in EO.finditer(text):
        hit(R.eo.get(int(m.group(1).replace(',', ''))), m)
    for m in SSR.finditer(text):
        n = m.group(1).split('-')
        if len(n[0]) in (2, 4) and int(n[1]):
            hit(R.ssr.get(ssr_no(m.group(1))), m)
    return hits


# ---------------------------------------------------------------- the documents that cite
REC = PARTS = None


def start():
    global REC, PARTS
    if REC is None:
        REC = Records().load()
        PARTS = {t['t']: {r[0] for g in A.read(f'cfr/t{t["t"]}.js') for r in g[2]} for t in A.read('cfr/titles.js')['titles']}


def one_opinion(job):
    path, court, cid, date, name, cite = job
    try:
        with open(path, encoding='utf-8') as f:
            s = f.read()
        if not ANY.search(s):
            return []
        o = json.loads(s[s.index('"]=') + 3:].rstrip().rstrip(';'))
    except (OSError, ValueError) as e:
        return [('error', path, repr(e)[:60])]
    tot = {}
    for kind, text in opinion_texts(o):
        b, text = bit(kind), text.translate(DASH)
        for k, (n, span) in cites(REC, text, int(date[:4] or 0)).items():
            t = tot.setdefault(k, [0, 0, '', 9])
            t[0] += n
            t[1] |= b
            if not t[2] or (b == 1 and t[3] != 1):
                t[2], t[3] = sentence(text, *span), b
    return [(k, 'c', [court, cid, date, name, cite, t[0], t[1], t[2]]) for k, t in tot.items()]


def opinions(sample):
    jobs, ix = [], {}
    for f in glob.glob(os.path.join(ROOT, 'docs', 'data', 'circuit-index', '*.js')):
        c, y = os.path.basename(f)[:-3].rsplit('-', 1)
        with open(f, encoding='utf-8') as g:
            for e in A.js(g.read()):
                ix[c, y, str(e['i'])] = (e.get('d') or y, e.get('n') or 'Untitled opinion', e.get('c') or ('No. ' + e['no'] if e.get('no') else ''))
    root = sample or os.path.join(ROOT, 'data', 'raw', 'circuits', 'shards')
    for f in glob.glob(os.path.join(root, '*', '*', '*.js')):
        c, y, i = os.path.relpath(f, root).replace(os.sep, '/')[:-3].split('/')
        if (c, y, i) in ix:
            jobs.append((f, c, i, *ix[c, y, i]))
    n = len(jobs)
    with open(os.path.join(ROOT, 'docs', 'data', 'scotus.js'), encoding='utf-8') as f:
        cases = {c['id']: c for c in A.js(f.read())['cases']}
    files = {os.path.basename(f): f for d in ((os.path.join(ROOT, 'data', 'raw', 'op_r2'), os.path.join(ROOT, 'docs', 'data', 'op'))) for f in glob.glob(os.path.join(d, '*.js'))}
    for b, f in files.items():
        cid = b[:-3].replace('_', '/', 1)
        c = cases.get(cid)
        if c:
            jobs.append((f, 'sc', cid, c.get('dec') or str(c.get('y') or ''), c.get('n') or '', c.get('cit') or ''))
    return jobs, n


def one_agency(job):
    s, vol = job
    out = []
    for r, T in A.agency_docs(s, vol):
        if not T:
            continue
        # name, date and citation as the decision's own page shows them
        cite = r[13] if len(r) > 13 and r[13] else re.sub(r'^(\d+)-(\d+)[a-z]?$', lambda m: f'{m.group(1)} {"I&N Dec." if s == "bia" else "E.A.D."} {m.group(2)}', r[0])
        me = [s, r[0], (r[10] if len(r) > 10 else '') or str(r[3]), r[1], cite]
        got = collections.defaultdict(lambda: [0, set()])
        text = []
        for x in T['p']:
            for p in x[1] if isinstance(x[1], list) else [x[1]]:
                if isinstance(p, list) and p[0] != 'i' and p[0][1:2] == ':':
                    kind, val = p[0][0], p[0][2:]
                    if kind == 'u':
                        got['case/' + val][0] += 1
                    elif kind == 'c' and '/' in val and re.match(r'\d+a?/[\w-]+$', val):
                        got['usc/' + val][0] += 1
                    elif kind == 'r':
                        q = val.split('/')
                        g = got[f'cfr/{q[0]}/{q[1]}']
                        g[0] += 1
                        if len(q) > 2 and q[2]:
                            g[1].add(q[2])
            text.append(A.flat(x[1]) if isinstance(x[1], list) else str(x[1]))
        text = ('\n'.join(text) + '\n' + '\n'.join(A.flat(x) if isinstance(x, list) else str(x) for x in T.get('f') or [])).translate(DASH)
        for k, (n, secs, _) in scan_cfr(text, PARTS).items():
            g = got['cfr/' + k]
            g[0] = max(g[0], n)
            g[1] |= secs
        own = f'ag/{s}/'
        for k, (n, _) in cites(REC, text, int(me[2][:4] or 0)).items():
            if not k.startswith(own):          # the set's own pages already list these
                got[k][0] += n
        out += [(k, 'a', [*me, n, sorted(secs)[:8]]) for k, (n, secs) in got.items()]
    return out


USC = re.compile(r'\b(\d{1,2}) U\. ?S\. ?C\. ?(?:§§? ?|[Ss]ections? |[Ss]ecs?\. )?(\d+[a-zA-Z]{0,3}(?:-\d+[a-z]{0,2})?)(?![\w§])')


def one_reg(st):
    out = []
    for st, ch, _, sec, head, _, paras in A.reg_sections(st):
        text = '\n'.join(paras).translate(DASH)
        ks = {'cfr/' + k for k in scan_cfr(text, PARTS)} if re.search(r'C\.? ?F\.? ?R|CFR', text) else set()
        ks |= {f'usc/{int(t)}/{k}' for t, k in USC.findall(text) if 1 <= int(t) <= 54}
        out += [(k, 's', [st, ch, sec, head]) for k in ks]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sample')
    ap.add_argument('--show', type=int, default=0)
    ap.add_argument('--no-regs', action='store_true')
    a = ap.parse_args()
    t0 = time.time()
    start()
    print(f'records: {len(REC.info)}; {time.time() - t0:.0f}s', flush=True)
    G, errors = collections.defaultdict(lambda: collections.defaultdict(list)), []

    def take(rows):
        for r in rows:
            if r[0] == 'error':
                errors.append(r)
            else:
                G[r[0]][r[1]].append(r[2])
    jobs, circuits = opinions(a.sample)
    with Pool(os.cpu_count() or 2, start) as pool:
        for rows in pool.imap_unordered(one_opinion, jobs, 100):
            take(rows)
        print(f'{len(jobs)} opinions ({circuits} courts of appeals), {len(errors)} unreadable {errors[:2]}; {time.time() - t0:.0f}s', flush=True)
        for rows in pool.imap_unordered(one_agency, [(s, v) for s in A.sets() for v in A.volumes(s)]):
            take(rows)
        print(f'agency decisions read; {time.time() - t0:.0f}s', flush=True)
        if not a.no_regs:
            for rows in pool.imap_unordered(one_reg, A.state_index()):
                take(rows)
            print(f'state regulations read; {time.time() - t0:.0f}s', flush=True)
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(OUT, '*.json')):
        os.remove(f)
    files, counts, tally = collections.defaultdict(dict), {}, collections.Counter()
    for k in sorted(G):
        g, rec = G[k], {}
        if 'c' in g:       # the Supreme Court first, then the opinions that use it most, newest first
            g['c'].sort(key=lambda r: r[2], reverse=True)
            g['c'].sort(key=lambda r: (r[0] != 'sc', -r[5]))
            for r in g['c'][QUOTED:]:
                r[7] = ''
        if 'a' in g:
            g['a'].sort(key=lambda r: r[2], reverse=True)
            g['a'].sort(key=lambda r: -r[5])
        if 's' in g:
            g['s'].sort()
        if k in REC.about:
            rec['i'] = REC.about[k]
        for x in 'cas':
            if x in g:
                rec[x] = {'n': len(g[x]), 'rows': g[x][:CAP[x]]}
                if x == 's' and len(g[x]) > CAP[x]:
                    rec[x]['by'] = collections.Counter(r[0] for r in g[x]).most_common()
        counts[k] = [len(g.get(x, ())) for x in 'cas']
        tally[k.split('/')[0] + ('/' + k.split('/')[1] if k.startswith('ag/') else '')] += 1
        files[fnv(k) % SHARDS][k] = rec
    for n in range(SHARDS):
        with open(os.path.join(OUT, f'{n}.json'), 'w', encoding='utf-8') as f:
            json.dump(files.get(n, {}), f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(OUT, 'counts.json'), 'w', encoding='utf-8') as f:
        json.dump(counts, f, separators=(',', ':'))
    for name, start_ in (('fr', 'fr/'), ('nlrb', 'ag/nlrb/'), ('gao', 'ag/gao/')):
        with open(os.path.join(OUT, f'n-{name}.json'), 'w', encoding='utf-8') as f:
            json.dump({k[len(start_):]: v[0] for k, v in counts.items() if k.startswith(start_) and v[0]}, f, separators=(',', ':'))
    meta = {'built': time.strftime('%Y-%m-%d'), 'shards': SHARDS, 'opinions': len(jobs), 'cited': dict(tally)}
    with open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, separators=(',', ':'))
    print(json.dumps(meta), f'{time.time() - t0:.0f}s')
    pick = [(k, r) for k in G if not k.startswith(('cfr', 'usc', 'case')) for r in G[k].get('c', []) if r[7]]
    random.seed(7)
    for k, r in random.sample(pick, min(a.show, len(pick))):
        print(f'\n{k} | {REC.info[k][0][:80]} ({REC.info[k][1]})\n   {r[3][:50]} {r[2]} x{r[5]}: {r[7][:330]}')


if __name__ == '__main__':
    main()
