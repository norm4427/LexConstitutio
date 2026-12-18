"""Oral argument analysis and transcript text for case pages and the #/arguments page, from the Court's official
transcripts cached by transcripts_fetch.py --layout (data/raw/transcripts-layout/<term>/<file>.txt; the plain cache
data/raw/transcripts/ if there is no layout copy), October Term 2004 on, when transcripts began naming the justice
speaking.

Publishing the text: the owner decided on Dec 18 2026 that the site may use the transcripts (PLANS/duet-oral-argument.md
has the reuse research and that decision). Each turn's words are written to a separate text file, credited to the Court
and its reporting firm, and every turn links to its page in the official PDF.

Parsing follows build_arguments.py (the vote models' argument features) and reuses its speaker pattern, cleaning and
side rules, so the two stay consistent.

Output:
  docs/data/argstats/<term>.js   window.ARGSTATS["<caseId>"] = [session, ...]; a session is
      {f: PDF URL, x: text key "<term>/<file stem>", dt: "2025-12-01", st: "10:05", en: "11:58", pg: pages,
       sp: [speaker labels; justices as "J:KAGAN" / "CJ:ROBERTS", advocates as "A:<full name>"],
       a: [[speaker index, side (0 petitioner, 1 respondent; from the header, or its order when the header names a
            party), "o" opening | "r" rebuttal, first page,
            last page, advocate words, justice turns]],
       j: {SURNAME: [words to petitioner, words to respondent, turns p, turns r, questions p, questions r,
                     interruptions p, interruptions r, hypotheticals (turns saying suppose / hypothetical / imagine)]},
       t: [[speaker index, segment index (-1 before the first argument), page, words, flags]]  (flags: 1 procedural
            line of the Chief Justice, 2 the turn cut off the speaker before it with a dash),
       cs: [["Name v. Name", mentions, first page], ...]  cases named at argument (up to 25),
       lg: "(Laughter.)" count}
  docs/data/argtext/<term>/<file stem>.js   window.ARGTEXT["<term>/<file stem>"] = [text of each turn, in the order
      of the session's t list]. Kept apart so the counts load fast; the files are large (about 100 KB an argument),
      so they may be served from the R2 mirror instead (app-argument.js TEXT_BASE).
  docs/data/argstats-index.js    window.ARGSTATS_INDEX = ["2004", ...]  (terms with a file)
  docs/data/argstats-terms.js    window.ARGSTATS_TERMS = {"<term>": {n: arguments, j: {SURNAME: [arguments spoken in,
      words, turns, questions, interruptions, chief (1 if Chief Justice), hypotheticals]},
      kw: {SURNAME: [words this justice used much more than the rest of the bench that Term]},
      adv: [[name, arguments], ...top 25]},
      "_adv": [[name, arguments, first term, last term], ...top 60 over all terms]}

Run from the repo root:  python scripts/build_argument_analysis.py [transcript_dir]
"""
import bisect, difflib, glob, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_arguments import SPK, PROC, clean, side_of   # noqa: E402

# the layout copy keeps each speaker's label with their words (transcripts_fetch.py --layout); the plain cache is the
# fallback, and is fine for counts on older transcripts but can separate labels from words on recent ones
RAW = 'data/raw/transcripts-layout' if os.path.isdir('data/raw/transcripts-layout') else 'data/raw/transcripts'
OUT_DIR = 'docs/data/argstats'
TEXT_DIR = 'docs/data/argtext'
MONTHS = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                          'September', 'October', 'November', 'December'])}
DATE = re.compile(r'(%s)\s+(\d{1,2}),\s+(\d{4})' % '|'.join(MONTHS))
CLOCK = re.compile(r'[\(\[](\d{1,2}):(\d{2})\s*([ap])\.?\s*m\.?\s*[\)\]]', re.I)
END = re.compile(r'[\(\[]Whereupon,?\s+at\s+(\d{1,2})[:.](\d{2})\s*([ap])\.?\s*m\.?', re.I)
HEAD = re.compile(r'(ORAL|REBUTTAL)\s+ARGUMENT\s+(?:OF:?\s+)?(?=[A-Z])([^\n]{3,160}?)(?=,?\s+(?:ON\s+BEHALF|FOR\s|AS\s+AMICUS|SUPPORTING|APPOINTED|IN\s+SUPPORT|COURT-APPOINTED)|,?\s*\n)')
MIN_WORDS = 50   # sessions with fewer justice words are listing pages or broken conversions
ESQ = re.compile(r',?\s*(ESQUIRE|ESQ\.?)\s*,?\s*$', re.I)


