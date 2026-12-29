"""State constitutions in the state code reader (#/code/<st>cons): the decisions of the state's high court that cite each
section, with the sentence that cites it. Texas and Oklahoma: both high courts.

    python scripts/build_state_const_cites.py --keys          # section keys of the constitutions, from the reader's own
                                                              # outlines (R2) -> data/state-const/reader-keys.json; rerun after
                                                              # a constitution is rebuilt
    python scripts/build_state_const_cites.py --since         # the year each section took its present number, from the history
                                                              # notes in the reader's texts -> data/state-const/key-since.json
    python scripts/build_state_const_cites.py --fetch [ST..]  # opinions of the decisions that name a provision ("ik" in
                                                              # site-data/state-court-index/) from the site's R2 mirror into
                                                              # data/raw/statecourts/shards/ (skips files already there, so it
                                                              # does nothing on the PC that built them)
    python scripts/build_state_const_cites.py --build [ST..]  # -> site-data/state-const/<st>/<key>.js (R2) and
                                                              # docs/data/state-const/index.js
    python scripts/build_state_const_cites.py --sample ST N   # N random rows to check by hand
    python scripts/build_state_const_cites.py --drift [ST..]  # finds missing CUTS: per article and period, how well the citing
                                                              # passages match the section's present words

Run --build after build_state_cases.py --index. Which constitution an opinion means matters more than finding every
citation: a section number from an earlier constitution, or from before an article was rewritten, names a different
provision. So a citation counts only if the opinion names the current constitution's year, or was decided at least GRACE
years after that constitution (or the present numbering of that article or section, CUTS and key-since.json) took effect and names no older one.
Citations of other states' constitutions and of the U.S. Constitution are left out, as are sections the reader lacks.
"""
import argparse, collections, concurrent.futures, glob, gzip, json, os, random, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_cases as sc  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IX_DIR = os.path.join(ROOT, 'site-data', 'state-court-index')
OUT_DIR = os.path.join(ROOT, 'site-data', 'state-const')     # served from R2
INDEX = os.path.join(ROOT, 'docs', 'data', 'state-const', 'index.js')
KEYS = os.path.join(ROOT, 'data', 'state-const', 'reader-keys.json')
SINCE = os.path.join(ROOT, 'data', 'state-const', 'key-since.json')
SHARDS = os.path.join(ROOT, 'data', 'raw', 'statecourts', 'shards')
UA = {'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'}
R2_OPS = 'https://opinions.lexconstitutio.com/state/op/'
R2_CODE = 'https://statutes.lexconstitutio.com/usc/data/'
R2_TEXT = 'https://statutes.lexconstitutio.com/usc/text/'

GRACE = 3
# in force from; the constitutions of 1780, 1784 and 1793 predate nearly every opinion here
FROM = {'il': '1971-07-01', 'ma': '1780-10-25', 'nh': '1784-06-02', 'vt': '1793-07-09', 'nj': '1948-01-01',
        'va': '1971-07-01', 'ga': '1983-07-01', 'sc': '1896-01-01', 'de': '1897-06-10',
        'al': '1901-11-28', 'ak': '1959-01-03', 'az': '1912-02-14', 'ar': '1874-10-30', 'ca': '1880-01-01', 'co': '1876-08-01',
        'ct': '1965-12-30', 'fl': '1969-01-07', 'hi': '1979-01-01', 'id': '1890-07-03', 'in': '1851-11-01', 'ia': '1857-09-03',
        'ks': '1861-01-29', 'ky': '1891-09-28', 'la': '1975-01-01', 'me': '1820-03-15', 'md': '1867-10-05', 'mi': '1964-01-01',
        'mn': '1974-11-05', 'ms': '1890-11-01', 'mo': '1945-03-30', 'mt': '1973-07-01', 'ne': '1875-11-01', 'nv': '1864-10-31',
        'nm': '1912-01-06', 'ny': '1939-01-01', 'nc': '1971-07-01', 'nd': '1982-01-01', 'oh': '1851-09-01', 'ok': '1907-11-16',
        'or': '1859-02-14', 'pa': '1968-07-01', 'ri': '1987-01-20', 'sd': '1889-11-02', 'tn': '1870-05-05', 'tx': '1876-04-18',
        'ut': '1896-01-04', 'wa': '1889-11-11', 'wv': '1872-08-22', 'wi': '1848-05-29', 'wy': '1890-07-10'}
