"""State constitutions for the code readers that had none (Dec 17, 2026): Arkansas, Arizona, Colorado, Georgia, Iowa, Kentucky,
Maine, Massachusetts, Mississippi, Missouri, Nebraska, Tennessee, Virginia and Wyoming.

  python scripts/state_constitutions.py [ar az ...]     build <st>cons into docs/data/usc (outline) and data/raw/uscode/shards,
                                                         and add the title to each state's entry in docs/data/usc/states.js
  python scripts/state_constitutions.py --verify [st]   compare every section with the official text (report, no writes)

Sources (all public domain state texts; credit in each state's src):
  - Massachusetts: the Legislature's constitution page (malegislature.gov/Laws/Constitution), parsed here.
  - Arizona: the Legislature's constitution PDF (azleg.gov/const/arizona_constitution.pdf), parsed here (PyMuPDF).
    Arizona has no statutes on the site yet; this adds the jurisdiction with its constitution alone.
  - The others: the official copy each state publishes, as saved on 14-26 Oct 2026 in the Tocqueville Project dataset
    (CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville, pinned revision below; the databases are
    downloaded into ../Statutes Data/Tocqueville when missing and checked against SHA-256). Repairs per state are below
    (headings carried into text, tables of contents, split sections, publisher's notes and case annotations removed).
Amendments approved at the November 3, 2026 election are not in these copies; each title says so.

Keys (the part after "<st>cons/"): "II-8" art. II, § 8 (articles always roman; carab states display Arabic), "IVP1-3" art. IV,
pt. 1, § 3, "III" a whole article without sections, "AM80-1" / "AM5" amendment 80, § 1 / amendment 5, "SCH-3" schedule § 3,
Kentucky "26A" (sections only, cmode 'sec'), Georgia "I-1.3" art. I, § I, para. III (cmode 'nj'), Massachusetts (cmode 'ma')
"P1-12" pt. 1, art. 12, "P2C1S1-4" pt. 2, c. 1, § 1, art. 4, "P2C6-1" pt. 2, c. 6, art. 1, "AM-48" amend. art. 48.
The reader (docs/app-code.js consX) and build_usc_cites.py (state constitutions block) read the same keys.
"""
import collections
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
TQ_DIR = ROOT.parent / 'Statutes Data' / 'Tocqueville'
OFF = ROOT / 'data' / 'raw' / 'statecodes' / 'constitutions'
HF = 'https://huggingface.co/datasets/tocqueville-civic-library/tocqueville/resolve/53aa5868e37f7d201602c5ed3776ca427ab608c3/laws/sqlite/us-{}.sqlite'
UA = 'LexConstitutio-research/1.0 (+https://lexconstitutio.com)'
SHA = {'ar': '7367c2d488f669a27dd58f7a57e4e30755191e98a3a01e672a1b37f3964ec4e4', 'co': 'ccd865b540628793713fcbda5573904271832ed8acb2aa452dabe7a4e43cfdf0',
       'ga': '98cf0a9f86a2dbea62ce16b827c3164b739195e0c45656b51de0a5497ed66cd0', 'ia': '54170bda73810ae2ab36b0a9d7356df616ab4a291e48e2f36b9a118bf7c7f302',
       'ky': '1353423114ec3119cc968d56a8d0a4b1043994480cf158d2226301449fd665e6', 'me': 'ecf82a815473dc74736cf826363d5ddb76820ae34bea3b14288d7671026ae4f9',
       'mo': '753ff396fc7635f3b8d6299a132c763c64790739d4e93e917c6ddad4b0ae51b1', 'ms': '709472c7c8c56d4934007b930e83232c733ab5e7bf3185818a2819e6ddc3b877',
       'ne': 'ab4b1b370a43fe3d6fb410e9ce5c280e1fd17d0756cd039bfdef69d627a6f9e0', 'tn': '8976ccb3f1461e207906cf51e10ff6e1d0d7840eac7effbe97a737e49bd76eef',
       'va': 'd6b5b6e8c4f81a16f029a76fba2378d8596e5629187f07e0aeebe31f9c51bf52', 'wy': 'e858d1f9acf1e2efe89c7cb5020933070b113bccf530ad16d038f31dd65dcb7d'}
# Official copies used to check the text (--verify) and, for az/ma, to build it. Hosts that refused automated requests
# (sos.ga.gov 403, arkleg.state.ar.us, the Tennessee Secretary of State) are not listed: their saved copies in the dataset stand.
OFFICIAL = {'az': 'https://www.azleg.gov/const/arizona_constitution.pdf', 'ma': 'https://malegislature.gov/Laws/Constitution',
            'ia': 'https://www.legis.iowa.gov/docs/publications/ICP/1518288.pdf', 'me': 'https://legislature.maine.gov/doc/10674',
            'ne': 'https://nebraskalegislature.gov/FloorDocs/Current/PDF/Constitution/constitution.pdf',
            'wy': 'https://sos.wyo.gov/Forms/Publications/WYConstitution.pdf',
            'ms': 'https://www.sos.ms.gov/content/documents/ed_pubs/pubs/Mississippi_Constitution.pdf',
            'va': 'https://law.lis.virginia.gov/constitution.pdf'}

