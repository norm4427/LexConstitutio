"""Full-text search over the opinions themselves ("In opinion text" on the search page, docs/app-search-text.js).

The record search (build_search_v2.py) finds a case by its name, citation, docket, judges and counsel. This index finds the
opinions whose text mentions the words: every Supreme Court opinion the site can show (docs/data/op/ and the R2 mirror's
data/raw/op_r2/) and every court of appeals opinion (data/raw/circuits/shards/), about 120,000 documents.

How it ranks (see the design note): each (word, opinion) pair carries a precomputed BM25 weight, quantized to 31 levels
(an "impact", Anh & Moffat 2005; Lin & Trotman 2015), and the browser adds idf at query time. A word's list is sorted by
impact and cut at CAP opinions, so a common word costs the same to fetch as a rare one (the cut keeps the opinions where the
word matters most; the browser knows the true count and treats an opinion outside a cut list as "may contain it").
Each pair also keeps where the word first occurs (opinion part and paragraph, up to REFS places), which gives the browser
same-paragraph proximity and a link straight to the paragraph. Pairs of adjacent content words that work as legal phrases
("due process", "qualified immunity", "freedom speech" from "freedom of speech") are indexed as one term too, chosen from a
sample of the corpus by how often they occur.

Outputs (OUT, default data/raw/optext/; --local writes docs/data/optext/ for a test without R2):
  p-<n>.js   window.LT_P=window.LT_P||{};LT_P[n]={"word":[df,"postings"],...}   terms hashed (FNV-1a) into meta.shards files
             postings: impact groups, highest first, joined by ";": "<impact b36>:<entry>,<entry>..."
             entry: <doc delta b36> then "/<ref>" per place; ref = <para b36> or "~<footnote b36>", with "_<part>" when part > 0
  f/<word>.js window.LT_F=window.LT_F||{};LT_F["word"]="..."   for each word whose list was cut: every opinion that holds it, so a
             terms-and-connectors search can be complete. "b" + base64 of a bitmap (opinion n is bit n%8 of byte n>>3), or
             "v" + base64 of variable-length gaps (7 bits a byte, low first, high bit = more), whichever is shorter
  d-<n>.js   window.LT_D=window.LT_D||{};LT_D[n]=[[title, meta, kind, loc, prior], ...]  (DOCBLOCK documents per file)
             kind 0 = Supreme Court (loc = case id, e.g. "1900-1940/188us321"), 1 = court of appeals (loc = "ca1/2019/123")
  docs/data/optext-recent.js  window.OPTEXT_RECENT = the opinions of the last year (write_recent below); statetext-recent.js for the states
  docs/data/optext-meta.js  window.OPTEXT_META = {v, N, avgdl, cap, shards, block, base, cbase, built, counts, circuits: {court: [first, end)}}
Upload: python scripts/r2_opinions_sync.py search   (data/raw/optext -> r2:opinions/search/optext/, gzip-encoded)

Run from the repo root:
  python scripts/build_fulltext_index.py              all opinions found on this machine
  python scripts/build_fulltext_index.py --local      only docs/data/op, written into docs/data/optext (base ''), for a local test
  python scripts/build_fulltext_index.py --limit 2000 the first N documents (a quick check of the whole run)
  python scripts/build_fulltext_index.py --state      the state courts' opinions instead (site-data/state-court-index, data/raw/state_op/<court>/<year>/):
      the same files with LX_ for LT_, numbered court by court and by date so a search can be limited to one state;
      meta docs/data/statetext-meta.js (STATETEXT_META, with courts = {court: [first, end), state, level}); kind 2, loc = "<court>/<year>/<id>".
      The name and citation are indexed as part of the first paragraph, so a case is also found by its name.
  options: --workers N (default: CPU count - 1), --cap N, --out DIR, --base URL
Memory stays bounded: tokenizing runs in worker processes and postings go to bucket files on disk (TMP) before each bucket
is sorted and written. A full run reads several GB of text; expect tens of minutes.
"""
import argparse, base64, collections, glob, gzip, itertools, json, math, os, re, shutil, sys, time, unicodedata
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_check import is_garbled  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'docs', 'data')
RAW = os.path.join(ROOT, 'data', 'raw')
BASE = 'https://opinions.lexconstitutio.com/search/optext/'
K1, B = 1.2, 0.75
LEVELS = 31                 # impact levels 1..31
REFS = 3                    # places kept per (word, opinion)
DOCBLOCK = 256
COURT = {'ca1': '1st Cir.', 'ca2': '2d Cir.', 'ca3': '3d Cir.', 'ca4': '4th Cir.', 'ca5': '5th Cir.', 'ca6': '6th Cir.',
         'ca7': '7th Cir.', 'ca8': '8th Cir.', 'ca9': '9th Cir.', 'ca10': '10th Cir.', 'ca11': '11th Cir.',
         'cadc': 'D.C. Cir.', 'cafc': 'Fed. Cir.'}

