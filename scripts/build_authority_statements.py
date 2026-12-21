"""Congressional Constitutional Authority Statements (112th-119th Congresses, 2011-2026).

Downloads GovInfo's official public-domain BILLSTATUS bulk XML zips for House bills
(https://www.govinfo.gov/bulkdata/BILLSTATUS/{congress}/hr/BILLSTATUS-{congress}-hr.zip),
cached under data/raw/billstatus/ (gitignored). Since 2011 (112th Congress), every House bill
includes a <constitutionalAuthorityStatementText> tag citing the constitutional clause(s)
the sponsor invokes as authority.

Outputs (small & sharded to stay light on GitHub Pages):
  - docs/data/authority-statements.js   summary counts by clause and Congress (window.AUTH_STMTS)
  - docs/data/auth-stmt/<clause>.js     enacted Public Laws relying on <clause> (window.AUTH_STMT_C)

Run:
  python scripts/build_authority_statements.py                 # 112..119 (cached zips)
  python scripts/build_authority_statements.py --congress 118  # single Congress
"""
import argparse
import datetime
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'billstatus')
OUT_INDEX = os.path.join(ROOT, 'docs', 'data', 'authority-statements.js')
OUT_DIR = os.path.join(ROOT, 'docs', 'data', 'auth-stmt')
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
MAX_LAWS_PER_CLAUSE = 60

TAG_RE = re.compile(r'<[^>]+>')
WS_RE = re.compile(r'\s+')

# A statement is read as a list of citations, in either order ("Article I, Section 8, Clause 3"; "clauses 3, 9, and 18
# of section 8 of article I"), and each one is matched to the clause of docs/data/constitution.js with that number.
# A statement that names only "Article I, Section 8", or only quotes the text, names no clause and is not counted.
ROMAN = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4, 'v': 5, 'vi': 6, 'vii': 7}
ORDINALS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh',
            'twelfth', 'thirteenth', 'fourteenth', 'fifteenth', 'sixteenth', 'seventeenth', 'eighteenth', 'nineteenth',
            'twentieth', 'twenty-first', 'twenty-second', 'twenty-third', 'twenty-fourth', 'twenty-fifth',
            'twenty-sixth', 'twenty-seventh']
AM_ROMAN = ['i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x', 'xi', 'xii', 'xiii', 'xiv', 'xv', 'xvi', 'xvii',
            'xviii', 'xix', 'xx', 'xxi', 'xxii', 'xxiii', 'xxiv', 'xxv', 'xxvi', 'xxvii']
NUMS = r'\d{1,2}(?!\d)(?:\s*(?:,\s*and|,|and|&|through|-)\s*(?:clause\s*)?\d{1,2}(?!\d))*'
SNUMS = r'\d{1,2}(?!\d)(?:\s*(?:,\s*and|,|and|&|through|-)\s*(?:section\s*)?\d{1,2}(?!\d))*'
ART = r'article\s*(?:iii|ii|iv|vii|vi|v|i|[1-7])(?![a-z0-9])'
AMEND = (r'(?:(?:' + '|'.join(sorted(ORDINALS, key=len, reverse=True)) + r')\s+amendment|(?:\b\d{1,2}(?:st|nd|rd|th))\s+amendment'
         r'|amendment\s*(?:' + '|'.join(sorted(AM_ROMAN, key=len, reverse=True)) + r'|\d{1,2})(?![a-z0-9]))')
ABBR_RE = [
    (re.compile(r'\bArts?\b\.?', re.I), 'Article '),
    (re.compile(r'\bSecs?\b\.?\s*(?:Secs?\b\.?)?|\u00a7+', re.I), 'Section '),
    (re.compile(r'\b(?:Cls?|Clauses|Cl)\b\.?', re.I), 'Clause '),
    (re.compile(r'\bAmend(?:t|\b)\.?', re.I), 'Amendment '),
    (re.compile(r'\b(Article|Section|Clause|Amendment)s?\s*[.,:]', re.I), r'\1 '),
]
SEP = r'[\s,.;:()]*'
REV_CLAUSE = re.compile(rf'(clause\s*{NUMS}){SEP}(?:of|in|under|or){SEP}(?:the\s+)?(section\s*\d{{1,2}}(?!\d)){SEP}(?:(?:of|in|under){SEP}(?:the\s+)?({ART}))?', re.I)
REV_SECTION = re.compile(rf'(section\s*{SNUMS}){SEP}(?:of|in|under){SEP}(?:the\s+)?({ART})', re.I)
AM_SECTION = re.compile(rf'(?:section\s*({SNUMS}){SEP}(?:of|in|under|to){SEP}(?:the\s+)?({AMEND}))|({AMEND})(?:\s+to\s+the\s+(?:u\.s\.|united\s*states)?\s*constitution)?{SEP}section\s*({SNUMS})|({AMEND})', re.I)
TOKEN = re.compile(rf'({ART})|section\s*({SNUMS})|clause\s*({NUMS})|(\x00)', re.I)


