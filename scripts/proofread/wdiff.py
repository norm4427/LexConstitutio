"""Word-level comparison of a primary text with one or more witness texts.
usage: wdiff.py PRIMARY.txt WITNESS.txt [WITNESS2.txt ...]
Prints each place where the primary's words differ from a witness (case and punctuation ignored), with context.
A difference seen in every witness is marked ALL (the primary is probably wrong, or the edition changed)."""
import sys, re, difflib
def toks(s):
    s = re.sub(r'\{[^}]*\}', ' ', s)
    s = re.sub(r'(\w)-\s+(\w)', r'\1\2', s)
    return re.findall(r"[A-Za-z0-9’'&]+", s)
def key(w): return re.sub(r"[^a-z0-9]", '', w.lower())
P = toks(open(sys.argv[1]).read())
res = {}
for wf in sys.argv[2:]:
    W = toks(open(wf).read())
    sm = difflib.SequenceMatcher(None, [key(w) for w in P], [key(w) for w in W], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal': continue
        if i2 - i1 > 40 or j2 - j1 > 40:
            res.setdefault((i1, i2), []).append((wf, f'<<{j2-j1} words>>')); continue
        res.setdefault((i1, i2), []).append((wf, ' '.join(W[j1:j2])))
n = len(sys.argv) - 2
for (i1, i2), ws in sorted(res.items()):
    tag = 'ALL' if len(ws) == n else '   '
    ctx = ' '.join(P[max(0, i1-4):i1]) + ' [' + ' '.join(P[i1:i2]) + '] ' + ' '.join(P[i2:i2+4])
    print(f'{tag} @{i1}: {ctx}  ||  ' + ' | '.join(w for _, w in ws))
print(len(P), 'primary words;', len(res), 'difference spots', file=sys.stderr)
