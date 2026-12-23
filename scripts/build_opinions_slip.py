"""Integrated opinions for the Terms after the Caselaw Access Project's data (2014-2025), from the Court's own preliminary-print PDFs.

CourtListener's token allows only 125 requests a day (courtlistener_daily.py uses most of them), so the text comes from
supremecourt.gov: the PDF the site already links as each case's slip opinion (scotus.js "pdf", /opinions/<yy>pdf/<vol>us<part>r<n>_xxxx.pdf).
supremecourt.gov answers scripts normally; requests are spaced at least 1.5 s apart. U.S. government opinions are public domain.
Shards go to data/raw/op_r2/ (same as build_opinions_r2.py) and are uploaded to R2 by that script's --upload.
Since Dec 18 2026 the targets also include 2014+ cases in volumes 573 on (1-572 are the Caselaw Access Project's) whose
linked PDF is the bound U.S. Reports volume's own per-case PDF
(Library of Congress tile.loc.gov usrep, or GovInfo USREPORTS-<vol>-<page>.pdf): same typesetting as the preliminary print, without
the watermark; a tile.loc.gov link is fetched from GovInfo's copy of the same PDF. Each host is fetched at its robots.txt Crawl-delay (at least 1.5 s); a robots Disallow or a 401/403/429 stops the run.

  python scripts/build_opinions_slip.py --fetch   cache the PDFs (data/raw/slip_pdf/<id with / as _>.pdf), resumable
  python scripts/build_opinions_slip.py --build   read by page layout (pdf_layout.py, needs PyMuPDF; without it pdftotext -raw) -> data/raw/op_r2/<id>.js (resumable; --force redoes)
  python scripts/build_opinions_slip.py --one ID PDF [FIRST LAST]   read one case from a PDF (or from those pages of a whole volume) into
                                                  data/opinions_from_print/, for a case whose text elsewhere lacks an opinion (Ramos,
                                                  American Legion, Gundy); opinion_text_job.py --split puts those files on R2
  python scripts/build_opinions_slip.py --all     fetch, build, then build_opinions_r2.py --upload; run it detached
Run from the repo root.

pdf_layout.py reads the page as printed (type size, indents, superscripts, glyph widths), so the notes below on ligatures, short
lines and glued note numbers apply only to the older pdftotext reading, kept for PDFs it cannot read.

The PDFs carry a diagonal "Page Proof Pending Publication" watermark that garbles one text line where it crosses a line in normal reading
order; "-raw" (content-stream order) keeps every line intact. The PDF font drops the "i"/"l" of fi/fl ligatures ("frearm", "confict"):
fix_ligatures() puts them back where the result is a word seen in the existing opinion text. Paragraph breaks are not marked in raw
text, so a short line ending a sentence ends a paragraph. Italics and block quotes are not recoverable; footnotes are anchored by their
glued number ("sentence.1 Next").
"""
import collections, glob, json, os, re, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_opinions as b  # noqa: E402

PDFS = 'data/raw/slip_pdf'
OUT = 'data/raw/op_r2'
SRC = "Supreme Court of the United States preliminary print (supremecourt.gov), public domain"
SRC_LOC = "United States Reports, bound volume (Library of Congress), public domain"
SRC_GOV = "United States Reports, bound volume (GovInfo), public domain"
SRCS = (SRC, SRC_LOC, SRC_GOV)
PDF_RX = re.compile(r'https://www\.supremecourt\.gov/opinions/\d+pdf/[^#]+\.pdf$'
                    r'|https://tile\.loc\.gov/storage-services/service/ll/usrep/usrep\d{3}/usrep\d{6}/usrep\d{6}\.pdf$'
                    r'|https://www\.govinfo\.gov/content/pkg/USREPORTS-\d{3}/pdf/USREPORTS-\d{3}-\d{1,4}\.pdf$')


def src_of(url):
    return SRC_LOC if 'tile.loc.gov' in url else SRC_GOV if 'govinfo.gov' in url else SRC


def fetch_url(url):
    """Where the PDF is downloaded from. GovInfo serves the same bound-volume per-case PDFs as the Library of Congress
    (USREPORTS-578-403.pdf = usrep578403.pdf), so a tile.loc.gov link is fetched from GovInfo: one host and one robots.txt for
    every bound volume (the Duet cloud can reach govinfo.gov but not tile.loc.gov)."""
    m = re.match(r'https://tile\.loc\.gov/storage-services/service/ll/usrep/usrep(\d{3})/usrep\d{3}(\d{3})/usrep\d{6}\.pdf$', url)
    return f'https://www.govinfo.gov/content/pkg/USREPORTS-{m.group(1)}/pdf/USREPORTS-{m.group(1)}-{int(m.group(2))}.pdf' if m else url
