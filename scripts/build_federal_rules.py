#!/usr/bin/env python3
"""Federal local rules and jury instructions (#/code/local-rules, #/code/jury).

Two parts:
  1. A directory of every federal court of appeals and district court, with the address of its rules page and any pattern
     jury instructions it posts (data/federal-rules/courts.json, checked by hand; PLANS/federal-local-rules.md has the terms).
  2. The pilot court, the Eleventh Circuit: its circuit rules and internal operating procedures, and its pattern jury
     instructions, read from the court's own PDFs, with the date of every change (data/federal-rules/ca11.json).

    python scripts/build_federal_rules.py --fetch    # download the court's PDFs again, then build
    python scripts/build_federal_rules.py            # build from data/raw/fed-rules/
    python scripts/build_federal_rules.py --check    # also compare every word of the output with the PDFs
    python scripts/build_federal_rules.py --index-only   # only put courts.json's list and notes into index.js (no PDFs needed)

When the court publishes a revision: put the new addresses, dates and the instructions it lists in ca11.json, then --fetch.
Needs pdftotext (poppler). Output in docs/data/fed-rules/: index.js (FED_RULES), ca11-rules.js and ca11-<part>.js (FED_RULES_TEXT).
Chapters named in ca11.json under link_only are listed without their text: who drafted them, and so their reuse, isn't clear.
Tests: python -m unittest tests.test_federal_rules
"""
import collections, html, json, os, re, subprocess, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'data', 'federal-rules')
RAW = os.path.join(ROOT, 'data', 'raw', 'fed-rules')
DATA = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(DATA, 'fed-rules')
UA = 'Mozilla/5.0 (compatible; court-rules-reader/1.0)'

# ------------------------------------------------------------------ PDF lines
Line = collections.namedtuple('Line', 'x0 y0 x1 y1 t')


def pdf_pages(path):
    """The lines of each page, top to bottom: pieces that sit side by side ("First:" and its text) are one line."""
    xml = subprocess.run(['pdftotext', '-bbox-layout', path, '-'], capture_output=True, check=True).stdout.decode('utf-8')
    out = []
    for page in xml.split('<page ')[1:]:
        parts = []
        for m in re.finditer(r'<line xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</line>', page, re.S):
            words = ' '.join(html.unescape(w) for w in re.findall(r'<word[^>]*>(.*?)</word>', m[5]))
            parts.append(Line(*map(float, m.group(1, 2, 3, 4)), words))
        parts.sort(key=lambda l: l.y0 + l.y1)
        rows = []
        for l in parts:
            mid = (l.y0 + l.y1) / 2
            if rows and abs(mid - (rows[-1][0].y0 + rows[-1][0].y1) / 2) < 4:
                rows[-1].append(l)
            else:
                rows.append([l])
        lines = []
        for r in rows:
            r.sort()
            lines.append(Line(r[0].x0, min(l.y0 for l in r), max(l.x1 for l in r), max(l.y1 for l in r), ' '.join(l.t for l in r)))
        out.append(lines)
    return out


SMALL_CAPS = [('S PECIAL I NTERROGATORIES T O T HE J URY', 'SPECIAL INTERROGATORIES TO THE JURY'), ('S O S AY W E A LL', 'SO SAY WE ALL'), ('D ATE', 'DATE')]


def tidy(t):
    for a, b in SMALL_CAPS:
        t = t.replace(a, b)
    t = re.sub(r'(\d) (st|nd|rd|th|d)(?= Cir\b| Cong\b| ed\b)', r'\1\2', t)   # superscripts
    t = re.sub(r'[\uf0b7\u00b7]\s*', '• ', t)
    t = t.replace('\u00ad', '').replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', t).strip()


HEAD = re.compile(r'^([IVX]{1,5}\.|[A-Za-z]\.)\s+[A-Z“]')
# A line that opens a paragraph of its own when it follows the end of one.
MARK = re.compile(r'^\[?(\((?:\d{1,2}|[a-zA-Z]|[ivx]{1,4})\)|•|\d{1,2}\.\s|[A-Z]\.\s|[IVX]{1,5}\.\s|(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth):)')
END = re.compile(r'([.:;?!…]|[.:;?!,][”"’)\]]+|[\]_]|; and|; or|,? and\]?|,? or\]?)$')


def paragraphs(lines):
    """Joins printed lines into paragraphs, using each line's place on the page. Returns [(kind, text)], kind '' or 'l' (indented)."""
    out, cur = [], None
    left = min((l.x0 for l in lines), default=72)
    gaps = collections.Counter()
    for a, b in zip(lines, lines[1:]):
        if 8 < b.y0 - a.y0 < 60:
            gaps[round(b.y0 - a.y0)] += 1
    for i, l in enumerate(lines):
        text = tidy(l.t)
        if not text:
            continue
        new = cur is None
        if not new:
            p = cur['last']
            same_page = l.y0 > p.y0
            word = (l.x1 - l.x0) / max(1, len(l.t)) * (len(l.t.split(' ')[0]) + 1)
            right = max(cur['right'], 500)
            ended = END.search(tidy(p.t)) is not None and not re.search(r'\b(Cir|v|Fed|Nos?|Supp|App|Ct)\.$', p.t)
            fits = p.x1 + word < right - 6
            hanging = cur['mark'] and l.x0 > cur['x0'] + 4
            if text[0] == '•' or cur['text'][0] == '•' and l.x0 < cur['x0'] + 4 and l.y0 - p.y0 > 20 or tidy(p.t).isupper() and fits and MARK.match(text):
                new = True
            elif cur['n'] == 1 and fits and not ended and HEAD.match(cur['text']) and re.match(r'[A-Z“"\d]', text):
                new = True   # a heading on a line of its own
            elif ended and MARK.match(text) and (fits or abs(l.x0 - cur['x0']) < 6 or l.x0 - p.x0 > 6 or p.x0 - l.x0 > 30):
                new = True
            elif l.x0 - p.x0 > 10 and not hanging and (ended or fits):
                new = True
            elif ended and fits:
                new = True
            elif same_page and cur['pitch'] and l.y0 - p.y0 > cur['pitch'] * 1.45 and (ended or fits):
                new = True
            elif fits and l.x1 < right - 60 and p.x1 < right - 60 and re.match(r'[A-Z\[$_]', text) and not re.search(r'\b(the|of|a|an|to|for|or|and|in|by|with|v\.)$', p.t):
                new = True   # headings and form lines
        if new:
            cur = {'x0': l.x0, 'mark': bool(MARK.match(text)), 'right': l.x1, 'pitch': 0, 'text': text, 'last': l, 'n': 1}
            out.append(cur)
        else:
            if l.y0 > cur['last'].y0:
                cur['pitch'] = cur['pitch'] or l.y0 - cur['last'].y0
            cur['right'] = max(cur['right'], l.x1)
            cur['text'] += ('' if re.search(r'\w[-–]$', cur['text']) and re.match(r'[a-z0-9]', text) else ' ') + text
            cur['last'] = l
            cur['n'] += 1
    return [('l' if c['mark'] and c['x0'] > left + 20 else '', c['text']) for c in out]


