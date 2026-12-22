"""Extract a Congressional Globe passage (two-column pages) into paragraphs.
usage: globex.py SRC.txt START END OUT.txt [--from N]"""
import sys, re
src, a, b, out = sys.argv[1:5]
fr = int(sys.argv[sys.argv.index('--from') + 1]) if '--from' in sys.argv else 0
t = open(src, encoding='utf-8').read()
pat = lambda s: re.compile(r'\s*'.join(re.escape(c) for c in s.replace(' ', '')))
ma = pat(a).search(t, fr); mb = pat(b).search(t, ma.start())
seg = t[ma.start():mb.end()]
lines = [re.sub(r'[ \t]+', ' ', l).strip() for l in seg.split('\n')]
HEAD = re.compile(r'^(\d{3,4}|18\d\d\.?|THE CO\S* ?G\S*\s*GLOBE\.?|(January|February|March|April|May|June|July|December) \d{1,2},?|\S{0,3})$')
blocks, cur = [], []
for l in lines:
    if not l:
        if cur: blocks.append(cur); cur = []
        continue
    if HEAD.match(l) and len(l) < 40 and not re.match(r'^[A-Za-z]{2,3}$', l):
        continue
    cur.append(l)
if cur: blocks.append(cur)
def joinlines(ls):
    s = ''
    for l in ls:
        if s.endswith('-') and not s.endswith('--') and re.match(r'[a-z]', l): s = s[:-1] + l
        elif s.endswith('-') and not s.endswith('--'): s = s + l
        else: s = (s + ' ' + l) if s else l
    return s
paras = []
for bl in blocks:
    s = joinlines(bl)
    if paras and (re.match(r'^[a-z(,;]', s) or (paras[-1].endswith('-')) or not re.search(r'[.:?!"\'”)\]—]$', paras[-1])):
        p = paras[-1]
        paras[-1] = (p[:-1] + s) if p.endswith('-') and re.match(r'[a-z]', s) else (p + ('' if p.endswith('-') else ' ') + s)
    else:
        paras.append(s)
open(out, 'w', encoding='utf-8').write('\n\n'.join(paras) + '\n')
print(len(' '.join(paras).split()), 'words', len(paras), 'paras')
