"""Build docs/data/doctrine-evolution.js: the Evolution view on doctrine pages (#/doctrines/<id>?by=evolution), showing
which test replaced which, the standard today, and open questions with competing positions side by side. Picks and
summaries live in doctrine_evolution.py (written by Claude; the page labels every summary AI).

Every quotation is checked word for word before it is written, against the opinion text the site serves:
  docs/data/op/<id>.js in the repo, or the R2 mirror scotus/op/<id>.js (OPINION_INDEX.base), cached in
  data/raw/doctrine_evolution/. Only whitespace and the form of quotation marks, apostrophes and dashes may differ; the
  page shows the source's own characters, with the page of the U.S. Reports (where the text marks it) and a link that
  opens the opinion at the passage. The opinion named in the pick must be the one that holds the words (opinion of the
  Court, a concurrence or a dissent by that Justice). Where the scanned text runs all the opinions of a case together as
  one block, the words are checked against that block and the quote is marked so (chk "block").
Where the site's text of a case is incomplete (a scan that lost an opinion or ran two together), a pick may name the
Court's own PDF in doctrine_evolution.PDF; the quotation is then checked against that PDF (text from pypdf, or
pdftotext where pypdf is missing), and the opinion that holds it is read from the slip opinion's running heads
("Opinion of the Court", "THOMAS, J., dissenting"). Such a quote is marked chk "pdf", carries the PDF's address, and
gets no passage link. The PDF is cached in data/raw/doctrine_evolution/.
A PDF may also be the Library of Congress copy of the U.S. Reports (tile.loc.gov, public domain), which prints the same
running heads and the page number. Its text loses the ligatures ("effcacious", "ft"), so there the comparison ignores the
letters a ligature drops and the page shows the pick's spelling.
When the opinion text cannot be read (no network to R2), two second-hand checks are accepted, both built from the same
opinion text: a passage of the same case in docs/data/doctrine-texts.js (build_doctrine_texts.py) or
docs/data/key-passages/ (build_key_passages.py) that contains the quotation. Anything else is "pending": with
--allow-pending it is left out of the page and listed; without it the build stops and writes nothing.
Holdings: the Court's own holding line from docs/data/casesum/ (supremecourt.gov), else the Oyez summary, copied as is.

Run:  python scripts/build_doctrine_evolution.py [--allow-pending] [--probe]
      then sh scripts/stamp.sh and python scripts/fix_text.py
  --probe          check and list every result, write nothing
  --allow-pending  write the page without quotations whose opinion text could not be read (cloud runs)
"""
import difflib, glob, gzip, json, os, re, sys, datetime, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import doctrine_evolution as DE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
CACHE = os.path.join(ROOT, 'data', 'raw', 'doctrine_evolution')
OUT = os.path.join(DATA, 'doctrine-evolution.js')
APP = os.path.join(ROOT, 'docs', 'app-doctrines.js')
ALLOW_PENDING, PROBE = '--allow-pending' in sys.argv, '--probe' in sys.argv
STATUSES = {'origin', 'replaced', 'abandoned', 'rejected', 'foundation', 'narrowed', 'current', 'applied'}


def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))


def load_assign(path):
    """Files written as window.X=...Object.assign(window.X...,{...}); return the object."""
    s = open(path, encoding='utf-8').read()
    m = re.search(r'Object\.assign\(window\.\w+(?:\|\|\{\})?,', s)
    obj, _ = json.JSONDecoder().raw_decode(s[m.end():])
    return obj


def get(url, name):
    p = os.path.join(CACHE, name)
    if os.path.exists(p): return open(p, encoding='utf-8').read()
    req = urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read()
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
    s = b.decode('utf-8')
    os.makedirs(CACHE, exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s)
    return s


# ---- matching (as in build_doctrine_texts.py): whitespace and quote/dash forms may differ
EQ = str.maketrans({'\u2018': "'", '\u2019': "'", '`': "'", '\u201c': '"', '\u201d': '"', '\u2014': '-', '\u2013': '-', '\u00a0': ' '})


