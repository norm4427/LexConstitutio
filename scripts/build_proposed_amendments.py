"""Proposed constitutional amendments & state ratification record.

Sources (all public domain / CC0, U.S. government works):
  - NARA Amending America dataset (11,797 proposed amendments, 1787-2014, CC0):
    data/raw/amendments/nara_amendments.csv
    https://www.archives.gov/open/dataset-amendments.html
  - Constitution Annotated (GPO-CONAN-REV-2016, Library of Congress / CRS):
    data/raw/amendments/GPO-CONAN-REV-2016-7.txt (Amendments I-XXVII state ratification dates)
    data/raw/amendments/GPO-CONAN-REV-2016-8.txt (Proposed Amendments not ratified by the States)
    https://www.govinfo.gov/app/details/GPO-CONAN-REV-2016

Writes docs/data/proposed-amendments.js (window.PROPOSED_AMENDMENTS), read by
docs/app-proposed-amendments.js on Annotated Constitution clause panels.
"""
import csv
import datetime
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'amendments')
OUT = os.path.join(ROOT, 'docs', 'data', 'proposed-amendments.js')

STATES = [
    'Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado',
    'Connecticut', 'Delaware', 'Florida', 'Georgia', 'Hawaii', 'Idaho',
    'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana',
    'Maine', 'Maryland', 'Massachusetts', 'Michigan', 'Minnesota',
    'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada',
    'New Hampshire', 'New Jersey', 'New Mexico', 'New York',
    'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon',
    'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota',
    'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia', 'Washington',
    'West Virginia', 'Wisconsin', 'Wyoming',
]
STATE_ALT = '|'.join(sorted((re.escape(s) for s in STATES), key=len, reverse=True))
MON = {
    'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
    'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12,
}
MON_ALT = '|'.join(MON.keys())

# "Vermont, between October 9 and November 9, 1794" / "Louisiana, February 15 or 16, 1865" / "West Virginia, February 1961"
ITEM_RE = re.compile(
    rf'\b({STATE_ALT}),?\s+(?:'
    rf'between\s+(?P<m1>{MON_ALT})\s+(?P<d1>\d{{1,2}})(?:,\s+(?P<y1>\d{{4}}))?\s+and\s+(?:(?P<m2>{MON_ALT})\s+)?(?P<d2>\d{{1,2}}),\s+(?P<y2>\d{{4}})'
    rf'|(?P<m>{MON_ALT})\s+(?P<d>\d{{1,2}})(?:\s+or\s+(?P<dd>\d{{1,2}}))?,\s+(?P<y>\d{{4}})'
    rf'|(?P<mm>{MON_ALT})\s+(?P<yy>\d{{4}}))\b', re.I)
# Misprints in the 2016 edition, corrected from the order of its own lists (North Dakota's month from the House Manual's ratification notes)
MISPRINTS = [
    ('Nebraska, March 14, 193;', 'Nebraska, March 14, 1913;'), ('Tennessee, April 1, 193;', 'Tennessee, April 1, 1913;'),
    ('Nebraska, August 2. 1919', 'Nebraska, August 2, 1919'), ('Georgia, February 17, 1915', 'Georgia, February 17, 1951'),
    ('North Dakota, Mary 25, 1991', 'North Dakota, March 25, 1991'),
]
# Later ratifications the edition gives in a sentence after the list, mostly by year alone
LATER = {
    1: [('Connecticut', '1939'), ('Georgia', '1939'), ('Massachusetts', '1939')],
    12: [('Massachusetts', '1961')],
    14: [('California', '1959'), ('Maryland', '1959')],
    15: [('Oregon', '1959'), ('California', '1962')],
    19: [('Virginia', '1952'), ('Alabama', '1953'), ('Florida', '1969'), ('Georgia', '1970'), ('Louisiana', '1970')],
    27: [('New Jersey', '1992-05-07')],
}
# States each list holds, counted in the source; the build stops when the parser finds a different number
EXPECT = {1: 11, 11: 13, 12: 14, 13: 34, 14: 34, 15: 32, 16: 42, 17: 37, 18: 46, 19: 37, 20: 48, 21: 38, 22: 41, 23: 39,
          24: 38, 25: 47, 26: 42, 27: 34}