UA = 'LexConstitutio/1.0 (static site build)'


def have_ids():
    s = open('docs/data/op-index.js', encoding='utf-8').read()
    d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    return set(d['ids']) | set(d.get('r2', []))


def protected():
    """ids that already have a Caselaw Access Project shard (in docs/data/op/ or on R2): never replaced by this script."""
    s = open('docs/data/op-index.js', encoding='utf-8').read()
    d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    out = set(d['ids'])
    for i in d.get('r2', []):
        f = f"{OUT}/{i.replace('/', '_')}.js"
        if not os.path.exists(f) or not any(x in open(f, encoding='utf-8').read(400) for x in SRCS):
            out.add(i)
    return out


def targets(force=False):
    have = protected()
    out = []
    for c in b.load_js('docs/data/scotus.js', 'cases'):
        u = c.get('pdf') or ''
        uv = b.us_cite_of(c)
        if src_of(u) != SRC and uv and uv[0] <= 572:      # bound volumes 1-572 are the Caselaw Access Project's (build_opinions_r2.py)
            continue
        if int(c['y']) >= 2014 and c['id'] not in have and PDF_RX.match(u):
            out.append((c, u))
    return out


_robots = {}


def polite(u):
    """(allowed, delay seconds) for this URL from its host's robots.txt, read once per run; unreadable robots: allowed, 1.5 s."""
    import urllib.parse, urllib.robotparser
    host = urllib.parse.urlsplit(u).netloc
    if host not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://{host}/robots.txt', headers={'User-Agent': UA}), timeout=30) as r:
                rp.parse(r.read().decode('utf-8', 'replace').splitlines())
        except Exception:
            rp = None
        _robots[host] = rp
    rp = _robots[host]
    if rp is None:
        return True, 1.5
    return rp.can_fetch(UA, u), max(1.5, float(rp.crawl_delay(UA) or 0))


MIRROR = 'https://opinions.lexconstitutio.com/scotus/'
_mir = None


def mirrored():
    """paths of the supremecourt.gov PDFs already copied to R2 (mirror_pdfs.py)"""
    global _mir
    if _mir is None:
        s = open('docs/data/pdf_mirror.js', encoding='utf-8').read()
        _mir = set(json.loads(s[s.index('{'):s.rindex('}') + 1])['p'])
    return _mir


def do_fetch():
    os.makedirs(PDFS, exist_ok=True)
    tg = targets()
    n = 0
    for c, u in tg:
        dest = f"{PDFS}/{c['id'].replace('/', '_')}.pdf"
        if os.path.exists(dest) and os.path.getsize(dest) > 2000:
            continue
        m = re.match(r'https://www\.supremecourt\.gov/(.+)$', u)
        if m and m.group(1) in mirrored():        # the site's own copy of the Court's PDF
            u, ok, delay = MIRROR + m.group(1), True, 0
        else:
            u = fetch_url(u)
            ok, delay = polite(u)
        if not ok:
            raise SystemExit(f'robots.txt disallows {u}; stopping (do not work around it)')
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=90) as r:
                data = r.read()
        except Exception as e:
            print('fetch failed', c['id'], getattr(e, 'code', e), flush=True)
            if getattr(e, 'code', 0) in (401, 403, 429):
                raise SystemExit(f'{u.split("/")[2]} refused the request; stopping (do not work around it)')
            time.sleep(delay)
            continue
        if not data.startswith(b'%PDF'):
            print('not a PDF', c['id'], u, flush=True)
            time.sleep(delay)
            continue
        open(dest, 'wb').write(data)
        n += 1
        time.sleep(delay)
    print('fetched', n, 'of', len(tg), 'targets', flush=True)


# ---------------------------------------------------------------- text repair
_vocab = None