def nums(s):
    """'1, 3 and 18' -> [1, 3, 18]; '12 through 14' -> [12, 13, 14]."""
    out = []
    for part in re.split(r',|and|&', s):
        r = [int(x) for x in re.findall(r'\d+', part)]
        if len(r) == 2 and re.search(r'through|-', part) and r[0] < r[1] < r[0] + 20:
            out += range(r[0], r[1] + 1)
        else:
            out += r
    return out


def normalize(t):
    # the source drops line breaks between words ("Clause 3Article I", "United StatesConstitution"), and since 2023 a
    # sentence on the bill's subject follows the statement: that is not a citation of authority
    t = re.split(r'the\s*single\s*subject\s*of\s*this', t, flags=re.I)[0]
    m = re.search(r'pursuant\s*to\s*the\s*following:?', t, re.I)
    t = t[m.end():] if m else t
    t = re.sub(r'\[+Page [^\]]*\]+', ' ', t)
    t = re.sub(r'(?<=[a-z0-9.)])(?=(?:Article|Section|Clause|Amendment|(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Thirteenth|Fourteenth|Fifteenth|Sixteenth) )[^a-z])', ' ', t)
    for rx, rep in ABBR_RE:
        t = rx.sub(rep, t)
    return WS_RE.sub(' ', t)


def cited_units(stmt):
    """The units of the Constitution (a1s8c3, am10, am14s5) a statement cites by number."""
    t = normalize(stmt)
    units = set()

    def amend(m):
        name = (m.group(2) or m.group(3) or m.group(5)).lower()
        w = re.sub(r'\s*amendment\s*', '', name)
        n = ORDINALS.index(w) + 1 if w in ORDINALS else AM_ROMAN.index(w) + 1 if w in AM_ROMAN else int(re.sub(r'\D', '', w))
        secs = nums(m.group(1) or m.group(4) or '')
        for x in secs or [0]:
            units.add(f'am{n}s{x}' if x else f'am{n}')
        return ' \x00 '      # an article named before an amendment does not carry past it
    t = AM_SECTION.sub(amend, t)
    t = REV_CLAUSE.sub(lambda m: f' {m.group(3) or ""} {m.group(2)} {m.group(1)} ', t)
    t = REV_SECTION.sub(lambda m: f' {m.group(2)} {m.group(1)} ', t)
    art, secs = 0, []
    for m in TOKEN.finditer(t):
        if m.group(1):
            w = re.sub(r'article\s*', '', m.group(1).lower())
            art, secs = ROMAN.get(w) or int(w), []
            units.add(f'a{art}')
        elif m.group(2):
            secs = nums(m.group(2))
            if art:
                units.update(f'a{art}s{x}' for x in secs)
        elif m.group(3) and art and secs:
            units.update(f'a{art}s{secs[-1]}c{x}' for x in nums(m.group(3)))
        elif m.group(4):
            art, secs = 0, []
    return units


def clause_lookup(clauses):
    """unit -> clause id, for units that hold exactly one clause of the site's list."""
    by = {}
    for c in clauses:
        by.setdefault(c['unit'], []).append(c['id'])
    look = {u: ids[0] for u, ids in by.items() if len(ids) == 1}
    for u in list(look):
        m = re.fullmatch(r'(a[1-7]s\d+)c1', u)
        if m and m.group(1) + 'c2' not in by:      # a section of one clause is cited without a clause number
            look[m.group(1)] = look[u]
    # the 13th, 14th and 15th Amendments, cited whole as the source of a power, are cited for their enforcement clauses
    look.update({'am13': 'thirteenth-enforcement', 'am14': 'enforcement-14', 'am15': 'fifteenth-enforcement'})
    look.pop('a5c1', None)
    return look


def clean_stmt(raw):
    t = html.unescape(TAG_RE.sub(' ', raw or ''))
    t = WS_RE.sub(' ', t).strip()
    return t


def download_zip(congress):
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, f'BILLSTATUS-{congress}-hr.zip')
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return path
    url = f'https://www.govinfo.gov/bulkdata/BILLSTATUS/{congress}/hr/BILLSTATUS-{congress}-hr.zip'
    print(f'Downloading {url} ...', flush=True)
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=300).read()
    with open(path, 'wb') as f:
        f.write(data)
    print(f'  saved {path} ({len(data) / 1048576:.1f} MB)', flush=True)
    return path


