"""The Supreme Court's own reference documents for the library reader (works of the federal judiciary, U.S. government
works not subject to copyright, 17 U.S.C. 105). Four books, shelf "court":
  scotus-rules         the Rules of the Supreme Court of the United States (effective March 16, 2026), one part per Part of
                       the Rules, each rule a heading
  scotus-guides        the Clerk's Office guides: filing paid cases, in forma pauperis cases and amicus briefs, guidance on
                       scheduling, the Guide for Counsel in Cases to be Argued, the electronic filing guidelines, and the
                       Public Information Office's Reporter's Guide to Applications
  judicial-conduct     the Code of Conduct for Justices (2023) and the Judicial Conference's Code of Conduct for United
                       States Judges
  year-end-reports     the Chief Justice's Year-End Reports on the Federal Judiciary, 2000-2025, newest first
PDFs are downloaded once into data/raw/court/ (gitignored) from supremecourt.gov and uscourts.gov, at most one request
every 2 seconds; a document that fails to download, or whose text does not contain its expected title, is skipped and
reported. Text comes from PyMuPDF (pip install pymupdf): running headers and page numbers dropped, paragraphs rejoined,
bold or large lines kept as headings, footnotes (smaller type) gathered under "Notes" at the end of each part.
Writes docs/data/lib/<id>.js and <id>-<n>.js (scripts/library_books.py's write_book) and adds the books to
docs/data/lib-index.js with shelf "court".
Run from the repo root:  python scripts/library_court.py [scotus-rules] [scotus-guides] [judicial-conduct] [year-end-reports]
  --check   print each part's words, headings and notes, and the first lines of every part, without writing anything
"""
import collections, html, json, os, re, sys, time, urllib.request

sys.path.insert(0, 'scripts')
from library_books import write_book  # noqa: E402

RAW = 'data/raw/court'
UA = {'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0 (academic research index)'}
SC = 'https://www.supremecourt.gov'
LICENSE = 'A work of the federal judiciary, a U.S. government work not subject to copyright (17 U.S.C. 105); the text is reproduced in full, without forms and images'

# (id, title shown, expected words in the text, url, date line)
RULES = ('rules-2026', 'Rules of the Supreme Court of the United States', 'RULES OF THE SUPREME COURT',
         SC + '/filingandrules/2026RulesoftheCourt_WEB.pdf', 'Adopted January 2026, effective March 16, 2026')
GUIDES = [
    ('guide-paid', 'Guide to Filing Paid Cases', 'Paid', SC + '/casehand/PaidCasesGuide2026.pdf', 'Clerk’s Office, March 2026'),
    ('guide-ifp', 'Guide to Filing In Forma Pauperis Cases', 'Forma Pauperis', SC + '/casehand/IFPGuide2026.pdf', 'Clerk’s Office, March 2026'),
    ('guide-amicus', 'Guide to Filing Amicus Curiae Briefs', 'Amicus', SC + '/casehand/AmicusGuide2026.pdf', 'Clerk’s Office, May 2026'),
    ('guide-scheduling', 'Guidance on Scheduling', 'Schedul', SC + '/casehand/GuidanceOnScheduling2026.pdf', 'Clerk’s Office, March 2026'),
    ('guide-counsel', 'Guide for Counsel in Cases to be Argued', 'Counsel', SC + '/casehand/Guide%20for%20Counsel%202024.pdf', 'Clerk’s Office, October Term 2024'),
    ('guide-efiling', 'Guidelines for the Submission of Documents to the Electronic Filing System', 'Electronic',
     SC + '/filingandrules/Electronic%20Filing%20Guidelines%20(October%202026).pdf', 'Clerk’s Office, October 2026'),
    ('guide-applications', 'A Reporter’s Guide to Applications Pending Before the Supreme Court', 'Application',
     SC + '/publicinfo/reportersguide.pdf', 'Public Information Office'),
]
CONDUCT = [
    ('code-justices', 'Code of Conduct for Justices of the Supreme Court of the United States', 'Code of Conduct',
     SC + '/about/Code-of-Conduct-for-Justices_November_13_2023.pdf', 'Adopted November 13, 2023'),
    ('code-judges', 'Code of Conduct for United States Judges', 'Code of Conduct',
     'https://www.uscourts.gov/sites/default/files/2024-12/guide-vol02a-ch02-2014-03-19.pdf', 'Judicial Conference of the United States (Guide to Judiciary Policy, vol. 2A, ch. 2)'),
]
YEARS = list(range(2025, 1999, -1))


