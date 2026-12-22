"""Meaning-based ("semantic") vectors for the research assistant's passages (docs/data/rs/), used by docs/app-assistant.js
when "Match by meaning" is on.

Model: bge-small-en-v1.5 (BAAI, MIT licence), the quantised ONNX copy vendored in site-data/models/bge-small-en-v1.5/
(Xenova conversion, pinned revision in REVISION); the browser runs the same file with transformers.js, so query and passage
vectors match. CLS pooling, normalised. Runs on the CPU (onnxruntime), 8 threads, so the GPU jobs are untouched.

    python scripts/build_research_vectors.py --embed     embed every passage (resumable; cache in data/raw/research/)
    python scripts/build_research_vectors.py --pack      PCA to DIM dimensions, int8, write docs/data/rs/v-*.bin + vec.js
    python scripts/build_research_vectors.py --update D  after a small rebuild of the index: D is a checkout from before it (git worktree
                                                         add D origin/main). Passages whose text did not change keep their packed
                                                         vector; only the rest are embedded, with the same projection. Minutes, not hours
    python scripts/build_research_vectors.py --eval      hybrid ranking on scripts/research_questions.json

Run --embed and --pack after build_research_index.py (passage ids change when the index is rebuilt; --embed notices and
starts over). Needs: pip install onnxruntime "tokenizers<1" numpy
"""
import glob, hashlib, json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_research_index as B

ROOT = B.ROOT
RS = B.OUT
MODEL = os.path.join(ROOT, 'site-data', 'models', 'bge-small-en-v1.5')
CACHE = os.path.join(ROOT, 'data', 'raw', 'research')
MAXLEN = 256
DIM = int(os.environ.get("RS_DIM", "128"))
SHARD = 8192            # passages per vector file
QPREFIX = 'Represent this sentence for searching relevant passages: '


def session():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    so = ort.SessionOptions()
    so.intra_op_num_threads = min(8, os.cpu_count() or 8)
    so.inter_op_num_threads = 1
    sess = ort.InferenceSession(os.path.join(MODEL, 'onnx', 'model_quantized.onnx'), so, providers=['CPUExecutionProvider'])
    tk = Tokenizer.from_file(os.path.join(MODEL, 'tokenizer.json'))
    tk.enable_truncation(MAXLEN)
    tk.enable_padding()
    names = [i.name for i in sess.get_inputs()]
    def embed(texts):
        enc = tk.encode_batch(texts)
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {'input_ids': ids, 'attention_mask': mask}
        if 'token_type_ids' in names:
            feed['token_type_ids'] = np.zeros_like(ids)
        out = sess.run(None, feed)[0][:, 0, :]
        return out / np.linalg.norm(out, axis=1, keepdims=True)
    return embed