# name, citation form, numbering, display: carab = Arabic article numbers in citations, cmode = key scheme
CFG = {
    'ar': dict(nm='Arkansas', cons='Ark. Const.', carab=1, since=1874, home='https://www.arkleg.state.ar.us/ArkansasLaw', body='Arkansas General Assembly'),
    'az': dict(nm='Arizona', cons='Ariz. Const.', since=1912, home='https://www.azleg.gov/constitution/', body='Arizona Legislature'),
    'co': dict(nm='Colorado', cons='Colo. Const.', since=1876, home='https://leg.colorado.gov/colorado-constitution', body='Colorado Office of Legislative Legal Services'),
    'ga': dict(nm='Georgia', cons='Ga. Const.', cmode='nj', since=1983, home='https://sos.ga.gov/page/georgia-constitution', body='Georgia Secretary of State'),
    'ia': dict(nm='the State of Iowa', cons='Iowa Const.', since=1857, home='https://www.legis.iowa.gov/law/statutory/constitutional', body='Iowa Legislature'),
    'ky': dict(nm='Kentucky', cons='Ky. Const.', cmode='sec', since=1891, home='https://apps.legislature.ky.gov/law/constitution', body='Kentucky Legislative Research Commission'),
    'ma': dict(nm='the Commonwealth of Massachusetts', cons='Mass. Const.', cmode='ma', since=1780, home='https://malegislature.gov/Laws/Constitution', body='Massachusetts Legislature'),
    'me': dict(nm='Maine', cons='Me. Const.', since=1820, home='https://legislature.maine.gov/ros/LOM/MEConstitution', body='Maine Legislature (Revisor of Statutes)'),
    'mo': dict(nm='Missouri', cons='Mo. Const.', since=1945, home='https://revisor.mo.gov/main/Home.aspx?constit=y', body='Missouri Revisor of Statutes'),
    'ms': dict(nm='Mississippi', cons='Miss. Const.', carab=1, since=1890, home='https://www.sos.ms.gov/publications-external-affairs/mississippi-law', body='Mississippi Secretary of State'),
    'ne': dict(nm='Nebraska', cons='Neb. Const.', since=1875, home='https://nebraskalegislature.gov/laws/browse-constitution.php', body='Nebraska Legislature'),
    'tn': dict(nm='the State of Tennessee', cons='Tenn. Const.', since=1870, home='https://sos.tn.gov/', body='Tennessee Secretary of State'),
    'va': dict(nm='Virginia', cons='Va. Const.', since=1971, home='https://law.lis.virginia.gov/constitution/', body='Virginia Division of Legislative Services'),
    'wy': dict(nm='the State of Wyoming', cons='Wyo. Const.', carab=1, since=1890, home='https://wyoleg.gov/', body='Wyoming Secretary of State'),
}
ORD = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5}


def roman(n):
    import tocqueville_adapter as T
    return T.roman(n)


def int_of_roman(r):
    v, p = 0, 0
    for ch in reversed(r.upper()):
        x = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}[ch]
        v += -x if x < p else x
        p = max(p, x)
    return v


# ---------------------------------------------------------------- records
class Rec:
    """One section: path = [(kind, display number, heading)], key, label (sec['n']), heading, text, status."""
    def __init__(self, path, key, label, heading, text, status='', hist=''):
        self.path, self.key, self.label, self.heading, self.text, self.status, self.hist = path, key, label, heading or '', text or '', status or '', hist

    def __repr__(self):
        return f'Rec({self.key!r}, {self.heading[:30]!r}, {len(self.text)})'


def tq_db(st):
    p = TQ_DIR / f'us-{st}.sqlite'
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        print(f'downloading us-{st}.sqlite', flush=True)
        req = urllib.request.Request(HF.format(st), headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=600) as r, open(str(p) + '.part', 'wb') as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        os.replace(str(p) + '.part', p)
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    if h.hexdigest() != SHA[st]:
        raise ValueError(f'us-{st}.sqlite does not match the pinned release')
    return sqlite3.connect(str(p))


def official(st):
    """Path of the saved official copy (fetched once, politely, with an identifying user agent)."""
    url = OFFICIAL[st]
    p = OFF / (st + ('.html' if st == 'ma' else '.pdf'))
    if not p.exists():
        OFF.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        if st != 'ma' and not data.startswith(b'%PDF'):
            raise ValueError(f'{st}: the official copy is not a PDF; stop (do not work around a refusal)')
        p.write_bytes(data)
    return p


def pdf_lines(p):
    import fitz
    doc = fitz.open(str(p))
    out = []
    for page in doc:
        out += [l.strip() for l in page.get_text().split('\n')]
    return out


LIG = str.maketrans({'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬀ': 'ff', 'ﬃ': 'ffi', 'ﬄ': 'ffl'})


def unwrap_hyphen(t):
    t = re.sub(r'\b(one) ?-\n?(?=hundredths)', r'\1-', t.translate(LIG))      # numbers keep their hyphen: "thirty-one"
    t = re.sub(r'\b((?:twen|thir|for|fif|six|seven|eigh|nine)ty)-\n(?=(?:one|two|three|four|five|six|seven|eight|nine|first|second|third)\b)', r'\1-', t)
    return re.sub(r'(\w)-\n(?=[a-z])', r'\1', t)


SC = {'in force': '', 'repealed': 'repealed', 'renumbered': 'renumbered', 'reserved': 'reserved', 'omitted': 'omitted', 'expired': 'expired',
      'superseded': 'superseded', 'transferred': 'transferred'}


def status_of(s, heading='', text=''):
    s = SC.get((s or 'in force').lower(), (s or '').lower())
    if not s and re.match(r'^\[?(?:Repealed|Deleted)\b', (heading or '').strip()) and len(text) < 400:
        s = 'repealed'
    return s


def tq_rows(st):
    db = tq_db(st)
    db.row_factory = sqlite3.Row
    rows = [dict(r) for r in db.execute('select id,parent_id,level,number,cite,heading,text,status,depth,ord,rowid rid from nodes where code_id=? order by ord, rowid',
                                        (f'us-{st}/const',))]
    kids = collections.defaultdict(list)
    for r in rows:
        kids[r['parent_id']].append(r)
    tops = [r for r in rows if r['depth'] == 1]
    return tops, kids


def leaves_of(n, kids):
    out = []
    for c in kids.get(n['id'], []):
        if kids.get(c['id']):
            out += leaves_of(c, kids)
        else:
            out.append(c)
    return out


def ia_toc(text):
    """Iowa prints each article's list of sections at the head of its first section: drop it."""
    lines = text.split('\n')
    i = 0
    while i < len(lines) and (re.fullmatch(r'\d+[A-Z]?\.', lines[i].strip()) or (i and len(lines[i].strip()) < 48 and re.fullmatch(r'\d+[A-Z]?\.', lines[i - 1].strip() or 'x'))
                              or (i and len(lines[i].strip()) < 48 and not re.search(r'[.;:,]$', lines[i - 1].strip()) and lines[i].strip()[:1] in '—-' + 'abcdefghijklmnopqrstuvwxyz')):
        i += 1
    return '\n'.join(lines[i:]) if i else text


# running heads, page numbers and back matter printed inside section text (also dropped from the official text before --verify)
MS_HEADS = {'LEGISLATIVE', 'AMENDMENTS TO THE CONSTITUTION', 'BILL OF RIGHTS', 'JUDICIARY', 'EDUCATION', 'EXECUTIVE', 'CORPORATIONS', 'FRANCHISE',
            'GENERAL PROVISIONS', 'MILITIA', 'LEVEES', 'APPORTIONMENT', 'MISCELLANEOUS', 'PENITENTIARY AND PRISONS', 'LOCAL LEGISLATION', 'INJUNCTIONS'}
