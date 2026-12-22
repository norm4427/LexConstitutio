"""Post-build title fixes for site-data/articles/articles.js. Run after build.ps1 (and after merge_new.py / merge_recent.py).

1. ALL-CAPS titles -> title case (see titlecase.py).
2. Student-note titles carrying digest subject headings and case citations
   ("Constitutional Law. Freedom of Speech. <headline>. James v. Board of Education, 461 F. 2d 566 ...")
   -> the headline alone (see title_clean.py). The title as published is kept in `tf`, shown on the article page
   and searched along with the abstract. Re-running is safe: a record with `tf` is cleaned again from `tf`.

  python scripts/fix_titles.py            apply
  python scripts/fix_titles.py --dry      print the counts and 20 samples, write nothing
"""
import json, random, sys
from collections import Counter
sys.path.insert(0, 'scripts')
from titlecase import titlecase, is_shouting
from title_clean import clean_title

path = 'site-data/articles/articles.js'
dry = '--dry' in sys.argv
s = open(path, encoding='utf-8').read()
head = s[:s.index('=') + 1]
d = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
n = 0
changed = []
for a in d['articles']:
    if a.get('t') and is_shouting(a['t']):
        a['t'] = titlecase(a['t']); n += 1
    full = a.get('tf') or a.get('t')
    c = clean_title(full) if full else None
    if c:
        if a['t'] != c or a.get('tf') != full:
            changed.append((a, full, c))
        a['t'], a['tf'] = c, full
    elif a.get('tf'):                     # the rule no longer cuts this title: restore it
        a['t'] = a.pop('tf')
        changed.append((a, a['t'], a['t']))
print(f'title-cased {n} titles')
print(f'headings/citations stripped: {sum(1 for a in d["articles"] if a.get("tf"))} titles in all, {len(changed)} changed now')
print('  by journal:', ', '.join(f'{j} {k}' for j, k in Counter(a['j'] for a in d['articles'] if a.get('tf')).most_common(12)))
if dry:
    for a, full, c in random.Random(1).sample(changed, min(20, len(changed))):
        print(f'  {a["id"]}: {full[:120]}\n    -> {c}')
else:
    open(path, 'w', encoding='utf-8').write(head + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')