# Hawaii's 1950 constitution was renumbered after the 1978 convention, and North Dakota's 1889 one in 1981 (until then its sections
# ran in one series): both dates above are the renumbering's.
# other years the same constitution goes by
SAME = {'al': {'1901'}, 'me': {'1820'}, 'nc': {'1970'}, 'ri': {'1987'}}
# Articles rewritten or renumbered since: the year the present numbering took effect. South Carolina: the editor's notes the
# legislature prints ("former § 17 of Article I as it existed prior to the 1971 revision"), and article V's sections from 7 on
# moved again when the Court of Appeals was added in 1985. Vermont: the 1974 judicial article renumbered chapter II.
# Delaware: article IV as rewritten in 1951, when the separate Supreme Court was created.
CUTS = {'sc': {'I': 1971, 'II': 1971, 'IV': 1973, 'V': 1973, 'VI': 1973, 'VIII': 1973, 'IX': 1971, 'X': 1977, 'XI': 1973,
               'XII': 1971, 'XV': 1971},
        'vt': {'II': 1974}, 'de': {'IV': 1951},
        # judicial articles rewritten whole, and other articles replaced (checked with --drift)
        'al': {'VI': 1973}, 'az': {'VI': 1960}, 'fl': {'V': 1973}, 'in': {'VII': 1972}, 'mo': {'V': 1979},
        'ny': {'VI': 1962, 'IX': 1964}, 'nd': {'IV': 1986, 'V': 1997}, 'oh': {'IV': 1968, 'XI': 1967}, 'ok': {'III': 1978, 'VII': 1969},
        'sd': {'V': 1975, 'IV': 1975, 'IX': 1975}, 'wv': {'VIII': 1974}, 'wi': {'VII': 1978},
        'ks': {'I': 1973, 'II': 1975, 'III': 1973, 'VI': 1967, 'X': 1973},
        'ut': {'VIII': 1985, 'VI': 1973, 'VII': 1981, 'X': 1987, 'XI': 2001, 'XIII': 2003},
        'co': {'VI': 1965},
        'ca': {'I': 1974, 'II': 1976, 'III': 1972, 'IV': 1966, 'V': 1966, 'VI': 1966, 'VII': 1976, 'X': 1976, 'XI': 1970, 'XII': 1974,
               'XIII': 1975, 'XIV': 1976, 'XV': 1976, 'XVIII': 1970, 'XIX': 1976, 'XXI': 1980}}
KEY_CUTS = {'sc': {f'V-{n}': 1986 for n in range(7, 28)},
            'md': {'DR-23': 1978, 'DR-24': 1978},      # the due process article was 23 until then
            'oh': {f'II-{n}': 1973 for n in (3, 4, 6, 7, 8, 9, 11, 14, 15, 16)},      # the one-subject rule moved from § 16 to § 15
            'ne': {f'VII-{n}': 1972 for n in (1, 2, 3, 4, 6, 7, 8, 9)},      # the education article: free instruction was § 6
            'ks': {**{f'XI-{n}': 1933 for n in range(2, 14)}, 'XII-5': 1961}}
# Nebraska's 1920 convention renumbered most articles: a later opinion that names "the Constitution of 1875" there means the old numbers
OLD_IF_DATED = {'ne'}

NAMES = ('Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois Indiana Iowa '
         'Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada '
         'New_Hampshire New_Jersey New_Mexico New_York North_Carolina North_Dakota Ohio Oklahoma Oregon Pennsylvania Rhode_Island '
         'South_Carolina South_Dakota Tennessee Texas Utah Vermont Virginia Washington West_Virginia Wisconsin Wyoming').split()
NAMES = [n.replace('_', ' ') for n in NAMES]
ABBR = ('Ala. Alaska Ariz. Ark. Cal. Calif. Colo. Conn. Del. Fla. Ga. Haw. Idaho Ill. Ind. Iowa Kan. Ky. La. Me. Md. Mass. Mich. Minn. '
        'Miss. Mo. Mont. Neb. Nev. N.H. N.J. N.M. N.Y. N.C. N.D. Ohio Okla. Or. Ore. Pa. R.I. S.C. S.D. Tenn. Tex. Utah Vt. Va. '
        'Wash. W.Va. Wis. Wyo.').split()
FED = r"U\. ?S\.|United States|[Ff]ederal"


def alt(words):
    return '|'.join(r'\.? ?'.join(re.escape(x) for x in w.rstrip('.').split('.')) + r'\.?' for w in sorted(words, key=len, reverse=True))


_FOR = {}


def foreign_rx(st):
    """A constitution other than the state's own: "N.C. Const.", "West Virginia Constitution", "Constitution of the United States"."""
    if st not in _FOR:
        c = sc.STATES[st]
        nm = '|'.join(re.escape(n) for n in sorted(NAMES, key=len, reverse=True) if n != c['name'])
        ab = alt([a for a in ABBR if a != c['bb'].replace(' ', '') and a not in {'ca': ('Calif.',), 'or': ('Ore.',)}.get(st, ())])
        _FOR[st] = re.compile(rf"\b(?:{nm}|{ab}|{FED})(?:'s|’s)? ?(?:[Cc]onst(?:itution(?:al)?)?\b|CONST(?:ITUTION)?\b|Bill of Rights|Declaration of Rights)"
                               rf"|\b[Cc]onstitution of (?:the )?(?:State of |Commonwealth of )?(?:{nm}|\w{{1,3}}nited S\w+|U\. ?S\.)")
    return _FOR[st]


def own_rx(st):
    return RX_OWN_MORE.get(st) or sc.RX_STCONST[st]


RX_OWN_MORE = {st: re.compile(sc.RX_STCONST[st].pattern + rf'|\b{w}\. ?Const\b\.?', sc.RX_STCONST[st].flags) for st, w in (('ca', 'Calif'), ('or', 'Ore'))}


ROM = {sc.to_roman(i): i for i in range(1, 60)}


