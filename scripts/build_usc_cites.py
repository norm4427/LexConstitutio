"""Citing references for the U.S. Code (PLANS/statutes.md, phase 2): every Supreme Court and circuit decision on the site that
cites a Code section or a federal court rule, with mention counts, the subsections cited and the citing sentence.

  python scripts/build_usc_cites.py              scan the opinions and write everything below
  python scripts/build_usc_cites.py --sample 50  also print 50 random citing references for a hand check
  python scripts/build_usc_cites.py --upload     gzip data/raw/uscode/{cites,bycase} to r2:statutes/usc/ (r2_statutes_sync.py)

Opinion text: Supreme Court opinions from the opinion mirror shards (data/raw/op_r2, CAP and supremecourt.gov) and the
Caselaw Access Project text cache for cases not mirrored; circuit opinions from the CourtListener bulk filter
(data/raw/circuits/op), only decisions in the site's circuit index. All public domain.

What counts as a citation (no guessing at titles):
  "42 U.S.C. § 1983(a)", "42 U. S. C. §1983", "42 U.S.C.A. § 1983", "42 U.S.C. 1983", "42 U.S.C. §§ 1981, 1983",
  "section 1983 of title 42"; "Fed. R. Civ. P. 12(b)(6)" (also Crim., Evid., App.).
  A bare "§ 1983" / "section 1983" / "Rule 12(b)" counts only when the same opinion cites that number in full, and only one
  title (or rule set) has that number among its full cites. The section must exist in the Code (outline files).
  Opinions decided before a title was renumbered by its positive-law enactment are skipped for that title (TITLE_FROM),
  since they cite the old numbering.

Outputs
  docs/data/usc/cc.js                     window.USC_CC = {"42/1983": [Supreme Court cases, circuit decisions]}
  data/raw/uscode/cites/<t>/<key>.js      window.USC_C["42/1983"] = {rows, sn, chunks}; rows sorted by mentions then date:
                                          [court, id, date, name, cite, mentions, [subsections], opinion bits, constitutional]
                                          opinion bits: 1 majority/lead, 2 concurrence, 4 dissent; sn: the citing sentence for
                                          the first 400 rows; the rest in <key>.<n>.js chunks (window.USC_CS["42/1983/1"])
  data/raw/uscode/bycase/<group>.js       window.USC_BC[group] = {case id: [["42/1983", mentions], ...]}; groups:
                                          "sc-<year folder>" for the Supreme Court, "<court>-<year>" for circuits
"""
import collections, glob, gzip, html, json, os, random, re, subprocess, sys
from multiprocessing import Pool
from functools import cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
RAW = 'data/raw/uscode'
OUTD = 'docs/data/usc'
CHUNK = 400
ADD = set(sys.argv[sys.argv.index('--add-states') + 1].split(',')) if '--add-states' in sys.argv else set()
# A two-letter entry adds a whole state (statutes and constitution); an entry like 'vacons' adds only that title, so states
# whose statute citations come from the full build (va, ia, ...) can get constitution citations without losing them.


def in_add(title):
    return title[:2] in ADD or title in ADD
RCLONE = os.path.join(os.path.dirname(ROOT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')

# first year whose opinions use a title's current numbering (positive-law enactment or wholesale renumbering)
TITLE_FROM = {'3': 1949, '4': 1948, '5': 1967, '8': 1953, '9': 1948, '10': 1957, '11': 1979, '13': 1955, '14': 1950, '17': 1978,
              '18': 1949, '23': 1959, '26': 1955, '28': 1949, '31': 1983, '32': 1957, '35': 1953, '36': 1999, '37': 1963,
              '38': 1992, '39': 1971, '40': 2003, '41': 2012, '44': 1969, '46': 2007, '49': 1995, '51': 2011, '52': 2015,
              '54': 2015, '28a': 1938, '18a': 1946}
RULE_SET = {'Civ': ('28a', 'Civil'), 'Crim': ('18a', 'Crim'), 'Evid': ('28a', 'Evid'), 'App': ('28a', 'App')}

SEC = r'(\d+[a-zA-Z]*(?:[-–‑]\d+[a-zA-Z]*)*)'
SUBS = r'((?:\s?\([0-9A-Za-z]{1,6}\))*)'
FULL = re.compile(r'\b(\d{1,2})\s+U\.\s?S\.\s?C\.(?:\s?A\.)?\s*(?:(?:§§?|[Ss]ec(?:tions?|s?\.)?)\s*)?' + SEC + SUBS)
LIST_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*&|,?\s*or)\s*(?:§\s*)?' + SEC + SUBS)
OF_TITLE = re.compile(r'\b[Ss]ections?\s+' + SEC + SUBS + r'\s+of\s+[Tt]itle\s+(\d{1,2})\b')
SHORT = re.compile(r'(?:§§?\s*|\b[Ss]ection\s+)' + SEC + SUBS + r'(?![\w(]|\s*of\s+[Tt]itle)')
RULE_FULL = re.compile(r'\bFed(?:eral|\.)\s?R(?:ules?|\.)\s?(?:of\s+)?(Civ|Crim|Evid|App)(?:il|inal|ence|ellate)?\.?\s?(?:P(?:roc(?:edure)?)?\.?)?\s*(\d+(?:\.\d+)?)' + SUBS)
DC_FULL = re.compile(r'\bD\.\s?C\.\s?(?:Official\s)?Code(?:\s?Ann\.)?(?:\s?\(\d{4}\))?\s*§§?\s*(\d{1,2}[A-Z]?)-(\d+(?:\.\d+)*[a-z]?)' + SUBS)
DC_SHORT = re.compile(r'§§?\s*(\d{1,2}[A-Z]?)-(\d+(?:\.\d+)*[a-z]?)' + SUBS)
VA_FULL = re.compile(r'(?<!W\.\s)(?<!W\.)(?<!West\s)\b(?:Va\.\s?Code(?:\s?Ann(?:otated)?\.?)?|Virginia\s+Code(?:\s+Annotated)?|Code\s+of\s+Virginia)'
                     r'(?:,?\s?\((?:Repl\.\s?Vol\.\s?)?\d{4}(?:\s?(?:&|and)\s?(?:Cum\.\s?)?Supp\.(?:\s?\d{4})?)?\))?,?\s*§§?\s*'
                     r'(\d{1,2}(?:\.\d{1,2}[A-Z]?)?)-(\d+(?:\.\d+)*(?::\d+)?)(?![\w-])' + SUBS)
VA_SHORT = re.compile(r'§§?\s*(\d{1,2}(?:\.\d{1,2}[A-Z]?)?)-(\d+(?:\.\d+)*(?::\d+)?)(?![\w-])' + SUBS)
# state codes (build_state_codes.py): (prefix, full cite, short cite, first opinion year). D.C.: from 2002, after the
# 2001 recodification renumbered the Code. Virginia: from 1950, the Code of 1950 (later titles took new numbers, 18.1 -> 18.2).
STATE_CITES = [('dc', DC_FULL, DC_SHORT, 2002), ('va', VA_FULL, VA_SHORT, 1950)]
# California codes: "Cal. Penal Code § 187", "California Code of Civil Procedure section 425.16", "Cal. Gov't Code § 12940(h)".
# Only from 1995 on (after the 1994 Family Code moved the old Civil Code family sections), and never before the year a
# section was added when its history says so (data/raw/statecodes/ca-added.json): renumbered codes reuse numbers.
_AND = r'\s?(?:&|and)\s?'
CA_CODES = {
    'BPC': r'Bus(?:iness|\.)' + _AND + r'Prof(?:essions|\.)\s?Code', 'CCP': r'(?:Civ(?:il|\.)\s?Proc(?:edure|\.)\s?Code|Code\s(?:of\s)?Civ(?:il|\.)\s?Proc(?:edure|\.)?)',
    'CIV': r'Civ(?:il|\.)\s?Code', 'COM': r'Com(?:mercial|\.)\s?Code', 'CORP': r'Corp(?:orations?|s?\.)\s?Code', 'EDC': r'Educ(?:ation|\.)\s?Code',
    'ELEC': r'Elec(?:tions?|\.)\s?Code', 'EVID': r'Evid(?:ence|\.)\s?Code', 'FAM': r'Fam(?:ily|\.)\s?Code', 'FIN': r'Fin(?:ancial|\.)\s?Code',
    'FGC': r'Fish' + _AND + r'Game\s?Code', 'FAC': r'Food' + _AND + r'Agric(?:ultural?|\.)\s?Code', 'GOV': r'Gov(?:ernment|[\'’]t|t\.|\.)\s?Code',
    'HNC': r'Harb(?:ors|\.)' + _AND + r'Nav(?:igation|\.)\s?Code', 'HSC': r'Health' + _AND + r'Saf(?:ety|\.)\s?Code', 'INS': r'Ins(?:urance|\.)\s?Code',
    'LAB': r'Lab(?:or|\.)\s?Code', 'MVC': r'Mil(?:itary|\.)' + _AND + r'Vet(?:erans|\.)\s?Code', 'PEN': r'Pen(?:al|\.)\s?Code',
    'PROB': r'Prob(?:ate|\.)\s?Code', 'PCC': r'Pub(?:lic|\.)\s?Cont(?:ract|\.)\s?Code', 'PRC': r'Pub(?:lic|\.)\s?Res(?:ources|\.)\s?Code',
    'PUC': r'Pub(?:lic|\.)\s?Util(?:ities|\.)\s?Code', 'RTC': r'Rev(?:enue|\.)' + _AND + r'Tax(?:ation|\.)\s?Code',
    'SHC': r'S(?:treets|ts\.)' + _AND + r'High(?:ways|\.)\s?Code', 'UIC': r'Unemp(?:loyment|\.)\s?Ins(?:urance|\.)\s?Code',
    'VEH': r'Veh(?:icle|\.)\s?Code', 'WAT': r'Water\s?Code', 'WIC': r'Welf(?:are|\.)' + _AND + r'Inst(?:itutions|\.)\s?Code'}
CA_FULL = re.compile(r'\bCal(?:ifornia|\.)\s?(?:' + '|'.join(f'(?P<{c}>{p})' for c, p in CA_CODES.items()) + r')'
                     r'(?:\s?Ann\.)?(?:\s?\((?:West|Deering)[^)]{0,30}\))?,?\s*(?:§§?|[Ss]ec(?:tions?|s?\.))\s*'
                     r'(?P<num>\d+(?:\.\d+)*[a-z]?)(?![\w-]|\.\d)' + r'(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
CA_SHORT = re.compile(r'(?:§§?\s*|\b[Ss]ection\s+)(\d+(?:\.\d+)*[a-z]?)(?![\w-]|\.\d)' + SUBS)
CA_CONST = re.compile(r'\bCal(?:ifornia|\.)\s?Const(?:itution|\.)?,?\s+[Aa]rt(?:icle|\.)?\s+([IVXL]+(?:\s?[A-D])?)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(\d+(?:\.\d+)?[a-z]?)(?![\w-])' + SUBS)
# Michigan Compiled Laws: "Mich. Comp. Laws § 750.316", "MCL 750.316", "M.C.L.A. § 600.2912a"; the 1970 compilation
# numbering, so opinions from 1970 on. Constitution of 1963: "Mich. Const. art. 1, § 11" (Arabic or Roman article).
MI_FULL = re.compile(r'(?<![\w.])(?:Mich(?:igan|\.)?\s?Comp(?:iled|\.)?\s?Laws(?:\s?Ann(?:otated|\.)?)?(?:\s?\([^)]{0,25}\))?|M\.?\s?C\.?\s?L\.?(?:\s?A\.?)?)'
                     r',?\s*(?:§§?|[Ss]ec(?:tions?|\.)?)?\s*(\d{1,3})\.(\d{1,4}[a-z]{0,2})(?![\w-]|\.\d)' + SUBS)
MI_SHORT = re.compile(r'(?:§§?\s*|\b[Ss]ection\s+)(\d{1,3})\.(\d{1,4}[a-z]{0,2})(?![\w-]|\.\d)' + SUBS)
MI_CONST = re.compile(r'\bMich(?:igan|\.)?\s?Const(?:itution|\.)?(?:\s?(?:of\s)?1963)?,?\s+[Aa]rt(?:icle|\.)?\s+([IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)(?![\w-])' + SUBS)
_ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV']
# Iowa Code: "Iowa Code § 614.1(4)", "Iowa Code Ann. § 709.4", "I.C.A. § 232.2"; chapters map to the site's title keys
# (data/raw/statecodes/ia-chapters.json). Opinions from 1970 on.
IA_FULL = re.compile(r'(?<![\w.])(?:Iowa\s+Code(?:\s+Ann(?:otated|\.)?)?(?:\s?\(\d{4}\))?|I\.\s?C\.\s?A\.)\s*,?\s*(?:§§?|[Ss]ec(?:tions?|\.)?)\s*(\d{1,3}[A-Z]{0,2})\.(\d{1,4}[A-Z]{0,2})(?![\w-]|\.\d)' + SUBS)
IA_SHORT = re.compile(r'(?:§§?\s*|\b[Ss]ection\s+)(\d{1,3}[A-Z]{0,2})\.(\d{1,4}[A-Z]{0,2})(?![\w-]|\.\d)' + SUBS)
try:
    IA_CH2T = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'raw', 'statecodes', 'ia-chapters.json'), encoding='utf-8'))
except OSError:
    IA_CH2T = {}
# Utah Code: "Utah Code Ann. § 76-5-203(1)", "Utah Code § 78B-2-307", "U.C.A. § 63G-2-201"; title = the part before the
# first hyphen. Opinions from 1990 on (older cites use titles since split, such as 63 and 78). Constitution of Utah: any year.
UT_FULL = re.compile(r'(?<![\w.])(?:Utah\s+Code(?:\s+Ann(?:otated|\.)?)?(?:\s?\(\d{4}[^)]{0,20}\))?|U\.\s?C\.\s?A\.(?:\s?\(?1953\)?)?)\s*,?\s*(?:§§?|[Ss]ec(?:tions?|\.)?)\s*(\d{1,2}[A-Z]?)-(\d{1,3}[a-z]?)-(\d{1,4}(?:\.\d{1,2})?)(?![\w-]|\.\d)' + SUBS)
UT_SHORT = re.compile(r'(?:§§?\s*|\b[Ss]ection\s+)(\d{1,2}[A-Z]?)-(\d{1,3}[a-z]?)-(\d{1,4}(?:\.\d{1,2})?)(?![\w-]|\.\d)' + SUBS)
UT_CONST = re.compile(r'\bUtah\s+Const(?:itution|\.)?,?\s+[Aa]rt(?:icle|\.)?\s+([IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)(?![\w-])' + SUBS)
# Revised Code of Washington: "RCW 9A.36.011(1)(a)", "RCWA 9A.36.011", "Wash. Rev. Code § 9A.36.011", "Wash. Rev. Code Ann. § 9.94A.510",
# "Revised Code of Washington 26.09.002"; title = the part before the first dot ("wa9a"). "RCW" itself is a full cite; a bare
# "§ 9A.36.011" or "9A.36.011" counts only when the same opinion cited that section in full. Opinions from 1990 on (the RCW dates from
# 1950-51 and is renumbered now and then). Washington Constitution: "Wash. Const. art. I, § 7" (Roman or Arabic article), any year.
WA_CITE = r'(\d{1,2}[A-Z]?)\.(\d{1,3}[A-Z]?)\.(\d{1,4}[A-Z]?)'
WA_FULL = re.compile(r'(?<![\w.])(?:RCWA?|Wash(?:ington|\.)?\s?Rev(?:ised|\.)?\s?Code(?:\s?Ann(?:otated|\.)?)?|Revised\s+Code\s+of\s+Washington)\s*,?\s*(?:§§?|[Ss]ec(?:tions?|\.)?)?\s*' + WA_CITE + r'(?![\w–-]|\.\d)' + SUBS)
WA_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ection\s+)?' + WA_CITE + r'(?![\w–-]|\.\d)' + SUBS)
WA_CONST = re.compile(r'\bWash(?:ington|\.)?\s?Const(?:itution|\.)?,?\s+[Aa]rt(?:icle|\.)?\s+([IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)(?![\w–-])' + SUBS)
WA_ROM = _ROM + ['XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX', 'XXXI', 'XXXII']
# Oregon Revised Statutes: "ORS 163.115(1)(a)", "Or. Rev. Stat. § 163.115", "Or. Rev. Stat. Ann.", "Oregon Revised Statutes 163.115"; chapter = the part
# before the dot, mapped to the site's title keys (data/raw/statecodes/or-chapters.json). A bare "§ 163.115" counts only when the same
# opinion cited that section in full. Opinions from 1990 on (the ORS is renumbered at each edition). Oregon Constitution: "Or. Const.,
# art. I, § 9", "Or. Const. art. XI-A, § 1", "Or. Const. art. VII (Amended), § 1" and "Article I, section 9, of the Oregon Constitution", any year.
OR_CITE = r'(\d{1,3}[A-Z]?)\.(\d{3,4}[A-Z]?)'
OR_FULL = re.compile(r'(?<![\w.])(?:ORS|Or(?:egon|e?\.)?\s?Rev(?:ised|\.)?\s?Stat(?:utes|\.)?(?:\s?Ann(?:otated|\.)?)?)\s*,?\s*(?:§§?|[Ss]ec(?:tions?|\.)?)?\s*' + OR_CITE + r'(?![\w–-]|\.\d)' + SUBS)
OR_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ection\s+)' + OR_CITE + r'(?![\w–-]|\.\d)' + SUBS)
_ORART = r'(?P<rom>[IVXL]+)(?:-(?P<let>[A-Q])(?:\((?P<dig>\d)\))?)?(?:\s?\((?P<ver>Amended|Original)\))?'
OR_CONST = re.compile(r'(?<![\w.])Or(?:egon|e?\.)?\s?Const(?:itution|\.)?(?:\s?of\s?1857)?,?\s*[Aa]rt(?:icle|\.)?\s+' + _ORART + r'\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[a-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
OR_CONST2 = re.compile(r'\b[Aa]rt(?:icle|\.)\s+' + _ORART + r'\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[a-z]?)(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*of\s+the\s+Oregon\s+Const(?:itution|\.)')
try:
    OR_CH2T = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'raw', 'statecodes', 'or-chapters.json'), encoding='utf-8'))