def vocab():
    global _vocab
    p = 'data/raw/op_vocab.json'
    if _vocab is None:
        if os.path.exists(p):
            _vocab = json.load(open(p))
        else:
            cnt = collections.Counter()
            for f in glob.glob('docs/data/op/*.js') + glob.glob('data/raw/op_r2/*.js'):
                cnt.update(re.findall(r"[A-Za-z]{2,}", open(f, encoding='utf-8').read()))
            _vocab = {w: n for w, n in cnt.items() if n >= 3}
            os.makedirs(os.path.dirname(p), exist_ok=True)
            json.dump(_vocab, open(p, 'w'))
    return _vocab


_hyph = None


def hyphens():
    """counts of hyphenated pairs ("self-incrimination") in the site's opinions"""
    global _hyph
    p = 'data/raw/op_vocab_hyphen.json'
    if _hyph is None:
        if os.path.exists(p):
            _hyph = json.load(open(p))
        else:
            cnt = collections.Counter()
            for f in glob.glob('docs/data/op/*.js') + glob.glob('data/raw/op_r2/*.js'):
                cnt.update(re.findall(r"(?<![a-z-])[a-z]+-[a-z]+(?![a-z-])", open(f, encoding='utf-8').read().lower()))
            _hyph = {w: n for w, n in cnt.items() if n >= 3}
            json.dump(_hyph, open(p, 'w'))
    return _hyph


def join_break(w1, w2):
    """'prop-' at a line end, 'erty' on the next line, in a PDF that prints both kinds of hyphen alike: True for a broken word,
    False for a compound that keeps its hyphen ('self-' 'incrimination')."""
    V, a, c = vocab(), w1.lower(), w2.lower()
    j = V.get(a + c, 0) + V.get(a.capitalize() + c, 0)
    h = hyphens().get(a + '-' + c, 0)
    if h >= 3 and h * 3 >= j:
        return False
    if j >= 2:
        return True
    return not (V.get(a, 0) >= 50 and V.get(c, 0) >= 50)


def fix_word(w):
    V = vocab()
    if w in V or len(w) < 2 or 'f' not in w.lower():
        return w
    pos = [i for i, ch in enumerate(w) if ch == 'f']
    if len(pos) > 3:
        return w
    best, bn = None, 0
    for mask in range(1, 3 ** len(pos)):
        m, cand, last = mask, [], 0
        for i in pos:
            m, d = divmod(m, 3)
            cand.append(w[last:i + 1] + ('', 'i', 'l')[d])
            last = i + 1
        cand = ''.join(cand) + w[last:]
        n = V.get(cand, 0)
        if n > bn:
            best, bn = cand, n
    return best or w


_parts = {}


def _part(s):
    """how often words containing s occur (for half a word broken at a line end)"""
    s = s.lower()
    if s not in _parts:
        _parts[s] = sum(n for w, n in vocab().items() if s in w.lower())
    return _parts[s]


def spell_ligatures(w, wide):
    """w: a word as the PDF reports it, where the f at each index in `wide` is a ligature glyph (fi or fl; after another f, ffi
    or ffl). Returns {index: 'i' or 'l'}: the spelling seen most often in the site's opinions; "fi" when neither is on record."""
    V = vocab()
    w0 = w.replace('\xad', '')
    at = [i - w[:i].count('\xad') for i in wide]
    half = w.endswith('\xad')
    best, bn = None, 0
    for mask in range(2 ** len(at)):
        ch = list(w0)
        for b_, i in enumerate(at):
            ch[i] += 'l' if mask >> b_ & 1 else 'i'
        cand = ''.join(ch)
        n = _part(cand) if half else V.get(cand, 0) + V.get(cand.lower(), 0) + V.get(cand.capitalize(), 0)
        if n > bn:
            best, bn = mask, n
    if best is None:
        n = [_part(''.join(c + ('il'[k] if i in at else '') for i, c in enumerate(w0))) for k in (0, 1)]
        best = (1 << len(at)) - 1 if n[1] > n[0] else 0
    return {i: 'l' if best >> b_ & 1 else 'i' for b_, i in enumerate(wide)}


FLED_NOT = {'from', 'to', 'the', 'after', 'when', 'before', 'into', 'across', 'in', 'with', 'for', 'and', 'as', 'at', 'on'}


def fix_ligatures(t):
    t = re.sub(r"[A-Za-z]+", lambda m: fix_word(m.group(0)), t)
    t = re.sub(r"\bfled\b(?= (?!(?:%s)\b))" % '|'.join(FLED_NOT), 'filed', t)
    return re.sub(r"\bFled\b", 'Filed', t)