def to_key(st, label):
    """'1.6' / 'pt. 1, art. 12' / 'art. VI, § 2, ¶ 3' (build_state_cases' labels) -> the reader's key."""
    m = re.match(r'^(\d+)\.(\d+(?:\.\d+)?(?:-?[A-Za-z])?)$', label)
    if m:
        if st == 'mt':     # the reader files Montana's sections as the code does: § 17 is 170
            return f'{sc.to_roman(m.group(1))}-{int(m.group(2)) * 10}' if m.group(2).isdigit() else None
        return f'{sc.to_roman(m.group(1))}-{m.group(2)}'
    m = re.match(r'^§ (\d+(?:\.\d+)?[A-Z]?)$', label)
    if m:
        return m.group(1) if st == 'ky' else _series(st).get(m.group(1).lower())
    m = re.match(r'^(Decl|Bill) of Rts\. (?:art\.|§) (\d+)$', label.replace('Decl.', 'Decl'))
    if m:
        return {'md': 'DR-', 'ks': 'BR-'}[st] + m.group(2) if st in ('md', 'ks') else None
    m = re.match(r'^art\. (\w+), pt\. (\d), § (\w+(?:-\w)?)$', label)
    if m:
        return '{}P{}-{}'.format(*m.groups())
    m = re.match(r'^amend\. (\d+)(?:, § (\w+))?$', label)
    if m:
        return f'AM{m.group(1)}' + (f'-{m.group(2)}' if m.group(2) else '')
    m = re.match(r'^pt\. (\w+), art\. (\d+(?:-[a-z])?)$', label)
    if m:
        return f'P1-{m.group(2)}' if st == 'ma' else f'{m.group(1)}-{m.group(2)}'
    m = re.match(r'^pt\. 2, c\. (\d+), § (\d+), art\. (\d+)$', label)
    if m:
        return 'P2C{}S{}-{}'.format(*m.groups())
    m = re.match(r'^amend\. art\. (\d+)$', label)
    if m:
        return f'AM-{m.group(1)}'
    m = re.match(r'^ch\. (I|II), (?:art\.|§) (\d+)$', label)
    if m:
        return f'{m.group(1)}-{m.group(2)}'
    m = re.match(r'^art\. (\w+), (?:§ (\w+), )?¶ (\w+)$', label)
    if m:
        a, s, p = m.groups()
        if st == 'ga':
            return f'{a}-{ROM.get(s, 0)}.{ROM.get(p, 0)}'
        if a == 'II' and not s:      # one section until 1995: "art. II, ¶ 7" is now art. II, § 1, ¶ 7
            s = '1'
        return f'{a}-{s}.{p}' if s else f'{a}-{p}'
    return None


_SER = {}


def _series(st):
    """Alabama and Mississippi number sections in one run through the articles: section -> key."""
    if st not in _SER:
        _SER[st] = {k.split('-', 1)[1].lower(): k for k in load_keys()[st] if '-' in k and not k.startswith('~')} if st in ('al', 'ms') else {}
    return _SER[st]


def find_key(keys, k):
    """The key as the reader spells it ('V-2b', 'X-6-b'); None when the reader has no such section."""
    if not k:
        return None
    norm = lambda s: s.lower().replace('-', '')  # noqa: E731
    return k if k in keys else keys.get('~' + norm(k))


def load_keys():
    with open(KEYS, encoding='utf-8') as f:
        d = json.load(f)
    out = {}
    for st, ks in d.items():
        ks = [k for k in ks if len(k) < 24]
        o = {k: k for k in ks}
        for k in ks:
            o['~' + k.lower().replace('-', '')] = k
        out[st] = o
    return out


# a section number with its suffix: 8.1, 8-A, 2b, 1A
_SFX = r"(\d{1,3}(?:\.\d{1,2}(?!\d))?(?:-[A-Za-z](?![A-Za-z])|[A-Ea-e](?![A-Za-z]))?)"
RX_AS = re.compile(rf"\bart(?:icle|s?\.)? ?([IVX]{{1,5}}|\d{{1,2}})\b,? (?:of the [^,.;]{{0,40}}?,? )?(?:§|sec(?:tion|s?\.)?) ?{_SFX}(?!\d)", re.I)
RX_SA = re.compile(rf"\b(?:sec(?:tion|\.)?|§) ?{_SFX},? (?:of )?art(?:icle|\.)? ?([IVX]{{1,5}}|\d{{1,2}})\b", re.I)
RX_FORMER = re.compile(r"\b(?:former(?:ly)?|then|old|predecessor|now)\b[^.;]{0,40}$", re.I)
RX_CONSTWORD = re.compile(r"\b(?:[Cc]onst(?:itution\b|\.)|CONST(?:ITUTION\b|\.))")


def years_rx(st):
    ys = sc.STATES[st]['years']
    y = '|'.join(ys)
    return (re.compile(rf"\b(?P<a>{y})\b (?:(?!and\b)[\w.']+ ){{0,3}}?Const|Const(?:itution|\.)?,? ?(?:\(|of |of the |adopted in )*(?P<b>{y})\b", re.I), ys)


def year_of(st, text, a, b):
    """The year of the constitution named beside text[a:b], or None."""
    rx, _ = years_rx(st)
    lo = max(0, a - 70)
    win = text[lo:b + 60]
    best = None
    for m in rx.finditer(win):
        s, e = m.start() + lo, m.end() + lo
        d = a - e if e <= a else s - b if s >= b else 0
        between = text[min(e, b):max(s, a)] if d else ''
        if ';' in between:
            continue
        if best is None or d < best[0]:
            best = (d, m.group('a') or m.group('b'))
    return best[1] if best else None


RX_OF = re.compile(r"(?: ?\([^)]{1,4}\))*,? ?(?:cl(?:ause|\.) ?\d+,? ?)?(?:of|to|in|under) (?:the |our )?")