JUNK = {'ms': r'^(?:ART\. \d+[A-Z]?, SEC\. [\d.A-Z]+|\d+|MISSISSIPPI CONSTITUTION|' + '|'.join(sorted(MS_HEADS)) + ')$',
        'ne': r'^(?:Art\. [IVXL]+|CONSTITUTION OF NEBRASKA|\d+)$',
        'me': r'^(?:CONSTITUTION OF MAINE|Constitution of Maine|\d+)$',
        'ia': r'^(?:ART\. [IVXL]+, §\s?\d+[A-Z]?, CONSTITUTION OF THE STATE OF IOWA \(CODIFIED\)|CONSTITUTION OF THE STATE OF IOWA \(CODIFIED\)(?:, ART\. [IVXL]+, §\s?\d+[A-Z]?)?|[ivxlc]+)$',
        'ga': r'^\d{1,2}$',
        'wy': r'^(?:\d+|-- \d+ --|ARTICLE \d+|CONSTITUTION OF THE STATE OF WYOMING)$'}


# Arkansas prints the page number, the section and the article's name between the lines of a section that runs over a page
AR_PAGE = re.compile(r'(?:^|\n)(?:5[89]\d|6\d\d|7[0-7]\d)(?:\n(?:Art|Amend|Sched)\. [^\n]*)?\n[A-Z\[][A-Z ,.’\'/;&\]-]+(?=\n|$)')


def dejunk(st, text):
    if st == 'ar':
        return AR_PAGE.sub('', text)
    if st not in JUNK:
        return text
    j = re.compile(JUNK[st])
    return '\n'.join(l for l in text.split('\n') if not j.match(l.strip()))


def strip_notes(st, text):
    t = dejunk(st, text)
    if st == 'wy':
        t = t.split('\nNOTABLE FACTS ABOUT WYOMING')[0]
    if st == 'ms':      # the next group's subheading printed after a section, and the back matter after section 285
        t = t.split('\nADDITIONAL SECTIONS OF THE\n')[0]
        lines = t.rstrip().split('\n')
        while len(lines) > 1 and re.fullmatch(r'[A-Z][A-Z ,;&-]{2,60}', lines[-1].strip()):
            lines.pop()
        t = '\n'.join(lines)
    if st == 'ar':          # the Legislature's compilation carries the publisher's notes: never reproduce them
        t = re.split(r'\n?Publisher[’\']s Notes?\.', t)[0]
    if st == 'mo':          # Revisor's case annotations after the source line
        lines, keep = t.split('\n'), []
        for l in lines:
            if re.match(r'^\(\d{4}\)\s', l.strip()) or re.match(r'^\(\d{4}\)\s', l.strip()):
                break
            keep.append(l)
        t = '\n'.join(keep)
    if st == 'ia':
        t = re.sub(r'\n[^\n]*CONSTITUTION OF THE STATE OF IOWA \(CODIFIED\)\n[ivxlc]+\n', '\n', t)
        t = re.split(r'\n\*This provision appears', t)[0]
    return t


def wy_split(text):
    """(the section's own text, [(number, heading, text)] of the sections printed after it as "Sec. 14. Heading. Text")"""
    p = re.split(r'\nSec\.?\s(\d+)\.\s+(?=[A-Z])', text)
    out = []
    for n, t in zip(p[1::2], p[2::2]):
        head, _, body = t.partition('. ') if '. ' in t.split('\n')[0] else re.split(r'(\.)\s', t, maxsplit=1)
        out.append((n, ' '.join(head.split()), body.strip()))
    return p[0].strip(), out


def wy_first(text):
    """Article 6, section 1, which the dataset lacks, from the official copy"""
    m = re.search(r'Sec(?:tion|\.)?\s+1\.\s+(Male and female citizens[^.]*)\.\s+(.*?)\n\s*Sec\.?\s+2\.\s', text, re.S)
    return ' '.join(m[1].split()), m[2].strip()


NEWLINE_HEADS = {'ne', 'ms', 'ia', 'va', 'ar', 'ky', 'co', 'mo'}
CONNECT = re.compile(r'(?:[,;:\u2014\u2013-]|\b(?:and|or|of|the|to|for|in|on|by|with|a|an|from|upon|its|their|his|her|against|between|into|as|at|not|be|nor|any|all|other|such))$', re.I)


def ky_text(heading, text):
    """Kentucky's §§ 39, 142 and 157b print the end of the heading again as the first line of the text."""
    first, _, rest = (text or '').partition('\n')
    words = lambda t: re.sub(r'\W+', ' ', t).lower().strip()
    return rest if rest and words(first) and words(heading or '').endswith(' ' + words(first)) else text


def fix_heading(st, heading, text):
    """PDF copies break long headings at the line end and carry the rest into the text: rejoin them."""
    heading, text = (heading or '').strip(), (text or '').strip()
    if st == 'tn':         # no section headings in Tennessee's constitution: the first line was taken for one
        return '', (heading + '\n' + text).strip() if heading and not re.match(r'^\[?(?:Repealed|Deleted)', heading) else text
    first, _, rest = text.partition('\n')
    if st == 'ms' and first.strip() == 'required to vote':      # § 249-A
        return f'{heading} {first.strip()}', rest.strip()
    spill = heading and (text[:1].islower() or CONNECT.search(heading))
    if not heading and st in ('me', 'wy', 'ga'):
        spill = True
    if not spill:
        return heading, text
    if st in NEWLINE_HEADS and len(first) < 160 and re.search(r'[.\]]$', first.strip()):
        return (heading + ' ' + first).strip(), rest.strip()
    m = re.search(r'(?<!\bpro tem)(?<!\bU\.S)(?<!\bSt)(?<!\bNo)\.\s+(?=[A-Z(\u201c"\[])', text[:260])
    if m:
        return (heading + ' ' + ' '.join(text[:m.start() + 1].split())).strip(), text[m.end():].strip()
    return heading, text


