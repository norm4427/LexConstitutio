"""Build docs/data/doctrine-statutes.js: the federal statutes shown on each doctrine's Timeline tab (#/doctrines/<id>?by=timeline).

Candidates are hand-picked per doctrine from the site's major federal statutes (docs/data/statutes.js). A candidate is kept only
when (1) its legislative history there gives an enactment date (signed, became law, or veto overridden) and (2) at least one of
the doctrine's own cases (docs/data/doctrines.js) is among the statute's linked Supreme Court cases, so every statute on a
timeline is tied to a decision the page already lists. Nothing is guessed: a statute failing either test is left out and reported.
Run:  python scripts/build_doctrine_statutes.py   (after build_doctrines.py; then sh scripts/stamp.sh and python scripts/fix_text.py)
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')

PICKS = {
    'judicial-review': ['ja1789'],
    'state-action': ['cra1875', 's1983', 'cra1964'],
    'standing': ['apa', 'esa', 'fcra', 'fisa'],
    'sovereign-immunity': ['ja1789', 'flsa', 'adea', 'ada', 'fmla'],
    'federal-jurisdiction': ['ja1789', 'habeas', 'aedpa', 'dta', 'milcom'],
    'commerce-clause': ['ica', 'sherman', 'nlra', 'flsa', 'aaa', 'cra1964', 'gfsza', 'vawa', 'csa', 'aca'],
    'spending-taxing': ['aaa', 'socsec', 'medicaid', 'aca'],
    'anticommandeering': ['flsa', 'brady'],
    'preemption': ['fdca', 'aea', 'ina', 'erisa'],
    'section-five': ['cra1875', 'vra', 'fha', 's1982', 'rfra', 'adea', 'ada', 'fmla'],
    'separation-of-powers': ['ethics', 'grh', 'lineitem', 'ieepa', 'fvra'],
    'appointments-removal': ['ethics', 'grh', 'fvra'],
    'administrative-state': ['nira', 'apa', 'caa', 'sra'],
    'war-foreign-affairs': ['twea', 'ucmj', 'ieepa', 'aumf', 'dta', 'milcom'],
    'equal-protection': ['s1981', 'cra1964', 'title6', 'title7', 'title9', 'doma'],
    'affirmative-action': ['cra1964', 'title6', 'title7'],
    'substantive-due-process': ['doma'],
    'procedural-due-process': ['s1983'],
    'second-amendment': ['nfa', 'gca', 'gfsza'],
    'voting': ['s1971', 'vra', 'fecaelect'],
    'campaign-finance': ['fecaelect', 'bcra'],
    'free-speech': ['espionage', 'smith', 'isa', 'cda', 'copa', 'stolenvalor', 'bcra'],
    'free-exercise': ['title7', 'rfra', 'rluipa'],
    'establishment': ['esea', 'rfra', 'rluipa'],
    'fourth-amendment': ['commact', 'omnibus', 'fisa', 'sca'],
    'self-incrimination': ['omnibus'],
    'trial-rights': ['jencks', 'sra', 'acca'],
    'punishment': ['sra', 'acca', 'firststep'],
}
# Supreme Court Database links checked by hand and found not to construe the statute (the case turned on a different law)
NOT_ABOUT = {('commact', '2017/16-402'), ('title9', '1973/72-1322'), ('ada', '2021/20-219')}
ENACT = re.compile(r'^(Signed by|Became Public Law|Became law|Veto overridden in the (House|Senate))', re.I)

def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))

def enacted(s):
    acts = [a for a in (s.get('leg') or {}).get('actions') or [] if a.get('d') and ENACT.search(a.get('t', ''))]
    # a veto override counts only when both chambers overrode; the later override is the enactment date
    if acts and acts[-1]['t'].lower().startswith('veto'):
        if len([a for a in acts if a['t'].lower().startswith('veto')]) < 2: return None
    return acts[-1]['d'] if acts else None

byId = {c['id']: c for c in load('scotus')['cases']}
def text(c): return ' '.join(str(c.get(k) or '') for k in ('n', 'h', 'ds', 'q'))
ST = {s['id']: s for s in load('statutes')['statutes']}
D = {d['id']: d for d in load('doctrines')['d']}
out, dropped = {}, []
for did, ids in PICKS.items():
    d = D.get(did)
    if not d: dropped.append(f'{did}: no such doctrine'); continue
    mine = [c for c, _ in d['cases']]
    rows = []
    for sid in ids:
        s = ST.get(sid)
        if not s: dropped.append(f'{did}/{sid}: no such statute'); continue
        date = enacted(s)
        if not date: dropped.append(f'{did}/{sid}: no enactment date'); continue
        linked = set(s['cases'])
        rx = re.compile(s['rx']) if s.get('rx') else None
        # a decision older than the statute cannot construe it (catches mislinks); cases whose summary names the statute first,
        # then the doctrine's most important cases (doctrines.js order)
        cases = [c for c in mine if c in linked and (sid, c) not in NOT_ABOUT and (byId.get(c, {}).get('dec') or '0') >= date]
        cases.sort(key=lambda c: 0 if rx and rx.search(text(byId.get(c, {}))) else 1)
        cases = cases[:3]
        if not cases: dropped.append(f'{did}/{sid}: no case on this doctrine page'); continue
        rows.append([sid, s['n'], date, cases])
    if rows: out[did] = sorted(rows, key=lambda r: r[2])
with open(os.path.join(DATA, 'doctrine-statutes.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('window.DOCTRINE_STATUTES=' + json.dumps({'d': out}, ensure_ascii=False, separators=(',', ':')) + ';')
for did, rows in out.items(): print(f'{did:24}', ', '.join(f'{r[0]} {r[2][:4]} ({len(r[3])})' for r in rows))
print('\nleft out:\n  ' + '\n  '.join(dropped))