def blocks(paras):
    """One string per paragraph: '# ' opens a heading and '> ' an indented item."""
    out = []
    for kind, t in paras:
        if HEAD.match(t) and len(t) < 130 and not re.search(r'[.;]$', t) or t.isupper() and 8 < len(t) < 90 and not re.search(r'\d|_|SO SAY WE ALL', t):
            out.append('# ' + t)
        else:
            out.append(('> ' if kind == 'l' else '') + t)
    return out


# ------------------------------------------------------------------ jury instructions
ID = r'(?:\d+\.\d+(?:\.\d+)?|[PBSOT]\d+(?:\.\d+)?[A-Z]?|App[A-C])'


def contents(pages):
    """The table of contents: [(section, id, title)]."""
    out, sec = [], ''
    for p in pages[1:20]:
        if p and re.fullmatch(r'1\.1|P1', p[0].t.strip()):
            break
        for l in p:
            t = tidy(l.t)
            if t == 'TABLE OF CONTENTS' or t.isdigit() and not (out and out[-1][2].endswith('§')):
                continue
            m = re.match(r'(' + ID + r')\s+(\S.*)', t)
            if m and (m[1][0] in 'PBSOT' or not (out and re.search(r'(U\.S\.C\.|§§?|Rule|C\.F\.R\.|-)$', out[-1][2]))):
                out.append([sec, m[1], m[2]])
            elif t.isupper() and re.search(r'INSTRUCTIONS?|FALSE CLAIMS|TRIAL', t):
                sec = t
            elif out:
                out[-1][2] += ('' if out[-1][2].endswith('-') and re.match(r'[a-z0-9]', t) else ' ') + t
            else:
                sec += ' ' + t
    return [tuple(x) for x in out]


def title(t):
    t = re.sub(r'-Adopted-\d{4}-\d\d-\d\d$', '', t)
    t = re.sub(r'\s+[-–—]+\s+', ' – ', tidy(t))
    return re.sub(r'(?<![\s,–])(?<!\bin)(?<!\bor)(?<!\band)(?<!\bUnder) (\d+ U\.S\.C\.)', r', \1', t).replace('Under, ', 'Under ')


SECTIONS = {   # headings of the table of contents that sentence case alone would spoil
    'CIVIL RACKETEER INFLUENCED AND CORRUPT ORGANIZATION (RICO) INSTRUCTIONS': 'Civil RICO',
    'JONES ACT - NEGLIGENCE AND UNSEAWORTHINESS INSTRUCTIONS': 'Jones Act: negligence and unseaworthiness',
    'FALSE CLAIMS ACT (31 U.S.C. § 3729, ET SEQ.) INSTRUCTIONS': 'False Claims Act (31 U.S.C. § 3729 et seq.)',
    'SECURITIES ACT INSTRUCTIONS': 'Securities Act',
}


def section(t):
    return SECTIONS.get(t) or (t.capitalize() if re.match('PRELIM|TRIAL|BASIC|SPECIAL|OFFENSE', t) else re.sub(r' instructions$', '', t.capitalize()))


def starts(pages, toc):
    """The page each instruction begins on (0-based): its number opens a page, in the order of the table of contents."""
    misprint = {'O49': r'49$', 'O53.1': r'O53$'}   # how the court's file heads these two
    out, i = {}, 1
    while i < len(pages) and not (pages[i] and re.fullmatch(r'1\.1|P1', pages[i][0].t.strip())):
        i += 1
    for sec, k, name in toc:
        bare = re.escape(k.lstrip('PBSOT') if k[0] in 'PBSOT' else k)
        rx = re.compile(r'^(?:' + re.escape(k) + r'|(?:Offense|Basic|Special|Trial) Instruction ' + bare + (r'|Appendix ' + k[-1] if k.startswith('App') else '') + r')(?![\w.]*\d)[:.]?(\s|$)', re.I)
        for j in range(i, len(pages)):
            top = words(' '.join(tidy(l.t) for l in pages[j][:2]))
            if any(rx.match(tidy(l.t)) for l in pages[j][:3]) or k in misprint and pages[j] and re.match(misprint[k], pages[j][0].t.strip()) or top[:7] == words(name)[:7]:   # 5.14 and 5.15 carry no number
                out[k] = j
                i = j + (0 if k.startswith('App') else 1)
                break
    return out


def words(s):
    return re.findall(r'[a-z0-9§]+', s.lower())


def strip_title(lines, k, name):
    """Drops the instruction's own number and title from its first page: the lines set in the bold title face (its lines are
    19.35 points high against 18.8 for the text, 22.17 in the appendices)."""
    i = 0
    while i < len(lines) and (abs(lines[i].y1 - lines[i].y0 - 19.35) < 0.1 or lines[i].y1 - lines[i].y0 > 22):
        i += 1
    have = set(words(f'{k} {name} civil rights 42 u s c § 1983 claims'))   # three titles are set in another size
    while i < 5 and i < len(lines) and set(words(tidy(lines[i].t))) <= have:
        i += 1
    return lines[i:], ' / '.join(tidy(l.t) for l in lines[:i])


def instruction(pages, a, b, k, name):
    lines, dropped = [], ''
    for j in range(a, b):
        p = list(pages[j])
        if p and re.fullmatch(r'\d{1,3}', p[-1].t.strip()) and p[-1].y0 > 680:
            p.pop()
        if len(p) > 1 and p[0].t.strip() == '5.13' and k != '5.13':
            p.pop(0)   # the court's file repeats this number at the top of every page after chapter 5
        if j == a:
            p, dropped = strip_title(p, k, name)
        lines += p
    cut = next((i for i, l in enumerate(lines) if re.match(r'ANNOTATIONS?( AND COMMENTS?)?$', tidy(l.t))), None)
    body, notes = (lines, []) if cut is None else (lines[:cut], lines[cut + 1:])
    return blocks(paragraphs(body)), blocks(paragraphs(notes)), dropped


