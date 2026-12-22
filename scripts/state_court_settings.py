"""Settings for the state high courts beyond the first nine (used by build_state_cases.py; PLANS/state-courts-all.md).

COURTS holds one entry per court, with the fields STATES in build_state_cases.py documents, and these:
  cl_court   may list two CourtListener courts that are one court over time (Kentucky before and since 1976)
  cbb        the constitution's Bluebook abbreviation where bb names a court ("Tex. Crim. App.", but "Tex. Const.")
  base       the state whose constitution and code pages apply, where the key isn't the state's own ("txcr" -> "tx")
  hyphen     a public-domain citation written with hyphens ("2013-NMSC-009")
  alias      CourtListener's reporter spelling -> the usual one
  bench      'Judge' where the court's members are judges, or ('Judge', date) for a court that changed to "Justice" on that date
  named      further named references to the state's constitution (regular expressions)
  nocon      no state constitution of its own (District of Columbia)
  anycourt   the court's own reporters look like a lower court's ("Tex. Crim. App."), so the misfiled-record check is off
Constitution years are the years each was adopted by its convention or voters, as courts name them.
PROV: provision forms for constitutions that aren't cited by article and section.
"""
import re

COURTS = {
    'al': dict(name='Alabama', court='Supreme Court of Alabama', bb='Ala.', cl_court='ala', rep=['Ala.'],
               years=['1819', '1861', '1865', '1868', '1875', '1901', '2022'], current='2022'),
    'ak': dict(name='Alaska', court='Alaska Supreme Court', bb='Alaska', cl_court='alaska', rep=[], years=['1956'], current='1956'),
    'az': dict(name='Arizona', court='Arizona Supreme Court', bb='Ariz.', cl_court='ariz', rep=['Ariz.'], years=['1910'], current='1910'),
    'ar': dict(name='Arkansas', court='Supreme Court of Arkansas', bb='Ark.', cl_court='ark', rep=['Ark.'], pd='Ark.',
               years=['1836', '1861', '1864', '1868', '1874'], current='1874'),
    'ca': dict(name='California', court='Supreme Court of California', bb='Cal.', cl_court='cal',
               rep=['Cal.', 'Cal. 2d', 'Cal. 3d', 'Cal. 4th', 'Cal. 5th'], years=['1849', '1879'], current='1879'),
    'co': dict(name='Colorado', court='Supreme Court of Colorado', bb='Colo.', cl_court='colo', rep=['Colo.'], pd='CO', years=['1876'], current='1876'),
    'ct': dict(name='Connecticut', court='Supreme Court of Connecticut', bb='Conn.', cl_court='conn', rep=['Conn.'], years=['1818', '1965'], current='1965'),
    'fl': dict(name='Florida', court='Supreme Court of Florida', bb='Fla.', cl_court='fla', rep=['Fla.'],
               years=['1838', '1861', '1865', '1868', '1885', '1968'], current='1968', named=[r"\bFlorida Declaration of Rights\b"]),
    'hi': dict(name='Hawaii', court="Supreme Court of Hawai‘i", bb='Haw.', cl_court='haw', rep=['Haw.'],
               years=['1840', '1852', '1864', '1887', '1894', '1950'], current='1950',
               named=[r"\bHawai[‘'’ʻ`]i (?:State )?[Cc]onstitution\b", r"\b[Cc]onstitution of the State of Hawai[‘'’ʻ`]i"]),
    'id': dict(name='Idaho', court='Idaho Supreme Court', bb='Idaho', cl_court='idaho', rep=['Idaho'], years=['1889'], current='1889'),
    'in': dict(name='Indiana', court='Indiana Supreme Court', bb='Ind.', cl_court='ind', rep=['Ind.'], years=['1816', '1851'], current='1851'),
    'ia': dict(name='Iowa', court='Supreme Court of Iowa', bb='Iowa', cl_court='iowa', rep=['Iowa'], years=['1846', '1857'], current='1857'),
    'ks': dict(name='Kansas', court='Kansas Supreme Court', bb='Kan.', cl_court='kan', rep=['Kan.'], years=['1859'], current='1859',
               named=[r"\bKansas Bill of Rights\b"]),
    'ky': dict(name='Kentucky', court='Supreme Court of Kentucky', bb='Ky.', cl_court=['ky', 'kyctapphigh'], rep=['Ky.'],
               years=['1792', '1799', '1850', '1891'], current='1891', polity='Commonwealth', bench=('Judge', '1976-01-01')),
    'la': dict(name='Louisiana', court='Supreme Court of Louisiana', bb='La.', cl_court='la', rep=['La.', 'La. Ann.'],
               years=['1812', '1845', '1852', '1861', '1864', '1868', '1879', '1898', '1913', '1921', '1974'], current='1974'),
    'me': dict(name='Maine', court='Supreme Judicial Court of Maine', bb='Me.', cl_court='me', rep=['Me.'], pd='ME', years=['1819', '1820'], current='1819'),
    'md': dict(name='Maryland', court='Supreme Court of Maryland', bb='Md.', cl_court='md', rep=['Md.'],
               years=['1776', '1851', '1864', '1867'], current='1867', bench=('Judge', '2022-12-14'),
               named=[r"\bMaryland Declaration of Rights\b", r"\bMd\. Decl\. of R(?:igh)?ts\b"]),
    'mi': dict(name='Michigan', court='Michigan Supreme Court', bb='Mich.', cl_court='mich', rep=['Mich.'],
               years=['1835', '1850', '1908', '1963'], current='1963', named=[r"\bConst,? (?:1835|1850|1908|1963)\b"]),
    'mn': dict(name='Minnesota', court='Minnesota Supreme Court', bb='Minn.', cl_court='minn', rep=['Minn.'], years=['1857', '1974'], current='1974'),
    'ms': dict(name='Mississippi', court='Supreme Court of Mississippi', bb='Miss.', cl_court='miss', rep=['Miss.'],
               years=['1817', '1832', '1861', '1869', '1890'], current='1890'),
    'mo': dict(name='Missouri', court='Supreme Court of Missouri', bb='Mo.', cl_court='mo', rep=['Mo.'], years=['1820', '1865', '1875', '1945'], current='1945'),
    'mt': dict(name='Montana', court='Montana Supreme Court', bb='Mont.', cl_court='mont', rep=['Mont.'], pd='MT', years=['1889', '1972'], current='1972'),
    'ne': dict(name='Nebraska', court='Nebraska Supreme Court', bb='Neb.', cl_court='neb', rep=['Neb.'], years=['1866', '1875'], current='1875'),
    'nv': dict(name='Nevada', court='Supreme Court of Nevada', bb='Nev.', cl_court='nev', rep=['Nev.'], years=['1864'], current='1864'),
    'nm': dict(name='New Mexico', court='New Mexico Supreme Court', bb='N.M.', cl_court='nm', rep=['N.M.'], hyphen='NMSC', years=['1911'], current='1911'),
    'ny': dict(name='New York', court='New York Court of Appeals', bb='N.Y.', cl_court='ny', rep=['N.Y.', 'N.Y.2d', 'N.Y.3d'],
               years=['1777', '1821', '1846', '1894', '1938'], current='1938', bench='Judge'),
    'nc': dict(name='North Carolina', court='Supreme Court of North Carolina', bb='N.C.', cl_court='nc', rep=['N.C.'],
               years=['1776', '1868', '1970', '1971'], current='1971'),
    'nd': dict(name='North Dakota', court='North Dakota Supreme Court', bb='N.D.', cl_court='nd', rep=['N.D.'], pd='ND', years=['1889'], current='1889'),
    'oh': dict(name='Ohio', court='Supreme Court of Ohio', bb='Ohio', cl_court='ohio', rep=['Ohio St. 3d', 'Ohio St. 2d', 'Ohio St.', 'Ohio'], hyphen='Ohio',
               alias={'Ohio St. (N.S.)': 'Ohio St.'}, years=['1802', '1851'], current='1851'),
    'ok': dict(name='Oklahoma', court='Oklahoma Supreme Court', bb='Okla.', cl_court='okla', rep=['Okla.'], pd='OK', years=['1907'], current='1907'),
    'okcr': dict(name='Oklahoma', court='Oklahoma Court of Criminal Appeals', bb='Okla. Crim. App.', cbb='Okla.', base='ok', cl_court='oklacrimapp',
                 rep=['Okla. Crim.'], pd='OK CR', years=['1907'], current='1907', bench='Judge', anycourt=True),
    'or': dict(name='Oregon', court='Oregon Supreme Court', bb='Or.', cl_court='or', rep=['Or.'], years=['1857'], current='1857'),
    'pa': dict(name='Pennsylvania', court='Supreme Court of Pennsylvania', bb='Pa.', cl_court='pa', rep=['Pa.'],
               years=['1776', '1790', '1838', '1874', '1968'], current='1968', polity='Commonwealth'),
    'ri': dict(name='Rhode Island', court='Supreme Court of Rhode Island', bb='R.I.', cl_court='ri', rep=['R.I.'], years=['1842', '1843', '1986'], current='1986'),
    'sd': dict(name='South Dakota', court='South Dakota Supreme Court', bb='S.D.', cl_court='sd', rep=['S.D.'], pd='S.D.', years=['1889'], current='1889'),
    'tn': dict(name='Tennessee', court='Tennessee Supreme Court', bb='Tenn.', cl_court='tenn', rep=['Tenn.'], years=['1796', '1834', '1835', '1870'], current='1870'),
    'tx': dict(name='Texas', court='Supreme Court of Texas', bb='Tex.', cl_court='tex', rep=['Tex.'],
               years=['1836', '1845', '1861', '1866', '1869', '1876'], current='1876'),
    'txcr': dict(name='Texas', court='Texas Court of Criminal Appeals', bb='Tex. Crim. App.', cbb='Tex.', base='tx', cl_court='texcrimapp',
                 rep=['Tex. Crim.'], years=['1836', '1845', '1861', '1866', '1869', '1876'], current='1876', bench='Judge', anycourt=True),
    'ut': dict(name='Utah', court='Utah Supreme Court', bb='Utah', cl_court='utah', rep=['Utah', 'Utah 2d'], pd='UT', years=['1895'], current='1895'),
    'wa': dict(name='Washington', court='Washington Supreme Court', bb='Wash.', cl_court='wash', rep=['Wash.', 'Wash. 2d'], years=['1889'], current='1889',
               named=[r"(?<!U\.S\. )(?<!U\. S\. )(?<!United States )(?<!Federal )\bConst\. art\."]),
    'wv': dict(name='West Virginia', court='Supreme Court of Appeals of West Virginia', bb='W. Va.', cl_court='wva', rep=['W. Va.'],
               years=['1863', '1872'], current='1872'),
    'wi': dict(name='Wisconsin', court='Wisconsin Supreme Court', bb='Wis.', cl_court='wis', rep=['Wis.', 'Wis. 2d'], pd='WI', years=['1848'], current='1848'),
    'wy': dict(name='Wyoming', court='Wyoming Supreme Court', bb='Wyo.', cl_court='wyo', rep=['Wyo.'], pd='WY', years=['1889'], current='1889'),
    'dc': dict(name='District of Columbia', court='District of Columbia Court of Appeals', bb='D.C.', cl_court='dc', rep=[], years=[], nocon=True,
               bench='Judge', anycourt=True),
}

