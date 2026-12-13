"""Opinion text cleanup: find and fix formatting artifacts in the reader shards (Supreme Court and courts of appeals).

Only formatting is touched; the words stay verbatim. Every fix keeps the paragraph's offset arrays (page stars, footnote
marks, italics, links) in step with the text.

  python scripts/opinion_cleanup.py --vocab                # corpus word counts (plain and hyphenated) -> data/raw/opclean/vocab.json
  python scripts/opinion_cleanup.py --audit [--sample N]   # count artifacts per kind with examples -> data/raw/opclean/audit.json
  python scripts/opinion_cleanup.py --test                 # run the rule tests
"""
import collections
import glob
import json
import os
import random
import re
import sys
from multiprocessing import Pool

OUT = 'data/raw/opclean'
ROOTS = {
    'scotus_repo': 'docs/data/op/*.js',
    'scotus_r2': 'data/raw/op_r2/*.js',
    'circuit': 'data/raw/circuits/shards/*/*/*.js',
}


def arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else True
    return default


def files(kind):
    return sorted(glob.glob(ROOTS[kind]))


def read_shard(path):
    s = open(path, encoding='utf-8').read()
    i = s.index(']=', s.index('window.OPINIONS[')) + 2
    j = s.rstrip().rstrip(';')
    return s[:i], json.loads(j[i:]), s


def paras_of(doc):
    """Yield (para list) for every paragraph, footnotes included."""
    for o in doc.get('ops', []):
        for p in o.get('p', []):
            yield p
        for fn in o.get('fn', []) or []:
            for p in fn[1]:
                yield p


# ---------------------------------------------------------------- vocabulary

RX_TOK = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")


def _vocab_file(path):
    c = collections.Counter()
    try:
        _, doc, _ = read_shard(path)
    except Exception:
        return c
    for p in paras_of(doc):
        t = p[0]
        # skip tokens touching a hyphen-space break, so artifacts do not count as words
        for m in RX_TOK.finditer(t):
            e = m.end()
            if t[e:e + 2] == '- ' or (m.start() >= 2 and t[m.start() - 2:m.start()] == '- '):
                continue
            c[m.group(0).lower()] += 1
    return c


def do_vocab():
    fl = files('scotus_repo') + files('scotus_r2') + files('circuit')
    random.seed(1)
    if arg('--sample'):
        fl = random.sample(fl, int(arg('--sample')))
    tot = collections.Counter()
    with Pool(28) as pool:
        for i, c in enumerate(pool.imap_unordered(_vocab_file, fl, chunksize=50)):
            tot.update(c)
            if i % 20000 == 0:
                print(i, len(fl), len(tot), flush=True)
    os.makedirs(OUT, exist_ok=True)
    keep = {w: n for w, n in tot.items() if n >= 2}
    json.dump(keep, open(f'{OUT}/vocab.json', 'w'))
    print('vocab', len(keep), 'files', len(fl))


# ---------------------------------------------------------------- audit detectors

DETECT = {
    'hyph_space': re.compile(r"\b[A-Za-z]{2,}- [a-z]{2,}\b"),          # "consti- tutional" (also "pre- and post-")
    'hyph_inword': re.compile(r"\b[A-Za-z]{2,}-[a-z]{2,}\b"),          # "Pendle-ton" or real "well-known"
    'soft_hyphen': re.compile('­'),
    'ligature': re.compile('[ﬀ-ﬆ]'),
    'mojibake': re.compile(r"Ã[\x80-\xbf]|Â[§¶\xa0]|â€|�"),
    'double_space': re.compile(r"\S  +\S"),
    'space_before_punct': re.compile(r"\w [,;:](?=\s|$)|\w \.(?=\s|$)(?<!\. \.)"),
    'page_furniture': re.compile(r"\b(?:Case: \d{1,2}-\d+|USCA\d* Case|Appellate Case: \d|Document: \d+|Page: \d+|Page \d+ of \d+|"
                                 r"Date Filed: \d|Entry ID: \d|Filed: \d{2}/\d{2}/\d{4}|Pg: \d+ of \d+)"),
    'star_page': re.compile(r"(?:^|\s)\*\d{1,4}(?=\s)"),
    'para_break_midsentence': None,   # handled per paragraph pair
    'dangling_hyphen_para': None,
    'control_char': re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]"),
    'nbsp_or_odd_space': re.compile('[  -​ 　]'),
}


