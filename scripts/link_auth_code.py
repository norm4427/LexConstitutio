"""Points the U.S. Code sections and federal court rules on case pages' Authorities tabs at the site's own statute pages
(#/code/<title>/<section>) instead of Cornell LII. Adds "code": "<title>/<section>" to each usc / rule item in
docs/data/auth/<docket>.js whose section is in the current Code outlines; items that are not (repealed or renumbered
sections, ranges such as "42 U.S.C. § 1395-1395lll", misprints) keep their Cornell link. Idempotent.

    python scripts/link_auth_code.py                 # outlines from docs/data/usc/t*.js (the PC's local copy)
    python scripts/link_auth_code.py --usc DIR       # outlines from another folder (e.g. downloaded from the R2 mirror)

build_authorities.py runs it after writing the files.
"""
import glob, json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTH = os.path.join(ROOT, 'docs', 'data', 'auth')
USC = sys.argv[sys.argv.index('--usc') + 1] if '--usc' in sys.argv else os.path.join(ROOT, 'docs', 'data', 'usc')
# Cornell rule set -> the site's title and key prefix (scripts/build_uscode.py: 28a holds App, Civil, Evid; 18a Crim)
RULES = {'frap': '28a/App-', 'frcp': '28a/Civil-', 'fre': '28a/Evid-', 'frcrmp': '18a/Crim-'}
USC_URL = re.compile(r'^https://www\.law\.cornell\.edu/uscode/text/(\d{1,2}a?)/([^/?#]+)$')
RULE_URL = re.compile(r'^https://www\.law\.cornell\.edu/rules/(\w+)/rule_([^/?#]+)$')


def federal_keys():
    keys = set()
    def walk(tree, t):
        for c in tree:
            if isinstance(c[3], list):
                walk(c[3], t)
            else:
                keys.add(f'{t}/{c[0]}')
    for p in glob.glob(os.path.join(USC, 't*.js')):
        name = os.path.basename(p)[1:-3]
        if not re.fullmatch(r'\d{1,2}a?', name):   # federal titles only (state titles are t<state><n>.js)
            continue
        s = open(p, encoding='utf-8').read()
        o = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
        walk(o['tree'], o['t'])
    return keys


def key_of(it):
    u = it.get('url') or ''
    m = USC_URL.match(u)
    if m and it.get('t') == 'usc':
        return f'{m.group(1)}/{m.group(2)}'
    m = RULE_URL.match(u)
    if m and it.get('t') == 'rule' and m.group(1) in RULES:
        return RULES[m.group(1)] + m.group(2)
    return None


def main():
    keys = federal_keys()
    if len(keys) < 40000:
        sys.exit(f'Only {len(keys)} Code sections found in {USC}: the outlines are missing, nothing changed.')
    stats = collections.Counter()
    for p in sorted(glob.glob(os.path.join(AUTH, '*.js'))):
        s = open(p, encoding='utf-8').read()
        i = s.index(']=', 30) + 2
        head, r = s[:i], json.loads(s[i:].rstrip().rstrip(';'))
        changed = False
        for it in r.get('items', []):
            k = key_of(it)
            if not k:
                continue
            want = k if k in keys else None
            stats[(it['t'], 'linked' if want else 'kept Cornell')] += 1
            if it.get('code') != want:
                if want:
                    it['code'] = want
                else:
                    it.pop('code', None)
                changed = True
        if changed:
            open(p, 'w', encoding='utf-8', newline='').write(head + json.dumps(r, ensure_ascii=False, separators=(',', ':')) + ';')
            stats['files rewritten'] += 1
    print(dict(stats))


if __name__ == '__main__':
    main()
