"""Opinion revisions: what the Court changed between its first slip opinion and the later print of the same case.

The Court posts a slip opinion the day a case is decided, reissues it months later as a preliminary print (the softcover
"Part" of a U.S. Reports volume, with "Page Proof Pending Publication" on every page) and years later in the bound volume.
Its Term pages (supremecourt.gov/opinions/slipopinion/<yy>) link only the newest of these, so the first slip opinion's
address is known only where the site recorded it: scotus.js keeps the address it first saw (scotus_daily.py never
overwrites it), and this script keeps every slip address it sees on the Court's Term pages in the index ("pend"), so the
comparison can be made once the print appears. Every file is the Court's own PDF from supremecourt.gov (public domain).

  python scripts/build_revisions.py --fetch   Term pages and PDFs -> data/raw/revisions/ (resumable; supremecourt.gov at
                                              its robots.txt Crawl-delay, at least 1.5 s; a Disallow or 401/403/429 stops)
  python scripts/build_revisions.py --build   parse both versions, compare -> docs/data/revisions-index.js and
                                              docs/data/revisions/<id with / as _>.js
  python scripts/build_revisions.py --all     both
  python scripts/build_revisions.py --case 2018/17-1077   print the comparison for one case (after --fetch)
  python scripts/build_revisions.py --add-slips F.json    add {case id: slip URL} recorded elsewhere to the pending list
Run from the repo root. Notes: PLANS/duet-opinion-revisions.md.

What counts as a change: the two texts are parsed with build_opinions_slip.parse_raw (each opinion's body and its
footnotes apart, so different page breaks do not matter) and compared word by word. Left out as routine: page numbers
filled in ("598 U. S. ___" to "598 U. S. 175", "ante, at 5" to "ante, at 582"), "(slip op., at 7)" pin cites dropped
when the cited case is printed, line-end hyphens, and the dropped fi/fl ligature letters of some PDFs. Those are counted,
not listed. A change of punctuation only is listed apart from a change of words. The syllabus and the counsel lines are
not compared (the reporter writes them, not the Court).
"""
import difflib, html, json, os, re, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_opinions as b  # noqa: E402
import build_opinions_slip as bos  # noqa: E402

RAW = 'data/raw/revisions'
OUT_DIR = 'docs/data/revisions'
INDEX = 'docs/data/revisions-index.js'
SITE = 'https://www.supremecourt.gov'
UA = bos.UA
SLIP_RX = re.compile(r'^https://www\.supremecourt\.gov/opinions/(\d\d)pdf/((?!\d+us\d+r\d+_)[0-9a-z-]+?)(?:_?new\d*)?_[0-9a-z]{4}\.pdf$')
MAX_LIST = 60          # word changes listed per case (the rest are counted)
MAX_PUNCT = 30
CTX = 8                # words of context each side
MAX_WORDS = 70         # words shown of one changed passage


def load(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def dkt_norm(s):
    """'18-422', '145, Orig.', '22O145', '156orig' -> one key."""
    s = html.unescape(s).lower().replace(' ', '')
    m = re.match(r'^(\d+),?orig\.?$', s) or re.match(r'^\d\do(\d+)$', s)
    return f'{m.group(1)}orig' if m else s


def slip_docket(url):
    m = SLIP_RX.match(url or '')
    return (m.group(1), dkt_norm(m.group(2))) if m else None


# ---------------------------------------------------------------- the Court's Term pages
def term_rows(page_html, yy):
    """[(docket key, href, U.S. cite or '')] from a Term page."""
    out = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', page_html, re.S):
        td = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        m = re.search(r"href='(/opinions/[^']+\.pdf(?:#page=\d+)?)'", row)
        if len(td) < 4 or not m:
            continue
        strip = lambda x: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x)).strip()
        cite = strip(td[5]) if len(td) > 5 else ''
        for d in re.split(r'[;,]\s*(?=\d)', strip(td[2])):
            out.append((dkt_norm(d), SITE + m.group(1), cite))
    return out