def norm_map(s):
    """Normalized text plus, for each normalized char, its index in s. Runs of whitespace become one space, and spaces
    around a dash are dropped (scans print "government — even" where the slip opinion has "government—even")."""
    out, idx, sp = [], [], False
    for i, ch in enumerate(s):
        if ch.isspace():
            if not sp and out and out[-1] != '-': out.append(' '); idx.append(i)
            sp = True; continue
        sp = False
        c = ch.translate(EQ)
        if c == '-' and out and out[-1] == ' ': out.pop(); idx.pop()
        # scans space nested quotation marks apart (" `reference ... ' "): a space between two marks is dropped
        if c in '"\'' and len(out) > 1 and out[-1] == ' ' and out[-2] in '"\'': out.pop(); idx.pop()
        out.append(c); idx.append(i)
    return ''.join(out), idx


def norm(s): return norm_map(s)[0].strip()


def find(src, quote):
    """(start, end) of the quotation in src, or None."""
    n, idx = norm_map(src)
    q = norm(quote)
    k = n.find(q) if q else -1
    if k < 0: return None
    return idx[k], idx[k + len(q) - 1] + 1


# ---- sources
S = {c['id']: c for c in load('scotus')['cases']}
OPIX = load('op-index')
LOCAL, R2 = set(OPIX['ids']), set(OPIX.get('r2', []))
SUM = {}
for p in glob.glob(os.path.join(DATA, 'casesum', '*.js')): SUM.update(load_assign(p))
KP = {}
for p in glob.glob(os.path.join(DATA, 'key-passages', '*.js')): KP.update(load_assign(p))
DT = load('doctrine-texts')['d']
SECOND = {}   # case id -> verified passages from the two second-hand sources
for rec in DT.values():
    for o in rec.get('ops', []): SECOND.setdefault(o[0], []).append(('doctrine-texts', o[6]))
for cid, r in KP.items():
    for q in r.get('q', []): SECOND.setdefault(cid, []).append(('key-passages', q[0].lstrip('`')))

OPS, OP_ERR = {}, {}


def opinion(cid):
    if cid in OPS or cid in OP_ERR: return OPS.get(cid)
    f = cid.replace('/', '_')
    mk = f'window.OPINIONS["{cid}"]='
    try:
        if cid in LOCAL: s = open(os.path.join(DATA, 'op', f + '.js'), encoding='utf-8').read()
        elif cid in R2: s = get(OPIX['base'] + f + '.js', 'op_' + f + '.js')
        else: raise LookupError('the site has no opinion text for this case')
        OPS[cid] = json.loads(s[s.index(mk) + len(mk):].strip().rstrip(';'))
    except Exception as e:
        OP_ERR[cid] = f'{type(e).__name__}: {e}'
    return OPS.get(cid)


PDF_TXT, PDF_ERR = {}, {}
HEAD = re.compile(r"(Opinion of the Court|Per Curiam|Syllabus|Opinion of (?:the )?([A-Z][A-Z’']+), (?:C\. )?J\.|"
                  r"([A-Z][A-Z’']+)(?:,? (?:and )?[A-Z][A-Z’']+)*, (?:C\. )?JJ?\., "
                  r"(concurring in part and dissenting in part|concurring in (?:the )?judgment|concurring|dissenting))")


# running heads of the bound U.S. Reports: "Ginsburg, J., dissenting", "Opinion of Kennedy, J."
NAME = r"[A-Z][A-Za-z’'`]+"
USREP_HEAD = re.compile(rf"(?i:(opinion of the court|per curiam|syllabus|argument for|counsel))|Opinion of ({NAME}), (?:C\. ?)?J\.|"
                        rf"({NAME})(?:(?:, (?:and )?| and ){NAME})*, (?:C\. ?)?JJ?\., "
                        r"(concurring in part and dissenting in part|concurring in (?:the )?(?:judgment|result)|concurring|dissenting)")
LIG = re.compile(r'ffi|ffl|fi|fl|ﬁ|ﬂ|ﬀ|ﬃ|ﬄ')


def is_usrep(url): return url.startswith('https://tile.loc.gov/')


def unlig(s): return LIG.sub(lambda m: 'ff' if m.group(0) in ('ffi', 'ffl', 'ﬀ', 'ﬃ', 'ﬄ') else 'f', re.sub('\\u00ad\\s*', '', s))   # and drop soft hyphens, which mark line breaks


def usrep_label(t):
    """The opinion a page of the bound volume belongs to, from its running head; None where it has none."""
    top = ' '.join(t[:260].split())
    m = USREP_HEAD.search(top[:170])
    if not m: lab = None
    elif m.group(1):
        g = m.group(1).lower()
        lab = ('court', '') if g in ('opinion of the court', 'per curiam') else ('syllabus', '')
    elif m.group(2): lab = ('plurality', m.group(2).title())
    else:
        k = m.group(4)
        lab = ('dissent' if k == 'dissenting' else 'part' if 'dissenting' in k else 'concurrence', m.group(3).title())
    return lab


