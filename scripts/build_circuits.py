"""Circuit courts, phase 2 (PLANS/circuit-courts.md): CourtListener court-of-appeals opinions -> constitutional filter, opinion
reader shards, site index files. Input is what scripts/circuit_bulk.py writes (data/raw/circuits/clusters.jsonl and op/<court>-<year>.jsonl).

  python scripts/build_circuits.py --flag             constitutional-relevance filter -> data/raw/circuits/flags.json (incremental per court-year file)
  python scripts/build_circuits.py --sample 200       random sample of decisions with matched snippets -> data/raw/circuits/flag_sample.md (for hand checking)
  python scripts/build_circuits.py --shards [--force] opinion reader shards data/raw/circuits/shards/<court>/<year>/<cluster>.js (+ meta/)
  python scripts/build_circuits.py --index            docs/data/circuit-index/<court>-<year>.js, docs/data/circuits.js, docs/data/circuit-sc-cites.js
  python scripts/build_circuits.py --merge-daily      add circuit_daily.py's new feed opinions to the published index as it stands (no bulk files needed)
  python scripts/build_circuits.py --upload           gzip the shards to r2:opinions/circuit/op/ (r2_opinions_sync.py) (write only; the owner's runner starts it)
  python scripts/build_circuits.py --all              flag, shards, index, upload in order (resumable; run detached)
Options: --root DIR (default data/raw/circuits), --docs-data DIR (default docs/data), --workers N (default 4), --limit N (first N court-year
files, for tests), --seed N. Run from the repo root. Opinion text is public domain (Free Law Project CourtListener data).
"""
import argparse, collections, datetime, glob, html, json, os, random, re, subprocess, sys, time, shutil
from html.parser import HTMLParser
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_opinions as b  # noqa: E402
import pdftext  # noqa: E402

# Opinions CourtListener holds as PDF text (<pre>, a third of the corpus): one text run per opinion (citation links between the
# <pre> pieces stay in it), page furniture dropped, paragraphs and words rebuilt, footnotes separated (scripts/pdftext.py).
# LC_PDF_REBUILD=0 restores the old line-block reading.
PDF_REBUILD = os.environ.get('LC_PDF_REBUILD', '1') != '0'   # owner approved Dec 8 2026

