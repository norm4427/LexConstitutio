"""Opinions of the United States Court of International Trade since 2007 (#/trade-court, docs/app-agency-text.js).

    python scripts/trade_court.py --fetch       # since 2007: GovInfo's case records and PDFs (federal_claims.fetch; each PDF is read once and not kept)
    python scripts/trade_court.py --appeals     # the Federal Circuit decisions on this site that review this court
    python scripts/trade_court.py --make DIR    # before 2007: DIR holds the case files of "State courts build" for cit and cusc, extract only
    python scripts/trade_court.py --send        # keep what --make wrote on R2, opinions/trade-src/
    python scripts/trade_court.py --get         # bring it back, for the weekly build
    python scripts/trade_court.py [--check]     # build the reader files -> data/raw/trade-out/; --check: report only
    python scripts/trade_court.py --scan        # private details left in them -> data/raw/trade/scan.tsv (counts only in the log)
    python scripts/trade_court.py --upload      # to r2:opinions/trade/ (needs boto3 and the R2_* keys)

NOT YET USED: --make, --send and --get, for the years before 2007 and the Customs Court (PLANS/duet-specialty-courts.md). The page works without them.

Sources: GovInfo's USCOURTS collection, court "cit" (2007 on), and CourtListener's bulk data (Free Law Project) before that; the
opinions are public domain. Left out: notices that a confidential opinion was issued (the public version is here), judgments and orders
of under SHORT letters, the same opinion filed again in a companion case, headnotes, and citations of Lexis and Westlaw. An id is
"<year>-<slip opinion number>" since 2007 and "<year>-c<CourtListener's number>" before. The line under a name is the court's own summary,
printed in brackets in the opinion's caption. The clerk's docket entries name clerks and are never shown. What private() of
scripts/district_courts.py took out goes to data/raw/trade/cuts.tsv for a person to read before a first upload, never to a log.
Output files are the ones scripts/federal_claims.py describes. .github/workflows/trade-court.yml runs it every week.
"""
import collections, datetime, difflib, glob, gzip, json, multiprocessing, os, re, shutil, sys

import claims_older as O
import federal_claims as F
from build_bia import Links, squash, supreme, upload
from claims_older import party
from federal_claims import plain
from text_check import check as measure

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'trade')
OLDER = os.path.join(ROOT, 'data', 'raw', 'trade-older')
OUT = os.path.join(ROOT, 'data', 'raw', 'trade-out')
F.RAW, F.OUT = RAW, OUT
SHORT = 900
SPLIT = '2007-01-01'                                        # GovInfo has the court from here on
REP = r"(?:C\.?\s?I\.?\s?T\.?|Ct\.\s?Int[’']l\s?Trade|Cust\.\s?Ct\.|F\.\s?Supp\.(?:\s?[23]d)?)"
# groups: volume, reporter and page; or the two halves of a slip opinion's number
CITE = rf"(?:(?<![\d-])(?=\d{{1,4}}\s*{REP}\s*\d)|(?<=[Ss]lip [Oo]p\. )|(?<=[Ss]lip [Oo]p\. No\. ))(\d{{1,4}})((?:\s*{REP}\s*|[-–])\d{{1,4}})(?![\d,]\d)"
OWN = re.compile(r"^(\d+) (Ct\. Int'l Trade|C\.I\.T\.|Cust\. Ct\.) (\d+)$")
FED = re.compile(r'^\d+ F\. Supp\.(?: [23]d)? \d+$')
KEPT = {5: 1970, 19: 1950, 28: 1981}                        # titles whose section numbers have held since then

# decisions the Supreme Court heard and decided: {id here: (the site's case id, the name there, date, outcome)}. Checked against both texts.
REVIEWED = {
    '2025-66': ('2025/24-1287', 'Learning Resources, Inc. v. Trump', '2026-02-20', 'affirmed'),      # its No. 25-250
    '2003-c818877': ('2008/07-1059', 'United States v. Eurodif S. A.', '2009-01-26', 'reversed and remanded'),
    '1998-c2488854': ('2000/99-1434', 'United States v. Mead Corp.', '2001-06-18', 'vacated the reversal of this decision'),
    '1996-c2596584': ('1998/97-2044', 'United States v. Haggar Apparel Co.', '1999-04-21', 'vacated and remanded'),
    '1995-c2249995': ('1997/97-372', 'United States v. United States Shoe Corp.', '1998-03-31', 'affirmed'),
    '1977-c2137017': ('1977/77-539', 'Zenith Radio Corp. v. United States', '1978-06-21', 'affirmed the reversal of this decision'),
    '1943-c8125548': ('scdb/1944-089', 'Barr v. United States', '1945-02-05', 'reversed'),
}

JUDGES = ('Edward D. Re|Paul P. Rao|Morgan Ford|Scovel Richardson|Frederick Landis|James L. Watson|Herbert N. Maletz|Bernard Newman|Nils A. Boe|Gregory W. Carman|Jane A. Restani|Dominick L. DiCarlo|'
          'Thomas J. Aquilino, Jr.|Nicholas Tsoucalas|R. Kenton Musgrave|Richard W. Goldberg|Donald C. Pogue|Evan J. Wallach|Judith M. Barzilay|Delissa A. Ridgway|Richard K. Eaton|Timothy C. Stanceu|Leo M. Gordon|'
          'Mark A. Barnett|Claire R. Kelly|Jennifer Choe-Groves|Gary S. Katzmann|Timothy M. Reif|M. Miller Baker|Stephen Alexander Vaden|Lisa W. Wang|Joseph A. Laroski, Jr.').split('|')
