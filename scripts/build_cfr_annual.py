"""Text of the annual CFR editions before 2017, part by part (storyboard: administrative law, item 4, "annual-edition
text before 2017").

The eCFR's point-in-time text starts on January 3, 2017. Before that, the only dated text of a regulation is the
official annual edition: one printed volume a year per title, each "revised as of" one date (January 1 for titles 1
to 16, April 1 for 17 to 27, July 1 for 28 to 41, October 1 for 42 to 50). A volume nobody amended during a year is
reissued with its old date. So this gives one snapshot a year per part, not the text on every date: a part may have
changed several times between two editions, and the reader says so.

Source: GovInfo's CFR bulk data (www.govinfo.gov/bulkdata/CFR/<year>/title-<n>/CFR-<year>-title-<n>.zip, Office of the
Federal Register and GPO; public domain, no key). One zip per title and year holds one XML file per volume
(the "CFRMergedXML" schema; years before about 2000 are pretty-printed, which this script undoes, see text()).

What is kept per part and edition: the Authority and Source notes, and each section and appendix as
[id, heading, paragraphs], in the same shape docs/app-cfr-history.js reads from the eCFR (sectionsOf), so an annual
edition can be compared with another edition or with an eCFR date. Tables are kept row by row; figures and formulas
are not (the edition's PDF on GovInfo has them). Text under "Effective Date Note" (amendments not yet in force) is
left out of the sections; the note that an amendment was published is kept as a pending note.

Storage: unchanged sections are stored once per part. Output (data/raw/cfr_annual/out/cfr/annual/, uploaded
gzip-encoded to R2 statutes/cfr/annual/ and read as <script> files):
    <title>/<part>.js      CFR_A["t/p"] = {"t", "p", "built",
                             "ed": [[year, revised as of, [volumes], version], ...] oldest first,
                             "v":  [[[section index, ...], [pending notes]], ...],   one per distinct text
                             "s":  [[id, heading, [paragraphs]], ...]                 every distinct section text
                             or, for a long part, "c": [chunk per section index] and "sh": [[id, heading], ...]}
    <title>/<part>.<i>.js  CFR_AS["t/p/i"] = {section index: [id, heading, [paragraphs]], ...}   (long parts only)
and the small index committed to the site, docs/data/cfr/annual/<title>.json:
    {"t", "built", "years": [...], "p": {part: [first year, last year, editions, distinct texts, long (0/1)]}}
docs/data/cfr/annual/index.json lists the titles done and their years.

    python scripts/build_cfr_annual.py --download --titles 8 40      # fetch the zips (cached in data/raw/cfr_annual/zip)
    python scripts/build_cfr_annual.py --titles 8 40                 # build from the cache
    python scripts/build_cfr_annual.py --download                    # every title, 1996-2016 (about 4 GB of zips)
    python scripts/build_cfr_annual.py --upload                      # gzip and copy out/ to r2:statutes/cfr/annual/
    python scripts/build_cfr_annual.py --pack DIR                    # write out/ as gzipped files into DIR (data branch)
"""
import argparse, concurrent.futures as cf, datetime as dt, gzip, hashlib, io, json, os, re, subprocess, sys, time
import urllib.error, urllib.request, zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'cfr_annual')
ZIPS = os.path.join(RAW, 'zip')
OUT = os.path.join(RAW, 'out', 'cfr', 'annual')
STAGE = os.path.join(RAW, 'stage')
IDX = os.path.join(ROOT, 'docs', 'data', 'cfr', 'annual')
RCLONE = os.path.join(os.path.dirname(ROOT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
BULK = 'https://www.govinfo.gov/bulkdata'
UA = {'User-Agent': 'LexConstitutio-build/1.0'}
YEARS = list(range(1996, 2017))
# titles most cited by the Supreme Court decisions on the site first (docs/data/cfr/cites), then the rest
PRIORITY = [8, 29, 28, 40, 20, 17, 26, 21, 45, 42, 49, 34, 5, 12, 47, 33, 11, 36, 25, 19, 37, 7, 10, 50, 38, 22, 18,
            31, 14, 39, 27, 46, 30, 16, 24, 48, 23, 32, 15, 43, 13, 4, 3, 1, 2, 6, 9, 41, 44]
LONG = 1_500_000          # characters of section text: past this a part is split into chunks
CHUNK = 400_000
MONTHS = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}


# ------------------------------------------------------------------ download
def get(url, tries=5, accept=None):
    h = dict(UA)
    if accept:
        h['Accept'] = accept
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=300) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404 or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            if i == tries - 1:
                raise
        time.sleep(5 * (i + 1))


