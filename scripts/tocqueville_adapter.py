"""One generic adapter for the Tocqueville Project state-law SQLite databases (Hugging Face, license CC BY 4.0 / CC0),
used for states whose official legislature source the dataset already holds.  Input: ../Statutes Data/Tocqueville/us-<st>.sqlite
(tables codes and nodes; only kind 'statutes' and 'constitution' are used, never the administrative codes).

  tocq('id')  ->  build_state_codes.ADAPTERS['id']

Per state, CFG below says how the dataset's cite column turns into a section key as the state cites it ("18-4001", "35-42-1-1",
"14:30", "5/9-1" ...), which dataset level is the site's title tile, how history lines look, and how the constitution is keyed
("I-7"; New Hampshire "I-15" = Part I, art. 15; Vermont "II-4" = ch. II, section 4; New Jersey "IV-7.2" = art. IV, sec. 7, para. 2).
Section text is plain lines: subdivisions are nested from their labels ((a) (1) (A) (i), and a few dotted styles), the history
line goes to hist/src, a status other than "in force" becomes st.  chmap in states.js maps the token of a citation (title,
chapter or named code) to the site's title key; build_usc_cites.py and parseCite use it.

Credit: the official legislature source (named in each states.js src) and "Tocqueville Project (CC BY 4.0)".
"""
import collections
import hashlib
import html
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT.parent / 'Statutes Data' / 'Tocqueville'
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII',
         'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX', 'XXXI', 'XXXII', 'XXXIII']


def S(name, short, cite, ex, cons, body, **kw):
    d = dict(name=name, short=short, cite=cite, ex=ex, cons=cons, body=body, tl='Title', codes=False, ckind='std', dots=None,
             romandot=False, hist=None, tail=None, carab=False, skipcons=False)
    d.update(kw)
    return d


def pre(sep, i=0):
    return lambda k: k.split(sep)[i]


# hist: line-start regex where the history/notes block begins; tail: regex (with a group) for history appended to the last line
CFG = {
    'al': S('Code of Alabama 1975 and Constitution', 'Ala. Code', 'Ala. Code §', '13A-6-2', 'Ala. Const.', 'Alabama Legislature (alison.legislature.state.al.us)',
            code='us-al/code', cut='Ala. Code § ', tok=pre('-')),
    'ak': S('Alaska Statutes and Constitution', 'Alaska Stat.', 'Alaska Stat. §', '11.41.100', 'Alaska Const.', 'Alaska Legislature (akleg.gov)',
            code='us-ak/as', cut='AS ', tok=lambda k: k.split('.')[0].lstrip('0') or '0'),
    # Arizona (Dec 18, Jack): statutes from AZLex (azlex_adapter.py: azleg.gov's own 2026 pages), not this dataset's volunteer
    # mirror; the CFG entry still names the citation forms. The constitution comes from scripts/state_constitutions.py
    'az': S('Arizona Revised Statutes and Constitution', 'Ariz. Rev. Stat.', 'Ariz. Rev. Stat. §', '13-3101', 'Ariz. Const.', 'Arizona Legislature (azleg.gov)',
            code='us-az/ars', cut='A.R.S. § ', dots=r'([A-Z]|\d{1,3})\.\s+', tok=pre('-'), skipcons=True),
    'de': S('Delaware Code and Constitution', 'Del. Code', 'Del. Code Ann. tit. 11, §', '636', 'Del. Const.', 'Delaware General Assembly (delcode.delaware.gov)',
            code='us-de/code', codes=True, cut='§ ', tail=r'\s*\((\d+ Del\. (?:Laws|C\.)[^\n]*)\)\s*$', tok=None, tcite='Del. Code Ann. tit. {n},'),
    'hi': S('Hawaii Revised Statutes and Constitution', 'Haw. Rev. Stat.', 'Haw. Rev. Stat. §', '707-701', 'Haw. Const.', 'Hawaii Legislative Reference Bureau (data.capitol.hawaii.gov)',
            code='us-hi/hrs', codes=True, cut='HRS § ', tail=r'\s*\[((?:L|RL|Am|am L|Ord|HRS)\s[^\n]*)\]\s*$', tok=lambda k: re.match(r'\d+[A-Z]?', k)[0], tcite='Haw. Rev. Stat.', block=100),
    'id': S('Idaho Code and Constitution', 'Idaho Code', 'Idaho Code §', '18-4001', 'Idaho Const.', 'Idaho Legislature (legislature.idaho.gov)',
            code='us-id/code', cut='Idaho Code § ', hist=r'^\[[^\n]*\]\s*$', tok=pre('-')),
    'in': S('Indiana Code and Constitution', 'Ind. Code', 'Ind. Code §', '35-42-1-1', 'Ind. Const.', 'Indiana General Assembly (iga.in.gov)',
            code='us-in/ic', cut='IC ', hist=r'^(?:As added by|Added by|Formerly:|As amended by|Amended by|As added and amended|As amended and renumbered|Repealed by|As repealed)',
            tok=pre('-'), carab=True),
    'ks': S('Kansas Statutes Annotated and Constitution', 'Kan. Stat. Ann.', 'Kan. Stat. Ann. §', '21-5402', 'Kan. Const.', 'Kansas Office of Revisor of Statutes (ksrevisor.gov)',
            tl='Chapter', code='us-ks/ksa', cut='K.S.A. ', hist=r'^History:', tok=pre('-'), carab=True),
    'la': S('Louisiana Revised Statutes and Constitution', 'La. Rev. Stat.', 'La. Rev. Stat. Ann. §', '14:30', 'La. Const.', 'Louisiana State Legislature (legis.la.gov)',
            code='us-la/rs', cut='La. R.S. ', hist=r'^(?:Added by|Acts \d{4}|Amended by|Redesignated|Re-designated|Repealed by|Renumbered|Transferred|Enacted|Amended and|Acts of|Formerly|Reenacted|Re-enacted|Added and)',
            dots=r'([A-Z])\.(?:\s+|(?=\())', tok=pre(':')),
    'md': S('Annotated Code of Maryland and Constitution', 'Md. Code', 'Md. Code Ann., Crim. Law §', '2-201', 'Md. Const.', 'Maryland General Assembly (mgaleg.maryland.gov)',
            code='us-md/code', codes=True, cut='§ ', tok=None, named=True),
    'ma': S('Massachusetts General Laws', 'Mass. Gen. Laws', 'Mass. Gen. Laws ch. 265, §', '13', 'Mass. Const.', 'Massachusetts Legislature (malegislature.gov)',
            tl='Chapter', code='us-ma/gl', codes=True, cut='§ ', tok=None, tile='chapter', tcite='Mass. Gen. Laws ch. {n},', skipcons=True),
    'mt': S('Montana Code Annotated and Constitution', 'Mont. Code Ann.', 'Mont. Code Ann. §', '45-5-102', 'Mont. Const.', 'Montana Legislative Services Division (mca.legmt.gov)',
            code='us-mt/mca', cut='MCA ', hist=r'^History:', tok=pre('-')),
    'nh': S('New Hampshire Revised Statutes Annotated and Constitution', 'N.H. Rev. Stat. Ann.', 'N.H. Rev. Stat. Ann. §', '630:1', 'N.H. Const.', 'New Hampshire General Court (gc.nh.gov)',
            code='us-nh/rsa', cut='RSA ', hist=r'^Source\.', dots=r'([IVXL]+)\.\s+', romandot=True, tok=pre(':'), ckind='nh'),
    'nj': S('New Jersey Statutes and Constitution', 'N.J. Stat. Ann.', 'N.J. Stat. Ann. §', '2C:11-3', 'N.J. Const.', 'New Jersey Legislature (njleg.state.nj.us)',
            code='us-nj/njsa', cut='N.J.S.A. ', tail=r'\n((?:L\.\s?\d{4}|[Aa]mended |Added by|Source:)[^\n]*)$',
            dots=r'([a-z]{1,2})\.\s+', tok=pre(':'), ckind='nj'),
    'nm': S('New Mexico Statutes Annotated 1978 and Constitution', 'N.M. Stat. Ann.', 'N.M. Stat. Ann. §', '30-2-1', 'N.M. Const.', 'New Mexico Compilation Commission (nmonesource.com)',
            tl='Chapter', code='us-nm/nmsa', cut='NMSA 1978, § ', hist=r'^History:', dots=r'([A-Z])\.\s+', tok=pre('-')),
    'nd': S('North Dakota Century Code and Constitution', 'N.D. Cent. Code', 'N.D. Cent. Code §', '12.1-16-01', 'N.D. Const.', 'North Dakota Legislative Council (ndlegis.gov)',
            code='us-nd/ndcc', cut='N.D.C.C. § ', dots=r'(\d{1,2}|[a-z])\.\s+', tok=pre('-')),
    'oh': S('Ohio Revised Code and Constitution', 'Ohio Rev. Code Ann.', 'Ohio Rev. Code Ann. §', '2903.01', 'Ohio Const.', 'Ohio Legislative Service Commission (codes.ohio.gov)',
            code='us-oh/orc', cut='R.C. ', tok=pre('.')),
    'ok': S('Oklahoma Statutes and Constitution', 'Okla. Stat.', 'Okla. Stat. tit. 21, §', '701.7', 'Okla. Const.', 'Oklahoma Legislature (oklegislature.gov)',
            code='us-ok/os', codes=True, cut='§ ', tail=r'(?:^|\n|(?<=[.)\]"”;]) )((?:Added by |Amended by |Renumbered by |Repealed by |Amended and renumbered by |Re-enacted by )?(?:Laws|R\.L\.|Okla\. Sess\. Laws|Rev\. Laws)\s?\d{4}[^\n]*)$',
            tok=None, tcite='Okla. Stat. tit. {n},'),
    'ri': S('General Laws of Rhode Island and Constitution', 'R.I. Gen. Laws', 'R.I. Gen. Laws §', '11-23-1', 'R.I. Const.', 'Rhode Island General Assembly (rilegislature.gov)',
            code='us-ri/gl', cut='R.I. Gen. Laws § ', hist=r'^History of Section\.', tok=pre('-')),
    'sc': S('South Carolina Code of Laws and Constitution', 'S.C. Code Ann.', 'S.C. Code Ann. §', '16-3-10', 'S.C. Const.', 'South Carolina Legislative Services Agency (scstatehouse.gov)',
            code='us-sc/code', cut='S.C. Code § ', hist=r'^HISTORY:', tok=pre('-')),
    'sd': S('South Dakota Codified Laws and Constitution', 'S.D. Codified Laws', 'S.D. Codified Laws §', '22-16-4', 'S.D. Const.', 'South Dakota Legislative Research Council (sdlegislature.gov)',
            code='us-sd/sdcl', cut='S.D. Codified Laws § ', hist=r'^Source:', tok=pre('-')),
    'vt': S('Vermont Statutes Annotated and Constitution', 'Vt. Stat. Ann.', 'Vt. Stat. Ann. tit. 13, §', '2301', 'Vt. Const.', 'Vermont General Assembly (legislature.vermont.gov)',
            code='us-vt/vsa', codes=True, cut='§ ', tail=r'\s*\(((?:Added|Amended|Repealed|Renumbered)[^\n]*)\)\s*$', tok=None, tcite='Vt. Stat. Ann. tit. {n},', ckind='vt'),
    'wv': S('West Virginia Code and Constitution', 'W. Va. Code', 'W. Va. Code §', '61-2-1', 'W. Va. Const.', 'West Virginia Legislature (code.wvlegislature.gov)',
            tl='Chapter', code='us-wv/code', cut='W. Va. Code § ', hist=r'^Acts,', tok=pre('-')),
    'il': S('Illinois Compiled Statutes and Constitution', 'ILCS', '720 ILCS', '5/9-1', 'Ill. Const.', 'Illinois General Assembly (ilga.gov)',
            tl='Chapter', code='us-il/ilcs', codes=True, cut='ILCS ', hist=r'^\(Source:', tok=None, bare=True, tcite='{n} ILCS'),
}
AZ_TITLES = {"1": "General Provision", "3": "Agriculture", "4": "Alcoholic Beverages and Alternative Nicotine Products", "5": "Amusements and Sports", "6": "Banks and Financial Institutions", "7": "Bonds", "8": "Child Safety", "9": "Cities and Towns", "10": "Corporations and Associations", "11": "Counties", "12": "Courts and Civil Proceedings", "13": "Criminal Code", "14": "Trusts, Estates and Protective Proceedings", "15": "Education", "16": "Elections and Electors", "17": "Game and Fish", "18": "Information Technology", "19": "Initiative, Referendum and Recall", "20": "Insurance", "21": "Juries", "22": "Justice and Municipal Courts", "23": "Labor", "25": "Marital and Domestic Relations", "26": "Military Affairs and Emergency Management", "27": "Minerals, Oil and Gas", "28": "Transportation", "29": "Partnership", "30": "Power", "31": "Prisons and Prisoners", "32": "Professions and Occupations", "33": "Property", "34": "Public Buildings and Improvements", "35": "Public Finances", "36": "Public Health and Safety", "37": "Public Lands", "38": "Public Officers and Employees", "39": "Public Records, Printing and Notices", "40": "Public Utilities and Carriers", "41": "State Government", "42": "Taxation", "43": "Taxation of Income", "44": "Trade and Commerce", "45": "Waters", "46": "Welfare", "47": "Uniform Commercial Code", "48": "Special Taxing Districts", "49": "The Environment"}
SPECIAL_STATUS = {'in force': '', 'repealed': 'repealed', 'renumbered': 'renumbered', 'reserved': 'reserved', 'omitted': 'omitted', 'expired': 'expired',
                  'superseded': 'superseded', 'transferred': 'transferred', 'voided': 'voided'}
