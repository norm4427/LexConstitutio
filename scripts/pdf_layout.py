"""Read a U.S. Reports PDF (preliminary print, bound volume or slip opinion) by its page layout, for build_opinions_slip.py.

pdftotext gives the lines in reading order but loses what the page shows: which lines are footnotes, where a paragraph starts and
which letters are one glyph. A footnote that runs onto the next page (often the counsel footnote, a list of amicus briefs) was
therefore read as the end of the opinion's own sentence ("convicted Twyford of aggra-their respective States as follows ...").
Here the type decides: opinion text is set in 11 point and notes in 9 point at the foot of the page, paragraphs start with an
indent, a line-end break is a soft hyphen (a printed hyphen is a plain one), note marks are superscripts, and a "fi" or "fl" glyph
is wider than an "f" (the PDFs' fonts report all three as "f").

    ops = parse(path)   ->  (volume, first page, [op]) or None
    op = {'k','a','p': [[text, stars, notes, italics, flag]], 'fn': [[label, [[text, italics]]]]}     offsets are in the text

Needs PyMuPDF. Test: python scripts/pdf_layout.py file.pdf
"""
import collections
import re
import sys

try:
    import pymupdf
except ImportError:          # older PyMuPDF
    import fitz as pymupdf

AUTH = re.compile(r"^(?:Chief Justice|Justice) [A-Z][^.]{2,260}?(?:, |\. )?(delivered|announced|concurring|dissenting|filed)\b[^\n]*?\.[*†‡]*$", re.I)
START = re.compile(r"^(?:(?:Chief Justice|Justice) [A-Z][\w’'.-]+ (?:delivered|announced)\b|per curiam\.$)", re.I)
SLUG = re.compile(r'^\d{3}US\d+ Unit: ')      # the typesetter's line at the head of some preliminary prints
LEAD = re.compile(r'^(?:Chief Justice|Justice|per curiam\.$)', re.I)
LEAD_ORDERS = re.compile(r'^(?:(?:Statement|Opinion|Memorandum) of )?(?:The )?(?:Chief Justice|Justice)\b')
START_ANY = re.compile(r"^(?:Chief Justice|Justice) [A-Z][\w’'.-]+(?:,? (?:with whom|delivered|announced)|, (?:concurring|dissenting))\b", re.I)
CITE_AS = re.compile(r"Cite as: (\d+) U\. ?S\. (\d+|_+|–+|—+)")
WIDE_F = 0.47                # glyph width / type size: "f" is 0.33 (italic too), "fi" and "fl" are 0.56


class Line:
    __slots__ = ('x', 'x1', 'y', 'size', 'ch')

    def text(self):
        return ''.join(c[0] for c in self.ch)