def ye_doc(y):
    ext = 'pdf' if y >= 2004 else 'aspx'
    return (f'year-end-{y}', f'{y} Year-End Report on the Federal Judiciary', 'Year-End Report' if y >= 2004 else 'Report',
            f'{SC}/publicinfo/year-end/{y}year-endreport.{ext}', f'Chief Justice {"John G. Roberts, Jr." if y >= 2005 else "William H. Rehnquist"}, December 31, {y}')


_last = [0.0]


def fetch(key, url):
    """The file's bytes, from the cache or the web (polite: one request every 2 seconds), or None."""
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, key + os.path.splitext(url.split('?')[0])[1].lower())
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    time.sleep(max(0, 2 - (time.time() - _last[0])))
    _last[0] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
            data = r.read()
    except Exception as e:  # a 403 or a timeout: report and skip, never work around it
        print(f'  skip {key}: {e}', flush=True)
        return None
    if len(data) < 1000 or (path.endswith('.pdf') and not data.startswith(b'%PDF')):
        print(f'  skip {key}: not a PDF ({len(data)} bytes)', flush=True)
        return None
    open(path, 'wb').write(data)
    return path


def clean(s):
    s = s.replace('\xa0', ' ').replace('­', '').replace('ﬁ', 'fi').replace('ﬂ', 'fl').replace('ﬀ', 'ff')
    return re.sub(r'\s+', ' ', s).strip()


def join_lines(lines):
    out = ''
    for t in lines:
        t = t.strip()
        if not t:
            continue
        if out.endswith('-') and re.match(r'^[a-z]', t) and re.search(r'[a-z]-$', out):
            out = out[:-1] + t          # a word broken across lines
        else:
            out = (out + ' ' + t) if out else t
    return clean(out)


def pdf_blocks(path):
    """[(kind, text)] for a PDF: 'h' heading, 'p' paragraph, 'n' footnote."""
    import pymupdf
    doc = pymupdf.open(path)
    pages = []
    sizes = collections.Counter()
    for page in doc:
        H = page.rect.height
        d = page.get_text('dict', flags=pymupdf.TEXTFLAGS_TEXT)
        blocks = []
        for b in d['blocks']:
            lines, spans = [], []
            for ln in b.get('lines', []):
                t = ''.join(s['text'] for s in ln['spans'])
                if t.strip():
                    lines.append(t)
                    spans.extend(s for s in ln['spans'] if s['text'].strip())
            if not lines:
                continue
            chars = sum(len(s['text'].strip()) for s in spans)
            size = sum(s['size'] * len(s['text'].strip()) for s in spans) / max(chars, 1)
            bold = sum(len(s['text'].strip()) for s in spans if s['flags'] & 16 or re.search(r'bold|black|heavy', s['font'], re.I)) >= 0.8 * chars
            y0, y1 = b['bbox'][1], b['bbox'][3]
            blocks.append({'lines': lines, 'size': round(size, 1), 'bold': bold, 'top': y1 < 0.08 * H, 'bottom': y0 > 0.92 * H})
            sizes[round(size, 1)] += chars
        pages.append(blocks)
    body = sizes.most_common(1)[0][0] if sizes else 11
    # running headers and footers: a short line at the top or bottom of the page that recurs (digits ignored) on 3+ pages
    edge = collections.Counter()
    for blocks in pages:
        for b in blocks:
            if b['top'] or b['bottom']:
                edge[re.sub(r'\d+', '#', join_lines(b['lines']).lower())] += 1
    out = []
    for blocks in pages:
        for b in blocks:
            t = join_lines(b['lines'])
            key = re.sub(r'\d+', '#', t.lower())
            if (b['top'] or b['bottom']) and (edge[key] >= 3 or re.fullmatch(r'[-–—\s]*(page )?[ivxlc\d]+( of \d+)?[-–—\s]*', t, re.I)):
                continue
            if re.fullmatch(r'[ivxlc\d]{1,4}', t, re.I):
                continue
            if b['size'] < body * 0.88 and not b['bold']:
                kind = 'n'
            elif (b['bold'] or b['size'] > body * 1.12) and len(t) < 160 and not t.endswith((',', ';')) and not (t.endswith('.') and len(t) > 90):
                kind = 'h'
            else:
                kind = 'p'
            # a paragraph cut by a page break or a column end carries on in lower case
            if out and kind == 'p' and out[-1][0] == 'p' and re.match(r'^[a-z(]', t) and not re.search(r'[.?!:;”")\]]$', out[-1][1]):
                out[-1] = ('p', join_lines([out[-1][1], t]))
                continue
            out.append((kind, t))
    return out