LAST = {re.sub(r', Jr\.$', '', j).split()[-1].lower(): j for j in JUDGES}
WHO = '|'.join(sorted(map(re.escape, LAST), key=len, reverse=True))


# ---------------------------------------------------------------- subjects
SUIT = {'1581a': 'Customs duties › Classification, value and other protests', '1581b': 'Customs duties › Challenges by American producers', '1581c': 'Dumping and subsidies', '1581d': 'Help for workers hurt by trade',
        '1581e': 'Customs duties › Country of origin', '1581g': 'Customs brokers', '1581h': 'Customs duties › Rulings before import', '1581i': 'Other trade cases', '1582': 'Customs penalties and bonds'}
WORDS = [                                                   # words, how often they must appear
    ('Constitution › Lawmaking power given to the President or agencies', r'[Nn]on-?delegation|intelligible principle|(?:un)?constitutional(?:ly)? delegat\w+|delegat\w+ (?:of )?(?:its )?legislative (?:power|authority)|[Mm]ajor [Qq]uestions', 3),
    ('Constitution › Separation of powers and appointments', r'[Ss]eparation of [Pp]owers|Appointments Clause|\bRecommendations Clause', 2),
    ('Constitution › Taxes on exports', r'Export Clause|tax(?:es)? on exports', 2),
    ('Constitution › Uniform duties', r'Uniformity Clause|uniform throughout the United States', 2),
    ('Constitution › Due process', r'\b[Dd]ue [Pp]rocess\b', 5),
    ('Constitution › Equal protection', r'[Ee]qual [Pp]rotection', 4),
    ('Constitution › Freedom of speech', r'\bFirst Amendment|freedom of speech', 4),
    ('Constitution › Takings', r'Takings Clause|just compensation|\buncompensated taking', 3),
    ('Constitution › Jury trial and excessive fines', r'\bSeventh Amendment|Excessive Fines|\bEighth Amendment', 3),
    ('Constitution › Searches and seizures', r'\bFourth Amendment', 3),
    ('Constitution › Commerce power and treaties', r'(?:Foreign )?Commerce Clause|\bTreaty Clause|Supremacy Clause', 3),
    ('Tariffs set by the President › National security (Section 232)', r'\bSection 232\b|\bsection 232\b|§§? ?1862', 5),
    ('Tariffs set by the President › Unfair foreign practices (Section 301)', r'\b[Ss]ection 301\b|§§? ?2411', 6),
    ('Tariffs set by the President › Emergency powers', r'\bIEEPA\b|International Emergency Economic Powers|Trading [Ww]ith the Enemy Act', 5),
    ('Tariffs set by the President › Import surges (Section 201)', r'\b[Ss]ection 20[13]\b|§§? ?225[1-4]|[Ss]afeguard (?:measure|duties|tariff)|escape[- ]clause', 6),
]
WORDS = [(s, re.compile(x), n) for s, x, n in WORDS]
OLD = [                                                     # for cases before 2007, which carry no code; the first that fits
    ('Help for workers hurt by trade', r'[Tt]rade [Aa]djustment [Aa]ssistance|adjustment assistance', 4),
    ('Customs penalties and bonds', r'§ ?1592|§ ?1595a|civil penalt\w+|liquidated damages', 6),
    ('Dumping and subsidies', r'[Aa]nti-?dumping|[Cc]ountervailing|less than fair value|dumping (?:duties|duty|finding|margin)|foreign market value', 5),
    ('Customs brokers', r"(?:broker['’]?s?|customs brokers?) licen[sc]e", 4),
    ('Customs duties › Classification, value and other protests', r'classif\w+|protests?\b|apprais\w+|export value|dutiable|\bliquidat\w+|tariff', 3),
]
OLD = [(s, re.compile(x), n) for s, x, n in OLD]
FIRST = [s for s, _, _ in WORDS] + ['Dumping and subsidies', *sorted(v for v in SUIT.values() if v.startswith('Customs duties')), 'Customs penalties and bonds', 'Customs brokers', 'Help for workers hurt by trade', 'Other trade cases']


def subjects(t, code=None):
    kind = SUIT.get(code, 'Other trade cases') if code is not None else next((s for s, rx, n in OLD if len(rx.findall(t)) >= n), 'Other trade cases')
    return [s for s, rx, n in WORDS if len(rx.findall(t)) >= n] + [kind]