# ---------------------------------------------------------------- parsing
TITLE = re.compile(r"^(Opinion of the Court|Per Curiam|PER CURIAM|Syllabus|Appendix[^\n]*|Opinion of [A-Z][^\n]*|"
                   r"(?:[A-Z][\w’'.-]+ )*[A-Z][\w’'.-]+, (?:C\. )?J\.,?(?: (?:concurring|dissenting|joined)[^\n]*)?)$")
HEAD_CAPS = re.compile(r"^(\d{1,4}) ([A-Z][A-Za-z0-9 .,'’&()/-]{5,})$")
AUTH = re.compile(r"^(?:Chief Justice|Justice) [A-Z][^.]{2,260}?(?:, |\. )?(delivered|announced|concurring|dissenting|filed)\b[^\n]*?\.$", re.I)
HEAD_LINE = re.compile(r"^(?:[IVX]{1,5}|[A-Z])$")
STARS = re.compile(r'^\*(?: \*)+$')   # "* * *" section break, a paragraph of its own (Dec 18 2026: it was taken for
# the first page's counsel footnote and the rest of that page was dropped)
SLUG = re.compile(r'^\d{3}US\d+ Unit: \$U\d+ \[')   # typesetter's proof slug
CITE_AS = re.compile(r"^(?:\(Slip Opinion\) )?Cite as: (\d+) U\. ?S\. (\d+|_+) ")


def kind_of(s):
    s = s.lower()
    if 'delivered the opinion' in s or 'announced the judgment' in s:
        return 'majority'
    if 'dissenting' in s and 'concurring' in s:
        return 'part'
    if 'dissenting' in s:
        return 'dissent'
    return 'concurrence'


class P:
    def __init__(self):
        self.t, self.stars, self.notes = '', [], []
        self.ital, self.flag = [], 0

    def text(self):
        return self.t


def parse_pdf(pdf):
    return parse_raw(subprocess.run(['pdftotext', '-q', '-raw', '-enc', 'UTF-8', pdf, '-'], capture_output=True).stdout.decode('utf-8', 'replace'))