def zip_path(t, y):
    return os.path.join(ZIPS, str(y), f'CFR-{y}-title-{t}.zip')


def fetch(t, y):
    """One title and year: the zip GovInfo offers, or (when there is none) a zip made here of the volume files.
    A title with no edition that year (1996 covers only some titles) gets an empty marker."""
    p = zip_path(t, y)
    if os.path.exists(p) or os.path.exists(p + '.none'):
        return 'cached'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    try:
        J = json.loads(get(f'{BULK}/json/CFR/{y}/title-{t}', accept='application/json'))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            open(p + '.none', 'w').close()
            return 'none'
        raise
    files = J.get('files') or []
    z = [f for f in files if f['name'].endswith('.zip')]
    if z:
        data = get(z[0]['link'])
        if z[0].get('size') and len(data) != z[0]['size']:
            raise IOError(f'{t}/{y}: zip is {len(data)} bytes, listing says {z[0]["size"]}')
        zipfile.ZipFile(io.BytesIO(data)).testzip()
    else:
        vols = [f for f in files if f['name'].endswith('.xml')]
        if not vols:
            open(p + '.none', 'w').close()
            return 'none'
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            for f in vols:
                zf.writestr(f['name'], get(f['link']))
        data = buf.getvalue()
    with open(p + '.tmp', 'wb') as f:
        f.write(data)
    os.replace(p + '.tmp', p)
    return f'{len(data) // 1024} KB'


def download(titles, years):
    jobs = [(t, y) for t in titles for y in years]
    with cf.ThreadPoolExecutor(4) as ex:
        for (t, y), r in zip(jobs, ex.map(lambda a: safe_fetch(*a), jobs)):
            if r != 'cached':
                print(f'title {t} {y}: {r}', flush=True)


def safe_fetch(t, y):
    try:
        return fetch(t, y)
    except Exception as e:  # retried on the next run; never recorded as missing
        return f'FAILED ({e})'


# ------------------------------------------------------------------ reading a volume
TIGHT = {'SU', 'FTREF'}               # footnote marks: no space around them
TIGHT_E = {'51', '52', '53', '54', '61', '62', '7462'}  # sub- and superscripts, primes
NO_SPACE_BEFORE = set(',.;:)]”’?!%')
NO_SPACE_AFTER = set('([“‘—/$')


def text(el):
    """An element's text with the old pretty-printing undone: a whitespace run that holds a line break became a
    space, except next to a footnote mark, a sub- or superscript, before closing punctuation and after opening
    punctuation. Spaces and tabs without a line break are kept as they are (then collapsed like the eCFR's)."""
    parts = []  # (string, tight)

    def walk(e, top):
        if not top and e.tag in ('PRTPAGE', 'FTREF', 'GID'):
            pass
        else:
            # no space before a footnote mark or a sub- or superscript ("SO2", "Air1"); after it, the usual rule
            if (not top) and (e.tag in TIGHT or (e.tag == 'E' and e.get('T') in TIGHT_E)):
                parts.append(('', 'T'))
            if e.text:
                parts.append((e.text, ''))
            for c in e:
                walk(c, False)
        if not top and e.tail:
            parts.append((e.tail, ''))

    walk(el, True)
    out = []
    for i, (s, mark) in enumerate(parts):
        if mark == 'T':
            out.append('\x00')
            continue
        out.append(s)
    s = ''.join(out)
    # a whitespace run with a newline, beside a tight mark, goes; others become one space
    s = re.sub(r'\s*\n\s*\x00', '', s)
    s = s.replace('\x00', '')

    def nl(m):
        a = s[m.start() - 1] if m.start() else ''
        b = s[m.end()] if m.end() < len(s) else ''
        if b in NO_SPACE_BEFORE or a in NO_SPACE_AFTER or a in '\u2009\u00a0' or b in '\u2009\u00a0':
            return ''
        return ' '
    s = re.sub(r'[ \t]*\n\s*', nl, s)
    return re.sub(r'\s+', ' ', s).strip()