# ---------------------------------------------------------------- since 2007
SLIP = re.compile(r'\bSLIP\.?\s+OP(?:INION|\.)?(?:\s+NO\.?)?[\s.:_]*(\d\d)[\s_]*[-–—][\s_]*(\d{1,3})\b', re.I)
PANEL = re.compile(r'\W*Per Curiam ?:', re.I)
NOTICE = re.compile(r'This is to advise|Issued CONFIDENTIAL|NOTICE OF ISSUANCE', re.I)
SERVED = re.compile(r'^\W*NOTICE OF ENTRY AND SERVICE')
DATED = re.compile(r'^[\s:|)]*(?:\[[^\[\]]{10,900}\]\s*)?(?:(?:Dated|Decided|Date)\s*:?\s*(?:[A-Z][a-z]+ \d{1,2}, ?\d{4}\W*)?)?')
SEATS = {re.sub(r'[^A-Z]', '', re.sub(r', Jr\.$', '', j).replace('DiCarlo', 'Dicarlo').replace('Choe-Groves', 'Choegroves')): j for j in JUDGES}      # the initials the clerk stamps after a docket number
OPENS = re.compile(rf"^\W*(?:[A-Z][\w.’'-]*,? ){{0,4}}?({WHO})(?:, Jr\.)?,? (?:Chief |Senior )*Judge\b\s*[:.]", re.I)
STAMP = re.compile(r'Case \d:\d\d-cv-\d+(?:-[A-Z0-9]+)?\s+Document \d+(?:-\d+)?\s+Filed \d\d/\d\d/\d\d\s+Page \d+ of \d+\s*')
# the head of every page after the first, which lands in the middle of a paragraph: "Consol. Court No. 17-00018 Page 13"
NOS = r'(?:Consol\w*\.?,? ?)?(?:C(?:our)?t\.?|C(?:OUR)?T\.?|Case) (?:N[oO][sS]?\b\.?|Numbers?) ?(?:(?:\d:)?(?:\d\d ?)?[-‐–] ?(?:cv[-‐–])?\d{3,5}(?:[-‐–][A-Z\d]{2,5})?(?:[ ‐–-]?\([A-Z]{2,4}\))?(?:,? (?:and|&) |, |; |/)?)+(?:,? ?et al\.?)?(?: ?\.)?'
LABEL = r'(?:(?:PUBLIC|NON-?CONFIDENTIAL|Public|Non-Confidential) (?:VERSION|Version)|PUBLIC)'
RUNNING = re.compile(rf'(?:{LABEL} ?)?{NOS} ?(?:{LABEL} ?)?[-–]? ?(?:Page|PAGE) ?[-–]?\d{{1,3}}\b(?: of \d+)?(?: {LABEL})?|(?:Page|PAGE) \d{{1,3}} {NOS}(?= |$)')


def headless(runs):
    from military_appeals import swap
    runs = [[re.sub(r'\s+', ' ', re.sub(r'[\x80-\x9f\ue000-\uf8ff\ufffd]', '', t)), i] for t, i in runs]
    t = ''.join(x for x, _ in runs)
    spans = [(m.start(), m.end() + (t[m.end():m.end() + 1] == ' ' and t[:m.start()][-1:] in (' ', '')), '') for m in RUNNING.finditer(t)]
    return swap(runs, spans) if spans else runs


def judge(head, stamp=''):
    """The judge the caption names, or who the opinion opens with, or whose initials the filing stamp has"""
    if any(PANEL.match(p) for p in head):
        return 'Three-judge panel'
    for p in head:
        m = OPENS.match(p)
        if m:
            return LAST[m.group(1).lower()]
    t = ' '.join(head)[:7000]
    cap = re.search(r'\bBEFORE\b(.{0,260})', t, re.I)
    for part in ([cap.group(1)] if cap else []) + [t]:
        got = [j for j in JUDGES if re.search(r'\s+'.join(map(re.escape, re.sub(r', Jr\.$', '', j).split())), part, re.I)]
        if len(got) > 1 and part is not t:
            return 'Three-judge panel'
        if len(got) == 1:
            return got[0]
    return SEATS.get(stamp, '')


def summary(paras):
    """The court's own summary, in brackets in the caption"""
    t = ' '.join(paras)[:9000]
    m = re.search(r'\[((?:[A-Z]|On |The )[^\[\]]{12,900}(?:\[[^\[\]]{1,30}\][^\[\]]{0,400})*)\]\s*(?=\W*(?:Dated|Decided|Date|[A-Z]))', t)
    s = squash(m.group(1)) if m else ''
    if re.search(r'^(?:PUBLIC|CONFIDENTIAL|NOT FOR|This|Public|Proposed)\W*(?:VERSION|$)|emphasis|internal quot|\bat \d+$', s, re.I) or len(s.split()) < 3:
        return ''
    s = re.sub(r'(?<=[a-z])- (?=[a-z])', '-', s).strip(' .')
    if s.isupper():
        s = s.capitalize()
    return s + '.'