def pdf_pages(url):
    """[(label, text)] for each page of a slip opinion PDF: label is ('court'|'plurality'|'concurrence'|'dissent'|
    'part'|'syllabus', author) from the page's running head, carried forward where a page has none."""
    if url in PDF_TXT or url in PDF_ERR: return PDF_TXT.get(url)
    name = 'pdf_' + re.sub(r'[^A-Za-z0-9._-]', '_', url.rsplit('/', 1)[-1])
    try:
        p = os.path.join(CACHE, name)
        if not os.path.exists(p):
            req = urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio-build/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r: b = r.read()
            if not b.startswith(b'%PDF'): raise ValueError('not a PDF')
            os.makedirs(CACHE, exist_ok=True)
            open(p, 'wb').write(b)
        try:   # pdftotext keeps words whole; pypdf (pure Python) is the fallback
            import subprocess
            pages = subprocess.run(['pdftotext', '-enc', 'UTF-8', p, '-'], capture_output=True, check=True).stdout.decode('utf-8').split('\f')
        except (OSError, subprocess.CalledProcessError):
            import pypdf
            pages = [pg.extract_text() or '' for pg in pypdf.PdfReader(p).pages]
        out, lab = [], ('syllabus', '')
        first = int(re.search(r'usrep\d{3}(\d+)\.pdf$', url).group(1)) if is_usrep(url) else 0   # one file per case, page for page
        for i, t in enumerate(pages):
            if is_usrep(url):
                lab = usrep_label(t) or lab
                out.append((lab, t, first + i)); continue
            m = HEAD.search(t[:400])
            if m:
                g = m.group(0)
                if g == 'Syllabus': lab = ('syllabus', '')
                elif g in ('Opinion of the Court', 'Per Curiam'): lab = ('court', '')
                elif m.group(2): lab = ('plurality', m.group(2).title())
                else:
                    k = m.group(4)
                    lab = ('dissent' if k == 'dissenting' else 'part' if 'dissenting' in k else 'concurrence', m.group(3).title())
            out.append((lab, t))
        PDF_TXT[url] = out
    except Exception as e:
        PDF_ERR[url] = f'{type(e).__name__}: {e}'
    return PDF_TXT.get(url)


def named(want, a):
    """Is this Justice named in an opinion's heading? Scans misread letters: "MAESHALL", "MARSALL" for Marshall, "SCAUA" for Scalia."""
    want, a = plain(want).replace('’', "'"), plain(a).replace('’', "'")
    return want in a or want.replace('li', 'u') in a or any(difflib.SequenceMatcher(None, want, w).ratio() >= .85 for w in re.findall(r"[a-z']+", a))


# where an opinion opens part-way down a page of the U.S. Reports: "JUSTICE STEVENS, with whom ... join, dissenting."
OPENS = re.compile(rf"(?:CHIEF )?JUSTICE ({NAME})(?:, with whom [^.]{{5,300}}?joins?(?: [^.]{{0,120}}?)?)?, "
                   r"(concurring in part and dissenting in part|concurring in (?:the )?(?:judgment|result)|concurring|dissenting)", re.I)
OPENS_BROKEN = re.compile(r'\n[^\n]{0,80}\b(?:concurring|dissenting)(?: in [^\n.]{3,40})?\.[ \t]*\n')


def lab_ok(lab, want_k, want_a):
    k, a = lab
    if not want_k: return k == 'court'
    if want_k in ('plurality', 'own'): return k in ('plurality', 'court') and named(want_a, a)
    return k in (want_k, 'part', 'plurality') and named(want_a, a)