ART = r"(?:[Aa]rt(?:icle|s?\.)?|ART(?:ICLE|\.)?)"
SEC = r"(?:§§?|[Ss]ec(?:tions?|s?\.)?|SEC(?:TION|\.)?)"
UNITS = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth'.split()
CARD = 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
WORDN = {**{w: i + 1 for i, w in enumerate(UNITS)}, **{w: i + 1 for i, w in enumerate(CARD)}, 'twenty': 20, 'twentieth': 20, 'thirty': 30, 'thirtieth': 30,
         **{f'{t}-{w}': n + i + 1 for t, n in (('twenty', 20), ('thirty', 30)) for ws in (UNITS, CARD) for i, w in enumerate(ws[:9])}}
_W = '|'.join(sorted(WORDN, key=len, reverse=True))
# "section 11 of the constitution" right after "article I," is an article-and-section cite: left to the general search
_AFTER_ART = re.compile(r"\b[Aa]rt(?:icle|\.)? ?(?:[IVXL]+|\d+),? ?(?:of |, )?$")


def _bare(m):
    return None if _AFTER_ART.search(m.string[max(0, m.start() - 24):m.start()]) else f'§ {m.group(1).upper()}'


def _sections_only(bb, name, pol='State'):
    """Constitutions whose sections run in one series, cited by section alone: "Ky. Const. § 2", "Section 14 of our Constitution"."""
    n = r"(\d{1,3}(?:\.\d{1,2}(?!\d))?(?:[A-Za-z](?![A-Za-z]))?)(?![\d-])"
    return [
        (re.compile(rf"\b(?:{re.escape(bb)}|{re.escape(bb.upper())}) ?(?:Const|CONST)\.?,? ?{SEC} ?{n}"), _bare),
        (re.compile(rf"(?<![\w§]){SEC} ?{n}(?: ?\(\w{{1,3}}\))*,? (?:of|in) (?:the |our |this |said )?(?:{name} |{pol} |state |present |new |old )?[Cc]onstitution\b(?!al)(?! of the United)(?! of the U\.)"), _bare),
        (re.compile(rf"\b{name}(?:'s)? [Cc]onstitution,? {SEC} ?{n}"), _bare),
        (re.compile(rf"(?<![\w§]){SEC} ?{n},? {re.escape(bb)} ?Const"), _bare),
    ]