def rev_date(root):
    for tag in ('DATE', 'REVISED'):
        for el in root.iter(tag):
            m = re.search(r'as of\s+([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})', text(el), re.I)
            if m and m.group(1)[:3].lower() in MONTHS:
                return f'{m.group(3)}-{MONTHS[m.group(1)[:3].lower()]:02d}-{int(m.group(2)):02d}'
    return ''


PART_RE = re.compile(r'^PARTS?\s+(\d+[A-Za-z]?(?:-\d+[A-Za-z]?)?)\b', re.I)
SKIP_UNDER = {'REVTXT', 'EFFDNOTP', 'EFFDNOT', 'CONTENTS', 'EDNOTE', 'EXTRACT', 'NOTE'}


def part_no(part):
    ear = part.find('EAR')
    if ear is not None:
        m = re.match(r'Pts?\.\s*(\d+[A-Za-z]?(?:-\d+[A-Za-z]?)?)', text(ear))
        if m:
            return m.group(1)
    hd = part.find('HD')
    if hd is not None:
        m = PART_RE.match(text(hd))
        if m:
            return m.group(1)
    return None


def first(part, tag):
    for ch in part:
        if ch.tag == tag:
            return ch
        if ch.tag in ('PART', 'SECTION', 'APPENDIX', 'CONTENTS') or ch.tag in SKIP_UNDER:
            continue
        x = first(ch, tag)
        if x is not None:
            return x
    return None


def note(el, label):
    """An Authority or Source note's text, without the eCFR-style "Link to an amendment published at ..." line."""
    el = ET.fromstring(ET.tostring(el))
    for parent in list(el.iter()):
        kids = list(parent)
        for i, x in enumerate(kids):
            if x.tag in ('EXT-XREF', 'XREF'):
                if x.tail:
                    if i and kids[i - 1] in list(parent):
                        kids[i - 1].tail = (kids[i - 1].tail or '') + x.tail
                    else:
                        parent.text = (parent.text or '') + x.tail
                parent.remove(x)
    tx = text(el)
    return re.sub(rf'^{label}s?:\s*', '', tx, flags=re.I).strip()


def body(el, skip):
    """Paragraphs of a section or appendix: each child in order; tables row by row; effective date notes and the
    section's own number and heading left out."""
    paras, pend = [], []
    for ch in el:
        tag = ch.tag
        if tag in skip:
            continue
        if tag in ('EFFDNOTP', 'EFFDNOT'):
            continue
        if tag in ('EXT-XREF', 'XREF'):
            tx = text(ch)
            if re.search(r'amendment published', tx, re.I):
                pend.append(tx)
            continue
        if tag == 'GPOTABLE' or tag == 'TABLE':
            tt = ch.find('TTITLE')
            if tt is not None and text(tt):
                paras.append(text(tt))
            for r in ch.iter():
                if r.tag in ('ROW', 'TR'):
                    # empty cells left out: their number varies between editions of the same table
                    tx = ' | '.join(x for x in (text(c) for c in r) if x)
                    if tx:
                        paras.append(tx)
            continue
        if tag in ('SECTION', 'APPENDIX', 'SUBPART', 'SUBJGRP'):
            continue
        tx = text(ch)
        if tx:
            paras.append(tx)
    return paras, pend


