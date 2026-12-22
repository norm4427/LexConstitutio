"""Practical research guides (ops/Storyboard.txt, new feature ideas 4; PLANS/duet-research-guides.md).

Checklists written for Lex Constitutio: bringing a federal constitutional claim, appeals and Supreme Court review,
exhaustion, and preserving issues for appeal. The text is in data/practice_guides.json. Every reference in it is a token
that this script checks against the site's own data before anything is written:

  [[case:<id>]]          a Supreme Court case in docs/data/scotus-lite.js; the name stays as written, the citation and
                         year come from the site (U.S. Reports page when the site has it, otherwise its S. Ct. cite)
  [[usc:28/1291/a/1]]    a U.S. Code section (#/code/<title>/<section>[/<subsection path>])
  [[rule:App-4/a/1/A]]   a Federal Rule: App, Civil, Evid (title 28 appendix) or Crim (title 18 appendix)
  [[sct:13]]             a Rule of the Supreme Court (the Rules on the site's Rules & guides shelf)
  [[doc:<id>]]           a research doctrine page in docs/data/doctrines-index.js
  [[adv:<part>/<sec>]]   an Advanced doctrine section in docs/data/advanced.js
  [[page:#/...|words]]   another page of the site, from the list of known routes below
  [[form:1A]]            a form appended to the Federal Rules of Appellate Procedure (official GPO text)

Short case names are in the JSON's "names"; the first party's first word must appear in the site's own name, so a wrong
id fails the build. Each guide has a status: "draft" until the owner approves it. app-practice-guides.js shows a draft
only with ?preview=1, so drafts can be read at their address but readers never see them.

Output: docs/data/practice-guides.js, window.PRACTICE_GUIDES = {"checked", "guides": [...], "cases": {id: [short name, cite, year]},
"docs": {id: name}, "adv": {"part/sec": title}}.

Run from the repo root:  python scripts/build_practice_guides.py   (--check: fail if the output is out of date)
"""
import json, re, sys

SRC, OUT = 'data/practice_guides.json', 'docs/data/practice-guides.js'
SCOTUS, DOCS, ADV = 'docs/data/scotus-lite.js', 'docs/data/doctrines-index.js', 'docs/data/advanced.js'
RULE_SETS = {'App', 'Civil', 'Evid', 'Crim'}
SCT_RULES = set(range(1, 49))
FORMS = {'1A', '1B', '2', '3', '4', '5', '6', '7'}
# hash routes the guides may link to; each is a case in docs/app.js's router
PAGES = ('#/check', '#/splits', '#/petitions', '#/library/crs', '#/library/court', '#/library/book/scotus-rules',
         '#/library/book/scotus-guides', '#/code/guidance', '#/code/cfr', '#/code/agency', '#/code/28a', '#/guide',
         '#/research-guides/')
TOKEN = re.compile(r'\[\[(\w+):([^\]]*)\]\]')
SUB = r'(?:/[A-Za-z0-9]{1,4})*'


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def case_table():
    c = load_js(SCOTUS)['cols']
    out = {}
    for i, cid in enumerate(c['id']):
        cit = c['cit'][i] or ''
        us = c['citUS'][i] or ''
        # prefer a U.S. Reports page; for recent cases the site may have only "596 U.S. ___" and an S. Ct. cite
        cite = cit if ' U.S. ' in cit else (cit or us or ('No. ' + c['d'][i].upper() if c['d'][i] else ''))
        out[cid] = (c['n'][i], cite, c['y'][i])
    return out


def norm(s):
    return re.sub(r'[^a-z]', '', s.lower())


def build(src=SRC):
    G = json.load(open(src, encoding='utf-8'))
    cases = case_table()
    X = {d[0]: d[1] for d in load_js(DOCS)['d']}
    A = {f"{p['id']}/{s['id']}": s['title'] for p in load_js(ADV)['parts'] for s in p['sections']}
    ids = {g['id'] for g in G['guides']}
    names = G['names']
    used = {'cases': {}, 'docs': {}, 'adv': {}}
    errors = []

    def check(kind, val, where):
        if kind == 'case':
            if val not in cases:
                return errors.append(f'{where}: no case {val}')
            n, cite, y = cases[val]
            short = names.get(val)
            if not short:
                return errors.append(f'{where}: no short name for {val} in "names"')
            if norm(short.split(' v. ')[0].split()[0]) not in norm(n):
                errors.append(f'{where}: {short!r} does not match the site\'s {n!r}')
            used['cases'][val] = [short, cite, y]
        elif kind == 'usc':
            if not re.fullmatch(r'\d{1,2}/\d+[a-z]*(?:-\d+[a-z]*)?' + SUB, val):
                errors.append(f'{where}: bad usc {val}')
        elif kind == 'rule':
            m = re.fullmatch(r'(\w+)-(\d+(?:\.\d+)?)(' + SUB + ')', val)
            if not m or m.group(1) not in RULE_SETS:
                errors.append(f'{where}: bad rule {val}')
        elif kind == 'sct':
            if not val.isdigit() or int(val) not in SCT_RULES:
                errors.append(f'{where}: bad Supreme Court Rule {val}')
        elif kind == 'doc':
            if val not in X:
                return errors.append(f'{where}: no doctrine page {val}')
            used['docs'][val] = X[val]
        elif kind == 'adv':
            if val not in A:
                return errors.append(f'{where}: no Advanced section {val}')
            used['adv'][val] = A[val]
        elif kind == 'page':
            href, _, words = val.partition('|')
            if not words or not href.startswith(PAGES):
                errors.append(f'{where}: page link {val}')
            elif href.startswith('#/research-guides/') and href.split('/')[-1] not in ids:
                errors.append(f'{where}: no guide {href}')
        elif kind == 'form':
            if val not in FORMS:
                errors.append(f'{where}: no form {val}')
        else:
            errors.append(f'{where}: unknown token {kind}')

    def scan(text, where):
        if text.count('[[') != len(TOKEN.findall(text)):
            errors.append(f'{where}: malformed token in {text[:60]!r}')
        for kind, val in TOKEN.findall(text):
            check(kind, val, where)

    for g in G['guides']:
        assert g['status'] in ('draft', 'approved'), g['id']
        for k in ('title', 'tagline', 'scope'):
            scan(g[k], g['id'])
        for i, s in enumerate(g['steps']):
            where = f"{g['id']} step {i + 1}"
            for t in [s['t']] + s['p'] + s['check'] + s['see']:
                scan(t, where)
        for t in g.get('more', []):
            scan(t, g['id'])
    unused = set(names) - set(used['cases'])
    if unused:
        errors.append(f'names not used: {sorted(unused)}')
    if errors:
        raise SystemExit('\n'.join(errors))
    used['cases'] = dict(sorted(used['cases'].items()))
    return {'checked': G['checked'], 'guides': G['guides'], **used}


def render(data):
    return 'window.PRACTICE_GUIDES=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'


def main():
    out = render(build())
    if '--check' in sys.argv:
        cur = open(OUT, encoding='utf-8').read()
        if cur != out:
            raise SystemExit(f'{OUT} is out of date: run python scripts/build_practice_guides.py')
        print('practice guides: up to date')
        return
    open(OUT, 'w', encoding='utf-8', newline='\n').write(out)
    d = json.loads(out[out.index('=') + 1:].rstrip().rstrip(';'))
    print(f"{OUT}: {len(d['guides'])} guides, {len(d['cases'])} cases, {len(out) // 1024} KB")


if __name__ == '__main__':
    main()
