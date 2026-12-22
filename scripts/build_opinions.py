"""Integrated opinion text for case pages (see PLANS/opinion-reader.md for the plan and the data format).

Source: the Caselaw Access Project (Harvard Law School Library) volume zips at static.case.law, whose HTML keeps the page
labels (*116), footnotes and CAP's own citation links. U.S. government works / pre-1927 and all Supreme Court opinions are
public domain.

  python scripts/build_opinions.py --fetch [--n 600]   pick the N most-cited cases that CAP covers, download only the volumes
                                                       they are in, keep just their HTML in data/raw/opinions_html/
  python scripts/build_opinions.py --build [--n 600]   parse the cached HTML into docs/data/op/<id>.js and docs/data/op-index.js
  python scripts/build_opinions.py --check ID [ID...]  print the parse summary of some cases (spot-checks)

Run from the repo root. Safe to re-run: finished volumes are skipped. Afterwards: sh scripts/stamp.sh, python scripts/fix_text.py.
"""
import collections, glob, gzip, html, io, json, os, re, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crosslinks as bc  # noqa: E402

HTML_DIR = 'data/raw/opinions_html'
OUT_DIR = 'docs/data/op'
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
SRC = 'Caselaw Access Project (Harvard Law School Library), public domain'


def load_js(path, key=None):
    return bc.load_js(path, key)