def later_kind(url, slip):
    """'pp' preliminary print, 'bv' bound volume, 'rs' revised slip opinion, None if it is still the same slip."""
    if not url or url.split('#')[0] == slip:
        return None
    if '/preliminaryprint/' in url or re.search(r'/\d+us\d+r\d+_[0-9a-z]{4}\.pdf$', url):
        return 'pp'
    if '/boundvolumes/' in url:
        return 'bv'
    if SLIP_RX.match(url):
        return 'rs'
    return None


# ---------------------------------------------------------------- fetching
_last = [0.0]


def get(url, dest, binary=True):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return dest
    ok, delay = bos.polite(url)
    if not ok:
        raise SystemExit(f'robots.txt disallows {url}; stopping (do not work around it)')
    wait = _last[0] + delay - time.time()
    if wait > 0:
        time.sleep(wait)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=300) as r:
            data, ctype = r.read(), r.headers.get('Content-Type', '')
    except Exception as e:
        _last[0] = time.time()
        code = getattr(e, 'code', 0)
        if code in (401, 403, 429):
            raise SystemExit(f'{url} answered {code}; stopping (do not work around it)')
        print('fetch failed', url, code or e, flush=True)
        return None
    _last[0] = time.time()
    if binary and not data.startswith(b'%PDF'):
        print('not a PDF', url, ctype, flush=True)
        return None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + '.part'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, dest)
    return dest


def pdf_path(url):
    return f"{RAW}/pdf/{url.split('#')[0].rsplit('/', 1)[1]}"


def targets():
    """{case id: (term yy, docket key, slip url)} from scotus.js and from the index's pending list."""
    out = {}
    for c in b.load_js('docs/data/scotus.js', 'cases'):
        sd = slip_docket(c.get('pdf'))
        if sd:
            out[c['id']] = (sd[0], sd[1], c['pdf'])
    if os.path.exists(INDEX):
        ix = load(INDEX)
        for cid in ix.get('cases') or {}:            # compared before: the slip address is in its file
            f = f"{OUT_DIR}/{cid.replace('/', '_')}.js"
            if cid not in out and os.path.exists(f):
                u = json.loads(open(f, encoding='utf-8').read().split(']=', 1)[1].rstrip().rstrip(';')).get('slip')
                sd = slip_docket(u)
                if sd:
                    out[cid] = (sd[0], sd[1], u)
        for cid, u in (ix.get('pend') or {}).items():
            sd = slip_docket(u)
            if sd and cid not in out:
                out[cid] = (sd[0], sd[1], u)
    return out


def term_page(yy, refresh):
    dest = f'{RAW}/terms/{yy}.html'
    if refresh and os.path.exists(dest) and time.time() - os.path.getmtime(dest) > 6 * 3600:
        os.remove(dest)
    if not os.path.exists(dest):
        url = f'{SITE}/opinions/slipopinion/{yy}'
        ok, delay = bos.polite(url)
        if not ok:
            raise SystemExit(f'robots.txt disallows {url}; stopping')
        wait = _last[0] + delay - time.time()
        if wait > 0:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
                data = r.read()
        except Exception as e:
            _last[0] = time.time()
            if getattr(e, 'code', 0) in (401, 403, 429):
                raise SystemExit(f'{url} answered {e.code}; stopping')
            print('no Term page', yy, getattr(e, 'code', e), flush=True)
            return ''
        _last[0] = time.time()
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, 'wb').write(data)
    return open(dest, encoding='utf-8', errors='replace').read()


def terms_needed(tg):
    yys = {int(yy) for yy, _, _ in tg.values()}
    yys |= {y + 1 for y in yys}                       # a volume's last cases can sit on the next Term's page
    now = time.gmtime()
    cur = now.tm_year - 2000 - (1 if now.tm_mon < 10 else 0)
    yys |= {cur - 2, cur - 1, cur}                    # slips still current on the Court's pages, kept as pending
    return sorted(y for y in yys if 0 < y <= cur)