ROMAN = [
    (1, 'I'), (2, 'II'), (3, 'III'), (4, 'IV'), (5, 'V'), (6, 'VI'), (7, 'VII'), (8, 'VIII'), (9, 'IX'), (10, 'X'),
    (11, 'XI'), (12, 'XII'), (13, 'XIII'), (14, 'XIV'), (15, 'XV'), (16, 'XVI'), (17, 'XVII'), (18, 'XVIII'), (19, 'XIX'), (20, 'XX'),
    (21, 'XXI'), (22, 'XXII'), (23, 'XXIII'), (24, 'XXIV'), (25, 'XXV'), (26, 'XXVI'), (27, 'XXVII'),
]
ROMAN_MAP = {r: n for n, r in ROMAN}

# Keyword rules: clause id -> (what the proposal's description must say, what rules it out). The page says they are keyword matches.
CLAUSE_RULES = [
    ('free-speech', r'free(?:dom)? of speech|flag desecrat|desecration of the flag|flag burn|campaign (?:financ|spending|contribution|expenditure)|political speech|free expression', None),
    ('establishment', r'pray(?:er|ing)\b|god in the constitution|establishment of religion|sectarian|christian|bible', None),
    ('free-exercise', r'free exercise|religious liberty|religious freedom|freedom of religion|liberty of conscience|voluntary (?:school )?prayer', None),
    ('free-press', r'freedom of the press|liberty of the press', None),
    ('second-amendment', r'keep and bear arms|right to bear arms|firearm|\bguns?\b', None),
    ('fourth-amendment', r'search(?:es)? and seizure|warrants?\b.*search|wiretap', None),
    ('grand-jury', r'grand jur', None),
    ('takings', r'eminent domain|just compensation|private property.*public use', None),
    ('sixth-trial', r'speedy (?:and public )?trial|criminal (?:trials?|prosecutions?|cases).*jur(?:y|ies)|jur(?:y|ies).*criminal', None),
    ('seventh-amendment', r'(?:civil|common[- ]law) (?:suits?|cases|actions?|trials?).*jur(?:y|ies)|jur(?:y|ies).*(?:civil|common[- ]law)', None),
    ('eighth-amendment', r'cruel and unusual|capital punishment|death penalty|excessive bail', None),
    ('tenth-amendment', r'reserved powers|powers (?:not delegated|reserved)|tenth amendment|states\'? rights', None),
    ('eleventh-amendment', r'suits? against (?:a |the )?states?|eleventh amendment', None),
    ('electors-appointment', r'electoral college|presidential electors?|electors? (?:for|of) (?:the )?president|electoral vote|(?:direct|popular) (?:election|vote).*president|president.*(?:direct|popular) (?:election|vote)', None),
    ('executive-vesting', r'term (?:of office )?of (?:the )?president|(?:six|four|five|seven|eight|single)[- ]year.*president|president.*(?:six|five|seven|eight|single)[- ]year|presidential term', r'president pro tem'),
    ('natural-born', r'natural[- ]born|(?:foreign[- ]born|naturalized|non-native).*presiden|presiden.*(?:foreign[- ]born|naturalized)', None),
    ('impeachment-trials', r'impeach', None),
    ('presentment', r'\bveto|approve or disapprove items|disapprove (?:any )?items?', r'legislative veto'),
    ('pardon', r'\bpardon|reprieve', None),
    ('treaty', r'\btreat(?:y|ies)\b|executive agreement', None),
    ('war-powers', r'declar(?:e|ation of|ing) war|war powers|war referendum|referendum on war', None),
    ('taxing-spending', r'balanc(?:ed|ing) (?:the )?(?:federal )?budget|budget.*balanc|expenditures.*exceed|spending limit|limit.*(?:federal )?spending', None),
    ('borrowing', r'(?:national|public|federal) debt|debt limit|borrow', r'fourteenth|confederate|rebel'),
    ('direct-taxes', r'direct tax', None),
    ('commerce', r'interstate commerce|regulate commerce|commerce among|child labor|labor of (?:persons|children|minors)|hours of labor', None),
    ('coinage', r'coin money|coinage|legal tender|paper money|gold standard|\bcurrency\b', r'pledge of allegiance'),
    ('ineligibility-incompatibility', r'members of congress.*(?:appointed|appointment|other office)|(?:holding|accept).*(?:civil )?office.*members? of congress', None),
    ('house-composition', r'(?:term|years?).*representatives|representatives.*(?:terms?\b|years?)|congressional term|terms? of (?:members of )?congress|limit.*terms.*congress', r'apportion|civil office|ineligible to'),
    ('apportionment', r'apportion|ratio of representation|three[- ]fifths|census|redistrict|gerrymander', None),
    ('senate-composition', r'senatorial term|terms? of (?:office of )?senators|limit.*terms.*senat|senators.*terms? of', None),
    ('article-v', r'\barticle v\b|(?:mode|method|manner|procedure) of amend|amend(?:ing|ment of) the constitution|constitutional convention|convention to (?:propose|amend)|(?:ratif\w*|proposal|submission|adoption) (?:of )?(?:proposed )?(?:constitutional )?amendments\b|amendments (?:to be )?ratified', None),
    ('judicial-vesting', r'(?:judges|justices|judiciary|judicial).*(?:term|tenure|retire|elect|age|recall|remov|number)|(?:term|tenure|retire\w*|election|recall|removal|number) of.*(?:judges|justices)|size of the supreme court', None),
    ('thirteenth-amendment', r'(?:abolish\w*|abolition of|prohibit\w*) (?:of )?slavery|involuntary servitude|\bslavery\b|slave trade|thirteenth amendment', r'polygam'),
    ('citizenship-clause', r'birthright|citizenship|citizens? (?:by|at) birth|naturaliz', r'loss of citizenship|title of nobility|section 2|polygam|presiden|vot(?:e|ing)|suffrage|judicial power'),
    ('reduction-representation', r'(?:repeal|second|section 2|section two).*fourteenth|fourteenth.*(?:second section|section 2|section two)', None),
    ('equal-protection', r'equal rights|equal protection|sex discrimination|equality of rights|desegregat|\bbus(?:s)?ing\b|school assignment|affirmative action|assign\w* .*schools? .*race', r'conscience'),
    ('due-process-14', r'human life|unborn|abortion|right to life', None),
    ('fifteenth-amendment', r'(?:suffrage|right to vote|vot(?:e|ing)|franchise).*(?:race|color|colored|negro)|(?:race|color).*(?:suffrage|vote|franchise)|fifteenth amendment|literacy test', None),
    ('sixteenth-amendment', r'income tax|tax(?:es)? on incomes?|sixteenth amendment|taxes on income', None),
    ('seventeenth-amendment', r'(?:direct |popular )?election of (?:united states )?senators|senators.*(?:elected by the people|popular vote|direct vote)|seventeenth amendment', r'election of senators and representatives|elections? of representatives'),
    ('prohibition', r'intoxicating|alcoholic|\bliquors?\b|eighteenth amendment', r'repeal'),
    ('repeal-prohibition', r'repeal.*(?:eighteenth|prohibition)|twenty-first amendment', None),
    ('nineteenth-amendment', r'wom[ae]n\'?s? suffrage|female suffrage|(?:suffrage|vote|franchise).*(?:wom[ae]n|\bsex\b)|(?:wom[ae]n|\bsex\b).*(?:suffrage|vote|franchise)|nineteenth amendment', None),
    ('twentieth-terms', r'lame[- ]duck|inauguration|(?:commencement|beginning) of .*terms?|twentieth amendment', None),
    ('twentieth-assembly', r'(?:meeting|assembling|sessions?) of congress|congress .*(?:shall )?(?:meet|assemble)', None),
    ('twenty-second-amendment', r'president.*(?:two terms|third term|re-?eligib|ineligib|more than)|(?:two terms|third term).*president|limit.*terms?.*president|president.*limit.*terms?|twenty-second amendment', r'pro tem|vote'),
    ('twenty-third-amendment', r'district of columbia.*(?:vot|elector|represent|suffrage)|(?:vot|elector|represent|suffrage).*district of columbia|d\.c\. voting', None),
    ('twenty-fourth-amendment', r'poll tax|twenty-fourth amendment', None),
    ('twenty-fifth-amendment', r'(?:presidential|president).*(?:disability|inability|succession|vacanc)|vice president.*vacanc|(?:disability|inability|succession|vacanc).*president', None),
    ('twenty-sixth-amendment', r'(?:vot|suffrage|franchise).*(?:\beighteen\b|\b18\b|\bnineteen\b|\b19\b|\bage\b)|(?:\beighteen\b|\b18\b|\bage\b).*(?:vot|suffrage)|twenty-sixth amendment', r'basis of representation|inhabitants of any state'),
    ('twenty-seventh-amendment', r'(?:compensation|pay|salar(?:y|ies)).*(?:members of congress|senators|representatives|congress)|congressional (?:pay|salar|compensation)|twenty-seventh amendment', r'judges'),
    ('enclave-clause', r'seat of government|(?:government|legislat\w*|jurisdiction|self-government|home rule).*district of columbia', None),
    ('full-faith-credit', r'\bmarriages?\b|\bdivorces?\b|full faith and credit', None),
    ('privileges-immunities-iv', r'privileges and immunities', None),
]
COMPILED_RULES = [(cid, re.compile(pat, re.I), re.compile(no, re.I) if no else None) for cid, pat, no in CLAUSE_RULES]

