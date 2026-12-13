"""Rebuild paragraphs from text extracted from a court's PDF (CourtListener's <pre> opinions, court RSS PDFs).

The extracted text keeps the PDF's lines: hard wraps, end-of-line hyphenation, page headers ("USCA11 Case: 21-14454 Document:
35-1 Date Filed: ... Page: 3 of 21"), running heads ("2  Opinion of the Court  21-14454", "No. 11-1888   3"), page numbers,
footnotes at the foot of each page, double spacing. pdf_paras() returns the body as paragraphs (text, flag) with the page
furniture dropped and the words joined back, plus the footnotes it could separate, as (label, text). Words are never changed
apart from rejoining a word the PDF broke across lines (checked against the corpus word counts in vocab()).
"""
import collections
import json
import os
import re

_V = {}


def vocab():
    if 'v' not in _V:
        p = 'data/raw/opclean/vocab.json'          # opinion_cleanup.py --vocab (plain and hyphenated word counts, lowercase)
        _V['v'] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    return _V['v']


CTRL = re.compile('[\x00-\x08\x0b\x0e-\x1f\x7f-\x9f\u200b-\u200d\ufeff\ue000-\uf8ff]')   # controls, zero-width, private use (PDF brace glyphs)
JUNK = re.compile(r'^(?:USCA\d+\s+)?(?:(?:Case|Appeal|Appellate Case):?\s*\S+\s+(?:Doc(?:ument)?|Date Filed|Page|Filed)\b'
                  r'|Document: ?\d|Date Filed: |Page: ?\d+|Page \d+ of \d+|Filed: ?\d{1,2}/|Entered on FLSD|Pg: ?\d+ of|Entry ID: ?\d)', re.I)
PAGENO = re.compile(r'^(?:-\s*\d{1,3}\s*-|\d{1,3}|Page \d{1,3}|\[\d{1,3}\])$')
DOCKET = re.compile(r'^(?:(?:Nos?\.|Case No\.)\s*)?\d{1,2}[-–]\d{2,6}(?:[,;&\s]+(?:and\s+)?\d{1,2}[-–]\d{2,6})*$')
HEAD_NUM = re.compile(r'^\d{1,3}\s{2,}\S|\S\s{2,}\d{1,3}$')
TERM = re.compile(r'[.?!:;”"’)\]]$')
ABBR = re.compile(r'(?:\b[A-Z]|\bv|\bNo|\bNos|\bInc|\bCo|\bCorp|\bLtd|\bMr|\bMs|\bMrs|\bDr|\bSt|\bJr|\bSr|\bcf|\be\.g|\bi\.e|\bU\.S|\bal|\bart|\bch|\bcl|\bamend|\bJ|\bJJ|\bCir|\bApp|\bSupp|\bF|\bId|\bid|\bat|\bn|\bp|\bpp|\bVol|\bGen|\bAtty|\bAss.n|\bDep.t|\bGov.t|\bComm.n)\.$')


def ends(s):
    """The line ends a sentence (not an initial or an abbreviation such as 'v.' or 'No.')."""
    return bool(TERM.search(s)) and not ABBR.search(s)
SUSPEND = {'and', 'or', 'to', 'nor', 'through', 'but', 'versus', 'than', 'as'}


def join_hyphen(left, right):
    """left ends with 'x-' (a word broken at a line end), right starts the next line. Returns the joint: '' (rejoin the word),
    '-' (keep the hyphen of a real compound) or '- ' (a suspended hyphen: 'pre- and post-trial')."""
    m1 = re.search(r'([A-Za-z]+)[-\u2010]$', left)
    m2 = re.match(r'([A-Za-z]+)', right)
    hy = left[-1]
    if not m1 or not m2:
        return hy
    w1, w2 = m1.group(1).lower(), m2.group(1)
    if w2.lower() in SUSPEND and right[len(w2):len(w2) + 1] in (' ', ''):
        return hy + ' '
    if not w2[0].islower():
        return hy
    V = vocab()
    j, h = V.get(w1 + w2.lower(), 0), V.get(w1 + '-' + w2.lower(), 0)
    if h > j:
        return hy
    return ''