def near(text, a, b, own, foreign):
    """Is the provision at text[a:b] the state's own? Compare the closest own and foreign constitution named around it. One the
    provision is joined to settles it: "§ 24 of the Constitution of Indiana, and § 10, of the Constitution of the United States"."""
    m = RX_OF.match(text, b)
    if m:
        for spans, r in ((own, (0, 999)), (foreign, (999, 0))):
            if any(m.end() - 4 <= s <= m.end() for s, _ in spans):
                return r
    def dist(spans):
        d = 999
        for s, e in spans:
            if e <= a:
                gap = text[e:a].lstrip('.') if text[e - 4:e].lower() == 'onst' else text[e:a]     # "U.S. Const."
                x = a - e + (60 if ';' in gap or '. ' in re.sub(r'\b(?:[Aa]rt|[Ss]ec|[Pp]ar|[Pp]t|[Cc]h|[Cc]l|[Cc]onst|Decl|amend)s?\. ', ' ', gap) else 0)
            elif s >= b:
                gap = text[b:s]
                x = s - b + (60 if ';' in gap else 0)
            else:
                x = 0
            d = min(d, x)
        return d
    return dist(own), dist(foreign)


RX_ORD = re.compile(r"\b(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Fourteenth|Fifteenth) $")
RX_FEDSIGN = re.compile(r"United States|U\. ?S\.|[Ff]ederal|Fourteenth|due process|equal protection|interstate")
RX_OWNAFTER = re.compile(r"^,? ?(?:to|of|in) (?:the |our )?(?:(?:Massachusetts|State) [Cc]onstitution|[Cc]onstitution of (?:the Commonwealth|this Commonwealth|Massachusetts|the State))")


def federal_amendment(text, m, label):
    """Massachusetts opinions call the federal amendments "art. 14 of the Amendments" too. For the low numbers both constitutions
    have, "of the Amendments" with a federal sign near it and no named state constitution after it is left out."""
    n = re.match(r'^amend\. art\. (\d+)$', label)
    if not n:
        return False
    if RX_ORD.search(text[max(0, m.start() - 14):m.start()]):       # "the Fourth Amendment, art. 14, and G. L. c. 276"
        return True
    return int(n.group(1)) <= 19 and not RX_OWNAFTER.search(text[m.end():m.end() + 70]) and bool(RX_FEDSIGN.search(text[max(0, m.start() - 250):m.end() + 250]))


_S = r"(?:§|[Ss]ec(?:tion|s?\.)?) ?"
# forms build_state_cases doesn't label: lettered articles (Maryland's XI-I has the key XII0, see constitution_gaps.py), Arizona's two-part ones, Oregon's two article VIIs
MORE = {
    'ca': [(re.compile(rf"\b[Aa]rt(?:icle|\.) ?(X|XIII|XIX) ?([A-D]),? {_S}(\d{{1,2}}(?:\.\d)?)"), lambda m: f'{m.group(1)}{m.group(2)}-{m.group(3)}')],
    'az': [(re.compile(rf"\b[Aa]rt(?:icle|\.) ?(4|IV|8|VIII),? (?:[Pp]t\.|[Pp]art) ?(1|2|I|II),? {_S}(\d{{1,2}})"),
            lambda m: f"{'IV' if m.group(1) in ('4', 'IV') else 'VIII'}P{'1' if m.group(2) in ('1', 'I') else '2'}-{m.group(3)}")],
    'or': [(re.compile(rf"\b[Aa]rt(?:icle|\.) ?VII,? ?\(([Aa]mended|[Oo]riginal)\),? {_S}(\d{{1,2}}[a-z]?)"),
            lambda m: f"{'VII' if m.group(1)[0] in 'Aa' else 'VIIO'}-{m.group(2)}")],
    'md': [(re.compile(rf"\b[Aa]rt(?:icle|\.) ?(?:XI|11) ?-? ?([A-I]),? {_S}(\d{{1,2}}(?:[aA](?![A-Za-z]))?)"),
            lambda m: f"{'XII0' if m.group(1) == 'I' else 'XI' + m.group(1)}-{m.group(2)}")],
    'ok': [(re.compile(rf"\b[Aa]rt(?:icle|\.) ?(VII|7|XII|12|XIII|13|XXV|25|XXVIII|28) ?-? ?([AB]),? {_S}(\d{{1,2}}(?:[a-z](?![A-Za-z]))?)"),
            lambda m: f"{sc.to_roman(m.group(1)) if m.group(1).isdigit() else m.group(1)}{m.group(2)}-{m.group(3)}")],
    'sc': [(re.compile(rf"\b[Aa]rt(?:icle|\.) ?(?:VIII|8) ?-? ?A,? {_S}(1)\b"), lambda m: 'VIIIA-1')],
}