# ------------------------------------------------------------------ circuit rules
def rule_contents(pages):
    """The rules file's own table of contents: {'40-2': 'Time', ...} for the circuit rules and {'40': 'PANEL REHEARING; ...'} for FRAP."""
    circuit, frap, cur = {}, {}, None
    for l in (l for p in pages[5:25] for l in p):
        t = tidy(l.t)
        if re.search(r'^Page$|^Rev\.?:|^[ivxl\d]+$', t):
            continue
        m = re.match(r'(11th Cir\. R\. |FRAP )(\d+(?:\.\d+)?(?:-\d+)?)\.? (\S.*)', t)
        if m:
            cur = (circuit if '-' in m[2] else frap, m[2])
            t = m[3]
        elif cur is None or l.x0 < 80 or not re.search('[A-Za-z]', t):
            cur = None
            continue
        done = re.search(r'^(.*?) (\d{2,3})$', t)
        cur[0][cur[1]] = (cur[0].get(cur[1], '') + ' ' + (done[1] if done else t)).strip()
        if done:
            cur = None
    # the rule itself is headed "Certificates of Compliance", which is what it is about
    circuit['32-5'] = circuit['32-5'].replace('Certificates of Service', 'Certificates of Compliance')
    return circuit, frap


def rule_texts(pages):
    """{rule number: {title, rev, blocks}}: the circuit rules and internal operating procedures printed under each federal
    appellate rule. The federal rule's own text is left out; the site has it at #/code/28a."""
    groups, cur, contents = collections.OrderedDict(), None, rule_contents(pages)[0]
    for i, p in enumerate(pages):
        if i < 25 or not p:
            continue
        foot = next((l for l in reversed(p[-3:]) if re.match(r'Rev\.?:', l.t)), None)
        m = foot and re.match(r'Rev\.?:\s*(\d+)/(\d+)\s+(\d+)\s+(.*)', tidy(foot.t))
        if not m:
            continue
        g = re.match(r'FRAP (\d+(?:\.\d+)?)$', m[4])
        if not g:
            continue
        k = g[1]
        cur = groups.setdefault(k, {'lines': [], 'pages': []})
        cur['pages'].append((i, '20%02d-%02d' % (int(m[2]), int(m[1]))))
        cur['lines'] += [(i, l) for l in p if l is not foot and l.y0 < foot.y0]
    out = collections.OrderedDict()
    for k, g in groups.items():
        head = ' '.join(tidy(l.t) for _, l in g['lines'][:3])
        a = next((n for n, (_, l) in enumerate(g['lines']) if re.match(r'(11th Cir\. R\. \d|I\.?O\.?P\.? ?[-–])', tidy(l.t))), None)
        if a is None:
            continue
        keep = [(i, l) for i, l in g['lines'][a:] if not re.fullmatch(r'[* ]+', l.t)]
        used = {i for i, _ in keep}
        for n, (i, l) in enumerate(keep):   # bullets that the file's symbol font prints as "C"
            if re.match(r'C [A-Z][a-z]', l.t) and l.x0 > 85:
                keep[n] = (i, l._replace(t='• ' + l.t[2:]))
        out[k] = {'head': head, 'rev': max(r for i, r in g['pages'] if i in used), 'page': keep[0][0] + 1, 'x': rule_blocks([l for _, l in keep], contents)}
    return out


RULE_HEAD = re.compile(r'^11th Cir\. R\. (\d+(?:\.\d+)?-\d+)\s+(.*)')
IOP_HEAD = re.compile(r'^I\.?O\.?P\.? ?[-–]\s*')


def rule_blocks(lines, names):
    """The paragraphs of a rule group, each circuit rule opening with its heading. `names` is the table of contents."""
    out, runs = [], [[]]
    for l in lines:   # a heading always starts afresh, however the line before it ended
        m = RULE_HEAD.match(tidy(l.t))
        if m and m[1] in names and words(m[2])[:2] == words(names[m[1]])[:len(words(m[2])[:2])] or IOP_HEAD.match(tidy(l.t)):
            runs.append([])
        runs[-1].append(l)
    for run in runs:
        for kind, t in paragraphs(run):
            m = RULE_HEAD.match(t)
            if m and m[1] in names:
                n, pat = m[1], r'\W+'.join(map(re.escape, re.findall(r'\w+', names[m[1]])))
                s = re.match(r'(\W*' + pat + r'\W*?)(?:\.(?=\s|$)|$)\s*(.*)', m[2], re.I)
                if not s:
                    raise SystemExit(f'11th Cir. R. {n}: its heading is not the one in the table of contents: {m[2][:90]}')
                out.append(f'# 11th Cir. R. {n} {s[1].strip()}')
                if s[2]:
                    out.append(s[2])
            elif IOP_HEAD.match(t):
                out.append('# Internal operating procedures')
                if IOP_HEAD.sub('', t):
                    out.append(IOP_HEAD.sub('', t))
            else:
                out.append(('> ' if kind == 'l' else '') + t)
    return out


# ------------------------------------------------------------------ Tenth Circuit rules (ca10.json)
# The court's file prints each federal rule (a serif face, lines 18.9-22.1 points high) and then "10th Cir. R. n" (22.9)
# with the circuit's own parts n.1, n.2 ... in a smaller sans-serif face (16.4-17.2). Only the circuit's text is kept.
CA10_FRAP = re.compile(r'^Fed\. R\. App\. P\. (?:Rule )?(\d+(?:\.\d+)?)\.\s*(.*?)\s*(?:\.{3,}\s*\d+)?$')
CA10_GROUP = re.compile(r'^10th Cir\. R\. (\d+(?:\.\d+)?)(?:\s+[-–]\s+(.*?))?\s*(?:\.{3,}\s*\d+)?$')
CA10_PART = re.compile(r'^(\d+\.\d+)\s+(.*?)\s*(?:\.{3,}\s*(\d+))?$')