def sections_of(part):
    """[(id, heading, paras)], pending notes. Sections and appendixes anywhere under the part, in document order,
    but not inside an effective date note's reprinted text, the table of contents or an editorial note."""
    out, pend = [], []
    # the part's Authority and Source notes: the first of each under the part, outside its sections (a Source note
    # may sit under the first subpart), as the eCFR reader takes the first one in the part
    for tag, label, idname in (('AUTH', 'Authority', 'Authority'), ('SOURCE', 'Source', 'Source')):
        el = first(part, tag)
        if el is not None:
            for x in el.iter():
                if x.tag in ('EXT-XREF', 'XREF') and re.search(r'amendment published', text(x), re.I):
                    pend.append(text(x))
            out.append((idname, idname, [note(el, label)]))

    def secno(el):
        no = el.find('SECTNO')
        return re.sub(r'^§+\s*', '', text(no)).strip() if no is not None else ''

    def unclosed(el):
        """Some older volumes (title 8, 1999 to 2002) never close an effective date note's reprint (SUPERSED or
        REVTXT), so every later section and part of the volume sits inside it. Such a block holds a PART."""
        for blk in el.iter():
            if blk.tag in ('SUPERSED', 'REVTXT') and blk is not el and any(x.tag == 'PART' for x in blk.iter()):
                return blk
        return None

    def leaked(blk, own):
        # inside an unclosed reprint: the note's own reprinted section (same number, or "* * *" stars) is the
        # note's text; the sections after it are the part's own
        for ch in blk:
            if ch.tag == 'SECTION' and (secno(ch) == own or ch.find('STARS') is not None):
                continue
            if ch.tag == 'PART':
                continue
            walk([ch])

    def walk(e):
        for ch in e:
            if ch.tag in SKIP_UNDER or ch.tag in ('PART', 'AUTH', 'SOURCE'):
                continue
            if ch.tag == 'SECTION':
                subj = ch.find('SUBJECT')
                if subj is None:
                    subj = ch.find('RESERVED')
                no = ch.find('SECTNO')
                num = text(no) if no is not None else ''
                sid = secno(ch)
                h = re.sub(r'\s+', ' ', f'{num} {text(subj) if subj is not None else ""}').strip()
                if sid:
                    paras, pd = body(ch, {'SECTNO', 'SUBJECT', 'RESERVED'})
                    pend.extend(pd)
                    out.append((sid, h, paras))
                blk = unclosed(ch)
                if blk is not None:
                    leaked(blk, sid)
            elif ch.tag == 'APPENDIX':
                hd = ch.find('HD')
                h = text(hd) if hd is not None else ''
                sid = re.split(r'\s*[—–]\s*|\s+\[', h)[0].strip() or h
                if sid:
                    paras, pd = body(ch, {'HD', 'EAR'})
                    pend.extend(pd)
                    out.append((sid, h, paras))
                blk = unclosed(ch)
                if blk is not None:
                    leaked(blk, '')
            else:
                if ch.tag in ('EXT-XREF', 'XREF'):
                    tx = text(ch)
                    if re.search(r'amendment published', tx, re.I):
                        pend.append(tx)
                walk(ch)

    walk(part)
    return out, pend


def parts_of(xml):
    """(revised as of, [(part, heading, sections, pending)]) for one volume."""
    root = ET.fromstring(xml)
    rev = rev_date(root)
    res = []

    def walk(e):
        for ch in e:
            if ch.tag == 'PART':
                p = part_no(ch)
                if p:
                    hd = ch.find('HD')
                    secs, pend = sections_of(ch)
                    res.append((p, text(hd) if hd is not None else '', secs, pend))
                walk(ch)  # some older volumes nest the next part inside the previous one (see unclosed())
                continue
            walk(ch)

    walk(root)
    return rev, res


def vol_no(name):
    m = re.search(r'vol(\d+)', name)
    return int(m.group(1)) if m else 0