def modern(path):
    """A file of --fetch -> its slip opinion number, judge, summary, items and notes, or why it is left out"""
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        d = json.load(f)
    items, stamp = [], ''
    for kind, runs, page in d['p']:
        if kind != 'row':
            if SERVED.match(plain(runs)):
                break
            stamp = stamp or next((m.group(1) for t, _ in runs for m in [re.search(r'\d:\d\d-cv-\d+-([A-Z]{2,4})\b', t)] if m), '')
            runs = headless([[STAMP.sub('', t), i] for t, i in runs])
            if not re.search(r'\w', plain(runs)):
                continue
        items.append([kind, runs, page])
    head = [plain(x[1]) if x[0] != 'row' else ' '.join(x[1]) for x in items[:90]]
    if NOTICE.search(' '.join(head)[:500]):
        return 'notice'
    text, cut = F.body(items)
    full = ' '.join(plain(x[1]) if x[0] != 'row' else ' '.join(x[1]) for x in text)
    if len(full) < SHORT:
        return 'short'
    if not re.search(r'INTERNATIONAL\s+TRADE', ' '.join(head), re.I):
        return 'another paper'
    top = ' '.join(head)
    m = SLIP.search(top[:6000])
    s = summary(head)
    if len(full) < 3500 and not re.search(r'\bOPINION\b', top[:5000]) and re.search(r'\bJUDGMENT\b', top[:5000]):
        return 'judgment'
    opener = next((i for i, x in enumerate(text[:25]) if x[0] != 'row' and (OPENS.match(plain(x[1])) or PANEL.match(plain(x[1])))), None)
    if opener is None:
        opener = next((i for i, x in enumerate(text[:40]) if x[0] != 'row' and re.match(r'\W*(?:[A-Z]+ ){0,3}(?:OPINION|ORDER)\b[A-Z ]*$', plain(x[1])[:70])), None)
        opener = opener + 1 if opener is not None else 0
    out = []
    for i, x in enumerate(text):                            # above the opinion only the lawyers stay: the page has the summary, date and judge
        t = plain(x[1]) if x[0] != 'row' else ''
        if i < opener or i < opener + 8 and re.match(r'\W*(?:\[|Dated:|Decided:)', t):
            t = squash(DATED.sub('', t, count=1))
            if len(t) > 30 and F.COUNSEL.search(t) and not re.search(r'official capacity|\bPlaintiffs?, v\.', t):
                out.append(['p', [[t, False]], x[2]])
            continue
        out.append(['p' if x[0] == 'c' else x[0], x[1], x[2]])
    return {'slip': [int(m.group(1)), int(m.group(2))] if m else None, 'by': judge(head, stamp), 'did': s, 'items': out, 'notes': d['f'], 's': d['s'], 'cut': cut,
            'full': ' '.join(plain(x[1]) if x[0] != 'row' else ' '.join(x[1]) for x in out)}


def called(raw, text):
    n = squash(raw.replace('�', '’').replace("'", '’'))
    n = re.sub(r'\s+v\s*\.?\s+', ' v. ', n, count=1)
    n = re.sub(r',?\s*\bet al\b\.?', '', n, flags=re.I)
    n = re.sub(r'(?: v\. )(?:The )?United States(?: of America)?\b.*$', ' v. United States', n)
    a = n.split(' v. ')[0]
    if a.isupper() and len(a) > 5:
        n = F.named(n, [text])
    return n


# ---------------------------------------------------------------- before 2007
CUSTOMS = 'Oliver Wilson Lawrence Johnson Mollison Cline Donlon Ekwall Tilson Keefe Cole Kincheloe Dallinger Evans Walker Nichols McClelland Brown Sullivan Beckworth Rosenstein'.split()     # the Customs Court's other judges
SEAT = {**{j.lower(): j for j in CUSTOMS}, **LAST}
AGREED = re.compile(r'stipulated and agreed|(?:submitted|decision|agreed|based|written|oral|the following|accordance)\b[^.]{0,90}\bstipulat|agreed statement of facts|stipulation (?:of|entered|between)', re.I)


def seat(name, day):
    """The judge a scanned name stands for ("Laweence", "Coleabstract"), or nothing"""
    k = re.sub(r'abstract.*', '', name.lower())
    old = [x for x in SEAT if x not in ('re',)]
    if k in ('kao', 'bao', 'nao', 'eao') and day < '1990':
        k = 'rao'
    k = k if k in SEAT else next(iter(difflib.get_close_matches(k, old, 1, 0.7)), '') if len(k) > 3 else ''
    return SEAT.get(k, '')


def tidy(n, t):
    """Initials and Mac names the source's capitals got wrong ("Nsk Ltd.", "Fujian MacHinery"), by the opinion's own text"""
    n = re.sub(r'^(?:Protests?|Appeals?|Reappraisements?|Petitions?) [\w/-]+(?:,? etc\.?,?)? of ', '', n)
    n = re.sub(r'\bMacHin(?=e)', 'Machin', re.sub(r'\bUnitd\b', 'United', n))
    n = re.sub(r'\bMac[A-Z][a-z]+\b', lambda m: m.group() if m.group() in t or m.group().capitalize() not in t and m.group().lower() not in t else m.group().capitalize(), n)
    return re.sub(r'\b[A-Z][a-z]{1,4}\b', lambda m: m.group().upper() if m.group().lower() not in ('inc', 'co', 'corp', 'ltd', 'and', 'son', 'sons', 'joan', 'david', 'koyo', 'dba', 'in', 'of', 'the') and not re.search(rf'\b{m.group()}\b', t) and len(re.findall(rf'\b{m.group().upper()}\b', t)) > 2 else m.group(), n)