# Missouri sections whose text the dataset left out, copied from the Revisor of Statutes (revisor.mo.gov, read December 23, 2026).
MO_ADD = {
    'IV-23': 'The fiscal year of the state and all its agencies shall be the twelve months beginning on the first day of July in each year. The '
             'general assembly shall make appropriations for one or two fiscal years, and the sixty-third general assembly shall also make '
             'appropriations for the six months ending June 30, 1945. Every appropriation law shall distinctly specify the amount and purpose of '
             'the appropriation without reference to any other law to fix the amount or purpose.\nSource: Const. of 1875, Art. X, § 19.',
    'VI-29': 'The moneys arising from any loan, debt, or liability contracted by the state, or any county, city, or other political subdivision, '
             'shall be applied to the purposes for which they were obtained, or to the repayment of such debt or liability, and not otherwise.\n'
             'Source: Const. of 1875, Art. X, § 20.',
}


# Colorado articles whose text the dataset left out, copied from the Office of Legislative Legal Services' Colorado Revised
# Statutes 2026, title 00 (olls.info/crs/crs2026-title-00.htm, read December 17, 2026); cross references and annotations omitted.
CO_ADD = {
    'I': ('Boundaries', 'The boundaries of the state of Colorado shall be as follows: Commencing on the thirty-seventh parallel of north latitude, where '
          'the twenty-fifth meridian of longitude west from Washington crosses the same; thence north, on said meridian, to the forty-first parallel of '
          'north latitude; thence along said parallel, west, to the thirty-second meridian of longitude west from Washington; thence south, on said '
          'meridian, to the thirty-seventh parallel of north latitude; thence along said thirty-seventh parallel of north latitude to the place of '
          'beginning.\nSource: Entire article added, effective August 1, 1876, see L. 1877, p. 28.', ''),
    'III': ('Distribution of Powers', 'The powers of the government of this state are divided into three distinct departments,—the legislative, '
            'executive and judicial; and no person or collection of persons charged with the exercise of powers properly belonging to one of these '
            'departments shall exercise any power properly belonging to either of the others, except as in this constitution expressly directed or '
            'permitted.\nSource: Entire article added, effective August 1, 1876, see L. 1877, p. 32.', ''),
    'XXII': ('Intoxicating Liquors', '', 'repealed'),
    'XXV': ('Public Utilities', 'In addition to the powers now vested in the General Assembly of the State of Colorado, all power to regulate the '
            'facilities, service and rates and charges therefor, including facilities and service and rates and charges therefor within home rule '
            'cities and home rule towns, of every corporation, individual, or association of individuals, wheresoever situate or operating within the '
            'State of Colorado, whether within or without a home rule city or home rule town, as a public utility, as presently or as may hereafter '
            'be defined as a public utility by the laws of the State of Colorado, is hereby vested in such agency of the State of Colorado as the '
            'General Assembly shall by law designate.\nUntil such time as the General Assembly may otherwise designate, said authority shall be '
            'vested in the Public Utilities Commission of the State of Colorado; provided however, nothing herein shall affect the power of '
            'municipalities to exercise reasonable police and licensing powers, nor their power to grant franchises; and provided, further, that '
            'nothing herein shall be construed to apply to municipally owned utilities.\nSource: L. 54: Entire article added, see L. 55, p. 693.', ''),
}
_OFFTXT = {}


def from_official(st, sec, heading):
    """Text of a section the dataset left empty (Iowa's first sections, Mississippi §§ 237-239), from the official copy:
    the last place where the section number and its heading are followed by text."""
    if st not in _OFFTXT:
        _OFFTXT[st] = official_text(st)
    t = _OFFTXT[st]
    h = re.escape(heading.rstrip('.')).replace(r'\ ', r'\s+')
    num = {'ia': r'(?:Section|Sec\.)\s+' + re.escape(sec) + r'\.', 'ms': r'SECTION\s+' + re.escape(sec) + r'\.'}[st]
    stop = {'ia': r'\n(?:Sec\.\s+\d+[A-Z]?\.|ARTICLE [IVXL]+\.|\d+(?:ST|ND|RD|TH)\.)\n', 'ms': r'\n(?:SECTION \d+[A-Z]?\.|ARTICLE \d+)'}[st]
    hits = list(re.finditer(num + r'\s*\n' + h + r'\.?\s*\n', t))
    if not hits:
        return ''
    m = hits[-1]
    rest = t[m.end():]
    e = re.search(stop, rest)
    body = rest[:e.start()] if e else rest[:4000]
    body = '\n'.join(l for l in body.split('\n') if not re.match(r'^(?:Referred to in |Statutory provision, see )', l))
    return body.strip()