ROOT = 'data/raw/circuits'
DOCS = 'docs/data'
PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RCLONE = os.path.join(os.path.dirname(PARENT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
if not os.path.exists(RCLONE):   # elsewhere (e.g. the GitHub Actions refresh): rclone on PATH, remote "r2" set by RCLONE_CONFIG_R2_* variables
    RCLONE = shutil.which('rclone') or 'rclone'
REMOTE = 'r2:opinions/circuit/op'
SRC = 'CourtListener (Free Law Project); opinion text public domain'
DUMP = 'CourtListener bulk data (Free Law Project), 2026-09-30 dump'
RULES = 6                      # bump when the filter changes: flags.json is then recomputed
# non-precedential dispositions that CourtListener files as Published (Ninth Circuit memoranda, Fourth Circuit unpublished per curiams)
UNPUB = re.compile(r'^\W*MEMORANDUM\b|Unpublished opinions are not binding precedent|NOT FOR PUBLICATION|NOT PRECEDENTIAL|NON-?PRECEDENTIAL', re.I)
THRESH = 2.0
# Owner, Dec 7 2026: "as many circuit cases as possible, conlaw or not". Every published decision on file is built and indexed;
# the constitutional filter now only marks entries ('cn': 1) for the site's "Constitutional only" filter.
WIDE = True
REVIEWED = 'data/raw/lowercourts/reviewed.json'   # cluster id -> [site Supreme Court case id, SCDB disposition] (scotus_lower.py)


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


# ---------------------------------------------------------------- files

def op_files(root):
    """{court-year: path}; a finished .jsonl wins over a .part still being written."""
    out = {}
    for p in sorted(glob.glob(os.path.join(root, 'op', '*.jsonl.part')) + glob.glob(os.path.join(root, 'op', '*.jsonl'))):
        k = os.path.basename(p).split('.')[0]
        if k not in out or p.endswith('.jsonl'):
            out[k] = p
    return out


def read_ops(path):
    """Opinion rows, line by line; a truncated last line of a .part file is skipped."""
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if not line.endswith('\n') and path.endswith('.part'):
                break
            try:
                yield json.loads(line)
            except ValueError:
                continue


def atomic_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(path + '.tmp', path)


def load_clusters(root):
    keep = ('id', 'date_filed', 'case_name', 'case_name_short', 'judges', 'disposition', 'citation_count', 'court', 'docket_number',
            'appeal_from', 'panel', 'cites')
    out = {}
    p = os.path.join(root, 'clusters.jsonl')
    if not os.path.exists(p):
        return out
    for line in open(p, encoding='utf-8'):
        try:
            c = json.loads(line)
        except ValueError:
            continue
        out[str(c['id'])] = {k: c.get(k) for k in keep}
    return out


# ---------------------------------------------------------------- site Supreme Court cases

_SC = {}


def load_sc():
    """cite -> site case id (unique cites only), and the set of ids the site tags as constitutional (con)."""
    if _SC:
        return _SC
    cases = b.load_js('docs/data/scotus.js', 'cases')
    cit = collections.defaultdict(list)
    for c in cases:
        if c.get('cit') and not c.get('sp'):
            cit[b.norm_cite(c['cit'])].append(c['id'])
    _SC['by_cit'] = {k: v[0] for k, v in cit.items() if len(v) == 1 and not k.startswith('___') and re.match(r'^\d{1,3} (?:U\.S\.|S\. Ct\.) \d{1,4}$', k)}
    _SC['con'] = {c['id'] for c in cases if c.get('con')}
    return _SC


# U.S. Reports, and S. Ct. for recent decisions the site cites that way (Bruen is 142 S. Ct. 2111 on the site)
RX_US = re.compile(r'\b(\d{1,3}) (U\. ?S\.|S\. ?Ct\.) (\d{1,4})\b')

# ---------------------------------------------------------------- the constitutional filter

ORD = b.ORD
ORDN = {o: i + 1 for i, o in enumerate(ORD)}
ROMV = {'I': 1, 'V': 5, 'X': 10, 'L': 50}


def roman(s):
    n = 0
    for i, ch in enumerate(s):
        v = ROMV.get(ch, 0)
        n += -v if i + 1 < len(s) and ROMV.get(s[i + 1], 0) > v else v
    return n


_CONTRACT_DET = r"(?:the |that |this |our |its |their |his |her |a |an |each |such |said |any )?"
_CONTRACT_WORDS = r"(?:[A-Za-z0-9&.,'’()/:-]+ ){0,6}"
_CONTRACT_LOWER = (
    r"leases?|subleases?|subcontracts?|contracts?|indentures?|mortgages?|"
    r"(?:credit|loan|operating|purchase|sale|repurchase|settlement|lease|master|trust|"
    r"employment|partnership|stock purchase|asset purchase|merger|license|subcontract)\s+agreements?|"
    r"master\s+leases?"
)
_CONTRACT_CORE = (
    r"Agreements?|Leases?|Subleases?|Contracts?|Plans?|Credit|Loans?|Notes?|Declarations?|Indentures?|"
    r"Trusts?|Mortgages?|Settlements?|Complaints?|Petitions?|Liens?|Deeds?|PSPAs?|Compacts?|Exhibits?|"
    r"Schedules?|Addend(?:a|um)|Covenants?|Facilit(?:y|ies)|Guarant(?:y|ies)|Guarantees?|Stipulations?|"
    r"Warrants?|Licenses?|Subcontracts?|APA|MOU|PSA|SPA|MSA|" + _CONTRACT_LOWER
)
_CONTRACT_GOV = r"Policies|Policy|Orders?|Bylaws|Charters?|Ordinances?|Codes?|Statutes?|Acts?|Rules?"
_CONTRACT_DIRECT = (
    r"Agreements?|Leases?|leases?|Subleases?|subleases?|Contracts?|Complaints?|Indentures?|Addend(?:a|um)|Schedules?|"
    r"Exhibits?|Subcontracts?|PSPAs?|Compacts?"
)
_CONTRACT_PRE_TAIL = (
    r"(?:,?\s+|[\"”’)\]]{1,2}\s+)(?:to|of) " + _CONTRACT_DET + _CONTRACT_WORDS + r"(?:" + _CONTRACT_CORE + r")\b"
    r"| (?:" + _CONTRACT_DIRECT + r")\b"
    r"|,?\s+(?:dated\b|effective as of\b|executed (?:on|by|between)\b|entered into\b)"
    r"|\s+(?:thereto|hereto)\b"
)
_RX_CONTRACT_TAIL = re.compile(_CONTRACT_PRE_TAIL)
_RX_GOV_TAIL = re.compile(r"(?:,?\s+|[\"”’)\]]{1,2}\s+)(?:to|of) " + _CONTRACT_DET + _CONTRACT_WORDS + r"(?:" + _CONTRACT_GOV + r")\b")
_RX_CONST_APPLY = re.compile(
    r"\b(?:appli(?:cation|cability)|extension|relat(?:ion|ionship)|relevan(?:ce|t)|reach|scope|effect|impact|"
    r"interaction|interplay) of (?:the )?$"
)
_RX_PRE_POSS = re.compile(
    r"\b(?:Agreement|[Ll]ease|[Ss]ublease|[Cc]ontract|[Ss]ubcontract|Plan|PSPAs?|Trust|Complaint|Petition|Compact|Policy|[Ii]ndenture|"
    r"Loan|Credit|Settlement|Declaration|[Mm]ortgage|Charter|Facilit(?:y|ies)|Bylaws|Ordinance)s?(?:['’]s|['’])\s+$"
)
_CLAUSE_SEP = re.compile(r"[;?!]\s+|\n|" + b.SENT.pattern)
_RX_CONST_ANCHOR_TAIL = re.compile(
    r"(?:,?\s+|[\"”’)\]]{1,2}\s+)(?:to|of|in)\s+(?:the\s+)?(?:(?:United States|U\. ?S\.|Federal|federal)\s+[Cc]onstitution|Constitution(?:\s+of\s+the\s+United\s+States)?)\b"
    r"|(?:,\s*|\s+)(?:of\s+the\s+)?U\. ?S\. ?Const\b\.?"
)
_RX_CONST_ANCHOR_PRE = re.compile(
    r"\b(?:(?:(?:United States|U\. ?S\.|Federal|federal)\s+)?[Cc]onstitution(?:'s|’s)|U\. ?S\. ?Const\.?(?:\s*,)?\s+(?:amend\.?|Amendment))\s+$"
)
_RX_AMD_ORD = re.compile(r"\b(" + '|'.join(ORD) + r") Amendment\b")
_ORD_CONST_CUES = {
    'First': r"free speech|freedom of speech|free exercise|establishment clause|freedom of religion|free press|petition clause|prior restraint",
    'Second': r"keep and bear arms|\bbear arms\b|firearms?|guns?|rifles?|handguns?|Heller|Bruen|McDonald|Rahimi|militia",
    'Third': r"quartering|quartered|soldiers?|troops|Griswold|penumbra",
    'Fourth': r"search(?:es)? and seizures?|unreasonable search|warrantless|probable cause|exclusionary rule",
    'Fifth': r"due process|double jeopardy|self-incrimination|Miranda|takings clause|just compensation|grand jury",
    'Sixth': r"confrontation clause|right to counsel|ineffective assistance|speedy trial|impartial jury|compulsory process",
    'Seventh': r"civil jury|jury trial in civil",
    'Eighth': r"cruel and unusual|excessive bail|excessive fines",
    'Ninth': r"unenumerated rights|Griswold",
    'Tenth': r"reserved to the states|anti-commandeering|state sovereignty",
    'Eleventh': r"sovereign immunity|Ex parte Young",
    'Thirteenth': r"slavery|involuntary servitude",
    'Fourteenth': r"due process|equal protection|privileges or immunities|incorporat",
}


def _sentence_head(t, st):
    chunk = t[max(0, st - 120):st]
    last = 0
    for m in _CLAUSE_SEP.finditer(chunk):
        last = m.end()
    return chunk[last:]


def _sentence_tail(t, end):
    chunk = t[end:min(len(t), end + 220)]
    m = _CLAUSE_SEP.search(chunk)
    return chunk[:m.start()] if m else chunk


def _has_const_anchor(t, st, end):
    if _RX_CONST_ANCHOR_TAIL.match(_sentence_tail(t, end)):
        return True
    return bool(_RX_CONST_ANCHOR_PRE.search(_sentence_head(t, st)))


def is_contract_amendment(t, st, end):
    """True when '<Ordinal> Amendment' at t[st:end] names an amendment to a contract, lease, plan, complaint, etc."""
    if _has_const_anchor(t, st, end):
        return False
    head = _sentence_head(t, st)
    tail = _sentence_tail(t, end)
    if _RX_CONTRACT_TAIL.match(tail):
        return True
    if _RX_PRE_POSS.search(head):
        return True
    if _RX_GOV_TAIL.match(tail) and not _RX_CONST_APPLY.search(head):
        return True
    return False


def contract_ordinals(t):
    """Ordinals explicitly introduced as contract/lease/instrument amendments in `t`."""
    out = set()
    if 'Amendment' not in t:
        return out
    for m in _RX_AMD_ORD.finditer(t):
        if is_contract_amendment(t, m.start(1), m.end()):
            out.add(m.group(1))
    return out


def _has_ord_const_cue(t, st, end, ord_word):
    if _has_const_anchor(t, st, end):
        return True
    ctx = t[max(0, st - 250):min(len(t), end + 250)]
    if re.search(
        r"\b" + ord_word + r" Amendment(?:'s|’s)?\s+(?:right|rights|claim|claims|protection|protections|guarantee|"
        r"guarantees|privilege|challenge|challenges|retaliation|doctrine|jurisprudence|scrutiny|clause|Clause|"
        r"prohibition|principle|liberty|freedom|violations?)\b"
        r"|(?:U\. ?S\. ?Const(?:itution)?\.?(?:\s*,)?\s+(?:amend\.?|Amendment)\b|Constitution(?:'s|’s)?\s+" + ord_word + r" Amendment)",
        ctx,
    ):
        return True
    cue = _ORD_CONST_CUES.get(ord_word)
    return bool(cue and re.search(r"\b(?:" + cue + r")\b", ctx, re.I))


# (name, regex, weight, kind, clause id(s)); kind 'S' strong, 'W' weak (capped), 'J' section 1983 (only with something else)
NAMED = [
    ('amd', r"\b(" + '|'.join(ORD) + r") Amendment\b", 1.0, 'S', None),
    ('usconst', r"\bU\. ?S\. ?Const(?:itution)?\b\.?", 1.0, 'S', None),
    ('fedconst', r"\b(?:United States|U\.S\.|Federal|federal) Constitution\b", 1.0, 'S', ()),
    ('dpc', r"\b[Dd]ue [Pp]rocess [Cc]lause", 1.0, 'S', 'dp'),
    ('epc', r"\b[Ee]qual [Pp]rotection [Cc]lause", 1.0, 'S', ('am14s1',)),
    ('commerce', r"\b(?:dormant )?Commerce Clause", 1.0, 'S', ('a1s8c3',)),
    ('estab', r"\bEstablishment Clause", 1.0, 'S', ('am1',)),
    ('freeex', r"\bFree Exercise Clause|\bFree Speech Clause|\bFree Press Clause|\bPetition Clause", 1.0, 'S', ('am1',)),
    ('confront', r"\bConfrontation Clause", 1.0, 'S', ('am6',)),
    ('takings', r"\bTakings Clause|\bJust Compensation Clause", 1.0, 'S', ('am5',)),
    ('supremacy', r"\bSupremacy Clause", 1.0, 'S', ('a6c2',)),
    ('expost', r"\bEx Post Facto\b", 1.0, 'S', ('a1s9c3',)),
    ('jeop', r"\bDouble Jeopardy\b", 1.0, 'S', ('am5',)),
    ('cruel', r"\b[Cc]ruel and [Uu]nusual|\bExcessive Fines Clause", 1.0, 'S', ('am8',)),
    ('bor', r"\bBill of Rights\b", 1.0, 'S', ()),
    ('contracts', r"\bContracts Clause", 1.0, 'S', ('a1s10c1',)),
    ('appoint', r"\bAppointments Clause", 1.0, 'S', ('a2s2c2',)),
    ('pi', r"\bPrivileges (?:or|and) Immunities Clause", 1.0, 'S', ('am14s1',)),
    ('susp', r"\bSuspension Clause", 1.0, 'S', ('a1s9c2',)),
    ('spend', r"\bSpending Clause", 1.0, 'S', ('a1s8c1',)),
    ('nec', r"\bNecessary and Proper Clause", 1.0, 'S', ('a1s8c18',)),
    ('selfinc', r"\bSelf-Incrimination Clause", 1.0, 'S', ('am5',)),
    ('standing', r"\bArticle III\b[^.;]{0,80}\bstanding\b|\bstanding\b[^.;]{0,60}\bArticle III\b", 1.0, 'S', ('a3s2c1',)),
    ('search', r"\bunreasonable (?:searches|search|seizures|seizure)\b|\bsearch(?:es)? and seizures?\b|\bwarrantless (?:search|arrest)", 0.5, 'W', ('am4',)),
    # not Tex. Dep't of Parks & Wildlife v. Miranda, 133 S.W.3d 217, the pleading rule Texas courts cite in immunity cases
    ('miranda', r"(?<!Wildlife v\. )\bMiranda\b(?!\s*,?\s*133 S)|\bself-incrimination\b", 0.5, 'W', ('am5',)),
    ('ineff', r"\bineffective assistance of counsel\b|\bright to counsel\b", 0.5, 'W', ('am6',)),
    ('speech', r"\bfreedom of speech\b|\bfree speech\b|\bfreedom of religion\b|\bfree exercise of religion\b", 0.5, 'W', ('am1',)),
    ('coc', r"\b[Cc]ases? or [Cc]ontroversies\b", 0.5, 'W', ('a3s2c1',)),
    ('theconst', r"\b[Tt]he Constitution\b", 0.5, 'W', ()),
    ('constus', r"\bConstitution of the United States\b", 0.5, 'W', ()),
    ('unconst', r"\b[Uu]nconstitutional(?:ly)?\b", 0.5, 'W', ()),
    ('conspec', r"\bconstitutional (?:rights?|violations?|claims?|challenges?|questions?|issues?|guarantees?|protections?|injur(?:y|ies)|"
                r"infirmit(?:y|ies)|deprivations?|limits|limitations|authority|minimum|command)\b", 0.5, 'W', ()),
    ('dpbare', r"\b[Dd]ue [Pp]rocess\b(?! [Cc]lause)", 0.5, 'W', 'dp'),
    ('epbare', r"\b[Ee]qual [Pp]rotection\b(?! [Cc]lause)", 0.5, 'W', ('am14s1',)),
    ('qi', r"\b[Qq]ualified [Ii]mmunity\b|\bBivens\b", 0.5, 'W', ()),
    ('s1983', r"\b42 U\. ?S\. ?C\. ?§+ ?1983\b|(?<!\w)§ ?1983\b|\bSection 1983\b", 0.5, 'J', ()),
]
# no leading \b / optional prefix in the alternatives: sre then skips straight to candidate first characters (10x faster); the word
# boundary is checked in analyze()
def _nolead(r):
    return r[2:] if r.startswith('\\b') else r


RX_ALL = re.compile('|'.join(f'(?P<{n}>{_nolead(r)})' for n, r, *_ in NAMED))
RX_SECOF = re.compile(r"(?:§|[Ss]ection) ?(\d) of (?:the )?$")
# the big alternation above is slow (~1 MB/s); a cheap anchor scan finds where any of its patterns can occur and it only runs on windows
RX_ANCHOR = re.compile(r"Amendment|onstitution|S\. ?Const|Clause|[Dd]ue [Pp]rocess|[Ee]qual [Pp]rotection|Jeopardy|Ex Post|[Cc]ruel and|Bill of Rights|standing|"
                       r"nreasonable|Miranda|self-incrimination|[Ff]ree speech|[Ff]reedom of|[Ff]ree exercise|ontroversies|1983|ualified [Ii]mmunity|"
                       r"Bivens|ineffective assistance|right to counsel|warrantless|and seizure")


def scan(t):
    """RX_ALL matches, found only in windows around the cheap anchors."""
    spans = []
    for m in RX_ANCHOR.finditer(t):
        s, e = max(0, m.start() - 60), m.end() + 160
        if spans and s <= spans[-1][1]:
            spans[-1][1] = e
        else:
            spans.append([s, e])
    for s, e in spans:
        yield from RX_ALL.finditer(t, s, min(e, len(t)))
INFO = {n: (w, k, c) for n, r, w, k, c in NAMED}
NAMED_LEAD_B = {n: r.startswith('\\b') for n, r, *_ in NAMED}
RX_TAIL = re.compile(r"[ ,]*(?:art(?:icle|s?\.) ?([IVX]+)(?:,? ?(?:§|sec(?:tion|\.)) ?(\d{1,2}))?(?:,? ?cl(?:ause|\.) ?(\d{1,2}))?|amend(?:ments|s?\.) ?([IVXL]+)(?:,? ?(?:§|sec(?:tion|\.)) ?(\d{1,2}))?)")
UNITS = set()
_TAG_INLINE = re.compile(r'</?(?:em|i|b|u|span|a|strong|sup|font)\b[^>]*>')
_PAGENUM = re.compile(r'<page-number[^>]*>[^<]*</page-number>|<span class="star-pagination"[^>]*>[^<]*</span>')


def units():
    if not UNITS:
        UNITS.update(u['id'] for u in b.load_js('docs/data/constitution.js', 'units'))
    return UNITS


def clean_text(raw, fmt=None):
    """HTML (or plain text) -> one line of text: tags stripped, entities decoded, whitespace collapsed."""
    t = raw or ''
    if '<' in t:
        t = _PAGENUM.sub('', t)
        t = _TAG_INLINE.sub('', t)
        t = re.sub(r'<[^>]*>', ' ', t)
    if '&' in t:
        t = html.unescape(t)
    return re.sub(r'\s+', ' ', t)


def _unit_for_const(m, t):
    """'U.S. Const. art. I, § 8, cl. 3' / 'amend. XIV, § 1' -> unit id (or '')."""
    tm = RX_TAIL.match(t, m.end())
    if not tm:
        return ''
    if tm.group(1):
        a = roman(tm.group(1))
        if tm.group(2):
            u = f'a{a}s{tm.group(2)}c{tm.group(3) or 1}'
            return u if u in units() else ''
        return ''
    n = roman(tm.group(4))
    cand = ([f'am{n}s{tm.group(5)}'] if tm.group(5) else []) + [f'am{n}', f'am{n}s1']
    return next((x for x in cand if x in units()), '')


def analyze(t, snip=False):
    """Tallies for one opinion's cleaned text: strong/weak score, clause counts, site Supreme Court cites, optional snippets."""
    sc = load_sc()
    c_ords = contract_ordinals(t)
    strong = weak = n1983 = 0.0
    clauses = collections.Counter()
    dp = 0
    snips = []
    for m in scan(t):
        n = m.lastgroup
        w, kind, cl = INFO[n]
        st = m.start()
        if st and t[st - 1].isalnum() and t[st].isalnum() and NAMED_LEAD_B[n]:
            continue
        if n == 'amd':
            ord_w = t[st:m.end()].split(' Amendment')[0]
            if is_contract_amendment(t, st, m.end()):
                continue
            if ord_w in c_ords and not _has_ord_const_cue(t, st, m.end(), ord_w):
                continue
            k = ORDN[ord_w]
            sm = RX_SECOF.search(t, max(0, st - 30), st)
            sec = sm.group(1) if sm else None
            cand = ([f'am{k}s{sec}'] if sec else []) + [f'am{k}', f'am{k}s1']
            u = next((x for x in cand if x in units()), '')
            if u:
                clauses[u] += 1
        elif n == 'usconst':
            u = _unit_for_const(m, t)
            if u:
                clauses[u] += 1
        elif cl == 'dp':
            dp += 1
        elif cl:
            for u in cl:
                clauses[u] += 1
        if kind == 'S':
            strong += w
        elif kind == 'W':
            weak += w
        else:
            n1983 += 1
        if snip and kind != 'J' and (kind == 'S' or w >= 0.5):
            snips.append((0 if kind == 'S' else 1, m.start(), m.end()))
    cites = collections.Counter()
    for m in RX_US.finditer(t):
        i = sc['by_cit'].get(f"{m.group(1)} {'U.S.' if m.group(2).startswith('U') else 'S. Ct.'} {m.group(3)}")
        if i:
            cites[i] += 1
    out = {'s': strong, 'w': weak, 'j': n1983, 'k': clauses, 'dp': dp, 'sc': cites, 'len': len(t)}
    if snip:
        out['snips'] = pick_snips(t, snips)
    return out


def pick_snips(t, hits, n=3, width=200):
    """Up to n windows around matches, strong matches first, at least `width` characters apart."""
    chosen = []
    for _, s, e in sorted(hits):
        if all(abs(s - c) > width for c in chosen):
            chosen.append(s)
        if len(chosen) >= n:
            break
    return [t[max(0, s - width // 2):s + width // 2].strip() for s in sorted(chosen)]


def merge(a, b2):
    if a is None:
        return b2
    a['s'] += b2['s']; a['w'] += b2['w']; a['j'] += b2['j']; a['dp'] += b2['dp']; a['len'] += b2['len']
    a['k'].update(b2['k']); a['sc'].update(b2['sc'])
    if 'snips' in a or 'snips' in b2:
        a['snips'] = (a.get('snips', []) + b2.get('snips', []))[:3]
    return a


def finalize(a):
    """Cluster tallies -> flag record [constitutional 0/1, score, clause ids, site SC case ids (most cited first), n distinct con SC cases]."""
    weak = min(a['w'], 1.5)
    base = a['s'] + weak
    j = min(a['j'], 2) * 0.5 if base >= 0.5 else 0
    score = round(base + j, 1)
    k = dict(a['k'])
    if a['dp']:   # a bare "due process": Fifth Amendment if the opinion leans federal, else Fourteenth
        k['am5' if a['k'].get('am5', 0) > a['k'].get('am14s1', 0) else 'am14s1'] = k.get('am5' if a['k'].get('am5', 0) > a['k'].get('am14s1', 0) else 'am14s1', 0) + a['dp']
    cl = [u for u, _ in sorted(k.items(), key=lambda x: -x[1])][:8]
    con = load_sc()['con']
    sc = [i for i, _ in a['sc'].most_common(40)]
    ncon = sum(1 for i in sc if i in con)
    # sample check Dec 5 (RULES 3): two con SC cites at score 1.0 let in statutory cases (Quiet Title Act, jurisdiction)
    yes = score >= THRESH or (ncon >= 2 and score >= 1.5) or (ncon >= 4 and score >= 1.0)
    return [1 if yes else 0, score, cl, sc, ncon]


def flag_file(args):
    key, path, snip, only = args
    out, unpub = {}, set()
    for o in read_ops(path):
        cid = str(o.get('cluster'))
        if only is not None and cid not in only:
            continue
        txt = o.get('text') or ''
        if not txt.strip():
            continue
        t = clean_text(txt)
        if UNPUB.search(t[:1500]):      # CourtListener labels some non-precedential dispositions "Published"
            unpub.add(cid)
        out[cid] = merge(out.get(cid), analyze(t, snip))
    res = {cid: (finalize(a), a.get('snips', [])) for cid, a in out.items()}
    for cid in unpub & set(res):
        res[cid][0][0] = 0
    return key, res


def pool(workers):
    return Pool(workers)


def do_flag(root, workers, limit=None):
    fp = os.path.join(root, 'flags.json')
    data = json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else {}
    if data.get('rules') != RULES:
        data = {'rules': RULES, 'files': {}}
    files = op_files(root)
    keys = sorted(files)[:limit] if limit else sorted(files)
    todo = [(k, files[k], False, None) for k in keys if data['files'].get(k, {}).get('size') != os.path.getsize(files[k])]
    log('flag:', len(keys), 'court-year files,', len(todo), 'to do')
    sizes = {k: os.path.getsize(files[k]) for k in keys}
    done = 0

    def take(r):
        nonlocal done
        key, res = r
        data['files'][key] = {'size': sizes[key], 'c': {cid: v[0] for cid, v in res.items()}}
        done += 1
        if done % 10 == 0 or done == len(todo):
            atomic_json(fp, data)
            log('flag:', done, '/', len(todo), key, len(res), 'clusters')

    if workers > 1 and len(todo) > 1:
        with pool(workers) as p:
            for r in p.imap_unordered(flag_file, todo):
                take(r)
    else:
        for t in todo:
            take(flag_file(t))
    atomic_json(fp, data)
    n = sum(len(v['c']) for v in data['files'].values())
    nc = sum(sum(r[0] for r in v['c'].values()) for v in data['files'].values())
    log(f'flag: {n} clusters, {nc} constitutional ({100 * nc / max(1, n):.1f}%)')
    return data


def load_flags(root):
    return json.load(open(os.path.join(root, 'flags.json'), encoding='utf-8'))


# ---------------------------------------------------------------- sample for hand checking

def do_sample(root, n, seed):
    data = load_flags(root)
    rnd = random.Random(seed)
    keys = [k for k, v in data['files'].items() if v['c']]
    chosen = collections.defaultdict(set)
    tries = 0
    while sum(len(v) for v in chosen.values()) < min(n, sum(len(data['files'][k]['c']) for k in keys)) and tries < n * 50:
        tries += 1
        k = rnd.choice(keys)
        chosen[k].add(rnd.choice(list(data['files'][k]['c'])))
    files = op_files(root)
    cl = load_clusters(root)
    rows = []
    for k, ids in sorted(chosen.items()):
        key, res = flag_file((k, files[k], True, ids))
        for cid, (rec, snips) in res.items():
            rows.append((k, cid, rec, snips))
    first = {}
    for k, ids in chosen.items():     # first 400 characters of the lead opinion, for rejected cases
        for o in read_ops(files[k]):
            c = str(o.get('cluster'))
            if c in ids and c not in first and (o.get('text') or '').strip():
                first[c] = clean_text(o['text'])[:400]
    flagged = sum(r[2][0] for r in rows)
    lines = ['# Constitutional filter sample', '', '(hand-check result goes here)', '',
             f'{len(rows)} clusters sampled across {len(chosen)} court-years; {flagged} flagged ({100 * flagged / max(1, len(rows)):.0f}%). THRESH={THRESH} RULES={RULES}', '']
    for k, cid, rec, snips in rows:
        c = cl.get(cid) or {}
        lines += [f"## {k} - {c.get('case_name') or cid} (cluster {cid})",
                  f"decision: **{'FLAGGED' if rec[0] else 'rejected'}**, score {rec[1]}, clauses {rec[2]}, con SC cites {rec[4]}",
                  '']
        if rec[0]:
            lines += [f'- ...{s}...' for s in snips]
        else:
            lines += [f'- snippets: ' + ' | '.join(snips)[:500], f'- opening: {first.get(cid, "")}']
        lines.append('')
    p = os.path.join(root, 'flag_sample.md')
    with open(p, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    log('sample:', len(rows), 'clusters ->', p)


# ---------------------------------------------------------------- opinion HTML -> reader paragraphs

CTRL = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\x7f  ]')
INLINE = {'span', 'a', 'em', 'i', 'b', 'strong', 'u', 'sup', 'sub', 'font', 'small', 'br'}
BLOCK = {'p', 'div', 'blockquote', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'tr', 'center', 'section', 'article', 'ul', 'ol', 'table', 'opinion'}
SKIP_TAGS = {'head', 'script', 'style', 'title', 'attorneys', 'headmatter', 'syllabus', 'meta_data'}
JUNK_LINE = re.compile(r'^\s*(?:Case: ?\S+\s+Document:|USCA\d* Case #|Appellate Case: ?\d|Document: ?\d|Date Filed: |Page: ?\d+|Page \d+ of \d+|Filed: ?\d{2}/|Entered on FLSD|Appeal: ?\d+\s+Doc:|Pg: ?\d+ of)')
PAGENO_LINE = re.compile(r'^\s*(?:-\s*\d{1,3}\s*-|\d{1,3}|Page \d{1,3})\s*$')


def text_paras(raw):
    """Plain text (court PDF extraction) -> paragraph strings: blank-line blocks, hard-wrapped lines re-joined, page furniture dropped,
    an indented line after a sentence end starts a new paragraph."""
    out = []
    for block in re.split(r'\n[ \t\r]*\n+', CTRL.sub('', raw).replace('\r', '')):
        cur = []
        prev = ''
        for line in block.split('\n'):
            if not line.strip() or JUNK_LINE.match(line) or PAGENO_LINE.match(line):
                continue
            indented = len(line) - len(line.lstrip(' \t')) >= 3
            if cur and indented and re.search(r'[.?!:;"”’)\]]\s*$', prev) and len(prev) < 100000:
                out.append(' '.join(cur))
                cur = []
            cur.append(line.strip())
            prev = line
        if cur:
            out.append(' '.join(cur))
    return [p for p in out if p.strip()]


class CLParser(HTMLParser):
    """CourtListener opinion HTML (html_with_citations / lawbox / columbia / harvard xml / court html) -> Para objects.
    Footnotes: <footnote label>/<footnote_body>/<aside|div class=footnote> bodies, <footnotemark>/<a class=footnote..>/<footnote_reference> marks."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paras, self.bodies = [], []   # bodies: {'id','label','paras'}
        self.para = None
        self.bq = 0
        self.author = ''
        self.cap = None                     # {'tag','depth','kind','buf','a'} element whose text is captured/skipped
        self.fn = None                      # footnote body being read: {'id','label','paras','tag','depth'}
        self.pre = None                     # list of text pieces while inside <pre>
        self.pre_open = False
        self.pend_stars = []
        self.pdf_n = 0

    # -- paragraphs
    def ensure(self):
        if self.para is None:
            self.para = b.Para(1 if self.bq else 0)
            self.para.stars.extend([[0, s] for s in self.pend_stars])
            self.pend_stars = []
        return self.para

    def flush(self):
        p, self.para = self.para, None
        if p is None:
            return
        t = p.text()
        if not t:
            self.pend_stars.extend(s for _, s in p.stars)
            return
        for sp in (p.stars, p.notes):
            for m in sp:
                m[0] = min(m[0], len(t))
        p.ital = [[s, min(e, len(t))] for s, e in p.ital if s < len(t)]
        (self.fn['paras'] if self.fn else self.paras).append(p)

    def add_text_paras(self, raw):
        self.flush()
        if not PDF_REBUILD:
            for t in text_paras(raw):
                p = b.Para(0)
                p.add(t)
                self.para = p
                self.flush()
            return
        paras, fns = pdftext.pdf_paras(raw)
        marks, texts = pdftext.place_marks([t for t, _ in paras], fns)
        at = collections.defaultdict(list)
        keys = []
        for lab, t in fns:
            self.pdf_n += 1
            k = f'pdf{self.pdf_n}'
            q = b.Para(0)
            q.add(t)
            q.ital, q.stars, q.notes = [], [], []
            self.bodies.append({'id': k, 'label': lab, 'paras': [q] if q.text() else [], 'tag': '', 'depth': 0})
            keys.append((k, lab))
        for j, off, fi in marks:
            at[j].append((off, keys[fi]))
        for j, t in enumerate(texts):
            p = b.Para(paras[j][1])
            p.add(t)
            for off, (k, lab) in at.get(j, []):
                p.notes.append([min(off, p.n), k, lab])
            self.para = p
            self.flush()

    def end_pre(self):
        if self.pre is not None:
            raw, self.pre, self.pre_open = ''.join(self.pre), None, False
            self.add_text_paras(raw)

    # -- tags
    def handle_starttag(self, tag, attrs):
        a = {k: (v or '') for k, v in attrs}
        cls = a.get('class', '').split()
        if self.pre is not None and PDF_REBUILD and not self.cap:
            if tag == 'pre':
                self.pre_open = True
                return
            if tag not in INLINE:
                self.end_pre()
        if self.cap:
            if tag == self.cap['tag']:
                self.cap['depth'] += 1
            return
        fnbody = tag == 'footnote' or tag == 'footnote_body' or (tag in ('div', 'aside', 'section', 'span', 'p') and 'footnote' in cls) \
            or (tag in ('div', 'aside') and (a.get('id', '').startswith(('fn', 'ftn', 'footnote'))) and tag != 'a')
        if self.fn is not None:
            if tag == self.fn['tag']:
                self.fn['depth'] += 1
        elif fnbody:
            self.flush()
            self.fn = {'id': a.get('id', '') or a.get('data-id', ''), 'label': a.get('label', '') or a.get('data-label', ''), 'paras': [],
                       'tag': tag, 'depth': 1}
            return
        if self.fn is not None and tag == 'footnote_label':
            self.cap = {'tag': tag, 'depth': 1, 'kind': 'fnlabel', 'buf': []}
        elif tag in SKIP_TAGS:
            self.cap = {'tag': tag, 'depth': 1, 'kind': 'skip', 'buf': []}
        elif tag == 'author':
            self.flush()
            self.cap = {'tag': tag, 'depth': 1, 'kind': 'author', 'buf': []}
        elif tag == 'page-number' or ('star-pagination' in cls) or ('page-number' in cls and tag == 'span'):
            self.cap = {'tag': tag, 'depth': 1, 'kind': 'star', 'buf': [], 'a': a.get('label') or a.get('number') or a.get('data-label') or ''}
        elif tag in ('footnotemark', 'footnote_reference') or (tag == 'a' and ('footnote' in cls or 'footnotemark' in cls or 'footnote-ref' in cls
                                                                              or a.get('href', '').startswith(('#fn', '#ftn', '#footnote', '#note')))) \
                or (tag == 'sup' and 'footnote' in cls):
            self.cap = {'tag': tag, 'depth': 1, 'kind': 'ref', 'buf': [], 'a': a.get('href', '')[1:] if a.get('href', '').startswith('#') else a.get('id', '')}
        elif tag == 'pre':
            self.flush()
            self.pre = []
            self.pre_open = True
        elif tag == 'blockquote':
            self.flush()
            self.bq += 1
        elif tag in BLOCK or (tag.startswith('h') and len(tag) == 2):
            self.flush()
        elif tag in ('em', 'i') and not self.pre:
            self.ensure().open_i.append(self.para.n)
        elif tag == 'br':
            if self.pre is not None:
                self.pre.append('\n')
            elif self.para is not None:
                self.para.add(' ')

    def handle_endtag(self, tag):
        if self.cap:
            if tag == self.cap['tag']:
                self.cap['depth'] -= 1
                if self.cap['depth'] == 0:
                    c, self.cap = self.cap, None
                    txt = ''.join(c['buf']).strip()
                    if c['kind'] == 'author' and not self.author and self.fn is None:
                        self.author = re.sub(r'\s+', ' ', txt)
                    elif c['kind'] == 'fnlabel' and self.fn is not None and not self.fn['label']:
                        self.fn['label'] = txt.strip('.:[]() ')
                    elif c['kind'] == 'star':
                        lab = (c['a'] or txt).strip().lstrip('*').strip()
                        if lab and self.fn is None and len(lab) < 12:
                            if self.para is not None:
                                self.para.stars.append([self.para.n, lab])
                            else:
                                self.pend_stars.append(lab)
                    elif c['kind'] == 'ref' and self.fn is None:
                        self.ensure().notes.append([self.para.n, c['a'] or ('#' + txt), txt])
            return
        if self.fn is not None and tag == self.fn['tag']:
            self.fn['depth'] -= 1
            if self.fn['depth'] == 0:
                self.flush()
                self.bodies.append(self.fn)
                self.fn = None
                return
        if tag == 'pre' and self.pre is not None:
            if PDF_REBUILD:
                self.pre_open = False           # the run goes on until a tag that is not inline
            else:
                raw, self.pre = ''.join(self.pre), None
                self.add_text_paras(raw)
        elif self.pre is not None and PDF_REBUILD and tag not in INLINE:
            self.end_pre()
            if tag == 'blockquote':
                self.bq = max(0, self.bq - 1)
        elif tag == 'blockquote':
            self.flush()
            self.bq = max(0, self.bq - 1)
        elif tag in BLOCK or (tag.startswith('h') and len(tag) == 2):
            self.flush()
        elif tag in ('em', 'i') and self.para is not None and self.para.open_i:
            s = self.para.open_i.pop()
            if self.para.n > s:
                self.para.ital.append([s, self.para.n])

    def handle_data(self, data):
        data = CTRL.sub('', data.replace('\x0c', '\ue0fe')) if self.pre is not None and PDF_REBUILD else CTRL.sub('', data)   # PDF text keeps its form feeds (page breaks) for pdftext
        data = data.replace('\ue0fe', '\x0c')
        if self.cap:
            if self.cap['kind'] != 'skip':
                self.cap['buf'].append(data)
        elif self.pre is not None:
            self.pre.append(data)
        elif self.para is not None or data.strip():
            self.ensure().add(data)

    def finish(self):
        self.close()
        if self.pre is not None:
            self.end_pre()
        self.flush()
        if self.fn is not None:
            self.bodies.append(self.fn)
            self.fn = None


RX_HTMLISH = re.compile(r'</?(?:p|div|pre|br|table|blockquote|opinion|span|em|i)\b', re.I)


def parse_opinion(o, lk, year):
    """One CL opinion row -> reader op {k,a,p,fn} or None (no text)."""
    txt = o.get('text') or ''
    if not txt.strip():
        return None
    if o.get('fmt') == 'plain_text' and not RX_HTMLISH.search(txt) and PDF_REBUILD:
        P = CLParser()
        P.add_text_paras(txt)
        P.finish()
        ps, bodies, author = P.paras, P.bodies, ''
    elif o.get('fmt') == 'plain_text' and not RX_HTMLISH.search(txt):
        ps, bodies, author = [], [], ''
        for t in text_paras(txt):
            p = b.Para(0)
            p.add(t)
            p.ital, p.stars, p.notes = [], [], []
            ps.append(p)
    else:
        P = CLParser()
        P.feed(txt)
        P.finish()
        ps, bodies, author = P.paras, P.bodies, P.author
    if not ps:
        return None
    for x in bodies:
        norm_body(x)
    by_id = {x['id']: x for x in bodies if x['id']}
    by_label = {}
    for x in bodies:
        if x['label'] and x['label'] not in by_label:
            by_label[x['label']] = x
    num, fns = {}, []        # id(body) -> footnote index; bodies in order of first mark
    marks = []               # per paragraph: [[offset, body]]
    for p in ps:
        mk = []
        for off, key, lab in p.notes:
            x = by_id.get(key) or by_label.get(lab) or by_label.get(key)
            if x is not None:
                if id(x) not in num:
                    num[id(x)] = len(fns)
                    fns.append(x)
                mk.append([off, num[id(x)]])
        marks.append(mk)
    all_text = '\n'.join(q.text() for q in ps) + '\n' + '\n'.join(q.text() for x in bodies for q in x['paras'])
    c_ords = contract_ordinals(all_text)
    pj = []
    for p, mk in zip(ps, marks):
        j = para_json(p, lk, year, c_ords=c_ords)
        j[2] = mk
        pj.append(j)
    fn = [[x['label'] or str(i + 1), [para_json(q, lk, year, c_ords=c_ords) for q in x['paras']]] for i, x in enumerate(fns)]
    for x in bodies:         # footnotes whose mark was not found stay in the text, after the opinion
        if id(x) not in num:
            for q in x['paras']:
                j = para_json(q, lk, year, c_ords=c_ords)
                t = (f"[{x['label']}] " if x['label'] else '') + j[0]
                pj.append([t, [], [], [], link_text(lk, t, year, c_ords=c_ords), j[5]])
    kind = o.get('type') or ''
    pc = str(o.get('per_curiam')).lower() in ('t', 'true', '1')
    k = TYPEMAP.get(kind, 'other')
    if k == 'majority' and pc:
        k = 'percuriam'
    a = b.author_label(o.get('author') or author or '')
    return {'k': k, 'a': a, 'p': pj, 'fn': fn}


TYPEMAP = {'010combined': 'majority', '020lead': 'majority', '015unamimous': 'majority', '015unanimous': 'majority', '025plurality': 'plurality',
           '030concurrence': 'concurrence', '035concurrenceinpart': 'part', '040dissent': 'dissent'}
LEAD = {'010combined', '020lead', '015unamimous', '015unanimous'}


# extra Constitution links the CL text needs and build_opinions.Linker does not make
RX_EXTRA = re.compile(
    r"\b(?:(?P<dp>[Dd]ue [Pp]rocess [Cc]lause)|(?P<ep>[Ee]qual [Pp]rotection [Cc]lause)|(?P<cm>Commerce Clause)|(?P<sup>Supremacy Clause)"
    r"|(?P<tk>Takings Clause)|(?P<ee>Establishment Clause|Free Exercise Clause|Free Speech Clause|Free Press Clause)|(?P<cf>Confrontation Clause)"
    r"|(?P<ex>Ex Post Facto Clause)|(?P<dj>Double Jeopardy Clause)|(?P<cu>Cruel and Unusual Punishments? Clause)|(?P<ap>Appointments Clause))"
    r"|\bU\. ?S\. ?Const(?:itution)?\.?(?=[ ,]*(?:art|amend))")
EXTRA_UNIT = {'ep': 'am14s1', 'cm': 'a1s8c3', 'sup': 'a6c2', 'tk': 'am5', 'ee': 'am1', 'cf': 'am6', 'ex': 'a1s9c3', 'dj': 'am5', 'cu': 'am8', 'ap': 'a2s2c2'}


def _keep_cite(c, text, c_ords):
    if c[2] != 'k' or not str(c[3]).startswith('am'):
        return True
    s, e = c[0], c[1]
    span = text[s:e]
    if not span.endswith(' Amendment'):
        return True
    m = _RX_AMD_ORD.search(span)
    if not m:
        return True
    ord_w = m.group(1)
    amd_s = s + m.start(1)
    if is_contract_amendment(text, amd_s, e):
        return False
    if c_ords and ord_w in c_ords and not _has_ord_const_cue(text, amd_s, e, ord_w):
        return False
    return True


def link_text(lk, text, year, c_ords=None):
    cites = [c for c in lk.find(text, year, None) if _keep_cite(c, text, c_ords)]
    taken = [(c[0], c[1]) for c in cites]
    add = []
    for m in RX_EXTRA.finditer(text):
        g = m.lastgroup
        if g is None:                       # "U.S. Const. amend. XIV, § 1" / "art. I, § 8, cl. 3"
            u = _unit_for_const(m, text)
            tm = RX_TAIL.match(text, m.end())
            if not u or not tm:
                continue
            s, e = m.start(), tm.end()
        elif g == 'dp':
            ctx = text[max(0, m.start() - 160):m.end() + 160]
            if re.search(r'Fifth Amendment', ctx) and not re.search(r'Fourteenth Amendment', ctx):
                u = 'am5'
            else:
                u = 'am14s1'
            s, e = m.start(), m.end()
        else:
            u, s, e = EXTRA_UNIT[g], m.start(), m.end()
        if u in units() and not any(s < b2 and a2 < e for a2, b2 in taken):
            taken.append((s, e))
            add.append([s, e, 'k', u, ''])
    if add:
        for c in add:
            last = 0
            for sm in b.SENT.finditer(text, max(0, c[0] - 700), c[0]):
                last = sm.end()
            c.append(last)
        cites = sorted(cites + add)
    return cites


def para_json(p, lk, year, fnidx=None, c_ords=None):
    t = p.text()
    return [t, p.stars, [], p.ital, link_text(lk, t, year, c_ords=c_ords), p.flag]


def norm_body(x):
    """Footnote body: take its label from the leading "2." / ". " / "[2]" when the markup gave none, and drop that prefix from the text."""
    if not x['paras']:
        return
    q = x['paras'][0]
    m = re.match(r'^\s*(?:\[?(\d{1,3}|[*†‡])\]?)?\s*[.:)\]]?\s+(?=\S)', q.text())
    if m and m.end() and ((m.group(1) and re.search(r'[.:)\]]', m.group(0))) or q.text()[:1] in '.:)'):
        if not x['label'] and m.group(1):
            x['label'] = m.group(1)
        if not x['label'] or m.group(1) in (None, x['label']):
            strip_prefix(q, m.end())


def strip_prefix(p, k):
    del p.buf[:k]
    p.n -= k
    for m in p.stars + p.notes:
        m[0] = max(0, m[0] - k)
    p.ital = [[max(0, x - k), max(0, y - k)] for x, y in p.ital if y > k]


# ---------------------------------------------------------------- shards

_LK = {}


def get_linker():
    if 'lk' not in _LK:
        _LK['lk'] = b.Linker()
        load_sc()
        units()
    return _LK['lk']


RX_PANEL = re.compile(r"\bBefore:?\s+(.{5,200}?),?\s+(?:Chief\s+)?(?:Senior\s+)?(?:Circuit|Appellate|District)\s+Judges?\b", re.S)
RX_AUTH = re.compile(r"^([A-Z][A-Za-z.'’\- ]{1,40}?),\s+(?:Chief\s+|Senior\s+)?(?:Circuit|District)\s+Judge(?:\s*\([^)]*\))?\s*[:.,]?", re.M)
RX_AUTH2 = re.compile(r"\b([A-Z][A-Za-z.'’\-]+(?: [A-Z][A-Za-z.'’\-]+)?),\s+(?:Chief\s+)?Circuit\s+Judge,?\s+delivered the opinion", re.S)


def panel_author(paras):
    """Panel and author from the caption, for clusters CourtListener left blank: 'Before X, Y, and Z, Circuit Judges.' and
    'SMITH, Circuit Judge:' (or '... Circuit Judge, delivered the opinion of the court'). Empty strings when not found."""
    head = '\n'.join(p[0] for p in paras[:80])[:12000]
    m = RX_PANEL.search(head)
    j = re.sub(r'\s+', ' ', m.group(1)).strip(' ,.') if m else ''
    j = re.sub(r"\b[A-Z][A-Z'’\-]+\b", lambda x: x.group(0).title(), j)      # BRENNAN -> Brennan; McKEAGUE stays
    a = ''
    m = RX_AUTH.search(head) or RX_AUTH2.search(head)
    if m and not re.search(r'\b(Before|and|Judges)\b', m.group(1)):
        a = m.group(1).strip(' .')
        a = a.title() if a.isupper() else a
    return a, j[:160]


def compact_caption(paras):
    """The caption at the top of a circuit opinion arrives as many one-line paragraphs ('United States Court of Appeals',
    'FILED ...', 'Plaintiff-Appellee,', 'versus' ...). Runs of short paragraphs without annotations among the first 40 are
    joined into one paragraph with ' · ' so the reader opens on a compact heading. Paragraphs naming the panel or the
    author stay on their own."""
    out, run = [], []

    def flush():
        if len(run) >= 3:
            out.append([' · '.join(q[0].strip().rstrip(',') for q in run), [], [], [], [], 0])
        else:
            out.extend(run)
        run.clear()
    body = False                      # the caption ends at the first full paragraph (or the author line); headings after it stay apart
    for i, q in enumerate(paras):
        t = q[0].strip()
        if PDF_REBUILD and (len(t) >= 200 or RX_AUTH.match(t)):
            body = True
        plain = not any(q[1:5]) and len(t) < 80 and not re.search(r'\bBefore\b|Judges?\b', t)
        if i < 40 and plain and t and not body:
            run.append(q)
        else:
            flush()
            out.append(q)
    flush()
    return out


def shard_path(root, key, cid):
    court, year = key.split('-')
    return os.path.join(root, 'shards', court, year, f'{cid}.js')


def shard_file(args):
    key, path, flagged, root, force, cl = args
    lk = get_linker()
    meta_p = os.path.join(root, 'meta', key + '.json')
    meta = json.load(open(meta_p, encoding='utf-8')) if os.path.exists(meta_p) else {}
    todo = {c for c in flagged if force or not os.path.exists(shard_path(root, key, c)) or c not in meta}
    if not todo:
        return key, 0, 0
    rows = collections.defaultdict(list)
    for o in read_ops(path):
        c = str(o.get('cluster'))
        if c in todo and (o.get('text') or '').strip():
            rows[c].append(o)
    n = nbytes = 0
    for cid, ops in rows.items():
        c = cl.get(cid) or {}
        year = int((c.get('date_filed') or key.split('-')[1])[:4] or 0) or None
        ops.sort(key=lambda o: (0 if o.get('type') in LEAD else 1))
        parsed = []
        for o in ops:
            try:
                r = parse_opinion(o, lk, year)
            except Exception as e:      # one malformed opinion must not stop the court-year
                log('parse error', key, cid, o.get('id'), repr(e)[:120])
                continue
            if r and r['p']:
                parsed.append((o, r))
        if not parsed or sum(len(r['p']) for _, r in parsed) < 2:
            continue
        cites = c.get('cites') or []
        ops = [r for _, r in parsed]
        ops = [dict(ops[0], p=compact_caption(ops[0]['p']))] + ops[1:]
        d = {'v': 1, 'cite': (cites[0] if cites else '') or c.get('docket_number') or '', 'first': None, 'src': SRC, 'ops': ops}
        __import__('opinion_cleanup').clean_doc(d, 'circuit')   # formatting fixes (PLANS/opinion-text-cleanup.md)
        s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS["c/' + cid + '"]=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
        p = shard_path(root, key, cid)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + '.tmp', 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        os.replace(p + '.tmp', p)
        head_a, head_j = panel_author(parsed[0][1]['p'])
        meta[cid] = {'op': list(dict.fromkeys(r['k'] for _, r in parsed)), 'a': parsed[0][1]['a'] or head_a, 'j': head_j,
                     'u': next((o.get('url') for o, _ in parsed if o.get('url')), '') or ''}
        n += 1
        nbytes += len(s.encode('utf-8'))
    atomic_json(meta_p, meta)
    return key, n, nbytes


def do_shards(root, workers, force, limit=None):
    data = load_flags(root)
    cl = load_clusters(root)
    files = op_files(root)
    keys = sorted(files)[:limit] if limit else sorted(files)
    jobs = []
    for k in keys:
        fl = [c for c, r in data['files'].get(k, {}).get('c', {}).items() if r[0] or WIDE]
        if fl:
            jobs.append((k, files[k], set(fl), root, force, cl if workers <= 1 else {c: cl[c] for c in fl if c in cl}))
    log('shards:', len(jobs), 'court-years;', sum(len(j[2]) for j in jobs), 'clusters')
    tot = tb = 0
    done = 0

    def take(r):
        nonlocal tot, tb, done
        done += 1
        tot += r[1]
        tb += r[2]
        if r[1] or done % 20 == 0:
            log(f'shards: {done}/{len(jobs)} {r[0]} +{r[1]} (total {tot}, {tb / 1e6:.0f} MB)')

    if workers > 1 and len(jobs) > 1:
        with pool(workers) as p:
            for r in p.imap_unordered(shard_file, jobs):
                take(r)
    else:
        for j in jobs:
            take(shard_file(j))
    log('shards done:', tot, 'new,', round(tb / 1e6), 'MB')


# ---------------------------------------------------------------- index

def short_name(n):
    from case_names import tidy
    n = re.sub(r'\s+', ' ', n or '').strip()
    n = n.replace('United States of America', 'United States')
    n = re.sub(r',? et al\.?', '', n)
    n = tidy(n)
    if len(n) > 80:
        n = n[:80].rsplit(' ', 1)[0].rstrip(' ,;') + '…'
    return n


def short_author(a):
    a = (a or '').replace('\n', ' ')
    a = re.split(r',? with whom|,? joined by| delivered |, dissenting|, concurring', a, flags=re.I)[0].strip(' ,.;:')
    return a[:70]


def load_json_opt(path):
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}


def last_name(full):
    """Display name -> surname for the 'a' field ('Edith Brown Jones Jr.' style names keep their last word)."""
    return re.sub(r'\s+(Jr\.|Sr\.|II|III|IV)$', '', full).split(' ')[-1]


def name_guard():
    """check(pid, panel string) -> False when every name in the panel string that ends in the judge's surname carries a
    first name or initial that is not the judge's (e.g. "D. Michael Fisher", a Third Circuit judge sitting by designation,
    seat-matched to the Ninth Circuit's Raymond Fisher). Surname-only mentions and unrecognised words never reject."""
    import circuit_people_audio as cpa
    people, alias, _ = cpa.load_people()
    firsts = set()
    for p in people.values():
        for k in ('name_first', 'name_middle'):
            firsts.update(w for w in cpa.ascii_lower(p.get(k) or '').replace('.', ' ').split() if len(w) > 1)

    def check(pid, s):
        p = people.get(str(pid))
        if not p or not s:
            return True
        lw = cpa.last_words(p)
        mine = {w[:1] for k in ('name_first', 'name_middle') for w in cpa.ascii_lower(p.get(k) or '').replace('.', ' ').split()}
        seen = False
        for w in cpa.tokens(s):
            if not lw or w[-len(lw):] != lw:
                continue
            given = [g for g in w[:-len(lw)] if (len(g) == 1 and g.isalpha()) or g in firsts]
            if not given or {g[:1] for g in given} & mine:
                return True
            seen = True
        return not seen
    return check


def do_index(root, docs, limit=None):
    from fix_circuit_courts import CITE, DROP, MOVE, SAME, district, join
    data = load_flags(root)
    guard = name_guard()
    nguard = 0
    audio = load_json_opt(os.path.join(root, 'audio.json'))            # written by circuit_people_audio.py
    pmap = load_json_opt(os.path.join(root, 'people_map.json'))
    judges = load_json_opt(os.path.join(root, 'judges.json'))
    jused = set()
    reviewed = load_json_opt(REVIEWED)
    cl = load_clusters(root)
    sc_names = b.load_js('docs/data/scotus.js', 'cases')
    valid_sc = {c['id'] for c in sc_names}
    out_dir = os.path.join(docs, 'circuit-index')
    os.makedirs(out_dir, exist_ok=True)
    counts = collections.defaultdict(lambda: collections.Counter())
    ncon, nrev, nold = collections.Counter(), collections.Counter(), collections.Counter()
    ndup = 0
    rev = collections.defaultdict(list)
    total = 0
    size = 0
    meta_all = {}
    for mp in glob.glob(os.path.join(root, 'meta', '*.json')):
        meta_all[os.path.basename(mp)[:-5]] = json.load(open(mp, encoding='utf-8'))
    # same-week opinions from the courts' RSS feeds (circuit_daily.py); dropped once the bulk dump has the same opinion
    daily = load_json_opt(os.path.join(root, 'daily', 'entries.json'))
    # feed opinions another machine added (the GitHub Actions refresh, --merge-daily) are only in the published index: keep them
    for f in glob.glob(os.path.join(out_dir, '*.js')):
        key = os.path.basename(f)[:-3]
        have_i = {e['i'] for e in daily.get(key, [])}
        extra = [e for e in read_index(f) if e.get('src') == 'court' and e['i'] not in have_i]
        if extra:
            daily[key] = daily.get(key, []) + extra
    # decisions CourtListener files under the wrong court (data/circuit_fixes.json, scripts/fix_circuit_courts.py)
    for i, (frm, dest) in MOVE.items():
        r, m = data['files'].get(frm, {'c': {}})['c'].pop(i, None), meta_all.get(frm, {}).get(i)
        if r and m:
            data['files'].setdefault(dest, {'c': {}})['c'][i] = r
            meta_all.setdefault(dest, {})[i] = m
    better = {m[2]: cl[i]['cites'] for i, m in SAME.items() if i in cl and cl[i].get('cites')}
    ntrial = 0
    for key in sorted(set(data['files']) | set(daily)):
        meta = meta_all.get(key, {})
        ent = []
        for cid, r in data['files'].get(key, {'c': {}})['c'].items():
            if not (r[0] or WIDE) or cid not in meta or cid not in cl:
                continue
            c, m = cl[cid], meta[cid]
            cites = c.get('cites') or better.get(cid) or []
            cites = [x.replace('602 F. Supp. 3d', '602 F.3d') for x in cites]     # volume 602 of F.3d, April 2010
            cites = sorted(cites, key=lambda x: not re.match(r'\d+ F\.', x))              # the Federal Reporter before a court's own reports
            if cid in CITE:
                cites = [CITE[cid]] if CITE[cid] else []
            if cid in DROP or cid in SAME and SAME[cid][1] != key:
                continue
            if district(key.split('-')[0], cites[0] if cites else '', c.get('docket_number')):
                ntrial += 1
                continue
            sc = [i for i in r[3] if i in valid_sc]
            ent.append({'i': int(cid), 'n': short_name(c.get('case_name')), 'd': (c.get('date_filed') or '')[:10],
                        'c': cites[0] if cites else '', 'no': (c.get('docket_number') or '')[:40],
                        'j': re.sub(r'\s+', ' ', (c.get('panel') or c.get('judges') or m.get('j') or '')).strip()[:120],
                        'a': short_author(m.get('a')), 'x': re.sub(r'\s+', ' ', c.get('disposition') or '').strip()[:80],
                        'k': r[2], 'sc': sc[:12], 'op': m.get('op', []), 'u': m.get('u', ''),
                        'f': re.sub(r'\s+', ' ', c.get('appeal_from') or '').strip()[:60], '_sc': sc})
            e, pm = ent[-1], pmap.get(cid) or {}
            if r[0]:
                e['cn'] = 1
            if cid in reviewed and reviewed[cid][0] in valid_sc:
                e['rv'] = reviewed[cid]
            if audio.get(cid):
                e['au'] = [x[:4] for x in audio[cid][:3]]
            if pm.get('a') in judges and not guard(pm['a'], e['j']):
                nguard += 1
            elif pm.get('a') in judges:
                e['ai'] = int(pm['a'])
                jused.add(pm['a'])
                if not e['a']:
                    e['a'] = last_name(judges[pm['a']]['n'])
            pi = [i for i in pm.get('p', []) if i in judges and guard(i, e['j'])]
            nguard += sum(1 for i in pm.get('p', []) if i in judges) - len(pi)
            if pi:
                e['pi'] = [int(i) for i in pi]
                jused.update(pi)
        # the second copies that find_circuit_doubles.py found: what only they have goes to the kept entry
        byid = {str(e['i']): e for e in ent}
        for i, e in byid.items():
            if i in SAME and SAME[i][2] in byid:
                keep = byid[SAME[i][2]]
                join(keep, e, e['c'])
                keep['_sc'] += [x for x in e['_sc'] if x not in keep['_sc']]
        ent = [e for i, e in byid.items() if i not in SAME or SAME[i][2] not in byid]
        # CourtListener sometimes holds one decision twice (two scrapes of the same opinion): same docket, date and name.
        # Keep the copy the Supreme Court link points to, else the one with a reporter cite, else the one with more opinions.
        best = {}
        for e in ent:
            k2 = (re.sub(r'\D', '', e['no']), e['d'], e['n'].lower())
            if not k2[0]:
                k2 = k2 + (e['i'],)
            rank = (bool(e.get('rv')), bool(e['c']), len(e['op']), -e['i'])
            if k2 not in best or rank > best[k2][0]:
                best[k2] = (rank, e)
        ndup += len(ent) - len(best)
        ent = [v[1] for v in best.values()]
        have = docket_dates(ent)
        for e in daily.get(key, []):
            if same_opinion(e.get('no'), e.get('d'), have):
                continue
            e = dict(e, sc=[i for i in e.get('sc', []) if i in valid_sc][:12])
            e['_sc'] = e['sc']
            ent.append(e)
        if not ent:
            continue
        ent.sort(key=lambda e: (e['d'], str(e['i'])), reverse=True)
        court, year = key.split('-')
        counts[court][year] += len(ent)
        total += len(ent)
        ncon[court] += sum(1 for e in ent if e.get('cn'))
        nrev[court] += sum(1 for e in ent if e.get('rv'))
        if int(year) < 2010:
            nold[court] += len(ent)
        for e in ent:
            for i in e.pop('_sc'):
                rev[i].append((e['d'], key, e['i']))
        s = 'window.CIRCUIT_IX=window.CIRCUIT_IX||{};window.CIRCUIT_IX["' + key + '"]=' + json.dumps(ent, ensure_ascii=False, separators=(',', ':')) + ';'
        with open(os.path.join(out_dir, key + '.js'), 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        size += len(s.encode('utf-8'))
    courts = {c: {'n': sum(y.values()), 'nc': ncon[c], 'nr': nrev[c], 'no': nold[c], 'y': dict(sorted(y.items(), reverse=True))} for c, y in sorted(counts.items())}
    with open(os.path.join(docs, 'circuits.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.CIRCUITS=' + json.dumps({'updated': time.strftime('%Y-%m-%d'), 'src': DUMP, 'courts': courts, 'total': total,
                                                   'con': sum(ncon.values()), 'rev': sum(nrev.values()), 'old': sum(nold.values())},
                                                  ensure_ascii=False, separators=(',', ':')) + ';')
    rm = {i: [[k, cid] for _, k, cid in sorted(v, key=lambda t: (t[0], t[1], str(t[2])), reverse=True)[:40]] for i, v in sorted(rev.items())}
    s = 'window.CIRCUIT_SC=' + json.dumps(rm, ensure_ascii=False, separators=(',', ':')) + ';'
    with open(os.path.join(docs, 'circuit-sc-cites.js'), 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    jj = {i: [judges[i]['n'], judges[i].get('fjc', ''), judges[i]['cl']] for i in sorted(jused, key=int)}
    with open(os.path.join(docs, 'circuit-judges.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.CIRCUIT_JUDGES=' + json.dumps(jj, ensure_ascii=False, separators=(',', ':')) + ';')
    log(f'index: {sum(1 for _ in jj)} judges, {sum(1 for _ in audio)} audio clusters available')
    log(f'index: {ntrial} trial court decisions filed as D.C. Circuit left out')
    log(f'index: {ndup} duplicate CourtListener copies dropped; {nguard} judge links dropped for a first-name mismatch')
    log(f'index: {total} clusters in {sum(len(y) for y in counts.values())} court-year files, circuit-index {size / 1e6:.1f} MB, '
        f'circuit-sc-cites {len(s) / 1e6:.2f} MB ({len(rm)} SC cases)')
    if size > 40e6:
        log('WARNING: circuit-index is over 40 MB')


def read_index(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index(']=', s.index('CIRCUIT_IX[')) + 2:].rstrip().rstrip(';'))


def read_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def same_opinion(no, date, have):
    """Is a feed opinion already in the index under its CourtListener id? The same docket within a week is the same opinion; the
    same docket at another time is an amended or en banc decision, which is a new one. have: {docket digits: [dates]}"""
    day = datetime.date.fromisoformat
    k = re.sub(r'\D', '', no or '')
    return bool(k) and any(d == date or d and date and abs((day(d) - day(date)).days) <= 7 for d in have.get(k, []))


def docket_dates(ent):
    out = collections.defaultdict(list)
    for e in ent:
        out[re.sub(r'\D', '', e.get('no') or '')].append(e.get('d') or '')
    return out


def do_merge_daily(root, docs):
    """Add the same-week opinions circuit_daily.py found (data/raw/circuits/daily/entries.json) to the published index files as
    they stand, without the CourtListener bulk files --index needs: docs/data/circuit-index/<court>-<year>.js, the counts in
    circuits.js and the newest-first lists in circuit-sc-cites.js. Used by the GitHub Actions circuit refresh; --index on the PC
    keeps these entries (src "court") when it rebuilds everything."""
    daily = load_json_opt(os.path.join(root, 'daily', 'entries.json'))
    valid_sc = {c['id'] for c in b.load_js('docs/data/scotus.js', 'cases')}
    out_dir = os.path.join(docs, 'circuit-index')
    cj, scj = os.path.join(docs, 'circuits.js'), os.path.join(docs, 'circuit-sc-cites.js')
    C, rm = read_js(cj), read_js(scj)
    added = 0
    for key in sorted(daily):
        path = os.path.join(out_dir, key + '.js')
        ent = read_index(path) if os.path.exists(path) else []
        have = docket_dates(ent)
        ids = {str(e['i']) for e in ent}
        new = []
        for e in daily[key]:
            if str(e['i']) in ids or same_opinion(e.get('no'), e.get('d'), have):
                continue
            new.append(dict(e, sc=[i for i in e.get('sc', []) if i in valid_sc][:12]))
        if not new:
            continue
        ent += new
        ent.sort(key=lambda e: (e['d'], str(e['i'])), reverse=True)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write('window.CIRCUIT_IX=window.CIRCUIT_IX||{};window.CIRCUIT_IX["' + key + '"]=' + json.dumps(ent, ensure_ascii=False, separators=(',', ':')) + ';')
        court, year = key.split('-')
        c = C['courts'].setdefault(court, {'n': 0, 'nc': 0, 'nr': 0, 'no': 0, 'y': {}})
        c['n'] += len(new)
        c['nc'] += sum(1 for e in new if e.get('cn'))
        c['y'][year] = c['y'].get(year, 0) + len(new)
        c['y'] = dict(sorted(c['y'].items(), reverse=True))
        C['total'] += len(new)
        C['con'] += sum(1 for e in new if e.get('cn'))
        for e in sorted(new, key=lambda e: (e['d'], str(e['i']))):     # newest ends up first
            for i in e['sc']:
                rm[i] = ([[key, e['i']]] + [x for x in rm.get(i, []) if x[1] != e['i']])[:40]
        added += len(new)
        log(f'merge-daily: {key} +{len(new)}')
    if added:
        C['updated'] = time.strftime('%Y-%m-%d')
        with open(cj, 'w', encoding='utf-8', newline='') as f:
            f.write('window.CIRCUITS=' + json.dumps(C, ensure_ascii=False, separators=(',', ':')) + ';')
        with open(scj, 'w', encoding='utf-8', newline='') as f:
            f.write('window.CIRCUIT_SC=' + json.dumps(dict(sorted(rm.items())), ensure_ascii=False, separators=(',', ':')) + ';')
    log(f'merge-daily: {added} opinion(s) added to the index')


# ---------------------------------------------------------------- upload

def do_upload(root):
    src = os.path.join(root, 'shards')
    n = sum(len(fs) for _, _, fs in os.walk(src))
    log('upload:', n, 'shard files ->', REMOTE)
    import r2_opinions_sync; r2_opinions_sync.main(['circuit'])   # gzipped, to the "opinions" bucket
    r = subprocess.run([RCLONE, 'size', REMOTE, '--json', '--s3-no-check-bucket'], capture_output=True, text=True)
    log('upload done; remote:', r.stdout.strip() or r.stderr.strip()[:200])


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--flag', action='store_true')
    ap.add_argument('--sample', type=int, nargs='?', const=200)
    ap.add_argument('--shards', action='store_true')
    ap.add_argument('--index', action='store_true')
    ap.add_argument('--upload', action='store_true')
    ap.add_argument('--merge-daily', action='store_true')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--docs-data', default=DOCS)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--limit', type=int)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if not (a.flag or a.sample or a.shards or a.index or a.upload or a.all or a.merge_daily):
        ap.print_help()
        return
    if a.flag or a.all:
        do_flag(a.root, a.workers, a.limit)
    if a.sample:
        do_sample(a.root, a.sample, a.seed)
    if a.shards or a.all:
        do_shards(a.root, a.workers, a.force, a.limit)
    if a.all:       # argument audio, judges, author/panel ids for the index (circuit_people_audio.py; bulk files only)
        import circuit_people_audio
        circuit_people_audio.main()
    if a.index or a.all:
        do_index(a.root, a.docs_data, a.limit)
    if a.merge_daily:
        do_merge_daily(a.root, a.docs_data)
    if a.upload or a.all:
        do_upload(a.root)
    print(time.strftime('%Y-%m-%d %H:%M:%S'), 'finished build_circuits', flush=True)


if __name__ == '__main__':
    main()
