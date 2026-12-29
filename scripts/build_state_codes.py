"""State and local codes for the statutes section (PLANS/statutes.md, phase 4), in the same format as the U.S. Code
(build_uscode.py) so the #/code pages, search and citing references work for them too. One adapter per jurisdiction, each
used only after a license check recorded in PLANS/statutes.md.

  python scripts/build_state_codes.py [dc ...]      build (default: every adapter)
  python scripts/build_state_codes.py --upload      gzip the shards to r2:statutes/usc/text/ (r2_statutes_sync.py)

Jurisdictions (title keys are the prefix + the code's own title number: "dc22"):
  dc   Code of the District of Columbia, the Council's own codified XML (github.com/DCCouncil/law-xml-codified, latest
       publication branch, cloned to data/raw/statecodes/dc). Statute text and the Council's history and notes; the
       Uniform Commercial Code official comments (copyright ALI/ULC) are left out.
  va   Code of Virginia, the General Assembly's Law Library CSV downloads (law.lis.virginia.gov/law-library/, one file per
       title, saved to data/raw/statecodes/va/). Statute text and history lines only (no annotations).
  ut   Utah Code and Constitution, the Legislature's code XML service (glen.le.utah.gov, needs UTAH_CODE_TOKEN; fetch
       with scripts/fetch_utah_code.py into data/raw/statecodes/ut/, at most once a day).
  tx   Texas Statutes and Constitution, the Texas Legislative Council's per-code HTML zips (statutes.capitol.texas.gov Download
       page; fetch with scripts/fetch_texas_statutes.py into data/raw/statecodes/tx/). Named codes like California; the Code of
       Criminal Procedure and Vernon's Civil Statutes are articles.
  wa   Revised Code of Washington and the Washington Constitution, the Legislature's own per-chapter combined PDFs and the
       Constitution HTML (lawfilesext.leg.wa.gov, Code Reviser's office; fetch with scripts/fetch_washington_code.py into
       data/raw/statecodes/wa/). Titles are RCW titles ("wa9a"), chapters nest inside them; sections are numbered 9A.36.011.
  or   Oregon Revised Statutes and the Oregon Constitution, the Legislature's own per-chapter HTML files and the Constitution page
       (oregonlegislature.gov, Legislative Counsel; fetch with scripts/fetch_oregon_code.py into data/raw/statecodes/or/). Titles are
       ORS titles ("or16"), chapters nest inside them; sections are numbered 163.115.
  fl   Florida Statutes and Constitution, whole-chapter HTML pages from the Legislature's Online Sunshine (leg.state.fl.us) and the
       Constitution page from flsenate.gov (fetch with scripts/fetch_florida_code.py into data/raw/statecodes/fl/). Titles are the 49
       Roman-numeral titles ("flxlvi"), chapters nest inside them (with Parts); sections are numbered 775.082.
  nc   North Carolina General Statutes and Constitution, one HTML file per chapter and the Constitution page from the General
       Assembly's website (ncleg.gov; fetch with scripts/fetch_nc_code.py into data/raw/statecodes/nc/). Each chapter is its own title
       ("nc14", "nc15a"; Subchapters, Articles and Parts nest inside it); sections are numbered 14-17. Constitution key "nccons".
  NY   New York Consolidated Laws (95 laws) and the Constitution, from the Senate's Open Legislation API (fetch with
       scripts/fetch_newyork_code.py into data/raw/statecodes/ny/). Named codes like Texas: one title per law ("nypen"), constitution
       "nycons" with keys "I-12"; CPLR titles carry bare:1 (cite without a section symbol), every law title a per-title 'sec' link.
  wi   Wisconsin Statutes and Constitution, the Legislative Reference Bureau's per-chapter PDFs and the annotated Constitution PDF
       (docs.legis.wisconsin.gov; fetch with scripts/fetch_wisconsin_code.py into data/raw/statecodes/wi/). Each chapter is its own title
       ("wi943", shown as "Chapter"; Subchapters nest inside it); sections are numbered 943.20. Constitution "wicons", keys "I-11".
  nv   Nevada Revised Statutes and Constitution, the Legislative Counsel Bureau's per-chapter HTML files and the Constitution page
       (leg.state.nv.us; fetch with scripts/fetch_nevada_code.py into data/raw/statecodes/nv/). Titles are the 59 NRS titles ("nv15"),
       chapters nest inside them (chmap maps a chapter to its title); sections are numbered 200.010. Constitution "nvcons", keys "I-18".
Outputs: docs/data/usc/states.js (window.USC_STATES), docs/data/usc/t<key>.js outlines, find.js entries appended by
build_uscode.py (run it after this script), shards in data/raw/uscode/shards/<key>/.
"""
import collections, datetime, glob, html, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_uscode as U  # noqa: E402

RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes')
DCNS = '{https://code.dccouncil.us/schemas/dc-library}'
XI = '{http://www.w3.org/2001/XInclude}'
SKIP_NOTES = {'Uniform Commercial Code Comment'}


def dtag(e):
    return e.tag.split('}')[-1]


def dc_inline(e):
    out = [U.esc(e.text)]
    for c in e:
        t = dtag(c)
        inner = dc_inline(c)
        if t in ('em', 'strong'):
            out.append(f'<{"i" if t == "em" else "b"}>{inner}</{"i" if t == "em" else "b"}>')
        elif t == 'cite':
            m = re.match(r'(?:D\.C\. Official Code )?§?\s*(\d+[A-Z]?)-([\d.]+[a-z]?)', ''.join(c.itertext()))
            p = c.get('path') or ''
            mp = re.match(r'§?(\d+[A-Z]?-[\d.]+[a-z]?)', p.lstrip('§'))
            if c.get('doc', '').startswith('D.C. Code') and mp:
                sec = mp.group(1)
                out.append(f'<a href="#/code/dc{sec.split("-")[0].lower()}/{sec}">{inner}</a>')
            else:
                out.append(inner)
        elif t == 'table':
            rows = ''.join('<tr>' + ''.join(f'<td>{dc_inline(td).strip()}</td>' for td in tr if dtag(td) in ('td', 'th')) + '</tr>' for tr in c.iter() if dtag(tr) == 'tr')
            out.append(f'<table class="usc-table">{rows}</table>')
        else:
            out.append(inner)
        out.append(U.esc(c.tail))
    return ''.join(out)


MONTHS = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}


def iso(d):
    m = re.match(r'([A-Za-z]{3})[a-z]*\.? (\d{1,2}), (\d{4})', d)
    if not m or m.group(1).lower() not in MONTHS:
        return ''
    return f'{m.group(3)}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}'


def dc_section(path):
    r = ET.parse(path).getroot()
    num = (r.findtext(DCNS + 'num') or '').strip()
    head = (r.findtext(DCNS + 'heading') or '').strip()
    blocks = []

    def walk(e, depth, anchor):
        for c in e:
            t = dtag(c)
            if t == 'text':
                blocks.append([depth, anchor, dc_inline(c).strip()])
            elif t == 'para':
                n = (c.findtext(DCNS + 'num') or '').strip()
                a = '/'.join(x for x in [anchor] + re.findall(r'\(([0-9A-Za-z\-]{1,8})\)', n) if x)
                k0 = len(blocks)
                walk(c, depth + 1, a)
                lab = f'<b class="usc-num">{U.esc(n)}</b> '
                if len(blocks) > k0 and blocks[k0][1] == a:
                    blocks[k0][2] = lab + blocks[k0][2]
                else:
                    blocks.insert(k0, [depth + 1, a, lab.strip()])
            elif t == 'heading' and e is not r:
                blocks.append([depth, anchor, f'<span class="usc-sh">{dc_inline(c).strip()}</span>'])
            elif t == 'table':
                blocks.append([depth, anchor, dc_inline(ET.fromstring(f'<x>{ET.tostring(c, encoding="unicode")}</x>'))])
            elif t in ('num', 'heading', 'annotations', 'reason'):
                continue
            elif t in ('aftertext',):
                blocks.append([depth, anchor, dc_inline(c).strip()])
    walk(r, 0, '')
    sec = {'n': f'§ {num}.', 'h': head.rstrip('.')}
    reason = r.findtext(DCNS + 'reason')
    if re.search(r'\[(Repealed|Expired|Omitted|Transferred)\]', head, re.I) or reason:
        sec['st'] = (re.search(r'\[(\w+)\]', head) or re.search(r'(\w+)', reason or 'repealed')).group(1).lower()
    if blocks:
        sec['b'] = [b for b in blocks if b[2]]
    hist, notes = [], {}
    for a in r.iter(DCNS + 'annotation'):
        typ = a.get('type') or 'Note'
        txt = dc_inline(a).strip()
        if typ in SKIP_NOTES or not txt:
            continue
        if typ == 'History':
            d = re.search(r'([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})', html.unescape(re.sub('<[^>]+>', '', txt)))
            hist.append([html.unescape(re.sub('<[^>]+>', '', txt)), iso(d.group(1)) if d else '', '', ''])
        else:
            notes.setdefault(typ, []).append(txt)
    if hist:
        sec['hist'] = hist
        sec['src'] = '; '.join(U.esc(h[0]) for h in hist)
    if notes:
        sec['notes'] = [[t, t, ''.join(f'<p>{x}</p>' for x in v)] for t, v in notes.items()]
    return num, sec


def build_dc():
    base = os.path.join(RAW, 'dc', 'us', 'dc', 'council', 'code')
    root = ET.parse(os.path.join(base, 'index.xml')).getroot()
    rec = root.find(DCNS + 'meta/' + DCNS + 'recency')
    through = rec.get('through') if rec is not None else ''
    law = rec.findtext(DCNS + 'law') if rec is not None else ''
    lawdoc = rec.find(DCNS + 'law').get('doc') if rec is not None and rec.find(DCNS + 'law') is not None else ''
    titles, finds = [], []
    for inc in root.iter(XI + 'include'):
        tdir = os.path.dirname(os.path.join(base, inc.get('href')))
        tx = ET.parse(os.path.join(base, inc.get('href'))).getroot()
        tnum = tx.findtext(DCNS + 'num').strip()
        key = 'dc' + tnum.lower()
        sections = []

        def walk(node):
            kids = []
            for c in node:
                t = dtag(c)
                if t == 'container':
                    kids.append([(c.findtext(DCNS + 'prefix') or '').strip().lower() or 'part', (c.findtext(DCNS + 'num') or '').strip(),
                                 (c.findtext(DCNS + 'heading') or '').strip().rstrip('.'), walk(c)])
                elif c.tag == XI + 'include':
                    p = os.path.join(tdir, c.get('href'))
                    if os.path.exists(p):
                        num, sec = dc_section(p)
                        sections.append((num, sec))
                        kids.append([num, sec['h'], sec.get('st', ''), 0])
            return kids
        tree = walk(tx)
        # shards
        shard, size, idx, shard_of, out = {}, 0, 0, {}, []
        for num, sec in sections:
            s = len(json.dumps(sec, ensure_ascii=False))
            if size and size + s > U.SHARD_BYTES:
                out.append(shard); shard, size = {}, 0
            shard[num] = sec
            shard_of[num] = len(out)
            size += s
        if shard:
            out.append(shard)
        d = os.path.join(U.SHARDS, key)
        os.makedirs(d, exist_ok=True)
        for f in glob.glob(os.path.join(d, '*.js')):
            os.remove(f)
        for i, sh in enumerate(out):
            U.write_js(os.path.join(d, f'{i}.js'), 'USC_S', sh, f'{key}/{i}')

        def fill(n):
            for c in n:
                if isinstance(c[3], list):
                    fill(c[3])
                else:
                    c[3] = shard_of.get(c[0], 0)
        fill(tree)
        th = (tx.findtext(DCNS + 'heading') or '').strip().rstrip('.')
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tnum, 'h': th, 'n': len(sections), 'live': sum(1 for _, s in sections if not s.get('st'))})
        for num, sec in sections:
            for n in sec.get('notes', []):
                if n[0] == 'Short Title':
                    for m in re.finditer(r'(?:cited as|known as)\s+(?:the\s+)?[“"]([^”"]{6,160})[”"]', html.unescape(re.sub('<[^>]+>', '', n[2]))):
                        finds.append([m.group(1).strip().rstrip(',.'), key, num, 1])
        print(f'D.C. title {tnum}: {len(sections)} sections, {len(out)} shards', flush=True)
    titles.sort(key=lambda x: (int(re.match(r'\d+', x['num']).group()), x['num']))
    return {'name': 'Code of the District of Columbia', 'short': 'D.C. Code', 'through': through, 'law': lawdoc,
            'src': 'Code of the District of Columbia, published by the Council of the District of Columbia (code.dccouncil.gov; codified XML at github.com/DCCouncil/law-xml-codified). Statute text, history and the Council’s notes; the Uniform Commercial Code official comments are not reproduced.',
            'home': 'https://code.dccouncil.gov/us/dc/council/code', 'sec': 'https://code.dccouncil.gov/us/dc/council/code/sections/{k}', 'cite': 'D.C. Code §', 'ex': '22-4504', 'titles': titles}, finds


def write_jur(key, tree, sections):
    """Shard a jurisdiction's title (sections: [(num, sec)]) and write its outline; fills each leaf's shard number."""
    if key.endswith('cons'):      # texts the source copy lacks, page furniture (constitution_gaps.py)
        from constitution_gaps import mend
        mend(key, tree, sections)
    shard, size, out, shard_of = {}, 0, [], {}
    for num, sec in sections:
        s = len(json.dumps(sec, ensure_ascii=False))
        if size and size + s > U.SHARD_BYTES:
            out.append(shard); shard, size = {}, 0
        shard[num] = sec
        shard_of[num] = len(out)
        size += s
    if shard:
        out.append(shard)
    d = os.path.join(U.SHARDS, key)
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, '*.js')):
        os.remove(f)
    for i, sh in enumerate(out):
        U.write_js(os.path.join(d, f'{i}.js'), 'USC_S', sh, f'{key}/{i}')

    def fill(n):
        for c in n:
            if isinstance(c[3], list):
                fill(c[3])
            else:
                c[3] = shard_of.get(c[0], 0)
    fill(tree)
    return len(out)


# ---------------------------------------------------------------- Virginia
VA_KEEP = {'b', 'i', 'em', 'strong', 'sup', 'sub', 'br', 'table', 'thead', 'tbody', 'tr', 'td', 'th'}
VA_SEC = re.compile(r'^(?:https?://law\.lis\.virginia\.gov)?/vacode/(?:title[^/]*/chapter[^/]*/section)?([0-9][0-9A-Za-z.]*-[0-9][0-9A-Za-z.:]*)/?$')
VA_HIST = re.compile(r'^(?=.*(?:\b(?:cc?|pp?)\. \d|Code \d{4}|R\. ?P\.|Acts of \d{4}))(?:\d{4}(?:-\d+)?,|Code \d{4}|R\. ?P\.|Acts \d{4}|Michie |Const\., §|§ [\d.]+-[\d.:]+; \d{4}|Chapter \d+ of the Acts of)')
VA_LAB = re.compile(r'^([A-Z]{1,2}|\d{1,3}|[a-z]{1,2}|\((?:[ivxl]+|[a-z]|\d+)\))\.?\s')


VA_SMALL = set('a an and as at by for from in into of on or the to under with nor but per via'.split())


def va_case(h):
    """Title-case headings printed in capitals ("CRIMES AND OFFENSES GENERALLY")."""
    h = h.strip().rstrip('.')
    if not re.search('[A-Z]{3}', h) or re.search('[a-z]', h):
        return h
    words = h.lower().split(' ')
    return ' '.join(w if (i and w in VA_SMALL) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def va_title_key(sec):
    return 'va' + sec.split('-')[0].lower()


def va_clean(h):
    """Sanitize one paragraph of the Law Library's HTML: keep simple formatting and tables, point Code links at the site."""
    def tag(m):
        close, name, attrs = m.group(1), m.group(2).lower(), m.group(3) or ''
        if name == 'a':
            if close:
                return '</a>'
            href = re.search(r'''href=['"]([^'"]*)['"]''', attrs)
            href = (href.group(1) if href else '').strip()
            s = VA_SEC.match(href)
            if s:
                return f'<a href="#/code/{va_title_key(s.group(1))}/{s.group(1)}">'
            if re.match(r'https?://(?:legacy)?lis\.virginia\.gov/', href, re.I):
                return f'<a href="{html.escape(href)}" target="_blank" rel="noopener">'
            return '<a>'
        if name in VA_KEEP:
            if name == 'table' and not close:
                return '<table class="usc-table">'
            return f'<{close}{name}>'
        return ''
    h = re.sub(r'<(/?)([A-Za-z][A-Za-z0-9]*)([^>]*)>', tag, h)
    return re.sub(r'<a>(.*?)</a>', r'\1', h, flags=re.S).replace('&nbsp;', ' ').strip()


def va_hist(p):
    """The history paragraph ("Code 1950, § 18.1-1; 1975, cc. 14, 15; 2005, c. 839.") as one row per law."""
    rows = []
    for item in re.split(r';\s*(?![^<]*</a>)', p):
        txt = html.unescape(re.sub('<[^>]+>', '', item)).strip().rstrip('.').strip()
        if not txt:
            continue
        y = re.search(r'\b(1[6-9]\d\d|20\d\d)\b', txt)
        a = re.search(r'''href=['"](https?://(?:legacy)?lis\.virginia\.gov/[^'"]+)['"]''', item, re.I)
        rows.append([txt, y.group(1) if y else '', '', a.group(1) if a else ''])
    return rows


def va_section(num, head, body):
    paras = [x for x in re.findall(r'<p[^>]*>(.*?)</p>', body, re.S)] or [body]
    paras = [x for x in paras if re.sub(r'<[^>]+>|&nbsp;|\s', '', x)]
    sec = {'n': f'§ {num}.', 'h': head.strip().rstrip('.')}
    first = html.unescape(re.sub('<[^>]+>', '', paras[0] if paras else '')).strip()
    m = re.match(r'(Repealed|Expired|Reserved|Omitted|Transferred)\b', head.strip()) or re.match(r'(Repealed|Expired)\b', first)
    if m:
        sec['st'] = m.group(1).lower()
    hist = []
    if paras and not m:
        last = html.unescape(re.sub('<[^>]+>', '', paras[-1])).strip()
        if VA_HIST.match(last):
            hist = va_hist(paras.pop())
    blocks, stack = [], []   # stack: [(kind, label)]
    for p in paras:
        h = va_clean(p)
        txt = html.unescape(re.sub('<[^>]+>', '', h)).strip()
        lm = VA_LAB.match(txt)
        if lm:
            lab = lm.group(1)
            kind = 'P' if lab.startswith('(') else 'U' if lab.isupper() else 'D' if lab.isdigit() else 'L'
            ks = [k for k, _ in stack]
            if kind in ks:
                stack = stack[:ks.index(kind)]
            stack.append((kind, lab.strip('()')))
            anchor = '/'.join(x for _, x in stack)
            h = re.sub(r'^((?:<[^>]+>)*)\s*' + re.escape(lab) + r'\.?', lambda q: q.group(1) + f'<b class="usc-num">{U.esc(lab)}{"" if lab.startswith("(") else "."}</b>', h, count=1)
            blocks.append([len(stack), anchor, h])
        else:
            blocks.append([len(stack), '/'.join(x for _, x in stack), h])
    if blocks:
        sec['b'] = blocks
    if hist:
        sec['hist'] = hist
        sec['src'] = '; '.join(U.esc(x[0]) for x in hist)
    return sec


def va_tkey(n):
    a, _, b = n.partition('.')
    d = re.match(r'\d*', b).group()
    return (int(a), int(d) if d else -1, b)


def build_va():
    import csv
    csv.field_size_limit(10 ** 9)
    files = sorted(glob.glob(os.path.join(RAW, 'va', 'CoVTitle_*.csv')))
    if not files:
        sys.exit('Download the titles first: https://law.lis.virginia.gov/law-library/ (CSV links) into data/raw/statecodes/va/')
    posted = max(os.path.getmtime(f) for f in files)
    titles = []
    LEVELS = [('SubTitle', 'subtitle'), ('Part', 'part'), ('Chapter', 'chapter'), ('Article', 'article'), ('SubPart', 'subpart')]
    for fp in files:
        rows = list(csv.DictReader(open(fp, encoding='utf-8-sig', newline='')))
        if not rows:
            continue
        tnum = rows[0]['TitleNum'].strip()
        key = 'va' + tnum.lower()
        th = va_case(rows[0]['TitleName'])
        tree, nodes, sections, seen = [], {}, [], set()
        for r in rows:
            num = r['Section'].strip()
            if not num or num in seen:
                continue
            seen.add(num)
            kids, path = tree, ()
            for col, kind in LEVELS:
                n, nm = (r.get(col + 'Num') or '').strip(), (r.get(col + 'Name') or '').strip()
                if not n and not nm:
                    continue
                path += ((kind, n, nm),)
                if path not in nodes:
                    node = [kind, n, va_case(nm), []]
                    kids.append(node)
                    nodes[path] = node
                kids = nodes[path][3]
            sec = va_section(num, r['Title'] or '', r['Body'] or '')
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        nsh = write_jur(key, tree, sections)
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tnum, 'h': th, 'n': len(sections), 'live': sum(1 for _, s in sections if not s.get('st'))})
        print(f'Virginia title {tnum}: {len(sections)} sections, {nsh} shards', flush=True)
    titles.sort(key=lambda x: va_tkey(x['num']))
    import datetime
    day = datetime.date.fromtimestamp(posted)
    return {'name': 'Code of Virginia', 'short': 'Va. Code', 'through': '', 'ex': '18.2-308',
            'law': f'as posted by the Virginia Law Library, {day.strftime("%B")} {day.day}, {day.year}',
            'src': 'Code of Virginia, from the Virginia General Assembly’s Law Library downloads (law.lis.virginia.gov, Division of Legislative Automated Systems). Statute text and history lines only; the annotated Code’s notes and annotations are not reproduced.',
            'home': 'https://law.lis.virginia.gov/vacode/', 'sec': 'https://law.lis.virginia.gov/vacode/{k}/', 'cite': 'Va. Code §', 'titles': titles}, []


# ---------------------------------------------------------------- California
CA_CITE = {'BPC': 'Cal. Bus. & Prof. Code', 'CCP': 'Cal. Civ. Proc. Code', 'CIV': 'Cal. Civ. Code', 'COM': 'Cal. Com. Code',
           'CORP': 'Cal. Corp. Code', 'EDC': 'Cal. Educ. Code', 'ELEC': 'Cal. Elec. Code', 'EVID': 'Cal. Evid. Code',
           'FAM': 'Cal. Fam. Code', 'FIN': 'Cal. Fin. Code', 'FGC': 'Cal. Fish & Game Code', 'FAC': 'Cal. Food & Agric. Code',
           'GOV': 'Cal. Gov’t Code', 'HNC': 'Cal. Harb. & Nav. Code', 'HSC': 'Cal. Health & Safety Code', 'INS': 'Cal. Ins. Code',
           'LAB': 'Cal. Lab. Code', 'MVC': 'Cal. Mil. & Vet. Code', 'PEN': 'Cal. Penal Code', 'PROB': 'Cal. Prob. Code',
           'PCC': 'Cal. Pub. Cont. Code', 'PRC': 'Cal. Pub. Res. Code', 'PUC': 'Cal. Pub. Util. Code', 'RTC': 'Cal. Rev. & Tax. Code',
           'SHC': 'Cal. Sts. & High. Code', 'UIC': 'Cal. Unemp. Ins. Code', 'VEH': 'Cal. Veh. Code', 'WAT': 'Cal. Water Code',
           'WIC': 'Cal. Welf. & Inst. Code', 'CONS': 'Cal. Const.'}
CA_KINDS = 'DIVISION|SUBDIVISION|PART|SUBPART|TITLE|CHAPTER|SUBCHAPTER|ARTICLE|SUBARTICLE'
CA_ROMAN = re.compile(r'[ivxl]+|[IVXL]+')


def ca_rows(path):
    for line in open(path, encoding='utf-8', newline='\n'):
        yield [None if f == 'NULL' else f.strip('`') for f in line.rstrip('\r\n').split('\t')]


def ca_inline(e):
    out = [U.esc(e.text)]
    for c in e:
        t = dtag(c)
        inner = ca_inline(c)
        if t == 'span' and 'EnSpace' in (c.get('class') or ''):
            out.append(' ')
        elif t in ('i', 'b', 'sup', 'sub', 'em', 'strong'):
            out.append(f'<{t}>{inner}</{t}>')
        elif t == 'table':
            out.append(ca_table(c))
        elif t == 'br':
            out.append('<br>')
        else:
            out.append(inner)
        out.append(U.esc(c.tail))
    return ''.join(out)


def ca_table(t):
    rows = []
    for tr in t.iter():
        if dtag(tr) == 'tr':
            rows.append('<tr>' + ''.join(f'<td>{re.sub(r"\s+", " ", ca_inline(td)).strip()}</td>' for td in tr if dtag(td) in ('td', 'th')) + '</tr>')
    return f'<table class="usc-table">{"".join(rows)}</table>'


