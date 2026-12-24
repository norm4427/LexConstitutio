"""Build the state administrative code reader (#/code/regs, docs/app-state-regs.js; PLANS/state-regs.md).

Input: the official chapter pages fetch_state_regs.py saved in data/raw/regs/<st>/. One small parser per state turns a
chapter into the same shape; everything after that is shared.

    python scripts/build_state_regs.py nv [mn sd ...] [--check]     # --check: parse and report, write nothing

Output, data/raw/regs/out/<st>/ (uploaded gzipped to r2:opinions/regs/<st>/ by r2_state_regs.py), JSON:
    toc.json           [[group, [[chapter, heading, sections in force, date]]]]
    ch/<chapter>.json  {h, g: group, d: date, n: pages, pre: [items], s: [[section, heading, page, state, subheading]]}
    tx/<chapter>.<page>.json   [[section, authority, [items], [notes]]]   about 120 KB a page, split between sections
    find.json          [[section, heading, chapter]] for the heading search
    auth/<title>.json  {statute section: [[section, heading, chapter]]}: regulations issued under each statute
docs/data/state-regs.json gives each state's name, counts and dates, and the statute titles that have an auth file.

Text is a list of pieces: a string, or [target, words] for a link. Targets are checked against the outlines of the
state codes on the site ("nv18/233B.010") or this code's own sections ("@284.010"); anything else stays plain text.
Items: ["p", pieces, depth], ["h", text], ["fig"] for a picture the page shows and the reader doesn't, and
["row", [cells]]; a cell is its text, or [text, columns, rows] when it spans several.
"""
import copy, html, json, os, re, shutil, sys, urllib.request
from collections import Counter

import lxml.html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'regs')
OUT = os.path.join(RAW, 'out')
INDEX = os.path.join(ROOT, 'docs', 'data', 'state-regs.json')
CODE = 'https://statutes.lexconstitutio.com/usc/data/'
PAGE = 120_000
CHECK = '--check' in sys.argv

INFO = {
    'nv': {'state': 'Nevada', 'name': 'Nevada Administrative Code', 'cite': 'Nev. Admin. Code', 'sec': '§ ', 'ch': 'Chapter',
           'by': 'Nevada Legislative Counsel Bureau', 'home': 'https://www.leg.state.nv.us/NAC/CHAPTERS.html',
           'url': 'https://www.leg.state.nv.us/NAC/NAC-{c3}.html', 'short': 'NAC', 'min': [380, 13000]},
    'mn': {'state': 'Minnesota', 'name': 'Minnesota Rules', 'cite': 'Minn. R.', 'sec': '', 'ch': 'Chapter',
           'by': 'Minnesota Office of the Revisor of Statutes', 'home': 'https://www.revisor.mn.gov/rules/',
           'url': 'https://www.revisor.mn.gov/rules/{c}/', 'short': 'Minn. R.', 'min': [400, 9000]},
    'sd': {'state': 'South Dakota', 'name': 'Administrative Rules of South Dakota', 'cite': 'S.D. Admin. R.', 'sec': '', 'ch': 'Chapter',
           'by': 'South Dakota Legislative Research Council', 'home': 'https://sdlegislature.gov/Rules/Administrative',
           'url': 'https://sdlegislature.gov/Rules?Rule={c}', 'short': 'ARSD', 'min': [1000, 8000]},
    'sc': {'state': 'South Carolina', 'name': 'South Carolina Code of State Regulations', 'cite': 'S.C. Code Ann. Regs.', 'sec': '', 'ch': 'Chapter',
           'by': 'South Carolina Legislative Council', 'home': 'https://www.scstatehouse.gov/coderegs/statmast.php',
           'url': 'https://www.scstatehouse.gov/coderegs/statmast.php', 'short': 'S.C. Regs.', 'min': [100, 5500]},
    'ia': {'state': 'Iowa', 'name': 'Iowa Administrative Code', 'cite': 'Iowa Admin. Code', 'sec': 'r. ', 'ch': 'Chapter',
           'by': 'Iowa Legislature', 'home': 'https://www.legis.iowa.gov/law/administrativeRules/agencies',
           'url': 'https://www.legis.iowa.gov/law/administrativeRules/agencies', 'short': 'IAC', 'min': [1200, 7000]},
    'ky': {'state': 'Kentucky', 'name': 'Kentucky Administrative Regulations', 'cite': 'Ky. Admin. Regs.', 'sec': '', 'ch': '',
           'by': 'Kentucky Legislative Research Commission', 'home': 'https://apps.legislature.ky.gov/law/kar/titles',
           'url': 'https://apps.legislature.ky.gov/law/kar/titles/{ky}', 'short': 'KAR', 'min': [400, 2000]},
    'nc': {'state': 'North Carolina', 'name': 'North Carolina Administrative Code', 'cite': 'N.C. Admin. Code', 'sec': '', 'ch': '',
           'by': 'North Carolina Office of Administrative Hearings', 'home': 'http://reports.oah.state.nc.us/ncac.asp',
           'url': 'http://reports.oah.state.nc.us/ncac.asp', 'short': 'NCAC', 'min': [500, 8000]},
    'la': {'state': 'Louisiana', 'name': 'Louisiana Administrative Code', 'cite': 'La. Admin. Code', 'sec': '', 'ch': 'Chapter',
           'by': 'Louisiana Office of the State Register', 'home': 'https://www.doa.la.gov/doa/osr/louisiana-administrative-code/',
           'url': 'https://www.doa.la.gov/doa/osr/louisiana-administrative-code/', 'short': 'LAC', 'min': [3000, 22000]},
    'nd': {'state': 'North Dakota', 'name': 'North Dakota Administrative Code', 'cite': 'N.D. Admin. Code', 'sec': '§ ', 'ch': 'Chapter',
           'by': 'North Dakota Legislative Council', 'home': 'https://ndlegis.gov/agency-rules/north-dakota-administrative-code',
           'url': 'https://ndlegis.gov/information/acdata/pdf/{c}.pdf', 'short': 'NDAC', 'min': [1700, 10000]},
    'in': {'state': 'Indiana', 'name': 'Indiana Administrative Code', 'cite': 'Ind. Admin. Code', 'sec': '', 'ch': '',
           'by': 'Indiana Legislative Services Agency', 'home': 'https://iar.iga.in.gov/code/current',
           'url': 'https://iar.iga.in.gov/code/current/{iac}', 'short': 'IAC', 'min': [700, 12000]},
    'mi': {'state': 'Michigan', 'name': 'Michigan Administrative Code', 'cite': 'Mich. Admin. Code', 'sec': '', 'ch': '',
           'by': 'Michigan Office of Administrative Hearings and Rules', 'home': 'https://ars.apps.lara.state.mi.us/AdminCode/AdminCode',
           'url': 'https://ars.apps.lara.state.mi.us/AdminCode/AdminCode', 'short': 'Mich. Admin. Code', 'min': [700, 12000]},
    'wv': {'state': 'West Virginia', 'name': 'West Virginia Code of State Rules', 'cite': 'W. Va. Code R.', 'sec': '§ ', 'ch': 'Series',
           'by': 'West Virginia Secretary of State', 'home': 'https://apps.sos.wv.gov/adlaw/csr/',
           'url': 'https://apps.sos.wv.gov/adlaw/csr/rule.aspx?rule={wv}', 'short': 'CSR', 'min': [1300, 9000]},
    'mo': {'state': 'Missouri', 'name': 'Missouri Code of State Regulations', 'cite': 'Mo. Code Regs. Ann.', 'sec': '', 'ch': '',
           'by': 'Missouri Secretary of State', 'home': 'https://www.sos.mo.gov/adrules/csr/csr',
           'url': 'https://www.sos.mo.gov/adrules/csr/csr', 'short': 'CSR', 'min': [600, 5000]},
    'mt': {'state': 'Montana', 'name': 'Administrative Rules of Montana', 'cite': 'Mont. Admin. R.', 'sec': '', 'ch': 'Chapter',
           'by': 'Montana Secretary of State', 'home': 'https://rules.mt.gov/browse/collections/aec52c46-128e-4279-9068-8af5d5432d74',
           'url': 'https://rules.mt.gov/browse/collections/aec52c46-128e-4279-9068-8af5d5432d74', 'short': 'ARM', 'min': [250, 6000]},
    'nh': {'state': 'New Hampshire', 'name': 'New Hampshire Code of Administrative Rules', 'cite': 'N.H. Code Admin. R.', 'sec': '', 'ch': '',
           'by': 'New Hampshire Office of Legislative Services', 'home': 'https://gc.nh.gov/rules/about_rules/listagencies.aspx',
           'url': 'https://gc.nh.gov/rules/about_rules/listagencies.aspx', 'short': 'N.H. Admin. R.', 'min': [500, 12000]},
    'ri': {'state': 'Rhode Island', 'name': 'Rhode Island Code of Regulations', 'cite': '', 'sec': '', 'ch': '',
           'by': 'Rhode Island Department of State', 'home': 'https://rules.sos.ri.gov/Organizations',
           'url': 'https://rules.sos.ri.gov/regulations/Part/{ri}', 'short': 'RICR', 'min': [1000, 8000]},
    'ar': {'state': 'Arkansas', 'name': 'Code of Arkansas Rules', 'cite': '', 'sec': '', 'ch': '',
           'by': 'State of Arkansas', 'home': 'https://codeofarrules.arkansas.gov/',
           'url': 'https://codeofarrules.arkansas.gov/', 'short': 'CAR', 'min': [600, 9000]},
    'ut': {'state': 'Utah', 'name': 'Utah Administrative Code', 'cite': 'Utah Admin. Code', 'sec': '', 'ch': '',
           'by': 'Utah Office of Administrative Rules', 'home': 'https://adminrules.utah.gov/',
           'url': 'https://adminrules.utah.gov/', 'short': 'Utah Admin. Code', 'min': [2200, 15000]},
    'de': {'state': 'Delaware', 'name': 'Delaware Administrative Code', 'cite': '', 'sec': '', 'ch': '',
           'by': 'Delaware Registrar of Regulations', 'home': 'https://regulations.delaware.gov/AdminCode',
           'url': 'https://regulations.delaware.gov/AdminCode/{de}', 'short': 'DE Admin. Code', 'min': [1000, 5000]},
}


def squash(s):
    return re.sub(r'\s+', ' ', s or '').strip()