except OSError:
    OR_CH2T = {}
# Florida Statutes: "Fla. Stat. § 775.082(3)(b)", "Fla. Stat. Ann. § 768.28", "§ 775.082, Fla. Stat. (2019)", "section 775.082(1), Florida
# Statutes", "§§ 775.082, 775.083, and 775.084, Fla. Stat."; chapter = the part before the dot, mapped to the site's title keys
# (data/raw/statecodes/fl-chapters.json). A bare "§ 775.082" counts only when the same opinion cited that section in full.
# Opinions from 1990 on (sections are renumbered and reused). Florida Constitution (the 1968 revision): "Art. I, § 9, Fla. Const.",
# "Fla. Const. art. I, § 9", "Article I, section 9 of the Florida Constitution", "section 9, article I, Florida Constitution", from
# 1969 on and never when the cite names the 1885 Constitution.
FL_NUM = r'(\d{1,4})\.(\d{2,6})'
_FLS = r'(?:Fl(?:orida|a.?)\s?Stat(?:utes|\.)(?:\s?Ann(?:otated|\.)?)?|F\.\s?S\.\s?A\.)'
FL_FULL = re.compile(r'(?<![\w.])' + _FLS + r'\s*(?:\((?:\d{4}|Supp\.[^)]{0,12})\))?,?\s*(?:§§?|[Ss]ec(?:tions?|\.)?)\s*' + FL_NUM + r'(?![\w–-]|\.\d)' + SUBS)
FL_TAIL = r'(?:\s?\d{1,2}\.(?:[a-z]\.)?)?'     # "(3)(b)1.a." after the lettered subsections
FL_POST = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)(?P<run>' + FL_NUM + r'(?![\w–-]|\.\d)' + SUBS + FL_TAIL + r'(?:\.?\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:§\s*)?' + FL_NUM + r'(?![\w–-]|\.\d)' + SUBS + FL_TAIL + r')*)\.?,?\s*(?:\((?:\d{4}|West[^)]{0,12})\)\s*,?\s*)?(?:of\s+the\s+)?(?:Fl(?:orida|a.?)\s?Stat(?:utes|\.)(?:\s?Ann(?:otated|\.)?)?|F\.\s?S\.\s?A?\.?|Florida\s+Statutes)')
FL_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:§\s*)?' + FL_NUM + r'(?![\w–-]|\.\d)' + SUBS + FL_TAIL)
FL_RUNNUM = re.compile(FL_NUM + r'(?![\w–-]|\.\d)' + SUBS)
FL_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + FL_NUM + r'(?![\w–-]|\.\d)' + SUBS)
_FLCON = r'Fl(?:orida|a.?)\s?Const(?:itution|\.)?'
FL_CONST = re.compile(r'(?<![\w.])' + _FLCON + r'(?:\s?(?:of\s)?(?P<ed>1885|1968))?,?\s*(?:\((?P<ed2>1885|1968)\))?,?\s*[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
FL_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?' + _FLCON + r'(?:\s?(?:of\s)?(?P<ed>1885|1968))?')
FL_CONST3 = re.compile(r'(?<![\w.])(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+)?[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+)\s*,?\s*(?:of\s+the\s+)?' + _FLCON + r'(?:\s?(?:of\s)?(?P<ed>1885|1968))?')
try:
    FL_CH2T = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'raw', 'statecodes', 'fl-chapters.json'), encoding='utf-8'))
except OSError:
    FL_CH2T = {}
# North Carolina General Statutes: "N.C. Gen. Stat. § 14-17(a)", "N.C. Gen. Stat. Ann.", "N.C.G.S. § 15A-1340.17", "G.S. 14-17", "§ 14-17 of the
# North Carolina General Statutes", lists ("§§ 14-17, 14-18 and 14-19"). Each chapter is its own title on the site (key "nc" + the chapter,
# "nc15a"), so the key is read from the number. A bare "§ 14-17" counts only when the opinion cited that section in full (other states
# number sections the same way). Opinions from 1990 on (sections are renumbered). The "N.C." forms never match "S.C.", "N.D." or "N.Y.".
# North Carolina Constitution (1971): "N.C. Const. art. I, § 19", "Article I, Section 19 of the North Carolina Constitution", from 1971
# on, never when the cite names the 1868 Constitution.
NC_CITE = r'(\d{1,3}[A-Z]{0,2})-(\d+(?:-\d+)?(?:\.\d+)*[A-Z]{0,2})'
_NCS = r'(?:N\.\s?C\.\s?G\.\s?S\.(?:\s?A\.?)?|N\.\s?C\.\s?Gen\.\s?Stat(?:utes|\.)?(?:\s?Ann(?:otated|\.)?)?|North\s+Carolina\s+General\s+Statutes(?:\s+Annotated)?|G\.\s?S\.)'
NC_FULL = re.compile(r'(?<![\w.])' + _NCS + r'\s*(?:\((?:\d{4}|Supp\.[^)]{0,12})\))?,?\s*(?:§§?|[Ss]ec(?:tions?|\.)?)?\s*' + NC_CITE + r'(?![\w–-]|\.\d)' + SUBS)
NC_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:(?:§|G\.\s?S\.)\s*)?' + NC_CITE + r'(?![\w–-]|\.\d)' + SUBS)
NC_POST = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + NC_CITE + r'(?![\w–-]|\.\d)' + SUBS + r',?\s*(?:\((?:\d{4}|West[^)]{0,12})\)\s*,?\s*)?(?:of\s+the\s+|of\s+)?(?:N\.\s?C\.\s?Gen(?:eral|\.)\s?Stat(?:utes|\.)|North\s+Carolina\s+General\s+Statutes|General\s+Statutes\s+of\s+North\s+Carolina)')
NC_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + NC_CITE + r'(?![\w–-]|\.\d)' + SUBS)
_NCCON = r'(?:N\.\s?C\.\s?Const(?:itution|\.)?|North\s+Carolina\s+Constitution)'
NC_CONST = re.compile(r'(?<![\w.])' + _NCCON + r'(?:\s?(?:of\s)?(?P<ed>1868|1971))?,?\s*(?:\((?P<ed2>1868|1971)\))?,?\s*[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
NC_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?North\s+Carolina\s+Constitution(?:\s+of\s+(?P<ed>1868|1971))?')
# Wisconsin Statutes: "Wis. Stat. § 943.20(1)(a)", "Wis. Stats. § 943.20", "Wis. Stat. Ann. § 943.20", "Wis. Stat. (1991-92) § 943.20", "Wis. Stat. (Rule) § 809.30",
# lists ("§§ 943.20, 943.21"), and the state courts' own form "section 943.20, Stats.", "sec. 943.20(1)(a), Stats.", "s. 943.20, Stats.", "section 943.20 of the Wisconsin
# Statutes". Each chapter is its own title on the site (key "wi" + the part before the dot, "wi943"). A bare "§ 943.20" counts only when the opinion cited that section
# in full (other states number sections the same way). Opinions from 1990 on (sections are renumbered and reused); the "Stats." tail never matches "Rev. Stats.".
# Wisconsin Constitution: "Wis. Const. art. I, § 11", "Article I, section 11 of the Wisconsin Constitution", "Wis. Const. art. I, sec. 9m", any year (1848).
WI_NUM = r'(\d{1,3})\.(\d{2,5})'
_WIS = r'(?:Wis(?:consin|\.)?\s?Stat(?:utes|s?\.)(?:\s?Ann(?:otated|\.)?)?)'
WI_FULL = re.compile(r'(?<![\w.])(?:\d{4}-\d{2,4}\s+)?' + _WIS + r'\s*(?:\((?:Rule|\d{4}(?:-\d{2,4})?(?:\s?Supp\.)?)\)\s*)*,?\s*(?:§§?|[Ss]ec(?:tions?|s?\.)?)?\s*' + WI_NUM + r'(?![\w–-]|\.\d)' + SUBS)
WI_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:§\s*)?' + WI_NUM + r'(?![\w–-]|\.\d)' + SUBS)
WI_POST = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ec(?:tions?|s?\.)\s*|\bss?\.\s*)(?P<run>' + WI_NUM + r'(?![\w–-]|\.\d)' + SUBS + r'(?:(?:,|,?\s*and|,?\s*or)\s*(?:§\s*)?' + WI_NUM + r'(?![\w–-]|\.\d)' + SUBS + r')*)\s*,?\s*(?:\(\d{4}(?:-\d{2,4})?\)\s*,?\s*)?(?:of\s+the\s+)?(?:Stats\b\.?|' + _WIS + r'|Wisconsin\s+Statutes)')
WI_RUNNUM = re.compile(WI_NUM + r'(?![\w–-]|\.\d)' + SUBS)
WI_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ec(?:tions?|s?\.)\s*)' + WI_NUM + r'(?![\w–-]|\.\d)' + SUBS)
_WICON = r'(?:Wis(?:consin|\.)?\s?Const(?:itution|\.)?)'
WI_CONST = re.compile(r'(?<![\w.])' + _WICON + r',?\s*[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[a-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
WI_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[a-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?' + _WICON)
# Nevada Revised Statutes: "NRS 200.010", "Nev. Rev. Stat. § 200.010(2)", "Nev. Rev. Stat. Ann. § 200.010", "N.R.S. 200.010", "Nevada Revised Statutes 200.010", lists
# ("NRS 200.010, 200.020 and 200.030"), "section 200.010 of the Nevada Revised Statutes". Chapter = the part before the dot, mapped to the site's title keys
# (data/raw/statecodes/nv-chapters.json). A bare "§ 200.010" counts only when the opinion cited that section in full. Opinions from 1990 on.
# Nevada Constitution: "Nev. Const. art. 1, § 18", "Nev. Const. art. IV, § 21", "Article 1, Section 8 of the Nevada Constitution" (Arabic or Roman article), any year.
NV_CITE = r'(\d{1,3}[A-Z]?)\.(\d{1,10}[A-Z]{0,2})'
_NVS = r'(?:N\.\s?R\.\s?S\.|NRS|Nev(?:ada|\.)?\s?Rev(?:ised|\.)?\s?Stat(?:utes|\.)(?:\s?Ann(?:otated|\.)?)?)'
NV_FULL = re.compile(r'(?<![\w.])' + _NVS + r'\s*(?:\((?:\d{4}|Supp\.[^)]{0,12})\))?,?\s*(?:§§?|[Ss]ec(?:tions?|s?\.)?)?\s*' + NV_CITE + r'(?![\w–-]|\.\d)' + SUBS)
NV_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:(?:§|NRS)\s*)?' + NV_CITE + r'(?![\w–-]|\.\d)' + SUBS)
NV_POST = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + NV_CITE + r'(?![\w–-]|\.\d)' + SUBS + r',?\s*(?:of\s+the\s+|of\s+)?(?:Nevada\s+Revised\s+Statutes|NRS\b|N\.\s?R\.\s?S\.)')
NV_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + NV_CITE + r'(?![\w–-]|\.\d)' + SUBS)
_NVCON = r'(?:Nev(?:ada|\.)?\s?Const(?:itution|\.)?)'
NV_CONST = re.compile(r'(?<![\w.])' + _NVCON + r',?\s*[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
NV_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?' + _NVCON)
try:
    NV_CH2T = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'raw', 'statecodes', 'nv-chapters.json'), encoding='utf-8'))
except OSError:
    NV_CH2T = {}
# Minnesota Statutes: "Minn. Stat. § 609.185", "Minn. Stat. § 609.185, subd. 1(a)(2) (2020)", "Minn. Stat. Ann. § 609.185", "Minnesota Statutes section 609.185",
# lists ("§§ 609.185, 609.19, subd. 1"), and "section 609.185 of the Minnesota Statutes". Chapters are grouped into titles on the site (data/raw/statecodes/mn-chapters.json
# maps the chapter, the part before the dot, to the title key). A bare "§ 609.185" counts only when the opinion cited that section in full. Opinions from 1990 on. Subdivisions
# are not matched to anchors. Minnesota Constitution (restructured 1974): "Minn. Const. art. I, § 10", from 1974 on.
MN_CITE = r'(\d{1,3}[A-Z]?)\.(\d{1,5}(?:-\d{1,3})?)'
_MNS = r'(?:Minn(?:esota|\.)?\s?Stat(?:utes|s?\.)?(?:\s?Ann(?:otated|\.)?)?|M\.\s?S\.\s?A\.?)'
MN_SUBD = r'(?:,?\s*subds?\.\s*\d+[a-z]?(?:\s?\([0-9A-Za-z]{1,6}\))*(?:\s*(?:,|and)\s*\d+[a-z]?(?:\s?\([0-9A-Za-z]{1,6}\))*)*)?'
MN_FULL = re.compile(r'(?<![\w.])' + _MNS + r'\s*(?:\((?:Supp\.\s*)?\d{4}\))?,?\s*(?:§§?|[Ss]ec(?:tions?|s?\.)?)?\s*' + MN_CITE + r'(?![\w–-]|\.\d)')
MN_MORE = re.compile(MN_SUBD + r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:§\s*)?' + MN_CITE + r'(?![\w–-]|\.\d)')
MN_POST = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + MN_CITE + r'(?![\w–-]|\.\d)' + MN_SUBD + r',?\s*(?:\((?:Supp\.\s*)?\d{4}\)\s*,?\s*)?(?:of\s+the\s+|of\s+)?(?:Minn(?:esota|\.)?\s?Stat(?:utes|s?\.)|M\.\s?S\.\s?A\.?)')
MN_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + MN_CITE + r'(?![\w–-]|\.\d)')
_MNCON = r'(?:Minn(?:esota|\.)?\s?[Cc]onst(?:itution|\.)?)'
MN_CONST = re.compile(r'(?<![\w.])' + _MNCON + r',?\s*[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
MN_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}[A-Za-z]?)(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?' + _MNCON)
try:
    MN_CH2T = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'raw', 'statecodes', 'mn-chapters.json'), encoding='utf-8'))
except OSError:
    MN_CH2T = {}
# Connecticut General Statutes: "Conn. Gen. Stat. § 53a-54a", "Conn. Gen. Stat. Ann. § 53a-54a", "Connecticut General Statutes § 53a-54a", "C.G.S. § 53a-54a", "C.G.S.A. §", and the
# state courts' own "General Statutes § 53a-54a" / "General Statutes (Rev. to 2015) § 53a-54a" (only in an opinion that also names Connecticut, and never right after another state's
# name). Title key = "ct" + the part before the hyphen ("ct53a"). A bare "§ 53a-54a" counts only when the opinion cited that section in full. Opinions from 1990 on.
# Connecticut Constitution (1965; the codified text on the site): "Conn. Const. art. I, § 7", "article first, § 7 of the Connecticut constitution", "Conn. Const. art. IV, § 1", from 1965 on.
CT_CITE = r'(\d{1,3}[a-z]{0,2})-(\d{1,4}[a-z]{0,2})'
_CTS = r'(?:Conn(?:ecticut|\.)?\s?Gen(?:eral|\.)?\s?Stat(?:utes|s?\.)?(?:\s?Ann(?:otated|\.)?)?|C\.\s?G\.\s?S\.(?:\s?A\.?)?)'
_CTG = r'(?:The\s+)?General\s+Statutes(?:\s+of\s+Connecticut)?'
_CTYR = r'\s*(?:\((?:Rev\.\s+to\s+|Supp\.\s*|Cum\.\s*Supp\.\s*)?\d{4}(?:\s*(?:Rev\.|Supp\.))?\)\s*)?'
CT_FULL = re.compile(r'(?<![\w.])(?:' + _CTS + r'|(?P<gs>' + _CTG + r'))' + _CTYR + r',?\s*(?:§§?|[Ss]ec(?:tions?|s?\.)?)\s*' + CT_CITE + r'(?![\w–-]|\.\d)' + SUBS)
CT_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:§\s*)?' + CT_CITE + r'(?![\w–-]|\.\d)' + SUBS)
CT_POST = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + CT_CITE + r'(?![\w–-]|\.\d)' + SUBS + r',?\s*(?:of\s+the\s+|of\s+)?(?:Conn(?:ecticut|\.)?\s?Gen(?:eral|\.)?\s?Stat(?:utes|s?\.)|General\s+Statutes)')
CT_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + CT_CITE + r'(?![\w–-]|\.\d)' + SUBS)
_CTCON = r'(?:Conn(?:ecticut|\.)?\s?[Cc]onst(?:itution|\.)?)'
CT_ORD = {'first': 'I', 'second': 'II', 'third': 'III', 'fourth': 'IV', 'fifth': 'V', 'sixth': 'VI', 'seventh': 'VII', 'eighth': 'VIII', 'ninth': 'IX', 'tenth': 'X',
          'eleventh': 'XI', 'twelfth': 'XII', 'thirteenth': 'XIII', 'fourteenth': 'XIV'}