def older(r):
    """A CourtListener record -> its row and text, or why it is left out"""
    if r['date'] >= SPLIT:
        return 'later'
    r['cites'] = [re.sub(r"(?<=\d )(?:Ct\. Int'l Trade|CIT)(?= \d)", 'C.I.T.', c) for c in r['cites']]
    items, notes = O.text(r, OWN)
    t = ' '.join(plain(x[1]) for x in items)
    if len(t) < SHORT:
        return 'short'
    if r['date'] < '1980-11' and len(t) < 4000 and AGREED.search(t[:2500]):
        return 'entered on the parties\u2019 agreement'
    own = [c for c in r['cites'] if OWN.match(c) and not re.match(r'\d{4} ', c)]
    year = next((m for m in (re.match(r'(?:19|20)(\d\d) C\.I\.T\. (\d+)$', c) for c in r['cites']) if m and m.group(1) == r['date'][2:4]), None)      # "2004 C.I.T. 17" is Slip Op. 04-17
    fed = next((c for c in r['cites'] if FED.match(c)), '')
    head = [plain(x[1]) for x in items[:14]]
    by = judge(head) if r['date'] >= '1980-11' else ''
    if not by:
        a = squash(next((o['author'] for o in r['ops'] if o['type'] in ('020lead', '010combined') and o['author']), '') or (r['judges'] or '').split(',')[0])
        w = re.sub(r"[^A-Za-z’' -]", '', re.sub(r',? (?:Chief |Senior )?Judge.*| [CP]\.? ?J\b.*', '', a)).split()
        by = seat(w[-1], r['date']) if w else ''
    docket = re.sub(r'^(?:Nos?\.|\() ?', '', squash(r['docket'] or ''))
    m = None
    if r['date'] >= '1980-11':                              # its own number stands alone at the top; one inside a sentence is another opinion's
        m = SLIP.search(docket) or next((SLIP.search(h) for h in head if len(h) < 120 and SLIP.match(h.lstrip('( ['))), None)
        m = m if m and m.group(1) == r['date'][2:4] else year
        docket = re.sub(r'^(?:Consol\w*\.? )?(?:Court )?(?:Nos?\.? ?)?(?=\d)', '', SLIP.sub('', docket).strip(' ;.,()'))
    elif not own and not (fed and re.search(r'C\. ?(?:R\. ?)?D\.|Protest', docket)):
        return 'another court\u2019s'                         # patent appeals and Court of Claims cases filed here by mistake
    for n in notes:                                         # the note's number printed twice
        if len(n) > 1 and plain(n[:1]).strip() == plain(n[1:2]).strip():
            del n[1]
            while len(n) > 1 and not n[1][0].strip(' .'):
                del n[1]
            if len(n) > 1:
                n[1][0] = re.sub(r'^\s*\.\s+', '', n[1][0])
    return ([f"{r['date'][:4]}-c{r['id']}", tidy(called(O.named(r), t), t), by, r['date'], docket[:90].strip(' ;,'),
             [own[0] if own else '', fed, f'Slip Op. {m.group(1)}-{int(m.group(2))}' if m else ''], subjects(t)], {'p': items, 'f': notes})


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def make(folder):
    cases, cites = [], collections.defaultdict(set)
    for p in sorted(glob.glob(os.path.join(folder, '**', 'cases-*.jsonl.gz'), recursive=True)):
        if not re.search(r'\b(?:cl-)?(?:cit|cusc)\b', p):
            continue
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                if r['date'] < SPLIT:
                    cases.append(r)
                    continue
                for c in r['cites']:                         # the printed citation of an opinion GovInfo has
                    if OWN.match(c) or FED.match(c):
                        for a, b in re.findall(r'\b(\d\d)-(\d{3,5})\b', r['docket'] or ''):
                            cites[f"{a}-{int(b)}|{r['date']}"].add(c)
    if len(cases) < 5000:
        raise SystemExit(f'only {len(cases)} cases: is the extract whole?')
    with multiprocessing.Pool() as pool:
        got = list(pool.imap(older, cases, 50))
    tally = collections.Counter(x for x in got if isinstance(x, str))
    got = [x for x in got if not isinstance(x, str)]
    odd = set(O.misdated([x[0] for x in got]))
    seen, keep = set(), []
    for x in sorted(got, key=lambda x: (not x[0][5][0], -sum(len(plain(p[1])) for p in x[1]['p']))):       # one opinion printed in two reporters: the court's own first
        r = x[0]
        keys = [(c, party(r[1])) for c in r[5] if c] + ([(r[3], party(r[1]), d) for d in O.dockets(r[4])] or [(r[3], party(r[1]))])
        if r[0] in odd or any(k in seen for k in keys):
            tally['wrong date or no name' if r[0] in odd else 'second copy'] += 1
            continue
        seen.update(keys)
        keep.append(x)
    n = collections.Counter(x[0][2] for x in keep)
    rows, texts = [], collections.defaultdict(dict)
    for r, T in sorted(keep, key=lambda x: (x[0][3], x[0][0])):
        if n[r[2]] < 4 and r[2] not in JUDGES:              # a judge met once or twice is a misreading
            r[2] = ''
        rows.append(r)
        texts[r[0][:4]][r[0]] = T
    shutil.rmtree(OLDER, ignore_errors=True)
    dump(os.path.join(OLDER, 'rows.json'), rows)
    dump(os.path.join(OLDER, 'cites.json'), {k: sorted(v) for k, v in cites.items()})
    for y, t in texts.items():
        dump(os.path.join(OLDER, 't', y + '.json'), t)
    print(len(rows), 'opinions before 2007;', dict(tally), 'left out;', sum(not r[5][0] for r in rows), "without the court's own citation;", sum(not r[2] for r in rows), 'without a judge;', len(cites), 'citations since 2007')


# ---------------------------------------------------------------- appeals
def appeals():
    """What the Federal Circuit's decisions here say they review ("Appeal from the United States Court of International Trade in No.
    1:18-cv-00178-GSK"), how they ended, and the F. Supp. or C.I.T. citations in them of opinions of this court."""
    F.appeals(r'Court\s+of\s+International\s+Trade', r"(?<![\d-])(\d{1,4}) ?(C\.?I\.?T\.?|F\. ?Supp\.(?: ?[23]d)?) ?(\d{1,4})(?!\d)", '1982')


