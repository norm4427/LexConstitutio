"""Join extracted body blocks into paragraphs. usage: join.py PAGES.json OUT.txt
A block continues the previous paragraph when it starts lowercase (page turn mid-sentence).
Line-end hyphens are joined; footnote reference marks after words are shown as {n} for review."""
import sys, json, re
pages = json.load(open(sys.argv[1]))
paras = []
for p in pages:
    for i, bl in enumerate(p['body']):
        text = ''
        for l in bl:
            if text.endswith('-') and not text.endswith('--'):
                text = text[:-1] + l
            else:
                text = (text + ' ' + l) if text else l
        if paras and i == 0 and (re.match(r'^[a-z(,;—-]', text) or not re.search(r'[.:"”?!]$', paras[-1])):
            prev = paras[-1]
            paras[-1] = prev[:-1] + text if prev.endswith('-') else prev + ' ' + text
        else:
            paras.append(text)
out = []
for t in paras:
    t = re.sub(r'(?<=[A-Za-z.,;:\'"”)])\s?([1-9*•■]|[\'’]\s)(?=\s|$)', lambda m: '{' + m.group(1).strip() + '}', t)
    out.append(t)
open(sys.argv[2], 'w').write('\n\n'.join(out) + '\n')
print(sum(len(t.split()) for t in out), 'words', len(out), 'paras')