def ca_blocks(xml, scheme='ca'):
    """CAML text -> blocks [depth, anchor, html]; labels (a) > (1) > (A) > (i) > (I) give the anchors (a/1/A)."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        root = ET.fromstring('<x>' + re.sub(r'<\?xml[^>]*\?>', '', xml) + '</x>')
    blocks, stack = [], []

    def emit(el):
        nonlocal stack
        t = dtag(el)
        if t == 'table':
            blocks.append([len(stack), '/'.join(x for _, x in stack), ca_table(el)])
            return
        h = re.sub(r'\s+', ' ', ca_inline(el)).strip()
        if not h:
            return
        rest = html.unescape(re.sub('<[^>]+>', '', h))
        for _ in range(3):   # "(b) (1) A cause of action ..." opens (b) and (b)(1) at once
            m = re.match(r'\((\w{1,6})\)\s', rest)
            if not m:
                break
            rest = rest[m.end():]
            lab = m.group(1)
            ks = [k for k, _ in stack]
            prev = dict(stack)
            if lab.isdigit():
                kind = 'D'
            elif lab.islower():
                kind = 'L'
                after_letter = len(lab) == 1 and 'L' in prev and len(prev['L']) == 1 and ord(prev['L']) == ord(lab) - 1
                if scheme == 'mi':   # Michigan: (1) > (a) > (i) > (A)
                    if CA_ROMAN.fullmatch(lab) and ('R' in ks or (lab == 'i' and 'L' in ks and not after_letter)):
                        kind = 'R'
                elif CA_ROMAN.fullmatch(lab) and not after_letter and ('U' in ks or 'R' in ks):
                    kind = 'R'
            else:
                kind = 'U'
                if scheme != 'mi' and CA_ROMAN.fullmatch(lab) and 'R' in ks and not ('U' in prev and len(prev['U']) == 1 and len(lab) == 1 and ord(prev['U']) == ord(lab) - 1):
                    kind = 'RU'
            order = ['D', 'L', 'R', 'U', 'RU'] if scheme == 'mi' else ['L', 'D', 'U', 'R', 'RU']
            if kind in ks:
                stack = stack[:ks.index(kind)]
            else:
                stack = [x for x in stack if order.index(x[0]) < order.index(kind)]
            stack.append((kind, lab))
            h = re.sub(r'^((?:<b class="usc-num">[^<]*</b> )*)\(' + re.escape(lab) + r'\)\s*', lambda q: q.group(1) + f'<b class="usc-num">({U.esc(lab)})</b> ', h, count=1)
        blocks.append([len(stack), '/'.join(x for _, x in stack), h])
    for el in root:
        if dtag(el) in ('p', 'table'):
            emit(el)
        else:
            for sub in el:
                if dtag(sub) in ('p', 'table'):
                    emit(sub)
    return blocks


def ca_hist(h, year):
    h = re.sub(r'\s+', ' ', h or '').strip()
    if not h:
        return []
    d = re.search(r'(?:Effective|Operative) ([A-Z][a-z]+\.? \d{1,2}, \d{4})', h)
    date = iso(d.group(1)) if d else (year or '')
    link = ''
    b = re.search(r'\((AB|SB|ACA|SCA|AJR|SJR) (\d+)\)', h)
    y = re.search(r'Stats\. (\d{4})', h)
    if b and y and int(y.group(1)) >= 1999:
        s0 = int(y.group(1)) - (0 if int(y.group(1)) % 2 else 1)
        link = f'https://leginfo.legislature.ca.gov/faces/billNavClient.xhtml?bill_id={s0}{s0 + 1}0{b.group(1)}{b.group(2)}'
    return [[h, date, '', link]]


def ca_head(text):
    """California sections have no official headings: show the first words of the text, marked as such."""
    t = html.unescape(re.sub('<[^>]+>', '', text))
    t = re.sub(r'^\(\w{1,6}\)\s*', '', t).strip()
    if len(t) <= 70:
        return t
    cut = t[:70].rsplit(' ', 1)[0]
    return cut.rstrip(',;:') + '…'


def build_ca():
    base = os.path.join(RAW, 'ca', 'x')
    if not os.path.exists(os.path.join(base, 'LAW_SECTION_TBL.dat')):
        sys.exit('Download the latest pubinfo_<year>.zip from https://downloads.leginfo.legislature.ca.gov/ and unzip LAW_* and '
                 'CODES_TBL.dat into data/raw/statecodes/ca/x/')
    names = {r[0]: re.sub(r'\s*-\s*\w+$', '', r[1]) for r in ca_rows(os.path.join(base, 'CODES_TBL.dat'))}
    names['CONS'] = 'California Constitution'
    secs = {r[0]: r for r in ca_rows(os.path.join(base, 'LAW_SECTION_TBL.dat')) if r[15] == 'Y'}
    toc = collections.defaultdict(list)
    for r in ca_rows(os.path.join(base, 'LAW_TOC_TBL.dat')):
        if r[7] == 'Y':
            toc[r[0]].append(r)
    tsec = collections.defaultdict(list)
    for r in ca_rows(os.path.join(base, 'LAW_TOC_SECTIONS_TBL.dat')):
        tsec[(r[1], r[2])].append(r)
    added, titles, posted = {}, [], max(r[17] or '' for r in secs.values())[:10]
    for code in sorted(toc, key=lambda c: (c == 'CONS', names.get(c, c))):
        key = 'ca' + code.lower()
        nodes, tree = {}, []
        for r in sorted(toc[code], key=lambda r: int(r[10])):
            path = r[13]
            head = re.sub(r'\s*\[[^\]]*\]\s*$', '', r[6] or '').strip()
            m = re.match(rf'^({CA_KINDS})\s+([IVXL]+(?: [A-D](?![A-Za-z]))?|[\d.]+[A-Z]?)\.?\s*(.*)$', head)
            kind, num, h = (m.group(1).lower(), m.group(2).rstrip('.'), m.group(3)) if m else ('', '', head)
            if code == 'CONS' and h.startswith('PREAMBLE'):
                h = 'Preamble'
            node = [kind, num, va_case(h.strip(' .:')) or head, []]
            nodes[path] = node
            parent = path.rsplit('.', 1)[0] if '.' in path else None
            (nodes[parent][3] if parent in nodes else tree).append(node)
        sections = []
        for path, node in list(nodes.items()):
            for r in sorted(tsec.get((code, path), []), key=lambda r: int(r[4])):
                s = secs.get(r[0])
                if not s:
                    continue
                num = s[2].rstrip('.').strip()
                if code == 'CONS':
                    art = (s[12] or '').replace(' ', '')
                    num = f'{art}-' + re.sub(r'^(?:SEC(?:TION)?\.?|Sec(?:tion)?\.?)\s*', '', num, flags=re.I).rstrip('.')
                try:
                    xml = open(os.path.join(base, s[14]), encoding='utf-8').read()
                except (OSError, TypeError):
                    xml = ''
                blocks = ca_blocks(xml) if xml.strip() else []
                hist = ca_hist(s[13], s[3])
                prior = next((x for x in sections if x[0] == num), None)
                if prior:   # a second version (e.g. one operative later): shown below the first
                    sec = prior[1]
                    sec.setdefault('b', []).append([0, '', f'<span class="usc-sh">Other version of this section{": " + U.esc(hist[0][0]) if hist else ""}</span>'])
                    sec['b'] += blocks
                    sec['hist'] = sec.get('hist', []) + hist
                    continue
                sec = {'n': (f'Art. {s[12]}, § {num.split("-", 1)[1]}.' if code == 'CONS' else f'§ {num}.'),
                       'h': ca_head(blocks[0][2]) if blocks else ''}
                if blocks:
                    sec['b'] = blocks
                if hist:
                    sec['hist'] = hist
                    sec['src'] = U.esc(hist[0][0])
                a = re.search(r'\b(?:Added|Enacted)\b[^.]*?(?:Stats\. )?(\d{4})', s[13] or '')
                if a and not re.match(r'\s*Amended', s[13] or ''):
                    added[f'{key}/{num}'] = int(a.group(1))
                sections.append((num, sec))
                node[3].append([num, sec['h'], '', 0])
        # drop empty containers
        def prune(n):
            n[:] = [c for c in n if not isinstance(c[3], list) or (prune(c[3]) or c[3])]
            return None
        prune(tree)
        if not sections:
            continue
        nsh = write_jur(key, tree, sections)
        th = names.get(code, code)
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': code, 'h': th, 'n': len(sections), 'live': len(sections), 'cite': CA_CITE.get(code, 'Cal. ' + th), 'nohead': 1})
        print(f'California {code}: {len(sections)} sections, {nsh} shards', flush=True)
    with open(os.path.join(RAW, 'ca-added.json'), 'w', encoding='utf-8') as f:
        json.dump(added, f)
    return {'name': 'California Codes and Constitution', 'short': 'California', 'codes': 1, 'histLast': 1, 'through': posted,
            'law': 'California Legislative Information database', 'cite': 'Cal.', 'ex': 'Penal Code § 187',
            'src': 'California Codes and Constitution, from the Legislative Counsel’s downloadable California Law database (downloads.leginfo.legislature.ca.gov), which the State of California places in the public domain (Gov. Code § 10248). Sections have no official headings: the first words of each section stand in for one. History shows the latest action on each section.',
            'home': 'https://leginfo.legislature.ca.gov/faces/codes.xhtml', 'titles': titles}, []


# ---------------------------------------------------------------- Michigan
def mi_hist(sec):
    rows = []
    ht = sec.findtext('HistoryText') or ''
    for item in re.findall(r'<HistoryData>(.*?)</HistoryData>', ht, re.S):
        txt = html.unescape(re.sub('<[^>]+>', '', item)).strip().rstrip(';').strip()
        if not txt:
            continue
        d = re.search(r'Eff\.\s*([A-Z][a-z]+\.? \d{1,2}, \d{4})', txt)
        y = re.search(r'\b(1[89]\d\d|20\d\d)\b', txt)
        rows.append([txt, iso(d.group(1)) if d else (y.group(1) if y else ''), '', ''])
    return rows


def build_mi():
    files = glob.glob(os.path.join(RAW, 'mi', 'Chapter_*.xml'))
    if not files:
        sys.exit('Download the chapter XML files from https://legislature.mi.gov/documents/mcl/ (at most 1 request a second) '
                 'into data/raw/statecodes/mi/ as Chapter_<n>.xml')
    titles, finds, newest = [], [], ''
    for fp in sorted(files, key=lambda f: int(re.search(r'_(\d+)\.xml$', f).group(1))):
        root = ET.parse(fp).getroot()
        cnum = (root.findtext('Name') or '').strip()
        const = cnum == '1'
        key = 'micons' if const else 'mi' + cnum
        sections = []

        def walk(node):
            kids = []
            coll = node.find('MCLDocumentInfoCollection')
            for c in (coll if coll is not None else []):
                if c.tag == 'MCLSectionInfo':
                    num = (c.findtext('MCLNumber') or '').strip()
                    if const:
                        m = re.match(r'Article\s+([IVXL]+)\W+(\d+\w*)', num)
                        if not m:
                            continue
                        num = f'{m.group(1)}-{m.group(2)}'
                    if not num or any(x[0] == num for x in sections):
                        continue
                    body = c.findtext('BodyText') or ''
                    body = re.sub(r'<(/?)P\b', r'<\1p', body)
                    body = re.sub(r'<Paragraph-Number>\s*(.*?)\s*</Paragraph-Number>\s*<p>', lambda q: '<p>' + q.group(1) + ' ', body, flags=re.S)
                    body = re.sub(r'</?(?:Section-Body|Paragraph)(?=[\s>/])[^>]*>', '', body)
                    blocks = ca_blocks('<x>' + body + '</x>', 'mi') if body.strip() else []
                    head = re.sub(r'\s+', ' ', c.findtext('CatchLine') or '').strip().rstrip('.')
                    sec = {'n': (f'Art. {num.split("-")[0]}, § {num.split("-")[1]}.' if const else f'§ {num}.'), 'h': head}
                    if (c.findtext('Repealed') or '') == 'true':
                        sec['st'] = 'repealed'
                    if blocks:
                        sec['b'] = blocks
                    hist = mi_hist(c)
                    if hist:
                        sec['hist'] = hist
                        sec['src'] = '; '.join(U.esc(h[0]) for h in hist)
                    ed = ' '.join(html.unescape(re.sub('<[^>]+>', ' ', x.findtext('Text') or '')) for x in c.iter('EditorsNoteInfo')).strip()
                    if ed:
                        sec['notes'] = [['Editor’s note', 'Editor’s note', f'<p>{U.esc(re.sub(r"\s+", " ", ed))}</p>']]
                    sections.append((num, sec))
                    kids.append([num, head, sec.get('st', ''), 0])
                elif c.tag in ('MCLStatuteInfo', 'MCLDivisionInfo'):
                    if c.tag == 'MCLStatuteInfo':
                        kind, num = 'act', ''
                        h = (c.findtext('ShortTitle') or '').strip() or (c.findtext('Name') or '').strip()
                        nm = (c.findtext('Name') or '').strip()
                        if nm and nm not in h and re.match(r'Act \d+ of \d{4}', nm):
                            h = f'{h} ({nm})' if h else nm
                        st = re.sub(r'\s+', ' ', c.findtext('ShortTitle') or '').strip()
                        if st and len(st) > 6:
                            finds.append([st.rstrip('.'), key, '', 1])
                    else:
                        kind = (c.findtext('DivisionType') or 'part').strip().lower()
                        num = (c.findtext('DivisionNumber') or '').strip()
                        h = (c.findtext('DivisionTitle') or '').strip()
                    sub = walk(c)
                    if sub:
                        kids.append([kind, num, va_case(h) or h, sub])
            return kids
        tree = walk(root)
        if len(tree) == 1 and isinstance(tree[0][3], list) and const:
            tree = tree[0][3]
        if not sections:
            continue
        nsh = write_jur(key, tree, sections)
        th = va_case((root.findtext('Title') or '').strip())
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': 'Const.' if const else cnum, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        newest = max(newest, datetime.date.fromtimestamp(os.path.getmtime(fp)).isoformat())
        print(f'Michigan chapter {cnum}: {len(sections)} sections, {nsh} shards', flush=True)
    titles.sort(key=lambda x: (x['t'] != 'micons', int(x['num']) if x['num'].isdigit() else 0))
    finds = []   # act short titles need the act's own first section; left for a later pass
    return {'name': 'Michigan Compiled Laws', 'short': 'MCL', 'tl': 'Chapter', 'const': 'Mich. Const.', 'through': '',
            'law': f'XML files from the Legislative Service Bureau, downloaded {datetime.date.today().strftime("%B")} {datetime.date.today().day}, {datetime.date.today().year}',
            'ex': '750.316', 'cite': 'Mich. Comp. Laws §',
            'src': 'Michigan Compiled Laws and the Michigan Constitution of 1963, from the Michigan Legislature’s full-text XML files (legislature.mi.gov/documents/mcl/, Legislative Service Bureau). Statute text, catchlines and history.',
            'home': 'https://legislature.mi.gov/Laws/ChapterIndex', 'titles': titles}, finds


# ---------------------------------------------------------------- Iowa
IA_SLIM = '{urn:legix:slim}'
IA_X = '{http://www.w3.org/1999/xhtml}'
IA_CH2T = {}


def ia_cls(e):
    return e.get('class') or ''


def ia_inline(e):
    out = [U.esc(e.text)]
    for c in e:
        t, cl = dtag(c), ia_cls(c)
        inner = ia_inline(c)
        if cl == 'iowaCodeRef':
            m = re.search(r'§\s*(\d+[A-Z]{0,2})\.(\d+[A-Z]{0,2})', ''.join(c.itertext()))
            tk = IA_CH2T.get(m.group(1)) if m else None
            out.append(f'<a href="#/code/{tk}/{m.group(1)}.{m.group(2)}">{inner}</a>' if tk else inner)
        elif cl in ('i', 'b') or t in ('i', 'b', 'em', 'strong', 'sup', 'sub'):
            tag = {'em': 'i', 'strong': 'b'}.get(t, cl if cl in ('i', 'b') else t)
            out.append(f'<{tag}>{inner}</{tag}>')
        elif cl in ('em-space', 'new-line', 'blank-line'):
            out.append(' ')
        elif t == 'table':
            rows = ''.join('<tr>' + ''.join(f'<td>{ia_inline(td).strip()}</td>' for td in tr if dtag(td) in ('td', 'th')) + '</tr>' for tr in c.iter() if dtag(tr) == 'tr')
            out.append(f'<table class="usc-table">{rows}</table>')
        else:
            out.append(inner)
        out.append(U.esc(c.tail))
    return ''.join(out)


def ia_section(sec):
    blocks, hist, notes = [], [], []
    num = head = ''

    def walk(e, stack, pending):
        for c in e:
            t, cl = dtag(c), ia_cls(c)
            if t == 'div' and cl == 'heading':
                continue
            if t == 'div' and cl == 'history':
                for item in c:
                    refs = [re.sub(r'\s+', ' ', ''.join(x.itertext())).strip() for x in item.iter() if ia_cls(x) in ('iowaActsRef', 'iowaCodeRef')]
                    txt = re.sub(r'\s+', ' ', ''.join(item.itertext())).strip()
                    for part in (re.split(r';\s*', txt) if txt.startswith('[') or not refs else refs):
                        part = part.strip(' []')
                        if not part:
                            continue
                        y = re.match(r'(\d{2,4}) Acts', part)
                        yr = ''
                        if y:
                            n = int(y.group(1))
                            yr = str(n if n > 999 else (1900 + n if n > 30 else 2000 + n))
                        else:
                            cm = re.match(r'[CS](\d{2,4})\b', part)
                            if cm:
                                n = int(cm.group(1))
                                yr = str(n if n > 999 else 1900 + n)
                        hist.append([part, yr, '', ''])
                continue
            if t == 'div' and cl == 'footnotes':
                for fn in c:
                    x = re.sub(r'\s+', ' ', ia_inline(fn)).strip()
                    if x:
                        notes.append(x)
                continue
            if t == 'p':
                h = re.sub(r'\s+', ' ', ia_inline(c)).strip()
                if not h:
                    continue
                if pending:
                    h = ''.join(f'<b class="usc-num">{U.esc(x)}.</b> ' if lv <= 2 else f'<b class="usc-num">({U.esc(x)})</b> ' for x, lv in pending) + h
                    pending = []
                blocks.append([len(stack), '/'.join(stack), h])
                continue
            if t == 'div':
                hd = next((x for x in c if dtag(x) == 'div' and ia_cls(x) == 'heading'), None)
                lab = None
                if hd is not None:
                    idn = next((x for x in hd.iter() if ia_cls(x) == 'identifier'), None)
                    lab = (''.join(idn.itertext()).strip().strip('.') if idn is not None else '') or None
                if lab:
                    walk(c, stack + [lab], pending + [(lab, len(stack) + 1)])
                    pending = []
                else:
                    walk(c, stack, pending)
                    pending = []
                continue
            if t == 'table':
                blocks.append([len(stack), '/'.join(stack), ia_inline(ET.fromstring(f'<x>{ET.tostring(c, encoding="unicode")}</x>'))])
    hd = next((x for x in sec if dtag(x) == 'div' and ia_cls(x) == 'heading'), None)
    if hd is not None:
        for x in hd.iter():
            if ia_cls(x) == 'identifier':
                num = ''.join(x.itertext()).strip()
            elif ia_cls(x) == 'headnote':
                head = re.sub(r'\s+', ' ', ''.join(x.itertext())).strip().rstrip('.')
    walk(sec, [], [])
    if not num:
        num = (sec.get('id') or '').replace('sec', '')
    first = html.unescape(re.sub('<[^>]+>', '', blocks[0][2])) if blocks else ''
    out = {'n': f'§ {num}.', 'h': head or ('Repealed' if first.startswith('Repealed') else '')}
    if re.match(r'(Repealed|Transferred|Reserved)\b', first) and len(blocks) <= 2 and not head:
        out['st'] = first.split()[0].lower()
    if blocks:
        out['b'] = blocks
    if hist:
        out['hist'] = hist
        out['src'] = '; '.join(U.esc(h[0]) for h in hist)
    if notes:
        out['notes'] = [['Note', 'Notes', ''.join(f'<p>{x}</p>' for x in notes)]]
    return num, out


def build_ia():
    base = os.path.join(RAW, 'ia')
    code_html = open(os.path.join(base, 'code.html'), encoding='utf-8', errors='replace').read()
    tnames = {m.group(1): m.group(2).strip() for m in re.finditer(r'Title ([IVX]+) - ([^<]+)<', code_html)}
    order = 'I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI'.split()
    chapters = {}
    for tn in order:
        fp = os.path.join(base, f'title_{tn}.html')
        if not os.path.exists(fp):
            continue
        for ch in re.findall(r'attachments/([0-9A-Za-z]+)_slim\.xml', open(fp, encoding='utf-8', errors='replace').read()):
            if ch not in chapters:
                chapters[ch] = tn
    IA_CH2T.update({ch: 'ia' + tn.lower() for ch, tn in chapters.items()})
    with open(os.path.join(RAW, 'ia-chapters.json'), 'w', encoding='utf-8') as f:
        json.dump(IA_CH2T, f)
    titles = []
    def chkey(ch):
        m = re.match(r'(\d+)(.*)', ch)
        return (int(m.group(1)), m.group(2))
    for tn in order:
        chs = sorted([c for c, t in chapters.items() if t == tn], key=chkey)
        key = 'ia' + tn.lower()
        tree, sections = [], []
        for ch in chs:
            fp = os.path.join(base, f'{ch}_slim.xml')
            if not os.path.exists(fp) or os.path.getsize(fp) < 200:
                continue
            try:
                root = ET.parse(fp).getroot()
            except ET.ParseError:
                print('unreadable', ch)
                continue
            body = root.find(IA_SLIM + 'Body')
            lvl = body.find(IA_SLIM + 'Level') if body is not None else None
            if lvl is None:
                continue

            def walk(node):
                kids = []
                for c in node:
                    t = dtag(c)
                    if t == 'Section':
                        num, sec = ia_section(c)
                        if num and not any(x[0] == num for x in sections):
                            sections.append((num, sec))
                            kids.append([num, sec['h'], sec.get('st', ''), 0])
                    elif t == 'Level':
                        hd = c.find(IA_SLIM + 'Heading')
                        idn = hn = ''
                        if hd is not None:
                            for x in hd.iter():
                                if ia_cls(x) == 'identifier':
                                    idn = ''.join(x.itertext()).strip()
                                elif ia_cls(x) == 'headnote':
                                    hn = ''.join(x.itertext()).strip()
                        kind = {'codeSubchapter': 'subchapter', 'codePart': 'part', 'codeDivision': 'division', 'codeArticle': 'article'}.get(ia_cls(c), 'part')
                        sub = walk(c)
                        if sub:
                            kids.append([kind, idn, va_case(hn) or hn, sub])
                    elif t == 'div' and ia_cls(c) == 'codeSectionRange':
                        kids += walk(c)
                return kids
            hd = lvl.find(IA_SLIM + 'Heading')
            hn = ''
            if hd is not None:
                hn = ''.join(x for e in hd.iter() if ia_cls(e) == 'headnote' for x in e.itertext()).strip()
            kids = walk(lvl)
            if kids:
                tree.append(['chapter', ch, va_case(hn) or hn, kids])
        if not sections:
            continue
        nsh = write_jur(key, tree, sections)
        th = va_case(re.sub(r'\s*\(Ch\.[^)]*\)\s*$', '', tnames.get(tn, f'Title {tn}')))
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tn, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'Iowa title {tn}: {len(chs)} chapters, {len(sections)} sections, {nsh} shards', flush=True)
    return {'name': 'Iowa Code', 'short': 'Iowa Code', 'through': '', 'ex': '614.1', 'cite': 'Iowa Code §',
            'law': '2026 edition, from the Iowa Legislature’s chapter XML',
            'src': 'Iowa Code (2026), from the Iowa Legislature’s per-chapter XML files (legis.iowa.gov, Legislative Services Agency). Unofficial electronic edition; statute text, headnotes and history lines.',
            'home': 'https://www.legis.iowa.gov/law/iowaCode', 'titles': titles,
            'chmap': {ch: t[2:] for ch, t in IA_CH2T.items()}}, []


# ---------------------------------------------------------------- Utah
UT_LAB = re.compile(r'\(([^()]+)\)$')


def ut_tkey(n):
    m = re.match(r'(\d+)(.*)', n)
    return (int(m.group(1)), m.group(2)) if m else (999, n)


def ut_href(ref, depth):
    """Cross-reference target: depth 0 title, 1 chapter, 2 part, 3 section, 4 subsection."""
    m = re.match(r'(\d+[A-Z]?)-', ref + '-')
    if not m:
        return ''
    t = 'ut' + m.group(1).lower()
    if depth >= 3:
        sm = re.match(r'([^()]+)((?:\([^()]+\))*)', ref)
        sub = '/'.join(re.findall(r'\(([^()]+)\)', sm.group(2)))
        return f'#/code/{t}/{sm.group(1)}' + (f'/{sub}' if sub else '')
    return f'#/code/{t}'


def ut_inline(e, const=False):
    """Inline content of a section or subsection (child subsections left out) -> HTML."""
    out = [U.esc(e.text or '')]
    for c in e:
        t = c.tag
        if t not in ('subsection', 'histories', 'catchline', 'effdate', 'enddate', 'contingent'):
            if t == 'xref':
                inner = ut_inline(c)
                href = '' if const else ut_href(c.get('refnumber') or '', int(c.get('depth')) if (c.get('depth') or '').isdigit() else 3)
                out.append(f'<a href="{U.esc(href)}">{inner}</a>' if href else inner)
            elif t == 'eol':
                out.append('<br>')
            elif t == 'tab':
                out.append(' ')
            elif t == 'char':
                out.append('□')
            elif t == 'right':
                out.append(' ' + ut_inline(c))
            elif t == 'bold':
                out.append('<b>' + ut_inline(c) + '</b>')
            elif t == 'center':
                out.append('<b>' + ut_inline(c) + '</b>')
            elif t == 'tbl':
                rows = []
                for r in c.iter('row'):
                    rows.append('<tr>' + ''.join(f'<td>{ut_inline(x)}</td>' for x in r if x.tag == 'cell') + '</tr>')
                out.append('<table>' + ''.join(rows) + '</table>')
            elif t == 'marker':
                pass
            else:
                out.append(ut_inline(c))
        out.append(U.esc(c.tail or ''))
    return ''.join(out)


def ut_blocks(sec, const=False):
    blocks = []

    def emit(depth, anchor, h):
        h = re.sub(r'\s+', ' ', h).strip()
        h = re.sub(r'^(<br>\s*)+|(\s*<br>)+$', '', h).strip()
        if h:
            blocks.append([depth, anchor, h])

    def walk(e, stack):
        # text before the first child subsection, then each child, then any text after a child (at this level)
        lead, pending = [U.esc(e.text or '')], None
        first = True
        for c in e:
            if c.tag == 'subsection':
                if first:
                    emit_lead(e, stack, ''.join(lead))
                    first = False
                elif pending is not None:
                    emit(len(stack), '/'.join(stack), pending)
                labs = re.findall(r'\(([^()]+)\)', c.get('number') or '')
                lab = labs[-1] if labs else ''
                walk(c, labs if labs else stack + [lab])
                pending = U.esc(c.tail or '')
            elif first:
                lead.append(ut_piece(c, const))
            else:
                pending = (pending or '') + ut_piece(c, const)
        if first:
            emit_lead(e, stack, ''.join(lead))
        elif pending is not None:
            emit(len(stack), '/'.join(stack), pending)

    def emit_lead(e, stack, h):
        if e.tag == 'subsection' and stack:
            h = f'<b class="usc-num">({U.esc(stack[-1])})</b> ' + h.strip()
        emit(len(stack), '/'.join(stack), h)

    walk(sec, [])
    # "(1)" with no text of its own and a deeper first child: show "(1) (a) As used ..." on one line
    out = []
    for b in blocks:
        if out and re.fullmatch(r'(?:<b class="usc-num">\([^)]*\)</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0]:
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def ut_piece(c, const=False):
    """One non-subsection child plus its tail, as inline HTML."""
    if c.tag in ('histories', 'catchline', 'effdate', 'enddate', 'contingent'):
        return U.esc(c.tail or '')
    w = ET.Element('w')
    w.append(c)
    h = ut_inline(w, const)
    w.remove(c)
    return h


def ut_section(c, const=False):
    head = re.sub(r'\s+', ' ', ''.join((c.find('catchline').itertext()) if c.find('catchline') is not None else '')).strip().rstrip('.')
    hist = []
    for h in c.iter('history'):
        txt = re.sub(r'\s+', ' ', ''.join(h.itertext())).strip()
        if txt:
            sess = h.find('modchap')
            y = re.search(r'(1[89]\d\d|20\d\d)', (sess.get('sess') if sess is not None else '') or txt)
            hist.append([txt, y.group(1) if y else '', '', ''])
    sec = {'h': head}
    b = ut_blocks(c, const)
    if b:
        sec['b'] = b
    if re.match(r'(Repealed|Renumbered|Reserved)\b', head) and len(b) <= 1:
        sec['st'] = head.split()[0].lower()
    if hist:
        sec['hist'] = hist
        sec['src'] = '; '.join(U.esc(h[0]) for h in hist)
    notes = []
    ed = c.findtext('effdate')
    en = c.find('enddate')
    if ed:
        notes.append(f'This version takes effect {ut_date(ed)}.')
    if en is not None and (en.text or '').strip():
        notes.append(f'This version is in effect until {ut_date(en.text)}.')
    if c.find('contingent') is not None:
        notes.append('This section’s effect depends on a contingency set out in the enacting bill.')
    if notes:
        sec['notes'] = [['Effective dates', 'Effective dates', ''.join(f'<p>{x}</p>' for x in notes)]]
    return sec


def ut_date(d):
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})$', (d or '').strip())
    if not m:
        return U.esc((d or '').strip())
    dt = datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
    return f'{dt.strftime("%B")} {dt.day}, {dt.year}'


def build_ut():
    base = os.path.join(RAW, 'ut')
    lst = os.path.join(base, 'list.xml')
    if not os.path.exists(lst):
        sys.exit('Run scripts/fetch_utah_code.py first (needs UTAH_CODE_TOKEN in .keys.env)')
    names = {m.group(1): html.unescape(m.group(2)).strip() for m in re.finditer(r'<title number="([^"]+)"[^>]*><catchline>([^<]*)</catchline>', open(lst, encoding='latin-1').read())}
    titles, newest = [], ''
    for tn in sorted(names, key=ut_tkey):
        fp = os.path.join(base, f'code_{tn}.xml')
        if not os.path.exists(fp):
            print('missing title', tn)
            continue
        root = ET.parse(fp).getroot()
        key = 'ut' + tn.lower()
        sections, idx = [], {}

        def walk(node):
            kids = []
            for c in node:
                if c.tag == 'section':
                    num = (c.get('number') or '').strip()
                    if not num:
                        continue
                    sec = ut_section(c)
                    sec['n'] = f'§ {num}.'
                    if num in idx:
                        # two versions: the one in effect now is shown; the other is noted with its text
                        old = sections[idx[num]][1]
                        cur, other = (old, sec) if c.findtext('effdate') else (sec, old)
                        body = ''.join(f'<p>{x[2]}</p>' for x in other.get('b', []))
                        lab = 'Version taking effect ' + ut_date(c.findtext('effdate')) if c.findtext('effdate') else 'Earlier version'
                        cur.setdefault('notes', []).append([lab, lab, body])
                        sections[idx[num]] = (num, cur)
                        continue
                    idx[num] = len(sections)
                    sections.append((num, sec))
                    kids.append([num, sec['h'], sec.get('st', ''), 0])
                elif c.tag in ('chapter', 'part'):
                    num = (c.get('number') or '').split('-')[-1]
                    h = re.sub(r'\s+', ' ', ''.join(c.find('catchline').itertext()) if c.find('catchline') is not None else '').strip()
                    sub = walk(c)
                    if sub:
                        kids.append([c.tag, num, h, sub])
            return kids
        tree = walk(root)
        if not sections:
            continue
        nsh = write_jur(key, tree, sections)
        th = names[tn]
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tn, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        newest = max(newest, datetime.date.fromtimestamp(os.path.getmtime(fp)).isoformat())
        print(f'Utah title {tn}: {len(sections)} sections, {nsh} shards', flush=True)
    # Constitution
    clist = os.path.join(base, 'constlist.xml')
    arts = re.findall(r'<article number="([^"]+)"[^>]*><catchline>([^<]*)</catchline>', open(clist, encoding='latin-1').read()) if os.path.exists(clist) else []
    sections, tree = [], []
    for an, ah in arts:
        fp = os.path.join(base, 'const_' + re.sub(r'\W+', '_', an) + '.xml')
        if not os.path.exists(fp):
            print('missing article', an)
            continue
        root = ET.parse(fp).getroot()
        rom = an.replace('Article ', '').strip()
        kids = []
        for c in root.iter('section'):
            raw = (c.get('number') or '').strip()
            m = re.search(r'(?:Sec(?:tion)?\.?\s*)?(\d+[a-z]?)$', raw)
            if rom == 'Preamble':
                num = 'Preamble'
            elif not m:
                continue
            else:
                num = f'{rom}-{m.group(1)}'
            if any(x[0] == num for x in sections):
                continue
            sec = ut_section(c, const=True)
            sec['n'] = 'Preamble.' if num == 'Preamble' else f'Art. {rom}, § {num.split("-")[1]}.'
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if rom == 'Preamble' and not kids:
            sec = ut_section(root, const=True)
            sec['n'] = 'Preamble.'
            sec['h'] = sec.get('h') or 'Preamble'
            sections.append(('Preamble', sec))
            kids.append(['Preamble', sec['h'], '', 0])
        if kids:
            tree.append(['article', rom if rom != 'Preamble' else '', html.unescape(ah).strip(), kids])
    if sections:
        nsh = write_jur('utcons', tree, sections)
        U.write_js(os.path.join(U.OUT, 'tutcons.js'), 'USC_T', {'t': 'utcons', 'h': 'Constitution of Utah', 'pos': True, 'tree': tree}, 'utcons')
        titles.insert(0, {'t': 'utcons', 'num': 'Const.', 'h': 'Constitution of Utah', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'Utah Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    d = datetime.date.fromisoformat(newest) if newest else datetime.date.today()
    return {'name': 'Utah Code and Constitution', 'short': 'Utah Code', 'const': 'Utah Const.', 'histLast': 1, 'through': '',
            'ex': '76-5-203', 'cite': 'Utah Code Ann. §',
            'law': f'XML from the Utah Legislature’s code service, downloaded {d.strftime("%B")} {d.day}, {d.year}',
            'src': 'Utah Code and the Constitution of Utah, from the Utah Legislature’s code XML service (le.utah.gov, Office of Legislative Research and General Counsel). Statute text, catchlines and amendment history; current versions with any pending versions noted.',
            'home': 'https://le.utah.gov/xcode/code.html', 'titles': titles}, []


# ---------------------------------------------------------------- Texas
TX_CODES = {   # Legislature's code abbreviation -> (name, citation form used for matching)
    'AG': ('Agriculture Code', 'Tex. Agric. Code Ann.'), 'AL': ('Alcoholic Beverage Code', 'Tex. Alco. Bev. Code Ann.'),
    'WL': ('Auxiliary Water Laws', 'Tex. Aux. Water Laws'), 'BC': ('Business & Commerce Code', 'Tex. Bus. & Com. Code Ann.'),
    'BO': ('Business Organizations Code', 'Tex. Bus. Orgs. Code Ann.'), 'CP': ('Civil Practice and Remedies Code', 'Tex. Civ. Prac. & Rem. Code Ann.'),
    'CR': ('Code of Criminal Procedure', 'Tex. Code Crim. Proc. Ann.'), 'ED': ('Education Code', 'Tex. Educ. Code Ann.'),
    'EL': ('Election Code', 'Tex. Elec. Code Ann.'), 'ES': ('Estates Code', 'Tex. Est. Code Ann.'),
    'FA': ('Family Code', 'Tex. Fam. Code Ann.'), 'FI': ('Finance Code', 'Tex. Fin. Code Ann.'),
    'GV': ('Government Code', 'Tex. Gov’t Code Ann.'), 'HS': ('Health and Safety Code', 'Tex. Health & Safety Code Ann.'),
    'HR': ('Human Resources Code', 'Tex. Hum. Res. Code Ann.'), 'IN': ('Insurance Code', 'Tex. Ins. Code Ann.'),
    'I1': ('Insurance Code - Not Codified', 'Tex. Ins. Code (not codified)'), 'LA': ('Labor Code', 'Tex. Lab. Code Ann.'),
    'LG': ('Local Government Code', 'Tex. Loc. Gov’t Code Ann.'), 'NR': ('Natural Resources Code', 'Tex. Nat. Res. Code Ann.'),
    'OC': ('Occupations Code', 'Tex. Occ. Code Ann.'), 'PW': ('Parks and Wildlife Code', 'Tex. Parks & Wild. Code Ann.'),
    'PE': ('Penal Code', 'Tex. Penal Code Ann.'), 'PR': ('Property Code', 'Tex. Prop. Code Ann.'),
    'SD': ('Special District Local Laws Code', 'Tex. Spec. Dist. Code Ann.'), 'TX': ('Tax Code', 'Tex. Tax Code Ann.'),
    'TN': ('Transportation Code', 'Tex. Transp. Code Ann.'), 'UT': ('Utilities Code', 'Tex. Util. Code Ann.'),
    'WA': ('Water Code', 'Tex. Water Code Ann.'), 'CV': ('Vernon’s Civil Statutes', 'Tex. Rev. Civ. Stat. Ann.'),
}
TX_ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX']
TX_HEAD = re.compile(r'^(TITLE|SUBTITLE|CHAPTER|SUBCHAPTER|ARTICLE)\s+([A-Z0-9][\w.\-/]*?)\.?(?:\s+(.*))?$', re.S)
TX_LEVEL = {'TITLE': 0, 'SUBTITLE': 1, 'CHAPTER': 2, 'ARTICLE': 2, 'SUBCHAPTER': 3}
TX_ACRO = {'dna', 'dwi', 'hiv', 'aids', 'ems', 'dps', 'llc', 'llp', 'lp', 'irs', 'dui', 'gps', 'atm', 'hmo', 'ppo', 'tv', 'usa', 'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix', 'ada', 'cpr', 'tdcj', 'tcole', 'ut', 'a&m', 'sb', 'hb', 'ufo', 'mhmr', 'tnrcc', 'tceq', 'tdi', 'txdot'}
TX_HISTLINE = re.compile(r'(?:Acts|Added|Amended|Reenacted|Re-enacted|Renumbered|Redesignated|Transferred|Repealed|Assigned|Expired|Enacted|Revised|Formerly|Originally|Code of|Subdiv|Text of|For text|Effective|Omitted)\b|(?:Secs?|Subsecs?|Subdivs?)\. |\((?:[A-Z][a-z]{2,8}\.? \d|Added|Amended|Repealed|Renumbered|Reenacted|TEMPORARY|Redesignated|Transferred|Revised)|\d{4}\b')
TX_STATUS = re.compile(r'[\[(]?\s*(repealed|expired|renumbered|transferred|redesignated|reserved|omitted|blank)\b', re.I)


def tx_case(h):
    h = re.sub(r'\s+', ' ', h).strip().rstrip('.')
    if re.search('[a-z]', h) or not re.search('[A-Z]{2}', h):
        return h
    out = []
    for i, w in enumerate(h.lower().split(' ')):
        if i and w in VA_SMALL:
            out.append(w)
        elif w in TX_ACRO or re.fullmatch(r'(?:[a-z]\.)+', w):
            out.append(w.upper())
        else:
            out.append(re.sub(r'(^|[(\["“\-/])([a-z])', lambda m: m.group(1) + m.group(2).upper(), w))
    return ' '.join(out)


def tx_plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', h))).strip()


def tx_key(code, value):
    """GetStatute / Docs link target -> (title key, section key) or None."""
    value = html.unescape(value).strip()
    if code == 'CN':
        m = re.match(r'(\d+)\.(.+)$', value)
        return ('txcons', f'{TX_ROMAN[int(m.group(1))]}-{m.group(2)}') if m and int(m.group(1)) < len(TX_ROMAN) else None
    if code not in TX_CODES or not re.match(r'[\w.\-]+$', value) or not re.search(r'\d', value):
        return None
    return ('tx' + code.lower(), value)


def tx_inline(h):
    """Paragraph HTML -> the site's inline HTML: simple formatting kept, statute links pointed at our own pages."""
    stack = []

    def tag(m):
        close, name, attrs = m.group(1), m.group(2).lower(), m.group(3) or ''
        if name == 'a':
            if close:
                return '</a>' if stack and stack.pop() else ''
            href = html.unescape((re.search(r'href="([^"]*)"', attrs) or [None, ''])[1])
            k = None
            g = re.search(r'GetStatute\.aspx\?Code=(\w+)&Value=(.+)$', href) or re.search(r'/Docs/(\w+)/htm/[^#]*#(.+)$', href)
            if g:
                k = tx_key(g.group(1).upper(), g.group(2))
            stack.append(bool(k))
            return f'<a href="#/code/{k[0]}/{k[1]}">' if k else ''
        if name == 'br':
            return '<br>'
        if name in ('b', 'i', 'u', 'em', 'strong', 'sup', 'sub'):
            return f'</{name}>' if close else f'<{name}>'
        return ''
    out = re.sub(r'<(/?)(\w+)([^>]*)>', tag, h)
    out = re.sub(r'(?:\s*<br>\s*)+$', '', re.sub(r'^(?:\s*<br>\s*)+', '', re.sub(r'\s+', ' ', out).strip()))
    return out.replace('\xa0', ' ')


def tx_table(t):
    rows = []
    for tr in re.findall(r'<tr\b.*?</tr>', t, re.S):
        cells = re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', tr, re.S)
        if any(tx_plain(c) for c in cells):
            rows.append('<tr>' + ''.join(f'<td>{tx_inline(c)}</td>' for c in cells) + '</tr>')
    return f'<table class="usc-table">{"".join(rows)}</table>' if rows else ''


TX_TOKEN = re.compile(r'<p\b([^>]*)>(.*?)</p>|(<table\b.*?</table>)|<div class="full">(.*?)</div>\s*</div>', re.S)


def tx_paras_to_blocks(paras):
    """[(indent_level or None, html)] -> blocks [depth, anchor, html]; indent (7ex, 13ex, 19ex ...) gives the nesting."""
    blocks, stack, ind = [], [], []   # labels, and the indent each was printed at
    for lvl, h in paras:
        if h.startswith('<table'):
            blocks.append([len(stack), '/'.join(stack), h])
            continue
        if not tx_plain(h):
            continue
        m = re.match(r'((?:<[^>]+>)*)\(([0-9A-Za-z]{1,6}(?:-[0-9A-Za-z]{1,4})?)\)\s*', h)
        if m:
            if lvl is None:
                lvl = ind[-1] if ind else 0
            while ind and ind[-1] >= lvl:
                ind.pop()
                stack.pop()
            lab = m.group(2)
            stack.append(lab)
            ind.append(lvl)
            h = f'<b class="usc-num">({U.esc(lab)})</b> ' + m.group(1) + h[m.end():]
        elif lvl is not None:
            while ind and ind[-1] > lvl:
                ind.pop()
                stack.pop()
        blocks.append([len(stack), '/'.join(stack), h])
    return blocks


def tx_hist(lines):
    out = []
    for raw in lines:
        t = tx_plain(raw)
        if not t or (t.endswith(':') and len(t) < 40):
            continue
        d = re.search(r'eff(?:ective|\.)? ([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})', t)
        date = iso(d.group(1)) if d else ''
        if not date:
            ds = [iso(x) for x in re.findall(r'[A-Z][a-z]{2,8}\.? \d{1,2}, \d{4}', t)]
            date = max([x for x in ds if x], default='')
        if not date:
            y = re.search(r'\b(1[89]\d\d|20\d\d)\b', t)
            date = y.group(1) if y else ''
        link = re.search(r'href="(?:https?:)?//(capitol\.texas\.gov/tlodocs[^"]+)"', raw)
        out.append([t, date, '', 'https://' + link.group(1) if link else ''])
    return out