def _lines(raw):
    """[(indent, text, kind)] with kind 'L' (line), 'B' (blank), 'P' (page break)."""
    out = []
    raw = CTRL.sub('', raw.replace('\r\n', '\n').replace('\r', '\n')).replace(' ', ' ')
    for line in raw.split('\n'):
        parts = line.split('\x0c')
        for i, part in enumerate(parts):
            if i:
                out.append((0, '', 'P'))
            s = part.rstrip()
            if not s.strip():
                if i == 0 or part:
                    out.append((0, '', 'B'))
                continue
            st = s.lstrip(' \t')
            out.append((len(s) - len(st), st, 'L'))
    return out


def _furniture(lines):
    """Mark page headers, running heads and page numbers as page breaks."""
    key = lambda s: re.sub(r'\d+', '#', re.sub(r'\s+', ' ', s))
    cnt = collections.Counter(key(s) for _, s, k in lines if k == 'L' and len(s) < 100)
    out = []
    for ind, s, k in lines:
        if k == 'L':
            plain = re.sub(r'\s+', ' ', s)
            if JUNK.match(plain) or (cnt[key(s)] >= 3 and (HEAD_NUM.search(s) or DOCKET.match(plain))):
                k, s = 'P', ''
        out.append((ind, s, k))
    # a bare number is a page number at a page's edge (next to a header, a form feed or the ends of the text); elsewhere it
    # is a footnote number on its own line (Tenth Circuit), kept for _split_footnotes
    L = [i for i, x in enumerate(out) if x[2] != 'B']
    pos = {i: n for n, i in enumerate(L)}
    for i, (ind, s, k) in enumerate(out):
        if k == 'L' and PAGENO.match(re.sub(r'\s+', ' ', s)):
            n = pos[i]
            near = [out[L[m]][2] for m in range(n - 2, n + 3) if m != n and 0 <= m < len(L)]
            if n <= 1 or n >= len(L) - 2 or 'P' in near or not re.fullmatch(r'\d{1,3}', s.strip()):
                out[i] = (ind, '', 'P')
    return out