_CTART = r'(?P<rom>[IVXL]+|\d{1,2}|(?i:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth))'
CT_CONST = re.compile(r'(?<![\w.])' + _CTCON + r',?\s*(?:of\s+\d{4}\s*,?\s*)?(?:[Aa]rt(?:icle|\.)\s+)' + _CTART + r'\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2})(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
CT_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+' + _CTART + r'\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2})(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?' + _CTCON)
CT_CONST3 = re.compile(r'(?<![\w.])[Aa]rticle\s+(?P<rom>(?i:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth))\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2})(?![\w–-])(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
# Pennsylvania Consolidated Statutes: "18 Pa.C.S. § 2502", "18 Pa. C.S. § 2502(a)", "18 Pa.C.S.A. § 2502", "18 Pa. Cons. Stat. § 2502", "18 Pa. Cons. Stat. Ann. § 2502", lists ("§§ 2502, 2503").
# Title key = "pa" + the title number ("pa18"). Never a U.S. Code or C.F.R. cite (those need "U.S.C."/"C.F.R."). A bare "§ 2502" counts only when the opinion cited that section in full.
# Opinions from 1990 on. Pennsylvania Constitution (1968): "Pa. Const. art. I, § 8", "Pennsylvania Constitution, Article I, Section 8", from 1968 on, never the 1874 Constitution.
PA_CITE = r'(\d{1,5}(?:\.\d{1,3})?[A-Z]?)'
PA_FULL = re.compile(r'(?<![\w.§])(\d{1,2})\s+Pa\.?\s?(?:C\.\s?S\.|Cons\.\s?Stat\.)(?:\s?A(?:nn)?\.?)?\s*(?:\((?:\d{4}|Supp\.[^)]{0,12})\))?,?\s*(?:§§?|[Ss]ec(?:tions?|s?\.)?)\s*' + PA_CITE + r'(?![\w–-]|\.\d)' + SUBS)
PA_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:§\s*)?' + PA_CITE + r'(?![\w–-]|\.\d|\s+Pa\.)' + SUBS)
PA_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + PA_CITE + r'(?![\w–-]|\.\d)' + SUBS)
_PACON = r'(?:Pa\.?\s?[Cc]onst(?:itution|\.)?|Pennsylvania\s+[Cc]onst(?:itution|\.))'
PA_CONST = re.compile(r'(?<![\w.])' + _PACON + r'(?!\s*(?:of\s+)?1874)\s*,?\s*(?:\(1968\)\s*,?\s*)?[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}(?:\.\d)?)(?![\w–-]|\.\d)(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
PA_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}(?:\.\d)?)(?![\w–-]|\.\d)(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?(?:Pennsylvania\s+Constitution|Pa\.?\s?[Cc]onst(?:itution|\.)?)')
# New York Consolidated Laws: "N.Y. Penal Law § 125.25(1)", "N.Y. Crim. Proc. Law § 710.20", "N.Y. C.P.L.R. 3211(a)(7)", "CPLR 3211", "CPL 710.20",
# "N.Y. Exec. Law § 296", "New York Penal Law § 125.25", "McKinney's Penal Law § 125.25", "N.Y. Penal Law § 125.25 (McKinney 2009)", lists
# ("§§ 125.25, 125.27"), and "section 125.25 of the New York Penal Law". Each law is its own title on the site (key "ny" + the Senate's
# three-letter law id, "nypen"); a long law name is matched only with an "N.Y." / "New York" / "McKinney's" prefix (CPLR, CPL, EPTL, RPAPL, GOL and
# GBL are New York only, so they need none). Generated from the Bluebook abbreviation and the full name of each law (build_state_codes.NY_LAWS).
# A bare "§ 125.25" counts only when the opinion cited exactly one New York law's 125.25 in full. Opinions from 1990 on, and never a cite whose
# McKinney edition year is before 1990. Not matched: "N.Y.C." (city codes), "N.Y. Comp. Codes R. & Regs." (regulations), "N.Y. Laws" (session laws).
# New York Constitution (the 1938 revision, as amended): "N.Y. Const. art. I, § 12", "NY Const, art I, § 12", "Article I, § 12 of the New York
# State Constitution", from 1938 on, never when the cite names an earlier constitution (1777, 1821, 1846, 1894).
def _ny_tok(t):
    if t in ('&', 'and'):
        return r'(?:&|and)'
    out = []
    for ch in t:
        out.append("[’']" if ch in "’'" else r'\.?' if ch == '.' else r'[-‑–]?' if ch == '-' else re.escape(ch))
    return ''.join(out)


def _ny_name(s):
    return r'\s+'.join(_ny_tok(t) for t in s.split())


NY_LAWS = {
    'ABC': ('Alcoholic Beverage Control Law', 'Alco. Bev. Cont. Law'), 'ABP': ('Abandoned Property Law', 'Aband. Prop. Law'),
    'ACA': ('Arts and Cultural Affairs Law', 'Arts & Cult. Aff. Law'), 'ACG': ('Alternative County Government Law', 'Alt. Cnty. Gov’t Law'),
    'AGM': ('Agriculture and Markets Law', 'Agric. & Mkts. Law'), 'BNK': ('Banking Law', 'Banking Law'),
    'BSC': ('Business Corporation Law', 'Bus. Corp. Law'), 'BVO': ('Benevolent Orders Law', 'Benev. Orders Law'),
    'CAL': ('Canal Law', 'Canal Law'), 'CAN': ('Cannabis Law', 'Cannabis Law'), 'CCO': ('Cooperative Corporations Law', 'Coop. Corp. Law'),
    'CNT': ('County Law', 'County Law'), 'COM': ('Economic Development Law', 'Econ. Dev. Law'), 'COR': ('Correction Law', 'Correct. Law'),
    'CPL': ('Criminal Procedure Law', 'Crim. Proc. Law'), 'CVR': ('Civil Rights Law', 'Civ. Rights Law'), 'CVS': ('Civil Service Law', 'Civ. Serv. Law'),
    'DCD': ('Debtor and Creditor Law', 'Debt. & Cred. Law'), 'DOM': ('Domestic Relations Law', 'Dom. Rel. Law'),
    'EDN': ('Education Law', 'Educ. Law'), 'EDP': ('Eminent Domain Procedure Law', 'Em. Dom. Proc. Law'), 'ELD': ('Elder Law', 'Elder Law'),
    'ELN': ('Election Law', 'Elec. Law'), 'EML': ('Employers’ Liability Law', 'Emp’rs’ Liab. Law'), 'ENG': ('Energy Law', 'Energy Law'),
    'ENV': ('Environmental Conservation Law', 'Envtl. Conserv. Law'), 'EPT': ('Estates, Powers and Trusts Law', 'Est. Powers & Trusts Law'),
    'EXC': ('Executive Law', 'Exec. Law'), 'FIS': ('Financial Services Law', 'Fin. Serv. Law'), 'GAS': ('General Associations Law', 'Gen. Ass’ns Law'),
    'GBS': ('General Business Law', 'Gen. Bus. Law'), 'GCN': ('General Construction Law', 'Gen. Constr. Law'), 'GCT': ('General City Law', 'Gen. City Law'),
    'GMU': ('General Municipal Law', 'Gen. Mun. Law'), 'GOB': ('General Obligations Law', 'Gen. Oblig. Law'), 'HAY': ('Highway Law', 'High. Law'),
    'IND': ('Indian Law', 'Indian Law'), 'ISC': ('Insurance Law', 'Ins. Law'), 'JUD': ('Judiciary Law', 'Jud. Law'), 'LAB': ('Labor Law', 'Lab. Law'),
    'LEG': ('Legislative Law', 'Legis. Law'), 'LFN': ('Local Finance Law', 'Local Fin. Law'), 'LIE': ('Lien Law', 'Lien Law'),
    'LLC': ('Limited Liability Company Law', 'Ltd. Liab. Co. Law'), 'MDW': ('Multiple Dwelling Law', 'Mult. Dwell. Law'),
    'MHA': ('Municipal Housing Authorities Law', 'Mun. Hous. Auth. Law'), 'MHR': ('Municipal Home Rule Law', 'Mun. Home Rule Law'),
    'MHY': ('Mental Hygiene Law', 'Mental Hyg. Law'), 'MIL': ('Military Law', 'Mil. Law'), 'MRE': ('Multiple Residence Law', 'Mult. Resid. Law'),
    'NAV': ('Navigation Law', 'Nav. Law'), 'NPC': ('Not-for-Profit Corporation Law', 'Not-for-Profit Corp. Law'),
    'PAR': ('Parks, Recreation and Historic Preservation Law', 'Parks Rec. & Hist. Preserv. Law'), 'PBA': ('Public Authorities Law', 'Pub. Auth. Law'),
    'PBB': ('Public Buildings Law', 'Pub. Bldgs. Law'), 'PBG': ('Public Housing Law', 'Pub. Hous. Law'), 'PBH': ('Public Health Law', 'Pub. Health Law'),
    'PBL': ('Public Lands Law', 'Pub. Lands Law'), 'PBO': ('Public Officers Law', 'Pub. Off. Law'), 'PBS': ('Public Service Law', 'Pub. Serv. Law'),
    'PEN': ('Penal Law', 'Penal Law'), 'PEP': ('Personal Property Law', 'Pers. Prop. Law'),
    'PML': ('Racing, Pari-Mutuel Wagering and Breeding Law', 'Rac. Pari-Mut. Wag. & Breed. Law'),
    'PPD': ('State Printing and Public Documents Law', 'State Print. & Pub. Docs. Law'), 'PTR': ('Partnership Law', 'P’ship Law'),
    'PVH': ('Private Housing Finance Law', 'Private Hous. Fin. Law'), 'RAT': ('Rapid Transit Law', 'Rapid Transit Law'),
    'RCO': ('Religious Corporations Law', 'Relig. Corp. Law'), 'REL': ('Rural Electric Cooperative Law', 'Rural Elec. Coop. Law'),
    'RPA': ('Real Property Actions and Proceedings Law', 'Real Prop. Acts. Law'), 'RPP': ('Real Property Law', 'Real Prop. Law'),
    'RPT': ('Real Property Tax Law', 'Real Prop. Tax Law'), 'RRD': ('Railroad Law', 'R.R. Law'), 'RSS': ('Retirement and Social Security Law', 'Ret. & Soc. Sec. Law'),
    'SAP': ('State Administrative Procedure Act', 'State Admin. Proc. Act'), 'SCC': ('Second Class Cities Law', 'Second Class Cities Law'),
    'SLG': ('Statute of Local Governments', 'Stat. Local Gov’ts Law'), 'SOS': ('Social Services Law', 'Soc. Serv. Law'),
    'STF': ('State Finance Law', 'State Fin. Law'), 'STL': ('State Law', 'State Law'), 'STT': ('State Technology Law', 'State Tech. Law'),
    'SWC': ('Soil and Water Conservation Districts Law', 'Soil & Water Conserv. Dists. Law'), 'TAX': ('Tax Law', 'Tax Law'),
    'TCP': ('Transportation Corporations Law', 'Transp. Corp. Law'), 'TRA': ('Transportation Law', 'Transp. Law'), 'TWN': ('Town Law', 'Town Law'),
    'VAT': ('Vehicle and Traffic Law', 'Veh. & Traf. Law'), 'VAW': ('Volunteer Ambulance Workers’ Benefit Law', 'Volunteer Ambulance Workers’ Benefit Law'),
    'VET': ('Veterans’ Services Law', 'Veterans’ Servs. Law'), 'VIL': ('Village Law', 'Village Law'),
    'VOL': ('Volunteer Firefighters’ Benefit Law', 'Volunteer Firefighters’ Benefit Law'), 'WKC': ('Workers’ Compensation Law', 'Workers’ Comp. Law'),
}
NY_NAME = {c: r'(?:' + _ny_name(a) + '|' + _ny_name(b) + r')' for c, (a, b) in NY_LAWS.items()}
NY_NAME['EPT'] = r'(?:' + NY_NAME['EPT'] + r'|E\.?P\.?T\.?L\.?)'
NY_NAME['RPA'] = r'(?:' + NY_NAME['RPA'] + r'|R\.?P\.?A\.?P\.?L\.?)'
NY_NAME['GOB'] = r'(?:' + NY_NAME['GOB'] + r'|G\.?O\.?L\.?)'
NY_NAME['GBS'] = r'(?:' + NY_NAME['GBS'] + r'|G\.?B\.?L\.?)'
NY_NAME['CPL'] = r'(?:' + NY_NAME['CPL'] + r'|C\.?P\.?L(?!\.?\s?R)\.?)'
NY_NAME['VAT'] = r'(?:' + NY_NAME['VAT'] + r'|V\.?T\.?L\.?)'
NY_NAME['ISC'] = NY_NAME['ISC']
NY_NAME['PEN'] = r'(?:Penal\s+Law|Pen\.?\s+Law)'
NY_NAME['UCC'] = r'(?:Uniform\s+Commercial\s+Code|U\.?C\.?C\.?(?:\s+Law)?)'
NY_NAME['CVP'] = r'(?:C\.?P\.?L\.?R\.?|Civil\s+Practice\s+Law\s+(?:and|&)\s+Rules)'
NY_PREFIX = r"(?<![\w.])(?:N\.?\s?Y\.?(?:\s+State)?|New\s+York(?:\s+State)?|McKinney[’']s(?:\s+Consolidated\s+Laws(?:\s+of\s+New\s+York)?)?(?:\s+Annotated)?)[,\s]*(?:McKinney[’']s\s+)?"
NY_NOPRE = {'CVP', 'CPL', 'EPT', 'RPA', 'GOB', 'GBS'}   # New York only: no prefix needed ("CPLR 3211", "CPL 710.20", "EPTL 5-1.1")
NY_NUM = r'(?P<num>\d{1,5}(?:\.\d{1,3})?(?:-[A-Za-z]{1,3}(?:-\d{1,2})?|-\d{1,4}(?:\.\d{1,3})?(?:-[A-Za-z]{1,3})?)?)'
NY_NUMX = NY_NUM.replace('(?P<num>', '(?:')
NY_SYM = r'\s*,?\s*(?:(?P<sym>§§?|[Ss]ec(?:tions?|\.|s\.)?)|(?P<rule>[Rr]ules?))?\s*'
NY_SUBS = r'(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)'
NY_FULL = re.compile(
    r'(?:' + NY_PREFIX + r'(?:' + '|'.join(f'(?P<{c}>{p})' for c, p in NY_NAME.items() if c not in NY_NOPRE) + r')'
    r'|(?<![\w.])(?:(?:N\.?\s?Y\.?\s*|New\s+York\s+)?(?:McKinney[’\']s\s+)?)(?:' + '|'.join(f'(?P<{c}>{p})' for c, p in NY_NAME.items() if c in NY_NOPRE) + r'))'
    r'(?:\s+Law)?' + NY_SYM + NY_NUM + r'(?![\w–-]|\.\d|\s[-–‑]\s?\w)' + NY_SUBS + r'(?P<ed>\s?[\(\[](?:McKinney|West)[^)\]]{0,30}[\)\]])?')
NY_MORE = re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:(?P<sym>§)\s*)?' + NY_NUM + r'(?![\w–-]|\.\d|\s[-–‑]\s?\w)' + NY_SUBS)
NY_POST = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + NY_NUM + r'(?![\w–-]|\.\d|\s[-–‑]\s?\w)' + NY_SUBS + r',?\s*(?:of\s+the\s+|of\s+)' + NY_PREFIX.replace(r'(?<![\w.])', '') + r'(?:' + '|'.join(f'(?P<{c}>{p})' for c, p in NY_NAME.items()) + r')(?![A-Za-z]|\s*(?:§|[Ss]ections?\b|\d))')
NY_SHORT = re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + NY_NUM + r'(?![\w–-]|\.\d|\s[-–‑]\s?\w)' + NY_SUBS)
_NYCON = r'(?:N\.?\s?Y\.?(?:\s+State)?|New\s+York(?:\s+State)?)\s*Const(?:itution|\.)?'
NY_CONST = re.compile(r'(?<![\w.])' + _NYCON + r'(?:,?\s*(?:of\s+)?(?P<ed>1777|1821|1846|1894|1938))?,?\s*[Aa]rt(?:icle|s?\.)?\s+(?P<rom>[IVXL]+)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}(?:-[A-Za-z])?)(?![\w–-]|\.\d)(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
NY_CONST2 = re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}(?:-[A-Za-z])?)(?![\w–-]|\.\d)(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+the\s+)?' + _NYCON + r'(?:,?\s*(?:of\s+)?(?P<ed>1777|1821|1846|1894|1938))?')
NY_CONST3 = re.compile(r'(?<![\w.])(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,2}(?:-[A-Za-z])?)(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)\s*,?\s*(?:of\s+)?[Aa]rt(?:icle|\.)\s+(?P<rom>[IVXL]+)\s*,?\s*(?:of\s+the\s+)?' + _NYCON + r'(?:,?\s*(?:of\s+)?(?P<ed>1777|1821|1846|1894|1938))?')
# Texas codes: "Tex. Penal Code Ann. § 22.01(a)(1)", "Tex. Gov't Code § 311.034", "Tex. Code Crim. Proc. Ann. art. 38.23" (articles),
# "V.T.C.A., Penal Code § 22.01", "Vernon's Ann. Penal Code § 22.01", and "Tex. Const. art. I, § 9". Only from 1994 on (the Penal
# Code was recodified in 1993 and most other codes between the 1960s and 2000s), and a cite with an edition year before
# 1994 ("(Vernon 1989)") is skipped. A bare "§ 22.01" counts only when the opinion cited exactly one Texas code's 22.01 in full.
TX_CODES = {
    'PE': r'Penal\s?Code', 'FA': r'Fam(?:ily|\.)\s?Code', 'GV': r'Gov(?:ernment|[\'’]t|t\.|\.)\s?Code',
    'CR': r'(?:Code\s(?:of\s)?Crim(?:inal|\.)\s?Proc(?:edure|\.)?|Crim(?:inal|\.)\s?Proc(?:edure|\.)?\s?Code)',
    'CP': r'Civ(?:il|\.)\s?Prac(?:tice|\.)' + _AND + r'Rem(?:edies|\.)\s?Code', 'HS': r'Health' + _AND + r'Saf(?:ety|\.)\s?Code',
    'TN': r'Transp(?:ortation|\.)\s?Code', 'BC': r'Bus(?:iness|\.)' + _AND + r'Com(?:merce|\.)\s?Code', 'ED': r'Educ(?:ation|\.)\s?Code',
    'LA': r'Lab(?:or|\.)\s?Code', 'IN': r'Ins(?:urance|\.)\s?Code', 'LG': r'Loc(?:al|\.)\s?Gov(?:ernment|[\'’]t|t\.|\.)\s?Code',
    'PR': r'Prop(?:erty|\.)\s?Code', 'TX': r'Tax\s?Code', 'EL': r'Elec(?:tions?|\.)\s?Code', 'OC': r'Occ(?:upations?|\.)\s?Code',
    'AL': r'Alco(?:holic|\.)\s?Bev(?:erage|\.)\s?Code', 'WA': r'Water\s?Code', 'NR': r'Nat(?:ural|\.)\s?Res(?:ources|\.)\s?Code',
    'AG': r'Agric(?:ulture|\.)\s?Code', 'HR': r'Hum(?:an|\.)\s?Res(?:ources|\.)\s?Code', 'FI': r'Fin(?:ance|\.)\s?Code',
    'UT': r'Util(?:ities|\.)\s?Code', 'ES': r'Est(?:ates|\.)\s?Code', 'BO': r'Bus(?:iness|\.)\s?Org(?:anizations|s?\.)\s?Code',
    'SD': r'Spec(?:ial|\.)\s?Dist(?:rict|\.)\s?(?:Local\s?Laws\s?)?Code', 'PW': r'Parks' + _AND + r'Wild(?:life|\.)\s?Code'}