def parse_raw(raw):
    """pdftotext -raw text -> (volume, first page, opinions) or None."""
    lines = [l.strip() for l in raw.replace('\f', '\n').split('\n')]
    # some preliminary prints keep the typesetter's slug ("601US1 Unit: $U10 [04-23-24 11:29:10]PAGESPGT: OPINBX") and the
    # watermark between the page number and the running head: drop both so the page-head rules below see adjacent lines
    lines = [l for l in lines if l != 'Page Proof Pending Publication' and not SLUG.match(l)]
    vol = first = None
    # events: ('P', page) | ('L', text)
    ev, page, i = [], None, 0
    while i < len(lines):
        l = lines[i]
        if not l or l == 'Page Proof Pending Publication' or re.match(r'^_{5,}$', l):
            i += 1
            continue
        m = CITE_AS.match(l)
        if l.startswith('(Slip Opinion)'):            # running head of a bare slip opinion
            if m and vol is None:
                vol, first = m.group(1), None
            i += 1
            if i < len(lines) and TITLE.match(lines[i]):
                i += 1
            continue
        if m and vol is None:
            vol, first = m.group(1), (int(m.group(2)) if m.group(2).isdigit() else None)   # None: unpaginated slip
        mp = re.match(r'^Cite as: .*\(\d{4}\) (\d{1,4})$', l)       # page number at the end of the "Cite as" line
        if mp:
            ev.append(('P', int(mp.group(1)) if first else None))
            i += 2 if i + 1 < len(lines) and TITLE.match(lines[i + 1]) else 1
            continue
        if re.match(r'^\d{1,4}$', l) and i + 1 < len(lines) and lines[i + 1].startswith('Cite as:'):
            m2 = CITE_AS.match(lines[i + 1])
            if m2 and vol is None:
                vol, first = m2.group(1), (int(m2.group(2)) if m2.group(2).isdigit() else None)
            ev.append(('P', int(l) if first else None))
            j = i + 2
            if j < len(lines) and TITLE.match(lines[j]):
                j += 1
            i = j
            continue
        if re.match(r'^\d{1,4}$', l) and i + 2 < len(lines) and TITLE.match(lines[i + 2]) and lines[i + 1] and \
                sum(ch.isupper() for ch in lines[i + 1]) > 0.6 * sum(ch.isalpha() for ch in lines[i + 1]):
            ev.append(('P', int(l) if first else None))   # even-page head split over lines: "212" / "WILKINSON v. GARLAND" / title
            i += 3
            continue
        m = HEAD_CAPS.match(l)
        if m and sum(ch.isupper() for ch in l) > 0.6 * sum(ch.isalpha() for ch in l):
            j = i + 1
            while j < len(lines) and (not lines[j] or (lines[j].isupper() and len(lines[j]) < 70)):
                j += 1
            if j < len(lines) and TITLE.match(lines[j]):
                ev.append(('P', int(m.group(1)) if first else None))
                i = j + 1
                continue
        if TITLE.match(l) and l not in ('Syllabus',) and not l.startswith('Appendix'):
            if i > 0 and (lines[i - 1].startswith('Cite as:') or HEAD_CAPS.match(lines[i - 1]) or lines[i - 1].isupper()):
                i += 1
                continue
        ev.append(('L', l))
        i += 1
    if vol is None:    # one- or two-page opinions have no "Cite as" lines: the cover page gives volume and page
        mv = re.search(r'Volume (\d+) U\. ?S\.', raw)
        mp_ = re.search(r'Pages? (\d+)', raw)
        if not (mv and mp_):
            return None
        vol, first = mv.group(1), int(mp_.group(1))
    # split into page chunks to peel footnotes off the bottom of each page
    chunks, cur = [], [None, []]
    for k, v in ev:
        if k == 'P':
            chunks.append(cur)
            cur = [v, []]
        else:
            cur[1].append(v)
    chunks.append(cur)
    # find the start of the Court's opinion (after the syllabus and counsel lines)
    flat = [(ci, li) for ci, (pg, ls) in enumerate(chunks) for li in range(len(ls))]
    start = None
    for ci, li in flat:
        s = chunks[ci][1][li]
        if re.match(r'^(?:Chief Justice|Justice) [A-Z][\w’\'.-]+ (?:delivered|announced)\b', s, re.I) or re.match(r'^(?:PER CURIAM|Per Curiam)\.$', s):
            start = (ci, li)
            if s.upper().startswith('PER CURIAM') or True:
                break
    if start is None:
        return None
    ops = []
    state = {'op': None, 'fn': 1, 'W': None}
    allw = sorted(len(s) for pg, ls in chunks for s in ls if len(s) > 30)
    W = allw[int(len(allw) * 0.9)] if allw else 60
    cur_op = None

    def new_op(label):
        nonlocal cur_op
        if re.match(r'^[A-Z]{3,} ', label):
            label = re.sub(r'\b([A-Z])([A-Z]{2,})\b', lambda m: m.group(1) + m.group(2).lower(), label)
        cur_op = {'k': kind_of(label), 'a': b.author_label(label), 'paras': [], 'fn': [], 'nextfn': 1, 'buf': [], 'pend': []}
        ops.append(cur_op)

    def flush():
        o = cur_op
        if o and o['buf']:
            o['paras'].append((o['buf'][:], o['pend'][:]))
        if o:
            o['buf'], o['pend'] = [], []

    def add_line(s, pg_stars):
        o = cur_op
        if HEAD_LINE.match(s) or STARS.match(s) or (len(s) < 70 and re.match(r'^[IVX]+\.? ', s)):
            flush()
            o['buf'].append(s)
            o['pend'].extend((0, p) for p in pg_stars)
            flush()
            return
        if o['buf'] and re.search(r'[A-Za-z]-$', o['buf'][-1]) and s[:1].islower():
            o['buf'][-1] = o['buf'][-1][:-1]
            o['buf'].append('\x00' + s)       # joined to the hyphenated stub (vocab check at the end)
        else:
            o['buf'].append(s)
        for p in pg_stars:
            o['pend'].append((len(o['buf']) - 1, p))   # star before this line
        if len(s) < 0.83 * W and re.search(r'[.?!:][”"’)\]]*$', s):
            flush()

    ci0, li0 = start
    first_line = chunks[ci0][1][li0]
    if not AUTH.match(first_line) and re.search(r'(delivered|announced)', first_line, re.I):   # author line wraps
        first_line = join_fn(chunks[ci0][1][li0:li0 + 2])
        li0 += 1
    new_op(first_line)
    for ci in range(ci0, len(chunks)):
        pg, ls = chunks[ci]
        li = li0 + 1 if ci == ci0 else 0
        # footnotes at the bottom of the page
        body, fns, n_exp = [], [], cur_op['nextfn']
        mode = False
        seg = ls[li:]
        for si, s in enumerate(seg):
            if AUTH.match(s) and not mode:
                pass
            if re.match(r'^\d{1,2}$', s) and int(s) == n_exp and si + 1 < len(seg) and seg[si + 1][:1].isupper() and \
                    re.search(r'(?<=[a-z.,;:”’)\]])%d(?=\s|$)' % n_exp, ' '.join(body)):
                seg[si + 1] = s + ' ' + seg[si + 1]   # proof prints set the number on its own line: "1" / "This second step ..."
                continue
            if s.startswith('*') and not mode and not STARS.match(s):   # counsel footnote on the first page (not opinion text)
                mode = True
                fns.append([None, []])
                continue
            m = re.match(r'^(\d{1,2}) (?=\S)', s)
            if m and int(m.group(1)) == n_exp and re.search(r'(?<![\d(§])%d(?=\s|$)' % n_exp, ' '.join(body)):
                fns.append([n_exp, [s[m.end():]]])
                n_exp += 1
                mode = True
            elif mode:
                fns[-1][1].append(s)
            else:
                body.append(s)
        cur_op['nextfn'] = n_exp
        stars = [pg] if pg else []
        pending_stars = stars
        k = 0
        # author lines (up to three wrapped lines) start a new opinion
        while k < len(body):
            s = body[k]
            if re.match(r'^(?:Chief Justice|Justice) ', s, re.I):
                for take in (1, 2, 3):
                    cand = join_fn(body[k:k + take])
                    if AUTH.match(cand) and re.search(r'(concurring|dissenting|delivered|announced)', cand, re.I):
                        flush()
                        new_op(cand)
                        k += take
                        break
                else:
                    cand = None
                if cand and AUTH.match(cand):
                    continue
            add_line(s, pending_stars)
            pending_stars = []
            k += 1
        if pending_stars:                       # a page with only footnotes/headings: carry the star to the next line
            cur_op.setdefault('carry', []).extend(pending_stars)
        for n, fl in fns:
            if n is None:
                continue
            cur_op['fn'].append((n, join_fn(fl), len(cur_op['paras']), None))
    flush()
    return vol, first, ops