# Known unratified amendments passed by Congress (verified against GPO-CONAN-REV-2016-8.txt)
UNRATIFIED = [
    ('1789-09-25', 'Congressional Apportionment Amendment', 'Sent to the states with the Bill of Rights as the first of twelve articles, it set how the House would grow with the population. Ten states ratified it, one short of the number then needed.', ['apportionment']),
    ('1810-05-01', 'Titles of Nobility Amendment', 'Would have ended the citizenship of anyone who accepted a foreign title of nobility, or a foreign gift or office without Congress’s consent.', ['emoluments']),
    ('1861-03-02', 'Corwin Amendment', 'Would have barred any amendment giving Congress power over slavery within a state.', ['article-v', 'thirteenth-amendment']),
    ('1924-06-02', 'Child Labor Amendment', 'Would have given Congress power to limit, regulate and prohibit the labor of persons under 18.', ['commerce']),
    ('1972-03-22', 'Equal Rights Amendment', '“Equality of rights under the law shall not be denied or abridged by the United States or by any State on account of sex.” The deadline for ratification, extended once by Congress, passed on June 30, 1982.', ['equal-protection']),
    ('1978-08-22', 'District of Columbia Voting Rights Amendment', 'Would have treated the District as a state for representation in Congress, presidential elections and amendments. Sixteen states had ratified it when its deadline passed in 1985.', ['enclave-clause', 'twenty-third-amendment']),
]


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def spread(rows, k=6):
    """Up to k samples across the years, one per distinct description."""
    by, seen = [], set()
    for r in sorted(rows, key=lambda r: r[0]):
        key = re.sub(r'\W+', ' ', r[1].lower()).strip()
        if key not in seen and r[0]:
            seen.add(key)
            by.append(r)
    if len(by) > k:
        by = [by[round(i * (len(by) - 1) / (k - 1))] for i in range(k)]
    return by[::-1]