def _audit_file(path):
    res = collections.Counter()
    ex = collections.defaultdict(list)
    try:
        _, doc, _ = read_shard(path)
    except Exception as e:
        res['_bad'] += 1
        return res, {}, path
    key = os.path.basename(path)
    for o in doc.get('ops', []):
        groups = [o.get('p', [])] + [fn[1] for fn in (o.get('fn') or [])]
        for ps in groups:
            for i, p in enumerate(ps):
                t = p[0]
                for k, rx in DETECT.items():
                    if rx is None:
                        continue
                    for m in rx.finditer(t):
                        res[k] += 1
                        if len(ex[k]) < 3:
                            a, b = max(0, m.start() - 40), min(len(t), m.end() + 40)
                            ex[k].append(key + ': …' + t[a:b] + '…')
                if i + 1 < len(ps):
                    nxt = ps[i + 1][0]
                    if t.endswith('-') and re.match(r'[a-z]', nxt):
                        res['dangling_hyphen_para'] += 1
                        if len(ex['dangling_hyphen_para']) < 3:
                            ex['dangling_hyphen_para'].append(key + ': …' + t[-50:] + ' ¶ ' + nxt[:40] + '…')
                    elif re.search(r'[a-z,]$', t) and re.match(r'[a-z]', nxt) and len(t) > 20:
                        res['para_break_midsentence'] += 1
                        if len(ex['para_break_midsentence']) < 3:
                            ex['para_break_midsentence'].append(key + ': …' + t[-60:] + ' ¶ ' + nxt[:50] + '…')
    res['_files'] += 1
    if any(k[0] != '_' for k in res):
        res['_files_hit'] += 1
    return res, dict(ex), path