def pairs(refresh=False):
    """{case id: dict(slip, later, kind, cite, end page)}, plus {case id: slip} for slips still current on the Court's pages."""
    tg = targets()
    rows = {}
    anchors = {}                                      # volume PDF -> sorted #page anchors
    for yy in terms_needed(tg):
        for dk, href, cite in term_rows(term_page(f'{yy:02d}', refresh), yy):
            rows.setdefault((f'{yy:02d}', dk), (href, cite))
            if '#page=' in href:
                f, p = href.split('#page=')
                anchors.setdefault(f, set()).add(int(p))
    by_dk = {}
    for c in b.load_js('docs/data/scotus.js', 'cases'):
        m = re.match(r'^(\d{4})/(.+)$', c['id'])
        if m:
            by_dk.setdefault((m.group(1)[2:], dkt_norm(m.group(2))), c['id'])
    out, pend = {}, {}
    for cid, (yy, dk, slip) in tg.items():
        href, cite = rows.get((yy, dk), (None, ''))
        k = later_kind(href, slip)
        if not k:
            pend[cid] = slip
            continue
        end = None
        if '#page=' in href:
            f, p = href.split('#page=')
            nxt = [a for a in sorted(anchors[f]) if a > int(p)]
            end = nxt[0] - 1 if nxt else None
        out[cid] = {'slip': slip, 'later': href, 'k': k, 'cite': cite, 'end': end}
    for (yy, dk), (href, cite) in rows.items():   # slips on the Court's pages that no print has replaced yet
        cid = by_dk.get((yy, dk))
        if cid and cid not in out and slip_docket(href):
            pend.setdefault(cid, href)
    return out, pend


def do_fetch():
    P, pend = pairs(refresh=True)
    n = 0
    for cid, p in sorted(P.items()):
        for u in (p['slip'], p['later']):
            if get(u.split('#')[0], pdf_path(u)):
                n += 1
    print(f'{len(P)} cases with a slip opinion and a later print; {n} PDFs cached; {len(pend)} slips waiting for a print', flush=True)


# ---------------------------------------------------------------- text
def raw_text(url, end=None):
    """pdftotext -raw of the case's pages: the whole PDF, or from #page=N to the page before the next case."""
    path = pdf_path(url)
    if not os.path.exists(path):
        return None
    args = ['pdftotext', '-q', '-raw', '-enc', 'UTF-8']
    if '#page=' in url:
        first = int(url.split('#page=')[1])
        last = end or first + 150
        pages = []
        for pg in range(first, last + 1):
            t = subprocess.run(args + ['-f', str(pg), '-l', str(pg), path, '-'], capture_output=True).stdout.decode('utf-8', 'replace')
            if not t.strip() and pg > first:
                break
            top = '\n'.join(t.strip().split('\n')[:6])
            # a new case starts with "OCTOBER TERM, 20xx" at the head of its first page; orders and the index end a volume
            if pg > first and (re.search(r'OCTOBER TERM, \d{4}', top) or re.search(r'^(ORDERS FOR|ORDERS FROM|INDEX|REPORTER’S NOTE)', top, re.M)):
                break
            pages.append(t)
        return '\f'.join(pages)
    return subprocess.run(args + [path, '-'], capture_output=True).stdout.decode('utf-8', 'replace')


def versions(raw):
    """[{k, a, words: [(word, page)], fn: [(word, page)]}] for each opinion, or None."""
    r = bos.parse_raw(raw)
    if not r:
        return None
    _, _, ops = r
    out = []
    for o in ops:
        words, page = [], None
        for lines, pend in o['paras']:
            t, stars = bos.finish_text(lines, pend)
            t = bos.fix_ligatures(t)
            stars = sorted(stars)
            for m in re.finditer(r'\S+', t):
                while stars and stars[0][0] <= m.start():
                    page = stars.pop(0)[1]
                if not SEP.match(m.group(0)):
                    words.append((m.group(0), page))
        fn = []
        for n, ftxt, _, _ in o['fn']:
            fn.append((f'⟦{n}⟧', None))
            fn.extend((w, None) for w in bos.fix_ligatures(ftxt).split() if not SEP.match(w))
        out.append({'k': o['k'], 'a': o['a'], 'words': scrub(words), 'fn': scrub(fn)})
    return out