def mentions(st, text, keys):
    """[(key, start, end, year or None)] for every citation of the state's own constitution in text."""
    out, taken = [], []

    def add(k, m):
        if any(a < m.end() and m.start() < b for a, b in taken):
            return
        key = find_key(keys, k) if not re.match(r' ?\[\d', text[m.end():m.end() + 3]) else None   # "art. 75 [76]": an old number
        taken.append((m.start(), m.end()))
        if not key or re.match(r'-\d{3}', text[m.end():m.end() + 4]) or RX_FORMER.search(text[max(0, m.start() - 45):m.start()]):
            return
        y = year_of(st, text, m.start(), m.end())
        old = re.match(r'(?:\([a-z0-9]{1,3}\))*,? ?\((1[6-9]\d\d)\b', text[m.end():m.end() + 30])      # "Pa. Const. art. 5, § 16 (1874)"
        if old and int(old.group(1)) < int(current_year(st)) and old.group(1) not in SAME.get(st, ()):
            y = old.group(1)
        out.append((key, m.start(), m.end(), y))
    if not (RX_CONSTWORD.search(text) or 'Declaration of Rights' in text or 'art' in text.lower()):
        return out
    own = [m.span() for m in own_rx(st).finditer(text)]
    fspans = [m.span() for m in foreign_rx(st).finditer(text)]
    # "West Virginia Constitution" holds "Virginia Constitution"; "U.S. Const" is never the state's own
    fspans = [f for f in fspans if not any(o[0] < f[0] and f[1] <= o[1] for o in own)]      # and West Virginia's own is not Virginia's
    own = [s for s in own if not any(f[0] < s[1] and s[0] < f[1] for f in fspans)]
    for rx, fmt in MORE.get(st, ()):
        for m in rx.finditer(text):
            o, f = near(text, m.start(), m.end(), own, fspans)
            if o <= 90 and o < f:
                add(fmt(m), m)
    if st in sc.STPROV:
        for rx, fmt in sc.STPROV[st]:
            for m in rx.finditer(text):
                o, f = near(text, m.start(), m.end(), own, fspans)
                if f < o and f < 60 or text[m.end():m.end() + 1].isalnum():
                    continue
                label = fmt(m)
                if not label:      # "section 11 of the constitution" after "article I,": left to the article-and-section search
                    continue
                if st == 'ma' and federal_amendment(text, m, label):
                    continue
                add(to_key(st, label), m)
        if st not in sc.STPROV_MORE:      # these constitutions are cited in no other form
            return out
    cites = [m.span() for m in sc.RX_STCITE.finditer(text)]
    for rx, ia, isec in ((RX_AS, 1, 2), (RX_SA, 2, 1)):
        for m in rx.finditer(text):
            unnamed = any(a <= m.start() and m.end() <= b for a, b in cites)
            o, f = near(text, m.start(), m.end(), own, fspans)
            if f <= o and f < 90 or not (o <= 90 or unnamed and f > 200):
                continue
            a = m.group(ia).upper()
            a = str(ROM.get(a, 0)) if re.match(r'^[IVX]+$', a) else a
            if a != '0' and not (st == 'or' and a == '7'):       # amended or original? the opinion doesn't say
                k = to_key(st, f'{a}.{m.group(isec)}')
                p = re.match(r' ?\((\w)\)', text[m.end():m.end() + 4])      # Missouri: "article I, section 18(a)" is a section
                add(f'{k}({p.group(1).lower()})' if p and find_key(keys, f'{k}({p.group(1).lower()})') else k, m)
    return out


# short forms once an opinion has cited the provision in full: "art. 12" (Massachusetts), "Article 11" (Vermont, New Hampshire)
def short_count(st, text, found, spans):
    n = collections.Counter()
    if st not in ('ma', 'nh', 'vt'):
        return n
    uniq = {}
    for k in found:
        if st == 'vt' and k.startswith('II-'):
            continue
        uniq.setdefault(k.split('-', 1)[1], []).append(k)
    for num, ks in uniq.items():
        if len(ks) != 1:
            continue
        for m in re.finditer(rf"\b[Aa]rt(?:icle|\.) ?{re.escape(num)}\b(?![-\d])", text):
            if any(a < m.end() and m.start() < b for a, b in spans):
                continue
            if re.search(r"(?:amend(?:ments?|s?\.),? |[IVX\d]\]?,? )$", text[max(0, m.start() - 14):m.start()], re.I):
                continue
            n[ks[0]] += 1
    return n


RX_END = re.compile(r"[.!?][”\"’')\]]*(?:\[?\d{1,2}\]?)?\s+(?=[“\"'(\[]*[A-Z0-9])")
RX_ABBR = re.compile(r"(?:\b(?:[A-Za-z]|[Cc]onst|CONST|[Aa]rts?|ART|[Ss]ecs?|SEC|[Pp]ars?|PAR|[Pp]t|PT|[Cc]h|CH|[Cc]l|[Aa]mends?|Decl|Ann|App|Cir|Co|Corp|Ct|Dist|Dr|e\.g|i\.e|[Ee]t|al|Gen|[Ii]d|Inc|Jr|Ltd|Mass|Miss|Mr|Mrs|Ms|No|Nos|pp?|Rev|"
                     r"Sess|Sr|St|Stat|Supp|Tit|tit|U\.S|[Vv]s?|Vol|Vt|Va|Ga|Ill|Del|Laws|cf|Cf|supra|Ala|Ariz|Ark|Cal|Colo|Conn|Fla|Ind|Kan|Ky|La|Md|Me|Mich|Minn|Mo|Mont|Neb|Nev|Okla|Or|Pa|Tenn|Tex|Wash|Wis|Wyo|Cl|Ass'n|Ass’n|Dep't|Dep’t|Bd|Comm'n|Comm’n|Super|Crim|Civ|Proc|Evid|[2-3]d|Ed|Del\. Laws)|S\.Ct|L\.Ed|(?:^|(?<!\b[Aa]rt)(?<!\bART)(?<!\b[Ss]ec)(?<!\b[Pp]ar)(?<!\bamend)[.!?] )\d{1,2})\.[”\"’')\]]*$")
_CITEWORDS = re.compile(r"\b(?:[Cc]onst(?:itution)?|see|also|art(?:icle)?|sec(?:tion)?|part|chapter|amend(?:ment)?|and|of|the|cf|id|state|united|states|par(?:agraph)?|pt|ch|cl)\b", re.I)


