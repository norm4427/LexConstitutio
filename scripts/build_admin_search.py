"""One search over administrative law (#/code/admin, docs/app-admin-search.js): six word indexes over the records that
scripts/admin_corpus.py gathers, in the format and with the ranking of the opinion search (build_fulltext_index.py,
app-search-text.js rank()). One index per collection, so a big collection can't crowd a small one out of a common word's list.

  dec    agency decisions: full text (immigration, federal jobs, workplace safety, environment, patents), GAO's digests
  nlrb   labor board decisions: names, citations and case numbers
  cfr    every section of the Code of Federal Regulations
  regs   every section of the state codes on the site
  rules  final and proposed rules since 1994: title, summary, agencies, citation, RIN, docket, CFR parts
  docs   agency guidance and presidential documents

Inside an index the records of one kind ("bia", "nv", "R") stand together, oldest first where they have dates, so a filter
by kind or year is a range of record numbers (meta "ranges" and "years").

Output (data/raw/admin/out/x/<index>/):
  p-<n>.json   {"word": [records with it, "postings"]}; postings as in build_fulltext_index.py: impact groups, highest first,
               "<impact b36>:<record delta b36>[/<paragraph b36>...],..."; paragraphs only in "dec"
  d-<n>.json   64 records a file: [title, kind, id, date, citation, prior, courts citing it, other text]
               other text: rules and docs, the summary (420 characters); cfr, the part's heading; regs, [chapter, page, chapter heading]
and x/meta.json {index: {N, avgdl, cap, shards, block, levels, k1, b, ranges, years}}. prior (0-1) grows with the court decisions that
cite the record (counts.json of build_admin_cites.py, so run that first).

    python scripts/build_admin_search.py [dec nlrb cfr regs rules docs]
"""
import collections, glob, json, math, os, re, shutil, sys, time
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import admin_corpus as A                                                    # noqa: E402
from build_fulltext_index import words, fnv, b36, LEVELS, REFS, K1, B       # noqa: E402

OUT = os.path.join(A.RAW, 'out', 'x')
TMP = os.path.join(A.RAW, 'tmp')       # a folder per index
BLOCK = 64
CAP = 6000
SHARDS = {'dec': 2048, 'nlrb': 256, 'cfr': 2048, 'regs': 2048, 'rules': 1024, 'docs': 256}
PARTS = 64          # temporary files the words are split over
AGENCY = {'bia': 'I&N Dec.', 'eab': 'E.A.D.'}
COUNTS = None


def prior(key):
    """(0 to 1, court decisions citing it)"""
    global COUNTS
    if COUNTS is None:
        p = os.path.join(A.RAW, 'out', 'cites', 'counts.json')
        COUNTS = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    c, a, _ = COUNTS.get(key, (0, 0, 0))
    return round(min(1.0, math.log10(c + a / 4 + 1) / 3), 2), c


# ---------------------------------------------------------------- the records: (kind, date, row, heading words, [paragraphs])
def agency_part(job):
    s, vol = job
    out = []
    for r, T in A.agency_docs(s, vol):
        cite = r[13] if len(r) > 13 and r[13] else re.sub(r'^(\d+)-(\d+)[a-z]?$', lambda m: f'{m.group(1)} {AGENCY.get(s, "")} {m.group(2)}', r[0])
        date = (r[10] if len(r) > 10 else '') or str(r[3])
        paras = [A.flat(x[1]) if x[0] != 'row' else ' '.join(map(str, x[1])) for x in T['p']] if T else []
        if T:
            paras += [A.flat(x) if isinstance(x, list) else str(x) for x in T.get('f') or []]
        notes = ' '.join(r[6])
        out.append((s, date, [r[1], s, r[0], date, cite, *prior(f'ag/{s}/{r[0]}'), notes[:420] or (' '.join(paras[4:7])[:300] if not T else '')],
                    f'{r[1]} {cite} {r[4] or ""} {notes}', paras))
    return out


def gao_part(y):
    out = []
    for r in A.read(f'agency/gao/{y}.js'):
        dig = re.sub(r'<[^>]+>', ' ', r[7] or '')
        out.append(('gao', r[3], [r[2], 'gao', r[0], r[3], ', '.join(r[1][:2]), *prior('ag/gao/' + r[0]), dig[:420]], f'{r[2]} {" ".join(r[1])}', [dig]))
    return out