# Words too common to help find an opinion. The browser drops the same words from a query (app-search-text.js STOP).
STOP = set('''a an and are as at be been but by for from had has have he her his i if in into is it its may might more must
no nor not of on or our shall should so such than that the their them then there these they this those to under upon was we
were which who whom will with would you your all any can could do does did him me my other same some only own very also
being every each made make much now out up what when where while how us said here there thus see id ibid supra infra
cf eg ie'''.split())
_MARKS = re.compile('[̀-ͯ]')
_POSS = re.compile(r"(?<=[a-z])['’]s\b")
_APOS = re.compile(r"['’]")
_TOK = re.compile(r'[a-z0-9]+')


def fold(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = _MARKS.sub('', s)
    return _APOS.sub('', _POSS.sub('', s))


def words(text):
    """Content words in order: lower case, accents folded, possessive 's dropped, one-letter tokens and STOP words left out.
    app-search-text.js tokenize() must split a query the same way (scripts/search_eval.js --ftcheck compares them)."""
    return [t for t in _TOK.findall(fold(text)) if (len(t) > 1 or t.isdigit()) and t not in STOP and len(t) <= 40]


def fnv(s):
    h = 0x811c9dc5
    for ch in s.encode('utf-8'):
        h ^= ch
        h = (h * 0x01000193) & 0xffffffff
    return h


def b36(n):
    if n < 36:
        return '0123456789abcdefghijklmnopqrstuvwxyz'[n]
    s = ''
    while n:
        n, r = divmod(n, 36)
        s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
    return s


def load(path, after='='):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index(after) + len(after):].rstrip().rstrip(';'))


def read_opinion(path):
    """The OPINIONS object inside a reader shard: window.OPINIONS["id"]={...};"""
    b = open(path, 'rb').read()
    s = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
    i = s.index('"]=') + 3
    return json.loads(s[i:].rstrip().rstrip(';'))


# ---------------------------------------------------------------- documents

