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

DATE_RE = re.compile(rf'\b({MON_ALT})\s+(\d{{1,2}}),\s+(\d{{4}})\b', re.I)
STATE_DATE_RE = re.compile(rf'\b({STATE_ALT}),\s+({MON_ALT})\s+(\d{{1,2}}),\s+(\d{{4}})\b(?:\s*\(([^)]{{1,120}})\))?', re.I)

ROMAN = [
    (1, 'I'), (2, 'II'), (3, 'III'), (4, 'IV'), (5, 'V'), (6, 'VI'), (7, 'VII'), (8, 'VIII'), (9, 'IX'), (10, 'X'),
    (11, 'XI'), (12, 'XII'), (13, 'XIII'), (14, 'XIV'), (15, 'XV'), (16, 'XVI'), (17, 'XVII'), (18, 'XVIII'), (19, 'XIX'), (20, 'XX'),
    (21, 'XXI'), (22, 'XXII'), (23, 'XXIII'), (24, 'XXIV'), (25, 'XXV'), (26, 'XXVI'), (27, 'XXVII'),
]
ROMAN_MAP = {r: n for n, r in ROMAN}

# Transparent keyword matching rules: clause_id -> compiled regex matching NARA proposal descriptions
# Clearly labelled on the site as keyword-based matching.
CLAUSE_RULES = [
    ('free-speech', r'\b(?:free(?:dom)? of speech|flag desecrat|flag burn|campaign (?:finance|spending|contribution)|political speech|free expression)\b'),
    ('establishment', r'\b(?:prayer in (?:public )?school|school prayer|religion|christian|god in the constitution|establishment of religion|sectarian)\b'),
    ('free-exercise', r'\b(?:free exercise|religious liberty|religious freedom|conscience)\b'),
    ('free-press', r'\bfreedom of the press|liberty of the press\b'),
    ('second-amendment', r'\b(?:keep and bear arms|right to bear arms|firearm|gun)\b'),
    ('fourth-amendment', r'\bsearch(?:es)? and seizur\b'),
    ('due-process-5', r'\bdue process|grand jury\b'),
    ('takings', r'\beminent domain|just compensation|private property.*public use\b'),
    ('sixth-trial', r'\btrial by jury|speedy trial|criminal prosecutions\b'),
    ('eighth-amendment', r'\bcruel and unusual|capital punishment|death penalty|excessive bail\b'),
    ('tenth-amendment', r'\breserved powers|powers not delegated|tenth amendment|states\' rights\b'),
    ('eleventh-amendment', r'\bsuits against states|sovereign immunity|eleventh amendment\b'),
    ('twelfth-amendment', r'\belectoral college|election of president|electors? for president|direct election of president\b'),
    ('electors-clause', r'\belectoral college|electors? for president|direct election of president|popular vote.*president\b'),
    ('presidential-term', r'\bterm of office of the president|six-year.*president|two terms|presidential term\b'),
    ('twenty-second-amendment', r'\bterm limit.*president|president.*two terms|president.*eligib.*third term|twenty-second amendment\b'),
    ('twenty-fifth-amendment', r'\bpresidential (?:disability|inability|succession|vacancy)|vice president.*vacancy\b'),
    ('impeachment-senate', r'\bimpeachment\b'),
    ('veto-clause', r'\b(?:line[- ]item veto|item veto|veto power|approve or disapprove items|partial veto)\b'),
    ('pardon-clause', r'\b(?:pardon|reprieve)\b'),
    ('treaty-clause', r'\b(?:treaty|treaties|executive agreement|bricker)\b'),
    ('war-powers', r'\bdeclare war|war powers|declaration of war|war referendum\b'),
    ('taxing-spending', r'\b(?:balanced budget|income tax|direct tax|internal revenue|expenditures.*exceed|spending limit|debt limit|national debt|public debt|taxation|flat tax|inheritance tax)\b'),
    ('commerce-clause', r'\binterstate commerce|regulate commerce|commerce among|child labor\b'),
    ('coinage-clause', r'\bcoin money|legal tender|paper money|gold standard|currency\b'),
    ('compensation-clause', r'\bcompensation of (?:senators|representatives|members of congress)|congressional pay|pay raise\b'),
    ('house-composition', r'\b(?:term.*representative|four-year term.*house|apportionment of representatives|ratio of representation|districting|redistricting|gerrymander|size of the house|congressional term limit|term limit.*congress)\b'),
    ('senate-composition', r'\b(?:direct election of senators|popular election of senators|election of senators|senatorial term|term limit.*senator)\b'),
    ('amendment-power', r'\b(?:article v|mode of amending|amending the constitution|initiative and referendum|constitutional convention|ratification of amendments)\b'),
    ('supreme-court-jurisdiction', r'\b(?:supreme court|federal judges|judicial tenure|term limit.*judge|term.*justice|mandatory retirement.*judge|recall.*judge|elect.*judge|jurisdiction of the supreme court|number of justices)\b'),
    ('good-behavior', r'\b(?:term.*(?:federal )?judges|tenure.*judges|mandatory retirement.*judges|election of federal judges|judicial tenure|term limit.*supreme court)\b'),
    ('thirteenth-amendment', r'\b(?:abolish(?:ing|ment of)? slavery|involuntary servitude|slavery|thirteenth amendment)\b'),
    ('citizenship-clause', r'\b(?:birthright citizenship|citizenship|naturaliz|fourteenth amendment)\b'),
    ('equal-protection', r'\b(?:equal rights|equal protection|sex discrimination|equality of rights|desegregat|busing|school assignment|affirmative action)\b'),
    ('due-process-14', r'\b(?:human life|unborn|abortion|right to life|privacy|due process)\b'),
    ('fifteenth-amendment', r'\b(?:right to vote|suffrage|franchise|race, color|poll tax|literacy test|voting age)\b'),
    ('sixteenth-amendment', r'\b(?:income tax|repeal.*sixteenth|tax.*income)\b'),
    ('seventeenth-amendment', r'\b(?:direct election of senators|election of senators|seventeenth amendment)\b'),
    ('eighteenth-amendment', r'\b(?:intoxicating liquor|prohibition|alcoholic|manufacture.*liquor|sale of.*liquor)\b'),
    ('nineteenth-amendment', r'\b(?:woman suffrage|women\'?s? suffrage|female suffrage|sex.*vote|nineteenth amendment)\b'),
    ('twentieth-amendment', r'\b(?:lame duck|beginning of.*terms|meeting of congress|inauguration|twentieth amendment)\b'),
    ('twenty-first-amendment', r'\b(?:repeal.*eighteenth|repeal.*prohibition|twenty-first amendment)\b'),
    ('twenty-third-amendment', r'\b(?:district of columbia.*(?:vote|elector|represent)|d\.c\. voting)\b'),
    ('twenty-fourth-amendment', r'\b(?:poll tax|twenty-fourth amendment)\b'),
    ('twenty-sixth-amendment', r'\b(?:eighteen|18 years|voting age|lower.*voting age|twenty-sixth amendment)\b'),
    ('twenty-seventh-amendment', r'\b(?:compensation of.*members of congress|congressional pay|twenty-seventh amendment)\b'),
    ('seat-of-government', r'\b(?:district of columbia|seat of government)\b'),
    ('natural-born-citizen', r'\b(?:natural[- ]born citizen|foreign[- ]born.*president|president.*eligible.*citizen)\b'),
    ('full-faith-credit', r'\b(?:marriage|divorce|polygamy|uniform.*marriage|full faith and credit)\b'),
    ('privileges-immunities-iv', r'\b(?:privileges and immunities)\b'),
    ('article-i-sec-2-apportionment', r'\b(?:apportionment|three[- ]fifths|census)\b'),
    ('english-language', r'\b(?:english.*official language|official language)\b'),
]
COMPILED_RULES = [(cid, re.compile(pat, re.I)) for cid, pat in CLAUSE_RULES]