def nlrb_part(vols):
    F, out = A.read('agency/nlrb/find.json'), []
    for v in vols:
        for r in F[v]:
            num = r[0].startswith('No. ')
            i = f'{v}-{"n" if num else ""}{r[0].replace("No. ", "")}'
            cite = f'{v} NLRB {r[0]}'
            out.append(('nlrb', r[1] or '', [r[2], 'nlrb', i, r[1], cite, *prior('ag/nlrb/' + i), [r[3][:3], r[4]]], f'{r[2]} {cite} {" ".join(r[3])}', []))
    return out


def cfr_part(parts):
    out = []
    for t, p, ph, s, h, paras in A.cfr_sections(parts):
        cite = f'{t} CFR § {s}' if s else f'{t} CFR Part {p}'
        if not s and not paras:
            continue
        out.append((t, '', [h.rstrip('.') or ph, t, s or p, '', cite, *prior(f'cfr/{t}/{p}'), [p, ph]], f'{h} {cite} {ph}', paras))
    return out


def regs_part(st):
    I = A.state_index()[st]
    return [(st, '', [h, st, s, '', f'{I["cite"]} {I["sec"]}{s}', 0, 0, [c, pg, ch]], f'{h} {h} {I["state"]} {s} {ch}', paras)
            for st, c, ch, s, h, pg, paras in A.reg_sections(st)]


def rules_part(y):
    out = []
    for d in A.read(f'fr/{y}.json') if os.path.exists(A.path(f'fr/{y}.json')) else []:
        k = 'P' if d['type'] == 'Proposed Rule' else 'R'
        parts = sorted({(c['title'], str(c['part'])) for c in d['cfr_references'] or [] if c.get('title') and c.get('part')})
        ag = [a.get('name') or a.get('raw_name') or '' for a in d['agencies'] or []]
        rins = [r for r in d['regulation_id_numbers'] or [] if re.match(r'\d{4}-[A-Z]{2}\d\d$', r)]
        dockets = [str(x) for x in d['docket_ids'] or []][:6]
        text = ' '.join((d['abstract'] or '').split())
        out.append((k, d['publication_date'], [d['title'] or 'Untitled', k, d['document_number'], d['publication_date'], d['citation'] or '', *prior('fr/' + d['document_number']),
                    [text[:420], ag[-1:] and ag[-1], [f'{t}/{p}' for t, p in parts[:4]], rins[:1], (d['action'] or '')[:80]]],
                    ' '.join([d['title'] or '', d['title'] or '', d['citation'] or '', *ag, *rins, *dockets, *(f'{t} CFR {p}' for t, p in parts[:12])]), [text]))
    return out


def docs_part(kind):
    out = []
    if kind == 'g':
        I, text = A.guidance()
        for r in I['rows']:
            t = text.get(r[0]) or ['', '', []]
            ag = I['agencies'][r[2]][0]
            out.append(('g', r[3], [r[1], 'g', r[0], r[3], r[7] or '', *prior('fr/' + r[0]), [(t[0] or '')[:420], ag, r[4], r[5], r[6]]],
                        f'{r[1]} {r[1]} {ag} {r[7]} {I["kinds"][r[4]]}', [t[0] or '', t[1] or '']))
    else:
        label = {'eo': 'Executive Order', 'proc': 'Proclamation', 'memo': 'Memorandum', 'notice': 'Notice', 'det': 'Determination', 'order': 'Presidential Order'}
        for y in A.read('pres/index.js')['pres']:
            for r in A.read(f'pres/{y}.js'):
                name = f'{label.get(r[1], "Presidential document")} {r[2] or ""}'.strip()
                who = r[7].replace('-', ' ')
                out.append(('p', r[5], [r[3], 'p', r[0], r[5], r[6] or '', *prior('fr/' + r[0]), ['', name, r[1], r[2] or '', who]], f'{r[3]} {r[3]} {name} E.O. {r[6]} {who}', []))
    return out