def find_docs(local, limit):
    """[(path, title, meta, kind, loc, prior)] for every opinion file found."""
    CI = load(os.path.join(D, 'caseindex.js'))
    cases = {}
    for r in CI['n']:
        cid, name, cite, yr, vote, impact, flag = (list(r) + [0] * 7)[:7]
        imp = max(impact or 0, 3000) if (yr or 0) >= 2012 else (impact or 0)
        cases[cid] = (name, ' · '.join(x for x in ['Supreme Court', cite, str(yr or '')] if x), min(1.0, math.log10(imp + 1) / 5.4))
    docs = []
    files = sorted(glob.glob(os.path.join(D, 'op', '*.js')))
    if not local:
        have = {os.path.basename(f) for f in files}
        files += sorted(f for f in glob.glob(os.path.join(RAW, 'op_r2', '*.js')) if os.path.basename(f) not in have)
    for f in files:
        cid = os.path.basename(f)[:-3].replace('_', '/', 1)
        c = cases.get(cid)
        if c:
            docs.append((f, c[0], c[1], 0, cid, c[2]))
    if not local:
        ix = {}
        for fpath in glob.glob(os.path.join(D, 'circuit-index', '*.js')):
            s = open(fpath, encoding='utf-8').read()
            m = re.search(r'CIRCUIT_IX\["([a-z0-9]+)-(\d{4})"\]=', s)
            if not m:
                continue
            for e in json.loads(s[m.end():].rstrip().rstrip(';')):
                ix[(m.group(1), m.group(2), str(e['i']))] = e
        root = os.path.join(RAW, 'circuits', 'shards')
        for f in sorted(glob.glob(os.path.join(root, '*', '*', '*.js'))):
            court, year, cid = os.path.relpath(f, root).replace('\\', '/')[:-3].split('/')
            e = ix.get((court, year, cid))
            if not e:
                continue
            meta = ' · '.join(x for x in [COURT.get(court, court), e.get('c') or ('No. ' + e['no'] if e.get('no') else ''), (e.get('d') or year)] if x)
            docs.append((f, e.get('n') or 'Untitled opinion', meta, 1, '%s/%s/%s' % (court, year, cid), 0.25 if e.get('rv') else 0.1))
    if limit:
        docs = docs[:limit]
    return docs


def find_state_docs(limit):
    """The same for the state courts, court by court and by date, and {court: [first, end), state's name, level}"""
    D0 = load(os.path.join(D, 'state-courts.js'))['courts']
    by = collections.defaultdict(list)
    for f in glob.glob(os.path.join(ROOT, 'site-data', 'state-court-index', '*.js')):
        s = open(f, encoding='utf-8').read()
        by[os.path.basename(f).split('-')[0]] += json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
    docs, courts = [], {}
    for st in sorted(by):
        c, first = D0[st], len(docs)
        for e in sorted(by[st], key=lambda e: (e.get('d') or '', str(e['i']))):
            loc = '%s/%s/%s' % (st, (e.get('d') or '0000')[:4], e['i'])
            f = os.path.join(RAW, 'state_op', *loc.split('/')) + '.js'
            if not os.path.exists(f):
                continue
            meta = ' · '.join(x for x in [c['bb'], e.get('c') or ('No. ' + re.sub(r'^Nos?\.? ', '', e['no']) if e.get('no') else ''), e.get('d') or ''] if x)
            docs.append((f, e.get('n') or 'Untitled opinion', meta, 2, loc, min(1.0, math.log10((e.get('cb') or 0) + 1) / 2.5)))
        courts[st] = [first, len(docs), c['state'], 'app' if c.get('level') == 'app' else 'high']
    return (docs[:limit] if limit else docs), courts


def doc_units(path):
    """(text, ref) for every paragraph and footnote of every part of the opinion; ref is (part, para or ~footnote). A paragraph of an old
    scan that cannot be read (text_check.is_garbled) is left out, so searches do not land on it."""
    d = read_opinion(path)
    old = 'Caselaw Access' in str(d.get('src')) and 'Project' in str(d.get('src')) and re.match(r'\d+ U\.S\. ', str(d.get('cite')))
    for oi, o in enumerate(d.get('ops') or []):
        for pi, p in enumerate(o.get('p') or []):
            if p and p[0] and not (old and is_garbled(p[0])):
                yield p[0], (oi, pi)
        for fi, fn in enumerate(o.get('fn') or []):
            for q in fn[1] if len(fn) > 1 else []:
                if q and q[0]:
                    yield q[0], (oi, '~%d' % fi)


# ---------------------------------------------------------------- workers

_BI = None
_TMP, _NB, _BUCKET = '', 0, {}


def _init(bi, tmp, nb):
    global _BI, _TMP, _NB
    _BI, _TMP, _NB = bi, tmp, nb