def page_lines(page, fix):
    """The page's lines, top to bottom; a line = characters [char, italic, superscript]. fix(word, wide) spells out ligatures."""
    segs = []
    for b in page.get_text('rawdict')['blocks']:
        for l in b.get('lines', []):
            if abs(l['dir'][0] - 1) > 0.01:
                continue
            cs = []
            for s in l['spans']:
                if 'Arial' in s['font'] and s['size'] > 15:      # the "Page Proof Pending Publication" watermark
                    continue
                it = 'Italic' in s['font'] or bool(s['flags'] & 2)
                sc = 'SC' in s['font']                            # small capitals: every F is wide
                for c in s['chars']:
                    cs.append((c['c'], it, s['size'], c['bbox'][0], c['bbox'][2], c['origin'][1], sc))
            if any(not c[0].isspace() for c in cs):
                size = collections.Counter()
                for c in cs:
                    size[round(c[2], 1)] += 1
                z = size.most_common(1)[0][0]
                base = collections.Counter(round(c[5], 1) for c in cs if round(c[2], 1) == z).most_common(1)[0][0]
                segs.append([base, cs[0][3], z, cs])
    segs.sort(key=lambda s: (s[0], s[1]))
    rows = []
    for s in segs:                                               # pieces of one printed line (justified text, raised marks)
        if rows and (abs(rows[-1][0] - s[0]) < 2.5 or (s[2] < 7.6 and all(c[0].isdigit() or c[0].isspace() for c in s[3]) and abs(rows[-1][0] - s[0]) < 6)):
            rows[-1][3].append(s)
            if s[2] > rows[-1][2]:
                rows[-1][0], rows[-1][2] = s[0], s[2]
        else:
            rows.append([s[0], s[1], s[2], [s]])
    out = []
    for y, _, z, parts in rows:
        parts.sort(key=lambda s: s[1])
        L = Line()
        L.y, L.size, L.ch = y, z, []
        cs = []
        for p in parts:
            if cs and not cs[-1][0].isspace() and p[3][0][3] - cs[-1][4] > 1.2:
                cs.append((' ', False, z, 0, 0, y, False))
            cs.extend(p[3])
        L.x = next(c[3] for c in cs if not c[0].isspace())
        L.x1 = max(c[4] for c in cs if not c[0].isspace())
        word = []

        def flush():
            if word:
                w = ''.join(c[0] for c in word)
                wide = [i for i, c in enumerate(word) if c[0] == 'f' and not c[6] and (c[4] - c[3]) / c[2] > WIDE_F]
                f = fix(w, wide) if wide else {}
                for i, c in enumerate(word):
                    L.ch.append([c[0] + f.get(i, ''), c[1], False])
                word.clear()
        for c in cs:
            if c[0].isalpha() or c[0] == '\xad':
                word.append(c)
                continue
            flush()
            sup = c[0].isdigit() and c[2] < 0.78 * z and c[5] < y - 1
            t = ' ' if c[0].isspace() else c[0]
            if t == ' ' and (not L.ch or L.ch[-1][0] == ' '):
                continue
            L.ch.append([t, c[1], sup])
        flush()
        for i in range(1, len(L.ch)):                            # a star or dagger set against a word marks a note
            if L.ch[i][0] in ('*', '†', '‡') and L.ch[i - 1][0][-1] not in ' *' and not (i + 1 < len(L.ch) and L.ch[i + 1][0][0].isalnum()):
                L.ch[i][2] = True
        while L.ch and L.ch[-1][0] == ' ':
            L.ch.pop()
        if L.ch and not SLUG.match(L.text()):
            out.append(L)
    return out


class Para:
    join = None

    def __init__(self, flag=0):
        self.ch, self.stars, self.flag = [], [], flag

    def add(self, line, stars=()):
        ch = line.ch if isinstance(line, Line) else line
        whole = 0
        if self.ch:
            last = self.ch[-1][0]
            if last == '\xad' or last == '-' and self.breaks(ch):
                self.ch.pop()
                whole = next((i + 1 for i, c in enumerate(ch) if c[0] == ' '), len(ch))   # the page mark goes after the word
            elif last not in '-—–/' or (last in '—–-' and len(self.ch) > 1 and self.ch[-2][0] == ' '):
                self.ch.append([' ', self.ch[-1][1] and ch[0][1], False])
        for s in stars:
            self.stars.append((len(self.ch) + whole, s))
        self.ch.extend(list(c) for c in ch)

    def breaks(self, ch):
        if not Para.join:
            return False
        w1 = re.search(r'([A-Za-z]+)-$', ''.join(c[0] for c in self.ch[-30:]))
        w2 = re.match(r'[a-z]+', ''.join(c[0] for c in ch[:30]))
        return bool(w1 and w2 and Para.join(w1.group(1), w2.group(0)))

    def finish(self, marks=()):
        """text, stars, marks [(offset, number)], italics; marks: the notes there are (any other raised number stays in the text)"""
        if self.ch and self.ch[-1][0] == '\xad':
            self.ch[-1][0] = '-'
        t, pos, mk, it, i = [], 0, [], [], 0
        offs = []
        while i < len(self.ch):
            c = self.ch[i]
            offs.append(pos)
            j = i
            while marks and j < len(self.ch) and self.ch[j][2] and self.ch[j][0][0].isdigit() == c[0][0].isdigit():
                j += 1
            lab = ''.join(x[0] for x in self.ch[i:j])
            if j > i and lab in marks:
                mk.append((pos, lab))
                offs.extend([pos] * (j - i - 1))
                i = j
                continue
            if c[0] != '\xad':
                if c[1]:
                    if it and it[-1][1] == pos:
                        it[-1][1] = pos + len(c[0])
                    else:
                        it.append([pos, pos + len(c[0])])
                t.append(c[0])
                pos += len(c[0])
            i += 1
        offs.append(pos)
        text = ''.join(t)
        ital = []
        for a, b in it:
            while a < b and text[a] == ' ':
                a += 1
            while b > a and text[b - 1] == ' ':
                b -= 1
            if b > a:
                ital.append([a, b])
        return text, [[offs[a], s] for a, s in self.stars], mk, ital