def caps(w):
    t = re.sub(r'[^A-Za-z]', '', w)
    return len(t) >= 2 and t.isupper()


HEADISH = re.compile(r'^(?:v\.?|of|J\.,?|C\.|&|\d{1,4}|[A-Z]\.,?)$')


def scrub(ws):
    """Drop running heads a parse left in the text: "Opinion of BREYER, J. 12 WASHINGTON STATE DEPT. OF LICENSING v.
    COUGAR DEN, INC." (three or more words in capitals in a row, with the "Opinion of" or page number around them)."""
    out, i = [], 0
    while i < len(ws):
        j, n = i, 0
        while j < len(ws) and (caps(ws[j][0]) or HEADISH.match(ws[j][0])):
            n += caps(ws[j][0])
            j += 1
        names = any(re.sub(r'[^A-Z]', '', w) in ('JUSTICE', 'JUSTICES', 'CHIEF') for w, _ in ws[i:j])
        if not names and (n >= 3 or (n >= 1 and i >= 2 and ws[i - 2][0] == 'Opinion' and ws[i - 1][0] == 'of')):
            if i >= 2 and ws[i - 2][0] == 'Opinion' and ws[i - 1][0] == 'of':
                out = out[:-2]
            elif out and out[-1][0] == 'Opinion' and ws[i][0] == 'of':
                out = out[:-1]
            i = j
            continue
        out.append(ws[i])
        i += 1
    return out


SEP = re.compile(r'^[—_–-]{3,}$')     # the rule above a page's footnotes
QUOTES = str.maketrans({'‘': "'", '’': "'", '`': "'", '“': '"', '”': '"', '—': '-', '–': '-', '\u00ad': '', '\u00a0': ' '})


def key(w):
    w = w.translate(QUOTES)
    m = re.match(r'^(.*[A-Za-z.,;:"\')\]])\d{1,2}$', w)    # a footnote number glued to the word before it
    if m and not re.match(r'^[\d.,§]+$', w):
        w = m.group(1)
    return w.lower()        # slips set justices' names in small capitals ("JUSTICE THOMAS"), prints do not


def garbled(ws):
    """A line-order slip of the PDF's text layer: a word cut at a line end ("gov-", "ernment") or run together ("govit"),
    so a lower-case word that no opinion on the site uses."""
    V = bos.vocab()
    for w in ws:
        t = w.translate(QUOTES).strip('.,;:!?()[]"\'')
        if re.search(r'[a-z]-$', t):
            return True
        for x in t.split('-'):
            if len(x) >= 3 and x.isalpha() and x.islower() and not V.get(x) and not V.get(bos.fix_word(x)):
                return True
    return False


ROUTINE_TOK = re.compile(r'^[\d_\-,.;:()\[\]§–—]*$|^(?:at|ante|post|supra|id\.|ibid\.|n\.|nn\.|pp?\.|Pp\.|U\.|S\.|slip|op\.?,?|op\.,)[.,;:—–]*$', re.I)


def letters(s):
    return re.sub(r'[^A-Za-z0-9]', '', s.translate(QUOTES))


def lig_same(x, y):
    """True if x and y differ only by the i or l a PDF font drops after f ("fled" for "filed", "frearm" for "firearm")."""
    if x == y:
        return True
    s, l = sorted((x, y), key=len)
    return bool(re.fullmatch(''.join('f[il]?' if ch == 'f' else re.escape(ch) for ch in s), l))


LAYOUT = re.compile(r'^(?:[A-Z]{2,} )*[A-Z]{2,},(?: C\.)? J\., (?:concurring|dissenting)|'
                    r'^(?:[A-Z][A-Za-z]+ )*[A-Z][A-Za-z]+,(?: C\.)? J\., (?:concurring|dissenting)(?: in (?:part|the judgment|judgment))?'
                    r'(?: and (?:concurring|dissenting)(?: in (?:part|the judgment|judgment))?)?\.?$|'
                    r'\bet al\.,? by\b|\bAssistant (?:Attorney|Solicitor) General\b|\bSolicitor General, and\b|\bDeputy Solicitor General\b|SUPREME COURT OF THE UNITED STATES|ON WRIT OF CERTIORARI|\bBriefs? of amic[iu]s? curiae\b|'
                    r'\bargued the cause\b|\bwere f(?:i|l)?led for\b|\bwas on the brief|\bfor respondents?\.$|\bfor petitioners?\.$|Reporter’s Note|purposely numbered')