TX_NUM = r'\d{1,5}[A-Z]{0,2}\.\d{1,5}[A-Za-z]?(?:-\d{1,3})?'
TX_FULL = re.compile(r'(?<![\w.])(?:Tex(?:as|\.)\s?|V\.\s?T\.\s?C\.\s?A\.?,?\s*(?:Tex(?:as|\.)\s?)?|Vernon[\'’]s\s+(?:Ann(?:otated|\.)\s?)?(?:Tex(?:as|\.)\s?)?)'
                     r'(?:' + '|'.join(f'(?P<{c}>{p})' for c, p in TX_CODES.items()) + r')'
                     r'(?:\s?Ann(?:otated|\.)?)?(?P<ed>\s?\((?:Vernon|West)[^)]{0,30}\))?,?\s*(?:(?P<sym>§§?|[Ss]ec(?:tions?|s?\.))|(?P<art>[Aa]rt(?:icles?|s?\.)))\s*'
                     r'(?P<num>' + TX_NUM + r')(?![\w-]|\.\d)' + r'(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)')
TX_SHORT = re.compile(r'(?:§§?\s*|\b[Ss]ection\s+|\b[Aa]rt(?:icle|s?\.)\s+)(' + TX_NUM + r')(?![\w-]|\.\d)' + SUBS)
TX_CONST = re.compile(r'(?<![\w.])Tex(?:as|\.)\s?Const(?:itution|\.)?(?:\s?Ann\.)?,?\s+[Aa]rt(?:icle|\.)?\s+([IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(\d{1,3}(?:[-–‑]?[a-z](?:[-–‑]\d)?)?)(?![\w\-–‑])' + SUBS)
try:
    CA_ADDED = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'raw', 'statecodes', 'ca-added.json'), encoding='utf-8'))
except OSError:
    CA_ADDED = {}
RULE_SHORT = re.compile(r'\bRules?\s+(\d+(?:\.\d+)?)' + SUBS)
TAGS = re.compile(r'<[^>]+>')
ABBR = re.compile(r'(?:\b(?:U\.S\.C|U\.\sS\.\sC|v|Inc|Co|Corp|No|Nos|Stat|Cir|Cl|App|Supp|F|Fed|R|Civ|Crim|Evid|P|e\.g|i\.e|cf|Id|id|Jr|Sr|St|Mr|Ms|Dr|Ct|Ed|ed|al|Pub|L|Rev|Gen|Art|art|Const|amend|ch|cl|seq|pp?|n|nn|S|U|C|A|J|Ann|Rptr|Wash|Dist|Cal|Mass|Pa|Ill|Tex|Fla|Mich|Ohio|Va|Md|Ga|N\.Y|N\.J|D\.C)\.)$')
OP_BIT = {'majority': 1, 'lead': 1, 'combined': 1, 'per_curiam': 1, 'percuriam': 1, 'concurrence': 2, 'concurring': 2,
          'dissent': 4, 'dissenting': 4}


# ---------------------------------------------------------------- Tocqueville-dataset states (tocqueville_adapter.py)
# al ak de hi id in ks la md ma mt nh nj nm nd oh ok ri sc sd vt wv il: statutes from 1990 on, constitutions from the year of the
# current constitution. A section's title comes from the citation's own token (title, chapter, article name) through the chmap that
# tocqueville_adapter.py writes to data/raw/statecodes/tq-chmap.json. A bare "§ 18-4001" counts only after the same section was
# cited in full in that opinion. Each form needs its state's name or reporter abbreviation ("I.C." is Idaho only with 2-3 part
# numbers, "IC" Indiana only with four), so the states do not collide with each other or the federal forms.
_H = r'[-–‑]'
_SUBS_N = r'(?P<subs>(?:\s?\([0-9A-Za-z]{1,6}\))*)'
_SYM_OPT = r'\s*(?:\((?:\d{4}|(?:Supp|Repl)\.[^)]{0,14}|\d{4}\s+(?:Supp|Repl|Reenactment)\.?[^)]{0,10})\)\s*)?,?\s*(?:\[[^\]]{0,16}\]\s*)?(?:(?:§§?|[Ss]ec(?:tions?|s?\.)?)\s*)?'
_SYM_REQ = r'\s*(?:\((?:\d{4}|(?:Supp|Repl)\.[^)]{0,14}|\d{4}\s+(?:Supp|Repl|Reenactment)\.?[^)]{0,10})\)\s*)?,?\s*(?:\[[^\]]{0,16}\]\s*)?(?:(?:§§?|[Ss]ec(?:tions?|s?\.)?)\s*)'
_TAILN = r'(?![\w–-]|\.\d)'


def _h(s):
    return s.replace('H', _H)


TQ_SPEC = {   # state: (prefix, number [named groups k = key, p = title/chapter token], since, section symbol required, post names)
    'az': (r'(?:A\.\s?R\.\s?S\.|Ariz(?:ona|\.)\s?Rev(?:ised|\.)\s?Stat(?:utes|s?\.)(?:\s?Ann(?:otated|\.)?)?)',
           r'(?P<k>(?P<p>\d{1,2})H\d{1,4}(?:\.\d{1,2})?(?:\.\d{1,2})?)', 1990, False, r'(?:A\.\s?R\.\s?S\.)'),
    'ky': (r'(?:KRS|K\.\s?R\.\s?S\.|Ky\.\s?Rev\.\s?Stat(?:s?\.)?(?:\s?Ann\.)?|Kentucky\s+Revised\s+Statutes(?:\s+Annotated)?)',
           r'(?P<k>(?P<p>\d{1,3}[A-Z]?)\.\d{1,6}[A-Z]?(?:H\d{1,5}[A-Z]?)?)', 1990, False, None),
    'mo': (r'(?:Mo\.\s?Rev\.\s?Stat(?:s?\.)?(?:\s?Ann\.)?|RSMo\.?|Missouri\s+Revised\s+Statutes|Revised\s+Statutes\s+of\s+Missouri)',
           r'(?P<k>(?P<p>\d{1,3})\.\d{1,6}[A-Z]?(?:H\d{1,4}[A-Z]?)?)', 1990, False, r'(?:RSMo\b|Mo\.\s?Rev\.\s?Stats?\.|Revised\s+Statutes\s+of\s+Missouri)'),
    'wy': (r'(?:Wyo(?:ming|\.)\s?Stat(?:utes|s?\.)(?:\s?Ann(?:otated|\.)?)?|W\.\s?S\.(?=\s?§))',
           r'(?P<k>(?P<p>\d{1,2}(?:\.1)?)H\d{1,2}(?:\.A)?H\d{1,4}(?:\.\d+)?[A-Z]?)', 1990, False, None),
    'ne': (r'Neb(?:raska|r?\.?)\s?Rev(?:ised|\.)\s?Stat(?:utes|s?\.)(?:\s?Ann(?:otated|\.)?)?',
           r'(?P<k>(?P<p>\d{1,2})H\d{1,5}(?:,\d{3})?(?:\.\d{1,4})?)', 1990, False, None),
    'me': (r'(?:(?P<p>\d{1,2}(?:[-–‑]?[A-Z])?)\s+(?:M\.\s?R\.\s?S\.(?:\s?A\.)?|MRSA?|Me\.\s?Rev\.\s?Stats?\.(?:\s?Ann\.)?)|'
           r'(?:Me\.\s?Rev\.\s?Stats?\.(?:\s?Ann\.)?|Maine\s+Revised\s+Statutes(?:\s+Annotated)?),?\s*[Tt]it(?:le|\.)\s*(?P<p2>\d{1,2}(?:[-–‑]?[A-Z])?))',
           r'(?P<k>\d{1,5}(?:H[A-Z0-9]{1,5}){0,2})', 1990, True, None),
    'co': (r'(?:Colo(?:rado|\.)\s*Rev(?:ised|\.)\s*Stat(?:utes|\.)|C\.R\.S\.)',
           r'(?P<k>(?P<p>\d{1,2}(?:\.\d)?)H\d{1,3}(?:\.\d+)?H\d{1,5}(?:\.\d+)?)', 1973, False, None),
    'ga': (r'(?:(?:Ga\.|Georgia)\s*Code(?:\s*Ann\.)?|O\.?C\.?G\.?A\.?)',
           r'(?P<k>(?P<p>\d{1,2})H\d{1,3}[A-Za-z]?H\d{1,5}(?:\.\d+)?[A-Za-z]?)', 1982, False, None),
    'ar': (r'Ark(?:ansas|\.)\s*Code(?:\s*Ann\.)?',
           r'(?P<k>(?P<p>\d{1,2})H\d{1,3}H\d{1,5}(?:\.\d+)?)', 1987, False, None),
    'ms': (r'Miss(?:issippi|\.)\s*Code(?:\s*Ann\.)?',
           r'(?P<k>(?P<p>\d{1,3}[A-Za-z]?)H\d{1,3}[A-Za-z]?H\d{1,5}(?:\.\d+)?)', 1972, False, None),
    'tn': (r'(?:Tenn(?:essee|\.)\s*Code(?:\s*Ann\.)?|T\.C\.A\.)',
           r'(?P<k>(?P<p>\d{1,2})H\d{1,3}H\d{1,5}(?:\.\d+)?)', 1956, False, None),
    'al': (r'(?:Ala(?:bama|\.)\s?Code(?:\s?Ann\.)?(?:\s?(?:of\s)?1975)?|Code\s+of\s+Alabama(?:,?\s1975)?)',
           r'(?P<k>(?P<p>\d{1,2}[A-Z]?)H\d{1,3}[A-Z]?H\d{1,4}(?:\.\d{1,3})?[A-Z]?)', 1990, False, r'Ala(?:bama|\.)\s?Code(?:\s?(?:of\s)?1975)?'),
    'ak': (r'(?:Alaska\s+Stat(?:utes|\.)(?:\s?Ann(?:otated|\.)?)?|AS(?=\s?§?\s?\d)|A\.\s?S\.(?=\s?§?\s?\d))',
           r'(?P<k>(?P<p>\d{1,2})\.\d{2}\.\d{3}(?:\.\d{1,3})?)', 1990, False, None),
    'de': (r'(?:(?P<p>\d{1,2})\s+Del\.\s?C\.(?:\s?Ann\.)?|Del(?:aware|\.)\s?Code(?:\s?Ann\.)?,?\s*tit\.\s?(?P<p2>\d{1,2}))',
           r'(?P<k>\d{1,5}[A-Z]{0,2})', 1990, True, None),
    'hi': (r"(?:Haw(?:ai[‘’ʻ']?i|\.)\s?Rev(?:ised|\.)\s?Stat(?:utes|s?\.)(?:\s?Ann(?:otated|\.)?)?|HRS|H\.\s?R\.\s?S\.)",
           r'(?P<k>(?P<p>\d{1,3}[A-Z]?)(?::\d{1,2}[A-Z]?|H\d{1,2})?H\d{1,4}(?:\.\d{1,3})?[A-Za-z]?)', 1990, False, None),
    'id': (r'(?:Idaho\s+Code(?:\s?Ann\.)?|I\.\s?C\.(?=\s?§?\s?\d))',
           r'(?P<k>(?P<p>\d{1,2}[A-Z]?)H\d{1,4}[A-Z]{0,2}(?:H\d{1,3}[A-Z]?)?)', 1990, False, r'(?:Idaho\s+Code|I\.\s?C\.)'),
    'in': (r'(?:Ind(?:iana|\.)\s?Code(?:\s?Ann\.)?|I\.\s?C\.(?=\s?§?\s?\d)|IC(?=\s?§?\s?\d))',
           r'(?P<k>(?P<p>\d{1,2})H\d{1,2}[A-Z]?H\d{1,3}(?:\.\d{1,2})?H\d{1,3}(?:\.\d{1,3})?)', 1990, False, None),
    'ks': (r'(?:K\.\s?S\.\s?A\.(?:\s?\d{4}\s+Supp\.)?|KSA|Kan(?:sas|\.)\s?Stat\.\s?Ann\.)',
           r'(?P<k>(?P<p>\d{1,2}[a-z]?)H(?:\d{1,3}[a-z]?H)?\d{1,5}(?:[a-z]{1,2}\d{1,3}|,\d{3})?[a-z]{0,2})', 1990, False, None),
    'la': (r'(?:La\.\s?R\.\s?S\.(?:\s?Ann\.)?|La\.\s?Rev\.\s?Stat\.(?:\s?Ann\.)?|La\.\s?Stat\.\s?Ann\.(?:\s?[-–]\s?R\.S\.)?|LSA[-–]R\.S\.|Louisiana\s+Revised\s+Statutes(?:\s+Annotated)?)',
           r'(?P<k>(?P<p>\d{1,2}):\d{1,5}(?:\.\d{1,3})?[A-Za-z]?)', 1990, False, None),
    'md': (r'Md\.\s?(?:Code|Ann\.\s?Code)(?:\s?Ann\.?)?(?:\s?\([^)]{1,40}\))?,?\s*(?P<p>[A-Za-z][^§\n]{1,45}?)\s*,?\s*(?=§)',
           r'(?P<k>\d{1,2}[A-Z]?H\d{1,4}(?:\.\d{1,2})?[A-Z]?)', 1990, True, None),
    'ma': (r'(?:Mass(?:achusetts|\.)\s?Gen(?:eral|\.)\s?Laws(?:\s?Ann(?:otated|\.)?)?|M\.\s?G\.\s?L\.(?:\s?A\.)?|G\.\s?L\.)\s*(?:\((?:\d{4}|Supp\.[^)]{0,12})\)\s*)?,?\s*c(?:h(?:apter|\.)|\.)\s*(?P<p>\d{1,3}[A-Z]{0,2}(?:\s?(?:1[/⁄]2|½))?)\s*,?',
           r'(?P<k>\d{1,4}[A-Z]{0,8}(?:\s?(?:[13][/⁄][24]|7[/⁄]8|(?<=[A-Z]\s)l/2|[½¼¾⅞])|H\d{1,4}[A-Z]?|\.\d{1,3})?)', 1990, True, None),
    'mt': (r'(?:Mont(?:ana|\.)\s?Code(?:\s?Ann(?:otated|\.)?)?|MCA|M\.\s?C\.\s?A\.)',
           r'(?P<k>(?P<p>\d{1,2})H\d{1,3}[A-Za-z]?H\d{1,4}(?:\.\d+)?[A-Za-z]?)', 1990, False, r'(?:MCA|M\.\s?C\.\s?A\.|Mont(?:ana|\.)\s?Code(?:\s?Ann(?:otated|\.)?)?)'),
    'nh': (r'(?:RSA|N\.\s?H\.\s?Rev\.\s?Stat\.(?:\s?Ann\.)?|New\s+Hampshire\s+Revised\s+Statutes(?:\s+Annotated)?)',
           r'(?P<k>(?P<p>\d{1,3}(?:H[A-Z]{1,2})?):\d{1,4}[a-z]?(?:H[A-Za-z0-9]{1,4})?)', 1990, False, None),
    'nj': (r'(?:NJSA|N\.\s?J\.\s?S\.\s?A\.|N\.\s?J\.\s?Stat\.(?:\s?Ann\.)?|N\.\s?J\.\s?S\.|New\s+Jersey\s+Statutes(?:\s+Annotated)?)',
           r'(?P<k>(?P<p>\d{1,2}[A-Z]?|App\.A):\d[A-Za-z0-9.]{0,8}H\d[A-Za-z0-9]{0,6}(?:\.\d[A-Za-z0-9]*)*'
           r'(?:(?:(?<=14:8H22)|(?<=14:11H16))\([12]\)|(?<=40:103H5)\((?:71|97)\)|(?<=40:141H1)\(1\))?)', 1990, False, None),
    'nm': (r'(?:NMSA(?:\s?\d{4})?|N\.\s?M\.\s?Stat\.\s?Ann\.(?:\s?\d{4})?|New\s+Mexico\s+Statutes\s+Annotated(?:\s?\d{4})?)',
           r'(?P<k>(?P<p>\d{1,2}[A-Z]?)H\d{1,3}[A-Z]?H\d{1,3}(?:\.\d{1,3})?[A-Z]?)', 1990, False, r'NMSA(?:\s?1978)?'),
    'nd': (r'(?:N\.\s?D\.\s?C\.\s?C\.|N\.\s?D\.\s?Cent\.\s?Code(?:\s?Ann\.)?|North\s+Dakota\s+Century\s+Code)',
           r'(?P<k>(?P<p>\d{1,2}(?:\.\d)?)H\d{1,3}(?:\.\d)?H\d{1,3}(?:\.\d{1,3})?)', 1990, False, None),
    'oh': (r'(?:Ohio\s+Rev(?:ised|\.)\s?Code(?:\s?Ann(?:otated|\.)?)?|R\.\s?C\.)',
           r'(?P<k>(?P<p>\d{3,4})\.\d{2,3}(?:\.\d{1,3})?)', 1990, False, None),
    'ok': (r'(?:(?P<p>\d{1,2}[A-Z]?)\s+(?:O\.\s?S\.|Okla\.\s?Stat\.)(?:\s?Ann\.)?(?:\s?(?:Supp\.\s?)?\d{4})?|Okla\.\s?Stat\.(?:\s?Ann\.)?,?\s*tit\.\s?(?P<p2>\d{1,2}[A-Z]?))',
           r'(?P<k>\d{1,4}[A-Z]?(?:[-.]\d{1,3}[A-Za-z]?)?)', 1990, True, None),
    'ri': (r'(?:R\.\s?I\.\s?Gen\.\s?Laws(?:\s?Ann\.)?|Rhode\s+Island\s+General\s+Laws|G\.\s?L\.\s?1956|Gen\.\s?Laws\s+1956)',
           r'(?P<k>(?P<p>\d{1,2}(?:[A-Z]|\.\d+)?)H\d+[A-Z]?(?:\.\d+)*H\.?\d+(?:\.\d+)*[A-Z]?)', 1990, False, None),
    'sc': (r'(?:S\.\s?C\.\s?Code(?:\s?Ann\.)?(?:\s?Laws)?|South\s+Carolina\s+Code(?:\s+of\s+Laws)?(?:\s+Ann\.)?|Code\s+of\s+Laws\s+of\s+South\s+Carolina)',
           r'(?P<k>(?P<p>\d{1,2}[A-Z]?)H\d{1,3}(?:\.\d{1,2})?H\d{1,4}(?:\.\d{1,2})?)', 1990, False, None),
    'sd': (r'(?:S\.\s?D\.\s?Codified\s+Laws(?:\s?Ann\.)?|SDCL)',
           r'(?P<k>(?P<p>\d{1,2}[A-Z]?)H\d{1,3}[A-Z]?(?:\.\d{1,2})?H\d{1,3}(?:\.\d{1,3})?[A-Za-z]?)', 1990, False, None),
    'vt': (r'(?:(?P<p>\d{1,2}[A-Z]?)\s+V\.\s?S\.\s?A\.|Vt\.\s?Stat\.\s?Ann\.,?\s*tit\.\s?(?P<p2>\d{1,2}[A-Z]?))',
           r'(?P<k>\d{1,5}[a-z]{0,2}(?:H\d{1,4}[a-z]?)?)', 1990, True, None),
    'wv': (r'(?:W\.\s?Va\.\s?Code(?:\s?Ann\.)?|West\s+Virginia\s+Code|W\.Va\.Code(?:\s?Ann\.)?)',
           r'(?P<k>(?P<p>\d{1,2}[A-Z]?)H\d{1,3}[A-Z]?H\d{1,3}[A-Za-z]?)', 1990, False, None),
    'il': (r'(?P<p>\d{1,3})\s+(?:ILCS|Ill\.\s?Comp\.\s?Stat\.(?:\s?Ann\.)?)',
           r'(?P<k>\d{1,4}/\d{1,4}[A-Za-z]?(?:[-.]\d{1,4}(?:\.\d{1,3})?[A-Za-z]?)?)', 1990, False, None),
}
TQ_KW = {'al': ('Ala', 'Code of Alabama'), 'ak': ('Alaska', 'AS ', 'A.S.'), 'de': ('Del.', 'Delaware'), 'hi': ('Haw', 'HRS', 'H.R.S.', 'H. R.', 'H.R. S.'), 'id': ('Idaho', 'I.C.', 'I. C.'),
         'in': ('Ind', 'IC ', 'I.C.'), 'ks': ('Kan', 'K.S.A', 'K. S.', 'KSA'), 'la': ('La.', 'Louisiana', 'LSA'), 'md': ('Md.',), 'ma': ('Mass', 'M.G.L', 'G.L.', 'MGL'),
         'mt': ('Mont', 'MCA', 'M.C.A.', 'M. C.', 'M.C. A.'), 'nh': ('N.H.', 'RSA', 'New Hampshire'), 'nj': ('N.J', 'N. J', 'NJSA', 'New Jersey'), 'nm': ('N.M', 'NMSA', 'New Mexico'),
         'nd': ('N.D', 'North Dakota'), 'oh': ('Ohio', 'R.C.', 'R. C.'), 'ok': ('Okla', 'O.S.', 'O. S.'), 'ri': ('R.I.', 'R. I.', 'Rhode', 'G.L.', 'G. L.', 'Gen. Laws 1956'), 'sc': ('S.C.', 'South Carolina'),
         'sd': ('S.D', 'SDCL', 'South Dakota'), 'vt': ('Vt.', 'V.S.A', 'V. S. A'), 'wv': ('W. Va', 'W.Va', 'West Virginia'), 'il': ('ILCS', 'Ill. Comp')}
