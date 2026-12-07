"""State and local codes for the statutes section (PLANS/statutes.md, phase 4), in the same format as the U.S. Code
(build_uscode.py) so the #/code pages, search and citing references work for them too. One adapter per jurisdiction, each
used only after a license check recorded in PLANS/statutes.md.

  python scripts/build_state_codes.py [dc ...]      build (default: every adapter)
  python scripts/build_state_codes.py --upload      rclone the shards to r2:lex-audio/usc/text/

Jurisdictions (title keys are the prefix + the code's own title number: "dc22"):
  dc   Code of the District of Columbia, the Council's own codified XML (github.com/DCCouncil/law-xml-codified, latest
       publication branch, cloned to data/raw/statecodes/dc). Statute text and the Council's history and notes; the
       Uniform Commercial Code official comments (copyright ALI/ULC) are left out.
  va   Code of Virginia, the General Assembly's Law Library CSV downloads (law.lis.virginia.gov/law-library/, one file per
       title, saved to data/raw/statecodes/va/). Statute text and history lines only (no annotations).
Outputs: docs/data/usc/states.js (window.USC_STATES), docs/data/usc/t<key>.js outlines, find.js entries appended by
build_uscode.py (run it after this script), shards in data/raw/uscode/shards/<key>/.
"""
import glob, html, json, os, re, subprocess, sys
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
            'home': 'https://code.dccouncil.gov/us/dc/council/code', 'cite': 'D.C. Code §', 'ex': '22-4504', 'titles': titles}, finds


def write_jur(key, tree, sections):
    """Shard a jurisdiction's title (sections: [(num, sec)]) and write its outline; fills each leaf's shard number."""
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
            'home': 'https://law.lis.virginia.gov/vacode/', 'cite': 'Va. Code §', 'titles': titles}, []


ADAPTERS = {'dc': build_dc, 'va': build_va}


def main():
    if '--upload' in sys.argv:
        inc = sum((['--include', f'{j}*/*.js'] for j in ADAPTERS), [])
        subprocess.run([U.RCLONE, 'copy', U.SHARDS, U.REMOTE, *inc, '--checksum', '--transfers', '16'], check=True)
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
        allfinds += finds
        with open(os.path.join(RAW, f'{j}-finds.json'), 'w', encoding='utf-8') as f:
            json.dump(finds, f, ensure_ascii=False)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_STATES=' + json.dumps(states, ensure_ascii=False, separators=(',', ':')) + ';')
    print('jurisdictions:', ', '.join(states))


if __name__ == '__main__':
    main()