def ca10_contents(pages):
    """The file's table of contents: ({FRAP number: title}, {FRAP number: [(part, title), ...]}, {FRAP number: note})."""
    frap, parts, notes, cur, last = {}, {}, {}, None, None
    for p in pages[1:10]:
        for l in p:
            t = tidy(l.t)
            if re.fullmatch(r'[ivx]+', t) or t.startswith('TITLE ') or re.sub(r'\s*\.{3,}\s*\d*$', '', t).isupper():
                last = None   # the titles of the federal rules' parts, which run to two lines
                continue
            if t.startswith(('APPENDIX', 'LOCAL APPENDIX', 'ADDENDUM')):
                return frap, parts, notes
            m, g, q = CA10_FRAP.match(t), CA10_GROUP.match(t), CA10_PART.match(t)
            if m:
                cur, last = m[1], ('frap', m[1])
                frap[cur] = re.sub(r'\s*\.{3,}\s*\d*$|(?<=[a-z]) \d{1,3}$', '', m[2]).rstrip('.')
            elif g:
                parts.setdefault(g[1], [])
                if g[2]:
                    notes[g[1]] = g[2]
                last = None
            elif q and cur and q[1].split('.')[0] == cur.split('.')[0]:
                parts.setdefault(cur, []).append([q[1], q[2].rstrip('. ').strip()])
                last = ('part', cur)
            elif last:   # a title that runs on to the next line
                more = re.sub(r'\s*\.{3,}\s*\d*$', '', t).strip()
                if last[0] == 'frap':
                    frap[last[1]] = (frap[last[1]] + ' ' + more).strip()
                else:
                    parts[last[1]][-1][1] = (parts[last[1]][-1][1] + ' ' + more).rstrip('. ').strip()
                last = None if t.rstrip()[-1:].isdigit() else last
    return frap, parts, notes


def ca10_texts(pages, parts):
    """{FRAP number: {'page', 'x'}}: the circuit's text printed after each federal rule, as paragraphs."""
    groups, cur, frap, started = collections.OrderedDict(), None, None, False
    for i, p in enumerate(pages):
        if i < 10 or not p:
            continue
        if p[0].t.strip() == 'APPENDIX':
            break
        for l in p:
            t = tidy(l.t)
            if l.y0 > 700 and re.fullmatch(r'\d{1,3}', t):
                continue
            m, g = CA10_FRAP.match(t), CA10_GROUP.match(t)
            if m and l.y1 - l.y0 > 21:
                frap, cur = m[1], None
            elif g and l.y1 - l.y0 > 21:
                cur = groups.setdefault(g[1], {'page': i + 1, 'lines': [], 'frap': frap})
            elif cur is not None and l.y1 - l.y0 < 18:
                cur['lines'].append(l)
    out = collections.OrderedDict()
    for k, g in groups.items():
        if g['frap'] != k:
            raise SystemExit(f'10th Cir. R. {k} is printed under Fed. R. App. P. {g["frap"]}')
        out[k] = {'page': g['page'], 'x': ca10_blocks(g['lines'], parts.get(k, []))}
    return out


def ca10_blocks(lines, names):
    """The paragraphs of one rule, each part opening with its heading ('# 10th Cir. R. 3.3 Fees')."""
    names = dict(names)
    runs, out = [[]], []
    for l in lines:
        m = CA10_PART.match(tidy(l.t))
        if m and m[1] in names and words(m[2])[:2] == words(names[m[1]])[:len(words(m[2])[:2])]:
            runs.append([])
        if tidy(l.t) in ('and', 'or'):   # printed on a line of its own between two items: it closes the first
            runs[-1][-1] = runs[-1][-1]._replace(t=runs[-1][-1].t + ' ' + l.t.strip())
            runs.append([])
            continue
        runs[-1].append(l)
    for run in runs:
        for kind, t in paragraphs(run):
            t = re.sub(r'— (?=[a-z])', '—', t)   # a dash at the end of a line
            m = CA10_PART.match(t)
            if t.startswith('§') and out:   # a citation broken over two lines
                out[-1] += ' ' + t
                continue
            if m and m[1] in names:
                n, pat = m[1], r'\W+'.join(map(re.escape, re.findall(r'\w+', names[m[1]])))
                s = re.match(r'(\W*' + pat + r'\W*?)(?:\.(?=\s|$)|$)\s*(.*)', m[2], re.I)
                if not s:
                    raise SystemExit(f'10th Cir. R. {n}: its heading is not the one in the table of contents: {m[2][:90]}')
                out.append(f'# 10th Cir. R. {n} {s[1].strip()}')
                if s[2]:
                    out.append(s[2])
            else:
                out.append(('> ' if kind == 'l' or MARK.match(t) else '') + t)
    return out


def ca10_parts(R):
    """{part number: its words}, leaving out what is not a change of substance: punctuation, the year and the way a rule is cited."""
    out = {}
    for k, r in R.items():
        cur = k
        for b in r['x']:
            m = re.match(r'# 10th Cir\. R\. (\S+)', b)
            cur = m[1] if m else cur
            out.setdefault(cur, []).extend(words(re.sub(r'(?:10th Cir\.|Tenth Circuit) (?=R\.|Rule|Form)|\bR(?:ules?|\.)(?= \d)|January 1, 20\d\d', '', b)))
    return out


def ca10_changes(old, new):
    """{FRAP number: '25.3, 25.4'}: the parts whose words differ from the year before's rules, with the new and the removed ones."""
    a, b, out = ca10_parts(old), ca10_parts(new), {}
    for n in sorted(set(a) | set(b), key=lambda n: [int(x) for x in n.split('.')]):
        if a.get(n) != b.get(n):
            k = n if n in new or n in old else n.split('.')[0]
            out.setdefault(k, []).append(n + (' (new)' if n not in a else ' (removed)' if n not in b else ''))
    return {k: ', '.join(v) for k, v in out.items()}


def ca10_memo(memo_pages):
    """The rules the clerk's memo lists as changing, by group: {'6', '25', '30', ...}."""
    found = set()
    for p in memo_pages:
        for l in p:
            m = re.match(r'10th Cir\. R\. (\d+)(?:\.\d+)?', tidy(l.t))
            if m:
                found.add(m[1])
    return found