HYPO = re.compile(r'\b(suppose|supposing|hypothetical|hypothetically|imagine)\b', re.I)
CAP = r"(?:[A-Z][A-Za-z.'&-]*|of|the|de|du|von|van)"
CASE_REF = re.compile(r"\b([A-Z][A-Za-z.'&-]*(?: %s){0,4}) (?:v\.|vs\.|versus) ([A-Z][A-Za-z.'&-]*(?: %s){0,3})" % (CAP, CAP))
LEAD = {'But', 'And', 'In', 'Under', 'So', 'Then', 'The', 'If', 'Or', 'Like', 'Because', 'After', 'Before', 'Since',
        'That', 'This', 'Now', 'Well', 'Yes', 'No', 'Our', 'Your', 'See', 'Even', 'Take', 'As', 'When', 'Look', 'Also',
        'And', 'Just', 'Both', 'From', 'With', 'Which', 'What', 'Where', 'Whether', 'At', 'On', 'By', 'For', 'To', 'Is',
        'Was', 'Justice', 'Chief', 'Mr.', 'Ms.', 'Mrs.', 'General', 'Honor', 'Court', 'Case', 'Cases', 'Number', 'No.'}
SENT = re.compile(r"(?<!\bInc\.)(?<!\bCorp\.)(?<!\bLtd\.)(?<!\bBros\.)(?<!\bDept\.)(?<!\bCo\.)(?<=[a-z]{2}[.?!;:])\s+")
CONTR = re.compile(r"^[A-Z][a-z]*'(s|re|ve|ll|d|t|m)$")
TAIL = {'of', 'the', 'de', 'du', 'von', 'van'}
STOP = set("""a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing done down during each either else even ever every few for from further
get gets getting go goes going gone got had has have having he her here hers him his how i if in into is it its itself
just know let like make made many may me might more most much must my no nor not now of off on once one only or other
our out over own per perhaps please put quite rather really right said same say says see seem seems shall she should
so some something still such sure take than that the their them then there these they thing things think this those
though through thus to too two under until up upon us very want was way we well were what when where whether which
while who whom whose why will with within without would yes yet you your yours mr ms mrs general justice chief
counsel court honor case cases question questions answer okay yeah sort kind mean point going thank lot whatever
also either correct true actually understand trying word words argument minutes minute remaining rebuttal reserve
submitted hear laughter interrupt sorry finish""".split())


def case_refs(text):
    """Case names spoken at argument ("Smith v. Jones", "versus"), with leading sentence words dropped."""
    out = []
    for m in (x for sent in SENT.split(text) for x in CASE_REF.finditer(sent)):
        a = m.group(1).split()
        while a and (a[0] in LEAD or a[0].lower() in TAIL or CONTR.match(a[0])):
            a = a[1:]
        a = a[-4:]
        while a and a[0].lower() in TAIL:
            a = a[1:]
        b = []
        for w in m.group(2).split():
            if w == 'the' and b:
                break
            b.append(w)
            if re.search(r"[a-z]{2}[.,]$", w):             # a sentence or clause ends here ("Barnette. Under")
                break
        while b and (b[-1].lower() in TAIL or b[-1].rstrip('.,') in LEAD):
            b = b[:-1]
        b = [w.rstrip(".,'") or w for w in b]
        if a and b and len(a[-1]) > 1:
            out.append(f"{' '.join(a)} v. {' '.join(b)}")
    return out