def passage(text, a, b, most=430):
    """The sentence that holds the citation text[a:b]; a sentence that is only a citation brings the one before it. Verbatim, cut
    at word boundaries with an ellipsis when long."""
    ends = [m for m in RX_END.finditer(text) if not RX_ABBR.search(text[max(0, m.start() - 14):m.start() + 1].rstrip())]
    starts = [0] + [m.end() for m in ends]
    i = max(j for j, x in enumerate(starts) if x <= a)
    stop = next((m.end() for m in ends if m.start() >= b - 1), len(text))
    left = re.sub(r"[^a-z ]", '', _CITEWORDS.sub('', re.sub(r"[A-Z][\w.&'’]*", '', text[starts[i]:stop])))
    if i and len(left.split()) < 5:
        i -= 1
    lo, hi = starts[i], stop
    pre = post = ''
    if hi - lo > most:
        room = max(0, most - (b - a))
        if a - lo > room * 0.6:
            lo = max(lo, a - int(room * 0.6))
            lo = text.find(' ', lo) + 1 if ' ' in text[lo:a] else a
            pre = '… '
        if hi - lo > most:
            cut = text.rfind(' ', b, lo + most)
            hi = cut if cut > b else max(b, lo + most)
            if hi < stop:
                post = ' …'
    return pre + ' '.join(text[lo:hi].split()) + post


OP_BIT = {'majority': 1, 'percuriam': 1, 'plurality': 1, 'concurrence': 2, 'part': 6, 'dissent': 4}


_SINCE = {}


def cut_year(st, key):
    """The year the section took its present number, if later than the constitution."""
    if not _SINCE and os.path.exists(SINCE):
        with open(SINCE, encoding='utf-8') as f:
            _SINCE.update(json.load(f))
    own = KEY_CUTS.get(st, {}).get(key)
    return own or max(_SINCE.get(st, {}).get(key, 0), CUTS.get(st, {}).get(key.split('-')[0], 0)) or None


def start_date(st, key, dated):
    """The first decision date from which a citation of `key` means the current section. dated: the opinion names the
    current constitution's year."""
    cut = cut_year(st, key)
    if cut:
        return f'{cut + GRACE}-01-01'
    if dated:
        return FROM[st]
    return f'{int(FROM[st][:4]) + GRACE}-01-01'


def current_year(st):
    return sc.STATES[st].get('current') or sc.STATES[st]['years'][-1]


def scan_case(st, ops, date, keys):
    """ops: [(kind, [paragraph text])] -> {key: [mentions, opinion bits, sentence]}"""
    got = {}
    cur = {current_year(st)} | SAME.get(st, set())
    for kind, paras in ops:
        bit = OP_BIT.get(kind, 1)
        spans = collections.defaultdict(list)
        for i, t in enumerate(paras):
            for k, a, b, y in mentions(st, sc.fix_numerals(t) if st == 'ga' else t, keys):
                spans[i].append((a, b))
                if y and y not in cur:
                    continue
                if y and st in OLD_IF_DATED and cut_year(st, k):
                    continue
                if date < start_date(st, k, bool(y)):
                    continue
                g = got.setdefault(k, [0, 0, None, False])
                g[0] += 1
                g[3] = g[3] or not sc.recital(t, a, b)
                g[1] |= bit
                # the lead opinion's first full sentence on it, else the first passage there is
                if g[2] is None or bit == 1 and g[2][0] != 1 or len(g[2][1]) < 90 and (bit == g[2][0]):
                    p = passage(t, a, b)
                    if g[2] is None or bit != g[2][0] or len(p) > len(g[2][1]):
                        g[2] = (bit, p)
        for i, t in enumerate(paras):
            for k, n in short_count(st, t, [k for k in got if got[k][1] & bit], spans[i]).items():
                got[k][0] += n
    # "We have jurisdiction under art. V, § 3", "assigned by the Chief Justice pursuant to art. VI, § 6": a formula, not a decision on it
    return {k: [v[0], v[1], v[2][1]] for k, v in got.items() if v[3] or v[0] > 2}


# ---------------------------------------------------------------- files

def index_rows(st):
    for f in sorted(glob.glob(os.path.join(IX_DIR, st + '-*.js'))):
        with open(f, encoding='utf-8') as fh:
            yield from json.loads(re.search(r'\]=(\[.*\]);\s*$', fh.read(), re.S).group(1))


def courts(st):
    """The high courts whose constitution is st's: Texas and Oklahoma have two."""
    return [st] + [k for k, c in sc.STATES.items() if c.get('base') == st and c.get('level') != 'app']


def rows_for(sts):
    """(state, court, index entry) of every decision to read. Where MORE has forms the index has no label for, every decision."""
    return [(st, c, e) for st in sts for c in courts(st) for e in index_rows(c) if e.get('ik') or st in MORE]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        b = r.read()
        return gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b


def do_keys():
    out = {}
    with open(os.path.join(ROOT, 'data', 'state-const', 'rights.json'), encoding='utf-8') as f:      # cons_rights.py adds these
        rights = {st: [f"{'BR' if st == 'ks' else 'DR'}-{x[0]}" for x in v] for st, v in json.load(f).items()}
    for st, cfg in sc.STATES.items():
        if cfg.get('base') or cfg.get('nocon'):
            continue
        s = get(f'{R2_CODE}t{st}cons.js').decode('utf-8')
        O = json.loads(re.search(r'\]\s*=\s*(\{.*\});?\s*$', s, re.S).group(1))
        ks = []

        def walk(nodes):
            for n in nodes:
                if isinstance(n[3], list):
                    walk(n[3])
                else:
                    ks.append(n[0])
        walk(O['tree'])
        ks = [k for k in rights.get(st, []) if k not in ks] + ks
        out[st] = ks
        print(st, len(ks), 'sections')
    sc.atomic_write(KEYS, json.dumps(out, separators=(',', ':')) + '\n')