def classify(A, B):
    """'r' routine (page numbers, slip-opinion pin cites, hyphens, ligatures), 'x' layout (case captions and counsel
    lines that one print puts inside the opinion's text), 'p' punctuation or capitals only, 'w' words."""
    a, b_ = ' '.join(A), ' '.join(B)
    if ''.join(A).replace('-', '') == ''.join(B).replace('-', ''):
        return 'r'
    if lig_same(''.join(A).replace('-', ''), ''.join(B).replace('-', '')):
        return 'r'
    if (LAYOUT.search(a) and not b_) or (LAYOUT.search(b_) and not a):
        return 'x'
    for side, other in ((A, B), (B, A)):         # counsel lines set inside a word or sentence: "equip- [...] ment"
        if LAYOUT.search(' '.join(side)):
            want = ''.join(other).replace('-', '')
            if any(''.join(side[:i] + side[len(side) - j:]).replace('-', '') == want for i in range(3) for j in range(3) if i + j <= len(side)):
                return 'x'
    if garbled(A) or garbled(B):
        return 'x'
    qa, qb = re.sub(r'\s+', '', a.translate(QUOTES)).replace('-', ''), re.sub(r'\s+', '', b_.translate(QUOTES)).replace('-', '')
    if qa == qb:
        return 'r'
    strip = lambda s: [t for t in re.sub(r'\(?slip op\.?,? at [\d\-–, ]+(?:,? nn?\. ?[\d\-–, ]+)?\)?|\b(?:at )?this page\b|\bNos?\. [\dA-Z–-]+(?:,? (?:and )?[\dA-Z–-]+)* \[[A-Z][a-z]+ \d{1,2}, \d{4}\]', ' ', s.translate(QUOTES)).split()
                       if not ROUTINE_TOK.match(t) and not re.match(r'^\(?(?:19|20)\d\d\)?[.,;)]*$', t)]
    if strip(a) == strip(b_):
        return 'r'
    sa, sb = strip(a), strip(b_)
    if lig_same(''.join(sa).translate(QUOTES).replace('-', ''), ''.join(sb).translate(QUOTES).replace('-', '')):
        return 'r'
    la, lb = re.sub(r'\d', '', letters(' '.join(sa))), re.sub(r'\d', '', letters(' '.join(sb)))
    if la.lower() == lb.lower():
        # small capitals in the slip ("THOMAS, J.") set in ordinary type in the print
        if la != lb and any(len(t) > 1 and letters(t).isupper() for t in sa + sb):
            return 'r'
        return 'p'
    return 'w'