def join_fn(lines):
    ls = [(('\x00' + s) if i and re.search(r'[A-Za-z]-$', lines[i - 1]) and s[:1].islower() else s) for i, s in enumerate(lines)]
    out = []
    for i, s in enumerate(ls):
        if s.startswith('\x00'):
            out[-1] = out[-1][:-1]
        out.append(s)
    return finish_text([x for x in ls], [])[0]


def finish_text(p_lines, pend):
    """Join the lines of one paragraph (vocab-checked dehyphenation) and return text plus star offsets."""
    V = vocab()
    t, offs = '', {}
    for i, s in enumerate(p_lines):
        offs[i] = len(t) + (1 if t and not s.startswith('\x00') else 0)
        if s.startswith('\x00'):
            a, bb = t[:-0] if False else t, s[1:]
            w1 = re.search(r"([A-Za-z]+)$", a)
            w2 = re.match(r"([A-Za-z]+)", bb)
            joined = (w1.group(1) + w2.group(1)) if w1 and w2 else ''
            hyph = (w1.group(1) + '-' + w2.group(1)) if w1 and w2 else ''
            if joined and (len(w1.group(1)) <= 3 and V.get(hyph, 0) < 3 or V.get(joined, 0) >= 3 or V.get(fix_word(joined), 0) >= 3 or V.get(joined.lower(), 0) >= 3) or not hyph:
                t = a + bb
            else:
                t = a + '-' + bb
            offs[i] = len(a) - (len(w1.group(1)) if w1 else 0)
        else:
            t = (t + ' ' + s) if t else s
    return t, [[offs.get(i, 0), p] for i, p in pend]