RX_NEWNUM = re.compile(r"\b(?:added|new sec(?:tion|\.)|renumbered|redesignated|transferred|created|re-?enact(?:ed|ment))\b[^;]{0,120}?\b(1[89]\d\d|20[0-2]\d)\b", re.I)


def reader_texts(st):
    s = get(f'{R2_CODE}t{st}cons.js').decode('utf-8')
    O = json.loads(re.search(r'\]\s*=\s*(\{.*\});?\s*$', s, re.S).group(1))
    n = set()

    def walk(nodes):
        for x in nodes:
            walk(x[3]) if isinstance(x[3], list) else n.add(x[3])
    walk(O['tree'])
    S = {}
    for i in sorted(n, key=str):
        S.update(json.loads(re.search(r'\]\s*=\s*(\{.*\});?\s*$', get(f'{R2_TEXT}{st}cons/{i}.js').decode('utf-8'), re.S).group(1)))
    return S


def do_since():
    out = {}
    for st in FROM:
        o = {}
        for k, v in reader_texts(st).items():
            t = v.get('src') or ' '.join(h[0] for h in v.get('hist') or [])
            ys = [int(y) for y in RX_NEWNUM.findall(t)]
            m = re.match(r'Neb\. Const\. art\. (\w+), sec\. (\w+) \(1875\)', t)
            if m and f'{m.group(1)}-{m.group(2)}'.lower() != k.lower():      # "art. III, sec. 16 (1875)" is art. III, § 19 today
                ys.append(1920)
            if ys and max(ys) > int(FROM[st][:4]):
                o[k] = max(ys)
        if o:
            out[st] = o
            print(st, len(o), 'sections added or renumbered since', FROM[st][:4])
    sc.atomic_write(SINCE, json.dumps(out, separators=(',', ':')) + '\n')


_WORD = re.compile(r"[a-z]{4,}")


def words(t):
    return {w[:7] for w in _WORD.findall(t.lower())}