def tokens(text):
    return [w for w in re.findall(r"[a-z][a-z'-]{3,}", text.lower()) if w not in STOP and "'" not in w and not w.endswith('-')]


FURNITURE = re.compile(r'(?m)Official\s*[-\u00ad\u2010-\u2014]+\s*Subject\s+to\s+Final\s+Review|Heritage\s+Reporting\s+Corporation|'
                       r'Alderson\s+(?:Court\s+)?Reporting(?:\s+(?:Company|Corporation))?|^\s*Official\s*$|^\s*\d{3}\s*$')


def tidy(page):
    """Page furniture that the layout text can run into a line of speech: the "Official - Subject to Final Review"
    header, the reporter's footer and the lone watermark word "Official". Soft hyphens (used as dashes) become hyphens.
    Removed before build_arguments.clean, which drops whole lines that contain them."""
    return FURNITURE.sub(' ', page.replace('\u00ad', '-'))


def hm(h, m, ap):
    h = int(h) % 12 + (12 if ap.lower() == 'p' else 0)
    return f'{h:02d}:{m}'


def adv_name(raw):
    n = re.sub(r'\s+', ' ', raw).strip().strip(',')
    n = ESQ.sub('', n).strip().strip(',')
    n = re.sub(r'^(GEN\.|GENERAL|MR\.|MS\.|MRS\.)\s+', '', n, flags=re.I)      # "GEN. ELIZABETH B. PRELOGAR"
    # title case, keeping initials and suffixes readable ("E. JOSHUA ROSENKRANZ" -> "E. Joshua Rosenkranz")
    def tc(w):
        if re.fullmatch(r'(II|III|IV|JR\.?|SR\.?)', w):
            return w if w in ('II', 'III', 'IV') else w.capitalize()
        return '-'.join(p[:1] + p[1:].lower() for p in w.split('-')) if w.isupper() else w
    n = ' '.join(tc(w) for w in n.split())
    return re.sub(r"\bMc([a-z])", lambda m: 'Mc' + m.group(1).upper(), n)


def surname(name):
    parts = [p for p in re.sub(r',?\s+(Jr\.?|Sr\.?|II|III|IV)$', '', name).split() if p]
    return parts[-1].upper().rstrip(',') if parts else ''