def clip(ws):
    s = ' '.join(ws)
    if len(ws) > MAX_WORDS:
        s = ' '.join(ws[:MAX_WORDS // 2]) + ' … ' + ' '.join(ws[-MAX_WORDS // 2:])
    return s


def grams(words, n=5):
    t = [x for x in (re.sub(r'[^a-z]', '', w.lower().translate(QUOTES)) for w in words) if x]
    return {tuple(t[i:i + n]) for i in range(len(t) - n + 1)}


def present(words, pool):
    """Most of this passage's word sequences occur somewhere in the other version (text the layout moved, such as a
    footnote that one parse kept inside the body)."""
    g = grams(words)
    return len(g) >= 2 and sum(x in pool for x in g) >= 0.7 * len(g)


def compare_stream(A, B, poolA=None, poolB=None):
    """Word changes between two [(word, page)] streams: [(kind, page, before, old, new, after, n words)].
    poolA/poolB: 5-word sequences of each whole version, to recognize text that only moved."""
    ka, kb = [key(w) for w, _ in A], [key(w) for w, _ in B]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    ops = [op for op in sm.get_opcodes() if op[0] != 'equal']
    # merge edits separated by two equal words or fewer
    merged = []
    for op in ops:
        if merged and op[1] - merged[-1][2] <= 2 and op[3] - merged[-1][4] <= 2:
            t, i1, i2, j1, j2 = merged[-1]
            merged[-1] = ('replace', i1, op[2], j1, op[4])
        else:
            merged.append(op)
    out = []
    for _, i1, i2, j1, j2 in merged:
        old, new = [w for w, _ in A[i1:i2]], [w for w, _ in B[j1:j2]]
        k = classify(old, new)
        if k == 'w' and poolA is not None:
            mo, mn = present(old, poolB), present(new, poolA)
            if (mo or not old) and (mn or not new):
                k = 'x'
            elif mo or mn:                      # one side only moved: what is left is the change
                k2 = classify([] if mo else old, [] if mn else new)
                old, new = ([] if mo else old), ([] if mn else new)
                k = 'x' if not old and not new else k2
        pg = next((p for _, p in reversed(B[:j1 + 1]) if p), None) if B else None
        before = ' '.join(w for w, _ in B[max(0, j1 - CTX):j1])
        after = ' '.join(w for w, _ in B[j2:j2 + CTX])
        out.append((k, pg, before, clip(old), clip(new), after, max(len(old), len(new))))
    return out


def label(o):
    a = re.sub(r'\s+', ' ', o['a'] or '').strip()
    a = re.split(r',? with whom|,? joined by| delivered |, dissenting|, concurring|, filed', a, flags=re.I)[0].strip(' ,.')
    k = {'majority': 'Opinion of the Court', 'dissent': 'dissenting', 'concurrence': 'concurring',
         'part': 'concurring in part and dissenting in part'}.get(o['k'], o['k'])
    if o['k'] == 'majority':
        return f'Opinion of the Court ({a})' if a else 'Opinion of the Court'
    return f'{a}, {k}' if a else k


def pair_ops(VA, VB):
    """Match the opinions of the two versions by kind and author, in order."""
    used, out = set(), []
    for i, oa in enumerate(VA):
        j = next((j for j, ob in enumerate(VB) if j not in used and ob['k'] == oa['k'] and label(ob) == label(oa)), None)
        if j is None and len(VA) == len(VB) and i not in used:
            j = i if i < len(VB) and i not in used else None
        if j is not None:
            used.add(j)
        out.append((i, j))
    for j in range(len(VB)):
        if j not in used:
            out.append((None, j))
    return out


def compare_case(p):
    ra, rb = raw_text(p['slip']), raw_text(p['later'], p['end'])
    if not ra or not rb:
        return None, 'missing PDF'
    VA, VB = versions(ra), versions(rb)
    if not VA or not VB:
        return None, 'no parse'
    ops, changes = [], []
    cnt = {'w': 0, 'p': 0, 'r': 0, 'x': 0}
    pa = grams([w for o in VA for w, _ in o['words'] + o['fn']])
    pb = grams([w for o in VB for w, _ in o['words'] + o['fn']])
    for i, j in pair_ops(VA, VB):
        oa = VA[i] if i is not None else None
        ob = VB[j] if j is not None else None
        oi = len(ops)
        ops.append(label(ob or oa))
        if oa is None or ob is None:      # the Court does not add or drop whole opinions: a parse ran two together
            changes.append(['x', oi, None, 'b', '', '', '', '', 0])
            continue
        for part, A, B in (('b', oa['words'], ob['words']), ('f', oa['fn'], ob['fn'])):
            for k, pg, before, old, new, after, n in compare_stream(A, B, pa, pb):
                changes.append([k, oi, pg, part, before, old, new, after, n])
    # a passage deleted from the body and inserted among the footnotes (or the reverse) only moved
    norm = lambda t: re.sub(r'[^a-z0-9]', '', t.lower().translate(QUOTES))
    dels = {}
    for c in changes:
        if c[0] == 'w' and c[5] and not c[6]:
            dels.setdefault((c[1], norm(c[5])), []).append(c)
    for c in changes:
        if c[0] == 'w' and c[6] and not c[5]:
            for d in dels.get((c[1], norm(c[6])), []):
                if d[3] != c[3] and d[0] == 'w':
                    d[0] = c[0] = 'x'
                    break
    cnt = {k: sum(1 for c in changes if c[0] == k) for k in cnt}
    changes = [c for c in changes if c[0] in 'wp']
    words = sum(len(o['words']) + len(o['fn']) for o in VB)
    # a parse that went wrong shows as most of the text changed: keep the counts, list nothing
    changed = sum(c[8] for c in changes)
    if words and changed > 0.25 * words:
        return None, f'too different ({changed} of {words} words): parse problem?'
    w = [c for c in changes if c[0] == 'w'][:MAX_LIST]
    pu = [c for c in changes if c[0] == 'p'][:MAX_PUNCT]
    return {'ops': ops, 'n': cnt, 'words': words, 'ch': w + pu}, None


def do_build(only=None):
    P, pend = pairs(refresh=False)
    os.makedirs(OUT_DIR, exist_ok=True)
    idx = {'v': 1, 'asof': time.strftime('%Y-%m-%d'), 'cases': {}, 'pend': {}}
    if os.path.exists(INDEX):
        old = load(INDEX)
        idx['cases'] = old.get('cases') or {}
    stats = {}
    for cid in sorted(P):
        if only and cid != only:
            continue
        p = P[cid]
        r, why = compare_case(p)
        if not r:
            stats[why.split(' (')[0]] = stats.get(why.split(' (')[0], 0) + 1
            print('skip', cid, why, flush=True)
            continue
        d = {'v': 1, 'id': cid, 'slip': p['slip'], 'later': p['later'], 'k': p['k'], 'cite': p['cite'], 'ops': r['ops'],
             'n': r['n'], 'words': r['words'],
             'ch': [[c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7]] for c in r['ch']]}
        if only:
            for c in d['ch']:
                print(f"[{c[0]}] {d['ops'][c[1]]} p.{c[2]} {c[3]}: …{c[4]} [{c[5]}] -> [{c[6]}] {c[7]}…")
            print(d['n'], d['words'])
            return
        f = f"{OUT_DIR}/{cid.replace('/', '_')}.js"
        s = 'window.REVISIONS=window.REVISIONS||{};window.REVISIONS[' + json.dumps(cid) + ']=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
        with open(f, 'w', encoding='utf-8', newline='') as fh:
            fh.write(s)
        idx['cases'][cid] = [r['n']['w'], r['n']['p'], r['n']['r'], p['k']]
        stats['built'] = stats.get('built', 0) + 1
    idx['pend'] = {k: v for k, v in sorted(pend.items()) if k not in idx['cases']}
    with open(INDEX, 'w', encoding='utf-8', newline='') as fh:
        fh.write('window.REVISIONS_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';')
    print(stats, f"{len(idx['cases'])} cases in the index, {len(idx['pend'])} slips waiting for a print", flush=True)


def add_slips(path):
    """Merge {case id: slip opinion URL} from a JSON file (slip addresses recorded elsewhere, such as an older copy of a
    Term page) into the index's pending list, for the next --fetch and --build."""
    idx = load(INDEX) if os.path.exists(INDEX) else {'v': 1, 'cases': {}, 'pend': {}}
    new = {k: v for k, v in json.load(open(path, encoding='utf-8')).items() if slip_docket(v) and k not in idx.get('cases', {})}
    idx.setdefault('pend', {}).update(new)
    with open(INDEX, 'w', encoding='utf-8', newline='') as fh:
        fh.write('window.REVISIONS_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{len(new)} slip addresses added to the pending list', flush=True)


if __name__ == '__main__':
    a = sys.argv
    if '--add-slips' in a:
        add_slips(a[a.index('--add-slips') + 1])
    if '--fetch' in a or '--all' in a:
        do_fetch()
    if '--case' in a:
        do_build(a[a.index('--case') + 1])
    elif '--build' in a or '--all' in a:
        do_build()
    if len(a) == 1:
        print(__doc__)