def read_year(t, y):
    """{part: {"rev": [...], "vols": [...], "head": str, "secs": [...], "pend": [...]}} for one title and year."""
    p = zip_path(t, y)
    if not os.path.exists(p):
        return None
    got = {}
    with zipfile.ZipFile(p) as zf:
        for name in sorted((n for n in zf.namelist() if n.endswith('.xml')), key=vol_no):
            try:
                rev, parts = parts_of(zf.read(name))
            except ET.ParseError as e:
                print(f'  title {t} {y} {name}: unreadable XML ({e})', flush=True)
                continue
            v = vol_no(name)
            for part, head, secs, pend in parts:
                g = got.setdefault(part, {'rev': [], 'vols': [], 'head': head, 'secs': [], 'pend': []})
                if v not in g['vols']:
                    g['vols'].append(v)
                if rev and rev not in g['rev']:
                    g['rev'].append(rev)
                g['secs'].extend(secs)
                g['pend'].extend(x for x in pend if x not in g['pend'])
    return got


# ------------------------------------------------------------------ one title, every year
def js(path, var, key, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(f'window.{var}=window.{var}||{{}};{var}[{json.dumps(key)}]={s};\n')
    os.replace(path + '.tmp', path)


SAME = str.maketrans({'—': '-', '–': '-', '“': '"', '”': '"', '″': '"', '‘': "'", '’': "'", '′': "'"})


def same(x):
    """What two editions' texts must share to count as the same text: the words and punctuation, not the spacing,
    the paragraph breaks, the kind of dash or the curly or straight quotes. About 45% of the sections that differed
    between consecutive editions in titles 8, 28 and 29 differed only that way (the XML's typesetting changed over the
    years), so the first printing of such a text is kept for the editions after it."""
    return re.sub(r'\s+', '', x.translate(SAME))


def pkey(p):
    m = re.match(r'(\d+)(.*)', p)
    return (int(m.group(1)), m.group(2)) if m else (10 ** 9, p)


def build_title(t, years):
    per = {}            # part -> {"tab": {key: idx}, "s": [...], "vtab": {}, "v": [...], "ed": [...]}
    done = []
    for y in years:
        got = read_year(t, y)
        if got is None:
            continue
        done.append(y)
        for part, g in got.items():
            P = per.setdefault(part, {'tab': {}, 's': [], 'vtab': {}, 'v': [], 'ed': []})
            idx = []
            for sid, h, paras in g['secs']:
                k = hashlib.sha1(json.dumps([sid, same(h), same(''.join(paras))], ensure_ascii=False).encode()).digest()
                if k not in P['tab']:
                    P['tab'][k] = len(P['s'])
                    P['s'].append([sid, h, paras])
                if P['tab'][k] not in idx:  # a section printed twice in the same volume (8 CFR 1003.63, 2016)
                    idx.append(P['tab'][k])
            vk = (tuple(idx), tuple(g['pend']))
            if vk not in P['vtab']:
                P['vtab'][vk] = len(P['v'])
                P['v'].append([idx, g['pend']])
            P['ed'].append([str(y), max(g['rev']) if g['rev'] else '', g['vols'], P['vtab'][vk]])
    built = dt.date.today().isoformat()
    index = {}
    for part, P in sorted(per.items(), key=lambda kv: pkey(kv[0])):
        if not any(P['v'][e[3]][0] for e in P['ed']):
            continue  # a part heading with nothing under it every year ("[Reserved]")
        size = sum(len(json.dumps(s, ensure_ascii=False)) for s in P['s'])
        key = f'{t}/{part}'
        obj = {'t': str(t), 'p': part, 'built': built, 'ed': P['ed'], 'v': P['v']}
        long = size > LONG
        if not long:
            obj['s'] = P['s']
        else:
            # split the distinct section texts into chunks in section-number order, so one section's versions
            # mostly share a chunk
            order = sorted(range(len(P['s'])), key=lambda i: (secsort(P['s'][i][0]), i))
            chunk, cur, n, chunks = [0] * len(P['s']), {}, 0, []
            for i in order:
                if cur and n > CHUNK:
                    chunks.append(cur)
                    cur, n = {}, 0
                cur[i] = P['s'][i]
                chunk[i] = len(chunks)
                n += len(json.dumps(P['s'][i], ensure_ascii=False))
            if cur:
                chunks.append(cur)
            for ci, c in enumerate(chunks):
                js(os.path.join(OUT, str(t), f'{part}.{ci}.js'), 'CFR_AS', f'{key}/{ci}', c)
            obj['c'] = chunk
            obj['sh'] = [[s[0], s[1]] for s in P['s']]
        js(os.path.join(OUT, str(t), f'{part}.js'), 'CFR_A', key, obj)
        yrs = [e[0] for e in P['ed']]
        index[part] = [yrs[0], yrs[-1], len(P['ed']), len(P['v']), 1 if long else 0]
    os.makedirs(IDX, exist_ok=True)
    with open(os.path.join(IDX, f'{t}.json'), 'w', encoding='utf-8') as f:
        json.dump({'t': str(t), 'built': built, 'years': [str(y) for y in done], 'p': index}, f, ensure_ascii=False,
                  separators=(',', ':'))
    return done, len(index)


def secsort(sid):
    return [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in re.split(r'(\d+)', sid) if x]


def write_index():
    titles = {}
    for fn in os.listdir(IDX):
        if fn.endswith('.json') and fn[:-5].isdigit():
            with open(os.path.join(IDX, fn), encoding='utf-8') as f:
                J = json.load(f)
            titles[J['t']] = [J['years'][0], J['years'][-1], len(J['p'])] if J['years'] else []
    with open(os.path.join(IDX, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump({'built': dt.date.today().isoformat(), 't': dict(sorted(titles.items(), key=lambda kv: int(kv[0])))},
                  f, separators=(',', ':'))


# ------------------------------------------------------------------ publishing
def gz_tree(dst):
    n = 0
    for d, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith('.js'):
                continue
            a = os.path.join(d, fn)
            b = os.path.join(dst, os.path.relpath(a, OUT)) + ('.gz' if dst != STAGE else '')
            if os.path.exists(b) and os.path.getmtime(b) >= os.path.getmtime(a):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            with open(a, 'rb') as f:
                data = gzip.compress(f.read(), 9, mtime=0)
            with open(b, 'wb') as f:
                f.write(data)
            n += 1
    return n


def unpack(src):
    """The data branch's gzipped files back into out/ (on the PC, before --upload)."""
    n = 0
    for d, _, files in os.walk(src):
        for fn in files:
            if fn.endswith('.js.gz'):
                a = os.path.join(d, fn)
                b = os.path.join(OUT, os.path.relpath(a, src))[:-3]
                os.makedirs(os.path.dirname(b), exist_ok=True)
                with gzip.open(a) as f, open(b, 'wb') as g:
                    g.write(f.read())
                n += 1
    return n


def upload():
    print(f'{gz_tree(STAGE)} files gzipped', flush=True)
    subprocess.run([RCLONE, 'copy', STAGE, 'r2:statutes/cfr/annual/', '--include', '*.js', '--checksum',
                    '--s3-no-check-bucket', '--transfers', '32', '--checkers', '32',
                    '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--titles', nargs='*', type=int)
    ap.add_argument('--years', nargs='*', type=int)
    ap.add_argument('--download', action='store_true', help='fetch missing zips first')
    ap.add_argument('--no-build', action='store_true')
    ap.add_argument('--pack', metavar='DIR', help='write out/ gzipped into DIR (for the data branch)')
    ap.add_argument('--unpack', metavar='DIR', help='read a data branch checkout back into out/')
    ap.add_argument('--upload', action='store_true')
    ap.add_argument('--jobs', type=int, default=2)
    a = ap.parse_args()
    titles = a.titles or PRIORITY
    years = a.years or YEARS
    if a.unpack:
        print(f'{unpack(a.unpack)} files unpacked', flush=True)
    if a.download:
        download(titles, years)
    if not a.no_build and not a.pack and not a.upload and not a.unpack:
        with cf.ProcessPoolExecutor(a.jobs) as ex:
            for t, (done, n) in zip(titles, ex.map(build_title, titles, [years] * len(titles))):
                print(f'title {t}: {n} parts, editions {done[0] if done else "-"} to {done[-1] if done else "-"}', flush=True)
        write_index()
    if a.pack:
        print(f'{gz_tree(a.pack)} files packed into {a.pack}', flush=True)
    if a.upload:
        upload()


if __name__ == '__main__':
    sys.exit(main())