def kind_of(s):
    s = s.lower()
    if 'delivered the opinion' in s or 'announced the judgment' in s or s.startswith('per curiam'):
        return 'majority'
    if 'dissenting' in s and 'concurring' in s:
        return 'part'
    return 'dissent' if 'dissenting' in s else 'concurrence'


def note_start(L, base):
    """'5' or '*' when a small line starts a footnote"""
    t = L.text()
    if t[:1] in '*†‡' and not re.match(r'^\*( \*)+$', t):
        return t[0]
    n = ''
    for c in L.ch:
        if c[2]:
            n += c[0]
        else:
            break
    if n:
        return n
    m = re.match(r'^(\d{1,3}) ?(?=[A-Z“"‘(\[§])', t)
    return m.group(1) if m and base + 4 < L.x < base + 16 else None


def parse(path, fix, join=None, log=None, cite=None, pages=None, auth=None):
    """cite: (volume, first page) to use when the print itself does not give them; join(w1, w2): does
    a hyphen at a line end break one word (asked only of PDFs without soft hyphens); pages: the lines to read instead of a file,
    with auth, the pattern of the lines that begin an opinion (short_rulings_pdf.py: opinions among the Court's orders)"""
    own = pages is not None
    if not own:
        pages = [page_lines(p, fix) for p in pymupdf.open(path)]
    auth, start = auth or AUTH, auth or START
    lead = LEAD_ORDERS if own else LEAD
    soft = sum(L.ch[-1][0] == '\xad' for ls in pages for L in ls)
    Para.join = join if join and soft < len(pages) else None
    n = collections.Counter()
    for ls in pages:
        for L in ls:
            n[round(L.size)] += len(L.ch)
    big = max((z for z in n if n[z] > 0.1 * sum(n.values())), default=11)
    vol = first = None
    for ls in pages[:2]:                                         # the cover page of a preliminary print
        t = ' '.join(L.text() for L in ls)
        m, m2 = re.search(r'Volume (\d+) U\. ?S\.', t), re.search(r'\bPages? (\d+)', t)
        if m and m2 and vol is None:
            vol, first = int(m.group(1)), int(m2.group(1))
    if own:
        vol, first = cite
    elif cite and vol is None and pages[0] and re.match(r'^%d OCTOBER TERM' % cite[1], pages[0][0].text()):
        vol, first = cite
    ops, cur, para = [], None, None
    open_note = None            # the note a page foot is in the middle of: Para, or None for counsel notes
    dropped, carry = [], []

    def close():
        nonlocal para
        para = None

    def new_op(label):
        nonlocal cur
        close()
        label = re.sub(r'[*†‡]+$', '', label)
        cur = {'k': kind_of(label), 'label': label, 'paras': [], 'notes': {}, 'order': []}
        ops.append(cur)

    for ls in pages:
        if not ls:
            continue
        page_no = None
        head = ls[0]
        ht = head.text()
        m = CITE_AS.search(ht)
        if m and vol is None:
            vol, first = int(m.group(1)), int(m.group(2)) if m.group(2).isdigit() else None
        h = re.match(r'^(\d{1,4}) \S', ht) or re.search(r' (\d{1,4})$', ht)
        if head.size < big - 0.8 and (h or m):
            page_no = int(h.group(1)) if h else None
            y0 = head.y
            k = 0
            while k < len(ls) and ls[k].size < big - 0.8 and ls[k].y < y0 + 32:
                k += 1
            ls = ls[k:]
        if not ls:
            continue
        body_x = collections.Counter(round(L.x) for L in ls if L.size >= big - 0.8)
        xs = [x for x, c in body_x.items() if c >= 2] or list(body_x)
        base = min(xs) if xs else min(L.x for L in ls)
        # ---- the foot of the page: the notes are the run of small lines that ends the page
        k = len(ls)
        while k and ls[k - 1].size < big - 0.8:
            k -= 1
        foot = len(ls)
        for i in range(k, len(ls)):
            L = ls[i]
            if note_start(L, base):
                foot = i
                break
            if L.x < base + 3 and (len(ls[i:]) == 1 or L.x1 > base + 20):
                # back up to the first line of an indented note paragraph that carries over
                j = i
                if i > k and ls[i - 1].x > base + 4 and ls[i].y - ls[i - 1].y < 13:
                    j = i - 1
                foot = j
                break
        body, notes = carry + ls[:foot], ls[foot:]
        carry = []
        end = next((i for i, L in enumerate(body) if re.match(r"^Reporter[’']s Note$", L.text(), re.I)), None) if ops else None
        if end is not None:                                      # the editor's list of changes since the preliminary print
            body, notes = body[:end], []
        stars = [page_no] if page_no and first else []
        i = 0
        page_ops = [cur] if cur else []
        prev = None
        while i < len(body):
            L = body[i]
            t = L.text()
            if cur is None:
                if t != 'PER CURIAM.' and (L.size < big - 0.8 or not (lead if own else start).match(t)):
                    i += 1
                    continue
            lab = None
            if lead.match(t) and (L.x > base + 4 or cur is None):
                for take in range(1, 10):
                    q = Para()
                    for x in body[i:i + take]:
                        q.add(x)
                    lab = q.finish()[0]
                    if auth.match(lab) or re.match(r'^per curiam\.$', lab, re.I):
                        break
                    lab = None
                if not lab and L.size >= big - 0.8 and len(body) - i < 10 and START_ANY.match(t) and body[-1].text()[-1:] not in '.':
                    carry = body[i:]                             # the author line runs onto the next page
                    break
            if cur is None and not lab:
                i += 1
                continue
            if lab:
                new_op(re.sub(r"\b([A-Z])([A-Z’'-]*[A-Z])\b", lambda m: m.group(1) + m.group(2).lower(), lab) if re.match(r'(?:CHIEF )?JUSTICE ', lab) else lab)
                page_ops.append(cur)
                i += take
                prev = None
                continue
            small = L.size < big - 0.8
            gap = L.y - prev.y if prev else 0
            quote = small or is_quote(body, i, base)             # block quotes: a narrower column (or, in tables, small type)
            centred = L.x > base + 24 and not quote
            indent = L.x > base + 5 and not quote
            if quote:
                newp = para is None or not para.flag or gap > 14.5 or (prev and not small and L.x > prev.x + 8 and is_quote(body, i, base))
            else:
                newp = para is None or bool(para.flag) or indent or (prev is not None and prev_centred) or gap > 19
            if newp:
                para = Para(1 if quote else 0)
                cur['paras'].append(para)
            para.add(L, stars)
            stars = []
            prev, prev_centred = L, centred
            i += 1
        if cur is None:
            continue
        # ---- footnotes
        for L in notes:
            s = note_start(L, base)
            if s and s.isdigit():
                while L.ch and (L.ch[0][2] or L.ch[0][0].isdigit() or L.ch[0][0] == ' '):
                    L.ch.pop(0)
                owner = None
                for o in reversed(page_ops):
                    if o and s not in o['notes'] and any(c[2] for p in o['paras'] for c in p.ch) and s in mark_set(o):
                        owner = o
                        break
                if owner is None:
                    owner = next((o for o in page_ops if o and s not in o['notes'] and (s == '1' or str(int(s) - 1) in o['notes'])), page_ops[-1])
                np = Para()
                np.add(L)
                owner['notes'].setdefault(s, []).append(np)
                owner['order'].append(s)
                open_note = (owner, s)
                lastL = L
            elif s and star_owner(page_ops, s, L.text()):
                owner, mark = star_owner(page_ops, s, L.text())
                k_ = mark[0] = '%s#%d' % (s, len(owner['notes']))      # stars start again on every page
                L.ch.pop(0)
                np = Para()
                np.add(L)
                owner['notes'][k_] = [np]
                owner['order'].append(k_)
                open_note, lastL = (owner, k_), L
            elif s:
                open_note = None                    # counsel
                dropped.append(L.text())
            elif open_note:
                o, k_ = open_note
                lst = o['notes'][k_]
                q = 1 if L.x > base + 14 else 0
                if q != lst[-1].flag or (not q and L.x > base + 5 and lastL.x < base + 5):
                    lst.append(Para(q))
                lst[-1].add(L)
                lastL = L
            else:
                dropped.append(L.text())
        if end is not None:
            break
    if log is not None:
        log.extend(dropped)
    if not ops:
        return None
    out = []
    for o in ops:
        ps, labels = [], {}
        order = []
        for p in o['paras']:
            text, stars, mk, ital = p.finish(o['notes'])
            if not text:
                continue
            nn = []
            for off, lab in mk:
                if lab in o['notes'] and lab not in labels:
                    labels[lab] = len(order)
                    order.append(lab)
                    nn.append([off, labels[lab]])
                elif lab in labels:
                    pass
            ps.append([text, stars, nn, ital, p.flag])
        unplaced = [x for x in dict.fromkeys(o['order']) if x not in labels]
        fn = []
        for lab in order + unplaced:
            fn.append([lab.split('#')[0], [[*(lambda f: (f[0], f[3]))(p.finish()), p.flag] for p in o['notes'][lab]]])
        out.append({'k': o['k'], 'label': o['label'], 'p': ps, 'fn': fn, 'unplaced': unplaced})
    return vol, first, out