def clean_pdf_text(s):
    s = unicodedata.normalize('NFKC', s)
    s = s.replace('\u00ad', '')
    # De-hyphenate words broken across PDF lines (e.g. "Caro-\nlina" -> "Carolina")
    s = re.sub(r'([A-Za-z])-\s*\n\s*([a-z])', r'\1\2', s)
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'\s\d+ CONSTITUTION OF THE UNITED STATES\b', '', s)      # page header
    for bad, good in MISPRINTS:
        s = s.replace(bad, good)
    return s.strip()


def iso_date(mon_str, day_str, year_str):
    return f'{int(year_str):04d}-{MON[mon_str.lower()]:02d}-{int(day_str):02d}'


def parse_conan_amendments(path):
    raw = open(path, encoding='utf-8').read()
    text = clean_pdf_text(raw)

    # Split footnotes cleanly from the amendment body; all state lists live in footnotes 2..N
    # Find each "ratified the ... Amendment on the following dates:" / "state legislatures ratified" block
    notes_pos = text.find('In Dillon v. Gloss')
    if notes_pos < 0:
        notes_pos = 0
    fn_text = text[notes_pos:]

    # Map footnote blocks by amendment number using the standard CONAN phrasing
    am_info = {}
    # Find proposal and completion dates from amendment headers/footnotes
    header_specs = [
        (1, '1789-09-25', '1791-12-15', r'first ten amendments to the Constitution on the following dates:\s*(.+?)(?=The two amendments that then failed)'),
        (11, '1794-03-04', '1795-02-07', r'ratified the Eleventh Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|AMENDMENT|5 The Twelfth|4 The Twelfth|\d+\s+The Twelfth|$)'),
        (12, '1803-12-09', '1804-06-15', r'ratified the Twelfth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|AMENDMENT|\d+\s+The Thirteenth|$)'),
        (13, '1865-01-31', '1865-12-06', r'ratified the Thirteenth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|\d+\s+The Fourteenth|$)'),
        (14, '1866-06-13', '1868-07-09', r'ratified the Fourteenth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|\d+\s+The Fifteenth|There were also|$)'),
        (15, '1869-02-26', '1870-02-03', r'ratified the Fifteenth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|\d+\s+The Sixteenth|$)'),
        (16, '1909-07-12', '1913-02-03', r'ratified the Sixteenth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|\d+\s+The Seventeenth|$)'),
        (17, '1912-05-13', '1913-04-08', r'ratified the Seventeenth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|\d+\s+The Eighteenth|$)'),
        (18, '1917-12-18', '1919-01-16', r'ratified the Eighteenth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|\d+\s+The Nineteenth|$)'),
        (19, '1919-06-04', '1920-08-18', r'ratified the Nineteenth Amendment on the following dates:\s*(.+?)(?=The amendment was rejected|\d+\s+The Twentieth|$)'),
        (20, '1932-03-02', '1933-01-23', r'ratified the Twentieth Amendment on the following dates:\s*(.+?)(?=\d+\s+The Twenty-first|$)'),
        (21, '1933-02-20', '1933-12-05', r'(?:ratified|approved) the Twenty-first Amendment on the following dates:\s*(.+?)(?=\d+\s+The Twenty-second|conventions in the several States.*|$)'),
        (22, '1947-03-21', '1951-02-27', r'ratified the Twenty-second Amendment on the following dates:\s*(.+?)(?=\d+\s+The Twenty-third|$)'),
        (23, '1960-06-16', '1961-03-29', r'ratified the Twenty-third Amendment on the following dates:\s*(.+?)(?=\d+\s+The Twenty-fourth|$)'),
        (24, '1962-08-27', '1964-01-23', r'ratified the Twenty-fourth Amendment on the following dates:\s*(.+?)(?=\d+\s+The Twenty-fifth|$)'),
        (25, '1965-07-06', '1967-02-10', r'This Amendment was ratified by the following States:\s*(.+?)(?=Publication of the certifying|$)'),
        (26, '1971-03-23', '1971-07-01', r'had ratified this Amendment:\s*(.+?)(?=19 This purported|$)'),
        (27, '1789-09-25', '1992-05-07', r'ratified the proposal on the following dates:\s*(.+?)(?=$)'),
    ]

    for num, prop, rat, pat in header_specs:
        m = re.search(pat, fn_text, re.I | re.S)
        if not m:
            raise SystemExit(f'Amendment {num}: list of ratifications not found')
        seg = m.group(1)
        end = re.search(r'\.\s+(?=[A-Z]|\d+\s+(?:The|This)\b)', seg)      # the list is one sentence
        states, seen = [], set()
        for it in ITEM_RE.finditer(seg[:end.start()] if end else seg):
            g = it.groupdict()
            st = next(x for x in STATES if x.lower() == it.group(1).lower())
            if st in seen:
                continue
            seen.add(st)
            cap = lambda x: (x or '').capitalize()
            if g['m']:
                row = [st, iso_date(g['m'], g['d'], g['y'])]
                if g['dd']:
                    row.append(f"{cap(g['m'])[:3]} {g['d']} or {g['dd']}, {g['y']}")
            elif g['m1']:
                m2 = g['m2'] or g['m1']
                row = [st, iso_date(m2, g['d2'], g['y2']),
                       f"between {cap(g['m1'])[:3]} {g['d1']}{', ' + g['y1'] if g['y1'] else ''} and {cap(m2)[:3]} {g['d2']}, {g['y2']}"]
            else:
                row = [st, f"{g['yy']}-{MON[g['mm'].lower()]:02d}", f"{cap(g['mm'])[:3]} {g['yy']}"]
            states.append(row)
        if len(states) != EXPECT[num]:
            raise SystemExit(f'Amendment {num}: {len(states)} states read, {EXPECT[num]} in the source')
        states.sort(key=lambda r: r[1])
        for st, y in LATER.get(num, []):
            if st in seen:
                raise SystemExit(f'Amendment {num}: {st} is already in the list')
            states.append([st, y] + ([y] if len(y) == 4 else []))
        am_info[str(num)] = {'p': prop, 'r': rat, 's': states}
        if num == 1:      # the Bill of Rights was ratified as one: Amendments 1-10 share its record
            for b in range(2, 11):
                am_info[str(b)] = am_info['1']

    return am_info