# ---------------------------------------------------------------- the reader files
def key(series, v, p):
    s = re.sub(r'[\s.]', '', series).lower()
    return ('slip' if not s or s in '-–' else 'cust' if s.startswith('cust') else 'fs2' if s == 'fsupp2d' else 'fs3' if s == 'fsupp3d' else 'fs' if s == 'fsupp' else 'cit', int(v), int(p))


def keyed(c):
    m = re.match(r'(?:Slip Op\. )?(\d+)(\D+?)(\d+)$', c)
    return key(m.group(2), m.group(1), m.group(3)) if m else None


class Own(Links):
    """Only a citation to an opinion's first page, or its slip opinion number, is linked"""
    def __init__(self, first, cases):
        super().__init__([], cases, CITE, 2005)
        self.first = first

    def place(self, v, p):
        m = re.match(r'(.*?)(\d+)$', p, re.S)
        return self.first.get(key(m.group(1), v, m.group(2)))


_G = {}
PUBLIC = re.compile(r'\bAm\. St\.|7[12]8 Fifth Avenue|Law St\b|Constitution Ave|1100 L Street|Varick|\d+-\d-\d$|63-C-1064|A588')      # reporters, a case name, customs offices, ledger and case numbers


def private(t, homes=()):
    """The private details in a passage, less the prices ("9 volumes @ 6.60") and other things that only look like one"""
    import district_courts as D
    return [x for x in D.private(t, homes) if not PUBLIC.search(t[x[0]:x[1]]) and not (x[2] == 'mail' and not re.search(r'@ ?[A-Za-z][\w.-]*\.[A-Za-z]{2,}', t[x[0]:x[1]]))]


def second(a):
    """The text with private details taken out and its citations linked"""
    import district_courts as D
    from military_appeals import swap
    r, T = a
    L, y, log, cited, out, last = _G['links'], r['y'], [], [], [], 0
    paras = [''.join(x for x, _ in p[1]) for p in T['p'] if p[0] != 'row'] + [''.join(x for x, _ in n) for n in T['f']]
    homes = {D.core(p[s:e]) for p in paras for s, e, k in private(p) if k == 'home'}

    def mark(runs):
        runs = [[re.sub(r'_{5,}', ' ', t), i] for t, i in runs]
        t = ''.join(x for x, _ in runs)
        for _ in range(3):                                  # what stands beside a cut can show the next one
            spans, end = [], 0
            for s, e, k in sorted(private(t, homes)):
                if s >= end:
                    spans.append((s, e, D.LEFT[k]))
                    log.append(f"{r['id']}\t{k}\t{t[max(0, s - 80):s]}<<{t[s:e]}>>{t[e:e + 40]}".replace('\n', ' '))
                    end = e
            if not spans:
                break
            runs = swap(runs, spans)
            t = ''.join(x for x, _ in runs)
        got = L.mark(runs, y, r['id'], cited)
        return [p[1] if p[0].startswith('c:') and y < KEPT.get(int(p[0][2:].split('/')[0]), 1995) else p for p in got]
    for kind, runs, page in T['p']:
        if kind == 'row':
            out.append(['row', runs])
            continue
        pcs = mark(runs)
        if pcs:
            out.append(['h', pcs] if kind == 'h' else ['p', pcs, page if page != last else 0, 1 if kind == 'q' else 0])
            last = page if kind != 'h' else last
    notes = [n for n in map(mark, T['f']) if n]
    q = measure(' '.join(paras)[:20000])
    return r['id'], {'p': out, 'f': notes, 'cites': list(dict.fromkeys(cited)), 'scan': 4 if r['old'] and r['y'] < 1998 else 1 if T.get('s') else 0}, log, q['rate'] > 9