def arg(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def norm_cite(c):
    return re.sub(r'\s+', ' ', c.replace('U. S.', 'U.S.').replace('S. Ct.', 'S.Ct.').replace('S.Ct.', 'S. Ct.')).strip()


def us_cite_of(c):
    m = re.match(r'^(\d{1,3}) U\.S\. (\d{1,4})$', norm_cite(c.get('cit') or ''))
    return (int(m.group(1)), int(m.group(2))) if m else None


def pick_targets(n):
    cases = load_js('docs/data/scotus.js', 'cases')
    imp = load_js('docs/data/case_impact.js', 'c')
    out = []
    for c in cases:
        u = us_cite_of(c)
        if u and 150 <= u[0] <= 572 and c['id'] in imp:
            out.append((imp[c['id']][2], imp[c['id']][0], c, u))
    out.sort(key=lambda x: (-x[0], -x[1]))
    top = [(c, u) for _, _, c, u in out[:n]]
    # plus every "essential" case (the site's landmark list) that CAP covers: recent landmarks are cited rarely
    ess = set(load_js('docs/data/essential.js'))
    have = {c['id'] for c, _ in top}
    for c in cases:
        u = us_cite_of(c)
        if c['id'] in ess and c['id'] not in have and u and 150 <= u[0] <= 572:
            top.append((c, u))
    return top


# ---------------------------------------------------------------- fetch

def fetch_volume(vol, wanted):
    """wanted: {cite: site name}. Returns number of cases kept."""
    path = f'{HTML_DIR}/us-{vol}.json.gz'
    if os.path.exists(path):
        return 'cached'
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://static.case.law/us/{vol}.zip', headers=UA), timeout=300) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
            break
        except Exception as e:
            if getattr(e, 'code', None) == 404:
                return 'missing'
            time.sleep(10 * (attempt + 1))
    else:
        return 'failed'
    out, names = {}, set(z.namelist())
    for nme in z.namelist():
        if not (nme.startswith('json/') and nme.endswith('.json')):
            continue
        d = json.loads(z.read(nme))
        if (d.get('court') or {}).get('id') != 9009:
            continue
        cite = next((c['cite'] for c in d.get('citations') or [] if c.get('type') == 'official'), '')
        if cite not in wanted:
            continue
        h = 'html/' + nme[5:-5] + '.html'
        if h not in names:
            continue
        key = cite
        if key in out:   # two cases share a cite: keep the one whose name fits the site's
            a = set(re.findall(r'[a-z]{4,}', wanted[cite].lower()))
            if len(a & set(re.findall(r'[a-z]{4,}', (d.get('name_abbreviation') or '').lower()))) == 0:
                continue
        out[key] = {'name': d.get('name_abbreviation') or '', 'html': re.sub(r" data-blocks='[^']*'", '', z.read(h).decode('utf-8'))}
    with gzip.open(path + '.tmp', 'wt', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
    os.replace(path + '.tmp', path)
    return len(out)


def do_fetch(n):
    os.makedirs(HTML_DIR, exist_ok=True)
    tg = pick_targets(n)
    byvol = collections.defaultdict(dict)
    for c, (v, p) in tg:
        byvol[v][f'{v} U.S. {p}'] = c['n']
    print(len(tg), 'target cases in', len(byvol), 'volumes', flush=True)
    done = 0
    with ThreadPoolExecutor(3) as ex:
        for (v, r) in zip(byvol, ex.map(lambda v: fetch_volume(v, byvol[v]), list(byvol))):
            done += 1
            if r in ('failed', 'missing') or done % 20 == 0:
                print(done, '/', len(byvol), 'vol', v, r, flush=True)
    print('done', flush=True)


# ---------------------------------------------------------------- parse the HTML

class Para:
    def __init__(self, flag=0):
        self.buf = []
        self.n = 0
        self.stars, self.notes, self.ital, self.flag = [], [], [], flag
        self.open_i = []

    def add(self, s):
        for ch in s:
            if ch.isspace():
                if self.n == 0 or self.buf[-1] == ' ':
                    continue
                ch = ' '
            self.buf.append(ch)
            self.n += 1

    def text(self):
        return ''.join(self.buf).rstrip()


class OpParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ops = []          # {type, author, paras:[Para], marks:[fn ids in order]}
        self.fn = {}           # footnote id -> (label, [Para])
        self.cur = None        # current opinion
        self.para = None
        self.stack = []        # paragraph contexts saved while inside an aside
        self.fnid = None
        self.fnparas = None
        self.fnlabel = ''
        self.bq = 0
        self.skip_a = 0
        self.author_p = False
        self.tagstack = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class', '') or ''
        if tag == 'article' and 'opinion' in cls.split():
            self.cur = {'type': a.get('data-type', 'other'), 'author': '', 'paras': [], 'marks': []}
            self.ops.append(self.cur)
            return
        if self.cur is None:
            return
        if tag == 'aside' and 'footnote' in cls.split():
            self.stack.append((self.para, self.bq))
            self.para, self.bq = None, 0
            self.fnid, self.fnparas, self.fnlabel = a.get('id', ''), [], a.get('data-label', '')
            return
        if tag == 'blockquote':
            self.bq += 1
        elif tag in ('p', 'h1', 'h2', 'h3', 'h4'):
            self.flush()
            self.para = Para(1 if self.bq else 0)
            self.author_p = 'author' in cls.split()
        elif tag in ('em', 'i') and self.para is not None:
            self.para.open_i.append(self.para.n)
        elif tag == 'a':
            href = a.get('href', '') or ''
            if 'page-label' in cls.split():
                if self.fnid is None and self.para is not None and a.get('data-label'):
                    self.para.stars.append([self.para.n, a['data-label']])
                self.skip_a += 1
            elif 'footnotemark' in cls.split():
                if self.para is not None and self.fnid is None:
                    fid = href[1:] if href.startswith('#') else ''
                    self.para.notes.append([self.para.n, fid])
                    self.cur['marks'].append(fid)
                self.skip_a += 1
            elif href.startswith('#ref_'):
                self.skip_a += 1
            else:
                self.tagstack.append(None)
                return
            self.tagstack.append('skip')
            return
        elif tag == 'br' and self.para is not None:
            self.para.add(' ')

    def handle_endtag(self, tag):
        if self.cur is None:
            return
        if tag == 'a':
            if self.tagstack and self.tagstack.pop() == 'skip':
                self.skip_a -= 1
        elif tag in ('em', 'i') and self.para is not None and self.para.open_i:
            s = self.para.open_i.pop()
            if self.para.n > s:
                self.para.ital.append([s, self.para.n])
        elif tag == 'blockquote':
            self.flush()
            self.bq = max(0, self.bq - 1)
        elif tag in ('p', 'h1', 'h2', 'h3', 'h4'):
            self.flush()
        elif tag == 'aside' and self.fnid is not None:
            self.flush()
            self.fn[self.fnid] = (self.fnlabel, self.fnparas)
            self.fnid = None
            self.para, self.bq = self.stack.pop() if self.stack else (None, 0)

    def flush(self):
        p = self.para
        self.para = None
        if p is None or self.cur is None:
            return
        t = p.text()
        if not t:
            return
        if self.author_p and not self.cur['author'] and self.fnid is None:
            self.cur['author'] = t
        self.author_p = False
        for sp in (p.stars, p.notes):   # clamp marks that sit past the trimmed end
            for m in sp:
                m[0] = min(m[0], len(t))
        p.ital = [[s, min(e, len(t))] for s, e in p.ital if s < len(t)]
        if self.fnid is not None:
            self.fnparas.append(p)
        else:
            self.cur['paras'].append(p)

    def handle_data(self, data):
        if self.cur is not None and self.para is not None and not self.skip_a:
            self.para.add(data)


# ---------------------------------------------------------------- citations and links

NOM = {'Dall.': 0, 'Cranch': 4, 'Wheat.': 13, 'Pet.': 25, 'How.': 41, 'Black': 65, 'Wall.': 67}
RX_REP = re.compile(r"\b(\d{1,3}) (U\. ?S\.|S\. ?Ct\.|L\. ?Ed\.(?: ?2d)?|Dall\.|Cranch|Wheat\.|Pet\.|How\.|Black|Wall\.) (\d{1,4})\b(?:, (\d{1,4})(?!\d))?")
RX_USC = re.compile(r"\b(\d{1,2}) U\. ?S\. ?C\. ?(?:§§? ?|Â§ ?)(\d{1,5}[A-Za-z]?)")
ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth', 'Thirteenth',
       'Fourteenth', 'Fifteenth', 'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth']
ORD += ['Twenty-' + x for x in ORD[:7]]
RX_AMD = re.compile(r"(?:(?:§|[Ss]ection) ?(\d) of (?:the )?)?\b(" + '|'.join(ORD) + r") Amendment\b")
ROM = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7}
RX_ART = re.compile(r"\bArt(?:icle|\.) (VII|VI|IV|V|III|II|I)\b,? (?:§|Section) ?(\d{1,2})(?:,? (?:cl\.|[Cc]lause) ?(\d{1,2}))?")
SENT = re.compile(r"(?<![A-Z])(?<!\bv)(?<!\bNo)(?<!\bMr)(?<!\bSt)(?<!\bCo)(?<!\bCorp)(?<!\bInc)(?<!\bU\.S)(?<!\bU\. S)(?<!\bCt)(?<!\bEd)[.?!][\"”’)\]]* +")