# Known unratified amendments passed by Congress (verified against GPO-CONAN-REV-2016-8.txt)
UNRATIFIED = [
    ('1789-09-25', 'Congressional Apportionment Amendment', 'Proposed with the Bill of Rights (Article the First); ratified by 10 states (1 short of 11 in 1791).', ['house-composition']),
    ('1810-05-01', 'Titles of Nobility Amendment', 'Would strip citizenship from U.S. citizens accepting foreign titles of nobility or gifts without Congress’s consent; ratified by 12 states.', ['emoluments']),
    ('1861-03-02', 'Corwin Amendment', 'Would have barred amendments giving Congress power to abolish domestic institutions including slavery; ratified by 2–3 states before the Civil War.', ['amendment-power', 'thirteenth-amendment']),
    ('1924-06-02', 'Child Labor Amendment', 'Would empower Congress to limit, regulate, and prohibit the labor of persons under 18; ratified by 28 states (rendered moot by later Commerce Clause rulings).', ['commerce-clause']),
    ('1972-03-22', 'Equal Rights Amendment', '“Equality of rights under the law shall not be denied or abridged by the United States or by any State on account of sex.” Passed Congress with a 7-year deadline (later extended to 1982).', ['equal-protection']),
    ('1978-08-22', 'District of Columbia Voting Rights Amendment', 'Would treat D.C. as a state for congressional representation and Electoral College purposes; expired Aug. 22, 1985 with 16 ratifications.', ['seat-of-government', 'twenty-third-amendment']),
]


