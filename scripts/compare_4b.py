"""Compare qwen3:4b with qwen3:8b's stored decisions on a sample of books (verify yes/no, classify category)."""
import json, random, re, time, sys

def load(path, sub=None):
    src = open(path, encoding='utf-8').read()
    src = re.sub(r'\nmain\(\)\s*$', '\n', src)          # don't start a real pass
    if sub:
        src = src.replace(*sub)
    ns = {'__name__': 'cmp'}
    exec(compile(src, path, 'exec'), ns)
    return ns

random.seed(7)
OUT = 'data/raw/books_cands'
cands = json.load(open(f'{OUT}/ol_cands.json', encoding='utf-8'))

# --- verify: yes/no
V = load('scripts/books_verify.py', ("'model': 'qwen3:8b'", "'model': MODEL4"))
V['MODEL4'] = 'qwen3:4b'
ver = json.load(open(f'{OUT}/verified.json', encoding='utf-8'))
keys = [k for k in ver if k in cands and ver[k] is not None]
yes = [k for k in keys if ver[k]]; no = [k for k in keys if not ver[k]]
samp = random.sample(yes, 30) + random.sample(no, min(30, len(no)))
random.shuffle(samp)
agree = tot = 0; t0 = time.time(); first = True
for b in range(0, len(samp), 15):
    ch = samp[b:b + 15]
    items = V['ask']([cands[k] for k in ch])
    if first:
        print('verify item sample:', items[:2]); first = False
    for it in items:
        i = it.get('i')
        if not isinstance(i, int) or not 0 <= i < len(ch):
            continue
        val = [v for k, v in it.items() if k != 'i' and isinstance(v, bool)]
        if not val:
            continue
        tot += 1; agree += (val[0] == bool(ver[ch[i]]))
print(f'VERIFY: 4b agrees with 8b on {agree}/{tot} ({time.time() - t0:.0f}s for {len(samp)} books)')

# --- classify: category
C = load('scripts/books_classify.py')
cl = json.load(open(f'{OUT}/classified.json', encoding='utf-8'))
ck = [k for k in cl if k in cands]
samp = random.sample(ck, 60)
agree = keep_agree = tot = 0; t0 = time.time(); first = True
for b in range(0, len(samp), C.get('BATCH', 15)):
    ch = samp[b:b + C.get('BATCH', 15)]
    items = C['ask']('qwen3:4b', [cands[k] for k in ch], False)
    if first:
        print('classify item sample:', items[:2]); first = False
    for it in items:
        i = it.get('i')
        if not isinstance(i, int) or not 0 <= i < len(ch) or 'cat' not in it:
            continue
        old = cl[ch[i]]['cat']; new = it['cat']; tot += 1
        agree += (old == new)
        keep_agree += ((old == 'not constitutional law') == (new == 'not constitutional law'))
print(f'CLASSIFY: same category {agree}/{tot}, same keep/reject {keep_agree}/{tot} ({time.time() - t0:.0f}s for {len(samp)} books)')