class Linker:
    def __init__(self):
        cases = load_js('docs/data/scotus.js', 'cases')
        self.case = {c['id']: c for c in cases}
        cit = collections.defaultdict(list)
        for c in cases:
            if c.get('cit') and not c.get('sp'):
                cit[norm_cite(c['cit'])].append(c['id'])
        self.by_cit = {k: v[0] for k, v in cit.items() if len(v) == 1 and not k.startswith('___')}
        self.parallel = {}
        for f in glob.glob('data/raw/cap/vol/*.json'):
            for r in json.load(open(f, encoding='utf-8')):
                cs = [norm_cite(x) for x in r.get('cites') or []]
                tgt = next((self.by_cit[x] for x in cs if x in self.by_cit), None)
                if tgt:
                    for x in cs:
                        if x not in self.by_cit:
                            self.parallel.setdefault(x, tgt)
        self.units = {u['id'] for u in load_js('docs/data/constitution.js', 'units')}
        self.statutes = []
        self.usc = {}
        self.named = []
        for s in load_js('docs/data/statutes.js', 'statutes'):
            ps = re.findall(r'(\d{1,2}) U\.S\.C\. § (\d{1,5}[A-Za-z]?)', s['n'])
            if ps:
                for t, sec in ps:
                    self.usc.setdefault((t, sec), s['id'])
            elif not s['n'].startswith('Title '):   # "Title VII" etc. is ambiguous between Acts
                self.named.append((re.compile(r'\b' + re.escape(s['n']) + r'\b'), s['id']))
        D = load_js('site-data/articles/articles.js')
        self.am = bc.ArticleMatcher(D['articles'])
        self.art = {a['id']: a for a in D['articles']}

    def resolve(self, vol, rep, page):
        if rep in NOM:
            key = f'{int(vol) + NOM[rep]} U.S. {page}'
        elif rep.startswith('U'):
            key = f'{vol} U.S. {page}'
        elif rep.startswith('S'):
            key = f'{vol} S. Ct. {page}'
        else:
            key = f'{vol} L. Ed.{" 2d" if "2d" in rep else ""} {page}'
        if key in self.by_cit:
            return 'c', self.by_cit[key], key
        if key in self.parallel:
            return 'c', self.parallel[key], key
        return 'x', key, key

    def find(self, text, year, self_id):
        out = []
        taken = []

        def free(s, e):
            return not any(s < b and a < e for a, b in taken)

        def put(s, e, typ, tgt, pin=''):
            if free(s, e):
                taken.append((s, e))
                out.append([s, e, typ, tgt, pin])

        for m in RX_REP.finditer(text):
            typ, tgt, key = self.resolve(m.group(1), m.group(2), m.group(3))
            if typ == 'c' and tgt == self_id:
                continue
            pin = m.group(4) or ''
            if pin and not (int(m.group(3)) <= int(pin) < int(m.group(3)) + 1500):
                pin = ''
            end = m.end() if pin else m.end(3)
            put(m.start(), end, typ, tgt, pin)
        for m in RX_USC.finditer(text):
            sid = self.usc.get((m.group(1), m.group(2)))
            if sid:
                put(m.start(), m.end(), 's', sid)
        for rx, sid in self.named:
            for m in rx.finditer(text):
                put(m.start(), m.end(), 's', sid)
        for m in RX_AMD.finditer(text):
            n = ORD.index(m.group(2)) + 1
            sec = m.group(1)
            cand = [f'am{n}s{sec}'] if sec else []
            cand += [f'am{n}', f'am{n}s1']
            u = next((x for x in cand if x in self.units), None)
            if u:
                put(m.start(), m.end(), 'k', u)
        for m in RX_ART.finditer(text):
            before = text[max(0, m.start() - 22):m.start()]
            if re.search(r'Const\.?,? ?$', before) and not re.search(r'U\. ?S\. Const\.?,? ?$', before):
                continue
            u = f'a{ROM[m.group(1)]}s{m.group(2)}c{m.group(3) or 1}'
            if u in self.units:
                put(m.start(), m.end(), 'k', u)
        for m in bc.CITE.finditer(text):
            k = re.sub(r"[\s.&']", '', m.group(2)).lower()
            j = bc.ABBR.get(k)
            if not j:
                continue
            a = self.am.find(j, int(m.group(1)), int(m.group(3)), text[max(0, m.start() - 220):m.start()], year)
            if a:
                put(m.start(), m.end(), 'a', a['id'])
        out.sort()
        for c in out:   # start of the sentence the citation sits in
            last = 0
            for sm in SENT.finditer(text, max(0, c[0] - 700), c[0]):
                last = sm.end()
            c.append(last if last else 0)
        return out