def html_blocks(path):
    """[(kind, text)] for one of the 2000-2003 Year-End Reports (supremecourt.gov web pages)."""
    h = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'(?is)<div[^>]+id="(?:pagemaindiv|mainbody|maincontent)[^"]*"[^>]*>(.*)', h)
    h = m.group(1) if m else h
    h = re.sub(r'(?is)<(script|style|nav|footer)\b.*?</\1>', ' ', h)
    out = []
    for tag, inner in re.findall(r'(?is)<(h[1-6]|p)\b[^>]*>(.*?)</\1>', h):
        t = clean(html.unescape(re.sub(r'<[^>]+>', ' ', inner)))
        if t:
            out.append(('h' if tag.lower().startswith('h') or (len(t) < 120 and re.fullmatch(r'(?is)\s*<(b|strong)>.*</(b|strong)>\s*', inner)) else 'p', t))
    return out


def blocks_for(key, url, expect):
    path = fetch(key, url)
    if not path:
        return None
    b = pdf_blocks(path) if path.endswith('.pdf') else html_blocks(path)
    if path.endswith('.pdf'):
        import pymupdf
        text = clean(' '.join(pg.get_text() for pg in pymupdf.open(path)))   # headers included: a title may be only there
    else:
        text = ' '.join(t for _, t in b)
    if expect.lower() not in text.lower() or len(text.split()) < 300:
        print(f'  skip {key}: the text does not look like the document ({len(text.split())} words)', flush=True)
        return None
    return b


def finish(b, title, date, url):
    """A part's blocks: a source line first, the title heading dropped where it repeats the part's name, notes last."""
    body = [[k, t] for k, t in b if k != 'n']
    notes = [['p', t] for k, t in b if k == 'n']
    while body and body[0][0] == 'h' and (body[0][1].lower().strip(' .') in title.lower() or len(body[0][1]) < 4):
        body.pop(0)
    out = [['p', f'{title} · {date}']] + body
    if notes:
        out += [['h', 'Notes']] + notes
    return out


def split_long(name, b, limit=16000):
    """A part over the limit splits at its headings."""
    if sum(len(x[1].split()) for x in b) <= limit:
        return [(name, b)]
    parts, cur, w, k = [], [], 0, 1
    for x in b:
        if x[0] == 'h' and w > limit * 0.6 and cur:
            parts.append(cur)
            cur, w = [], 0
        cur.append(x)
        w += len(x[1].split())
    parts.append(cur)
    return [(f'{name} ({i} of {len(parts)})', p) for i, p in enumerate(parts, 1)] if len(parts) > 1 else [(name, b)]


SMALL = {'a', 'an', 'and', 'as', 'at', 'by', 'for', 'from', 'in', 'of', 'on', 'or', 'the', 'to', 'with'}


def part_name(t):
    """'PART III. JURISDICTION ON WRIT OF CERTIORARI' -> 'Part III. Jurisdiction on Writ of Certiorari'"""
    w = re.sub(r'\s+', ' ', t).strip().split(' ')
    out = []
    for i, x in enumerate(w):
        if re.fullmatch(r'[IVX]+\.?', x) and i == 1:
            out.append(x)
        elif x.lower() in SMALL and i > 2:
            out.append(x.lower())
        else:
            out.append(x[:1].upper() + x[1:].lower())
    return ' '.join(out)


