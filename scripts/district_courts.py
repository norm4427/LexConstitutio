"""Federal district courts (#/district-courts), pilot: the constitutional decisions of the U.S. District Court for the District of
Columbia, from CourtListener's public bulk files (Free Law Project; data CC0, opinions public domain). PLANS/district-courts.md.

    python scripts/build_state_cases.py --extract dcd,cadc --stream     every decision of the court and of the D.C. Circuit
                                                      -> data/raw/statecourts/cl/<court>/cases-<decade>.jsonl.gz (about an hour)
    python scripts/district_courts.py --flag          constitutional filter (build_circuits.py's, as for the courts of appeals)
    python scripts/district_courts.py --sample 40     flagged and near-miss decisions to read by hand -> flag_sample.md
    python scripts/district_courts.py --appeals       D.C. Circuit decisions matched to the cases below -> appeals.json
    python scripts/district_courts.py --build         reader files, index and citing lists
    python scripts/district_courts.py --scan          passages that may give private details; stops when one has not been read
    python scripts/district_courts.py --upload        reader files to R2, opinions/district/op/dcd/ (GitHub Actions)

.github/workflows/district-courts.yml runs all of it without the PC. Files written:
    data/raw/district/shards/dcd/<year>/<id>.js   one opinion, in the site's reader format (R2 only)
    site-data/district/dcd-<decade>.js            one entry per constitutional decision (served from R2)
    site-data/district-cite/dcd-<decade>.js       the court's own decisions that cite it, and those it cites
    docs/data/district-courts.js                  counts for the landing page
Ids are CourtListener cluster ids. Decisions CourtListener keeps from search engines are left out.
"""
import argparse, collections, datetime, glob, gzip, html, json, os, random, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_cases as S  # noqa: E402