def do_audit():
    random.seed(int(arg('--seed', 7)))
    n = arg('--sample')
    report = {}
    for kind in ROOTS:
        fl = files(kind)
        if n:
            fl = random.sample(fl, min(int(n), len(fl)))
        tot, exs, per = collections.Counter(), collections.defaultdict(list), collections.Counter()
        with Pool(28) as pool:
            for res, ex, path in pool.imap_unordered(_audit_file, fl, chunksize=20):
                tot.update(res)
                for k in res:
                    if k[0] != '_':
                        per[k] += 1
                for k, v in ex.items():
                    if len(exs[k]) < 12:
                        exs[k].extend(v[:1])
        report[kind] = {'counts': dict(tot), 'files_with': dict(per), 'examples': dict(exs)}
        print(kind, json.dumps(dict(tot)), flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump(report, open(f'{OUT}/audit{"_sample" if n else ""}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- the cleaner

_V = {}


def V():
    if 'v' not in _V:
        p = f'{OUT}/vocab.json'
        _V['v'] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    return _V['v']


LIG = {'ﬀ': 'ff', 'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬃ': 'ffi', 'ﬄ': 'ffl', 'ﬅ': 'st', 'ﬆ': 'st'}
SUSPEND = {'and', 'or', 'to', 'nor', 'through', 'but', 'versus', 'than', 'as', 'not', 'if'}
# function words never form a compound with the next word (their hyphenated counts come from the artifacts themselves)
STOP = {'the', 'of', 'it', 'is', 'to', 'be', 'a', 'an', 'that', 'which', 'and', 'or', 'as', 'from', 'with', 'was', 'were', 'are',
        'his', 'her', 'its', 'this', 'he', 'she', 'they', 'we', 'has', 'have', 'had', 'upon', 'such', 'their', 'there', 'been'}
PREFIX = {'co', 're', 'pre', 'non', 'anti', 'pro', 'semi', 'sub', 'over', 'under', 'out', 'self', 'ex', 'multi', 'inter', 'post',
          'counter', 'de', 'un', 'quasi', 'mid', 'extra', 'super', 'cross', 'well', 'ill', 'all', 'half', 'vice', 'by', 'in', 'up',
          'mis', 'dis', 'bi', 'tri', 'ultra', 'neo', 'pseudo', 'intra', 'trans', 'mal', 'step', 'great', 'grand', 'e', 'x', 'u', 'n'}


def hyph_space(w1, w2, ocr=False):
    """'w1- w2' (a word broken at a line end, the space left in): '' rejoins the word, '-' keeps a real compound's hyphen,
    ' ' drops a stray hyphen, None leaves it (no evidence either way). ocr: Supreme Court text from the scanned U.S. Reports
    (CAP), where a hyphen between two whole words is OCR noise ('without- its consent'); in PDF text (circuits) it is a
    compound broken at a line end ('fifteen- page'), so two common words there need the compound on record."""
    l1, l2 = w1.lower(), w2.lower()
    v = V()
    j, h = v.get(l1 + l2, 0), v.get(l1 + '-' + l2, 0)
    if l2 in SUSPEND and j < 200:
        return None                         # 'pre- and post-trial' (but 'debt- or' is 'debtor')
    both = v.get(l1, 0) >= 1000 and v.get(l2, 0) >= 1000
    stop = l1 in STOP or l2 in STOP
    if not stop and h >= (50 if both and ocr else 3) and h >= j:
        return '-'                          # two common words need a well-attested compound ('district-court', not 'Federal-courts')
    if j >= 10 and j >= 5 * h and not (both and j < (2000 if stop else 200)):
        return ''                           # 'unrea- sonable', 'debt- or', 'with- in'; not 'and- as' or 'the- border'
    if both and ocr:
        return ' '                          # a stray hyphen between two whole words (old OCR: 'without- its consent')
    return None


def hyph_inword(w1, w2):
    """'w1-w2' inside a word ('Pendle-ton', 'nonfrivo-lous'): True when it is a line-break hyphen the source kept. Real compounds
    and old spellings stay ('fire-arm', 'to-day', 'co-operate', 're-entered'): only when neither half is a common word on its own,
    the first half is not a prefix, and the joined word is at least 20 times as common as the hyphenated one."""
    l1, l2 = w1.lower(), w2.lower()
    if not w2.islower() or l1 in PREFIX or len(l1) < 2 or len(l2) < 2:
        return False
    v = V()
    j, h = v.get(l1 + l2, 0), v.get(l1 + '-' + l2, 0)
    if j < 50 or h * 20 > j:
        return False
    if v.get(l1, 0) >= 200 and v.get(l2, 0) >= 200:
        return False
    return True


RX_HSP = re.compile(r"(?<![A-Za-z-])([A-Za-z]*?)([A-Za-z]+)- ([a-z]+)\b")
RX_HIN = re.compile(r"(?<![A-Za-z-])([A-Za-z]+)-([a-z]+)(?![A-Za-z-])")
RX_SBP = re.compile(r"(?:(?<=[A-Za-z0-9)\]”\"’])|(?<=[A-Za-z]\.)) (?=[,;:](?:\s|$))")   # after a word, number, bracket or abbreviation ("Inc. ,"), not an ellipsis
RX_STAR = re.compile(r"(?:(?<=\s)|^)\*(\d{1,4}) (?=\S)")
RX_CITEPAGE = re.compile(r"^\d+ (?:F\.(?:2d|3d|4th)?|F\. ?App'x|U\.S\.|S\. ?Ct\.) (\d+)$")


def para_edits(t, kind, page0=None, amb=None):
    """Edits (start, end, replacement) for one paragraph text, plus star pages to add [(offset in old text, label)]."""
    ed, stars, used = [], [], set()

    def add(s, e, r, k):
        if any(s < b and a < e for a, b in used):
            return
        used.add((s, e))
        ed.append((s, e, r, k))
    for m in re.finditer('[ﬀ-ﬆ]', t):
        add(m.start(), m.end(), LIG[m.group(0)], 'ligature')
    for m in re.finditer('­', t):
        add(m.start(), m.end(), '', 'soft_hyphen')
    for m in RX_HSP.finditer(t):
        w1, w2 = m.group(2), m.group(3)
        r = hyph_space(w1, w2, kind == 'scotus')
        s = m.start(3) - 2
        if r is None:
            if amb is not None and w2.lower() not in SUSPEND:
                amb.append(t[max(0, s - 50):s + 50])
            continue
        add(s, s + 2, r, {'': 'hyph_space_join', '-': 'hyph_space_compound', ' ': 'stray_hyphen'}[r])
    for m in RX_HIN.finditer(t):
        if hyph_inword(m.group(1), m.group(2)):
            add(m.end(1), m.end(1) + 1, '', 'hyph_inword')
    for m in RX_SBP.finditer(t):
        add(m.start(), m.end(), '', 'space_before_punct')
    if page0:
        for m in RX_STAR.finditer(t):
            pg = int(m.group(1))
            before = t[max(0, m.start() - 25):m.start()]
            if not (page0 <= pg <= page0 + 300) or re.search(r'(?:\bat|WL \d+,|Commentaries|\bp\.|\bpp\.)\s*$', before):
                continue
            add(m.start(), m.end(), '', 'star_page')
            stars.append((m.start(), m.group(1)))
    ed.sort()
    return ed, stars


def remap(ed):
    """old offset -> new offset after applying sorted edits."""
    bps, d = [], 0
    for s, e, r, _ in ed:
        bps.append((s, e, len(r), d))
        d += len(r) - (e - s)

    def mp(o):
        dd = 0
        for s, e, lr, d0 in bps:
            if o >= e:
                dd = d0 + lr - (e - s)
            elif o > s:
                return s + d0 + min(o - s, lr)
            else:
                break
        return o + dd
    return mp


def apply_para(p, ed, stars):
    t = p[0]
    out, last = [], 0
    for s, e, r, _ in ed:
        out.append(t[last:s])
        out.append(r)
        last = e
    out.append(t[last:])
    mp = remap(ed)
    q = list(p)
    q[0] = ''.join(out)
    q[1] = sorted([[mp(x[0])] + list(x[1:]) for x in p[1]] + [[mp(o), lab] for o, lab in stars], key=lambda x: x[0])
    q[2] = [[mp(x[0])] + list(x[1:]) for x in p[2]]
    q[3] = [[mp(x[0]), mp(x[1])] + list(x[2:]) for x in p[3]]
    q[4] = [[mp(x[0]), mp(x[1])] + list(x[2:]) for x in p[4]]
    return q


def merge_paras(a, b, joint):
    """a ends 'xx-', b starts the rest of the word: one paragraph, b's offsets shifted."""
    cut = len(a[0]) - 1
    t = a[0][:cut] + joint + b[0]
    sh = cut + len(joint)
    q = [t, a[1] + [[x[0] + sh] + list(x[1:]) for x in b[1]], a[2] + [[x[0] + sh] + list(x[1:]) for x in b[2]],
         a[3] + [[x[0] + sh, x[1] + sh] + list(x[2:]) for x in b[3]], a[4] + [[x[0] + sh, x[1] + sh] + list(x[2:]) for x in b[4]], a[5]]
    return q


def clean_list(ps, kind, page0, st, amb):
    out = []
    for p in ps:
        ed, stars = para_edits(p[0], kind, page0, amb)
        for e in ed:
            st[e[3]] += 1
        st['star_page'] += 0
        q = apply_para(p, ed, stars) if ed else p
        if out:
            m1, m2 = re.search(r'([A-Za-z]+)-$', out[-1][0]), re.match(r'([a-z]+)\b', q[0])
            if m1 and m2:
                r = hyph_space(m1.group(1), m2.group(1), kind == 'scotus')
                if r in ('', '-'):
                    out[-1] = merge_paras(out[-1], q, r)
                    st['para_hyphen_merge'] += 1
                    continue
        out.append(q)
    return out


def clean_doc(doc, kind='circuit', amb=None):
    """Clean every paragraph of a reader shard in place; returns a Counter of fixes by kind."""
    st = collections.Counter()
    page0 = None
    if kind == 'circuit':
        m = RX_CITEPAGE.match(doc.get('cite') or '')
        page0 = int(m.group(1)) if m else None
    for o in doc.get('ops', []):
        o['p'] = clean_list(o.get('p', []), kind, page0, st, amb)
        for fn in o.get('fn', []) or []:
            fn[1] = clean_list(fn[1], kind, None, st, amb)
    return st


TESTS = [
    # (text, expected)
    ('an unrea- sonable search', 'an unreasonable search'),
    ('state- created liberty interests', 'state-created liberty interests'),
    ('class- action settlements', 'class-action settlements'),
    ('against debt- or Todd', 'against debtor Todd'),
    ('pre- and post-trial motions', 'pre- and post-trial motions'),
    ('first- or second-degree', 'first- or second-degree'),
    ('Camp Pendle-ton, California', 'Camp Pendleton, California'),
    ('no nonfrivo-lous issue', 'no nonfrivolous issue'),
    ('a well-known rule', 'a well-known rule'),
    ('he re-entered the service', 'he re-entered the service'),
    ('to co-operate with', 'to co-operate with'),
    ('a fire-arm', 'a fire-arm'),
    ('a case-by-case basis', 'a case-by-case basis'),
    ('Plaintiff-Appellant', 'Plaintiff-Appellant'),
    ('José Cintrón-Echautegui', 'José Cintrón-Echautegui'),
    ('the mai-ket', 'the mai-ket'),
    ('No. 3:19-cv-159', 'No. 3:19-cv-159'),
    ('§ 1291 , we affirm', '§ 1291, we affirm'),
    ('as follows : “The', 'as follows: “The'),
    ('inspection . . ., that', 'inspection . . ., that'),
    ('Haydel Enters., Inc. , 783 F.3d', 'Haydel Enters., Inc., 783 F.3d'),
    ('omitted . . . , and', 'omitted . . . , and'),
    ('he has suﬀered', 'he has suffered'),
    ('We aﬃrm', 'We affirm'),
    ('the Federal- courts', 'the Federal courts', 'scotus'),
    ('may not be sued without- its consent', 'may not be sued without its consent', 'scotus'),
    ('But it- is equally well settled', 'But it is equally well settled', 'scotus'),
    ('and- as a common law proceeding', 'and as a common law proceeding', 'scotus'),
    ('the Federal- courts', 'the Federal-courts'),          # PDF text: a hyphen at a line end between two words was printed
    ('a fifteen- page submission', 'a fifteen-page submission'),
    ('our on- again, off-again view', 'our on-again, off-again view'),
    ('the district- court proceedings', 'the district-court proceedings'),
    ('a fact- specific question', 'a fact-specific question'),
    ('Singh appealed the de- nial', 'Singh appealed the denial'),
    ('By con- trast', 'By contrast'),
    ('taken in connex-ion, with', 'taken in connexion, with'),
    ('Mon-crieffe’s petition', 'Moncrieffe’s petition'),
]


def do_test():
    bad = 0
    for row in TESTS:
        t, want, kind = (row + ('circuit',))[:3]
        p = [t, [], [], [], [], 0]
        ed, stars = para_edits(t, kind)
        got = apply_para(p, ed, stars)[0] if ed else t
        ok = got == want
        bad += not ok
        print('ok ' if ok else 'BAD', repr(t), '->', repr(got), '' if ok else f'(want {want!r})')
    # offsets: a link after a join moves with its text
    t0 = 'an unrea- sonable search under the Fourth Amendment'
    p = [t0, [[3, '12']], [], [[0, 2]], [[t0.index('Fourth'), len(t0), 'k', 'am4', '', 0]], 0]
    ed, stars = para_edits(p[0], 'circuit')
    q = apply_para(p, ed, stars)
    ok = q[0][q[4][0][0]:q[4][0][1]] == 'Fourth Amendment' and q[1][0][0] == 3
    bad += not ok
    print('ok ' if ok else 'BAD', 'offsets', q)
    # star page inline -> page marker
    doc = {'cite': '775 F.3d 1155', 'ops': [{'p': [['*1160 The False Claims Act, see 2013 WL 1668214, at *3 (1st Cir.)', [], [], [], [], 0]]}]}
    clean_doc(doc)
    q = doc['ops'][0]['p'][0]
    ok = q[0].startswith('The False') and q[1] == [[0, '1160']] and 'at *3' in q[0]
    bad += not ok
    print('ok ' if ok else 'BAD', 'star', q[:2])
    # paragraph broken on a hyphen
    doc = {'cite': '', 'ops': [{'p': [['the Board\'s fac-', [], [], [], [], 0], ['tual findings', [], [], [[0, 4]], [], 0]]}]}
    clean_doc(doc)
    q = doc['ops'][0]['p']
    ok = len(q) == 1 and q[0][0] == "the Board's factual findings" and q[0][3] == [[15, 19]]
    bad += not ok
    print('ok ' if ok else 'BAD', 'merge', q)
    print('failures:', bad)
    return bad


# ---------------------------------------------------------------- circuit opinions from PDF text: rebuild from the raw rows

CIRC = 'data/raw/circuits'


def _bc():
    os.environ['LC_PDF_REBUILD'] = '1'
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_circuits
    build_circuits.PDF_REBUILD = True
    return build_circuits


def is_pdf_row(o):
    t = o.get('text') or ''
    return '<pre' in t[:400] or (o.get('fmt') == 'plain_text' and '<' not in t[:400])


def rebuild_doc(bc, key, rows, old):
    """The reader shard for one cluster, as build_circuits.shard_file writes it, from its opinion rows (new PDF-text reading)."""
    lk = bc.get_linker()
    year = int(key.split('-')[1])
    rows = sorted(rows, key=lambda o: (0 if o.get('type') in bc.LEAD else 1))
    ops = []
    for o in rows:
        r = bc.parse_opinion(o, lk, year)
        if r and r['p']:
            ops.append(r)
    if not ops:
        return None
    ops = [dict(ops[0], p=bc.compact_caption(ops[0]['p']))] + ops[1:]
    return {'v': 1, 'cite': old.get('cite', ''), 'first': None, 'src': bc.SRC, 'ops': ops}


def doc_metrics(doc):
    ps = [p[0] for p in paras_of(doc)]
    body = ' '.join(ps)
    return {'paras': len(ps), 'avg_len': round(sum(map(len, ps)) / max(1, len(ps))),
            'furniture': len(DETECT['page_furniture'].findall(body)) + len(re.findall(r'Opinion of the Court \d{2}-\d+|\d{2}-\d+ Opinion of the Court', body)),
            'hyph_space': len(DETECT['hyph_space'].findall(body)),
            'short_paras': sum(1 for t in ps if len(t) < 60),
            'fn': sum(len(o.get('fn') or []) for o in doc.get('ops', []))}


FURN_WORDS = {'USCA', 'Case', 'Document', 'Date', 'Filed', 'Page', 'of', 'Appellate', 'Appeal', 'Doc', 'Pg', 'Opinion', 'the',
              'Court', 'No', 'Nos', 'Entry', 'ID', 'Entered', 'on', 'FLSD', 'Docket', 'v'}


def word_diff(old, new):
    """Verbatim check: words in one version and not the other, after crediting rejoined words (a word gained whose two halves
    were lost) and page furniture. Returns (lost, gained) Counters of what is left unexplained."""
    def words(d):                     # ligatures read as their letters, so 'oﬃcer' and 'officer' are the same word
        return collections.Counter(w for p in paras_of(d) for w in re.findall(r'[A-Za-z]+', re.sub('[ﬀ-ﬆ]', lambda m: LIG[m.group(0)], p[0])))
    wo, wn = words(old), words(new)
    gained, lost = wn - wo, wo - wn
    for w, n in list(gained.items()):
        for _ in range(n):
            for i in range(1, len(w)):
                a, b = w[:i], w[i:]
                if lost.get(a, 0) > 0 and lost.get(b, 0) > 0:
                    lost[a] -= 1
                    lost[b] -= 1
                    gained[w] -= 1
                    break
    lost = collections.Counter({w: n for w, n in lost.items() if n > 0 and w not in FURN_WORDS})
    gained = collections.Counter({w: n for w, n in gained.items() if n > 0})
    return lost, gained


# ---------------------------------------------------------------- apply (dry run by default)

BACKUP = os.environ.get('LC_OPCLEAN_BACKUP') or f'{OUT}/backup'   # originals of every shard this script rewrites (LC_OPCLEAN_BACKUP: a separate copy for a later pass)
MAX_LOST = 0.05                   # a rebuilt opinion that loses more than 5% of its words (net of furniture) keeps its old text


def write_shard(path, head, doc, dry):
    s = head + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';'
    if dry:
        return
    rel = os.path.relpath(path)
    bk = os.path.join(BACKUP, rel)
    if not os.path.exists(bk):
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        with open(path, 'rb') as f, open(bk, 'wb') as g:
            g.write(f.read())
    with open(path + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(path + '.tmp', path)


def _apply_circuit(args):
    key, path, dry = args
    bc = _bc()
    court, year = key.split('-')
    sdir = os.path.join(CIRC, 'shards', court, year)
    shards = {os.path.basename(f)[:-3]: f for f in glob.glob(os.path.join(sdir, '*.js'))}
    st, lost_all, changed, notes = collections.Counter(), collections.Counter(), [], []
    if not shards:
        return key, st, lost_all, changed, notes
    rows = collections.defaultdict(list)
    if path:
        for o in bc.read_ops(path):
            c = str(o.get('cluster'))
            if c in shards:
                rows[c].append(o)
    for cid, sp in shards.items():
        try:
            head, old, raw = read_shard(sp)
        except Exception as e:
            notes.append(f'{key} {cid} unreadable: {e!r}'[:200])
            continue
        doc = None
        if any(is_pdf_row(o) for o in rows.get(cid, [])):
            try:
                doc = rebuild_doc(bc, key, rows[cid], old)
            except Exception as e:
                notes.append(f'{key} {cid} rebuild error: {e!r}'[:200])
            if doc:
                clean_doc(doc, 'circuit')
                lost, gained = word_diff(old, doc)
                nw = sum(len(re.findall(r'[A-Za-z]+', p[0])) for p in paras_of(old)) or 1
                if sum(lost.values()) > MAX_LOST * nw:
                    notes.append(f'{key} {cid} rebuild kept out: lost {sum(lost.values())}/{nw} words: ' + ' '.join(f'{w}×{n}' for w, n in lost.most_common(6)))
                    st['rebuild_rejected'] += 1
                    doc = None
                else:
                    st['rebuilt'] += 1
                    lost_all.update(lost)
        if doc is None:
            doc = json.loads(json.dumps(old))
            st.update(clean_doc(doc, 'circuit'))
        else:
            st.update(clean_doc(doc, 'circuit'))     # a second pass finds nothing new; counts what the first fixed is not needed
        bare = lambda d: sum(1 for p in paras_of(d) if re.fullmatch(r'\d{1,3}', p[0].strip()))
        st['bare_num_paras_before'] += bare(old)
        st['bare_num_paras_after'] += bare(doc)
        st['footnotes_before'] += sum(len(o.get('fn') or []) for o in old.get('ops', []))
        st['footnotes_after'] += sum(len(o.get('fn') or []) for o in doc.get('ops', []))
        if doc != old:
            st['changed'] += 1
            changed.append(os.path.relpath(sp, os.path.join(CIRC, 'shards')).replace('\\', '/'))
            write_shard(sp, head, doc, dry)
        st['shards'] += 1
    return key, st, lost_all, changed, notes


def _apply_scotus(args):
    path, dry = args
    st = collections.Counter()
    try:
        head, old, raw = read_shard(path)
    except Exception as e:
        return path, st, False, f'unreadable {e!r}'
    doc = json.loads(json.dumps(old))
    st.update(clean_doc(doc, 'scotus'))
    st['shards'] += 1
    ch = doc != old
    if ch:
        st['changed'] += 1
        write_shard(path, head, doc, dry)
    return path, st, ch, ''


def do_apply():
    kind = arg('--apply')
    dry = '--write' not in sys.argv
    lim = int(arg('--limit', 0) or 0)
    tot, lost_all, changed, notes = collections.Counter(), collections.Counter(), [], []
    t0 = __import__('time').time()
    if kind == 'circuit':
        bc = _bc()
        files_ = bc.op_files(CIRC)
        keys = sorted({f'{os.path.basename(os.path.dirname(d))}-{os.path.basename(d)}' for d in glob.glob(os.path.join(CIRC, 'shards', '*', '*'))})
        if lim:
            random.seed(1)
            keys = random.sample(keys, lim)
        jobs = [(k, files_.get(k), dry) for k in keys]
        with Pool(int(arg('--workers', 24))) as pool:
            for i, (key, st, lost, ch, nt) in enumerate(pool.imap_unordered(_apply_circuit, jobs)):
                tot.update(st)
                lost_all.update(lost)
                changed += ch
                notes += nt
                if i % 50 == 0:
                    print(i, len(jobs), key, dict(tot), round(__import__('time').time() - t0), 's', flush=True)
    elif kind == 'scotus':
        fl = files('scotus_repo') + files('scotus_r2')
        if lim:
            fl = random.sample(fl, lim)
        with Pool(int(arg('--workers', 24))) as pool:
            for path, st, ch, nt in pool.imap_unordered(_apply_scotus, [(f, dry) for f in fl], chunksize=20):
                tot.update(st)
                if ch:
                    changed.append(path.replace('\\', '/'))
                if nt:
                    notes.append(path + ' ' + nt)
    tag = f'{kind}{"_dry" if dry else ""}'
    json.dump({'totals': dict(tot), 'lost_words_top': lost_all.most_common(300), 'notes': notes, 'seconds': round(__import__('time').time() - t0)},
              open(f'{OUT}/apply_{tag}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(f'{OUT}/changed_{tag}.txt', 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(changed)) + '\n')
    print('done', tag, json.dumps(dict(tot)), 'notes', len(notes))


def _rebuild_preview_file(args):
    key, path, want = args
    bc = _bc()
    rows = collections.defaultdict(list)
    for o in bc.read_ops(path):
        rows[str(o.get('cluster'))].append(o)
    cands = [c for c, rs in rows.items() if any(is_pdf_row(o) for o in rs)]
    random.seed(int(arg('--seed', 3)) * 7919 + sum(map(ord, key)))
    out = []
    for cid in random.sample(cands, min(want, len(cands))):
        sp = bc.shard_path(CIRC, key, cid)
        if not os.path.exists(sp):
            continue
        _, old, _ = read_shard(sp)
        new = rebuild_doc(bc, key, rows[cid], old)
        if not new:
            continue
        clean_doc(new, 'circuit')
        lost, gained = word_diff(old, new)
        mn = doc_metrics(new)
        mn['lost_words'], mn['gained_words'] = sum(lost.values()), sum(gained.values())
        mn['lost_top'] = ' '.join(f'{w}×{n}' for w, n in lost.most_common(8))
        mn['gained_top'] = ' '.join(f'{w}×{n}' for w, n in gained.most_common(8))
        out.append((key, cid, doc_metrics(old), mn, old, new))
    return out


def do_rebuild_preview():
    bc = _bc()
    n = int(arg('--rebuild-preview', 20))
    random.seed(int(arg('--seed', 3)))
    files_ = bc.op_files(CIRC)
    keys = random.sample([k for k in files_ if int(k.split('-')[1]) >= int(arg('--from', 1990))], n)
    tot_o, tot_n = collections.Counter(), collections.Counter()
    md = ['# PDF-text rebuild preview', '']
    with Pool(min(16, n)) as pool:
        res = [r for rs in pool.imap_unordered(_rebuild_preview_file, [(k, files_[k], 1) for k in keys]) for r in rs]
    for key, cid, mo, mn, old, new in sorted(res):
        tot_o.update(mo)
        tot_n.update({k: v for k, v in mn.items() if isinstance(v, int)})
        md += [f'## {key} {cid}', '', f'old: {mo}', f'new: {mn}', '']
        po = [p[0] for p in old['ops'][0]['p']]
        pn = [p[0] for p in new['ops'][0]['p']]
        md += ['### old (paragraphs 8-20)', ''] + ['> ' + t[:300] for t in po[8:20]] + ['', '### new (paragraphs 4-14)', ''] + ['> ' + t[:300] for t in pn[4:14]]
        fns = new['ops'][0].get('fn') or []
        if fns:
            md += ['', f'footnotes: {len(fns)}; first: [{fns[0][0]}] ' + (fns[0][1][0][0][:200] if fns[0][1] else '')]
        md.append('')
    md.insert(2, f'{len(res)} opinions. Totals old: {dict(tot_o)}  \nnew: {dict(tot_n)}\n')
    open(f'{OUT}/rebuild_preview.md', 'w', encoding='utf-8').write('\n'.join(md))
    print(len(res), 'old', dict(tot_o), '\nnew', dict(tot_n))


def _preview_file(path):
    kind = 'circuit' if 'circuits' in path.replace('\\', '/') else 'scotus'
    try:
        _, doc, _ = read_shard(path)
    except Exception:
        return path, [], [], collections.Counter()
    page0 = None
    if kind == 'circuit':
        m = RX_CITEPAGE.match(doc.get('cite') or '')
        page0 = int(m.group(1)) if m else None
    rows, amb = [], []
    for p in paras_of(doc):
        ed, stars = para_edits(p[0], kind, page0, amb)
        t = p[0]
        for s, e, r, k in ed:
            rows.append((k, t[max(0, s - 30):s] + '⟦' + t[s:e] + '→' + r + '⟧' + t[e:e + 30]))
    st = clean_doc(doc, kind)
    return path, rows, amb, st


def do_preview():
    random.seed(int(arg('--seed', 11)))
    n = int(arg('--preview', 40))
    fl = []
    for kind in ROOTS:
        fs = files(kind)
        fl += random.sample(fs, min(n, len(fs)))
    tot = collections.Counter()
    by = collections.defaultdict(list)
    ambs = []
    with Pool(16) as pool:
        for path, rows, amb, st in pool.imap_unordered(_preview_file, fl):
            tot.update(st)
            for k, c in rows:
                by[k].append(os.path.basename(path) + ': ' + c)
            ambs += [os.path.basename(path) + ': ' + a for a in amb]
    lines = [f'# Cleaner preview: {len(fl)} shards', '', '```', json.dumps(dict(tot), indent=1), '```', '']
    for k, v in sorted(by.items()):
        lines += [f'## {k} ({len(v)})', '']
        random.shuffle(v)
        lines += ['- ' + x.replace('\n', ' ') for x in v[:60]] + ['']
    lines += [f'## left alone (ambiguous "x- y"): {len(ambs)}', ''] + ['- ' + x for x in ambs[:80]]
    open(f'{OUT}/preview.md', 'w', encoding='utf-8').write('\n'.join(lines))
    print(json.dumps(dict(tot)), 'ambiguous', len(ambs))


if __name__ == '__main__':
    if '--apply' in sys.argv:
        do_apply()
    elif '--rebuild-preview' in sys.argv:
        do_rebuild_preview()
    elif '--preview' in sys.argv:
        do_preview()
    elif '--vocab' in sys.argv:
        do_vocab()
    elif '--audit' in sys.argv:
        do_audit()
    elif '--test' in sys.argv:
        sys.exit(1 if do_test() else 0)
    else:
        print(__doc__)