def para_json(p, lk, year, self_id, fnidx):
    t = p.text()
    notes = [[o, fnidx[f]] for o, f in p.notes if f in fnidx]
    return [t, p.stars, notes, p.ital, lk.find(t, year, self_id), p.flag]


OPTYPE = {'majority': 'majority', 'concurrence': 'concurrence', 'dissent': 'dissent', 'plurality': 'plurality',
          'concurring-in-part-and-dissenting-in-part': 'part', 'concurring-in-part': 'part', 'dissenting-in-part': 'part',
          'unanimous': 'majority', 'per curiam': 'percuriam'}


def author_label(s):
    s = re.sub(r'\s+', ' ', s).strip(' ,.')
    return s[:90]


def parse_case(htmltxt, c, lk):
    p = OpParser()
    p.feed(htmltxt)
    year = int((c.get('dec') or '0')[:4]) or None
    ops = []
    for o in p.ops:
        if not o['paras']:
            continue
        idx, fns = {}, []
        for fid in o['marks']:
            if fid in p.fn and fid not in idx:
                idx[fid] = len(fns)
                fns.append(fid)
        paras = [para_json(x, lk, year, c['id'], idx) for x in o['paras']]
        fn = [[p.fn[f][0], [para_json(x, lk, year, c['id'], {}) for x in p.fn[f][1]]] for f in fns]
        ops.append({'k': OPTYPE.get(o['type'], 'other'), 'a': author_label(o['author']), 'p': paras, 'fn': fn})
    # CAP sometimes cuts one opinion in two when the author line wraps ("Justice Breyer, with whom Justice Stevens, Justice" /
    # "Souter, and Justice Ginsburg join, dissenting."): a stub of at most two short paragraphs followed by the same kind merges
    merged = []
    for i, o in enumerate(ops):
        if i + 1 < len(ops) and ops[i + 1]['k'] == o['k'] and len(o['p']) <= 2 and sum(len(q[0]) for q in o['p']) < 200 and not o['fn'] \
                and not o['p'][-1][0].rstrip().endswith(('.', '!', '?', '”', '"')):
            ops[i + 1]['a'] = author_label(o['a'] + ' ' + ops[i + 1]['a'])
            continue
        merged.append(o)
    return merged