def passages(RS=RS, D=B.D):
    """(title + text) per passage, in passage order, as the index stores them"""
    m = B.load(os.path.join(RS, 'meta.js'))
    ci = {r[0]: r for r in B.load(os.path.join(D, 'caseindex.js'))['n']}
    arts = {a['id']: a for a in B.load(os.path.join(D, '..', '..', 'site-data', 'articles', 'articles.js'))['articles']}
    texts = []
    for k in range((m['n'] + m['per'] - 1) // m['per']):
        s = open(os.path.join(RS, 't-%d.js' % k), encoding='utf-8').read()
        texts += json.loads(s[s.index('=', s.index('RST[')) + 1:].rstrip().rstrip(';'))
    out = []
    for kind, rows in m['G'].items():
        for r in rows:
            if kind == 'c':
                c = ci.get(r[0])
                title = c[1] if c else ''
            elif kind == 'a':
                a = arts.get(r[0], {})
                title = a.get('t', '')
            else:
                title = r[1]
            for _ in range(r[-1]):
                i = len(out)
                t = texts[i]
                if t == '' and kind == 'a':
                    a = arts.get(r[0], {})
                    t = a.get('ab') or ''
                out.append((B.strip_tags(title) + '. ' + B.strip_tags(t))[:2000])
    assert len(out) == m['n'], (len(out), m['n'])
    return out, m


def sig(texts):
    return hashlib.sha1('\n'.join(texts).encode('utf-8')).hexdigest()[:16]


def embed_all():
    texts, m = passages()
    os.makedirs(CACHE, exist_ok=True)
    s = sig(texts)
    stamp = os.path.join(CACHE, 'SIG')
    if not os.path.exists(stamp) or open(stamp).read().strip() != s:
        for f in glob.glob(os.path.join(CACHE, 'vec-*.npy')):
            os.remove(f)
        open(stamp, 'w').write(s)
    embed = session()
    CH = 2048
    t0 = time.time()
    done = 0
    for c0 in range(0, len(texts), CH):
        f = os.path.join(CACHE, 'vec-%06d.npy' % c0)
        if os.path.exists(f):
            continue
        chunk = texts[c0:c0 + CH]
        order = sorted(range(len(chunk)), key=lambda i: len(chunk[i]))
        vecs = np.zeros((len(chunk), 384), dtype=np.float32)
        for b in range(0, len(order), 32):
            idx = order[b:b + 32]
            vecs[idx] = embed([chunk[i] for i in idx])
        np.save(f, vecs)
        done += len(chunk)
        el = time.time() - t0
        print('%d/%d  %.1f passages/s' % (c0 + len(chunk), len(texts), done / el), flush=True)
    print('embedded', len(texts))


def load_vecs(n):
    fs = sorted(glob.glob(os.path.join(CACHE, 'vec-*.npy')))
    V = np.concatenate([np.load(f) for f in fs])
    assert len(V) == n, (len(V), n)
    return V


def pack():
    m = B.load(os.path.join(RS, 'meta.js'))
    V = load_vecs(m['n'])
    mean = V.mean(0)
    X = V - mean
    rng = np.random.default_rng(0)
    sample = X[rng.choice(len(X), min(30000, len(X)), replace=False)]
    _, _, vt = np.linalg.svd(sample, full_matrices=False)
    P = vt[:DIM].T.astype(np.float32)                 # 384 x DIM
    Y = X @ P
    Y /= np.linalg.norm(Y, axis=1, keepdims=True)
    scale = np.abs(Y).max(0) / 127.0                  # per dimension
    Q = np.clip(np.round(Y / scale), -127, 127).astype(np.int8)
    for f in glob.glob(os.path.join(RS, 'v-*.bin')):
        os.remove(f)
    nfiles = 0
    for i in range(0, len(Q), SHARD):
        Q[i:i + SHARD].tofile(os.path.join(RS, 'v-%d.bin' % (i // SHARD)))
        nfiles += 1
    info = {'model': 'bge-small-en-v1.5', 'rev': open(os.path.join(MODEL, 'REVISION')).read().strip(), 'dim': DIM, 'n': len(Q),
            'shard': SHARD, 'files': nfiles, 'qprefix': QPREFIX, 'maxlen': MAXLEN,
            'mean': [round(float(x), 6) for x in mean], 'scale': [float('%.6g' % x) for x in scale],
            'P': [float('%.5g' % x) for x in P.flatten()]}
    with open(os.path.join(RS, 'vec.js'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('window.RS_VEC=' + json.dumps(info, separators=(',', ':')) + ';')
    # how much the reduction costs: agreement of top-20 neighbours on random passages
    full = V[rng.choice(len(V), 200, replace=False)]
    keep = []
    Qf = Q.astype(np.float32) * scale
    for q in full:
        a = set(np.argsort(-(V @ q))[:20])
        qq = (q - mean) @ P
        b = set(np.argsort(-(Qf @ qq))[:20])
        keep.append(len(a & b) / 20)
    print('packed %d x %d int8 in %d files (%.1f MB); top-20 overlap with full vectors %.2f' % (
        len(Q), DIM, nfiles, Q.nbytes / 1e6, float(np.mean(keep))))


def update(old):
    ors, od = os.path.join(old, 'docs', 'data', 'rs'), os.path.join(old, 'docs', 'data')
    info = B.load(os.path.join(ors, 'vec.js'))
    was, _ = passages(ors, od)
    Q0 = np.concatenate([np.fromfile(os.path.join(ors, 'v-%d.bin' % i), dtype=np.int8) for i in range(info['files'])]).reshape(-1, info['dim'])
    if not len(was) == len(Q0) == info['n']:
        sys.exit('the old checkout has %d passages but %d vectors: use --embed and --pack' % (len(was), len(Q0)))
    at = {t: i for i, t in enumerate(was)}
    now, _ = passages()
    new = sorted((i for i, t in enumerate(now) if t not in at), key=lambda i: len(now[i]))
    print('%d passages, %d kept, %d to embed' % (len(now), len(now) - len(new), len(new)), flush=True)
    if '--dry' in sys.argv:
        return
    Q = np.zeros((len(now), info['dim']), dtype=np.int8)
    for i, t in enumerate(now):
        if t in at:
            Q[i] = Q0[at[t]]
    mean, scale = np.array(info['mean'], dtype=np.float32), np.array(info['scale'], dtype=np.float32)
    P = np.array(info['P'], dtype=np.float32).reshape(-1, info['dim'])
    embed = session()

    def project(texts):
        Y = (embed(texts) - mean) @ P
        Y /= np.linalg.norm(Y, axis=1, keepdims=True)
        return np.clip(np.round(Y / scale), -127, 127).astype(np.int8)
    pick = [i for i in range(0, len(now), max(1, len(now) // 32)) if now[i] in at][:32]      # the kept vectors must match this model
    a, b = project([now[i] for i in pick]).astype(np.float32) * scale, Q[pick].astype(np.float32) * scale
    cos = (a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
    print('kept vectors re-embedded as a check: median cosine %.3f, lowest %.3f' % (np.median(cos), cos.min()), flush=True)
    if np.median(cos) < 0.97:
        sys.exit('kept vectors do not match: use --embed and --pack')
    for k in range(0, len(new), 32):
        Q[new[k:k + 32]] = project([now[i] for i in new[k:k + 32]])
    for f in glob.glob(os.path.join(RS, 'v-*.bin')):
        os.remove(f)
    info['n'], info['files'] = len(Q), (len(Q) + SHARD - 1) // SHARD
    for i in range(info['files']):
        Q[i * SHARD:(i + 1) * SHARD].tofile(os.path.join(RS, 'v-%d.bin' % i))
    with open(os.path.join(RS, 'vec.js'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('window.RS_VEC=' + json.dumps(info, separators=(',', ':')) + ';')
    print('wrote %d vectors in %d files' % (len(Q), info['files']))


if __name__ == '__main__':
    if '--update' in sys.argv:
        update(sys.argv[sys.argv.index('--update') + 1])
    if '--embed' in sys.argv:
        embed_all()
    if '--pack' in sys.argv:
        pack()
    if '--eval' in sys.argv:
        import research_eval
        research_eval.main_hybrid()