def parse(raw):
    """One transcript's text (pdftotext output, pages split by form feeds) -> session dict, or None."""
    pages = raw.split('\f')
    cleaned = [clean(tidy(p)) for p in pages]
    starts, pos = [], 0
    for p in cleaned:
        starts.append(pos)
        pos += len(p) + 1
    t = '\n'.join(cleaned)
    page_at = lambda i: bisect.bisect_right(starts, i)                       # 1-based PDF page
    first = re.search(r'(?:CHIEF )?JUSTICE [A-Z]+:', t)
    if not first:
        return None
    b0 = first.start()
    end = END.search(t, b0)
    b1 = end.start() if end else len(t)
    body = t[b0:b1]

    sess = {'pg': len([p for p in pages if p.strip()])}
    dm = DATE.search(t[:b0][:4000]) or DATE.search(t[:6000])
    if dm:
        sess['dt'] = f'{dm.group(3)}-{MONTHS[dm.group(1)]:02d}-{int(dm.group(2)):02d}'
    cm = None
    for m in CLOCK.finditer(t[max(0, b0 - 400): b0 + 400]):
        cm = m
        break
    if cm:
        sess['st'] = hm(*cm.groups())
    if end:
        sess['en'] = hm(*end.groups())

    # advocate segments
    heads = []
    for m in HEAD.finditer(body):
        nxt = SPK.search(body, m.end())
        hdr = body[m.end(): nxt.start() if nxt else m.end() + 300][:400]
        heads.append((m.start(), side_of(hdr), 'o' if m.group(1) == 'ORAL' else 'r', adv_name(m.group(2))))
    if not heads:
        return None
    # A header that names a party instead of "petitioner" or "respondent" ("on behalf of Michelle Cochran") leaves the
    # side open. The petitioner's side opens and gives the rebuttal, so: the first opening and any rebuttal go to the
    # petitioner's side, an advocate who spoke for it earlier keeps it, and any other opening goes to the respondent's.
    pet = set()
    for i, (pos, side, kind, name) in enumerate(heads):
        if side is None:
            side = 0 if kind == 'r' or i == 0 or name in pet else 1
            heads[i] = (pos, side, kind, name)
        if side == 0:
            pet.add(name)

    sp, spi = [], {}
    def sidx(key):
        if key not in spi:
            spi[key] = len(sp); sp.append(key)
        return spi[key]

    seg_starts = [h[0] for h in heads]
    segs = [[None, h[1], h[2], None, None, 0, 0] for h in heads]
    by_surname = {}
    for i, h in enumerate(heads):
        segs[i][0] = sidx('A:' + h[3])
        by_surname.setdefault(surname(h[3]), h[3])
    turns, J, texts, refs = [], {}, [], {}
    marks = list(SPK.finditer(body))
    prev_text = ''
    for k, m in enumerate(marks):
        who = m.group(1)
        stop = marks[k + 1].start() if k + 1 < len(marks) else len(body)
        nh = bisect.bisect_right(seg_starts, m.start())
        if nh < len(seg_starts) and seg_starts[nh] < stop:    # an argument header ends the turn before it
            stop = seg_starts[nh]
        words = body[m.end(): stop].strip()
        nw = len(words.split())
        flat = re.sub(r'\s+', ' ', words).strip()
        page = page_at(b0 + m.start(1))
        si = nh - 1
        flags = 0
        if 'JUSTICE' in who:
            name = who.split()[-1]
            key = ('CJ:' if who.startswith('CHIEF') else 'J:') + name
            proc = (bool(PROC.match(words.split('\n')[0].strip())) and nw < 15) or (si < 0 and who.startswith('CHIEF'))
            if proc:
                flags |= 1
            if re.search(r'(--|—)\s*$', prev_text):
                flags |= 2
            if si >= 0 and not proc:
                segs[si][6] += 1
                side = heads[si][1]
                if side is not None:
                    r = J.setdefault(name, [0] * 9)
                    if HYPO.search(words):
                        r[8] += 1
                    r[side] += nw; r[2 + side] += 1; r[4 + side] += words.count('?')
                    if flags & 2:
                        r[6 + side] += 1
            prev_text = ''
        else:
            sn = who.split()[-1]
            full = by_surname.get(sn)
            key = 'A:' + (full if full else adv_name(who))
            if si >= 0:
                segs[si][5] += nw
            prev_text = words
        if si >= 0:
            s = segs[si]
            s[3] = page if s[3] is None else s[3]
            s[4] = page
        turns.append([sidx(key), si, page, nw, flags])
        texts.append(flat)
        if not flags & 1:
            for ref in case_refs(flat):
                e = refs.setdefault(ref, [0, page])
                e[0] += 1
    for i, h in enumerate(heads):                  # a segment with no turns: its header's page
        if segs[i][3] is None:
            segs[i][3] = segs[i][4] = page_at(b0 + h[0])
    sess['sp'] = sp
    sess['a'] = [[s[0], -1 if s[1] is None else s[1], s[2], s[3], s[4], s[5], s[6]] for s in segs]
    sess['j'] = J
    sess['t'] = turns
    sess['cs'] = [[k, v[0], v[1]] for k, v in sorted(refs.items(), key=lambda x: (-x[1][0], x[1][1], x[0]))[:25]]
    sess['lg'] = len(re.findall(r'\(Laughter\.?\)', body))
    sess['_tx'] = texts                         # turn texts, written to their own file by build()
    if sum(v[0] + v[1] for v in J.values()) < MIN_WORDS:
        return None
    return sess