def drift(st):
    """For each article and section, the split year where the share of citing passages whose words fit the cited section (better than
    most of the constitution's other sections do) jumps most. A large jump means the number named another section before."""
    import math
    T = {k: words((v.get('h') or '') + ' ' + ' '.join(re.sub('<[^>]+>', ' ', b[2]) for b in v.get('b') or [])) for k, v in reader_texts(st).items()}
    df = collections.Counter(w for t in T.values() for w in t)
    idf = {w: math.log(len(T) / n) ** 2 for w, n in df.items()}
    W = {k: math.sqrt(sum(idf[w] for w in t)) or 1 for k, t in T.items()}
    hits = collections.defaultdict(list)
    for p in glob.glob(os.path.join(OUT_DIR, st, '*.js')):
        k = os.path.basename(p)[:-3]
        if k not in T:
            continue
        with open(p, encoding='utf-8') as f:
            rows = json.loads(re.search(r'\]=(\[.*\]);$', f.read(), re.S).group(1))
        for r in random.Random(1).sample(rows, min(len(rows), 150)):
            q = words(r[7])
            sco = {x: sum(idf[w] for w in q & t) / W[x] for x, t in T.items()}
            if any(sco.values()):
                ok = sum(v >= sco[k] for v in sco.values()) <= max(3, len(T) // 50) and sco[k] > 0
                for a in {k.split('-')[0], k}:
                    hits[a].append((int(r[1][:4]), ok, r[2]))
    out = []
    for a, h in hits.items():
        h.sort()
        best = (0,)
        for i in range(4, len(h) - 3):
            if h[i][0] == h[i - 1][0]:
                continue
            x, y = [o for _, o, _ in h[:i]], [o for _, o, _ in h[i:]]
            p1, p2, m = sum(x) / len(x), sum(y) / len(y), (sum(x) + sum(y)) / len(h)
            z = (p2 - p1) / math.sqrt(max(m * (1 - m), 0.02) * (1 / len(x) + 1 / len(y)))
            if z > best[0] and p1 < p2 * 0.5:
                best = (z, h[i][0], p1, len(x), p2, len(y))
        if best[0] >= 2.6:
            out.append((a, best))
    return st, sorted(out, key=lambda x: ('-' in x[0], -x[1][0]))


def do_drift(sts):
    from multiprocessing import Pool
    with Pool() as p:
        for st, out in p.imap_unordered(drift, sts):
            for a, (z, y, p1, n1, p2, n2) in out:
                print(f'{st} {a}: before {y} {p1:.0%} of {n1} fit, from then {p2:.0%} of {n2}')


def shard(st, e):
    return os.path.join(SHARDS, st, e['d'][:4], f"{e['i']}.js")


def do_fetch(sts):
    todo = [(c, e) for st, c, e in rows_for(sts) if not os.path.exists(shard(c, e))]
    print(len(todo), 'opinions to fetch', flush=True)
    bad = []

    def one(x):
        st, e = x
        for _ in range(4):
            try:
                sc.atomic_write(shard(st, e), get(f"{R2_OPS}{st}/{e['d'][:4]}/{e['i']}.js").decode('utf-8'))
                return
            except Exception as ex:
                err = repr(ex)
        bad.append((st, e['i'], err))
    with concurrent.futures.ThreadPoolExecutor(32) as ex:
        list(ex.map(one, todo))
    print('fetched', len(todo) - len(bad), 'failed', len(bad), bad[:5])


def read_ops(st, e):
    with open(shard(st, e), encoding='utf-8') as f:
        d = json.loads(re.search(r'\]=(\{.*\});\s*$', f.read(), re.S).group(1))
    return [(o.get('k'), [p[0] for p in o['p']] + [p[0] for n in o.get('fn') or [] for p in n[1]]) for o in d['ops']]


_K = {}


def work(x):
    st, c, e = x
    if 'k' not in _K:
        _K['k'] = load_keys()
    if not os.path.exists(shard(c, e)):
        return st, c, e, None
    return st, c, e, scan_case(st, read_ops(c, e), e['d'], _K['k'][st])


def dedupe(rows):
    """CourtListener sometimes holds one decision twice: same date and docket number, or same date and parties ("Powell v. Com.",
    "Powell v. Commonwealth"). Keep the one with a citation, then the one that cites the section more."""
    def party(n):
        n = re.sub(r"\bcom\b\.?", 'commonwealth', n.lower())
        return ' '.join(re.findall(r'[a-z0-9]+', n))
    for key in (lambda r: r[-1] or party(r[2]), lambda r: party(r[2])):
        best = {}
        for r in rows:
            k = (r[1], key(r))
            if k not in best or (bool(r[3]), r[4]) > (bool(best[k][3]), best[k][4]):
                best[k] = r
        rows = list(best.values())
    return [r[:8] + ([r[8]] if r[8] else []) for r in rows]     # the last: the court, where it isn't the state's own key


def do_build(sts):
    from multiprocessing import Pool
    ixp = INDEX
    IX = {}
    if os.path.exists(ixp):
        with open(ixp, encoding='utf-8') as f:
            IX = json.loads(re.search(r'=(\{.*\});\s*$', f.read()).group(1))
    jobs = rows_for(sts)
    by = {st: collections.defaultdict(list) for st in sts}
    missing = collections.Counter()
    with Pool() as p:
        for st, c, e, r in p.imap_unordered(work, jobs, 32):
            if r is None:
                missing[st] += 1
                continue
            for k, (n, bits, snip) in r.items():
                by[st][k].append([e['i'], e['d'], e['n'], e.get('c') or '', n, bits, e.get('cb') or 0, snip, c if c != st else '', e.get('no') or ''])
    # a few decisions have no opinion text anywhere (404 from the mirror); more than that means --fetch has not run
    if sum(missing.values()) > max(5, len(jobs) // 100):
        sys.exit(f'opinions not on disk: {dict(missing)}; run --fetch first')
    if missing:
        print('left out, no opinion text:', dict(missing))
    for st in sts:
        d = os.path.join(OUT_DIR, st)
        for old in glob.glob(os.path.join(d, '*.js')):
            os.remove(old)
        counts, cases, size = {}, set(), 0
        for k, rows in by[st].items():
            rows = sorted(dedupe(rows), key=lambda r: (r[1], r[0]), reverse=True)
            rows.sort(key=lambda r: -r[4])
            s = 'window.STATE_CONST_CITES=window.STATE_CONST_CITES||{};window.STATE_CONST_CITES[' + json.dumps(f'{st}/{k}') + ']=' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ';'
            sc.atomic_write(os.path.join(d, k + '.js'), s)
            size += len(s.encode())
            counts[k] = len(rows)
            cases |= {r[0] for r in rows}
        und = {a: f'{y + GRACE}-01-01' for a, y in CUTS.get(st, {}).items()}
        und.update({k: start_date(st, k, False) for k in sorted(counts) if cut_year(st, k) and start_date(st, k, False) != und.get(k.split('-')[0])})
        IX[st] = {'court': sc.STATES[st]['court'], **({'more': [sc.STATES[c]['court'] for c in courts(st)[1:]]} if len(courts(st)) > 1 else {}), 'k': dict(sorted(counts.items())), 'cases': len(cases), 'year': current_year(st), **({'same': sorted(SAME[st])} if st in SAME else {}), 'from': FROM[st],
                  'und': f'{int(FROM[st][:4]) + GRACE}-01-01', 'cut': und}
        print(f'{st}: {len(cases)} decisions, {sum(counts.values())} section citations, {len(counts)} sections, {size / 1e6:.2f} MB')
    IX = {st: IX[st] for st in sc.STATES if st in IX}
    sc.atomic_write(ixp, 'window.STATE_CONST_IX=' + json.dumps(IX, ensure_ascii=False, separators=(',', ':')) + ';')


def do_sample(st, n, seed=1):
    rows = []
    for p in sorted(glob.glob(os.path.join(OUT_DIR, st, '*.js'))):
        with open(p, encoding='utf-8') as f:
            rows += [(os.path.basename(p)[:-3], r) for r in json.loads(re.search(r'\]=(\[.*\]);$', f.read(), re.S).group(1))]
    for k, r in random.Random(seed).sample(rows, min(n, len(rows))):
        print(f'{st} {k} | {r[2][:50]}, {r[3]} ({r[1][:4]}) x{r[4]} | {r[7]}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--keys', action='store_true')
    ap.add_argument('--since', action='store_true')
    ap.add_argument('--drift', nargs='*', metavar='ST')
    ap.add_argument('--fetch', nargs='*', metavar='ST')
    ap.add_argument('--build', nargs='*', metavar='ST')
    ap.add_argument('--sample', nargs=2, metavar=('ST', 'N'))
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if a.keys:
        do_keys()
    if a.since:
        do_since()
    if a.fetch is not None:
        do_fetch(a.fetch or list(FROM))
    if a.build is not None:
        do_build(a.build or list(FROM))
    if a.drift is not None:
        do_drift(a.drift or list(FROM))
    if a.sample:
        do_sample(a.sample[0], int(a.sample[1]), a.seed)
    if not (a.keys or a.since or a.drift is not None or a.fetch is not None or a.build is not None or a.sample):
        ap.print_help()


if __name__ == '__main__':
    main()