def early(name, default):
    p = os.path.join(OLDER, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def rows_since():
    """The opinions GovInfo has, each once"""
    cites = early('cites.json', {})
    recs = F.load('records.json', {})
    files = [(k, r, p, os.path.join(RAW, 'read', f'{k}-{p[0]}.json.gz')) for k, r in sorted(recs.items()) for p in r[5]]
    files = [x for x in files if os.path.exists(x[3])]
    with multiprocessing.Pool() as pool:
        got = pool.map(modern, [x[3] for x in files], 20)
    tally, rows = collections.Counter(x for x in got if isinstance(x, str)), []
    for (k, r, (n, sub, date), _), g in zip(files, got):
        m = re.match(r'\d+:(\d\d)-[a-z]+-(\d+)', r[4])
        if isinstance(g, str) or not m:
            continue
        slip = SLIP.search(sub)
        slip = [int(x) for x in slip.groups()] if slip else g['slip']
        if slip and abs(2000 + slip[0] - int(date[:4])) > 1:
            slip = None
        dk = f'{m.group(1)}-{int(m.group(2)):05d}'
        c = cites.get(f'{m.group(1)}-{int(m.group(2))}|{date}', [])
        own, fed = next((x for x in c if OWN.match(x)), ''), next((x for x in c if FED.match(x)), '')
        rows.append({'old': 0, 'slip': slip, 'y': int(date[:4]), 'day': date, 'dk': dk, 'by': g['by'], 'did': g['did'], 'raw': r[3], 'code': r[1], 'own': own, 'fed': fed, 'full': g['full'], 'cut': g['cut'],
                     'T': {'p': g['items'], 'f': g['notes'], 's': g['s']}, 'url': f'{F.GOV}content/pkg/{k}/pdf/{k}-{n}.pdf', 'n': n, 'more': []})
    rows.sort(key=lambda r: (r['day'], r['dk'], r['n']))
    kept, by = [], collections.defaultdict(list)
    for r in rows:                                          # the same opinion filed in each of several cases: one copy, all the dockets
        twin = next((q for q in by[tuple(r['slip'] or ()) or r['day']] if same_text(q['full'], r['full'])), None)
        if twin:
            tally['filed again'] += 1
            if r['dk'] != twin['dk'] and r['dk'] not in twin['more']:
                twin['more'].append(r['dk'])
            twin['own'], twin['fed'], twin['did'] = twin['own'] or r['own'], twin['fed'] or r['fed'], twin['did'] or r['did']
            continue
        by[tuple(r['slip'] or ()) or r['day']].append(r)
        kept.append(r)
    used = set()
    for r in kept:
        i = f"{2000 + r['slip'][0]}-{r['slip'][1]}" if r['slip'] else f"{r['y']}-{r['dk']}-{r['n']}"
        while i in used:                                    # an amended or public version under the same number
            i = i + 'b' if i[-1].isdigit() else i[:-1] + chr(ord(i[-1]) + 1)
        used.add(i)
        r['id'] = i
        r['name'] = called(r['raw'], r['full'])
        r['show'] = r['own'] or (f"Slip Op. {r['slip'][0]:02d}-{r['slip'][1]}" if r['slip'] else 'No. ' + r['dk'])
        r['sub'] = subjects(r['full'], r['code'])
    return kept, tally


def same_text(a, b):
    """Two copies of one opinion: nearly the same words"""
    if min(len(a), len(b)) < 0.8 * max(len(a), len(b)):
        return False
    x, y = (set(re.findall(r'\w{5,}', t)) for t in (a, b))
    return len(x & y) > 0.9 * min(len(x), len(y))


def main():
    rows, tally = rows_since()
    before = [dict(zip(('id', 'name', 'by', 'day', 'dk', 'cites', 'sub'), r)) for r in early('rows.json', [])]
    for r in before:
        own, fed, slip = r['cites']
        r.update(old=1, y=int(r['day'][:4]), show=own or fed or slip or 'No. ' + r['dk'], own=own, fed=fed if own else '', slipno=slip, did='', url='', more=[])
    rows = before + rows
    first, twice = {}, set()
    for r in rows:
        names = [r['own'], r['fed'], *(r['cites'] if r['old'] else [f"Slip Op. {r['slip'][0]}-{r['slip'][1]}"] if r['slip'] else [])]
        for k in {keyed(c) for c in names if c} - {None}:
            if k in first and first[k] != r['id'] and not (k[0] == 'slip' and r['id'][-1].isalpha()):
                twice.add(k)
            first.setdefault(k, r['id'])
    for k in twice:                                         # two short decisions on one page: no telling which is meant
        del first[k]
    _G['links'] = Own(first, supreme())
    texts = {}
    for y in sorted({r['id'][:4] for r in before}):
        with open(os.path.join(OLDER, 't', y + '.json'), encoding='utf-8') as f:
            texts.update(json.load(f))
    done, cuts, poor, by = {}, [], [], collections.defaultdict(list)
    uncut = sum(not r['cut'] for r in rows if not r['old'])
    jobs = [(r, texts[r['id']] if r['old'] else r.pop('T')) for r in rows]
    slim = [({k: r[k] for k in ('id', 'y', 'old')}, T) for r, T in jobs]
    with multiprocessing.get_context('fork').Pool() as pool:
        for i, t, log, bad in pool.imap(second, slim, 20):
            if bad:
                poor.append(i)
                continue
            done[i] = t
            cuts += log
            for c in t['cites']:
                by[c].append(i)
    with open(os.path.join(RAW, 'cuts.tsv'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(cuts))
    rows = sorted((r for r in rows if r['id'] in done), key=lambda r: (r['day'], r['id']))
    ap, up, held = F.load('appealed.json', {}), collections.defaultdict(list), collections.defaultdict(list)
    ids = {r['id']: r for r in rows}
    for r in rows:
        for d in [r['dk'], *r['more']] if not r['old'] else re.findall(r'\b\d\d-\d\d?-\d{5}\b', r['dk']):
            held[d].append(r)
    for c in sorted(F.circuit('1982'), key=lambda c: c['d']):
        dks, how, below = ap.get(str(c['i']), [[], '', []])
        x = [f"#/circuit/cafc/{c['d'][:4]}/{c['i']}", c['n'], c['c'], c['d'], how.capitalize()]
        hit = [r for d in dks for r in held['{}-{:05d}'.format(d.split('-')[0], int(d.split('-')[1]))] if r['day'] < c['d']]
        for b in below:                                     # the same party, and a citation of the opinion it appealed from
            r = ids.get(first.get(keyed(b)))
            if r and party(r['name']) == party(c['n']) and 0 <= int(c['d'][:4]) - r['y'] < 4 and r['day'] < c['d']:
                hit.append(r)
        for i in {r['id'] for r in hit}:
            up[i].append(x)
    cases = supreme()
    for i, (case, name, date, did) in REVIEWED.items():
        if i not in ids and '--check' in sys.argv:
            continue
        if i not in ids or case not in cases.values():
            raise SystemExit(f'{i}: not found')
        up[i].append([f'#/case/{case}', name, next(k for k, v in cases.items() if v == case), date, did.capitalize()])
    n = collections.Counter(s for r in rows for s in r['sub'])
    con = sum(any(s.startswith('Constitution') for s in r['sub']) for r in rows)
    print(len(rows), 'opinions,', sum(not r['old'] for r in rows), 'since 2007;', dict(tally), 'left out;', len(poor), 'unreadable;', uncut, 'with the caption left in;', sum(not r['by'] for r in rows), 'without a judge;',
          sum(bool(r['did']) for r in rows), 'with a summary;', sum(len(t['cites']) for t in done.values()), 'links between them;', len(up), 'with an appeal here;', len(cuts), 'private details taken out;', con, 'constitutional')
    print(n)
    if '--check' in sys.argv:
        return
    if len(rows) - len(before) < 2500 or len(before) < 12000 or len(poor) > 0.03 * len(rows):
        raise SystemExit('fewer opinions than expected: not publishing')
    shutil.rmtree(OUT, ignore_errors=True)                  # nothing from an earlier build stays
    label = {r['id']: [r['name'], r['by'], r['day'], r['show'], ''] for r in rows}
    group, kin = collections.defaultdict(list), collections.defaultdict(set)
    for r in rows:
        for d in {re.sub(r'^(\d\d)-\d\d?-(\d{5})$', r'\1-\2', x) for x in ([r['dk'], *r['more']] if not r['old'] else re.findall(r'\b\d\d-\d\d?-\d{5}\b|\b\d\d-\d{5}\b', r['dk']))}:
            group[d].append(r['id'])
    for L in group.values():
        for i in L if len(L) < 40 else []:
            kin[i].update(x for x in L if x != i)
    years = collections.defaultdict(list)
    for r in rows:
        i, t = r['id'], done[r['id']]
        t.update(by=sorted(by[i], key=lambda k: label[k][2] if k in label else ''), same=sorted(kin[i], key=lambda k: label[k][2]), ap=up.get(i, []))
        t['by'] = [k for k in t['by'] if k in label]
        t['cites'] = [k for k in t['cites'] if k in label]
        t['n'] = {k: label[k] for k in [*t['by'], *t['cites'], *t['same']]}
        F.write(f'tx/{i}.json', t)
        dk = r['dk'] + (', ' + ', '.join(r['more'][:3]) + (' and others' if len(r['more']) > 3 else '') if r['more'] else '')
        years[r['y']].append([i, r['name'], r['by'], r['y'], dk, r['url'], [r['did']] if r['did'] else [], [], len(t['by']), 1, r['day'], r['fed'], '', r['show'], r['sub']])
    for y, L in years.items():
        F.write(f'v/{y}.json', L)
    F.write('v/all.json', [x for _, L in sorted(years.items()) for x in L])
    F.write('names.json', label)
    F.write('index.json', {'got': datetime.date.today().isoformat(), 'total': len(rows), 'texts': len(rows), 'all': 1, 'vols': [[y, len(L), y, y] for y, L in sorted(years.items())],
                           'subjects': sorted(n, key=FIRST.index), 'constitution': con})


def look(f):
    """What a person should read in one reader file"""
    import district_courts as D
    from military_appeals import shown
    with open(f, encoding='utf-8') as g:
        t = json.load(g)
    i, rows = os.path.basename(f)[:-5], []
    for q in [shown(p[1]) for p in t['p'] if p[0] != 'row'] + [' '.join(p[1]) for p in t['p'] if p[0] == 'row'] + [shown(p) for p in t['f']]:
        for k, rx in D.RX_LOOK:
            rows += [(k, f'{k}\t{i}\t{q[max(0, m.start() - 110):m.end() + 60]}') for m in rx.finditer(q)]
        if private(q):
            rows.append(('PRIVATE', f'PRIVATE\t{i}\t{q[:300]}'))
    return rows


def scan():
    """Lists what is left for a person to read. The log is public: counts only; the passages go to scan.tsv"""
    files = glob.glob(os.path.join(OUT, 'tx', '*.json'))
    with multiprocessing.Pool() as pool:
        got = [x for L in pool.imap(look, files, 20) for x in L]
    n, rows = collections.Counter(k for k, _ in got), [x for _, x in got]
    with open(os.path.join(RAW, 'scan.tsv'), 'w', encoding='utf-8') as g:
        g.write('\n'.join(rows))
    print('scan:', len(files), 'opinions;', dict(n))
    if not files or n['PRIVATE']:
        raise SystemExit('private details are left in the reader files')


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        F.fetch(court='cit', least=2000)
    elif '--appeals' in sys.argv:
        appeals()
    elif '--make' in sys.argv:
        make(sys.argv[sys.argv.index('--make') + 1])
    elif '--send' in sys.argv:
        upload(OLDER, 'trade-src/')
    elif '--get' in sys.argv:
        O.RAW, O.R2 = OLDER, 'https://opinions.lexconstitutio.com/trade-src/'
        O.fetch()
    elif '--scan' in sys.argv:
        scan()
    elif '--upload' in sys.argv:
        upload(OUT, 'trade/')
    else:
        main()