def jobs(ix):
    if ix == 'dec':
        return [(agency_part, (s, v)) for s in A.sets() for v in A.volumes(s)] + [(gao_part, y) for y in A.read('agency/gao/index.js')['gao']['years']]
    if ix == 'nlrb':
        v = sorted(A.read('agency/nlrb/find.json'), key=int)
        return [(nlrb_part, v[i:i + 50]) for i in range(0, len(v), 50)]
    if ix == 'cfr':
        L = A.cfr_parts()
        return [(cfr_part, L[i:i + 80]) for i in range(0, len(L), 80)]
    if ix == 'regs':
        return [(regs_part, st) for st in A.state_index()]
    if ix == 'rules':
        return [(rules_part, y) for y in range(A.FIRST, time.gmtime().tm_year + 1)]
    return [(docs_part, k) for k in 'gp']


# ---------------------------------------------------------------- pass 1: records and their words, split over temporary files
def gather(job):
    """write one part's records and words; the words are numbered within the part"""
    ix, n, (f, arg) = job
    docs = f(arg)
    docs.sort(key=lambda d: (d[0], d[1]))
    rows, dls = [], []
    outs = [[] for _ in range(PARTS)]
    for i, (kind, date, row, head, paras) in enumerate(docs):
        tf, refs, dl = collections.Counter(), {}, 0
        for ref, text in [(None, head)] + list(enumerate(paras)):
            ws = words(text)
            dl += len(ws)
            prev = None
            for w in ws:
                for term in (w, prev + '_' + w) if prev is not None and PAIRS and prev + '_' + w in PAIRS else (w,):
                    tf[term] += 1
                    if ix == 'dec' and ref is not None:
                        r = refs.setdefault(term, [])
                        if len(r) < REFS and (not r or r[-1] != ref):
                            r.append(ref)
                prev = w
        dls.append(dl)
        rows.append((kind, date[:4], row))
        for w, c in tf.items():
            outs[fnv(w) % PARTS].append(f'{w}\t{i}\t{c}\t{"/".join(b36(r) for r in refs.get(w, ()))}\n')
    for k, L in enumerate(outs):
        with open(os.path.join(TMP, ix, f'{n}.{k}'), 'w', encoding='utf-8') as g:
            g.writelines(L)
    with open(os.path.join(TMP, ix, f'{n}.rows'), 'w', encoding='utf-8') as g:
        json.dump([rows, dls], g)
    return n, len(rows)


PAIRS = None


def init(pairs):
    global PAIRS
    PAIRS = pairs


def count_pairs(job):
    """words and neighbouring pairs in a tenth of a part's records, to choose the phrases that get lists of their own"""
    f, arg = job
    w1, w2, n = collections.Counter(), collections.Counter(), 0
    for i, d in enumerate(f(arg)):
        if i % 10:
            continue
        n += 1
        ws = words(d[3] + ' ' + ' '.join(d[4])[:20000])
        w1.update(set(ws))
        w2.update({a + '_' + b for a, b in zip(ws, ws[1:]) if a != b})
    return n, w1, collections.Counter({k: c for k, c in w2.items() if c > 1})


def phrases(ix, pool):
    N, w1, w2 = 0, collections.Counter(), collections.Counter()
    for n, a, b in pool.imap_unordered(count_pairs, jobs(ix)):
        N += n
        w1 += a
        w2 += b
    big = {w for w, c in w1.items() if c * 10 >= CAP * 0.5}
    keep = []
    for k, c in w2.items():
        a, b = k.split('_')
        if c >= 8 and (a in big or b in big) and (c > 1.5 * w1[a] * w1[b] / max(1, N) or c > 0.3 * min(w1[a], w1[b])):
            keep.append((c, k))
    return {k for _, k in sorted(keep, reverse=True)[:40000]}


