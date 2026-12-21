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
import io
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'billstatus')
OUT_INDEX = os.path.join(ROOT, 'docs', 'data', 'authority-statements.js')
OUT_DIR = os.path.join(ROOT, 'docs', 'data', 'auth-stmt')
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
MAX_LAWS_PER_CLAUSE = 60

# (clause_id, regex) — strict citation patterns matched against expanded statement text
CLAUSE_PATTERNS = [
    ('commerce', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*3\b|clause\s*3\s+of\s+section\s*8\s+of\s+article\s*(?:i|1)\b|commerce clause'),
    ('taxing-spending', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*1\b|clause\s*1\s+of\s+section\s*8\s+of\s+article\s*(?:i|1)\b|taxing and spending|general welfare clause'),
    ('borrowing', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*2\b|clause\s*2\s+of\s+section\s*8\s+of\s+article\s*(?:i|1)\b'),
    ('naturalization-bankruptcy', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*4\b|clause\s*4\s+of\s+section\s*8\s+of\s+article\s*(?:i|1)\b|uniform rule of naturalization|bankruptcy'),
    ('coinage', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*5\b'),
    ('counterfeiting', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*6\b'),
    ('post-office', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*7\b'),
    ('copyright-patent', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*8\b'),
    ('inferior-tribunals', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*9\b'),
    ('define-punish', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*10\b'),
    ('war-powers', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*11\b'),
    ('raise-armies', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*12\b'),
    ('navy-clause', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*13\b'),
    ('military-regulation', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*14\b'),
    ('militia', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*(?:15|16)\b'),
    ('enclave-clause', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*17\b'),
    ('necessary-proper', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*8\s*[,.;]?\s*clause\s*18\b|clause\s*18\s+of\s+section\s*8\s+of\s+article\s*(?:i|1)\b|necessary and proper clause'),
    ('appropriations', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*9\s*[,.;]?\s*clause\s*7\b'),
    ('property-clause', r'article\s*(?:iv|4)\s*[,.;]?\s*section\s*3\s*[,.;]?\s*clause\s*2\b|property clause'),
    ('admissions-clause', r'article\s*(?:iv|4)\s*[,.;]?\s*section\s*3\s*[,.;]?\s*clause\s*1\b'),
    ('guarantee', r'article\s*(?:iv|4)\s*[,.;]?\s*section\s*4\b'),
    ('full-faith-credit', r'article\s*(?:iv|4)\s*[,.;]?\s*section\s*1\b'),
    ('elections-clause', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*4\s*[,.;]?\s*clause\s*1\b'),
    ('legislative-vesting', r'article\s*(?:i|1)\s*[,.;]?\s*section\s*1\b(?!\s*[,.;]?\s*clause)'),
    ('judicial-vesting', r'article\s*(?:iii|3)\s*[,.;]?\s*section\s*1\b'),
    ('original-jurisdiction', r'article\s*(?:iii|3)\s*[,.;]?\s*section\s*2\b'),
    ('free-speech', r'first amendment|amendment\s*(?:i|1)\b'),
    ('second-amendment', r'second amendment|amendment\s*(?:ii|2)\b'),
    ('fourth-amendment', r'fourth amendment|amendment\s*(?:iv|4)\b'),
    ('due-process-5', r'fifth amendment|amendment\s*(?:v|5)\b'),
    ('tenth-amendment', r'tenth amendment|amendment\s*(?:x|10)\b'),
    ('thirteenth-enforcement', r'thirteenth amendment|amendment\s*(?:xiii|13)\b'),
    ('enforcement-14', r'fourteenth amendment.{0,40}section\s*5|section\s*5.{0,40}fourteenth amendment|fourteenth amendment|amendment\s*(?:xiv|14)\b'),
    ('fifteenth-enforcement', r'fifteenth amendment|amendment\s*(?:xv|15)\b'),
    ('sixteenth-amendment', r'sixteenth amendment|amendment\s*(?:xvi|16)\b'),
]
COMPILED = [(cid, re.compile(pat, re.I)) for cid, pat in CLAUSE_PATTERNS]

TAG_RE = re.compile(r'<[^>]+>')
WS_RE = re.compile(r'\s+')
# Normalize shorthand "Art. I, Sec. 8, Cl. 3" without touching full words ("Article", "Section", "Clause")
ABBR_RE = [
    (re.compile(r'\bArt\.(?:\s*)|\bArt(?=\s+(?:I|V|1|2|3|4|5)\b)', re.I), 'Article '),
    (re.compile(r'\bArticle\.\s*', re.I), 'Article '),
    (re.compile(r'\bSec\.(?:\s*)|\bSec(?=\s+\d)', re.I), 'Section '),
    (re.compile(r'\bSection\.\s*', re.I), 'Section '),
    (re.compile(r'\bCl\.(?:\s*)|\bCl(?=\s+\d)', re.I), 'Clause '),
    (re.compile(r'\bClause\.\s*', re.I), 'Clause '),
    (re.compile(r'\bAmend\.(?:\s*)|\bAmend(?=\s+(?:I|V|X|1|2)\b)', re.I), 'Amendment '),
    (re.compile(r'\band\s+Clause\s*', re.I), 'and Clause '),
]


def clean_stmt(raw):
    t = html.unescape(TAG_RE.sub(' ', raw or ''))
    t = WS_RE.sub(' ', t).strip()
    return t


def expand_abbr(t):
    for rx, rep in ABBR_RE:
        t = rx.sub(rep, t)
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


def process_zip(congress, path, valid_clauses, stats, enacted_map):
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
            expanded = expand_abbr(stmt)
            matched = []
            for cid, rx in COMPILED:
                if cid in valid_clauses and rx.search(expanded):
                    matched.append(cid)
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
            snippet = stmt if len(stmt) <= 220 else stmt[:217].rsplit(' ', 1)[0] + '…'

            ckey = str(congress)
            for cid in matched:
                st = stats.setdefault(cid, {'n': 0, 'e': 0, 'by': {}})
                st['n'] += 1
                st['by'][ckey] = st['by'].get(ckey, 0) + 1
                if law_num:
                    st['e'] += 1
                    enacted_map.setdefault(cid, []).append([congress, f'H.R. {bnum}', f'Pub. L. {law_num}', bdate, title, snippet])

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
    valid_clauses = {c['id'] for c in K['clauses']}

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
        b, ws, wm, en = process_zip(c, zp, valid_clauses, stats, enacted_map)
        totals['bills'] += b
        totals['withStmt'] += ws
        totals['matched'] += wm
        totals['enacted'] += en
        congresses_done.append(c)

    os.makedirs(OUT_DIR, exist_ok=True)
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
