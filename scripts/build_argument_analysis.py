"""Oral argument analysis for case pages and the #/arguments page, from the Court's official transcripts cached by
transcripts_fetch.py (data/raw/transcripts/<term>/<file>.txt, October Term 2004 on, when transcripts began naming the
justice speaking).

Only FACTS about each argument are published: who spoke, in which advocate's time, on which page of the official PDF,
how many words and question marks, and the advocates' names and sides. No transcript text is written out. The text's
reuse status is unsettled (the transcripts are prepared by a contractor, Heritage Reporting, formerly Alderson; see
PLANS/duet-oral-argument.md and DECISIONS.md, Dec 4 2026), and the site's rule is to exclude what is not clearly free.
Every turn links to its page in the official PDF instead.

Parsing follows build_arguments.py (the vote models' argument features) and reuses its speaker pattern, cleaning and
side rules, so the two stay consistent.

Output:
  docs/data/argstats/<term>.js   window.ARGSTATS["<caseId>"] = [session, ...]; a session is
      {f: PDF URL, dt: "2025-12-01", st: "10:05", en: "11:58", pg: pages,
       sp: [speaker labels; justices as "J:KAGAN" / "CJ:ROBERTS", advocates as "A:<full name>"],
       a: [[speaker index, side (0 petitioner, 1 respondent, -1 unknown), "o" opening | "r" rebuttal, first page,
            last page, advocate words, justice turns]],
       j: {SURNAME: [words to petitioner, words to respondent, turns p, turns r, questions p, questions r,
                     interruptions p, interruptions r]},
       t: [[speaker index, segment index (-1 before the first argument), page, words, flags]]  (flags: 1 procedural
            line of the Chief Justice, 2 the turn cut off the speaker before it with a dash),
       lg: "(Laughter.)" count}
  docs/data/argstats-index.js    window.ARGSTATS_INDEX = ["2004", ...]  (terms with a file)
  docs/data/argstats-terms.js    window.ARGSTATS_TERMS = {"<term>": {n: arguments, j: {SURNAME: [arguments spoken in,
      words, turns, questions, interruptions, chief (1 if Chief Justice)]}, adv: [[name, arguments], ...top 25]},
      "_adv": [[name, arguments, first term, last term], ...top 60 over all terms]}

Run from the repo root:  python scripts/build_argument_analysis.py [transcript_dir]
"""
import bisect, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_arguments import SPK, PROC, clean, side_of   # noqa: E402

RAW = 'data/raw/transcripts'
OUT_DIR = 'docs/data/argstats'
MONTHS = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                          'September', 'October', 'November', 'December'])}
DATE = re.compile(r'(%s)\s+(\d{1,2}),\s+(\d{4})' % '|'.join(MONTHS))
CLOCK = re.compile(r'\((\d{1,2}):(\d{2})\s*([ap])\.\s*m\.\)', re.I)
END = re.compile(r'\(Whereupon,?\s+at\s+(\d{1,2}):(\d{2})\s*([ap])\.\s*m\.', re.I)
HEAD = re.compile(r'(ORAL|REBUTTAL)\s+ARGUMENT\s+OF:?\s+([^\n]{3,160}?)(?=,?\s+(?:ON\s+BEHALF|FOR\s|AS\s+AMICUS|SUPPORTING|APPOINTED|IN\s+SUPPORT|COURT-APPOINTED)|,?\s*\n)')
MIN_WORDS = 50   # sessions with fewer justice words are listing pages or broken conversions
ESQ = re.compile(r',?\s*(ESQUIRE|ESQ\.?)\s*,?\s*$', re.I)


def hm(h, m, ap):
    h = int(h) % 12 + (12 if ap.lower() == 'p' else 0)
    return f'{h:02d}:{m}'


def adv_name(raw):
    n = re.sub(r'\s+', ' ', raw).strip().strip(',')
    n = ESQ.sub('', n).strip().strip(',')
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
    cleaned = [clean(p) for p in pages]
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
    turns, J = [], {}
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
                    r = J.setdefault(name, [0] * 8)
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
    for i, h in enumerate(heads):                  # a segment with no turns: its header's page
        if segs[i][3] is None:
            segs[i][3] = segs[i][4] = page_at(b0 + h[0])
    sess['sp'] = sp
    sess['a'] = [[s[0], -1 if s[1] is None else s[1], s[2], s[3], s[4], s[5], s[6]] for s in segs]
    sess['j'] = J
    sess['t'] = turns
    sess['lg'] = len(re.findall(r'\(Laughter\.?\)', body))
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


def build(raw_dir=RAW, out_dir=OUT_DIR, index_path='docs/data/argstats-index.js', terms_path='docs/data/argstats-terms.js'):
    cmap = case_map()
    by_term = {}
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
        targets = cmap.get(stem.lower()) or [(fallback_id(term, stem), None)]
        for cid, tr in targets:
            s2 = dict(s, f=tr or f'https://www.supremecourt.gov/oral_arguments/argument_transcripts/{term}/{stem}.pdf')
            by_term.setdefault(term, {}).setdefault(cid, []).append(s2)
    os.makedirs(out_dir, exist_ok=True)
    terms, adv_all = {}, {}
    for term, cases in sorted(by_term.items()):
        for v in cases.values():
            v.sort(key=lambda s: (s.get('dt', ''), s.get('st', '')))
        with open(f'{out_dir}/{term}.js', 'w', encoding='utf-8') as fh:
            fh.write('window.ARGSTATS=Object.assign(window.ARGSTATS||{},' + json.dumps(cases, separators=(',', ':')) + ');\n')
        seen, jt, adv = set(), {}, {}
        for v in cases.values():
            for s in v:
                if s['f'] in seen:                  # a consolidated argument mapped to several cases counts once
                    continue
                seen.add(s['f'])
                chief = {k[3:] for k in s['sp'] if k.startswith('CJ:')}
                for name, r in s['j'].items():
                    a = jt.setdefault(name, [0, 0, 0, 0, 0, 0])
                    a[0] += 1; a[1] += r[0] + r[1]; a[2] += r[2] + r[3]; a[3] += r[4] + r[5]; a[4] += r[6] + r[7]
                    a[5] = max(a[5], int(name in chief))
                for nm in {s['sp'][seg[0]][2:] for seg in s['a']}:
                    adv[nm] = adv.get(nm, 0) + 1
                    e = adv_all.setdefault(nm, [0, term, term])
                    e[0] += 1; e[1] = min(e[1], term); e[2] = max(e[2], term)
        terms[term] = {'n': len(seen), 'j': jt, 'adv': sorted(adv.items(), key=lambda x: (-x[1], x[0]))[:25]}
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