def check_usrep(pages, text, want_k, want_a):
    """As check_pdf, for a bound-volume PDF: (the pick's words, page) when a page of the named opinion prints them."""
    seen = []
    q = unlig(text)
    for i, (lab, t, pg) in enumerate(pages):
        if lab[0] == 'syllabus': continue
        nxt = pages[i + 1][1] if i + 1 < len(pages) else ''
        nxt = nxt.split('\n\n', 3)[-1] if nxt else ''   # drop the next page's running head
        def look(v): return find(re.sub(r'(\w)-[ \t]*\n\s*(?=[a-z])', r'\1', v), q) or find(re.sub(r'(\w)-[ \t]*\n\s*', r'\1-', v), q)
        v = unlig(t)
        r = look(v)
        if not r and not look(unlig(nxt[:1500])):   # it may run onto the next page; one wholly on that page is found there
            v = unlig(t.rstrip() + '\n' + nxt[:1500])
            r = look(v)
        if not r: continue
        m = OPENS.search(v, 60)
        if m:   # the running head names only one of the two opinions on this page
            k = m.group(2).lower()
            lab = (pages[i - 1][0] if i else lab) if r[0] < m.start() else \
                ('dissent' if k == 'dissenting' else 'part' if 'dissenting' in k else 'concurrence', m.group(1).title())
        elif i and pages[i - 1][0] != lab:   # the head changed, and the scan broke up the line that opens the new opinion
            m = OPENS_BROKEN.search(v, 60)
            if m and r[0] < m.start(): lab = pages[i - 1][0]
        seen.append(lab)
        if lab_ok(lab, want_k, want_a): return (text, pg), None
    return None, (f'in the PDF but in {seen[0][0]} {seen[0][1]}' if seen else 'not in the PDF either')


def check_pdf(cid, text, want_k, want_a):
    """The quotation as the Court's PDF prints it, with the opinion that holds it; None if not found there."""
    pages = pdf_pages(DE.PDF[cid])
    if not pages: return None, f'PDF not readable: {PDF_ERR.get(DE.PDF[cid])}'
    if is_usrep(DE.PDF[cid]): return check_usrep(pages, text, want_k, want_a)
    seen = []
    for i, (lab, t) in enumerate(pages):
        # a quote may run onto the next page: check this page joined to the start of the next one
        nxt = pages[i + 1][1] if i + 1 < len(pages) else ''
        nxt = re.sub(r'^.{0,400}?' + re.escape(HEAD.search(nxt[:400]).group(0)) if HEAD.search(nxt[:400]) else '^', '', nxt, count=1, flags=re.S)
        both = t + '\n' + nxt[:1500]
        # a word broken at a line end: "constitu-\ntionality" joins up, but "self-\ndefense" keeps its hyphen
        r = None
        for v in (re.sub(r'(\w)-[ \t]*\n\s*(?=[a-z])', r'\1', both), re.sub(r'(\w)-[ \t]*\n\s*', r'\1-', both)):
            r = find(v, text)
            if r: both = v; break
        if not r or r[0] >= len(t) + 1: continue
        k, a = lab
        if k == 'syllabus': continue
        seen.append(lab)
        ok = (not want_k and k == 'court') or (want_k in ('plurality', 'own') and k in ('plurality', 'court') and want_a.lower() in a.lower()) \
            or (want_k and want_k == k and want_a.lower().replace('’', "'") in a.lower().replace('’', "'")) \
            or (want_k == 'concurrence' and k == 'part' and want_a.lower() in a.lower())
        if ok: return both[r[0]:r[1]], None
    return None, (f'in the PDF but in {seen[0][0]} {seen[0][1]}' if seen else 'not in the PDF either')


COURT = {'majority', 'plurality', 'percuriam'}
KIND = {'concurrence', 'dissent', 'plurality', 'part'}


def spaces(s): return ' '.join(s.split())


def oid(o): return str(o['id']) if o.get('id') is not None else '-'.join(x for x in [o.get('k', ''), spaces(o.get('a') or '')] if x)


def locate(d, quote):
    """Every (opinion index, paragraph index, start, end) where the quotation sits inside one paragraph."""
    hits = []
    for oi, o in enumerate(d['ops']):
        for pi, p in enumerate(o['p']):
            if not (isinstance(p, list) and p and isinstance(p[0], str)): continue
            r = find(p[0], quote)
            if r: hits.append((oi, pi, r[0], r[1]))
    return hits


def page_at(d, oi, pi, pos):
    """U.S. Reports page at a point in the text, from the page markers [[offset, page], ...] in each paragraph."""
    pg = None
    for o_i, o in enumerate(d['ops'][:oi + 1]):
        for p_i, p in enumerate(o['p']):
            if (o_i, p_i) > (oi, pi): break
            for m in (p[1] if len(p) > 1 and isinstance(p[1], list) else []):
                if isinstance(m, list) and len(m) == 2 and ((o_i, p_i) < (oi, pi) or m[0] <= pos): pg = m[1]
    return pg if pg is not None else d.get('first')


