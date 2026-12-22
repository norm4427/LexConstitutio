"""Clean-up of the published AI case briefs written by the local model (docs/data/aibriefs/*.js), Dec 22, 2026.

A check of the 260 live ones against the Supreme Court Database and the opinions found the "separate opinions" part unreliable even
after review: 110 of them described no separate opinion at all (more of the majority's reasoning, or notes to the reviewer such as "the
excerpt shows no separate opinion"). This keeps only sentences there that name a justice who concurred, dissented, wrote
separately or did not take part; drops reviewer notes from every part; applies the corrections in FIXES; and removes the briefs in
DROP. The published files are the only copy of the briefs, so they are edited in place. Safe to rerun.
  python scripts/clean_ai_briefs.py [--dry]
"""
import glob, json, re, sys

FIELDS = ['facts', 'procedure', 'question', 'holding', 'reasoning', 'separate', 'disposition']
SEP = re.compile(r'\b(?:dissent\w*|concur\w*|separate(?:ly)?|did not (?:participate|take part|sit)|took no part|not participat\w*|agree[ds]?|joined)\b', re.I)
JUSTICE = re.compile(r'\bJustices?\b|\bC\. ?J\.|\bJ\.')
NOTE = re.compile(r"\bexcerpts?\b|\bthe brief(?:'s)? (?:description|says|states|is)\b|\bSCDB\b|\bdatabase\b|\bnot (?:shown|visible|included) (?:here|in)\b|\bprovided text\b|\bopinion text (?:given|provided)\b|"
                  r"\b(?:no|not (?:have|issue|include|contain) an?y?) (?:separate|concurring|dissenting)\b.{0,60}\b(?:opinions?|dissents?)\b", re.I)
SENT = re.compile(r'(?<=[.;?!])\s+(?=[A-Z“"\'])(?<!Mr\. )(?<!v\. )(?<!No\. )(?<!U\. )(?<!S\. )(?<!Co\. )(?<!Dr\. )(?<!St\. )(?<!J\. )')
FIXES = json.load(open('data/ai_brief_fixes.json', encoding='utf-8'))
DROP = set(FIXES.pop('_drop', []))


def main():
    dry, n = '--dry' in sys.argv, dict(dropped=0, separate=0, notes=0, fixed=0)
    for path in sorted(glob.glob('docs/data/aibriefs/*.js')):
        s = open(path, encoding='utf-8').read()
        i, j = s.index(',{') + 1, s.rindex(')')
        recs, new = json.loads(s[i:j]), {}
        for k, b in recs.items():
            if k in DROP:
                n['dropped'] += 1
                continue
            for f, (old, repl) in FIXES.get(k, {}).items():
                if old in b.get(f, ''):
                    b[f] = b[f].replace(old, repl); n['fixed'] += 1
            if 'local' in (b.get('model') or ''):
                for f in FIELDS:
                    if not b.get(f):
                        continue
                    ss = SENT.split(re.sub(r'[;,] (?:but |and )?the excerpt [^.;]*(?=[.;])', '', b[f]))
                    keep = [x for x in ss if not NOTE.search(x) and (f != 'separate' or SEP.search(x) and re.search(JUSTICE.pattern + r'|dissenting (?:opinion|justice)|\bA dissent\b|\bThe dissent', x) or
                            JUSTICE.search(ss[0]) and SEP.search(ss[0]) and re.match(r'(?:He|She|They|His|Her|Their|The (?:dissent|concurrence))\b', x))]
                    if ' '.join(keep) != b[f]:
                        if dry:
                            print(k, f, '| REMOVED:', ' '.join(x for x in ss if x not in keep)[:300], '| KEPT:', ' '.join(keep)[:160])
                        n['separate' if f == 'separate' else 'notes'] += 1
                        if keep or f in ('separate', 'procedure'):
                            b[f] = ' '.join(keep)
                    if not b[f]:
                        del b[f]
            new[k] = b
        if not dry:
            open(path, 'w', encoding='utf-8', newline='\n').write(s[:i] + json.dumps(new, ensure_ascii=False, separators=(',', ':')) + s[j:])
    print(n)


if __name__ == '__main__':
    main()