def build_ca10(L, argv):
    T = json.load(open(os.path.join(SRC, 'ca10.json'), encoding='utf-8'))
    if '--fetch' in argv:
        os.makedirs(RAW, exist_ok=True)
        for k, url in (('rules', T['sources']['rules']), ('memo', T['sources']['memo']), ('previous', T['previous']['rules'])):
            dest = os.path.join(RAW, f'ca10-{k}.pdf')
            subprocess.run(['curl', '-sSfL', '-A', UA, '-m', '180', '-o', dest + '.part', url], check=True)
            if open(dest + '.part', 'rb').read(5) != b'%PDF-':
                raise SystemExit(f'ca10 {k}: the court sent something other than a PDF')
            os.replace(dest + '.part', dest)
            time.sleep(10)   # robots.txt asks for 10 seconds between requests
    pages = pdf_pages(os.path.join(RAW, 'ca10-rules.pdf'))
    frap, parts, notes = ca10_contents(pages)
    R = ca10_texts(pages, parts)
    want = {k for k in parts if k not in notes}
    if set(R) - set(parts) or want - set(R):
        raise SystemExit(f'ca10: rules in the text but not the contents {sorted(set(R) - set(parts))}, in the contents but not the text {sorted(want - set(R))}')
    found = {m[1] for r in R.values() for b in r['x'] for m in [re.match(r'# 10th Cir\. R\. (\S+)', b)] if m}
    listed = {n for k in R for n, _ in parts[k]}
    if found != listed:
        raise SystemExit(f'ca10: parts in the contents but not the text {sorted(listed - found)}, in the text but not the contents {sorted(found - listed)}')
    before = pdf_pages(os.path.join(RAW, 'ca10-previous.pdf'))
    changed = ca10_changes(ca10_texts(before, ca10_contents(before)[1]), R)
    missed = ca10_memo(pdf_pages(os.path.join(RAW, 'ca10-memo.pdf'))) - {k.split('.')[0] for k in changed}
    if missed:
        raise SystemExit(f'ca10: the memo lists changes to {sorted(missed)} but their text is the same as the year before')
    own = {n: k for k in R for n, _ in parts[k]}
    rows = []
    for k, r in R.items():
        rows.append([k, frap[k], changed.get(k, ''), r['page'], len(parts[k])])
    for k, r in R.items():
        text = '\n'.join(b for b in r['x'] if not b.startswith('# '))
        r['l'] = L.links(text)
        for m in re.finditer(r'\b10th Cir\. R\. (\d+(?:\.\d+)?)', text):
            g = own.get(m[1]) or (m[1] if m[1] in R else None)
            if g:
                r['l'][m[0]] = f'#/code/local-rules/ca10/{g}'
        for m in re.finditer(r'(?<!Federal )(?<!Appellate )\bRules? (\d+\.\d+)(?![\d.]*\d)', text):
            if m[1] in own:
                r['l'][m[0]] = f'#/code/local-rules/ca10/{own[m[1]]}'
        del r['page']
    if '--check' in argv:
        ca10_check(pages, R)
    write('ca10-rules', 'FED_RULES_TEXT', dict(R), 'ca10-rules')
    print('ca10:', len(R), 'rules,', sum(r[4] for r in rows), 'parts,', 'changed:', changed)
    return {'effective': T['rules_effective'], 'frap_effective': T['frap_effective'], 'url': T['sources']['rules'],
            'home': T['sources']['rules_home'], 'memo': T['sources']['memo'], 'previous': T['previous'],
            'transferred': notes, 'rows': rows}


def ca10_check(pages, R):
    """Every word of the circuit's text in the file is in the output, in number."""
    want = collections.Counter()
    for i, p in enumerate(pages[10:], 10):
        if p and p[0].t.strip() == 'APPENDIX':
            break
        want.update(words(' '.join(tidy(l.t) for l in p if l.y1 - l.y0 < 18 and not (l.y0 > 700 and l.t.strip().isdigit()))))
    got = collections.Counter(words(' '.join(b for r in R.values() for b in r['x'])))
    lost = {w: n - got[w] for w, n in want.items() if n > got[w] and not w.isdigit()}
    extra = {w: n - want[w] for w, n in got.items() if n > want[w] and not w.isdigit()}
    print('  check ca10: words lost', sum(lost.values()), dict(list(lost.items())[:15]), '| words added', sum(extra.values()), dict(list(extra.items())[:15]))

# ------------------------------------------------------------------ Sixth Circuit rules (ca6.json)
# Laid out like the Eleventh Circuit's file: under each federal rule ("FRAP 5 ...") come "6 Cir. R. 5 <title>" and
# "6 Cir. I.O.P. 5 <title>", each heading on the left margin in bold (lines 16.6 points high against 16.2 for the text),
# then the supplemental (100s) and administrative (200s) rules, then a guide to electronic filing, which is not read.
CA6_HEAD = re.compile(r'^(FRAP|6 Cir\. R\.|6 Cir\. I\.O\.P\.)\s+(\d+(?:\.\d+)?)\b\s*(?:-\s+)?(.*)$')
CA6_SETS = {'100': 'Supplemental Procedural Rules', '200': 'Administrative Rules'}
DOTS = re.compile(r'\s*\.{2,}.*$|(?<=[a-z\]])\s?\d{1,3}$')


def ca6_contents(pages):
    """The table of contents: ({group: title}, {('R' or 'I.O.P.', number): title})."""
    frap, entries, last = {}, {}, None
    for p in pages[1:6]:
        for l in p:
            t = tidy(l.t)
            if re.fullmatch(r'[ivx]+|TABLE OF CONTENTS', t):
                continue
            if t.startswith('SIXTH CIRCUIT GUIDE'):
                return frap, entries
            m = CA6_HEAD.match(t)
            if m:
                title_ = DOTS.sub('', m[3]).strip()
                if m[1] == 'FRAP' or m[2] in CA6_SETS:
                    last = ('frap', m[2])
                    frap[m[2]] = title_
                else:
                    last = ('R.' if m[1].endswith('R.') else 'I.O.P.', m[2])
                    entries[last] = title_
            elif last and not re.fullmatch(r'[.\s\d]*', t):   # a title that runs on
                more = DOTS.sub('', t).strip()
                if last[0] == 'frap':
                    frap[last[1]] = (frap[last[1]] + ' ' + more).strip()
                else:
                    entries[last] = (entries[last] + ' ' + more).strip()
            if t.rstrip()[-1:].isdigit():
                last = None
    return frap, entries