def us_page(c, pg):
    """pg if it can be a page of the case's U.S. Reports citation, else None: some texts mark Supreme Court Reporter pages."""
    m = re.match(r'\d+ U\. ?S\. (\d+)$', c.get('cit') or '')
    if not m: return pg   # no U.S. Reports citation yet: the page shows no page number
    return pg if str(pg or '').isdigit() and 0 <= int(pg) - int(m.group(1)) <= 500 else None


def plain(x):
    """Lower case without accents: scans print "Brandéis"."""
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFKD', x) if not unicodedata.combining(c)).lower()


def who_ok(o, want_k, want_a):
    k, a = o.get('k', ''), plain(o.get('a') or '')
    want_a = plain(want_a)
    if not want_k: return k in COURT
    if want_k in ('plurality', 'own'): return k in ('plurality', 'majority') and named(want_a, a)
    return k in (want_k, 'part') and named(want_a, a)


problems, pending, checked = [], [], {'opinion': 0, 'block': 0, 'pdf': 0, 'doctrine-texts': 0, 'key-passages': 0}


def check(did, q):
    cid, text, who = q
    want_k, want_a, show = (who.split(':') + ['', ''])[:3] if who else ('', '', '')
    if cid not in S: problems.append(f'{did}: no case {cid}'); return None
    c = S[cid]
    fixed = next((p for (i, w), p in DE.PAGE.items() if i == cid and text.startswith(w)), None)
    out = lambda txt, oi, od, pg, chk: [cid, want_k or 'court', show or want_a, spaces(txt), oi, od, fixed or pg, chk]
    if cid in getattr(DE, 'PDF', {}):
        # the site's text first (it gives a passage link); the Court's PDF for what that text lacks or misattributes
        n_p, n_w = len(problems), len(pending)
        n_c = dict(checked)
        r = check_site(did, q, c, want_k, want_a, out)
        # a scan that runs every opinion together can't show whose words these are: the PDF's running heads can
        merged = cid not in OP_ERR and len((opinion(cid) or {'ops': []})['ops']) == 1
        if r and not merged: return r
        checked.update(n_c)
        del problems[n_p:], pending[n_w:]
        txt, why = check_pdf(cid, text, want_k, want_a)
        if txt and r:   # words in the site's text (so the passage link works), author and page from the PDF
            checked['opinion'] += 1
            return r[:6] + [txt[1] if isinstance(txt, tuple) else r[6], 'opinion']
        if txt:
            pg = None
            if isinstance(txt, tuple): txt, pg = txt
            checked['pdf'] += 1
            return out(txt, None, None, pg, 'pdf') + [DE.PDF[cid]]
        problems.append(f'{did}: {c["n"]}: {why}: {text[:60]}…'); return None
    return check_site(did, q, c, want_k, want_a, out)


def check_site(did, q, c, want_k, want_a, out):
    cid, text, who = q
    d = opinion(cid)
    if d:
        hits = locate(d, text)
        good = [h for h in hits if who_ok(d['ops'][h[0]], want_k, want_a)]
        if good:
            if len({(h[0]) for h in good}) > 1 or len(good) > 1:
                good.sort(key=lambda h: (h[0], h[1]))   # several places: link the first; the reader finds it there too
            oi, pi, a, b = good[0]
            o = d['ops'][oi]
            checked['opinion'] += 1
            txt = o['p'][pi][0][a:b]
            # the reader refuses a passage link whose words occur more than once in the case: link only a unique passage
            whole = ' '.join(spaces(p[0]) for op in d['ops'] for p in op['p'] if isinstance(p, list) and p and isinstance(p[0], str))
            uniq = whole.count(spaces(txt)) == 1
            return out(txt, oi if uniq else None, oid(o) if uniq else None, us_page(c, page_at(d, oi, pi, a)), 'opinion')
        if hits:
            o = d['ops'][hits[0][0]]
            if len(d['ops']) == 1 and want_k:
                # the scan runs every opinion together: the words are checked, the author is the pick's
                oi, pi, a, b = hits[0]
                checked['block'] += 1
                return out(o['p'][pi][0][a:b], None, None, us_page(c, page_at(d, oi, pi, a)), 'block')
            problems.append(f'{did}: {c["n"]}: found in {o.get("k")} {o.get("a")}, not {who or "the Court"}: {text[:60]}…')
            return None
        # across paragraph breaks: verify, but no passage link
        for oi, o in enumerate(d['ops']):
            joined = '\n'.join(p[0] for p in o['p'] if isinstance(p, list) and p and isinstance(p[0], str))
            r = find(joined, text)
            if r and who_ok(o, want_k, want_a):
                checked['opinion'] += 1
                return out(joined[r[0]:r[1]], None, None, None, 'opinion')
        problems.append(f'{did}: {c["n"]}: quote not in the opinion text: {text[:70]}…')
        return None
    for src, passage in SECOND.get(cid, []):
        r = find(passage, text)
        if r:
            checked[src] += 1
            return out(passage[r[0]:r[1]], None, None, None, src)
    pending.append(f'{did}: {c["n"]} ({who or "Court"}): {text[:70]}…  [{OP_ERR.get(cid, "no text")}]')
    return None