def recs_tq(st):
    tops, kids = tq_rows(st)
    cfg = CFG[st]
    recs, problems = [], []
    seen = set()
    sched = []
    for top in tops:
        lvl, num, th = top['level'], (top['number'] or '').strip(), (top['heading'] or '').strip()
        if lvl == 'preamble' or num.lower() == 'preamble' or th.lower() == 'preamble':
            txt = top['text'] or ' '.join(c['text'] or '' for c in kids.get(top['id'], []))
            txt = re.sub(r'^PREAMBLE\s*\n', '', (txt or '').strip())
            if txt.strip():
                recs.append(Rec([], 'Preamble', 'Preamble.', 'Preamble', txt))
            continue
        if st == 'ky':
            if num.lower() == 'schedule':
                for c in leaves_of(top, kids):
                    sched.append(c)
                continue
            path = [('part', '', th)]
            for c in leaves_of(top, kids):
                k = re.sub(r'\s*\(printed.*', '', (c['cite'] or '')).replace('Ky. Const. § ', '').strip()
                if not re.fullmatch(r'\d+[A-Z]?', k) or k in seen:
                    if k not in seen:
                        problems.append(('nokey', c['cite']))
                    continue
                seen.add(k)
                recs.append(Rec(path, k, f'§ {k}.', html.unescape(c['heading'] or ''), ky_text(c['heading'], c['text']), status_of(c['status'], c['heading'], c['text'] or '')))
            continue
        part = None
        if lvl == 'amendment' and st in ('ia', 'ga'):        # misread articles XI and XII
            lvl, num = 'article', num.replace('Amendment ', '')
        if lvl == 'amendment':
            n = re.sub(r'\D', '', num)
            A, disp = f'AM{n}', n
            kind = 'amendment'
        else:
            m = re.match(r'^([IVXL]+|\d+),\s*Part\s+(\w+)$', num, re.I)
            if m:
                num, part = m.group(1), ORD.get(m.group(2).lower())
            A = roman(num)
            disp = str(int_of_roman(A)) if cfg.get('carab') and re.fullmatch('[IVXL]+', A) else A
            kind = 'article'
        if st == 'va' and A == 'SCHEDULE':
            A, kind, disp = 'SCH', 'schedule', ''
        head = re.sub(r'^ARTICLE\s+[IVXL\d]+\.?\s*', '', th, flags=re.I)
        head = re.sub(r',?\s*Sections? \d+.*$', '', head) if st == 'ms' else head      # "Bill of Rights, Sections 5 to 32"
        head = re.sub(r'\s+\d+$', '', head) if st == 'ms' else head                      # trailing page numbers
        path = [(kind, disp, head)]
        if part:
            path = [(kind, disp, ''), ('part', str(part), head)]
        lv = leaves_of(top, kids)
        if st == 'ms' and A == 'XVI':      # Initiative 65: voided by In re Initiative Measure No. 65 (Miss. 2021); headings only in the source
            problems.append(('voided', top['cite']))
            continue
        if st == 'me' and A == 'IX' and part == 3:       # a stray fragment of art. IX, § 24 printed as "Part Third"
            problems.append(('fragment', top['cite']))
            continue
        if not lv:
            txt = (top['text'] or '').strip()
            if st == 'ar':
                txt = re.sub(r'^' + re.escape(th) + r'\s*\n', '', txt)
            txt = strip_notes(st, txt).strip()
            if not txt and st == 'co' and A in CO_ADD:
                h2, txt, stt = CO_ADD[A]
                k = A
                seen.add(k)
                recs.append(Rec([(kind, disp, h2)], k, f'Art. {disp}.', h2 if not stt else 'Repealed', txt, stt))
                problems.append(('from the OLLS 2026 page', A))
                continue
            if not txt:
                if top['text']:
                    problems.append(('notes only', top['cite']))
                else:
                    problems.append(('no text', top['cite']))
                continue
            k = A if kind != 'schedule' else 'SCH'
            if k in seen:
                continue
            seen.add(k)
            if st == 'me' and A == 'X':
                pass
            lab = (f'Amend. {disp}.' if kind == 'amendment' else f'Art. {disp}.')
            recs.append(Rec(path, k, lab, head, txt, status_of(top['status'], th, txt)))
            continue
        groups = collections.OrderedDict()
        for c in lv:
            sec = (c['number'] or '').strip().rstrip('.')
            if st == 'ga':
                # article -> section -> paragraph: key I-1.3 (section and paragraph as integers)
                par = next((r for r in kids.get(top['id'], []) if r['id'] == c['parent_id']), None)
                if par is None or c['level'] != 'paragraph':
                    problems.append(('ga shape', c['cite']))
                    continue
                s = int_of_roman(par['number']) if re.fullmatch('[IVXL]+', par['number'] or '') else par['number']
                p = int_of_roman(sec) if re.fullmatch('[IVXL]+', sec) else sec
                spath = path + [('section', str(s), (par['heading'] or '').strip())]
                groups.setdefault(f'{A}-{s}.{p}', []).append((c, spath, f'Art. {A}, § {s}, ¶ {p}.', c['heading']))
                continue
            heading = c['heading'] or ''
            printed = re.search(r'\(printed (\d+) of (\d+)\)', c['cite'] or '')
            if st == 'co' and printed and printed.group(1) != '1':
                m = re.match(r'^(\d+)\.\s+(.*)$', heading)
                if m:
                    sec, heading = f'{sec}.{m.group(1)}', m.group(2)
                elif A == 'XXIX':
                    sched.append(dict(c, number=sec))
                    continue
            key = f'{A}P{part}-{sec.lower()}' if part else f'{A}-{sec.lower()}'
            if kind == 'amendment':
                key = f'{A}-{sec.lower()}'
            if kind == 'schedule':
                key = f'SCH-{sec.lower()}'
            lab = (f'Amend. {disp}, § {sec}.' if kind == 'amendment' else f'Schedule, § {sec}.' if kind == 'schedule'
                   else f'Art. {disp}, Pt. {part}, § {sec}.' if part else f'Art. {disp}, § {sec}.')
            groups.setdefault(key, []).append((c, path, lab, heading))
        for key, items in groups.items():
            if st == 'me' and key == 'X-7':       # repealed by Const. Res. 2023, ch. 1 (2024 rearrangement notes)
                seen.add(key)
                recs.append(Rec(items[0][1], key, items[0][2], items[0][3] or 'Original sections 1, 2, 5, of Article X not to be printed', '', 'repealed'))
                continue
            if st == 'me' and key in ('X-1', 'X-2'):
                problems.append(('not in force; omitted from the official arrangement (art. X, § 6; 2024 rearrangement notes)', key))
                continue
            if key in seen:
                problems.append(('dup', key))
                continue
            seen.add(key)
            c, spath, lab, heading = items[0]
            text = '\n\n'.join(strip_notes(st, x[0]['text'] or '').strip() for x in items if (x[0]['text'] or '').strip())
            if len(items) > 1:
                problems.append(('versions', key, len(items)))
            more = []
            if st == 'wy':      # sections the dataset runs into the one before them
                text, more = wy_split(text)
            if st == 'ar' and key == 'V-36':      # the next section's heading; the dataset lacks its text
                text = re.sub(r'\n\[§ 37\.\][^\n]*$', '', text)
            heading, text = fix_heading(st, heading, text)
            if st == 'ia' and re.fullmatch(r'[IVXL]+-1', key) and re.match(r'^\d+[A-Z]?\.\n', text):
                text = ''              # the dataset kept only the article's list of sections here
            if st == 'mo' and key in MO_ADD and not text.strip():
                text = MO_ADD[key]
                problems.append(('from the Revisor of Statutes', key))
            if st in ('ia', 'ms') and not text.strip():
                text = from_official(st, key.split('-')[1], heading)
                if text:
                    problems.append(('filled from the official copy', key))
            st_ = status_of(c['status'], heading, text)
            if not text.strip() and not st_:
                problems.append(('empty', key, heading))
                continue
            if st == 'wy' and key == 'VI-2' and 'VI-1' not in seen:
                seen.add('VI-1')
                recs.append(Rec(spath, 'VI-1', 'Art. 6, § 1.', *wy_first(official_text('wy'))))
                problems.append(('filled from the official copy', 'VI-1'))
            recs.append(Rec(spath, key, lab, heading, text, st_))
            for n, h2, t2 in more:
                k2 = f'{A}-{n}'
                if k2 in seen:
                    raise ValueError(f'wy: {k2} twice')
                seen.add(k2)
                recs.append(Rec(spath, k2, f'Art. {disp}, § {n}.', h2, t2))
    for c in sched:
        n = re.sub(r'\D', '', c['number'] or '') or re.sub(r'.*§\s*', '', c['cite'] or '')
        k = f'SCH-{n}'
        if k in seen:
            continue
        seen.add(k)
        recs.append(Rec([('schedule', '', 'Schedule')], k, f'Schedule, § {n}.', c['heading'], c['text'], status_of(c['status'], c['heading'], c['text'] or '')))
    return recs, problems