KIND = {'title': 'title', 'subtitle': 'subtitle', 'chapter': 'chapter', 'subchapter': 'subchapter', 'part': 'part', 'subpart': 'subpart', 'division': 'division',
        'subdivision': 'subdivision', 'article': 'article', 'act': 'act', 'code book': 'division', 'code title': 'title', 'level': 'division',
        'heading': 'subdivision', 'paragraph': 'subdivision', 'rule': 'subdivision', 'form': 'subdivision'}
MD_ABBR = {'cr': ['Crim. Law', 'Criminal Law'], 'cp': ['Crim. Proc.', 'Criminal Procedure'], 'fl': ['Fam. Law', 'Family Law'], 'ab': ['Alco. Bev.', 'Alc. Bev.', 'Alcoholic Beverages', 'Alcoholic Beverages and Cannabis'],
           'ag': ['Agric.', 'Agriculture'], 'bo': ['Bus. Occ. & Prof.', 'Business Occupations and Professions'], 'br': ['Bus. Reg.', 'Business Regulation'],
           'ca': ['Corp. & Ass’ns', "Corp. & Ass'ns", 'Corporations and Associations'], 'cj': ['Cts. & Jud. Proc.', 'Courts and Judicial Proceedings', 'Cts. & Jud. Proc'],
           'cl': ['Com. Law', 'Commercial Law'], 'cs': ['Corr. Servs.', 'Correctional Services'], 'ec': ['Econ. Dev.', 'Economic Development'],
           'ed': ['Educ.', 'Education'], 'el': ['Elec. Law', 'Election Law'], 'en': ['Envir.', 'Env’t', 'Environment'], 'et': ['Est. & Trusts', 'Estates and Trusts'],
           'fi': ['Fin. Inst.', 'Financial Institutions'], 'gp': ['Gen. Provis.', 'General Provisions'], 'hg': ['Health-Gen.', 'Health - General', 'Health General', 'Health–Gen.'],
           'ho': ['Health Occ.', 'Health Occupations'], 'hs': ['Hous. & Cmty. Dev.', 'Housing and Community Development'], 'hu': ['Hum. Servs.', 'Human Services'],
           'in': ['Ins.', 'Insurance'], 'le': ['Lab. & Empl.', 'Labor and Employment'], 'lg': ['Local Gov’t', "Local Gov't", 'Local Government'], 'lu': ['Land Use'],
           'nr': ['Nat. Res.', 'Natural Resources'], 'ps': ['Pub. Safety', 'Public Safety'], 'pu': ['Pub. Util.', 'Public Utilities'], 'rp': ['Real Prop.', 'Real Property'],
           'sf': ['State Fin. & Proc.', 'State Finance and Procurement'], 'sg': ['State Gov’t', "State Gov't", 'State Government'],
           'sp': ['State Pers. & Pens.', 'State Personnel and Pensions'], 'tg': ['Tax-Gen.', 'Tax - General', 'Tax General', 'Tax–Gen.'],
           'tp': ['Tax-Prop.', 'Tax - Property', 'Tax Property', 'Tax–Prop.'], 'tr': ['Transp.', 'Transportation']}


def md_norm(s):
    s = re.sub(r'\b(?:article|art)\b', ' ', s.lower().replace('&', ' and '))
    return ' '.join(re.sub(r'[^a-z ]', ' ', s).split())


# ---------------------------------------------------------------- text helpers
MOJI = re.compile(r'(?:[Â-ô][\u0080-¿‘-„€™ŒœŠšŸŽžˆ˜†‡‰‹›]+)+')


def fix(s):
    """Repair UTF-8 read as cp1252 ("Â°", "â€™"), drop control characters and runs of "?" standing for indentation."""
    if not s:
        return ''
    if MOJI.search(s):
        def one(m):
            try:
                return m.group(0).encode('cp1252').decode('utf-8')
            except (UnicodeEncodeError, UnicodeDecodeError):
                return m.group(0)
        s = MOJI.sub(one, s)
    s = s.replace('\r', '').replace(' ', ' ').replace('�', '')
    s = re.sub(r'\?{4,}', ' ', s)
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', s)


_OC = lambda h: h   # set to build_state_codes.or_case by build()


def clean_head(h):
    h = fix(h or '')
    h = re.sub(r'^[|\s]+', '', h)
    h = re.sub(r'(?:\s*\|\s*(?:PDF|Word))+\s*$', '', h)      # South Carolina's article headings carry the page's download links
    h = re.sub(r'\s+', ' ', h).strip().rstrip('.').strip()
    if h and not re.search('[a-z]', h):
        h = _OC(re.sub(r'([A-Z]{2,})- ([A-Z]{2,})', r'\1\2', h))     # PDF line-break hyphens in capitals headings
    return h