def _split_footnotes(lines):
    """Footnotes sit at the foot of a page, starting with the next footnote number (or *), after the body has used that
    number as a mark. Returns body lines and [(label, [lines])]."""
    pages, cur = [], []
    for x in lines:
        if x[2] == 'P':
            if any(y[2] == 'L' for y in cur):      # a page number or header right after a form feed is one break, not two
                pages.append(cur)
                cur = []
        else:
            cur.append(x)
    pages.append(cur)
    if len(pages) < 2:
        return lines, []
    body, notes = [], []
    nf = 1
    seen = ''                       # body text since the last footnote, to check the mark is there
    note_pg = -9
    for pi, pg in enumerate(pages):
        start = None
        idx = [i for i, x in enumerate(pg) if x[2] == 'L']
        for n, i in enumerate(idx):
            if n == 0:
                continue
            s = pg[i][1]
            m = re.match(r'^(?:(\*{1,3}|†|‡)(?:\s+|$)|(\d{1,3})\s*)(?=[A-Z“"(\[§]|$)', s)
            if m and not m.group(1) and m.end() == len(s) and n == len(idx) - 1:
                m = None
            if not m:
                continue
            if m.group(2):
                k = int(m.group(2))
                if not (nf <= k <= nf + 3 or (k == 1 and nf > 1 and n >= len(idx) // 3)):   # a separate opinion starts again at 1
                    continue
                if not re.search(r'(?:[A-Za-z.,;:”"’)\]]\s?)' + str(k) + r'(?=\s|$|[.,;])', seen + ' ' + ' '.join(pg[j][1] for j in idx[:n])):
                    continue
                nf = k
            elif n < len(idx) // 3:
                continue
            start = i
            # a bare number whose note's first line came out just above it (Fourth Circuit PDFs): the line before that ends with
            # the mark, and the line between starts the note
            if m.group(2) and m.end() == len(s) and n >= 2 and re.match(r'[A-Z“"(]', pg[idx[n - 1]][1]) \
                    and re.search(r'(?:[A-Za-z.,;:”"’)\]]\s?)' + m.group(2) + r'$', pg[idx[n - 2]][1]):
                start = idx[n - 1]
                before = (start, m.group(2), i)
            else:
                before = None
            break
        # the rest of a footnote the previous page left unfinished: the last block at the page foot (above this page's own
        # footnotes) that follows a blank line and starts at the margin, where body paragraphs start indented (D.C. Circuit)
        if notes and note_pg == pi - 1 and notes[-1][1] and not ends(notes[-1][1][-1][1]):
            end = start if start is not None else len(pg)
            ids = [i for i in idx if i < end]
            longi = [pg[i][0] for i in ids if len(pg[i][1]) > 40]
            cont = None
            if len(ids) >= 4 and longi:
                b0 = collections.Counter(longi).most_common(1)[0][0]
                firsts = [i for n, i in enumerate(ids) if n and pg[i - 1][2] == 'B']
                indented = sum(1 for i in firsts if pg[i][0] >= b0 + 3)
                for i in reversed(ids[2:]):
                    if pg[i - 1][2] == 'B' and pg[i][0] <= b0 + 1 and indented:
                        cont = i
                        break
            if cont is not None and sum(1 for i in ids if i >= cont) <= 0.6 * len(ids):
                notes[-1][1].extend(x for x in pg[cont:end] if x[2] == 'L')
                d = end - cont
                pg = pg[:cont] + pg[end:]
                idx = [i for i, x in enumerate(pg) if x[2] == 'L']
                if start is not None:
                    start -= d
                    if before:
                        before = (before[0] - d, before[1], before[2] - d)
        if start is not None:
            note_pg = pi
        if start is None:
            body.extend(pg)
            body.append((0, '', 'P'))
            seen += ' ' + ' '.join(x[1] for x in pg if x[2] == 'L')
            continue
        body.extend(pg[:start])
        body.append((0, '', 'P'))
        cur = None
        for ii, x in enumerate(pg[start:], start):
            if x[2] != 'L' or re.fullmatch(r'\((?:Continued|continued)\)', x[1].strip()):
                continue
            if before and ii == before[0]:
                cur = [before[1], [x]]
                notes.append(cur)
                continue
            if before and ii == before[2]:
                nf = int(before[1]) + 1
                continue
            m = re.match(r'^(?:(\*{1,3}|†|‡)(?:\s+|$)|(\d{1,3})\s*(?=[A-Z“"(\[§]|$)|(\d{1,3})\s+(?=\d))', x[1])
            if m and m.group(3):
                m = re.match(r'^()(\d{1,3})\s+', x[1]) if int(m.group(3)) == nf else None
            if m and m.group(2) and int(m.group(2)) in (nf, nf + 1):
                nf = int(m.group(2))
            if m and (not m.group(2) or int(m.group(2)) == nf):
                cur = [m.group(1) or m.group(2), [(x[0], x[1][m.end():], 'L')]]
                notes.append(cur)
                if m.group(2):
                    nf += 1
            elif cur:
                cur[1].append(x)
        seen = ''
    while body and body[-1][2] == 'P':
        body.pop()
    return body, [(lab, ls) for lab, ls in notes]


def _join(ls):
    """Join a paragraph's lines, rejoining words broken at line ends."""
    out = ''
    for _, s, _ in ls:
        s = re.sub(r'\s+', ' ', s).strip()
        if not out:
            out = s
        elif re.search(r'[A-Za-z][-\u2010]$', out) and re.match(r'[A-Za-z]', s):
            j = join_hyphen(out, s)
            out = out[:-1] + j + s
        elif out.endswith(('—', '–')) and not out.endswith((' —', ' –')):
            out += s
        else:
            out += ' ' + s
    return out


def _paras(lines):
    L = [x for x in lines if x[2] == 'L']
    if not L:
        return []
    nl = len(L)
    after_blank = 0
    for i, x in enumerate(lines[:-1]):
        if x[2] == 'L' and lines[i + 1][2] == 'B':
            after_blank += 1
    double = after_blank > 0.5 * nl
    long_ind = [x[0] for x in L if len(x[1]) > 40]
    base = collections.Counter(long_ind or [x[0] for x in L]).most_common(1)[0][0]
    widths = sorted(x[0] + len(x[1]) for x in L)
    typical = widths[int(len(widths) * 0.8)] if widths else 80
    paras = []
    cur = []
    blank = page = False
    prev = None

    def heading(x):
        s = x[1]
        return len(s) < 70 and (re.match(r'^(?:[IVXL]+|[A-Z]|\d{1,2}|[a-z])\.\s{2,}\S', s) or re.match(r'^(?:[IVXL]+|[A-Z]|\d{1,2}|[a-z])\.?(?:\s|$)', s) and len(s) < 60 and (x[0] >= base + 8 or s.isupper() or len(s) < 6)
                                or (s.isupper() and len(s) > 3 and x[0] >= base + 2) or x[0] >= base + 15)

    for x in lines:
        if x[2] == 'B':
            blank = True
            continue
        if x[2] == 'P':
            page = True
            continue
        new = False
        if prev is None:
            new = True
        else:
            pind, ps = prev
            pshort = pind + len(ps) < 0.75 * typical
            if blank and not double and not page:
                new = True
            elif (heading(x) and not (re.search(r'§|U\.S\.|\d[.,;]?$', x[1]) and not ends(ps) and not pshort)) \
                    or (cur and heading(cur[-1]) and len(cur) == 1 and not re.search(r'§|U\.S\.|\d[.,;]?$', cur[-1][1])):
                new = True
            elif x[0] >= base + 2 and x[0] != pind and (ends(ps) or pshort):
                new = True
            elif x[0] <= base + 1 and pind >= base + 3 and len(cur) >= 2 and all(c[0] >= base + 3 for c in cur[1:]) and (ends(ps) or pshort):
                new = True                         # back to the margin after an indented block quote
            elif pshort and ends(ps) and not page:
                new = True
        if new and cur:
            paras.append(cur)
            cur = []
        cur.append(x)
        prev = (x[0], x[1])
        blank = page = False
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        flag = 1 if len(p) >= 2 and all(c[0] >= base + 3 for c in p[1:]) and p[0][0] >= base + 3 else 0
        t = _join(p)
        if t:
            out.append((t, flag))
    return out


def place_marks(paras, fns):
    """Find each separated footnote's mark in the body, in order: the number right after punctuation ('trial. 1 The',
    'withheld.1') or glued to a lowercase word ('record3'). Returns [(para index, offset in the new text, footnote index)] and
    the body texts with the marks taken out; footnotes whose mark is not found are left unplaced (callers keep them after
    the opinion)."""
    texts = list(paras)
    out = []
    pi, pos = 0, 0
    for fi, (lab, _) in enumerate(fns):
        if not lab.isdigit():
            rx = re.compile(r'(?<=[A-Za-z.,;:”"’)\]])\s?' + re.escape(lab) + r'(?=\s|$)')
        else:
            rx = re.compile(r'(?<!No\. )(?<!Nos\. )(?<!§ )(?:(?<=[.,;:”"’)\]])\s?|(?<=[a-z])|(?<=[A-Z]{4}))' + lab + r'(?=\s|$|[.,;:])(?![.,:]\d)')
        for j in range(pi, min(len(texts), pi + 40)):
            m = rx.search(texts[j], pos if j == pi else 0)
            if m:
                t = texts[j]
                texts[j] = t[:m.start()] + t[m.end():]
                out.append((j, m.start(), fi))
                pi, pos = j, m.start()
                break
    return out, texts


RX_SC = re.compile(r'\b([A-Z]) ([A-Z]{2,})\b')


def _sc_ok(m):
    """'U NITED' -> 'UNITED': small capitals the PDF split after the first letter (Seventh Circuit captions). Only when the
    joined word is common and the remainder is not a word of its own ('A NEW' stays)."""
    V = vocab()
    j, r = V.get((m.group(1) + m.group(2)).lower(), 0), V.get(m.group(2).lower(), 0)
    return j >= 20 and r * 20 < j


def fix_smallcaps(texts):
    n = sum(1 for t in texts for m in RX_SC.finditer(t) if _sc_ok(m))
    if n < 3:
        return texts
    return [RX_SC.sub(lambda m: m.group(1) + m.group(2) if _sc_ok(m) else m.group(0), t) for t in texts]


def pdf_paras(raw, footnotes=True):
    lines = _furniture(_lines(raw))
    notes = []
    if footnotes:
        lines, notes = _split_footnotes(lines)
    paras = _paras(lines)
    fns = []
    for lab, ls in notes:
        t = ' '.join(t for t, _ in _paras(ls))
        if t:
            fns.append((lab, t))
    texts = fix_smallcaps([t for t, _ in paras] + [t for _, t in fns])
    paras = [(texts[i], f) for i, (_, f) in enumerate(paras)]
    fns = [(lab, texts[len(paras) + i]) for i, (lab, _) in enumerate(fns)]
    return paras, fns