def process_zip(congress, path, look, stats, enacted_map):
    bills = 0
    with_stmt = 0
    with_match = 0
    enacted = 0

    with zipfile.ZipFile(path) as zf:
        names = [n for n in zf.namelist() if n.endswith('.xml')]
        for name in names:
            bills += 1
            raw_bytes = zf.read(name)
            try:
                root = ET.fromstring(raw_bytes)
            except ET.ParseError:
                continue
            stmt_el = root.find('.//constitutionalAuthorityStatementText')
            if stmt_el is None or not (stmt_el.text or '').strip():
                continue
            stmt = clean_stmt(stmt_el.text)
            if not stmt:
                continue
            with_stmt += 1
            matched = sorted({look[u] for u in cited_units(stmt) if u in look})
            if not matched:
                continue
            with_match += 1

            # Check enacted Public Law status
            law_num = ''
            for item in root.findall('.//laws/item'):
                lt = (item.findtext('type') or '').strip()
                ln = (item.findtext('number') or '').strip()
                if lt == 'Public Law' and ln:
                    law_num = ln
                    break
            if law_num:
                enacted += 1
            title = WS_RE.sub(' ', (root.findtext('.//bill/title') or '').strip())
            bnum = (root.findtext('.//bill/number') or '').strip()
            bdate = (root.findtext('.//bill/latestAction/actionDate') or '').strip()
            if len(title) > 150:
                title = title[:147].rsplit(' ', 1)[0] + '…'

            ckey = str(congress)
            for cid in matched:
                st = stats.setdefault(cid, {'n': 0, 'e': 0, 'by': {}})
                st['n'] += 1
                st['by'][ckey] = st['by'].get(ckey, 0) + 1
                if law_num:
                    st['e'] += 1
                    enacted_map.setdefault(cid, []).append([congress, f'H.R. {bnum}', f'Pub. L. {law_num}', bdate, title])

    print(f'  Cong. {congress}: {bills} bills, {with_stmt} w/ statement, {with_match} matched, {enacted} enacted laws', flush=True)
    return bills, with_stmt, with_match, enacted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--congress', type=int, nargs='*', default=list(range(112, 120)))
    args = ap.parse_args()

    K = json.loads(
        re.search(
            r'window\.\w+\s*=\s*(\{.*\});?\s*$',
            open(os.path.join(ROOT, 'docs', 'data', 'constitution.js'), encoding='utf-8').read(),
            re.S,
        ).group(1)
    )
    look = clause_lookup(K['clauses'])

    stats = {}
    enacted_map = {}
    totals = {'bills': 0, 'withStmt': 0, 'matched': 0, 'enacted': 0}
    congresses_done = []

    for c in args.congress:
        try:
            zp = download_zip(c)
        except Exception as e:
            print(f'  Cong. {c}: SKIP ({e})', flush=True)
            continue
        b, ws, wm, en = process_zip(c, zp, look, stats, enacted_map)
        totals['bills'] += b
        totals['withStmt'] += ws
        totals['matched'] += wm
        totals['enacted'] += en
        congresses_done.append(c)

    os.makedirs(OUT_DIR, exist_ok=True)
    for fn in os.listdir(OUT_DIR):
        if fn.endswith('.js') and fn[:-3] not in enacted_map:
            os.remove(os.path.join(OUT_DIR, fn))
    shards_written = 0
    for cid, laws in enacted_map.items():
        # Sort newest first and cap to keep shards compact
        laws.sort(key=lambda r: (r[0], r[3]), reverse=True)
        payload = {'id': cid, 'total': len(laws), 'laws': laws[:MAX_LAWS_PER_CLAUSE]}
        sp = os.path.join(OUT_DIR, f'{cid}.js')
        with open(sp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(
                f'window.AUTH_STMT_C=window.AUTH_STMT_C||{{}};window.AUTH_STMT_C["{cid}"]='
                + json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
                + ';\n'
            )
        shards_written += 1

    # Convert by-congress dicts to sorted lists for compact JSON
    compact_c = {
        cid: {'n': v['n'], 'e': v['e'], 'by': sorted((int(k), cnt) for k, cnt in v['by'].items())}
        for cid, v in sorted(stats.items(), key=lambda kv: -kv[1]['n'])
    }
    index = {
        'v': 1,
        'built': datetime.date.today().isoformat(),
        'src': 'https://www.govinfo.gov/bulkdata/BILLSTATUS',
        'congresses': congresses_done,
        'totals': totals,
        'c': compact_c,
    }
    with open(OUT_INDEX, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.AUTH_STMTS=' + json.dumps(index, ensure_ascii=False, separators=(',', ':')) + ';\n')

    idx_kb = os.path.getsize(OUT_INDEX) // 1024
    shard_kb = sum(os.path.getsize(os.path.join(OUT_DIR, fn)) for fn in os.listdir(OUT_DIR)) // 1024
    print(f'\nwrote {os.path.relpath(OUT_INDEX, ROOT)} ({idx_kb} KB) and {shards_written} shards ({shard_kb} KB total)')
    print(f"Top clauses: {[(k, v['n'], v['e']) for k, v in list(compact_c.items())[:8]]}")


if __name__ == '__main__':
    main()