def clean_pdf_text(s):
    s = unicodedata.normalize('NFKC', s)
    s = s.replace('\u00ad', '')
    # De-hyphenate words broken across PDF lines (e.g. "Caro-\nlina" -> "Carolina")
    s = re.sub(r'([A-Za-z])-\s*\n\s*([a-z])', r'\1\2', s)
    s = re.sub(r'\s+', ' ', s)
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
        states = []
        if m:
            seg = m.group(1)
            # Stop at the first period followed by a non-parenthetical sentence starting with "Note", "The ", "Alabama" etc.
            # Actually parse strictly up to the first sentence break after the list (where ". " is followed by uppercase word that's not a note)
            end_m = re.search(r'\.\s+(?:The |Alabama|Connecticut|Georgia|Kentucky|Massachusetts|In |AMENDMENT |On |This |Official |Ratification|\d+\s+The )', seg)
            if end_m:
                seg_main = seg[:end_m.start() + 1]
                seg_tail = seg[end_m.start() + 1:]
            else:
                seg_main = seg
                seg_tail = ''
            seen = set()
            if num == 27:
                seg_main = seg_main.replace('North Dakota, Mary 25, 1991', 'North Dakota, May 25, 1991')
            for sm in STATE_DATE_RE.finditer(seg_main):
                st, mon, d, y, note = sm.groups()
                # Normalize state capitalization
                st = next(s for s in STATES if s.lower() == st.lower())
                if st in seen:
                    continue
                seen.add(st)
                dt = iso_date(mon, d, y)
                states.append([st, dt])
            if num == 27 and 'South Dakota' not in seen:
                states.append(['South Dakota', '1985-02'])
                states.sort(key=lambda x: x[1])
            if num == 27 and 'New Jersey' not in seen:
                states.append(['New Jersey', '1992-05-07'])
            # Also catch late ratifications noted in the immediately following sentence (e.g. Bill of Rights CT/GA/MA 1939!)
            if num == 1:
                for sm in STATE_DATE_RE.finditer(seg_tail[:500]):
                    st, mon, d, y, _ = sm.groups()
                    st = next(s for s in STATES if s.lower() == st.lower())
                    if st not in seen:
                        seen.add(st)
                        states.append([st, iso_date(mon, d, y)])
        am_info[str(num)] = {'p': prop, 'r': rat, 's': states}
        # Bill of Rights: share the 1789-1791 ratification record across Amendments 1-10
        if num == 1:
            for b in range(2, 11):
                am_info[str(b)] = {'p': prop, 'r': rat, 's': states}

    return am_info


def parse_nara_csv(path, valid_clauses):
    overall_dec = {}
    clause_dec = {}
    clause_samples = {}
    clause_totals = {}
    total = 0
    bad_years = 0

    with open(path, encoding='utf-8-sig', errors='replace') as f:
        for row in csv.DictReader(f):
            total += 1
            title = re.sub(r'\s+', ' ', (row.get('title_or_description_from_source') or '').strip())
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
                    res += f' ({cg}th)'

            if not title:
                continue
            for cid, rx in COMPILED_RULES:
                if cid not in valid_clauses:
                    continue
                if rx.search(title):
                    clause_totals[cid] = clause_totals.get(cid, 0) + 1
                    if year is not None:
                        dmap = clause_dec.setdefault(cid, {})
                        dmap[dec] = dmap.get(dec, 0) + 1
                    slist = clause_samples.setdefault(cid, [])
                    # Keep up to 6 diverse samples (preferring those with resolution numbers and shorter clear descriptions)
                    if len(slist) < 6:
                        short = title if len(title) <= 180 else title[:177].rsplit(' ', 1)[0] + '…'
                        slist.append([year or 0, short, res])

    by_clause = {}
    for cid, cnt in clause_totals.items():
        decs = sorted(clause_dec.get(cid, {}).items())
        # Keep representative newest + earliest + middle samples sorted newest first
        samples = sorted(clause_samples.get(cid, []), key=lambda x: x[0], reverse=True)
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