def build_layout(c, pdf, lk):
    """The case read by page layout (pdf_layout.py): (volume, first page, shard opinions), or None when the PDF is set in a way it
    does not know. Paragraphs, block quotes, italics, notes and page numbers come from the print."""
    try:
        import pdf_layout
    except ImportError:
        print('PyMuPDF is not installed (pip install pymupdf): reading the PDF without its layout', flush=True)
        return None
    uv = b.us_cite_of(c)
    r = pdf_layout.parse(pdf, spell_ligatures, join_break, cite=(int(uv[0]), int(uv[1])) if uv and str(uv[1]).isdigit() else None)
    if not r or r[0] is None:
        return None
    vol, first, ops = r
    year = int((c.get('dec') or '0')[:4]) or None
    out = []
    for o in ops:
        if not o['p']:
            continue
        ps = [[t, st, nn, it, lk.find(t, year, c['id']), fl] for t, st, nn, it, fl in o['p']]
        fn = [[lab, [[t, [], [], it, lk.find(t, year, c['id']), fl] for t, it, fl in fps]] for lab, fps in o['fn']]
        out.append({'k': o['k'], 'a': b.author_label(o['label']), 'p': ps, 'fn': fn})
    return vol, first, out


def build_case(c, vol, first, ops, lk):
    year = int((c.get('dec') or '0')[:4]) or None
    out = []
    for o in ops:
        paras = o['paras']
        if not paras:
            continue
        fnmap, fnlist = {}, []
        plist = []
        for t_lines, pend in paras:
            t, stars = finish_text(t_lines, pend)
            plist.append([t, stars])
        # texts: ligature repair, then footnote anchors
        fixed = []
        for t, stars in plist:
            ft = fix_ligatures(t)
            if len(ft) != len(t):    # offsets shift when letters are inserted; recompute star offsets proportionally by word count
                new = []
                for off, pg in stars:
                    new.append([len(fix_ligatures(t[:off])), pg])
                stars = new
            fixed.append([ft, stars])
        # footnotes: anchor each by the first glued marker after the expected position
        pj, notes_all = [], [[] for _ in fixed]
        fns = []
        used = 0
        for n, ftxt, after_idx, _ in o['fn']:
            pat = re.compile(r'(?<=[a-z.,;:”’)\]])%d(?=\s|$)' % n)
            idx = None
            for pi in range(min(after_idx, len(fixed) - 1), -1, -1):
                m = None
                for mm in pat.finditer(fixed[pi][0]):
                    m = mm
                if m and pi >= max(0, after_idx - 2):
                    idx = (pi, m)
                    break
            fnp = b_para(fix_ligatures(ftxt), lk, year, c['id'])   # ftxt is already joined
            if idx:
                pi, m = idx
                notes_all[pi].append((m.start(), len(fns), m.end()))
                fns.append([str(n), [fnp]])
            else:
                fns.append([str(n), [fnp]])
        for pi, (t, stars) in enumerate(fixed):
            notes = sorted(notes_all[pi])
            # drop the glued digits from the text; shift later offsets
            s2, shift, nn, st = t, 0, [], [list(x) for x in stars]
            for st_, fi, en in notes:
                ln = en - st_
                a = st_ - shift
                s2 = s2[:a] + s2[a + ln:]
                for x in st:
                    if x[0] > a:
                        x[0] -= min(ln, x[0] - a)
                nn.append([a, fi])
                shift += ln
            q = P()
            q.t, q.stars = s2, st
            pj.append([s2, st, nn, [], lk.find(s2, year, c['id']), 0])
        out.append({'k': o['k'], 'a': o['a'], 'p': pj, 'fn': fns})
    return out


def b_para(t, lk, year, cid):
    return [t, [], [], [], lk.find(t, year, cid), 0]


def one_line_ruling(ops):
    """An affirmance by an equally divided Court or a dismissal as improvidently granted has no opinion, only the one-line
    judgment; in a bound volume the counsel and amicus lines around it can still pass the length test (579 U.S. 547)."""
    return len(ops) == 1 and bool(ops[0]['p']) and bool(re.match(
        r'^The (?:judgment is affirmed by an equally divided Court|writ of certiorari is dismissed as improvidently granted)\.',
        ops[0]['p'][0][0]))


PRINT = 'data/opinions_from_print'