# ---------------------------------------------------------------- Arizona (official PDF)
def recs_az():
    lines = pdf_lines(official('az'))
    # page furniture: "Arizona Constitution" then "Article X"
    clean = []
    i = 0
    while i < len(lines):
        if lines[i] == 'Arizona Constitution' and i + 1 < len(lines) and re.fullmatch(r'Article [IVXL.]+', lines[i + 1]):
            i += 2
            continue
        clean.append(lines[i])
        i += 1
    lines = [l for l in clean if l]
    recs, problems, cur = [], [], None
    art = part = None
    arts = []          # (roman, title, [(part, partTitle, [(num, heading, [lines])])], loose lines)
    i = 0
    pre = []
    while i < len(lines):
        l = lines[i]
        m = re.match(r'^ARTICLE ([IVXL]+(?:\.[IVXL]+)?)\.?\s*(.*)$', l)
        if m:
            title = m.group(2)
            if title.endswith(' AND') or title.endswith(','):
                title += ' ' + lines[i + 1]
                i += 1
            a = m.group(1).replace('.', '')       # VI.I -> VII? no: "VI.I" is its own article, keyed VI1
            a = 'VI1' if m.group(1) == 'VI.I' else a
            if arts and arts[-1][0] == a:          # article XIX printed twice (two 1992 versions)
                arts[-1][3].append('')
                arts[-1][3].append(l)
            else:
                arts.append([a, title, [], []])
            part = None
            i += 1
            continue
        m = re.match(r'^PART (\d+)\.\s*(.*)$', l)
        if m and arts:
            part = int(m.group(1))
            arts[-1][2].append([part, m.group(2), []])
            i += 1
            continue
        m = re.match(r'^(\d+(?:\.\d+)?)\.(?:\s+|(?=[A-Z]))(.*)$', l)
        if m and arts:
            n = m.group(1)
            if m.group(2) == 'Repeal' and arts[-1][2]:      # art. VI, § 29 and art. XV, § 18: the heading is all there is
                arts[-1][2][-1][2].append([n, 'Repealed', []])
                i += 1
                continue
            # a section heading is followed (after any wrapped heading lines) by "Section n."
            j = i + 1
            head = m.group(2)
            while j < len(lines) and j < i + 4 and not lines[j].startswith(f'Section {n}.') and not re.match(r'^\(Version ', lines[j]):
                j += 1
            if j < len(lines) and (lines[j].startswith(f'Section {n}.') or re.match(r'^\(Version ', lines[j])):
                head = ' '.join([head] + lines[i + 1:j])
                if not arts[-1][2] or arts[-1][2][-1][0] is None and False:
                    pass
                if not arts[-1][2]:
                    arts[-1][2].append([None, '', []])
                arts[-1][2][-1][2].append([n, head, []])
                i = j
                continue
        if not arts:
            pre.append(l)
        elif arts[-1][2] and arts[-1][2][-1][2]:
            arts[-1][2][-1][2][-1][2].append(l)
        else:
            arts[-1][3].append(l)
        i += 1
    if pre and pre[0] == 'Preamble':
        recs.append(Rec([], 'Preamble', 'Preamble.', 'Preamble', '\n'.join(pre[1:])))
    seen = set()
    for a, title, parts, loose in arts:
        head = re.sub(r'\s+', ' ', title).strip()
        if not parts:
            body = [l for l in loose if l]
            if body and len(body[0]) < 70 and not body[0].endswith('.') and not body[0].startswith('('):
                h, body = body[0], body[1:]
            else:
                h = head
            if a == 'XX':    # the ordinance's catchlines ("Second. Polygamy") repeat before each paragraph ("Second. Polygamous ...")
                body = [l for i, l in enumerate(body) if not (i + 1 < len(body) and re.match(r'^([A-Z][a-z]+)\.\s', l)
                                                                and body[i + 1].startswith(l.split('.')[0] + '. ') and len(l) < 80)]
            text = '\n'.join(body).strip()
            if re.match(r'(?i)^repeal', head) and not text:
                recs.append(Rec([('article', a, head)], a, f'Art. {a}.', 'Repealed', '', 'repealed'))
                continue
            if not text:
                problems.append(('empty article', a))
                continue
            recs.append(Rec([('article', a, head)], a, f'Art. {a}.', h, text))
            continue
        first = re.match(r'^(1)\.\s+(.*)$', loose[0]) if loose else None      # art. I, § 1 is printed without "Section 1."
        if first and all(x[0] != '1' for x in parts[0][2]):
            parts[0][2].insert(0, ['1', first[2], loose[1:]])
        elif any(loose):
            problems.append(('left out', a, loose[:2]))
        for pn, ptitle, secs in parts:
            path = [('article', 'VI.I' if a == 'VI1' else a, head)] + ([('part', str(pn), ptitle.title() if ptitle.isupper() else ptitle)] if pn else [])
            for n, h, body in secs:
                k = f'{a}P{pn}-{n}' if pn else f'{a}-{n}'
                text = '\n'.join(body)
                text = re.sub(r'^Section ' + re.escape(n) + r'\.\s*', '', text)
                text = re.sub(r'\nSection ' + re.escape(n) + r'\.\s*', '\n', text)       # a second version of the section
                if k in seen:
                    old = next(r for r in recs if r.key == k)
                    old.text += '\n\n' + text
                    problems.append(('versions', k))
                    continue
                seen.add(k)
                alab = 'VI.I' if a == 'VI1' else a
                lab = f'Art. {alab}, Pt. {pn}, § {n}.' if pn else f'Art. {alab}, § {n}.'
                st_ = 'repealed' if re.match(r'(?i)^repealed\b', h) and len(text) < 300 else ''
                recs.append(Rec(path, k, lab, h, text, st_))
    return recs, problems