def holding(cid):
    rows = SUM.get(cid) or []
    for lab, src, t in rows:
        if lab == 'Holding' and src == 'supremecourt.gov': return [t, 'Holding (supremecourt.gov)']
    for lab, src, t in rows:
        if lab == 'Summary': return [t, f'Summary ({src})']
    return None


def main():
    cases, docs = {}, {}
    for did, spec in DE.E.items():
        ids = {x['id'] for x in spec['steps']}
        steps = []
        for st in spec['steps']:
            if st['st'] not in STATUSES: problems.append(f'{did}/{st["id"]}: unknown status {st["st"]}')
            if st['by'] and st['by'] not in ids: problems.append(f'{did}/{st["id"]}: replaced by unknown step {st["by"]}')
            qs = [r for r in (check(did, q) for q in st['q']) if r]
            for cid in st['cases']:
                if cid not in S: problems.append(f'{did}/{st["id"]}: no case {cid}'); continue
            steps.append({'id': st['id'], 'y': st['y'], 't': st['t'], 'st': st['st'], 'by': st['by'], 's': st['s'],
                          'c': [x for x in st['cases'] if x in S], 'q': qs})
        opens = []
        for o in spec['open']:
            pos = [{'t': p['t'], 's': p['s'], 'q': [r for r in (check(did, q) for q in p['q']) if r]} for p in o['pos']]
            opens.append({'t': o['t'], 's': o['s'], 'pos': pos})
        docs[did] = {'arc': spec['arc'], 'now': spec['now'], 'steps': steps, 'open': opens}
        used = {x for s in steps for x in s['c']} | {q[0] for s in steps for q in s['q']} | {q[0] for o in opens for p in o['pos'] for q in p['q']}
        for cid in used:
            c = S[cid]
            cases[cid] = [c['n'], c.get('cit') or '', c.get('y') or 0, holding(cid), cid in LOCAL or cid in R2]

    # the app gates the Evolution tab on a list of doctrine ids; keep it in step with the data
    m = re.search(r'const EVOLUTION = new Set\(\[([^\]]*)\]\)', open(APP, encoding='utf-8').read())
    app_ids = set(re.findall(r"'([a-z0-9-]+)'", m.group(1))) if m else set()
    if app_ids != set(docs): problems.append(f'docs/app-doctrines.js EVOLUTION lists {sorted(app_ids)}, data has {sorted(docs)}')

    print('checked:', ', '.join(f'{n} against {k}' for k, n in checked.items() if n))
    if pending:
        print(f'{len(pending)} quotation(s) pending (opinion text not readable here):')
        for p in pending: print(' -', p)
    if problems:
        print(f'{len(problems)} problem(s); nothing written:')
        for p in problems: print(' -', p)
        sys.exit(1)
    if pending and not ALLOW_PENDING:
        print('pending quotations: nothing written (run where the R2 mirror is reachable, or pass --allow-pending)'); sys.exit(1)
    if PROBE: print('probe: nothing written'); sys.exit(0)
    doc = {'generated': datetime.date.today().isoformat(), 'pending': len(pending),
           'src': 'Opinion text: Caselaw Access Project (Harvard Law School Library) and supremecourt.gov; holdings: supremecourt.gov or Oyez',
           'cases': cases, 'd': docs}
    open(OUT, 'w', encoding='utf-8').write('window.DOCTRINE_EVOLUTION=' + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'wrote {os.path.relpath(OUT, ROOT)} ({os.path.getsize(OUT):,} bytes): {len(docs)} doctrines, {sum(checked.values())} quotations')


if __name__ == '__main__':
    main()