def normkey(k):
    return re.sub(r'\s+', '', k.replace('–', '-').replace('—', '-').replace('‑', '-').replace('‐', '-').replace('−', '-'))


def roman(n):
    n = str(n or '').strip().rstrip('.')
    if n.isdigit() and 0 < int(n) < len(ROMAN):
        return ROMAN[int(n)]
    return n.upper()


def first_words(text, n=9):
    t = re.sub(r'^(?:\([A-Za-z0-9.]{1,4}\)\s*)+', '', ' '.join(text.split()))
    w = t.split(' ')
    return ' '.join(w[:n]) + (' …' if len(w) > n else '') if w and w[0] else ''


def esc(s):
    return html.escape(s, quote=False)


LAB = re.compile(r'\(([A-Za-z]{1,3}|\d{1,3}(?:\.\d{1,2})?[A-Za-z]{0,2})\)\s*')


def lkind(lab, style, stack, romandot):
    if lab[0].isdigit():
        return 'd'
    if lab.isupper():
        if re.fullmatch(r'[IVXLC]{2,}', lab) or (style == '.' and romandot):
            return 'R'
        return 'U'
    if len(lab) == 1 and lab in 'ivx':
        prev = next((l for (s, k), l in reversed(stack) if k == 'l'), None)
        if prev and len(prev) == 1 and ord(prev) + 1 == ord(lab):
            return 'l'
        return 'r'
    if lab in ('ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix', 'xi', 'xii', 'xiii', 'xiv', 'xv', 'xvi', 'xvii', 'xviii', 'xix', 'xx'):
        return 'r'
    return 'l'


def join_lines(lines, dre):
    """Undo PDF line wraps: a line starting in lower case continues the one before; a text most of whose lines stop without
    punctuation is wrapped throughout, so every unlabeled line continues the previous line unless that ended a sentence."""
    ls = [l.strip() for l in lines if l.strip()]

    def is_lab(l):
        return bool(LAB.match(l) or (dre and dre.match(l)))
    free = [l for l in ls if not is_lab(l)]
    wrapped = len(free) >= 3 and sum(1 for l in free if not re.search(r'[.;:!?)"\u201d\u2019\']$', l)) >= 0.6 * len(free)
    out = []
    for l in ls:
        if out:
            p = out[-1]
            if p.endswith('\xad'):
                out[-1] = p[:-1] + l
                continue
            lower = l[0].islower() and not re.match(r'[a-z]{1,2}\.\s', l)
            if not is_lab(l) and (re.fullmatch(r'\([A-Za-z0-9]{1,4}\)|[A-Za-z0-9]{1,3}\.', p)
                                  or re.search(r'\b(?:the|of|and|or|to|a|an|in|by|for|with|that|as|on|at|from|any|such)$', p[-8:])):
                out[-1] = p + ' ' + l
                continue
            if not is_lab(l) and (lower or (wrapped and not re.search(r'[.;:!?]$', p[-1:]))):
                if re.search(r'[A-Za-z]-$', p[-2:]) and l[0].islower():
                    out[-1] = p[:-1] + l
                else:
                    out[-1] = p + ' ' + l
                continue
        out.append(l)
    return [l.replace('\xad', '') for l in out]


def blocks(lines, dots, romandot, *, join=True):
    """Plain lines -> [[depth, anchor, html]] with subdivisions nested from their leading labels."""
    out, stack = [], []
    dre = re.compile(dots) if dots else None
    joined = join_lines(lines, dre) if join else lines
    for ln in joined:
        labs, rest = [], ln
        for _ in range(3):
            m = LAB.match(rest)
            style = '('
            if not m and dre and not labs:
                m = dre.match(rest)
                style = '.'
            if not m:
                break
            lab = m.group(1)
            kind = lkind(lab, style, stack, romandot)
            cls = (style, kind)
            for i, (c, _l) in enumerate(stack):
                if c == cls:
                    del stack[i:]
                    break
            stack.append((cls, lab))
            labs.append(m.group(0).strip())
            rest = rest[m.end():]
        if labs:
            path = '/'.join(l for _, l in stack)
            head = ' '.join(f'<b class="usc-num">{esc(l)}</b>' for l in labs)
            out.append([len(stack), path, (head + ' ' + esc(rest)).strip()])
        else:
            out.append([len(stack), '', esc(ln)])
    merged = []
    for b in out:     # a label alone on its line joins its first child: "(1) (a) ..."
        if merged and re.fullmatch(r'(?:<b class="usc-num">[^<]*</b> ?)+', merged[-1][2].strip()) and b[0] > merged[-1][0]:
            b = [b[0], b[1], merged[-1][2].strip() + ' ' + b[2]]
            merged.pop()
        merged.append(b)
    return merged


def hist_rows(txt):
    rows = []
    for part in re.split(r';\s+(?![^()\[\]]*[)\]])', txt):
        part = part.strip().rstrip('.').strip().strip('[]()').strip()
        if not part:
            continue
        m = re.search(r'\b(1[6-9]\d\d|20\d\d)\b', part)
        if rows and not m and len(part) < 20:
            rows[-1][0] += '; ' + part
            continue
        rows.append([part, m.group(1) if m else '', '', ''])
    return rows


def split_hist(cfg, text):
    """-> (body text, history text, [notes])"""
    notes = []
    if cfg.get('tail'):
        m = re.search(cfg['tail'], text, re.S)
        if m:
            return text[:m.start()].rstrip(), ' '.join(m.group(1).split()), notes
    lines = text.split('\n')
    if cfg.get('hist'):
        h = re.compile(cfg['hist'])
        i = next((i for i, l in enumerate(lines) if h.match(l.strip())), None)
        if i is not None:
            body, tail = lines[:i], lines[i:]
            j = next((j for j, l in enumerate(tail) if re.match(r'^(?:Effect of Amendment|Editor.s Note|Cross References|CROSS REFERENCES|Code Commissioner|Annotations)', l.strip(), re.I)), None)
            if j:
                notes = [['Editor’s notes', 'Notes', ''.join(f'<p>{esc(l.strip())}</p>' for l in tail[j:] if l.strip())]]
                tail = tail[:j]
            return '\n'.join(body).rstrip(), ' '.join(' '.join(tail).split()), notes
    return text, '', notes


def derive_text(st, cfg, key, number, text, heading):
    """State-specific front and back matter -> (text, extra history, notes, heading)"""
    extra, notes = '', []
    text = fix(text).strip()
    if st == 'oh':
        lines = text.split('\n')
        if lines and lines[0].startswith('Effective:'):
            extra = lines.pop(0)
        while lines and re.match(r'^Last updated ', lines[-1].strip()):
            lines.pop()
        text = '\n'.join(lines).strip()
    elif st == 'il':
        m = re.match(r'^\(from Ch\. [^)]*\)\s*\n?', text)
        if m:
            notes = [['Former citation', 'Former citation', f'<p>{esc(m.group(0).strip())}</p>']]
            text = text[m.end():]
        m = re.match(r'^Sec\.\s+\S+?\.\s*', text)
        if m:
            text = text[m.end():]
            if heading and text.startswith(heading):
                text = re.sub('^' + re.escape(heading) + r'\.?[ \t]*\n?', '', text)
            if not heading:
                first, _, rest = text.partition('\n')
                if first and not first.startswith('(') and len(first) < 150 and (rest or first.endswith('.')):
                    heading, text = first, rest
    elif st == 'in':
        text = re.sub(r'^Sec\.\s+\S+?\.\s*', '', text)
    elif st == 'nj':
        text = re.sub(r'^(?:' + re.escape(key) + r'|\d{1,3})\.\s+', '', text)
    elif st == 'ma':
        text = '\n'.join(l for l in text.split('\n') if l.strip() not in ('Print Page', 'Previous Next', 'Previous', 'Next'))
        # The period in 4.02 and the slash in 178F1/2 belong to the number.
        number_pattern = re.escape(key).replace(r'\-', '[-–]')
        text = re.sub(r'^\s*Section\s+' + number_pattern + r'\.?(?:\s+|$)', '', text.strip())
    return text, extra, notes, heading


class Tree:
    """Dataset nodes of one code, children in document order."""

    def __init__(self, db, code_id, rows=None):
        self.n, self.kids = {}, collections.defaultdict(list)
        if rows is None:
            rows = db.execute('select id,parent_id,level,number,cite,heading,text,status,rowid,ord from nodes where code_id=?', (code_id,))
        for r in rows:
            d = dict(id=r[0], par=r[1], level=r[2], number=r[3], cite=r[4], heading=r[5], text=r[6], status=r[7], rid=r[8], ord=r[9])
            self.n[r[0]] = d
            self.kids[r[1]].append(d)
        for v in self.kids.values():
            v.sort(key=lambda d: (d['ord'] if d['ord'] is not None else 0, d['rid']))
        self.root = code_id