# ---------------------------------------------------------------- Massachusetts (official HTML)
def recs_ma():
    s = official('ma').read_text(encoding='utf-8')
    s = s[s.find('<h2 id="preamble"'):]
    end = s.find('</main>')
    s = s[:end] if end > 0 else s
    toks = list(re.finditer(r'<(h[2-4])([^>]*)>(.*?)</\1>', s, re.S))
    def txt(fragment):
        fragment = re.sub(r'(?is)<(script|style).*?</\1>', '', fragment)
        fragment = re.sub(r'\s+', ' ', fragment)
        fragment = re.sub(r'(?i)<br\s*/?>', '\n', fragment)
        fragment = re.sub(r'(?i)</p>|</li>|</div>|</tr>', '\n', fragment)
        fragment = html.unescape(re.sub(r'<[^>]+>', ' ', fragment))
        return '\n'.join(' '.join(l.split()) for l in fragment.split('\n') if l.strip())
    recs, problems = [], []
    part = None
    chap = sect = None
    chap_title = {}
    sec_title = ''
    for i, m in enumerate(toks):
        tag, attrs, inner = m.group(1), m.group(2), txt(m.group(3)).replace('\n', ' ')
        body = txt(s[m.end(): toks[i + 1].start() if i + 1 < len(toks) else len(s)])
        ident = (re.search(r'id="([^"]+)"', attrs) or [None, ''])[1]
        if ident == 'preamble':
            recs.append(Rec([], 'Preamble', 'Preamble.', 'Preamble', body))
            continue
        if ident == 'partTheFirst':
            part = 1
            continue
        if ident == 'partTheSecond':
            part = 2
            continue
        if ident.lower().startswith('articlesofamendment') or 'ARTICLES OF AMENDMENT' in inner.upper() and tag == 'h2':
            part = 'AM'
            continue
        if part == 1 and (mm := re.fullmatch(r'article([IVXL]+)', ident)):
            n = int_of_roman(mm.group(1))
            recs.append(Rec([('part', '1', 'Declaration of Rights')], f'P1-{n}', f'Pt. 1, Art. {n}.', '', body))
            continue
        if part == 2:
            mm = re.fullmatch(r'chapter([IVXL]+)(?:Section([IVXL]+))?', ident)
            if mm:
                chap = int_of_roman(mm.group(1))
                sect = int_of_roman(mm.group(2)) if mm.group(2) else None
                t = re.sub(r'^Chapter [IVXL]+,?\s*', '', inner)
                t = re.sub(r'\.?\s*Section [IVXL]+\.?$', '', t).strip(' ,.')
                if t:
                    chap_title.setdefault(chap, t)
                sec_title = ''
                if body.strip() and not re.search(r'Article', inner) and sect is None and False:
                    pass
                continue
            mm = re.fullmatch(r'chapter([IVXL]+)(?:Section([IVXL]+))?[Aa]rticle([IVXL]+)', ident)
            if mm:
                c, sc, a = int_of_roman(mm.group(1)), (int_of_roman(mm.group(2)) if mm.group(2) else None), int_of_roman(mm.group(3))
                path = [('part', '2', 'Frame of Government'), ('chapter', str(c), chap_title.get(c, ''))] + ([('section', str(sc), '')] if sc else [])
                k = f'P2C{c}S{sc}-{a}' if sc else f'P2C{c}-{a}'
                lab = f'Pt. 2, Ch. {c}, § {sc}, Art. {a}.' if sc else f'Pt. 2, Ch. {c}, Art. {a}.'
                recs.append(Rec(path, k, lab, '', body))
                continue
            if ident:
                problems.append(('ma id', ident, inner[:40]))
            continue
        if ident == 'rejected':        # amendments the people rejected are not part of the constitution
            break
        if ident == 'note':
            continue
        if part == 'AM' and ident.startswith('amendmentArticle') and not re.fullmatch(r'amendmentArticle[IVXLC]+', ident) and recs:
            recs[-1].text += '\n' + inner + '\n' + body      # article 48's parts (I. Definition, II. Initiative Petitions ...)
            continue
        if part == 'AM' and (mm := re.fullmatch(r'amendmentArticle([IVXLC]+)', ident)):
            n = int_of_roman(mm.group(1))
            recs.append(Rec([('amendments', '', 'Articles of Amendment')], f'AM-{n}', f'Amend. Art. {n}.', '', body))
            continue
        if ident:
            problems.append(('ma id', ident, inner[:40]))
    for r in recs:
        t = r.text.strip()
        if (re.match(r'^\[?(?:Annulled|Superseded)\b', t) and len(t) < 300) or (t.startswith('[') and re.search(r'\[(?:Annulled|Superseded) by [^\]]*\]$', t)):
            r.status = 'superseded'
    return recs, problems


# ---------------------------------------------------------------- output
def build_one(st, U, write_jur, or_case):
    import tocqueville_adapter as T
    T._OC = or_case
    cfg = CFG[st]
    recs, problems = recs_az() if st == 'az' else recs_ma() if st == 'ma' else recs_tq(st)
    tcfg = T.S('x', 'x', 'x', 'x', cfg['cons'], 'x')
    if st == 'ky':
        T.CONS_X['ky'] = dict(hist=r'^(?:Text as Ratified on:|History:)')
    if st == 'mo':
        T.CONS_X['mo'] = dict(hist=r'^Source:')
    if st == 'ne':
        T.CONS_X['ne'] = dict(hist=r'^Source:')
    if st == 'ms':
        T.CONS_X['ms'] = dict(hist=r'^SOURCES?:')
    if st == 'co':
        T.CONS_X['co'] = dict(hist=r'^Source:')
    if st == 'ia':
        T.CONS_X['ia'] = dict(hist=r'^(?:Amended by Amendment|Added by Amendment|Repealed by Amendment)')
    tree, out = [], []
    index = {}
    def place(path, leaf):
        level = tree
        for kind, num, head in path:
            ident = (kind, num, head if not num else '')
            node = index.get((id(level), ident))
            if node is None:
                node = [kind, num, T.tcase(or_case, T.clean_head(head)), []]
                level.append(node)
                index[(id(level), ident)] = node
            level = node[3]
        level.append(leaf)
    for r in recs:
        node = dict(id=f'{st}/{r.key}', number=r.key, text=unwrap_hyphen(r.text), heading=r.heading, status=r.status)
        node['heading'] = (node['heading'] or '').translate(LIG)
        sec = T.cons_leaf(st, tcfg, node, r.key, r.label)
        if sec.get('src'):        # the reader labels this line "Source:" itself
            sec['src'] = re.sub(r'^(?:SOURCES?|Source):\s*', '', sec['src'])
        if r.status:
            sec['st'] = r.status
        if sec.get('_nh') and r.key == 'Preamble':
            sec['h'] = 'Preamble'
        sec.pop('_nh', None)
        out.append((r.key, sec))
        place(r.path, [r.key, sec['h'], sec.get('st', ''), 0])
    tk = st + 'cons'
    write_jur(tk, tree, out)
    h = 'Constitution of ' + cfg['nm']
    U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', {'t': tk, 'h': h, 'pos': True, 'tree': tree}, tk)
    ent = {'t': tk, 'num': 'Const.', 'h': h, 'n': len(out), 'live': sum(1 for _, s in out if not s.get('st'))}
    return ent, out, problems