TQ_KW.update(co=('Colo', 'C.R.S.'), ga=('Ga.', 'Georgia', 'OCGA', 'O.C.G.A'),
             ar=('Ark.', 'Arkansas'), ms=('Miss.', 'Mississippi'), tn=('Tenn', 'T.C.A.'))
TQ_KW.update(az=('Ariz', 'A.R.S', 'A. R. S.'))
TQ_KW.update(ky=('Ky.', 'Kentucky', 'KRS', 'K.R.', 'K. R.'), mo=('Mo.', 'Missouri', 'RSMo'),
             wy=('Wyo', 'W.S.', 'W. S.'), ne=('Neb',), me=('Me.', 'Maine', 'M.R.', 'M. R.', 'MRS'))
TQ_RE = {}
for _st, (_pre, _num, _since, _symreq, _post) in TQ_SPEC.items():
    if ADD and _st not in ADD:
        continue
    _n = _h(_num)
    _sym = _SYM_REQ if _symreq else _SYM_OPT
    suffix = _TAILN + _SUBS_N
    if _st == 'ma':
        # Avoid matching just 178F in 178F½ or 1781 in 1781/2.
        suffix = r'(?![\w–‑/⁄½¼¾⅞-]|\.\d|\s?\d[/⁄])' + _SUBS_N
    if _st == 'mo':
        # Missouri prints the first subsection as a second decimal, e.g. 571.030.1(1).
        suffix = r'(?P<subs>(?:\.\d{1,3})?(?![\w–‑-]|\.\d)(?:\s?\([0-9A-Za-z]{1,6}\))*)'
    TQ_RE[_st] = dict(
        full=re.compile(r'(?<![\w.])' + _pre + (_sym if _st != 'il' else r'\s*(?:§\s*)?') + _n + suffix),
        more=re.compile(r'\s*(?:,|,?\s*and|,?\s*or|,?\s*&)\s*(?:§\s*)?' + _n + suffix),
        short=re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + _n + suffix),
        post=re.compile(r'(?<![\w.])(?:§§?\s*|\b[Ss]ections?\s+)' + _n + suffix + r',?\s*(?:\((?:\d{4}|Supp\.[^)]{0,12})\)\s*,?\s*)?(?:of\s+the\s+)?' + _post) if _post else None,
        since=_since)
def _tq_chmap():
    # token (chapter / title / article name) -> title key, from the chmap in docs/data/usc/states.js
    try:
        t = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs', 'data', 'usc', 'states.js'), encoding='utf-8').read()
        o = json.loads(t[t.index('{'):].rstrip().rstrip(';'))
    except (OSError, ValueError):
        return {}
    return {st: dict(o[st].get('chmap') or {}) for st in TQ_SPEC if st in o}


TQ_MAP = _tq_chmap()
# constitutions: state: (name pattern, first year, editions to skip, article numbering)
_TQC = {'al': (r'Ala(?:bama|\.)', 2022, r'1901|1875|1868|1865|1819'), 'ak': (r'Alaska', 1959, ''), 'de': (r'Del(?:aware|\.)', 1897, r'1831|1792|1776'),
        'hi': (r'Haw(?:aii|\.)', 1959, ''), 'id': (r'Idaho', 1890, ''), 'il': (r'Ill(?:inois|\.)', 1971, r'1870|1848|1818'), 'in': (r'Ind(?:iana|\.)', 1851, r'1816'),
        'ks': (r'Kan(?:sas|\.)', 1861, ''), 'la': (r'La(?:ouisiana|\.)', 1975, r'1921|1913|1898|1879|1868|1864|1852|1845'), 'md': (r'Md\.|Maryland', 1867, r'1864|1851|1776'),
        'mt': (r'Mont(?:ana|\.)', 1973, r'1889'), 'nm': (r'N\.\s?M\.|New\s+Mexico', 1912, ''), 'nd': (r'N\.\s?D\.|North\s+Dakota', 1889, ''), 'oh': (r'Ohio', 1851, r'1802'),
        'ok': (r'Okla(?:homa|\.)', 1907, ''), 'ri': (r'R\.\s?I\.|Rhode\s+Island', 1986, r'1842'), 'sc': (r'S\.\s?C\.|South\s+Carolina', 1895, r'1868|1790|1776'),
        'sd': (r'S\.\s?D\.|South\s+Dakota', 1889, ''), 'wv': (r'W\.\s?Va\.|West\s+Virginia', 1872, r'1863')}
# constitutions added Dec 17 (scripts/state_constitutions.py): same article/section form, plus the extra key shapes below
_TQC.update({'ar': (r'Ark(?:ansas|\.)', 1874, r'1868|1864|1861|1836'), 'az': (r'Ariz(?:ona|\.)', 1912, ''), 'co': (r'Colo(?:rado|\.)', 1876, ''),
             'ia': (r'Iowa', 1857, r'1846'), 'me': (r'Me\.|Maine', 1820, ''), 'mo': (r'Mo\.|Missouri', 1945, r'1875|1865|1820'),
             'ms': (r'Miss(?:issippi|\.)', 1890, r'1869|1832|1817'), 'ne': (r'Neb(?:raska|\.)', 1875, r'1866'), 'tn': (r'Tenn(?:essee|\.)', 1870, r'1834|1796'),
             'va': (r'(?<!West\s)(?<!W\.\s)(?<!W\.)(?:Va\.|Virginia)', 1971, r'1902|1869|1864|1851|1830|1776'), 'wy': (r'Wyo(?:ming|\.)', 1890, '')})
_TQC_ART = r'[Aa]rt(?:icle|s?\.)?\s+(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,3}(?:\.\d{1,2})?[a-z]?)(?![\w–‐‑-]|\.\d)' + _SUBS_N
TQC_RE = {}
for _st, (_nm, _yr, _skip) in _TQC.items():
    TQC_RE[_st] = dict(
        a=re.compile(r'(?<![\w.])(?:' + _nm + r')\s*Const(?:itution|\.)?(?:\s+of\s+(?P<ed>\d{4})|,?\s*(?P<ed2>\d{4}))?\s*,?\s*(?:\(\d{4}\)\s*,?\s*)?' + _TQC_ART),
        b=re.compile(r'(?<![\w.])' + _TQC_ART + r'\s*,?\s*(?:of\s+)?(?:the\s+)?(?:' + _nm + r')\s*Const(?:itution|\.)?(?:\s+of\s+(?P<ed>\d{4}))?'),
        since=_yr, skip=_skip)
# New Hampshire "N.H. Const. pt. I, art. 15"; Vermont "Vt. Const. ch. I, art. 10" / "ch. II, § 28"; New Jersey "N.J. Const. art. IV, § 7, ¶ 2"
_PT = {'1': 'I', 'I': 'I', 'first': 'I', 'First': 'I', '2': 'II', 'II': 'II', 'second': 'II', 'Second': 'II'}
NH_CONST = re.compile(r'(?<![\w.])N\.\s?H\.\s?Const(?:itution|\.)?,?\s*[Pp](?:ar)?t\.?\s*(?P<part>II?|[12]|[Ff]irst|[Ss]econd)\s*,?\s*[Aa]rt(?:icle|\.)\s*(?P<sec>\d{1,2}(?:-[a-z])?)(?![\w–-]|\.\d)' + _SUBS_N)
NH_CONST2 = re.compile(r'(?<![\w.])[Pp](?:ar)?t\.?\s*(?P<part>II?|[12]|[Ff]irst|[Ss]econd)\s*,?\s*[Aa]rt(?:icle|\.)\s*(?P<sec>\d{1,2}(?:-[a-z])?)(?![\w–-]|\.\d)' + _SUBS_N +
                        r'\s*,?\s*(?:of\s+)?(?:the\s+)?(?:N\.\s?H\.|New\s+Hampshire)\s*Const(?:itution|\.)?')
VT_CONST = re.compile(r'(?<![\w.])Vt\.\s?Const(?:itution|\.)?,?\s*(?:ch(?:apter|\.)\s*(?P<part>II?|[12]))\s*,?\s*(?:[Aa]rt(?:icle|\.)\s*(?P<art>\d{1,2})|(?:§|[Ss]ec(?:tion|\.))\s*(?P<sec>\d{1,2}))(?![\w–-]|\.\d)' + _SUBS_N)
VT_CONST2 = re.compile(r'(?<![\w.])(?:[Cc]h(?:apter|\.)\s*(?P<part>II?|[12]))\s*,?\s*(?:[Aa]rt(?:icle|\.)\s*(?P<art>\d{1,2})|(?:§|[Ss]ec(?:tion|\.))\s*(?P<sec>\d{1,2}))(?![\w–-]|\.\d)' + _SUBS_N +
                       r'\s*,?\s*(?:of\s+)?(?:the\s+)?Vermont\s+Const(?:itution|\.)?')
_CX_NUM = r'(?P<sec>\d{1,3}(?:\.\d{1,2})?[a-z]?)(?![\w–-]|\.\d)' + _SUBS_N
CX_PART = {st: re.compile(r'(?<![\w.])' + nm + r'\s*Const(?:itution|\.)?\s*,?\s*[Aa]rt(?:icle|\.)?\s*(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:[Pp]t\.?|[Pp]art)\s*(?P<pt>\d)\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*' + _CX_NUM)
           for st, nm in (('az', r'Ariz(?:ona|\.)'), ('me', r'(?:Me\.|Maine)'))}
CX_AMEND = re.compile(r'(?<![\w.])Ark(?:ansas|\.)\s*Const(?:itution|\.)?\s*,?\s*[Aa]mend(?:ment|\.)?\s*(?P<am>\d{1,3})\s*,?\s*(?:(?:§§?|[Ss]ec(?:tion|\.)?)\s*' + _CX_NUM + ')?')
CX_KY = (re.compile(r'(?<![\w.])(?:Ky\.|Kentucky)\s*Const(?:itution|\.)?\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<sec>\d{1,3}[A-Z]?)(?![\w–-]|\.\d)' + _SUBS_N),
         re.compile(r'(?<![\w.])[Ss]ection\s+(?P<sec>\d{1,3}[A-Z]?)' + _SUBS_N + r'\s+of\s+the\s+Kentucky\s+Constitution'))
CX_GA = re.compile(r'(?<![\w.])(?:Ga\.|Georgia)\s*Const(?:itution|\.)?(?:\s+of\s+1983)?\s*,?\s*[Aa]rt(?:icle|\.)?\s*(?P<rom>[IVXL]+|\d{1,2})\s*,?\s*(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<s>[IVXL]+|\d{1,2})\s*,?\s*(?:¶|[Pp]ara(?:graph|\.)?|[Pp]ar\.)\s*(?P<p>[IVXL]+|\d{1,2})(?![\w–-])' + _SUBS_N)
CX_MA = (re.compile(r'(?<![\w.])(?:Mass\.|Massachusetts)\s*Const(?:itution|\.)?\s*,?\s*[Pp]t\.?\s*(?:1|I|[Ff]irst)\s*,?\s*[Aa]rt(?:icle|\.)?\s*(?P<a>\d{1,2}|[IVXL]+)(?![\w–-])' + _SUBS_N),
         re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)?\s*(?P<a>\d{1,2}|[IVXL]+)\s+of\s+the\s+Massachusetts\s+Declaration\s+of\s+Rights' + _SUBS_N),
         re.compile(r'(?<![\w.])(?:Mass\.|Massachusetts)\s*Const(?:itution|\.)?\s*,?\s*[Aa]mend(?:ment|s|\.)?\s*,?\s*[Aa]rt(?:icle|\.)?\s*(?P<am>\d{1,3}|[IVXLC]+)(?![\w–-])' + _SUBS_N),
         re.compile(r'(?<![\w.])[Aa]rt(?:icle|\.)?\s*(?P<am>\d{1,3}|[IVXLC]+)\s+of\s+the\s+[Aa]mendments\s+to\s+the\s+Massachusetts\s+Constitution' + _SUBS_N))


def _int(x):
    if x.isdigit():
        return int(x)
    v, p = 0, 0
    for ch in reversed(x.upper()):
        n = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}[ch]
        v += -n if n < p else n
        p = max(p, n)
    return v


NJ_CONST = re.compile(r'(?<![\w.])N\.\s?J\.\s?Const(?:itution|\.)?(?:\s+of\s+1947)?\s*,?\s*[Aa]rt(?:icle|\.)\s*(?P<rom>[IVXL]+)\s*,?\s*(?:(?:§§?|[Ss]ec(?:tion|\.)?)\s*(?P<s>\d{1,2})\s*,?\s*)?(?:¶|[Pp]ara(?:graph|\.)|[Pp]ar\.)\s*(?P<p>\d{1,2})(?![\w–-]|\.\d)' + _SUBS_N)