def idaho_chapter_28(tree):
    """The Legislature's chapter PDF is missing. Read its four individual pages."""
    parent = tree.root + '/title-44'
    chapter = parent + '/chapter-28'
    if parent not in tree.n or any(c['number'] == '28' for c in tree.kids[parent]):
        raise ValueError('Reconcile Idaho title 44 with the chapter 28 supplement')
    folder = DATA.parent / 'Idaho' / 'T44CH28'
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf8'))
    url = 'https://legislature.idaho.gov/statutesrules/idstat/Title44/T44CH28/'

    def page(name, link):
        data = (folder / name).read_bytes()
        meta = manifest[name]
        if meta['url'].rstrip('/') != link.rstrip('/') or hashlib.sha256(data).hexdigest() != meta['sha256']:
            raise ValueError(name)
        return data.decode('utf8')

    index = page('index.html', url)
    keys = re.findall(r'>\s*(44-28\d+)\s*</a>', index, re.I)
    if keys != ['44-2801', '44-2802', '44-2803', '44-2804'] or 'PORTABLE BENEFIT PLAN ACT' not in index.upper():
        raise ValueError('Check Idaho chapter 28 index')
    tree.kids[parent].append(dict(id=chapter, level='chapter', number='28', heading='Portable Benefit Plan Act'))
    for key, size in zip(keys, (1, 19, 9, 2)):
        link = url + 'SECT' + key
        source = page(key + '.html', link)
        # Statutory paragraphs in the print block, including the history line.
        rows = [' '.join(html.unescape(re.sub('<[^>]*>', '', p)).split())
                for p in re.findall(r'<div style="line-height: 12pt;[^>]*>(.*?)</div>', source, re.S)]
        rows = [row for row in rows if row]
        if rows[:4] != ['TITLE 44', 'LABOR', 'CHAPTER 28', 'PORTABLE BENEFIT PLAN ACT']:
            raise ValueError((key, rows[:4]))
        rows = rows[4:]
        if (len(rows) != size + 2 or rows[-2] != 'History:' or not rows[-1].startswith(f'[{key}, added 2026, ch. 106,')
                or not rows[-1].endswith(']') or not rows[0].startswith(key + '. ')):
            raise ValueError((key, len(rows), rows[0][:42] if rows else None))
        heading, rows[0] = rows[0][len(key)+2:].split('. ', 1)
        tree.kids[chapter].append(dict(id=chapter + '/' + key, level='section', number=key,
                                       heading=heading.capitalize(), cite='Idaho Code § ' + key,
                                       text='\n'.join(rows[:-2] + rows[-1:]), status='in force', source_url=link))


def idaho_reference(tree):
    # The chapter PDF quotes former 18-214 inside 66-337(4). The conversion
    # split the quotation off and incorrectly gave it the parent’s history.
    chapter = tree.root + '/title-66/chapter-3'
    parent = tree.n[chapter + '/section-66-337']
    quoted = tree.n[chapter + '/section-18-214']
    text, history = quoted['text'].rsplit('\n', 1)
    if ('placed here for reference only' not in parent['text']
            or not text.startswith('Commitment of acquitted defendant')
            or not history.startswith('[66-337, added ')):
        raise ValueError('Review the Idaho § 66-337(4) quotation')
    parent['quoted'] = '18-214. ' + text
    parent['text'] += '\n' + history
    parent['source_url'] = 'https://legislature.idaho.gov/statutesrules/idstat/Title66/T66CH3/SECT66-337/'
    tree.kids[chapter].remove(quoted)


def tkey(st, num):
    return st + re.sub(r'[^0-9a-z.]', '', str(num).lower())


def cite_key(st, cfg, node):
    """-> key as the state cites the section (None when the cite column does not parse)"""
    c = fix(node['cite'] or '')
    if cfg['cut'] in c:
        k = c.split(cfg['cut'], 1)[1] if cfg['cut'] != '§ ' else c.rsplit('§ ', 1)[1]
    elif '§ ' in c:
        k = c.rsplit('§ ', 1)[1]
    else:
        return None
    k = normkey(k.strip())
    k = re.sub(r'\(printed\d+of\d+\)', '', k)    # the dataset marks a section printed twice
    m = re.match(r'^(\S+?)(?:through|to|and)\d', k)
    if m:
        k = m.group(1)
    if re.search(r'\s(?:through|to)\s', c) and cfg['cut'] in c:   # reserved ranges "20-1-226 through 20-1-229": the first number
        k = normkey(c.split(cfg['cut'], 1)[1].split(' through ')[0].split(' to ')[0])
    return k.rstrip('.,;') if k else None


def build_section(st, cfg, node, key, label):
    status = SPECIAL_STATUS.get((node['status'] or 'in force').lower(), (node['status'] or '').lower())
    heading = clean_head(node['heading'])
    # Retain the former texts, but respect the explicit date on the headings.
    # https://legislature.vermont.gov/statutes/chapter/18/033A
    if (st == 'vt' and node['id'].startswith('us-vt/vsa/title-18/chapter-33a/')
            and '[Repealed effective January 1, 2026]' in heading):
        status = 'repealed'
    text, extra, notes, heading = derive_text(st, cfg, key, node['number'], node['text'], heading)
    heading = clean_head(heading)
    body, hist, hnotes = split_hist(cfg, text)
    notes += hnotes
    if extra:
        hist = (extra + ' ' + hist).strip()
    lines = [l for l in body.split('\n') if l.strip()]
    sec = {'n': label, 'h': heading}
    if status:
        sec['st'] = status
    bl = blocks(lines, cfg['dots'], cfg['romandot'], join=not cfg.get('nojoin')) if lines else []
    if not bl:
        bl = [[0, '', esc(heading or '(No text in the source)')]]
    sec['b'] = bl
    if node.get('quoted'):
        bl.extend([2, '', esc(line)] for line in node['quoted'].splitlines())
    if hist:
        sec['hist'] = hist_rows(hist)
        sec['src'] = esc(hist)
    if st == 'id' and node.get('source_url'):
        sec['src'] += f' <a href="{html.escape(node["source_url"])}" target="_blank" rel="noopener">Idaho Legislature</a>'
    if notes:
        sec['notes'] = notes
    if not heading:
        sec['h'] = first_words(body)
        sec['_nh'] = 1
    if not sec['h'] and status:
        sec['h'] = status.capitalize()
    if st == 'az' and _AZ_LINKS:
        from azlex_adapter import section_extra
        section_extra(node, sec, _AZ_LINKS)
    return sec


def to_tree(st, cfg, tree, node, key_of, out, seen, stats, tk):
    """Dataset children of node -> outline nodes; fills out[(tk, key)] = section."""
    res = []
    for ch in tree.kids.get(node['id'], []):
        sub = tree.kids.get(ch['id'])
        if ch['level'] == 'section':
            key = key_of(ch)
            if not key:
                stats['nokey'] += 1
                continue
            if re.match(r'^(?:tit|ch|rule)\.', key):
                stats['skip_rules'] += 1      # a rule or form numbered by title and chapter
                continue
            sk = (tk, key)
            sec = ch.get('supplement') or build_section(st, cfg, ch, key, f'§ {key}.')
            if 'supplement' in ch and sk in seen:
                raise ValueError(f'Duplicate supplement {key}')
            if sk in seen:
                stats['dup'] += 1
                first, owner, leaf = seen[sk]
                old = out[sk]
                def score(n):
                    return (bool((n['text'] or '').strip()), n['status'] == 'in force',
                            'effective until' not in (n['heading'] or '').lower(),
                            not re.search(r' (?:to|through) \d', n['cite'] or ''))
                if score(ch) > score(first):
                    # Move the outline link too, in case the operative text is in a different chapter.
                    owner.remove(leaf)
                    sec['versions'] = old.pop('versions', []) + [old]
                else:
                    if (ch['heading'], ch['text'], ch['status']) != (first['heading'], first['text'], first['status']):
                        old.setdefault('versions', []).append(sec)
                    continue
            out[sk] = sec
            leaf = [key, sec['h'], sec.get('st', ''), 0]
            seen[sk] = ch, res, leaf
            res.append(leaf)
            if sub:  # Alabama has two sections that also parent other articles.
                res.extend(to_tree(st, cfg, tree, ch, key_of, out, seen, stats, tk))
        elif ch['level'] in ('rule', 'form') and not sub:
            stats['skip_rules'] += 1          # court rules and forms inside the codes (not statutes)
        else:
            kids = to_tree(st, cfg, tree, ch, key_of, out, seen, stats, tk)
            if kids:
                kind = KIND.get(ch['level'], 'division')
                res.append([kind, str(ch['number'] or '').strip(), clean_head(ch['heading']), kids])
    return res


def flatten_leaves(tr):
    for c in tr:
        if isinstance(c[3], list):
            yield from flatten_leaves(c[3])
        else:
            yield c


def tcase(or_case, h):
    return or_case(h) if h and not re.search('[a-z]', h) else h