def tokenize_doc(arg):
    """One opinion: its length and, per term, (tf, first places). Biwords only from the chosen set."""
    n, path, title = arg
    tf = collections.Counter()
    refs = {}
    dl = 0
    try:
        for text, ref in itertools.chain([(title, (0, 0))] if title else [], doc_units(path)):
            ws = words(text)
            dl += len(ws)
            prev = None
            for w in ws:
                tf[w] += 1
                r = refs.get(w)
                if r is None:
                    refs[w] = [ref]
                elif len(r) < REFS and r[-1] != ref:
                    r.append(ref)
                if prev is not None and _BI:
                    bw = prev + '_' + w
                    if bw in _BI:
                        tf[bw] += 1
                        r = refs.get(bw)
                        if r is None:
                            refs[bw] = [ref]
                        elif len(r) < REFS and r[-1] != ref:
                            r.append(ref)
                prev = w
    except Exception as e:
        return n, 0, None, repr(e)[:120]
    return n, dl, [(t, c, refs[t]) for t, c in tf.items()], None


def tokenize_block(args):
    """Many opinions: their postings go straight to this worker's own bucket files (<bucket>.<process>.tsv.gz), so the main process never
    holds them. (It used to collect them all; with 470,000 opinions they piled up faster than it could write and memory ran out.)
    Returns [(number, length, error)]."""
    done, buf = [], collections.defaultdict(list)
    for arg in args:
        n, dl, terms, err = tokenize_doc(arg)
        done.append((n, dl, err))
        for t, c, rs in terms or ():
            k = _BUCKET.get(t)
            if k is None:
                if len(_BUCKET) > 500_000:
                    _BUCKET.clear()
                k = _BUCKET[t] = fnv(t) % _NB
            buf[k].append('%s\t%d\t%d\t%s\n' % (t, n, c, '/'.join(enc_ref(r) for r in rs)))
    for k, lines in buf.items():
        with open(os.path.join(_TMP, str(k // 256), '%d.%d.tsv.gz' % (k, os.getpid())), 'ab') as f:
            f.write(gzip.compress(''.join(lines).encode('utf-8'), 1))
    return done


def sample_counts(arg):
    """For choosing phrases: the doc's distinct words and (when given) its distinct adjacent pairs of frequent words where
    at least one of the two is common enough that its own list will be cut."""
    path, freq, big = arg
    ws_all, pairs = set(), set()
    try:
        for text, _ in doc_units(path):
            ws = words(text)
            ws_all.update(ws)
            if freq is not None:
                for a, b in zip(ws, ws[1:]):
                    if a != b and a in freq and b in freq and (a in big or b in big):
                        pairs.add(a + '_' + b)
    except Exception:
        pass
    return ws_all, pairs


# ---------------------------------------------------------------- build

def enc_ref(ref):
    oi, p = ref
    s = ('~' + b36(int(p[1:]))) if isinstance(p, str) else b36(p)
    return s + ('_' + b36(oi) if oi else '')


def choose_phrases(docs, workers, cap, log):
    """Adjacent content-word pairs that are worth a term of their own: frequent in a sample, and made of words common
    enough that their own lists are cut (where a phrase helps most). At most MAXBI."""
    N = len(docs)
    step = max(1, N // 8000)
    sample = [d[0] for d in docs[::step]]
    S = len(sample)
    scale = N / S
    with Pool(workers) as pool:
        wdf = collections.Counter()
        for ws, _ in pool.imap_unordered(sample_counts, [(p, None, None) for p in sample], chunksize=16):
            wdf.update(ws)
        # pair candidates: both words in at least 1% of the sample (or 20 docs), one of them common enough to be cut
        freq = {w for w, c in wdf.items() if c >= max(20, S // 100)}
        big = {w for w in freq if wdf[w] * scale >= cap * 0.5}
        bdf = collections.Counter()
        # lossy counting (Manku & Motwani 2002): every 1000 docs drop pairs seen once, so memory stays bounded
        for i, (_, ps) in enumerate(pool.imap_unordered(sample_counts, [(p, freq, big) for p in sample], chunksize=16)):
            bdf.update(ps)
            if (i + 1) % 1000 == 0:
                bdf = collections.Counter({k: v for k, v in bdf.items() if v > 1})
    keep = []
    for bw, c in bdf.items():
        a, b = bw.split('_')
        if c * scale < 60 or c < 4:
            continue
        # the pair must be a collocation (it occurs more than chance would say) and one of its words must have a cut list
        expect = wdf[a] * wdf[b] / S
        if c < 1.5 * expect and c < 0.3 * min(wdf[a], wdf[b]):
            continue
        if max(wdf[a], wdf[b]) * scale < cap * 0.5:
            continue
        keep.append((c, bw))
    keep.sort(reverse=True)
    MAXBI = 250000
    log('phrases: sample %d docs, %d frequent words, %d pairs seen, %d kept' % (S, len(freq), len(bdf), min(len(keep), MAXBI)))
    return {bw for _, bw in keep[:MAXBI]}

_FIN = {}


def _init_fin(dls, avgdl, cap, tmp, out, pre):
    _FIN.update(norm=[K1 * (1 - B + B * dl / avgdl) for dl in dls], cap=cap, tmp=tmp, out=out, pre=pre)


def enc_docs(ns, N):
    """Every opinion number of a word (sorted), as f/<word>.js stores it."""
    gaps, prev = bytearray(), 0
    for n in ns:
        g = n - prev
        prev = n
        while g > 127:
            gaps.append(g & 127 | 128)
            g >>= 7
        gaps.append(g)
    size = (N + 7) // 8
    if len(gaps) <= size:
        return 'v' + base64.b64encode(gaps).decode()
    bits = bytearray(size)
    for n in ns:
        bits[n >> 3] |= 1 << (n & 7)
    return 'b' + base64.b64encode(bits).decode()


def finalize_bucket(k):
    """One hash bucket: impacts, sort by impact, cut at cap, encode, write p-<k>.js. Returns (terms, pairs, kept, bytes)."""
    norm, cap = _FIN['norm'], _FIN['cap']
    top = K1 + 1
    P = collections.defaultdict(list)
    for fp in sorted(glob.glob(os.path.join(glob.escape(_FIN['tmp']), str(k // 256), '%d.*.tsv.gz' % k))):
        with gzip.open(fp, 'rt', encoding='utf-8') as f:
            for line in f:
                t, n, c, rs = line.rstrip('\n').split('\t')
                n, c = int(n), int(c)
                w = c * top / (c + norm[n])                     # BM25 term weight without idf, 0..K1+1
                q = max(1, min(LEVELS, int(round(w / top * LEVELS))))
                P[t].append((q, n, rs))
    obj = {}
    nterms = npairs = kept = 0
    for t, L in P.items():
        df = len(L)
        nterms += 1
        npairs += df
        if df > cap:
            with open(os.path.join(_FIN['out'], 'f', t + '.js'), 'w', encoding='utf-8', newline='') as f:
                f.write('window.@_F=window.@_F||{};@_F[%s]=%s;'.replace('@', _FIN['pre']) % (json.dumps(t), json.dumps(enc_docs(sorted(x[1] for x in L), len(norm)))))
        L.sort(key=lambda x: (-x[0], x[1]))
        L = L[:cap]
        kept += len(L)
        groups, i = [], 0
        while i < len(L):
            q = L[i][0]
            j = i
            while j < len(L) and L[j][0] == q:
                j += 1
            seg = sorted(L[i:j], key=lambda x: x[1])
            prev, ents = 0, []
            for _, n, rs in seg:
                ents.append(b36(n - prev) + ('/' + rs if rs else ''))
                prev = n
            groups.append(b36(q) + ':' + ','.join(ents))
            i = j
        obj[t] = [df, ';'.join(groups)]
    s = 'window.@_P=window.@_P||{};@_P[%d]=%s;'.replace('@', _FIN['pre']) % (k, json.dumps(obj, ensure_ascii=False, separators=(',', ':')))
    with open(os.path.join(_FIN['out'], 'p-%d.js' % k), 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    return nterms, npairs, kept, len(s.encode('utf-8'))


def clear_out(out):
    """Empty the output folder of this script's own files only (p-<n>.js, d-<n>.js); refuse a folder holding anything else."""
    os.makedirs(out, exist_ok=True)
    mine = re.compile(r'^[pd]-\d+\.js$')
    full = os.path.join(out, 'f')
    shutil.rmtree(os.path.join(out, 'w'), ignore_errors=True)      # the word list of build_optext_vocab.py --state
    other = [f for f in os.listdir(out) if f != 'f' and not mine.match(f)] + [f for f in (os.listdir(full) if os.path.isdir(full) else []) if not f.endswith('.js')]
    if other:
        sys.exit('%s holds other files (%s ...); choose another --out' % (out, other[0]))
    shutil.rmtree(full, ignore_errors=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    os.makedirs(full)


def write_recent(name, var, base, dates):
    """docs/data/<name>.js, in base 36: {base, y: "<opinions>.<year>,...", from, d: "<gap>.<days>,..."}. y is the year of every
    opinion, as runs of opinions from the same year. d is the opinions of the year before the newest one: the gap from the
    opinion before, and the days since `from`. A search limited to recent months reads these numbers instead of every
    match's row, and a followed search (docs/app-follow-search.js) finds what is new. dates: 'YYYY-MM-DD' or '' for each opinion,
    or 'YYYY' for the Supreme Court's, which count as `from` when their year reaches it."""
    from datetime import date, timedelta
    day = lambda s: date(*map(int, s.split('-')))
    start = max(d for d in dates if len(d) == 10 and d <= time.strftime('%Y-%m-%d'))
    start = day(start) - timedelta(days=365)
    out, last, runs = [], 0, []
    for d in dates:
        if runs and runs[-1][1] == d[:4]:
            runs[-1][0] += 1
        else:
            runs.append([1, d[:4]])
    for n, d in enumerate(dates):
        if d and d >= start.isoformat()[:len(d)]:
            out.append(b36(n - last) + '.' + b36((day(d) - start).days if len(d) == 10 else 0))
            last = n
    with open(os.path.join(D, name), 'w', encoding='utf-8', newline='') as f:
        f.write('window.%s=%s;' % (var, json.dumps({'base': base, 'y': ','.join(b36(n) + '.' + b36(int(y or 0)) for n, y in runs), 'from': start.isoformat(), 'd': ','.join(out)}, separators=(',', ':'))))
    return len(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--state', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument('--cap', type=int, default=0, help='opinions kept per word (default: 2500, or N/8 for small corpora)')
    ap.add_argument('--out', default='')
    ap.add_argument('--base', default=None)
    a = ap.parse_args()
    pre = 'LX' if a.state else 'LT'
    t0 = time.time()

    def log(*x):
        print('[%5.0fs]' % (time.time() - t0), *x, flush=True)

    out = a.out or (os.path.join(D, 'optext') if a.local else os.path.join(RAW, 'statetext' if a.state else 'optext'))
    base = a.base if a.base is not None else ('' if a.local else BASE)
    clear_out(out)                      # checked first, so a wrong --out stops before any work
    docs, courts = find_state_docs(a.limit) if a.state else (find_docs(a.local, a.limit), None)
    N = len(docs)
    if not N:
        sys.exit('no opinion files found (run from the repo root)')
    cap = a.cap or (2500 if N > 20000 else max(50, N // 8))
    nb = 64
    while nb < 8192 and N * 6 > nb * 64:       # about 6 KB of postings per document before the cut; ~64 KB a file
        nb *= 2
    log('documents: %d (%d Supreme Court, %d courts of appeals); cap %d; %d shards; %d workers'
        % (N, sum(1 for d in docs if d[3] == 0), sum(1 for d in docs if d[3] == 1), cap, nb, a.workers))

    bi = choose_phrases(docs, a.workers, cap, log)

    tmp = os.path.join(RAW, 'statetext_tmp' if a.state else 'optext_tmp')
    shutil.rmtree(tmp, ignore_errors=True)
    for k in range(0, nb, 256):         # 256 buckets a folder, so listing one bucket's files stays quick
        os.makedirs(os.path.join(tmp, str(k // 256)))
    dls = [0] * N
    errors = seen = 0
    size = 2000 if N > 50000 else 250
    jobs = [(n, d[0], d[1] + ', ' + d[2] if a.state else '') for n, d in enumerate(docs)]
    with Pool(a.workers, initializer=_init, initargs=(bi, tmp, nb)) as pool:
        for done in pool.imap_unordered(tokenize_block, (jobs[i:i + size] for i in range(0, N, size))):
            for n, dl, err in done:
                if err:
                    errors += 1
                    if errors <= 10:
                        log('skipped', docs[n][4], err)
                dls[n] = dl
            seen += len(done)
            if seen % 10000 < size:
                log('tokenized %d/%d' % (seen, N))
    avgdl = sum(dls) / max(1, sum(1 for x in dls if x))
    log('tokenized all; avg length %.0f words; %d skipped' % (avgdl, errors))

    clear_out(out)
    nterms = npairs = kept = nbytes = big = 0
    with Pool(a.workers, initializer=_init_fin, initargs=(dls, avgdl, cap, tmp, out, pre)) as pool:
        for r in pool.imap_unordered(finalize_bucket, range(nb), chunksize=4):
            nterms += r[0]; npairs += r[1]; kept += r[2]; nbytes += r[3]; big = max(big, r[3])
    shutil.rmtree(tmp, ignore_errors=True)
    log('postings: %d terms, %d pairs, %d kept after the cut; %.1f MB in %d files (largest %d KB)'
        % (nterms, npairs, kept, nbytes / 1e6, nb, big // 1000))

    dbytes = 0
    for blk in range(0, N, DOCBLOCK):
        rows = [[d[1], d[2], d[3], d[4], round(d[5], 3)] for d in docs[blk:blk + DOCBLOCK]]
        s = 'window.@_D=window.@_D||{};@_D[%d]=%s;'.replace('@', pre) % (blk // DOCBLOCK, json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
        with open(os.path.join(out, 'd-%d.js' % (blk // DOCBLOCK)), 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        dbytes += len(s)
    meta = {'v': 1, 'N': N, 'avgdl': round(avgdl, 1), 'cap': cap, 'shards': nb, 'block': DOCBLOCK, 'levels': LEVELS,
            'k1': K1, 'b': B, 'base': base, 'cbase': 'https://opinions.lexconstitutio.com/circuit/op/', 'built': time.strftime('%Y-%m-%d'), 'full': 1,
            'counts': {'scotus': sum(1 for d in docs if d[3] == 0), 'circuit': sum(1 for d in docs if d[3] == 1), 'phrases': len(bi)}}
    # the courts of appeals stand court by court: {court: [first, end)}, for searches of one circuit and circuit by circuit
    for n, d in enumerate(docs):
        if d[3] == 1:
            meta.setdefault('circuits', {}).setdefault(d[4].split('/')[0], [n, n])[1] = n + 1
    if a.state:
        meta['cbase'], meta['courts'], meta['counts'] = 'https://opinions.lexconstitutio.com/state/op/', courts, {'state': N, 'phrases': len(bi)}
    name, var = ('statetext-meta.js', 'STATETEXT_META') if a.state else ('optext-meta.js', 'OPTEXT_META')
    with open(os.path.join(D, name), 'w', encoding='utf-8', newline='') as f:
        f.write('window.' + var + '=' + json.dumps(meta, separators=(',', ':')) + ';')
    iso = [re.search(r'\b(\d{4}(?:-\d\d-\d\d)?)$', d[2]) for d in docs]
    write_recent(name.replace('meta', 'recent'), var.replace('META', 'RECENT'), base, [m.group(1) if m else '' for m in iso])
    log('documents table %.1f MB; wrote docs/data/%s; done' % (dbytes / 1e6, name))


if __name__ == '__main__':
    main()