def mass_number(value):
    # In some opinion scans the numerator in e.g. "120E l/2" is a lowercase L.
    value = re.sub(r'(?<=[A-Z]\s)l/2$', '1/2', value)
    return ''.join(value.split()).translate(str.maketrans({'½': '1/2', '¼': '1/4', '¾': '3/4', '⅞': '7/8', '⁄': '/'}))


def tq_title(st, m):
    g = m.groupdict()
    tok = g.get('p') or g.get('p2')
    if st in ('me', 'ne', 'wy'):
        # These outlines use one file per title, without a chapter lookup.
        return st + re.sub(r'[-–‑]', '', tok.lower()) if tok else None
    if st == 'md':
        import re as _re
        tok = _re.sub(r'\s+', ' ', _re.sub(r'[^a-z ]', ' ', _re.sub(r'\b(?:article|art)\b', ' ', (tok or '').lower().replace('&', ' and ')))).strip().upper()
    elif st == 'ak':
        tok = tok.lstrip('0') if tok else tok
    if st == 'ma' and tok:
        tok = mass_number(tok)
    tok = (tok or '').upper()
    return (TQ_MAP.get(st) or {}).get(tok) or (TQ_MAP.get(st) or {}).get(tok.lstrip('0'))


@cache
def kansas_aliases(tk):
    return load_js(f'{OUTD}/t{tk}.js').get('aliases', {})


def tq_key(k, tk, keys, st):
    k = k.replace('–', '-').replace('‑', '-')
    if st == 'ma':
        k = mass_number(k)
        if tk == 'ma118e' and k.upper() == '10H1/2':
            k = '10H.5'
    cands = [k, k.upper(), k.lower()]
    if st == 'ak' and re.match(r'\d\.', k):
        cands.append('0' + k)
    for c in cands:
        if f'{tk}/{c}' in keys:
            return c
    if st == 'ks':
        alias = kansas_aliases(tk).get(k.lower())
        if alias and f'{tk}/{alias}' in keys:
            return alias
    return None


# Require a Louisiana code and article marker. An unqualified article number is ambiguous.
LA_PREFIXES = ('La.', 'LA.', 'La ', 'LA ', 'Louisiana', 'LOUISIANA')
LA_ARTICLE = re.compile(
    r"\b(?:La\.?|Louisiana)\s*(?:(C\.?\s*C\.?|Civ(?:il)?\.?\s*Code)|"
    r"(C\.?\s*C\.?\s*P\.?|Code\s*(?:of\s*)?Civ(?:il)?\.?\s*Proc(?:edure)?\.?)|"
    r"(C\.?\s*Cr\.?\s*P\.?|Code\s*(?:of\s*)?Crim(?:inal)?\.?\s*Proc(?:edure)?\.?)|"
    r"(C\.?\s*E\.?|Code\s*(?:of\s*)?Evid(?:ence)?\.?)|"
    r"(Ch\.?\s*C\.?|Child(?:ren['’]s)?\.?\s*Code))"
    r"(?:\s*Ann\.?)?,?\s*art(?:icle)?s?\.?\s*(201-300|\d+(?:\.\d+)*)(?![\w–‑-]|\.\d)((?:\s?\(\w{1,6}\))*)", re.I)
LA_TITLES = ('lacc', 'laccp', 'laccrp', 'lace', 'lachc')


def tq_scan(text, year, keys, hits, spans):
    def bump(k, subs, a, b):
        if any(x[0] <= a < x[1] for x in spans):
            return False
        h = hits.setdefault(k, [0, set(), (a, b)])
        h[0] += 1
        if k.startswith('mo') and subs.startswith('.'):
            subs = re.sub(r'^\.(\d+)', r'(\1)', subs)
        p = subs_path(subs)
        if p:
            h[1].add(p)
        return True
    # Undated opinion files can include early SCDB decisions citing older codes.
    if 'la' in TQ_RE and year and year >= 1990 and any(p in text for p in LA_PREFIXES):
        for m in LA_ARTICLE.finditer(text):
            title = next(t for t, group in zip(LA_TITLES, m.groups()) if group)
            key = title + '/' + m[6]
            if key in keys and bump(key, m[7], m.start(), m.end()):
                spans.append(m.span())
    for st, R in TQ_RE.items():
        if year and year < R['since']:
            continue
        if not any(w in text for w in TQ_KW[st]):
            continue
        full = set()

        def one(m, a):
            tk = tq_title(st, m)
            k = tq_key(m.group('k'), tk, keys, st) if tk else None
            if not k:
                return None
            kk = f'{tk}/{k}'
            if any(x[0] <= m.start() < x[1] for x in spans):
                return None
            bump(kk, m.group('subs'), a, m.end())
            full.add(kk)
            return kk
        for m in R['full'].finditer(text):
            matched = one(m, m.start())
            if st == 'ma' and not matched and not re.search(r'§§|[Ss]ections\b', m[0]):
                # Do not read opinion footnotes ("§ 2.3,4") as a list of laws.
                continue
            end = m.end()
            # A bare Maine number after a comma can be a year or page.
            if st == 'me' and not re.search(r'§§|[Ss]ections\b', m[0]):
                spans.append((m.start(), end))
                continue
            while True:     # "Idaho Code §§ 18-4001, 18-4002 and 18-4003"
                mm = R['more'].match(text, end)
                if not mm:
                    break
                tk = tq_title(st, m if st in ('de', 'ok', 'vt', 'ma', 'md', 'il', 'me') else mm)
                k = tq_key(mm.group('k'), tk, keys, st) if tk else None
                if k:
                    bump(f'{tk}/{k}', mm.group('subs'), m.start(), mm.end())
                    full.add(f'{tk}/{k}')
                end = mm.end()
            spans.append((m.start(), end))
        if R['post']:
            for m in R['post'].finditer(text):
                if not any(x[0] <= m.start() < x[1] for x in spans):
                    one(m, m.start())
                    spans.append((m.start(), m.end()))
        if full:
            for m in R['short'].finditer(text):
                if any(x[0] <= m.start() < x[1] for x in spans):
                    continue
                tk = tq_title(st, m) if m.groupdict().get('p') else None
                if tk is None:
                    kks = [f for f in full if f.split('/', 1)[1] == m.group('k') or f.split('/', 1)[1].lower() == m.group('k').lower()]
                    if len(kks) != 1:
                        continue
                    kk = kks[0]
                else:
                    k = tq_key(m.group('k'), tk, keys, st)
                    kk = f'{tk}/{k}' if k else None
                if kk in full:
                    bump(kk, m.group('subs'), m.start(), m.end())
    # constitutions
    if 'Const' not in text:
        return
    for st, C in TQC_RE.items():
        if year and year < C['since']:
            continue
        for pat in (C['a'], C['b']):
            for m in pat.finditer(text):
                g = m.groupdict()
                ed = g.get('ed') or g.get('ed2') or ''
                if C['skip'] and re.search(C['skip'], ed) or (st in ('al', 'la', 'il') and ed and ed not in ('2022', '1974', '1970')) or (st == 'al' and not ed and not (year and year >= 2022)):
                    continue
                rom = m.group('rom')
                rom = WA_ROM[int(rom)] if rom.isdigit() and int(rom) < len(WA_ROM) else rom.upper()
                k = f"{st}cons/{rom}-{m.group('sec').lower()}"
                if k in keys and not any(x[0] <= m.start() < x[1] for x in spans):
                    bump(k, m.group('subs'), m.start(), m.end())
                    spans.append((m.start(), m.end()))
    if year is None or year >= 1784:
        for pat in (NH_CONST, NH_CONST2):
            for m in pat.finditer(text):
                k = f"nhcons/{_PT[m.group('part')]}-{m.group('sec')}"
                if k in keys and not any(x[0] <= m.start() < x[1] for x in spans):
                    bump(k, m.group('subs'), m.start(), m.end())
                    spans.append((m.start(), m.end()))
        for pat in (VT_CONST, VT_CONST2):
            for m in pat.finditer(text):
                n = m.group('art') or m.group('sec')
                k = f"vtcons/{_PT[m.group('part')]}-{n}"
                if k in keys and not any(x[0] <= m.start() < x[1] for x in spans):
                    bump(k, m.group('subs'), m.start(), m.end())
                    spans.append((m.start(), m.end()))
    def cx(k, m):
        if k in keys and not any(x[0] <= m.start() < x[1] for x in spans):
            bump(k, m.group('subs') or '', m.start(), m.end())
            spans.append((m.start(), m.end()))
    for st, pat in CX_PART.items():
        if year is None or year >= _TQC[st][1]:
            for m in pat.finditer(text):
                rom = m.group('rom')
                rom = WA_ROM[int(rom)] if rom.isdigit() and int(rom) < len(WA_ROM) else rom.upper()
                cx(f"{st}cons/{rom}P{m.group('pt')}-{m.group('sec').lower()}", m)
    if year is None or year >= 1874:
        for m in CX_AMEND.finditer(text):
            cx(f"arcons/AM{m.group('am')}" + (f"-{m.group('sec').lower()}" if m.group('sec') else ''), m)
    if year is None or year >= 1891:
        for pat in CX_KY:
            for m in pat.finditer(text):
                cx(f"kycons/{m.group('sec').upper()}", m)
    if year is None or year >= 1983:
        for m in CX_GA.finditer(text):
            rom = m.group('rom')
            rom = WA_ROM[int(rom)] if rom.isdigit() and int(rom) < len(WA_ROM) else rom.upper()
            cx(f"gacons/{rom}-{_int(m.group('s'))}.{_int(m.group('p'))}", m)
    for pat in CX_MA:
        for m in pat.finditer(text):
            g = m.groupdict()
            cx(f"macons/P1-{_int(g['a'])}" if g.get('a') else f"macons/AM-{_int(g['am'])}", m)
    if year is None or year >= 1948:
        for m in NJ_CONST.finditer(text):
            k = f"njcons/{m.group('rom').upper()}-{(m.group('s') + '.') if m.group('s') else ''}{m.group('p')}"
            if k in keys and not any(x[0] <= m.start() < x[1] for x in spans):
                bump(k, m.group('subs'), m.start(), m.end())
                spans.append((m.start(), m.end()))


def norm_sec(s):
    return s.replace('–', '-').replace('‑', '-')


def subs_path(s):
    parts = []
    for p in re.findall(r'\(([0-9A-Za-z]{1,6})\)', s or ''):
        if re.fullmatch(r'(?:17|18|19|20)\d\d', p) or p.lower() in ('supp', 'west'):
            break   # an edition year "(2006)", not a subsection
        parts.append(p)
    return '/'.join(parts)


def load_js(path):
    s = open(path, encoding='utf-8').read()
    i = s.index('=')
    if s.startswith('window.') and '||{}' in s[:80]:
        i = s.index(']=') + 1
    return json.loads(s[i + 1:].rstrip().rstrip(';'))


def _jur_keys():
    try:
        with open(f'{OUTD}/states.js', encoding='utf-8') as f:
            s = f.read()
        return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';')).keys()
    except OSError:
        return []


def code_keys():
    keys = {}
    def walk(tree, t):
        for c in tree:
            if isinstance(c[3], list):
                walk(c[3], t)
            else:
                keys[f'{t}/{c[0]}'] = c[1]
    for p in glob.glob(f'{OUTD}/t*.js'):
        if ADD and not in_add(os.path.basename(p)[1:-3]):
            continue
        if os.path.basename(p) == 'titles.js':
            continue
        o = load_js(p)
        walk(o['tree'], o['t'])
    return keys


def sentence(text, a, b):
    """The sentence around text[a:b], abbreviation-aware, at most about 420 characters."""
    lo = max(0, a - 320)
    start = lo
    for m in re.finditer(r'[.!?][”"’)]?\s+(?=[“"(A-Z])', text[lo:a]):
        pre = text[lo:lo + m.start() + 1]
        if not ABBR.search(pre[-12:]):
            start = lo + m.end()
    end = min(len(text), b + 260)
    for m in re.finditer(r'[.!?][”"’)]?(?=\s+[“"(A-Z]|\s*$)', text[b:end]):
        pre = text[:b + m.start() + 1]
        if not ABBR.search(pre[-12:]):
            end = b + m.end()
            break
    s = ' '.join(text[start:end].split())
    if len(s) > 460:
        mid = a - start
        s = ('… ' if mid > 230 else '') + ' '.join(text[max(start, a - 230):min(end, b + 200)].split()) + ' …'
    return s