# ---------------------------------------------------------------- pass 2: the posting files
def finish(job):
    ix, k, base, norm, order = job
    P = collections.defaultdict(list)
    for n, first in enumerate(base):
        f = os.path.join(TMP, ix, f'{n}.{k}')
        with open(f, encoding='utf-8') as g:
            for line in g:
                w, i, c, r = line.rstrip('\n').split('\t')
                P[w].append((order[first + int(i)], int(c), r))
        os.remove(f)
    top, files, kept = K1 + 1, collections.defaultdict(dict), 0
    for w, L in P.items():
        rows = sorted(((max(1, min(LEVELS, round(c / (c + norm[d]) * LEVELS))), d, r) for d, c, r in L), key=lambda x: (-x[0], x[1]))[:CAP]
        kept += len(rows)
        groups, i = [], 0
        while i < len(rows):
            j = i
            while j < len(rows) and rows[j][0] == rows[i][0]:
                j += 1
            prev, ents = 0, []
            for _, d, r in rows[i:j]:
                ents.append(b36(d - prev) + ('/' + r if r else ''))
                prev = d
            groups.append(b36(rows[i][0]) + ':' + ','.join(ents))
            i = j
        files[fnv(w) % SHARDS[ix]][w] = [len(L), ';'.join(groups)]
    # a shard number modulo PARTS is the part number, because PARTS divides SHARDS: each shard is written once
    for s in range(k, SHARDS[ix], PARTS):
        with open(os.path.join(OUT, ix, f'p-{s}.json'), 'w', encoding='utf-8') as g:
            json.dump(files.get(s, {}), g, ensure_ascii=False, separators=(',', ':'))
    return kept


def build(ix):
    t0 = time.time()
    tmp = os.path.join(TMP, ix)
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(os.path.join(OUT, ix), ignore_errors=True)
    os.makedirs(tmp)
    os.makedirs(os.path.join(OUT, ix))
    J = jobs(ix)
    with Pool(os.cpu_count() or 2) as pool:
        pairs = phrases(ix, pool)
    with Pool(os.cpu_count() or 2, init, (pairs,)) as pool:
        sizes = dict(pool.imap_unordered(gather, [(ix, n, j) for n, j in enumerate(J)]))
        base, rows, dls = [], [], []
        for n in range(len(J)):
            base.append(len(rows))
            with open(os.path.join(TMP, ix, f'{n}.rows'), encoding='utf-8') as g:
                r, d = json.load(g)
            rows += r
            dls += d
        N = len(rows)
        assert N == sum(sizes.values())
        # records of one kind together, oldest first (parts are read in time order, so equal years keep their order)
        perm = sorted(range(N), key=lambda i: (rows[i][0], rows[i][1], rows[i][2][3], i))
        order = [0] * N
        for new, old in enumerate(perm):
            order[old] = new
        rows = [rows[i] for i in perm]
        avg = sum(dls) / max(1, N)
        norm = [K1 * (1 - B + B * dls[i] / avg) for i in perm]
        kept = sum(pool.imap_unordered(finish, [(ix, k, base, norm, order) for k in range(PARTS)]))
    ranges, years = {}, {}
    for i, (kind, y, _) in enumerate(rows):
        ranges.setdefault(kind, [i, i])[1] = i + 1
        if y:
            Y = years.setdefault(kind, [])
            if not Y or Y[-1][0] != int(y):
                Y.append([int(y), i])
    for b in range(0, N, BLOCK):
        with open(os.path.join(OUT, ix, f'd-{b // BLOCK}.json'), 'w', encoding='utf-8') as g:
            json.dump([r[2] for r in rows[b:b + BLOCK]], g, ensure_ascii=False, separators=(',', ':'))
    size = sum(os.path.getsize(f) for f in glob.glob(os.path.join(OUT, ix, '*.json')))
    shutil.rmtree(tmp)
    print(f'{ix}: {N} records in {len(ranges)} kinds, average {avg:.0f} words, {len(pairs)} phrases, {kept} postings, {size / 1e6:.0f} MB; {time.time() - t0:.0f}s', flush=True)
    return {'N': N, 'avgdl': round(avg, 1), 'cap': CAP, 'shards': SHARDS[ix], 'block': BLOCK, 'levels': LEVELS, 'k1': K1, 'b': B, 'ranges': ranges, 'years': years}


def main():
    want = sys.argv[1:] or list(SHARDS)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, 'meta.json')
    meta = json.load(open(p, encoding='utf-8')) if os.path.exists(p) and sys.argv[1:] else {}
    for ix in want:
        meta[ix] = build(ix)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(meta, f, separators=(',', ':'))


if __name__ == '__main__':
    main()