def do_build(n):
    os.makedirs(OUT_DIR, exist_ok=True)
    lk = Linker()
    tg = pick_targets(n)
    by_cite = {}
    for f in glob.glob(f'{HTML_DIR}/us-*.json.gz'):
        by_cite.update(json.load(gzip.open(f, 'rt', encoding='utf-8')))
    ids, tot, nlinks, ncase = [], 0, collections.Counter(), 0
    for c, (v, pg) in tg:
        rec = by_cite.get(f'{v} U.S. {pg}')
        if not rec:
            continue
        ops = parse_case(rec['html'], c, lk)
        if not ops or sum(len(o['p']) for o in ops) < 3:
            continue
        d = {'v': 1, 'cite': f'{v} U.S. {pg}', 'first': pg, 'src': SRC, 'ops': ops}
        __import__('opinion_cleanup').clean_doc(d, 'scotus')   # formatting fixes (PLANS/opinion-text-cleanup.md)
        s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(c['id']) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
        with open(f"{OUT_DIR}/{c['id'].replace('/', '_')}.js", 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        ids.append(c['id'])
        tot += len(s.encode('utf-8'))
        for o in ops:
            for pp in o['p']:
                for ct in pp[4]:
                    nlinks[ct[2]] += 1
    ids.sort()
    with open('docs/data/op-index.js', 'w', encoding='utf-8', newline='') as f:
        f.write('window.OPINION_INDEX=' + json.dumps({'v': 1, 'ids': ids}, separators=(',', ':')) + ';')
    print(len(ids), 'opinions,', round(tot / 1e6, 1), 'MB;', dict(nlinks))


def do_check(ids):
    lk = Linker()
    by_cite = {}
    for f in glob.glob(f'{HTML_DIR}/us-*.json.gz'):
        by_cite.update(json.load(gzip.open(f, 'rt', encoding='utf-8')))
    for i in ids:
        c = lk.case[i]
        rec = by_cite.get(norm_cite(c['cit']))
        print('==', c['n'], c['cit'], bool(rec))
        if not rec:
            continue
        for o in parse_case(rec['html'], c, lk):
            cites = [ct for pp in o['p'] for ct in pp[4]]
            print(' ', o['k'], '|', o['a'], '| paras', len(o['p']), 'fn', len(o['fn']), 'stars', sum(len(pp[1]) for pp in o['p']),
                  'cites', dict(collections.Counter(x[2] for x in cites)))
            shown = 0
            for pp in o['p']:
                for ct in pp[4]:
                    if shown < 12 and ct[2] != 'x':
                        print('     ', ct[2], ct[3], '<-', pp[0][ct[0]:ct[1]], '|', pp[0][max(0, ct[0] - 50):ct[0]].replace('\n', ' '))
                        shown += 1


def do_syllabi():
    """Official syllabus / reporter headnotes from the cached CAP HTML for cases that have no summary on the site (caseindex.js
    has_summary = 0): data/raw/opinions_syl.json {id: {k: 'Syllabus'|'Headnotes', t: text}}, read by build_case_index.py.
    Pages with obvious OCR damage (tbe, tlie, ...) are skipped. Nothing is written by a model."""
    rows = load_js('docs/data/caseindex.js')['n']
    no = {r[0] for r in rows if not r[6]}
    # cases a previous run already gave a syllabus (casesum source label below) stay candidates, so a re-run is stable
    SRC_LABEL = 'U.S. Reports (via Caselaw Access Project)'
    words = collections.Counter()
    for f in glob.glob('docs/data/casesum/*.js'):
        t = open(f, encoding='utf-8').read()
        d = json.loads(t[t.index('Object.assign(window.CASESUM,') + 29:].rstrip().rstrip(';').rstrip(')'))
        for cid, blocks in d.items():
            for lab, src, txt in blocks:
                if src == SRC_LABEL:
                    no.add(cid)
                else:
                    words.update(re.findall(r"[a-z]{3,}", txt.lower()))
    cases = {c['id']: c for c in load_js('docs/data/scotus.js', 'cases') if c['id'] in no}
    by_cite = {}
    for f in glob.glob(f'{HTML_DIR}/*.json.gz'):
        by_cite.update({k: v['html'] for k, v in json.load(gzip.open(f, 'rt', encoding='utf-8')).items()})
    bad = re.compile(r"\b(?:tbe|tlie|tliat|wbich|tbat|ahd|tbis|whicb)\b")
    # OCR check: the site's own clean texts (Oyez summaries, holdings, questions) are the vocabulary; a syllabus whose words
    # fall below 96% known is OCR-damaged (19th-century pages) and is skipped
    vocab = {w for w, n in words.items() if n >= 3}
    def clean(t):
        w = re.findall(r"[a-z]{3,}", t.lower())
        if re.search(r"\*\d|\b[a-z],[a-z]\b|[a-z]-[a-z]{1,3}\b|\b[a-z]\. [a-z]\b", t):   # stray page marks, split words
            return False
        return len(w) >= 20 and sum(x in vocab for x in w) / len(w) >= 0.97 and not re.search(r"[^\x00-\x7f\u2018\u2019\u201c\u201d\u2014\u2013\u00a7]", t)
    out, skipped = {}, collections.Counter()
    for cid, c in cases.items():
        u = us_cite_of(c)
        h = by_cite.get(f'{u[0]} U.S. {u[1]}') if u else None
        if not h:
            continue
        head = h[:h.find('<article')]
        for cls, label in (('syllabus', 'Syllabus'), ('headnotes', 'Headnotes')):
            ps = re.findall(r'<p class="%s"[^>]*>(.*?)</p>' % cls, head, re.S)
            t = '\n'.join(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip() for x in ps).strip()
            if len(t) < 160:
                continue
            if bad.search(t):
                skipped['ocr'] += 1
                continue
            if not clean(t):
                skipped['ocr'] += 1
                continue
            out[cid] = {'k': label, 't': t}
            break
    json.dump(out, open('data/raw/opinions_syl.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(out), 'syllabi/headnotes for', len(no), 'cases without a summary;', dict(skipped))


if __name__ == '__main__':
    if '--syllabi' in sys.argv:
        do_syllabi()
    elif '--fetch' in sys.argv:
        do_fetch(arg('--n', 600))
    elif '--build' in sys.argv:
        do_build(arg('--n', 600))
    elif '--check' in sys.argv:
        do_check([a for a in sys.argv[sys.argv.index('--check') + 1:] if not a.startswith('--')])
    else:
        print(__doc__)