def rules():
    key, title, expect, url, date = RULES
    b = blocks_for(key, url, expect)
    if not b:
        return None
    # the text starts at Part I (after the table of contents) and ends before the index
    start = next((i for i, (k, t) in enumerate(b) if re.match(r'^PART I\b\.?', t) and i > 0 and not re.search(r'\.{4,}|\s\d+$', t)
                  and any(re.match(r'^Rule 1\b', x[1]) for x in b[i + 1:i + 6])), None)
    if start is not None:
        b = b[start:]
    end = next((i for i, (k, t) in enumerate(b) if k == 'h' and re.fullmatch(r'INDEX', t.strip())), None)
    if end:
        b = b[:end]
    # "Rule 10" and its title as one heading
    merged = []
    for k, t in b:
        if merged and merged[-1][0] == 'h' and re.fullmatch(r'Rule \d+\.?', merged[-1][1]) and k == 'h':
            merged[-1] = ('h', merged[-1][1].rstrip('.') + '. ' + t)
            continue
        merged.append((k, t))
    parts, cur, name = [], [], 'Rules of the Supreme Court'
    for k, t in merged:
        if k == 'h' and re.match(r'^PART [IVX]+\b', t):
            if cur:
                parts.append((name, cur))
            name, cur = part_name(t), []
            continue
        cur.append([k if k != 'n' else 'p', t])
    if cur:
        parts.append((name, cur))
    parts[0] = (parts[0][0], [['p', f'{title} · {date}']] + parts[0][1])
    out = []
    for n, p in parts:
        out.extend((x, y, {'src': {'name': title, 'url': url}}) for x, y in split_long(n, p))
    return write_book({'id': 'scotus-rules', 'title': title, 'author': 'Supreme Court of the United States', 'year': '2026',
                       'src': 'https://www.supremecourt.gov/FilingAndRules/Rules_Guidance.aspx', 'srcName': 'Supreme Court of the United States',
                       'license': LICENSE, 'corner': '', 'shelf': 'court'}, out)


def collection(bid, title, author, year, docs, about):
    out = []
    for key, name, expect, url, date in docs:
        b = blocks_for(key, url, expect)
        if not b:
            continue
        for n, p in split_long(name, finish(b, name, date, url)):
            out.append((n, p, {'src': {'name': name, 'url': url}}))
    if not out:
        print(f'{bid}: nothing downloaded, not written', flush=True)
        return None
    return write_book({'id': bid, 'title': title, 'author': author, 'year': year, 'src': about,
                       'srcName': 'Supreme Court of the United States', 'license': LICENSE, 'corner': '', 'shelf': 'court'}, out)


BOOKS = {
    'scotus-rules': rules,
    'scotus-guides': lambda: collection('scotus-guides', 'Guides to Practice Before the Supreme Court', "The Clerk's Office, Supreme Court of the United States",
                                        '2024–2026', GUIDES, 'https://www.supremecourt.gov/FilingAndRules/Rules_Guidance.aspx'),
    'judicial-conduct': lambda: collection('judicial-conduct', 'Codes of Conduct for Federal Judges', 'Supreme Court of the United States and the Judicial Conference',
                                           '2019–2023', CONDUCT, 'https://www.supremecourt.gov/about/Code-of-Conduct-for-Justices.aspx'),
    'year-end-reports': lambda: collection('year-end-reports', 'Year-End Reports on the Federal Judiciary', 'The Chief Justice of the United States',
                                           '2000–2025', [ye_doc(y) for y in YEARS], 'https://www.supremecourt.gov/publicinfo/year-end/year-endreports.aspx'),
}


def check(only):
    docs = ([RULES] if 'scotus-rules' in only else []) + (GUIDES if 'scotus-guides' in only else []) + \
           (CONDUCT if 'judicial-conduct' in only else []) + ([ye_doc(y) for y in YEARS] if 'year-end-reports' in only else [])
    for key, name, expect, url, date in docs:
        b = blocks_for(key, url, expect)
        if not b:
            continue
        c = collections.Counter(k for k, _ in b)
        print(f'{key}: {sum(len(t.split()) for _, t in b):,} words, {c["p"]} paragraphs, {c["h"]} headings, {c["n"]} notes')
        for k, t in b[:12]:
            print(f'   {k} {t[:110]}')
        print('   headings:', ' | '.join(t[:50] for k, t in b if k == 'h')[:900])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    only = args or list(BOOKS)
    if '--check' in sys.argv:
        return check(only)
    idx_path = 'docs/data/lib-index.js'
    s = open(idx_path, encoding='utf-8').read()
    index = {x['id']: x for x in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))}
    for k in only:
        e = BOOKS[k]()
        if e:
            index[k] = dict(e, shelf='court')
    open(idx_path, 'w', encoding='utf-8').write('window.LIB_INDEX=' + json.dumps(list(index.values()), ensure_ascii=False, separators=(',', ':')) + ';')


if __name__ == '__main__':
    main()