# short: in the breadcrumb; bb, upbb: Bluebook; own: every bare "due process" is the Fifth Amendment's (the District is no state);
# inup: CourtListener keeps part of the court's decisions under the appeals court
COURTS = {
    'dcd': {'up': 'cadc', 'name': 'U.S. District Court for the District of Columbia', 'short': 'District of Columbia', 'bb': 'D.D.C.', 'upn': 'D.C. Circuit', 'upbb': 'D.C. Cir.', 'own': True, 'inup': True},
    'nysd': {'up': 'ca2', 'name': 'U.S. District Court for the Southern District of New York', 'short': 'Southern District of New York', 'bb': 'S.D.N.Y.', 'upn': 'Second Circuit', 'upbb': '2d Cir.', 'gap': 'Most of its decisions from 2017 and 2018 are missing.'},
    'cand': {'up': 'ca9', 'name': 'U.S. District Court for the Northern District of California', 'short': 'Northern District of California', 'bb': 'N.D. Cal.', 'upn': 'Ninth Circuit', 'upbb': '9th Cir.', 'gap': 'Before mid-2019, only the decisions printed in law reports are here.'},
    # 580 of its decisions (2017-2019, Shurtleff v. Boston among them) are filed under the District of Columbia ('also')
    'mad': {'up': 'ca1', 'name': 'U.S. District Court for the District of Massachusetts', 'short': 'District of Massachusetts', 'bb': 'D. Mass.', 'upn': 'First Circuit', 'upbb': '1st Cir.', 'also': 'dcd'},
    'vaed': {'up': 'ca4', 'name': 'U.S. District Court for the Eastern District of Virginia', 'short': 'Eastern District of Virginia', 'bb': 'E.D. Va.', 'upn': 'Fourth Circuit', 'upbb': '4th Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'paed': {'up': 'ca3', 'name': 'U.S. District Court for the Eastern District of Pennsylvania', 'short': 'Eastern District of Pennsylvania', 'bb': 'E.D. Pa.', 'upn': 'Third Circuit', 'upbb': '3d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'mdd': {'up': 'ca4', 'name': 'U.S. District Court for the District of Maryland', 'short': 'District of Maryland', 'bb': 'D. Md.', 'upn': 'Fourth Circuit', 'upbb': '4th Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'njd': {'up': 'ca3', 'name': 'U.S. District Court for the District of New Jersey', 'short': 'District of New Jersey', 'bb': 'D.N.J.', 'upn': 'Third Circuit', 'upbb': '3d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'ded': {'up': 'ca3', 'name': 'U.S. District Court for the District of Delaware', 'short': 'District of Delaware', 'bb': 'D. Del.', 'upn': 'Third Circuit', 'upbb': '3d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'nyed': {'up': 'ca2', 'name': 'U.S. District Court for the Eastern District of New York', 'short': 'Eastern District of New York', 'bb': 'E.D.N.Y.', 'upn': 'Second Circuit', 'upbb': '2d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'nywd': {'up': 'ca2', 'name': 'U.S. District Court for the Western District of New York', 'short': 'Western District of New York', 'bb': 'W.D.N.Y.', 'upn': 'Second Circuit', 'upbb': '2d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'nynd': {'up': 'ca2', 'name': 'U.S. District Court for the Northern District of New York', 'short': 'Northern District of New York', 'bb': 'N.D.N.Y.', 'upn': 'Second Circuit', 'upbb': '2d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'ilnd': {'up': 'ca7', 'name': 'U.S. District Court for the Northern District of Illinois', 'short': 'Northern District of Illinois', 'bb': 'N.D. Ill.', 'upn': 'Seventh Circuit', 'upbb': '7th Cir.', 'gap': 'Before 2018, most of the decisions here are those printed in law reports.'},
    'pamd': {'up': 'ca3', 'name': 'U.S. District Court for the Middle District of Pennsylvania', 'short': 'Middle District of Pennsylvania', 'bb': 'M.D. Pa.', 'upn': 'Third Circuit', 'upbb': '3d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
    'pawd': {'up': 'ca3', 'name': 'U.S. District Court for the Western District of Pennsylvania', 'short': 'Western District of Pennsylvania', 'bb': 'W.D. Pa.', 'upn': 'Third Circuit', 'upbb': '3d Cir.', 'gap': 'Before mid-2019, most of the decisions here are those printed in law reports.'},
}
KEY = sys.argv[sys.argv.index('--court') + 1] if '--court' in sys.argv[:-1] else 'dcd'          # read here, so that every worker knows it
CFG = COURTS[KEY]
NYS = KEY in ('nyed', 'nywd', 'nynd')     # New York outside Manhattan
PENN = KEY in ('pamd', 'pawd')           # Pennsylvania outside Philadelphia
THIRD = KEY in ('paed', 'njd', 'ded') or PENN   # the Third Circuit's courts
CHI = KEY == 'ilnd'                      # Chicago
LATER = KEY in ('vaed', 'mdd') or NYS or THIRD or CHI  # the rules written since Virginia
SINCE = THIRD or KEY == 'mdd' or NYS or CHI  # since Pennsylvania
LAST = KEY in ('njd', 'ded') or NYS or CHI or PENN    # since New Jersey
NEW = KEY == 'mad' or LATER             # the rules written since Massachusetts
PRISON = KEY == 'cand' or NEW          # courts whose papers print prisoners' numbers after a name: "John Roe (K-12345)"
UP = CFG['up']
ROOT = 'data/raw/district'
SHARDS = os.path.join(ROOT, 'shards')
INDEX, CITE = 'site-data/district', 'site-data/district-cite'
S.STATES.update(S.FEDERAL)
log, atomic_write = S.log, S.atomic_write
dumps = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))  # noqa: E731


def raw(name):
    return os.path.join(ROOT, KEY + '-' + name)


RX_TRIAL = re.compile(r'\d F\. Supp\.|\d F\.R\.D\.')


# the numbers of the District of Massachusetts ("Civil Action No. 17-11842-PBS"): five digits that start with the division, where D.C.'s never pass 04999.
# CourtListener files some 580 of its decisions of 2017-2019 under the District of Columbia, since the two share volumes of the Federal Supplement
RX_MASS = re.compile(r'(?<![\d:–-])(?:\d:)?\d\d ?[–-] ?(?:(?:cv|cr|mc|mj|md|pt) ?[–-] ?)?[134]\d{4}(?!\d)', re.I)


def massachusetts(docket, date):
    rest = RX_MASS.sub(' ', docket or '')
    return rest != (docket or '') and date > '1990' and not re.search(r'\d\d ?[–-] ?(?:(?:cv|cr|mc|mj) ?[–-] ?)?0*\d{1,4}\b', rest)


def files(court=KEY):
    """CourtListener keeps some 1,450 of the D.C. district court's decisions, mostly of 2017-2019, under the D.C. Circuit: there, both courts' files"""
    return S.case_files(KEY) + (S.case_files(UP) if CFG.get('inup') else []) + (S.case_files(CFG['also']) if CFG.get('also') else []) if court == KEY else S.case_files(UP)


def read(path, court=KEY):
    under_up = os.path.basename(os.path.dirname(path)) == UP
    elsewhere = os.path.basename(os.path.dirname(path)) == CFG.get('also')
    for r in S.read_cases(path):
        if r.get('hide'):
            continue
        if under_up:
            trial = any(RX_TRIAL.search(c) for c in r['cites']) and not any(re.search(r"\d F\.(?:2d|3d|4th)? \d|App'x|App\. D\.C\.", c) for c in r['cites'])
            if trial != (court == KEY):
                continue
        if elsewhere and not massachusetts(r.get('docket'), r['date']):
            continue
        if court == KEY == 'dcd' and massachusetts(r.get('docket'), r['date']):
            continue
        if not under_up and court == KEY and any(re.search(r'\d F\.(?:3d|4th) \d', c) for c in r['cites']):       # five appeals decisions filed under the district court
            continue
        if KEY != 'dcd' and court == KEY and bankruptcy(r):
            continue
        r['name'] = tidy_name(full_name(r))
        yield r


def bankruptcy(r):
    """A bankruptcy judge's opinion, some of which CourtListener files under the Southern District of New York: another court"""
    if not any(re.search(r'\d B\.R\. \d', c) for c in r['cites']):
        return False
    t = ' '.join((o.get('text') or '')[:4000] + ' … ' + (o.get('text') or '')[-900:] for o in r['ops'][:1])
    return bool(re.search(r'(?:United States|U\. ?S\.|Chief|Hon[^,]{3,40},|[A-Z]{4,},) Bankruptcy Judge', t)) and not re.search(r'District Judge', t)


def full_name(r):
    """Since 2025 many records are named for one party only ("Robinson") or for the case number; the full caption has both sides"""
    n, f = r['name'] or '', re.sub(r'\s+', ' ', r.get('full') or '')
    if KEY == 'dcd' or ' v. ' in n or ' v. ' not in f or re.match(r'(?i)(?:in re|in the matter|matter of|ex parte|application|petition)\b', n):
        return n
    side = [re.split(r', (?!(?:Jr|Sr|Inc|LLC|L\.L\.C|LLP|LP|L\.P|Ltd|Co|Corp|P\.C|S\.A|N\.A|I{2,3}|IV)\b)|; | and (?=[A-Z][a-z]+ [A-Z])| individually | d/b/a | on behalf of ', x)[0].strip(' ,') for x in f.split(' v. ', 1)]
    side = [re.sub(r'^(?:Warden|Superintendent|Officer|Sergeant|Captain|Commissioner)\.? (?=[A-Z][a-z]+ [A-Z])', '', x) for x in side]
    return ' v. '.join(side) if all(side) else n


def tidy_name(n):
    n = re.sub(r"^\[['\"](.*)['\"]\]$", r'\1', (n or '').strip())
    n = re.sub(r'(?:, (?:et al\.)?)?,? (?:Plaintiffs?|Defendants?),?(?= v\.|$)', '', re.sub(r'^([A-Z][a-z]+ )([A-Z])([A-Z]{4,})(?= et al)', lambda m: m[1] + m[2] + m[3].lower(), n))
    return re.sub(r'\bU\.?s\.?a?\.? (?=v\. )', 'United States ', re.sub(r'\bUSA\b|\bUsa\b', 'United States', n))


def cases(court=KEY):
    out = filings(court)
    for path in files(court):
        yield from (r for r in read(path, court) if str(r['id']) not in out)


def filings(court):
    """entries that are a party's own letter, motion or brief, not the court's words (data/district_filings.txt)"""
    with open('data/district_filings.txt', encoding='utf-8') as f:
        return {i for x in f if x.startswith(court + ':') for i in x.split()[1:]}


# ---------------------------------------------------------------- the constitutional filter

ART3 = {'a3', 'a3s1', 'a3s1c1', 'a3s2', 'a3s2c1'}
RX_GROUP = re.compile(r'\b(First|Second|Fourth) Amendment (?=Found|Coalition|Project|Law)')      # parties and litigants, not the amendment
# words that name the Constitution without being about it
RX_FORMULA = re.compile(r"""\b(?:Tax ?payers?['’]?s?|Passengers?['’]?s?|Patients?['’]?s?|Police|Officers?['’]?s?|Rights|Credit ?[Cc]ard ?[Hh]olders?['’]?|Members?|Students?|Homeowners?['’]?|Tenants?['’]?|Residents?['’]?|Consumers?|Customers?['’]?|Workers?|Employees?['’]?)[,\s]{1,2}Bill\ of\ Rights
    |Rule\ 50\ of\ the\ Bill\ of\ Rights
    |(?:aris\w+\ under|secured\ by)\ the\ (?:(?:U\.\ ?S\.|United\ States|Federal)\ )?Constitution,?\ (?:(?:and|or)\ )?(?:federal\ )?(?:laws?|statutes?|treaties)\b
    |same\ case\ or\ controversy\ under\ Article\ III\ of\ the\ (?:United\ States\ |U\.\ ?S\.\ )?Constitution
    |\b(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth)\ Amendment\ (?:(?:to\ (?:the\ |its\ |their\ )?(?:[A-Z]\w+\ ){0,3}|(?:as|and)\ )?(?:Exhibit|Agreement|Contract|Lease|Plan|Complaint|Declaration|Settlement|Monitors))""", re.X)
RX_SCHOOL = re.compile(r'(?i)due process (?:administrative )?(?:hearings?|complaints?)\b')        # the hearing a parent gets under the special education law
RX_REACH = re.compile(r'personal jurisdiction|minimum contacts|long[- ]arm|nonresident defendant', re.I)


def analyze(t, snip=False):
    """build_circuits' tally. In the District of Columbia an unnamed "due process" is the Fifth Amendment's: the Fourteenth binds states."""
    t = RX_FORMULA.sub('…', RX_GROUP.sub(r'\1 Amendmt ', t))
    if re.search(r'Individuals with Disabilities|\bIDEA\b|[Hh]andicapped|1415', t):
        t = RX_SCHOOL.sub('…', t)
    a = S.bc().analyze(t, snip)
    if a['dp'] and CFG.get('own'):
        a['k']['am5'] += a['dp']
        a['dp'] = 0
    return a


# A New York order under 28 U.S.C. § 1915(e)(2)(B) screens a complaint filed without a lawyer or a fee before anyone answers it: a form, by the thousand,
# that settles no contested question and tells much about the person who filed it
RX_SCREEN = re.compile(r'1915\s*\(\s*e\s*\)\s*\(\s*2\s*\)\s*\(\s*B\s*\)')
RX_FREE = re.compile(r'(?i)in forma pauperis|without prepayment of fees')
RX_CONTEST = re.compile(r"(?i)\b(?:defendants?|respondents?|movants?|city|county)['’]?s?['’]? (?:\w+ ){0,3}(?:motions?|moves?|moved|memorandum|brief)\b|\bmotions? to dismiss (?:is|are|filed|the (?:amended )?complaint is)|summary judgment is")
RX_ACCESS = re.compile(r'Lugosch|(?:presumption|right)s? of (?:public )?access|\bseal(?:ed|ing)?\b|judicial documents?')


def form_order(f, t, printed=False):
    """Orders that only screen a complaint, orders on sealing papers (the public's "First Amendment right of access" recited in a business case), lawyers' letters"""
    s = re.sub(r'\s+', ' ', t)
    if RX_SCREEN.search(s) and RX_FREE.search(s) and not RX_CONTEST.search(s):
        return True
    if set(f[2]) == {'am1'} and len(RX_ACCESS.findall(s)) >= 3:
        rest = ' '.join(x for x in re.split(r'(?<=[a-z\d)”"’]\.) (?=[A-Z“"\[(])', s) if not RX_ACCESS.search(x))
        return len(re.findall(r'First Amendment', rest)) < 2
    if printed:
        return False
    # a lawyer's letter or a party's motion, filed as a decision because the judge wrote on it; the printed reporters hold none
    head, end = s[:3000], s[-1200:]
    if re.search(r'(?i)opinion (?:and|&) order|memorandum (?:and|&) order|decision (?:and|&) order|memorandum opinion|report (?:and|&) recommendation', head):
        return False
    if re.search(r'\bDear (?:Chief |Magistrate |District |Honorable |Hon\. )*Judge\b|\bYour Honor:|PLEASE TAKE NOTICE', head) or 'ECF' in head and re.search(r'\bYour Honor,', head):
        return True
    close = re.search(r'Respectfully [Ss]ubmitted|Very truly yours|Sincerely,', end)
    return bool(close and 'ECF' in s and not re.search(r'(?i)so ordered|judge\b', end[close.end():]))


def keep(f, t, printed=False):
    """Trial courts recite standing, due process limits on their own reach and Bivens in cases that turn on something else, so the appeals
    courts' rule alone let in too many (read by hand Dec 24, 2026: about 1 in 4). f: finalize()'s record; score = weighted mentions."""
    yes, score, cl = f[0], f[1], set(f[2])
    per = score / max(len(t), 3000) * 10000              # mentions per ten thousand characters
    if not yes or score < 5 and per < 1.2:
        return 0
    if KEY != 'dcd' and form_order(f, t, printed):
        return 0
    if not cl:
        return int(score >= 2 and len(re.findall(r'\bBivens\b', t)) < 2)
    if cl <= ART3:
        return int(score >= 8 or per >= 2)
    if cl == {'am12'} and re.search(r'Capitol (?:Riot|[Bb]uilding|[Gg]rounds)', t):                    # the count of electoral votes told as background in the January 6 cases
        return 0
    if cl <= {'am5', 'am14s1'} | ART3 and len(RX_REACH.findall(t)) >= 3:
        return 0
    return 1


# The Supreme Court decided a constitutional question in the case, and this is the judgment it reviewed, but the opinion names the Constitution too
# seldom for keep(): Kelly v. Wyman (Goldberg v. Kelly), Curtiss-Wright, Halper, In re Jackson (Jackson v. Denno), Verlinden, Goldstein v. Cox,
# Delle Rose v. LaVallee, Wells v. Rockefeller. Found by looking up every F. Supp. citation in the Supreme Court's opinions
NOT_THIS = {'8778293'}                               # Mathews Slate v. Mathews, 148 F. 490 (1906): the U.S. Circuit Court's, not this court's
REVIEWED = {# Western and Middle Pennsylvania: Douglas v. Jeannette, the Woodland Hills schools (Hoots), the Allegheny County Jail, Grisham (civilians before a court-martial), abortion consent, the curfew, Geraghty (mootness)
            '8837815': ['am1'], '1502014': ['am14s1'], '1455415': ['am14s1'], '1406105': ['am14s1'], '1576106': ['am14s1'], '1418935': ['am8', 'am14s1'], '1874448': ['am14s1'], '2486471': ['am14s1'],
            '1580106': ['am14s1'], '1370559': ['am14s1'], '2361746': ['am4', 'am14s1'], '1432099': ['am14s1'], '2151754': ['am14s1'], '2358443': ['am14s1'], '2295845': ['am14s1'], '1592055': ['am14s1'],
            '1432822': ['am14s1'], '1428119': ['am1'], '2347964': ['am6'], '2352801': ['am5'], '2129360': ['am1', 'am14s1'], '2341039': ['am14s1'], '2519011': ['am1', 'am14s1'], '2339657': ['am5'],
            '2512334': ['am5'], '2313989': ['am1', 'am8'], '1558543': ['am5'], '9945967': ['am14s1'], '1554806': ['a3s2c1'], '2453216': ['am14s1'], '1644749': ['am14s1'],
            '1883805': ['am14s1'], '1735707': ['a1s1c1'], '1986566': ['am5'], '8753012': ['am14s1'], '1400291': ['a3s2c1'], '1948384': ['am14s1'], '2339837': ['am5'], '1575198': ['a1s2c1'], '1409448': ['a1s8c3', 'am14s1'],
            '2354787': ['am1'], '1820324': ['am14s1'], '1792333': ['am14s1'], '1463274': ['am14s1'], '2314892': ['am5'], '1904970': ['a1s8c1', 'am10'], '8772152': ['a1s8c3', 'am5'],
            '8854591': ['am14s1'],
            # Eastern Virginia: the school cases (Davis v. Prince Edward, 103 F. Supp. 337, went up with Brown v. Board), Virginian Railway, American Booksellers
            **dict.fromkeys(('1469032', '1875235', '1893911', '1466686', '2343995', '1395760', '1417870', '1457128', '8781105', '1527218', '8758599', '8761027', '1412990', '1410391', '1410489', '1410499', '1800904', '8789801',
                            '1568863', '8785099', '2096057', '1415526', '2595243', '8802822', '2594161', '8799056', '1973888', '1745759', '1449605', '2254383', '1981337', '2344176', '1889380', '2260758', '1630538', '2175223'), ['am14s1']),
            # Eastern Pennsylvania: Planned Parenthood v. Casey and the abortion suits before it, Rizzo v. Goode, Schempp, Braunfeld, Noerr, Kahriger, Ginzburg, the Penn Central reorganization
            **dict.fromkeys(('1362393', '1797783', '2002337', '2156013', '1393939', '1457214', '2005333', '2155097', '1395580', '2386050', '1433220', '2375453', '1420684', '2288426', '2488681', '2002748', '1692443', '1629680', '1815701', '1394561', '8718153', '7320143'), ['am14s1']),
            **dict.fromkeys(('2386529', '2124676', '1796066', '8812800', '1869874', '2127874', '1876814', '7321429', '2290285', '2597056', '2597034', '2266071', '8809281', '1804300', '1581773', '2377866', '6787998', '2569063', '8741724', '2354474'), ['am5']),
            **dict.fromkeys(('8813639', '1419240', '2300862', '8747785', '8750416', '1558456'), ['am1']),
            '2312503': ['am5', 'am14s1'], '1975734': ['a1s8c1', 'am10'], '2359227': ['a3s1', 'am5'], '1403529': ['am4'],
            # Maryland: Boyer v. Garrett and Law v. Baltimore (segregated parks), the county school cases, Anderson v. Morris, Podberesky v. Kirwan, Beck, Petite, Kravitz (the census question)
            **dict.fromkeys(('8876889', '1880563', '1956786', '1417697', '2182979', '1515549', '1457111', '8743422', '1485266', '1470711', '1444877', '8785939', '8791760', '1891371', '1447719', '8818254', '1447801', '1447929', '1476215', '2353820', '2449565', '8816207', '2594850', '1425676', '2098214', '1873149', '1489114', '1413407', '2135651', '1420176', '1745804', '8902271', '1965577', '8721236', '2255176', '2322816', '2473260', '8728862', '1601325', '9736994', '9735524', '9736418', '10693011', '9736713', '9736693', '9741353', '9741528', '9741792', '10710158', '10651879', '9740041', '9742761', '10890182'), ['am14s1']),
            **dict.fromkeys(('8800224', '1595693', '7304277', '1501251', '1964157', '2298389', '8718909', '7313565', '7331772', '9738561', '10955889', '10806891', '10943030', '8740601', '1664718', '8894798'), ['am5']),
            **dict.fromkeys(('2127230', '2344304', '1754208', '1962481', '1408801', '1962227', '2128611', '1599598', '1806753', '9737898'), ['am1']),
            **dict.fromkeys(('8795605', '1958648'), ['am15s1']),
            **dict.fromkeys(('1819960', '10182802', '9737415', '10280845', '2574782'), ['am6']),
            **dict.fromkeys(('1805304', '8877726'), ['a6c2']),
            **dict.fromkeys(('1427314'), ['am1', 'am8']),
            '1492241': ['a1s8c3'], '2248636': ['am10', 'am5'], '1642989': ['am10'], '8791727': ['am8'], '2473396': ['am5', 'am14s1'], '2369564': ['am11'], '7332327': ['a1s2c3'], '1817443': ['a3s1c1'], '7329332': ['am4'], '1454226': ['am5'],
            '9738451': ['am8'], '9736991': ['am8'], '9740471': ['am4'],
            # New Jersey: Daggett v. Kimmelman (districts), Dalia, Trupiano, Boyce Motor Lines, Carter v. Rafferty, Rennie v. Klein, Doe v. Barrington, Cipollone (preemption)
            **dict.fromkeys(('1878567', '1643769', '2143654', '1601460', '1620979', '1964585', '1379044', '2263801', '1652122', '2155690', '8899821', '1368171', '1482942', '1583198', '1493190', '1617061', '1607944', '1621750', '8727133', '2148957', '2420036', '2478021', '2529738', '2390135', '2480311', '1398594', '2145089', '2185792', '9800061', '9806573', '9811114', '9811048'), ['am14s1']),
            **dict.fromkeys(('8821085', '8733984', '1475388', '8787955', '1481451', '8705198', '1757002', '1648368', '1379391', '1882522', '1556325', '8743486', '2529769', '2468258', '9799897', '9811594'), ['am5']),
            **dict.fromkeys(('8838669', '2007887', '2157007', '10188425'), ['am1']),
            **dict.fromkeys(('8911109', '1595144', '1427084', '2180837', '7317508', '8730486'), ['am4']),
            **dict.fromkeys(('1737537', '1450161', '2339746'), ['a1s2c1']),
            **dict.fromkeys(('2146758', '1590606'), ['a1s8c3']),
            **dict.fromkeys(('8806137',), ['a1s8c3', 'am5']),
            **dict.fromkeys(('2005243',), ['a1s6c1']),
            **dict.fromkeys(('2397430',), ['am5', 'am1']),
            **dict.fromkeys(('1525692',), ['am6']),
            **dict.fromkeys(('2371530', '9806700'), ['a2s1c1']),
            **dict.fromkeys(('1742186',), ['am11']),
            # Northern Illinois: Jimenez v. Richardson, the Chicago police tests and schools, PASE v. Hannon, the abortion laws (Charles v. Carey, Zbaraz, Ragsdale), confinement without end, Batson, the labor board's judges
            **dict.fromkeys(('2344261', '1429393', '1654128', '2266588', '1664803', '1892022', '1818550', '1819111', '2270963', '2341059', '2301750', '8912605', '2379325', '2301369', '1418612', '2573596', '2500130', '2322519', '2466695', '2170434', '10178613', '9674235', '9678572', '1454779', '1367942', '1454413', '1449221', '1429192', '8714638', '8714511', '1907380', '1769082', '1754943', '1515213', '1525716', '2262588', '2568188', '9671678',), ['am14s1']),
            **dict.fromkeys(('1870811', '1870980', '2392490', '1974297', '1437743', '1607757', '9681031',), ['am1']),
            **dict.fromkeys(('1881013', '1645293',), ['am6']),
            **dict.fromkeys(('2306075',), ['am5']),
            **dict.fromkeys(('10584532',), ['am8']),
            **dict.fromkeys(('1733914',), ['a6c2']),
            **dict.fromkeys(('10179104', '10688233',), ['a2s1c1']),
            **dict.fromkeys(('1795388',), ['am14s1', 'am1']),
            # Western and Northern New York: Keyishian, the Buffalo schools, Fox, the Oneida and Cayuga land, Rock Royal, Mintz v. Baldwin, Ex parte Benedict, weddings in the pandemic
            '8761622': ['am1'], '8903344': ['am1'], '1632414': ['am1'], '2287435': ['am1'], '8708723': ['am1'], '1555002': ['am14s1'], '2148265': ['am14s1'], '1961341': ['am14s1'], '1479474': ['am14s1'], '2396284': ['am14s1'], '1793357': ['am14s1'], '2344944': ['am14s1'], '1762943': ['am14s1'], '9846484': ['am14s1'], '9895786': ['am5'], '9894952': ['am5'], '2593571': ['am5'], '1457106': ['a1s8c3'], '2484891': ['a1s8c3'], '2427232': ['a1s8c3'], '6787395': ['a1s8c3'], '8648674': ['a1s9c2'], '8881284': ['am10'],
            # Eastern New York: Boraas v. Belle Terre, Califano v. Goldfarb, Harris v. McRae, Board of Estimate v. Morris (districts), Kwong Hai Chew, Abel, the census, welfare and licence hearings
            '1404456': ['am14s1'], '1457102': ['am5', 'am14s1'], '2349351': ['am14s1'], '1458855': ['am14s1'], '1981990': ['am14s1'], '8788106': ['am14s1'], '1867946': ['am14s1'], '8791034': ['am14s1'], '2096020': ['am14s1'], '1425429': ['am14s1'], '1601875': ['am14s1'], '2245076': ['am14s1'],
            '8834384': ['am14s1'], '1979538': ['am14s1'], '1769526': ['am14s1'], '1424690': ['am14s1'], '1601592': ['am14s1'], '1571838': ['am14s1'], '2347700': ['am14s1'], '1389165': ['am14s1'], '1639837': ['am14s1'], '1897296': ['am14s1'],
            '1519924': ['am14s1'], '1613498': ['am14s1'], '1816195': ['am14s1'], '1402809': ['am14s1'], '1634148': ['am14s1'], '1490466': ['am14s1'], '8906694': ['am14s1'], '2252611': ['am14s1'], '9034181': ['am14s1'], '1425764': ['am14s1'],
            '8720287': ['am14s1'], '2269904': ['am14s1'], '1895214': ['am14s1'], '2346795': ['am14s1'], '1432333': ['am14s1'], '2576581': ['am14s1'], '2417310': ['am14s1'], '2370380': ['am14s1'], '2580443': ['am14s1'], '2316075': ['am14s1'],
            '2504137': ['am14s1'], '2507831': ['am14s1'], '2493870': ['am14s1'], '2493636': ['am14s1'], '2504315': ['am14s1'], '2431753': ['am14s1'], '2469175': ['am14s1'], '2142174': ['am14s1'], '2009353': ['am14s1'], '8769973': ['am14s1'],
            '1870003': ['am14s1'], '2468484': ['am14s1'], '2144947': ['am14s1'], '8716926': ['am14s1'], '7309208': ['am14s1'], '7315141': ['am14s1'], '7315063': ['am14s1'], '7313371': ['am14s1'], '7323719': ['am14s1'], '7332612': ['am14s1'],
            '9842289': ['am14s1'], '9840887': ['am14s1'], '9841850': ['am14s1'], '9845108': ['am14s1'], '9840824': ['am14s1'], '10896776': ['am14s1'], '10896310': ['am14s1'], '8751867': ['am5'], '8741899': ['am5'], '1874776': ['am5'],
            '1501698': ['am5'], '1669446': ['am5'], '1872999': ['am5'], '1769889': ['am5'], '2350370': ['am5'], '2354709': ['am5'], '1810428': ['am5'], '2387837': ['am5'], '1447348': ['am5'], '1681537': ['am5'],
            '1944548': ['am5'], '1467626': ['am5'], '2429313': ['am5'], '2533682': ['am5'], '2463088': ['am5'], '2493808': ['am5'], '2510585': ['am5'], '2415799': ['am5'], '1812376': ['am5'], '2363858': ['am5'],
            '2002322': ['am5'], '2344676': ['am4'], '8710338': ['am4'], '2567544': ['am4'], '8719099': ['am4'], '2367419': ['am1'], '8907188': ['am1'], '2594672': ['am1'], '9049026': ['am1'], '9839969': ['am1'],
            '10782516': ['am1'], '8722997': ['am1'], '1480885': ['a1s8c3'], '8889397': ['a1s8c3'], '2378107': ['a1s8c3'], '8766890': ['a1s8c3'], '2337884': ['a1s8c3'], '1597828': ['a6c2'], '2290293': ['a6c2'], '8806610': ['am6'],
            '9839211': ['am8'], '9841056': ['am8'], '1958038': ['a3s1'], '8718620': ['a1s2c3'],
            # Delaware: Evans v. Buchanan (Wilmington's schools), the legislative veto, quick takings of property, prisons
            **dict.fromkeys(('1893949', '1515427', '2091970', '1377712', '1444497', '1424669', '1620310', '1416055', '1416033', '1415726', '1420154', '2299292', '1797616', '8800222', '2339675', '8801207', '2347395', '1892543', '2368208', '1769475', '1811837', '1514960', '9031963', '2370777', '1665850', '1440275', '2137961', '1654111', '2412760', '2453917', '2563290', '8720117', '8723578', '8723775', '2319711', '2596806', '2427985', '8704330', '1523686',), ['am14s1']),
            **dict.fromkeys(('8766456', '8785474', '1665045', '2474499', '1687979',), ['am5']),
            **dict.fromkeys(('1683165', '8897671',), ['a1s7c3']),
            **dict.fromkeys(('1900417', '2268131',), ['a1s8c3']),
            **dict.fromkeys(('2127636',), ['a3s2c1']),
            **dict.fromkeys(('1572809', '2468210',), ['am1']),
            **dict.fromkeys(('2484004', '8714600', '8725412', '8721928', '1555434', '2346897',), ['am8']),
            **dict.fromkeys(('2114618',), ['am6']),
            **dict.fromkeys(('2143330',), ['am4']),
            **dict.fromkeys(('1871895', '2252014', '2081462',), ['am5']),
            **dict.fromkeys(('7332317',), ['am8']),
            **dict.fromkeys(('2138601', '1632322'), ['a6c2']),
            **dict.fromkeys(('2568471', '2449501'), ['a3s1c1']),
            '1975936': ['a1s8c3', 'am5'], '2246546': ['am1'], '2143796': ['am1'], '1743842': ['am15s1']}          # Massachusetts: Bose, Bellotti v. Baird, Mackey v. Montrym, Elgin, United States v. Butler, Hood, Costarelli


def flag_file(path):
    B, out = S.bc(), {}
    for r in read(path):
        t = S.op_text(r)
        f = B.finalize(analyze(t))
        i = str(r['id'])
        if i in REVIEWED:
            out[i] = [1, f[1], REVIEWED[i]] + f[3:] + [len(t), f[0]]
            continue
        if i in NOT_THIS:
            out[i] = [0] + f[1:] + [len(t), f[0]]
            continue
        out[i] = [keep(f, t, any('F. Supp' in c for c in r.get('cites') or []))] + f[1:] + [len(t), f[0]]
    return out


def do_flag(workers=4):
    from multiprocessing import Pool
    S.bc().load_sc()
    flags = {}
    with Pool(workers) as p:
        for d in p.imap_unordered(flag_file, sorted(files(), key=os.path.getsize, reverse=True)):
            flags.update(d)
    atomic_write(raw('flags.json'), dumps(flags))
    log(f"flag: {sum(v[0] for v in flags.values())} constitutional of {len(flags)}")


def do_sample(n, seed=1):
    B, flags, rnd = S.bc(), json.load(open(raw('flags.json'), encoding='utf-8')), random.Random(seed)
    yes = [i for i, v in flags.items() if v[0]]
    near = [i for i, v in flags.items() if not v[0] and v[6]]
    pick = [('flagged', i) for i in rnd.sample(yes, min(n, len(yes)))] + [('not flagged', i) for i in rnd.sample(near, min(n // 2, len(near)))]
    want, got = {i for _, i in pick}, {}
    for r in cases():
        if str(r['id']) in want:
            got[str(r['id'])] = r
    lines = []
    for lab, i in pick:
        r, v = got[i], flags[i]
        lines += [f"## [{lab}] {r['name']}, {r['cite'] or r['docket']} ({r['date']}, {r.get('st')}) score {v[1]} {v[2][:4]} id {i}", '']
        lines += ['> ' + s.replace('\n', ' ') for s in analyze(S.op_text(r), True).get('snips', [])[:4]] + ['']
    atomic_write(raw('sample.md'), '\n'.join(lines))
    log('sample:', len(pick))


# ---------------------------------------------------------------- appeals

RX_NO = re.compile(r"(?<![\d-])(?:\d ?: ?)?((?:19|20)?\d\d) ?-? ?(cv|cr|mc|ms|misc|crim|civ|ca|mj)\.? ?-? ?0*(\d{1,5})(?![\d/])", re.I)
RX_NO2 = re.compile(r"\b(Civil(?: Action| Case)?|Civ\.?(?: A(?:ction)?\.?)?|C\.? ?A\.?|Criminal(?: Action| Case)?|Crim\.?(?: Case)?|Cr\.?|Misc(?:ellaneous)?\.?(?: Action)?)[ .]*(?:Nos?\.?|Numbers?|#)?:? ?((?:19|20)?\d\d) ?[-–] ?0*(\d{1,5})(?![\d/])", re.I)
RX_MORE = re.compile(r"[,;&]? ?(?:and |& )?((?:19|20)?\d\d) ?[-–] ?0*(\d{1,5})(?![\d/-])")


def kind(k):
    k = k.lower()
    return 'cr' if k.startswith('cr') else 'mc' if k.startswith('m') else 'cv'


def numbers(s):
    """Case numbers in a caption or docket field, one way of writing them: '1:17-cv-02770', 'Civil Action No. 2017-2770', '17cv2770' -> 17cv2770"""
    s, out = re.sub(r'[‐‑–—]', '-', html.unescape(s or '')), set()
    for m in RX_NO.finditer(s):
        out.add(f'{m[1][-2:]}{kind(m[2])}{int(m[3])}')
    for m in RX_NO2.finditer(s):
        k, at = kind(m[1]), m.end()
        out.add(f'{m[2][-2:]}{k}{int(m[3])}')
        while (n := RX_MORE.match(s, at)):          # "Civil Action Nos. 78-1234, 78-1250"
            out.add(f'{n[1][-2:]}{k}{int(n[2])}')
            at = n.end()
    return out


RX_CITY_NO = re.compile(r"(?<![\d-])([1-9]) ?: ?((?:19|20)?\d\d) ?-? ?(cv|cr|mc|ms|misc|crim|civ|ca|mj)\.? ?-? ?0*(\d{1,5})(?![\d/])", re.I)


def offices(s):
    """{'19cv657': {'3'}}: the city before the colon in "3:19-cv-00657". Another city, or another district of the circuit, numbers its own cases."""
    out = {}
    for m in RX_CITY_NO.finditer(re.sub(r'[‐‑–—]', '-', html.unescape(s or ''))):
        out.setdefault(f'{m[2][-2:]}{kind(m[3])}{int(m[4])}', set()).add(m[1])
    return out


def other_district(head):
    """The appeals opinion names the trial court it reviews, and it is not this one"""
    m = re.findall(r'District Courts? for the ((?:Eastern|Western|Northern|Southern|Middle)? ?District of (?:West Virginia|(?:New|Virgin) \w+|\w+(?: Carolina)?))', re.sub(r'\s+', ' ', head), re.I)
    return bool(m) and not any(x.strip().lower() == CFG['short'].lower() for x in m)


def year_ok(no, date):
    y = int(no[:2])
    y += 1900 if y > 30 else 2000
    return y <= int(date[:4]) <= y + 25


OFFICES = set('nixon reagan clinton obama trump biden administrator director commissioner attorney general services warden chairman'.split())   # in many unrelated captions
STOP = set('united states america inc llc corp company co the of and in re ex rel et al v vs district columbia department dep dept secretary national '
           'american federal commission administration agency board association ass n committee international office us center for'.split())


def words(n):
    return {w for w in re.findall(r"[a-z]{3,}", (n or '').lower()) if w not in STOP}


VERB = {'affirm': 'affirmed', 'reverse': 'reversed', 'vacate': 'vacated'}
RX_END = re.compile(r"(?:So ordered|It is so ordered)\b|\bFor (?:all )?(?:the|these) (?:foregoing |above |stated |preceding )?reasons\b", re.I)
RX_WE = re.compile(r"(?<!if )(?<!whether )(?<!should )(?<!may )(?<!when )(?<!must )\b[Ww]e (?:therefore |accordingly |hereby |thus |now |also |must (?:therefore )?|agree and |consequently )?(affirm|reverse|vacate)\b")
RX_VERB = re.compile(r"(?<!would )(?<!to )(?<!could )(?<!not )(?<!may )(?<!might )(?<!should )(?<!can )(?<!generally )(?<!if we )(?<!whether we )\b(affirm|reverse|vacate)\b(?= (?:in part|the|its|that|this|and|on|his|her|their)\b|[,.])")
RX_DONE = re.compile(r"(?:^|[.”\"] ?)\s*(Affirmed|Reversed|Vacated)( and remanded|, and remanded)?\.", re.I)
RX_IS = re.compile(r"\b(?:judgments?|orders?|decisions?|rulings?|convictions?|dismissals?|injunctions?|sentences?)\b[^.;]{0,90}\b(?:is|are|be|is hereby|are hereby|is therefore|is accordingly) (?:hereby |therefore |accordingly |in all respects )?(affirmed|reversed|vacated)( and (?:the case (?:is )?)?remanded)?", re.I)


# the outcome read by hand, where one opinion decides two cases, or its last line says it another way: Watson v. Perry and Holmes, 124 F.3d 1126
OUTCOME = {'7052933': 'reversed', '3053141': 'affirmed in part, reversed in part', '3053886': 'affirmed in part, reversed in part', '10019716': 'reversed', '305938': 'reversed in part', '488574': 'reversed',
           # First Circuit: equally divided in United States v. Klubock, 832 F.2d 664, so the rule stood; Conley's 2002 panel opinion was withdrawn
           '496775': 'affirmed', '1490664': 'affirmed', '444353': 'affirmed in part, reversed in part', '450560': 'vacated', '200028': '',
           # Third Circuit: a dissent's words, or a mixed outcome; Finberg's is an order refusing to take the judgment back
           '292123': 'affirmed', '300435': 'affirmed', '393823': '', '8925346': 'affirmed in part, reversed in part', '312715': 'affirmed in part, reversed in part', '460325': 'affirmed in part, vacated in part', '10857025': 'affirmed in part, reversed in part', '742051': 'affirmed',
           # Fourth Circuit, from Maryland
           '6980762': 'reversed', '248387': 'affirmed', '272664': 'reversed', '398231': 'affirmed in part, reversed in part', '8925013': 'affirmed in part, reversed in part', '456202': 'reversed', '530283': 'reversed', '602808': 'affirmed in part, reversed in part', '765518': 'reversed',
           '1002898': 'affirmed in part, vacated in part', '2967510': 'affirmed in part, vacated in part', '8439379': 'affirmed in part, reversed in part', '1028418': 'affirmed in part, vacated in part', '988055': 'affirmed', '1036752': 'affirmed in part, vacated in part',
           '2808352': 'affirmed in part, reversed in part', '3173889': 'affirmed in part, vacated in part',
           '334469': 'reversed', '8915464': 'affirmed', '380767': 'affirmed in part, vacated in part',
           # Fourth Circuit
           '698336': 'affirmed in part, reversed in part', '489050': 'affirmed in part, vacated in part', '626097': 'affirmed in part, vacated in part', '431738': '', '774147': '',
           # Delaware
           '328503': 'affirmed', '301039': 'affirmed', '8972338': 'affirmed', '3009775': 'affirmed', '777548': 'affirmed', '1442483': 'affirmed', '1439143': 'affirmed', '3035115': 'affirmed', '4845709': 'affirmed', '7855996': 'affirmed', '9482441': 'affirmed', '361890': 'affirmed in part, reversed in part', '664896': 'affirmed in part, reversed in part', '775563': 'affirmed in part, reversed in part', '4248660': 'affirmed in part, reversed in part', '7015903': 'affirmed in part, vacated in part', '333193': 'affirmed in part, vacated in part', '494620': 'affirmed in part, vacated in part', '3010828': 'affirmed in part, vacated in part', '8504254': 'affirmed in part, vacated in part', '219043': 'reversed', '701317': 'vacated', '375914': 'reversed in part, vacated in part', '242933': '', '659331': '',
           # New Jersey
           '6997992': 'affirmed', '228257': 'affirmed', '284878': 'affirmed', '290844': 'affirmed', '292264': 'affirmed', '8116791': 'affirmed', '145483': 'affirmed', '624899': 'affirmed', '1040978': 'affirmed',
           '4584830': 'affirmed', '4906491': 'affirmed', '9236602': 'affirmed', '3014918': 'affirmed', '7038165': 'affirmed', '743677': 'affirmed', '2823502': 'affirmed', '10670037': 'affirmed', '10691426': 'affirmed',
           '9472505': 'affirmed', '10516833': 'affirmed', '10705912': 'affirmed', '10710493': 'affirmed', '6991845': 'reversed', '227102': 'reversed', '243090': 'reversed', '284505': 'reversed', '303817': 'reversed',
           '310172': 'reversed', '347419': 'reversed', '386025': 'reversed', '3009664': 'reversed', '3011488': 'reversed', '3013601': 'reversed', '8986761': 'reversed', '325570': 'vacated', '465176': 'vacated', '3009871': 'vacated',
           '761248': 'vacated', '604136': 'vacated', '9003993': 'vacated', '10669249': 'vacated', '1425041': 'affirmed in part, reversed in part', '3009527': 'affirmed in part, reversed in part',
           '3011176': 'affirmed in part, reversed in part', '8968601': 'affirmed in part, reversed in part', '691321': 'affirmed in part, reversed in part', '334221': 'affirmed in part, reversed in part',
           '3009548': 'affirmed in part, vacated in part', '683142': 'affirmed in part, vacated in part', '9437468': 'affirmed in part, vacated in part', '520997': 'affirmed in part, vacated in part',
           '3010581': 'affirmed in part, vacated in part', '3011299': 'affirmed in part, vacated in part', '8475798': 'affirmed in part, vacated in part', '10754157': '',
           '256521': 'affirmed', '318245': 'affirmed', '8460535': 'affirmed', '612572': 'affirmed', '10041457': 'affirmed', '10670721': 'affirmed', '493227': 'affirmed', '463744': 'vacated', '399428': 'vacated', '3020708': 'vacated', '6445114': 'vacated', '9421043': 'vacated', '480185': 'reversed', '10969119': 'reversed', '299372': 'affirmed in part, reversed in part', '317158': 'affirmed in part, reversed in part', '10974707': 'affirmed in part, reversed in part', '3010914': 'affirmed in part, reversed in part', '678506': 'affirmed in part, reversed in part', '3009939': 'affirmed in part, reversed in part',
           # Western and Northern New York
           '8765537': 'affirmed', '8806906': 'affirmed', '8829550': 'affirmed', '6947878': 'affirmed', '6983990': 'affirmed', '6986826': 'affirmed', '6986913': 'affirmed', '6989862': 'affirmed', '1476686': 'affirmed',
           '247255': 'affirmed', '248507': 'affirmed', '248941': 'affirmed', '308709': 'affirmed', '328473': 'affirmed', '343396': 'affirmed', '452071': 'affirmed', '453599': 'affirmed', '558581': 'affirmed',
           '582556': 'affirmed', '7077443': 'affirmed', '771327': 'affirmed', '791668': 'affirmed', '8439078': 'affirmed', '8644951': 'affirmed', '8489492': 'affirmed', '8493758': 'affirmed', '216352': 'affirmed',
           '805464': 'affirmed', '807960': 'affirmed', '810551': 'affirmed', '816412': 'affirmed', '8442756': 'affirmed', '4528415': 'affirmed', '4635929': 'affirmed', '4774213': 'affirmed', '4834256': 'affirmed',
           '6618991': 'affirmed', '9508562': 'affirmed', '8850082': 'affirmed', '8878788': 'affirmed', '8844790': 'affirmed', '6956409': 'affirmed', '6991343': 'affirmed', '1544687': 'affirmed', '227205': 'affirmed',
           '229841': 'affirmed', '233040': 'affirmed', '241133': 'affirmed', '247231': 'affirmed', '263568': 'affirmed', '289089': 'affirmed', '470969': 'affirmed', '471050': 'affirmed', '471770': 'affirmed',
           '513936': 'affirmed', '517599': 'affirmed', '669101': 'affirmed', '745480': 'affirmed', '7065996': 'affirmed', '7075010': 'affirmed', '769836': 'affirmed', '780236': 'affirmed', '1462763': 'affirmed',
           '8687680': 'affirmed', '8487442': 'affirmed', '8490039': 'affirmed', '1360512': 'affirmed', '222670': 'affirmed', '3177821': 'affirmed', '4501263': 'affirmed', '4884701': 'affirmed', '6463220': 'affirmed',
           '7863009': 'affirmed', '10265654': 'affirmed', '10597391': 'affirmed', '10626660': 'affirmed', '10637707': 'affirmed', '10746604': 'affirmed', '7121905': 'affirmed', '8628780': 'affirmed', '2735549': 'affirmed',
           '8785859': 'affirmed', '8775729': 'reversed', '1567319': 'reversed', '1472707': 'reversed', '6993110': 'reversed', '7001409': 'reversed', '235179': 'reversed', '247561': 'reversed', '317754': 'reversed',
           '339055': 'reversed', '8919346': 'reversed', '411308': 'reversed', '449465': 'reversed', '677839': 'reversed', '2718470': 'reversed', '5287761': 'reversed', '10143247': 'reversed', '6947837': 'reversed',
           '246858': 'reversed', '402071': 'reversed', '8844140': 'reversed', '1473859': 'reversed', '1545219': 'reversed', '229789': 'reversed', '249195': 'reversed', '251836': 'reversed', '263076': 'reversed',
           '287640': 'reversed', '532039': 'reversed', '540786': 'reversed', '557787': 'reversed', '755543': 'reversed', '772076': 'reversed', '778295': 'reversed', '8447199': 'reversed', '786701': 'reversed',
           '788818': 'reversed', '3006': 'reversed', '8442709': 'reversed', '5175584': 'reversed', '367238': 'vacated', '436229': 'vacated', '447943': 'vacated', '7027469': 'vacated', '667180': 'vacated',
           '712085': 'vacated', '7077137': 'vacated', '768316': 'vacated', '7086486': 'vacated', '7102745': 'vacated', '619971': 'vacated', '4661910': 'vacated', '9421439': 'vacated', '9425031': 'vacated',
           '746858': 'vacated', '250856': 'vacated', '489508': 'vacated', '759229': 'vacated', '767845': 'vacated', '8445251': 'vacated', '784354': 'vacated', '791776': 'vacated', '793012': 'vacated',
           '8644114': 'vacated', '8498127': 'vacated', '8442105': 'vacated', '4864399': 'vacated', '4967360': 'vacated', '9472011': 'vacated', '10298200': 'vacated', '10641091': 'vacated', '8478146': 'vacated',
           '237222': 'affirmed in part, reversed in part', '7016041': 'affirmed in part, reversed in part', '245810': 'affirmed in part, reversed in part', '354223': 'affirmed in part, reversed in part', '564974': 'affirmed in part, reversed in part', '675099': 'affirmed in part, reversed in part', '719602': 'affirmed in part, reversed in part', '7107589': 'affirmed in part, reversed in part', '782709': 'affirmed in part, reversed in part',
           '782842': 'affirmed in part, reversed in part', '8624593': 'affirmed in part, reversed in part', '8441572': 'affirmed in part, reversed in part', '8441814': 'affirmed in part, reversed in part', '4534331': 'affirmed in part, reversed in part', '8442417': 'affirmed in part, reversed in part', '4876176': 'affirmed in part, reversed in part', '303419': 'affirmed in part, reversed in part', '451885': 'affirmed in part, reversed in part',
           '492361': 'affirmed in part, reversed in part', '699835': 'affirmed in part, reversed in part', '467547': 'affirmed in part, reversed in part', '254541': 'affirmed in part, reversed in part', '8934125': 'affirmed in part, reversed in part', '455863': 'affirmed in part, reversed in part', '484940': 'affirmed in part, reversed in part', '555437': 'affirmed in part, reversed in part', '8999043': 'affirmed in part, reversed in part',
           '604129': 'affirmed in part, reversed in part', '664048': 'affirmed in part, reversed in part', '7041842': 'affirmed in part, reversed in part', '7058310': 'affirmed in part, reversed in part', '7077540': 'affirmed in part, reversed in part', '7078725': 'affirmed in part, reversed in part', '784473': 'affirmed in part, reversed in part', '786895': 'affirmed in part, reversed in part', '8474971': 'affirmed in part, reversed in part',
           '1303724': 'affirmed in part, reversed in part', '10034590': 'affirmed in part, reversed in part', '543074': 'affirmed in part, vacated in part', '557992': 'affirmed in part, vacated in part', '679961': 'affirmed in part, vacated in part', '740475': 'affirmed in part, vacated in part', '7061392': 'affirmed in part, vacated in part', '8437629': 'affirmed in part, vacated in part', '784890': 'affirmed in part, vacated in part',
           '8466638': 'affirmed in part, vacated in part', '8439131': 'affirmed in part, vacated in part', '793140': 'affirmed in part, vacated in part', '2601': 'affirmed in part, vacated in part', '810124': 'affirmed in part, vacated in part', '811430': 'affirmed in part, vacated in part', '814115': 'affirmed in part, vacated in part', '875349': 'affirmed in part, vacated in part', '2652741': 'affirmed in part, vacated in part',
           '4757339': 'affirmed in part, vacated in part', '9427499': 'affirmed in part, vacated in part', '9470470': 'affirmed in part, vacated in part', '9479141': 'affirmed in part, vacated in part', '519975': 'affirmed in part, vacated in part', '791025': 'affirmed in part, vacated in part', '717549': 'affirmed in part, vacated in part', '587587': 'affirmed in part, vacated in part', '7041371': 'affirmed in part, vacated in part',
           '7062778': 'affirmed in part, vacated in part', '7089098': 'affirmed in part, vacated in part', '7090177': 'affirmed in part, vacated in part', '773519': 'affirmed in part, vacated in part', '775203': 'affirmed in part, vacated in part', '2463': 'affirmed in part, vacated in part', '1040544': 'affirmed in part, vacated in part', '8442612': 'affirmed in part, vacated in part', '10160608': 'affirmed in part, vacated in part',
           '10356512': 'affirmed in part, vacated in part', '10839743': 'affirmed in part, vacated in part', '672855': 'affirmed in part, vacated in part', '9414965': 'reversed in part, vacated in part', '4769391': 'reversed in part, vacated in part', '10182089': 'reversed in part, vacated in part', '7079091': 'reversed in part, vacated in part', '522169': 'reversed in part', '8782814': 'affirmed',
           '8848886': 'affirmed', '6937396': 'affirmed', '6942324': 'affirmed', '6944726': 'affirmed', '6948089': 'affirmed', '6951627': 'affirmed', '6959832': 'affirmed', '6959838': 'affirmed', '6967759': 'affirmed',
           '6968139': 'affirmed', '6970985': 'affirmed', '6970954': 'affirmed', '6982985': 'affirmed', '6983079': 'affirmed', '6985884': 'affirmed', '6989409': 'affirmed', '6998321': 'affirmed', '7007447': 'affirmed',
           '226048': 'affirmed', '225873': 'affirmed', '226732': 'affirmed', '233931': 'affirmed', '234129': 'affirmed', '236541': 'affirmed', '699750': 'affirmed', '7121065': 'affirmed', '8882371': 'affirmed',
           '8784554': 'affirmed', '6943071': 'affirmed', '6944988': 'affirmed', '6947926': 'affirmed', '6960703': 'affirmed', '6976171': 'affirmed', '6982432': 'affirmed', '6982794': 'affirmed', '6984670': 'affirmed',
           '6985621': 'affirmed', '7000563': 'affirmed', '235290': 'affirmed', '236491': 'affirmed', '236707': 'affirmed', '238848': 'affirmed', '241390': 'affirmed', '7013931': 'affirmed', '241951': 'affirmed',
           '244563': 'affirmed', '249299': 'affirmed', '294515': 'affirmed', '411864': 'affirmed', '695660': 'affirmed', '7083766': 'affirmed',
           # Northern Illinois
           **dict.fromkeys(('274783', '286666', '307694', '359491', '424077', '451583', '479414', '540064', '593347', '723805', '9448342', '790004', '3003614', '8441485', '4738300', '707180', '691356', '657342', '571105'), 'affirmed'),
           **dict.fromkeys(('1478283', '262836', '290689', '300351', '8900041', '300395', '329975', '355171', '358141', '402149', '440485', '456363', '8968510', '505882', '566369', '779875'), 'reversed'),
           **dict.fromkeys(('316087', '608119', '1194682', '723816', '758070'), 'vacated'),
           **dict.fromkeys(('317828', '8906642', '320323', '323868', '329158', '410416', '436135', '474052', '493646', '535292', '546279', '8998962', '562670', '659359', '744790', '2996909', '1352282', '222688', '2708362', '8443136', '8443624', '4639590', '4781372'), 'affirmed in part, reversed in part'),
           **dict.fromkeys(('595530', '4460332', '8439758', '4777539'), 'affirmed in part, vacated in part'),
           **dict.fromkeys(('10653266', '4530219', '493296', '336359'), 'affirmed'),
           **dict.fromkeys(('305607', '8901840', '393882'), 'reversed'),
           **dict.fromkeys(('150635', '2997150', '321359', '418032', '7048941', '784824'), ''),
           **dict.fromkeys(('10732093', '2994478', '2995005', '4770446', '4850989', '4864402', '4888555', '673825', '796269', '800068', '9496934', '667167'), 'affirmed in part, reversed in part'),
           **dict.fromkeys(('3000830', '314221', '415389', '472635', '476704'), 'affirmed in part, vacated in part'),
           # Eastern New York
           '6945034': 'affirmed', '228285': 'affirmed', '242977': 'affirmed', '7017437': 'affirmed', '249045': 'affirmed', '252560': 'affirmed', '259119': 'affirmed', '291569': 'affirmed', '293248': 'affirmed', '294545': 'affirmed', '297159': 'affirmed', '320588': 'affirmed', '324967': 'affirmed', '8923169': 'affirmed', '442868': 'affirmed', '509285': 'affirmed', '511577': 'affirmed', '513192': 'affirmed', '526047': 'affirmed', '557994': 'affirmed', '654592': 'affirmed', '7034580': 'affirmed', '766482': 'affirmed', '768550': 'affirmed', '7085469': 'affirmed', '780480': 'affirmed', '782206': 'affirmed', '783403': 'affirmed', '784763': 'affirmed', '788725': 'affirmed', '8463697': 'affirmed', '795608': 'affirmed', '8644030': 'affirmed', '2653': 'affirmed', '2630': 'affirmed', '8676110': 'affirmed', '8491515': 'affirmed', '8491527': 'affirmed', '2451': 'affirmed', '257': 'affirmed', '145309': 'affirmed', '151052': 'affirmed', '3164642': 'affirmed', '4344980': 'affirmed', '4431697': 'affirmed', '4640617': 'affirmed', '4644808': 'affirmed', '4658449': 'affirmed', '4889493': 'affirmed', '6449294': 'affirmed', '9373171': 'affirmed', '9411464': 'affirmed', '10339943': 'affirmed', '10364429': 'affirmed', '10661588': 'affirmed', '285928': 'reversed', '298604': 'reversed', '327141': 'reversed', '346576': 'reversed', '588173': 'reversed', '597426': 'reversed', '7035012': 'reversed', '734117': 'reversed', '739906': 'reversed', '769503': 'reversed', '770710': 'reversed', '7083932': 'reversed', '790405': 'reversed', '4632223': 'reversed', '9766988': 'reversed', '317776': 'vacated', '403769': 'vacated', '437630': 'vacated', '445580': 'vacated', '7037182': 'vacated', '1920': 'vacated', '8438832': 'vacated', '8443903': 'vacated', '7852695': 'vacated', '361255': 'affirmed in part, reversed in part', '8920942': 'affirmed in part, reversed in part', '391014': 'affirmed in part, reversed in part', '432007': 'affirmed in part, reversed in part', '539812': 'affirmed in part, reversed in part', '771574': 'affirmed in part, reversed in part', '2707': 'affirmed in part, reversed in part', '804401': 'affirmed in part, reversed in part', '2802547': 'affirmed in part, reversed in part', '4413795': 'affirmed in part, reversed in part', '4764136': 'affirmed in part, reversed in part', '10784628': 'affirmed in part, reversed in part', '248932': 'affirmed in part, vacated in part', '437629': 'affirmed in part, vacated in part', '557792': 'affirmed in part, vacated in part', '664638': 'affirmed in part, vacated in part', '718194': 'affirmed in part, vacated in part', '730074': 'affirmed in part, vacated in part', '755383': 'affirmed in part, vacated in part', '7079141': 'affirmed in part, vacated in part', '783829': 'affirmed in part, vacated in part', '8456602': 'affirmed in part, vacated in part', '789878': 'affirmed in part, vacated in part', '796834': 'affirmed in part, vacated in part', '1386323': 'affirmed in part, vacated in part', '8482622': 'affirmed in part, vacated in part', '605': 'affirmed in part, vacated in part', '2320756': 'affirmed in part, vacated in part', '218592': 'affirmed in part, vacated in part', '800656': 'affirmed in part, vacated in part', '4318296': 'affirmed in part, vacated in part', '776874': 'reversed in part, vacated in part', '1462747': 'reversed in part, vacated in part', '10714773': 'reversed in part, vacated in part',
           # Third Circuit, from Middle and Western Pennsylvania: read by hand where the usual words were not found or pulled both ways
           '1547377': 'affirmed', '7001062': 'affirmed', '7003761': 'affirmed', '225307': 'affirmed', '231453': 'affirmed', '237218': 'affirmed', '7016102': 'affirmed', '255926': 'affirmed', '260696': 'affirmed', '268537': 'affirmed', '274622': 'affirmed', '275522': 'affirmed', '275935': 'affirmed', '279375': 'affirmed', '284134': 'affirmed', '303523': 'affirmed', '304164': 'affirmed', '305815': 'affirmed', '313017': 'affirmed', '370523': 'affirmed', '385839': 'affirmed', '416454': 'affirmed', '441848': 'affirmed', '506676': 'affirmed', '510623': 'affirmed', '526448': 'affirmed', '700766': 'affirmed', '1354990': 'affirmed', '3014041': 'affirmed', '3020661': 'affirmed', '1405624': 'affirmed', '4440774': 'affirmed', '4645602': 'affirmed', '4670818': 'affirmed', '4789133': 'affirmed', '4836855': 'affirmed', '4848173': 'affirmed', '4853280': 'affirmed', '4891023': 'affirmed', '9483192': 'affirmed', '362786': 'affirmed', '231452': 'reversed', '288008': 'reversed', '298831': 'reversed', '311432': 'reversed', '8926116': 'reversed', '409036': 'reversed', '8934064': 'reversed', '459904': 'reversed', '3011530': 'reversed', '3014771': 'reversed', '152177': 'reversed', '176375': 'reversed', '219213': 'reversed', '9488671': 'reversed', '10638670': 'reversed', '226198': 'vacated', '245496': 'vacated', '279146': 'vacated', '312977': 'vacated', '320970': 'vacated', '426265': 'vacated', '558975': 'vacated', '3011133': 'vacated', '9502837': 'vacated', '10081710': 'vacated', '10670722': 'vacated', '10945910': 'vacated', '10985988': 'vacated', '266463': 'affirmed in part, reversed in part', '400096': 'affirmed in part, reversed in part', '451536': 'affirmed in part, reversed in part', '474506': 'affirmed in part, reversed in part', '8955561': 'affirmed in part, reversed in part', '8982085': 'affirmed in part, reversed in part', '8994311': 'affirmed in part, reversed in part', '583600': 'affirmed in part, reversed in part', '3010345': 'affirmed in part, reversed in part', '3011038': 'affirmed in part, reversed in part', '3011742': 'affirmed in part, reversed in part', '3012168': 'affirmed in part, reversed in part', '3012877': 'affirmed in part, reversed in part', '3013889': 'affirmed in part, reversed in part', '3017046': 'affirmed in part, reversed in part', '3016922': 'affirmed in part, reversed in part', '3021517': 'affirmed in part, reversed in part', '1316070': 'affirmed in part, reversed in part', '175018': 'affirmed in part, reversed in part', '2653745': 'affirmed in part, reversed in part', '4245556': 'affirmed in part, reversed in part', '4547273': 'affirmed in part, reversed in part', '4663472': 'affirmed in part, reversed in part', '7860961': 'affirmed in part, reversed in part', '9449712': 'affirmed in part, reversed in part', '10460908': 'affirmed in part, reversed in part', '304405': 'affirmed in part, vacated in part', '330570': 'affirmed in part, vacated in part', '370285': 'affirmed in part, vacated in part', '420916': 'affirmed in part, vacated in part', '447604': 'affirmed in part, vacated in part', '505504': 'affirmed in part, vacated in part', '507100': 'affirmed in part, vacated in part', '527799': 'affirmed in part, vacated in part', '540337': 'affirmed in part, vacated in part', '566517': 'affirmed in part, vacated in part', '577683': 'affirmed in part, vacated in part', '3011781': 'affirmed in part, vacated in part', '1269759': 'affirmed in part, vacated in part', '146300': 'affirmed in part, vacated in part', '219957': 'affirmed in part, vacated in part', '4680681': 'affirmed in part, vacated in part'}
WRONG_CITE = {'200028', '200371'}                    # CourtListener gives Conley's later appeals the citation of the first, 249 F.3d 38


def outcome(r):
    if not SINCE or str(r['id']) in OUTCOME:
        return outcome_plain(r)
    if (KEY == 'mdd' or NYS or CHI) and any(re.search(r'DISMISSED|MODIFIED', m[0]) and 'AFF' in m[0] for o in r['ops'] for m in RX_CAPS.finditer(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', o.get('text') or '')))):
        return ''                                      # "AFFIRMED IN PART, DISMISSED IN PART"
    return outcome_plain(r) or (last_line(r) or CHI and seventh(r) or '' if (KEY == 'mdd' or NYS or CHI) else will_be(r))


RX_WILL = re.compile(r"\b(?:judgments?|orders?|decisions?)(?: of (?:conviction|sentence|the [Dd]istrict [Cc]ourt|the court below))?(?: (?:dismissing|granting|denying) the [a-z ]{4,30})? will (?:therefore |accordingly |thus )?be (affirmed|reversed|vacated)\b(?! (?:in |as |insofar|except|with respect|without prejudice))")


def will_be(r):
    """The Third Circuit's own last line, "The judgment of the district court will be affirmed.", with footnotes after it; '' if any other word of the kind stands in the opinion"""
    t = ' '.join(re.sub(r'\s+', ' ', S.bc().clean_text(o.get('text') or '')) for o in r['ops'] if o.get('type') in S.bc().LEAD)
    done = {m[1] for m in RX_WILL.finditer(t)}
    we = {m[1].lower() for m in re.finditer(r"\b[Ww]e (?:will |shall |therefore |thus |must |accordingly |also |would )*(affirm|reverse|vacate)\b", t)}
    if len(done) != 1 or any(not next(iter(done)).startswith(w) for w in we) or re.search(r'\b(?:judgments?|orders?)\b[^.;]{0,120}\b(?:in part|insofar as|in all other respects)\b', t) or re.search(r'(?i)\bdissent(?:ing)?\b', t[-len(t) // 2:]) and len(t) > 0 and not any(o.get('type') == '020lead' for o in r['ops']):
        return ''
    return done.pop()


PARTS = r'(?:AFFIRMED|REVERSED|VACATED|DISMISSED|REMANDED)'
RX_CAPS = re.compile(r"\b" + PARTS + r"\b(?:,? (?:AND |IN PART|" + PARTS + r"|AS MODIFIED|WITH INSTRUCTIONS)\b ?|[,;])*")
RX_LAST = re.compile(r"(?:^|[.”\"\]] |[.”\"\]] ?\d{1,3} )(Affirmed|Reversed)(?: and remanded)?\. ?(?=\d|\.|\*|$)")


def last_line(r):
    """The Fourth Circuit's own last line in capitals ("AFFIRMED IN PART, VACATED IN PART, AND REMANDED"), or "Affirmed." with footnotes after it;
    '' where the opinion has another such line, or its "we affirm", "we reverse" or "we vacate" says something else"""
    t = ' '.join(re.sub(r'\s+', ' ', S.bc().clean_text(o.get('text') or '')) for o in r['ops'] if o.get('type') in S.bc().LEAD)
    seen = {re.sub(r'[ ,;]+$', '', m[0]) for m in RX_CAPS.finditer(t)}
    said = {VERB[m[1].lower()] for m in re.finditer(r"\b[Ww]e (?:will |shall |therefore |thus |must |accordingly |also |now )*(affirm|reverse|vacate)\b", t)}
    if not seen:
        done = {m[1].lower() for m in RX_LAST.finditer(t)}
        return done.pop() if len(done) == 1 and said <= done and not re.search(r'(?i)\bin part\b', t) else ''
    if len(seen) != 1 or 'MODIFIED' in (w := seen.pop()) or 'DISMISSED' in w:
        return ''
    got = [v for v in VERB.values() if v.upper() in w]
    if 'IN PART' not in w:
        return got[0] if len(got) == 1 and said <= set(got) else ''
    return f'{got[0]} in part, {got[1]} in part' if len(got) == 2 and got[0] == 'affirmed' and said <= set(got) else ''


RX_CAPITALS = re.compile(r"\b(AFFIRM|REVERSE|VACATE)D?\b(.{0,60})|\b(DISMISS|MODIF)")
RX_SHUT = re.compile(r"(?:^|[.”\")] |\b(?:judgments?|orders?|decisions?|convictions?|dismissal|denial)\b[^.;]{0,120}\b(?:is|are) (?:therefore |accordingly |hereby |thus )?)([Aa]ffirmed|[Rr]eversed|[Vv]acated)\b(?: and remanded)?[^.;]{0,40}\.(?=.{0,400}$)")


def seventh(r):
    """The Seventh Circuit's own closing words: "we AFFIRM the judgment", or "The judgment is, therefore, reversed." near the end; '' where the
    opinion has two such verbs, a "dismiss" in capitals or an "in part" after one"""
    t = ' '.join(re.sub(r'\s+', ' ', S.bc().clean_text(o.get('text') or '')) for o in r['ops'] if o.get('type') in S.bc().LEAD).replace('ﬃ', 'ffi').replace('ﬀ', 'ff').replace('- ', '- ')
    said = {VERB[m[1].lower()] for m in re.finditer(r"\b[Ww]e (?:will |shall |therefore |thus |must |accordingly |also |now |hereby |would )*(affirm|reverse|vacate)\b", t)}
    caps = list(RX_CAPITALS.finditer(t))
    got = {VERB[m[1].lower()] for m in caps if m[1]}
    if any(m[3] or re.search(r'(?i)\bin part\b|\bpart\b', m[2]) for m in caps) or re.search(r'(?i)\b(?:affirm|revers|vacat)\w*[^.;]{0,80} in part\b', t[-1500:]):
        return ''
    if not caps:
        got = {m[1].lower() for m in RX_SHUT.finditer(t)}
        if not got and len(said) == 1 and re.search(r"\b[Ww]e (?:\w+ )?(?:affirm|reverse|vacate)\b[^.]{0,120}\.(?=.{0,200}$)", t):
            got = set(said)
    return got.pop() if len(got) == 1 and said <= got else ''


def outcome_plain(r):
    """What the appeals court did, only where its own disposing words are plain: 'affirmed', 'reversed', 'vacated', 'affirmed in part,
    reversed in part'. '' for anything else. Read from the closing lines ("For the foregoing reasons ...", "So ordered") and the court's "we affirm"."""
    if str(r['id']) in OUTCOME:
        return OUTCOME[str(r['id'])]
    lead = next((o for o in r['ops'] if o.get('type') in S.bc().LEAD), None)
    if not lead or not lead.get('text'):
        return ''
    t = re.sub(r'\s+', ' ', S.bc().clean_text(lead['text']))
    if KEY != 'dcd' and len(t) < 900:                  # a line in a table of decisions without opinions: "No. 76-1353 ... AFFIRMED"
        w = {x.lower() for x in re.findall(r'\b(AFFIRMED|REVERSED|VACATED)\b', t)}
        if len(w) == 1 and not re.search(r'(?i)in part|DISMISSED', t):
            return w.pop()
        if THIRD and re.search(r'\d Affirmed\.$', t.strip()):
            return 'affirmed'
    near = [t[-500:]]
    for m in RX_END.finditer(t, len(t) // 4):
        near.append(t[max(0, m.start() - 450):m.start()] if 'rdered' in m[0] else t[m.start():m.end() + 350])
    got, part = set(), set()
    for w in near:
        for rx in (RX_DONE, RX_IS, RX_WE):
            for m in rx.finditer(w):
                v = re.sub('d$', '', m[1].lower())
                v = {'affirme': 'affirm'}.get(v, v)
                (part if re.match(r'[^.;]{0,60} in part|, in part', w[m.end():]) else got).add(v)
    # every "affirm the ..." and "reverse the ..." of the court's own in the whole opinion must say the same, or the label would hide half a ruling
    said = {}
    for m in RX_VERB.finditer(t):
        said.setdefault(m[1].lower(), []).append(t[m.start():m.end() + 160])
    after = ' '.join(x for L in said.values() for x in L)
    if re.search(r'\bin part\b', after) or part:
        both = {v for v, L in said.items() if any(re.match(r'\w+[^.;]{0,60}\bin part\b', x) for x in L)} | part
        return ', '.join(f'{VERB[v]} in part' for v in ('affirm', 'reverse', 'vacate') if v in both) if len(both) == 2 and 'affirm' in both and set(said) <= both else ''
    got = got or set(said)
    if len(got) != 1 or set(said) - got or re.search(r'\b(?:on|as to|with respect to|regarding) (?:those|that|these|this|the \w+|his|her|their|one|two|count)\b[^.]{0,20}\b(?:counts?|claims?|issues?|charges?|surcharges)\b', after):
        return ''
    return VERB[got.pop()]


def site_circuit():
    """{CourtListener id: [court, year, name, cite]} of the appeals court's decisions this site has"""
    out = {}
    for f in glob.glob(f'docs/data/circuit-index/{UP}-*.js'):
        s = open(f, encoding='utf-8').read()
        for e in json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';')):
            out[str(e['i'])] = e
    return out


def slim_down(path):
    return [(str(r['id']), r['date'], r['name'], r.get('full') or '', r.get('docket') or '') for r in read(path)]


def slim_up(path):
    out = []
    for a in read(path, UP):
        head = ' '.join([a['dk'].get('below') or '', a.get('hm') or ''] + [(o.get('text') or '')[:9000] for o in a['ops'][:1]])
        plain = re.sub(r'<[^>]+>', ' ', head)[:16000]
        nos = set() if LATER and other_district(plain) else numbers(plain)
        fed = [c for c in a['cites'] if re.search(r"\d F\.(?:2d|3d|4th)? \d|F\. App'x", c)]
        out.append((str(a['id']), a['date'], a['name'], a.get('full') or '', nos, list(a.get('to') or {}),
                    fed[0] if fed else '', outcome(a) if nos or a.get('to') else '', a.get('st') or '', offices(plain) if LATER else {}))
    return out


# read by hand: the two air disasters of 1983 and 1988; the same plaintiff's other suits; other plaintiffs against the same official
NOT_APPEAL = {('1433222', '436239'), ('1523034', '676493'), ('8756474', '1312511'), ('8756688', '1312511'), ('2498757', '1312511'), ('8720452', '868771'), ('8712524', '868771'), ('2022104', '7121905'), ('2316066', '7175841'), ('8722709', '699835'), ('2357221', '151783'), ('8715069', '807417'), ('7308889', '2830269'), ('7317905', '8443237'), ('2267293', '7121065'),   # Western and Northern New York
              ('2570863', '788815'), ('2493613', '788815'), ('2463207', '788815'), ('2493380', '788815'), ('8753296', '788815'), ('2528192', '788815'), ('2574316', '788815'), ('2574246', '788815'), ('2570863', '8458367'), ('2463207', '8458367'),      # Eastern New York: one docket number for many prisoners' cases
              ('1362128', '687748'), ('9734979', '10654927'), ('9733742', '10654927'), ('2510809', '200598'), ('1967512', '679962'), ('1738050', '310763'), ('2523027', '7110805'), ('1749052', '271897'), ('8806714', '8908758'), ('7306970', '855520'), ('1813239', '7080751'),
              ('2541952', '149265'), ('1593688', '762025'), ('1455658', '762025'), ('8720806', '8442065'),
              ('1949656', '8622535'), ('1949656', '1024059'), ('1949656', '8495432'), ('2453678', '1021535'), ('1429657', '8475049'), ('2415532', '8475049'), ('2492531', '8467646'), ('2115437', '8480231'), ('2474339', '2797011'), ('7319704', '8696848'),
              ('8795327', '301090'), ('2133557', '329490'), ('9046625', '695772'), ('9046043', '695772'),
              # a co-defendant's appeal in United States v. Conley; a fee dispute under one of the Phar-Mor numbers
              ('1361526', '708370'), ('1681629', '708370'), ('1681291', '708370'), ('8725845', '708370'), ('8719207', '708370'), ('8725848', '708370'), ('1396266', '708370'), ('8725844', '708370'), ('8725846', '708370'), ('1917539', '3011133')}


def one_each(L):
    """The same appeal filed twice within two months (the slip opinion, then the corrected one) is one entry: the one on this site, or with a citation."""
    res = []
    for x in L:
        b = res[-1] if res else None
        near = b and (datetime.date.fromisoformat(x[1]) - datetime.date.fromisoformat(b[1])).days <= 60
        if near and words(x[2]) & words(b[2]) and (x[3] == b[3] or not (x[3] and b[3])):
            keep, drop = (b, x) if (not b[6], not b[3]) <= (not x[6], not x[3]) else (x, b)
            keep[3], keep[4], keep[5] = keep[3] or drop[3], keep[4] or drop[4], min(keep[5], drop[5])
            res[-1] = keep
        else:
            res.append(x)
    return res


def do_appeals():
    """Appeals decision <- the case below. By the case number the appeals opinion prints ("No. 1:17-cv-02770"), with a party in common;
    or because the opinion cites the district court's decision (CourtListener's link), followed within four years, and shares a party whose
    name is not in many cases ("Obama", "Holder"), unless both print case numbers and none agrees.
    appeals.json: {district decision: [[appeal id, date, name, cite, outcome, how 'n' number / 'c' cites it, on this site 0/1, year, status], ...]}"""
    from multiprocessing import Pool
    big = lambda L: sorted(L, key=os.path.getsize, reverse=True)  # noqa: E731
    with Pool(4) as p:
        down = [x for L in p.imap_unordered(slim_down, big(files())) for x in L]
        up = [x for L in p.imap_unordered(slim_up, big(files(UP))) for x in L]
    by_no, meta, often, own, suing, city = collections.defaultdict(set), {}, collections.defaultdict(set), {}, {}, {}
    for i, date, name, full, docket in down:
        meta[i] = (date, words(name), words(name) | words(full))
        own[i] = numbers(docket)
        city[i] = offices(docket) if LATER else {}
        suing[i] = words(re.split(r' v\. ', name)[0]) - OFFICES if ' v. ' in name else set()
        for n in own[i]:
            if year_ok(n, date):
                by_no[n].add(i)
        for w in words(name):
            often[w].add(docket)
    rare = {w for w, d in often.items() if len(d) <= 25}
    here, out, how = site_circuit(), collections.defaultdict(dict), collections.Counter()
    for i, date, name, full, nos, to, cite, did, st, at in up:
        party, hit = words(name) | words(full), {}
        late = lambda d: KEY != 'dcd' and int(date[:4]) - int(meta[d][0][:4]) > 5  # noqa: E731
        for n in nos:
            for d in by_no.get(n, ()) if year_ok(n, date) else ():
                if meta[d][0] < date and party & meta[d][2] and not late(d) and (not NEW or (d, i) not in NOT_APPEAL) and (not at.get(n) or not city[d].get(n) or at[n] & city[d][n]):
                    hit[d] = 'n'
        for d in to:
            if d in meta and (d, i) not in NOT_APPEAL and meta[d][0] < date and int(date[:4]) - int(meta[d][0][:4]) <= 4 and (d in hit or words(name) & meta[d][1] & rare - OFFICES and not (nos and own[d] and not nos & own[d])):
                # "Million Youth March v. Safir" cited in Tunick's own suit against Safir: the same official, another plaintiff
                if KEY == 'dcd' or d in hit or not (suing[d] and not suing[d] & party):
                    hit[d] = 'c'
        e = here.get(i)
        last = max((meta[d][0] for d in hit), default='')
        for d, h in hit.items():
            # by the number alone, the outcome is that of the case's last decision before the appeal, and of the same party's
            did_ = did if KEY == 'dcd' or h == 'c' or meta[d][0] == last and words(name) & meta[d][1] - OFFICES else ''
            out[d][i] = [i, date, S.short_name(e['n'] if e else full if full and re.match(r'Nos?\. ', name) else name), '' if i in WRONG_CITE else cite or (e or {}).get('c') or '', did_, h, 1 if e else 0, date[:4], st]
            how[h] += 1
    # one appeal can be in CourtListener twice, and a short unpublished judgment can come with the opinion: one entry a day
    res = {}
    for d, m in out.items():
        best = {}
        for x in sorted(m.values(), key=lambda x: (not x[3], -x[6], not x[4], x[0])):
            b = best.setdefault(x[1], x)
            if b is not x:
                b[4] = b[4] or (x[4] if x[2][:12] == b[2][:12] else '')
                b[5] = min(b[5], x[5])
        res[d] = one_each(sorted(best.values(), key=lambda x: x[1]))
    atomic_write(raw('appeals.json'), dumps(res))
    log(f'appeals: {len(res)} district decisions with an appeal, links {dict(how)}')


# ---------------------------------------------------------------- judge, weight, private details

RX_SIGN = re.compile(r"([A-Z][A-Za-z.'’\- ]{4,45}?),?\s+(?:Chief |Senior )?(?:United States|U\.? ?S\.?) (?:(Magistrate)|District) (?:Court )?Judge", re.I)
RX_LEAD = re.compile(r"^\W*([A-Z][A-Za-z.'’\- ]{2,40}?), (?:Chief |Senior )?(?:United States )?(?:District|(Magistrate)|Circuit) Judges?\b", re.M)


# the judge's letters after the case number: "1:18cv958 (CMH/JFA)", "3:21CV133-HEH"
LETTERS = {'LMB': 'Leonie M. Brinkema', 'TSE': 'T. S. Ellis III', 'CMH': 'Claude M. Hilton', 'JCC': 'James C. Cacheris', 'GBL': 'Gerald Bruce Lee', 'LO': "Liam O'Grady", 'AJT': 'Anthony J. Trenga', 'RDA': 'Rossie D. Alston, Jr.',
           'PTG': 'Patricia Tolliver Giles', 'MSN': 'Michael S. Nachmanoff', 'HEH': 'Henry E. Hudson', 'JAG': 'John A. Gibney, Jr.', 'JRS': 'James R. Spencer', 'MHL': 'M. Hannah Lauck', 'DJN': 'David J. Novak', 'RCY': 'Roderick C. Young',
           'REP': 'Robert E. Payne', 'RBS': 'Rebecca Beach Smith', 'RAJ': 'Raymond A. Jackson', 'MSD': 'Mark S. Davis', 'AWA': 'Arenda L. Wright Allen', 'HCM': 'Henry Coke Morgan, Jr.', 'RGD': 'Robert G. Doumar', 'JBF': 'Jerome B. Friedman',
           'EWH': 'Elizabeth W. Hanes', 'JKW': 'Jamar K. Walker'}


def signed(top, end):
    """Eastern Virginia and Pennsylvania: the last judge of this court named in the closing lines, else the letters after the case number. '' where a scrawl is all there is."""
    k, best = squash(end).replace('robertkrask', 'robertjkrask'), (-1, '')
    for y in ROSTER[KEY]:
        best = max(best, (k.rfind(squash(re.sub(r', Jr\.$| III$', '', y))), y))
    if best[0] >= 0:
        return best[1]
    m = KEY == 'vaed' and re.search(r"\d ?(?:cv|cr)?[- ]?\d{1,5} ?(?:\(|[-—–]+ ?)([A-Z]{2,3})\b", re.sub(r'\s+', ' ', top[:1500]))
    return LETTERS.get(m[1], '') if m else ''


def judge_of(r):
    """The judge's name as printed: CourtListener's fields, the author line, the signature, else the judge the docket names."""
    t = re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[:4000] for o in r['ops'][:1]))
    end = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[-900:] for o in r['ops'][:1])))
    for a in [o.get('author') for o in r['ops']] + [r.get('judges')]:
        a = re.sub(r'\s+', ' ', a or '').strip(' ,.')
        if a and len(a) < 80 and not re.search(r'per curiam|\d', a, re.I):
            return a.title() if a.isupper() or a.islower() else a
    if LATER:                                      # the city is printed beside the judge's title, "Richmond, Virginia United States District Judge"
        got = signed(t, end)
        if got or 'Magistrate Judge' in end:
            return got
    m = RX_LEAD.search(t)
    s = RX_SIGN.findall(end)
    n = m[1] if m else s[-1][0] if s else (r.get('dk') or {}).get('assigned_to_str', '')
    n = re.sub(r'^(?:.*(?:SO ORDERED|/s/|Signed|Date[d:]*|Judge|The Honorable|Honorable)\W+)', '', n.strip(), flags=re.I).strip(' _.,/')
    if not re.match(r"^[A-Z][\w.'’-]*(?: [A-Z][\w.'’-]*){0,4}$", n) or re.search(r'\d', n):
        n = (r.get('dk') or {}).get('assigned_to_str', '')
    if LATER:
        n = known(n)
        return n if n in ROSTER[KEY] else ''
    return n.title() if n.isupper() else n


MISREAD = {'Sure': 'St. Sure', 'Jr. Is': '', 'Jr. I': '', 'Court’s Finance Office': '', 'Pson Is': 'Trina L. Thompson', 'Trina On I': 'Trina L. Thompson', 'T Li P N': '', 'M H. Or': 'William H. Orrick', 'Koh Is': 'Koh', 'Hennedy': 'Kennedy', 'Oasberg': 'Boasberg', 'Rollar-Rotelly': 'Kollar-Kotelly', 'Sporrin': 'Sporkin', 'Lamberto': 'Lamberth', 'Ge-Sell': 'Gesell', 'Mc-Laughlin': 'McLaughlin',
           'Chutean': 'Chutkan', 'Leoni': 'Leon', 'León': 'Leon', 'Earris': 'Harris', "Hogan'": 'Hogan', 'Lamberte': 'Lamberth', 'Howelltablecontents': 'Howell', 'Rosemary': 'Rosemary M. Collyer', 'Richard': '', 'Tanya': '', 'James': '', 'Contents': '', 'Table': ''}
if KEY == 'vaed':
    MISREAD.update({'Martinbostetter': 'Bostetter', 'Liamgrady': "O'Grady", 'Grady': "O'Grady", 'Hut-Cheson': 'Hutcheson', 'Hutcfieson': 'Hutcheson', 'Hayns-Worth': 'Haynsworth', 'Wat': 'Way', 'Wtdener': 'Widener', "Kellam'": 'Kellam',
                    'Sóper': 'Soper', 'Grower': 'Groner', 'T. S. Ellis, III': 'T. S. Ellis III', 'Virginia': '', 'VA': '', 'Jn': '', 'Ris': 'Cacheris', 'Ryder': '', 'Richmond': ''})
if KEY == 'paed':
    MISREAD.update({'Genepratter': 'Gene E. K. Pratter', 'Dusen': 'Van Dusen', 'Antwerpen': 'Franklin S. Van Antwerpen', 'Rqsenn': 'Rosenn', 'Vanartsdalen': 'VanArtsdalen', 'Pogel': 'Fogel', "Newcomer'": 'Newcomer', 'Gor-Bey': 'Gorbey', 'Master-Son': 'Masterson',
                    'Ful-Lam': 'Fullam', 'Ful': 'Fullam', 'Lam': '', 'Lordiiiudge': 'Joseph S. Lord III', 'Baylsontablecontents': 'Michael M. Baylson', 'Introduction': '', 'Reno': '', 'Mehugh': 'Gerald Austin McHugh', 'Mc-Granery': 'McGranery',
                    'Alejandro': 'Nitza I. Quiñones Alejandro'})
if KEY == 'mdd':
    MISREAD.update({'Blaketablecontents': 'Catherine C. Blake', 'Jamesbredar': 'James K. Bredar', 'Frankkaufman': 'Frank A. Kaufman', 'Opinions': '', 'Wrote': '', 'Maryland': '', 'Baltimore': '', 'Greenbelt': '', 'Md': ''})
if KEY in ('nywd', 'nynd'):
    MISREAD.update({'Hazed': 'Hazel', 'Introduction': '', 'Hon': '', 'Magistrates': '', 'Delgado': '', 'Patrick': '', 'Migliore': '', 'Malcolm': '', 'Cur-Tin': 'Curtin', 'Cur': '', 'Tin': '', 'AlRCARA': 'Arcara', 'Honarcara': 'Arcara', 'Honorablearcara': 'Arcara',
                    'Telescajbdge': 'Telesca', 'Hontelesca': 'Telesca', 'Hongeraci': 'Geraci', 'Maeagostino': "Mae A. D'Agostino", 'MeAVOY': 'McAvoy', 'MeAYOY': 'McAvoy', 'Meavoy': 'McAvoy', 'MeCURN': 'McCurn', 'Honmordue': 'Norman A. Mordue', 'Honsannes': 'Brenda K. Sannes',
                    'Honsuddaby': 'Glenn T. Suddaby', 'Lawrencekahn': 'Lawrence E. Kahn', 'Cardamore': 'Cardamone', 'William': '', 'War': '', 'Mae': '', 'Agostino': "D'Agostino"})
if KEY == 'nyed':
    MISREAD.update({'Unites': '', 'Introduction': '', 'Weinsteintablecontents': 'Jack B. Weinstein', 'Cdlvweinstein': 'Jack B. Weinstein', 'Doralirizarry': 'Dora L. Irizarry', 'Melanqon': 'Tucker L. Melançon', 'MeLAUGHLIN': 'McLaughlin', 'Umted': '',
                    'Witz': 'Moscowitz', 'Code': '', 'Pursuant': '', 'Tjsca': ''})
if CHI:
    MISREAD.update({'Buy': 'LaBuy', 'Labuy': 'LaBuy', 'Ale': 'Alesia', 'Eve': 'St. Eve', 'Eye': 'St. Eve', 'Amyeve': 'Amy J. St. Eve', 'Elainebueklo': 'Elaine E. Bucklo', 'Elainebucklo': 'Elaine E. Bucklo', 'Elainebucldo': 'Elaine E. Bucklo', 'MeLAREN': 'McLaren', 'MeGARR': 'McGarr',
                    'Robsonwill': 'Robson', 'Wiekerson': 'Wilkerson', 'Maroyitz': 'Marovitz', 'Huffman': 'Hoffman', 'Hqnguzmán': 'Ronald A. Guzmán', 'Honguzmán': 'Ronald A. Guzmán', 'Honguzman': 'Ronald A. Guzmán', 'Honalonso': 'Jorge L. Alonso', 'Andreawood': 'Andrea R. Wood',
                    'Seladur': 'Shadur', 'Illinois': '', 'Northern': '', 'Committee': '', 'Memillen': ''})
if PENN:
    MISREAD.update({'Iii': 'John E. Jones III', 'III': 'John E. Jones III', 'MeCLURE': 'McClure', 'Meclure': 'McClure', 'Middle': '', 'Pennsylvania': '', 'Abo': '', 'Introduction': '', 'Martin': '', 'Nitzaialejandro': 'Nitza I. Quiñones Alejandro',
                    'Caldwelldistinct': 'William W. Caldwell', 'Foll-Mer': 'Follmer', 'Neal-On': 'Nealon', 'Dusen': 'Van Dusen', 'MeCUNE': 'McCune', 'Meverry': 'McVerry', 'McLaughlinsean': 'Sean J. McLaughlin', 'Honiii': ''}
                   if KEY == 'pamd' else {'MeCUNE': 'McCune', 'Meverry': 'McVerry', 'McLaughlinsean': 'Sean J. McLaughlin'})
if KEY == 'ded':
    MISREAD.update({'Chum': 'Latchum', 'Lat': '', 'Tudge': '', 'Dusen': 'Van Dusen'})
if KEY == 'njd':
    MISREAD.update({'Reeestab': 'Rellstab', 'Rerrstab': 'Rellstab', 'Redlstab': 'Rellstab', 'Woorrey': 'Woolley', 'Woqrrey': '', 'Woodley': 'Woolley', 'Lyncpi': 'Lynch', 'Dusen': 'Van Dusen', 'Man': 'Maris', 'Sa-Rokin': 'Sarokin', 'Angelli': 'Augelli', 'Coola-Han': 'Coolahan', 'Honmcnulty': 'Kevin McNulty', 'Simandlechiéf': 'Simandle'})
GLUED = {'Goldsbor, Ough': 'Goldsborough', 'Leven, Thal': 'Leventhal', 'Kollar, Kotelly': 'Kollar-Kotelly', 'Holt-Zoff': 'Holtzoff'}


def judges(n):
    """"Judge Colleen Kollar-Kotelly" -> ["Colleen Kollar-Kotelly"]; "Leven, McGowan, Parker, Thal" -> ["Leventhal", "McGowan", "Parker"]: names
    CourtListener split at a line's end are joined, titles and capitals dropped."""
    n = re.sub(r'\b(?:Before|Contra|Chief|Senior|United States|U\.S\.|The Honorable|Honorable|Hon\.|Magistrate|Circuit|District|Judges?|JJ?)\b[:.]?|\bBackground\b|(?<=[a-z])(?:background|introduction|state)$|^Proceedings(?=[a-z])', ' ', n or '')
    n = re.sub(r'(?<=[a-z])iii\b', ' III', re.sub(r'\bParkerbarrington\b', 'Barrington D. Parker', n))
    n = re.sub(r', (?:II|III|IV)(?=,)', '', n)
    parts = [re.sub(r'\s+', ' ', x).strip(' .,') for x in re.split(r',(?! ?(?:Jr|Sr|II|III|IV)\b)| and |;|&', n)]
    parts = [x + '.' if re.search(r'\b[JS]r$', x) else x for x in parts if re.search('[A-Za-z]{2}', x) and x not in ('III', 'II', 'Jr', 'Sr')]
    for k, whole in GLUED.items():
        a = k.split(', ')
        if set(a) <= set(parts):
            parts = [whole if x == a[0] else x for x in parts if x == a[0] or x not in a]
    up = lambda m: m[1] + m[2][0] + m[2][1:].lower()  # noqa: E731
    parts = [re.sub(r"\b(Mc|Mac|O['’]|)([A-Z]{3,})\b", lambda m: m[0] if m[2] == 'III' else up(m), x) for x in parts]
    parts = [y for y in (MISREAD.get(x, x) for x in (x[:1].upper() + x[1:] for x in parts)) if y]
    out = []
    for x in parts:
        if x not in out and not any(y.endswith(x) for y in parts if y != x):
            out.append(x)
    return out


# Judges of the Southern District of New York who sign for themselves: a signature scrawled over the printed name reads as "Aaodphe Paul G. Gardephe"
ROSTER = {'nysd': '''Ronnie Abrams|Stewart D. Aaron|Harold Baer, Jr.|Deborah A. Batts|Richard M. Berman|Vincent L. Briccetti|Vernon S. Broderick|Naomi Reice Buchwald|Valerie Caproni|Andrew L. Carter, Jr.
P. Kevin Castel|Miriam Goldman Cedarbaum|Denny Chin|Sarah L. Cave|John P. Cronan|Denise L. Cote|James L. Cott|George B. Daniels|Paul E. Davison|Robert W. Lehrburger|Mary Kay Vyskocil|Paul A. Engelmayer|Katherine Polk Failla|Gabriel W. Gorenstein
Katherine B. Forrest|Paul G. Gardephe|Margaret M. Garnett|Philip M. Halpern|Alvin K. Hellerstein|Dale E. Ho|Richard J. Holwell|Barbara S. Jones|Lewis A. Kaplan|Kenneth M. Karas|John F. Keenan|John G. Koeltl|Andrew E. Krause|Richard J. Sullivan
Sarah Netburn|Alison J. Nathan|Lewis J. Liman|Victor Marrero|Judith C. McCarthy|Colleen McMahon|Barbara Moses|Kiyo A. Matsumoto|J. Paul Oetken|William H. Pauley III|Henry Pitman|Katharine H. Parker|Loretta A. Preska|Jed S. Rakoff|Edgardo Ramos
Jennifer H. Rearden|Victoria Reznik|Jennifer L. Rochon|Nelson S. Román|Shira A. Scheindlin|Lorna G. Schofield|Cathy Seibel|Jessica G. L. Clarke|Lisa Margaret Smith|Louis L. Stanton|Sidney H. Stein|Arun Subramanian|Robert W. Sweet|Laura Taylor Swain
Analisa Torres|Ona T. Wang|Kimba M. Wood|Gregory H. Woods|Gary Stein|Jennifer E. Willis|Valerie Figueredo|Robyn F. Tarnofsky|Jesse M. Furman|Jeannette A. Vargas|Debra Freeman|James C. Francis IV|Frank Maas|Michael H. Dolinger|Andrew J. Peck|Ronald L. Ellis|Theodore H. Katz|Kevin Nathaniel Fox
Kevin Thomas Duffy|Thomas P. Griesa|Stephen C. Robinson|Lawrence M. McKenna|Allen G. Schwartz|Robert P. Patterson, Jr.|Gerard E. Lynch|Michael B. Mukasey|Charles L. Brieant|William C. Conner|Charles S. Haight, Jr.|Shirley Wohl Kram|Peter K. Leisure|Constance Baker Motley
Milton Pollack|Leonard B. Sand|John E. Sprizzo|Robert J. Ward|Whitman Knapp|David N. Edelstein|John S. Martin, Jr.|Barrington D. Parker, Jr.|Richard Owen|Sonia Sotomayor|Robert L. Carter|Vincent L. Broderick|Gerard L. Goettel|Mary Johnson Lowe|John M. Walker, Jr.|Morris E. Lasker|Henry J. Ricardo|Edward R. Korman'''.replace('\n', '|').split('|')}
# and of the Northern District of California
ROSTER['cand'] = '''Beth Labson Freeman|Haywood S. Gilliam, Jr.|Edward J. Davila|Jacqueline Scott Corley|William H. Orrick|Jon S. Tigar|Edward M. Chen|James Donato|Charles R. Breyer|Jeffrey S. White|Yvonne Gonzalez Rogers|Susan Illston|Araceli Martínez-Olguín
Phyllis J. Hamilton|Rita F. Lin|P. Casey Pitts|Robert M. Illman|Donna M. Ryu|Laurel Beeler|Virginia K. DeMarchi|Vince Chhabria|Thomas S. Hixson|Noël Wise|William Alsup|Eumi K. Lee|Nathanael M. Cousins|Maxine M. Chesney|Joseph C. Spero
Susan van Keulen|Trina L. Thompson|Kandis A. Westmore|Alex G. Tse|Sallie Kim|Lisa J. Cisneros|Lucy H. Koh|Richard Seeborg|Peter H. Kang|Ajay S. Krishnan|Claudia Wilken|Saundra Brown Armstrong|Marilyn Hall Patel|Thelton E. Henderson|Vaughn R. Walker
Ronald M. Whyte|James Ware|Jeremy Fogel|Samuel Conti|D. Lowell Jensen|Fern M. Smith|Eugene F. Lynch|Charles A. Legge|Robert P. Aguilar|William A. Ingram|Robert F. Peckham|Stanley A. Weigel|William W Schwarzer|Charles B. Renfrew|Spencer Williams
Alfonso J. Zirpoli|Lloyd H. Burke|Oliver J. Carter|William T. Sweigert|Albert C. Wollenberg|George B. Harris|Louis E. Goodman|Martin J. Jenkins|Elizabeth D. Laporte|Bernard Zimmerman|Edward M. Chen|Howard R. Lloyd|Paul S. Grewal|Maria-Elena James|Nandor J. Vadas'''.replace('\n', '|').split('|')
# and of the District of Massachusetts
ROSTER['mad'] = '''Denise J. Casper|F. Dennis Saylor IV|Indira Talwani|Allison D. Burroughs|Leo T. Sorokin|Timothy S. Hillman|Mark G. Mastroianni|Angel Kelley|Margaret R. Guzman|Myong J. Joun|Julia E. Kobick|Brian E. Murphy|Nathaniel M. Gorton
Richard G. Stearns|Patti B. Saris|William G. Young|Rya W. Zobel|Douglas P. Woodlock|George A. O'Toole, Jr.|Mark L. Wolf|Michael A. Ponsor|Nancy Gertner|Joseph L. Tauro|Reginald C. Lindsay|Morris E. Lasker|Edward F. Harrington|Robert E. Keeton
A. David Mazzone|Walter Jay Skinner|Andrew A. Caffrey|W. Arthur Garrity, Jr.|Frank H. Freedman|David S. Nelson|John J. McNaught|Charles E. Wyzanski, Jr.|Francis J. W. Ford|George C. Sweeney|William T. McCarthy|Bailey Aldrich|Anthony Julian|Levin H. Campbell
Frank J. Murray|Marianne B. Bowler|Judith Gail Dein|Jennifer C. Boal|M. Page Kelley|Donald L. Cabell|David H. Hennessy|Katherine A. Robertson|Kenneth P. Neiman|Robert B. Collings|Joyce London Alexander|Paul G. Levenson|Jessica D. Hedges
Charles B. Swartwood III|Lawrence P. Cohen'''.replace('\n', '|').split('|')
# and of the Eastern District of Virginia
ROSTER['vaed'] = '''Leonie M. Brinkema|T. S. Ellis III|Claude M. Hilton|James C. Cacheris|Gerald Bruce Lee|Liam O'Grady|Anthony J. Trenga|Rossie D. Alston, Jr.|Patricia Tolliver Giles|Michael S. Nachmanoff|Henry E. Hudson|John A. Gibney, Jr.|James R. Spencer
M. Hannah Lauck|David J. Novak|Roderick C. Young|Robert E. Payne|Richard L. Williams|Robert R. Merhige, Jr.|Rebecca Beach Smith|Raymond A. Jackson|Mark S. Davis|Arenda L. Wright Allen|Henry Coke Morgan, Jr.|Robert G. Doumar|Jerome B. Friedman
Elizabeth W. Hanes|Jamar K. Walker|Albert V. Bryan, Jr.|Walter E. Hoffman|J. Calvitt Clarke, Jr.|John A. MacKenzie|Richard B. Kellam|D. Dortch Warriner|Oren R. Lewis|John D. Butzner, Jr.|Theresa C. Buchanan|John F. Anderson|Ivan D. Davis
Thomas Rawles Jones, Jr.|Douglas E. Miller|Lawrence R. Leonard|Robert J. Krask|Tommy E. Miller|F. Bradford Stillman|William T. Prince|James E. Bradberry|Dennis W. Dohnal|David G. Lowe|William E. Fitzpatrick|Lindsey R. Vaala|William B. Porter
Mark R. Colombell|Summer L. Speight'''.replace('\n', '|').split('|')
# and of the District of Maryland
ROSTER['mdd'] = '''George L. Russell III|James K. Bredar|Richard D. Bennett|Ellen Lipton Hollander|Catherine C. Blake|J. Frederick Motz|William D. Quarles, Jr.|Marvin J. Garbis|Benson Everett Legg|Andre M. Davis|Frederic N. Smalkin|Paula Xinis|Paul W. Grimm
Theodore D. Chuang|George J. Hazel|Peter J. Messitte|Deborah K. Chasanow|Roger W. Titus|Alexander Williams, Jr.|Stephanie A. Gallagher|Lydia Kay Griggsby|Deborah L. Boardman|Julie R. Rubin|Brendan A. Hurson|Matthew J. Maddox|Adam B. Abelson
Walter E. Black, Jr.|John R. Hargrove|Joseph H. Young|Herbert F. Murray|Alexander Harvey II|Norman P. Ramsey|Frank A. Kaufman|Edward S. Northrop|C. Stanley Blair|James R. Miller, Jr.|Shirley B. Jones|Joseph C. Howard|Roszel C. Thomsen|R. Dorsey Watkins
Harrison L. Winter|William Calvin Chesnut|William C. Coleman|Morris A. Soper|John C. Rose|Thomas J. Morris|J. Mark Coulson|Beth P. Gesner|Timothy J. Sullivan|Charles B. Day|Jillyn K. Schulze|William Connelly|Thomas M. DiGirolamo|Gina L. Simms
A. David Copperthite|Susan K. Gauvey|Charles D. Austin|Ajmel A. Quereshi|Erin Aslan|Clarence E. Goetz|Daniel E. Klein, Jr.|Victor H. Laws III|Gerard E. Mitchell|Douglas R. Miller|C. Bruce Anderson'''.replace('\n', '|').split('|')
# and of the District of New Jersey
ROSTER['njd'] = '''Renée Marie Bumb|Susan D. Wigenton|Kevin McNulty|Madeline Cox Arleo|Michael A. Shipp|Esther Salas|Brian R. Martinotti|John Michael Vazquez|Claire C. Cecchi|Peter G. Sheridan|Freda L. Wolfson|Jose L. Linares|Stanley R. Chesler|Katharine S. Hayden
Noel L. Hillman|Robert B. Kugler|Jerome B. Simandle|Joseph H. Rodriguez|Joseph E. Irenas|William J. Martini|Dickinson R. Debevoise|Anne E. Thompson|Mary L. Cooper|Garrett E. Brown, Jr.|Joel A. Pisano|Faith S. Hochberg|William H. Walls|Harold A. Ackerman
Zahid N. Quraishi|Christine P. O'Hearn|Karen M. Williams|Julien X. Neals|Georgette Castner|Evelyn Padin|Jamel K. Semper|Robert Kirsch|Michael E. Farbiarz|Edward S. Kiel|Dennis M. Cavanaugh|John W. Bissell|Nicholas H. Politan|Alfred M. Wolin|Alfred J. Lechner, Jr.
Maryanne Trump Barry|H. Lee Sarokin|John F. Gerry|Stanley S. Brotman|Mitchell H. Cohen|Clarkson S. Fisher|Herbert J. Stern|Frederick B. Lacey|H. Curtis Meanor|Vincent P. Biunno|Lawrence A. Whipple|James A. Coolahan|Leonard I. Garth|George H. Barlow|Reynier J. Wortendyke, Jr.
Phillip Forman|William F. Smith|Thomas F. Meaney|Guy L. Fake|Albert B. Maris|Thomas M. Madden|Richard Hartshorne|Alfred E. Modarelli|Anthony T. Augelli|Arthur S. Lane|Robert Shaw|William G. Bassler|John C. Lifland|Stephen M. Orlofsky|Joseph A. Greenaway, Jr.|Jose R. Almonte
Joel Schneider|Ann Marie Donio|Karen M. Williams|Tonianne J. Bongiovanni|Lois H. Goodman|Douglas E. Arpert|Michael A. Hammer|Mark Falk|Joseph A. Dickson|James B. Clark III|Leda Dunn Wettre|Cathy L. Waldor|Steven C. Mannion|Madeline Cox Arleo|Patty Shwartz|Rukhsanah L. Singh
Matthew J. Skahill|Sharon A. King|Elizabeth A. Pascal|J. Brendan Day|Justin T. Quinn|Jessica S. Allen|André M. Espinosa|Stacey D. Adams|Cari Fais|Tina E. Hughes|John J. Hughes|Ronald J. Hedges|Joel B. Rosen|Esther Salas|Harold A. Ackerman|Harry A. Fisher'''.replace('\n', '|').split('|')
# and of the District of Delaware
ROSTER['ded'] = '''Leonard P. Stark|Richard G. Andrews|Sue L. Robinson|Gregory M. Sleet|Colm F. Connolly|Maryellen Noreika|Jennifer L. Hall|Gregory B. Williams|Joshua D. Wolson|Joseph J. Farnan, Jr.|Kent A. Jordan|Roderick R. McKelvie|Joseph J. Longobardi|Murray M. Schwartz
James L. Latchum|Walter K. Stapleton|Caleb M. Wright|Caleb R. Layton III|Edwin D. Steel, Jr.|Paul Leahy|Richard S. Rodney|John P. Nields|Hugh M. Morris|Edward G. Bradford II|Jane R. Roth|Mary Pat Thynge|Christopher J. Burke|Sherry R. Fallon|Laura D. Hatcher
Eleanor G. Tennyson|Mark A. Kearney|Gerald Austin McHugh|John Biggs, Jr.|Stephanos Bibas|Mitchell S. Goldberg|Eduardo C. Robreno|Noel L. Hillman|Joseph F. Bataillon|Harvey Bartle III'''.replace('\n', '|').split('|')
# and of the Eastern District of Pennsylvania
ROSTER['nyed'] = '''LaShann DeArcy Hall|Margo K. Brodie|Pamela K. Chen|Joan M. Azrack|Ann M. Donnelly|Kiyo A. Matsumoto|Rachel P. Kovner|Eric Komitee|Diane Gujarati|Hector Gonzalez|Natasha C. Merle|Nina R. Morrison|Orelia E. Merchant|Nusrat J. Choudhury|Gary R. Brown|Joseph F. Bianco|Roslynn R. Mauskopf|Dora L. Irizarry|Nicholas G. Garaufis|Sandra J. Feuerstein|Brian M. Cogan|I. Leo Glasser|Sterling Johnson, Jr.|William F. Kuntz II|John Gleeson|David G. Trager|Reena Raggi|Eugene H. Nickerson|Charles P. Sifton|Leonard D. Wexler|Thomas C. Platt|Joanna Seybert|Frederic Block|Sandra L. Townes|Edward R. Korman|Raymond J. Dearie|Eric N. Vitaliano|Carol Bagley Amon|Denis R. Hurley|Allyne R. Ross|Nina Gershon|Arthur D. Spatt|Jack B. Weinstein|Jacob Mishler|John F. Dooling, Jr.|Orrin G. Judd|John R. Bartels|Mark A. Costantino|George C. Pratt|Henry Bramwell|Edward R. Neaher|Joseph M. McLaughlin|Walter Bruchhausen|Leo F. Rayfiel|Joseph C. Zavatt|George Rosling|Anthony J. Travia|Robert A. Inch|Marcus B. Campbell|Grover M. Moscowitz|Clarence G. Galston|Mortimer W. Byers|Matthew T. Abruzzo|Harold M. Kennedy|Edwin L. Garvin|Van Vechten Veeder|Ramon E. Reyes, Jr.|Taryn A. Merkl|Lois Bloom|Cheryl L. Pollak|Marilyn D. Go|Viktor V. Pohorelsky|James Orenstein|Roanne L. Mann|Lara K. Eshkenazi|James R. Cho|Steven L. Tiscione|Arlene R. Lindsay|A. Kathleen Tomlinson|E. Thomas Boyle|Michael L. Orenstein|William D. Wall|Steven M. Gold|Robert M. Levy|Peggy Kuo|Vera M. Scanlon|Sanket J. Bulsara|Marcia M. Henry|Joseph A. Marutollo|James M. Wicks|Anne Y. Shields|Steven I. Locke|Lee G. Dunst'''.replace('\n', '|').split('|')
# and of the Eastern District of Pennsylvania
ROSTER['nywd'] = '''Elizabeth A. Wolford|Frank P. Geraci, Jr.|Lawrence J. Vilardo|John L. Sinatra, Jr.|Charles J. Siragusa|David G. Larimer|William M. Skretny|Richard J. Arcara|Michael A. Telesca|John T. Elfvin|John T. Curtin|Meredith A. Vacca|Harold P. Burke|John O. Henderson|Jonathan W. Feldman|Marian W. Payson|H. Kenneth Schroeder, Jr.|Leslie G. Foschio|Jeremiah J. McCarthy|Michael J. Roemer|Hugh B. Scott|Mark W. Pedersen|Colleen D. Holland'''.split('|')
ROSTER['ilnd'] = '''Milton I. Shadur|Marvin E. Aspen|Elaine E. Bucklo|Rubén Castillo|Charles R. Norgle|James B. Moran|James J. Alesia|John F. Grady|Robert W. Gettleman|Matthew F. Kennelly|James F. Holderman|Harry D. Leinenweber
Charles P. Kocoras|William T. Hart|John A. Nordberg|James B. Zagel|Robert M. Dow, Jr.|Suzanne B. Conlon|Gary Feinerman|George W. Lindberg|Joan B. Gottschall|John J. Tharp, Jr.|Blanche M. Manning|Philip G. Reinhard|Edmond E. Chang
Rebecca R. Pallmeyer|Amy J. St. Eve|Joan H. Lefkow|George M. Marovich|Wayne R. Andersen|Virginia M. Kendall|John W. Darrah|John Z. Lee|David H. Coar|Sharon Johnson Coleman|Thomas M. Durkin|Samuel Der-Yeghiayan|Sara L. Ellis
Ronald A. Guzmán|Frederick J. Kapala|John Robert Blakey|Andrea R. Wood|Steven C. Seeger|Iain D. Johnston|Franklin U. Valderrama|Jorge L. Alonso|Manish S. Shah|Mary M. Rowland|Sunil R. Harjani|Jeffrey I. Cummings|John F. Kness
Martha M. Pacold|Jeremy C. Daniel|Lindsay C. Jenkins|Georgia N. Alexakis|LaShonda A. Hunt|Nancy L. Maldonado|April M. Perry|Andrew G. Schopler|M. David Weisman|Young B. Kim|Susan E. Cox|Sidney I. Schenkier|Jeffrey Cole|Morton Denlow
Arlander Keys|Maria Valdez|Sheila M. Finnegan|Gabriel A. Fuentes|Beth W. Jantz|Heather K. McShain|Lisa A. Jensen|Margaret J. Schneider|Jeffrey T. Gilbert|Mary Beth O'Connor|William E. Hibbler|David W. Denton|Keri L. Holleb Hotaling
Laura K. McNally|Daniel P. McLaughlin|Mark Filip|Ann Claire Williams|Brian Barnett Duff|Michael T. Mason|Nan R. Nolan|Geraldine Soat Brown|Ian H. Levin|Martin C. Ashman|Edward A. Bobrick|Ilana Diamond Rovner|Paul E. Plunkett|P. Michael Mahoney'''.replace('\n', '|').split('|')
ROSTER['nynd'] = '''Glenn T. Suddaby|David N. Hurd|Brenda K. Sannes|Mae A. D'Agostino|Lawrence E. Kahn|Thomas J. McAvoy|Frederick J. Scullin, Jr.|Norman A. Mordue|Gary L. Sharpe|Howard G. Munson|Neal P. McCurn|Con. G. Cholakis|Anne M. Nardacci|Elizabeth C. Coombe|Anthony J. Brindisi|Rosemary S. Pooler|James T. Foley|Edmund Port|Stephen W. Brennan|Daniel J. Stewart|Thérèse Wiley Dancks|Andrew T. Baxter|David E. Peebles|Christian F. Hummel|George H. Lowe|Randolph F. Treece|Gustave J. Di Bianco|David R. Homer|Miroslav Lovric|Mitchell J. Katz|Paul J. Evangelista'''.split('|')
ROSTER['pamd'] = '''Matthew W. Brann|Malachy E. Mannion|Jennifer P. Wilson|Yvette Kane|Christopher C. Conner|Karoline Mehalchick|Robert D. Mariani|Sylvia H. Rambo|Julia K. Munley|Keli M. Neary|Joseph F. Saporito, Jr.|John E. Jones III|A. Richard Caputo|James M. Munley|Richard P. Conaboy|Thomas I. Vanaskie|Malcolm Muir|James F. McClure, Jr.|Edwin M. Kosik|William J. Nealon|William W. Caldwell|R. Dixon Herman|Michael H. Sheridan|John W. Murphy|Frederick V. Follmer|Albert W. Johnson|Albert L. Watson|Charles B. Witmer|Robert W. Archbald|Daryl F. Bloom|Susan E. Schwab|Martin C. Carlson|William I. Arbuckle|Phillip J. Caraballo|Sean A. Camoni|Leo A. Latella|Thomas M. Blewitt|J. Andrew Smyser|Raymond J. Durkin'''.split('|')
ROSTER['pawd'] = '''Susan Paradise Baxter|Marilyn J. Horan|Stephanie L. Haines|Joy Flowers Conti|William S. Stickman IV|Cathy Bissoon|W. Scott Hardy|Christy Criswell Wiegand|Robert J. Colville|Alan N. Bloch|J. Nicholas Ranjan|Nora Barry Fischer|Donetta W. Ambrose|Mark R. Hornak|David Stewart Cercone|Kim R. Gibson|Christopher B. Brown|Arthur J. Schwab|Terrence F. McVerry|William L. Standish|Gary L. Lancaster|Sean J. McLaughlin|D. Brooks Smith|Donald E. Ziegler|Maurice B. Cohill, Jr.|Gustave Diamond|Robert J. Cindrich|Donald J. Lee|Glenn E. Mencer|Paul A. Simmons|Carol Los Mansmann|Gerald J. Weber|Hubert I. Teitelbaum|Barron P. McCune|Daniel J. Snyder, Jr.|Ralph F. Scalera|William W. Knox|Edward Dumbauld|Louis Rosenberg|Rabe Ferguson Marsh, Jr.|Wallace S. Gourley|John L. Miller|Joseph P. Willson|Herbert P. Sorg|John W. McIlvaine|Owen M. Burns|William Alvah Stewart|Frederic P. Schoonmaker|Robert M. Gibson|Nelson McVicar|W. H. Seward Thomson|Charles P. Orr|Marcus W. Acheson|Richard A. Lanzillo|Patricia L. Dodge|Maureen P. Kelly|Keith A. Pesto|Cynthia Reed Eddy|Lisa Pupo Lenihan|Kezia O. L. Taylor|Robert C. Mitchell|Amy Reynolds Hay|Thomas M. Hardiman|Joseph F. Weis, Jr.'''.split('|')
ROSTER['paed'] = '''Mitchell S. Goldberg|Juan R. Sánchez|Petrese B. Tucker|Paul S. Diamond|Gene E. K. Pratter|C. Darnell Jones II|Wendy Beetlestone|Mark A. Kearney|Gerald J. Pappert|Gerald Austin McHugh|Nitza I. Quiñones Alejandro|Joseph F. Leeson, Jr.
Jeffrey L. Schmehl|Edward G. Smith|Chad F. Kenney|Joshua D. Wolson|Karen Spencer Marston|John M. Gallagher|John Milton Younge|Kai N. Scott|Kelley Brisbon Hodge|John F. Murphy|Mia R. Perez|Catherine Henry|Gail A. Weilheimer|Mary Kay Costello
R. Barclay Surrick|Michael M. Baylson|Timothy J. Savage|Cynthia M. Rufe|Eduardo C. Robreno|Harvey Bartle III|Anita B. Brody|Berle M. Schiller|Legrome D. Davis|J. Curtis Joyner|Lawrence F. Stengel|Stewart Dalzell|Jan E. DuBois|Ronald L. Buckwalter
John R. Padova|Robert F. Kelly|William H. Yohn, Jr.|Mary A. McLaughlin|Thomas N. O'Neill, Jr.|Norma L. Shapiro|James Knoll Gardner|L. Felipe Restrepo|Louis H. Pollak|Clarence C. Newcomer|Jay C. Waldman|Bruce W. Kauffman|Marvin Katz
Franklin S. Van Antwerpen|Edmund V. Ludwig|John P. Fullam|Charles R. Weiner|Raymond J. Broderick|James T. Giles|James McGirr Kelly|Herbert J. Hutton|Donald W. VanArtsdalen|Joseph S. Lord III|Edward R. Becker|Daniel H. Huyett III|Edward N. Cahn
Louis C. Bechtle|J. William Ditter, Jr.|Clifford Scott Green|Alfred L. Luongo|A. Leon Higginbotham, Jr.|John B. Hannum|John Morgan Davis|E. Mac Troutman|Ralph C. Body|Thomas J. Clary|Allan K. Grim|C. William Kraft, Jr.|Harold K. Wood|J. Cullen Ganey
George A. Welsh|William H. Kirkpatrick|Guy K. Bard|Joseph L. McGlynn, Jr.|Robert S. Gawthrop III|Jacob P. Hart|M. Faith Angell|Linda K. Caracappa|Lynne A. Sitarski|Timothy R. Rice|Elizabeth T. Hey|David R. Strawbridge|Henry S. Perkin|Richard A. Lloret
Marilyn Heffley|Carol Sandra Moore Wells|Thomas J. Rueter|Diane M. Welsh|Charles B. Smith|Arnold C. Rapoport|Pamela A. Carlos|Scott W. Reid|Craig M. Straw|José R. Arteaga|James R. Melinson'''.replace('\n', '|').split('|')
squash = lambda x: re.sub(r'[^a-z]', '', x.lower().replace('á', 'a').replace('í', 'i').replace('ë', 'e').replace('ñ', 'n').replace('é', 'e'))  # noqa: E731


def known(n):
    """The roster's spelling of a full name read from a signature; '' for a signature that reads as none; a surname alone, or several judges, as they are"""
    import difflib
    L = ROSTER.get(KEY)
    n = re.sub(r"^(?:Hon\.? |Me(?=[MK][A-Z]))", lambda m: 'Mc' if m[0] == 'Me' else '', n)
    if not L or not n or ' and ' in n or ',' in n and not re.search(r', (?:Jr|Sr)\.$', n):
        return n
    if ' ' not in n and len(n) < 14:
        near = [x for x in {re.sub(r'(?:, Jr\.| I[IV]+)$', '', y).split()[-1] for y in L}]
        hit = next((x for x in near if squash(x) == squash(n)), '') or next(iter(difflib.get_close_matches(n, near, 1, .8)), n)
        return hit
    k = squash(n)
    if PRISON and len(k) >= 5:                    # half a signature: "H. Orric", "Queline Scott Corle I"
        bare = re.sub('(?:is|i)$', '', k)
        part = [y for y in L if len(bare) >= 5 and bare in squash(re.sub(r', Jr\.$', '', y))]
        if len(part) == 1:
            return part[0]
    for y in L:
        if squash(re.sub(r', Jr\.$', '', y)) in k:
            return y
    best, y = max((difflib.SequenceMatcher(None, k[-len(squash(y)):], squash(y)).ratio(), y) for y in L)
    return y if best >= (.72 if PRISON else .8) else '' if re.search(r'\b[A-Z]{2,}\b|\b(?:New York|Ny|LZ|ZZ)\b', n) or len(n) > 40 else n


def names(L):
    return L[0] if len(L) == 1 else ', '.join(L[:-1]) + ' and ' + L[-1] if L else ''


def weight(r):
    """'m' a magistrate judge's, '3' a three-judge district court (28 U.S.C. § 2284), '' one district judge's"""
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[:5000] for o in r['ops'][:1])))
    if len(judges(r.get('judges'))) >= 3:
        return '3'
    end = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', ' '.join((o.get('text') or '')[-700:] for o in r['ops'][:1])))
    if re.search(r'\bBefore:? [^.]{5,160}Circuit Judge[^.]{3,120}District Judge', t) or re.search(r'\(?[Tt]hree-[Jj]udge (?:[Dd]istrict )?[Cc]ourt\)', t[:2500]):
        return '3'
    if re.search(r'Magistrate Judge\W*$', end.strip()) or re.search(r'Magistrate Judge\W{0,6}(?:Dated?|SO ORDERED|\d)', end) or re.search(r'^\W*[A-Z][\w. ]{3,40}, (?:United States )?Magistrate Judge\b', t):
        return 'm'
    return ''


NOT_NAME = r"(?!(?:Emails?|Letter|United|Room|The|This|These|Those|That|A|An|In|On|As|At|If|It|Its|Is|For|To|Of|By|And|But|Or|No|Nor|Not|So|See|Id|Tr|Cir|Ct|Our|Each|Supreme|Superior|District|Circuit|Federal|Trial|Municipal|Juvenile|County|State|Compl|Although|Because|While|When|Whether|Since|Under|With|However|Moreover|Here|There|Plaintiff|Plaintiffs|Defendant|Defendants|U|Judge|Justice|Chief|Even|After|Before|First|Second|January|February|March|April|May|June|July|August|September|October|November|December)\b(?! (?:Street|Avenue|St|Ave|Place|Terrace|Road|Drive|Lane|Boulevard)\b))"
QUAD = r"(?:[,.]? ?(?:N\. ?W|N\. ?E|S\. ?E|S\. ?W|NW|NE|SE|SW|Northwest|Northeast|Southeast|Southwest)\b\.?)"
ORDINAL = r"\d{1,3}(?:st|nd|rd|th|d)"
WAY = r"(?:Street|St|ST|AVE|Avenue|Ave|Road|Rd|Drive|Lane|Ln|Terrace|Terr|Boulevard|Blvd|Parkway|Pkwy|Highway|Hwy|Alley|Pike|Trail)"
# "Court", "Place", "Way", "Circle" are ordinary words too: a direction, a town or a flat must follow, or an ordinal go before
STREET = (r"(?<![\w§$-])(?<!Nos\. )(?<!No\. )(?<!\d[.:])\d{1,5}(?:[-–](?:\d+|[A-Z]))?,? (?:\[ ?\] )?(?:(?:[NSEW]|S\. ?W|N\. ?W|S\. ?E|N\. ?E|SW|NW|SE|NE)\.? |(?:North|South|East|West) )?(?:(?:" + NOT_NAME + r"[A-Z][a-z'’]+(?:[A-Z][a-z]+)?[-.]?|[A-Z0]\.?|IM|" + ORDINAL + r")(?: (?:[A-Z][a-z'’]+|[NSEW])\.?-?){0,2} "
          + WAY + r"\b\.?|(?:[NSEW]\.? )?" + ORDINAL + r" (?:Place|Pl|Way|Court|Ct|Circle)\b(?! ?Cir)\.?|\d{1,2} (?:Place|Street|St)\b\.?(?=" + QUAD + r")|" + NOT_NAME + r"[A-Z][a-z'’]+(?:[A-Z][a-z]+)?(?: [A-Z][a-z'’]+)? (?:(?:Place|Circle)\b\.?|(?:Court|Ct|Pl|Way|Square|Dr|Ter)\b\.?(?=" + QUAD + r"|,? (?:in )?[A-Z][a-z]+(?: [A-Z][a-z]+)?, |,? (?:Apt|Apartment|Unit|#))))"
          + QUAD + r"?(?:,? (?:Apt|Apartment|Unit|#)\.? ?(?:No\. |#)?\w{1,5})?")
# streets of New York that are not called street or avenue
NY = (r"(?<![\w§$.:-])\d{1,5}(?:[-–]\d+)?,? (?:(?:East|West|Upper|E\.|W\.) )?(?:Broadway|Grand Concourse|Bowery|Central Park (?:West|South|North)|Avenue (?:of the Americas|[A-DH-Z])\b|Bruckner Expressway"
      r"|(?:Adam Clayton Powell,?|Martin Luther King,?|Dr\. Martin Luther King,?|Frederick Douglass|Malcolm X)(?: Jr\.?,?)? (?:Boulevard|Blvd|Avenue|Ave|Street|St)\b\.?)(?:,? (?:Apt|Apartment|Unit|#)\.? ?(?:No\. |#)?\w{1,5})?")
# "141 West 116 Street", "3700 E. 153 St.", "2526 Bronx Park East", "749 F.D.R. Drive", "100 United Nations Plaza"
NY += (r"|(?<![\w§$.:-])\d{1,5}(?:[-–]\d+)?,? (?:(?:(?:[Ee]ast|[Ww]est|EAST|WEST|E\.{1,2}|W\.{1,2}|[EW]) \d{1,3} ?(?:st|nd|rd|th|ST|ND|RD|TH)?|\d{1,3}(?:ST|ND|RD|TH|st|nd|rd|th)?) (?:[Ss]treet|STREET|St|ST|[Aa]venue|AVENUE|Ave|AVE|[Rr]oad|ROAD|[Pp]lace|PLACE|[Dd]rive|DRIVE|PL)\b\.?|Bronx Park (?:East|West|South|North)|F\.? ?D\.? ?R\.? Drive"
       r"|(?:United Nations|U\.?N\.?) Pl?[ia]za|(?:" + NOT_NAME + r"[A-Z][a-z'’]+ ){1,2}(?:Plaza|Path|Crescent|Loop|Oval|Walk|Mews|Bend|Expressway|Concourse|Turnpike|Tpke|PI|Heights|Park (?:East|West|South|North))\b\.?|[A-Z][A-Z]+ (?:[A-Z]+ )?(?:STREET|AVENUE|ROAD|PLACE|DRIVE|LANE|BOULEVARD|PARKWAY)\b)(?:,? (?:Apt|Apartment|Unit|APT|#)\.? ?(?:No\. |# ?)?\w{1,5})?")
# streets of California: "55 Via Verde", "1200 El Camino Real", "2100 Broadway", "400 Example Way", "9000 Highway 9", "77 EXAMPLE STREET"
CA = (r"(?<![\w§$.:-])(?<!Nos\. )(?<!No\. )\d{1,5}(?:[-–]\d+)?,? (?:(?:[NSEW]\.?|North|South|East|West) )?(?:The Embarcadero|Broadway|Alameda de las Pulgas|(?!(?:Los (?:Angeles|Gatos|Altos|Alamos)|Las (?:Vegas|Cruces)|El (?:Paso|Salvador|Cerrito|Centro|Dorado))\b)(?:El|La|Las|Los|Via|Calle|Camino|Avenida|Paseo|Corte|Rancho|Vista|Loma) (?!Prieta|Nino|Niño)(?:(?:de|del|la|las|los|el) ){0,2}[A-Z][a-z]+(?: (?:de|del|la|las|los|el|[A-Z][a-z]+)\b){0,2}(?! ?v\.)"
      r"|(?:State |U\.S\. |County )?(?:Highway|Hwy\.?|Road|Route|Avenue) \d{1,3}\b|(?:" + NOT_NAME + r"[A-Z][a-z'’]+ ){1,2}(?:Plaza|Path|Crescent|Loop|Walk|Row|Commons?|Glen|Canyon|Grade|Expressway|Real|Way|Heights)\b(?! (?:v\.|Inc|LLC|Corp))|\d{1,3}(?:ST|ND|RD|TH|st|nd|rd|th) (?:STREET|AVENUE|ST|AVE)\b\.?"
      r"|[A-Z][A-Z]+ (?:[A-Z]+ )?(?:STREET|AVENUE|ROAD|PLACE|DRIVE|LANE|BOULEVARD|PARKWAY|COURT|WAY|CIRCLE)\b)(?:,? (?:Apt|Apartment|Unit|APT|#)\.? ?(?:No\. |# ?)?\w{1,5})?")
# of Massachusetts: "12 Example Street Rear", "4 Fenway", "9 Example Wharf", "77 EXAMPLE STREET"
MA = (r"(?<![\w§$.:-])(?<!Nos\. )(?<!No\. )\d{1,5}(?:[-–]\d+)?[A-C]?,? (?:(?:North|South|East|West|Old|Upper|Lower) )?(?:(?:The )?(?:Fenway|Riverway|Arborway|Jamaicaway)\b|Broadway|(?:Route|Rte\.?|Highway) \d{1,3}[A-C]?\b|(?:" + NOT_NAME + r"[A-Z][a-z'’]+ ){1,2}(?:Plaza|Path|Crescent|Loop|Walk|Row|Commons?|Wharf|Turnpike|Tpke|Extension|Ext|Chase|Heights|Village|Green|Park|Hill|Way|Circle|Place|Cir|Crossing|Landing|Ridge)\b\.?(?! (?:v\.|Inc|LLC|Corp))"
      r"|\d{1,3}(?:ST|ND|RD|TH|st|nd|rd|th) (?:STREET|AVENUE|ST|AVE)\b\.?|[A-Z][A-Z]+ (?:[A-Z]+ )?(?:STREET|AVENUE|ROAD|PLACE|DRIVE|LANE|BOULEVARD|PARKWAY|COURT|WAY|CIRCLE|TERRACE)\b)(?:,? (?:Apt|Apartment|Unit|APT|#)\.? ?(?:No\. |# ?)?\w{1,5})?")
# of Virginia: Massachusetts's, and the many courts, runs and pikes of its suburbs: "4100 Example Court", "77 Example Run"
VA = MA + (r"|(?<![\w§$.:-])(?<!Nos\. )(?<!No\. )(?!(?:19|20)\d\d )\d{3,5},? (?:(?:North|South|East|West|Old|Upper|Lower|[NSEW]\.) )?(?:" + NOT_NAME + r"[A-Z][a-z'’]+(?:[A-Z][a-z]+)? ){1,2}(?:Court|Ct|Run|Pike|Square|Trace|Mews|Arch|Quay|Reach|Bend|Cove|Point|Knoll|Dr|Ter|Pl)\b\.?(?! (?:v\.|Inc|LLC|Corp|of Appeals))"
           r"(?:,? (?:Apt|Apartment|Unit|APT|#)\.? ?(?:No\. |# ?)?\w{1,5})?")
# of Philadelphia: the streets after a direction are often left without "Street": "5200 N. Example"
PA = VA + (r"|(?<![\w§$.:-])(?<!Nos\. )(?<!No\. )(?!(?:19|20)\d\d )\d{2,5}(?:[-–]\d+)?,? (?:[NSEW]\.|North|South|East|West) (?:" + NOT_NAME + r"(?!Carolina|Dakota|Virginia|Jersey|Korea|America|Africa|Side)[A-Z][a-z'’]+|\d{1,3}(?:st|nd|rd|th))\b(?! (?:v\.|Inc|LLC|Corp|Cir|F\.|S\.))")
# of Baltimore and Washington's Maryland suburbs: Philadelphia's, since "1200 N. Example" is common there too
MD = PA
LOCAL = {'ilnd': PA, 'nyed': PA + '|' + NY, 'nywd': PA + '|' + NY, 'nynd': PA + '|' + NY, 'njd': PA, 'ded': PA, 'pamd': PA, 'pawd': PA, 'nysd': NY, 'cand': CA, 'mad': MA, 'vaed': VA, 'paed': PA, 'mdd': MD}
RX_STREET = re.compile((STREET + '|' + LOCAL[KEY] if KEY in LOCAL else STREET).replace("[a-z'’]", "[a-zà-ÿ'’]"))
# an address broken over two paragraphs: "she resided at 180" / "Hawthorne Avenue, Apartment 2A"
RX_BROKEN = [re.compile(r"\b(?:resid(?:es?|ed|ing)|lives?|lived|living|home|residence|apartment) (?:is |was |located )?at (\d{1,5})$"), re.compile(r"^((?:[A-Z][a-z'’]+ ){1,2}" + WAY + r",? (?:Apt|Apartment|Unit)\.? ?#? ?\w{1,4})\b"),
             # a home's address, whatever its street is called: "her home located at 4 Example Bend"
             re.compile(r"\b(?:home|residence|resid(?:es|ed|ing)|liv(?:es|ed|ing))\b[^.;\d]{0,40} at (\d{1,5}(?:-\d+)? (?:[NSEW]\.{1,2} )?(?:[A-Z][a-z'’]+(?:-[A-Za-z][a-z]+)?|\d{1,3}(?:st|nd|rd|th))(?: [A-Z][a-z'’-]+){1,3})")]
RX_HOME = re.compile(r"\b(?:resid(?:e[ds]?|ing|ent|ence|ences)|liv(?:es|ed|ing)|homes?|homeowners?|house|household|dwelling|domicil\w+|(?:his|her|their|plaintiff['’]s|defendant['’]s|petitioner['’]s) (?:mailing )?address"
                     r"|mother|father|grandmother|sister|brother|girlfriend|boyfriend|wife|husband|(?:his|her|their) (?:real )?property|bedroom|driver['’]s license|eviction|evicted|foreclos\w+|mortgag\w+|apartments?|return address|pro se|c/o|occupants?|tenants?|to search|warrants?)\b|\b(?:Mr|Mrs|Ms|Dr)\. [A-Z]", re.I)
# an address stays only where the words next to it say that it is an office, a business or a public place, and none that it is someone's home
RX_OFFICE = re.compile(r"\b(?:Suite|Ste|Floor|offices?|Inc|LLC|L\.L\.C|LLP|P\.C|Corp|Corporation|Company|Co\.|Bank|restaurant|stores?|supermarket|market|Pharmacy|station(?! ?wagon)|terminal|hotel|inn|nightclub|night ?club|clinic|hospital|school|university|church|"
                       r"embassy|chancery|headquarters|Department|Dep['’]t|Bureau|Commission|Agency|Administration|Attorney General|Counsel|Attorneys? for|shelter|office building|museum|jail|prison|courthouse|court|library|theater|theatre|mailroom|garage|center|liquor|Mayor|White House|Clerk)\b", re.I)
# addresses of courts and agencies, whatever stands next to them
RX_PUBLIC = re.compile(r"225 Cadman|(?:100|610) Federal Pl|2 Federal Pl|27[15] Cadman|(?:1|One) Pierrepont|147 Pierrepont|15 Metro ?[Tt]ech|1[0-9] MetroTech|100 Carman|1[01]0 Center Dr|80 29th St|1[02]0 Schermerhorn|125-01 Queens B|88-[01]\d Sutphin|320 Jay|360 Adams|(?:1|One) West St|100 Veterans|262 Old Country|1490 Franklin|26 Federal Pl|120 Livingston|65 Court St|110 Livingston|(?:1|One) Police Pl|900 Fulton|240 Old Country|400 County Seat|7 Metro|402 E(?:ast|\.) State|50 Walnut|400 Cooper|401 Market St|970 Broad|25 (?:W(?:est|\.) )?Market St|124 Halsey|844 (?:N(?:orth|\.) )?King|824 (?:N(?:orth|\.) )?Market|820 (?:N(?:orth|\.) )?French|500 (?:N(?:orth|\.) )?King|1181 Paddock|1301 E(?:ast|\.) 12th|168 Frontage|215 (?:S(?:outh|\.) )?Burlington|4295 (?:Route|Rt)|8 Production|625 Evans|101 W(?:est|\.) Lombard|6500 Cherrywood|18[678]\d\d Roxbury|1[34][18]\d\d McMullen|30420 Revells|7931 House of Corr|(?:401|300|500) E(?:ast|\.) (?:Eager|Madison)|1[01][01] N(?:orth|\.) Calvert|36 S(?:outh|\.) Charles|200 St\. Paul Pl|(?:6401|7500) Security B|9000 Rockville Pike|5600 Fishers|10903 New Hampshire|6776 Reisterstown|31 Hopkins|50 Maryland Ave|14735 Main S|6221 Osage|913 Filbert|3535 Market|1[05]15 Market|1500 Market|5500 Pine|401 N(?:orth|\.) 21st|600 University Ave|1800 Elmerton|1920 Technology Park|(?:400|440) N(?:orth|\.) Broad|700 Robbins|601 Market|615 Chestnut|504 (?:W\.|West) Hamilton|(?:1515|1650|1600|1500) Arch|1301 Filbert|1401 (?:JFK|J\.?F\.?K|John F)|(?:750|100) (?:Race|South Broad|S\. Broad)|(?:7901|8001|8151|8201|8215|8301) State R|(?:Three|3) S(?:outh|\.) Penn Sq|900 (?:E\.|East) (?:Market|Eagle)|401 Courthouse Sq|2100 Jamieson|600 Granby|701 (?:East|E\.) Broad St|(?:1600|950|1300|1350|601|600) Penn(?:sylvania|\.) |333 Const|500 Indiana|441 (?:4th|Fourth)|(?:320|501|999|451|1800) (?:First|3rd|Third|E|F|G) S|645 H S|425 (?:2nd|Second) S|1200 New Jersey|400 Maryland|2200 M S|500 Pearl|(?:40|60|80|100|111) Cent(?:re|er) St|40 Foley|100 Church St|300 Quarropas|86 Chambers|120 Broadway\b(?!,? A)|28 Liberty|100 Gold St|350 Jay|\d\d?-\d\d Hazen|4[55]0 Golden Gate|28[04] (?:South|S\.) (?:1st|First)|1301 Clay|1515 Clay|3140 Boeing|1390 Market|850 Bryant|(?:1|One) Dr\. Carlton|95 (?:7th|Seventh) St|70 (?:West|W\.) Hedding|5325 Broder|1455 Market St")
RX_PERSON = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr)\. (?:[A-Z][\w.'’-]* ?){1,4}|[Pp]ro [Ss]e|[Pp]laintiffs?|[Dd]efendants?|[Pp]etitioners?),? ?(?:(?:of|at),? )?$")
MONTH = r"(?:Jan(?:uary|\.)?|Feb(?:ruary|\.)?|Mar(?:ch|\.)?|Apr(?:il|\.)?|May|June?|July?|Aug(?:ust|\.)?|Sept?(?:ember|\.)?|Oct(?:ober|\.)?|Nov(?:ember|\.)?|Dec(?:ember|\.)?)"
DATE = r"(?:[\dO]{1,2}[/-][\dO]{1,2}[/-](?:19|20)?\d\d|" + MONTH + r" \d{1,2}(?:st|nd|rd|th)?, ?\d{4}|\d{1,2} " + MONTH + r",? \d{4})(?!\d|[/-]\d)"
# Western and Northern New York. The list of parties prints whoever has no lawyer with a full address or a prisoner's number: "JANE ROE 12 Example Street
# Troy, New York 12180 Plaintiff, pro se", "JOHN ROE 12345-678 Petitioner", "JOHN ROE 0123456789 Example County Jail"; and calls given by their last seven digits
UPSTATE = [
    ('home', re.compile(r"(?<![\w-])(?<!Suite )(?<!Room )(?<!Box )(?<!BOX )(\d{1,5}(?:-\d+)? (?!(?:[^\n]|\n(?!Plaintiff|Defendant|Petitioner)){0,70}(?:F\.?C\.?I|Box|BOX|Prison|PRISON|Jail|JAIL|Correction|CORRECTION|Facility|FACILITY|Hospital|Penitentiary|Detention|Justice Center|Attorney|ATTORNEY|ESQ|Esq|LLP|LLC|left out))(?!\d{5} (?:Plaintiff|Petitioner|Defendant))[A-Z\d½](?:(?![Pp]ro [Ss]e\b)[^;:§]){3,60}?)(?=,? (?:[A-Z]{2}|N\.Y\.|(?:New|North|South|West) [A-Z][a-z]+|[A-Z][a-z]{3,}),? \d{5}(?:-\d{4})?[\s·.,]{1,4}(?:(?:Plaintiffs?|Petitioners?|Defendants?|Claimants?|Movants?|Respondents?|PLAINTIFF|PETITIONER),? ?)?(?:appearing )?[Pp][Rr][Oo][ -]?[Ss][Ee]\b)")),
    ('account', re.compile(r"(?<=[A-Z]{3}[. ])\s?#?(\d{5}-\d{3}|\d{5,10})(?=[\s·,]{1,4}(?:Petitioner|Plaintiff|Defendant|Movant)\b)")),
    ('account', re.compile(r"\b(?!NY\b|York|YORK|N\.Y|Box|BOX|New|NEW|Room|Suite|SUITE|No\b|In\b|The\b|Jersey|Pennsylvania|January|February|March|April|June|July|August|September|October|November|December)(?:[A-Z][A-Za-z.'’]{2,}|III|II|IV),? #?(?!(?:19|20)\d\d |1[0-4]\d{3} )([A-Z]?-?\d{4,10})(?= (?:[A-Z][\w.'’-]+ ){1,4}(?:Jail|JAIL|Justice Center|Correctional (?:Facility|Center|Institution)|Penitentiary)\b)")),
    ('account', re.compile(r"[Pp]ro [Ss]e[ ·,]{1,4}(\d\d-[A-Z]-\d{4})\b")),
    ('account', re.compile(r"[Pp]ro [Ss]e[ ·,]{1,4}#?(?!\d\d-?C[VR])([A-Z]?-?\d[\dA-Z-]{4,13})(?= (?:[A-Z][\w.'’]* ){0,6}(?:Jail|JAIL|Justice|Correctional|Detention|Psychiatric|Holding|CNY|STARC|C\.F)\b)")),
    ('account', re.compile(r"\b(?!CIV|CRIM|DKT|DOCKET|INDEX|CASE|CONST|LEXIS|APP)[A-Z][A-Z-]{2,}[ ,.]{1,3}(?:(?:JR|SR|II|III|IV|Jr|Sr)\.?,? )?#?([A-Z]{0,2}\d[\dA-Z-]{4,13})(?=[\s·,]{1,4}(?:Petitioner|Plaintiff|Defendant|Movant|CNYPC|Post Office Box)\b)")),
    ('account', re.compile(r"(?:^|· )(\d{6,10})(?= (?:[A-Z][\w.'’-]+ ){1,4}(?:Jail|Justice Center|Correctional)\b)")),
    ('account', re.compile(r"\b([O0-9]\d-[A-Z]-\d{4,8}(?:-\d\d)?)(?= [A-Z][a-z]+ Correctional)")),
    ('account', re.compile(r"\b(\d{3}-\d{3}-\d{3})(?= [A-Z][\w ]{3,40}Detention)")),
    ('home', re.compile(r"[Pp]ro [Ss]e (\d{1,5} [A-Z][a-z]+ Apartments)\b")),
    ('home', re.compile(r"\b(\d{1,5} □+ (?:[NSEW][a-z]+ )?[A-Z]?[a-z]* ?(?:Street|Avenue|Road))")), ('home', re.compile(r"\bresiding at (\d{1,5} (?:Rt|Route|Rte)\.? \d+)")),
    ('home', re.compile(r"[Pp]ro [Ss]e,[^;]{0,60}; (\d{1,5} [A-Z][^;]{5,60}?),? [A-Z]\w+, [A-Z][a-z]+ \d{5}\b")), ('account', re.compile(r"\bDIN ?#? ?(\d\d-?[A-HRT]-?\d{4})\b")),
    ('phone', re.compile(r"\b(?:called|calling|contact\w*|dialed|pager)\b[^.;]{0,45}?\b(?:on|using|at|as) (\d{3}-\d{4})\b(?!-)")), ('phone', re.compile(r"(?<!telephone )\b(?:the|recorded|listed) (?:the )?number (\d{3}-\d{4})\b(?!-)")),
    ('phone', re.compile(r"(?<![\d-])(\d{3}-\d{4})(?= (?:was (?:a cell|his|her)|as the telephone))")), ('phone', re.compile(r"(\d{3}- ■ \d{3}-\d{4})")),
    ('dob', re.compile(r"\bdates of birth: [^;.]{0,30}, and (" + MONTH + r" \d{1,2}, \d{4})")),
    ('home', re.compile(r"\b(\d{2,5} \\ (?:(?:North|South|East|West) )?[A-Z][a-z]+ (?:Street|Avenue|Road))")), ('home', re.compile(r"\b(?:residing|residence|resided|resides|house|house located|home|lived|lives|address,? i\.? ?e\.?,?) (?:at )?(\d{2,5} (?:\\ )?(?:(?:North|South|East|West) )?(?!Penfield)[A-Z][a-z]{2,}(?:- ?[a-z]+)?)\b(?!-)(?! (?:[A-Z][a-z]+ )?(?:St|Str|Street|Ave?|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Pl|Place|Ter|Terrace|Cir|Circle|Pkwy|Parkway|Blvd|Boulevard|Boul|Court|Ct|Plaza|Park|Way|Row|Hwy|Highway|Extension|Route)\b)(?!,? (?:NY|N\.Y))")),
] if KEY in ('nywd', 'nynd') else []
NSEW = r"(?:[NSEW]\b\.?|North|South|East|West)"
ROADS = r"(?:Street|Str?\b\.?|Avenue|Ave\b\.?|Road|Rd\b\.?|Drive|Dr\b\.?|Lane|Ln\b\.?|Way|Court|Ct\b\.?|Circle|Cir\b\.?|Place|Pl\b\.?|Boulevard|Blvd\b\.?|Highway|Hwy\b\.?|Pike|Terrace|Ter\b\.?|Extension|Ext\b\.?|Hill|Run|Trail|Alley|Row|Loop|Square|Heights|STREET|AVENUE|ROAD|DRIVE|LANE|WAY|COURT|CIRCLE|PLACE|BOULEVARD|HIGHWAY|PIKE|TERRACE|(?:ST|AVE|RD|DR|LN|CT|CIR|PL|BLVD|HWY|TER|EXT)\b\.?)"
RX_POBOX = re.compile(r"\b((?:P\. ?O\.?|PO|P\.O|Post Office|POST OFFICE) ?(?:Box|BOX) ?#?\d{1,6})(?=,?\s{1,120}(?:[A-Z][\w.'’]+ ){0,3}[A-Z][\w.'’]+,? (?:[A-Z]{2}|Pa\.|Pennsylvania),? {0,2}\d{5})")
RX_BOXES = re.compile(r"(?i)\bS\.? ?C\.? ?[I1l]\b|\bSci\b|prison|jail|correction|penitentiary|\bU\.?S\.?P\b|\bF\.? ?[CDM]\.? ?[ICO]\b|detention|processing|smart comm|\bcamp\b|court|clerk|office of|\boffice\b|department|bureau|agency|\bLL[CP]\b|\bInc\b|\bP\.?C\.|esq|law |attorney|counsel for|company|bank|insurance|\bunit\b|number left out|\b[A-Z]{2}[- ]?\d{4}\b|\d{5}-\d{3}")      # a prison's or an office's own box stays
PENNSYLVANIA = [                        # its prisoners have two letters and four figures ("AB-1234"), of old one letter; county jails and immigration use figures
    ('account', re.compile(r"(?<![\w-])([A-Z]{2}[- ]{0,2}\d{4})(?=(?:[\s·,.;:|/()—–-]{1,5}|\s{1,120})(?:□ )?(?:S\.? ?C\.? ?[I\]l]|Sci\b|SCI|5\.€|State Corr|\([Vv]ia|P\.? ?O\.? |PO Box|Post Office|Smart Comm|\d{1,5} [A-Z][a-z]+ [A-Z]|\[address|Quehanna|Cambridge Springs|Muncy))")),
    ('account', re.compile(r"(?<![\w/=.-])(?<!\d )(?<![Cc]ell )(?!(?:HB|SB|HR|CC|CV|CR|CP|EX|LS|EQ|BR|ED|PA|AC|FR|DC|AR|OR|NY|MD|CM|GC|IC|ID|EO|BC|AD|AP|JD|JB|JC|FB|LC|GA|GB|CA|DE|CO|IN|MC|PL|PN|NE|LR)-?\d)([A-Q][A-Z]-?\d{4})(?![\w-]|\.\d)")),
    ('account', re.compile(r"(?<![\w-])([A-Z]-?\d{4})(?=(?:[\s·,]{1,4}|\s{1,120})(?:S\.? ?C\.? ?I|P\.? ?O\.? Box|State Corr|Plaintiff|Petitioner|Defendant))")),
    ('account', re.compile(r"\b(?:[Ii]nmates?|[Ii]/m|inmate number|[Nn]umber) (?:[A-Z][\w.'’-]+,? ){0,3}([A-Z]{2}[- ]?\d{4})\b")),
    ('account', re.compile(r"(?:\b[Ii]nmates? [^.;]{0,60}?|\b[Rr]eg\w*\.?”? ?(?:[Nn]o\.?|[Nn]umber|#)?”? ?(?:of )?“?#? ?|, [A-Z][a-z]+ \(|\band [A-Z][a-z]+ [A-Z][a-z]+ |[Ii]ncident report No\. )(\d{5}-\d{3})A?\b")),
    ('account', re.compile(r"\b(A ?#? ?\d{3}[- ]?\d{3}[- ]?\d{3})\b(?! ?\()")),
    ('account', re.compile(r"(?<![\w.,:§$/-])(?<!PA )(?<!Pa )(?<!Pa\. )(?<!OH )(?<!Box )(?<!BOX )(\d\d-\d{3,5}|\d{3,4}/PI-\d{3,6}|\d{5,8})(?=\s{1,120}(?:[A-Z][\w.'’-]+ ){1,3}(?:Jail|JAIL|Prison|PRISON|Processing Center|Correctional)\b)")),
    # the list of those the order is mailed to: "cc: Jane Roe 9999 Example Church Rd. Latrobe, PA 15650"
    ('home', re.compile(r"(?<![\w.,§$:#-])(?<!Suite )(?<!Room )(?<!Box )(?!700 Grant|228 Walnut|235 N|240 W|197 S|17 S|1501 N|19 E)(\d{1,5}[A-Z]? (?:½ )?(?:[NSEW]\.? |North |South |East |West )?(?:[A-Z\d][\w.'’-]* ){1,5}?" + ROADS + r"(?:,? (?:Apt|APT|Apartment|Unit|Lot|#)\.? ?#?\w{1,4})?|\d{1,5} (?:Rt|Rte|Route|State Route|State Road|SR|Old Route|US|U\.S\.)\.? \d{1,4}(?: [NSEW][a-z]*)?(?:,? (?:Apt|Apartment|Unit|Lot|#)\.? ?#?\w{1,4})?|\d{1,5} (?:NORTH|SOUTH|EAST|WEST|North|South|East|West|[NSEW]\.?) \d{1,3}(?:TH|ST|ND|RD|th|st|nd|rd)(?: (?:Apt|Apartment|Unit)\.? ?\w{1,4})?)(?=,?\s{1,120}(?:[A-Z][\w.'’]+ ){0,3}[A-Z][\w.'’]+,? (?:[A-Z]{2}|Pa\.|Penna\.|Pennsylvania|Ohio),? {0,2}\d{5})")),
    ('home', re.compile(r"(?<![\w.,§$:#-])(\d{1,5} (?:Boulevard|Blvd\.?|BLVD\.?) (?:of the|OF THE) (?:Allies|ALLIES))(?=,?\s(?i:Pittsburgh),? (?:PA|Pa\.),? \d{5})")),
    ('home', RX_POBOX), ('phone', re.compile(r"\bplaced by [^.;]{0,60}? to telephone number (\(\d{3}\) \d{3}-\d{4})")),
    ('home', re.compile(r"(?<![\w.,§$-])(\d{1,5}[A-Z] (?:[NSEW]\.|North|South|East|West) \d{1,3}th? (?:Street|St\b\.?))")),
    ('home', re.compile(r"(?<![\w.,§$-])(\d{1,5} ?(?:½|%|1/2) (?:[NSEW]\. )?[A-Z][a-z]+(?: [A-Z][a-z]+)? " + ROADS + ")")),
    ('home', re.compile(r"(?<![\w.,§$-])(\d{1,5} " + NSEW + r" \d{1,3}(?:[\"”'’]{1,2}|TH|ST|ND|RD)? (?:Street|St\b\.?|STREET))")),
    ('home', re.compile(r"(?<![\w.])((?:R\.? ?[DR]\.?|R\.? ?F\.? ?D\.?|Rural (?:Route|Delivery)) ?(?:#|No\. )? ?\d{1,2},? Box ?#? ?\d+[A-Z-]*)")),
    ('home', re.compile(r"\b(?:home|house|resid\w+|lives?|lived|living)\b[^.;:]{0,40}? at (\d{1,5} (?:" + NSEW + r" )?[A-Z][\w-]+(?: [A-Z][\w-]+)? " + ROADS + ")")),
] if PENN else []
RX_PRIVATE = [
    ('ssn', re.compile(r'(?<![\d-])\d{3}[-–‑]\d{2}[-–‑]\d{4}(?![\d-])')),
    ('ssn', re.compile(r'\b(?:[Ss]ocial [Ss]ecurity (?:[Nn]umber|[Nn]o\.?|#)|SSN|S\.S\. ?#)[^.;\d]{0,25}(\d{3}[ -]?\d{2}[ -]?\d{4}|\d{4})\b(?! (?:tax|U\.S))')),
    ('dob', re.compile(r"\b(?:[Bb]irth ?dates?|[Bb]irthdays?|[Dd]ates? of [Bb]irth|DATES? OF BIRTH|D\.?O\.?B\.?|born|Born(?= (?:on|in|at)))\b(?! (?:(?:abroad|in [^.;]{3,40}) )?(?:on or |prior|before|after|between))[^;]{0,90}?\b((?:[\dO]{1,2}[/-][\dO]{1,2}[/-](?:19|20)?\d\d)|(?:" + MONTH + r" \d{1,2}(?:st|nd|rd|th)?(?:, ?\d{4})?)|(?:\d{1,2} " + MONTH + r",? \d{4}))(?!\d|[/-]\d)")),
    ('dob', re.compile("(" + DATE + r") (?:Date of Birth|DOB)\b")),
    ('dob', re.compile(r"\b(?:turn(?:ed|s)|reached the age of|attained the age of) (?:\d\d?|[a-z]+teen|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:twenty|thirty|forty|fifty|sixty|seventy)(?:-[a-z]+)?)(?: years old| years of age)?,? on (" + DATE + ")")),
    ('dob', re.compile(r"\[date left out\](?:,? or| to) (" + DATE + ")")),
    ('dob', re.compile(r"\[date left out\],? and (" + DATE + r"),? respectively")),
    ('phone', re.compile(r'(?<![\d.-])[({\[]\d{3}[)}\]][)}\]]? ?\d{3}[-.–] ?\d{4}(?![\d-])|(?<![\d./-])\d{3}/\d{3}-\d{4}(?![\d-])|(?<![\d./§-])\d{3} \d{3}-\d{4}(?![\d-])|(?<![\d./-])\d{3}- ?\d{3}- ?\d{4}(?![\d-])')),
    ('phone', re.compile(r"\b(?:tele|cell(?:ular)? ?)?phones?\b(?: (?:numbers?|calls?|company|records))?[^;]{0,160}?(?<!at )(?<!pp\. )(?<!p\. )(?<!Tr\. )(?<!No\. )(?<!Nos\. )(?<!\d, )(?<!\(Tr\. )(?<![\d§.-])(?<!\d )(\d{3}-\d{4})(?![\d-])(?! ?\((?:\d|19|20))")),
    ('phone', re.compile(r"\b(?:called|calling|dialed|calls to|calls from) (\d{3}-\d{4})(?![\d-])")),
    ('phone', re.compile(r"(?<![\d§.-])(?<!at )(?<!Tr\. )(\d{3}-\d{4})(?= (?:telephone|phone|cell))")),
    ('phone', re.compile(r'(?<![\d.-])(?:\(? ?\d{3} ?\) ?|\d{3}[-.–])\d{3}[-.–]\d{4}(?![\d-])')),
    ('phone', re.compile(r"\b(?:tele|cell(?:ular)? )?(?:phone|pager|beeper|fax|[Cc]all(?: \w+)?(?: at)?|that['’]s|Day|Evening)\b(?: (?:numbers?|[Nn]os?\b\.?))?[^.;\d]{0,20}((?:1-)?(?:\d{3}[-–])?\d{3}[-–]\d{4})(?![\d-])")),
    ('mail', re.compile(r'(?<![\w@/])[\w.+-]+ ?@ ?(?:[\w-]+(?:\. ?[\w-]+)*\. ?(?:com|net|org|edu|gov|mil|us|info|biz|co\.\w\w)\b|[\w-]+(?:\.[\w-]+)+|(?=…|\.\.\.))')),
    ('account', re.compile(r"\b(?:accounts?|acct|passport|licen[sc]e|alien|card|polic(?:y|ies)|VIN|tag|plate|(?<!Fed\. )(?<!Fed\.)Reg(?:ister|\.)|inmate|PDID|DCDC|DIN|NYSID|[Bb]ook (?:and|&) [Cc]ase|USM|I\.?D\.?)[.,]? ?(?:registration )?(?:numbers?|nos?[.,]?|#)?(?: ?(?:is|was|ending in))?[ :(#)·\n]{0,8}((?=[A-Z\d –-]*\d{3})[A-Z]{0,4}-?\d[A-Z\d]*(?:[ –-][A-Z]?\d[A-Z\d]*)*)", re.I)),
    ('account', re.compile(r'\b((?=[A-Z\d]*[A-Z][A-Z\d]*[A-Z])(?=[A-Z\d]*\d{4,6}\b)[A-HJ-NPR-Z\d]{17})\b')),      # a car's number, whatever it is called
    ('account', re.compile(r"\b[Aa]ccounts?(?: (?:[Nn]umbers?|[Nn]os\.))? \d{5,12}(?:, \d{5,12})*,? and (\d{5,12})\b")),
    ('account', re.compile(r'(?<!Case )(?<!Case No\. )(?<!Bankr\. )(?<![\d-])((?!(?<=No\. )\d\d-[CFH]-|(?<=C\.A\. )|(?<=Nos\. ))\d\d-[A-HRT]-\d{4})(?![\d-])')),      # a New York prison's number for a person; 'No. 94-C-5458' is a case in Chicago
    ('account', re.compile(r'\bVIN\b[ :#]{0,3}(?:[Nn]umbers? |[Nn]o\. )?([A-HJ-NPR-Z\d]{11,17})\b')),
    ('account', re.compile(r"(?<![\w$§.])#? ?(\d{3,4} \d{3,4} \d{4}(?: \d{4})?)(?= ?\((?:CD|checking|savings)|,? (?:held|in the name))")),
    # New York City's inmate numbers ("B&C No. 1234567890") and state ones ("DIN #12A345"); Queens addresses printed without "th" ("123-45 1678 Street")
    ('account', re.compile(r'\bB ?& ?C(?: ?No\.?|:| ?#)? ?#?(\d{7,12})\b|\bDIN ?#? ?(\d\d[A-Z]\d{3,4})\b')),
    ('home', re.compile(r'(?<![\d-])(\d{2,3}-\d{2} \d{2,4} (?:Street|Avenue|Road|Drive|Place)\b)')),
    ('account', re.compile(r'\b(\d{7,8}[A-Z])(?= NYSID)|\baccount (?:\[number\] |n\* ?)(\d{5,12})\b|\bPlates (?:license |a )((?:[A-Z]{2,3})?\d{4,6})\b')),
    # a California prison's or jail's number for a person: "CDCR No. AB1234", "John Doe (K-12345)", "PFN: ABC123"
    ('account', re.compile(r"\b(?:CDCR?|CDC-?R|PFN|[Pp]risoner|[Ii]nmate|[Bb]ooking)\b\.? ?(?:[Ii]dentification )?(?:[Nn]umbers?|[Nn]os?\.?|ID|#)?[ :#(]{0,3}([A-Z]{1,3}-?\d{3,6}|\d{8,10})\b")),
    ('account', re.compile(r"(?<=[a-zA-Z.] \()#? ?([A-HJKPTVWXZ]-?\d{5}|[A-Z]{2}-?\d{4})(?=\))|(?<=[A-Z]{3}, )#? ?([A-HJKPTVWXZ]-?\d{5}|[A-Z]{2}-?\d{4})(?=,)")) if PRISON else ('account', re.compile(r'(?!)')),
    ('account', re.compile(r'\b(A ?#? ?\d{2,3}[- ]\d{3}[- ]\d{3})\b')),
] + ([
    # in a caption, "JOHN ROE, ABC123, Case No. 25-cv-00001"; after a name, "inmate Roe #AB1234"; on a line of its own, "(K12345)"
    ('account', re.compile(r"[A-Z]{2}\.?, #? ?([A-Z]{1,3}-?\d{3,8}|\d{5,10}),? Case No")),
    ('account', re.compile(r"(?:[a-z\]](?: [-–])?|\b[A-Z]{3,}|\d) #(?:<)? ?([A-Z]{2}-?\d{4}|[A-HJ-NPTV-Z]-?\d{5}|A\d{5})\b(?!\d)")),
    ('account', re.compile(r"\bASC # ?([A-Z]?-?\d{5,6})\b|\bADCRR #?(\d{5,6})\b")),
    ('account', re.compile(r"^\(?#? ?([A-Z]{2}-?\d{4}|[A-HJ-NPTV-Z]-?\d{5})[),.]*$")),
] if PRISON else []) + ([
    # "JOHN ROE T12345;" in a caption, "Marco Roe, #12345-678" with the federal prisons' number
    ('account', re.compile(r"(?<=[A-Z]{3} )#? ?([A-Z]-?\d{5})(?=[;,])")), ('account', re.compile(r"(?<=[a-zA-Z],) ?#? ?(\d{5}-\d{3})\b(?!-)")),
] if NEW else []) + ([
    # Virginia's prisons: "JOHN ROE, #1234567", "offender Roe #1234567", "Roe 1234567 VDOC"; the federal prisons' "(#12345-678)"; "A# 24553377"
    ('account', re.compile(r"\b(?!Parcel|Grievance|Bates|Claim|Exhibit|Doc|Ex\b|Tract|Lot)[A-Z][A-Za-z'’]*\.?,? \(?# ?(\d{6,7})\b(?!-)")),
    ('account', re.compile(r"\b(\d{7}),? (?:VDOC|VA\.? DOC|V\.D\.O\.C)")),
    ('account', re.compile(r"(?:# ?|\b[Rr]eg(?:ister|\.) (?:[Nn]o\.|[Nn]umber) |\b[Nn]umber,[”\"] type )(\d{5}-\d{3})\b(?!-)|\b(\d{5}-\d{3})(?= (?:FCC|FCI|USP)\b)")),
    ('account', re.compile(r"\bA ?# ?(\d{8,9})\b")),
    ('account', re.compile(r"\b[Aa]ccounts?(?: [Nn]umbers?| [Nn]os\.)? [A-Z\d]+ (?:&|and) (\d{2}[A-Z]\d{6})\b|\blicense # \S+ [—–-]+ (\d{6})\b|[Hh]andwritten\] ?# ?(\d{5})\b")),
    ('account', re.compile(r"\b(\d{7})(?=, [A-Z]{3,5}-\d{4}-\d{4})|^\(?#? ?(\d{5}-\d{3})\)?$")), ('home', re.compile(r"\b(\d{1,5} [A-Z][a-z]+ \[sic\] (?:Drive|Street|Avenue|Road|Lane|Court))\b")),
] if LATER else []) + ([
    # Pennsylvania's licence numbers, a car's number read with spaces in it, "born on July-30, 1949"
    ('account', re.compile(r"\bOLN #? ?((?=[A-Z\d-]*\d{4}|\d-\d{3})[A-Z\d][A-Z\d -]{5,20}\d)\b")), ('account', re.compile(r"\bVIN:? ?#?:? ?((?=[A-Z\d ]*\d{5})[A-Z\d]{1,8} [A-Z\d]{2,12}(?: [A-Z\d]{3,17})?)\b")),
    ('account', re.compile(r"\bVIN ?#([A-Z\d]{17})\b(?!, \d+ F)")), ('dob', re.compile(r"\bborn on (" + MONTH + r"- ?\d{1,2}, \d{4})")),
    # a street's name broken by a line's end, a rural route, a house given without the word "Street"
    ('home', re.compile(r"\b(\d{2,5} (?:[NSEW]\. )?[A-Z][a-z]+- ?[a-z]+ (?:Street|Avenue|Road|Drive|Lane|Terrace|Place))\b")), ('home', re.compile(r"\b(\d{2,5} [—–-] ?[A-Z] [A-Z][a-z]+ (?:Street|Avenue|Drive|Road))\b")),
    ('home', re.compile(r"\b(R\. ?[DR]\. ?(?:# ?|No\. ?)?\d+, Box \d+)\b")), ('home', re.compile(r"\b(?:lives?|lived|living|resid(?:es|ed|ing)) at (\d{2,5} (?:[NSEW]\. )?[A-Z][a-z]{3,})(?=[.,;:)”\"?]|$| [a-z(])")),
    ('home', re.compile(r"\b(\d{2,5} [A-Z][a-z]+ (?:street|avenue|road|drive|lane))(?= \[sic\])")), ('home', re.compile(r"\b(\d{2,5} [NSEW]\.? \d\d?(?:st|nd|rd|th)) in Philadelphia\b")),
    ('phone', re.compile(r"(?<![\d-])(\d{3}-\d{4})(?=,? (?:ext[’']?s?\b|\(lives|\d{3}-\d{4}|\[number))")), ('dob', re.compile(r"\b[Dd]ate of birth is [^.]{5,40}?\(not (" + MONTH + r" \d{1,2}, \d{4})\)")),
    ('account', re.compile(r"\bV\. ?A\. File No\. ?(\d[\d ]{6,12}\d)\b")), ('ssn', re.compile(r"\bsocial security[^.]{0,60}? ending in (\d{4})\b", re.I)),
] if SINCE else []) + ([
    # Maryland's prisoners: "JOHN ROE, #123-456", "(#123456)", "DOC # 123-456", "SID # 1234567", "Prisoner Identification No. 123-456"
    ('account', re.compile(r"\b(?!Parcel|Grievance|Bates|Claim|Exhibit|Doc|Ex\b|Tract|Lot|ECF|Case|Report)[A-Z][A-Za-z'’]*\.?,? \(?# ?(\d{3}-\d{3,4})\b(?![-\d])")), ('account', re.compile(r"\b(?:DOC|SID|DPSCS|DPDS|[Ii]nmate|[Pp]risoner|[Dd]etainee)\b\.?(?: ?(?:[Ii]dentification|ID|I\.D\.))?(?: ?(?:[Nn]umber|[Nn]os?\.?|#))+:? ?(\d{3}-?\d{3,4})\b")),
    # the second of two numbers ("#123-456, #234-5678", "#123-456, 1234567"), one broken by a space, a cab's plate, numbers in a wiretap order or a list of calls
    ('account', re.compile(r"# ?\d{3}-?\d{3,4}(?: ?[,/*]| and)+ ?(?:SID )?(?:[Nn]o\. )?#? ?(\d{3}-?\d{3,4}(?:-\d{3})?)\b(?![-\d])")), ('account', re.compile(r"\bSID [Nn]o\. (\d{3}- \d{4})\b")), ('account', re.compile(r"#(\d{3,4}-\d{3}/\d{3}-\d{4})\b")),
    ('account', re.compile(r"#(\d{7}|\d{4}-\d{3})(?=,? \*)")), ('account', re.compile(r"\blicense plate of ([A-Z]{1,3}\d{4,6})\b")),
    ('phone', re.compile(r"\b(?:[Nn]umbers?|telephones? (?:with )?Nos?\.) (\d{3}-\d{4})\b(?!-)")), ('phone', re.compile(r"^(?:\d{3}-\d{4} )*(?:and )?(\d{3}-\d{4})[;.]")),
    # homes on streets named without "Street": "21 Example, Owings Mills, Maryland", "lives at 2501 Ex-ample"
    ('home', re.compile(r"(?<![\d,.§$-] )(?<![\d.,$-])\b((?!(?:19|20)\d\d )\d{1,5} (?!North|South|East|West|January|February|March|April|June|July|August|September|October|November|December)(?![A-Z][a-z]+ (?:Street|Avenue|Road|Drive|Highway|Lane|Court|Boulevard|Parkway|Pike|Way|Place|Circle|Terrace)\b)[A-Z][a-z]{4,}(?:-[a-z]+| [A-Z][a-z]+| [NSEW])?)(?=,? (?:in )?(?:Baltimore|Owings Mills|Laurel|Silver Spring|Rockville|Gaithersburg|Germantown|Bethesda|Hyattsville|Bowie|Columbia|Towson|Pikesville|Randallstown|Glen Burnie|Annapolis|Frederick|Hagerstown|Salisbury|Waldorf|Suitland|Upper Marlboro|Oxon Hill),? (?:Maryland|MD|Md\.))")),
    ('home', re.compile(r"\b(?:lives|lived|resides|resided) at ((?!(?:19|20)\d\d )\d{1,5} [A-Z][a-z]+(?:-[a-z]+)?(?: [A-Z][a-z]+)?)(?=[.”]|,? (?:and|in|on|with|for)\b|$)")),
    ('account', re.compile(r"[*·] ?#(\d{3}-\d{3})\b(?!-)")),
] if KEY == 'mdd' else []) + ([
    # New Jersey's and Delaware's prisoners: "SBI #123456C", "SBI# 00123456", "State Prison No. 123456", "JOHN ROE, 123456/987654C"
    ('account', re.compile(r"\bS\.?B\.?I\.?\b[ #:(]*(?:[Nn]umbers?|[Nn]os?\.?|#)?[ #:]*(\d{5,8}-?[A-Z]?)\b")), ('account', re.compile(r"\b(?:[Ii]nmate|[Pp]risoner|NJDOC|DOC|Prison|CCIS|Booking|MNI|Jail)\b(?: ?(?:ID|I\.D\.|[Ii]dentification))?(?: ?(?:[Nn]umber|[Nn]os?\.?|#))+:? ?#?(\d{5,9}[A-Z]?)\b")),
    ('account', re.compile(r"\b(\d{5,6} ?/ ?(?:SBI ?#? ?)?\d{6}[A-Z])\b")), ('account', re.compile(r"\b(\d{6}[A-Z])\b(?=[,)]? (?:N\.?J|New Jersey|East Jersey|Northern State|South Woods|Bayside|Southern State|Mid-State|Garden State|Albert|Adult))")),
    # someone without a lawyer, in the list at the top: "JANE ROE / 12 EXAMPLE PLACE / TRENTON, NJ 08600 / Appearing pro se"
    ('home', re.compile(r"(?<![\w-])(?<!SUITE )(?<!Suite )(?<!Room )(?<!Box )(?<!BOX )(?<!Box \d{4} )(\d{1,5}(?:-\d+)? (?!(?:[^\n]|\n(?!Appearing|Pro)){0,70}(?:F\.?C\.?I|Box|BOX|Prison|PRISON|Jail|JAIL|Correction|CORRECTION|Facility|FACILITY|SUITE|Suite|Hospital|Paddock|215 |Penitentiary|Detention))[A-Z\d][^;:§]{3,60}?)(?=,? (?:N\.? ?J\.?|NEW JERSEY|New Jersey|D\.?E\.?|Del\.|DELAWARE|Delaware|P\.?A\.?|N\.?Y\.?|[A-Z]{2}),? {0,2}\d{5}(?:-\d{4})?[\s·]{1,4}(?:Appearing |Plaintiffs?,? |Petitioners?,? |Defendants?,? |Appellants?,? )*(?:appearing |APPEARING )?[Pp][Rr][Oo][ -]?[Ss][Ee]\b)")),
    ('home', re.compile(r"\b(?:home|residence),? at (\d{2,5} [A-Z][a-z]+(?: [a-z]+ [A-Z]\w+)?)(?=,|$)")),
    ('account', re.compile(r"(?<![\d.§:-])(\d{5}[-–]\d{3})(?=,? (?:[A-Z][\w.'’-]+ ){0,4}(?:F\.?C\.?I|FCI|Federal|USP|FMC|FDC|MDC|Prison|PRISON|Correction\w*|CORRECTION\w*|Unit|Camp|P\.? ?O\.? Box)\b)")),
    # a number between a prisoner's name and the prison's, in the list of parties: "John Roe, 123456/7654321A South Example State Prison"
    ('account', re.compile(r"\b(?!NJ\b|N\.J|DE\b|PA\b|NY\b|Jersey|Delaware|Box|BOX|New|Room|Suite)[A-Z][A-Za-z.'’]+,? (?:No\. ?|# ?)?(\d{5,9}-?[A-Z]?(?: ?/ ?[A-Z]?-?\d{3,9}(?: \d{3})?[ -]?[A-Z]?)?)(?=,? (?:[A-Z][\w.'’-]+ ){0,5}(?:Jail|JAIL|Prison|PRISON|Correction\w*|CORRECTION\w*|Detention|Treatment|Penitentiary|Facility|FACILITY|Hospital|P\.? ?O\.? Box)\b)")),
    ('home', re.compile(r"\b(\d{1,4}(?:-\d+)? Beach \d{1,3}(?:st|nd|rd|th) (?:Street|St\b\.?)(?:,? (?:Apartment|Apt\.?|#) ?\w{1,4})?)")),
] if LAST else []) + ([
    # an arrest form: "Roe, Jane 1/2/1960 12 Example Drive Seaford 11783 631 555 0100"; a telephone number with spaces
    ('dob', re.compile(r"\b[A-Z][a-z]+, [A-Z][a-z]+(?: [A-Z][a-z]*\.?)? (\d{1,2}/\d{1,2}/(?:19|20)?\d\d)(?= \d+ [A-Z])")), ('phone', re.compile(r"(?<![\d.§-])((?:212|347|516|631|646|718|917|929) \d{3} \d{4})(?![\d-])")),
    # a prisoner's number written the newer way ("19A0000", "NYSID: 09A0000, 12A0000"); "attained the age of 60 years on July 1, 1970"
    ('account', re.compile(r"(?<![\w-])(\d\d[A-HRT]\d{4})\b")), ('dob', re.compile(r"\battained the age of \d\d years on (" + DATE + ")")),
    # streets the general pattern misses: "1200 St. Example's Place", "80 Brighton 1st Place", "15 Example Court", "9 Example Str."
    ('home', re.compile(r"(?<![\d.,§$:–-])(?<!No\. )\b(\d{1,5}(?:-\d+)? (?:St\. [A-Z][a-z]+['’]?s? (?:Place|Pl\b\.?|Avenue|Ave\b\.?|Street)|Brighton \d+(?:st|nd|rd|th) (?:Place|Street|Court|Lane|Walk|Road|Terrace)|[A-Z][a-z]+ Str\.))")),
    ('home', re.compile(r"(?:\b(?:at|to|of|from|in) |[·\n] ?)(\d{1,3}(?:-\d\d)? (?!(?:Family|County|District|Supreme|Civil|Criminal|Circuit|State|Federal|Housing|Surrogate|Appellate|Trial|Municipal|Justice|High|Superior|Town|Village|City|The|This)\b)[A-Z][a-z]+ Court)\b(?! of)")),
] if NYS else []) + UPSTATE + PENNSYLVANIA + ([
    # Chicago: prison, county jail and federal numbers after a party's name, "JOHN ROE (#R-99999)", "JANE ROE, M09999, Petitioner", "JOHN ROE (2020-0999999)", "(20209999999)", "(99999-424)"
    ('account', re.compile(r"(?<=[\w.,)] )\(#? ?(?:No\. ?|Reg\. No\. )?([A-Z]-?\d{5}|(?:19|20)\d\d ?- ?\d{7}|(?:19|20)\d{9}|\d{5}-\d{3})\)")),
    ('account', re.compile(r"\b[A-Z][A-Za-z.'’]+,? (?:#|No\. )? ?([A-Z]-?\d{5}|(?:19|20)\d\d-\d{7}|(?:19|20)\d{9}|\d{5}-(?:424|\d{3}))(?=,? (?:\) ?)*(?:Plaintiff|Petitioner|Defendant|Movant|Respondent|v\.|\)))")),
    ('account', re.compile(r"(?:\bIR|\bI\.R\.|\bC\.?B\.?|\b[Bb]ooking|\bSID|\bS\.I\.D\.|\bFBI|\bIDOC|\b[Ii]nmate|\b[Pp]risoner|\b[Jj]ail|\bCCDOC|\bCIMIS) ?(?:ID )?(?:[Nn]umber|[Nn]o\.?|ID|#)?,?:? ?#? ?((?:IL)?[A-Z]?-?\d[\d-]{4,13}(?:[A-Z]{1,2}\d{1,2})?)\b")),
    # the same in the text: "Inmate Roe, M99999", "JANE ROE, #M-99999 · Plaintiff", "Doe, John #M99999"; a jail number is the booking's date and three figures
    ('account', re.compile(r"(?:#|\b[Ii]nmates? (?:[A-Z][\w.'’-]+,? ){1,3}#?|\b[Cc]ell-?mates? [A-Z][a-z]+,? |\b(?!NOS?\b|EX\b|TAB\b)(?:[A-Z][A-Z'’-]{3,}|[A-Z]{3,} [A-Z]{2,3}),? #?|C\.L\. # \d (?:[A-Z][a-z]+ )) ?([A-CKMNRY]-?\d{5})(?![\d-])")), ('account', re.compile(r"\b(?!Dep\b|Tab\b)[A-Z][a-z]+,? (?:[A-Z]\. )?[A-Z][a-z]+,? #?([ACKMNRY]-?\d{5})(?![\d-])")),
    ('account', re.compile(r"(?:[Ii]nms_print\.asp\? ?idoc=|\bvictim [A-Z][a-z]+ |(?<![A-Za-z.] )\(#?(?=[A-Z]-?\d{5}\))|\b(?!Ex|Tab|Bates|Form|Dep|Decl|Report|Plan|Memo|Letter|Record|Appendix|Exhibit|Rev|Rec|Order)[A-Z][a-z]{2,} (?=[KMNR]\d{5}\b)|Custody Search, |\b(?:said|charge|charged|assault\w*|that) (?:[Ii]nmate )?[A-Z][a-z]+,? )([A-CKMNRY]-?\d{5})(?![\d-])")),
    ('account', re.compile(r"(?<![\d-])(?<!No\. )((?:19[89]\d|20[0-2]\d)-?(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3})(?![\d-])")),
    # streets named without "Street" ("lives at 12345 S. Example in Chicago"), and those named by number alone
    ('home', re.compile(r"\b(?:[Rr]esid\w+|[Ll]ives?|[Ll]ived|[Ll]iving|[Hh]ome|[Hh]ouses?|[Aa]partment(?: building)?|address)\b[^.;:]{0,30}?(?:\bat|\bof|\bis|\bwas|\bas|\(|,) \(?(\d{2,5}(?:[-/]\d+)? " + NSEW + r" (?:[A-Z][a-z]+|[A-Z]{4,}|\d+(?:st|nd|rd|th))(?: (?:Street|St\b\.?|Avenue|Ave\b\.?|Road|Rd\b\.?|Boulevard|Blvd\b\.?|Place|Pl\b\.?|Drive|Court|Lane|End|Terrace|Parkway))?(?:,? (?:Apt|Apartment|Unit)\b\.? ?#?\w{1,4}| ?# ?\w{1,4}\b)?)(?! (?:U\.|F\.|S\.))")),
    ('home', re.compile(r"\b(?:[Rr]esid\w+|[Ll]ives?|[Ll]ived|[Ll]iving|[Hh]ome|[Hh]ouses?)\b[^.;:]{0,30}? at (\d{2,5} (?!(?:North|South|East|West|January|February|March|April|May|June|July|August|September|October|November|December|The|Chicago|Order)\b)(?:[A-Z][a-z]{3,}(?: [A-Z][a-z]+)?(?: (?:Street|St|Avenue|Ave|Court|Lane|Place|Drive|Road|Way|Circle))?|\d+(?:st|nd|rd|th)? Street|[A-Z]{5,} ?# ?\w{1,3}))\b(?! [ap]\.)")),
    ('home', re.compile(r"(?<![\d.,§-])\b(\d{3,5} " + NSEW + r" [A-Z][a-z]+)(?=(?: \(“[^”]*”\))?(?:,? (?:in )?Chicago(?:, Illinois)?)?,? where (?:he|she|they|[Pp]laintiffs?|[Dd]efendant|[Pp]etitioner)\b[^.;,]{0,20} (?:liv|resid))")),
    ('home', re.compile(r"[“‘ ](?:[A-Z][a-z]+ ){2}, ?(\d{3,5} " + NSEW + r" [A-Z][a-z]+)(?=, Chicago, and [A-Z])".replace(" ){2}, ?", ",? ){2}"))),
    ('home', re.compile(r"(?<![\d.,§-])\b(\d{2,5} (?:[A-Z][a-z]+ ){1,3}(?:Ad|Rd|Dr|Ln|Ct|St|Ave|Pl) Apt \w{1,4})\b")),
    # the date of birth of someone booked: "Doe, John 1/2/1950 [number left out]"
    ('dob', re.compile(r"\b[A-Z][a-z]+, [A-Z][a-z]+(?: [A-Z][a-z]*\.?)? (\d{1,2}/\d{1,2}/19\d\d)\b")),
] if CHI or PENN else [])
LEFT = {'ssn': '[number left out]', 'dob': '[date left out]', 'phone': '[number left out]', 'mail': '[e-mail address left out]', 'account': '[number left out]', 'home': '[address left out]'}


# Northern California's papers carry line numbers, which read as house numbers: "against 5 Alameda County", "12 THE COURT: Okay", "18 California Highway Patrol"
RX_LINE = re.compile(r"\d{1,2} (?:THE|STATE|DISTRICT|COMMUNICATION WITH|(?:[A-Z]+ ){0,2}SUPERIOR) COURT\b|\d+,? (?:[Tt]he|THE) |\d{1,2} (?:STATE|FEDERAL|DISTRICT|TRIAL|COMMUNICATION) |\d{1,2} (?:Defendants?|Plaintiffs?|Officers?|Deputy|Sergeant) |\d{1,2} [A-Z][A-Z]+ LANE\b|\d{1,2} (?:Arlington|Bernardo) Heights|\d{1,2} United St|\d+ Suppl\. |\d+, Comp\. |\d+ Am\. St|\d+ Howell St|(?:19|20)\d\d (?:Beach|Cantara) |\d+ Talty |\d{1,2} Like Dr")
# the courts' free legal help, printed in orders to people without a lawyer; courthouses, jails and government buildings
RX_HELP = re.compile(r"sfbar\.? ?org|asianlawalliance|sccgov|acgov|sfgov|santacruz\.org|youtube|782-?8982|297-?1480|637-?3540")
# Massachusetts: years, reviews and car models that read as house numbers, and public buildings
RX_BAY = re.compile(r"\d+,? (?:[Gg]d|[BSAD]d) Cir|(?:19|20)\d\d Wall St|2014 Jamir|\d+ Day Ext|.*BY THE COURT|\d+ [NSEW]\. (?:Appropriate|Verbal|Count|Mr|Mrs|Ms)\b|8 U\. St|20 The St|1 Fairmount Park|12 East Brandywine|641-70, Camden|3[69] 15th St|(?:19|20)\d\d (?:Officer|Hickory Hill)|19 Officer|784 Colonial H|38, Taylor|18, Pelican|22 Okla|236 Gd|92 Buena V|(?:1|One) First Street,? N|35\d\d Woods Way|3908 Richmond R|1100 River R|2111 Hamilton S|410[35] Duke S|5915 Greenbelt|312 South Washington S|(?:1[6-9]|20)\d\d,? (?:Congressional|Order|Thomas|Fenway|Buick|Hyde Park|Tobin|Agassiz|Hennigan|Boston Common|Bunker Hill)|\d+ (?:Seton Hall|Ohio St|Am\. ?St|Ga\. ?St|Penn\. ?St|Ariz\. ?St|Mich\. ?St|Fla\. ?St)|1-90 |10 Winthrop S|(?:1|One) Courthouse W|24 Beacon S|(?:1|One) Ashburton|595 Main S|300 State S|1550 Main S")
# Maryland: exhibits, projects, routes, reports and people that read as house numbers
RX_SHORE = re.compile(r"\d+, (?:Mr|Mrs|Ms|Dr)\. |2-A, Fremont|2-24, Harlem|95 South Bound|349, Hollander|379, Cherry|468, Broadway|1950 Broadway|455 Near|8 The St|\d+ W\. Va\b|\d FOR THE|20\d\d CIRCUIT|11 Although|210, Indian|272, North East|1, Deck|9 Adventure|2 Warden|1 Nichoel|12 E\. Local"
                      r"|840, W\.|\d Like Dr|\d Gastro|60 North Viet|26 E\. Ground|1942 Senior|40 West (?:Gang|Boys)|32, West Fr|74 Route|18 Rodney|1201 W\. Girard|(?:19|20)\d\d, [A-Z]")
# New Jersey and Delaware: old statutes, misread cites, towns, companies named after an address, jails and city halls
RX_JERSEY = re.compile(r"\d+(?:[-–]\d+)? Gr?d Cir|\d+ THE COURT|\d+,? (?:Comp|Rev|Okl|Emergent Issues)\.? St|\d+ E\. (?:Ed|Claim)|2018 Asbury|24,? West Orange|24716 West|7450 West|2457, South|1-3 Industrial|319 East State|(?:30-)?35 Hackensack Ave|1100 Woodbridge|5060 Atlantic|10 De\. St|12 Mile Circle|650 Fifth|13 Sussex|603, Elsmere|509, Anglers|35, Delaware|700 Universe|354 Doremus|330 Federal"
                       r"|431 E(?:ast|\.)? Palisade|8 Erie|34 Label|49 Prospect Street|(?:9|11|5-7) South Street|41 Still|13 South Shore|615 River Road|491 Broad\b(?! St)", re.I)
# Eastern New York: headings with a letter ("40 E. Actual Innocence"), reviews, maps, orders and companies, prisons, and lawyers' own offices
RX_ISLAND = re.compile(r"\d+ E\. (?:Actual|Direct|Lack|Findley)|(?:19|21) How\. St|(?:19|20)\d\d (?:Family Court|Special Village|Art Village)|18 Family Court|56, 1 St|9 Broadcast Pl|353 N\. Eng|10 North Inpatient|11 North Hempstead|9, Manhattan B|1738 Canoe|27 South Fork|813 Scheyer|1344 Ridge Rd|4492 South Livonia|995 Fifth|532 Madison Ave\.? Gour|10-12 S(?:\.|outh) Wash|1902 Art"
                       r"|639 Exchange|594 Route 216|35?4?5? Hunter Street, Oss|(?:345|354) Hunter|271 Matteawan|200 Quick|3531 Gaines|611 Edgecombe|988 Merytle|272 Atlantic|370 Jay|200 Center Dr|195 Montague|1 Lefrak|330 Independence|40-?06 Oser|433 River S|250 Church|1476 Deer Park Ave\. · Suite|655 Main S|200 Old Country|1000 Hempstead T|50 State S", re.I)
# court and city telephones, conference lines, legal help and lawyers' numbers printed in Eastern New York's orders
RX_BROOK = re.compile(r"613[-. ]{1,2}\d{4}|\(?631\)?[-. ]{1,2}712|382-4729|626-7383|297-2575|808-6929|336-1280|828-7666|356[-. ]{1,2}\d{4}|212\)?[-. ]{1,2}788|595-7890|516\)?[-. ]{1,2}573|557-1379|330-7100|254-6765|254-7000|^\(?(?:1-)?\(?(?:8[0578][05-8])\)?|PSLAP|lbpd\.com", re.I)
# prisoners' legal help and the bar's referral service, printed in orders to people without a lawyer
RX_AID = re.compile(r"299[-.]?\s?7\d\d\d|597-?\s?\d{4}|580-?2156|482-23?8[38]|222-72\d\d|456-1414|696-6775|504-7887|777-0113|353-1200|(?:names?|and) @|482-?4123|654-?0400|627-?7577|338-?0610|742-?0625|951-?8000|settlementsupportcenter|@eff|@citizen|588-?7721|973-?4145|242-?0905|436-?9595|587-?4357|561-?160[79]")
RX_HALL = re.compile(r"630 Sansome|75 Hawthorne|826 (?:Fourth|4th)|5555 Giant|901 Court|5701 8th|3501 Civic|750 7th|1221 Oak|1850 Muir|200 Franklin P|\d{1,2} Goodlett|101 Civic|10 Bryant")


# Western and Northern New York: old treaties and statutes that read as addresses, court reporters, companies named after an address, courts, jails and government offices
RX_LAKES = re.compile(r"1[78]\d\d Treaty|\d+ (?:Official )?Realtime|\d+ Qd|1983 Claims|17 Howell|\d+ W\. Va\b|2017 Defendant|2003 Honorable|1972 Adirondack|200 Corbin|805 Third Avenue|44 E\. Intent|82 N\. Accord|747 Kenmore|33 Seminary$|691 ST\. PAUL|68 Court St|100 State St|2 Niagara Sq|1 Bills Dr|100 S(?:outh|\.) Clinton|445 Broadway"
                      r"|10 Broad St|15 Henry St|10 Delaware Ave|40 Delaware Ave|95 Franklin|39 W(?:est|\.) Main|50 E(?:ast|\.) Main|144 Exchange|80 Swan|300 S(?:outh|\.) State|233 E(?:ast|\.) Washington|18 Strack|1879 Davis|4250 Federal|11581 Walden|3223 Union Road, Buff|57 Sanitorium|354 Hunter|99 Prison|72 Lock Eleven|840 Albany Shaker|320 Veeder"
                      r"|17 Commerce Lane|6660 East Seneca|6075 Judd|247 Harris Road|58 Pine Mountain|155 Lt\. Van|720 Bosley|5526 Niagara|1400 State Route 9|7000 Sonyea|72 Lock 11|6010 County Farm|611 Edgecombe|3531 Gaines|594 Route|555 South State|280 Phoebe|753 Waterman|181 Ellicott|1120 Seneca St|28 Liberty|1983 claims", re.I)
RX_LAKES_CALL = re.compile(r"234-?\s?85\d\d|348-5300|847-\s?0662|422-2711|471-5710|847-3400|245-9200|613-4\d{3}|875-5251|416-8\d{3}")


def core(a):
    """An address cut down to its number and two words: "721 Yuma Street, S.E." -> "721 yuma street\""""
    return ' '.join(re.sub(r'[,.]', '', a.lower()).split()[:3])


# Chicago: cases named after addresses, dates and school grades beside a suburb's name, the court's, its clinics' and the jail's own addresses
# the courthouses, county offices, prisons and jails of central and western Pennsylvania
RX_KEYSTONE = re.compile(r"700 Grant|608 Taylor|228 Walnut|235 N(?:orth|\.)? Wash|240 W(?:est|\.)? (?:3rd|Third)|197 S(?:outh|\.)? Main|17 S(?:outh|\.)? Park Row|319 Washington|1501 N(?:orth|\.)? (?:6th|Sixth)|4(?:14|36) Grant|950 (?:Second|2nd|SECOND)|1(?:75|69) (?:Progress|PROGRESS)|1 (?:Kelley|KELLEY|Rockview)|(?:48|50) (?:Overlook|OVERLOOK)|555 G[Ee][Oo]|10745 R|286 Woodland|1120 Pike|1000 Follies|(?:301|1 )Morea|301 Morea|209 Institution|2500 Lisburn|1[56][09]0 Walters|189 Fyock|1111 Altamont|1200 Mokychic|801 Butler Pike|419 Market Sq|425 Manor|6000 Woodlawn|3000 S(?:outh|\.)? Grande|4395 Quehanna|1618 Ash|55 Thompson Road|127 E(?:ast|\.)? Fairview|111 S(?:outh|\.)? Milton|115 21st")
RX_LOOP = re.compile(r"\d+ W\. ?Va\b|\d+ How\. St|14 Penn Plaza|6250 Ledge|351 Tuthill|175 E(?:ast|\.) Del|87 (?:South )?Rothschild|520 S(?:outh|\.) Mich|1000 Rush St|949 Erie|\d+-?\d*,? (?:Lincoln Park|Columbus Park|Rolling Green|Whig Hill|Arlington Heights|Evergreen Park|Highland Park|Melrose Park|Elk Grove|Department\b|Ludwigsburg|Sealed\b|Facts Common|E\. Willful)"
                     r"|1999 Chevy|2023 Ezra|633, Route|219 S(?:outh|\.|o\w+) (?:Dear|Pear)b|375 E(?:ast|\.) Chicago|2[67]00 S(?:outh|\.) Cal|1901 W(?:est|\.) Harrison|30 N(?:orth|\.) La ?Salle|77 W(?:est|\.) Jackson|28 E(?:ast|\.) Jackson|321 N(?:orth|\.) La ?Salle|3510 S(?:outh|\.) Mich|1121 S(?:outh|\.) State|1011 S(?:outh|\.) Homan|1[89]\d\d-\d\d, ", re.I)
RX_LOOP_CALL = re.compile(r"312[-.) ]{1,3}(?:435|408|746|744|353|886|603|814|747)[-. ]|684-8852|336-1829|479-3207|434-5269|(?:^|\D)(?:435|408)-\d{4}$")


def again(rx, t):
    """finditer, but looking again from the word after each start: "his thirtieth birthday. His date of birth was August 3" holds the clue twice"""
    m = rx.search(t)
    while m:
        yield m
        m = rx.search(t, m.start() + 1)


def private(t, also=(), named=()):
    """[start, end, kind] of the private details in a passage: a person's home address, Social Security, account and telephone numbers,
    birth dates and e-mail addresses. A government e-mail address stays, and so does the address of an office, a business or a public place. also: addresses (core) found to be homes elsewhere in the decision; named: those in the case's own name ("United States v. 10 Example Street")."""
    out = []
    for k, rx in RX_PRIVATE:
        for m in (rx.finditer(t) if k != 'dob' else again(rx, t)):
            g = m.lastindex or 0
            # Delaware numbers its criminal cases "State v. Roe, ID No. 9999999999"; the federal courthouse's telephones
            if KEY == 'ded' and (k == 'account' and re.match(r'I\.? ?D\b', m[0]) and len(re.sub(r'\D', '', m[g])) > 7 or k == 'phone' and re.search(r'302[-.) ]+573[-. ]', m[g]) or k == 'dob' and re.search(r'worked at', m[0])):
                continue
            if k == 'home' and LAST and (RX_PUBLIC.match(m[g]) or RX_JERSEY.match(m[g]) or PENN and RX_KEYSTONE.match(m[g])):
                continue
            if k == 'mail' and re.search(r'\. ?(?:gov|mil)$|uscourts?\.', m[0]):
                continue
            if k == 'dob' and not (UPSTATE and re.match('dates of birth: ', m[0])) and re.search(r'left out\]|\bbetween\b|\bduring\b|\bEx\. |[a-z\d)\]](?<!\b[SMDJ][trs])\. (?!Born|He was born|She was born)[A-Z(]', t[m.start():m.start(1)]):
                continue                                      # the date belongs to another sentence or to an exhibit
            # a defense contract clause (48 C.F.R. 252.999-7001), the prisons' policies (DC-ADM 801), a visitor's visa, a holy day
            if PENN and (k == 'phone' and re.match(r'252\.\d{3}-70|\(?570\)?[- ]207|\(?717\)?[- ]221|\d{3}-20\d\d$', m[g]) or k == 'account' and (re.match(r'DC-\d{3}$', m[g]) or re.search(r'(?i)(?:griev\w*\.?|grievances? response|\bCIR)[ (]*(?:no\.)?[ #]*$', t[max(0, m.start(g) - 24):m.start(g)])) or k == 'dob' and re.search(r'visa|Muhammad', t[max(0, m.start() - 30):m.start(g)])):
                continue
            if k == 'dob' and re.match(r' of (?:the|that|any) (?:year|month)', t[m.end():m.end() + 14]):
                continue
            if k == 'dob' and re.match(r'D\.?O\.?B[”"’)]* (?:on|by|approved|granted|denied|issued)\b', m[0]):
                continue
            if k == 'dob' and re.match(r'D\.?O\.?B', m[0]) and re.search(r'[a-z]{3}', re.sub(MONTH, '', t[m.start():m.start(1)])):
                continue                                      # New York City's Department of Buildings
            if k == 'ssn' and re.match(r'(?:19|20)\d\d$', m[g]):
                continue
            if k == 'dob' and re.search(r'\b(?:\d(?:st|nd|rd|th)|Jr\.[’\']s|King[’\']s) $', t[max(0, m.start() - 8):m.start()]):
                continue                                      # "Martin Luther King, Jr.'s Birthday", a firm's "75th Birthday Campaign"
            if k == 'phone' and re.search(r'224-3121$|^(?:1-)?800-|999-1000$', m[g]):
                continue                                      # the Capitol switchboard, a business
            # "Id. 1111 9-12" and "issuing a license. (AR-000153)" cite the record; a Treasury account; an exhibit's number
            if k == 'account' and (re.match(r'(?:Id|id|iD)\b|(?:accounts?|licen[sc]e|card|polic\w+|alien|tag|plate)\. ', m[0]) or re.match(r'20X|TI\d{8}', m[g]) or re.search(r'(?:Doc\.|Remedy|EDIS)[ #]*$', t[:m.start()]) or re.search(r'pdf/$', t[:m.start()])):
                continue
            if NEW and (k == 'dob' and re.match(r'September 11, 2001', m[g]) or k == 'account' and re.match(r'A\d{4}-\d\d$', m[g])):
                continue
            if k == 'dob' and (re.search(r'1[78]\d\d$|190\d$', m[g]) or re.search(r'(?:President|Obama)\b[^.]{0,30}$', t[:m.start()]) or re.match(r' (?:birthday )?(?:part(?:y|ies)|celebration|holiday)', t[m.start() + 8:m.end()])):      # history
                continue
            if k == 'account' and not re.match('DIN', m[0]) and re.search(r"^.{0,45}?, \d+ (?:F\.|B\.R\.|WL) ?(?:Supp|\dd|\d)", t[m.end():m.end() + 70]) and not re.search(r'In re|File', t[max(0, m.start() - 60):m.start()]):
                continue                                      # part of a case's name: "Contents of Account No. 208-06070, 847 F.Supp. 329"
            # a regulation, a statute, a year or a range of pages is no number of anybody's
            if PENN and (k == 'home' and (re.match(r'\d{1,3} S\. ?Ct\b', m[g]) or re.search(r'\bv\. $', t[:m.start(g)]) or re.match('608 Taylor', m[g])) or k == 'account' and (re.match(r'FY ?20\d\d$', m[g]) or re.search(r'model number $', t[:m.start(g)]))):
                continue                                      # "Va. House of Delegates, 139 S. Ct. at 1952"
            if rx is RX_POBOX and (re.search(r'\b(?:945|307|999|1000|8837|33028)$', m[g]) or RX_BOXES.search(t[max(0, m.start() - 80):m.start()])):
                continue
            jail = any(rx is q[1] for q in PENNSYLVANIA) or UPSTATE and re.match(r' (?:[A-Z][\w.]+ ){1,4}(?:Jail|JAIL|Justice Center|Correctional)|[\s·,]{1,4}(?:Petitioner|Plaintiff|Defendant|Movant|CNYPC|Post Office Box)', t[m.end(g):m.end(g) + 70]) or UPSTATE and k == 'account' and re.match('[Pp]ro [Ss]e', m[0])
            if k == 'account' and not jail and not (PRISON and (re.match('(?i)handwritten', m[0]) or re.fullmatch(r'[A-Z]{1,3}-?\d{3,6}', m[g]) or re.match(r'[A-Z]{2}\.?, .*Case No|(?:ASC|ADCRR) ', m[0]))) and (len(re.sub(r'\D', '', m[g])) < (5 if re.match('acc', m[0], re.I) else 4 if re.match('(?:tag|plate)', m[0], re.I) and re.search('[A-Z]', m[g]) else 6) or re.search(r'^(?:19|20)\d\d[ –-]+(?:19|20)\d\d$|^\d{1,5}-\d\d?$|^\d\d-\d\d-(?:19|20)\d\d', m[g]) or re.match(r'reg', m[0], re.I) and not re.match(r'\d{5}-\d{3}$', m[g])
                                   or re.search(r'(?:Army|Mun\.?|Loan|Hospital|Managerial|Procedures and the) $', t[:m.start()])):
                continue
            if NEW and (k in ('mail', 'phone') and RX_AID.search(m[0]) and not m[0].startswith('placed by') or k == 'account' and re.search(r'Policy (?:Number )?$', t[max(0, m.start(g) - 14):m.start(g)])):
                continue
            if SINCE and k == 'account' and re.search(r'(?:Policy,? (?:No\. )?<?|Case ID No\. |Document ID No\. |Claim ID# ?|(?:Report|Misconduct|Summons|Grievance) (?:No\. |# ?)|Co\., No\. )$', t[max(0, m.start(g) - 24):m.start(g)]):
                continue                                      # a policy, a case, a report: "ADM-201", "Report # 757280"
            if LAST and (k == 'account' and re.search(r'(?:Trans\.? ID\.?|Claimant ID|Charge|Material License|liquor license|Intake ID|USM|arrest of alien|summons|Card, No\.|Card)[^A-Za-z]{0,3}(?:[Nn]umber |No\. )?[^A-Za-z]{0,3}$', t[max(0, m.start(g) - 40):m.start(g)])
                                          or k == 'mail' and 'Stat' in m[g] or k == 'phone' and re.search(r'(?:645|297|776|292)[-. ]{1,3}\d{4}', m[g])):
                continue                                      # the state courts' filing numbers, licences, forms, the courts' and the state's telephones
            # case numbers ("70-C-1064"), officers' shields and doctors' licences, the schools chancellor's rules, conference lines, dates of films, letters and comments
            if NYS and (m[g].startswith("785 St. Nich") or k == 'account' and (re.match(r'\d\d-C-', m[g]) and not re.match(r'[Pp]ro|DIN', m[0]) or re.search(r"(?:\bLIC|\bTax(?: ID| Reg\w*)?|Badge|Shield|Officer|Reg\. A-|Chancellor['’]s Reg\.?|Opinion|Ste|Serial|Meeting ID|Accounts Nos\.|[Vv]in,?(?: No\.)?|Stathatos,)[^A-Za-z]{0,3}(?:[Nn]o\.|[Nn]umber)?[^A-Za-z]{0,4}$", t[max(0, m.start(g) - 40):m.start(g)], re.I) and not re.search(r'VIN', m[0]) or re.match(r'[AW]-\d{3}$|SP\d|EX-', m[g]))
                                  or k in ('phone', 'mail') and (RX_BROOK.search(m[g]) or re.search(r'\(8\d\d\) ?$', t[:m.start(g)])) or k == 'dob' and re.search(r'notification|\bby July|film|\b[Cc]omment', t[m.start():m.start(g)] + t[m.end(g):m.end(g) + 14])):
                continue
            if UPSTATE and (k == 'home' and RX_LAKES.match(m[g]) or k in ('phone', 'mail') and (RX_LAKES_CALL.search(m[g]) or re.search(r'@ \d', m[g]))
                            or k == 'account' and (re.match(r'RP-|CC-0', m[g]) or re.search(r'LEXIS $|grievance #?$|/id$|article/id$|Warrant ?#$|Policy (?:number )?A $', t[max(0, m.start(g) - 24):m.start(g)], re.I))
                            or k == 'dob' and re.search(r'onset|Signed|\bfrom |hearing', t[m.start():m.start(g)] + t[m.end(g):m.end(g) + 20])):
                continue                                      # state forms, a news address, the date a disability began, chambers' and jails' telephones
            if CHI and (k == 'home' and RX_LOOP.match(m[g]) or k == 'phone' and (RX_LOOP_CALL.search(m[g]) or re.search(r'(?i)access code|call-?in|toll[- ]free|conference', t[max(0, m.start(g) - 40):m.start(g)]))
                        or k == 'account' and (re.match(r'\d\d-[A-Z]-\d|0{3}\d+$|DEFENDANT|1537-', m[g]) or re.match(r'I\.? ?D\.? ?O\.?C\.? ?0{2}|ID OC', m[0])
                                               or re.search(r'(?i)(?:ordinance|resolution|ARDC|attorney|bar|incident|report|video|trust|criminal case|reference id|exhibit|star)[^a-z]{0,3}(?:no|num|number|id)?[^a-z]{0,4}$', t[max(0, m.start(g) - 30):m.start(g)]))
                        or k == 'dob' and re.search(r"Lincoln['’]s|on or before|such persons", t[max(0, m.start() - 12):m.end(g)]) or k == 'ssn' and re.match(r'000-00-0000|999-99-9999', m[g])):
                continue                                      # exhibits' and dockets' numbers, the court's conference line, the police property section
            if KEY == 'mdd' and (k == 'account' and (re.search(r'\b(?:DCD|OPS|WCI|NBCI|DOC Directive)\b[ #/]*(?:PID|ID)?[ #]*$', t[max(0, m.start(g) - 24):m.start(g)]) or re.match(r'IB\d', m[g])) or k == 'ssn' and re.search(r'§ ?$', t[:m.start(g)])
                                 or k == 'dob' and re.search(r'\b(?:updated|until)\b', t[m.start():m.start(g)]) or k == 'phone' and re.search(r'(?:Order|Bill|Report|Rule) [Nn]umber $', t[:m.start(g)])):
                continue                                      # a prison directive, a research paper, a section of the Code
            if KEY == 'cand' and (k in ('mail', 'phone') and RX_HELP.search(m[0]) or k == 'phone' and re.search(r'OAR|§', t[max(0, m.start() - 60):m.start()] + m[0]) and re.match(r'\d{3}-\d{3}-00', m[g])
                                  or k == 'account' and re.search(r'(?:Board Polic(?:y|ies)|District Polic\w+|Audit|Policy) \(?$', t[max(0, m.start(g) - 24):m.start(g)] or '')
                                  or k == 'dob' and (re.match(r'\)|.{0,3} order\b', t[m.end(g):m.end(g) + 12]) and re.search(r"Cal\. $|['’]s $", t[:m.start(g)]) or re.search(r'(?:years after|expired in|\bage \d\d on) $', t[:m.start(g)]))):
                continue
            out.append((m.start(g), m.end(g), k))
    # an address that is a party's name ("3900 Watson Place, Inc.", "2910 Georgia Ave. LLC v. District of Columbia") stays wherever it is
    firm = r"(?:,? (?:NW|NE|SE|SW|N\. ?W|N\. ?E|S\. ?E|S\. ?W)\.?)?,? (?:LLC|L\.L\.C|L\.? ?P\b|Inc|Tenants?['’]? ?['’]?s? Ass|Ass[o']c?|Co-op|Corp|Ltd|GP)"
    hits = list(RX_STREET.finditer(t))
    lives = lambda m: re.search(r"\b(?:liv(?:es|ed|ing)|resid(?:es|ed|ing)|residence|home)\b[^.;]{0,50}\b(?:at|is|was) $", t[max(0, m.start() - 90):m.start()])  # noqa: E731
    names = {core(m[0]) for m in hits if re.match(firm, t[m.end():m.end() + 40]) or re.search(r'(?<!Property Located at )(?<!Known as )\bv\. $', t[max(0, m.start() - 30):m.start()])}
    for m in hits:
        if core(m[0]) in names and not lives(m) or core(m[0]) in named or re.match(r'\.? ?(?:L\. ?J|L\. ?Rev)', t[m.end():m.end() + 8]) or re.match(r'(?:19|20)\d\d, ', m[0]):   # "21 Ohio St. L.J. 467", "In 2009, Z Street"
            continue
        a, b = t[max(0, m.start() - 130):m.start()], t[m.end():m.end() + 90]
        if re.search(r"^.{0,75}?(?:, \d+ (?:F\.|B\.R\.|A\.|U\. ?S\.|WL)|, No\. |, 20\d\d WL)", b) or re.search(r'\b[Ii]n re $', a):
            continue                                      # part of a case or company name: "2910 Georgia Ave. LLC v. District of Columbia"
        if re.match(r"\d+,? (?:U\. ?S|F|S|L|A|N\. ?[EWY]|P|Cal|Ohio|Pa|Va|Md|Mass|Wall|Stat|Fed|Cong|Op|Harv|Yale|Colum|Geo|Mich|Minn|Tex|Fla|Ga|Ill|Ind)\. ?(?:St|Ct|L|Supp|App|2d|3d|Rev|Reg|Rec)?\b(?!.*(?:Street|Avenue|Road|Ave|Drive))", m[0]) or re.search(r"\b(?:St|Ct|Cir)\. ?\d?d?\b ?\d", m[0] + b[:6]) and not re.search(QUAD, m[0]):
            continue                                      # "21 Ohio St. 14", "105 S. Ct. 12"
        if KEY == 'cand' and (RX_LINE.match(m[0]) or RX_HALL.match(m[0]) or m[0].endswith('Highway') and t[m.end():].startswith(' Patrol') or re.match(r'\d{1,2} ', m[0]) and re.search(r' (?:County|Police|Defendants)\b', m[0])):
            continue
        if NEW and RX_BAY.match(m[0]) or KEY == 'mdd' and RX_SHORE.match(m[0]) or LAST and RX_JERSEY.match(m[0]) or PENN and RX_KEYSTONE.match(m[0]) or NYS and RX_ISLAND.match(t[m.start():m.end() + 12]) or UPSTATE and RX_LAKES.match(t[m.start():m.end() + 12]) or CHI and RX_LOOP.match(t[m.start():m.end() + 14]):
            continue
        if RX_PUBLIC.match(m[0]) or RX_PUBLIC.match(m[0].title()):
            continue
        near = re.search(r'[^.;]*$', re.sub(r'\b(?:St|Ave|Mr|Mrs|Ms|Dr|No|Inc|Co|Corp|[A-Z])\.', lambda x: x[0][:-1] + ' ', a))[0]
        if NEW:                                              # three-family houses: "the second floor of 31 Example Street"
            near = re.sub(r'(?i)\b(?:first|second|third|1st|2nd|3rd)[- ]floor\b', ' ', near)
        if RX_OFFICE.search(re.sub(r'(?:Metropolitan )?Police Department|\bMPD\b', ' ' * 24, near)[-80:]) or RX_OFFICE.search(b[:50]) or re.search(r'Suite|Floor', b[:30]):
            if not (RX_HOME.search(near) or RX_PERSON.search(a) or re.search(r'\b(?:Apt|Apartment|Unit)\b|#', m[0]) or re.search(r"\b(?:home|residence|apartment|house)\b", b[:40])):
                continue
        # "4540 19 Example Avenue": the house's number, then the line's
        house = re.search(r'(?<![\d.,§-])\b\d{2,5} (?:(?:[NSEW]\.|North|South|East|West|Old) )?$', a) if KEY == 'cand' and re.match(r'(?:\d|1\d|2[0-8]) ', m[0]) else None
        out.append((m.start() - (len(house[0]) if house else 0), m.end(), 'home'))
    out += [(m.start(1), m.end(1), 'home') for rx in RX_BROKEN for m in rx.finditer(t) if not any(h.start() < m.end(1) and m.start(1) < h.end() for h in hits)]
    if also:
        out += [(m.start(), m.end(), 'home') for m in RX_STREET.finditer(t) if core(m[0]) in also and not (KEY == 'cand' and RX_LINE.match(m[0]))]
        # the same address again in short form ("his house at 10 Example Court)"), which the pattern alone does not take for an address
        for c in also:
            if len(c.split()) == 3 and not (KEY == 'cand' and re.search(r'\b(?:the|court|county)\b', c)):
                out += [(m.start(), m.end(), 'home') for m in re.finditer(r'(?<![\w-])' + r',? '.join(re.escape(w) + r'\.?' for w in c.split()) + r'(?:,? ' + WAY + r'\b\.?)?(?!\w)' + QUAD + '?', t, re.I)
                        if not any(x[0] < m.end() and m.start() < x[1] for x in out)]
    out = sorted(set(out), key=(lambda x: (x[0], -x[1])) if CHI or PENN else None)       # of two that start together, the longer
    return [x for n, x in enumerate(out) if not n or x[0] >= out[n - 1][1]]


CUTS = []          # what was taken out, for a person to read (kept on this computer, never printed)


# "McKay turned eighteen on May 4, 2010 ... conduct before May 4, 2010": the birthday again, without the words that give it away
RX_TURNED = next(rx for k, rx in RX_PRIVATE if k == 'dob' and 'turn(?:ed' in rx.pattern)


def birthdays(paras):
    days = {m[1] for p in paras for m in RX_TURNED.finditer(p[0])}
    return re.compile('|'.join(re.escape(d) + r'(?!\d)' for d in sorted(days))) if days else None


# read by hand: the words beside an address look like a business or a building, but it is somebody's home. By decision, so the address isn't written here
# every telephone number in these is a person's: two bookmaking cases and a list of callers
PHONES = {'1367376', '2124454', '1420524'}
HOMES = {'2352614', '1407323', '2409521', '2474120', '2410945', '9671281', '10179372', '10674163', '9680353', '2173793', '1375724', '9683577',
         '1606438', '9806937', '9807248', '9807257', '9800319', '9802872', '9803215', '9804741', '8725417', '9737027', '9742178', '10223270', '2344557', '9604409', '9594928', '10660657', '1873433', '7315889', '9881598', '2371012',
         '2578748', '2468255', '2292833', '2308153', '1479976', '1422677', '1650796', '2542016', '2354259', '7335407', '2095229', '8793427',
         '9838139', '9845265', '7315063', '2246614',
         '2511730', '7327038', '9896004', '9899568', '7328334', '8722736', '10631936', '9900249', '10687432', '2336149', '9845520'}


def in_name(name):
    """The addresses in a case's own name: "United States v. 10 Example Street", "320 Fall River, LLC"."""
    return {core(m[0]) for m in RX_STREET.finditer(name)} | {core(x) for x in re.findall(r"\b\d{1,5} [A-Z][\w'’]+ [A-Z][\w'’]+", name)}


# read by hand: an office, a shop or a company called by its short address ("650 Fifth Avenue Company"), so the short form stays
NO_SHORT = {'2474078', '4348759', '9858721', '9863762', '9883159', '10322006', '10385902', '10370376', '2184317', '8728182', '7325941', '2007487', '1361522', '1551499',
            '2401318', '1394599', '1801718', '9868829', '2475467', '9735384', '9733820', '2414151', '2450488', '2568750'}


def short_forms(homes):
    """A home's address is often given a short name after its first mention: "2100 Example" for "2100 North Example Street"."""
    out = set()
    for h in homes:
        m = re.match(r"(\d{2,5}),? (?:(?:[NSEW]|North|South|East|West)\.? )?([A-Z][a-z'’]{3,})", h)
        if m and not re.match(MONTH + r'|(?:North|South|East|West|Contract|Census|Meeting)$', m[2]):
            out.add((m[1], m[2]))
    return re.compile('|'.join(rf"(?<![\d.,§$-]){n} (?:(?:[NSEW]|North|South|East|West)\.? )?{re.escape(w)}\b" for n, w in sorted(out))) if out else None


def cut(p, tally, also=(), named=(), days=None, bare=None, same=None):
    """Takes private details out of one reader paragraph [text, stars, notes, italics, links, flag], keeping every offset right"""
    for _ in range(4):                  # what stands beside a cut can show the next address to be a home
        found = private(p[0], also, named)
        if days:
            found = sorted(found + [(m.start(), m.end(), 'dob') for m in days.finditer(p[0]) if not any(a < m.end() and m.start() < b for a, b, _ in found)])
        if bare:
            found = sorted(found + [(m.start(), m.end(), 'home') for m in bare.finditer(p[0]) if not any(a < m.end() and m.start() < b for a, b, _ in found)])
        if same:
            found = sorted(found + [(m.start(), m.end(), same[m[0]]) for m in re.finditer('|'.join(rf'(?<![\w-]){re.escape(x)}(?![\w-])' for x in sorted(same)), p[0]) if not any(a < m.end() and m.start() < b for a, b, _ in found)])
        if not found:
            return
        for s, e, k in reversed(found):
            new = LEFT[k]
            if CUTS is not None:
                CUTS.append((k, p[0][max(0, s - 90):s] + '<<' + p[0][s:e] + '>>' + p[0][e:e + 50]))
            d = len(new) - (e - s)
            mv = lambda x: x if x <= s else x + d if x >= e else s  # noqa: E731,B023
            p[0] = p[0][:s] + new + p[0][e:]
            for L in (p[1], p[2]):
                for x in L:
                    x[0] = mv(x[0])
            p[3] = [[mv(a), mv(b)] for a, b in p[3] if mv(a) < mv(b)]
            p[4] = [[mv(c[0]), mv(c[1])] + c[2:5] + [mv(c[5]) if isinstance(c[5], int) else c[5]] + c[6:] if len(c) > 5 else [mv(c[0]), mv(c[1])] + c[2:] for c in p[4] if not (c[0] < e and s < c[1])]
            tally[k] += 1


# ---------------------------------------------------------------- reader files and index

def fifth(paras):
    """The linker sends a bare "Due Process Clause" to the Fourteenth Amendment; here it is the Fifth's unless the passage names the Fourteenth"""
    for p in paras if CFG.get('own') else ():
        for c in p[4]:
            if c[2] == 'k' and c[3] == 'am14s1' and re.search(r'due process', p[0][c[0]:c[1]], re.I) and not re.search(r'Fourteenth|XIV', p[0]):
                c[3] = 'am5'


def write_file(job):
    """The reader files of one extract file's constitutional decisions -> {id: [judge, weight]}, details taken out, too short, decisions touched"""
    path, want, kept = job
    B, lk = S.bc(), S.bc().get_linker()
    info, tally, short, hits = {}, collections.Counter(), 0, 0
    for r in read(path):
        cid = want.get(str(r['id']))
        if not cid:
            continue
        date, cite = kept[cid]
        year, parsed = date[:4], []
        for o in r['ops']:
            try:
                x = B.parse_opinion(o, lk, int(year) or None)
            except Exception as e:                  # one malformed opinion must not stop the run
                log('parse error', cid, repr(e)[:120])
                continue
            if x and x['p']:
                parsed.append(x)
        if sum(len(q[0]) for x in parsed for q in x['p']) < 600:
            short += 1
            continue
        parsed[0] = dict(parsed[0], p=B.compact_caption(parsed[0]['p']))
        d = {'v': 1, 'cite': cite, 'first': (re.findall(r' (\d+)$', cite) or [None])[0], 'src': S.SRC, 'ops': parsed}
        __import__('opinion_cleanup').clean_doc(d, 'circuit')
        before = sum(tally.values())
        named = in_name(r['name'])
        homes = {p[0][s:e] for x in d['ops'] for ps in [x['p']] + [f[1] for f in x.get('fn') or []] for p in ps for s, e, k in private(p[0], (), named) if k == 'home'}
        also = {core(h) for h in homes}
        days = birthdays([p for x in d['ops'] for p in x['p'] + [q for f in x.get('fn') or [] for q in f[1]]])
        if cid in HOMES:
            homes |= {m[0] for x in d['ops'] for p in x['p'] for m in RX_STREET.finditer(p[0]) if not (LAST and re.search(RX_PUBLIC.pattern, m[0], re.I))}
            homes |= {m[1] for x in d['ops'] for p in x['p'] for m in re.finditer(r"(?<![\w-])(?<!Room )(\d{1,5} [A-Z][^,;\n]{3,40}(?:\n[A-Z ]{3,20})?),? N\.?J\.? 0\d{4}\b", p[0]) if not RX_PUBLIC.search(m[0])} if KEY == 'njd' else set()
            if PENN:
                homes |= {m[1] for x in d['ops'] for p in x['p'] for m in re.finditer(r"\bat (\d{1,5} [A-Z][\w-]+(?: [A-Z][\w-]+)? " + ROADS + ")", p[0])}
            also |= {core(h) for h in homes}
        # a telephone or prisoner's number taken out once is taken out wherever the decision repeats it
        same = {p[0][s:e]: k for x in d['ops'] for ps in [x['p']] + [f[1] for f in x.get('fn') or []] for p in ps for s, e, k in private(p[0], (), named) if k in ('phone', 'account', 'mail') and e - s > 6} if LAST else {}
        if cid in PHONES:
            same = dict(same, **{m[0]: 'phone' for x in d['ops'] for ps in [x['p']] + [f[1] for f in x.get('fn') or []] for p in ps for m in re.finditer(r'(?<![\d-])\d{3}-?\d{4}(?![\d-])', p[0])})
        if cid in HOMES and LAST:
            same = dict(same, **{h: 'home' for h in homes})
        if CHI or PENN:                                       # "9999 S. Example" has no word such as Street for the general pattern to find again
            same = dict(same, **{h: 'home' for h in homes if len(h) > 9})
        if PENN:                                              # each line of the mailing list may be a paragraph of its own: the town and the prison's name come after
            whole = '\n'.join(p[0] for x in d['ops'] for p in x['p'])
            same = dict(same, **{whole[s:e]: k for s, e, k in private(whole, (), named) if (k in ('home', 'account') or k == 'dob' and re.search(r'(?i)birth\W{0,6}(?:A\W{1,3})?$', whole[:s])) and e - s > 5 and '\n' not in whole[s:e]})
        bare = None if cid in NO_SHORT else short_forms(homes)
        for x in d['ops']:
            for ps in [x['p']] + [f[1] for f in x.get('fn') or []]:
                fifth(ps)
                for q in ps:
                    cut(q, tally, also, named, days, bare, same)
        hits += sum(tally.values()) > before
        atomic_write(os.path.join(SHARDS, KEY, year, cid + '.js'),
                     'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(f'd/{KEY}/{cid}') + ']=' + dumps(d) + ';')
        w = weight(r)
        info[cid] = [known(names(judges(r['judges'] if w == '3' and len(judges(r.get('judges'))) > 1 else judge_of(r)))), w]
        if CUTS:
            os.makedirs(ROOT, exist_ok=True)
            with open(raw('cuts.tsv'), 'a', encoding='utf-8') as f:
                f.writelines(f'{k}\t{cid}\t{x}\n'.replace('\r', ' ') for k, x in ((k, x.replace('\n', ' ')) for k, x in CUTS))
            CUTS.clear()
    return info, tally, short, hits


def supreme(key=KEY):
    """district_supreme.py --find's file for a court; one that has not been matched yet has none"""
    p = 'data/district-supreme.json' if key == 'dcd' else f'data/district-supreme-{key}.json'
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


RX_SHORT = re.compile(r"\b(?:Bos|Univ|Dep['’]t|Ass['’]n|Comm['’]n|Sec['’]y|Gov['’]t|Nat['’]l|Int['’]l|Dist|Sch|Hosp|Cnty|Mass|Ins|Exch|Servs?|Bd|Trs|Pharm|Techs?|Comm['’]r|Twp|Coll|Auth|Fed|Fin|Mfrs?|Indus)\b\.?")


def case_nos(r):
    """{"18-11417"}: a record's case numbers, however they are written ("1:18-cv-11417", "C.A. No. 18–11417–DJC")"""
    return {f'{m[1]}-{int(m[2])}' for m in re.finditer(r'(?<!\d)(\d\d) ?[-–‑] ?(?:(?:civ|cv|cr|crim|mc|md|mj|misc)\.? ?[-–‑]? ?)?(\d{3,6})(?!\d)', r.get('docket') or '', re.I)}


def do_build(only=()):
    """only: write these decisions' reader files again and nothing else, for a privacy rule made after the court went up"""
    import shutil
    shutil.rmtree(os.path.join(SHARDS, KEY), ignore_errors=True)
    if os.path.exists(raw('cuts.tsv')):
        os.remove(raw('cuts.tsv'))
    S.bc().get_linker()                             # loaded once, shared by the workers
    flags = json.load(open(raw('flags.json'), encoding='utf-8'))
    ap = json.load(open(raw('appeals.json'), encoding='utf-8'))
    su = supreme()
    S.ROOT = 'data/raw/statecourts'
    if os.path.exists(os.path.join(S.ROOT, KEY, 'twins.json')):        # which records are compared depends on the flags
        os.remove(os.path.join(S.ROOT, KEY, 'twins.json'))
    recs = [dict(r, ops=[{k: v for k, v in o.items() if k != 'text'} for o in r['ops']]) for r in cases()]
    n0 = len(recs)
    os.makedirs(os.path.join(S.ROOT, KEY), exist_ok=True)
    called = {str(r['id']): r['name'] for r in recs}
    recs, flags, twins = S.merge_twins(recs, flags, KEY, paths=files(), num=case_nos)
    for r in recs:                          # the reporter's "Shurtleff v. City of Bos.", the court's own copy "Shurtleff v. City of Boston"
        full = max((called[t] for t, k in twins.items() if k == str(r['id'])), key=len, default='')
        if RX_SHORT.search(r['name']) and ' v. ' in full and not RX_SHORT.search(full) and len(full) > len(r['name']):
            r['name'] = full
    for t, k in twins.items():              # an appeal found for either copy belongs to the decision
        if t in ap:
            have = {x[0] for x in ap.get(k, [])}
            ap[k] = sorted(ap.get(k, []) + [x for x in ap[t] if x[0] not in have], key=lambda x: x[1])
    meta = {str(r['id']): r for r in recs}
    want = {str(r.get('text_from') or i): i for i, r in meta.items() if flags[i][0] and (not only or i in only)}
    # a decade with a great many decisions is shared out among the workers
    jobs = [(p, {k: i for k, i in want.items() if int(i) % n == x}, {i: (meta[i]['date'], meta[i].get('cite') or '') for i in want.values()})
            for p in sorted(files(), key=os.path.getsize, reverse=True) for n in [1 + os.path.getsize(p) // 100_000_000] for x in range(n)]
    info, tally, short, hits = {}, collections.Counter(), 0, 0
    from multiprocessing import Pool
    with Pool(4) as p:
        for a, b, c, h in p.imap_unordered(write_file, jobs):
            info.update(a)
            tally.update(b)
            short += c
            hits += h
    log(f'build: {len(info)} reader files, {short} too short to show; private details taken out: {dict(tally)} in {hits} decisions')
    if only:
        return
    by = collections.defaultdict(collections.Counter)
    for i, r in meta.items():
        for k, c in (r.get('to') or {}).items():
            if k in meta and k != i and k in info:
                by[k][i] += c
    ix, ct, years = collections.defaultdict(list), collections.defaultdict(dict), collections.defaultdict(lambda: [0, 0])
    from case_names import Names
    nm = Names([r['name'] for r in meta.values()] + [e['n'] for e in site_circuit().values()])
    for r in meta.values():
        r['name'] = nm.fix(r['name'])
    for L in ap.values():
        for x in L:
            x[2] = nm.fix(re.sub(r'^(?:An opinion was released in case )?[\d, -]{7,}(?=[A-Z])', '', x[2]).replace('USA v.', 'United States v.'))
    lab = lambda k: [(meta[k].get('date') or '')[:4], S.short_name(meta[k]['name']), meta[k].get('cite') or '', 1 if k in info else 0]  # noqa: E731
    for i, r in meta.items():
        dec = S.decade(r['date'])
        years[dec][0] += 1
        if i not in info:
            continue
        years[dec][1] += 1
        f, (j, w) = flags[i], info[i]
        e = {'i': i, 'n': S.short_name(r['name']), 'c': r.get('cite') or '', 'd': r['date'], 'no': S.docket_label(r.get('docket')), 'j': j, 'k': f[2][:6], 'sc': f[3][:25]}
        if w:
            e['w'] = w
        if ap.get(i):
            e['ap'] = ap[i]
        if su.get(i):                       # Supreme Court review (district_supreme.py --find)
            e['su'] = su[i]
        if r.get('dk', {}).get('id'):
            e['dk'] = r['dk']['id']
        if by.get(i):
            e['cb'] = len(by[i])
        ix[dec].append(e)
        later = sorted(by.get(i, {}).items(), key=lambda kv: (kv[0] not in info, -kv[1], meta[kv[0]]['date']))
        out = [k for k, _ in sorted((r.get('to') or {}).items(), key=lambda kv: -kv[1]) if k in meta and k != i]
        if later or out:
            g = ct[dec].setdefault('_g', {})
            ct[dec][i] = {'n': len(later), 'l': [[k, c] for k, c in later[:40]], 'o': out[:40], 'on': len(out)}
            g.update({k: lab(k) for k in [x[0] for x in later[:40]] + out[:40]})
    for folder, glb, data in ((INDEX, 'DISTRICT_IX', ix), (CITE, 'DISTRICT_CITE', ct)):
        for old in glob.glob(f'{folder}/{KEY}-*.js'):
            os.remove(old)
        for dec, v in data.items():
            if isinstance(v, list):
                v.sort(key=lambda e: (e['d'], e['i']), reverse=True)
            atomic_write(f'{folder}/{KEY}-{dec}.js', f'window.{glb}=window.{glb}||{{}};window.{glb}["{KEY}-{dec}"]={dumps(v)};')
    moved = {i: f"{meta[k]['date'][:4]}/{k}" for i, k in twins.items() if k in info}
    atomic_write(f'{INDEX}/moved-{KEY}.js', f'window.DISTRICT_MOVED=window.DISTRICT_MOVED||{{}};window.DISTRICT_MOVED["{KEY}"]={dumps(moved)};')
    page = 'docs/data/district-courts.js'
    was = json.loads(open(page, encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))['courts'] if os.path.exists(page) else {}
    now = {KEY: {
        **{k: CFG[k] for k in ('name', 'short', 'bb', 'up', 'upn', 'upbb', 'gap') if k in CFG}, 'n': len(meta), 'nc': len(info), 'nap': sum(1 for i in info if ap.get(i)), 'nsu': sum(1 for i in info if su.get(i)),
        'from': min(meta[i]['date'] for i in info)[:4], 'to': max(meta[i]['date'] for i in info)[:4], 'last': max(meta[i]['date'] for i in info),
        'dec': {k: v for k, v in sorted(years.items())}}}
    out = {'updated': time.strftime('%Y-%m-%d'), 'courts': {k: {**was, **now}[k] for k in COURTS if k in now or k in was}}
    atomic_write(page, 'window.DISTRICT_COURTS=' + dumps(out) + ';')
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(os.path.join(SHARDS, KEY)) for f in fs)
    log(f'index: {len(info)} constitutional decisions of {len(meta)} ({n0 - len(meta)} second copies joined), {out["courts"][KEY]["nap"]} with an appeal; reader files {size / 1e6:.0f} MB before compression')


def shard_docs():
    for f in sorted(glob.glob(f'{SHARDS}/{KEY}/*/*.js')):
        s = open(f, encoding='utf-8').read()
        yield os.path.basename(f)[:-3], json.loads(s[s.index(']={') + 2:].rstrip(';'))


# looser than private(): what a person should look at before anything is uploaded
RX_LOOK = [('address', RX_STREET), ('ssn', re.compile(r'\b(?:SSN|[Ss]ocial [Ss]ecurity [Nn]umber)\b[^.]{0,40}\d{3}')), ('digits', re.compile(r'(?<!\d)\d{3}[- ]\d{2}[- ]\d{4}(?!\d)')),
           ('dob', re.compile(r'\b(?:DOB|[Dd]ates? of [Bb]irth|[Bb]irth ?dates?|[Bb]irthday|born)\b[^.;]{0,80}?(?<!\d)(?:\d{1,2}(?:st|nd|rd|th)?,? (?:19|20)\d\d|\d+/\d+/\d+)')), ('mail', re.compile(r'[\w.+-]+ ?@ ?[\w-]+\. ?(?!gov|mil)\w+')),
           # wider nets than private() casts, so that a kind it misses is seen
           ('street', re.compile(r'(?<!\d)\d{2,5},? (?:[NSEW]\.? )?(?:\w[\w.’\'-]* ){1,3}(?:Street|Avenue|Road|Drive|Lane|Terrace|Place|Court|Way|Boulevard|Ave|St|Rd|Dr|Pl)\b\.?,? (?:[NS]\. ?[EW]|[NS][EW]|North|South|Apt|#)')),
           ('flat', re.compile(r'\b(?:Apt|Apartment|Unit)\b\.? ?(?:No\. |# ?)?\d+')), ('phone', re.compile(r'(?<![\d.§-])\d{3}[-–.] ?\d{4}(?![\d-])')), ('account', re.compile(r'(?i)\b(?:account|passport|policy|licen[sc]e|VIN)\b[^.;]{0,15}\d{5}'))]


def scan_file(job):
    path, name = job
    n, rows, i = collections.Counter(), [], os.path.basename(path)[:-3]
    s = open(path, encoding='utf-8').read()
    d = json.loads(s[s.index(']={') + 2:].rstrip(';'))
    named = in_name(name)
    for x in d['ops']:
        for q in x['p'] + [q for f in x.get('fn') or [] for q in f[1]]:
            for k, rx in RX_LOOK:
                for m in rx.finditer(q[0]):
                    n[k] += 1
                    rows.append(f'{k}\t{i}\t{q[0][max(0, m.start() - 110):m.end() + 60]}'.replace('\n', ' '))
            if private(q[0], (), named):
                n['STILL PRIVATE'] += 1
                rows.append(f'PRIVATE\t{i}\t{q[0][:300]}')
    return n, rows


def do_scan(show):
    """Lists what is left to read. The Actions log is public, so it prints decision ids and counts only; --show writes the passages to a local file."""
    n, rows = collections.Counter(), []
    title = {e['i']: e['n'] for f in glob.glob(f'{INDEX}/{KEY}-*.js') for e in json.loads(open(f, encoding='utf-8').read().split(']=', 1)[1].rstrip().rstrip(';'))}
    files_ = sorted(glob.glob(f'{SHARDS}/{KEY}/*/*.js'))
    from multiprocessing import Pool
    with Pool(4) as pool:
        for m, L in pool.imap(scan_file, [(f, title.get(os.path.basename(f)[:-3], '')) for f in files_], 40):
            n.update(m)
            rows += L
    log('scan:', dict(n))
    if show:
        atomic_write(raw('scan.tsv'), '\n'.join(rows))
    if n['STILL PRIVATE']:
        sys.exit('private details are left in the reader files')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    for x in ('flag', 'appeals', 'build', 'scan', 'show', 'upload'):
        ap.add_argument('--' + x, action='store_true')
    ap.add_argument('--sample', type=int)
    ap.add_argument('--only', default='', help='with --build: just these decisions (ids with commas), for a new privacy rule; the index stays as it is')
    ap.add_argument('--court', choices=list(COURTS), default='dcd')
    a = ap.parse_args()
    if a.flag:
        do_flag()
    if a.sample:
        do_sample(a.sample)
    if a.appeals:
        do_appeals()
    if a.build:
        do_build(set(filter(None, a.only.split(','))))
    if a.scan:
        do_scan(a.show)
    if a.upload:
        import r2_opinions_sync
        r2_opinions_sync.main(['district'])


if __name__ == '__main__':
    main()