def load_js(path):
    with open(path, encoding='utf-8') as fh:
        s = fh.read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def case_map():
    """PDF file stem -> [(case id, transcript URL)], from the case list and the pending docket."""
    m = {}
    for path, key in (('docs/data/scotus.js', 'cases'), ('docs/data/docket.js', 'cases')):
        if not os.path.exists(path):
            continue
        for c in load_js(path)[key]:
            tr = c.get('tr')
            cid = c.get('id') or (f"{c.get('t')}/{str(c.get('d') or '').lower()}" if c.get('t') and c.get('d') else None)
            if tr and cid:
                m.setdefault(tr.rsplit('/', 1)[1][:-4].lower(), []).append((cid, tr))
    return m


def fallback_id(term, stem):
    dk = re.sub(r'_[a-z0-9]+$', '', stem)
    dk = re.sub(r'-(monday|tuesday|wednesday|thursday|friday|day\d|reargument|rearg)$', '', dk, flags=re.I)
    return f'{term}/{dk.lower()}'


def spelling_fixes(sessions):
    """Justice names misspelt in a transcript ("GINSBERG", "SCAIA") -> the name used in that Term's other arguments."""
    n = {}
    for s in sessions:
        for k in {k.split(':', 1)[1] for k in s['sp'] if k.startswith(('J:', 'CJ:'))}:
            n[k] = n.get(k, 0) + 1
    big = [k for k, v in n.items() if v >= 10]
    fix = {}
    for k, v in n.items():
        if v <= 2 and k not in big:
            m = difflib.get_close_matches(k, big, n=1, cutoff=0.75)
            if m:
                fix[k] = m[0]
    return fix


def respell(s, fix):
    """Apply spelling_fixes to one session: speaker labels, the bench rows and the turns' speaker indexes."""
    if not fix:
        return s
    sp, idx, remap = [], {}, []
    for k in s['sp']:
        pre, _, name = k.partition(':')
        if pre in ('J', 'CJ') and name in fix:
            k = f'{pre}:{fix[name]}'
        if k not in idx:
            idx[k] = len(sp); sp.append(k)
        remap.append(idx[k])
    j = {}
    for name, r in s['j'].items():
        t = j.setdefault(fix.get(name, name), [0] * len(r))
        for i, v in enumerate(r):
            t[i] += v
    return dict(s, sp=sp, j=j, a=[[remap[a[0]]] + a[1:] for a in s['a']], t=[[remap[t[0]]] + t[1:] for t in s['t']])


def distinctive(bag, top=12, min_count=5, skip=()):
    """Each justice's words used much more than by the rest of the bench (log-odds with an informative prior,
    Monroe, Colaresi & Quinn 2008), from that Term's arguments."""
    total = {}
    for b in bag.values():
        for w, c in b.items():
            total[w] = total.get(w, 0) + c
    n_all = sum(total.values()) or 1
    out = {}
    for name, b in bag.items():
        n_i = sum(b.values())
        n_j = n_all - n_i
        if n_i < 200 or n_j < 200:
            continue
        a0 = 0.01 * n_all
        sc = []
        for w, y_i in b.items():
            if y_i < min_count or w in skip:
                continue
            a_w = 0.01 * total[w]
            y_j = total[w] - y_i
            d = (math.log((y_i + a_w) / (n_i + a0 - y_i - a_w)) - math.log((y_j + a_w) / (n_j + a0 - y_j - a_w)))
            z = d / math.sqrt(1 / (y_i + a_w) + 1 / (y_j + a_w))
            sc.append((z, w))
        sc.sort(reverse=True)
        out[name] = [w for z, w in sc[:top] if z > 1.96]
    return out