def ca6_texts(pages, toc):
    """{group: {'page', 'x', 'n'}}: the circuit's rules and procedures under each federal rule, in the file's order."""
    groups, cur, group = collections.OrderedDict(), None, None
    for i, p in enumerate(pages):
        if i < 6 or not p:
            continue
        if any(tidy(l.t).startswith('SIXTH CIRCUIT GUIDE') for l in p[:3]):
            break
        lines = [l for l in p if not (l.y0 > 680 and re.fullmatch(r'\d{1,3}', l.t.strip()))]
        j = 0
        while j < len(lines):
            l, t = lines[j], tidy(lines[j].t)
            m = CA6_HEAD.match(t) if l.x0 < 80 and l.y1 - l.y0 > 16.4 else None
            if m and (m[1] == 'FRAP' or m[2] in CA6_SETS):
                group, cur = m[2], None
            elif m:
                kind = 'R.' if m[1].endswith('R.') else 'I.O.P.'
                want = toc.get((kind, m[2]))
                head = m[3]
                while want and len(words(head)) < len(words(want)) and j + 1 < len(lines) and words(head) == words(want)[:len(words(head))]:
                    j += 1
                    head += ' ' + tidy(lines[j].t)   # a heading that runs on to the next line
                g = groups.setdefault(group, {'page': i + 1, 'entries': []})
                cur = {'kind': kind, 'n': m[2], 'title': (want if want and words(head) == words(want) else head).strip(), 'lines': [], 'listed': bool(want)}
                g['entries'].append(cur)
            elif t.startswith('TITLE ') and t.isupper() or re.fullmatch(r'TITLE [IVX]+\.\s+.*', t):
                cur = None
            elif re.match(r'6 Cir I\.O\.P\. \d+ \[Reserved\]|\d So in original\.$', t):
                pass   # a heading printed without its period, and a footnote to the federal rules' text
            elif cur is not None:
                cur['lines'].append(l._replace(t=re.sub(r'^[\uf0a7\uf0b7]\s*', '• ', l.t)))   # bullets of the symbol font
            j += 1
    return groups


def ca6_blocks(entries):
    out = []
    for e in entries:
        if re.fullmatch(r'\[Reserved\]', e['title']) and not e['lines']:
            continue
        out.append(f'# 6 Cir. {e["kind"]} {e["n"]} {e["title"]}')
        for kind, t in paragraphs(e['lines']):
            t = re.sub(r'— (?=[a-z])', '—', t)   # a dash at the end of a line
            if t.startswith('§') and out and not out[-1].startswith('# '):
                out[-1] += ' ' + t   # a citation broken over two lines
                continue
            item = t[0].islower() and out and re.search(r'(:|;|; and)$', out[-1])   # a list the file sets with no marks
            m = re.match(r'(\([a-z]\) [A-Z][\w ]+) (\(1\) [A-Z].*)|(ABC Law Firm) (1234 .*)', t)   # a heading, or a line of the sample signature, run into the next line
            if m:
                out.append(('> ' if m[1] else '') + (m[1] or m[3]))
                t = m[2] or m[4]
            out.append(('> ' if kind == 'l' or item or MARK.match(t) else '') + t)
    return out


def build_ca6(L, argv):
    T = json.load(open(os.path.join(SRC, 'ca6.json'), encoding='utf-8'))
    path = os.path.join(RAW, 'ca6-rules.pdf')
    if '--fetch' in argv:
        os.makedirs(RAW, exist_ok=True)
        subprocess.run(['curl', '-sSfL', '-A', UA, '-m', '180', '-o', path + '.part', T['sources']['rules']], check=True)
        if open(path + '.part', 'rb').read(5) != b'%PDF-':
            raise SystemExit('ca6: the court sent something other than a PDF')
        os.replace(path + '.part', path)
    pages = pdf_pages(path)
    frap, toc = ca6_contents(pages)
    G = ca6_texts(pages, toc)
    found = {(e['kind'], e['n']) for g in G.values() for e in g['entries']}
    missing = sorted(k for k, v in toc.items() if k not in found)
    if missing:
        raise SystemExit(f'ca6: in the contents but not the text: {missing}')
    extra = sorted((e['kind'], e['n'], e['title']) for g in G.values() for e in g['entries'] if not e['listed'])
    if extra:
        print('  ca6: in the text but missing from the court\'s contents:', extra)
    R, rows, empty = collections.OrderedDict(), [], []
    for k, g in G.items():
        x = ca6_blocks(g['entries'])
        heads = sum(b.startswith('# ') for b in x)
        if not heads:
            empty.append(k)   # every rule and procedure under it is reserved
            continue
        R[k] = {'x': x}
        n = collections.Counter(e['kind'] for e in g['entries'] if f'# 6 Cir. {e["kind"]} {e["n"]} {e["title"]}' in x)
        what = ', '.join(f'{v} {w}{"" if v == 1 else "s"}' for w, v in (('rule', n['R.']), ('procedure', n['I.O.P.'])) if v)
        rows.append([k, frap.get(k) or CA6_SETS[k], what, g['page'], heads])
    own = {(e['kind'], e['n']): k for k, g in G.items() if k in R for e in g['entries'] if f'# 6 Cir. {e["kind"]} {e["n"]} {e["title"]}' in R[k]['x']}   # not the reserved ones
    for k, r in R.items():
        text = '\n'.join(b for b in r['x'] if not b.startswith('# '))
        r['l'] = L.links(text)
        for m in re.finditer(r'\b6 Cir\. (R\.|I\.O\.P\.) ?(\d+(?:\.\d+)?)', text):
            g = own.get((m[1], m[2]))
            if g:
                r['l'][m[0]] = f'#/code/local-rules/ca6/{g}'
    A, P = T['amended'], T['proposed']
    for k, phrase in A['new_text'].items():   # the file must hold the text the court's last notice adopted
        if k not in R or ' '.join(words(phrase)) not in ' '.join(words(' '.join(R[k]['x']))):
            raise SystemExit(f'ca6: rule {k} lacks the text adopted on {A["date"]}: "{phrase}"')
    if '--check' in argv:
        ca6_check(pages, G, R)
    write('ca6-rules', 'FED_RULES_TEXT', dict(R), 'ca6-rules')
    print('ca6:', len(R), 'groups with text,', sum(r[4] for r in rows), 'rules and procedures; all reserved:', empty)
    return {'effective': T['rules_amended'], 'iop': T['iop_amended'], 'url': T['sources']['rules'], 'home': T['sources']['rules_home'],
            'sets': CA6_SETS, 'rows': rows,
            'amended': {k: A[k] for k in ('date', 'notice', 'rules', 'groups')},
            'proposed': {k: P[k] for k in ('date', 'comments_due', 'notice', 'rules', 'groups')}}