def scan(text, year, keys):
    """-> {code key: [mentions, set(subsections), (start, end) of first full cite]}"""
    hits = {}
    if ADD:
        if any(word in text for st in ADD for word in (TQ_KW.get(st) or ('Const',))) or ('la' in ADD and any(p in text for p in LA_PREFIXES)):
            tq_scan(text, year, keys, hits, [])
        return hits
    full_by_num = collections.defaultdict(set)   # section number -> titles cited in full
    spans = []
    def add(t, sec, sub, span):
        sec = norm_sec(sec)
        k = f'{t}/{sec}'
        if k not in keys:
            # "2000e-2" vs "2000e–2" handled; try dropping a trailing hyphen part only if it is a subsection-like tail
            return False
        if year and t in TITLE_FROM and year < TITLE_FROM[t]:
            return False
        h = hits.setdefault(k, [0, set(), span])
        h[0] += 1
        spans.append(span)
        p = subs_path(sub)
        if p:
            h[1].add(p)
        full_by_num[sec].add(t)
        return True
    for m in FULL.finditer(text):
        t = m.group(1)
        add(t, m.group(2), m.group(3), (m.start(), m.end()))
        if '§§' in text[m.start():m.start() + 20]:
            pos = m.end()
            while True:
                n = LIST_MORE.match(text, pos)
                if not n:
                    break
                add(t, n.group(1), n.group(2), (m.start(), n.end()))
                pos = n.end()
    for m in OF_TITLE.finditer(text):
        add(m.group(3), m.group(1), m.group(2), (m.start(), m.end()))
    # state codes: a bare "§ 22-4504" counts only when the same opinion cites that section in full
    for pre, FULLRE, SHORTRE, since in STATE_CITES:
        if year and year < since:
            continue
        st_full = set()
        for m in FULLRE.finditer(text):
            k = f'{pre}{m.group(1).lower()}/{m.group(1)}-{m.group(2)}'
            if k in keys:
                h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
                h[0] += 1
                spans.append((m.start(), m.end()))
                p = subs_path(m.group(3))
                if p:
                    h[1].add(p)
                st_full.add(k)
        if st_full:
            for m in SHORTRE.finditer(text):
                k = f'{pre}{m.group(1).lower()}/{m.group(1)}-{m.group(2)}'
                if k in st_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # California: a bare "§ 187" counts only when the opinion cited exactly one California code's § 187 in full
    if not year or year >= 1995:
        ca_full = collections.defaultdict(set)
        for m in CA_FULL.finditer(text):
            code = next(c for c in CA_CODES if m.group(c))
            k = f'ca{code.lower()}/{m.group("num")}'
            if k not in keys or (year and year < CA_ADDED.get(k, 0)):
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group('subs'))
            if p:
                h[1].add(p)
            ca_full[m.group('num')].add(k)
        for m in CA_CONST.finditer(text):
            k = f'cacons/{m.group(1).replace(" ", "")}-{m.group(2)}'
            if k not in keys or (year and year < CA_ADDED.get(k, 0)):
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group(3))
            if p:
                h[1].add(p)
        if ca_full:
            for m in CA_SHORT.finditer(text):
                ks = ca_full.get(m.group(1))
                if ks and len(ks) == 1 and not any(x[0] <= m.start() < x[1] for x in spans):
                    k = next(iter(ks))
                    hits[k][0] += 1
                    p = subs_path(m.group(2))
                    if p:
                        hits[k][1].add(p)
    # Michigan: a bare "§ 750.316" counts only when the opinion cited that section in full
    if not year or year >= 1970:
        mi_full = set()
        for m in MI_FULL.finditer(text):
            k = f'mi{m.group(1)}/{m.group(1)}.{m.group(2)}'
            if k not in keys:
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group(3))
            if p:
                h[1].add(p)
            mi_full.add(k)
        if not year or year >= 1964:
            for m in MI_CONST.finditer(text):
                a = m.group(1)
                a = _ROM[int(a)] if a.isdigit() and int(a) < len(_ROM) else a.upper()
                k = f'micons/{a}-{m.group(2)}'
                if k not in keys:
                    continue
                h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
                h[0] += 1
                spans.append((m.start(), m.end()))
                p = subs_path(m.group(3))
                if p:
                    h[1].add(p)
        if mi_full:
            for m in MI_SHORT.finditer(text):
                k = f'mi{m.group(1)}/{m.group(1)}.{m.group(2)}'
                if k in mi_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # Iowa: a bare "§ 614.1" counts only when the opinion cited that section in full
    if IA_CH2T and (not year or year >= 1970):
        ia_full = set()
        for m in IA_FULL.finditer(text):
            tk = IA_CH2T.get(m.group(1))
            k = f'{tk}/{m.group(1)}.{m.group(2)}'
            if not tk or k not in keys:
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group(3))
            if p:
                h[1].add(p)
            ia_full.add(k)
        if ia_full:
            for m in IA_SHORT.finditer(text):
                tk = IA_CH2T.get(m.group(1))
                k = f'{tk}/{m.group(1)}.{m.group(2)}'
                if k in ia_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # Utah: a bare "§ 76-5-203" counts only when the opinion cited that section in full
    for m in UT_CONST.finditer(text):
        a = m.group(1)
        a = _ROM[int(a)] if a.isdigit() and int(a) < len(_ROM) else a.upper()
        k = f'utcons/{a}-{m.group(2)}'
        if k not in keys:
            continue
        h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
        h[0] += 1
        spans.append((m.start(), m.end()))
        p = subs_path(m.group(3))
        if p:
            h[1].add(p)
    if not year or year >= 1990:
        ut_full = set()
        for m in UT_FULL.finditer(text):
            k = f'ut{m.group(1).lower()}/{m.group(1)}-{m.group(2)}-{m.group(3)}'
            if k not in keys:
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group(4))
            if p:
                h[1].add(p)
            ut_full.add(k)
        if ut_full:
            for m in UT_SHORT.finditer(text):
                k = f'ut{m.group(1).lower()}/{m.group(1)}-{m.group(2)}-{m.group(3)}'
                if k in ut_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(4))
                    if p:
                        hits[k][1].add(p)
    # Washington: a bare "§ 9A.36.011" counts only when the opinion cited that section in full
    for m in WA_CONST.finditer(text):
        a = m.group(1)
        a = WA_ROM[int(a)] if a.isdigit() and 0 < int(a) < len(WA_ROM) else a.upper()
        k = f'wacons/{a}-{m.group(2).lower()}'
        if k not in keys:
            continue
        h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
        h[0] += 1
        spans.append((m.start(), m.end()))
        p = subs_path(m.group(3))
        if p:
            h[1].add(p)
    if not year or year >= 1990:
        wa_full = set()
        for m in WA_FULL.finditer(text):
            k = f'wa{m.group(1).lower()}/{m.group(1)}.{m.group(2)}.{m.group(3)}'
            if k not in keys:
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group(4))
            if p:
                h[1].add(p)
            wa_full.add(k)
        if wa_full:
            for m in WA_SHORT.finditer(text):
                k = f'wa{m.group(1).lower()}/{m.group(1)}.{m.group(2)}.{m.group(3)}'
                if k in wa_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(4))
                    if p:
                        hits[k][1].add(p)
    # Oregon: a bare "§ 163.115" counts only when the opinion cited that section in full
    for pat in (OR_CONST, OR_CONST2):
        for m in pat.finditer(text):
            k = f"orcons/{m.group('rom')}{m.group('let') or ''}{m.group('dig') or ''}{'O' if m.group('ver') == 'Original' else ''}-{m.group('sec').lower()}"
            if k not in keys or any(x[0] <= m.start() < x[1] for x in spans):
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group('subs'))
            if p:
                h[1].add(p)
    if OR_CH2T and (not year or year >= 1990):
        or_full = set()
        for m in OR_FULL.finditer(text):
            tk = OR_CH2T.get(m.group(1))
            k = f'{tk}/{m.group(1)}.{m.group(2)}'
            if not tk or k not in keys:
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group(3))
            if p:
                h[1].add(p)
            or_full.add(k)
        if or_full:
            for m in OR_SHORT.finditer(text):
                tk = OR_CH2T.get(m.group(1))
                k = f'{tk}/{m.group(1)}.{m.group(2)}'
                if k in or_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # Florida: a bare "§ 775.082" counts only when the opinion cited that section in full
    if not year or year >= 1969:
        for pat in (FL_CONST, FL_CONST2, FL_CONST3):
            for m in pat.finditer(text):
                if '1885' in (m.groupdict().get('ed') or '') + (m.groupdict().get('ed2') or ''):
                    continue
                k = f"flcons/{m.group('rom')}-{m.group('sec').lower()}"
                if k not in keys or any(x[0] <= m.start() < x[1] for x in spans):
                    continue
                h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
                h[0] += 1
                spans.append((m.start(), m.end()))
                p = subs_path(m.group('subs'))
                if p:
                    h[1].add(p)
    if FL_CH2T and (not year or year >= 1990):
        fl_full = set()

        def fl_hit(ch, rest, subs, a, b):
            tk = FL_CH2T.get(str(int(ch)))
            k = f'{tk}/{ch}.{rest}'
            if not tk or k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            p = subs_path(subs)
            if p:
                h[1].add(p)
            return k
        for m in FL_FULL.finditer(text):
            k = fl_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            end = m.end()
            if k:
                fl_full.add(k)
            while True:     # "Fla. Stat. §§ 775.082, 775.083 and 775.084"
                mm = FL_MORE.match(text, end)
                if not mm:
                    break
                k2 = fl_hit(mm.group(1), mm.group(2), mm.group(3), m.start(), mm.end())
                if k2:
                    fl_full.add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        for m in FL_POST.finditer(text):
            if any(x[0] <= m.start() < x[1] for x in spans) or re.search(r'(?:C\.F\.R\.|U\.S\.C\.?A?\.?|Pub\. L\.[^§]{0,20}|Stat\.)\s*$', text[max(0, m.start() - 30):m.start()]):
                continue
            for r in FL_RUNNUM.finditer(m.group('run')):
                k = fl_hit(r.group(1), r.group(2), r.group(3), m.start(), m.end())
                if k:
                    fl_full.add(k)
            spans.append((m.start(), m.end()))
        if fl_full:
            for m in FL_SHORT.finditer(text):
                k = f'{FL_CH2T.get(str(int(m.group(1))))}/{m.group(1)}.{m.group(2)}'
                if k in fl_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # North Carolina: a bare "§ 14-17" counts only when the opinion cited that section in full
    if not year or year >= 1971:
        for pat in (NC_CONST, NC_CONST2):
            for m in pat.finditer(text):
                if '1868' in (m.groupdict().get('ed') or '') + (m.groupdict().get('ed2') or ''):
                    continue
                k = f"nccons/{m.group('rom')}-{m.group('sec').lower()}"
                if k not in keys or any(x[0] <= m.start() < x[1] for x in spans):
                    continue
                h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
                h[0] += 1
                spans.append((m.start(), m.end()))
                p = subs_path(m.group('subs'))
                if p:
                    h[1].add(p)
    if not year or year >= 1990:
        nc_full = set()

        def nc_hit(ch, rest, subs, a, b):
            k = f'nc{ch.lower()}/{ch}-{rest}'
            if k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            if re.match(r'\.\s\d{1,2}\s?\(', text[b:b + 8]):
                return None     # OCR split a section number ("15A-1340. 17(d)"): the real section is not this one
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            p = subs_path(subs)
            if p:
                h[1].add(p)
            return k
        for m in NC_FULL.finditer(text):
            k = nc_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            end = m.end()
            if k:
                nc_full.add(k)
            while True:     # "N.C. Gen. Stat. §§ 14-17, 14-18 and 14-19"
                mm = NC_MORE.match(text, end)
                if not mm:
                    break
                k2 = nc_hit(mm.group(1), mm.group(2), mm.group(3), m.start(), mm.end())
                if k2:
                    nc_full.add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        for m in NC_POST.finditer(text):
            if any(x[0] <= m.start() < x[1] for x in spans):
                continue
            k = nc_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            if k:
                nc_full.add(k)
            spans.append((m.start(), m.end()))
        if nc_full:
            for m in NC_SHORT.finditer(text):
                k = f'nc{m.group(1).lower()}/{m.group(1)}-{m.group(2)}'
                if k in nc_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # Wisconsin: a bare "§ 943.20" counts only when the opinion cited that section in full
    for pat in (WI_CONST, WI_CONST2):
        for m in pat.finditer(text):
            rom = m.group('rom')
            rom = WA_ROM[int(rom)] if rom.isdigit() and int(rom) < len(WA_ROM) else rom.upper()
            k = f"wicons/{rom}-{m.group('sec').lower()}"
            if k not in keys or any(x[0] <= m.start() < x[1] for x in spans):
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group('subs'))
            if p:
                h[1].add(p)
    if not year or year >= 1990:
        wi_full = set()

        def wi_hit(ch, rest, subs, a, b):
            k = f'wi{int(ch)}/{int(ch)}.{rest}'
            if k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            p = subs_path(subs)
            if p:
                h[1].add(p)
            return k
        for m in WI_FULL.finditer(text):
            k = wi_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            end = m.end()
            if k:
                wi_full.add(k)
            while True:     # "Wis. Stat. §§ 943.20, 943.21 and 943.22"
                mm = WI_MORE.match(text, end)
                if not mm:
                    break
                k2 = wi_hit(mm.group(1), mm.group(2), mm.group(3), m.start(), mm.end())
                if k2:
                    wi_full.add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        for m in WI_POST.finditer(text):
            if any(x[0] <= m.start() < x[1] for x in spans) or re.search(r'(?:C\.F\.R\.|U\.S\.C\.?A?\.?|Pub\. L\.[^§]{0,20}|Stat\.)\s*$', text[max(0, m.start() - 30):m.start()]):
                continue
            for r in WI_RUNNUM.finditer(m.group('run')):
                k = wi_hit(r.group(1), r.group(2), r.group(3), m.start(), m.end())
                if k:
                    wi_full.add(k)
            spans.append((m.start(), m.end()))
        if wi_full:
            for m in WI_SHORT.finditer(text):
                k = f'wi{int(m.group(1))}/{int(m.group(1))}.{m.group(2)}'
                if k in wi_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # Nevada: a bare "§ 200.010" counts only when the opinion cited that section in full
    for pat in (NV_CONST, NV_CONST2):
        for m in pat.finditer(text):
            rom = m.group('rom')
            rom = WA_ROM[int(rom)] if rom.isdigit() and int(rom) < len(WA_ROM) else rom.upper()
            k = f"nvcons/{rom}-{m.group('sec').lower()}"
            if k not in keys or any(x[0] <= m.start() < x[1] for x in spans):
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group('subs'))
            if p:
                h[1].add(p)
    if NV_CH2T and (not year or year >= 1990):
        nv_full = set()

        def nv_hit(ch, rest, subs, a, b):
            tn = NV_CH2T.get(ch.upper())
            k = f'nv{tn}/{ch}.{rest}'
            if not tn or k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            p = subs_path(subs)
            if p:
                h[1].add(p)
            return k
        for m in NV_FULL.finditer(text):
            k = nv_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            end = m.end()
            if k:
                nv_full.add(k)
            while k:     # "NRS 200.010, 200.020 and 200.030"
                mm = NV_MORE.match(text, end)
                if not mm:
                    break
                k2 = nv_hit(mm.group(1), mm.group(2), mm.group(3), m.start(), mm.end())
                if k2:
                    nv_full.add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        for m in NV_POST.finditer(text):
            if any(x[0] <= m.start() < x[1] for x in spans):
                continue
            k = nv_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            if k:
                nv_full.add(k)
            spans.append((m.start(), m.end()))
        if nv_full:
            for m in NV_SHORT.finditer(text):
                tn = NV_CH2T.get(m.group(1).upper())
                k = f'nv{tn}/{m.group(1)}.{m.group(2)}'
                if k in nv_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
    # Minnesota / Connecticut / Pennsylvania: a bare "§ 609.185" counts only when the opinion cited that section in full
    def cons_hits(pats, prefix, since, rom_of):
        if year and year < since:
            return
        for pat in pats:
            for m in pat.finditer(text):
                k = f"{prefix}/{rom_of(m.group('rom'))}-{m.group('sec').lower()}"
                if k not in keys or any(x[0] <= m.start() < x[1] for x in spans):
                    continue
                h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
                h[0] += 1
                spans.append((m.start(), m.end()))
                p = subs_path(m.group('subs'))
                if p:
                    h[1].add(p)
    _arabic = lambda r: WA_ROM[int(r)] if r.isdigit() and int(r) < len(WA_ROM) else r.upper()
    cons_hits((MN_CONST, MN_CONST2), 'mncons', 1974, _arabic)
    cons_hits((CT_CONST, CT_CONST2, CT_CONST3) if re.search(r'Connecticut|Conn\.', text) else (CT_CONST, CT_CONST2), 'ctcons', 1965,
              lambda r: CT_ORD.get(r.lower()) or _arabic(r))
    cons_hits((PA_CONST, PA_CONST2), 'pacons', 1968, _arabic)
    if MN_CH2T and (not year or year >= 1990):
        mn_full = set()

        def mn_hit(ch, rest, a, b):
            tn = MN_CH2T.get(ch.upper())
            k = f'{tn}/{ch.upper()}.{rest}'
            if not tn or k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            return k
        for m in MN_FULL.finditer(text):
            k = mn_hit(m.group(1), m.group(2), m.start(), m.end())
            end = m.end()
            if k:
                mn_full.add(k)
            while k:     # "Minn. Stat. §§ 609.185, 609.19, subd. 1, and 609.195"
                mm = MN_MORE.match(text, end)
                if not mm:
                    break
                k2 = mn_hit(mm.group(1), mm.group(2), m.start(), mm.end())
                if k2:
                    mn_full.add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        for m in MN_POST.finditer(text):
            if any(x[0] <= m.start() < x[1] for x in spans):
                continue
            k = mn_hit(m.group(1), m.group(2), m.start(), m.end())
            if k:
                mn_full.add(k)
            spans.append((m.start(), m.end()))
        if mn_full:
            for m in MN_SHORT.finditer(text):
                tn = MN_CH2T.get(m.group(1).upper())
                k = f'{tn}/{m.group(1).upper()}.{m.group(2)}'
                if k in mn_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
    if not year or year >= 1990:
        ct_full, ct_ok = set(), bool(re.search(r'Connecticut|Conn\.|C\.G\.S\.|Conn\. App\.', text))

        def ct_hit(pre, rest, subs, a, b):
            k = f'ct{pre}/{pre}-{rest}'
            if k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            p = subs_path(subs)
            if p:
                h[1].add(p)
            return k
        for m in CT_FULL.finditer(text):
            if m.group('gs') and (not ct_ok or re.search(r'(?:Carolina|Dakota|Georgia|Kansas|Colorado|Nebraska|Vermont|Delaware|Alabama|Massachusetts|Jersey|Indiana|Maine|Hampshire|Maryland|Island|N\.C\.|Ga\.|Mass\.|Ala\.|Ind\.|Kan\.|Neb\.|Colo\.)\s+$', text[max(0, m.start() - 24):m.start()])):
                continue
            k = ct_hit(m.group(2), m.group(3), m.group(4), m.start(), m.end())
            end = m.end()
            if k:
                ct_full.add(k)
            while k:     # "Conn. Gen. Stat. §§ 53a-54a and 53a-55"
                mm = CT_MORE.match(text, end)
                if not mm:
                    break
                k2 = ct_hit(mm.group(1), mm.group(2), mm.group(3), m.start(), mm.end())
                if k2:
                    ct_full.add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        for m in CT_POST.finditer(text):
            if any(x[0] <= m.start() < x[1] for x in spans) or not ct_ok:
                continue
            k = ct_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            if k:
                ct_full.add(k)
            spans.append((m.start(), m.end()))
        if ct_full:
            for m in CT_SHORT.finditer(text):
                k = f'ct{m.group(1)}/{m.group(1)}-{m.group(2)}'
                if k in ct_full and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[k][0] += 1
                    p = subs_path(m.group(3))
                    if p:
                        hits[k][1].add(p)
        pa_full = set()

        def pa_hit(ttl, num, subs, a, b):
            k = f'pa{int(ttl)}/{num}'
            if k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            p = subs_path(subs)
            if p:
                h[1].add(p)
            return k
        for m in PA_FULL.finditer(text):
            k = pa_hit(m.group(1), m.group(2), m.group(3), m.start(), m.end())
            end = m.end()
            if k:
                pa_full.add(k)
            while k:     # "18 Pa.C.S. §§ 2502, 2503 and 2504"
                mm = PA_MORE.match(text, end)
                if not mm:
                    break
                k2 = pa_hit(m.group(1), mm.group(1), mm.group(2), m.start(), mm.end())
                if k2:
                    pa_full.add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        if pa_full:
            for m in PA_SHORT.finditer(text):
                tt = [k for k in pa_full if k.split('/')[1] == m.group(1)]
                if len(tt) == 1 and not any(x[0] <= m.start() < x[1] for x in spans):
                    hits[tt[0]][0] += 1
                    p = subs_path(m.group(2))
                    if p:
                        hits[tt[0]][1].add(p)
    # New York: a bare "§ 125.25" counts only when the opinion cited exactly one New York law's 125.25 in full
    if not year or year >= 1938:
        for pat in (NY_CONST, NY_CONST2, NY_CONST3):
            for m in pat.finditer(text):
                if m.group('ed') and m.group('ed') != '1938':
                    continue     # an earlier constitution
                k = f"nycons/{m.group('rom')}-{m.group('sec').lower()}"
                if k not in keys or any(x[0] <= m.start() < x[1] for x in spans):
                    continue
                h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
                h[0] += 1
                spans.append((m.start(), m.end()))
                p = subs_path(m.group('subs'))
                if p:
                    h[1].add(p)
    if not year or year >= 1990:
        ny_full = collections.defaultdict(set)

        def ny_hit(code, num, subs, a, b):
            k = f'ny{code.lower()}/{norm_sec(num).lower()}'
            if k not in keys or any(x[0] <= a < x[1] for x in spans):
                return None
            h = hits.setdefault(k, [0, set(), (a, b)])
            h[0] += 1
            p = subs_path(subs)
            if p:
                h[1].add(p)
            return k
        for m in NY_FULL.finditer(text):
            code = next(c for c in NY_NAME if m.group(c))
            if not (m.group('sym') or m.group('rule')) and code not in NY_NOPRE:
                continue
            ed = re.search(r'(1[89]\d\d|20\d\d)', m.group('ed') or '')
            if ed and int(ed.group(1)) < 1990:
                continue
            end = m.end()
            k = ny_hit(code, m.group('num'), m.group('subs'), m.start(), end)
            if k:
                ny_full[norm_sec(m.group('num')).lower()].add(k)
            more_ok = m.group('sym') == '§§' or (m.group('sym') or '').lower().startswith('sections')
            while k:     # "N.Y. Penal Law §§ 125.25, 125.27 and 125.20"
                mm = NY_MORE.match(text, end)
                if not mm or not (mm.group('sym') or more_ok or re.search(r'[.-]', mm.group('num'))):
                    break
                k2 = ny_hit(code, mm.group('num'), mm.group('subs'), m.start(), mm.end())
                if k2:
                    ny_full[norm_sec(mm.group('num')).lower()].add(k2)
                end = mm.end()
            spans.append((m.start(), end))
        for m in NY_POST.finditer(text):
            if any(x[0] <= m.start() < x[1] for x in spans):
                continue
            code = next(c for c in NY_NAME if m.group(c))
            k = ny_hit(code, m.group('num'), m.group('subs'), m.start(), m.end())
            if k:
                ny_full[norm_sec(m.group('num')).lower()].add(k)
            spans.append((m.start(), m.end()))
        if ny_full:
            for m in NY_SHORT.finditer(text):
                ks = ny_full.get(norm_sec(m.group('num')).lower())
                if not ks or len(ks) != 1 or any(x[0] <= m.start() < x[1] for x in spans):
                    continue
                if re.search(r'(?:U\.\s?S\.\s?C\.(?:\s?A\.)?|C\.F\.R\.|Stat\.|Pub\. L\.[^§]{0,20})\s*$', text[max(0, m.start() - 30):m.start()]):
                    continue
                k = next(iter(ks))
                hits[k][0] += 1
                p = subs_path(m.group('subs'))
                if p:
                    hits[k][1].add(p)
    # Texas: a bare "§ 22.01" counts only when the opinion cited exactly one Texas code's 22.01 in full
    for m in TX_CONST.finditer(text):
        a = m.group(1)
        a = _ROM[int(a)] if a.isdigit() and int(a) < len(_ROM) else a.upper()
        n = re.sub('[–‑]', '-', m.group(2))
        k = next((f'txcons/{a}-{c}' for c in (n, re.sub(r'-([a-z])', r'\1', n), re.sub(r'(\d)([a-z])', r'\1-\2', n)) if f'txcons/{a}-{c}' in keys), None)
        if not k:
            continue
        h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
        h[0] += 1
        spans.append((m.start(), m.end()))
        p = subs_path(m.group(3))
        if p:
            h[1].add(p)
    if not year or year >= 1994:
        tx_full = collections.defaultdict(set)
        for m in TX_FULL.finditer(text):
            code = next(c for c in TX_CODES if m.group(c))
            ed = re.search(r'(1[89]\d\d)', m.group('ed') or '')
            if (ed and int(ed.group(1)) < 1994) or (m.group('art') and code != 'CR'):
                continue
            k = f'tx{code.lower()}/{m.group("num")}'
            if k not in keys:
                continue
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            spans.append((m.start(), m.end()))
            p = subs_path(m.group('subs'))
            if p:
                h[1].add(p)
            tx_full[m.group('num')].add(k)
        if tx_full:
            for m in TX_SHORT.finditer(text):
                ks = tx_full.get(m.group(1))
                if ks and len(ks) == 1 and not any(x[0] <= m.start() < x[1] for x in spans):
                    k = next(iter(ks))
                    hits[k][0] += 1
                    p = subs_path(m.group(2))
                    if p:
                        hits[k][1].add(p)
    rule_full = collections.defaultdict(set)
    for m in RULE_FULL.finditer(text):
        t, setn = RULE_SET[m.group(1)]
        k = f'{t}/{setn}-{m.group(2)}'
        if k in keys and not (year and year < TITLE_FROM.get(t, 0)):
            h = hits.setdefault(k, [0, set(), (m.start(), m.end())])
            h[0] += 1
            p = subs_path(m.group(3))
            if p:
                h[1].add(p)
            rule_full[m.group(2)].add(k)
    if full_by_num:
        for m in SHORT.finditer(text):
            sec = norm_sec(m.group(1))
            ts = full_by_num.get(sec)
            if not ts or len(ts) != 1:
                continue
            # skip the full cites themselves ("42 U.S.C. § 1983" already counted)
            if any(x[0] <= m.start() < x[1] for x in spans):
                continue
            if re.search(r'U\.\s?S\.\s?C\.(?:\s?A\.)?\s*$', text[max(0, m.start() - 14):m.start()]):
                continue
            k = f'{next(iter(ts))}/{sec}'
            hits[k][0] += 1
            p = subs_path(m.group(2))
            if p:
                hits[k][1].add(p)
    if rule_full:
        for m in RULE_SHORT.finditer(text):
            ks = rule_full.get(m.group(1))
            if not ks or len(ks) != 1:
                continue
            if re.search(r'P\.\s*$|Evid\.\s*$', text[max(0, m.start() - 8):m.start()]):
                continue
            k = next(iter(ks))
            hits[k][0] += 1
            p = subs_path(m.group(2))
            if p:
                hits[k][1].add(p)
    tq_scan(text, year, keys, hits, spans)
    return hits