_ME_PT = {'first': '1', 'second': '2', 'third': '3', 'i': '1', 'ii': '2', 'iii': '3'}
_ROM = r"([IVX]{1,6}|\d{1,2})"


def _me(m):
    a, p, s = m.group(1), m.group(2).lower(), m.group(3)
    return f"art. {a}, pt. {_ME_PT.get(p, p)}, § {s}"


PROV = {
    'al': _sections_only('Ala.', 'Alabama'),
    'ky': _sections_only('Ky.', 'Kentucky'),
    'ms': _sections_only('Miss.', 'Mississippi'),
    'nd': _sections_only('N.D.', 'North Dakota'),
    'ct': [   # "article first, § 8"; "article seventeen of the amendments to the constitution of Connecticut"
        (re.compile(rf"\b{ART} ({_W}),? {SEC} ?(\d{{1,2}}[a-z]?)\b"), lambda m: f"{WORDN[m.group(1)]}.{m.group(2)}"),
        (re.compile(rf"\b{ART} (?:({_W})|([IVXL]+)),? of the (?:[Aa]rticles of )?[Aa]mendments,? (?:to|of) (?:the |our )(?:Connecticut |[Ss]tate )?[Cc]onstitution(?! of the United)"),
         lambda m: f"amend. art. {_rom(WORDN[m.group(1)]) if m.group(1) else m.group(2)}"),
    ],
    'md': [   # the Declaration of Rights is numbered by article alone
        (re.compile(rf"\b{ART} ?(\d{{1,2}}) of (?:the |our )?(?:Maryland |Md\. |State )?(?:Declaration of Rights|Decl\. of R(?:igh)?ts\.?)"), lambda m: f"Decl. of Rts. art. {m.group(1)}"),
        (re.compile(rf"\b(?:Declaration of Rights|Decl\. of R(?:igh)?ts\.?),? {ART} ?(\d{{1,2}})\b"), lambda m: f"Decl. of Rts. art. {m.group(1)}"),
    ],
    'ks': [
        (re.compile(rf"(?<![\w§]){SEC} ?(\d{{1,2}}) of (?:the |our )?(?:Kansas (?:[Cc]onstitution )?|[Ss]tate |[Cc]onstitution(?:al)? )?Bill of Rights"), lambda m: f"Bill of Rts. § {m.group(1)}"),
        (re.compile(rf"\bBill of Rights,? {SEC} ?(\d{{1,2}})\b"), lambda m: f"Bill of Rts. § {m.group(1)}"),
    ],
    'me': [
        (re.compile(rf"\b{ART} ?{_ROM},? (?:pt\.|[Pp]art) ?([Ff]irst|[Ss]econd|[Tt]hird|I{{1,3}}|[123]),? {SEC} ?(\d{{1,2}}(?:-[A-Z])?)\b"), _me),
    ],
    'ar': [   # amendments with their own sections; the federal ones stop at 27
        (re.compile(rf"\b(?:Ark\. ?Const\.,? )?(?:[Aa]mend(?:ment|\.)|AMEND\.) ?(?:No\. ?)?(2[89]|[3-9]\d|1[01]\d)(?:,? {SEC} ?(\d{{1,2}}))?(?=\W)"),
         lambda m: f"amend. {m.group(1)}" + (f", § {m.group(2)}" if m.group(2) else '')),
    ],
    'fl': [   # the 1885 constitution's Declaration of Rights, cited by section alone
        (re.compile(rf"(?<![\w§]){SEC} ?(\d{{1,2}}),? (?:of )?(?:the |our )?(?:Florida )?Declaration of Rights"), lambda m: f"Decl. of Rts. § {m.group(1)}"),
    ],
}
PROV['okcr'] = PROV['txcr'] = []


def _rom(n):
    r = ''
    for v, s in ((10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while n >= v:
            r, n = r + s, n - v
    return r