def tidy_one(ops, page):
    """A short per curiam: the page number at the foot of its first page is not a paragraph, and the next opinion's caption is not its end."""
    for o in ops:
        for i in range(len(o['p']) - 2, 0, -1):
            if o['p'][i][0] == str(page) and not re.search(r'[.?!:][”"’)]*$', o['p'][i - 1][0]):
                x, y = o['p'][i - 1], o['p'][i + 1]
                n = len(x[0]) + 1
                marks = lambda q: [[m[0] + n, *m[1:]] for m in q]                # noqa: E731
                spans = lambda q: [[m[0] + n, m[1] + n, *m[2:]] for m in q]      # noqa: E731
                o['p'][i - 1:i + 2] = [[x[0] + ' ' + y[0], x[1] + (marks(y[1]) or [[n, str(page + 1)]]), x[2] + marks(y[2]), x[3] + spans(y[3]), x[4] + spans(y[4]), *x[5:]]]
        at = next((i for i, q in enumerate(o['p']) if q[0].endswith('SUPREME COURT OF THE UNITED STATES')), None)
        if at is not None and re.match(r'Nos?\. .*Decided', o['p'][-1][0]):
            o['p'][at][0] = o['p'][at][0][:-len('SUPREME COURT OF THE UNITED STATES')].strip()
            del o['p'][at + 1:]
    return ops


def do_one(cid, path, first=None, last=None):
    c = next(c for c in b.load_js('docs/data/scotus.js', 'cases') if c['id'] == cid)
    if first:
        import tempfile
        import pymupdf
        part = pymupdf.open()
        part.insert_pdf(pymupdf.open(path), from_page=int(first) - 1, to_page=int(last) - 1)
        path = os.path.join(tempfile.mkdtemp(), 'case.pdf')
        part.save(path)
    vol, page, ops = build_layout(c, path, b.Linker())
    ops = tidy_one(ops, page)
    src = src_of(fetch_url(c.get('pdf') or ''))
    m = re.match(r'(\d+) U\.S\. (\d+)$', c.get('citUS') or c.get('cit') or '')
    if not page and m and m.group(1) == str(vol):   # a slip opinion, numbered from 1: its cite is the case list's, and it has no page numbers
        page, src = int(m.group(2)), SRC.replace('preliminary print', 'slip opinion')
    d = {'v': 1, 'cite': f'{vol} U.S. {page}', 'first': page or 0, 'src': src, 'ops': ops}
    __import__('opinion_cleanup').clean_doc(d, 'scotus')
    os.makedirs(PRINT, exist_ok=True)
    with open(f"{PRINT}/{cid.replace('/', '_')}.js", 'w', encoding='utf-8', newline='') as f:
        f.write('window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(cid) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')
    print(cid, d['cite'], [(o['k'], o['a'][:60], len(o['p']), len(o['fn'])) for o in ops])


def do_build(force):
    os.makedirs(OUT, exist_ok=True)
    lk = b.Linker()
    stats = collections.Counter()
    for c, u in targets():
        dest = f"{OUT}/{c['id'].replace('/', '_')}.js"
        pdf = f"{PDFS}/{c['id'].replace('/', '_')}.pdf"
        if not os.path.exists(pdf):
            stats['no pdf'] += 1
            continue
        if os.path.exists(dest) and not force:
            stats['done'] += 1
            continue
        r = build_layout(c, pdf, lk)
        layout = bool(r)
        r = r or parse_pdf(pdf)
        if not r:
            stats['no parse'] += 1
            print('no parse', c['id'], flush=True)
            continue
        vol, first, ops = r
        if not layout:
            stats['read without layout'] += 1
            print('no layout', c['id'], flush=True)
            ops = build_case(c, vol, first, ops, lk)
        size = sum(len(q[0]) for o in ops for q in o['p'])
        # a one-line ruling is not worth a page of its own, but one already on the site must show the ruling, not the counsel list
        if not size or (size < 1200 or one_line_ruling(ops)) and not (layout and os.path.exists(dest)):
            stats['too short'] += 1
            continue
        d = {'v': 1, 'cite': f'{vol} U.S. {first}' if first else f'{vol} U.S.', 'first': first or 0, 'src': src_of(fetch_url(u)), 'ops': ops}
        __import__('opinion_cleanup').clean_doc(d, 'scotus')   # formatting fixes (PLANS/opinion-text-cleanup.md)
        __import__('line_hyphens').fix(d)                      # words cut at a line end
        s = 'window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(c['id']) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
        with open(dest, 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        stats['built'] += 1
    print(dict(stats), flush=True)


if __name__ == '__main__':
    a = sys.argv
    if '--fetch' in a or '--all' in a:
        do_fetch()
    if '--build' in a or '--all' in a:
        do_build('--force' in a)
    if '--all' in a:
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_opinions_r2.py'), '--upload'], check=True)
    if '--one' in a:
        do_one(*a[a.index('--one') + 1:])
    if len(a) == 1:
        print(__doc__)