def source_line(st):
    cfg = CFG[st]
    if st in ('az', 'ma'):
        return (f'Constitution: {cfg["body"]}, official text ({OFFICIAL[st].split("//")[1].split("/")[0]}), saved December 17, 2026. '
                'Amendments approved at the November 3, 2026 election may not be shown yet.')
    return (f'Constitution: {cfg["body"]}, official copy saved October 2026, via the Tocqueville Project dataset (CC BY 4.0, '
            'huggingface.co/datasets/tocqueville-civic-library/tocqueville). Amendments approved at the November 3, 2026 election are not shown yet.'
            + (' Publisher’s notes in the compilation are left out.' if st == 'ar' else '')
            + (' Case annotations are left out.' if st == 'mo' else ''))


def main():
    from build_state_codes import U, write_jur, or_case
    from constitution_gaps import credit
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    want = args or list(CFG)
    if '--verify' in sys.argv:
        return verify(want)
    path = Path(U.OUT) / 'states.js'
    s = path.read_text(encoding='utf-8')
    states = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    for st in want:
        ent, out, problems = build_one(st, U, write_jur, or_case)
        cfg = CFG[st]
        J = states.get(st)
        if J is None:      # Arizona: constitution only
            J = states[st] = {'name': 'Constitution of Arizona', 'short': 'Ariz. Const.', 'cite': 'Ariz. Const.', 'ex': 'II-8', 'through': '',
                              'law': '', 'src': '', 'home': cfg['home'], 'chmap': {}, 'titles': [], 'consOnly': 1}
        if J.get('codes'):
            ent['cite'] = cfg['cons']
        J['titles'] = [t for t in J['titles'] if t['t'] != ent['t']]
        J['titles'].insert(0, ent)
        J['const'] = cfg['cons']
        J['cx'] = 1
        if cfg.get('carab'):
            J['carab'] = 1
        if cfg.get('cmode'):
            J['cmode'] = cfg['cmode']
        if not J.get('consOnly') and ' and Constitution' not in J['name']:
            J['name'] = J['name'].replace(' (historical', ' and Constitution (historical') if '(historical' in J['name'] else J['name'] + ' and Constitution'
        line = source_line(st)
        J['src'] = re.sub(r'\s*Constitution: .*$', '', J.get('src', '')).strip()
        J['src'] = credit(st, (J['src'] + ' ' + line).strip())
        J['consSrc'] = OFFICIAL.get(st) or cfg['home']
        print(f'{st}: {ent["n"]} constitution entries ({ent["live"]} in force); notes: {collections.Counter(p[0] for p in problems)}', flush=True)
        for p in problems:
            if p[0] not in ('versions',):
                print('   ', p)
    path.write_text('window.USC_STATES=' + json.dumps(states, ensure_ascii=False, separators=(',', ':')) + ';', encoding='utf-8', newline='\n')


# ---------------------------------------------------------------- verification against the official text
def norm(s):
    s = unicodedata.normalize('NFKC', s or '').lower().replace('ﬁ', 'fi').replace('ﬂ', 'fl')
    s = re.sub(r'[’‘`]', "'", s)
    s = re.sub(r'(\w)-\s*\n\s*(?=[a-z])', r'\1', s)
    return ' '.join(re.findall(r"[a-z0-9]+", s))


def official_text(st):
    p = official(st)
    if st == 'ma':
        t = re.sub(r'(?is)<(script|style).*?</\1>', '', p.read_text(encoding='utf-8'))
        return html.unescape(re.sub(r'<[^>]+>', ' ', t))
    lines = pdf_lines(p)
    # page furniture: lines repeated on many pages, bare page numbers, and Arizona's running "Article X" heads
    out, i = [], 0
    while i < len(lines):
        if st == 'az' and lines[i] == 'Arizona Constitution' and i + 1 < len(lines) and re.fullmatch(r'Article [IVXL.]+', lines[i + 1]):
            i += 2
            continue
        if lines[i] and not re.fullmatch(r'(?:Page )?\d+', lines[i]) and not (st in JUNK and re.match(JUNK[st], lines[i])):
            out.append(lines[i])
        i += 1
    return '\n'.join(out)


def verify(want):
    total_bad = 0
    for st in want:
        if st not in OFFICIAL:
            print(f'{st}: no official copy reachable for an automatic check (see the module notes); spot-check by hand')
            continue
        recs, _ = recs_az() if st == 'az' else recs_ma() if st == 'ma' else recs_tq(st)
        off = norm(official_text(st))
        n = full = 0
        bad = []
        for r in recs:
            w = norm(r.text).split()
            if len(w) < 4:
                continue
            n += 1
            if ' '.join(w) in off:
                full += 1
                continue
            win = [' '.join(w[i:i + 8]) for i in range(0, max(1, len(w) - 7), 4)]
            cov = sum(1 for x in win if x in off) / len(win)
            if cov < 0.97:
                bad.append((round(cov, 2), r.key))
        total_bad += len(bad)
        print(f'{st}: {n} sections, {full} word for word, {len(bad)} below 97% of 8-word runs: {sorted(bad)[:12]}')
    return total_bad


if __name__ == '__main__':
    main()