def build_statutes(st, cfg, tree, or_case, U, write_jur, finds):
    stats = collections.Counter()
    tops = [c for c in tree.kids[tree.root]]
    tiles = []      # (tile key, num, heading, children-source nodes)
    if cfg.get('tile') == 'chapter':          # Massachusetts: each chapter is a title
        def chapters(n):
            for c in tree.kids.get(n['id'], []):
                if c['level'] == 'chapter':
                    yield c
                else:
                    yield from chapters(c)
        for top in tops:
            for ch in chapters(top):
                tiles.append((tkey(st, ch['number']), str(ch['number']), clean_head(ch['heading']), [ch]))
    elif cfg.get('block'):                     # Hawaii: chapters grouped by hundreds
        groups = collections.OrderedDict()
        for ch in tops:
            m = re.match(r'\d+', str(ch['number'] or ''))
            if not m:
                continue
            groups.setdefault(int(m.group()) // cfg['block'] * cfg['block'], []).append(ch)
        for g, chs in groups.items():
            nums = [str(c['number']) for c in chs]
            tiles.append((f'{st}{g}', f'{nums[0]}–{nums[-1]}' if len(nums) > 1 else nums[0], f'Chapters {nums[0]}–{nums[-1]}' if len(nums) > 1 else f'Chapter {nums[0]}', chs))
    elif cfg.get('named'):                     # Maryland: one title per article, named
        for top in tops:
            ab = str(top['number'] or '')
            tiles.append((st + ab[1:] if ab.startswith('g') and len(ab) == 3 else st + ab, ab[1:].upper() if len(ab) == 3 else ab.upper(), clean_head(top['heading']), [top]))
    else:
        for top in tops:
            if top['number'] is None or (cfg.get('skip') and re.search(cfg['skip'], str(top['number']))):
                continue
            tiles.append((tkey(st, top['number']), str(top['number']), clean_head(top['heading']), [top]))
    out, seen = {}, {}
    titles, chmap, total = [], {}, 0
    used = collections.Counter()
    for tk, num, name, srcs in tiles:
        used[tk] += 1
        if used[tk] > 1:
            tk = f'{tk}x{used[tk]}'

        def key_of(n):
            key = cite_key(st, cfg, n)
            if st == 'vt' and tk.endswith('appendix'):
                # Municipal charters reuse section numbers in different chapters.
                chapter = re.search(r', ch\. ([^,]+),', n['cite'])
                if not chapter or not key:
                    raise ValueError(n['cite'])
                return chapter[1] + '/' + key
            return key
        kids = []
        before = len(out)
        for node in srcs:
            if cfg.get('tile') == 'chapter' or cfg.get('block') is None:
                sub = to_tree(st, cfg, tree, node, key_of, out, seen, stats, tk)
            if cfg.get('block'):
                sub = [[KIND.get(node['level'], 'chapter'), str(node['number'] or ''), clean_head(node['heading']),
                        to_tree(st, cfg, tree, node, key_of, out, seen, stats, tk)]]
            kids += sub
        if st == 'vt' and (not tk.endswith('appendix') or tk in ('vt10appendix', 'vt16appendix', 'vt24appendix')):
            from vermont_adapter import title as vermont_title
            kids = vermont_title(tk, kids, out)
        if len(out) == before:
            continue
        # sections directly at the tile top with no container stay leaves
        leaves = list(flatten_leaves(kids))
        if len(leaves) != len(out) - before:
            raise ValueError(f'Outline length mismatch in {tk}')
        secs = [(k[0], out[(tk, k[0])]) for k in leaves]
        if st == 'il':        # the key is "act/section": the URL carries it percent-encoded
            pass
        nohead = sum(1 for _, s in secs if s.get('_nh')) > 0.5 * len(secs)
        for _, s in secs:
            s.pop('_nh', None)
        write_jur(tk, kids, secs)
        if cfg.get('tcite'):
            h = tcase(or_case, name) if name else ''
            tcite = cfg['tcite'].format(n=num)
            if cfg.get('named'):
                tcite = 'Md. Code Ann., ' + MD_ABBR.get(num.lower(), [name])[0]
                h = tcase(or_case, name)
            elif st in ('de', 'ok', 'vt'):
                h = f'Title {num}, {tcase(or_case, name)}' if name else f'Title {num}'
            elif st == 'ma':
                h = f'Chapter {num}, {tcase(or_case, name)}' if name else f'Chapter {num}'
            elif st == 'il':
                h = f'Chapter {num}, {tcase(or_case, name)}' if name else f'Chapter {num}'
        else:
            h = tcase(or_case, name)
            tcite = ''
        if cfg.get('named'):
            h = tcase(or_case, name)
        ent = {'t': tk, 'num': num, 'h': h, 'n': len(secs), 'live': sum(1 for _, s in secs if not s.get('st'))}
        if cfg['codes']:
            ent['cite'] = tcite
        if cfg.get('bare'):
            ent['bare'] = 1
        if nohead:
            ent['nohead'] = 1
        if st == 'ma':
            a, ttl, prt = srcs[0], None, None
            while a and a['par'] in tree.n:
                a = tree.n[a['par']]
                if a['level'] == 'title' and not ttl:
                    ttl = a
                if a['level'] == 'part' and not prt:
                    prt = a
            if ttl and prt:
                ent['sec'] = f"https://malegislature.gov/Laws/GeneralLaws/Part{prt['number']}/Title{ttl['number']}/Chapter{num}/Section{{k}}"
        if st == 'vt' and tk.endswith('appendix'):
            number = num.removesuffix('APPENDIX')
            ent.update(num=number + ' App.', h=f'Title {number} Appendix', cite=f'Vt. Stat. Ann. tit. {number} App.,')
        if st == 'de':
            ent['sec'] = f'https://delcode.delaware.gov/title{num}/index.html'
        if st == 'ok':
            ent['sec'] = f'https://www.oklegislature.gov/OK_Statutes/CompleteTitles/os{num}.pdf'
        if st == 'md':
            ent['sec'] = f"https://mgaleg.maryland.gov/2026RS/Statute_Web/g{num.lower()}/g{num.lower()}.pdf"
        titles.append(ent)
        total += len(secs)
        # token -> title for citations
        for k, s in secs:
            if cfg.get('named') or st == 'il' or st in ('de', 'ok', 'vt', 'ma'):
                tok = num
            elif cfg['tok']:
                try:
                    tok = cfg['tok'](k)
                except TypeError:
                    continue
            else:
                tok = num
            if tok is None:
                continue
            tok = str(tok).upper()
            if chmap.get(tok, tk) != tk:
                stats['tokclash'] += 1
            chmap.setdefault(tok, tk)
        outline = {'t': tk, 'h': h, 'pos': True, 'tree': kids}
        if st == 'vt' and tk.endswith('appendix'):
            from vermont_adapter import APP_ALIASES, appendix_names
            finds.extend(appendix_names(tk, kids))
            if tk in APP_ALIASES:
                outline['aliases'] = APP_ALIASES[tk]
        U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', outline, tk)
    if cfg.get('named'):
        for t in titles:
            ab = t['t'][len(st):].lower()
            for nm in MD_ABBR.get(ab, []) + [t['h']]:
                chmap[md_norm(nm).upper()] = t['t']
    return titles, chmap, total, stats


# ---------------------------------------------------------------- constitution
# Copyright and website notices. "(c)" alone is a paragraph label, and "maintained by" can open a wrapped line of the text itself.
CONS_JUNK = re.compile(r'(?i)^\W*(?:\u00a9|\(c\)\s*(?:copyright|(?:19|20)\d\d\b)|copyright|all rights reserved)|maintained by:')
CONS_X = {   # per state: junk lines (page furniture) and the line where the amendment history begins
    'ok': dict(junk=r'^(?:Oklahoma Constitution|Page \d+)$', hist=r'^(?:Added|Amended|Repealed) by State Question'),
    'nm': dict(junk=r'^\d+$|State of New Mexico\. New Mexico Compilation|^Page \d+'),
    'nd': dict(junk=r'^Page No\. \d+$'),
    'sd': dict(junk=r'^\d+$'),
    'ks': dict(junk=r'^\d+$|^Constitution of the State of Kansas$'),
    'la': dict(junk=r'^Compiled from|^-\d+-$|^\(As amended through|^CONSTITUTION OF THE STATE OF LOUISIANA OF 1974$|^As of January 8, 2024$', hist=r'^(?:Added|Amended|Repealed) by Acts'),
    'md': dict(junk=r'^This web site is presented|^Maryland Executive Commissions|^Copyright '),
    'ak': dict(junk=r'^Back to Top$'),
    'in': dict(hist=r'^\(History:'),
    'sd2': {}, 'il': dict(hist=r'^\(Source:'), 'de': dict(hist=r'^\d+ Del\. Laws'), 'mt': dict(hist=r'^History:'),
}
# Illinois: the dataset nests the 1970 Transition Schedule inside Article XIV, so its sections came out as "Art. XIV, §§ 5-10"
# (and its §§ 1-4 were dropped as repeats of Art. XIV, §§ 1-4). They are keyed "SCH-<n>" and shown as their own group.
SCHED = re.compile(r'(?i)\bschedule\b')


def il_sched_signal(nodes):
    return any(SCHED.search(' '.join(str(n.get(f) or '') for f in ('id', 'level', 'number', 'cite', 'heading'))) for n in nodes)


DATE_LINE = re.compile(r'^(?:Effective:\s*)?(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}, \d{4}$')


def cons_leaf(st, cfg, node, key, label, fixed_head=None):
    node = dict(node)
    x = CONS_X.get(st, {})
    if st == 'il' and node['heading']:   # a heading that wraps goes on in all capitals on the first lines of the text
        m = re.match(r"(?:[A-Z][A-Z ,.;'’-]*[A-Z.](?:\n|$))+", node['text'] or '')
        if m:
            node['heading'], node['text'] = f"{node['heading']} {' '.join(m[0].split())}", node['text'][m.end():]
    text = fix(node['text'])
    if st == 'sd':       # the index printed after the last section
        text = text.split('\nIndex to South Dakota Constitution')[0]
    heading = clean_head(node['heading'])
    if st == 'oh':        # "Heading Effective: September 1, 1851 text"
        m = re.match(r'^(?:' + re.escape(node['heading'] or '\0') + r'\s+)?Effective:\s*([A-Z][a-z]+ \d{1,2}, \d{4})\s*', text)
        if m:
            text = 'Effective: ' + m.group(1) + '\n' + text[m.end():]
    junk = re.compile(x['junk']) if x.get('junk') else None
    lines, hist, notes = [], [], []
    for l in text.split('\n'):
        t = l.strip()
        if not t or CONS_JUNK.search(t) or (junk and junk.search(t)):
            continue
        if DATE_LINE.match(t):
            hist.append(t)
            continue
        lines.append(l)
    # notes: from an editor's note to the end; history lines (amendments) from the state's marker
    cut = next((i for i, l in enumerate(lines) if re.match(r'^\[?Editor.s [Nn]ote', l.strip())), None)
    if cut is not None:
        notes = [['Editor’s note', 'Editor’s note', ''.join(f'<p>{esc(l.strip())}</p>' for l in lines[cut:])]]
        lines = lines[:cut]
    if x.get('hist'):
        h = re.compile(x['hist'])
        k = next((i for i, l in enumerate(lines) if h.match(l.strip())), None)
        if k is not None:
            hist += [' '.join(lines[k:]).strip()]
            lines = lines[:k]
    if st == 'sc' and re.fullmatch(r'_+|§§ [\d, ]+', heading or ''):      # a rule or a cross reference in place of a heading (X-10, X-11)
        heading = heading if heading[0] == '_' and head_tail(st, heading, '\n'.join(lines))[0] != heading else ''
    if node.get('id') not in HEAD_AS_IS and fixed_head is None:
        heading, body = head_tail(st, heading, '\n'.join(lines))
        lines = body.split('\n') if body else []
    if st == 'in' and lines:
        lines[0] = re.sub(r'^Section\s+\d+\.\s*', '', lines[0])
    node['text'] = '\n'.join(lines)
    node['heading'] = fixed_head if fixed_head is not None else heading
    c2 = dict(cfg)
    c2['hist'] = None
    c2['tail'] = None
    sec = build_section(st, c2, node, key, label)
    hist = [h for h in hist if 'Source: Illinois Constitution' not in h and 'Source: Illinois Constitution' not in h]
    if hist:
        rows = []
        for hh in hist:
            rows += hist_rows(hh)
        sec['hist'] = rows
        sec['src'] = esc('; '.join(hist))
    if notes:
        sec['notes'] = notes
    return sec


def KS_OFFICIAL():
    """{article: sections} of Kansas's fifteen articles from the Secretary of State's booklet (kansas_constitution.py)."""
    p = Path(__file__).resolve().parents[1] / 'data' / 'state-const' / 'ks-1859.json'
    return json.loads(p.read_text(encoding='utf-8'))['articles']


# Long headings break at the line end, and the copies carry the rest into the text: "Political power - Purpose of government -" /
# "Alteration or reformation." / "All political power is inherent ..." (Oklahoma, South Dakota, a few of Kansas and South Carolina).
HEAD_OPEN = re.compile(r'(?i)(?:[,;:_\u2014\u2013-]|\b(?:and|or|of|the|to|for|in|on|by|with|a|an|from|upon|its|their|against|between|into|as|at))$')
HEAD_VERB = re.compile(r'\b(?:shall|is|are|may|must|was|were|does|do|has|have)\b')
HEAD_DASH = re.compile(r' (?:-|--|\u2013|\u2014) |--')
HEAD_LINES = {'ok': 6, 'sd': 12, 'sc': 6}      # the most lines a heading runs on for (South Dakota's copy has some with one word each)
HEAD_AS_IS = {'us-ok/const/article-x/section-6a'}      # "See the following versions:" is the whole heading there


def head_tail(st, heading, text):
    """(the whole heading, the text without the heading's tail)"""
    heading, lines = (heading or '').strip(), text.split('\n')
    words = lambda s: re.sub(r'\W+', ' ', s).lower().split()
    if not heading or st not in HEAD_LINES:
        return heading, text
    ends = re.compile(r'(?<!\bNo)(?<!\bU)(?<!\bS)\.$')
    k = next((i for i, l in enumerate(lines[:HEAD_LINES[st]]) if ends.search(l.strip())), None)
    if k is None or not any(l.strip() for l in lines[k + 1:]):
        return heading, text
    tail, rest = ' '.join(' '.join(lines[:k + 1]).split()), '\n'.join(lines[k + 1:])
    have = words(heading)
    if have[-len(words(tail)):] == words(tail):      # Oklahoma's copy gives some of them twice
        again = re.match(r'\s+'.join(map(re.escape, heading.split())) + r'\.\s+', rest)      # XXIX-1: the whole heading once more
        return heading, rest[again.end():] if again else rest
    dash = HEAD_DASH.search(tail)
    if len(tail) > 330 or (HEAD_VERB.search(tail) and not dash):
        return heading, text
    if not (tail[0].islower() or tail[0] == '-' or HEAD_OPEN.search(heading) or dash or (len(tail) < 60 and HEAD_DASH.search(heading))):
        return heading, text
    t = tail.split()
    n = next((n for n in range(len(t) - 1, 0, -1) if words(' '.join(t[:n])) and have[-len(words(' '.join(t[:n]))):] == words(' '.join(t[:n]))), 0)
    tail = ' '.join(t[n:])
    heading = re.sub(r'^_+ ', '', f'{heading} {tail}')      # South Carolina, X-12 and X-16
    return re.sub(r'(?<=Commission\.)90 to Interstate Commerce Commission\.', '', heading).replace('U S. Constitution', 'U.S. Constitution'), rest      # IX-32 (a footnote's number), IX-34


def SC_OFFICIAL():
    """{article: sections} of South Carolina's articles VI and XVII from the legislature's own copy (data/state-const/sc-1895.json)."""
    p = Path(__file__).resolve().parents[1] / 'data' / 'state-const' / 'sc-1895.json'
    return json.loads(p.read_text(encoding='utf-8'))['articles']


def la_sections(leaves):
    """Louisiana's copy leaves a heading that wraps ("§4. Qualifications; Residence and Domicile / Requirements; ...") at the end of the
    section before, and gives the next section the first line of its own text as a heading. Eight sections with such headings (term
    limits, IV-22; several funds, VII-10.2 to 10-A) are left whole at the end of the section before. Each heading goes back to its
    section, and each of those sections becomes one again."""
    junk = re.compile(CONS_X['la']['junk'])
    mark = re.compile(r'^§ ?(\d+(?:\.\d+)*(?:-[A-Z])?)\.\s+(.*)$')
    have = {str(c['number'] or '').strip() for c in leaves}
    opens = re.compile(r'^\([A-Z]\)(?:\(1\))?')
    out, heads = [], {}
    for c in leaves:
        c = dict(c)
        n = str(c['number'] or '').strip()
        h = c['heading'] or ''
        if n in heads or opens.match(h):
            first = c['text'] or ''
            runs_on = first[:1].islower() or re.search(r'(?:[,;:-]|\b(?:and|or|of|the|to|in|a))$', h) or re.match(r'\(A\)(?:\(1\))? (?:The|No|There)\b', h)
            gap = '' if h.endswith('-') else ' ' if runs_on else '. '
            c['text'] = (h[:-1] if h.endswith('-') and first[:1].islower() else h) + gap + first
            c['heading'] = heads.get(n, '')
        lines = [l for l in (c['text'] or '').split('\n') if not junk.search(l.strip())]
        part = next((i for i, l in enumerate(lines) if i and re.match(r'^PART [IVX]+\.?$', l.strip())), None)
        if part:      # the next part's title
            del lines[part:next((i for i in range(part, len(lines)) if mark.match(lines[i].strip())), len(lines))]
        at = [i for i, l in enumerate(lines) if i and mark.match(l.strip())]
        c['text'] = '\n'.join(lines[:at[0]] if at else lines)
        out.append(c)
        for i, j in zip(at, at[1:] + [len(lines)]):
            num, head = mark.match(lines[i].strip()).groups()
            body = [l.strip() for l in lines[i + 1:j]]
            k = 0 if head.startswith('Repealed') else next((k for k, l in enumerate(body) if opens.match(l) or l.startswith(f'Section {num}')), len(body))
            if num in have:
                heads[num] = re.sub(r'\s*\[See [^\]]*\]$', '', ' '.join([head] + body[:k]))
            elif head.startswith('Repealed'):
                out.append(dict(c, id=f'{c["id"]}+{num}', number=num, heading='Repealed', text='\n'.join([head] + body), status='repealed'))
            else:
                text = re.sub(r'^Section ' + re.escape(num) + r'\.?\s*', '', '\n'.join(body[k:]))
                out.append(dict(c, id=f'{c["id"]}+{num}', number=num, heading=' '.join([head] + body[:k]), text=text, status='in force'))
    return out


# Sections the copies leave inside the one before them: "SECTION XVIII-3(a). Heading. / text" (Oklahoma, among them II-35 and
# XXIII-1A), "SEC. 41-I. text" (Maryland, which prints no headings)
RUN_ON = {'ok': re.compile(r'(?m)^SECTION [IVXL]+-([\w.()]+?)\.+ '), 'md': re.compile(r'(?m)^SEC\. (\d+-[A-Z])\. ')}


def run_on(st, leaves):
    out = []
    for c in leaves:
        p = RUN_ON[st].split(c['text'] or '')
        out.append(dict(c, text=p[0]) if len(p) > 1 else c)
        for num, body in zip(p[1::2], p[2::2]):
            new = dict(c, id=f'{c["id"]}+{num}', number=num.replace('-', ''), heading='', text=body, status='in force')
            if st == 'ok' and body.startswith('Repealed by'):
                new.update(heading='Repealed', status='repealed')
            elif st == 'ok':
                head, _, text = body.partition('.\n')
                new.update(heading=' '.join(head.split()), text=text)
            place = [int((re.match(r'\d+', str(x['number'] or '')) or ['0'])[0]) if x['id'].rsplit('/', 1)[0] == c['id'].rsplit('/', 1)[0] else 999 for x in out]
            at = max((i for i, v in enumerate(place) if v <= int(re.match(r'\d+', num)[0])), default=len(out) - 1)      # in the order of the numbers
            out.insert(at + 1, new)
    return out


def build_cons(st, cfg, db, or_case, U, write_jur):
    if st in ('nm', 'nd'):      # the dataset cuts 109 sections of New Mexico's and has the first line of North Dakota's as headings
        from constitution_gaps import booklet
        tree_out, out = booklet(st)
        write_jur(st + 'cons', tree_out, out)
        return st + 'cons', tree_out, out
    cid = db.execute("select code_id from codes where kind='constitution'").fetchone()[0]
    tree = Tree(db, cid)
    out, tree_out, seen = [], [], set()
    sched_kids = []
    mode = cfg['ckind']
    top_levels = {'std': ('article',), 'nh': ('part',), 'vt': ('chapter',), 'nj': ('article',)}[mode]

    def num_of(n):
        v = str(n['number'] or '').strip().rstrip('.').lower().replace(' ', '')
        return v

    def sec_roman_to_int(v):
        return str(ROMAN.index(v.upper())) if v.upper() in ROMAN[1:] else v

    def leaf_ok(n):
        return not tree.kids.get(n['id']) and (n['text'] or n['heading'])

    for top in tree.kids[tree.root]:
        if top['level'] == 'preamble' or (st == 'mt' and top['id'].endswith('article-preamble')):
            txt = top['text'] or ' '.join((c['text'] or '') for c in tree.kids.get(top['id'], [])) or ''
            if st == 'mt':
                for c in tree.kids.get(top['id'], []):
                    for d in tree.kids.get(c['id'], []) or [c]:
                        txt = txt or d['text'] or ''
            if txt.strip():
                d = dict(top, text=txt)
                sec = cons_leaf(st, cfg, d, 'Preamble', 'Preamble.', 'Preamble')
                out.append(('Preamble', sec))
                tree_out.append(['Preamble', 'Preamble', '', 0])
            continue
        if top['level'] not in top_levels:
            continue
        a = roman(top['number']) if top['number'] else ''
        if not a:
            continue
        kids = []
        if mode in ('std', 'nh', 'vt'):
            leaves = []
            def walk(n, chain):
                for c in tree.kids.get(n['id'], []):
                    if tree.kids.get(c['id']):
                        walk(c, chain + [c])
                    elif leaf_ok(c):
                        leaves.append((c, chain))
            walk(top, [])
            if st == 'sc' and a in SC_OFFICIAL():
                # the dataset files most of article VI's sections under article XVII and gives §§ 1-9 the text of local amendments
                leaves = [(dict(top, id=f'sc-{a}-{x["n"]}', level='section', number=x['n'], heading=x['h'], text=x['text']), []) for x in SC_OFFICIAL()[a]]
                print(f'sc: article {a} from the official copy, {len(leaves)} sections')
            if st == 'ks':
                old = {num_of(c): c for c, _ in leaves}
                leaves = [(dict(old.get(x['n'], top), id=f'ks-{a}-{x["n"]}', level='section', number=x['n'], heading=x['h'], text=x['text'],
                                status='repealed' if x['h'] == 'Repealed' else 'renumbered' if x['h'].startswith('Transferred') else 'in force'), [])
                          for x in KS_OFFICIAL()[top['number']]]
            if st == 'la':
                leaves = [(c, []) for c in la_sections([c for c, _ in leaves])]
            if st in RUN_ON:
                chains = {c['id']: chain for c, chain in leaves}
                leaves = [(c, chains.get(c['id'].split('+')[0], [])) for c in run_on(st, [c for c, _ in leaves])]
            in_sched, last = False, 0
            for c, chain in leaves:
                v = num_of(c)
                if st == 'il' and v:
                    # the schedule starts where a node names it, or (Article XIV) where numbering restarts or passes § 4
                    d = re.match(r'\d+', v)
                    iv = int(d[0]) if d else 0
                    if not in_sched and (il_sched_signal([c] + chain) or (a == 'XIV' and iv and (iv > 4 or iv <= last))):
                        in_sched = True
                    last = iv or last
                    if in_sched:
                        key = f'SCH-{v}'
                        if key in seen:
                            continue
                        seen.add(key)
                        sec = cons_leaf(st, cfg, c, key, f'Transition Schedule, § {v}.')
                        out.append((key, sec))
                        sched_kids.append([key, sec['h'], sec.get('st', ''), 0])
                        continue
                if not v or (a, v) in seen:
                    continue
                seen.add((a, v))
                key = f'{a}-{v}'
                if mode == 'nh':
                    lab = f'Pt. {a}, Art. {v}.'
                elif mode == 'vt':
                    lab = f'Ch. {a}, Art. {v}.' if c['level'] == 'article' else f'Ch. {a}, § {v}.'
                else:
                    lab = f'Art. {a}, § {v.upper() if st == "la" else v}.'
                sec = cons_leaf(st, cfg, c, key, lab)
                out.append((key, sec))
                kids.append([key, sec['h'], sec.get('st', ''), 0])
        else:       # nj: article -> [section ->] paragraph
            def walk_nj(n, s):
                for c in tree.kids.get(n['id'], []):
                    v = num_of(c)
                    if tree.kids.get(c['id']):
                        walk_nj(c, sec_roman_to_int(c['number'].upper()) if c['number'] else None)
                    elif leaf_ok(c):
                        if s and c['level'] == 'paragraph':
                            key, lab = f'{a}-{s}.{v}', f'Art. {a}, § {s}, ¶ {v}.'
                        elif c['level'] == 'paragraph':
                            key, lab = f'{a}-{v}', f'Art. {a}, ¶ {v}.'
                        else:
                            key, lab = f'{a}-{sec_roman_to_int(c["number"].upper())}', f'Art. {a}, § {sec_roman_to_int(c["number"].upper())}.'
                        if key in seen:
                            continue
                        seen.add(key)
                        sec = cons_leaf(st, cfg, c, key, lab)
                        out.append((key, sec))
                        kids.append([key, sec['h'], sec.get('st', ''), 0])
            walk_nj(top, None)
        if kids:
            kind = 'part' if mode == 'nh' else 'chapter' if mode == 'vt' else 'article'
            tree_out.append([kind, a, tcase(or_case, clean_head(top['heading'])), kids])
    if sched_kids:
        tree_out.append(['schedule', '', 'Transition Schedule', sched_kids])
        print(f'{st}: Transition Schedule {", ".join(k[0][4:] for k in sched_kids)} (check against the official copy: §§ 1-10)', flush=True)
    if not out:
        return None
    for _, s in out:
        s.pop('_nh', None)
    tk = st + 'cons'
    write_jur(tk, tree_out, out)
    return tk, tree_out, out


def build(st):
    from build_state_codes import U, write_jur, or_case
    global _OC
    _OC = or_case
    cfg = CFG[st]
    db = None if st == 'az' else sqlite3.connect(str(DATA / f'us-{st}.sqlite'))
    finds = []
    if st == 'ri':
        import rhode_island_adapter as ri
        meta = (cfg['body'], ri.HOME, 'General Laws pages saved December 14–16, 2026')
        (titles, chmap, total, stats), finds = ri.build(U, write_jur, db, cfg)
    elif st == 'ks':
        import kansas_adapter as ks
        meta = (cfg['body'], ks.HOME, 'Includes 2026 session laws. Revisor pages saved December 14–15, 2026')
        (titles, chmap, total, stats), finds = ks.build(U, write_jur, or_case)
    else:
        if st == 'nj':
            from newjersey_adapter import load
            tree, meta = load(db, cfg['code'])
        elif st == 'az':     # AZLex: azleg.gov's own pages, read Oct-Nov 2026 (azlex_adapter.py, Dec 18)
            import azlex_adapter
            tree, links, azsum = azlex_adapter.tree()
            cfg = dict(cfg, nojoin=True)     # one paragraph per line already
            _AZ_LINKS.clear()
            _AZ_LINKS.update(links)
            meta = (cfg['body'], 'https://www.azleg.gov/arstitle/', '')
        else:
            tree = Tree(db, cfg['code'])
            meta = db.execute('select source,source_url,current_to from codes where code_id=?', (cfg['code'],)).fetchone()
        if st == 'ma':
            import massachusetts_adapter as ma
            ma.reconcile(tree, db)
        if st == 'id':
            idaho_chapter_28(tree)
            idaho_reference(tree)
        if st in ('hi', 'mt'):
            from statute_supplements import hawaii, montana
            (hawaii if st == 'hi' else montana)(tree)
        titles, chmap, total, stats = build_statutes(st, cfg, tree, or_case, U, write_jur, finds)
        if st == 'ma':
            ma.source_links(tree, titles, chmap, finds)
        del tree
        if st == 'la':
            from louisiana_adapter import add_codes
            total += add_codes(db, titles, finds, U, write_jur)
    state_name = cfg['name'].replace(' and Constitution', '')
    cons = None if cfg['skipcons'] else build_cons(st, cfg, db, or_case, U, write_jur)
    cmeta = db.execute("select source_url,current_to from codes where kind='constitution'").fetchone() if db else None
    nc = 0
    if cons:
        tk, tr, secs = cons
        nm = {'ak': 'Alaska', 'al': 'Alabama', 'de': 'Delaware', 'hi': 'the State of Hawaii', 'id': 'Idaho', 'in': 'the State of Indiana', 'ks': 'Kansas', 'la': 'Louisiana',
              'md': 'Maryland', 'mt': 'the State of Montana', 'nh': 'New Hampshire', 'nj': 'New Jersey', 'nm': 'New Mexico', 'nd': 'North Dakota', 'oh': 'Ohio',
              'ok': 'Oklahoma', 'ri': 'Rhode Island', 'sc': 'South Carolina', 'sd': 'South Dakota', 'vt': 'the State of Vermont', 'wv': 'West Virginia', 'il': 'Illinois'}[st]
        h = 'Constitution of ' + nm
        ent = {'t': tk, 'num': 'Const.', 'h': h, 'n': len(secs), 'live': sum(1 for _, s in secs if not s.get('st'))}
        if cfg['codes']:
            ent['cite'] = cfg['cons']
        titles.insert(0, ent)
        nc = len(secs)
        U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', {'t': tk, 'h': h, 'pos': True, 'tree': tr}, tk)
    print(f'{st}: {total} sections in {len(titles) - (1 if cons else 0)} titles, {nc} constitution sections; skipped {dict(stats)}', flush=True)
    home = meta[1]
    law = meta[2]
    if cmeta and cmeta[1] and cmeta[1] != law:
        law += '; constitution: ' + cmeta[1].split(' (cloud')[0]
    law = re.sub(r'\s+', ' ', law)
    src = (f'{cfg["body"]}. Statutory text and history lines from the official source' + (' and the constitution from its official copy' if cons else '') +
           ', as collected in the Tocqueville Project dataset (CC BY 4.0; huggingface.co/datasets/tocqueville-civic-library/tocqueville). '
           'No case annotations or publisher commentary.' + (' Sections the source prints without a heading show the first words of their text (marked in the outline).' if any(t.get('nohead') for t in titles) else ''))
    jur = {'name': cfg['name'], 'short': cfg['short'], 'cite': cfg['cite'], 'ex': cfg['ex'], 'const': cfg['cons'], 'through': '', 'law': law, 'src': src, 'home': home,
           'chmap': chmap, 'titles': titles}
    if cfg['tl'] != 'Title':
        jur['tl'] = cfg['tl']
    if cfg['codes']:
        jur['codes'] = 1
    if cfg['carab']:
        jur['carab'] = 1
    if cfg['ckind'] != 'std':
        jur['cmode'] = cfg['ckind']
    if cons and any(k.startswith('SCH-') for k, _ in cons[2]):
        jur['sch'] = 'Transition Schedule'      # label and cite of "SCH-<n>" keys (app-code.js consX)
    if st in ('hi', 'mt'):
        supplement = ('§§ 291C-106, 291C-130.5, 342H-11 and 461-10.5' if st == 'hi' else
                      '§§ 30-2A-404, 30-4A-404, 30-9A-404 and 35-31-101 through 35-31-110')
        jur['law'] = law + '. Additional sections saved December 14–15, 2026.'
        jur['src'] = (f'{cfg["body"]}. {supplement} from the December archive. Remaining statutory text and '
                      'constitution via the Tocqueville Project (CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
        if st == 'mt':
            jur['textOnly'] = 1
            finds.append(['Montana Plan Act', 'mt35', '35-31-101', 1])
    if st == 'az':
        jur['law'] = f'2026 compilation, read from azleg.gov {_md(azsum["read_from"])} to {_md(azsum["read_to"])}, 2026'
        jur['src'] = ('Arizona Legislature (azleg.gov), via AZLex (github.com/justinrainbow/azlex-data, CC0). Not the official edition: '
                      'check the Legislature’s page, linked on each section.')
    if st == 'ma':
        jur['textOnly'] = 1
        jur['law'] = 'General Laws saved October 14–17, 2026. Compared with the December 14–17 legislative pages.'
        jur['src'] = ('Massachusetts Legislature, unofficial General Laws. Check session laws from May 31, 2026 onward '
                      'and the printed edition for authoritative text. Some numbers have multiple enactments. '
                      'October outline and text via the Tocqueville Project '
                      '(CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
    if st == 'la':
        jur['name'] = 'Louisiana Revised Statutes, Codes and Constitution'
        jur['textOnly'] = 1
        jur['law'] = 'Article codes saved December 14–17, 2026. ' + law
        jur['src'] = ('Louisiana Legislature. Five article codes from the legislative pages. Civil Procedure art. 1067 '
                      'and Criminal Procedure art. 1021 returned blank pages. Check the source for effective dates '
                      'and notes. Outlines, Revised Statutes and constitution via the Tocqueville Project '
                      '(CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
    if st == 'vt':
        jur['textOnly'] = 1
        jur['law'] = ('2026 session, including appendices. Labeled earlier entries from the 2025 session. '
                      'Constitution through March 31, 2021.')
        jur['src'] = ('Vermont General Assembly, unofficial Vermont Statutes Online. Numbered titles and appendices saved '
                      'December 14–16, 2026. Consult the Legislature for effective dates and notes. '
                      'Some entries show opening words. Prior headings, earlier entries and constitution '
                      'via the Tocqueville Project (CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
        finds.append(['Vermont Libraries Day', 'vt1', '379', 1])
    if st == 'ks':
        jur['textOnly'] = 1
        jur['law'] = meta[2] + '. Constitution saved October 26, 2026.'
        jur['src'] = ('Kansas Office of Revisor of Statutes. Consult the printed volumes and cumulative supplement '
                      'for authenticated text. Graphics and annotations are excluded. Constitution and the earlier '
                      '21-2701 transfer record via the Tocqueville Project (CC BY 4.0, '
                      'huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
    sec = {'al': 'https://alison.legislature.state.al.us/code-of-alabama?section={k}', 'ak': 'https://www.akleg.gov/basis/statutes.asp#{k}',
           'oh': 'https://codes.ohio.gov/ohio-revised-code/section-{k}', 'sd': 'https://sdlegislature.gov/Statutes/{k}', 'wv': 'https://code.wvlegislature.gov/{k}/'}.get(st)
    if sec:
        jur['sec'] = sec
    if st == 'ri':
        jur['textOnly'] = 1
        jur['law'] = meta[2] + '. Constitution saved October 26, 2026.'
        jur['src'] = ('Rhode Island General Assembly, General Laws. Some sections have future or contingent '
                      'effective dates. Check the source for applicability and accompanying notes. '
                      'Constitution and labeled October 14, 2026 copies via the Tocqueville Project '
                      '(CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
    if st == 'id':
        finds.append(['Portable Benefit Plan Act', 'id44', '44-2801', 1])
        jur['law'] = 'Chapter PDFs saved October 17, 2026. Title 44, chapter 28 saved December 16, 2026. Constitution saved October 26, 2026.'
        jur['src'] = ('Idaho Legislature. Title 44, chapter 28 comes directly from the legislative section pages. '
                      'Remaining statute text, history and constitution via the Tocqueville Project '
                      '(CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
    if st == 'nj':
        jur['textOnly'] = 1  # Includes temporary acts and historical texts, with no blanket claim of force.
        jur['law'] = meta[2] + '. Constitution saved October 26, 2026.'
        jur['src'] = ('New Jersey Legislature, General and Permanent Statutes, including Appendix A. '
                      'Bracketed numbers identify differences between printed captions and indexing. '
                      'Constitution and two historical Title 39 entries via the Tocqueville Project '
                      '(CC BY 4.0, huggingface.co/datasets/tocqueville-civic-library/tocqueville).')
        jur['cp'] = ['I', 'III', 'IX', 'X', 'XI']
    return jur, finds


_AZ_LINKS = {}


def _md(day):
    import datetime
    d = datetime.date.fromisoformat(day)
    return f'{d:%B} {d.day}'


def tocq(st):
    return build(st)