def clean_html(t):
    return html.unescape(TAGS.sub(' ', t or ''))


def op_bit(kind):
    kind = (kind or '').lower()
    for k, v in OP_BIT.items():
        if k in kind:
            return v
    return 1


def process(texts, year, keys):
    """texts: [(kind, text)] for one decision -> {key: [mentions, subs, bits, snippet]}"""
    whole = collections.defaultdict(lambda: [0, set(), 0, None])
    for kind, text in texts:
        if not text:
            continue
        h = scan(text, year, keys)
        bit = op_bit(kind)
        for k, (n, subs, span) in h.items():
            w = whole[k]
            w[0] += n
            w[1] |= subs
            w[2] |= bit
            if w[3] is None or (bit == 1 and not (w[2] & 1 and w[3][0] == 1)):
                if w[3] is None or bit == 1:
                    w[3] = (bit, sentence(text, *span))
    return {k: [v[0], sorted(v[1])[:24], v[2], v[3][1] if v[3] else ''] for k, v in whole.items()}


# ---------------------------------------------------------------- workers
KEYS = None


def init(keys):
    global KEYS
    KEYS = keys


def work_circuit(args):
    path, want = args
    out = {}
    with open(path, encoding='utf-8') as f:
        by = collections.defaultdict(list)
        for line in f:
            try:
                r = json.loads(line)
            except Exception:
                continue
            cid = int(r.get('cluster') or 0)
            if cid in want:
                by[cid].append((r.get('type') or '', clean_html(r.get('text'))))
    for cid, texts in by.items():
        res = process(texts, int(want[cid][:4]), KEYS)
        if res:
            out[cid] = res
    return out


def work_sc(args):
    kind, payload = args
    out = {}
    if kind == 'r2':
        for p in payload:
            try:
                s = open(p, encoding='utf-8').read()
                cid = re.search(r'OPINIONS\["([^"]+)"\]', s).group(1)
                o = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
            except Exception:
                continue
            texts = []
            for op in o.get('ops', []):
                ps = []
                for para in op.get('p', []):
                    ps.append(para if isinstance(para, str) else ' '.join(x for x in para if isinstance(x, str)))
                texts.append((op.get('k') or '', clean_html('\n'.join(ps))))
            y = re.match(r'(?:scdb/)?(\d{4})', cid)   # scdb/1903-040 too
            res = process(texts, int(y.group(1)) if y else 0, KEYS)
            if res:
                out[cid] = res
    else:
        path, cap_site, skip = payload
        for rec in json.load(gzip.open(path, 'rt', encoding='utf-8')):
            cid = cap_site.get(rec['id'])
            if not cid or cid in skip:
                continue
            texts = [(o['type'], o['text']) for o in rec['ops']]
            res = process(texts, int((rec.get('date') or '0')[:4] or 0), KEYS)
            if res:
                out[cid] = res
    return out


def write_js(path, var, key, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]=' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';')


def cite_path(t, key, chunk=0):
    # Windows stores the part after a colon as an NTFS stream. Keep the logical
    # key in the JS payload and make only the on-disk component portable.
    name = key.replace('~', '~~').replace(':', '~3A')
    return f'{RAW}/cites/{t}/{name}' + (f'.{chunk}' if chunk else '') + '.js'


def recover_streams():
    """One-time migration on the original Windows volume, without removing streams."""
    with open(f'{OUTD}/cc.js', encoding='utf-8') as f:
        cc = json.JSONDecoder().raw_decode(f.read().split('window.USC_CC=', 1)[1])[0]
    total = 0
    for k, counts in cc.items():
        t, key = k.split('/', 1)
        if ':' not in key:
            continue
        def recover(i):
            dest = cite_path(t, key, i)
            src = dest if os.path.isfile(dest) else f'{RAW}/cites/{k}' + (f'.{i}' if i else '') + '.js'
            expected = k if not i else f'{k}/{i}'
            with open(src, encoding='utf-8') as f:
                raw = f.read()
            if '[' + json.dumps(expected) + ']=' not in raw[:240]:
                raise ValueError(f'Unexpected key in {src}')
            obj = json.loads(raw.split(']=', 1)[1].strip().rstrip(';'))
            if not i and len(obj['rows']) != sum(counts):
                raise ValueError(f'Incorrect decision count in {src}')
            if dest != src:
                write_js(dest, 'USC_CS' if i else 'USC_C', expected, obj)
            return obj
        for i in range(1, recover(0)['chunks']):
            recover(i)
        total += 1
    print(total, 'portable citation files verified')


def main():
    if '--recover-streams' in sys.argv:
        return recover_streams()
    if '--upload' in sys.argv:
        import r2_statutes_sync; r2_statutes_sync.main(['cites', 'bycase', 'data'])   # gzipped, to the "statutes" bucket
        return
    if ADD and not {a[:2] if a.endswith('cons') else a for a in ADD} <= TQ_MAP.keys() | set(_jur_keys()):
        raise ValueError('Build the requested state outlines first')
    keys = code_keys()
    print(len(keys), 'code keys', flush=True)
    # circuit index
    circ = {}
    for p in glob.glob('docs/data/circuit-index/*.js'):
        court = os.path.basename(p).split('-')[0]
        for e in load_js(p):
            if not str(e['i']).isdigit():
                continue   # daily RSS entries (no bulk text yet); picked up after the next bulk dump
            circ[int(e['i'])] = (court, e.get('d') or '', e.get('n') or '', e.get('c') or '', 1 if e.get('cn') else 0)
    want_by_court = collections.defaultdict(dict)
    for cid, v in circ.items():
        want_by_court[v[0]][cid] = v[1] or '0000'
    jobs = []
    for p in sorted(glob.glob('data/raw/circuits/op/*.jsonl')):
        court = os.path.basename(p).split('-')[0]
        if want_by_court.get(court):
            jobs.append((p, want_by_court[court]))
    # Supreme Court
    sc = load_js('docs/data/scotus.js')['cases']
    scm = {c['id']: c for c in sc}
    r2 = sorted(glob.glob('data/raw/op_r2/*.js'))
    import build_case_impact as bci
    cap_site = {}
    for sid, rec in bci.match(sc, bci.load_cap()).items():
        cap_site.setdefault(rec['id'], sid)
    r2ids = set()
    for p in r2:
        with open(p, encoding='utf-8') as f:
            m = re.search(r'OPINIONS\["([^"]+)"\]', f.read(300))
        if m:
            r2ids.add(m.group(1))
    sc_jobs = [('r2', r2[i:i + 400]) for i in range(0, len(r2), 400)]
    sc_jobs += [('cap', (p, cap_site, r2ids)) for p in sorted(glob.glob('data/raw/cap/text/*.json.gz'))]
    print(len(jobs), 'circuit files,', len(circ), 'circuit decisions;', len(r2), 'mirrored SC opinions +', len(sc_jobs) - (len(r2) + 399) // 400, 'CAP volumes', flush=True)
    res_c, res_s = {}, {}
    with Pool(min(8, max(2, (os.cpu_count() or 4) - 4)), initializer=init, initargs=(keys,)) as pool:
        for i, r in enumerate(pool.imap_unordered(work_sc, sc_jobs)):
            res_s.update(r)
        print('Supreme Court decisions citing the Code:', len(res_s), flush=True)
        for i, r in enumerate(pool.imap_unordered(work_circuit, jobs)):
            res_c.update(r)
            if i % 100 == 0:
                print(f'  circuit files {i}/{len(jobs)}, decisions so far {len(res_c)}', flush=True)
    print('circuit decisions citing the Code:', len(res_c), flush=True)
    # subsections must exist in the section's text: keep the longest real prefix of each cited path ("(e)(l)" -> (e))
    anchors = collections.defaultdict(set)
    for p in glob.glob(f'{RAW}/shards/*/*.js'):
        t = os.path.basename(os.path.dirname(p))
        if ADD and not in_add(t):
            continue
        for key, sec in load_js(p).items():
            for b in sec.get('b', []):
                if b[1]:
                    parts = b[1].split("/")
                    for i in range(1, len(parts) + 1):
                        anchors[f"{t}/{key}"].add("/".join(parts[:i]))
    def fix_subs(k, subs):
        A, out = anchors.get(k, set()), []
        for s in subs:
            parts = s.split('/')
            while parts and '/'.join(parts) not in A:
                parts.pop()
            if parts and '/'.join(parts) not in out:
                out.append('/'.join(parts))
        return sorted(out)[:8]
    for res in (res_s, res_c):
        for hits in res.values():
            for k, v in hits.items():
                v[1] = fix_subs(k, v[1])
    # invert to per-section rows
    per = collections.defaultdict(list)
    bycase = collections.defaultdict(dict)
    for cid, hits in res_s.items():
        c = scm.get(cid)
        if not c:
            continue
        g = 'sc-' + cid.split('/')[0]
        bycase[g][cid] = sorted([[k, v[0]] for k, v in hits.items()], key=lambda x: -x[1])
        for k, v in hits.items():
            per[k].append(['sc', cid, c.get('dec') or '', c.get('n') or '', c.get('cite') or c.get('c') or '', v[0], v[1], v[2], 1 if c.get('con') else 0, v[3]])
    for cid, hits in res_c.items():
        court, d, n, cite, cn = circ[cid]
        g = f'{court}-{d[:4]}'
        bycase[g][str(cid)] = sorted([[k, v[0]] for k, v in hits.items()], key=lambda x: -x[1])
        for k, v in hits.items():
            per[k].append([court, cid, d, n, cite, v[0], v[1], v[2], cn, v[3]])
    import shutil
    for sub in (() if ADD else ('cites', 'bycase')):
        if os.path.isdir(f'{RAW}/{sub}'):
            shutil.rmtree(f'{RAW}/{sub}')
    cc = {}
    if ADD:
        # Retain all other jurisdictions and their case links on incremental builds.
        with open(f'{OUTD}/cc.js', encoding='utf-8') as f:
            previous = f.read()
        counts = json.JSONDecoder().raw_decode(previous.split('window.USC_CC=', 1)[1])[0]
        cc.update((k, v) for k, v in counts.items() if not in_add(k.split('/')[0]))
        for k, heading, *_ in json.loads(previous.split('window.USC_TOP=', 1)[1].strip().rstrip(';')):
            keys.setdefault(k, heading)
        for path in glob.glob(f'{RAW}/bycase/*.js'):
            g = os.path.basename(path)[:-3]
            old = load_js(path)
            if g not in bycase and not any(in_add(k.split('/')[0]) for rows in old.values() for k, _ in rows):
                continue
            for cid, rows in old.items():
                kept = [row for row in rows if not in_add(row[0].split('/')[0])]
                merged = kept + bycase[g].get(cid, [])
                if merged:
                    bycase[g][cid] = sorted(merged, key=lambda row: -row[1])
    for k, rows in per.items():
        rows.sort(key=lambda r: (r[0] != 'sc', -r[5], -int(r[2][:4] or 0)))
        t, key = k.split('/', 1)
        sn = [r[-1] for r in rows]
        rows = [r[:-1] for r in rows]
        chunks = (len(rows) + CHUNK - 1) // CHUNK
        write_js(cite_path(t, key), 'USC_C', k, {'rows': rows, 'sn': sn[:CHUNK], 'chunks': chunks})
        for i in range(1, chunks):
            write_js(cite_path(t, key, i), 'USC_CS', f'{k}/{i}', sn[i * CHUNK:(i + 1) * CHUNK])
        cc[k] = [sum(1 for r in rows if r[0] == 'sc'), sum(1 for r in rows if r[0] != 'sc')]
    for g, m in bycase.items():
        write_js(f'{RAW}/bycase/{g}.js', 'USC_BC', g, m)
    with open(f'{OUTD}/cc.js', 'w', encoding='utf-8', newline='\n') as f:
        top = sorted(cc, key=lambda k: -(cc[k][0] * 5 + cc[k][1]))[:60]
        import time
        f.write(f'window.USC_CV="{time.strftime("%Y%m%d%H%M")}";window.USC_CC=' + json.dumps(cc, separators=(',', ':')) + ';window.USC_TOP='
                + json.dumps([[k, keys.get(k, ''), cc[k][0], cc[k][1]] for k in top], ensure_ascii=False, separators=(',', ':')) + ';')
    tot = sum(len(v) for v in per.values())
    print(f'{len(per)} sections and rules cited; {tot} citing references; {len(res_s)} Supreme Court and {len(res_c)} circuit decisions')
    if '--sample' in sys.argv:
        n = int(sys.argv[sys.argv.index('--sample') + 1])
        allrows = [(k, r) for k, rows in per.items() for r in rows]
        random.seed(7)
        for k, r in random.sample(allrows, min(n, len(allrows))):
            print(f'--- {k}  [{r[0]} {r[1]} {r[2]}] {r[3][:60]}  m={r[5]} subs={r[6]}')
            print('    ' + r[9][:400])
        with open(f'{RAW}/sample.json', 'w', encoding='utf-8') as f:
            json.dump([[k, r] for k, r in random.sample(allrows, min(n, len(allrows)))], f, ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