# ---------------------------------------------------------------- statute sections on the site, for links
class Statutes:
    """Which sections each state code on the site has: key(section) -> "nv18/233B.010" or None."""

    def __init__(self, st, only=None):      # only: one title, where section numbers repeat from code to code
        self.st, self.keys = st, {}
        d = os.path.join(RAW, 'codes')
        os.makedirs(d, exist_ok=True)

        def load(name):
            p = os.path.join(d, name + '.js')
            if not os.path.exists(p):
                req = urllib.request.Request(CODE + name + '.js', headers={'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                if data[:2] == b'\x1f\x8b':
                    import gzip
                    data = gzip.decompress(data)
                with open(p, 'wb') as f:
                    f.write(data)
            with open(p, encoding='utf-8') as f:
                return f.read()

        s = load('states')
        self.J = json.loads(s[s.index('=') + 1:].strip().rstrip(';'))[st]
        for x in self.J['titles']:
            if x['t'].endswith('cons') or only and x['t'] != only:
                continue
            s = load('t' + x['t'])
            m = re.search(r'\["%s"\]\s*=\s*' % re.escape(x['t']), s)
            tree = json.loads(s[m.end():].strip().rstrip(';'))['tree']
            stack = list(tree)
            while stack:
                n = stack.pop()
                if isinstance(n[3], list):
                    stack.extend(n[3])
                else:
                    self.keys.setdefault(n[0], x['t'])

    def key(self, sec):
        sec = sec.replace('–', '-')
        return f'{self.keys[sec]}/{sec}' if sec in self.keys else None


# ---------------------------------------------------------------- text helpers
SUP = dict(zip('0123456789+-−=()abcdefghijklmnoprstuvwxyz', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ'))


def raise_sup(root):
    """Superscripts as Unicode characters ("ft³", "Usesᵃ"), or "^(...)" when a character has no raised form, so that an
    exponent or a footnote mark never runs into the number or word before it. Ordinals ("1st") stay as they are."""
    for e in list(root.iter('sup')):
        t = re.sub(r'\s+', ' ', e.text_content())
        k = t.strip()
        for c in list(e):
            e.remove(c)
        if k and k.lower() not in ('st', 'nd', 'rd', 'th', '®', '™', '*'):
            up = ''.join(SUP.get(ch, '\0') for ch in k if ch not in ', ')
            t = '^(' + k + ')' if '\0' in up else up
        e.text = t


def pieces(el, link, skip=()):
    """The words of el as [string | [target, words]]. link(href, words) gives a target or None."""
    out = []

    def add(s):
        if not s:
            return
        if out and isinstance(out[-1], str):
            out[-1] += s
        else:
            out.append(s)

    def walk(e):
        if not isinstance(e.tag, str) or e in skip:
            return
        if e.tag == 'a' and e.get('href'):
            words = squash(e.text_content())
            to = link(e.get('href'), words) if words else None
            if to:
                raw = e.text_content()
                add(' ' if raw[:1].isspace() else '')
                out.append([to, words])
                add(' ' if raw[-1:].isspace() else '')
                return
        if e.tag == 'br':
            add('\n')
        add(re.sub(r'\s+', ' ', e.text or ''))
        for c in e:
            walk(c)
            add(re.sub(r'\s+', ' ', c.tail or ''))

    walk(el)
    return tidy(out)


def tidy(ps):
    """Single spaces, no space at either end, no empty strings."""
    res = []
    for p in ps:
        if isinstance(p, str):
            p = re.sub(r'[ \t\xa0\u2002\u2003]+', ' ', p)
            p = re.sub(r' ?\n ?', '\n', p)
            if res and isinstance(res[-1], str):
                res[-1] = re.sub(r'  +', ' ', res[-1] + p)
                continue
        res.append(p)
    if res and isinstance(res[0], str):
        res[0] = res[0].lstrip()
    if res and isinstance(res[-1], str):
        res[-1] = res[-1].rstrip()
    return [p for p in res if p]


def plain(ps):
    return ''.join(p if isinstance(p, str) else p[1] for p in ps)


def cut(ps, n):
    """ps without its first n characters."""
    res = []
    for p in ps:
        w = p if isinstance(p, str) else p[1]
        if n >= len(w):
            n -= len(w)
            continue
        res.append(w[n:] if n else p)
        n = 0
    return tidy(res)


MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

SMALL = {'a', 'an', 'and', 'as', 'at', 'but', 'by', 'for', 'from', 'in', 'into', 'nor', 'of', 'on', 'or', 'the', 'to', 'under', 'with', 'per', 'via'}

ACRONYMS = {'APA', 'DNA', 'HIV', 'AIDS', 'PCB', 'EMS', 'DUI', 'DWI', 'LP', 'USDA', 'EPA', 'HMO', 'GED', 'UCC', 'OSHA'}

def uncap(h, used=frozenset()):
    """An all-capitals heading in title case. used: the words of the chapter's text. A word the text only ever writes in capitals ("PCB", "HIV") keeps them."""
    if not h or h != h.upper() or not re.search('[A-Z]{3}', h):
        return h
    first = [True]

    def word(m):
        w, low = m.group(0), m.group(0).lower()
        start, first[0] = first[0], False
        if re.search(r'\d', w) or re.fullmatch(r'[IVX]{2,}', w):
            return w
        if w in ACRONYMS or len(w) > 1 and low not in SMALL and w in used and low not in used and low.capitalize() not in used:
            return w
        return low if low in SMALL and not start else low[0].upper() + low[1:]
    return re.sub(r"[A-Z0-9][A-Z0-9'’]*", word, h)


def rows(table):
    """The table's own rows as ["row", [cells]]; rows with nothing in them are left out."""
    res = []
    for tr in table.iter('tr'):
        if next(tr.iterancestors('table')) is not table:
            continue
        cells = []
        for td in tr:
            if td.tag not in ('td', 'th'):
                continue
            for b in td.iter('br', 'p'):
                b.tail = ' ' + (b.tail or '')
            t = squash(td.text_content())
            w, h = (int(td.get(k)) if (td.get(k) or '').isdigit() else 1 for k in ('colspan', 'rowspan'))
            cells.append([t, w, h] if w > 1 or h > 1 else t)
        if any(x if isinstance(x, str) else x[0] for x in cells):
            res.append(['row', cells])
    return res


def section(n, h):
    return {'n': n, 'h': squash(h), 'a': [], 'b': [], 'x': [], 'st': '', 'g': ''}


def page(st, c, enc):
    with open(os.path.join(RAW, st, 'ch', c.replace(':', '-') + '.html'), 'rb') as f:
        data = f.read()
    if enc == 'utf-16':
        enc = 'utf-8' if data[1:2] != b'\0' else 'utf-16-le'
    s = data.decode(enc, 'replace').lstrip('\ufeff')
    s = re.sub(r'<\?xml[^>]*\?>', '', s)
    if st == 'sd':   # the chapter and each of its sections are whole HTML documents, one after another
        s = re.sub(r'<head\b.*?</head>|<style\b.*?</style>|<!--.*?-->', '', s, flags=re.S | re.I)
        s = '<html><body>' + re.sub(r'</?(?:html|body)\b[^>]*>|<!DOCTYPE[^>]*>', '', s, flags=re.I) + '</body></html>'
    doc = lxml.html.document_fromstring(s)
    raise_sup(doc)
    return doc


# ---------------------------------------------------------------- Nevada: Word pages with a class per kind of paragraph
def nevada(c, codes):
    doc = page('nv', c, 'cp1252')

    def link(href, words):
        m = re.search(r'#(N[AR][CS])(\d+[A-Z]*)Sec([0-9A-Z]+)', href)
        if not m:
            return None
        # "#NAC284Sec0525" -> 284.0525; chapter numbers are zero-padded in the anchors
        sec = f"{m.group(2).lstrip('0') or '0'}.{m.group(3)}"
        if m.group(1) == 'NAC':
            return None if 'Repealed' in href else '@' + sec
        return codes.key(sec)

    secs, pre, cur, sub, started = [], [], None, [], False
    fresh = []     # subheadings seen since the last section: they open the next one
    head = ''
    for el in doc.body.iter('p', 'table', 'img'):
        if el.tag != 'table' and any(True for _ in el.iterancestors('table')):
            continue
        if el.tag == 'table':
            if any(True for _ in el.iterancestors('table')):
                continue
            if started and cur:
                cur['b'] += rows(el)
                cur['b'] += [['fig']] * (1 if el.find('.//img') is not None else 0)
            continue
        if el.tag == 'img':
            if cur:
                cur['b'].append(['fig'])
            continue
        cls = (el.get('class') or '').lower()
        t = squash(el.text_content())
        if cls == 'chapter':
            head = head or t
            continue
        if not t or cls.startswith('msotoc') or cls in ('tocnote', 'toc1', 'styletoc1before0pt'):
            continue
        mark = el.find('.//span[@class="NACSection"]')
        name = next((a.get('name') for a in el.iter('a') if re.match(r'NAC\d+[A-Z]*Sec', a.get('name') or '')), None)
        if mark is not None and name:
            started = True
            m = re.match(r'NAC\s*([0-9A-Z]+\.[0-9A-Z]+)', t)
            if not m:
                raise ValueError(f'NAC {c}: section line {t[:80]!r}')
            lead = [x for x in el.iter('span') if x.get('class') == 'NACLead']
            auth = [x for x in el.iter('span') if x.get('class') == 'NRSAuthority']
            cur = section(m.group(1), ' '.join(plain(pieces(x, lambda *_: None, set(auth))) for x in lead))
            q = re.search(r'\s*\(\s*(?:NRS|Const)\b[^()]*\)?\s*$', cur['h'])   # some headings run on into the authority
            if q:
                cur['h'] = cur['h'][:q.start()]
                if not auth:
                    a = [p for x in lead for p in pieces(x, link)]
                    cur['a'] += cut(a, plain(a).rfind('('))
            for x in auth:
                cur['a'] += pieces(x, link)
            cur['a'] = tidy([p if not isinstance(p, str) else re.sub(r'[()]', '', p) for p in cur['a']])
            body = pieces(el, link, set(lead) | set(auth))
            n = re.match(r'\s*NAC\s*[0-9A-Z]+\.[0-9A-Z]+\s*', plain(body))
            body = cut(body, n.end())
            if body:
                cur['b'].append(['p', body, 0])
            cur['g'] = ' · '.join(sub) if fresh else ''
            fresh = []
            secs.append(cur)
            continue
        if cls in ('docheading', 'docheading2'):
            if cls == 'docheading':
                sub = [t]
            else:
                sub = (sub[:1] if sub and not (len(sub) == 1 and sub[0] == t) else []) + [t]
            fresh = sub
            continue
        ps = pieces(el, link)
        if not started:
            if cls in ('nacbody', 'nacreview', 'nactable') and not re.match(r'\[(Rev\.|NAC-)', t):
                pre.append(['p', ps, 0])
            continue
        if cls in ('nacsource', 'nacreview', 'sourcenote'):
            cur['x'].append(ps)
        else:
            m = re.match(r'(?:\d+\.\s*)?\((\w{1,4})\)', t)
            depth = 0 if not m else 2 if m.group(1).isdigit() else 1
            cur['b'].append(['p', ps, depth])
    m = re.match(r'CHAPTER\s+[0-9A-Z]+\s*[-–—]\s*(.*)', head)
    for s in secs:
        if not s['b'] and re.search(r'\b(Repealed|Replaced|Reserved)\b', s['h']):
            s['st'] = 'gone'
    return m.group(1) if m else head, pre, secs


# ---------------------------------------------------------------- Minnesota: a div per part, subpart and item
def minnesota(c, codes):
    doc = page('mn', c, 'utf-8')

    def link(href, words):
        m = re.search(r'/rules/(\d{4}[A-Z]?\.\d+)', href)
        if m:
            return '@' + m.group(1)
        m = re.search(r'/statutes/(?:cite/|\?id=)([0-9A-Z]+\.[0-9A-Z]+)', href)
        return codes.key(m.group(1)) if m else None

    secs, cur, sub = [], None, ''
    title = ''

    def body(el, depth, into, lead=''):
        """Paragraphs of a part, subpart or item; its number ("A.", "Subpart 1.") opens the first one."""
        for k in el:
            if not isinstance(k.tag, str) or (k.tag == 'a' and 'permalink' in (k.get('class') or '')):
                continue
            kc = k.get('class') or ''
            if k.tag == 'h1':
                continue
            if k.tag in ('h2', 'h3', 'h4', 'h5', 'h6') and (kc.endswith('_no') or kc.startswith('headnote')):
                lead = squash(lead + ' ' + k.text_content())
            elif k.tag == 'div':
                if lead:
                    into.append(['p', [lead], depth])
                    lead = ''
                deeper = kc.split(' ')[0] in ('item', 'subitem', 'unit', 'subunit')
                body(k, depth + 1 if deeper else depth, into)
            elif k.tag == 'table':
                if lead:
                    into.append(['p', [lead], depth])
                    lead = ''
                into += rows(k)
                if k.find('.//img') is not None:
                    into.append(['fig'])
            elif k.tag == 'img':
                into.append(['fig'])
            elif k.tag in ('ul', 'ol', 'dl', 'center', 'blockquote'):
                body(k, depth, into)
            else:
                ps = pieces(k, link)
                if lead:
                    ps = tidy([lead + ' '] + ps)
                    lead = ''
                if ps:
                    into.append(['h', plain(ps)] if k.tag in ('h2', 'h3', 'h4', 'h5', 'h6') else ['p', ps, depth])
                if k.find('.//img') is not None:
                    into.append(['fig'])
        if lead:
            into.append(['p', [lead], depth])

    for el in doc.iter('div', 'h1'):
        cls = el.get('class') or ''
        if el.tag == 'h1':
            if cls == 'fgh':
                sub = squash(el.text_content())
            continue
        i = el.get('id') or ''
        if cls.split(' ')[0] == 'part' and i.startswith('rule.'):
            n = i[5:]
            h1 = el.find('h1')
            h = squash(h1.text_content()) if h1 is not None else ''
            cur = section(n, re.sub(r'^%s\s*' % re.escape(n), '', h).rstrip('.'))
            body(el, 0, cur['b'])
            cur['g'], sub = sub, ''
            if 'repealed' in (h1.get('class') if h1 is not None and h1.get('class') else ''):
                cur['st'] = 'gone'
                cur['h'] = cur['h'] or squash(' '.join(plain(b[1]) for b in cur['b'] if b[0] == 'p')).strip('[]')
                cur['b'] = []
            secs.append(cur)
        elif cur and i.startswith('rule.') and cls in ('stat_auth', 'history', 'published'):
            ps = []
            for p in el.findall('p'):
                ps += pieces(p, link)
            if cls == 'stat_auth':
                cur['a'] = tidy(ps)
            elif ps:
                cur['x'].append(tidy([{'history': 'History: ', 'published': 'Published electronically: '}[cls]] + ps))
    return title, [], secs


# ---------------------------------------------------------------- South Dakota: two generations of Word export
def dakota(c, codes):
    doc = page('sd', c, 'utf-16')

    def link(href, words):
        m = re.search(r'Rule=(\d+:\d+:\d+:\d+(?:\.\d+)*)', href)
        if m:
            return '@' + ('0' if m.group(1)[1] == ':' else '') + m.group(1)
        m = re.search(r'Statute=([0-9A-Z]+-[0-9A-Z]+-[0-9.]+)', href)
        return codes.key(m.group(1).rstrip('.')) if m else None

    want = re.compile(r'0?(\d+:\d+:\d+:\d+(?:\.\d+)*)\s*\.(?!\d)\s*(.*)', re.S)
    art = c.lstrip('0')
    title, secs, cur, note = '', [], None, False
    for el in doc.body.iter('p', 'table', 'img'):
        if el.tag != 'table' and any(True for _ in el.iterancestors('table')):
            continue
        if el.tag == 'table':
            if cur and not any(True for _ in el.iterancestors('table')):
                cur['b'] += rows(el)
            continue
        if el.tag == 'img':
            if cur:
                cur['b'].append(['fig'])
            continue
        ps = pieces(el, link)
        t = squash(plain(ps))
        if not t:
            continue
        m = want.match(t)
        if m and m.group(1).startswith(art + ':'):
            n = m.group(1)
            rest = m.group(2)
            # the heading runs to the first full stop that ends a sentence ("Felons to be rejected -- Misdemeanants to be reviewed.")
            e = re.search(r'(?<!\bU\.S)(?<!\b[A-Z])(?<!\bNo)(?<!\bSt)\.["”]?(?=\s|$|[A-Z][a-z])', rest)
            h = rest[:e.end()] if e else rest
            cur, note = section('%s:%s' % (c, n[len(art) + 1:]), h.rstrip('.')), False
            h, words = h.rstrip(), squash(plain(ps))
            if h and words != plain(ps):   # a line break inside the heading
                ps = tidy([re.sub(r'\s+', ' ', p) if isinstance(p, str) else p for p in ps])
            at = plain(ps).find(h) + len(h) if h else len(words)
            b = cut(ps, at)
            if b:
                cur['b'].append(['p', b, 0])
            if re.match(r'(Repealed|Transferred|Reserved|Superseded)\b', h) or re.search(r'\b(Repealed|Transferred|Superseded)\.?$', h):
                cur['st'] = 'gone'
            secs.append(cur)
            continue
        if not cur:
            if not re.match(r'(CHAPTER\b|Section$|\d+:\d+)', t) and not title:
                title = t
            continue
        k = re.match(r'(Source|General Authority|Law Implemented|Authority|Note|Cross-References?|Reference|References)\s*:\s*', t)
        if k:
            note = True
            if k.group(1) in ('General Authority', 'Authority'):
                cur['a'] = tidy(cur['a'] + cut(ps, len(k.group(0))))
            else:
                cur['x'].append(ps)
        elif note and not re.match(r'\s*(Appendix|APPENDIX)', t):
            cur['x'].append(ps)
        else:
            m = re.match(r'\((\w{1,4})\)', t)
            cur['b'].append(['p', ps, 0 if not m else 1 if m.group(1).isdigit() else 2])
    for s in secs:
        if [plain(b[1]) for b in s['b'] if b[0] == 'p'] in (['Repealed.'], ['Transferred.'], ['Reserved.']) and len(s['b']) == 1:
            s['h'], s['b'], s['st'] = f"{s['h']}. {plain(s['b'][0][1]).rstrip('.')}", [], 'gone'
        # older sections print their citations without links
        s['a'] = cited(s['a'], codes)
        s['b'] = [[b[0], cited(b[1], codes), b[2]] if b[0] == 'p' else b for b in s['b']]
        s['x'] = [cited(x, codes) for x in s['x']]
    return title, [], secs


def cited(ps, codes):
    """South Dakota: "2:01:02:02" links to the rule; "SDCL 23-3-42" and the numbers listed after it to the statute."""
    res, sdcl = [], False
    for p in ps:
        if not isinstance(p, str):
            res.append(p)
            sdcl = p[0][0] != '@'
            continue
        p = re.sub(r'^(Source|Law Implemented):(?=\S)', r'\1: ', p)
        at = 0
        for m in re.finditer(r'(SDCL\s+(?:§+\s*)?)|(?<![\d:.-])(\d+:\d+:\d+:\d+(?:\.\d+)*)(?![\d:])|(?<![\d:.-])(\d+[A-Z]?-\d+[A-Z]?-\d+(?:\.\d+)?)(?![\d-])|(;|\bchapters?\b)', p):
            if m.group(1):
                sdcl = True
            elif m.group(4):
                sdcl = False
            else:
                to = '@' + '0' * (m.group(2).index(':') == 1) + m.group(2) if m.group(2) else codes.key(m.group(3)) if sdcl else None
                if to:
                    res += [p[at:m.start()], [to, m.group(0)]]
                    at = m.end()
        res.append(p[at:])
    return tidy([x for x in res if x])


# ---------------------------------------------------------------- South Carolina: Word files, tabs for depth
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def wtext(p):
    out = []
    for e in p.iter(W + 't', W + 'tab', W + 'br', W + 'noBreakHyphen', W + 'r'):
        if e.tag == W + 'r':
            v = e.find(W + 'rPr/' + W + 'vertAlign')
            raised = v is not None and v.get(W + 'val') == 'superscript'
        elif e.tag == W + 't':
            t = e.text or ''
            k = t.strip()
            if raised and k and k.lower() not in ('st', 'nd', 'rd', 'th', '®', '™', '*'):
                up = ''.join(SUP.get(ch, '\0') for ch in k if ch not in ', ')
                t = '^(' + k + ')' if '\0' in up else up
            out.append(t)
        elif e.tag == W + 'tab':
            if e.getparent().tag == W + 'r':   # not a tab stop in the paragraph's settings
                out.append('\t')
        else:
            out.append('-' if e.tag == W + 'noBreakHyphen' else ' ')
    return ''.join(out)


def carolina(c, codes):
    import glob, zipfile
    from lxml import etree
    files = [os.path.join(RAW, 'sc', 'ch', c + '.docx')]
    if c == '61':
        files = sorted(glob.glob(os.path.join(RAW, 'sc', 'ch', '61.*.docx')))
    secs, pre, cur, sub, fresh, note, chap = [], [], None, [], [], '', []
    start = re.compile(r'(?:R\.\s?)?(%s[-–][0-9]+(?:[-–.][0-9A-Z]+)*)(?:\.\s+|\s+(?=[A-Z“"]))(\S.*)$|(?:R\.\s?)?(%s[-–][0-9]+(?:[-–.][0-9A-Z]+)*)\.?$' % (re.escape(c), re.escape(c)))
    for f in files:
        with zipfile.ZipFile(f) as z:
            root = etree.fromstring(z.read('word/document.xml'), etree.XMLParser(resolve_entities=False, huge_tree=True))
        for el in root.find(W + 'body'):
            if el.tag == W + 'tbl':
                (cur['b'] if cur else pre).extend(docrows(el))
                continue
            if el.tag != W + 'p':
                continue
            if el.find('.//' + W + 'drawing') is not None or el.find('.//' + W + 'pict') is not None:
                if cur:
                    cur['b'].append(['fig'])
            raw = wtext(el)
            t = squash(raw)
            if not t:
                continue
            depth = len(re.match(r'[ \t]*', raw).group(0).replace('    ', '\t').replace(' ', ''))
            m = start.match(t) if not depth else None
            if m and len(t) < 400:
                n = (m.group(1) or m.group(3)).replace('–', '-')
                if cur and cur['n'] == n:   # the same number again: a division of the rule ("61-36 Sections II. ...")
                    cur['b'].append(['h', m.group(2) or t])
                    note = ''
                    continue
                cur, note = section(n, (m.group(2) or '').rstrip('.')), ''
                if re.match(r'[\[(]?(Deleted|Repealed|Reserved|Transferred|Rescinded|Omitted|Expired)\b', cur['h'], re.I) or re.search(r'[\[(.]\s*(Deleted|Repealed|Reserved)\b[^a-z]*$', cur['h'], re.I):
                    cur['st'] = 'gone'
                cur['g'], fresh = ' · '.join(fresh), []
                secs.append(cur)
                continue
            if re.match(r'(ARTICLE|SUBARTICLE|PART|SUBPART|CHAPTER)\s+[0-9IVXA-Z]+\.?$', t) and not depth:
                fresh = [] if t.startswith('CHAPTER') else (fresh if fresh and len(fresh) % 2 == 0 else []) + [t]
                note = 'head' if fresh else 'chap'
                continue
            if note == 'head':   # the line after "ARTICLE 1" is its name
                note = ''
                if not t.startswith('('):
                    fresh[-1] += ': ' + t
                    continue
            if note == 'chap':
                note = ''
                continue
            if re.match(r'\(?Statutory Authority\s*:', t):
                ps = scode([re.sub(r'^\(?Statutory Authority\s*:\s*', '', t).rstrip(')') if t[0] == '(' else re.sub(r'^Statutory Authority\s*:\s*', '', t)], codes)
                if cur and not fresh and not cur['b']:
                    cur['a'] = ps
                elif not cur or fresh:
                    pre.append(['p', ['Statutory authority: '] + ps, 0]) if not cur else None
                    chap = ps
                else:
                    cur['x'].append(['Statutory authority: '] + ps)
                continue
            if re.match(r'(HISTORY\s*:|Editor.s Note|Code Commissioner.s Note|Cross References?|Effect of Amendment)', t):
                note = '' if t.startswith('HISTORY') else 'x'
                if cur:
                    cur['x'].append(scode([t], codes))
                continue
            if note == 'x' and (depth or re.match(r'(SECTION|PART|APPENDIX|TABLE|\d+\.|[IVXA-Z]+\.)\s*', t)):   # the rule's own text goes on after a note
                note = ''
            if note == 'x' and cur:
                cur['x'].append(scode([t], codes))
                continue
            if cur and not cur['h'] and not cur['b'] and not depth and len(t) < 200:   # "61-62.5." with its name on the next line
                cur['h'] = t.rstrip('.')
                continue
            (cur['b'] if cur else pre).append(['p', scode([t], codes), max(0, min(depth, 5) - 1)])
    return '', pre, secs


def scode(ps, codes):
    """South Carolina: "1976 Code Sections 40-1-70 and 40-2-70" and "S.C. Code Section 44-7-260" link to the statutes."""
    res = []
    for p in ps:
        at = 0
        for m in re.finditer(r'(?<![\d.-])(\d{1,2}-\d{1,3}-\d{1,4}(?:\.\d+)?)(?![\d-])', p):
            to = codes.key(m.group(1))
            if to and re.search(r'(?:Code|Sections?|§+|Act|and|et seq\.|,|;|to|through|or|\([A-Za-z0-9]+\))[\s(]*(?:Ann\.\s*)?(?:(?:Sections?|§+)\s*)?$', p[at:m.start()] or 'and'):
                res += [p[at:m.start()], [to, m.group(1)]]
                at = m.end()
        res.append(p[at:])
    return tidy([x for x in res if x])


def docrows(tbl):
    res = []
    for tr in tbl.iter(W + 'tr'):
        cells = []
        for tc in tr.findall(W + 'tc'):
            g = tc.find(W + 'tcPr/' + W + 'gridSpan')
            t = squash(' '.join(wtext(p) for p in tc.iter(W + 'p')))
            n = int(g.get(W + 'val')) if g is not None else 1
            cells.append([t, n, 1] if n > 1 else t)
        if any(x if isinstance(x, str) else x[0] for x in cells):
            res.append(['row', cells])
    return res


# ---------------------------------------------------------------- Iowa: one Word file a chapter, "11—1.4(8A) Title. Text"
IA_LINK = re.compile(r'(?<![\d—-])(\d+)—(\d+[A-Z]?\.\d+)(?![\d—])|(?<![\d.A-Z—-])(\d+[A-Z]*\.\d+[A-Z]*)(?![\d—])')


def iowa_links(t, codes):
    """Rules ("441—75.1") link here; numbers in a list that starts "Iowa Code section" link to the statute."""
    res, at = [], 0
    for m in IA_LINK.finditer(t):
        to = None
        if m.group(1):
            to = f'@{m.group(1)}-{m.group(2)}'
        elif re.search(r'Iowa Code(?: Supplement)? (?:sections?|§+|chapters?)\s(?:[\dA-Z.,;()“”"\s]|and|or|to|through|sections?|chapters?|as amended by)*$', t[max(0, m.start() - 400):m.start()]):
            to = codes.key(m.group(3))
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    res.append(t[at:])
    return tidy([x for x in res if x])


def bold(r):
    b = r.find(W + 'rPr/' + W + 'b')
    return b is not None and b.get(W + 'val') not in ('false', '0')


def rtfblocks(path):
    """The paragraphs of an RTF file as iowa() reads them: [text, the bold words it opens with, centred, False]."""
    with open(path, 'rb') as f:
        t = f.read().decode('cp1252', 'replace')
    out, stack = [], []
    now = {'b': False, 'skip': False, 'qc': False}
    runs, uc, eat = [], 1, 0

    def put(ch):
        nonlocal eat
        if eat:
            eat -= 1
        elif not now['skip']:
            runs.append((ch, now['b']))
    for m in re.finditer(r"\\([a-z]+)(-?\d+)? ?|\\'([0-9a-f]{2})|\\([^a-z])|([{}])|([^\\{}\r\n]+)", t):
        word, n, hexa, sign, brace, plain_ = m.groups()
        if brace == '{':
            stack.append(dict(now))
        elif brace:
            now = stack.pop() if stack else now
        elif hexa:
            put(bytes([int(hexa, 16)]).decode('cp1252', 'replace'))
        elif sign:
            if sign == '*':
                now['skip'] = True
            elif sign in '{}\\':
                put(sign)
            elif sign == '~':
                put('\xa0')
            elif sign == '_':
                put('-')
        elif plain_:
            for ch in plain_:
                put(ch)
        elif word in ('fonttbl', 'colortbl', 'stylesheet', 'info', 'header', 'headerl', 'headerr', 'headerf', 'footer', 'footerl', 'footerr', 'footerf', 'pict'):
            now['skip'] = True
        elif word in ('b', 'qc'):
            now[word] = n != '0'
        elif word == 'plain':
            now['b'] = False
        elif word in ('ql', 'qj', 'qr', 'pard'):
            now['qc'] = False
        elif word == 'uc':
            uc = int(n)
        elif word == 'u':
            put(chr(int(n) % 65536))
            eat = uc
        elif word in ('tab', 'line'):
            put(' ')
        elif word in ('emdash', 'endash', 'lquote', 'rquote', 'ldblquote', 'rdblquote'):
            put({'emdash': '—', 'endash': '–', 'lquote': '‘', 'rquote': '’', 'ldblquote': '“', 'rdblquote': '”'}[word])
        elif word == 'par' and not now['skip']:
            lead = ''
            for ch, b in runs:
                if ch.strip() and not b:
                    break
                lead += ch
            out.append([''.join(ch for ch, _ in runs), lead, now['qc'], False])
            runs = []
    return out


def iowa(c, codes):
    import zipfile
    from lxml import etree
    ag, ch = c.split('-', 1)
    path = os.path.join(RAW, 'ia', 'ch', c + '.docx')
    blocks = []
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            body = etree.fromstring(z.read('word/document.xml'), etree.XMLParser(resolve_entities=False, huge_tree=True)).find(W + 'body')
    else:   # a few chapters come as RTF
        body, blocks = etree.Element('none'), rtfblocks(path)
    # a line broken after "8 a.m." goes on in a paragraph with no left margin
    for el in body.iterchildren(W + 'p', W + 'tbl'):
        if el.tag == W + 'tbl':
            blocks.append([docrows(el), '', False, False])
            continue
        ind, jc = el.find(W + 'pPr/' + W + 'ind'), el.find(W + 'pPr/' + W + 'jc')
        fig = any(True for _ in el.iter(W + 'drawing', W + 'pict', W + 'object'))
        raw, lead = wtext(el), ''
        # the words set in bold after the rule's number are its name
        runs = [(wtext(r), bold(r)) for r in el.iter(W + 'r')]
        for t, b in runs:
            if t.strip() and not b:
                break
            lead += t
        if blocks and ind is not None and ind.get(W + 'left') == '0' and isinstance(blocks[-1][0], str) and blocks[-1][0].endswith('\xa0'):
            blocks[-1][0] += raw
            continue
        blocks.append([raw, lead, jc is not None and jc.get(W + 'val') == 'center', fig])
    secs, pre, cur, fresh, group, named = [], [], None, [], [], None
    start = re.compile(r'%s—(%s\.\d+(?:[A-Z]+(?![a-z]))?)\s*(?:\(([^)]*)\))?\s*(.*)$' % (re.escape(ag), re.escape(ch)), re.S)
    for raw, lead, mid, fig in blocks:
        if not isinstance(raw, str):
            (cur['b'] if cur else pre).extend(raw)
            continue
        if fig:
            (cur['b'] if cur else pre).append(['fig'])
        t = squash(raw)
        if not t:
            continue
        m = start.match(t)
        if m and (lead.strip() or 'Reserved' in t or 'Rescinded' in t):
            span = re.match(r'(?:\s*(?:and|to|through|,)\s*(?:%s—)?%s\.\d+[A-Z]*)+' % (re.escape(ag), re.escape(ch)), t[t.index(m.group(1)) + len(m.group(1)):])
            more = span.group(0) if span else ''
            head = squash(lead)
            k = start.match(head)
            head = k.group(3) if k and not more else ''
            words = t[len(squash(lead)):].strip() if head else (t[t.index(m.group(1)) + len(m.group(1)) + len(more):].strip() if more else m.group(3))
            cur = section(f'{ag}-{m.group(1)}', head.strip().rstrip('.'))
            if more:
                cur['h'] = 'Reserved' if 'Reserved' in words else words[:120].rstrip('.')
                cur['b'].append(['p', [t], 0])
                cur['st'] = 'gone' if re.search('Reserved|Rescinded', t) else ''
                words = ''
            if not more and re.match(r'\W*(Reserved|Rescinded)\b', words or cur['h']):
                cur['st'] = 'gone'
                cur['h'] = cur['h'] or 'Reserved'
            if m.group(2):
                cur['law'] = m.group(2)
            cur['g'], fresh = ' · '.join(fresh), []
            secs.append(cur)
            group.append(cur)
            if words:
                cur['b'].append(['p', iowa_links(words, codes), 0])
            continue
        if re.match(r'(These rules are|This rule is|This chapter is|These rules and .{0,60}are) intended to (implement|carry out)', t):
            ps = iowa_links(re.sub(r'^.*?intended to (?:implement|carry out)\s*', '', t).rstrip('.'), codes)
            for s in (group if t.startswith('These') or t.startswith('This chapter') else group[-1:]):
                if not s['st'] and not s['a']:
                    s['a'] = ps
            group = []
            continue
        if re.match(r'\[(Filed|Editorial|Emergency)', t) or t.startswith('[Prior to') and not cur:
            if t.startswith('[Prior'):
                pre.append(['p', [t], 0])
            continue
        if re.match(r'\[?(ARC \d|IAB \d)', t):
            if cur:
                cur['x'].append([t.strip('[]')])
            continue
        if mid and t == t.upper() and re.search('[A-Z]{3}', t) and len(t) < 160:
            if not cur and re.match(r'(TITLE|CHAPTER|CHAPTERS)\b', t):
                named = not t.startswith('TITLE')
                continue
            if not cur and named is not None:   # the title's or the chapter's own name
                pre += [['h', t]] if named else []
                named = None
                continue
            fresh = (fresh if fresh and not re.match(r'(DIVISION|PART|SUBCHAPTER)\b', t) else []) + [t]
            continue
        if mid and t.startswith('Chapter rescission date'):
            continue
        if fresh and cur:   # capitals in the middle of a rule are a heading inside it (a form's title), not a new part
            cur['b'] += [['h', x] for x in fresh]
            fresh = []
        k = re.match(r'(?:\d+[A-Z]?\.\d+\(\d+\)|([a-z]{1,2})\.|\((\d+)\)|(\d+)\.)\s', t)
        depth = 0 if not k or not raw[:1].isspace() else 1 if k.group(1) else 2 if k.group(2) else 3 if k.group(3) else 0
        (cur['b'] if cur else pre).append(['h' if mid and len(t) < 160 else 'p', t] if mid and len(t) < 160 else ['p', iowa_links(t, codes), depth])
    for s in secs:
        law = s.pop('law', '')
        if not s['a'] and law and not s['st']:
            s['a'] = iowa_links('Iowa Code ' + ('section ' if '.' in law else 'chapter ') + law, codes)
    names = [x[1] for x in pre if x[0] == 'h']
    pre = [x for x in pre if x[0] != 'h']
    return names[0] if names else '', pre, secs


# ---------------------------------------------------------------- Kentucky: a page a regulation, marked up part by part
KY_LINK = re.compile(r'\b(\d{1,3}) KAR (\d{1,3}):(\d{3})(?!\d)|(?<![\d.A-Z:-])(\d+[A-Z]*\.\d+(?:-\d+)?)(?![\d])')


def ky_links(t, codes):
    res, at = [], 0
    for m in KY_LINK.finditer(t):
        to = None
        if m.group(1):
            to = f'@{int(m.group(1))} KAR {int(m.group(2))}:{m.group(3)}'
        elif re.search(r'KRS(?: Chapters?)?\s(?:[\dA-Z.,;()\s-]|and|or|to|through|Chapters?|KRS)*$', t[max(0, m.start() - 600):m.start()]):
            to = codes.key(m.group(4))
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    res.append(t[at:])
    return tidy([x for x in res if x])


_KY = {}


def kentucky(c, codes):
    if not _KY:
        with open(os.path.join(RAW, 'ky', 'regs.json'), encoding='utf-8') as f:
            _KY.update(json.load(f))
    t, k = (int(x) for x in c.split(' KAR '))
    secs = []
    for g, name, status in _KY[c]:
        n = f"{c}:{g.split('/')[0]}"
        if status not in ('current', 'emergency'):
            if status in ('repealed', 'recodified', 'expired'):
                s = section(n, name.strip().rstrip('.'))
                s['st'] = 'gone'
                s['b'] = [['p', [status.capitalize() + '.'], 0]]
                secs.append(s)
            continue
        if status == 'emergency' and not n.endswith('E'):
            n += 'E'
        with open(os.path.join(RAW, 'ky', 'ch', f"{t:03d}-{k:03d}-{g.replace('/', '-')}.html"), 'rb') as f:
            root = lxml.html.fromstring(f.read().decode('utf-8', 'replace'))
        root = root.get_element_by_id('regular-content')
        raise_sup(root)
        s = section(n, name.strip().rstrip('.'))
        body = root.find_class('regulation-content')[0]
        for e in body.xpath('./*'):
            cl = (e.get('class') or '').split()
            if 'citation' in cl:
                continue
            if 'metadata' in cl:
                for m in e.find_class('metadata-item'):
                    kind = m.get('data-metadata-item-type')
                    words = squash(' '.join(x.text_content() for x in m.find_class('metadata-item-text')))
                    if not words or words == 'Not available':
                        continue
                    if kind == 'statutory-authority':
                        s['a'] = ky_links(words, codes)
                    else:
                        head = squash(' '.join(x.text_content() for x in m.find_class('metadata-item-header'))).capitalize()
                        s['b'].append(['p', ky_links(head + ' ' + words, codes), 0])
                continue
            _ky_block(e, s, codes)
        for h in root.find_class('history-body'):
            s['x'].append([squash(h.text_content())])
        secs.append(s)
    return '', [], secs


def _ky_block(e, s, codes):
    if e.tag == 'table':
        s['b'] += rows(e)
        return
    if any(True for _ in e.iter('img', 'svg')):
        s['b'].append(['fig'])
    tables = list(e.iter('table'))
    if 'section' in (e.get('class') or '').split() or not tables:
        for x in tables:
            s['b_'] = s.get('b_', []) + rows(x)
            x.drop_tree()
        for b in e.iter('br', 'p'):
            b.tail = ' ' + (b.tail or '')
        for h in e.find_class('headers'):
            h.tail = ' ' + (h.tail or '')
        words = squash(e.text_content())
        lv = int(e.get('data-level') or 0)
        if words:
            s['b'].append(['p', ky_links(words, codes), min(lv, 4)])
        s['b'] += s.pop('b_', [])
        return
    for x in e:
        if isinstance(x.tag, str):
            _ky_block(x, s, codes)


# ---------------------------------------------------------------- North Carolina: a page a chapter, Word paragraph styles as classes
NC_LINK = re.compile(r'\b(\d{1,2}[A-Z]?) NCAC (\d{1,2}[A-Z]?) ?(\.\d{4})(?!\d)|(?<![\w.-])(\d+[A-Z]?-\d+[A-Z]?(?:\.\d+[A-Z]?)*)(?![\w-])|(?<=Rule )(\.\d{4})(?= of this (?:Section|Subchapter)\b)|(?<=Rules )(\.\d{4})(?= )')
NC_DEPTH = {'SubParagraph': 1, 'Item': 1, 'Part': 2, 'SubItemLvl1': 2, 'SubPart': 3, 'SubItemLvl2': 3, 'SubItemLvl3': 4}


def nc_links(t, codes, here=''):
    res, at = [], 0
    for m in NC_LINK.finditer(t):
        to = None
        if m.group(1):
            to = f'@{m.group(1)} NCAC {m.group(2).zfill(3 if m.group(2)[-1:].isalpha() else 2)} {m.group(3)}'
        elif m.group(4):
            if re.search(r'(?:G\.S\.|General Statutes?|Authority)(?: Chapters?)?[\s§]*(?:[\w.,;()\[\]\s-]|G\.S\.)*$', t[max(0, m.start() - 500):m.start()]) and not re.search(r'(?:Eff|P\.L|U\.S\.C|C\.F\.R)\.?[^;]*$', t[max(0, m.start() - 60):m.start()]):
                to = codes.key(m.group(4))
        elif here and (m.group(5) or re.search(r'^[^;]{0,80}? of this (?:Section|Subchapter)\b', t[m.end():])):
            to = f'@{here} {m.group(5) or m.group(6)}'
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    res.append(t[at:])
    return tidy([x for x in res if x])


def north(codes, listed, problems):
    """A chapter of the reader is a chapter, or a subchapter where the chapter has them (15A NCAC 02B)."""
    start = re.compile(r'(\d{1,2}[A-Z]?)\s*NCAC\s*(\d{1,2}[A-Z]?)\s*\.(\d{4})\s*(.*)$', re.S)
    done = {}
    for f, name, _, title in listed:
        with open(os.path.join(RAW, 'nc', 'ch', f + '.html'), 'rb') as h:
            root = lxml.html.fromstring(h.read().decode('cp1252', 'replace').replace('&#8209;', '-').replace('\u2011', '-').replace('\xad', ''))
        raise_sup(root)
        groups, order, sub, sec, run, cur, hist, last = {}, [], '', '', [], None, False, ''

        def finish():
            for s in run:
                joined = squash(' '.join(s.pop('hist')))
                joined = re.sub(r'^History Note:\s*', '', joined)
                m = re.search(r'(?:Statutory )?Authority\s+(.*?)(?=;?\s*(?:(?:Temporary|Emergency|Legislative|Codifier|Pursuant|Filed|Recodified|Readopted|Transferred|Amended|Eff|ARRC|RRC|Repealed|Expired|CFR|This)\b|$))', joined)
                if m:
                    s['a'] = nc_links('G.S. ' + re.sub(r'^G\.S\.\s*', '', m.group(1).strip(' ;')), codes)
                    joined = squash(joined[:m.start()] + joined[m.end():]).strip('; ')
                if joined:
                    s['x'].append([joined])
                if not s['b']:
                    s['st'] = 'gone'   # repealed, expired, moved, or a temporary rule that was never made permanent
            run.clear()

        for e in root.iter('p', 'table'):
            if any(a.tag == 'table' for a in e.iterancestors()):
                continue
            if e.tag == 'table':
                if cur:
                    cur['b'] += rows(e)
                continue
            cl = (e.get('class') or '')
            for b in e.iter('br'):
                b.tail = ' ' + (b.tail or '')
            t = squash(e.text_content())
            if cur and any(True for _ in e.iter('img')):
                cur['b'].append(['fig'])
            if not t:
                continue
            m = start.match(t)
            if m and (cl == 'Rule' or re.match(r'Rule|Mso', cl) and m.group(4) == m.group(4).upper()):
                if cur and hist:
                    finish()
                hist = False
                ch = m.group(2) if len(m.group(2)) > 1 and m.group(2)[:2].isdigit() else m.group(2).zfill(3 if m.group(2)[-1:].isalpha() else 2)
                key = f'{m.group(1)} NCAC {ch}'
                cur = section(f'{key} .{m.group(3)}', m.group(4).rstrip('.'))
                cur['hist'] = []
                if key not in groups:
                    groups[key] = [sub if ch[-1:].isalpha() else '', []]
                if sec:
                    cur['g'], sec = sec, ''
                groups[key][1].append(cur)
                # numbers printed one under another share the text that follows
                run.append(cur)
                continue
            if cl in ('SubChapter', 'Subchapter') or re.match(r'SUBCHAPTER \w+ ?[-–]', t):
                if cur and hist:
                    finish()
                sub, last = re.sub(r'^SUBCHAPTER\s+\w+\s*[-–]+\s*', '', t, flags=re.I), 'sub'
                cur, hist = None, False
                continue
            if cl == 'Section' or re.match(r'SECTION \.\d{4}', t):
                if cur and hist:
                    finish()
                sec, cur, hist = ': '.join(uncap(x) for x in re.split(r'\s+[-–]+\s+', t.replace('SECTION', 'Section'), maxsplit=1)), None, False
                continue
            if cl == 'Chapter':
                continue
            if cur is None:
                continue
            if cl == 'History' or t.startswith('History Note'):
                hist = True
            if hist:
                for s in run:
                    s['hist'].append(t)
                continue
            d = NC_DEPTH.get(cl, 0)
            cur['b'].append(['p', nc_links(t, codes, cur['n'].rsplit(' ', 1)[0]), d])
        if run:
            finish()
        if not groups:
            problems.append(f'{f}: no rules ({name})')
        for key, (subname, secs) in groups.items():
            if key in done:   # a subchapter filed under two chapters
                done[key].extend(secs)
                continue
            done[key] = secs
            yield [key, subname or name, '', title, [], secs]


# ---------------------------------------------------------------- Louisiana: Word files by title, paragraph styles
LA_LINK = re.compile(r'\bLAC (\d+):([IVXLC]+)\.(\d+[A-Z]?)(?![\d])|(?<![\d:.])(\d{1,2}:\d+(?:\.\d+)*)(?![\d:])|§ ?(\d{3,5})(?![\d.])')
LA_DEPTH = {'1': 1, 'a0': 2, 'i0': 3, 'a1': 4, 'a00': 4, 'i': 4}


def la_links(t, codes, here=''):
    res, at = [], 0
    for m in LA_LINK.finditer(t):
        to, before = None, t[max(0, m.start() - 300):m.start()]
        if m.group(1):
            to = f'@{m.group(1)}:{m.group(2)}.{m.group(3)}'
        elif m.group(4):
            if re.search(r'R\.S\.\s*(?:[\d:.,;()A-Za-z\s§-]|R\.S\.|et seq\.)*$', before):
                to = codes.key(m.group(4))
        elif here and not re.search(r'(CFR|C\.F\.R\.|U\.?S\.?C\.?A?\.?|R\.S\.|Const\.|Act|Code|[A-Z]{3})[^.;]{0,40}$', before):
            to = f'@{here}.{m.group(5)}'
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    res.append(t[at:])
    return tidy([x for x in res if x])


PART = re.compile(r'Part\.?\s+([IVXLC]+)(?:\.|\s|$)\s*(.*)', re.S)


def roman(n):
    out = ''
    for v, r in ((100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while n >= v:
            out, n = out + r, n - v
    return out


def bayou(codes, listed, problems):
    """A chapter of the reader is a chapter within a part: 33:III.5 holds LAC 33:III.501 and the sections after it."""
    import zipfile
    from lxml import etree
    for f, name, _, _ in listed:
        with zipfile.ZipFile(os.path.join(RAW, 'la', 'ch', f + '.docx')) as z:
            root = etree.fromstring(z.read('word/document.xml'), etree.XMLParser(resolve_entities=False, huge_tree=True))
        title, tname, part, pname, newtitle = str(int(re.match(r'\d+', f).group(0))), '', '', '', True
        chap, cur, out, fresh, wait, inside = None, None, [], '', False, []
        for el in root.find(W + 'body').iter(W + 'p', W + 'tbl'):
            if any(a.tag == W + 'tbl' for a in el.iterancestors()):
                continue
            if el.tag == W + 'tbl':
                if cur:
                    cur['b'] += docrows(el)
                continue
            st = el.find(W + 'pPr/' + W + 'pStyle')
            st = st.get(W + 'val') if st is not None else ''
            if st.startswith('TOC'):
                m = PART.match(squash(wtext(el)))
                if m:
                    inside.append([m.group(1), re.sub(r'\s*\d*$', '', m.group(2))])
                continue
            if cur and any(True for _ in el.iter(W + 'drawing', W + 'pict', W + 'object')):
                cur['b'].append(['fig'])
            t = squash(wtext(el))
            if not t:
                continue
            if st == 'Title1':
                m = re.match(r'Title (\d+)', t)
                if m:
                    title, tname, cur, newtitle = m.group(1), '', None, True
                else:   # "INDEX" closes the file
                    cur = None
                continue
            m = PART.match(t) if st in ('Part', 'Part1', 'Title', 'Title2', 'RegCodePart') or st.startswith('Heading') else None
            if m:
                part, pname, cur, chap, fresh, wait, newtitle = m.group(1), m.group(2), None, None, '', True, False
                continue
            if st == 'Title2':
                tname, cur = (tname + ' ' + uncap(t)).strip(), None
                continue
            if wait and st in ('Part', 'Part1', 'RegCodePart') and not re.match(r'Subpart', t):   # the name goes on on the next line
                pname += ' ' + t
                continue
            if st in ('Part', 'Part1') or st != 'Text' and re.match(r'Subpart \d', t):
                fresh, cur = t, None
                continue
            if st == 'Chapter' or st == 'SubChapter' or re.match(r'(Chapter|Subchapter) [\dA-Z]+\.\s', t) and st in ('Text', ''):
                wait = False
                if newtitle:   # the title page came round again with no part on it: the table of contents names it
                    at = next((i for i, x in enumerate(inside) if x[0] == part), -1)
                    if at + 1 < len(inside):
                        part, pname = inside[at + 1]
                    elif not part and re.fullmatch(r'\d+v\d+', f):
                        part, pname = roman(int(f.split('v')[1])), re.sub(r'^Title [^,]*,?\s*', '', name)
                    newtitle = False
                m = re.match(r'Chapter (\d+[A-Z]?)\.?\s*(.*)', t)
                if m:
                    chap = [f'{title}:{part}.{m.group(1)}', m.group(2), '', f'Title {title}' + (f': {tname}' if tname else '') + (f' · Part {part}: {pname}' if part else ''), [], []]
                    out.append(chap)
                else:
                    fresh = t
                cur = None
                continue
            m = re.match(r'§\s*(\d+[A-Z]?(?:\.\d+)?)\.?\s*(.*)', t) if st == 'Section' or not st and t.startswith('§') else None
            if m:
                wait = False
                if chap is None:   # a part with no chapters
                    chap = [f'{title}:{part}', pname, '', f'Title {title}' + (f': {tname}' if tname else ''), [], []]
                    out.append(chap)
                cur = section(f'{title}:{part}.{m.group(1)}', m.group(2))
                if re.search(r'(^|[\[(―—-]\s*)(Reserved|Repealed)\b\W*$', cur['h'], re.I):
                    cur['st'] = 'gone'
                cur['g'], fresh = fresh, ''
                chap[5].append(cur)
                continue
            if cur is None:
                continue
            here = f'{title}:{part}'
            if st == 'AuthorityNote' or t.startswith('AUTHORITY NOTE'):
                cur['a'] = la_links(re.sub(r'^AUTHORITY NOTE:?\s*(?:Promulgated|Adopted)?\s*(?:in accordance with|pursuant to|under)?\s*', '', t).rstrip('.'), codes)
            elif st == 'HistoricalNote' or t.startswith('HISTORICAL NOTE'):
                cur['x'].append([re.sub(r'^HISTORICAL NOTE:?\s*', '', t)])
            else:
                d = LA_DEPTH.get(st, 0)
                if re.match(r'\((?:[ivx]+)\)', t) and st == 'i':
                    d = 4
                cur['b'].append(['p', la_links(re.sub(r'^((?:[A-Z]|\d+|[a-z]+|\([a-z]+\))\.)(?=\S)', r'\1 ', t), codes, here), d])
        for c in out:
            if not c[5]:
                continue
            for s in c[5]:
                if not s['b'] and re.search(r'(?i)repealed', ' '.join(plain(x) for x in s['x']) + s['h']):
                    s['st'] = 'gone'
            yield c


# ---------------------------------------------------------------- North Dakota: one PDF a chapter, bold section headings, ruled tables
_N = r'\d+(?:\.\d+)?'
ND_LINK = re.compile(r'(?<![\d.-])(%s(?:-%s){3})(?![\d-])|(?<![\d.-])(%s(?:-%s){2})(?![\d-])|\b(NDCC|N\.D\.C\.C\.|Century\s+Code)|\b(Administrative\s+Code|U\.S\.C|CFR|Session\s+Laws)' % ((_N,) * 4))
ND_MARK = (r'\d{1,3}\.', r'[a-z]{1,2}\.', r'\(\d{1,3}\)', r'\([a-z]{1,4}\)', r'\[\d{1,3}\]', r'\[[a-z]{1,4}\]')


def nd_links(t, codes):
    """"75-02-01-05" is a rule; "43-01-10" is a statute where the Century Code was named before it."""
    res, at, code = [], 0, False
    for m in ND_LINK.finditer(t):
        if m.group(3) or m.group(4):
            code = bool(m.group(3))
            continue
        to = '@' + m.group(1) if m.group(1) else codes.key(m.group(2)) if code and not re.search(r'(?:chapters?|articles?)\s+$', t[:m.start()]) else None
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    return tidy([x for x in res + [t[at:]] if x])


def nd_lines(path):
    """The PDF's lines in reading order: [page, top, left, text, length of the bold start], and tables as [page, top, rows]."""
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False)
    res = []
    for n, pg in enumerate(pymupdf.open(path)):
        tables = [t for t in pg.find_tables().tables if t.col_count > 1] if len(pg.get_drawings()) > 3 else []
        out = [[n, t.bbox[1], [r for r in ([squash(x or '') for x in row] for row in t.extract()) if any(r)]] for t in tables]
        parts = []
        for b in pg.get_text('dict')['blocks']:
            if b['type'] == 1 and b['bbox'][2] - b['bbox'][0] > 60:
                out.append([n, b['bbox'][1], 'fig'])
            for l in b.get('lines', []):
                x0, y0, x1, y1 = l['bbox']
                if any(t.bbox[0] - 2 < (x0 + x1) / 2 < t.bbox[2] + 2 and t.bbox[1] - 2 < (y0 + y1) / 2 < t.bbox[3] + 2 for t in tables):
                    continue
                parts.append([y1, x0, l['spans'], x1])
        parts.sort(key=lambda p: (round(p[0]), p[1]))
        rows = []
        for y, x, spans, x1 in parts:
            if not ''.join(q['text'] for q in spans).strip():
                continue
            if rows and abs(rows[-1][0] - y) < 4:
                rows[-1][2] += [None] + spans
            else:
                rows.append([y, x, list(spans)])
        for y, x, spans in rows:
            t, bold, on = '', 0, True
            for q in spans:
                w = ' ' if q is None else q['text']
                if q is not None and w.strip() and not (q['flags'] & 16 or 'Bold' in q['font']):
                    on = False
                if q is not None and q['flags'] & 1 and re.fullmatch(r'\s*\w{1,3}\s*', w) and t:
                    w = ''.join(SUP.get(k, k) for k in w)
                t += w
                bold = len(t) if on else bold
            if y > 735 and re.fullmatch(r'\s*\d{1,3}\s*', t):
                continue
            out.append([n, y, x, t.rstrip(), bold])
        res += sorted(out, key=lambda r: r[1])
    return res


def peace(c, codes):
    head = re.compile(r'(%s(?:\.\d+)?)\.\s*' % (re.escape(c) + '-' + _N))
    secs, cur, last, left, deep, into = [], None, None, 0, [], None
    for l in nd_lines(os.path.join(RAW, 'nd', 'ch', c + '.pdf')):
        if len(l) == 3:
            if cur:
                cur['b'] += [['fig']] if l[2] == 'fig' else [['row', r] for r in l[2]]
                last = into = None
            continue
        n, y, x, t, bold = l
        m = head.match(t) if bold > 8 else None
        if m:
            cur = section(m.group(1), '')
            secs.append(cur)
            cur['h'], rest, last, deep = t[m.end():bold], t[bold:].strip(), (n, y), []
            into = 'h' if bold >= len(t) else None
            if rest:
                cur['b'].append(['p', rest, 0])
                into = cur['b'][-1]
            continue
        if not cur:
            continue
        near = last and (n == last[0] and y - last[1] < 16.5)
        turned = last and n == last[0] + 1
        k = re.match(r'(History|General\s+Authority|Law\s+Implemented)\s*:\s*', t) if bold else None
        if k:
            into = ['a', ''] if k.group(1)[0] == 'G' else ['x', '']
            into[1] = t[k.end():] if into[0] == 'a' else t
            cur.setdefault('raw', []).append(into)
        elif into == 'h' and near and bold >= len(t):
            cur['h'] += ' ' + t
        elif isinstance(into, list) and into[0] in 'ax' and (near or turned and not bold):
            into[1] += ' ' + t
        else:
            t = t.strip()
            at = next((i for i, r in enumerate(ND_MARK) if re.match(r + r'\s', t)), None)
            if at == 1 and re.match(r'[ivx]{2}\.', t):
                at = 3
            old = isinstance(into, list) and into[0] == 'p'
            full = old and re.search(r'[.:;?!]["”)]?$|; (?:and|or)$', into[1])
            if old and (near and (at is None or x < left - 3 or not full) or turned and not full and at is None):
                into[1] += ('' if re.search(r'\w-$', into[1]) and t[:1].islower() else ' ') + t
            elif bold >= len(t) and x > 90 and at is None:
                into = ['h', t] if not (near and isinstance(into, list) and into[0] == 'h') else into
                if cur['b'] and cur['b'][-1] is into:
                    into[1] += ' ' + t
                else:
                    cur['b'].append(into)
            else:
                if at is not None:
                    deep = [d for d in deep if d[0] < x - 3] + [(x, at + 1)]
                    d = at + 1
                else:
                    d = max([q[1] for q in deep if q[0] < x - 3], default=0) if x > 78 else 0
                into = ['p', t, d]
                cur['b'].append(into)
                left = x
        last = (n, y)
    for s in secs:
        s['h'] = squash(s['h']).rstrip('.')
        for k, t in s.pop('raw', []):
            if k == 'a':
                s['a'] = tidy(s['a'] + (['; '] if s['a'] else []) + nd_links('NDCC ' + squash(t) if not t.startswith('NDCC') else squash(t), codes))
            elif squash(t).split(':', 1)[-1].strip():
                s['x'].append(nd_links(squash(t), codes))
        words = ' '.join(b[1] for b in s['b'] if b[0] == 'p')
        s['b'] = [['p', nd_links(squash(b[1]), codes), b[2]] if b[0] == 'p' else ['h', squash(b[1])] if b[0] == 'h' else b for b in s['b']]
        if len(words) < 200 and re.match(r'\[?(Repealed|Reserved|Transferred|Superseded|Expired)\b', words or s['h'].split('. ')[-1]):
            s['st'] = 'gone'
    if not secs:   # a chapter repealed as a whole keeps the note that says so
        t = squash(' '.join(l[3] for l in nd_lines(os.path.join(RAW, 'nd', 'ch', c + '.pdf')) if len(l) == 5))
        m = re.search(r'\[(?:Repealed|Reserved|Transferred|Superseded|Expired)\b[^\[\]]{8,}\].*', t)
        return '', [['p', nd_links(m.group(0), codes), 0]] if m else [], []
    return '', [], secs


# ---------------------------------------------------------------- Indiana: the site's own HTML for each article, a class for each depth
IN_DEPTH = {'indent1': 1, 'indent2': 2, 'indent3': 3, 'subitem1': 4, 'subitem2': 5, 'subitem3': 6, 'subitem4': 6}


def hoosier(c, codes):
    with open(os.path.join(RAW, 'in', 'ch', c + '.json'), encoding='utf-8') as f:
        doc = json.load(f)['iar_iac_article_doc']
    root = lxml.html.fromstring('<div>' + doc['doc_html'] + '</div>')
    raise_sup(root)

    def link(href):
        m = re.search(r'/ic/titles/[^#]*#([\d.]+(?:-[\d.]+){3})$', href)
        if m:
            return codes.key(m.group(1))
        m = re.match(r'#([\d.]+)-([\d.]+-[\d.]+-[\d.]+)$', href)
        return f'@{m.group(1)} IAC {m.group(2)}' if m else None

    def blocks(el):
        """The element as items: its own words up to each inner block, then that block, one level deeper."""
        res, run = [], []

        def flush(d):
            ps = tidy(run[:])
            run.clear()
            if squash(plain(ps)):
                res.append(['p', ps, d])

        def walk(e, d):
            if e.text:
                run.append(re.sub(r'\s+', ' ', e.text))
            for k in e:
                if not isinstance(k.tag, str):
                    pass
                elif k.tag == 'a':
                    t, to = re.sub(r'\s+', ' ', k.text_content()), link(k.get('href') or '')
                    run.append([to, t] if to else t)
                elif k.tag == 'table':
                    flush(d)
                    res.extend(rows(k))
                elif k.tag == 'img':
                    flush(d)
                    res.append(['fig'])
                elif k.tag == 'br':
                    flush(d)
                elif k.tag in ('div', 'p', 'ol', 'ul', 'li', 'center', 'h2', 'h3', 'h4'):
                    flush(d)
                    deeper = IN_DEPTH.get(k.get('class') or '', d)
                    walk(k, deeper)
                    flush(deeper)
                else:
                    walk(k, d)
                if k.tail:
                    run.append(re.sub(r'\s+', ' ', k.tail))
            return res

        walk(el, IN_DEPTH.get(el.get('class') or '', 0))
        flush(0)
        return res

    secs, cur, rule = [], None, ''
    for h in root.iter('h1'):
        n = (h.get('id') or '').split('-')
        if len(n) == 3:
            rule = squash(h.text_content())
        if len(n) != 4 or not n[3]:
            continue
        cur = section(f'{n[0]} IAC {n[1]}-{n[2]}-{n[3]}', re.sub(r'^\s*[\d.]+ IAC [\d.-]+\s*', '', h.text_content()))
        cur['g'] = rule
        secs.append(cur)
        if re.search(r'\((?:Repealed|Expired|Transferred|Voided|Reserved)\b[^)]*\)?$', cur['h'], re.I):
            cur['st'] = 'gone'
        if h.tail and h.tail.strip():
            cur['b'].append(['p', [squash(h.tail)], 0])
        for e in h.itersiblings():
            if e.tag == 'h1':
                break
            if not isinstance(e.tag, str):
                continue
            t = squash(e.text_content())
            if e.tag == 'div' and e.get('class') == 'emphasize' and re.match(r'(Authority|Affected)\s*:', t):
                ps = [p for b in blocks(e) for p in b[1]]
                if t[1] == 'u':
                    cur['a'] = cut(ps, plain(ps).index(':') + 1)
                elif t.split(':', 1)[1].strip():
                    cur['x'].append(tidy(ps))
            elif e.tag == 'em' and t[:1] == '(' and len(t) > 25:
                cur['x'].append(tidy([p for b in blocks(e) for p in b[1]]))
            elif e.tag == 'table':
                cur['b'] += rows(e)
            elif e.tag != 'br' and t:
                cur['b'] += blocks(e)
            if e.tail and e.tail.strip():
                cur['b'].append(['p', [squash(e.tail)], 0])
    return doc['article_name'], [], secs


# ---------------------------------------------------------------- Missouri: typeset PDFs, two columns, words broken at line ends
MO_SEC = r'\d{1,3}\.\d{3}(?:\(\w+\))*'
MO_LINK = re.compile(r'\b(\d{1,2} CSR \d+-\d+[A-Z]?\.\d+)(?!\d)|((?:[Ss]ections?|SECTIONS?|§+)\s+)(%s(?:(?:,? (?:and|or|to|through) |, ?|[–-])%s)*)' % (MO_SEC, MO_SEC))
MO_MARK = (r'\(\d{1,3}\)', r'\([A-Z]{1,2}\)', r'\d{1,3}\.', r'[A-Z]{1,2}\.', r'\([IVX]+\)', r'\([a-z]{1,3}\)')


def mo_links(t, codes):
    res, at = [], 0
    for m in MO_LINK.finditer(t):
        if m.group(1):
            res += [t[at:m.start()], ['@' + m.group(1), m.group(1)]]
            at = m.end()
            continue
        for k in re.finditer(r'\d{1,3}\.\d{3}', m.group(3)):
            to = codes.key(k.group(0))
            if to:
                b = m.start(3) + k.start()
                res += [t[at:b], [to, k.group(0)]]
                at = b + len(k.group(0))
    return tidy([x for x in res + [t[at:]] if x])


def mo_lines(path, find=True):
    """The body's lines in reading order, column by column: [page, column, top, left, right, text, bold start, size, left margin];
    tables and forms are [page, column, top, rows or 'fig']."""
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False)
    res = []
    for n, pg in enumerate(pymupdf.open(path)):
        if n == 0 or n < 6 and len(re.findall(r'\.{4,}|(?:\. ){4,}', pg.get_text())) > 2:   # the title page and contents
            continue
        tables = []
        if find and len(pg.get_drawings()) > 14:
            tables = [t for t in pg.find_tables().tables if t.col_count > 1 and t.row_count > 1 and t.bbox[1] > 70]
        out = [[n, 0, t.bbox[1], [r for r in ([squash(x or '') for x in row] for row in t.extract()) if any(r)], t.bbox[0]] for t in tables]
        parts = []
        for b in pg.get_text('dict')['blocks']:
            if b['type'] == 1 and b['bbox'][2] - b['bbox'][0] > 100 and b['bbox'][3] - b['bbox'][1] > 60:
                out.append([n, 0, b['bbox'][1], 'fig', b['bbox'][0]])
            for l in b.get('lines', []):
                x0, y0, x1, y1 = l['bbox']
                if y0 < 72 or y1 > 752 or not ''.join(q['text'] for q in l['spans']).strip():
                    continue
                if any(t.bbox[0] - 2 < (x0 + x1) / 2 < t.bbox[2] + 2 and t.bbox[1] - 2 < (y0 + y1) / 2 < t.bbox[3] + 2 for t in tables):
                    continue
                parts.append([0, y1, x0, x1, l['spans']])
        # two columns or, in older chapters, three: a column starts where many lines do
        starts = Counter(round(p[2]) for p in parts)
        edges = []
        for x in sorted(starts):
            if sum(starts[x + i] for i in range(4)) >= max(6, len(parts) * .09) and (not edges or x - edges[-1] > 120):
                edges.append(x)
        col = lambda x: max([i for i, e in enumerate(edges) if x >= e - 6], default=0)
        for p in parts:
            p[0] = col(p[2])
        for o in out:
            o[1] = col(o[4])
            del o[4]
        parts.sort(key=lambda p: (p[0], round(p[1]), p[2]))
        rows = []
        for k, y, x, x1, spans in parts:
            if rows and rows[-1][0] == k and abs(rows[-1][1] - y) < 4:
                rows[-1][4] += [None] + spans
                rows[-1][3] = max(rows[-1][3], x1)
            else:
                rows.append([k, y, x, x1, list(spans)])
        base = {}
        for k in {q[0] for q in rows}:
            xs = Counter(round(q[2]) for q in rows if q[0] == k)
            base[k] = min((x for x, m in xs.items() if m >= 3), default=min(xs, default=0))
        for k, y, x, x1, spans in rows:
            t, bold, on, odd = '', 0, True, 0
            for q in spans:
                w = ' ' if q is None else q['text']
                if q is not None and w.strip():
                    if not (q['flags'] & 16 or 'Bold' in q['font']):
                        on = False
                    if not re.match('Demos|CG|Cg|Symbol|Times', q['font']):
                        odd += len(w)
                    if q['flags'] & 1 and t and re.fullmatch(r'\s*\w{1,3}\s*', w):
                        w = ''.join(SUP.get(c, c) for c in w)
                t += w
                bold = len(t) if on else bold
            if odd > len(t) / 2:   # a form or drawing the state set in other type
                out.append([n, k, y, 'fig'])
            else:
                out.append([n, k, y, x, x1, re.sub(r'\xad$', '-', t.replace('\t', ' ').strip()).replace('\xad', ''), bold, next(q['size'] for q in spans if q and q['text'].strip()), base[k]])
        res += sorted(out, key=lambda q: (q[1], q[2]))
    return res


def mo_name(path):
    """The chapter's name from its title page, for the titles whose list page leaves it out."""
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False)
    lines = []
    for l in pymupdf.open(path)[0].get_text().split('\n'):
        l = squash(l)
        if re.match(r'Title\b|Page$|\d+ CSR\b', l) and lines:
            break
        if (lines or re.match(r'Chapter\s+\w+\s*[—–-]', l)) and l not in lines:   # some title pages print every line twice
            lines.append(l)
    return squash(re.sub(r'^Chapter\s+\w+\s*[—–-]\s*', '', ' '.join(lines)))


def mo_read(names, problems):
    """{name: lines}. The PDF library can crash on a page and take Python with it, so the files are read in processes of their own;
    after a crash the files still missing are read one at a time, and the one that crashes again is read without its tables."""
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool
    at, res = lambda c: os.path.join(RAW, 'mo', 'ch', c + '.pdf'), {}

    def go(todo, workers, *more):
        with ProcessPoolExecutor(workers) as pool:
            jobs = {c: pool.submit(mo_lines, at(c), *more) for c in todo}
            for c, j in jobs.items():
                try:
                    res[c] = j.result()
                except BrokenProcessPool:
                    pass
    for k in range(0, len(names), 100):
        part = names[k:k + 100]
        go(part, os.cpu_count())
        for c in part:
            if c not in res:
                go([c], 1)
            if c not in res:
                print('mo: the PDF library crashes on', c, '- reading it without tables', flush=True)
                go([c], 1, False)
            if c not in res:
                problems.append(f'{c}: the PDF cannot be read')
                res[c] = []
    return res


def ozark(codes, listed, problems):
    files, words = [], Counter()
    lines = mo_read([x[0] for x in listed], problems)
    for c, h, d, g in listed:
        L = lines[c]
        files.append((c, h, g, L))
        for l in L:
            if len(l) > 4:
                words.update(re.findall(r'[A-Za-z]+(?:-[A-Za-z]+)*', re.sub(r'\S+-$', '', l[5])))

    def join(a, b):
        m, k = re.search(r'([A-Za-z]+(?:-[A-Za-z]+)*)-$', a), re.match(r'[A-Za-z]+', b)
        if not m or not k or not k.group(0)[0].islower():
            return a + ('' if re.search(r'[\w)][-–—/]$', a) else ' ') + b
        one, two = m.group(1) + k.group(0), m.group(1) + '-' + k.group(0)
        return (a if words[two] > words[one] else a[:-1]) + b

    done = {}
    for c, h, g, L in files:
        secs, cur, into, last = [], None, None, None
        for l in L:
            if len(l) == 4:
                if cur:
                    if l[3] != 'fig':
                        cur['b'] += [['row', r] for r in l[3]]
                    elif not cur['b'] or cur['b'][-1] != ['fig']:
                        cur['b'].append(['fig'])
                    into = last = None
                continue
            n, k, y, x, x1, t, bold, size, base = l
            m = re.match(r'(\d{1,2})\s*CSR\s*(\d+-\d+[A-Z]?\.\d+)[.:]?\s*(.*)', t) if bold > 8 else None
            near = last and last[:2] == (n, k) and 0 <= y - last[2] < 1.75 * size
            if m and re.search(r'\.{4,}\s*\d*$', t):   # a line of the contents that ran over to the next page
                cur = None
                continue
            if m:
                cur = section(f'{m.group(1)} CSR {m.group(2)}', '')
                cur['h'], into, last = m.group(3), 'h', (n, k, y)
                secs.append(cur)
                continue
            if not cur:
                continue
            old = isinstance(into, list)
            turned = last and last[:2] != (n, k)
            k2 = re.match(r'(AUTHORITY|\*? ?Original [Aa]uthority)\s*:\s*', t)
            if into == 'h' and bold >= len(t) and near:
                cur['h'] = join(cur['h'], t)
            elif k2:
                into = ['a' if t[0] == 'A' else 'x', t[k2.end():] if t[0] == 'A' else t.lstrip('* ')]
                cur.setdefault('raw', []).append(into)
            elif old and into[0] in 'ax' and (near or turned and not bold):
                into[1] = join(into[1], t)
            else:
                at = next((i for i, q in enumerate(MO_MARK) if re.match(q + r'\s', t)), None)
                full = old and re.search(r'[.:;?!—]["”)]?$|; (?:and|or)$', into[1])
                if old and into[0] == 'p' and (near and x < base + 5 and not (at == 0 and full) or turned and x < base + 5 and not full):
                    into[1] = join(into[1], t)
                elif bold >= len(t) and at is None:
                    if near and old and into[0] == 'h':
                        into[1] = join(into[1], t)
                    else:
                        into = ['h', t]
                        cur['b'].append(into)
                else:
                    into = ['p', t, at or 0]
                    cur['b'].append(into)
            last = (n, k, y)
        for s in secs:
            s['h'] = squash(s['h']).rstrip('.')
            for k, t in s.pop('raw', []):
                t = squash(t)
                if k == 'a':
                    e = re.search(r'\.\*?\s+(?=(?:This|Original|Emergency|Amended|Rescinded|Previously|Moved|Transferred|Formerly)\b)|$', t)
                    s['a'] = mo_links(t[:e.start()].rstrip('*.'), codes)
                    t = t[e.end():]
                if t:
                    s['x'].append(mo_links(t, codes))
            s['b'] = [['p', mo_links(squash(b[1]), codes), b[2]] if b[0] == 'p' else ['h', squash(b[1])] if b[0] == 'h' else b for b in s['b']]
            note = r'\((?:Rescinded|Moved|Transferred|Expired|Changed)\b[^)]*\)?$'
            if re.search(note, s['h']) or len(s['b']) == 1 and s['b'][0][0] == 'p' and re.match(note, plain(s['b'][0][1])):
                s['st'] = 'gone'
        if not secs:
            problems.append(f'{c}: no rules ({h})')
            continue
        g = re.sub(r'\s+Chapter\s+\w+(?:\s+-\s.*)?$', '', g).rstrip(' :-')
        g = re.sub(r"(?<![\w'’])(?!(?:of|and|the|for|to|in|on|by|with|a|an|or)\b)[a-z](?=[a-z])", lambda m: m.group(0).upper(), g)
        g = re.sub(r'(?<= - )[a-z]', lambda m: m.group(0).upper(), g).replace('Mo Healthnet', 'MO HealthNet')
        if not h or re.fullmatch(r'Chapter \w+', h):
            h = mo_name(os.path.join(RAW, 'mo', 'ch', c + '.pdf')) or h
        key = secs[0]['n'].split('.')[0]
        if any(s['n'].split('.')[0] != key for s in secs):
            problems.append(f'{c}: more than one chapter')
        if key in done:   # a long chapter in two files
            done[key][5].extend(secs)
        else:
            done[key] = [key, h, '', g, [], secs]
    return done.values()


# ---------------------------------------------------------------- Michigan: one Word-made PDF a rule set, paragraphs marked by their indent
_MCL = r'\d{1,3}\.\d+[a-z]*(?:\(\w+\))*'
MI_LINK = re.compile(r'\bR ?(\d{1,3}\.\d+[a-z]*(?:\.\d+[a-z]*)?)(?![\d.]\d)|(MCLS?\s*|\bbeing (?:§+|[Ss]ections?)\s*)(%s(?:(?:,? (?:and|or|to|through) |, ?|[–-])(?:MCL )?%s)*)' % (_MCL, _MCL))


def mi_links(t, codes):
    t = re.sub(r'\bbeing (S{1,2}) ?(?=\d{1,3}\.\d)', lambda m: 'being ' + '§' * len(m.group(1)) + ' ', t)   # the section sign lost its font
    res, at = [], 0
    for m in MI_LINK.finditer(t):
        if m.group(1):
            res += [t[at:m.start()], ['@R ' + m.group(1), m.group(0)]]
            at = m.end()
            continue
        for k in re.finditer(r'\d{1,3}\.\d+[a-z]*', m.group(3)):
            to = codes.key(k.group(0))
            if to:
                b = m.start(3) + k.start()
                res += [t[at:b], [to, k.group(0)]]
                at = b + len(k.group(0))
    return tidy([x for x in res + [t[at:]] if x])


def mi_depth(t, seen):
    """(1), (a), (i), (A), (1): "(i)" is a letter after "(h)" and a numeral anywhere else."""
    m = re.match(r'(?:Rule \w+\.\s*)?\((\w{1,5})\)', t)
    if not m:
        return None
    k = m.group(1)
    if k.isdigit():
        d = 4 if seen and seen[-1][0] >= 3 and k == '1' or any(q == 4 for q, _ in seen) and seen[-1][0] == 4 and int(k) == int(seen[-1][1]) + 1 else 0
    elif k.isupper():
        d = 3
    else:
        letter = next((v for q, v in reversed(seen) if q == 1), '')
        after = {'h': 'i', 'u': 'v', 'w': 'x', 'hh': 'ii', 'uu': 'vv', 'ww': 'xx'}.get(letter)
        d = 2 if re.fullmatch('[ivxl]+', k) and k != after else 1
    seen[:] = [q for q in seen if q[0] < d] + [(d, k)]
    return d


def lakes(codes, listed, problems):
    import pymupdf
    done = []
    for c, h, d, g in listed:
        secs, cur, into, last, pre, group, seen = [], None, None, None, [], '', []
        try:
            L = nd_lines(os.path.join(RAW, 'mi', 'ch', c + '.pdf'))
        except pymupdf.FileDataError:
            problems.append(c + ': unreadable')
            continue
        for i, l in enumerate(L):
            if len(l) == 3:
                if cur:
                    cur['b'] += [['fig']] if l[2] == 'fig' else [['row', q] for q in l[2]]
                    into = last = None
                continue
            n, y, x, raw, bold = l
            t = raw.strip()
            if not t or re.fullmatch(r'Page \d+|Courtesy of Michigan Administrative Rules', t):
                continue
            m = re.match(r'R\.?\s*(\d{1,3}\.\d+[a-z]*(?:\.\d+[a-z]*)?)\.?(?:\s+|$)(.*)', t)
            if m and not bold:   # a few files have no bold: the rule's own first words follow its heading
                m = m if re.match(r'\s*Rule \d', ' '.join(q[3] for q in L[i + 1:i + 4] if len(q) == 5 and 'Rule ' in q[3][:9])) and not (into and into[0] == 'p' and last and y - last[1] < 16 and n == last[0]) else None
            near = last and (n == last[0] and 0 <= y - last[1] < 17)
            old = isinstance(into, list)
            if m:
                cur, seen = section('R ' + m.group(1), ''), []
                cur['h'], cur['g'], into = m.group(2), group, 'h'
                secs.append(cur)
            elif into == 'h' and near and not re.match(r'Rule \d', t) and (bold or not cur['h'].rstrip().endswith('.')):
                cur['h'] += ' ' + t
            elif re.match(r'(PART|Part|SUBPART|Subpart)\s+\w+\b', t) and (bold or t.isupper()) and x > 91:
                group = t
                into = 'g'
            elif into == 'g' and near and (bold or t.isupper()):
                group += ' ' + t
            elif not cur:
                if re.match(r'\(?(?:By (?:the )?|Under (?:the )?)?authority (?:conferred|of|vested)', t, re.I):
                    into = ['pre', t]
                    pre.append(into)
                elif old and into[0] == 'pre' and (near or n != last[0]):
                    into[1] += ' ' + t
            elif re.match(r'(Editor|History)\W{0,3}', t) and re.match(r'(History|Editor.s? [Nn]ote)\s*:', t):
                into = ['x', t]
                cur.setdefault('raw', []).append(into)
            elif old and into[0] == 'x' and near:
                into[1] += ' ' + t
            else:
                turned = last and n == last[0] + 1
                starts = raw[:1] == ' ' or x > 93 or re.match(r'\(\w{1,5}\)\s|Rule \d+\w*\.', t)
                if old and into[0] == 'p' and (near or turned) and not (starts and (re.search(r'[.:;,?!]["”)]?$|\b(?:and|or)$', into[1]) or re.match(r'\(\w{1,5}\)\s', t))):
                    into[1] += ('' if re.search(r'\w-$', into[1]) else ' ') + t
                elif bold >= len(t) and mi_depth(t, seen[:]) is None:
                    if old and into[0] == 'h' and near:
                        into[1] += ' ' + t
                    else:
                        into = ['h', t]
                        cur['b'].append(into)
                else:
                    k = mi_depth(t, seen)
                    into = ['p', t, (seen[-1][0] if seen and x > 100 else 0) if k is None else k]
                    cur['b'].append(into)
            last = (n, y)
        power = mi_links(squash(pre[0][1]), codes) if pre else []
        # the statutes named as authority for the whole set stand for each of its rules; an executive order moves an agency and grants nothing
        law, order = [], False
        for p in power:
            if isinstance(p, str):
                order = bool(re.search(r'Reorgani[sz]ation|E\.?R\.?O\.?|Executive Order', p, re.I)) or order and not re.search(r'\bact\b|\bcode\b|\d+ PA \d+|public acts', p, re.I)
            elif p[0][0] != '@' and not order and p not in law:
                law.append(p)
        for s in secs:
            s['h'] = squash(s['h']).rstrip('.')
            s['g'] = squash(s['g']).rstrip('.')
            s['a'] = tidy([q for i, p in enumerate(law) for q in ([', '] if i else ['MCL ']) + [p]]) if law else []
            for _, t in s.pop('raw', []):
                s['x'].append(mi_links(squash(t), codes))
            s['b'] = [['p', mi_links(squash(b[1]), codes), b[2]] if b[0] == 'p' else ['h', squash(b[1])] if b[0] == 'h' else b for b in s['b']]
            if re.match(r'(Rescinded|Reserved|Repealed)\b', s['h'], re.I) or not s['b'] and re.search(r'rescinded', s['h'], re.I):
                s['st'] = 'gone'
        if not secs:
            problems.append(f'{c}: no rules ({h})')
            continue
        done.append([re.sub(r' to R ?', ' to ', c), h, '', g, [['p', power, 0]] if power else [], secs])
    return done


# ---------------------------------------------------------------- West Virginia: one Word file a series, paragraphs numbered "3.1.a.1."
WPS = {'A': '“', '@': '”', '=': '’', '>': '‘', 'B': '–', 'C': '—', "'": '§', '"': '°', '1': '°'}   # WordPerfect's own symbol fonts
WPM = {'#': '≤', 'E': '°'}


class Numbers:
    """The numbers Word writes by itself in front of a paragraph."""

    def __init__(self, z):
        from lxml import etree
        self.at, self.abs, self.of, self.styles = {}, {}, {}, {}
        names, V = z.namelist(), W + 'val'
        if 'word/numbering.xml' in names:
            r = etree.fromstring(z.read('word/numbering.xml'))
            for a in r.iter(W + 'abstractNum'):
                self.abs[a.get(W + 'abstractNumId')] = {int(l.get(W + 'ilvl')): [
                    int(l.find(W + 'start').get(V)) if l.find(W + 'start') is not None else 1,
                    l.find(W + 'numFmt').get(V) if l.find(W + 'numFmt') is not None else 'decimal',
                    (l.find(W + 'lvlText').get(V) or '') if l.find(W + 'lvlText') is not None else ''] for l in a.iter(W + 'lvl')}
            for n in r.iter(W + 'num'):
                over = {int(o.get(W + 'ilvl')): int(o.find(W + 'startOverride').get(V)) for o in n.iter(W + 'lvlOverride') if o.find(W + 'startOverride') is not None}
                self.of[n.get(W + 'numId')] = (n.find(W + 'abstractNumId').get(V), over)
        if 'word/styles.xml' in names:
            for y in etree.fromstring(z.read('word/styles.xml')).iter(W + 'style'):
                q = y.find(W + 'pPr/' + W + 'numPr')
                if q is not None:
                    self.styles[y.get(W + 'styleId')] = q

    def label(self, p):
        V = W + 'val'
        q, y = p.find(W + 'pPr/' + W + 'numPr'), p.find(W + 'pPr/' + W + 'pStyle')
        if q is None and y is not None:
            q = self.styles.get(y.get(V))
        if q is None or q.find(W + 'numId') is None:
            return ''
        i, l = q.find(W + 'numId').get(V), int(q.find(W + 'ilvl').get(V)) if q.find(W + 'ilvl') is not None else 0
        if i not in self.of or l not in self.abs.get(self.of[i][0], {}):
            return ''
        a, over = self.of[i]
        L, now = self.abs[a], self.at.setdefault(a, {})
        if over and (i, l) not in self.at:   # a list that starts its count again
            self.at[(i, l)] = True
            if l in over:
                now[l] = over[l] - 1
        now[l] = now.get(l, L[l][0] - 1) + 1
        for k in [k for k in now if k > l]:
            del now[k]

        def show(k):
            n, f = now.get(k, L[k][0]), L[k][1]
            if f in ('lowerLetter', 'upperLetter'):
                t = chr(97 + (n - 1) % 26) * ((n - 1) // 26 + 1)
            elif f in ('lowerRoman', 'upperRoman'):
                t = roman(n).lower()
            else:
                return '•' if f == 'bullet' else str(n)
            return t.upper() if f[0] == 'u' else t
        if L[l][1] in ('none', 'bullet'):
            return '• ' if L[l][1] == 'bullet' else ''
        return re.sub(r'%(\d)', lambda m: show(int(m.group(1)) - 1) if int(m.group(1)) - 1 in L else '', L[l][2]) + ' '


def wv_text(p):
    """wtext, with the characters of WordPerfect's symbol fonts put right first."""
    for r in p.iter(W + 'r'):
        f = r.find(W + 'rPr/' + W + 'rFonts')
        f = (f.get(W + 'ascii') or '') if f is not None else ''
        for e in list(r):
            if e.tag == W + 'sym':
                f2, k = e.get(W + 'font') or '', chr(int(e.get(W + 'char'), 16) & 0xff)
                e.tag, e.text = W + 't', (WPS if 'Typographic' in f2 else WPM if 'MathA' in f2 else {}).get(k, '[symbol]')
            elif e.tag == W + 't' and 'WP TypographicSymbols' in f:
                e.text = ''.join(WPS.get(k, k) for k in e.text or '')
            elif e.tag == W + 't' and 'WP MathA' in f:
                e.text = ''.join(WPM.get(k, '' if k in ' ' else '[symbol]') for k in re.sub(r'\{WP MathA[^}]*?(?:F0)?(\w\w)\}', lambda m: chr(int(m.group(1), 16)), e.text or ''))
    return wtext(p)


WV_LINK = re.compile(r'(\bCode\b)|(C\.? ?S\.? ?R\b|\b[Rr]ules?\b|C\. ?F\. ?R\b|U\. ?S\. ?C\b)|(?<![\w.-])(\d{1,3}[A-Z]{0,2}-\d{1,3}[A-Z]{0,2}-\d{1,3}[a-z]{0,2})(?![\w-])')


def wv_links(t, c, codes):
    """"§22-1-1" is a statute after "W. Va. Code", and a rule where it starts with this series' own number or no Code was named."""
    res, at, code = [], 0, False
    for m in WV_LINK.finditer(t):
        if not m.group(3):
            code = bool(m.group(1))
            continue
        n = m.group(3)
        own = n.startswith(c + '-') and not code
        to = '@' + n if own or not code and t[max(0, m.start() - 2):m.start()].strip().endswith('§') else codes.key(n) if code else None
        if to:
            res += [t[at:m.start()], [to, n]]
            at = m.end()
    return tidy([x for x in res + [t[at:]] if x])


def mountain(c, codes):
    import zipfile
    from lxml import etree
    path = os.path.join(RAW, 'wv', 'ch', c + '.docx')
    if not os.path.exists(path):   # an old rule, there only as a scan
        return '', [['p', ['The state publishes this rule only as a scanned copy. Open the official text to read it.'], 0]], []
    z = zipfile.ZipFile(path)
    root = etree.fromstring(z.read('word/document.xml'), etree.XMLParser(resolve_entities=False, huge_tree=True))
    num, secs, cur, law, deep, seen, after = Numbers(z), [], None, [], 0, [], False
    ti, se = c.split('-')
    head = re.compile(r"\W{0,3}(?:%s ?[-–.] ?%s|(\d{1,3} ?[-–] ?\d{1,3}[A-Z]?)) ?[-–.] ?(\d+[a-zA-Z]?)(?:[.:]|\s)\s*(?=\S)(.*)$" % (re.escape(ti), re.escape(se)), re.S)
    body = [e for e in root.find(W + 'body').iter(W + 'p', W + 'tbl') if not any(a.tag in (W + 'tbl', W + 'txbxContent') for a in e.iterancestors())]
    for el in body:
        if el.tag == W + 'tbl':
            for p in el.iter(W + 'p'):
                wv_text(p)
            if cur:
                cur['b'].extend(docrows(el))
            continue
        if cur and (el.find('.//' + W + 'drawing') is not None or el.find('.//' + W + 'pict') is not None or el.find('.//' + W + 'object') is not None):
            cur['b'].append(['fig'])
        for x in list(el.iter(W + 'txbxContent')):   # page numbers and running heads kept in boxes
            x.getparent().remove(x)
        t = squash(num.label(el) + wv_text(el)).replace('\u2011', '-')
        t = re.sub(r"(?<!\w)['’](?=['’]?\d+[A-Z]*-\d+[A-Z]*-\d)", '§', t)   # the section sign, typed in a font that is gone
        if not t or re.fullmatch(r'\d{1,3}|\d{1,3} ?CSR ?\d+[A-Z]?', t):
            continue
        m = head.match(t)
        if m and '§' not in t[:3] and not re.match(r'\W{0,3}\S+ ?[-–] ?\S+ ?[-–] ?\S', t):   # "7.1.2." is a paragraph
            m = None
        k = m and int(re.match(r'\d+', m.group(2)).group(0))
        was = int(re.match(r'\d+', secs[-1]['n'].split('-')[-1]).group(0)) if secs else 0
        if m and not m.group(1) and k == 1 and secs and sum(1 for x in secs if x['b']) <= len(secs) // 10 + 1 < len(secs):   # what came before was a table of contents
            secs, was = [], 0
        # the number of another series is this series' own next heading only where the count goes on (a slip in the file)
        if m and (not m.group(1) and ('§' in t[:3] or k in (was, was + 1)) and was <= k <= was + 15 or m.group(1) and '§' in t[:3] and k == was + 1 and len(t) < 160) and not re.match('[a-z(,;]', m.group(3)):
            h, rest = m.group(3), ''
            q = re.match(r'(.{3,160}?[a-z)]\.)\s+(?:--?\s+|–\s+)?(?=[A-Z(“\d])(.+)$', h)
            if q and (len(h) > 160 or len(q.group(2)) > 60):
                h, rest = q.group(1), q.group(2)
            cur, deep, seen, after = section(f'{c}-{m.group(2)}', h.rstrip('. ')), 0, [], False
            if re.match(r'[\[(]?(Repealed|Reserved|Deleted|Rescinded)\b', cur['h'], re.I):
                cur['st'] = 'gone'
            secs.append(cur)
            if rest:
                cur['b'].append(['p', wv_links(rest, c, codes), 0])
            continue
        if not cur:
            continue
        n = re.match(r'(\d+[A-Za-z]?(?:\.\w{1,4})+)\.?(?=\s|$)', t)
        if re.match(r'(APPENDIX|Appendix|TABLE|Table|EXHIBIT|Exhibit|ATTACHMENT|Attachment)\s+\S{1,12}', t) and len(t) < 160 and not re.search(r'[a-z]\.$', t) or t.isupper() and len(t) < 160 and not n and not re.match(r'\(|\w{1,3}\.', t):
            cur['b'].append(['h', t])
            after = after or t[:3].upper() in ('APP', 'EXH', 'ATT')
            deep, seen = 0, []
            continue
        if n:
            deep, seen, d = min(n.group(1).count('.') - 1, 6), [], None
            d = deep
        else:
            d = mi_depth(t, seen)
            d = min(deep + 1 + d, 6) if d is not None else deep
        ps = wv_links(t, c, codes)
        if not law and len(secs) == 1 and re.match(r'(?:\d\.\d\.?\s*)?(?:Statutory )?Authority\b', t):
            law = [p for i, p in enumerate(ps) if not isinstance(p, str) and p[0][0] != '@' and p not in ps[:i]]
        cur['b'].append(['p', ps, d])
    if not secs:   # a file that only says where the rule went
        t = squash(' '.join(wtext(p) for p in root.iter(W + 'p')))
        m = re.search(r'This rule (?:was|is|has been) (?:hereby )?(?:repealed|transferred|replaced).{0,300}', t, re.I)
        return '', [['p', wv_links(m.group(0), c, codes), 0]] if m else [], []
    for s in secs:
        s['a'] = tidy([q for i, p in enumerate(law) for q in ([', '] if i else ['W. Va. Code §' + ('§' if len(law) > 1 else '')]) + [p]]) if law else []
    return '', [], secs


# ---------------------------------------------------------------- Montana: one page of HTML for each rule, its citations marked by the site
def leaves(root):
    """The page's own paragraphs, tables and pictures in order; words that stand outside a paragraph count as one."""
    BLOCK = ('p', 'div', 'table', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'center', 'blockquote')
    loose = []

    def flush():
        if any(x.strip() if isinstance(x, str) else squash(x.text_content()) for x in loose):
            p = lxml.html.Element('p')
            for x in loose:
                if not isinstance(x, str):
                    x = copy.deepcopy(x)
                    x.tail = None
                    p.append(x)
                elif len(p):
                    p[-1].tail = (p[-1].tail or '') + x
                else:
                    p.text = (p.text or '') + x
            loose.clear()
            yield p
        loose.clear()

    def walk(e):
        loose.append(e.text or '')
        for k in e:
            if isinstance(k.tag, str) and k.tag not in ('script', 'style', 'hr'):
                if k.tag == 'table':
                    yield from flush()
                    yield k
                elif k.tag in BLOCK or any(True for _ in k.iter('p', 'table')):
                    yield from flush()
                    if k.tag != 'table' and any(True for x in k.iter(*BLOCK) if x is not k):
                        yield from walk(k)
                    else:
                        yield k
                    if k.find('.//img') is not None and not any(True for x in k.iter(*BLOCK) if x is not k):
                        yield k.find('.//img')
                elif k.tag == 'img':
                    yield from flush()
                    yield k
                else:
                    loose.append(k)
            loose.append(k.tail or '')
        yield from flush()

    return walk(root)


def esper(c, codes):
    """Rules like "20.13.102". The site wraps each citation it knows in a span with its full form."""
    with open(os.path.join(RAW, 'mt', 'ch', c + '.json'), encoding='utf-8') as f:
        rules = json.loads(re.sub('‚Ä([ìÌîÎôÔ])', lambda m: {'Ì': '–', 'Î': '—', 'Ô': '’'}[m.group(1).upper()], f.read()))   # dashes the state's own list has garbled
    own = re.compile(r'\d+\.\d+\.\d+[A-Z]*')

    def link(href, words):
        x = href[5:] if href.startswith('cite:') else ''
        if own.fullmatch(x):
            return '@' + x
        m = re.fullmatch(r'(\S+), MCA', x)
        return codes.key(m.group(1).replace(',', '')) or codes.key(m.group(1)) if m else None

    secs, group = [], None
    for r in rules:
        off = r['st'] != 'EFFECTIVE'
        if off and not set(r['sub']) & {'REVOKED', 'REPEALED', 'TRANSFERRED', 'EXPIRED', 'RESERVED', 'RENUMBERED'}:   # not in force yet, or an older text
            continue
        s = section(r['n'], re.sub(r'\s*\((?:REPEALED|TRANSFERRED)\)$', lambda m: ' (' + m.group(0).strip(' ()').capitalize() + ')', uncap(r['h'])))
        g = re.sub(r'^\w+ \S+: ', '', r['g'])
        s['g'], group = g if g != group else '', g
        secs.append(s)
        if off:
            s['st'] = 'gone'
            kind = next((k for k in ('TRANSFERRED', 'REVOKED', 'REPEALED', 'EXPIRED', 'RESERVED', 'RENUMBERED') if k in r['sub']))
            if not re.search('repealed|revoked|transferred|reserved|expired', s['h'], re.I):
                s['h'] += f' ({"Repealed" if kind == "REVOKED" else kind.capitalize()})'
            if r['f'].get('history'):
                s['x'].append([squash(r['f']['history'])])
            continue
        if not r.get('html'):
            s['b'] += [['p', ['The state publishes this rule only as a scanned copy.'], 0], ['fig']]
            continue
        root = lxml.html.fromstring(r['html']).find('.//body')
        for e in root.iter('span'):
            if e.get('citation-id'):
                e.tag = 'a'
                e.set('href', 'cite:' + re.sub(r'\s+', ' ', e.get('citation-id')).strip())
        raise_sup(root)
        head = False
        for e in leaves(root):
            if e.tag == 'img':
                s['b'].append(['fig'])
                continue
            if e.tag == 'table':
                s['b'] += rows(e)
                continue
            t = squash(e.text_content())
            if not t or not head and t.startswith(r['n']):
                head = head or bool(t)
                continue
            ps = pieces(e, link)
            m = re.match(r'(Authorizing|Implementing) statute\(s\)\s*:\s*|History\s*:\s*', t)
            if m:
                ps = cut(ps, len(re.match(r'[^:]*:\s*', plain(ps)).group(0)))
                if m.group(1) == 'Authorizing':
                    s['a'] = ps
                elif ps:
                    s['x'].append(tidy([('Implementing: ' if m.group(1) else 'History: ')] + ps))
                continue
            w = re.search(r'margin-left:\s*([\d.]+)pt', e.get('style') or '')
            s['b'].append(['p', ps, max(0, min(5, round((float(w.group(1)) - 57.6) / 28.8))) if w else 0])
        s['b'] = [x for x in s['b'] if x[0] != 'p' or squash(plain(x[1]))]
    return '', [], secs


# ---------------------------------------------------------------- Delaware: the site's own HTML for each regulation, sections "1.0 Scope"
_D = r'\d+[A-Z]*(?:-\d+[A-Z]*)?'
_DL = r'(?:\([\w.]+\))*'
DE_LINK = re.compile(r'\b(\d{1,2}) DE Admin\. Code (?:§+ ?)?(\d{3,4}[A-Z]?)(?!\d)'
                     r'|\b(\d{1,2})\s+Del\.\s?C(?:ode)?\.?,?\s*((?:§+|[Ss]ections?|[Ss]ec\.)\s*)(%s%s(?:(?:,? (?:and|or|to|through|&) |, ?|[–-])§*\s?%s%s)*)'
                     r'|(\b[Ss]ections?\s+|§+\s*)(%s)%s,? (?:of|and) (?:Chapter \w+,? (?:of )?)?Title (\d{1,2}),?(?: of)?(?: the)? Delaware Code' % (_D, _DL, _D, _DL, _D, _DL))


class Titles:
    """Delaware's section numbers start again in every title: (title, section) -> its key."""

    def __init__(self, codes):
        self.J, self.all = codes.J, {}
        for x in self.J['titles']:
            m = re.fullmatch(r'de(\d+)', x['t'])
            if m:
                self.all[m.group(1)] = Statutes('de', x['t']).keys

    def key(self, title, sec):
        t = self.all.get(title, {}).get(sec)
        return f'{t}/{sec}' if t else None


_DE = []


def de_links(t, codes):
    if not _DE:
        _DE.append(Titles(codes))
    res, at = [], 0
    for m in DE_LINK.finditer(t):
        if m.group(1):
            hits = [('@' + m.group(1) + ' DE Admin. Code ' + m.group(2), m.start(), m.end())]
        elif m.group(3):
            hits = [(_DE[0].key(m.group(3), n.group(1)), m.start(5) + n.start(1), m.start(5) + n.end()) for n in re.finditer(r'(?<![\w(])(%s)(%s)' % (_D, _DL), m.group(5))]
            if hits:   # the first one with its title, "5 Del.C. §141"
                hits[0] = (hits[0][0], m.start(), hits[0][2])
        else:
            hits = [(_DE[0].key(m.group(8), m.group(7)), m.start(), m.end())]
        for to, a, b in hits:
            if to:
                res += [t[at:a], [to, t[a:b]]]
                at = b
    return tidy([x for x in res + [t[at:]] if x])


def unmangle(m):
    """"â€™" -> "’": UTF-8 that the state's copy read as Windows text."""
    try:
        return b''.join(ch.encode('latin-1') if ord(ch) < 256 else ch.encode('cp1252') for ch in m.group(0)).decode('utf-8')
    except UnicodeError:
        return m.group(0)


def diamond(c, codes):
    with open(os.path.join(RAW, 'de', 'ch', c + '.json'), encoding='utf-8') as f:
        doc = json.load(f)
    body = re.sub(r'(?:ï¿½|\ufffd)+(?=\s?\d)', '§', (doc or {}).get('htmlBody') or '')   # the site lost its older pages' section signs
    body = re.sub(r'(?:ï¿½|\ufffd)+', ' ', re.sub(r'(?:[ÂÃ][\u0080-\u00bf]|â[\u0080-\u2122]{2})', unmangle, body))
    if not squash(re.sub(r'<[^>]+>', '', body)):
        return '', [], []
    root = lxml.html.fromstring('<div>' + re.sub(r'(?s)<!--.*?-->|<script.*?</script>', '', body) + '</div>')
    raise_sup(root)
    name, num = squash(doc['regulationName']), c.split(' Code ')[1]
    secs, pre, cur, n, body_on = [], [], None, 0, False
    page = re.fullmatch(r'(.* Code \d+)(?:-(\d+)\.0| Part (\d+))', c)   # one section ("1138-12.0") or part of a long regulation, printed on a page of its own
    inner = page and re.compile(r'(?:Section |§ ?)?(%s\.(\d+))\.?\s+([A-Z\[(“"].*)' % (page.group(2) or page.group(3)))
    for e in leaves(root):
        cls, t = (e.get('class') or '').lower(), squash(e.text_content())
        into = cur['b'] if cur else pre
        if e.tag in ('img', 'table'):
            into += [['fig']] if e.tag == 'img' else rows(e)
            body_on = True
            continue
        if not t:
            continue
        if not body_on and (e.tag == 'h3' or cls in ('chapter', 'title') or t in (name, squash(doc['titleName'])) or len(t) < 90 and t.upper() == t and not re.match(r'\d', t)):
            body_on = body_on or cls == 'title' or t == name
            continue
        m = inner and len(t) < 260 and inner.match(t)
        if m and int(m.group(2)) >= n and (m.group(2) != '0' or not secs) and ('section' in cls or len(t) < 130):
            n = int(m.group(2)) + 1
            cur = section(f'{page.group(1)}-{m.group(1)}', m.group(3))
            if re.fullmatch(r'\W*Reserved\W*', cur['h'], re.I):
                cur['st'] = 'gone'
            secs.append(cur)
            body_on = True
            continue
        m = not inner and re.match(r'(?:Section )?(\d{1,3})\.0?(?!\d|\.\d)\s*[-–:]?\s*(.*)', t)
        if m and ('section' in cls or len(t) < 250 and e.find('.//b') is not None or re.match(r'\d+\.0\s', t) and len(t) < 250) and (int(m.group(1)) == n + 1 or 'section' in cls and int(m.group(1)) > n):
            n = int(m.group(1))
            cur = section(f'{c}-{n}.0', m.group(2))
            if re.match(r'\W*(Repealed|Reserved|Deleted)\b', cur['h'], re.I) or re.search(r'[\[(](Repealed|Reserved)\b[^)\]]*[\])]$', cur['h'], re.I):
                cur['st'] = 'gone'
            secs.append(cur)
            body_on = True
            continue
        body_on = True
        ps = tidy([y for x in pieces(e, lambda *_: None) for y in de_links(x, codes)])
        if 'citation' in cls or re.fullmatch(r'(?:\(?\d+ DE Reg\. \d+ ?\(\d\d/\d\d/\d\d\)\)?[;,. ]*)+', t):
            (cur['x'] if cur else pre).append(ps if cur else ['p', ps, 0])
            continue
        if 'section' in cls:
            into.append(['h', t])
            continue
        d = re.search(r'-l(\d)', cls)
        k = re.match(r'\d+((?:\.\d+)+)\s', t)
        into.append(['p', ps, max(0, int(d.group(1)) - 1) if d else max(0, k.group(1).count('.') - 1) if k else 0])
    if page and len(secs) > 1 and not secs[0]['b'] and secs[0]['n'] == c:   # the page's own title
        secs.pop(0)
    pre = [x for x in pre if x[0] != 'p' or plain(x[1]) not in (name, name[len(num) + 1:]) and not re.match(r'\d{3,4}[A-Z]? [A-Z].{,110}$', plain(x[1]))] if secs else pre
    heads, top = {}, 0
    if not secs:   # numbered some other way ("100 General Statement")
        for i, x in enumerate(pre):
            m = re.match(r'(?:Rule |Section |§ ?)?(\d{1,4})([A-Za-z]?)[.:]?\s+([A-Z“"].{2,130})$', x[1] if x[0] == 'h' else plain(x[1])) if x[0] in 'hp' else None
            if m and int(m.group(1)) > top and not m.group(3).endswith((';', ',', ':')) and (x[0] == 'h' or not m.group(3).endswith('.')):
                top = int(m.group(1))
                heads[i] = m
    if len(heads) > 3:
        flat, pre = pre, []
        for i, x in enumerate(flat):
            m = heads.get(i)
            if m:
                secs.append(section(f'{c}-{m.group(1)}{m.group(2)}', m.group(3)))
            elif x[0] == 'p' and secs and re.fullmatch(r'\d+ DE Reg\. \d+ ?\([\d/]+\)', plain(x[1])):
                secs[-1]['x'].append(x[1])
            else:
                (secs[-1]['b'] if secs else pre).append(x)
    if not secs and pre:   # a regulation printed without numbered sections stands as one
        flat, pre = pre, []
        secs = [section(c, name[len(num) + 1:] if name.startswith(num) else name)]
        for x in flat:
            note = x[0] == 'p' and re.fullmatch(r'\d+ DE Reg\. \d+ ?\([\d/]+\)', plain(x[1]))
            secs[0]['x' if note else 'b'].append(x[1] if note else x)
        if re.search(r'[\[(]Repealed\b[^)\]]*[\])]$', secs[0]['h'], re.I):
            secs[0]['st'] = 'gone'
    law = [p for x in pre or secs[:1] and secs[0]['b'] if x[0] == 'p' and len(plain(x[1])) < 160 and re.match(r'\W*(?:Authority:?\W*)?\d+\s+Del\.\s?C', plain(x[1])) for p in x[1]]
    for s in secs:
        got = [p for x in s['b'] if x[0] == 'p' for p in x[1] if not isinstance(p, str) and p[0][0] != '@'] if re.search(r'\bauthority\b', s['h'], re.I) else []
        s['law'] = got
    if secs:
        seen = {}
        for p in [p for p in law if not isinstance(p, str) and p[0][0] != '@'] + [p for s in secs for p in s.pop('law')]:
            seen.setdefault(p[0], p)
        for p in seen.values():
            secs[0]['a'] += ['; ', p] if secs[0]['a'] else [p]
    return re.sub(r'^(?:%s|Part \d+|\d+\.0)[\s–-]+' % re.escape(num), '', name), pre, secs


# ---------------------------------------------------------------- New Hampshire: Word pages saved as HTML, one or more chapters in each
_NHS = r'\d+(?:-[A-Z]+)?:\s?\d+(?:-[a-z]+)?(?!\d)'
NH_LINK = re.compile(r'(?<![\w-])((?!CFR|USC|RSA)[A-Z][A-Za-z]{0,5}(?:-[A-Z][A-Za-z]{0,4})?) (\d{3,5}\.\d{2,3})(?!\d)|(?<![\w-])(%s)|(?<=\d )(U\.S\.C\.?|USC|CFR) ?\d*' % _NHS)


def nh_links(t, codes):
    """ "RSA 21-I:4 and RSA 21-I:5" and "Adm 102.04(a)"; settle() drops the rules that are not here."""
    res, at = [], 0
    for m in NH_LINK.finditer(t):
        if m.group(1):
            to = f'@{m.group(1)} {m.group(2)}'
        elif m.group(3) and re.search(r'\bRSAs?\b', t[max(0, m.start() - 200):m.start()]):   # "8:30" is a time
            to = codes.key(m.group(3).replace(' ', ''))
        else:
            continue
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    return tidy([x for x in res + [t[at:]] if x])


def nh_depth(t, was):
    """(a), (1), a., 1., (i); nothing for a paragraph without a mark"""
    m = re.match(r'(?:\(([a-z]{1,3}|\d{1,3})\)|([a-z]{1,2}|\d{1,2})\.)\s', t)
    if not m:
        return None
    if m.group(2):
        return 3 if m.group(2).isdigit() else 2
    return 1 if m.group(1).isdigit() else 4 if was >= 3 and re.fullmatch('[ivxl]+', m.group(1)) else 0


def granite(codes, listed, problems):
    """The state's chapter ("Env-Wq 1000") is the reader's; its parts are the headings between sections. What each rule
    carries out is in a table at the chapter's end, which gives the sections their statutes."""
    head = re.compile(r'(CHAPTER|PART|Part)\s+([A-Z][\w-]*(?: ?- ?[A-Z]\w*)?)\s+(\d{3,5})\b[\s:.–-]*(.*)')
    for name, _, _, group in listed:
        p = os.path.join(RAW, 'nh', 'ch', name + '.html')
        if not os.path.exists(p):
            problems.append(f'{name}: no page')
            continue
        with open(p, 'rb') as f:
            data = f.read()
        s = data.decode('utf-8' if re.search(rb'charset="?utf-8', data[:3000], re.I) else 'cp1252', 'replace')
        s = re.sub(r'(?s)<!--.*?-->|<!\[[^>]*\]>|<script.*?</script>|<style.*?</style>', '', s)
        root = lxml.html.fromstring(s).find('.//body')
        for e in list(root.iter('del')):
            e.drop_tree()
        raise_sup(root)
        chaps, chap, cur, part, mode, was, last = [], None, None, '', '', 0, ''
        for e in leaves(root):
            t = squash(e.text_content()) if e.tag != 'img' else ''
            if e.tag not in ('img', 'table') and not t:
                continue
            m = head.match(t) if e.tag not in ('img', 'table') and len(t) < 400 else None
            if m and m.group(1) == 'CHAPTER':
                pre = m.group(2).replace(' ', '')
                chap = {'c': f'{pre} {m.group(3)}', 'p': pre, 'h': m.group(4), 'pre': [], 's': [], 'law': []}
                chaps.append(chap)
                cur, part, mode, was = None, '', '', 0
                continue
            if not chap:
                continue
            if m and m.group(2).replace(' ', '') == chap['p'] and (mode != 'app' or int(m.group(3)) > int(part)):   # an appendix can stand in the middle
                part, cur, mode, law = m.group(3), None, '', None
                chap['part'] = f"Part {chap['p']} {part}: {m.group(4)}".rstrip(': ')
                chap['partlaw'] = None
                if re.search(r'\b(RESERVED|EXPIRED|REPEALED)\b', m.group(4)):
                    chap['s'].append(dict(section(f"{chap['p']} {part}", m.group(4)), st='gone', part=chap['part'], own=None, at=len(chap['pre']), raw=t))
                    cur = chap['s'][-1]
                continue
            into = chap['s'][-1]['b'] if mode == 'app' and chap['s'] else cur['b'] if cur else chap['pre']
            if e.tag in ('img', 'table'):
                if e.tag == 'table' and mode == 'app' and re.search('(?i)statut', squash(' '.join(plain(x[1]) if x[0] == 'p' else x[1] for x in into[-2:] if x[0] in 'hp') + ' ' + t[:200])):
                    chap.setdefault('tables', []).append(rows(e))
                into += [['fig']] if e.tag == 'img' else rows(e)
                continue
            if re.match(r'APPENDI(X|CES)\b|Appendix( [A-Z0-9])?\W{0,3}(:|$|[A-Z])', t) and len(t) < 200 and part:
                mode = 'app'
                (chap['s'][-1]['b'] if chap['s'] else chap['pre']).append(['h', t])
                continue
            m = re.match(r'(?:Section )?([A-Z][\w-]*(?: ?- ?[A-Z]\w*)?)\s+(\d{3,5})\.(\d{2,3})(?!\d)[\s.:]*(.*)', t) if mode != 'app' else None
            if m and m.group(1).replace(' ', '').lower() == chap['p'].lower() and m.group(2) == part:
                n, rest = f"{chap['p']} {part}.{m.group(3)}", m.group(4)
                u = squash(' '.join(x.text_content() for x in e.iter('u')))
                q = re.match(r'(.{2,200}?)\s*[.:](?=\s|$)\s*(.*)', rest)
                h, body = rest, ''
                if u and rest.startswith(u[:12]):   # the heading is underlined, sometimes in several pieces
                    k = 0
                    for w in e.iter('u'):
                        w = squash(w.text_content())
                        i = rest.find(w, k) if w else -1
                        if 0 <= i <= k + 3:
                            k = i + len(w)
                    h, body = rest[:k], rest[k:].lstrip(' .')
                elif re.match(r'["“]', rest) and re.match(r'["“]([^"”]{1,100})["”]', rest):   # a definition stands under its own term
                    h, body = re.match(r'["“]([^"”]{1,100})["”]', rest).group(1).rstrip(',.'), rest
                elif q:
                    h, body = q.group(1), q.group(2)
                cur = dict(section(n, h.rstrip(' .:')), part=chap['part'], own=chap.get('partlaw'), at=len(chap['pre']), raw=t)
                chap['s'].append(cur)
                mode, was = '', 0
                if re.search(r'\b(RESERVED|EXPIRED|REPEALED|Reserved|Expired|Repealed)\b', cur['h']) and len(body) < 60:
                    cur['st'] = 'gone'
                if body:
                    cur['b'].append(['p', nh_links(body, codes), 0])
                continue
            w = re.search(r'margin-left:\s*([\d.]+)(pt|in)', e.get('style') or '')
            far = w and float(w.group(1)) * (72 if w.group(2) == 'in' else 1) > 180
            if cur and mode != 'app' and (re.match(r'Source\b\W', t) or far and (mode == 'src' or re.match(r'(New\.|#\d|\(See Revision)', t)) or mode == 'src' and re.match(r'(New\.|#\d{3})', t)):
                mode = 'src'
                cur['x'].append(nh_links(t, codes))
                continue
            if mode == 'src':
                mode = ''
            m = re.match(r'(?:Statutory )?Authority(?::\s*|\s+(?=RSA))(.*)', t, re.I) if not cur else None
            if m:
                ps = nh_links(t, codes)
                got = cut(ps, len(t) - len(m.group(1)))
                if part:
                    chap['partlaw'] = got
                    continue
                chap['law'] = got
            ps = nh_links(t, codes)
            d = nh_depth(t, was)
            if d is not None:
                was = d
            if into is chap['pre'] and part and chap.get('noted') != part:
                chap['noted'] = part
                into.append(['h', chap['part']])
            into.append(['p', ps, d if d is not None else 1 if w and cur and not far and was else 0])
        if not chaps:
            problems.append(f'{name}: no chapter')
        for x in chaps:
            # the state's revision notes list rules by number too; a rule itself ends in a "Source." note
            real = {s['n'] for s in x['s'] if s['x']}
            fake = [s for s in x['s'] if not s['x'] and (s['n'] in real or not s['b'] and not s['st'])]
            for s in reversed(fake):
                x['pre'][s['at']:s['at']] = [['p', nh_links(s['raw'], codes), 0]] + s['b'][re.sub(r'\W', '', plain(s['b'][0][1])) in re.sub(r'\W', '', s['raw']) if s['b'] and s['b'][0][0] == 'p' else 0:]
            x['s'] = [s for s in x['s'] if not any(s is f for f in fake)]
            byrule = {}
            for t in x.get('tables', []):
                for r in t:
                    cells = [c if isinstance(c, str) else c[0] for c in r[1]]
                    law = ' '.join(cells[1:])
                    if len(cells) < 2 or 'RSA' not in law:
                        continue
                    for a, b in re.findall(r'(\d{3,5}(?:\.\d{2,3})?)(?:\([\w)( -]*\))?(?:\s*(?:-|–|through|thru|to)\s*(?:%s\s*)?(\d{3,5}(?:\.\d{2,3})?))?' % re.escape(x['p']), cells[0]):
                        for s in x['s']:
                            n, (lo, hi) = s['n'].split(' ')[1], (a, b or a)
                            if '.' in n and tuple(map(int, lo.split('.'))) <= tuple(map(int, n.split('.')))[:lo.count('.') + 1] and tuple(map(int, n.split('.')))[:hi.count('.') + 1] <= tuple(map(int, hi.split('.'))) or lo == x['c'].split(' ')[1]:
                                byrule.setdefault(s['n'], [])
                                if law not in byrule[s['n']]:
                                    byrule[s['n']].append(law)
            used = {w for s in x['s'] for b in s['b'] if b[0] == 'p' for w in re.findall(r"[A-Za-z0-9'’]+", plain(b[1]))}
            title = lambda g: re.sub(r'(?<=: ).*', lambda m: uncap(m.group(0), used), g)
            x['pre'] = [['h', title(b[1])] if b[0] == 'h' else b for b in x['pre']]
            shown = None
            for s in x['s']:
                own, g, _, _ = s.pop('own'), s.pop('part'), s.pop('at'), s.pop('raw')
                s['g'], shown = title(g) if g != shown else '', g
                s['a'] = nh_links('; '.join(byrule.get(s['n'], [])), codes) or list(own or x['law'])
                tail = plain(s['x'][-1]) if s['x'] else ''
                if not s['st'] and not s['b'] and re.search(r'(EXPIRED[:,]? \d[\d-]*|\brpld by #.{1,40})\W*$', tail):
                    s['st'] = 'gone'
            if not x['s'] and not re.search('EXPIRED|RESERVED|REPEALED', x['h'], re.I):
                problems.append(f"{x['c']}: no sections ({x['h'][:60]})")
            yield x['c'], re.sub(r'^[-–\s]+', '', x['h']), '', group, x['pre'], x['s']


# ---------------------------------------------------------------- Rhode Island: one page for each part, its Word styles kept as classes
RI_LINK = re.compile(r'(?<![\w-])(\d{3}-RICR-\d{2,3}-\d\d-\d+[A-Z]?(?:\.\d+)?)|(?<![\w.-])(\d+[A-Z]?(?:\.\d+)?-\d+(?:\.\d+)?-\d+(?:\.\d+)?)(?![\w-])|§+\s?(\d+\.\d+)(?![\w-])')


def ri_links(t, codes, here):
    """ "R.I. Gen. Laws § 23-3-5.1", "250-RICR-40-05-1.5", and "§ 1.5(A)" for a section of the same part"""
    res, at = [], 0
    for m in RI_LINK.finditer(t):
        a = m.start()
        if m.group(1):
            to = '@' + m.group(1)
        elif m.group(2):
            to = codes.key(m.group(2))
        else:
            to = '@' + here + m.group(3)[m.group(3).index('.'):] if m.group(3).split('.')[0] == here.split('-')[-1] and not re.search(r'(?:C\.?F\.?R\.?|Code|RICR\S*)\s*$', t[:a]) else None
        if to:
            res += [t[at:a], [to, m.group(0)]]
            at = m.end()
    return tidy([x for x in res + [t[at:]] if x])


def ocean(c, codes):
    """"100-RICR-40-00-1" and its sections, "100-RICR-40-00-1.1"."""
    with open(os.path.join(RAW, 'ri', 'ch', c + '.html'), encoding='utf-8', errors='replace') as f:
        s = f.read()
    over = re.search(r'(?s)Regulation Authority:?(.*?)(?:Purpose and Reason|<a class)', s)
    law = ri_links(squash(html.unescape(re.sub(r'<[^>]+>', ' ', over.group(1)))), codes, c) if over else []
    i, j = s.find('id="first"'), s.find('id="second"')
    if i < 0 or not re.search(r'<strong>\s*ACTIVE RULE', s):
        return '', [], []
    s = re.sub(r'(?s)<head>.*?</head>|<style.*?</style>|<script.*?</script>|<!--.*?-->|</?(?:html|body)[^>]*>', '', s[s.index('>', i) + 1:s.rindex('<', i, j)])
    k = re.search(r'(?s)Download Regulation.*?</div>', s)
    root = lxml.html.fromstring('<div>' + (s[k.end():] if k else s) + '</div>')
    raise_sup(root)
    part, secs, pre, cur, n, deep = c.split('-')[-1], [], [], None, 0, 0
    for e in leaves(root):
        into = cur['b'] if cur else pre
        if e.tag in ('img', 'table'):
            into += [['fig']] if e.tag == 'img' else rows(e)
            continue
        kids = [k for k in e if isinstance(k.tag, str)]
        if len(kids) > 1 and not (e.text or '').strip() and re.fullmatch(r'\s*(?:\(?\w{1,5}[.)]+|[\d.]+)\s*', kids[0].text_content()) and not (kids[0].tail or '').strip():
            kids[0].tail = ' '   # the number stands in a box of its own
        cls, t = e.get('class') or '', squash(e.text_content())
        if not t:
            continue
        m = re.match(r'%s\.(\d+)(?!\.?\d)\.?\s*(.*)' % re.escape(part), t)
        if m and len(t) < 300 and ('heading1' in cls.lower().replace('-', '') or int(m.group(1)) == n + 1 and (e.tag[0] == 'h' or e.find('.//b') is not None or not cls.startswith('pt-RICRPara') and len(t) < 160)) and int(m.group(1)) > n:
            n, deep = int(m.group(1)), 0
            cur = section(f'{c}.{n}', m.group(2))
            if re.search(r'\b(Reserved|Repealed|RESERVED|REPEALED)\b', cur['h']) and len(cur['h']) < 40:
                cur['st'] = 'gone'
            secs.append(cur)
            continue
        if 'Heading' in cls or 'Subheading' in cls:
            into.append(['h', t])
            continue
        d = re.search(r'Paragraph(\d)', cls)
        w = re.search(r'margin-left:\s*([\d.]+)in', e.get('style') or '')
        deep = int(d.group(1)) - 1 if d else max(0, round(float(w.group(1)) * 2) - 1) if w else deep if e.tag == 'li' or cls.startswith('pt-List') else 0
        into.append(['p', tidy([y for x in pieces(e, lambda *_: None) for y in ri_links(x, codes, c)]), min(deep, 6)])
    if not secs and pre:
        secs, pre = [dict(section(c, ''), b=pre)], []
    for s in secs:
        s['a'] = law
        if len(s['b']) == 1 and s['b'][0][0] == 'p' and re.fullmatch(r'\W*(Reserved|Repealed)\W*', plain(s['b'][0][1]), re.I):
            s['st'] = 'gone'
    return '', pre, secs


# ---------------------------------------------------------------- Arkansas: a page for each section, its depth in runs of seven hard spaces
AR_LINK = re.compile(r'(?<![\w.-])(\d{1,2}) CAR (?:§+ ?(\d+[A-Z]?-\d+[A-Z]?(?:\.\d+)?)|[Pp](?:t\.|art) ?(\d+[A-Z]?))(?![\w-])|(?<![\w.-])(\d{1,2}-\d+[A-Z]?-\d+(?:\.\d+)?)(?![\w-])')


def ar_links(t, codes):
    res, at = [], 0
    for m in AR_LINK.finditer(t):
        to = f'@{m.group(1)} CAR § {m.group(2)}' if m.group(2) else f'@{m.group(1)} CAR pt. {m.group(3)}' if m.group(3) else codes.key(m.group(4))
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    return tidy([x for x in res + [t[at:]] if x])


def natural(c, codes):
    """"3 CAR pt. 1" and its sections, "3 CAR § 1-101"; an appendix stands after them under its own name."""
    with open(os.path.join(RAW, 'ar', 'ch', c + '.json'), encoding='utf-8') as f:
        listed = json.load(f)
    secs, group = [], None
    for r in listed:
        n = re.sub(r'^\d+ CAR (?:pt\. \w+,? ?)?(?=App)', c + ', ', r['n']) if r['app'] else r['n']
        s = section(n, re.sub(r'^(?:%s|Appendix \w+\.(?=\s+\S))\W*' % re.escape(r['n']), '', r['h']).rstrip('. '))
        s['g'], group = r['g'] if r['g'] != group else '', r['g']
        secs.append(s)
        if r['off'] or r['reserved'] or re.fullmatch(r'\W*(\[?(Repealed|Reserved|Deleted|Expired)\W*)+', s['h'], re.I):
            s['st'] = 'gone'
        root = lxml.html.fromstring('<div>' + re.sub(r'(?s)<style.*?</style>|<script.*?</script>|<!--.*?-->', '', r['html']) + '</div>')
        raise_sup(root)
        for e in leaves(root):
            if e.tag in ('img', 'table'):
                s['b'] += [['fig']] if e.tag == 'img' else rows(e)
                continue
            raw = e.text_content()
            t = squash(raw)
            if not t or not s['b'] and t.startswith(r['n']) and len(t) < len(r['n']) + len(s['h']) + 40:
                continue
            d = len(re.match(r'[\s\xa0]*', raw).group(0).replace(' ', '')) // 7
            s['b'].append(['p', tidy([y for x in pieces(e, lambda *_: None) for y in ar_links(x, codes)]), max(0, min(6, d - 1))])
        if r['app'] and not s['b']:
            s['b'].append(['p', ['The state publishes this appendix as a PDF. Open the official text to read it.'], 0])
        notes = lxml.html.fromstring('<div>' + r['notes'] + '</div>') if r['notes'].strip() else []
        for lab in notes.iter('label') if len(notes) else []:
            val = lab.getnext()
            if val is None or not squash(val.text_content()):
                continue
            kind = squash(lab.text_content()).rstrip(':')
            for b in val.iter('br', 'p', 'div'):
                b.tail = '\n' + (b.tail or '')
            for line in val.text_content().split('\n'):
                if squash(line):
                    ps = ar_links(squash(line), codes)
                    if kind.startswith('Authorit'):
                        s['a'] += (['; '] if s['a'] else []) + ps
                    else:
                        s['x'].append(ps)
    return '', [], secs


# ---------------------------------------------------------------- Utah: one Word file a rule, "R51-3-1.  Purpose." in bold, then KEY and the law behind it
UT_LINK = re.compile(r'(?<![\w.-])(?:(R\d{1,4}[A-Za-z]*-\d+[A-Za-z]*(?:-\d+[A-Za-z]*(?:\.\d+)?)?)|(\d{1,3}[A-Z]?-\d{1,3}[a-z]?-\d{1,4}(?:\.\d+)?))(?![\w-])')
UT_MARK = re.compile(r'\((\d{1,3}|[A-Za-z]{1,5})\)|(\d{1,3}|[A-Z]|[a-z]|[ivx]{2,4})(?:\.(?=\s)|\)(?=\s))')


def ut_links(t, codes):
    res, at = [], 0
    for m in UT_LINK.finditer(t):
        to = '@' + m.group(1).upper() if m.group(1) else codes.key(m.group(2))
        if to:
            res += [t[at:m.start()], [to, m.group(0)]]
            at = m.end()
    return tidy([x for x in res + [t[at:]] if x])


def ut_depth(t, seen):
    """seen: the kinds of mark now open, outermost first, each with its last value. A kind seen before goes back to its own
    level; a new kind stands one deeper. "(i)" is a letter after "(h)" and a numeral anywhere else. None: no mark."""
    m = re.match(r'(\d{3})(?:\.(\d{3}))?\.\s', t)   # "131.200.": every digit but a nought is a level
    if m:
        seen.clear()
        return max(0, len(re.sub('0', '', m.group(1) + (m.group(2) or ''))) - 2)
    d, at, m = None, 0, UT_MARK.match(t)
    while m:
        k, form = m.group(1) or m.group(2), '.' if m.group(0)[-1] == '.' else '('   # a "2)" in a list of "(1)" is a slip
        kind = '1' if k.isdigit() else 'Aa' if re.fullmatch('[A-Z][a-z]', k) else 'A' if k.isupper() else 'a' if k.islower() else ''
        if not kind:
            break
        if kind in 'Aa' and kind != 'Aa' and re.fullmatch('[ivxl]+', k.lower()):
            last = next((v for q, v in seen if q == form + kind), '').lower()
            if k.lower() != {'h': 'i', 'u': 'v', 'w': 'x', 'k': 'l', 'hh': 'ii', 'uu': 'vv', 'ww': 'xx'}.get(last):
                kind += 'r'
        i = next((i for i, (q, _) in enumerate(seen) if q == form + kind), len(seen))
        seen[i:] = [(form + kind, k)]
        d = i if d is None else d
        at = m.end()
        m = UT_MARK.match(t, at) if form == '(' else None
    return d


def beehive(c, codes):
    import zipfile
    from lxml import etree
    with zipfile.ZipFile(os.path.join(RAW, 'ut', 'ch', c + '.docx')) as z:
        root = etree.fromstring(z.read('word/document.xml'), etree.XMLParser(resolve_entities=False, huge_tree=True))
        num = Numbers(z)
    head = re.compile(r'(%s-\d+[A-Za-z]*(?:[.-]\d+)*)\.?\s*(.*)$' % re.escape(c), re.I)
    name, pre, secs, cur, seen, deep, law, notes, end = '', [], [], None, [], 0, [], [], False
    for el in root.find(W + 'body').iter(W + 'p', W + 'tbl'):
        if any(a.tag in (W + 'tbl', W + 'txbxContent') for a in el.iterancestors()):
            continue
        to = cur['b'] if cur else pre
        if el.tag == W + 'tbl':
            to.extend(docrows(el))
            continue
        if any(el.find('.//' + W + k) is not None for k in ('drawing', 'pict', 'object')):
            to.append(['fig'])
        t = squash(num.label(el) + wtext(el)).replace('\u2011', '-')
        if not t:
            continue
        strong = [bold(r) for r in el.iter(W + 'r') if squash(''.join(x.text or '' for x in r.iter(W + 't')))]
        strong = bool(strong) and strong[0]
        if re.match(r'KEY\s*:', t):
            end = True
            continue
        m = re.match(r'(Date of (?:Last Change|Enactment)[^:]*|Notice of Continuation[^:]*|Authorizing[^:]{0,60}Law)\s*:\s*(.*)$', t)
        if m and (end or strong):
            end = True
            if m.group(1).startswith('Auth'):
                law = ut_links(m.group(2), codes)
            elif m.group(2):
                notes.append([f'{m.group(1)}: {m.group(2)}'])
            continue
        if end and law and not strong and not head.match(t) and re.match(r'[\d;,]', t):   # the list of laws goes on
            law = tidy(law + [' '] + ut_links(t, codes))
            continue
        m = head.match(t)
        if m and strong and len(t) < 500:
            n = m.group(1).upper()
            cur, seen, deep, end = section(n, m.group(2).rstrip('. ')), [], 0, False
            if re.match(r'[\[(]?(Repealed|Reserved|Rescinded|Deleted)\b', cur['h'], re.I):
                cur['st'] = 'gone'
            secs.append(cur)
            continue
        if not cur:
            m = re.match(r'%s\.\s*(.*)$' % re.escape(c), t, re.I)
            if m and not name:
                name = m.group(1).rstrip('. ')
            elif not re.match(r'R\d+[A-Za-z]*\.', t):
                pre.append(['p', ut_links(t, codes), 0])
            continue
        if strong and len(t) < 200 and not UT_MARK.match(t) and all(bold(r) for r in el.iter(W + 'r') if squash(''.join(x.text or '' for x in r.iter(W + 't')))):
            cur['b'].append(['h', t])
            seen, deep = [], 0
            continue
        d = ut_depth(t, seen)
        cur['b'].append(['p', ut_links(t, codes), min(d or 0, 6)])
    for s in secs:
        s['a'] = list(law)
        s['x'] = list(notes)
    return name, pre, secs


WHOLE = {'nc': north, 'la': bayou, 'mo': ozark, 'mi': lakes, 'nh': granite}   # these read files that hold several of the reader's chapters
PARSE = {'nv': nevada, 'mn': minnesota, 'sd': dakota, 'sc': carolina, 'ia': iowa, 'ky': kentucky, 'nd': peace, 'in': hoosier, 'wv': mountain, 'mt': esper, 'de': diamond, 'ri': ocean, 'ar': natural, 'ut': beehive}


# ---------------------------------------------------------------- shared output
def borrowed(ps):
    """Takes out a private group's code that a rule reprints by permission (New Hampshire's Int 501.04): the words aren't the state's.
    It runs from the last appendix heading, table row or note before the first notice of permission to the last notice."""
    said = lambda x: plain(x[1]) if x[0] in ('p', 'h') else ''
    at = [i for i, x in enumerate(ps) if re.match(r'\W*(?:Reprinted|Used|Reproduced) (?:with|by) (?:the )?permission\b', said(x))]
    if not at:
        return 0
    i = max((i for i in range(at[0]) if ps[i][0] == 'row' or re.match(r'\W*APPENDIX\b', said(ps[i]), re.I)), default=max(at[0] - 1, 0)) + 1
    n = at[-1] + 1 - i
    ps[i:at[-1] + 1] = [['p', ['[A private organization owns the text printed here in the official rule, so it is left out. Read it in the official text.]'], 0]]
    return n


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def monthly(d):
    """Nevada's "10-26" revision dates -> "2026-10"."""
    m = re.match(r'(\d{1,2})-(\d{2})$', d or '')
    return f"{'19' if int(m.group(2)) > 60 else '20'}{m.group(2)}-{int(m.group(1)):02d}" if m else ''


def once(secs):
    """A number used again after a repeal is printed twice (Minnesota's "3300.3100 MR 1985 [Repealed]"): keep the rule in force."""
    there = {s['n'] for s in secs if not s['st']}
    seen, kept = set(), []
    for s in secs:
        if s['st'] and (s['n'] in there or s['n'] in seen):
            continue
        seen.add(s['n'])
        kept.append(s)
    return kept


def build(st):
    I, codes = INFO[st], Statutes(st)
    with open(os.path.join(RAW, st, 'chapters.json'), encoding='utf-8') as f:
        listed = json.load(f)
    if st == 'mi':   # the state's lists mix an agency's divisions; the reader keeps each one together
        first = {}
        listed.sort(key=lambda r: first.setdefault(r[3].split(': ')[0], len(first)) * 1000 + first.setdefault(r[3], len(first)))
    chapters, problems = [], []
    if st in WHOLE:
        for c, h, d, g, pre, secs in list(WHOLE[st](codes, listed, problems)):
            chapters.append([c, h, d, g, pre, once(secs)])
        listed = []
    for c, h, d, g in listed:
        p = os.path.join(RAW, st, 'ch', c.replace(':', '-'))
        if st != 'ky' and not any(os.path.exists(p + x) and os.path.getsize(p + x) > 200 for x in ('.html', '.docx', '.00.docx', '.pdf', '.json')):
            problems.append(f'{c}: no page')
            continue
        title, pre, secs = PARSE[st](c, codes)
        if st == 'nv':   # the file names pad chapter numbers (NAC-038.html); citations don't (NAC 38.010)
            c = c.lstrip('0')
        if not secs:
            problems.append(f'{c}: no sections ({h or title})')
            d = 'scan' if st == 'wv' and pre and 'scanned copy' in pre[0][1][0] else d
        if st == 'ut':   # the file's own "Date of Last Change" goes before the date its version was loaded
            m = re.search(r'Date of [^:]*: (\w+) \d+, (\d{4})', ' '.join(plain(x) for x in secs[0]['x']) if secs else '')
            if m and m.group(1)[:3] in MONTHS:
                d = f'{m.group(2)}-{MONTHS.index(m.group(1)[:3]) + 1:02d}'
        secs = once(secs)
        for s in secs:   # a heading left inside brackets, or a section with no words at all
            if not s['b'] and not s['h']:
                problems.append(f"{s['n']}: empty")
        chapters.append([c, (title if st == 'de' else '') or h or title, monthly(d) if st == 'nv' else d, g, pre, secs])
    for c in chapters:
        for s in c[5]:
            k = borrowed(s['b'])
            if k:
                problems.append(f"{s['n']}: {k} paragraphs reprinted from a private publisher left out")
        words = {w for s in c[5] for b in s['b'] if b[0] == 'p' for w in re.findall(r"[A-Za-z0-9'’]+", plain(b[1]))}
        c[1], c[3] = uncap(c[1], words), uncap(c[3], words)
        for s in c[5]:
            s['h'] = uncap(s['h'], words)
            s['g'] = ' · '.join(uncap(x, words) for x in s['g'].split(' · '))
    known = {s['n']: c[0] for c in chapters for s in c[5]}
    dup = [n for n, k in Counter(s['n'] for c in chapters for s in c[5]).items() if k > 1]
    lost, good = Counter(), 0

    first = {c[0]: c[5][0]['n'] for c in chapters if c[5]} if st in ('de', 'ri', 'ar', 'ut') else {}   # a whole regulation: its first section

    def settle(ps):
        """Keep links to this code's sections only where the section is here."""
        nonlocal good
        res = []
        for p in ps:
            if not isinstance(p, str) and p[0][1:] in first:
                p = ['@' + first[p[0][1:]], p[1]]
            if not isinstance(p, str) and p[0][0] == '@':
                if p[0][1:] not in known:
                    lost[p[0]] += 1
                    p = p[1]
                elif st in WHOLE or st in ('de', 'ar', 'ut'):   # the reader can't tell the chapter from the number
                    p = [p[0] + '@' + known[p[0][1:]], p[1]]
            good += not isinstance(p, str)
            res.append(p)
        return tidy(res)

    out = os.path.join(OUT, st)
    if not CHECK:
        shutil.rmtree(out, ignore_errors=True)
    toc, find, auth, live, chars = [], [], {}, 0, 0
    for c, h, d, g, pre, secs in chapters:
        pages, cur, size, listing = [], [], 0, []
        for s in secs:
            a = settle(s['a'])
            b = [[x[0], settle(x[1]), x[2]] if x[0] == 'p' else x for x in s['b']]
            row = [s['n'], a, b, [settle(x) for x in s['x']]]
            n = len(json.dumps(row, ensure_ascii=False))
            if cur and size + n > PAGE:
                pages.append(cur)
                cur, size = [], 0
            cur.append(row)
            size += n
            chars += n
            listing.append([s['n'], s['h'], len(pages), 1 if s['st'] else 0, s['g']])
            if not s['st']:
                live += 1
                find.append([s['n'], s['h'], c])
                for p in a:
                    if not isinstance(p, str) and p[0][0] != '@':
                        t, k = p[0].split('/', 1)
                        r = auth.setdefault(t, {}).setdefault(k, [])
                        if not r or r[-1][0] != s['n']:
                            r.append([s['n'], s['h'], c])
        if cur:
            pages.append(cur)
        if not toc or toc[-1][0] != g:
            toc.append([g, []])
        toc[-1][1].append([c, h, sum(1 for s in secs if not s['st']), d])
        if not CHECK:
            f = c.replace(':', '-')
            write(os.path.join(out, 'ch', f + '.json'), {'h': h, 'g': g, 'd': d, 'n': len(pages), 'pre': [[x[0], settle(x[1]), x[2]] if x[0] == 'p' else x for x in pre], 's': listing})
            for i, p in enumerate(pages):
                write(os.path.join(out, 'tx', f'{f}.{i}.json'), p)
    print(f'{st}: {len(chapters)} chapters, {len(known)} sections ({live} in force), {chars / 1e6:.1f} MB; {good} links, '
          f'{sum(lost.values())} to sections not here; authority for {sum(len(v) for v in auth.values())} statute sections')
    print('  repeated section numbers:', len(dup), dup[:8])
    print('  problems:', len(problems), problems[:12])
    print('  links left as text, most common:', lost.most_common(5))
    if len(chapters) < I['min'][0] or live < I['min'][1]:
        sys.exit(f"{st}: fewer than the expected {I['min']} chapters and sections; nothing published")
    if CHECK:
        return
    write(os.path.join(out, 'toc.json'), toc)
    write(os.path.join(out, 'find.json'), find)
    for t, m in auth.items():
        write(os.path.join(out, 'auth', t + '.json'), m)
    with open(os.path.join(RAW, st, 'got.txt')) as f:
        got = f.read().strip()
    idx = {}
    if os.path.exists(INDEX):
        with open(INDEX, encoding='utf-8') as f:
            idx = json.load(f)
    idx[st] = {k: I[k] for k in ('state', 'name', 'cite', 'sec', 'ch', 'by', 'home', 'url', 'short')}
    idx[st].update({'got': got, 'chapters': len(chapters), 'live': live, 'auth': sorted(auth), 'ex': find[len(find) // 3][0]})
    write(INDEX, dict(sorted(idx.items())))


if __name__ == '__main__':
    for st in [a for a in sys.argv[1:] if not a.startswith('-')]:
        build(st)