def read_csv_lines(path):
    """The file mixes UTF-8 and Windows-1252 lines."""
    for ln in open(path, 'rb').read().split(b'\n'):
        try:
            yield ln.decode('utf-8-sig') + '\n'
        except UnicodeDecodeError:
            yield ln.decode('cp1252', errors='replace') + '\n'


def parse_nara_csv(path, valid_clauses):
    overall_dec = {}
    clause_dec = {}
    clause_samples = {}
    clause_totals = {}
    total = 0
    bad_years = 0

    unknown = [cid for cid, _, _ in COMPILED_RULES if cid not in valid_clauses] + [c for u in UNRATIFIED for c in u[3] if c not in valid_clauses]
    if unknown:
        raise SystemExit(f'Not clause ids in constitution.js: {unknown}')
    if True:
        for row in csv.DictReader(read_csv_lines(path)):
            total += 1
            title = re.sub(r'\s+', ' ', (row.get('title_or_description_from_source') or '').strip())
            title = re.sub(r'\s*Œåäóæ\s*', ' ', title).strip()      # a dash garbled in the source file
            yraw = (row.get('year') or '').strip()
            year = None
            if yraw.isdigit():
                yv = int(yraw)
                if 1787 <= yv <= 2016:
                    year = yv
                elif yv == 19930:
                    year = 1993
                else:
                    bad_years += 1
            if year is not None:
                dec = (year // 10) * 10
                overall_dec[dec] = overall_dec.get(dec, 0) + 1
            res = ''
            ch = (row.get('joint_resolution_chamber') or '').strip()
            rn = (row.get('joint_resolution_number') or '').strip()
            if ch and rn:
                abbr = 'H.J. Res.' if 'House' in ch else ('S.J. Res.' if 'Senate' in ch else ch)
                res = f'{abbr} {rn}'
                cg = (row.get('congress') or '').strip()
                if cg:
                    res += f' ({ordinal(int(cg))} Cong.)' if cg.isdigit() else ''

            if not title:
                continue
            for cid, rx, no in COMPILED_RULES:
                if not rx.search(title) or (no and no.search(title)):
                    continue
                clause_totals[cid] = clause_totals.get(cid, 0) + 1
                if year is not None:
                    dmap = clause_dec.setdefault(cid, {})
                    dmap[dec] = dmap.get(dec, 0) + 1
                short = title if len(title) <= 180 else title[:177].rsplit(' ', 1)[0] + '…'
                clause_samples.setdefault(cid, []).append([year or 0, short, res])

    by_clause = {}
    for cid, cnt in clause_totals.items():
        decs = sorted(clause_dec.get(cid, {}).items())
        samples = spread(clause_samples.get(cid, []))
        by_clause[cid] = {'n': cnt, 'd': decs, 'e': samples}

    return {
        'total': total,
        'badYears': bad_years,
        'dec': sorted(overall_dec.items()),
        'c': by_clause,
    }


def main():
    K = json.loads(
        re.search(
            r'window\.\w+\s*=\s*(\{.*\});?\s*$',
            open(os.path.join(ROOT, 'docs', 'data', 'constitution.js'), encoding='utf-8').read(),
            re.S,
        ).group(1)
    )
    valid_clauses = {c['id'] for c in K['clauses']}

    am_info = parse_conan_amendments(os.path.join(RAW, 'GPO-CONAN-REV-2016-7.txt'))
    nara = parse_nara_csv(os.path.join(RAW, 'nara_amendments.csv'), valid_clauses)

    # Sanity report
    print('=== CONAN RATIFICATION RECORD ===')
    for k in sorted(am_info.keys(), key=int):
        v = am_info[k]
        if int(k) in (1, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27):
            print(f"  Am {int(k):2d}: proposed {v['p']}, ratified {v['r']}, {len(v['s'])} states parsed")

    print(f"\n=== NARA PROPOSALS ===")
    print(f"  Total rows: {nara['total']} (bad years skipped: {nara['badYears']})")
    print(f"  Clauses matched: {len(nara['c'])}")
    top = sorted(nara['c'].items(), key=lambda kv: -kv[1]['n'])[:10]
    for cid, info in top:
        print(f"    {cid:28s}: {info['n']:4d}")

    out = {
        'v': 1,
        'built': datetime.date.today().isoformat(),
        'src': {
            'nara': 'https://www.archives.gov/open/dataset-amendments.html',
            'conan': 'https://www.govinfo.gov/app/details/GPO-CONAN-REV-2016',
        },
        'total': nara['total'],
        'dec': nara['dec'],
        'am': am_info,
        'unrat': UNRATIFIED,
        'c': nara['c'],
    }
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.PROPOSED_AMENDMENTS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(f'\nwrote {os.path.relpath(OUT, ROOT)} ({os.path.getsize(OUT) // 1024} KB)')


if __name__ == '__main__':
    main()
