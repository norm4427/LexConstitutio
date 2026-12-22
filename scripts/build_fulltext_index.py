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
  docs/data/optext-meta.js  window.OPTEXT_META = {v, N, avgdl, cap, shards, block, base, cbase, built, counts}
Upload: python scripts/r2_opinions_sync.py search   (data/raw/optext -> r2:opinions/search/optext/, gzip-encoded)

Run from the repo root:
  python scripts/build_fulltext_index.py              all opinions found on this machine
  python scripts/build_fulltext_index.py --local      only docs/data/op, written into docs/data/optext (base ''), for a local test
  python scripts/build_fulltext_index.py --limit 2000 the first N documents (a quick check of the whole run)
  options: --workers N (default: CPU count - 1), --cap N, --out DIR, --base URL
Memory stays bounded: tokenizing runs in worker processes and postings go to bucket files on disk (TMP) before each bucket
is sorted and written. A full run reads several GB of text; expect tens of minutes.
"""
import argparse, base64, collections, glob, gzip, json, math, os, re, shutil, sys, time, unicodedata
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
    s = open(path, encoding='utf-8').read()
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


def _init(bi):
    global _BI
    _BI = bi


def tokenize_doc(arg):
    """One opinion: its length and, per term, (tf, first places). Biwords only from the chosen set."""
    n, path = arg
    tf = collections.Counter()
    refs = {}
    dl = 0
    try:
        for text, ref in doc_units(path):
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


def _init_fin(dls, avgdl, cap, tmp, out):
    _FIN.update(norm=[K1 * (1 - B + B * dl / avgdl) for dl in dls], cap=cap, tmp=tmp, out=out)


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
    fp = os.path.join(_FIN['tmp'], '%d.tsv.gz' % k)
    if os.path.exists(fp):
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
                f.write('window.LT_F=window.LT_F||{};LT_F[%s]=%s;' % (json.dumps(t), json.dumps(enc_docs(sorted(x[1] for x in L), len(norm)))))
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
    s = 'window.LT_P=window.LT_P||{};LT_P[%d]=%s;' % (k, json.dumps(obj, ensure_ascii=False, separators=(',', ':')))
    with open(os.path.join(_FIN['out'], 'p-%d.js' % k), 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    return nterms, npairs, kept, len(s.encode('utf-8'))


def clear_out(out):
    """Empty the output folder of this script's own files only (p-<n>.js, d-<n>.js); refuse a folder holding anything else."""
    os.makedirs(out, exist_ok=True)
    mine = re.compile(r'^[pd]-\d+\.js$')
    full = os.path.join(out, 'f')
    other = [f for f in os.listdir(out) if f != 'f' and not mine.match(f)] + [f for f in (os.listdir(full) if os.path.isdir(full) else []) if not f.endswith('.js')]
    if other:
        sys.exit('%s holds other files (%s ...); choose another --out' % (out, other[0]))
    shutil.rmtree(full, ignore_errors=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    os.makedirs(full)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument('--cap', type=int, default=0, help='opinions kept per word (default: 2500, or N/8 for small corpora)')
    ap.add_argument('--out', default='')
    ap.add_argument('--base', default=None)
    a = ap.parse_args()
    t0 = time.time()

    def log(*x):
        print('[%5.0fs]' % (time.time() - t0), *x, flush=True)

    out = a.out or (os.path.join(D, 'optext') if a.local else os.path.join(RAW, 'optext'))
    base = a.base if a.base is not None else ('' if a.local else BASE)
    clear_out(out)                      # checked first, so a wrong --out stops before any work
    docs = find_docs(a.local, a.limit)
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

    tmp = os.path.join(RAW, 'optext_tmp')
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    buf = collections.defaultdict(list)
    nbuf = 0
    dls = [0] * N
    errors = 0

    def flush():
        nonlocal nbuf
        for k, lines in buf.items():
            with gzip.open(os.path.join(tmp, '%d.tsv.gz' % k), 'at', encoding='utf-8', compresslevel=1, newline='\n') as f:
                f.write(''.join(lines))
        buf.clear()
        nbuf = 0

    with Pool(a.workers, initializer=_init, initargs=(bi,)) as pool:
        for i, (n, dl, terms, err) in enumerate(pool.imap_unordered(tokenize_doc, [(n, d[0]) for n, d in enumerate(docs)], chunksize=8)):
            if err:
                errors += 1
                if errors <= 10:
                    log('skipped', docs[n][4], err)
                continue
            dls[n] = dl
            for t, c, rs in terms:
                buf[fnv(t) % nb].append('%s\t%d\t%d\t%s\n' % (t, n, c, '/'.join(enc_ref(r) for r in rs)))
            nbuf += len(terms)
            if nbuf > 1_500_000:
                flush()
            if (i + 1) % 5000 == 0:
                log('tokenized %d/%d' % (i + 1, N))
    flush()
    avgdl = sum(dls) / max(1, sum(1 for x in dls if x))
    log('tokenized all; avg length %.0f words; %d skipped' % (avgdl, errors))

    clear_out(out)
    nterms = npairs = kept = nbytes = big = 0
    with Pool(a.workers, initializer=_init_fin, initargs=(dls, avgdl, cap, tmp, out)) as pool:
        for r in pool.imap_unordered(finalize_bucket, range(nb), chunksize=4):
            nterms += r[0]; npairs += r[1]; kept += r[2]; nbytes += r[3]; big = max(big, r[3])
    shutil.rmtree(tmp, ignore_errors=True)
    log('postings: %d terms, %d pairs, %d kept after the cut; %.1f MB in %d files (largest %d KB)'
        % (nterms, npairs, kept, nbytes / 1e6, nb, big // 1000))

    dbytes = 0
    for blk in range(0, N, DOCBLOCK):
        rows = [[d[1], d[2], d[3], d[4], round(d[5], 3)] for d in docs[blk:blk + DOCBLOCK]]
        s = 'window.LT_D=window.LT_D||{};LT_D[%d]=%s;' % (blk // DOCBLOCK, json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
        with open(os.path.join(out, 'd-%d.js' % (blk // DOCBLOCK)), 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        dbytes += len(s)
    meta = {'v': 1, 'N': N, 'avgdl': round(avgdl, 1), 'cap': cap, 'shards': nb, 'block': DOCBLOCK, 'levels': LEVELS,
            'k1': K1, 'b': B, 'base': base, 'cbase': 'https://opinions.lexconstitutio.com/circuit/op/', 'built': time.strftime('%Y-%m-%d'), 'full': 1,
            'counts': {'scotus': sum(1 for d in docs if d[3] == 0), 'circuit': sum(1 for d in docs if d[3] == 1), 'phrases': len(bi)}}
    with open(os.path.join(D, 'optext-meta.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.OPTEXT_META=' + json.dumps(meta, separators=(',', ':')) + ';')
    log('documents table %.1f MB; wrote docs/data/optext-meta.js; done' % (dbytes / 1e6))


if __name__ == '__main__':
    main()