def is_quote(body, i, base):
    """a line of a block quote: its column starts well inside the page's (22 points as a rule), so it lines up with the line before
    or after it, or stands 11 points in from the line after it (the first line of a paragraph within the quote)"""
    L = body[i]
    if L.x < base + 14:
        return False

    def by(k, d):
        return 0 <= k < len(body) and abs(body[k].y - L.y) < 15 and abs(body[k].x + d - L.x) < 1.6
    if by(i - 1, 0) or by(i + 1, 0) or by(i + 1, 11):
        return True
    # a last or only line: under the first line of its paragraph, or at the usual column and not centred
    return by(i - 1, -11) or (abs(L.x - base - 22) < 2.5 and (L.x1 < base + 200 or L.x1 > base + 290))


COUNSEL = re.compile(r'^.?(?:Briefs? |A brief |Together with|\\[|Justice .* joins? |[A-Z][^.]* (?:filed|joined) (?:a|an) )')


def star_owner(page_ops, s, text):
    """(opinion, its mark) for a note marked with a star, or None for the reporter's note on counsel"""
    if COUNSEL.match(text):
        return None
    for o in page_ops:
        for p in (o['paras'] if o else []):
            for c in p.ch:
                if c[2] and c[0] == s:
                    return o, c
    return None


def mark_set(o):
    s = set()
    for p in o['paras']:
        n = ''
        for c in p.ch:
            if c[2]:
                n += c[0]
            elif n:
                s.add(n)
                n = ''
        if n:
            s.add(n)
    return s


if __name__ == '__main__':
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_opinions_slip import spell_ligatures, join_break
    v, f, ops = parse(sys.argv[1], spell_ligatures, join_break)
    print(v, f)
    for o in ops:
        print('=====', o['k'], '|', o['label'], '| unplaced notes', o['unplaced'])
        for p in o['p']:
            print('>' if p[4] else '¶', p[0], p[1], p[2])
        for lab, ps in o['fn']:
            print('  [%s]' % lab, ' ¶ '.join(p[0] for p in ps))