def ca6_check(pages, G, R):
    """Every word printed under a circuit rule or procedure heading is in the output, in number."""
    want = collections.Counter()
    for g in G.values():
        for e in g['entries']:
            want.update(words(' '.join(tidy(l.t) for l in e['lines'])))
    got = collections.Counter(words(' '.join(b for r in R.values() for b in r['x'] if not b.startswith('# '))))
    lost = {w: n - got[w] for w, n in want.items() if n > got[w] and not w.isdigit()}
    extra = {w: n - want[w] for w, n in got.items() if n > want[w] and not w.isdigit()}
    print('  check ca6: words lost', sum(lost.values()), dict(list(lost.items())[:15]), '| words added', sum(extra.values()), dict(list(extra.items())[:15]))


# ------------------------------------------------------------------ links to the site's own pages
def js(path, key):
    s = open(os.path.join(DATA, path), encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s[s.index(key) + len(key):])[0]


STOP = set('united states of the and for inc co corp v city county state in re ex rel department dept board et al ltd llc no'.split())


def party(s):
    return {w for w in re.findall(r'[a-z]{3,}', s.lower().replace('’', "'")) if w not in STOP}


class Linker:
    def __init__(self):
        self.us, self.name = {}, collections.defaultdict(set)
        for r in js('caseindex.js', 'window.CASE_INDEX=')['n']:
            if r[2]:
                self.us.setdefault(r[2], []).append((r[0], r[1]))
            self.name[(self.key(r[1]), r[3])].add(r[0])
        self.fed, self.ix, self.n = {}, {}, collections.Counter()
        for rep, f in (('F.2d', 'f2d'), ('F.3d', 'f3d'), ('F.4th', 'f4th'), ("F. App'x", 'fappx')):
            self.fed[rep] = js(f'circuit-cites/{f}.js', f'window.CIRCUIT_CITES["{f}"]=')

    @staticmethod
    def key(n):
        return re.sub(r'[^a-z]+', ' ', n.lower().replace('u.s.', 'united states')).strip()

    def by_name(self, text, at, year):
        """A recent decision cited before the site had its U.S. page: the full case name and the year must both match."""
        v = re.search(r'([A-Z][\w.’\'& -]* v\. [\w.’\'&, -]+), $', text[max(0, at - 120):at])
        w = v[1].split() if v and year else []
        for i in range(len(w)):   # drop the words before the name: "See also Kingsley v. Hendrickson"
            ids = self.name.get((self.key(' '.join(w[i:])), int(year)), set())
            if ids:
                return '#/case/' + next(iter(ids)) if len(ids) == 1 else None
        return None

    def circuit(self, vol, rep, page, before):
        R = self.fed[rep]
        for p, fi, ei in R['v'].get(vol, []):
            if p != int(page):
                continue
            fy = R['f'][fi]
            if fy not in self.ix:
                self.ix[fy] = js(f'circuit-index/{fy}.js', f'window.CIRCUIT_IX["{fy}"]=')
            e = self.ix[fy][ei]
            if party(before[-90:]) & party(e['n']):
                return f"#/circuit/{fy.split('-')[0]}/{(e.get('d') or fy.split('-')[1])[:4]}/{e['i']}"
        return None

    def links(self, text):
        """{citation as printed: address} for the decisions, Code sections and federal rules the site has."""
        out = {}

        def add(k, v, kind):
            self.n[kind + (' linked' if v else ' not here')] += 1
            if v:
                out[k] = v
        for m in re.finditer(r'\b(\d{1,3}) U\.S\. (\d{1,4})\b', text):
            hit = self.us.get(f'{m[1]} U.S. {m[2]}') or []
            near = [h for h in hit if party(text[max(0, m.start() - 110):m.start()]) & party(h[1])] or (hit if len(hit) == 1 and not re.search(r'v\. [^,]*, $', text[:m.start()]) else [])
            y = re.match(r'(?:, [\d–-]+(?: & n\.\d+| n\.\d+)?)? \((\d{4})\)', text[m.end():])
            add(m[0], '#/case/' + near[0][0] if len(near) == 1 else self.by_name(text, m.start(), y and y[1]), 'U.S.')
        for m in re.finditer(r'(\d{1,3} S\. Ct\. \d{1,4})(?:, [\d–-]+(?: n\.\d+)?)? \((\d{4})\)', text):
            add(m[1], self.by_name(text, m.start(), m[2]), 'S. Ct.')
        for m in re.finditer(r"\b(\d{1,4}) (F\. ?(?:2d|3d|4th)|F\. App['’]x) (\d{1,4})\b", text):
            rep = m[2].replace('’', "'").replace('F. 2', 'F.2').replace('F. 3', 'F.3').replace('F. 4', 'F.4')
            add(m[0], self.circuit(m[1], rep, m[3], text[max(0, m.start() - 110):m.start()]), 'circuit')
        for m in re.finditer(r'\b(\d{1,2}) U\.S\.C\. §§? ?(\d+[a-zA-Z]{0,2}(?:-\d+[a-z]?)?)(?![\w])', text):
            add(m[0], f'#/code/{m[1]}/{m[2]}', 'U.S.C.')
        sets = {'Civ. P.': ('28a', 'Civil'), 'Crim. P.': ('18a', 'Crim'), 'Evid.': ('28a', 'Evid'), 'App. P.': ('28a', 'App')}
        for m in re.finditer(r'(?:Fed\. ?R\. ?|Federal Rules? of )(Civ\. ?P\.|Crim\. ?P\.|Evid\.|App\. ?P\.) (?:Rule )?(\d+(?:\.\d+)?)', text):
            t, s = sets[re.sub(r'\. ?P', '. P', m[1])]
            add(m[0], f'#/code/{t}/{s}-{m[2]}', 'rules')
        for m in re.finditer(r'\bFRAP (\d+(?:\.\d+)?)', text):
            add(m[0], f'#/code/28a/App-{m[1]}', 'rules')
        for m in re.finditer(r'\b11th Cir\. R\. (\d+(?:\.\d+)?)-\d+(?:\.\d+)?', text):
            out[m[0]] = '#/code/local-rules/ca11/' + m[1]
        return out


# ------------------------------------------------------------------ build
def history(H, ids):
    """{id: [[date, 'r' revised or 'n' new], ...]}, newest first."""
    out = collections.defaultdict(list)
    for d, ch in H['changes']:
        for kind in ('rev', 'new'):
            for k in ch.get(kind, '').split():
                if k in ids:
                    out[k].insert(0, [d, kind[0]])
    return out