def build(raw_dir=RAW, out_dir=OUT_DIR, index_path='docs/data/argstats-index.js', terms_path='docs/data/argstats-terms.js',
          text_dir=TEXT_DIR):
    cmap = case_map()
    by_term, texts_of = {}, {}
    for f in sorted(glob.glob(f'{raw_dir}/*/*.txt')):
        term = os.path.basename(os.path.dirname(f))
        if not term.isdigit():
            continue
        stem = os.path.basename(f)[:-4]
        try:
            with open(f, encoding='utf-8', errors='replace') as fh:
                s = parse(fh.read())
        except Exception as e:                      # one bad transcript must not stop the build
            print('parse failed', f, e)
            continue
        if not s:
            continue
        key = f'{term}/{stem}'
        texts = s.pop('_tx')
        os.makedirs(f'{text_dir}/{term}', exist_ok=True)
        with open(f'{text_dir}/{term}/{stem}.js', 'w', encoding='utf-8') as fh:
            fh.write('window.ARGTEXT=Object.assign(window.ARGTEXT||{},' + json.dumps({key: texts}, separators=(',', ':'), ensure_ascii=False) + ');\n')
        s['x'] = key
        targets = cmap.get(stem.lower()) or [(fallback_id(term, stem), None)]
        for cid, tr in targets:
            s2 = dict(s, f=tr or f'https://www.supremecourt.gov/oral_arguments/argument_transcripts/{term}/{stem}.pdf')
            texts_of[s2['f']] = texts
            by_term.setdefault(term, {}).setdefault(cid, []).append(s2)
    os.makedirs(out_dir, exist_ok=True)
    terms, adv_all = {}, {}
    for term, cases in sorted(by_term.items()):
        fix = spelling_fixes([s for v in cases.values() for s in v])
        if fix:
            print(term, 'justice names respelt:', fix)
        for cid, v in cases.items():
            v[:] = [respell(s, fix) for s in v]
            v.sort(key=lambda s: (s.get('dt', ''), s.get('st', '')))
        with open(f'{out_dir}/{term}.js', 'w', encoding='utf-8') as fh:
            fh.write('window.ARGSTATS=Object.assign(window.ARGSTATS||{},' + json.dumps(cases, separators=(',', ':')) + ');\n')
        seen, jt, adv, bag = set(), {}, {}, {}
        for v in cases.values():
            for s in v:
                if s['f'] in seen:                  # a consolidated argument mapped to several cases counts once
                    continue
                seen.add(s['f'])
                chief = {k[3:] for k in s['sp'] if k.startswith('CJ:')}
                for name, r in s['j'].items():
                    a = jt.setdefault(name, [0, 0, 0, 0, 0, 0, 0])
                    a[0] += 1; a[1] += r[0] + r[1]; a[2] += r[2] + r[3]; a[3] += r[4] + r[5]; a[4] += r[6] + r[7]
                    a[5] = max(a[5], int(name in chief)); a[6] += r[8] if len(r) > 8 else 0
                for t, tx in zip(s['t'], texts_of.get(s['f'], [])):
                    k = s['sp'][t[0]]
                    if (k.startswith('J:') or k.startswith('CJ:')) and not t[4] & 1:
                        b = bag.setdefault(k.split(':', 1)[1], {})
                        for w in tokens(tx):
                            b[w] = b.get(w, 0) + 1
                for nm in {s['sp'][seg[0]][2:] for seg in s['a']}:
                    adv[nm] = adv.get(nm, 0) + 1
                    e = adv_all.setdefault(nm, [0, term, term])
                    e[0] += 1; e[1] = min(e[1], term); e[2] = max(e[2], term)
        names = {w.lower() for v in cases.values() for s in v for k in s['sp'] for w in re.findall(r"[A-Za-z'-]{4,}", k.split(':', 1)[1])}
        terms[term] = {'n': len(seen), 'j': jt, 'kw': distinctive(bag, skip=names), 'adv': sorted(adv.items(), key=lambda x: (-x[1], x[0]))[:25]}
    terms['_adv'] = [[k] + v for k, v in sorted(adv_all.items(), key=lambda x: (-x[1][0], x[0]))[:60]]
    with open(index_path, 'w', encoding='utf-8') as fh:
        fh.write('window.ARGSTATS_INDEX=' + json.dumps(sorted(by_term)) + ';\n')
    with open(terms_path, 'w', encoding='utf-8') as fh:
        fh.write('window.ARGSTATS_TERMS=' + json.dumps(terms, separators=(',', ':')) + ';\n')
    n = sum(len(v) for v in by_term.values())
    print(f'{n} cases with argument analysis in {len(by_term)} terms')
    return by_term


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else RAW)
