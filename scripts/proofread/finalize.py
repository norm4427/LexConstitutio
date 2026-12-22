"""Apply a proofreading fix list to a raw joined text and normalize spacing.
usage: finalize.py RAW.txt FIXES.json OUT.txt
FIXES.json: {"trim_start": phrase or null, "trim_end": phrase or null, "fixes": [[old, new], ...]}
Each old string must occur in the text (after footnote marks are removed); every occurrence is replaced.
Prints any fix that did not apply."""
import sys, re, json
raw, fx, out = sys.argv[1:4]
t = open(raw, encoding='utf-8').read()
F = json.load(open(fx, encoding='utf-8'))
if F.get('trim_start'):
    i = t.find(F['trim_start']); assert i >= 0, 'trim_start not found'; t = t[i:]
if F.get('trim_end'):
    i = t.find(F['trim_end']); assert i >= 0, 'trim_end not found'; t = t[:i + len(F['trim_end'])]
t = re.sub(r'\{[^}]*\}', '', t)
miss = 0
for old, new in F['fixes']:
    if old not in t:
        print('NOT APPLIED:', repr(old)); miss += 1; continue
    t = t.replace(old, new)
t = re.sub(r'[ \t]+', ' ', t)
t = re.sub(r' ([;:?!,.])', r'\1', t)
def quotes(par):
    parts = par.split('"'); out = parts[0]
    for k, nxt in enumerate(parts[1:]):
        if k % 2 == 0: out = out + '"' + nxt.lstrip(' ')      # opening quote
        else: out = out.rstrip(' ') + '"' + nxt               # closing quote
    return out
t = '\n'.join(quotes(par) for par in t.split('\n'))
t = re.sub(r' *\n *', '\n', t)
t = re.sub(r'\n{3,}', '\n\n', t).strip() + '\n'
open(out, 'w', encoding='utf-8').write(t)
print(out, len(t.split()), 'words;', len(F['fixes']) - miss, 'fixes applied')