def write(name, var, obj, key=None):
    os.makedirs(OUT, exist_ok=True)
    body = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    head = f'window.{var}={body};' if key is None else f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]={body};'
    with open(os.path.join(OUT, name + '.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(head + '\n')
    print(f'  {name}.js {len(head.encode()) // 1024} KB')


def fetch(C):
    os.makedirs(RAW, exist_ok=True)
    for k in ('civil', 'criminal', 'rules'):
        p = os.path.join(RAW, f'ca11-{k}.pdf')
        subprocess.run(['curl', '-sSfL', '-A', UA, '-m', '180', '-o', p + '.part', C['sources'][k]], check=True)
        if open(p + '.part', 'rb').read(5) != b'%PDF-':
            raise SystemExit(f'{k}: the court sent something other than a PDF')
        os.replace(p + '.part', p)
        time.sleep(10)


def part_of(kind, k):
    """The file an instruction's text is in, so a page loads a small one."""
    if kind == 'civil':
        return 'civil'
    n = int(re.match(r'[A-Z](\d+)', k)[1])
    return 'criminal-o%d' % (n // 25) if k[0] == 'O' else 'criminal-general'


def read_index():
    s = open(os.path.join(OUT, 'index.js'), encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s[len('window.FED_RULES='):])[0]


def index_only(D):
    """Puts the list of courts and the jury notes from courts.json into the built index.js, keeping the pilot as it is."""
    X = read_index()
    X.update(checked=D['checked'], courts=D['courts'], jury=D['jury'])
    write('index', 'FED_RULES', X)


def main(argv):
    C = json.load(open(os.path.join(SRC, 'ca11.json'), encoding='utf-8'))
    D = json.load(open(os.path.join(SRC, 'courts.json'), encoding='utf-8'))
    if '--index-only' in argv:
        return index_only(D)
    court = argv[argv.index('--court') + 1] if '--court' in argv else None
    if court in ('ca10', 'ca6'):
        X = read_index()
        X[court] = (build_ca10 if court == 'ca10' else build_ca6)(Linker(), argv)
        X.update(checked=D['checked'], courts=D['courts'], jury=D['jury'])
        return write('index', 'FED_RULES', X)
    if '--fetch' in argv:
        fetch(C)
    L, pilot, texts = Linker(), {}, collections.defaultdict(dict)
    for kind in ('civil', 'criminal'):
        pages = pdf_pages(os.path.join(RAW, f'ca11-{kind}.pdf'))
        toc = contents(pages)
        at = starts(pages, toc)
        missing = [k for _, k, _ in toc if k not in at]
        if missing:
            raise SystemExit(f'{kind}: no page found for {missing}')
        H = C['history'][kind]
        hist = history(H, {k for _, k, _ in toc})
        closed = C['link_only'].get(kind, [])
        order, rows = [at[k] for _, k, _ in toc] + [len(pages)], []
        for n, (sec, k, name) in enumerate(toc):
            linked = any(k == c or k.startswith(c + '.') for c in closed)
            rows.append([section(sec), k, title(name), at[k] + 1, hist.get(k, []), 0 if linked else 1])
            if linked:
                continue
            x, notes, dropped = instruction(pages, order[n], max(order[n + 1], order[n] + 1), k, name)
            if '--titles' in argv:
                print(k, '|', dropped)
            texts[part_of(kind, k)][k] = {'x': x, 'a': notes, 'l': L.links('\n'.join(x + notes))}
            if '--check' in argv:
                check(pages, order[n], max(order[n + 1], order[n] + 1), k, x + notes, dropped)
        secs = []
        for sec, *r in rows:
            if not secs or secs[-1][0] != sec:
                secs.append([sec, []])
            secs[-1][1].append(r)
        pilot[kind] = {'edition': H['edition'], 'last': H['changes'][-1][0], 'n': len(rows), 'full': sum(r[5] for r in rows), 'url': C['sources'][kind], 'secs': secs}
        print(kind, len(rows), 'instructions,', pilot[kind]['full'], 'with text')
    pages = pdf_pages(os.path.join(RAW, 'ca11-rules.pdf'))
    R, (ours, frap), names = rule_texts(pages), rule_contents(pages), {}
    found = {m[1] for r in R.values() for b in r['x'] for m in [re.match(r'# 11th Cir\. R\. (\S+)', b)] if m}
    if found != set(ours):
        raise SystemExit(f'circuit rules in the table of contents but not the text: {sorted(set(ours) - found)}')
    for k, r in R.items():
        m = re.match(r'FRAP ' + re.escape(k) + r'\.\s+(.*?)(?: \([a-z0-9]\)| When| \(|$)', r['head'])
        names[k] = C['rule_names'].get(k) or (m[1] if m else r['head'])
        if words(names[k]) != words(frap[k]):
            raise SystemExit(f'FRAP {k}: "{names[k]}" is not the title in the table of contents, "{frap[k]}"')
    pilot['rules'] = {'effective': C['rules_effective'], 'url': C['sources']['rules'], 'home': C['sources']['rules_home'],
                      'rows': [[k, names[k], r['rev'], r['page'], sum(b.startswith('# 11th') for b in r['x'])] for k, r in R.items()]}
    write('ca11-rules', 'FED_RULES_TEXT', {k: {'x': r['x'], 'l': L.links('\n'.join(r['x']))} for k, r in R.items()}, 'rules')
    print('rules', len(R), 'groups,', sum(r[4] for r in pilot['rules']['rows']), 'circuit rules')
    for p, t in sorted(texts.items()):
        write('ca11-' + p, 'FED_RULES_TEXT', t, p)
    pilot['home'] = C['sources']['home']
    X = {'checked': C['checked'], 'courts': D['courts'], 'jury': D['jury'], 'ca11': pilot}
    for c in ('ca10', 'ca6'):   # built on their own: --court ca10, --court ca6
        if os.path.exists(os.path.join(OUT, 'index.js')) and c in read_index():
            X[c] = read_index()[c]
    write('index', 'FED_RULES', X)
    print('links:', dict(L.n))


def check(pages, a, b, k, out, dropped):
    """Every word of the PDF's pages is in the output, in number."""
    want = collections.Counter(words(' '.join(tidy(l.t) for j in range(a, b) for l in pages[j])))
    got = collections.Counter(words(' '.join(out) + ' ' + dropped + ' annotations and comments'))
    lost = {w: n - got[w] for w, n in want.items() if n > got[w] and not w.isdigit()}
    if sum(lost.values()) > 6:
        print('  check', k, dict(list(lost.items())[:12]))


if __name__ == '__main__':
    main(sys.argv[1:])