def tx_parse_file(path, code):
    """One chapter file -> list of raw sections {num, kind, head, paras, hist, path, notes}."""
    s = open(path, encoding='utf-8-sig', errors='replace').read()
    s = s[s.find('<body'):]
    heads, secs, cur, armed, pending, leads = {}, [], None, None, [], []
    kinds = set(TX_LEVEL) if code == 'CN' else set(TX_LEVEL) - {'ARTICLE'}

    def close():
        nonlocal cur
        cur = None
    for m in TX_TOKEN.finditer(s):
        if m.group(3):
            blk = tx_table(m.group(3))
            if blk and cur is not None and not cur['inhist']:
                cur['paras'].append((None, blk))
            continue
        if m.group(2) is None:
            inner, attrs = re.sub(r'<div class="right">', ' ', m.group(4)), ' style="text-indent:7ex;" class="left"'
        else:
            attrs, inner = m.group(1) or '', m.group(2)
        if re.fullmatch(r'(?:\s*<a name="[^"]*"></a>)+\s*', inner):
            close()
            leads = []
            armed = re.search(r'name="([^"]*)"', inner).group(1)
            continue
        txt = tx_plain(inner)
        if not txt:
            continue
        if 'class="center"' in attrs:
            hm = TX_HEAD.match(txt)
            if hm and hm.group(1) in kinds and cur is None:
                k = hm.group(1)
                for kk in [x for x in heads if TX_LEVEL[x] >= TX_LEVEL[k]]:
                    del heads[kk]
                heads[k] = (hm.group(2), tx_case(hm.group(3) or ''))
                armed = None
                continue
            if re.match(r'(?i)(for )?text of (section|article)|for text of', txt) or cur is None or cur['inhist']:
                if re.match(r'(?i)(for |text of|effective)', txt):
                    pending.append(txt)
            else:
                cur['paras'].append((None, '<b>' + tx_inline(inner) + '</b>'))
            continue
        ind = re.search(r'text-indent:\s*(\d+)ex', attrs)
        if armed is not None:
            name, armed = armed, None
            i = inner.find('</a>')
            lab = tx_plain(inner[:i]) if i >= 0 else ''
            lm = re.match(r'(Sec|Art)\.\s*(\S+?)\.(?:\s+(.*))?$', lab, re.S)
            if lm:
                head, rest = (lm.group(3) or '').strip(), inner[i + 4:]
                num, kind = lm.group(2), lm.group(1)
            elif name.upper().startswith('PR.'):
                head, rest, num, kind = '', inner, 'Preamble', 'Pre'
            elif re.match(r'(?i)(for )?text of ', txt):   # a version note sitting in the section's slot
                pending.append(txt)
                armed = name
                continue
            elif (lm := re.match(r'(Sec|Art)\.\s*(\S+?)\.\s+(.+?\.)(?:\s{2}|\s*$)', inner, re.S)) and not inner.startswith('<'):
                head, rest, num, kind = lm.group(3).strip(), inner[lm.end():], lm.group(2), lm.group(1)
            elif name[:1].isdigit():   # an introductory paragraph before the section's own label (e.g. Const. art. I)
                leads.append((0, tx_inline(inner)))
                armed = name
                continue
            else:   # an anchor inside a section's text, not a new section
                cur = secs[-1] if secs else None
                if cur is not None and not cur['inhist']:
                    cur['paras'].append((None, tx_inline(inner)))
                continue
            cur = {'num': num, 'kind': kind, 'head': head, 'paras': [], 'hist': [], 'inhist': False, 'notes': pending,
                   'path': [(k, heads[k][0], heads[k][1]) for k in sorted(heads, key=lambda x: TX_LEVEL[x])], 'name': name}
            pending = []
            cur['paras'] += leads
            leads = []
            secs.append(cur)
            if tx_plain(rest):
                cur['paras'].append((0, tx_inline(rest)))
            continue
        if cur is None:
            continue
        if cur['inhist'] or (not ind and 'padding-left' not in attrs and 'class="right"' not in attrs and TX_HISTLINE.match(txt)):
            cur['inhist'] = True
            cur['hist'].append(inner)
            continue
        cur['paras'].append(((int(ind.group(1)) - 7) // 6 if ind else None, tx_inline(inner)))
    return secs


def tx_nat(name):
    return [int(x) if x.isdigit() else x for x in re.findall(r'\d+|[a-z]+', name.lower())]


def build_tx():
    base = os.path.join(RAW, 'tx')
    if not os.path.exists(os.path.join(base, 'dl.json')):
        sys.exit('Run scripts/fetch_texas_statutes.py first')
    dl = {c['code']: c for c in json.load(open(os.path.join(base, 'dl.json'), encoding='utf-8-sig'))['StatuteCode']}
    roman = lambda a: TX_ROMAN[int(a)] if str(a).isdigit() and int(a) < len(TX_ROMAN) else str(a)
    jur, order = {}, ['CN'] + sorted((c for c in TX_CODES), key=lambda c: TX_CODES[c][0])
    status_n = collections.Counter()
    for code in order:
        d = os.path.join(base, code.lower())
        files = sorted((f for f in os.listdir(d) if f.lower().endswith('.htm') and not re.search(r'copy|[-_.]old|\.ap\.htm$', f, re.I)),
                       key=lambda f: (0 if f.lower().endswith('.pr.htm') else 1, tx_nat(f)))
        raw = []
        for f in files:
            raw += tx_parse_file(os.path.join(d, f), code)
        key = 'txcons' if code == 'CN' else 'tx' + code.lower()
        sections, idx, tree, nodes = [], {}, [], {}
        for r in raw:
            num = r['num']
            art = None
            if code == 'CN' and num != 'Preamble':
                art = roman(next((p[1] for p in r['path'] if p[0] == 'ARTICLE'), ''))
                num = f'{art}-{num}'
            head, st, body0 = r['head'].strip(), '', None
            if code == 'CN' and r['num'] == 'Preamble':
                head = 'Preamble'
            sm = TX_STATUS.match(head)
            if sm and (re.search('[a-z]', head) or head[:1] in '[(' or re.fullmatch(r'(REPEALED|RESERVED.*|EXPIRED|RENUMBERED|OMITTED)', head.strip('. '))):
                st = sm.group(1).lower()
                if st == 'expired':
                    st = 'repealed'
                if re.search('[a-z]', head):
                    body0 = [0, '', U.esc(head)]
                head = st.capitalize() if body0 else tx_case(head.strip('[] .'))
            else:
                head = tx_case(head)
            blocks = tx_paras_to_blocks(r['paras'])
            if body0:
                blocks.insert(0, body0)
            if code == 'CN' and not st and r['hist'] and re.match(r'\s*\(Repealed', tx_plain(r['hist'][0])):
                st = 'repealed'
            hist = tx_hist(r['hist'])
            n = ('Preamble.' if num == 'Preamble' else f'Art. {art}, § {r["num"]}.' if code == 'CN' else
                 (f'Art. {num}.' if r['kind'] == 'Art' else f'§ {num}.'))
            sec = {'n': n, 'h': head}
            if blocks:
                sec['b'] = blocks
            if st:
                sec['st'] = st
            if hist:
                sec['hist'] = hist
                sec['src'] = ' '.join(U.esc(h[0]) for h in hist)
            notes = [f'<span class="usc-sh">{U.esc(x)}</span>' for x in r['notes']]
            if num in idx:   # another version of the same section (effective later, or alternative text)
                old = sections[idx[num]][1]
                old.setdefault('b', [])
                old['b'].append([0, '', '<span class="usc-sh">Other version of this section</span>'])
                old['b'] += [[0, '', x] for x in notes] + sec.get('b', [])
                old['hist'] = old.get('hist', []) + hist
                if old.get('st') and not st:
                    old.pop('st')
                    old['h'] = head or old['h']
                continue
            if notes:
                sec['b'] = [[0, '', x] for x in notes] + sec.get('b', [])
            idx[num] = len(sections)
            sections.append((num, sec))
            parent, pk = tree, ()
            for k, pn, ph in r['path']:
                pk += (k, pn)
                if pk not in nodes:
                    nodes[pk] = [k.lower(), roman(pn) if k == 'ARTICLE' else pn, ph, []]
                    parent.append(nodes[pk])
                parent = nodes[pk][3]
            parent.append([num, '', '', 0])
            status_n[st] += 1
        leafsec = dict(sections)

        def fillleaf(n):
            for c in n:
                if isinstance(c[3], list):
                    fillleaf(c[3])
                else:
                    c[1], c[2] = leafsec[c[0]]['h'], leafsec[c[0]].get('st', '')
        fillleaf(tree)
        jur[key] = (code, tree, sections)
        print(f'Texas {code}: {len(sections)} sections', flush=True)
    known = {(k, n) for k, (_, _, secs) in jur.items() for n, _ in secs}

    def fixlinks(b):
        return re.sub(r'<a href="#/code/(\w+)/([^"]+)">(.*?)</a>', lambda m: m.group(0) if (m.group(1), m.group(2)) in known else m.group(3), b)
    titles, newest = [], ''
    for key, (code, tree, sections) in jur.items():
        for _, sec in sections:
            for b in sec.get('b', []):
                b[2] = fixlinks(b[2])
        nsh = write_jur(key, tree, sections)
        name = 'Constitution of Texas' if code == 'CN' else TX_CODES[code][0]
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': name, 'pos': True, 'tree': tree}, key)
        t = {'t': key, 'num': 'Const.' if code == 'CN' else code, 'h': name, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st')),
             'cite': 'Tex. Const.' if code == 'CN' else TX_CODES[code][1]}
        if code == 'CR':
            t['art'] = 1   # the Code of Criminal Procedure is divided into articles ("art. 38.23")
        titles.append(t)
        newest = max(newest, datetime.date.fromtimestamp(os.path.getmtime(os.path.join(base, code + '.htm.zip'))).isoformat())
        print(f'Texas {code}: {len(sections)} sections, {nsh} shards', flush=True)
    d = datetime.date.fromisoformat(newest)
    return {'name': 'Texas Statutes and Constitution', 'short': 'Texas', 'codes': 1, 'through': '',
            'law': f'HTML downloads from the Texas Legislative Council’s Texas Constitution and Statutes site, downloaded {d.strftime("%B")} {d.day}, {d.year}',
            'ex': '22.01', 'cite': 'Tex.',
            'src': 'Texas Constitution and Statutes, from the downloadable code files of the Texas Legislative Council (statutes.capitol.texas.gov), which the Council publishes as a public service. Statute text, section headings and the Council’s history lines (session-law citations); sections with more than one version in force over time show each version.',
            'home': 'https://statutes.capitol.texas.gov/', 'titles': titles}, []


# ---------------------------------------------------------------- Washington
WA_RAW = os.path.join(RAW, 'wa')
WA_ACRO = {'dna', 'dwi', 'hiv', 'aids', 'ems', 'llc', 'llp', 'irs', 'dui', 'gps', 'atm', 'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix',
           'u.s.', 'dshs', 'dnr', 'rcw', 'wac', 'ada', 'cpr', 'wsu', 'psychiatric'}
WA_CITE = r'\d{1,2}[A-Z]?\.\d{1,3}[A-Z]?\.\d{1,4}[A-Z]?'
WA_SECLINE = re.compile(r'^RCW (' + WA_CITE + r')  ')
WA_LAB = re.compile(r'\((?:\d{1,3}[a-z]?|[a-z]{1,2}|[ivx]{1,5}|[A-Z]{1,2}|[IVX]{1,5})\)')
WA_LABCHAIN = re.compile(r'^((?:' + WA_LAB.pattern + r')+)(?:\s+|$)')
WA_HISTEND = re.compile(r'\[\s*(?:Code |Rem\. Supp\. |Formerly )?(?:1[89]|20)\d\d[^\[\]]*\]\s*$')
WA_NOTESTART = re.compile(r'^[A-Z][\w ,’\'/&\-]*(?:—[^:]{0,100})?: ')
WA_FOOT = re.compile(r'^(?:Certified on \d|Combined Chapter \S+ RCW$|Page \d+$)')


def wa_case(h):
    h = re.sub(r'\s+', ' ', h).strip().rstrip('.')
    if re.search('[a-z]', h) or not h:
        return h
    out, cap = [], True
    for tok in re.split(r'(\s+|—|–|/|\(|\)|-)', h.lower()):
        if not tok:
            continue
        if re.fullmatch(r'\s+|-|/|\)', tok):
            out.append(tok)
        elif tok in '—–(':
            out.append(tok)
            cap = True
        else:
            if not cap and tok in VA_SMALL:
                out.append(tok)
            elif tok in WA_ACRO:
                out.append(tok.upper())
            else:
                out.append(tok[:1].upper() + tok[1:])
            cap = False
    return ''.join(out)


def wa_ltype(lab, stack):
    if lab[0].isdigit():
        return 'n'
    low = lab.islower()
    L, R = ('a', 'r') if low else ('A', 'R')
    if re.fullmatch('[ivx]+' if low else '[IVX]+', lab):
        for t, l in reversed(stack):
            if t == L:
                if len(l) == 1 and len(lab) == 1 and ord(l) + 1 == ord(lab) and stack[-1][0] == L:
                    return L
                break
        if stack and stack[-1][0] == R:
            return R
        return R if stack and stack[-1][0] in (L, 'n') else L
    return L


def wa_blocks(paras, ltype=None):
    """paras: inline-HTML paragraphs -> [[depth, anchor, html]]; (1)(a)(i)(A) labels give the nesting (the PDF has no indentation)."""
    blocks, stack = [], []
    for p in paras:
        p = re.sub(r'\s+', ' ', p).strip()
        if not p:
            continue
        m = WA_LABCHAIN.match(p)
        if m:
            labs = re.findall(r'\(([^()]+)\)', m.group(1))
            for lab in labs:
                t = (ltype or wa_ltype)(lab, stack)
                idx = max((i for i, (tt, _) in enumerate(stack) if tt == t), default=None)
                if idx is not None:
                    stack = stack[:idx] + [(t, lab)]
                elif t == 'n':
                    stack = [(t, lab)]
                else:
                    stack = stack + [(t, lab)]
            head = ' '.join(f'<b class="usc-num">({l})</b>' for l in labs)
            blocks.append([len(stack), '/'.join(l for _, l in stack), (head + ' ' + p[m.end():].strip()).strip()])
        else:
            blocks.append([len(stack), '/'.join(l for _, l in stack), p])
    out = []
    for b in blocks:   # "(1)" with no text of its own and a deeper first child: one line "(1) (a) ..."
        if out and re.fullmatch(r'(?:<b class="usc-num">\([^)]*\)</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0]:
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def wa_join(lines):
    s = ''
    for t in lines:
        t = t.strip()
        if not t:
            continue
        s = s + t if s and (s[-1] in '-—' or t[0] == '—') else (s + ' ' + t if s else t)
    return s


def wa_hist(inner):
    inner = re.sub(r'\s+', ' ', inner).strip().rstrip('.').strip()
    rows = []
    for it in re.split(r';\s*|\.\s+Prior:\s*', inner):
        it = re.sub(r'^Prior:\s*', '', it.strip()).strip().rstrip('.')
        if not it:
            continue
        it = re.sub(r'\bss (\d)', r'§§ \1', it)
        it = re.sub(r'\bs (\d)', r'§ \1', it)
        y = re.search(r'(1[89]\d\d|20\d\d)', it)
        rows.append([it, y.group(1) if y else '', '', ''])
    rows.reverse()   # the Code Reviser lists newest first; the site shows oldest first
    return rows


def wa_pdf_lines(path):
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False)
    out = []
    with pymupdf.open(path) as doc:
        for pg in doc:
            for b in pg.get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    t = ''.join(s['text'] for s in l['spans']).rstrip()
                    if t.strip() and not WA_FOOT.match(t.strip()):
                        out.append((l['bbox'][0], t))
    return out


def wa_chapter(path, ckey):
    """One COMBINEDCHAPTER PDF -> (caption, [(num, heading, paragraphs, hist_inner, notes)])."""
    lines = wa_pdf_lines(path)
    if not lines:
        return '', []
    margin = min(x for x, _ in lines)
    first = next((i for i, (_, t) in enumerate(lines) if WA_SECLINE.match(t)), None)
    head = lines[:first] if first is not None else []
    cap, toc, cur, mode = [], {}, None, 0
    for hx, t in head:
        t = t.strip()
        if mode == 0:
            if t.startswith('Chapter '):
                mode = 1
        elif mode == 1:
            if t == 'Sections':
                mode = 2
            else:
                cap.append(t)
        else:
            if re.fullmatch(WA_CITE, t):
                cur = t
                toc[cur] = []
            elif cur and hx > margin + 50:   # heading lines are indented; notes under the list are not
                toc[cur].append(t)
    caption = wa_join(cap)
    toc = {k: wa_join(v) for k, v in toc.items()}
    if first is None:
        return caption, []
    secs, cursec = [], None
    for x, t in lines[first:]:
        m = WA_SECLINE.match(t)
        if m and m.group(1).startswith(ckey + '.') and (not toc or m.group(1) in toc):
            cursec = {'num': m.group(1), 'lines': [(x, t[m.end():])]}
            secs.append(cursec)
        elif cursec:
            cursec['lines'].append((x, t))
    out = []
    thr = margin + 18
    for s in secs:
        paras, notes, cur, hist, histdone = [], [], None, None, False
        for i, (x, t) in enumerate(s['lines']):
            if not histdone:
                if cur is None or (x >= thr and i):
                    if cur is not None:
                        paras.append(wa_join(cur))
                    cur = [t]
                else:
                    cur.append(t)
                j = wa_join(cur)
                if WA_HISTEND.search(j):
                    paras.append(j)
                    cur, histdone = None, True
            else:
                s_t = t.strip()
                prev = notes[-1] if notes else None
                if prev is None or (WA_NOTESTART.match(s_t) and re.search(r'[.\]”"]$', prev[-1].strip())):
                    notes.append([s_t])
                else:
                    prev.append(s_t)
        if cur is not None:
            paras.append(wa_join(cur))
        # heading: from the contents list, else up to the first double space
        first_p = paras[0] if paras else ''
        h = toc.get(s['num'], '')
        rest = None
        if h:
            ws = h.split()
            for k in range(len(ws), 0, -1):   # longest run of the listed heading's words that the text really starts with
                m = re.match(r'\s*(\[[^\]]*\]\s*)?' + r'\s+'.join(re.escape(w) for w in ws[:k]) + r'(?=\s|$)\s*', first_p)
                if m:
                    h, rest = (m.group(1) or '') + ' '.join(ws[:k]), first_p[m.end():]
                    break
        if rest is None:
            raw = s['lines'][0][1].strip()
            if '  ' in raw:
                h = raw.split('  ', 1)[0]
                rest = first_p[len(h):].strip()
            else:
                h, rest = h or first_p, (first_p if h else '')
        paras[0:1] = [rest] if paras else []
        if histdone:
            m = WA_HISTEND.search(paras[-1]) if paras else None
            if m is None:
                print('NOHIST', s['num'], paras[-1:] , flush=True)
            else:
                hist = paras[-1][m.start() + 1:m.end()].rsplit(']', 1)[0]
                paras[-1] = paras[-1][:m.start()].strip()
        out.append((s['num'], h, [p for p in paras if p.strip()], hist, [wa_join(n) for n in notes]))
    return caption, out


def wa_section(num, h, paras, hist, notes):
    head = re.sub(r'\s+', ' ', h).strip().rstrip('.').strip()
    sec = {'h': head}
    b = wa_blocks([U.esc(p) for p in paras])
    if b:
        sec['b'] = b
    if re.match(r'(Repealed|Decodified|Recodified|Reserved|Expired|Vacant)\b', head) and len(b) <= 1:
        sec['st'] = head.split()[0].lower()
    if hist:
        rows = wa_hist(hist)
        if rows:
            sec['hist'] = rows
            sec['src'] = '; '.join(U.esc(r[0]) for r in reversed(rows))
    nt = []
    for n in notes:
        if not re.search('[a-z]', n):   # a subchapter heading that follows the section in the PDF, not a note
            continue
        lab = n.split(': ')[0] if ': ' in n[:100] else 'Note'
        nt.append([lab, lab, '<p>' + U.esc(n) + '</p>'])
    if nt:
        sec['notes'] = nt
    return sec


WA_XREF = re.compile(r'RCW\s+(' + WA_CITE + r')((?:(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or|through)\s+)' + WA_CITE + r')*)')


def wa_link(h, have):
    def one(c):
        k = f'wa{c.split(".")[0].lower()}/{c}'
        return f'<a href="#/code/wa{c.split(".")[0].lower()}/{c}">{c}</a>' if k in have else c

    def fix(m):
        rest = re.sub(WA_CITE, lambda x: one(x.group(0)), m.group(2))
        return m.group(0)[:m.start(1) - m.start(0)] + one(m.group(1)) + rest
    return WA_XREF.sub(fix, h)


def wa_inline(frag):
    """HTML fragment of the Constitution file -> safe inline HTML (bold, italic and line breaks kept)."""
    out, stack = [], []
    for tok in re.split(r'(<[^>]+>)', frag):
        if not tok:
            continue
        if tok.startswith('<'):
            if re.match(r'<span\b', tok):
                tag = 'b' if 'font-weight:bold' in tok else 'i' if 'font-style:italic' in tok else ''
                stack.append(tag)
                if tag:
                    out.append(f'<{tag}>')
            elif tok.startswith('</span'):
                tag = stack.pop() if stack else ''
                if tag:
                    out.append(f'</{tag}>')
            elif re.match(r'<br\b', tok):
                out.append('<br>')
        else:
            out.append(U.esc(html.unescape(tok)))
    return re.sub(r'\s+', ' ', ''.join(out)).strip()


def wa_const():
    fp = os.path.join(WA_RAW, 'WA_CONSTITUTION.htm')
    if not os.path.exists(fp):
        return [], [], 0
    s = open(fp, encoding='utf-8', errors='replace').read()
    units, depth, start, pos = [], 0, 0, 0
    for m in re.finditer(r'<(/?)(div|table)\b[^>]*?(/?)>', s):
        if m.group(3) == '/':
            continue
        if not m.group(1):
            if depth == 0:
                start = m.start()
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                units.append(s[start:m.end()])
    arts, cur, sec, skipped = [], None, None, 0
    mode = None
    for u in units:
        tag = 'table' if u.startswith('<table') else 'div'
        attrs = re.match(r'<\w+([^>]*)>', u).group(1)
        text = html.unescape(re.sub(r'<[^>]+>', '', u)).strip()
        if tag == 'div' and 'text-align:center' in attrs:
            if text == 'PREAMBLE':
                cur = {'rom': 'Preamble', 'h': 'Preamble', 'secs': []}
                arts.append(cur)
                sec = {'num': 'Preamble', 'head': 'Preamble', 'paras': [], 'notes': [], 'hist': []}
                cur['secs'].append(sec)
                mode = 'cap'
                continue
            m = re.fullmatch(r'ARTICLE ([IVXL]+)', text)
            if m:
                cur = {'rom': m.group(1), 'h': '', 'secs': []}
                arts.append(cur)
                sec, mode = None, 'cap'
            elif mode == 'cap' and cur and not cur['h'] and cur['rom'] != 'Preamble':
                cur['h'] = text
            elif text.startswith('SEPARATE ARTICLE'):
                sec = None
            continue
        if cur is None:
            continue
        mode = None
        if 'margin-top:0.25in;margin-bottom:0.25in' in attrs.replace(' ', ''):
            continue    # the "NOTES:" label
        if 'margin-bottom:0.2in' in attrs:
            if sec is not None:
                inner = wa_inline(u)
                lab = re.sub(r'\s*—\s*Art\..*$', '', re.sub(r'<[^>]+>', '', inner.split('</b>')[0]).strip()).strip() or 'Note'
                sec['notes'].append([lab, inner])
            continue
        if tag == 'table':
            if sec is not None:
                rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', u, re.S)
                sec['paras'].append('<table>' + ''.join('<tr>' + ''.join(f'<td>{wa_inline(c)}</td>' for c in re.findall(r'<td\b[^>]*>(.*?)</td>', r, re.S)) + '</tr>' for r in rows) + '</table>')
            continue
        m = re.match(r'\s*<span style="font-weight:bold;">SECTION\s+(\d+[A-Za-z]?)\s+(.*?)</span>(.*)$', re.sub(r'^<div[^>]*>', '', u), re.S)
        if m and 'text-indent:0.5in' in attrs:
            sec = {'num': m.group(1).lower(), 'head': html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip(),
                   'paras': [], 'notes': [], 'hist': []}
            cur['secs'].append(sec)
            body = re.sub(r'</div>$', '', m.group(3))
            if wa_inline(body):
                sec['paras'].append(wa_inline(body))
            continue
        if sec is None:
            skipped += 1
            continue
        sec['paras'].append(wa_inline(re.sub(r'^<div[^>]*>|</div>$', '', u)))
    return arts, units, skipped


def wa_const_section(sec):
    paras = [p for p in sec['paras'] if p]
    hist = []
    if paras:
        m = re.search(r'\s*\[(?:<b>)?(AMENDMENT[^\]]*)\]\s*$', paras[-1])
        if m:
            inner = re.sub(r'</?[bi]>', '', m.group(1))
            paras[-1] = paras[-1][:m.start()].strip()
            for part in re.split(r';\s*(?=AMENDMENT)', inner):
                part = part.strip().rstrip('.')
                y = re.search(r'Approved[^.]*?(\d{4})', part) or re.search(r'(1[89]\d\d|20\d\d)', part)
                hist.append([part, y.group(1) if y else '', '', ''])
            hist.reverse()
        paras = [p for p in paras if p]
    head = wa_case(sec['head'])
    out = {'h': head}
    b = wa_blocks(paras)
    if b:
        out['b'] = b
    if re.match(r'(Repealed|Reserved)\b', head) and len(b) <= 1:
        out['st'] = head.split()[0].lower()
    if hist:
        out['hist'] = hist
        out['src'] = '; '.join(U.esc(h[0]) for h in hist)
    if sec['notes']:
        out['notes'] = [[lab, lab, f'<p>{inner}</p>'] for lab, inner in sec['notes']]
    return out


def build_wa():
    base = WA_RAW
    if not os.path.isdir(os.path.join(base, 'chapters')):
        sys.exit('Run scripts/fetch_washington_code.py first')
    parsed = {}   # title key -> (heading, [(chapter, caption, [(num, sec)])])
    have = set()
    for tk in sorted(os.listdir(os.path.join(base, 'chapters')), key=ut_tkey):
        tf = os.path.join(base, 'titles', tk + '.htm')
        th = tk
        if os.path.exists(tf):
            m = re.search(r'CaptionsTitles -->(.*?)<!-- field:', open(tf, encoding='utf-8', errors='replace').read(), re.S)
            if m:
                th = wa_case(html.unescape(re.sub(r'<[^>]+>', '', m.group(1))))
        chs = []
        d = os.path.join(base, 'chapters', tk)
        for fn in sorted(os.listdir(d), key=lambda f: [(int(x) if x.isdigit() else 0, x) for x in re.findall(r'\d+|[A-Za-z]+', f[:-4])]):
            if not fn.endswith('.pdf'):
                continue
            ck = fn[:-4]
            cap, rows = wa_chapter(os.path.join(d, fn), ck)
            secs, idx = [], {}
            for num, h, paras, hist, notes in rows:
                sec = wa_section(num, h, paras, hist, notes)
                sec['n'] = f'§ {num}.'
                if num in idx:   # a second version of the section (effective-date variants): kept as a note on the one in force
                    old = secs[idx[num]][1]
                    fut = lambda x: bool(re.search(r'\(Effective (?!until)', x['h'] + ' ' + ''.join(y[2] for y in x.get('b', [])[:1])[:80]))
                    cur, other = (sec, old) if fut(old) and not fut(sec) else (old, sec)
                    lab = re.search(r'\((Effective[^)]*)\)', other['h'] + ' ' + ''.join(x[2] for x in other.get('b', [])[:1]))
                    lab = lab.group(1).rstrip('.') if lab else 'Other version'
                    cur.setdefault('notes', []).append([lab, lab, ''.join(f'<p>{x[2]}</p>' for x in other.get('b', []))])
                    secs[idx[num]] = (num, cur)
                    continue
                idx[num] = len(secs)
                secs.append((num, sec))
                have.add(f'wa{tk.lower()}/{num}')
            if secs:
                chs.append((ck, wa_case(cap), secs))
        if chs:
            parsed[tk] = (th, chs)
    titles, newest = [], ''
    for tk, (th, chs) in parsed.items():
        key = 'wa' + tk.lower()
        sections, tree = [], []
        for ck, cap, secs in chs:
            kids = []
            for num, sec in secs:
                for b in sec.get('b', []):
                    b[2] = wa_link(b[2], have)
                for n in sec.get('notes', []):
                    n[2] = wa_link(n[2], have)
                sections.append((num, sec))
                kids.append([num, sec['h'], sec.get('st', ''), 0])
            tree.append(['chapter', ck, cap, kids])
        nsh = write_jur(key, tree, sections)
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tk, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'RCW title {tk}: {len(sections)} sections, {nsh} shards', flush=True)
    # Constitution
    arts, _, skipped = wa_const()
    sections, tree = [], []
    for a in arts:
        kids = []
        for s in a['secs']:
            num = 'Preamble' if s['num'] == 'Preamble' else f"{a['rom']}-{s['num']}"
            if any(x[0] == num for x in sections):
                continue
            sec = wa_const_section(s)
            sec['n'] = 'Preamble.' if num == 'Preamble' else f"Art. {a['rom']}, § {s['num']}."
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if kids:
            tree.append(['article', a['rom'] if a['rom'] != 'Preamble' else '', wa_case(a['h']), kids])
    if sections:
        nsh = write_jur('wacons', tree, sections)
        U.write_js(os.path.join(U.OUT, 'twacons.js'), 'USC_T', {'t': 'wacons', 'h': 'Constitution of Washington', 'pos': True, 'tree': tree}, 'wacons')
        titles.insert(0, {'t': 'wacons', 'num': 'Const.', 'h': 'Constitution of Washington', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'Washington Constitution: {len(sections)} sections, {nsh} shards ({skipped} intro paragraphs not shown)', flush=True)
    cur = ''
    pi = os.path.join(base, 'RcwPublishInfo.xml')
    if os.path.exists(pi):
        m = re.search(r'<CurrencyDate>([^<]+)</CurrencyDate>', open(pi, encoding='utf-8-sig').read())
        cur = m.group(1) if m else ''
    d = datetime.date.fromtimestamp(os.path.getmtime(os.path.join(base, 'WA_CONSTITUTION.htm')))
    return {'name': 'Revised Code of Washington and Constitution', 'short': 'RCW', 'const': 'Wash. Const.', 'through': '',
            'ex': '9A.36.011', 'cite': 'Wash. Rev. Code §',
            'law': f'Combined-chapter files from the Washington State Legislature’s law-file server, current through {cur or "the latest Code Reviser release"}; downloaded {d.strftime("%B")} {d.day}, {d.year}',
            'src': 'Revised Code of Washington and the Washington Constitution, from the Washington State Legislature (Office of the Code Reviser; lawfilesext.leg.wa.gov). Statute text, session-law history and the Reviser’s notes.',
            'home': 'https://app.leg.wa.gov/rcw/', 'sec': 'https://app.leg.wa.gov/rcw/default.aspx?cite={k}', 'titles': titles}, []


# ---------------------------------------------------------------- Oregon
OR_RAW = os.path.join(RAW, 'or')
OR_NUM = r'\d{1,3}[A-Z]?\.\d{3,4}[A-Z]?'
OR_START = re.compile(r'^\s*(' + OR_NUM + r')(?:\s+(?:to|and)\s+(' + OR_NUM + r'))?(?=[\s\[]|$)')
OR_XREF = re.compile(r'\bORS\s+(' + OR_NUM + r')((?:(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or|to)\s+)' + OR_NUM + r')*)')
OR_HIST = re.compile(r'\s*\[((?=[^\[\]]*(?:\bc\.\s?\d|Formerly\b|\bs\.s\.))[^\[\]]*)\]\s*$')
OR_ACRO = {'ors', 'dna', 'dui', 'hiv', 'aids', 'ems', 'llc', 'llp', 'irs', 'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix'}
OR_CH2T = {}


def or_ltype(lab, stack):
    """ORS nesting is (1), (a), (A), (i), (I): a roman numeral is a roman level unless it continues the letters above it ((h), (i))."""
    if lab[0].isdigit():
        return 'n'
    low = lab.islower()
    L, R = ('a', 'r') if low else ('A', 'R')
    if re.fullmatch('[ivx]+' if low else '[IVX]+', lab):
        if stack and stack[-1][0] == L and len(stack[-1][1]) == 1 and len(lab) == 1 and ord(stack[-1][1]) + 1 == ord(lab):
            return L
        return R if stack else L
    return L


def or_inline(frag):
    """Word-exported HTML fragment -> safe inline HTML (italic, bold, superscript kept)."""
    out = []
    for tok in re.split(r'(<[^>]+>)', frag):
        if not tok:
            continue
        if tok.startswith('<'):
            m = re.match(r'<(/?)(i|em|sup|sub)\b', tok, re.I)
            if m:
                t = {'em': 'i'}.get(m.group(2).lower(), m.group(2).lower())
                out.append(f'<{m.group(1)}{t}>')
            elif re.match(r'<br\b', tok, re.I):
                out.append('<br>')
        else:
            out.append(U.esc(html.unescape(tok).replace('\xa0', ' ')))
    s = re.sub(r'\s+', ' ', ''.join(out)).strip()
    return re.sub(r'<(i|sup|sub)>\s*</\1>', '', s)


def or_text(frag):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', frag)).replace('\xa0', ' ')).strip()


def or_rows(path):
    """Chapter file -> [(plain text, inline html, bold prefix text, html after the bold prefix)] per paragraph; tables become one row."""
    s = open(path, 'rb').read().decode('cp1252', 'replace')
    s = s[s.find('<body'):]
    tabs = []

    def tab(m):
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', m.group(0), re.S | re.I)
        h = '<table class="usc-table">' + ''.join('<tr>' + ''.join(f'<td>{or_inline(c)}</td>' for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', r, re.S | re.I)) + '</tr>' for r in rows) + '</table>'
        tabs.append(h)
        return f'<p>@@TABLE{len(tabs) - 1}@@</p>'
    s = re.sub(r'<table\b.*?</table>', tab, s, flags=re.S | re.I)
    out = []
    for inner in re.findall(r'<p\b[^>]*>(.*?)</p>', s, re.S | re.I):
        text = or_text(inner)
        if not text or re.fullmatch(r'_+', text):
            continue
        m = re.fullmatch(r'@@TABLE(\d+)@@', text)
        if m:
            out.append((text, tabs[int(m.group(1))], '', '', True))
            continue
        b = re.match(r'(?:\s|&nbsp;|&#160;)*((?:<b\b[^>]*>.*?</b>(?:\s|&nbsp;|<span[^>]*>(?:\s|&nbsp;)*</span>)*)+)', inner, re.S | re.I)
        bold = or_text(b.group(1)) if b else ''
        out.append((text, or_inline(inner), bold, or_inline(inner[b.end():]) if b else '', False))
    return out


def or_status(txt):
    t = txt.lower()
    if 'renumbered' in t:
        return 'renumbered'
    if 'reserved' in t:
        return 'reserved'
    if 'repealed' in t or 'omitted' in t:
        return 'repealed'
    return 'repealed'


def or_hist(inner):
    rows = []
    for it in re.split(r';\s*', re.sub(r'\s+', ' ', inner).strip().rstrip('.')):
        it = it.strip()
        if it:
            y = re.search(r'(1[89]\d\d|20\d\d)', it)
            rows.append([it, y.group(1) if y else '', '', ''])
    return rows


def or_chapter(path):
    """-> (chapter caption, [item]) with item = ('grp', caption) | ('sec', num, section dict)."""
    rows = or_rows(path)
    toc, fixed = {}, []
    for r in rows:     # a few sections print their number and heading without bold: the second plain row for a number in the contents list is that section
        m = OR_START.match(r[0]) if not r[2] and not r[4] else None
        if m and m.group(1) not in toc:
            toc[m.group(1)] = r[0][m.end():].strip()
        elif m and toc.get(m.group(1)) and r[0].startswith(m.group(1) + ' ' + toc[m.group(1)]) and len(r[0]) > len(m.group(0)) + len(toc[m.group(1)]):
            pre = r[0][:m.end()] + ' ' + toc[m.group(1)] + '.'
            esc = U.esc(re.sub(r'\.$', '', pre))
            after = r[1][len(esc):].lstrip('. ') if r[1].startswith(esc) else r[1]
            r = (r[0], r[1], pre, after, False)
            toc[m.group(1)] = None
        fixed.append(r)
    rows = fixed
    cap = ''
    for r in rows[:6]:      # "Chapter 163 — Offenses Against Persons", "Chapter 1. Courts ...", or "Chapter 5" and the name on the next row
        m = re.match(r'Chapter\s+\w+\s*(?:[—–-]|\.)\s*(.+)$', r[0])
        if m:
            cap = m.group(1).strip()
            break
    if not cap:
        for k, r in enumerate(rows[:6]):
            if re.match(r'Chapter\s+\w+(?:\s*\(Former Provisions\)|\s*[\u2014\u2013-])?\s*$', r[0]):
                cap = next((r2[0] for r2 in rows[k + 1:k + 4] if re.search('[a-z]', r2[0]) and not OR_START.match(r2[0]) and not r2[0].startswith('Note')), '')
                break
    items, cur, note = [], None, None

    def finish():
        nonlocal cur, note
        if cur is None:
            return
        num, head, paras, notes, bracket, rng = cur
        sec = {'h': head}
        hist = []
        paras = [x for x in paras if x != '[Reserved for expansion]']
        if paras:
            mh = OR_HIST.search(paras[-1])
            if mh:
                hist = or_hist(or_text(mh.group(1)))
                paras[-1] = paras[-1][:mh.start()].strip()
        paras = [p for p in paras if p and p != '[Reserved for expansion]']
        if bracket:
            sec['h'] = bracket[0]
            sec['st'] = bracket[1]
            yb = re.search(r'(1[89]\d\d|20\d\d)', bracket[2])
            hist = [[bracket[2], yb.group(1) if yb else '', '', '']]
        b = wa_blocks(paras, or_ltype)
        if b:
            sec['b'] = b
        if hist:
            sec['hist'] = hist
            sec['src'] = '; '.join(h[0] for h in hist)
        if notes:
            sec['notes'] = [[lab, lab, ''.join(f'<p>{x}</p>' if not x.startswith('<table') else x for x in ps)] for lab, ps in notes]
        sec['n'] = f'§ {num}.' if not rng else f'§§ {num} to {rng}.'
        items.append(('sec', num, sec))
        cur, note = None, None

    def is_start(r):
        return bool(r[2]) and bool(OR_START.match(r[2]))
    def capish(r):
        t = r[0]
        return not r[4] and not r[2] and len(t) < 140 and not OR_START.match(t) and not t.startswith('Note') and (not re.search('[a-z]', t) or bool(re.fullmatch(r'\(.*\)', t)))
    caps, skip, k = {}, set(), 0
    while k < len(rows):     # captions (HOMICIDE, (Attorney General)) are runs of such rows right before a section
        if capish(rows[k]):
            j = k
            while j < len(rows) and capish(rows[j]):
                j += 1
            if j < len(rows) and is_start(rows[j]):
                outc = []
                for q in range(k, j):
                    t = rows[q][0]
                    if t.startswith('(') or not outc or outc[-1].startswith('('):
                        outc.append(t)
                    else:
                        outc[-1] += ' ' + t
                caps[k] = outc
                skip.update(range(k, j))
            k = j
        else:
            k += 1
    for i, r in enumerate(rows):
        text, htm, bold, after, istab = r
        if i in caps:
            finish()
            items.extend(('grp', t) for t in caps[i])
            continue
        if i in skip:
            continue
        if is_start(r):
            finish()
            ms = OR_START.match(bold)
            num, rng = ms.group(1), ms.group(2) or ''
            rest = bold[ms.end():].strip()
            body = after
            bracket = None
            if rest.startswith('['):
                full = (rest + ' ' + or_text(after)).strip()
                bracket = None
                mb = re.match(r'\[[^\]]*\]?', full)
                if mb:
                    bracket = (or_status(mb.group(0)).capitalize(), or_status(mb.group(0)), mb.group(0).strip('[]'))
                body = ''
                head = bracket[0] if bracket else ''
            elif not rest and or_text(after).startswith('['):
                mb = re.match(r'\[[^\]]*\]?', or_text(after))
                if mb:
                    bracket = (or_status(mb.group(0)).capitalize(), or_status(mb.group(0)), mb.group(0).strip('[]'))
                    body = ''
                head = bracket[0] if bracket else ''
            else:
                head = rest.rstrip('.').strip()
            cur = (num, head, [body] if body and not bracket else [], [], bracket, rng)
            continue
        if cur is None:
            continue
        if cur[4]:      # a repealed/renumbered entry has no text; stray lines are dropped
            continue
        if re.match(r'Note:', text):
            note = [re.sub(r'^Note:\s*', '', htm).strip()]
            cur[3].append(['Note', note])
            continue
        if note is not None:
            note.append(htm)
        else:
            cur[2].append(htm)
    finish()
    return cap, items


def or_link(h, have):
    def one(c):
        tk = have.get(c)
        return f'<a href="#/code/{tk}/{c}">{c}</a>' if tk else c

    def fix(m):
        rest = re.sub(OR_NUM, lambda x: one(x.group(0)), m.group(2))
        return m.group(0)[:m.start(1) - m.start(0)] + one(m.group(1)) + rest
    return OR_XREF.sub(fix, h)


def or_case(h):
    h = re.sub(r'\s+', ' ', h).strip().rstrip('.')
    if re.search('[a-z]', h) or not h:
        return h
    out, cap = [], True
    for tok in re.split(r'(\s+|—|–|/|\(|\)|-)', h.lower()):
        if not tok:
            continue
        if re.fullmatch(r'\s+|-|/|\)', tok):
            out.append(tok)
        elif tok in '—–(':
            out.append(tok)
            cap = True
        else:
            out.append(tok if (not cap and tok in VA_SMALL) else tok.upper() if tok in OR_ACRO else tok[:1].upper() + tok[1:])
            cap = False
    return ''.join(out)


OR_ROM_ART = re.compile(r'ARTICLE\s+([IVXL]+)(?:-([A-Z]))?(?:\((\d)\))?(?:\s+\((Amended|Original)\))?$')


def or_const_paragraphs(s):
    """Sections added since 2022 (I-34, I-47, XV-11) stand inside a longer paragraph or a <div>, after line breaks: give each its own
    paragraph, and the same to a "Note:" and to a numbered subsection that follows a line break."""
    sp = r'(?:\s|&nbsp;|&#160;|\xa0)*'
    s = re.sub(r'<strong[^>]*>(?:\s|&nbsp;|&#160;|\xa0|<br\s*/?>)*<br\s*/?>' + sp + r'(?=Section\s+\d)', '<br/><strong>', s)
    s = re.sub(r'<strong[^>]*>' + sp + r'</strong>', ' ', s)
    s = re.sub(r'<strong[^>]*>' + sp + r'<strong[^>]*>', '<strong>', s)
    s = re.sub(r'<div\b[^>]*>((?:(?!<p\b|<div\b|<h2\b|</div>).)*Section\s+\d+[a-z]?\.(?:(?!<p\b|<div\b|<h2\b|</div>).)*)</div>', r'<p>\1</p>', s, flags=re.S)
    s = re.sub(r'(?:<br\s*/?>' + sp + r')+(?=<strong[^>]*>' + sp + r'(?:Section\s+\d+[a-z]?\.|Note:))', '</p><p>', s)
    return re.sub(r'<br\s*/?>' + sp + r'(?=\(\d+\)\s)', '</p><p>', s)


def or_const():
    """Constitution page -> [{'key','h','secs':[{'num','head','paras','notes','hist'}]}]."""
    fp = os.path.join(OR_RAW, 'OrConst.html')
    if not os.path.exists(fp):
        return []
    s = open(fp, encoding='utf-8', errors='replace').read()
    s = re.sub('[​﻿�]', '', s)
    i = s.find('>PREAMBLE<')
    s = or_const_paragraphs(s[i - 200:])
    arts, cur, sec, cap = [], None, None, False
    for m in re.finditer(r'<h2\b[^>]*>(.*?)</h2>|<p\b[^>]*>(.*?)</p>', s, re.S):
        if m.group(1) is not None:
            t = or_text(m.group(1))
            if t == 'PREAMBLE':
                cur = {'key': 'Preamble', 'h': 'Preamble', 'secs': []}
                arts.append(cur)
                sec = {'num': 'Preamble', 'head': 'Preamble', 'paras': [], 'notes': [], 'hist': []}
                cur['secs'].append(sec)
                continue
            ma = OR_ROM_ART.match(t)
            if ma:
                key = ma.group(1) + (ma.group(2) or '') + (ma.group(3) or '') + ('O' if ma.group(4) == 'Original' else '')
                cur = {'key': key, 'h': '', 'secs': [], 'lab': t.title().replace('Article', '').strip() if False else t}
                arts.append(cur)
                sec, cap = None, True
                continue
            break           # the page's footer headings
        inner = m.group(2)
        text = or_text(inner)
        if not text or cur is None:
            continue
        if cap and cur and not cur['h'] and not re.match(r'(Sec\.|\d+\.)', text) and 'text-align: center' in m.group(0)[:200]:
            cur['h'] = text
            continue
        ms = re.match(r'(?:\s|&nbsp;|&#160;)*<strong>(.*?)</strong>(.*)$', inner, re.S)
        if ms:
            lab = or_text(ms.group(1))
            mn = re.match(r'Section\s+(\d+[A-Za-z]?)\.\s*(.*?)\.?$', lab)
            if mn:
                cap = False
                sec = {'num': mn.group(1).lower(), 'head': mn.group(2).strip(), 'paras': [], 'notes': [], 'hist': []}
                cur['secs'].append(sec)
                body = or_inline(ms.group(2))
                if body:
                    sec['paras'].append(body)
                continue
            if lab.startswith('Note') and sec is not None:
                sec['notes'].append(['Note', or_inline(ms.group(2))])
                continue
        if sec is None:
            continue
        h = or_inline(inner)
        if text.startswith('[') and text.endswith(']'):
            sec['hist'].append(text.strip('[]'))
        elif re.match(r'Whereas\b', text, re.I) or text.endswith('now, therefore,'):      # part of a measure's preamble
            if sec['notes']:
                sec['notes'][-1][1] += f'</p><p>{h}'
        elif sec['notes'] and 'preceded by' in sec['notes'][-1][1]:      # the words a measure opened with, before the section it added
            sec['notes'][-1][1] += f'</p><p>{h}'
        elif h:
            sec['paras'].append(h)
    return arts


def or_constitution():
    """([(key, section)], outline) of the Oregon Constitution"""
    arts = or_const()
    sections, tree = [], []
    for a in arts:
        kids = []
        by = {}
        for s in a['secs']:      # the page prints superseded versions of a section too: the fuller one is the section, the other a note
            by.setdefault(s['num'], []).append(s)
        for s in a['secs']:
            num = 'Preamble' if s['num'] == 'Preamble' else f"{a['key']}-{s['num']}"
            if any(x[0] == num for x in sections):
                continue
            group = sorted(by[s['num']], key=lambda x: -sum(len(p) for p in x['paras']))
            s = group[0]
            for o in group[1:]:
                body = ''.join(f'<p>{p}</p>' for p in o['paras'] + [f'[{h}]' for h in o['hist']])
                s['notes'].append([f"Earlier or other version: {o['head']}", body])
            sec = or_const_section(s)
            sec['n'] = 'Preamble.' if num == 'Preamble' else f"Art. {a['key']}, § {s['num']}."
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if kids:
            tree.append(['article', a['key'] if a['key'] != 'Preamble' else '', or_case(a['h']) or a.get('lab', ''), kids])
    return sections, tree


def or_const_section(sec):
    paras = [p for p in (re.sub(r'^(?:<br\s*/?>|\s)+|(?:<br\s*/?>|\s)+$', '', p) for p in sec['paras']) if p]
    hist = []
    if paras:
        mh = re.search(r'\s*\[([^\[\]]*(?:adopted|proposed|Amendment|Created|Initiative|initiative)[^\[\]]*)\]\s*$', paras[-1])
        if mh:
            sec['hist'].append(re.sub(r'<[^>]+>', '', mh.group(1)))
            paras[-1] = paras[-1][:mh.start()].strip()
    for hh in sec['hist']:
        for part in re.split(r';\s*(?=Amendment|Created|Initiative|Proposed)', hh):
            part = html.unescape(part).strip().rstrip('.')
            y = re.search(r'(1[89]\d\d|20\d\d)', part)
            if part:
                hist.append([part, y.group(1) if y else '', '', ''])
    paras = [p for p in paras if p]
    out = {'h': or_case(sec['head'])}
    b = wa_blocks(paras, or_ltype)
    if b:
        out['b'] = b
    if re.match(r'(Repealed|Reserved)\b', out['h']) and len(b) <= 1:
        out['st'] = out['h'].split()[0].lower()
    elif not b and hist and re.search(r'\b[Rr]epeal(?:ed\b| proposed)|redesignated as', hist[-1][0]):      # only the note of its repeal is left
        out['st'] = 'renumbered' if 'redesignated as' in hist[-1][0] else 'repealed'
    if hist:
        out['hist'] = hist
        out['src'] = '; '.join(U.esc(h[0]) for h in hist)
    if sec['notes']:
        out['notes'] = [[lab, lab, f'<p>{inner}</p>'] for lab, inner in sec['notes']]
    return out


def build_or():
    base = OR_RAW
    cj = os.path.join(base, 'chapters.json')
    if not os.path.exists(cj):
        sys.exit('Run scripts/fetch_oregon_code.py first')
    tl = {t[0]: t for t in json.load(open(os.path.join(base, 'titles.json'), encoding='utf-8'))}
    chaps = json.load(open(cj, encoding='utf-8'))
    parsed, have, dups = collections.OrderedDict(), {}, 0
    for tnum, c, fn in chaps:
        cap, items = or_chapter(os.path.join(base, 'chapters', fn + '.html'))
        if not any(x[0] == 'sec' for x in items):
            continue
        tk = 'or' + tnum.lower()
        secs = []
        seen = {}
        for it in items:
            if it[0] != 'sec':
                secs.append(it)
                continue
            _, num, sec = it
            if num in seen:    # a second version of the section (operative later): kept as a note on the first
                dups += 1
                old = secs[seen[num]][2]
                lab = 'Other version'
                old.setdefault('notes', []).append([lab, lab, ''.join(f'<p>{x[2]}</p>' for x in sec.get('b', []))])
                continue
            seen[num] = len(secs)
            secs.append(it)
            have[num] = tk
        parsed.setdefault(tnum, []).append((c, or_case(cap), secs))
        OR_CH2T[c.upper()] = tk
    with open(os.path.join(RAW, 'or-chapters.json'), 'w', encoding='utf-8') as f:
        json.dump(OR_CH2T, f)
    titles = []
    for tnum, chs in parsed.items():
        key = 'or' + tnum.lower()
        th = or_case(tl[tnum][1])
        sections, tree = [], []
        for c, cap, items in chs:
            kids, grp, grpkids = [], None, None
            for it in items:
                if it[0] == 'grp':
                    grp = ['subchapter', '', or_case(it[1]), []]
                    kids.append(grp)
                    continue
                _, num, sec = it
                for b in sec.get('b', []):
                    b[2] = or_link(b[2], have)
                for n in sec.get('notes', []):
                    n[2] = or_link(n[2], have)
                sections.append((num, sec))
                leaf = [num, sec['h'], sec.get('st', ''), 0]
                (grp[3] if grp else kids).append(leaf)
            kids = [k for k in kids if not isinstance(k[3], list) or k[3] or k[0] != 'subchapter']
            tree.append(['chapter', c, cap, kids])
        nsh = write_jur(key, tree, sections)
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tnum, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'ORS title {tnum}: {len(sections)} sections, {nsh} shards', flush=True)
    sections, tree = or_constitution()
    if sections:
        nsh = write_jur('orcons', tree, sections)
        U.write_js(os.path.join(U.OUT, 'torcons.js'), 'USC_T', {'t': 'orcons', 'h': 'Constitution of Oregon', 'pos': True, 'tree': tree}, 'orcons')
        titles.insert(0, {'t': 'orcons', 'num': 'Const.', 'h': 'Constitution of Oregon', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'Oregon Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    d = datetime.date.fromtimestamp(os.path.getmtime(cj))
    return {'name': 'Oregon Revised Statutes and Constitution', 'short': 'ORS', 'const': 'Or. Const.', 'through': '',
            'ex': '163.115', 'cite': 'Or. Rev. Stat. §',
            'law': f'2025 Edition, one HTML file per chapter from the Oregon Legislature’s website, current through the 2025 special session and the 2026 regular session; downloaded {d.strftime("%B")} {d.day}, {d.year}',
            'src': 'Oregon Revised Statutes (2025 Edition) and the Oregon Constitution, from the Oregon Legislature (Legislative Counsel Committee; oregonlegislature.gov). Statute text, history lines and the Counsel’s notes; the Legislature states its copy is a public service, not the official record.',
            'home': 'https://www.oregonlegislature.gov/bills_laws/Pages/ORS.aspx',
            'chmap': {ch: t[2:] for ch, t in OR_CH2T.items()}, 'titles': titles}, []


# ---------------------------------------------------------------- Florida
from html.parser import HTMLParser  # noqa: E402

FL_RAW = os.path.join(RAW, 'fl')
FL_CH2T = {}
FL_NUM = r'\d{1,4}\.\d{2,6}'
FL_XREF = re.compile(r'\bss?\.\s+(' + FL_NUM + r')((?:(?:\([0-9A-Za-z]{1,4}\))*(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or|through)\s+)' + FL_NUM + r')*)')
FL_LEVELS = {'Subsection', 'Paragraph', 'SubParagraph', 'SubSubParagraph', 'SubSubSubParagraph'}
FL_VOID = {'br', 'hr', 'input', 'img', 'meta', 'link'}


class FlNode:
    __slots__ = ('tag', 'cls', 'kids')

    def __init__(self, tag, cls):
        self.tag, self.cls, self.kids = tag, cls, []


class FlParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = FlNode('root', '')
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = FlNode(tag, dict(attrs).get('class') or '')
        self.stack[-1].kids.append(n)
        if tag not in FL_VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].kids.append(FlNode(tag, dict(attrs).get('class') or ''))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].kids.append(data)


def fl_parse(path):
    p = FlParser()
    p.feed(open(path, encoding='utf-8', errors='replace').read())
    return p.root


def fl_has(n, cls):
    return cls in n.cls.split()


def fl_find(n, cls, deep=True):
    for k in n.kids:
        if isinstance(k, FlNode):
            if fl_has(k, cls):
                return k
            if deep:
                r = fl_find(k, cls)
                if r:
                    return r
    return None


def fl_plain(n):
    if isinstance(n, str):
        return n
    if n.tag in ('script', 'style'):
        return ''
    return ''.join(fl_plain(k) for k in n.kids)


def fl_text(n):
    return re.sub(r'\s+', ' ', fl_plain(n).replace('\xa0', ' ').replace(' ', ' ')).strip()


def fl_inline(kids):
    out = []
    for k in kids:
        if isinstance(k, str):
            out.append(U.esc(k.replace('\xa0', ' ').replace(' ', ' ')))
            continue
        if k.tag in ('script', 'style', 'form', 'select'):
            continue
        if k.tag == 'sup' and fl_find(k, '', False) is None and any(isinstance(x, FlNode) and x.tag == 'a' for x in k.kids):
            continue        # a footnote marker; the footnote is the section's Note
        inner = fl_inline(k.kids)
        if k.tag == 'br':
            out.append('<br>')
        elif k.tag in ('i', 'em') or fl_has(k, 'Italic') or fl_has(k, 'Directions'):
            out.append(f'<i>{inner}</i>')
        elif k.tag in ('b', 'strong') or fl_has(k, 'Bold'):
            out.append(f'<b>{inner}</b>')
        elif k.tag in ('sup', 'sub'):
            out.append(f'<{k.tag}>{inner}</{k.tag}>')
        elif fl_has(k, 'Fraction'):
            out.append(f'<sup>{fl_text(fl_find(k, "Numerator") or "")}</sup>&frasl;<sub>{fl_text(fl_find(k, "Denominator") or "")}</sub>')
        elif fl_has(k, 'HorizontalRule'):
            out.append('______')
        elif k.tag == 'p':
            out.append(' ' + inner + ' ')
        else:
            out.append(inner)
    return re.sub(r'<(i|b|sup|sub)>\s*</\1>', '', re.sub(r'\s+', ' ', ''.join(out))).strip()


def fl_table(t):
    rows = []
    for tr in [x for x in fl_iter(t) if x.tag == 'tr']:
        rows.append('<tr>' + ''.join(f'<td>{fl_inline(td.kids)}</td>' for td in tr.kids if isinstance(td, FlNode) and td.tag in ('td', 'th')) + '</tr>')
    return '<table class="usc-table">' + ''.join(rows) + '</table>'


def fl_iter(n):
    for k in n.kids:
        if isinstance(k, FlNode):
            yield k
            yield from fl_iter(k)


def fl_label(n):
    num = fl_find(n, 'Number', False)
    return (fl_text(num) if num else ''), num


FL_LABTOK = re.compile(r'\(([0-9A-Za-z]{1,6})\)|(\d{1,3}|[a-z])\.')


def fl_ltoken(m):
    """(level, label) of one label token: (1) is level 1, (a) 2, 1. 3, a. 4, (I) or (A) 5."""
    if m.group(2):
        return (3 if m.group(2).isdigit() else 4), m.group(2)
    t = m.group(1)
    return (1 if t.isdigit() else 2 if t.islower() else 5), t


def fl_records(parent, out):
    """Section body -> [('l', label text, html) | ('t', html)]: a labelled paragraph or a continuation line. The wrapper divs
    carry no number of their own, so nesting comes from the labels (the printed text has "(1)(a)" and "(b)1." together)."""
    for k in parent.kids:
        if isinstance(k, str):
            if k.strip():
                out.append(('t', U.esc(re.sub(r'\s+', ' ', k).strip())))
        elif k.tag == 'table':
            out.append(('t', fl_table(k)))
        elif k.tag == 'div' and any(fl_has(k, c) for c in FL_LEVELS):
            lab, numnode = fl_label(k)
            rest = [c for c in k.kids if c is not numnode]
            if lab:
                txt = next((c for c in rest if isinstance(c, FlNode) and c.tag == 'span' and fl_has(c, 'Text')), None)
                out.append(('l', lab, fl_inline(txt.kids) if txt is not None else ''))
                rest = [c for c in rest if c is not txt]
            for c in rest:
                fl_records(fl_wrap(c), out)
        elif fl_has(k, 'EmDash') or fl_has(k, 'NoteTitle') or fl_has(k, 'History') or fl_has(k, 'Note'):
            continue
        elif k.tag in ('span', 'p', 'div'):
            h = fl_inline(k.kids)
            if h:
                out.append(('t', h))


def fl_wrap(k):
    n = FlNode('x', '')
    n.kids = [k]
    return n


def fl_top(body):
    recs = []
    fl_records(body, recs)
    out, stack = [], []
    for r in recs:
        if r[0] == 'l':
            toks = [fl_ltoken(m) for m in FL_LABTOK.finditer(r[1])]
            if toks:
                for lvl, lab in toks:
                    stack = stack[:lvl - 1] + [lab]
                head = f'<b class="usc-num">{U.esc(r[1])}</b>'
                out.append([len(stack), '/'.join(stack), (head + ' ' + r[2]).strip()])
                continue
            out.append([len(stack), '/'.join(stack), (U.esc(r[1]) + ' ' + r[2]).strip()])
        else:
            out.append([len(stack), '/'.join(stack), r[1]])
    return out


def fl_merge(blocks):
    out = []
    for b in blocks:   # "(1)" with no text of its own and a deeper first child: one line "(1) (a) ..."
        if out and re.fullmatch(r'(?:<b class="usc-num">[^<]*</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0]:
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def fl_year(t):
    m = re.search(r'ch\.\s*(1[89]\d\d|20\d\d)-\d', t) or re.search(r'\b(1[89]\d\d|20\d\d)\b', t)
    if m:
        return m.group(1)
    m = re.search(r'ch\.\s*(\d\d)-\d', t)
    return '19' + m.group(1) if m else ''


def fl_hist(text, const=False):
    rows = []
    for it in re.split(r';\s*(?=(?:Am|Added|Created|Initiative|Ratified|Repealed|Proposed)\b)' if const else r';\s*', re.sub(r'\s+', ' ', text).strip().rstrip('.')):
        it = it.strip()
        if it:
            rows.append([it, fl_year(it), '', ''])
    return rows


def fl_section(div, const=False):
    """Section div -> (number, section dict)."""
    numn = fl_find(div, 'SectionNumber', False)
    num = fl_text(numn).rstrip('.')
    cat = fl_find(div, 'CatchlineText')
    head = fl_text(cat).rstrip('.') if cat else ''
    body = fl_find(div, 'SectionBody', False)
    blocks = fl_merge(fl_top(body)) if body else []
    sec = {'h': head}
    if blocks:
        sec['b'] = blocks
    hn = fl_find(div, 'History', False)
    hist = fl_hist(fl_text(fl_find(hn, 'HistoryText')), const) if hn and fl_find(hn, 'HistoryText') else []
    if hist:
        sec['hist'] = hist
        sec['src'] = '; '.join(h[0] for h in hist)
    notes = []
    for k in div.kids:
        if isinstance(k, FlNode) and fl_has(k, 'Note'):
            ps = [fl_inline(c.kids) for c in k.kids if isinstance(c, FlNode) and c.tag in ('span', 'p', 'div') and not fl_has(c, 'NoteTitle') and not fl_has(c, 'EmDash')]
            ps = [p for p in ps if p]
            if ps:
                notes.append(['Note', 'Note', ''.join(f'<p>{p}</p>' for p in ps)])
    if notes:
        sec['notes'] = notes
    return num, sec


def fl_walk(n, out):
    """Chapter tree -> ordered ('part', number, name) and ('sec', Section node)."""
    for k in n.kids:
        if not isinstance(k, FlNode):
            continue
        if fl_has(k, 'Section'):
            out.append(('sec', k))
        elif fl_has(k, 'Part'):
            pt = fl_find(k, 'PartTitle', False)
            pn = fl_find(pt, 'PartNumber') if pt else None
            nm = fl_find(pt, 'PartTitle') if pt else None
            out.append(('part', re.sub(r'^PART\s+', '', fl_text(pn)) if pn else '', fl_text(nm) if nm else ''))
            fl_walk(k, out)
        elif fl_has(k, 'CatchlineIndex') or fl_has(k, 'PartIndex') or k.tag in ('form', 'select', 'script'):
            continue
        else:
            fl_walk(k, out)
    return out


def fl_link(h, have):
    def one(c):
        tk = have.get(c)
        return f'<a href="#/code/{tk}/{c}">{c}</a>' if tk else c

    def fix(m):
        rest = re.sub(FL_NUM, lambda x: one(x.group(0)), m.group(2))
        return m.group(0)[:m.start(1) - m.start(0)] + one(m.group(1)) + rest
    return FL_XREF.sub(fix, h)


def fl_title_names():
    s = open(os.path.join(FL_RAW, 'index', 'I.html'), encoding='utf-8', errors='replace').read()
    out = {}
    for m in re.finditer(r'<a name="Title([A-Z]+)"></a>.*?</td>\s*<td[^>]*>\s*<font[^>]*>\s*(?:<b>)?([^<]+)', s, re.S):
        out[m.group(1)] = re.sub(r'\s+', ' ', html.unescape(m.group(2))).strip()
    return out


def fl_const():
    fp = os.path.join(FL_RAW, 'Constitution.html')
    if not os.path.exists(fp):
        return []
    root = fl_parse(fp)
    arts = []
    for n in fl_iter(root):
        if fl_has(n, 'Preamble') and n.tag == 'div':
            ps = [fl_inline(c.kids) for c in n.kids if isinstance(c, FlNode) and c.tag == 'p' and 'AlignCenter' not in c.cls]
            arts.append({'key': 'Preamble', 'h': 'Preamble', 'secs': [('Preamble', {'h': 'Preamble', 'b': [[0, '', p] for p in ps if p], 'n': 'Preamble.'})]})
        elif fl_has(n, 'Article') and n.tag == 'div':
            an = fl_find(n, 'ArticleNumber', False)
            nm = fl_find(n, 'ArticleName', False)
            key = re.sub(r'^ARTICLE\s+', '', fl_text(an))
            secs = []
            for k in n.kids:
                if isinstance(k, FlNode) and fl_has(k, 'Section'):
                    num, sec = fl_section(k, True)
                    num = re.sub(r'^SECTION\s+', '', num, flags=re.I).strip().lower()
                    sec['n'] = f'Art. {key}, § {num}.'
                    secs.append((f'{key}-{num}', sec))
            arts.append({'key': key, 'h': fl_text(nm) if nm else '', 'secs': secs})
    return arts


def build_fl():
    cj = os.path.join(FL_RAW, 'chapters.json')
    if not os.path.exists(cj):
        sys.exit('Run scripts/fetch_florida_code.py first')
    tnames = fl_title_names()
    chaps = json.load(open(cj, encoding='utf-8'))
    parsed, have, dups = collections.OrderedDict(), {}, 0
    for tcode, rng, ch in chaps:
        path = os.path.join(FL_RAW, 'chapters', ch + '.html')
        if not os.path.exists(path):
            continue
        root = fl_parse(path)
        cn = fl_find(root, 'ChapterName')
        cap = fl_text(cn) if cn else ''
        items, seen = [], {}
        tk = 'fl' + tcode.lower()
        for it in fl_walk(root, []):
            if it[0] == 'part':
                items.append(('part', it[1], it[2]))
                continue
            num, sec = fl_section(it[1])
            if not num:
                continue
            sec['n'] = f'§ {num}.'
            if num in seen:    # a second version of the section: kept as a note on the first
                dups += 1
                old = items[seen[num]][2]
                old.setdefault('notes', []).append(['Other version', 'Other version', ''.join(f'<p>{x[2]}</p>' for x in sec.get('b', []))])
                continue
            seen[num] = len(items)
            items.append(('sec', num, sec))
            have[num] = tk
        if not seen:
            continue
        parsed.setdefault(tcode, []).append((str(int(ch)), or_case(cap), items))
        FL_CH2T[str(int(ch))] = tk
    with open(os.path.join(RAW, 'fl-chapters.json'), 'w', encoding='utf-8') as f:
        json.dump(FL_CH2T, f)
    titles = []
    for tcode, chs in parsed.items():
        key = 'fl' + tcode.lower()
        th = or_case(tnames.get(tcode, 'Title ' + tcode))
        sections, tree = [], []
        for c, cap, items in chs:
            kids, grp = [], None
            for it in items:
                if it[0] == 'part':
                    grp = ['part', it[1], or_case(it[2]), []]
                    kids.append(grp)
                    continue
                _, num, sec = it
                for b in sec.get('b', []):
                    b[2] = fl_link(b[2], have)
                for n in sec.get('notes', []):
                    n[2] = fl_link(n[2], have)
                sections.append((num, sec))
                leaf = [num, sec['h'], sec.get('st', ''), 0]
                (grp[3] if grp else kids).append(leaf)
            kids = [k for k in kids if not isinstance(k[3], list) or k[3] or k[0] != 'part']
            tree.append(['chapter', c, cap, kids])
        nsh = write_jur(key, tree, sections)
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tcode, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'Florida title {tcode}: {len(sections)} sections, {nsh} shards', flush=True)
    print('second versions folded into notes:', dups)
    arts = fl_const()
    sections, tree = [], []
    for a in arts:
        kids = []
        for num, sec in a['secs']:
            sec = dict(sec)
            if sec.get('b'):
                sec['b'] = fl_merge(sec['b'])
            sections.append((num, sec))
            kids.append([num, sec['h'], '', 0])
        if kids:
            tree.append(['article', a['key'] if a['key'] != 'Preamble' else '', or_case(a['h']), kids])
    if sections:
        nsh = write_jur('flcons', tree, sections)
        U.write_js(os.path.join(U.OUT, 'tflcons.js'), 'USC_T', {'t': 'flcons', 'h': 'Constitution of Florida', 'pos': True, 'tree': tree}, 'flcons')
        titles.insert(0, {'t': 'flcons', 'num': 'Const.', 'h': 'Constitution of Florida', 'n': len(sections), 'live': len(sections)})
        print(f'Florida Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    d = datetime.date.fromtimestamp(os.path.getmtime(cj))
    return {'name': 'Florida Statutes and Constitution', 'short': 'Fla. Stat.', 'const': 'Fla. Const.', 'through': '',
            'ex': '775.082', 'cite': 'Fla. Stat. §',
            'law': f'2026 Florida Statutes, one whole-chapter page each from the Legislature’s Online Sunshine, as published through the 2026 session; downloaded {d.strftime("%B")} {d.day}, {d.year}',
            'src': 'Florida Statutes (2026) and the Florida Constitution, from the Florida Legislature (Online Sunshine, leg.state.fl.us, and the Florida Senate, flsenate.gov). Statute text, history lines and the editors’ notes; the Constitution’s section headings and notes are editorial additions by the Legislature’s staff.',
            'home': 'https://www.leg.state.fl.us/statutes/', 'sec': 'https://www.flsenate.gov/Laws/Statutes/2026/{k}',
            'chmap': {ch: t[2:] for ch, t in FL_CH2T.items()}, 'titles': titles}, []


# ---------------------------------------------------------------- North Carolina
NC_RAW = os.path.join(RAW, 'nc')
NC_NUM = r'\d{1,3}[A-Z]{0,2}-\d+(?:-\d+)?(?:\.\d+)*[A-Z]{0,2}'
NC_SEC = re.compile(r'^§\s+(?P<a>' + NC_NUM + r')\s*[.:]?\s*(?P<rest>.*)$')
NC_SECS = re.compile(r'^§§\s+(?P<list>.*?)\s*[.:]\s+(?P<rest>(?:Repealed|Reserved|Expired|Recodified|Transferred|Renumbered|Obsolete|Omitted)\b.*)$')
NC_XREF = re.compile(r'\bG\.S\.\s+(' + NC_NUM + r')((?:(?:\([0-9A-Za-z]{1,4}\))*(?:,\s*(?:and\s+|or\s+)?(?:G\.S\.\s+)?|\s+(?:and|or|through)\s+(?:G\.S\.\s+)?)' + NC_NUM + r')*)')
NC_HINT = re.compile(r'(?:\b(?:1[6-9]|20)\d\d\b.*\bs+\.|\bc\. \d|\b\d{4}-\d+, s\.|\bRev\.|\bC\.S\.|\bCode, s\.|\bC\.C\.P\.|\bConst\.)')
NC_HEAD = re.compile(r'^(SUBCHAPTER|ARTICLE|PART|SUBPART)\s+([0-9A-Z]+(?:-[0-9A-Z]+)?)\.?\s*(.*)$', re.I)
NC_LEVEL = {'subchapter': 1, 'article': 2, 'part': 3, 'subpart': 4}
NC_ROMAN = {'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix', 'xi', 'xii'}
NC_LABS = re.compile(r'^(?:\((?P<p>[A-Za-z]{1,4}\d{0,2}|\d{1,3}[a-z]{0,2})\)|(?P<d>[a-z]|\d{1,2})\.)\s+')


def nc_ltype(m, stack):
    """-> (level, label) of a leading label: (a) 1, (1) 2, a. 3, 1. 4, (A) 5; a multi-letter roman numeral in parentheses is level 3."""
    if m.group('d'):
        lab = m.group('d')
        return (4 if lab.isdigit() else 3), lab
    lab = m.group('p')
    if lab[0].isdigit():
        return 2, lab
    if lab[0].islower():
        if lab in NC_ROMAN or (lab == 'i' and not any(l == 'h' for _, l in stack)):
            return 3, lab
        return 1, lab
    return 5, lab


def nc_blocks(paras):
    """Paragraph html -> [[depth, anchor, html]], nesting from the labels."""
    blocks, stack = [], []
    for p in paras:
        p = re.sub(r'\s+', ' ', p).strip()
        if not p:
            continue
        labs, rest = [], p
        while True:
            m = NC_LABS.match(rest)
            if not m or (m.group('d') and not stack and not labs):
                break
            lvl, lab = nc_ltype(m, stack)
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack.append((lvl, lab))
            labs.append(m.group(0).strip())
            rest = rest[m.end():]
        if labs:
            head = ' '.join(f'<b class="usc-num">{l}</b>' for l in labs)
            blocks.append([len(stack), '/'.join(l for _, l in stack), (head + ' ' + rest).strip()])
        else:
            blocks.append([len(stack), '/'.join(l for _, l in stack), p])
    out = []
    for b in blocks:     # a label with no text of its own and a deeper first child: one line "(1) a. ..."
        if out and re.fullmatch(r'(?:<b class="usc-num">[^<]*</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0]:
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def nc_split_hist(h):
    """Paragraph html ending in the history "(1887, c. 33, s. 1; ...)" -> (body html, history text)."""
    t = h.rstrip()
    if not t.endswith(')'):
        return h, ''
    depth = 0
    for i in range(len(t) - 1, -1, -1):
        if t[i] == ')':
            depth += 1
        elif t[i] == '(':
            depth -= 1
            if depth == 0:
                g = re.sub(r'<[^>]+>', '', t[i + 1:-1])
                if NC_HINT.search(g) and len(g) > 5:
                    return t[:i].rstrip(), html.unescape(re.sub(r'\s+', ' ', g)).strip().rstrip('.')
                return h, ''
    return h, ''


def nc_status(txt):
    t = txt.lower()
    if t.startswith('reserved'):
        return 'reserved'
    if t.startswith(('recodified', 'transferred', 'renumbered')):
        return 'renumbered'
    return 'repealed'


def nc_paras(path):
    """Chapter file -> [dict(kind, text, html, bold, center)] per paragraph (tables become one row)."""
    s = open(path, encoding='utf-8', errors='replace').read()
    css = s[:s.find('<body')]
    bold = set(re.findall(r'\.(cs\w+)\{[^}]*font-weight:bold', css))
    ital = set(re.findall(r'\.(cs\w+)\{[^}]*font-style:italic', css))
    center = set(re.findall(r'\.(cs\w+)\{text-align:center', css))
    s = s[s.find('<body'):]
    tabs = []

    def tab(m):
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', m.group(0), re.S | re.I)
        h = '<table class="usc-table">' + ''.join('<tr>' + ''.join(f'<td>{or_inline(re.sub(r"</p>", " ", c))}</td>' for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', r, re.S | re.I)) + '</tr>' for r in rows) + '</table>'
        tabs.append(h)
        return f'<p>@@TABLE{len(tabs) - 1}@@</p>'
    s = re.sub(r'<table\b.*?</table>', tab, s, flags=re.S | re.I)
    out = []
    for m in re.finditer(r'<(p|h[1-6])\b([^>]*)>(.*?)</\1>', s, re.S | re.I):
        inner = m.group(3)
        text = or_text(inner)
        if not text or re.fullmatch(r'_+', text):
            continue
        mt = re.fullmatch(r'@@TABLE(\d+)@@', text)
        if mt:
            out.append({'kind': 'table', 'text': text, 'html': tabs[int(mt.group(1))], 'bold': False, 'center': False})
            continue
        cm = re.search(r'class="(\w+)"', m.group(2))
        fs = re.search(r'<span\b[^>]*class="(\w+)"[^>]*>\s*([^<\s][^<]*)', inner)
        inner2 = re.sub(r'<span\b[^>]*class="(\w+)"[^>]*>(.*?)</span>', lambda x: f'<i>{x.group(2)}</i>' if x.group(1) in ital else x.group(2), inner, flags=re.S)
        out.append({'kind': m.group(1).lower(), 'text': text, 'html': or_inline(inner2), 'bold': bool(fs and fs.group(1) in bold),
                    'center': bool(cm and cm.group(1) in center) or m.group(1).lower() in ('h3', 'h4')})
    return out


def nc_chapter(path):
    """-> (heading lines, [item]) with item = ('open', kind, key, name) | ('sec', num, section dict)."""
    paras = nc_paras(path)
    items, cur, pend, head = [], None, None, []

    def finish():
        nonlocal cur
        if cur is None:
            return
        num, h, st, rng, body, lab = cur
        sec = {'h': h}
        hist = ''
        body = [x for x in body if x]
        if body:
            body[-1], hist = nc_split_hist(body[-1])
            if not body[-1].strip():
                body.pop()
        if st:
            sec['st'] = st
            if lab:
                hist = hist or lab
        if body:
            sec['b'] = nc_blocks(body)
        if hist:
            sec['hist'] = or_hist(hist)
            sec['src'] = '; '.join(U.esc(x[0]) for x in sec['hist'])
        sec['n'] = f'§§ {rng}.' if rng else f'§ {num}.'
        items.append(('sec', num, sec))
        cur = None

    for p in paras:
        text = p['text']
        if p['center'] and p['kind'] != 'table':
            mh = NC_HEAD.match(text)
            if mh and len(text) < 160:
                finish()
                pend = ['open', mh.group(1).lower(), mh.group(2).upper(), mh.group(3).strip()]
                items.append(pend)
                continue
            if pend is not None and not pend[3] and len(text) < 200:
                pend[3] = text.rstrip('.')
                continue
            if cur is None:
                head.append(text)
                continue
        if p['bold'] and text.startswith('§'):
            m = NC_SEC.match(text)
            m2 = NC_SECS.match(text) if text.startswith('§§') else None
            if m and not text.startswith('§§'):
                finish()
                pend = None
                num, rest = m.group('a'), m.group('rest').strip()
                cur = [num, '', '', '', [], '']
            elif m2:
                finish()
                pend = None
                nums = re.findall(NC_NUM, m2.group('list'))
                if not nums:
                    continue
                num, rest = nums[0], m2.group('rest').strip()
                cur = [num, '', '', re.sub(r'\s+', ' ', m2.group('list')), [], '']
            elif text.startswith('§§'):
                mr = re.match(r'^§§\s+(' + NC_NUM + r')\s+(?:through|to)\s+(' + NC_NUM + r')\s*[.:]\s*(.*)$', text)
                if not mr:
                    continue
                finish()
                pend = None
                num, rest = mr.group(1), mr.group(3).strip()
                cur = [num, '', '', f'{mr.group(1)} through {mr.group(2)}', [], '']
            else:
                cur = cur   # a bold line starting with § that is not a section heading: body text
                if cur is not None:
                    cur[4].append(p['html'])
                continue
            if re.match(r'(?:Repealed|Reserved|Expired|Recodified|Transferred|Renumbered|Obsolete|Omitted)\b', rest):
                cur[1] = rest.split()[0].capitalize() if not rest.lower().startswith('reserved') else 'Reserved'
                cur[2] = nc_status(rest)
                cur[5] = rest
            else:
                cur[1] = rest.rstrip('.').strip()
            continue
        if cur is None:
            continue
        if p['kind'] == 'table':
            cur[4].append(p['html'])
        elif p['bold'] and re.match(r'Rule \d+', text):
            cur[4].append(f'<b>{p["html"]}</b>')
        else:
            cur[4].append(p['html'])
    finish()
    return head, items


def nc_link(h, have):
    def one(c):
        tk = have.get(c)
        return f'<a href="#/code/{tk}/{c}">{c}</a>' if tk else c

    def fix(m):
        rest = re.sub(NC_NUM, lambda x: one(x.group(0)), m.group(2))
        return m.group(0)[:m.start(1) - m.start(0)] + one(m.group(1)) + rest
    return NC_XREF.sub(fix, h)


def nc_const():
    """Constitution page (Word-exported HTML) -> [{'key','h','secs':[{'num','head','paras'}]}]."""
    fp = os.path.join(NC_RAW, 'NCConstitution.html')
    if not os.path.exists(fp):
        return []
    s = open(fp, encoding='cp1252', errors='replace').read()
    s = s[s.find('<body'):]
    arts, cur, sec, expect_name = [], None, None, False
    for m in re.finditer(r'<p\b([^>]*)>(.*?)</p>', s, re.S | re.I):
        inner = m.group(2)
        text = or_text(re.sub(r'<o:p>.*?</o:p>', '', inner, flags=re.S))
        if not text:
            continue
        if text == 'NORTH CAROLINA STATE CONSTITUTION':
            continue
        if text == 'PREAMBLE':
            cur = {'key': 'Preamble', 'h': 'Preamble', 'secs': []}
            sec = {'num': 'Preamble', 'head': 'Preamble', 'paras': []}
            cur['secs'].append(sec)
            arts.append(cur)
            continue
        ma = re.fullmatch(r'ARTICLE\s+([IVXL]+)', text)
        if ma:
            cur = {'key': ma.group(1), 'h': '', 'secs': []}
            sec = None
            arts.append(cur)
            expect_name = True
            continue
        if cur is None:
            continue
        if expect_name:
            expect_name = False
            cur['h'] = text
            continue
        ms = re.match(r'(?:Sec\.|Section)\s+(\d+[A-Za-z]?)\.\s*(.*)$', text)
        if ms and len(text) < 160 and (re.search(r'<b\b', inner) or text.startswith('Sec.')):
            sec = {'num': ms.group(1).lower(), 'head': ms.group(2).strip().rstrip('.'), 'paras': []}
            cur['secs'].append(sec)
            continue
        if sec is not None:
            sec['paras'].append(or_inline(re.sub(r'<o:p>.*?</o:p>', '', inner, flags=re.S)))
    return arts


def nc_const_section(sec, key, num):
    paras = [p for p in sec['paras'] if p]
    out = {'h': sec['head']}
    hist = ''
    if paras:
        paras[-1], hist = nc_split_hist(paras[-1])
        paras = [p for p in paras if p.strip()]
    b = nc_blocks(paras)
    if b:
        out['b'] = b
    if re.match(r'(Repealed|Reserved)\b', out['h']) and len(b) <= 1:
        out['st'] = out['h'].split()[0].lower()
    if hist:
        out['hist'] = or_hist(hist)
        out['src'] = '; '.join(U.esc(x[0]) for x in out['hist'])
    out['n'] = 'Preamble.' if key == 'Preamble' else f'Art. {key}, § {num}.'
    return out


def nc_sortkey(c):
    m = re.match(r'(\d+)([A-Z]*)', c)
    return int(m.group(1)), m.group(2)


def build_nc():
    cj = os.path.join(NC_RAW, 'chapters.json')
    if not os.path.exists(cj) or not os.path.exists(os.path.join(NC_RAW, 'DONE')):
        sys.exit('Run scripts/fetch_nc_code.py first (it writes data/raw/statecodes/nc/DONE when finished)')
    toc = open(os.path.join(NC_RAW, 'toc.html'), encoding='utf-8', errors='replace').read()
    names = {m.group(1).upper(): re.sub(r'\s+', ' ', html.unescape(m.group(2))).strip() for m in re.finditer(r'title="Chapter (\w+)">([^<]+)</a>\s*</div>\s*</div>', toc)}
    chaps = json.load(open(cj, encoding='utf-8'))
    parsed, have, dups = [], {}, 0
    for c in sorted(chaps, key=nc_sortkey):
        path = os.path.join(NC_RAW, 'chapters', f'Chapter_{c}.html')
        if not os.path.exists(path):
            continue
        head, items = nc_chapter(path)
        if not any(x[0] == 'sec' for x in items):
            continue
        tk = 'nc' + c.lower()
        seen, secs = {}, []
        for it in items:
            if it[0] != 'sec':
                secs.append(it)
                continue
            _, num, sec = it
            if num in seen:     # a second version of the section: kept as a note on the first
                dups += 1
                old = secs[seen[num]][2]
                old.setdefault('notes', []).append(['Other version', 'Other version', ''.join(f'<p>{x[2]}</p>' for x in sec.get('b', []))])
                continue
            seen[num] = len(secs)
            secs.append(it)
            have[num] = tk
        nm = names.get(c.upper()) or (head[1] if len(head) > 1 else '')
        parsed.append((c, tk, nm.rstrip('.'), secs))
    titles = []
    for c, tk, nm, items in parsed:
        sections, root, stack = [], [], []
        for it in items:
            if it[0] == 'open':
                _, kind, key, name = it
                lvl = NC_LEVEL[kind]
                while stack and stack[-1][0] >= lvl:
                    stack.pop()
                letters = [ch for ch in name if ch.isalpha()]
                if letters and (sum(ch.isupper() for ch in letters) / len(letters) > 0.6 or not any(ch.isupper() for ch in letters)):
                    name = name.upper()
                node = [kind, key, or_case(name.rstrip('.')), []]
                (stack[-1][1][3] if stack else root).append(node)
                stack.append((lvl, node))
                continue
            _, num, sec = it
            for b in sec.get('b', []):
                b[2] = nc_link(b[2], have)
            for n in sec.get('notes', []):
                n[2] = nc_link(n[2], have)
            sections.append((num, sec))
            (stack[-1][1][3] if stack else root).append([num, sec['h'], sec.get('st', ''), 0])

        def prune(kids):
            out = []
            for k in kids:
                if isinstance(k[3], list):
                    k[3] = prune(k[3])
                    if not k[3]:
                        continue
                out.append(k)
            return out
        tree = prune(root)
        nsh = write_jur(tk, tree, sections)
        th = or_case(nm) or f'Chapter {c}'
        U.write_js(os.path.join(U.OUT, f't{tk}.js'), 'USC_T', {'t': tk, 'h': th, 'pos': True, 'tree': tree}, tk)
        titles.append({'t': tk, 'num': c, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
    print('chapters with sections:', len(titles), '; second versions folded into notes:', dups, flush=True)
    arts = nc_const()
    sections, tree = [], []
    for a in arts:
        kids = []
        for s in a['secs']:
            num = 'Preamble' if s['num'] == 'Preamble' else f"{a['key']}-{s['num']}"
            if any(x[0] == num for x in sections):
                continue
            sec = nc_const_section(s, a['key'], s['num'])
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if kids:
            tree.append(['article', a['key'] if a['key'] != 'Preamble' else '', or_case(a['h']), kids])
    if sections:
        nsh = write_jur('nccons', tree, sections)
        U.write_js(os.path.join(U.OUT, 'tnccons.js'), 'USC_T', {'t': 'nccons', 'h': 'Constitution of North Carolina', 'pos': True, 'tree': tree}, 'nccons')
        titles.insert(0, {'t': 'nccons', 'num': 'Const.', 'h': 'Constitution of North Carolina', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        print(f'North Carolina Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    d = datetime.date.fromtimestamp(os.path.getmtime(cj))
    return {'name': 'North Carolina General Statutes and Constitution', 'short': 'N.C. Gen. Stat.', 'tl': 'Chapter', 'const': 'N.C. Const.', 'through': '',
            'ex': '14-17', 'cite': 'N.C. Gen. Stat. §',
            'law': f'General Statutes, one HTML file per chapter from the General Assembly’s website, as published through the 2026 session; downloaded {d.strftime("%B")} {d.day}, {d.year}',
            'src': 'North Carolina General Statutes and the North Carolina Constitution, from the North Carolina General Assembly (ncleg.gov). Statute text and history lines; the General Assembly states its web copy is not the official source.',
            'home': 'https://www.ncleg.gov/Laws/GeneralStatutesTOC',
            'titles': titles}, []


# ---------------------------------------------------------------- New York
NY_RAW = os.path.join(RAW, 'ny')
NY_LAWS = {   # law id -> (name shown, Bluebook form used for matching and display)
    'ABC': ('Alcoholic Beverage Control Law', 'N.Y. Alco. Bev. Cont. Law'), 'ABP': ('Abandoned Property Law', 'N.Y. Aband. Prop. Law'),
    'ACA': ('Arts and Cultural Affairs Law', 'N.Y. Arts & Cult. Aff. Law'), 'ACG': ('Alternative County Government Law', 'N.Y. Alt. Cnty. Gov’t Law'),
    'AGM': ('Agriculture and Markets Law', 'N.Y. Agric. & Mkts. Law'), 'BNK': ('Banking Law', 'N.Y. Banking Law'),
    'BSC': ('Business Corporation Law', 'N.Y. Bus. Corp. Law'), 'BVO': ('Benevolent Orders Law', 'N.Y. Benev. Orders Law'),
    'CAL': ('Canal Law', 'N.Y. Canal Law'), 'CAN': ('Cannabis Law', 'N.Y. Cannabis Law'),
    'CCO': ('Cooperative Corporations Law', 'N.Y. Coop. Corp. Law'), 'CNT': ('County Law', 'N.Y. County Law'),
    'COM': ('Economic Development Law', 'N.Y. Econ. Dev. Law'), 'COR': ('Correction Law', 'N.Y. Correct. Law'),
    'CPL': ('Criminal Procedure Law', 'N.Y. Crim. Proc. Law'), 'CVP': ('Civil Practice Law and Rules', 'N.Y. C.P.L.R.'),
    'CVR': ('Civil Rights Law', 'N.Y. Civ. Rights Law'), 'CVS': ('Civil Service Law', 'N.Y. Civ. Serv. Law'),
    'DCD': ('Debtor and Creditor Law', 'N.Y. Debt. & Cred. Law'), 'DOM': ('Domestic Relations Law', 'N.Y. Dom. Rel. Law'),
    'EDN': ('Education Law', 'N.Y. Educ. Law'), 'EDP': ('Eminent Domain Procedure Law', 'N.Y. Em. Dom. Proc. Law'),
    'ELD': ('Elder Law', 'N.Y. Elder Law'), 'ELN': ('Election Law', 'N.Y. Elec. Law'),
    'EML': ('Employers’ Liability Law', 'N.Y. Emp’rs’ Liab. Law'), 'ENG': ('Energy Law', 'N.Y. Energy Law'),
    'ENV': ('Environmental Conservation Law', 'N.Y. Envtl. Conserv. Law'), 'EPT': ('Estates, Powers and Trusts Law', 'N.Y. Est. Powers & Trusts Law'),
    'EXC': ('Executive Law', 'N.Y. Exec. Law'), 'FIS': ('Financial Services Law', 'N.Y. Fin. Serv. Law'),
    'GAS': ('General Associations Law', 'N.Y. Gen. Ass’ns Law'), 'GBS': ('General Business Law', 'N.Y. Gen. Bus. Law'),
    'GCN': ('General Construction Law', 'N.Y. Gen. Constr. Law'), 'GCT': ('General City Law', 'N.Y. Gen. City Law'),
    'GMU': ('General Municipal Law', 'N.Y. Gen. Mun. Law'), 'GOB': ('General Obligations Law', 'N.Y. Gen. Oblig. Law'),
    'HAY': ('Highway Law', 'N.Y. High. Law'), 'IND': ('Indian Law', 'N.Y. Indian Law'), 'ISC': ('Insurance Law', 'N.Y. Ins. Law'),
    'JUD': ('Judiciary Law', 'N.Y. Jud. Law'), 'LAB': ('Labor Law', 'N.Y. Lab. Law'), 'LEG': ('Legislative Law', 'N.Y. Legis. Law'),
    'LFN': ('Local Finance Law', 'N.Y. Local Fin. Law'), 'LIE': ('Lien Law', 'N.Y. Lien Law'),
    'LLC': ('Limited Liability Company Law', 'N.Y. Ltd. Liab. Co. Law'), 'MDW': ('Multiple Dwelling Law', 'N.Y. Mult. Dwell. Law'),
    'MHA': ('Municipal Housing Authorities Law', 'N.Y. Mun. Hous. Auth. Law'), 'MHR': ('Municipal Home Rule Law', 'N.Y. Mun. Home Rule Law'),
    'MHY': ('Mental Hygiene Law', 'N.Y. Mental Hyg. Law'), 'MIL': ('Military Law', 'N.Y. Mil. Law'),
    'MRE': ('Multiple Residence Law', 'N.Y. Mult. Resid. Law'), 'NAV': ('Navigation Law', 'N.Y. Nav. Law'),
    'NPC': ('Not-for-Profit Corporation Law', 'N.Y. Not-for-Profit Corp. Law'),
    'PAR': ('Parks, Recreation and Historic Preservation Law', 'N.Y. Parks Rec. & Hist. Preserv. Law'),
    'PBA': ('Public Authorities Law', 'N.Y. Pub. Auth. Law'), 'PBB': ('Public Buildings Law', 'N.Y. Pub. Bldgs. Law'),
    'PBG': ('Public Housing Law', 'N.Y. Pub. Hous. Law'), 'PBH': ('Public Health Law', 'N.Y. Pub. Health Law'),
    'PBL': ('Public Lands Law', 'N.Y. Pub. Lands Law'), 'PBO': ('Public Officers Law', 'N.Y. Pub. Off. Law'),
    'PBS': ('Public Service Law', 'N.Y. Pub. Serv. Law'), 'PEN': ('Penal Law', 'N.Y. Penal Law'),
    'PEP': ('Personal Property Law', 'N.Y. Pers. Prop. Law'), 'PML': ('Racing, Pari-Mutuel Wagering and Breeding Law', 'N.Y. Rac. Pari-Mut. Wag. & Breed. Law'),
    'PPD': ('State Printing and Public Documents Law', 'N.Y. State Print. & Pub. Docs. Law'), 'PTR': ('Partnership Law', 'N.Y. P’ship Law'),
    'PVH': ('Private Housing Finance Law', 'N.Y. Private Hous. Fin. Law'), 'RAT': ('Rapid Transit Law', 'N.Y. Rapid Transit Law'),
    'RCO': ('Religious Corporations Law', 'N.Y. Relig. Corp. Law'), 'REL': ('Rural Electric Cooperative Law', 'N.Y. Rural Elec. Coop. Law'),
    'RPA': ('Real Property Actions and Proceedings Law', 'N.Y. Real Prop. Acts. Law'), 'RPP': ('Real Property Law', 'N.Y. Real Prop. Law'),
    'RPT': ('Real Property Tax Law', 'N.Y. Real Prop. Tax Law'), 'RRD': ('Railroad Law', 'N.Y. R.R. Law'),
    'RSS': ('Retirement and Social Security Law', 'N.Y. Ret. & Soc. Sec. Law'), 'SAP': ('State Administrative Procedure Act', 'N.Y. State Admin. Proc. Act'),
    'SCC': ('Second Class Cities Law', 'N.Y. Second Class Cities Law'), 'SLG': ('Statute of Local Governments', 'N.Y. Stat. Local Gov’ts Law'),
    'SOS': ('Social Services Law', 'N.Y. Soc. Serv. Law'), 'STF': ('State Finance Law', 'N.Y. State Fin. Law'), 'STL': ('State Law', 'N.Y. State Law'),
    'STT': ('State Technology Law', 'N.Y. State Tech. Law'), 'SWC': ('Soil and Water Conservation Districts Law', 'N.Y. Soil & Water Conserv. Dists. Law'),
    'TAX': ('Tax Law', 'N.Y. Tax Law'), 'TCP': ('Transportation Corporations Law', 'N.Y. Transp. Corp. Law'),
    'TRA': ('Transportation Law', 'N.Y. Transp. Law'), 'TWN': ('Town Law', 'N.Y. Town Law'), 'UCC': ('Uniform Commercial Code', 'N.Y. U.C.C. Law'),
    'VAT': ('Vehicle and Traffic Law', 'N.Y. Veh. & Traf. Law'), 'VAW': ('Volunteer Ambulance Workers’ Benefit Law', 'N.Y. Volunteer Ambulance Workers’ Benefit Law'),
    'VET': ('Veterans’ Services Law', 'N.Y. Veterans’ Servs. Law'), 'VIL': ('Village Law', 'N.Y. Village Law'),
    'VOL': ('Volunteer Firefighters’ Benefit Law', 'N.Y. Volunteer Firefighters’ Benefit Law'), 'WKC': ('Workers’ Compensation Law', 'N.Y. Workers’ Comp. Law'),
}
NY_HEAD = re.compile(r'^\s*(?:\*+\s*)?(?:§|Section|Rule)\s+([0-9][^\s]*?)\.?(?=\s|$)')
NY_STATUS = re.compile(r'^\W*(Repealed|Renumbered|Expired|Omitted|Transferred|Reserved|Obsolete)\b', re.I)
NY_PLAB = re.compile(r'\((\d{1,3}(?:-[a-z]{1,2})?|[a-z]{1,4}(?:-\d)?|[A-Z]{1,4}(?:-\d)?)\)(?:\s+|$)')
NY_DLAB = re.compile(r'(\d{1,3}(?:-[a-z]{1,2})?|[a-z])\.(?:\s+|$)')
NY_ROM = {'i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x', 'xi', 'xii', 'xiii', 'xiv', 'xv', 'xvi', 'xvii', 'xviii', 'xix', 'xx'}
NY_GAP = re.compile(r'[\w$%.)\'"] {3,}[\w$(]')


def ny_ltype(m, last, dot):
    """Label match -> (type, label). Letters vs roman numerals: i, v, x are letters when they follow h, u, w at that level."""
    lab = m.group(1)
    if dot:
        return ('d1' if lab[0].isdigit() else 'da'), lab
    if lab[0].isdigit():
        return 'p1', lab
    if lab[0].islower():
        low = re.sub(r'-\d$', '', lab)
        if low in NY_ROM and not (len(low) == 1 and last.get('pa') and ord(last['pa'][0]) == ord(low) - 1) and low not in ('c', 'd', 'l', 'm'):
            return 'pr', lab
        return 'pa', lab
    up = re.sub(r'-\d$', '', lab)
    if up.lower() in NY_ROM and len(up) > 1 and up not in ('CD', 'DC', 'CC'):
        return 'pR', lab
    if up in ('I', 'V', 'X') and not (last.get('pA') and ord(last['pA'][0]) == ord(up) - 1):
        return 'pR', lab
    return 'pA', lab


def ny_blocks(paras):
    """Paragraphs (plain text, or ('pre', text)) -> [[depth, anchor, html]]; nesting comes from the subdivision labels, a label
    type taking the level where it first appeared in the section."""
    blocks, stack, last = [], [], {}
    for p in paras:
        if isinstance(p, tuple):
            blocks.append([len(stack), '/'.join(l for _, l in stack), f'<pre class="usc-pre">{U.esc(p[1])}</pre>'])
            continue
        p = re.sub(r'\s+', ' ', p).strip()
        if not p:
            continue
        if re.match(r'\*+\s*(?:NB|Note)\b', p):
            blocks.append([0, '', f'<span class="usc-sh">{U.esc(p)}</span>'])
            continue
        p = re.sub(r'^\*+\s+', '', p)      # a leading "* " marks one of two versions; the "* NB" note after it says when each applies
        labs, rest = [], p
        for _ in range(4):
            m, dot = NY_PLAB.match(rest), False
            if not m:
                m, dot = NY_DLAB.match(rest), True
            if not m:
                break
            ty, lab = ny_ltype(m, last, dot)
            idx = next((i for i, (t2, _) in enumerate(stack) if t2 == ty), None)
            if idx is not None:
                del stack[idx:]
            stack.append((ty, lab))
            last[ty] = lab
            labs.append(rest[:m.end()].strip())
            rest = rest[m.end():]
        if labs:
            head = ' '.join(f'<b class="usc-num">{U.esc(l)}</b>' for l in labs)
            blocks.append([len(stack), '/'.join(l for _, l in stack), (head + ' ' + U.esc(rest)).strip()])
        else:
            blocks.append([len(stack), '/'.join(l for _, l in stack), U.esc(p)])
    out = []
    for b in blocks:     # a label with no text of its own followed by a deeper block: one line "(a) 1. ..."
        if out and re.fullmatch(r'(?:<b class="usc-num">[^<]*</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0] and not b[2].startswith('<pre'):
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def ny_paras(text, title=''):
    """The API text (hard-wrapped, newlines written as the two characters backslash-n) -> paragraphs and preformatted runs."""
    text = text.replace('\\n', '\n').replace('\\"', '"')
    text = re.sub(r'(?<=\d)Á(?=\d)', '°', text)
    text = re.sub(r'(?<=\d)--(?=\d)', '-', text)      # the Uniform Commercial Code prints "9--203"
    lines = text.split('\n')
    norm = lambda x: re.sub(r'\s+', ' ', x).strip().lower().rstrip('.')
    i0 = next((i for i, l in enumerate(lines[:4]) if NY_HEAD.match(l)), None)
    if i0 is not None and title and norm(title) not in norm(lines[i0]):
        cur = lines[i0]
        for j in range(i0 + 1, min(len(lines), i0 + 6)):
            cur += ' ' + lines[j].strip()
            if norm(title) in norm(cur):
                lines[i0:j + 1] = ['  ' + cur]
                break
    gap = [bool(NY_GAP.search(l)) for l in lines]
    pre = []
    for i, l in enumerate(lines):
        n = len(NY_GAP.findall(l))
        pre.append(gap[i] and (n >= 2 or (i > 0 and gap[i - 1]) or (i + 1 < len(lines) and gap[i + 1])))
    for i, l in enumerate(lines):   # a table row's wrapped cell: a far-indented line right after a table line
        if not pre[i] and i > 0 and pre[i - 1] and re.match(r' {20,}\S', l):
            pre[i] = True
    out, cur, run = [], [], []
    def flush():
        if cur:
            out.append(' '.join(x.strip() for x in cur))
            cur.clear()
    def flushpre():
        if run:
            ind = min(len(x) - len(x.lstrip()) for x in run if x.strip()) if any(x.strip() for x in run) else 0
            out.append(('pre', '\n'.join(x[ind:].rstrip() for x in run).strip('\n')))
            run.clear()
    for i, l in enumerate(lines):
        if not l.strip():
            continue
        if pre[i]:
            flush()
            run.append(l)
            continue
        flushpre()
        ind = len(l) - len(l.lstrip())
        if ind == 2 or (ind >= 24 and not l.strip()[:1].islower()) or (ind >= 3 and (NY_PLAB.match(l.strip()) or NY_DLAB.match(l.strip()))):
            flush()
        cur.append(l)
    flush()
    flushpre()
    return out


def ny_section(n, art=None):
    """API section document -> (number, section dict, status text)."""
    loc = re.sub(r'\*\d+$', '', n['locationId'])
    title = re.sub(r'\s+', ' ', n.get('title') or '').strip()
    paras = ny_paras(n.get('text') or '', title)
    hi = next((i for i, p in enumerate(paras) if not isinstance(p, tuple) and NY_HEAD.match(p)), None)
    num, label = None, 'section'
    if hi is not None and hi <= 3:
        m = NY_HEAD.match(paras[hi])
        num = m.group(1).replace('--', '-')
        label = 'rule' if re.match(r'\s*(?:\*\s*)?Rule\b', paras[hi]) else 'section'
        rest = paras[hi][m.end():].strip()
        if title:
            tm = re.match(r'\s*' + r'\s+'.join(re.escape(w) for w in title.rstrip('.').split()) + r'\s*\.?\s*', rest, re.I)
            if tm:
                rest = rest[tm.end():]
        paras = ([rest] if rest.strip() else []) + paras[hi + 1:]
    elif paras and not isinstance(paras[0], tuple) and re.fullmatch(r'[A-Z ,\-]{3,40}', paras[0].strip()):
        paras = paras[1:]       # a preamble's banner line
    base = num if num and num.upper() == loc.upper() else None
    if art is not None:         # the constitution: article numeral + the section's own number
        sl = n['docLevelId'].lower()
        num = f'{art}-{sl}'
    elif base is None:
        num = loc.lower()
    b = ny_blocks(paras)
    sec = {'n': (f'Art. {art}, § {n["docLevelId"].lower()}.' if art is not None else f'Rule {num}.' if label == 'rule' else f'§ {num}.'), 'h': title.rstrip('.')}
    if b:
        sec['b'] = b
    st = ''
    sm = NY_STATUS.match(title)
    if n.get('repealed') or sm:
        st = (sm.group(1) if sm else 'repealed').lower()
        if st in ('expired', 'obsolete'):
            st = 'repealed'
        sec['st'] = st
    return num, sec, loc != (base or loc)


def ny_walk(node, art=None):
    """Container node -> (tree children, [(num, sec)]) in document order; duplicate section numbers become 'other version' blocks."""
    kids, secs, seen = [], [], {}
    for ch in (node.get('documents') or {}).get('items', []):
        dt = ch['docType']
        if dt == 'SECTION':
            num, sec, _ = ny_section(ch, art)
            if num in seen:
                old = secs[seen[num]][1]
                old.setdefault('b', []).append([0, '', f'<span class="usc-sh">Other version of this section{": " + U.esc(sec["h"]) if sec["h"] and sec["h"] != old["h"] else ""}</span>'])
                old['b'] += sec.get('b', [])
                if old.get('st') and not sec.get('st'):
                    old.pop('st')
                    old['h'] = sec['h'] or old['h']
                continue
            seen[num] = len(secs)
            secs.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        elif dt == 'PREAMBLE':
            continue
        else:
            sub, ss = ny_walk(ch, art)
            for num, sec in ss:     # section numbers are unique within a law; a repeat further down is another version
                if num in seen:
                    old = secs[seen[num]][1]
                    old.setdefault('b', []).append([0, '', '<span class="usc-sh">Other version of this section</span>'])
                    old['b'] += sec.get('b', [])
                    sub = ny_drop(sub, num)
                    continue
                seen[num] = len(secs)
                secs.append((num, sec))
            if not sub:
                continue
            nm = re.sub(r'\s+', ' ', ch.get('title') or '').strip()
            kids.append([dt.lower(), ch.get('docLevelId') or '', or_case(nm.rstrip('.')), sub])
    return kids, secs


def ny_drop(tree, num):
    out = []
    for k in tree:
        if isinstance(k[3], list):
            k[3] = ny_drop(k[3], num)
            if not k[3]:
                continue
        elif k[0] == num:
            continue
        out.append(k)
    return out


def build_ny():
    lj = os.path.join(NY_RAW, 'laws.json')
    if not os.path.exists(lj):
        sys.exit('Fetch the laws first: scripts/fetch_newyork_code.py (needs NYSENATE_API_KEY in .keys.env)')
    titles, newest, jobs = [], '', []
    for f in sorted(os.listdir(NY_RAW)):
        if f.endswith('.json') and f != 'laws.json':
            jobs.append(f[:-5])
    unknown = [j for j in jobs if j not in NY_LAWS and j != 'CNS']
    if unknown:
        print('laws without an abbreviation entry, skipped:', unknown, flush=True)
    for lid in sorted(jobs, key=lambda x: (x != 'CNS', NY_LAWS.get(x, (x,))[0])):
        if lid != 'CNS' and lid not in NY_LAWS:
            continue
        doc = json.load(open(os.path.join(NY_RAW, lid + '.json'), encoding='utf-8'))
        newest = max(newest, doc['lawVersion']['activeDate'])
        root = doc['documents']
        key = 'nycons' if lid == 'CNS' else 'ny' + lid.lower()
        if lid == 'CNS':
            tree, sections = [], []
            for a in root['documents']['items']:
                if a['docType'] == 'PREAMBLE':
                    pn, ps, _ = ny_section(a)
                    ps['n'], ps['h'] = 'Preamble.', 'Preamble'
                    ps.pop('st', None)
                    sections.append(('Preamble', ps))
                    tree.insert(0, ['Preamble', 'Preamble', '', 0])
                    continue
                kids, ss = ny_walk(a, a['docLevelId'])
                if kids:
                    tree.append(['article', a['docLevelId'], or_case(re.sub(r'\s+', ' ', a['title']).strip()), kids])
                sections += ss
            name = 'New York Constitution'
        else:
            tree, sections = ny_walk(root)
            name = NY_LAWS[lid][0]
        if not sections:
            print('no sections in', lid, flush=True)
            continue
        nsh = write_jur(key, tree, sections)
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': name, 'pos': True, 'tree': tree}, key)
        t = {'t': key, 'num': 'Const.' if lid == 'CNS' else lid, 'h': name, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st')),
             'cite': 'N.Y. Const.' if lid == 'CNS' else NY_LAWS[lid][1]}
        if lid == 'CVP':
            t['bare'] = 1      # "N.Y. C.P.L.R. 3211" has no section symbol
        if lid != 'CNS':
            t['sec'] = f'https://www.nysenate.gov/legislation/laws/{lid}/{{K}}'
        titles.append(t)
        print(f'New York {lid}: {len(sections)} sections, {nsh} shards', flush=True)
    d = datetime.date.fromtimestamp(os.path.getmtime(lj))
    return {'name': 'New York Consolidated Laws and Constitution', 'short': 'New York', 'codes': 1, 'through': newest,
            'law': f'Consolidated Laws and the Constitution as published by the Senate (each law carries its own publication date); downloaded {d.strftime("%B")} {d.day}, {d.year}',
            'ex': '125.25', 'cite': 'N.Y.',
            'src': 'New York Consolidated Laws and the New York Constitution, from the New York State Senate, Open Legislation (legislation.nysenate.gov). Statute text and section headings; the Senate’s web copy is not the official McKinney’s edition, and the Court Acts and unconsolidated laws are not included.',
            'home': 'https://www.nysenate.gov/legislation/laws/CONSOLIDATED', 'titles': titles}, []


# ---------------------------------------------------------------- Wisconsin
WI_RAW = os.path.join(RAW, 'wi')
WI_NUM = r"\d{1,3}\.\d{2,5}"
WI_NUMRE = re.compile(r'^(' + WI_NUM + r')(?:\s+(.*))?$')
WI_SUBRE = r'(?:\d{1,3}[a-z]{0,2}|[a-z]{1,2}[A-Za-z]?\d?)'
WI_XREF = re.compile(r'\bss?\.\s+(' + WI_NUM + r')((?:(?:\s*\(' + WI_SUBRE + r'\))*(?:,\s*(?:and\s+|or\s+)?(?:s\.\s+)?|\s+(?:and|or|to)\s+(?:s\.\s+)?)' + WI_NUM + r')*)')
WI_ROMAN = {'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix', 'xi', 'xii', 'xiii', 'xiv', 'xv', 'xvi'}
WI_LABRE = [
    (1, re.compile(r'\((\d{1,3}[a-z]{0,2})\)(?:[ \t]+|$)')),
    (6, re.compile(r'\(([A-Z]{1,2})\)(?:[ \t]+|$)')),
    (2, re.compile(r'\(([a-z]{1,2}[A-Za-z]?\d?)\)(?:[ \t]+|$)')),
    (3, re.compile(r'(\d{1,2}[a-z]{0,2})\.[ \t]{2}')),
    (4, re.compile(r'([a-z]{1,2})\.[ \t]{2}')),
]
WI_START = re.compile(r'^(?:\(\d{1,3}[a-z]{0,2}\)|\([A-Z]{1,2}\)|\([a-z]{1,2}[A-Za-z]?\d?\))\s|^(?:\d{1,2}[a-z]{0,2}|[a-z]{1,2})\.\s{2}\S')
WI_ABBR = re.compile(r'\b(?:ss?|subs?|subds?|pars?|chs?|pts?|arts?|cls?|Stats|Wis|Ct|App|Admin|Sup|Inc|Co|Corp|Ltd|vs?|Ann)\.\s*$')
WI_TERM = re.compile(r'(?:[.:;?!”"’—\]]|\b(?:or|and|nor))\s*$')


WI_CITEEND = re.compile(r'(?:\(\d{4}\)|\d{2}-\d{3,4}|OAG \d+-\d+|Atty\. Gen\. \d+|\d{4}\)|\d+ (?:MLR|WLR) \d+|\[\d+ Act \d+\])\.?\s*$')


def wi_term(txt):
    """True when text ends a sentence or list item (not a wrapped citation such as 'under s.' or 'sub. (1)')."""
    if re.search(r'[\d)]\.\s*$', txt):
        return True
    return bool(WI_TERM.search(txt)) and not WI_ABBR.search(txt) and not re.search(r'[\d)]\s*$', txt)
WI_VOCAB = {}


def wi_vocab(chapters):
    """Hyphenated and plain word counts over every chapter (decides whether a line-end hyphen is a real one)."""
    plain, hyph = collections.Counter(), collections.Counter()
    for lines in chapters:
        for t, _ in lines:
            for w in re.findall(r'[A-Za-z]+(?:-[A-Za-z]+)+', t):
                hyph[w.lower()] += 1
            for w in re.findall(r'[A-Za-z]+', t):
                plain[w.lower()] += 1
    return plain, hyph


def wi_join(lines):
    """Lines of one paragraph -> text; rejoin words hyphenated at the line end unless the hyphen is a real one."""
    out = ''
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        if not out:
            out = ln
            continue
        m1 = re.search(r'([A-Za-z]+)-$', out)
        m2 = re.match(r'([a-z]+)', ln)
        if m1 and m2 and not out.endswith('--'):
            a, b = m1.group(1), m2.group(1)
            h = WI_VOCAB['hyph'].get(f'{a}-{b}'.lower(), 0)
            if h and h >= WI_VOCAB['plain'].get(f'{a}{b}'.lower(), 0):
                out += ln
            else:
                out = out[:-1] + ln
        else:
            out = wi_caps_join(out, ln) or out + ' ' + ln
    return re.sub(r'[ \t]+', ' ', out).strip()


def wi_caps_join(a, b):
    """Two lines of a heading in capitals that break inside a word ("AP-", "PEAL") -> joined, or '' when they don't."""
    m1, m2 = re.search(r"\b([A-Z]+)-$", a), re.match(r'([A-Z]+)\b', b)
    if not (m1 and m2) or len(m1.group(1) + m2.group(1)) < 4 or m2.group(1) in ('AND', 'OR', 'TO'):
        return ''
    x, y = m1.group(1).lower(), m2.group(1).lower()
    whole = WI_VOCAB['plain'].get(x + y, 0)     # a word seen nowhere in one piece keeps its hyphen (RIGHT-OF-WAY, AB-PINACA)
    return a[:-1] + b if whole > WI_VOCAB['hyph'].get(f'{x}-{y}', 0) else a + b


def wi_lines(path):
    """Chapter PDF -> [(line, first line of its block)] in reading order, running headers and footers dropped."""
    import pymupdf
    out = []
    d = pymupdf.open(path)
    for p in d:
        for b in p.get_text('blocks'):
            if b[6] != 0 or not (55 < b[1] < 736):
                continue
            for i, ln in enumerate(b[4].split('\n')):
                if ln.strip():
                    out.append((ln.rstrip(), i == 0))
    d.close()
    return out


def wi_norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def wi_toc(lines):
    """Chapter lines -> (chapter name, entries [num, title, sub index], subchapters [label, name], notes, first body line)."""
    seen, ents, subs, cname, notes = set(), [], [], [], []
    cur, mode = None, 'head'
    for i, (t, first) in enumerate(lines):
        s = t.strip()
        m = WI_NUMRE.match(s)
        if m:
            if m.group(1) in seen:
                return ' '.join(cname), ents, subs, notes, i
            seen.add(m.group(1))
            cur = [m.group(1), (m.group(2) or '').strip(), len(subs) - 1]
            ents.append(cur)
            mode = 'entry'
        elif re.match(r'^CHAPTER \d+[A-Z]?$', s):
            continue
        elif re.match(r'^SUBCHAPTER ([IVXLC]+(?:-[A-Z])?)\s*$', s):
            subs.append([s.split()[1], ''])
            mode = 'sub'
        elif mode == 'head':
            cname.append(s)
        elif s.startswith(('NOTE:', 'Cross-reference:')) or (mode == 'note' and not first):
            if mode != 'note':
                notes.append([])
            mode = 'note'
            notes[-1].append(s)
        elif mode == 'sub' and not re.search(r'[a-z]', s):
            subs[-1][1] = (subs[-1][1] + ' ' + s).strip()
        elif mode == 'entry' and (not cur[1].rstrip().endswith('.') or re.match(r'[a-z0-9(]', s)):
            cur[1] = (cur[1][:-1] + s) if cur[1].endswith('-') else (cur[1] + ' ' + s).strip()
        elif not re.search(r'[a-z]', s):      # a heading with no "SUBCHAPTER" label
            subs.append(['', s])
            mode = 'sub'
        elif mode == 'note':
            notes[-1].append(s)
    return ' '.join(cname), ents, subs, notes, None


def wi_hist_closed(text):
    t = text.rstrip()
    if t.endswith(']'):
        return True
    return t.endswith('.') and not re.search(r'\b[a-zA-Z]\.$', t) and not re.search(r'\b(?:No|Nos|Sec|Secs|Stats|Wis|Ct|Sup|Ch|Chs)\.$', t)


def wi_title_ok(lines, k, ent):
    want = wi_norm(ent[0] + ent[1])
    got = ''
    for j in range(k, min(k + 14, len(lines))):
        got += wi_norm(lines[j][0])
        if len(got) >= len(want):
            break
    return got.startswith(want[:max(8, len(want) - 3)]) if want else True


def wi_heading(lines, k, subs):
    """If a subchapter heading (SUBCHAPTER X and its name, or a bare caps name from the contents list) starts at line k, -> index after it."""
    s = lines[k][0].strip()
    names = [wi_norm(x[1]) for x in subs if x[1]]
    m = re.match(r'^SUBCHAPTER ([IVXLC]+(?:-[A-Z])?)\s*$', s)
    j = k + 1
    if m:
        want = [wi_norm(x[1]) for x in subs if x[0] == m.group(1) and x[1]] or names
    else:
        if re.search(r'[a-z]', s) or not s:
            return 0
        want = names
        j = k
    acc = ''
    while j < len(lines) and not re.search(r'[a-z]', lines[j][0]) and lines[j][0].strip():
        acc += lines[j][0]
        a = wi_norm(acc)
        if a in want:
            return j + 1
        if not any(w.startswith(a) for w in want):
            break
        j += 1
    return j if m else 0


def wi_body(lines, start, ents, subs):
    """Body lines -> [[num, [paragraph]]] with paragraph = {'k': kind, 't': [lines]}; kinds p, hist, xref, note, ann, sub."""
    order = [e[0] for e in ents]
    ptr = 0
    out, cur, para, after_hist, hist_open = [], None, None, False, False
    k, n = start, len(lines)
    while k < n:
        t, first = lines[k]
        s = t.strip()
        if hist_open and first:
            m0 = WI_NUMRE.match(s)
            if m0 and m0.group(1) in order[ptr:ptr + 12] and wi_title_ok(lines, k, ents[order.index(m0.group(1), ptr)]):
                hist_open = False
        if hist_open:
            para['t'].append(s)
            hist_open = not wi_hist_closed(' '.join(para['t']))
            k += 1
            continue
        term = para is None or para['k'] in ('sub', 'hist') or wi_term(' '.join(para['t'][-2:]))
        m = WI_NUMRE.match(s)
        if m and m.group(1) in order[ptr:ptr + 12] and (term or (first and after_hist and para['k'] == 'ann')) and wi_title_ok(lines, k, ents[order.index(m.group(1), ptr)]):
            ptr = order.index(m.group(1), ptr) + 1
            cur = [m.group(1), []]
            out.append(cur)
            para = {'k': 'p', 't': [s]}
            cur[1].append(para)
            after_hist = False
            k += 1
            continue
        if term and (first or para is None or para['k'] == 'sub'):
            k2 = wi_heading(lines, k, subs)
            if k2:
                k = k2
                para = {'k': 'sub', 't': []}
                continue
        if cur is None:     # chapter-level text between the contents list and the first section (a NOTE)
            cur = ['', []]
            out.append(cur)
        if s.startswith('History:'):
            para = {'k': 'hist', 't': [s]}
            cur[1].append(para)
            hist_open = not wi_hist_closed(s)
            after_hist = True
            k += 1
            continue
        kind = None
        if s.startswith('Cross-reference:'):
            kind = 'xref'
        elif s.startswith('NOTE:'):
            kind = 'note'
        elif para is None or para['k'] in ('sub', 'hist') or (term and (first or WI_START.match(s))):
            kind = 'ann' if after_hist else 'p'
        if kind is not None:
            para = {'k': kind, 't': [s]}
            cur[1].append(para)
        elif para['k'] == 'ann' and not first and re.match(r'[A-Z“]', s) and WI_CITEEND.search(para['t'][-1]):
            para = {'k': 'ann', 't': [s]}
            cur[1].append(para)
        else:
            para['t'].append(s)
        k += 1
    return out


def wi_cat(a, b):
    return wi_join([a, b])


def wi_link(h, have):
    def one(c):
        tk = have.get(c)
        return f'<a href="#/code/{tk}/{c}">{c}</a>' if tk else c

    def fix(m):
        rest = re.sub(WI_NUM, lambda x: one(x.group(0)), m.group(2))
        return m.group(0)[:m.start(1) - m.start(0)] + one(m.group(1)) + rest
    return WI_XREF.sub(fix, h)


def wi_blocks(paras):
    """Paragraph texts -> [[depth, anchor, html]], nesting from the labels: (1) 1, (a) 2, 1. 3, a. 4, (i) 5, (A) 6."""
    blocks, stack = [], []
    for p in paras:
        p = re.sub(r'\s+', ' ', p).strip()
        if not p:
            continue
        labs, rest = [], p
        for _ in range(5):
            if rest[:1] not in '(0123456789abcdefghijklmnopqrstuvwxyz':
                break
            hit = None
            for lvl, rx in WI_LABRE:
                m = rx.match(rest if lvl < 3 else re.sub(r'^(\S+)\s', r'\1  ', rest, count=1))
                if m:
                    hit = (lvl, m)
                    break
            if not hit:
                break
            lvl, m = hit
            lab = m.group(1)
            if lvl == 2 and (lab in WI_ROMAN or (lab in ('i', 'v', 'x') and any(l == 4 for l, _ in stack))):
                lvl = 5
            if lvl in (3, 4) and not stack and not labs and False:
                break
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack.append((lvl, lab))
            labs.append(rest.split(None, 1)[0])     # not rest[:m.end()]: m may have matched a copy with one more space
            rest = rest[m.end():] if lvl < 3 else rest[len(re.match(r'^\S+\s*', rest).group(0)):]
        if labs:
            head = ' '.join(f'<b class="usc-num">{U.esc(x)}</b>' for x in labs)
            blocks.append([len(stack), '/'.join(l for _, l in stack), (head + ' ' + U.esc(rest)).strip()])
        else:
            blocks.append([len(stack), '/'.join(l for _, l in stack), U.esc(p)])
    out = []
    for b in blocks:
        if out and re.fullmatch(r'(?:<b class="usc-num">[^<]*</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0]:
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def wi_hist(text):
    rows = []
    for it in re.split(r';\s*', re.sub(r'\s+', ' ', text).strip().rstrip('.')):
        it = it.strip()
        if it:
            y = re.search(r'(1[89]\d\d|20\d\d)', it)
            rows.append([it, y.group(1) if y else '', '', ''])
    return rows


def wi_strip_title(txt, num, title):
    """Section's first paragraph -> text after 'NUM Title.'"""
    rest = txt[len(num):].lstrip()
    want, acc = wi_norm(title), ''
    if want:
        for i, ch in enumerate(rest):
            if ch.isalnum():
                acc += ch.lower()
            if acc == want and (i + 1 >= len(rest) or not rest[i + 1].isalnum()):
                return re.sub(r'^[)\]”’]+(?=[.\s]|$)', '', rest[i + 1:]).lstrip(' .')     # titles that end with a parenthesis or quotation mark
            if len(acc) > len(want):
                break
    m = re.match(r'(.{1,300}?\.)(?:\s+|$)', rest)
    return rest[m.end():] if m else rest


def wi_section(ent, paras, extra, have_fn=None):
    num, title = ent[0], re.sub(r'\s+', ' ', ent[1]).strip().rstrip('.')
    texts, hist, notes, anns = [], '', {}, []
    first = True
    for p in paras:
        txt = wi_join(p['t'])
        if not txt:
            continue
        k = p['k']
        if first and k == 'p':
            first = False
            rest = wi_strip_title(txt, num, title)
            if rest:
                texts.append(rest)
        elif k == 'hist':
            hist = re.sub(r'^History:\s*', '', txt)
        elif k == 'xref':
            notes.setdefault('Cross-reference', []).append(re.sub(r'^Cross-reference:\s*', '', txt))
        elif k == 'note':
            notes.setdefault('Note', []).append(re.sub(r'^NOTE:\s*', '', txt))
        elif k == 'ann':
            anns.append(txt)
        elif k == 'p':
            texts.append(txt)
    for lab, t in extra:
        notes.setdefault(lab, []).append(t)
    sec = {'h': title, 'n': f'§ {num}.'}
    b = wi_blocks(texts)
    if b:
        sec['b'] = b
    if re.match(r'(Repealed|Renumbered|Reserved|Obsolete)\b', title) and len(b) <= 1:
        sec['st'] = title.split()[0].lower().replace('obsolete', 'repealed')
    if hist:
        sec['hist'] = wi_hist(hist)
        sec['src'] = '; '.join(U.esc(x[0]) for x in sec['hist'])
    nt = [[lab, lab, ''.join(f'<p>{U.esc(x)}</p>' for x in v)] for lab, v in notes.items()]
    if anns:
        nt.append(['Annotations', 'Annotations', ''.join(f'<p>{U.esc(x)}</p>' for x in anns)])
    if nt:
        sec['notes'] = nt
    return sec


WI_ANN = re.compile(r'\b(?:Wis\. 2d|N\.W\.\d?d|Atty\. Gen\.|OAG|L\. Ed|S\. Ct\.|F\. ?Supp|F\.\dd|MLR|WLR|Wis\. Law\.|U\.S\. \d|WI App|WI \d)')
WI_CSEC = re.compile(r'^(?P<h>[A-Z].{0,240}?)\.\s+SEC-?\s?TION\s+(?P<n>\d{1,2}[a-z]{0,2})\.\s*(?P<t>.*)$', re.S)
WI_CHIST = re.compile(r'\s*\[([^\[\]]+)\]\s*$')


def wi_cterm(txt):
    return bool(re.search(r'[.:;?!”"’\])\d]\s*$', txt))


def wi_const_paras(path):
    """Constitution PDF -> [(kind, text)] with kind 'sec' (heading, number, rest), 'p'."""
    import pymupdf
    d = pymupdf.open(path)
    lines = []
    for p in d:
        for b in p.get_text('blocks'):
            if b[6] != 0 or not (55 < b[1] < 738):
                continue
            for i, ln in enumerate(b[4].split('\n')):
                if ln.strip():
                    lines.append((ln.rstrip(), i == 0))
    d.close()
    paras, cur = [], None
    n = len(lines)
    for k, (t, first) in enumerate(lines):
        s = t.strip()
        new = False
        if first:
            ahead = ' '.join(lines[j][0].strip() for j in range(k, min(k + 4, n)) if j == k or not lines[j][1])
            if WI_CSEC.match(wi_join(ahead.split('  ')) if False else ahead):
                new = True
            elif cur is None or wi_cterm(' '.join(cur[:])[-60:]) or not re.search(r'[a-z]', ' '.join(cur)):
                new = True
        if not new and cur is not None and not first and ((WI_START.match(s) and wi_term(cur[-1])) or (re.match(r'[A-Z“]', s) and WI_CITEEND.search(cur[-1]))):
            new = True
        if not new and cur is not None and not first and re.search(r'[a-z]', s) and not re.search(r'[a-z]', ' '.join(cur)):
            new = True
        if new or cur is None:
            cur = [s]
            paras.append(cur)
        else:
            cur.append(s)
    return [wi_join(p) for p in paras]


def wi_const():
    """-> (preamble dict, [article dict]) with sections {num, head, text:[paras], hist:str, st, ann:[(kind, text)]}."""
    fp = os.path.join(WI_RAW, 'constitution.pdf')
    paras = wi_const_paras(fp)
    idx = [i for i, p in enumerate(paras) if p == 'PREAMBLE']
    start = idx[1] if len(idx) > 1 else idx[0]
    arts, cur_art, sec, state = [], None, None, 'text'
    out_pre = {'num': 'Preamble', 'head': 'Preamble', 'text': [], 'hist': '', 'ann': [], 'st': ''}
    sec = out_pre
    i = start + 1
    caps = lambda x: x and not re.search(r'[a-z]', x) and len(x) > 2

    def feed(sec, state, p):
        """Add paragraph p to the section; -> new state."""
        if state == 'text':
            if caps(p) or (WI_ANN.search(p) and not sec['text'] == []):
                sec['ann'].append(('h' if caps(p) else 'p', p))
                return 'ann'
            m = WI_CHIST.search(p)
            if m and re.search(r'J\.R\.|vote|Repealed|repealed|see ', m.group(1)):
                body = p[:m.start()].strip()
                if body:
                    sec['text'].append(body)
                sec['hist'] = m.group(1) if not sec['hist'] else sec['hist'] + '; ' + m.group(1)
                return 'ann'
            sec['text'].append(p)
            return 'text'
        sec['ann'].append(('h' if caps(p) else 'p', p))
        return 'ann'

    state = 'text'
    while i < len(paras):
        p = paras[i]
        ma = re.fullmatch(r'ARTICLE ([IVXL]+)\.', p)
        if ma:
            name = []
            while i + 1 < len(paras) and caps(paras[i + 1]) and not re.fullmatch(r'ARTICLE [IVXL]+\.', paras[i + 1]):
                i += 1
                name.append(paras[i])
            cur_art = {'rom': ma.group(1), 'name': ' '.join(name), 'secs': []}
            arts.append(cur_art)
            sec = None
            i += 1
            continue
        m = WI_CSEC.match(p) if cur_art is not None else None
        if m:
            sec = {'num': m.group('n'), 'head': m.group('h').strip(), 'text': [], 'hist': '', 'ann': [], 'st': ''}
            cur_art['secs'].append(sec)
            t = m.group('t').strip()
            mp = re.match(r'\[([^\[\]]+)\]\s*', t)
            if mp and re.match(r'(?:As )?(?:[Aa]mended|[Cc]reated|[Rr]epealed|[Rr]enumbered|[Ee]ffective)', mp.group(1)):
                sec['hist'] = mp.group(1)
                t = t[mp.end():]
                if not t and re.search(r'[Rr]epealed', mp.group(1)):
                    sec['st'] = 'repealed'
            state = 'text'
            if t:
                state = feed(sec, state, t)
            elif sec['st']:
                state = 'ann'
            i += 1
            continue
        if sec is not None:
            state = feed(sec, state, p)
        i += 1
    return out_pre, arts


def wi_chist(text):
    rows = []
    for it in re.split(r';\s*(?=\d{4} |As |Amended|Repealed|Created|[a-z])', re.sub(r'\s+', ' ', text).strip().rstrip('.')):
        it = it.strip()
        if it:
            ys = re.findall(r'\b(1[89]\d\d|20\d\d)\b', it)
            rows.append([it, ys[-1] if ys else '', '', ''])
    return rows


def wi_const_section(s, rom):
    head = re.sub(r'\s+', ' ', s['head']).strip().rstrip('.')
    out = {'h': head, 'n': 'Preamble.' if rom == 'Preamble' else f"Art. {rom}, § {s['num']}."}
    b = wi_blocks(s['text'])
    if b:
        out['b'] = b
    if s['st']:
        out['st'] = s['st']
    if s['hist']:
        out['hist'] = wi_chist(s['hist'])
        out['src'] = '; '.join(U.esc(x[0]) for x in out['hist'])
    if s['ann']:
        html_ = ''.join(f'<p><b>{U.esc(t)}</b></p>' if k == 'h' else f'<p>{U.esc(t)}</p>' for k, t in s['ann'])
        out['notes'] = [['Annotations', 'Annotations', html_]]
    return out


def build_wi():
    cdir = os.path.join(WI_RAW, 'chapters')
    if not os.path.isdir(cdir) or not os.path.exists(os.path.join(WI_RAW, 'DONE')):
        sys.exit('Wisconsin chapter PDFs missing: data/raw/statecodes/wi/chapters (fetch_wisconsin_code.py)')
    files = sorted((f[:-4] for f in os.listdir(cdir) if f.endswith('.pdf')), key=lambda c: (int(re.match(r'\d+', c).group()), c))
    CH = {c: wi_lines(os.path.join(cdir, c + '.pdf')) for c in files}
    WI_VOCAB['plain'], WI_VOCAB['hyph'] = wi_vocab(CH.values())
    parsed, have, missing = [], {}, 0
    for c in files:
        L = CH[c]
        name, ents, subs, tnotes, st = wi_toc(L)
        if st is None:
            print(f'Wisconsin chapter {c}: no section text found', flush=True)
            continue
        body = wi_body(L, st, ents, subs)
        extra = []
        for nl in tnotes:
            txt = wi_join(nl)
            lab = 'Cross-reference' if txt.startswith('Cross-reference') else 'Note'
            extra.append((lab, re.sub(r'^(?:NOTE|Cross-reference):\s*', '', txt)))
        byn = {}
        for num, paras in body:
            if not num:
                for p in paras:
                    txt = wi_join(p['t'])
                    if p['k'] in ('note', 'xref') and txt:
                        extra.append(('Cross-reference' if p['k'] == 'xref' else 'Note', re.sub(r'^(?:NOTE|Cross-reference):\s*', '', txt)))
                continue
            byn.setdefault(num, paras)
        tk = 'wi' + c
        secs = []
        for ent in ents:
            if ent[0] not in byn:
                missing += 1
                continue
            sec = wi_section(ent, byn[ent[0]], extra if not secs else [])
            secs.append((ent, sec))
            have[ent[0]] = tk
        if secs:
            parsed.append((c, tk, name, subs, secs))
    titles, total = [], 0
    for c, tk, name, subs, secs in parsed:
        sections, root, nodes = [], [], {}
        for ent, sec in secs:
            for b in sec.get('b', []):
                b[2] = wi_link(b[2], have)
            for n in sec.get('notes', []):
                n[2] = wi_link(n[2], have)
            sections.append((ent[0], sec))
            leaf = [ent[0], sec['h'], sec.get('st', ''), 0]
            si = ent[2]
            if si < 0 or si >= len(subs):
                root.append(leaf)
                continue
            if si not in nodes:
                lab, nm = subs[si]
                nodes[si] = ['subchapter', lab, or_case(nm), []]
                root.append(nodes[si])
            nodes[si][3].append(leaf)
        nsh = write_jur(tk, root, sections)
        if 'WISCONSIN STATUTES' in (name or '').upper():   # ch. 1's PDF puts the edition banner where the name goes
            name = {'1': 'Sovereignty and Jurisdiction of the State'}.get(str(c), '')
        th = or_case(name) or f'Chapter {c}'
        U.write_js(os.path.join(U.OUT, f't{tk}.js'), 'USC_T', {'t': tk, 'h': th, 'pos': True, 'tree': root}, tk)
        titles.append({'t': tk, 'num': c, 'h': th, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        total += len(sections)
    print(f'Wisconsin: {len(titles)} chapters, {total} sections ({missing} listed in contents lists but not found in the text)', flush=True)
    pre, arts = wi_const()
    sections, tree = [], []
    s = wi_const_section(pre, 'Preamble')
    sections.append(('Preamble', s))
    tree.append(['Preamble', 'Preamble', '', 0])
    for a in arts:
        kids = []
        for sc in a['secs']:
            num = f"{a['rom']}-{sc['num']}"
            if any(x[0] == num for x in sections):
                continue
            sec = wi_const_section(sc, a['rom'])
            for b in sec.get('b', []):
                b[2] = wi_link(b[2], have)
            for n in sec.get('notes', []):
                n[2] = wi_link(n[2], have)
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if kids:
            tree.append(['article', a['rom'], or_case(a['name']), kids])
    nsh = write_jur('wicons', tree, sections)
    U.write_js(os.path.join(U.OUT, 'twicons.js'), 'USC_T', {'t': 'wicons', 'h': 'Constitution of Wisconsin', 'pos': True, 'tree': tree}, 'wicons')
    titles.insert(0, {'t': 'wicons', 'num': 'Const.', 'h': 'Constitution of Wisconsin', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
    print(f'Wisconsin Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    return {'name': 'Wisconsin Statutes and Constitution', 'short': 'Wis. Stat.', 'tl': 'Chapter', 'const': 'Wis. Const.', 'through': '',
            'ex': '943.20', 'cite': 'Wis. Stat. §',
            'law': 'Wisconsin Statutes, 2023-24 edition, updated through 2025 Wis. Act 247 and all court and board orders in effect on December 4, 2026 (one PDF per chapter); the Constitution as last amended at the November 2026 election',
            'src': 'Wisconsin Statutes and Annotations, Wisconsin Legislative Reference Bureau (docs.legis.wisconsin.gov), and the Annotated Wisconsin Constitution. Statute text, history lines, cross-references, drafting notes and the Bureau’s annotations (case summaries and Attorney General opinions); text extracted from the Bureau’s chapter PDFs.',
            'home': 'https://docs.legis.wisconsin.gov/statutes/statutes', 'sec': 'https://docs.legis.wisconsin.gov/document/statutes/{k}',
            'titles': titles}, []


# ---------------------------------------------------------------- Nevada
NV_RAW = os.path.join(RAW, 'nv')
NV_NUM = r'\d{1,3}[A-Z]?\.\d{1,10}[A-Z]{0,2}'
NV_XREF = re.compile(r'\bNRS\s+(' + NV_NUM + r')((?:(?:\s*\((?:\d{1,3}[a-z]{0,2}|[a-z]{1,2}|[A-Z]{1,3})\))*(?:,\s*(?:and\s+|or\s+)?(?:NRS\s+)?|\s+(?:and|or|to)\s+(?:NRS\s+)?)' + NV_NUM + r')*)')
NV_ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX']
NV_LABS = [(1, re.compile(r'(\d{1,3}[a-z]?)\.\s+(?=\S)')), (2, re.compile(r'\(([a-z]{1,2})\)\s+(?=\S)')),
           (3, re.compile(r'\((\d{1,3})\)\s+(?=\S)')), (4, re.compile(r'\(([A-Z]{1,3})\)\s+(?=\S)'))]


def nv_inline(frag):
    frag = re.sub(r'<span[^>]*Wingdings[^>]*>.*?</span>', '', frag, flags=re.S)
    frag = re.sub(r'<a\b[^>]*name=[^>]*></a>', '', frag)
    s = or_inline(frag).replace('\u2002', ' ').replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def nv_blocks(paras):
    """[(html, glyph)] -> [[depth, anchor, html]], nesting 1. > (a) > (1) > (I)."""
    blocks, stack = [], []
    for p in paras:
        if not p:
            continue
        labs, rest = [], p
        for _ in range(3):
            hit = None
            for lvl, rx in NV_LABS:
                m = rx.match(rest)
                if m:
                    hit = (lvl, m)
                    break
            if not hit:
                break
            lvl, m = hit
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack.append((lvl, m.group(1)))
            labs.append(rest[:m.end()].strip())
            rest = rest[m.end():]
        if labs:
            head = ' '.join(f'<b class="usc-num">{l}</b>' for l in labs)
            blocks.append([len(stack), '/'.join(l for _, l in stack), (head + ' ' + rest).strip()])
        else:
            blocks.append([0, '', p])
    out = []
    for b in blocks:
        if out and re.fullmatch(r'(?:<b class="usc-num">[^<]*</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0]:
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def nv_hist(txt):
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', txt))).replace('\xa0', ' ').strip()
    t = re.sub(r'\]\s*—\s*\(', '; ', t).strip()
    t = t.strip('[]() ').rstrip('.')
    rows = []
    for it in re.split(r';\s*', t):
        it = it.strip(' []()')
        if it:
            y = re.search(r'\b(1[89]\d\d|20\d\d)\b', it)
            rows.append([it, y.group(1) if y else '', '', ''])
    return rows


def nv_link(h, have):
    def one(c):
        tk = have.get(c)
        return f'<a href="#/code/{tk}/{c}">{c}</a>' if tk else c

    def fix(m):
        rest = re.sub(NV_NUM, lambda x: one(x.group(0)), m.group(2))
        return m.group(0)[:m.start(1) - m.start(0)] + one(m.group(1)) + rest
    return NV_XREF.sub(fix, h)


def nv_chapter(path):
    """-> (chapter name, [item], notes) item = ('head', level, name) | ('sec', num, section dict)."""
    s = open(path, encoding='cp1252', errors='replace').read()
    s = s[s.find('<body'):]
    cname = ''
    mc = re.search(r'<p class="Chapter"[^>]*>(.*?)</p>', s, re.S)
    if mc:
        cname = re.sub(r'^CHAPTER\s+\S+\s*[-–—]\s*', '', nv_inline(mc.group(1)))
    items, cur, notes, pastoc = [], None, [], False

    def finish():
        nonlocal cur
        if cur is None:
            return
        num, h, st, paras, hist = cur
        sec = {'h': h, 'n': f'§ {num}.'}
        b = nv_blocks(paras)
        if b:
            sec['b'] = b
        if st:
            sec['st'] = 'repealed'
        if hist:
            sec['hist'] = hist
            sec['src'] = '; '.join(U.esc(x[0]) for x in hist)
        items.append(('sec', num, sec))
        cur = None
    for m in re.finditer(r'<p class="?([\w-]+)"?[^>]*>(.*?)</p>', s, re.S):
        cl, inner = m.group(1), m.group(2)
        if cl == 'J-Dash':
            pastoc = True
            continue
        if cl == 'TocNote':
            notes.append(nv_inline(inner))
            continue
        if not pastoc:
            continue
        if cl in ('DocHeading', 'DocHeading2'):
            finish()
            items.append(('head', 1 if cl == 'DocHeading' else 2, nv_inline(inner)))
            continue
        if cl == 'SourceNote':
            if cur is not None:
                cur[4] += nv_hist(inner)
            continue
        if cl in ('SectBody', 'BDR') and re.search(r'class="Section"', inner):
            finish()
            num = ''.join(re.sub(r'\s+', '', html.unescape(re.sub('<[^>]+>', '', x))) for x in re.findall(r'<span\s+class="Section"[^>]*>(.*?)</span>', inner, re.S))
            ml = re.search(r'<span\s+class="Leadline"[^>]*>(.*?)</span>(?:</span>)*', inner, re.S)
            lead = nv_inline(ml.group(1)) if ml else ''
            rest = nv_inline(inner[ml.end():]) if ml else ''
            st = bool(re.match(r'\[?Repealed', rest)) or bool(re.search(r'\[Repealed', lead))
            cur = [num, lead.rstrip('.').strip(), st, [rest] if rest else [], []]
            continue
        if cur is None:
            continue
        txt = nv_inline(inner)
        if not txt or re.fullmatch(r'_+', txt):
            continue
        if cl == 'RuleHead2':
            cur[3].append(f'<span class="usc-sh">{txt}</span>')
        else:
            cur[3].append(txt)
    finish()
    return cname, items, notes


def nv_const():
    s = open(os.path.join(NV_RAW, 'NvConst.html'), encoding='cp1252', errors='replace').read()
    arts, cur, sec, pre = [], None, None, None
    started = False
    for m in re.finditer(r'<p class="?([\w-]+)"?[^>]*>(.*?)</p>', s, re.S):
        cl, inner = m.group(1), m.group(2)
        txt = nv_inline(inner)
        if cl == 'DocHeading':
            ma = re.search(r'name=Art(\d+)>', inner)
            if txt.upper().startswith('PREAMBLE'):
                pre = {'num': 'Preamble', 'head': 'Preamble', 'paras': [], 'hist': [], 'st': ''}
                sec, cur, started = pre, None, True
            elif ma:
                n = int(ma.group(1))
                nm = re.sub(r'^ARTICLE\.?\s*\S+\s*-\s*', '', txt).strip('[] ') if n != 18 else 'Right of Suffrage'
                cur = {'rom': NV_ROM[n], 'name': nm, 'secs': []}
                arts.append(cur)
                sec = None
            else:
                sec = None
                cur = None if started and cur is not None and False else cur
                if arts and not ma and txt.upper().startswith(('[CONGRESSIONAL', '[ELECTION', 'ORDINANCE')):
                    cur = None
            continue
        if not started or not txt:
            continue
        if cl == 'ConstSourceNote':
            if sec is not None:
                sec['hist'] += nv_chist(txt)
            continue
        if cl != 'SectBody' and cl != 'ConstConLeadline':
            continue
        ma = re.search(r'<a name=Art(\d+)Sec(\w+)></a>', inner)
        if ma and cur is not None:
            lead = re.search(r'<span\s+class="Leadline"[^>]*>(.*?)</span>', inner, re.S)
            head = nv_inline(lead.group(1)).rstrip('.') if lead else ''
            rest = nv_inline(inner[lead.end():]) if lead else re.sub(r'^(?:Sec(?:tion)?[.:]?)\s*\S+\.\s*', '', txt)
            sec = {'num': ma.group(2).lower(), 'head': head, 'paras': [rest] if rest else [], 'hist': [], 'st': 'repealed' if re.search(r'\[Repealed', txt) and len(rest) < 80 else ''}
            cur['secs'].append(sec)
            continue
        if sec is not None:
            sec['paras'].append(txt)
    return pre, arts


def nv_chist(txt):
    t = re.sub(r'\s+', ' ', txt).strip()
    first = re.match(r'\[?([^.\]]*(?:\.[^.\]]*)?)', t)
    rows = []
    lead = re.match(r'\[([^\]]*?)\.\s', t)
    ys = re.findall(r'\b(1[89]\d\d|20\d\d)\b', (lead.group(1) if lead else t)[:120])
    rows.append([t.strip('[] ').split(']')[0][:600], ys[-1] if ys else '', '', ''])
    return rows


def nv_const_section(s, rom):
    out = {'h': s['head'], 'n': 'Preamble.' if rom == 'Preamble' else f"Art. {rom}, § {s['num'].upper()}."}
    b = nv_blocks(s['paras'])
    if b:
        out['b'] = b
    if s['st']:
        out['st'] = 'repealed'
    if s['hist']:
        out['hist'] = s['hist']
        out['src'] = '; '.join(U.esc(x[0]) for x in s['hist'])
    return out


def build_nv():
    cdir = os.path.join(NV_RAW, 'chapters')
    if not os.path.isdir(cdir) or not os.path.exists(os.path.join(NV_RAW, 'DONE')):
        sys.exit('Nevada files missing: data/raw/statecodes/nv (fetch_nevada_code.py)')
    idx = open(os.path.join(NV_RAW, 'nrs_index.html'), encoding='utf-8', errors='replace').read()
    ch2t, tname, order, cur_t = {}, {}, [], None
    for m in re.finditer(r'<h3 class="card-title h5">(.*?)</h3>|<li class="list-group-item"><a href="NRS-(\w+)\.html">', idx, re.S):
        if m.group(1) is not None:
            h = nv_inline(m.group(1))
            mt = re.match(r'TITLE\s+(\d+)\s*[—–-]\s*(.*)$', h)
            cur_t = mt.group(1) if mt else '0'
            tname[cur_t] = or_case(mt.group(2)) if mt else 'Preliminary Chapter'
            order.append(cur_t)
        else:
            ch2t[m.group(2).lstrip('0').upper() or '0'] = cur_t
    files = sorted((f[4:-5] for f in os.listdir(cdir) if f.startswith('NRS-')), key=lambda c: (int(re.match(r'\d+', c).group()), c))
    last = '0'
    for c in files:
        k = c.lstrip('0').upper() or '0'
        if k not in ch2t:
            ch2t[k] = last
        last = ch2t[k]
    ch2t['0'] = '0'
    tname.setdefault('0', 'Preliminary Chapter')
    with open(os.path.join(RAW, 'nv-chapters.json'), 'w', encoding='utf-8') as f:
        json.dump(ch2t, f)
    parsed, have, dups = {}, {}, 0
    for c in files:
        k = c.lstrip('0').upper() or '0'
        tk = 'nv' + ch2t[k]
        cname, items, notes = nv_chapter(os.path.join(cdir, f'NRS-{c}.html'))
        seen, secs = {}, []
        for it in items:
            if it[0] == 'head':
                secs.append(it)
                continue
            _, num, sec = it
            if num in seen:
                dups += 1
                old = secs[seen[num]][2]
                old.setdefault('notes', []).append(['Other version', 'Other version', ''.join(f'<p>{x[2]}</p>' for x in sec.get('b', [])) or f'<p>{U.esc(sec["h"])}</p>'])
                if old.get('st') and not sec.get('st'):
                    old.pop('st')
                    old['h'] = sec['h']
                    old['b'] = sec.get('b', [])
                continue
            seen[num] = len(secs)
            secs.append(it)
            have[num] = tk
        if notes and seen:
            fs = next(x for x in secs if x[0] == 'sec')[2]
            fs.setdefault('notes', []).append(['Note', 'Note', ''.join(f'<p>{U.esc(n)}</p>' for n in notes)])
        if seen:
            parsed.setdefault(ch2t[k], []).append((k, cname, secs))
    titles, total = [], 0
    for tnum in sorted(parsed, key=int):
        tk = 'nv' + tnum
        sections, tree = [], []
        for k, cname, secs in parsed[tnum]:
            kids, stack = [], []
            for it in secs:
                if it[0] == 'head':
                    _, lvl, nm = it
                    while stack and stack[-1][0] >= lvl:
                        stack.pop()
                    node = ['part' if lvl == 1 else 'subpart', '', or_case(nm.rstrip('.')), []]
                    (stack[-1][1][3] if stack else kids).append(node)
                    stack.append((lvl, node))
                    continue
                _, num, sec = it
                for b in sec.get('b', []):
                    b[2] = nv_link(b[2], have)
                for n in sec.get('notes', []):
                    n[2] = nv_link(n[2], have)
                sections.append((num, sec))
                (stack[-1][1][3] if stack else kids).append([num, sec['h'], sec.get('st', ''), 0])

            def prune(ks):
                o = []
                for x in ks:
                    if isinstance(x[3], list):
                        x[3] = prune(x[3])
                        if not x[3]:
                            continue
                    o.append(x)
                return o
            kids = prune(kids)
            tree.append(['chapter', k, or_case(cname) if not re.search('[a-z]', cname) else cname, kids])
        nsh = write_jur(tk, tree, sections)
        U.write_js(os.path.join(U.OUT, f't{tk}.js'), 'USC_T', {'t': tk, 'h': tname[tnum], 'pos': True, 'tree': tree}, tk)
        titles.append({'t': tk, 'num': tnum, 'h': tname[tnum], 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        total += len(sections)
    print(f'Nevada: {len(titles)} titles, {total} sections ({dups} second versions folded into notes)', flush=True)
    pre, arts = nv_const()
    sections, tree = [], []
    if pre:
        sections.append(('Preamble', nv_const_section(pre, 'Preamble')))
        tree.append(['Preamble', 'Preamble', '', 0])
    for a in arts:
        kids = []
        for sc in a['secs']:
            num = f"{a['rom']}-{sc['num']}"
            if any(x[0] == num for x in sections):
                continue
            sec = nv_const_section(sc, a['rom'])
            for b in sec.get('b', []):
                b[2] = nv_link(b[2], have)
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if kids:
            tree.append(['article', a['rom'], (or_case(a['name']) if not re.search('[a-z]', a['name']) else a['name']).rstrip('.'), kids])
    nsh = write_jur('nvcons', tree, sections)
    U.write_js(os.path.join(U.OUT, 'tnvcons.js'), 'USC_T', {'t': 'nvcons', 'h': 'Constitution of Nevada', 'pos': True, 'tree': tree}, 'nvcons')
    titles.insert(0, {'t': 'nvcons', 'num': 'Const.', 'h': 'Constitution of Nevada', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
    print(f'Nevada Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    return {'name': 'Nevada Revised Statutes and Constitution', 'short': 'Nev. Rev. Stat.', 'const': 'Nev. Const.', 'through': '',
            'ex': '200.010', 'cite': 'Nev. Rev. Stat. §',
            'law': 'Nevada Revised Statutes, one HTML file per chapter (revision of September 9, 2026, 2026 regular session), and the Constitution of the State of Nevada (revision of April 15, 2026)',
            'src': 'Nevada Revised Statutes, Legislative Counsel Bureau (leg.state.nv.us). Statute text, source and history notes (the Bureau claims copyright in the compilation, NRS 220.130); section links go to the chapter page.',
            'home': 'https://www.leg.state.nv.us/NRS/', 'chmap': ch2t, 'titles': titles}, []


# ---------------------------------------------------------------- shared helpers: Minnesota, Connecticut, Pennsylvania
ST_MONTHS = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}
ST_LAB = re.compile(r'\(([a-z]{1,2}|[ivx]{3,5}|\d{1,3}[a-z]?|[A-Z]{1,2})\)\s*')
ST_ROMAN = set('ii iii iv vi vii viii ix xi xii xiii xiv xv xvi xvii xviii xix xx'.split())
ST_ORD_MN = {'l': 1, 'n': 2, 'r': 3, 'u': 4}      # (a) (1) (i) (A): Minnesota and Pennsylvania
ST_ORD_CT = {'l': 1, 'n': 2, 'u': 3, 'r': 4}      # (a) (1) (A) (i): Connecticut


def st_date(s):
    """'Mar. 26, 1974' or 'November 8, 1988' in s -> '1974-03-26'; '' when there is none."""
    m = re.search(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2}),?\s+((?:18|19|20)\d\d)\b', s)
    return f'{m.group(3)}-{ST_MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}' if m else ''


def st_level(lab, stack, order):
    """Level of the label (a), (1), (i), (A) given the labels already open (stack of (level, label))."""
    if lab[0].isdigit():
        return order['n']
    if lab.isupper():
        return order['u']
    if lab in ST_ROMAN or re.fullmatch(r'[ivx]{3,5}', lab):
        return order['r']
    if lab in ('i', 'v', 'x'):
        last = next((l for lv, l in reversed(stack) if lv == order['l']), None)
        if last and len(last) == 1 and ord(last) + 1 == ord(lab):
            return order['l']               # (h) (i), (u) (v), (w) (x): letters
        if any(lv == order['n'] for lv, _ in stack):
            return order['r']
    return order['l']


def st_blocks(paras, pre, order):
    """Paragraph html -> [[depth, anchor, html]], nesting from leading labels (a) (1) (i) (A). pre = anchor prefix."""
    blocks, stack = [], []
    for p in paras:
        p = p.strip()
        if not p:
            continue
        if p.startswith('<table'):
            blocks.append([len(stack), '', p])
            continue
        labs, rest = [], p
        for _ in range(3):
            m = ST_LAB.match(rest)
            if not m:
                break
            lvl = st_level(m.group(1), stack, order)
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack.append((lvl, m.group(1)))
            labs.append(m.group(0).strip())
            rest = rest[m.end():]
        path = '/'.join(([pre] if pre else []) + [l for _, l in stack])
        if labs:
            head = ' '.join(f'<b class="usc-num">{l}</b>' for l in labs)
            blocks.append([len(stack), path, (head + ' ' + rest).strip()])
        else:
            blocks.append([len(stack), '', p])
    out = []
    for b in blocks:     # a label with no text of its own and a deeper first child: one line "(1) (i) ..."
        if out and re.fullmatch(r'(?:<b class="usc-num">[^<]*</b> ?)+', out[-1][2].strip()) and b[0] > out[-1][0]:
            b = [b[0], b[1], out[-1][2].strip() + ' ' + b[2]]
            out.pop()
        out.append(b)
    return out


def st_table(t, inline):
    rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', t, re.S | re.I)
    cells = [[inline(c) for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', r, re.S | re.I)] for r in rows]
    if not any(any(c for c in r) for r in cells):
        return ''
    return '<table class="usc-table">' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in cells) + '</table>'


def st_plain(frag):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', frag)).replace('\xa0', ' ')).strip()


def st_inline(frag, links=None):
    """Source HTML fragment -> safe inline HTML: italics, superscripts and subscripts kept; <a> kept only when links(href) returns a
    placeholder key (written as <a data-k="key">, resolved later by st_resolve)."""
    out, opened = [], []
    for tok in re.split(r'(<[^>]+>)', frag):
        if not tok:
            continue
        if tok[0] == '<':
            m = re.match(r'<(/?)([a-zA-Z0-9]+)\b([^>]*)>', tok)
            if not m:
                continue
            close, tag, attrs = m.group(1), m.group(2).lower(), m.group(3)
            if tag == 'a':
                if close:
                    if opened and opened.pop():
                        out.append('</a>')
                else:
                    h = re.search(r'href\s*=\s*"([^"]*)"', attrs)
                    k = links(html.unescape(h.group(1))) if (h and links) else None
                    opened.append(bool(k))
                    if k:
                        out.append(f'<a data-k="{U.esc(k)}">')
            elif tag in ('i', 'em'):
                out.append('</i>' if close else '<i>')
            elif tag in ('sup', 'sub'):
                out.append(f'<{close}{tag}>')
            elif tag == 'br':
                out.append('<br>')
        else:
            out.append(U.esc(html.unescape(tok).replace('\xa0', ' ')))
    s = re.sub(r'\s+', ' ', ''.join(out)).strip()
    return re.sub(r'<(i|sup|sub)>\s*</\1>', '', s)


def st_resolve(h, have, fmt):
    """Replace <a data-k="key"> placeholders: a link to the section when `have` knows the key (fmt(key, title key) -> href), else plain text."""
    def one(m):
        k = html.unescape(m.group(1))
        tk = have.get(k)
        tx = m.group(2)
        if not tk:
            return tx
        tail = re.search(r'[,;.:\s]+$', tx)
        tail = tail.group(0) if tail else ''
        return f'<a href="{fmt(k, tk)}">{tx[:len(tx) - len(tail)]}</a>{tail}'
    return re.sub(r'<a data-k="([^"]*)">(.*?)</a>', one, h)


# ---------------------------------------------------------------- Minnesota
MN_RAW = os.path.join(RAW, 'mn')
MN_MARK = re.compile(r'<div class="(section|sr|sr_by_subd|history)" id="([^"]*)"[^>]*>|<h1 class="fgh">(.*?)</h1>', re.S)
MN_DIV = re.compile(r'<div\b|</div>')
MN_UNIT = re.compile(r'<table\b.*?</table>|<p\b([^>]*)>(.*?)</p>', re.S)


def mn_href(h):
    m = re.match(r'/statutes/cite/([^"#?]+)', h)
    return m.group(1) if m else None


def mn_in(frag):
    return st_inline(frag, mn_href)


def mn_div_end(s, start):
    depth = 0
    for m in MN_DIV.finditer(s, start):
        if m.group(0) == '</div>':
            depth -= 1
            if depth == 0:
                return m.end()
        else:
            depth += 1
    return len(s)


def mn_units(chunk):
    """-> [paragraph html or table html] (the see-note stub and empty paragraphs dropped)."""
    out = []
    for m in MN_UNIT.finditer(chunk):
        if m.group(0).startswith('<table'):
            t = st_table(m.group(0), mn_in)
            if t:
                out.append(t)
            continue
        if 'see_note' in (m.group(1) or ''):
            continue
        h = mn_in(m.group(2))
        if h and not re.fullmatch(r'_+', h):
            out.append(h)
    return out


def mn_hist(frag):
    """History paragraph html -> [[text, year, '', url]] (one row per law)."""
    rows = []
    for it in re.split(r';\s*', re.sub(r'\s+', ' ', frag)):
        t = st_plain(it).strip(' .')
        if not t or t.lower().startswith('history'):
            continue
        y = re.search(r'(?<!\d)((?:18|19|20)\d\d)(?!\d)', t)
        u = re.search(r'href="(/laws/[^"]+)"', it)
        rows.append([t, y.group(1) if y else '', '', 'https://www.revisor.mn.gov' + html.unescape(u.group(1)) if u else ''])
    return rows


def mn_status(txt):
    t = txt.lower()
    if 'renumbered' in t:
        return 'renumbered'
    if 'expired' in t:
        return 'expired'
    return 'repealed'


def mn_section(seg):
    """Section div -> (number, section dict)."""
    mh = re.search(r'<h1 class="shn">(.*?)</h1>', seg, re.S)
    t = st_plain(mh.group(1))
    m = re.match(r'(\S+)\s*(.*)$', t)
    num, head = m.group(1), m.group(2).rstrip('.').strip()
    body = seg[mh.end():]
    pos, intro, subds = 0, [], []
    for m in re.finditer(r'<div class="subd"[^>]*>(.*?)</div>', body, re.S):
        if not subds:
            intro = mn_units(body[:m.start()])
        ms = re.search(r'<h2 class="subd_no">(.*?)</h2>', m.group(1), re.S)
        mhn = re.search(r'<span class="headnote">(.*?)</span>', ms.group(1), re.S) if ms else None
        lab = st_plain(re.sub(r'<span class="headnote">.*?</span>', '', ms.group(1), flags=re.S)) if ms else ''
        no = re.sub(r'^(?:Subdivision|Subd\.?)\s*', '', lab).strip(' .')
        rest = m.group(1)[ms.end():] if ms else m.group(1)
        subds.append((no, mn_in(mhn.group(1)) if mhn else '', mn_units(rest)))
        pos = m.end()
    if not subds:
        intro = mn_units(body)
    blocks = st_blocks(intro, '', ST_ORD_MN)
    for no, hn, paras in subds:
        pre = 's' + no.lower()
        label = f'<b class="usc-num">Subd. {no}.</b>' + (f' <span class="usc-sh">{hn}</span>' if hn else '')
        sb = st_blocks(paras, pre, ST_ORD_MN)
        if sb and sb[0][0] == 0 and not sb[0][2].startswith('<b class="usc-num">') and not sb[0][2].startswith('<table'):
            sb[0] = [0, pre, label + ' ' + sb[0][2]]
        else:
            sb.insert(0, [0, pre, label])
        blocks += sb
    sec = {'h': or_case(head), 'n': f'§ {num}.'}
    if blocks:
        sec['b'] = blocks
    return num, sec


def mn_stub(num, txt):
    t = re.sub(r'\s+', ' ', txt).strip()
    return {'h': t, 'n': f'§ {num}.', 'st': mn_status(t)}


def mn_chapter(path):
    """-> (chapter name, [('head', name) | ('sec', num, section dict)])."""
    s = open(path, encoding='utf-8', errors='replace').read()
    mc = re.search(r'<h2 class="chapter_title">(.*?)</h2>', s, re.S)
    cname = re.sub(r'^CHAPTER\s+\S+?\.\s*', '', st_plain(mc.group(1))) if mc else ''
    items, cur, pos = [], None, 0
    while True:
        m = MN_MARK.search(s, pos)
        if not m:
            break
        if m.group(3) is not None:
            items.append(('head', or_case(st_plain(m.group(3)))))
            pos = m.end()
            continue
        end = mn_div_end(s, m.start())
        seg = s[m.end():end]
        pos = end
        kind = m.group(1)
        if kind == 'section':
            num, sec = mn_section(seg)
            cur = sec
            items.append(('sec', num, sec))
        elif kind == 'sr':
            mm = re.match(r'\s*<b>(.*?)</b>(.*)$', seg, re.S)
            num = st_plain(mm.group(1))
            cur = mn_stub(num, st_plain(mm.group(2)).rsplit('</div>', 1)[0])
            items.append(('sec', num, cur))
        elif kind == 'sr_by_subd':
            num = st_plain(re.search(r'<h1>(.*?)</h1>', seg, re.S).group(1))
            lines = []
            for sm in re.finditer(r'<div class="subd"[^>]*>(.*?)</div>', seg, re.S):
                ms = re.search(r'<h2 class="subd_no">(.*?)</h2>', sm.group(1), re.S)
                lab = st_plain(ms.group(1)) if ms else ''
                lab = re.sub(r'^Subdivision\s*', 'Subd. ', lab)
                lines.append(f'<b class="usc-num">{U.esc(lab)}</b> ' + ' '.join(mn_units(sm.group(1)[ms.end():] if ms else sm.group(1))))
            cur = {'h': 'Subdivisions repealed, renumbered or no longer in effect', 'n': f'§ {num}.', 'st': mn_status(' '.join(lines)),
                   'b': [[0, '', l] for l in lines]}
            items.append(('sec', num, cur))
        elif kind == 'history' and cur is not None:
            mp = re.search(r'<p class="first">(.*?)</p>', seg, re.S)
            if mp:
                rows = mn_hist(mp.group(1))
                if rows:
                    cur['hist'] = rows
                    cur['src'] = '; '.join(U.esc(x[0]) for x in rows)
    return cname, items


def mn_const():
    """-> [{'rom','name','secs':[{'num','head','paras','hist'}]}] plus the preamble paragraphs."""
    s = open(os.path.join(MN_RAW, 'constitution.html'), encoding='utf-8', errors='replace').read()
    pre = ''
    mp = re.search(r'<h2>Preamble</h2>\s*<p class="in">(.*?)</p>', s, re.S)
    if mp:
        pre = mn_in(mp.group(1))
    arts = []
    for ma in re.finditer(r'<div class="article" id="article_(\d+)">', s):
        end = mn_div_end(s, ma.start())
        seg = s[ma.end():end]
        n = int(ma.group(1))
        mh = re.search(r'<h2 class="header">(.*?)</h2>', seg, re.S)
        art = {'rom': NV_ROM[n], 'name': or_case(st_plain(mh.group(1))) if mh else '', 'secs': []}
        for ms in re.finditer(r'<div class="section" id="section_(\d+)_(\w+)">', seg):
            e2 = mn_div_end(seg, ms.start())
            sg = seg[ms.end():e2]
            mn = re.search(r'<h3 class="section_no">(.*?)</h3>', sg, re.S)
            mhn = re.search(r'<span class="headnote">(.*?)</span>', mn.group(1), re.S) if mn else None
            head = st_plain(mhn.group(1)).rstrip('.') if mhn else ''
            body = sg[mn.end():] if mn else sg
            hist = []
            for mnote in re.finditer(r'<div class="note">(.*?)</div>', body, re.S):
                t = st_plain(mnote.group(1)).strip('[] ')
                if t:
                    y = re.search(r'(?<!\d)((?:18|19|20)\d\d)(?!\d)', t)
                    hist.append([t, st_date(t) or (y.group(1) if y else ''), '', ''])
            body = re.sub(r'<div class="note">.*?</div>', '', body, flags=re.S)
            art['secs'].append({'num': ms.group(2).lower(), 'head': head, 'paras': mn_units(body), 'hist': hist})
        arts.append(art)
    return pre, arts


def mn_const_section(sc, rom):
    out = {'h': sc['head'], 'n': f"Art. {rom}, § {sc['num']}."}
    txt = ' '.join(sc['paras'])
    if re.match(r'^\[?(?:Repealed|Obsolete)', txt) and len(txt) < 200:
        out['st'] = 'repealed'
    b = st_blocks(sc['paras'], '', ST_ORD_MN)
    if b:
        out['b'] = b
    if sc['hist']:
        out['hist'] = sc['hist']
        out['src'] = '; '.join(U.esc(x[0]) for x in sc['hist'])
    return out


def build_mn():
    if not os.path.exists(os.path.join(MN_RAW, 'DONE')):
        sys.exit('Minnesota files missing: data/raw/statecodes/mn (fetch_minnesota_code.py)')
    chapters = json.load(open(os.path.join(MN_RAW, 'chapters.json')))
    idx = open(os.path.join(MN_RAW, 'statutes_index.html'), encoding='utf-8', errors='replace').read()
    urls = sorted(set(re.findall(r'href="(https://www\.revisor\.mn\.gov/statutes/part/[^"]+)"', idx)))
    fileno = {u: n for n, u in enumerate(urls, 1)}
    rows = re.findall(r'<a href="(https://www\.revisor\.mn\.gov/statutes/part/[^"]+)">\s*([^<]+?)\s*</a>\s*</td>\s*<td>([^<]*)</td>', idx)
    corder = {c: i for i, c in enumerate(chapters)}
    ch2t, tinfo, order = {}, {}, []
    for u, rng, name in rows:
        d = open(os.path.join(MN_RAW, 'parts', '%03d.html' % fileno[u]), encoding='utf-8', errors='replace').read()
        chs = sorted({c for c in re.findall(r'/statutes/cite/([0-9]+[A-Z]?)"', d) if c in corder} - set(ch2t), key=corder.get)
        if not chs:
            continue
        tk = 'mn' + chs[0].lower()
        for c in chs:
            ch2t[c] = tk
        tinfo[tk] = {'num': re.sub(r'\s*-\s*', '–', rng.strip()), 'h': or_case(html.unescape(name.strip()))}
        order.append(tk)
    left = [c for c in chapters if c not in ch2t]
    if left:
        print('Minnesota: chapters in no part:', left, flush=True)
    with open(os.path.join(RAW, 'mn-chapters.json'), 'w', encoding='utf-8') as f:
        json.dump(ch2t, f)
    parsed, have, dups = {}, {}, 0
    for c in chapters:
        if c not in ch2t:
            continue
        cname, items = mn_chapter(os.path.join(MN_RAW, 'chapters', c + '.html'))
        seen, secs = {}, []
        for it in items:
            if it[0] == 'head':
                secs.append(it)
                continue
            _, num, sec = it
            if num in seen:
                dups += 1
                old = secs[seen[num]][2]
                if old.get('st') and not sec.get('st'):      # a repealed stub and a live section of the same number: keep the live one
                    secs[seen[num]] = it
                continue
            seen[num] = len(secs)
            secs.append(it)
            have[num] = ch2t[c]
        if seen:
            parsed.setdefault(ch2t[c], []).append((c, cname, secs))
    fmt = lambda k, tk: f'#/code/{tk}/{k}'
    titles, total = [], 0
    for tk in order:
        if tk not in parsed:
            continue
        sections, tree = [], []
        for c, cname, secs in parsed[tk]:
            kids, cur = [], None
            for it in secs:
                if it[0] == 'head':
                    cur = ['part', '', it[1], []]
                    kids.append(cur)
                    continue
                _, num, sec = it
                for b in sec.get('b', []):
                    b[2] = st_resolve(b[2], have, fmt)
                sections.append((num, sec))
                (cur[3] if cur else kids).append([num, sec['h'], sec.get('st', ''), 0])
            kids = [k for k in kids if not isinstance(k[3], list) or k[3]]
            tree.append(['chapter', c, or_case(cname), kids])
        write_jur(tk, tree, sections)
        U.write_js(os.path.join(U.OUT, f't{tk}.js'), 'USC_T', {'t': tk, 'h': tinfo[tk]['h'], 'pos': True, 'tree': tree}, tk)
        titles.append({'t': tk, 'num': tinfo[tk]['num'], 'h': tinfo[tk]['h'], 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
        total += len(sections)
    print(f'Minnesota: {len(titles)} parts, {total} sections ({dups} duplicate numbers folded)', flush=True)
    pre, arts = mn_const()
    sections, tree = [], []
    if pre:
        sections.append(('Preamble', {'h': 'Preamble', 'n': 'Preamble.', 'b': [[0, '', pre]]}))
        tree.append(['Preamble', 'Preamble', '', 0])
    for a in arts:
        kids = []
        for sc in a['secs']:
            num = f"{a['rom']}-{sc['num']}"
            sec = mn_const_section(sc, a['rom'])
            for b in sec.get('b', []):
                b[2] = st_resolve(b[2], have, fmt)
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if kids:
            tree.append(['article', a['rom'], a['name'].rstrip('.'), kids])
    nsh = write_jur('mncons', tree, sections)
    U.write_js(os.path.join(U.OUT, 'tmncons.js'), 'USC_T', {'t': 'mncons', 'h': 'Constitution of Minnesota', 'pos': True, 'tree': tree}, 'mncons')
    titles.insert(0, {'t': 'mncons', 'num': 'Const.', 'h': 'Constitution of Minnesota', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st'))})
    print(f'Minnesota Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    return {'name': 'Minnesota Statutes and Constitution', 'short': 'Minn. Stat.', 'tl': 'Chapters', 'const': 'Minn. Const.', 'through': '',
            'ex': '609.185', 'cite': 'Minn. Stat. §',
            'law': 'Minnesota Statutes, 2026 edition, one HTML page per chapter, and the Minnesota Constitution (generally revised November 5, 1974); downloaded December 12, 2026',
            'src': 'Minnesota Statutes and the Minnesota Constitution, Office of the Revisor of Statutes (revisor.mn.gov). Statute text and history lines, with repealed and renumbered sections shown as the Revisor prints them.',
            'home': 'https://www.revisor.mn.gov/statutes/', 'sec': 'https://www.revisor.mn.gov/statutes/cite/{k}', 'chmap': ch2t, 'titles': titles}, []


# ---------------------------------------------------------------- Connecticut
CT_RAW = os.path.join(RAW, 'ct')
CT_TOK = re.compile(r'<h3 class="part-no">(.*?)</h3>|<h3 class="part-name">(.*?)</h3>|<h4 class="subpart-no">(.*?)</h4>|<h4 class="subpart-name">(.*?)</h4>|<table class="nav_tbl">.*?</table>|<p\b([^>]*)>(.*?)</p>', re.S)
CT_NUM = r'\d+[a-z]*-\d+[a-z]*'
CT_MULTI = re.compile(r'^Secs\.\s+((?:' + CT_NUM + r'(?:\s*\(Formerly Secs?\. [^)]*\))?(?:\s*,\s*|\s+and\s+|\s+to\s+|\s*,\s*and\s+)?)+)\.(?:\s+(.*))?$')
CT_SKIP = ('annotation', 'front-note')


def ct_nm(x):
    return re.sub(r'\s+', ' ', st_plain(re.sub(r'<br\s*/?>', ' ', x))).strip()


def ct_href(h):
    m = re.search(r'#secs?_(\d+[a-z]*-\d+[a-z]*)', h)
    return m.group(1).lower() if m else None


def ct_in(frag):
    return st_inline(frag, ct_href)


def ct_hist(text):
    """'(1969, P.A. 828, S. 24; P.A. 75-380, S. 15; 75-577, S. 8, 126.)' -> [[text, year, '', '']]."""
    t = st_plain(text).strip()
    if t.startswith('(') and t.endswith(')'):
        t = t[1:-1]
    rows = []
    for it in re.split(r';\s*', t.rstrip('. ')):
        it = it.strip()
        if not it:
            continue
        y = re.search(r'(?<!\d)((?:18|19|20)\d\d)(?![\d-])', it)
        if y:
            yr = y.group(1)
        else:
            m = re.search(r'(?<![\d-])(\d\d)-\d+', it)
            yr = (('19' if int(m.group(1)) >= 69 else '20') + m.group(1)) if m else ''
        rows.append([it, yr, '', ''])
    return rows


def ct_link(h, have):
    """'Sec. 53a-54b re ...' in notes -> links to the sections the code holds."""
    def run(m):
        return m.group(1) + re.sub(CT_NUM, lambda x: (f'<a href="#/code/{have[x.group(0).lower()]}/{x.group(0).lower()}">{x.group(0)}</a>' if x.group(0).lower() in have else x.group(0)), m.group(2))
    return re.sub(r'\b(Secs?\.\s+)((?:' + CT_NUM + r'(?:\([^)]*\))*(?:\s*,\s*(?:and\s+)?|\s+(?:and|to|or)\s+)?)+)', run, h)


def ct_status(txt):
    t = txt.lower()
    if 'repealed' in t:
        return 'repealed'
    if 'reserved' in t:
        return 'reserved'
    if 'transferred' in t or 'redesignated' in t or 'renumbered' in t:
        return 'renumbered'
    return ''


def ct_chapter(path):
    """-> (chapter number, chapter name, [item]) item = ('head', level, kind, label, name) | ('sec', num, section dict)."""
    s = open(path, encoding='cp1252', errors='replace').read()
    s = s[s.find('<body'):]
    mn = re.search(r'<h2 class="chap-no">(.*?)</h2>', s, re.S)
    cno = re.sub(r'^CHAPTER\s+', '', st_plain(mn.group(1)), flags=re.I).strip('* ').lower() if mn else ''
    items, cur, pend = [], None, None
    skipped = 0

    def finish():
        nonlocal cur
        if cur is None:
            return
        keys, head, paras, src, hist_n, xref, whole = cur
        multi = len(keys) > 1 or whole
        txt = ' '.join(st_plain(p) for p in paras)
        st = ct_status(txt) if (multi or not paras or re.fullmatch(r'(?:Repealed|Reserved|Transferred)\.?.*', head)) else ''
        sec = {'h': head or ('Repealed' if st == 'repealed' else ''), 'n': (f'§§ {whole}.' if multi else f'§ {keys[0]}.')}
        b = st_blocks(paras, '', ST_ORD_CT)
        if b:
            sec['b'] = b
        if st:
            sec['st'] = st
        if src:
            rows = ct_hist(src)
            if rows:
                sec['hist'] = rows
                sec['src'] = '; '.join(U.esc(x[0]) for x in rows)
        notes = []
        if hist_n:
            notes.append(['History', 'Amendment history (Legislative Commissioners’ Office)', ''.join(f'<p>{x}</p>' for x in hist_n)])
        if xref:
            notes.append(['Cross references', 'Cross references', ''.join(f'<p>{x}</p>' for x in xref)])
        if notes:
            sec['notes'] = notes
        for k in keys:
            items.append(('sec', k, sec if k == keys[0] else dict(sec)))
        cur = None

    for m in CT_TOK.finditer(s):
        if m.group(1) is not None:
            finish()
            pend = ['part', re.sub(r'^PART\s+', '', st_plain(m.group(1)).strip('* '), flags=re.I)]
            continue
        if m.group(2) is not None:
            if pend and pend[0] == 'part':
                items.append(('head', 1, 'part', pend[1], or_case(ct_nm(m.group(2)))))
            pend = None
            continue
        if m.group(3) is not None:
            finish()
            pend = ['subpart', re.sub(r'^SUBPART\s+', '', st_plain(m.group(3)).strip('* '), flags=re.I)]
            continue
        if m.group(4) is not None:
            if pend and pend[0] == 'subpart':
                items.append(('head', 2, 'subpart', pend[1], or_case(ct_nm(m.group(4)))))
            pend = None
            continue
        if m.group(6) is None:
            continue
        cl = (re.search(r'class="([^"]+)"', m.group(5) or '') or [None, ''])[1]
        inner = m.group(6)
        if cl == 'toc_catchln':
            continue
        ms = re.match(r'\s*<span class="catchln" id="([^"]+)">(.*?)</span>(.*)$', inner, re.S)
        if ms:
            finish()
            t = st_plain(ms.group(2))
            if ms.group(1).startswith('secs_'):
                mm = CT_MULTI.match(t)
                if mm:
                    whole = mm.group(1).strip()
                    keys = [k.lower() for k in re.findall(CT_NUM, re.sub(r'\(Formerly[^)]*\)', '', whole))]
                    keys = keys[:1] + keys[-1:] if ' to ' in whole and len(keys) > 2 else keys
                    keys = list(dict.fromkeys(keys))
                    head = (mm.group(2) or '').rstrip('.').strip()
                else:
                    keys, whole, head = [ms.group(1)[5:].split('_')[0].lower()], t, ''
                cur = [keys, head, [ct_in(ms.group(3))] if ct_in(ms.group(3)) else [], '', [], [], whole]
            else:
                mm = re.match(r'Sec\.\s+(\S+?)\.\s*(.*)$', t)
                if not mm:
                    cur = None
                    continue
                rest = ct_in(ms.group(3))
                cur = [[mm.group(1).lower()], mm.group(2).rstrip('.').strip(), [rest] if rest else [], '', [], [], '']
            continue
        if cur is None:
            continue
        if cl.startswith('source'):
            cur[3] += ' ' + st_plain(inner)
        elif cl.startswith('history'):
            cur[4].append(ct_in(inner))
        elif cl.startswith('cross-ref'):
            cur[5].append(ct_in(inner))
        elif cl.startswith(CT_SKIP):
            skipped += 1
        else:
            h = ct_in(inner)
            if h:
                cur[2].append(h)
    finish()
    mc = re.search(r'<h2 class="chap-name">(.*?)</h2>', s, re.S)
    return cno, ct_nm(mc.group(1)) if mc else '', items


def ct_join(lines, vocab):
    out = ''
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        if not out:
            out = ln
            continue
        m1, m2 = re.search(r'([A-Za-z]+)-$', out), re.match(r'([A-Za-z]+)', ln)
        if m1 and m2:
            a, b = m1.group(1), m2.group(1)
            hy, pl = vocab[0].get(f'{a}-{b}'.lower(), 0), vocab[1].get(f'{a}{b}'.lower(), 0)
            if a.lower() in ('twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety', 'three', 'two', 'one', 'lieutenant', 'even', 'odd') or (hy and hy >= pl):
                out += ln
            else:
                out = out[:-1] + ln
        else:
            out += ' ' + ln
    return re.sub(r'\s+', ' ', out).strip()


CT_ART = {n: i for i, n in enumerate('FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH EIGHTH NINTH TENTH ELEVENTH TWELFTH THIRTEENTH FOURTEENTH'.split(), 1)}


def ct_const():
    """Codified Constitution (PDF pages 105-129) -> (preamble text, [article dict]); sections {num, head, paras, note}."""
    import pymupdf
    d = pymupdf.open(os.path.join(CT_RAW, 'Constitution_State_CT.pdf'))
    recs = []     # (kind, x0, text, bold) kind 'b' body, 'n' historical-note line
    for pi in range(104, len(d)):
        page = d[pi]
        lines = []
        for b in page.get_text('dict')['blocks']:
            if b['type'] != 0:
                continue
            for l in b['lines']:
                sp = [s for s in l['spans'] if s['text'].strip()]
                if not sp or l['bbox'][1] < 125:
                    continue
                size = sp[0]['size']
                if size < 5 or size > 13:
                    continue
                t = ''.join(s['text'] for s in sp).replace(' ', ' ').strip()
                bold = all('Bold' in s['font'] for s in sp)
                lines.append((l['bbox'][1], 'n' if size < 9 else 'b', l['bbox'][0], t, bold))
        lines.sort(key=lambda x: x[0])
        bx = [x[2] for x in lines if x[1] == 'b' and not x[4] and len(x[3]) > 30]
        base = min(bx) if bx else 117
        for y, k, x0, t, bold in lines:
            recs.append((k, x0 - base, t, bold))
    vocab = (collections.Counter(), collections.Counter())
    for k, x, t, b in recs:
        for w in re.findall(r'[A-Za-z]+(?:-[A-Za-z]+)+', t):
            vocab[0][w.lower()] += 1
        for w in re.findall(r'[A-Za-z]+', t):
            vocab[1][w.lower()] += 1
    # group lines into paragraphs: a bold run is a heading; indented line starts a paragraph; size < 9 lines are the revisors' notes
    blocks, cur = [], None
    for k, x, t, bold in recs:
        kind = 'note' if k == 'n' else 'head' if bold else 'p'
        new = cur is None or cur[0] != kind or (kind == 'p' and x > 6) or (kind == 'note' and t.startswith('Historical Note'))
        if kind == 'p' and re.fullmatch(r'ARTICLE [A-Z]+\.?|WE DECLARE:|[A-Z][A-Z ,\-\'’]+\.', t):
            new = True
        if new:
            cur = [kind, [t]]
            blocks.append(cur)
        else:
            cur[1].append(t)
    paras = [(k, ct_join(ls, vocab)) for k, ls in blocks]
    pre, arts, art, sec = '', [], None, None
    i = 0
    state = 'pre'
    while i < len(paras):
        k, t = paras[i]
        i += 1
        if state == 'pre':
            if t == 'PREAMBLE.':
                state = 'preamble'
            continue
        m = re.fullmatch(r'ARTICLE ([A-Z]+)\.?', t)
        if k == 'p' and m and m.group(1) in CT_ART:
            art = {'rom': NV_ROM[CT_ART[m.group(1)]] if CT_ART[m.group(1)] < len(NV_ROM) else str(CT_ART[m.group(1)]), 'name': '', 'secs': [], 'lead': []}
            arts.append(art)
            sec = None
            state = 'artname'
            continue
        if state == 'preamble':
            pre = (pre + ' ' + t).strip()
            continue
        if state == 'artname' and k == 'p' and re.fullmatch(r'[A-Z][A-Z ,\-\'’]+\.', t):
            art['name'] = (art['name'] + ' ' + t.rstrip('.')).strip()
            continue
        if k == 'head':
            hd = t.strip('() ')
            if sec is not None and sec['paras'] == [] and sec.get('open'):
                sec['head'] = (sec['head'] + ' ' + hd).strip()
            else:
                sec = {'num': '', 'head': hd, 'paras': [], 'note': [], 'open': True}
                art['secs'].append(sec)
            state = 'sec'
            continue
        if k == 'note' and sec is not None:
            sec['note'].append(t)
            continue
        if state == 'artname' and art is not None and sec is None:
            art['lead'].append(t)
            continue
        if sec is not None:
            sec['open'] = False
            ms = re.match(r'Sec\. (\d+)\.\s*(.*)$', t)
            if ms and not sec['num'] and not sec['paras']:
                sec['num'] = ms.group(1)
                t = ms.group(2)
            elif ms and sec['paras'] is not None and (sec['num'] or sec['paras']):
                # a second "Sec." without its own heading: a new section
                sec = {'num': ms.group(1), 'head': '', 'paras': [], 'note': [], 'open': False}
                art['secs'].append(sec)
                t = ms.group(2)
            if t:
                sec['paras'].append(t)
    for a in arts:
        for n, sc in enumerate(a['secs'], 1):
            if not sc['num']:
                sc['num'] = '1' if len(a['secs']) == 1 else str(n)
    return pre, arts


def ct_const_section(sc, rom, lead=None):
    paras = [U.esc(p) for p in sc['paras']]
    out = {'h': sc['head'].rstrip('.'), 'n': f"Art. {rom}, § {sc['num']}."}
    b = st_blocks(paras, '', {'l': 1, 'n': 2, 'u': 3, 'r': 4})
    # "a." "b." subsections in the codified text
    b2 = []
    for x in b:
        m = re.match(r'([a-z])\.\s*(.*)$', x[2])
        if m and not x[2].startswith('<b'):
            b2.append([1, m.group(1), f'<b class="usc-num">({m.group(1)})</b> {m.group(2)}'])
        else:
            b2.append(x)
    out['b'] = b2
    if sc['note']:
        out['notes'] = [['Historical note', 'Historical note (revisors’ codification)', '<p>' + U.esc(re.sub(r'^Historical Note:\s*', '', ' '.join(sc['note']))) + '</p>']]
    return out


def build_ct():
    if not os.path.exists(os.path.join(CT_RAW, 'DONE')):
        sys.exit('Connecticut files missing: data/raw/statecodes/ct (fetch_connecticut_code.py)')
    titles_in = []
    for f in os.listdir(os.path.join(CT_RAW, 'titles')):
        m = re.match(r'title_([0-9a-z]+)\.htm$', f)
        if not m:
            continue
        d = open(os.path.join(CT_RAW, 'titles', f), encoding='cp1252', errors='replace').read()
        num = m.group(1).lstrip('0') or '0'
        md = re.search(r'<meta name="Description" content="Title [^-]*-\s*(.*?)"', d)
        name = html.unescape(md.group(1)).strip() if md else num
        chs = []
        for c in re.findall(r'href="(chap_[0-9a-z]+\.htm)"', d):
            if c not in chs:
                chs.append(c)
        titles_in.append((num, name, chs))
    titles_in.sort(key=lambda x: (int(re.match(r'\d+', x[0]).group()), x[0]))
    parsed, have, dups = {}, {}, 0
    for num, name, chs in titles_in:
        tk = 'ct' + num
        chaps = []
        for c in chs:
            path = os.path.join(CT_RAW, 'chapters', c)
            if not os.path.exists(path):
                continue
            cno, cname, items = ct_chapter(path)
            seen, out = {}, []
            for it in items:
                if it[0] == 'head':
                    out.append(it)
                    continue
                _, k, sec = it
                if k in have:
                    dups += 1
                    continue
                have[k] = 'ct' + k.split('-')[0]
                out.append(it)
            if any(x[0] == 'sec' for x in out):
                chaps.append((cno, cname or c, out))
        parsed[tk] = (num, name, chaps)
    fmt = lambda k, tk: f'#/code/{tk}/{k}'
    titles, total = [], 0
    for tk, (num, name, chaps) in parsed.items():
        sections, tree = [], []
        for cno, cname, out in chaps:
            kids, stack = [], []
            for it in out:
                if it[0] == 'head':
                    _, lvl, kind, lab, nm = it
                    while stack and stack[-1][0] >= lvl:
                        stack.pop()
                    node = [kind, lab, nm, []]
                    (stack[-1][1][3] if stack else kids).append(node)
                    stack.append((lvl, node))
                    continue
                _, k, sec = it
                for b in sec.get('b', []):
                    b[2] = st_resolve(b[2], have, fmt)
                for n in sec.get('notes', []):
                    n[2] = st_resolve(ct_link(n[2], have), have, fmt)
                sections.append((k, sec))
                (stack[-1][1][3] if stack else kids).append([k, sec['h'], sec.get('st', ''), 0])
            def prune(ks):
                o = []
                for x in ks:
                    if isinstance(x[3], list):
                        x[3] = prune(x[3])
                        if not x[3]:
                            continue
                    o.append(x)
                return o
            tree.append(['chapter', cno, or_case(cname) if not re.search('[a-z]', cname) else cname, prune(kids)])
        if not sections:
            continue
        write_jur(tk, tree, sections)
        h = f'Title {num}, {name}'
        U.write_js(os.path.join(U.OUT, f't{tk}.js'), 'USC_T', {'t': tk, 'h': h, 'pos': True, 'tree': tree}, tk)
        titles.append({'t': tk, 'num': num, 'h': h, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st')), 'cite': 'Conn. Gen. Stat.'})
        total += len(sections)
    print(f'Connecticut: {len(titles)} titles, {total} sections ({dups} duplicate numbers skipped)', flush=True)
    pre, arts = ct_const()
    sections, tree = [], []
    if pre:
        sections.append(('Preamble', {'h': 'Preamble', 'n': 'Preamble.', 'b': [[0, '', U.esc(pre)]]}))
        tree.append(['Preamble', 'Preamble', '', 0])
    for a in arts:
        kids = []
        for sc in a['secs']:
            num = f"{a['rom']}-{sc['num']}"
            if any(x[0] == num for x in sections):
                continue
            sec = ct_const_section(sc, a['rom'])
            if a['lead'] and not kids:
                sec['notes'] = sec.get('notes', []) + [['Article introduction', 'Article introduction', '<p>' + U.esc(' '.join(a['lead'])) + '</p>']]
            sections.append((num, sec))
            kids.append([num, sec['h'], sec.get('st', ''), 0])
        if kids:
            tree.append(['article', a['rom'], or_case(a['name']), kids])
    nsh = write_jur('ctcons', tree, sections)
    U.write_js(os.path.join(U.OUT, 'tctcons.js'), 'USC_T', {'t': 'ctcons', 'h': 'Constitution of Connecticut', 'pos': True, 'tree': tree}, 'ctcons')
    titles.insert(0, {'t': 'ctcons', 'num': 'Const.', 'h': 'Constitution of Connecticut', 'n': len(sections), 'live': len(sections), 'cite': 'Conn. Const.'})
    print(f'Connecticut Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    return {'name': 'General Statutes of Connecticut and Constitution', 'short': 'Conn. Gen. Stat.', 'codes': 1, 'const': 'Conn. Const.', 'through': '',
            'ex': '53a-54a', 'cite': 'Conn. Gen. Stat. §',
            'law': 'General Statutes of Connecticut, revised to January 1, 2025 (one HTML file per chapter; the 2026 Supplement is not included), and the unofficial codified Constitution of Connecticut incorporating the amendments in effect on January 1, 2023',
            'src': 'General Statutes of Connecticut, Connecticut General Assembly (cga.ct.gov), prepared under the direction of the Legislative Commissioners’ Office. Statute text, the official source and history lines, the Commissioners’ amendment-history notes and cross references; the case annotations are not reproduced. The Constitution text is the unofficial codified version prepared by the revisors, which the General Assembly says does not supersede the Constitution and its Amendments.',
            'home': 'https://www.cga.ct.gov/current/pub/titles.htm', 'titles': titles}, []


# ---------------------------------------------------------------- Pennsylvania
PA_RAW = os.path.join(RAW, 'pa')
PA_TOK = re.compile(r'<div class="Comment">([^<]*)</div>|<p\b([^>]*)>(.*?)</p>|<table\b.*?</table>', re.S)
PA_RANK = {'PART': 1, 'DIVISION': 2, 'SUBPART': 3, 'ARTICLE': 4, 'SUBARTICLE': 5}
PA_STATUS = {'repealed': 'repealed', 'expired': 'expired', 'reserved': 'reserved', 'renumbered': 'renumbered', 'transferred': 'renumbered', 'deleted': 'repealed', 'omitted': 'repealed', 'vacant': 'repealed'}


def pa_items(path):
    """Chapter file -> [('mark', ttl, num, kind) | ('p', html, plain, bold_lead) | ('t', table html)] in document order."""
    s = open(path, encoding='utf-8', errors='replace').read()
    s = s[s.find('<body'):]
    out = []
    for m in PA_TOK.finditer(s):
        if m.group(1) is not None:
            mm = re.fullmatch(r'(\w\w)c(.+?)([shv])', m.group(1).strip())
            if mm:
                out.append(('mark', mm.group(1), mm.group(2), mm.group(3)))
            continue
        if m.group(3) is None:
            t = st_table(m.group(0), st_inline)
            if t:
                out.append(('t', t))
            continue
        inner = m.group(3)
        plain = st_plain(inner)
        out.append(('p', inner, plain, bool(re.match(r'\s*<b>', inner))))
    return out


def pa_para(inner):
    """Paragraph html -> inline html; a bold lead '(a)  Offense defined.--' becomes the label plus a run-in heading."""
    mb = re.match(r'\s*<b>(.*?)</b>(.*)$', inner, re.S)
    if not mb:
        return st_inline(inner)
    lead, rest = st_plain(mb.group(1)), st_inline(mb.group(2))
    ml = re.match(r'^((?:\([^)]{1,6}\)\s*)+)(.*)$', lead)
    labs, head = (ml.group(1).strip(), ml.group(2).strip()) if ml else ('', lead)
    head = U.esc(re.sub(r'\s*--\s*$', '', head).rstrip('.') + '.—') if head else ''
    return ' '.join(x for x in [U.esc(labs) if labs else '', f'<span class="usc-sh">{head}</span>' if head else '', rest] if x)


def pa_hist(text):
    t = text.strip()
    if t.startswith('(') and t.endswith(')'):
        t = t[1:-1]
    rows = []
    for it in re.split(r';\s+', t):
        it = it.strip()
        if it:
            d = st_date(it)
            y = re.search(r'(?<!\d)((?:18|19|20)\d\d)(?!\d)', it)
            rows.append([it, d or (y.group(1) if y else ''), '', ''])
    return rows


def pa_note_title(bold):
    return re.sub(r'\s+', ' ', bold).strip().rstrip('.:').strip()


def pa_chapter(path, ttl):
    """-> [item] with item = ('head', kind, label, name) | ('sec', num, section dict) | ('chnotes', [notes]); chapter notes ride on the first section."""
    its = pa_items(path)
    out, cur, mode, hdr, pending = [], None, None, [], []
    i, n = 0, len(its)

    def finish():
        nonlocal cur
        if cur is None:
            return
        num, head, paras, hist, notes = cur
        st = ''
        mh = re.match(r'^(.*?)\s*\((Repealed|Expired|Reserved|Renumbered|Transferred|Deleted|Omitted|Vacant)[^)]*\)\.?$', head)
        if mh and not paras:
            head, st = mh.group(1).strip(), PA_STATUS[mh.group(2).lower()]
        sec = {'h': head.rstrip('.').strip(), 'n': f'§ {num}.'}
        b = st_blocks(paras, '', ST_ORD_MN)
        if b:
            sec['b'] = b
        if st:
            sec['st'] = st
        if hist:
            sec['hist'] = hist
            sec['src'] = '; '.join(U.esc(x[0]) for x in hist)
        if pending:
            notes[:0] = pending[:]
            pending.clear()
        if notes:
            sec['notes'] = [[t, t, ''.join(f'<p>{x}</p>' for x in ps)] for t, ps in notes]
        out.append(('sec', num, sec))
        cur = None

    def header():
        nonlocal hdr
        k, last = 0, None
        for h, plain, bold, blank in hdr:
            if blank:
                last = None
                continue
            m = re.fullmatch(r'(SUBCHAPTER|CHAPTER|ARTICLE|PART|SUBPART|DIVISION) ([\w.]+)\.?', plain) if bold else None
            if m:
                nm = ''
                for h2, p2, b2, bl2 in hdr[k + 1:]:
                    if not bl2:
                        nm = p2
                        break
                if m.group(1) != 'CHAPTER':
                    out.append(('head', m.group(1).lower(), m.group(2), or_case(nm)))
                last = None
            elif bold and re.match(r'\s*<b>[^<]*[A-Za-z][^<]*</b>\s*\S', h) and not plain.startswith(('Sec.', 'Subchapter', 'Article', 'Chapter', 'Part')):
                mb = re.match(r'\s*<b>(.*?)</b>(.*)$', h, re.S)
                last = [pa_note_title(st_plain(mb.group(1))), [st_inline(mb.group(2))]]
                pending.append(last)
            elif last is not None and not bold and plain:
                last[1].append(st_inline(h))
            k += 1
        hdr = []

    while i < n:
        it = its[i]
        i += 1
        if it[0] == 'mark':
            kind = it[3]
            if kind == 's':
                if mode == 'hdr' or hdr:
                    header()
                finish()
                cur = [it[2], '', [], [], []]
                mode = 'head'
            elif kind == 'v':
                mode = 'hist'
            elif kind == 'h':
                finish()
                mode, hdr = 'hdr', []
            continue
        if mode == 'hdr':
            if it[0] == 'p':
                hdr.append((it[1], it[2], it[3], not it[2]))
            continue
        if cur is None:
            continue
        if it[0] == 't':
            if mode == 'body':
                cur[2].append(it[1])
            continue
        _, inner, plain, bold = it
        if mode == 'head':
            if not plain:
                continue
            mh = re.match(r'^§\s*(\S+?)\.\s*(.*)$', plain)
            h = mh.group(2) if mh else plain
            while h and not h.endswith(('.', ')')) and i < n and its[i][0] == 'p' and its[i][2] and not its[i][3] and len(its[i][2]) < 90:
                h += ' ' + its[i][2]
                i += 1
            cur[1] = h
            mode = 'body'
            continue
        if mode == 'body':
            if plain:
                cur[2].append(pa_para(inner))
        elif mode in ('hist', 'notes'):
            if not plain:
                continue
            if mode == 'hist':
                mode = 'notes'
                if plain.startswith('(') and plain.endswith(')') and re.search(r'P\.L\.|J\.R\.|C\.R\.|Act|No\.\d', plain):
                    cur[3] = pa_hist(plain)
                    continue
            if bold and re.match(r'\s*<b>[^<]+</b>\s*\S', inner):
                mb = re.match(r'\s*<b>(.*?)</b>(.*)$', inner, re.S)
                cur[4].append([pa_note_title(st_plain(mb.group(1))), [st_inline(mb.group(2))]])
            elif cur[4]:
                cur[4][-1][1].append(st_inline(inner))
    if hdr:
        header()
    finish()
    return out


def pa_pre_const(path, art):
    """Legacy pre-formatted article page (Article IX) -> [{'num','head','paras','hist','notes'}]."""
    s = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'<PRE>(.*?)</PRE>', s, re.S | re.I)
    body = m.group(1) if m else s
    secs, cur, para = [], None, []

    def flushp():
        nonlocal para
        if para and cur is not None:
            t = st_inline(' '.join(para))
            if t:
                if re.match(r'^\(.*(?:P\.L\.|J\.R\.|Prop\.).*\)$', st_plain(t)):
                    cur['hist'] = pa_hist(st_plain(t))
                elif re.match(r'\s*<b>', ' '.join(para)):
                    mb = re.match(r'\s*<b>(.*?)</b>(.*)$', ' '.join(para), re.S)
                    cur['notes'].append([pa_note_title(st_plain(mb.group(1))), [st_inline(mb.group(2))]])
                elif cur['notes']:
                    cur['notes'][-1][1].append(t)
                else:
                    cur['paras'].append(t)
        para = []
    lines = body.split('\n')
    k = 0
    while k < len(lines):
        ln = lines[k]
        k += 1
        mh = re.match(r'\s*<b>&#167;\s*(\S+?)\.\s*(.*?)(</b>)?\s*$', ln)
        if mh:
            flushp()
            head = mh.group(2)
            while not mh.group(3) and k < len(lines):
                head += ' ' + lines[k].strip()
                if '</b>' in lines[k]:
                    head = head.replace('</b>', '')
                    break
                k += 1
            cur = {'num': mh.group(1), 'head': st_plain(head).rstrip('.'), 'paras': [], 'hist': [], 'notes': []}
            secs.append(cur)
            continue
        if cur is None:
            continue
        if not ln.strip():
            flushp()
            continue
        ind = len(ln) - len(ln.lstrip(' '))
        if ind >= 8 or re.match(r'\s*<b>', ln):
            flushp()
        para.append(ln.strip())
    flushp()
    return secs


def pa_const_section(sc, rom):
    paras = sc['paras']
    st = ''
    if len(paras) == 1 and re.match(r'^\(?(?:Repealed|Deleted)', st_plain(paras[0])):
        st = 'repealed'
    out = {'h': re.sub(r'\s+', ' ', sc['head']).strip().rstrip('.'), 'n': f"Art. {rom}, § {sc['num']}."}
    b = st_blocks(paras, '', ST_ORD_MN)
    if b:
        out['b'] = b
    if st:
        out['st'] = st
    if sc['hist']:
        out['hist'] = sc['hist']
        out['src'] = '; '.join(U.esc(x[0]) for x in sc['hist'])
    if sc['notes']:
        out['notes'] = [[t, t, ''.join(f'<p>{x}</p>' for x in ps)] for t, ps in sc['notes']]
    return out


def pa_toc(ttl):
    """Title contents page -> (title name, {chapter id: ([(kind, label, name)], chapter name)}) in contents order."""
    s = open(os.path.join(PA_RAW, 'toc', f'ttl{ttl}.html'), encoding='utf-8', errors='replace').read()
    s = s[s.find('<body'):]
    name, anc, stack = '', {}, []
    lines = []
    for m in re.finditer(r'<p\b[^>]*>(.*?)</p>', s, re.S):
        pl = st_plain(m.group(1))
        lines.append((pl, bool(re.match(r'\s*<b>', m.group(1)))))
    j = 0
    while j < len(lines):
        ln, bold = lines[j]
        j += 1
        if not ln:
            continue
        if re.fullmatch(r'TITLE \w+', ln) and not name and j < len(lines):
            name = lines[j][0]
            continue
        m = re.match(r'^(PART|DIVISION|SUBPART|ARTICLE|SUBARTICLE)\s+([\w.]+?)\.\s*(.*)$', ln, re.I)
        if m and bold and m.group(1).upper() in PA_RANK:
            nm = m.group(3)
            while j < len(lines) and lines[j][0] and lines[j][1] and not re.match(r'^(PART|DIVISION|SUBPART|ARTICLE|SUBARTICLE|CHAPTER)\b', lines[j][0]):
                nm += ' ' + lines[j][0]
                j += 1
            r = PA_RANK[m.group(1).upper()]
            while stack and PA_RANK[stack[-1][0].upper()] >= r:
                stack.pop()
            stack.append((m.group(1).lower(), m.group(2), or_case(nm)))
            continue
        m = re.match(r'^Chapter\s+(\w+)\.\s*(.*)$', ln)
        if m and not bold:
            anc.setdefault(m.group(1).lower(), (list(stack), m.group(2)))
    return name, anc


def build_pa():
    if not os.path.exists(os.path.join(PA_RAW, 'DONE')):
        sys.exit('Pennsylvania files missing: data/raw/statecodes/pa (fetch_pennsylvania_code.py)')
    jobs = json.load(open(os.path.join(PA_RAW, 'chapters.json')))
    bytitle = collections.defaultdict(list)
    for t, q, name in jobs:
        bytitle[t].append((q, name))
    parsed, have, dups = {}, {}, 0
    for t in sorted(bytitle):
        if t == '00':
            continue
        tname, anc = pa_toc(t)
        chaps = []
        for q, name in bytitle[t]:
            cid = re.search(r'chpt=(\w+)', q).group(1).lower()
            items = pa_chapter(os.path.join(PA_RAW, 'chapters', f'ttl{t}', name + '.html'), t)
            out = []
            for it in items:
                if it[0] == 'sec':
                    if (int(t), it[1]) in have:
                        dups += 1
                        continue
                    have[(int(t), it[1])] = 1
                out.append(it)
            if any(x[0] == 'sec' for x in out):
                a, cname = anc.get(cid, ([], ''))
                chaps.append((cid, cname, a, out))
        order = {c: i for i, c in enumerate(anc)}
        chaps.sort(key=lambda c: order.get(c[0], 9999))
        parsed[t] = (tname, chaps)
    haveT = set(have)
    titles, total = [], 0
    for t, (tname, chaps) in parsed.items():
        tk = 'pa' + str(int(t))
        sections, tree, nodes = [], [], {}
        for cid, cname, anc_, out in chaps:
            parent = tree
            for kind, lab, nm in anc_:
                key = (id(parent), kind, lab)
                if key not in nodes:
                    nodes[key] = [kind, lab, nm, []]
                    parent.append(nodes[key])
                parent = nodes[key][3]
            kids, stack = [], []
            for it in out:
                if it[0] == 'head':
                    _, kind, lab, nm = it
                    lvl = PA_RANK.get(kind.upper(), 6)
                    while stack and stack[-1][0] >= lvl:
                        stack.pop()
                    node = [kind, lab, nm, []]
                    (stack[-1][1][3] if stack else kids).append(node)
                    stack.append((lvl, node))
                    continue
                _, num, sec = it
                sections.append((num, sec))
                (stack[-1][1][3] if stack else kids).append([num, sec['h'], sec.get('st', ''), 0])
            def prune(ks):
                o = []
                for x in ks:
                    if isinstance(x[3], list):
                        x[3] = prune(x[3])
                        if not x[3]:
                            continue
                    o.append(x)
                return o
            parent.append(['chapter', cid.upper(), cname or f'Chapter {cid.upper()}', prune(kids)])
        for num, sec in sections:
            for b in sec.get('b', []):
                b[2] = pa_xref(b[2], t, haveT)
            for nt in sec.get('notes', []):
                nt[2] = pa_xref(nt[2], t, haveT)
        def prune2(ks):
            o = []
            for x in ks:
                if isinstance(x[3], list):
                    x[3] = prune2(x[3])
                    if not x[3]:
                        continue
                o.append(x)
            return o
        tree = prune2(tree)
        write_jur(tk, tree, sections)
        h = f'Title {int(t)}, {or_case(tname)}'
        U.write_js(os.path.join(U.OUT, f't{tk}.js'), 'USC_T', {'t': tk, 'h': h, 'pos': True, 'tree': tree}, tk)
        titles.append({'t': tk, 'num': str(int(t)), 'h': h, 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st')), 'cite': f'{int(t)} Pa.C.S.'})
        total += len(sections)
    print(f'Pennsylvania: {len(titles)} titles, {total} sections ({dups} duplicate numbers skipped)', flush=True)
    # Constitution
    sections, tree = [], []
    cdir = os.path.join(PA_RAW, 'chapters', 'ttl00')
    for art in range(1, 12):
        rom = NV_ROM[art]
        path = os.path.join(cdir, f't00_d0_c{art}.html')
        if not os.path.exists(path):
            continue
        s = open(path, encoding='utf-8', errors='replace').read()
        if '<div class="Comment">' in s:
            secs = []
            for it in pa_chapter(path, '00'):
                if it[0] == 'sec':
                    sc = it[2]
                    secs.append((it[1], sc))
            if art == 1:
                s2 = s[s.find('PREAMBLE'):]
                mp = re.search(r'PREAMBLE</p>.*?<p[^>]*>\s*(WE, the people.*?)</p>', s2, re.S)
                if mp:
                    sections.append(('Preamble', {'h': 'Preamble', 'n': 'Preamble.', 'b': [[0, '', st_inline(mp.group(1))]]}))
                    tree.append(['Preamble', 'Preamble', '', 0])
            kids = []
            for num, sc in secs:
                m = re.match(rf'^{art}(\d\d)(.*)$', num)   # palegis numbers art. I, sec. 8 as 108
                if m:
                    num = str(int(m.group(1))) + m.group(2)
                key = f'{rom}-{num}'
                if any(x[0] == key for x in sections):
                    continue
                sc['n'] = f'Art. {rom}, § {num}.'
                sections.append((key, sc))
                kids.append([key, sc['h'], sc.get('st', ''), 0])
        else:
            kids = []
            for sc in pa_pre_const(path, art):
                key = f"{rom}-{sc['num']}"
                sec = pa_const_section(sc, rom)
                sections.append((key, sec))
                kids.append([key, sec['h'], sec.get('st', ''), 0])
        mname = re.search(r'ARTICLE [IVXL]+\s*</p>\s*<p[^>]*>(.*?)</p>', s, re.S)
        nm = st_plain(mname.group(1)) if mname else ''
        if not nm:
            mm = re.search(r'ARTICLE [IVXL]+</b>\s*\n\s*([A-Z ,]+)', s)
            nm = mm.group(1).strip() if mm else ''
        if kids:
            tree.append(['article', rom, or_case(nm), kids])
    nsh = write_jur('pacons', tree, sections)
    U.write_js(os.path.join(U.OUT, 'tpacons.js'), 'USC_T', {'t': 'pacons', 'h': 'Constitution of Pennsylvania', 'pos': True, 'tree': tree}, 'pacons')
    titles.insert(0, {'t': 'pacons', 'num': 'Const.', 'h': 'Constitution of Pennsylvania', 'n': len(sections), 'live': sum(1 for _, x in sections if not x.get('st')), 'cite': 'Pa. Const.'})
    print(f'Pennsylvania Constitution: {len(sections)} sections, {nsh} shards', flush=True)
    return {'name': 'Pennsylvania Consolidated Statutes and Constitution', 'short': 'Pa.C.S.', 'codes': 1, 'const': 'Pa. Const.', 'through': '',
            'ex': '2502', 'cite': 'Pa.C.S. §',
            'law': 'Pennsylvania Consolidated Statutes (the named titles, one HTML file per chapter) and the Constitution of Pennsylvania, as posted by the General Assembly and revised through November 2026; downloaded December 12, 2026',
            'src': 'Pennsylvania Consolidated Statutes and the Constitution of Pennsylvania, Legislative Reference Bureau (palegis.us). Statute text, the history lines and the Bureau’s notes (amendment, cross reference and special-provision notes). The unconsolidated Purdon’s acts (the Pennsylvania Statutes) are not included.',
            'home': 'https://www.palegis.us/statutes/consolidated', 'titles': titles}, []


def pa_xref(h, ttl, haveT):
    """'sections 2506, 2507 of this title; section 5329 of Title 23' -> links to the sections the code holds."""
    def run(m):
        tgt = m.group(3)
        mt = re.search(r'Title\s+(\d+)', tgt)
        tt = int(mt.group(1)) if mt else int(ttl)
        tk = 'pa' + str(tt)
        nums = re.sub(r'\d+(?:\.\d+)?[A-Za-z]?', lambda x: (f'<a href="#/code/{tk}/{x.group(0)}">{x.group(0)}</a>' if (tt, x.group(0)) in haveT else x.group(0)), m.group(2))
        return m.group(1) + nums + m.group(3)
    return re.sub(r'\b([Ss]ections?\s+)((?:\d+(?:\.\d+)?[A-Za-z]?(?:\s*,\s*(?:and\s+)?|\s+and\s+)?)+?)(\s+of\s+(?:this\s+title|Title\s+\d+))', run, h)


def build_mo():
    from missouri_adapter import build_mo as build
    return build()


def build_ky():
    from kentucky_adapter import build_ky as build
    return build()


def build_wy():
    from wyoming_adapter import build_wy as build
    return build()


def build_ne():
    from nebraska_adapter import build_ne as build
    return build()


def build_me():
    from maine_adapter import build_me as build
    return build()


def tocq(st):
    from tocqueville_adapter import tocq as build
    return build(st)


TOCQ_STATES = 'az al ak de hi id in ks la md ma mt nh nj nm nd oh ok ri sc sd vt wv il'.split()
ADAPTERS = {'me': build_me, 'ne': build_ne, 'wy': build_wy, 'mo': build_mo, 'ky': build_ky, 'dc': build_dc, 'va': build_va, 'ca': build_ca, 'mi': build_mi, 'ia': build_ia, 'ut': build_ut, 'tx': build_tx, 'wa': build_wa, 'or': build_or, 'fl': build_fl, 'nc': build_nc, 'ny': build_ny, 'wi': build_wi, 'nv': build_nv, 'mn': build_mn, 'ct': build_ct, 'pa': build_pa}
for _st in TOCQ_STATES:      # the generic Tocqueville Project adapter (tocqueville_adapter.py), one entry per state
    ADAPTERS.setdefault(_st, lambda _s=_st: tocq(_s))


def state_export(st):
    if st == 'co':
        from colorado_adapter import build
    elif st == 'ga':
        from georgia_adapter import build
    else:
        from historical_codes import build
        return build(st)
    return build()


for _st in ('ar', 'ms', 'tn', 'ga', 'co'):
    ADAPTERS[_st] = lambda st=_st: state_export(st)


def main():
    if '--upload' in sys.argv:
        import r2_statutes_sync; r2_statutes_sync.main(['text', 'data'])   # gzipped, to the "statutes" bucket
        return
    want = [a for a in sys.argv[1:] if a in ADAPTERS] or list(ADAPTERS)
    path = os.path.join(U.OUT, 'states.js')
    states = {}
    if os.path.exists(path):
        s = open(path, encoding='utf-8').read()
        states = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    allfinds = []
    for j in want:
        states[j], finds = ADAPTERS[j]()
        from constitution_gaps import credit
        states[j]['src'] = credit(j, states[j]['src'])
        allfinds += finds
        with open(os.path.join(RAW, f'{j}-finds.json'), 'w', encoding='utf-8') as f:
            json.dump(finds, f, ensure_ascii=False)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_STATES=' + json.dumps(states, ensure_ascii=False, separators=(',', ':')) + ';')
    print('jurisdictions:', ', '.join(states))


if __name__ == '__main__':
    main()
