#!/usr/bin/env python3
"""docs/data/subject-links.js: the "Also see" links between the site's subject systems (docs/app-also.js).

    python scripts/build_subject_links.py [--list]

From the crosswalk the owner approved Dec 23, 2026 (data/subject_crosswalk_draft.json, build_subject_crosswalk.py), after reading all 592
pairs: CUT are the matches that a few shared cases or a shared word had made and that would mislead a reader ("impeachment" and
search and seizure), ADD the plain ones the matcher missed because the doctrine has the same name. An address that no longer
exists stops the build.
Guide and advanced doctrine pages link to their doctrines already (doctrine-learn.js), so the file has no rows for them. Doctrine pages also
get the tests of the elements directory (elements.js, build_elements.py: run that first).
  window.SUBJECT_LINKS = {n: {kind: heading}, d: {"kind:id": [[kind, href, label], ...]}}   both directions
"""
import json, os, re, sys, urllib.parse

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'docs', 'data')
KIND = {'doctrine': 'doctrine', 'scdb_issue': 'issue', 'learning_adv': 'adv', 'guide_topic': 'guide', 'corner_topic': 'corner', 'case_tag': 'tag',
        'article_topic': 'topic', 'state_issue': 'states', 'rights_question': 'rights'}
HEAD = [['elements', 'Tests, element by element'], ['doctrine', 'Doctrines'], ['guide', 'Beginner’s Guide'], ['corner', 'Originalist’s Corner'], ['rights', 'Your rights'],
        ['tag', 'Supreme Court cases by subject'], ['issue', 'Supreme Court cases by issue'], ['topic', 'Articles by topic'], ['states', '50-state surveys']]
# item: the doctrines it should not be tied to ('*' for all)
CUT = {
    'topic': """amendment *; campaign voting; citizenship incorporation; comparative *; court chevron; democratic interpretation voting; econreg taxpayer-standing;
        general *; guns anticommandeering; history *; jurisprudence substantive-due-process; living punishment death-penalty-procedure; method sensitive-places second-amendment;
        originalism sensitive-places incorporation; rights *; security federal-jurisdiction; statecon *; tech school-speech""",
    'tag': """administrative law=judicial-review; admiralty and maritime=economic-liberty; antitrust=economic-liberty; bankruptcy=*; class actions and civil procedure=section-five;
        contract clause=federal-jurisdiction; criminal procedure=federal-jurisdiction; equal protection=substantive-due-process; federalism and state sovereignty=federal-jurisdiction;
        immigration and citizenship=*; impeachment=*; incorporation of the bill of rights=procedural-due-process; intellectual property=*; judicial review=administrative-state;
        jury trial=procedural-due-process; labor and unions=*; military and national security=federal-jurisdiction; native american law=*; necessary and proper clause=war-foreign-affairs;
        preemption and supremacy clause=commerce-clause; procedural due process=trial-rights; school desegregation=school-speech; self-incrimination and miranda=trial-rights;
        separation of powers=federal-jurisdiction; slavery=*; statutory interpretation=*; substantive due process=procedural-due-process; takings clause=economic-liberty;
        territories=*; treaties and foreign affairs=federal-jurisdiction""",
    'rights': """can-evidence-from-an-illegal-search-be-used-against-me terry-stops; can-i-be-made-to-salute-the-flag-or-say-the-pledge campaign-finance;
        can-i-burn-the-flag-or-say-offensive-things-in-protest campaign-finance; can-my-school-punish-me-for-what-i-say section-1983; can-same-sex-couples-marry interpretation;
        can-someone-who-was-a-teenager-at-the-time-be-sentenced-to-d incorporation; can-the-government-take-my-property ripeness; can-the-police-search-my-car terry-stops;
        can-the-police-track-where-i-go automobile-exception; do-i-get-a-lawyer-if-i-cant-afford-one self-incrimination; do-i-have-a-right-to-a-jury-trial self-incrimination;
        do-i-have-a-right-to-own-a-gun-and-to-carry-it-outside-my-ho interpretation; is-the-trash-i-put-out-for-collection-private public-forum; do-i-have-to-answer-police-questions trial-rights;
        can-a-state-take-my-car-or-charge-an-enormous-fine takings""",
    'issue': """100090 *; 100100 *; 100120 *; 10010 trial-rights; 10150 fourth-amendment; 10320 *; 10500 *; 10530 *; 10600 *; 110033 *; 130010 *; 20010 equal-protection; 20060 *;
        20140 section-five; 20310 *; 30160 establishment; 30170 free-exercise; 40030 free-speech; 40060 *; 80070 *; 80150 equal-protection; 90230 federal-jurisdiction; 90250 separation-of-powers; 130020 *""",
    'states': 'anti-slapp trial-rights; rfra establishment',
}
LABEL = {'80240': 'Motor carriers', '100030': 'Federal preemption', '40070': 'Takings', '80150': 'Zoning', '30180': 'Aid to religious schools', '30030': 'Libel and defamation',
         '20090': 'Reapportionment', '10560': 'Sentencing guidelines', '10190': 'Jury influences: other', '10250': 'Jury influences: jurors and the death penalty', '90180': 'Adequate state grounds',
         '10030': 'Plea bargaining', '40040': 'Due process: prisoners and defendants', '20020': 'Voting Rights Act of 1965', '90400': 'Federal question jurisdiction'}
ADD = {'tag': {'impeachment': ['impeachment'], 'immigration and citizenship': ['alienage'], 'treaties and foreign affairs': ['treaty-power']},
       'issue': {'130010': ['legislative-veto'], '40060': ['personal-jurisdiction'], '20120': ['alienage']}, 'corner': {'impeachment': ['impeachment']}}


def load(name):
    s = open(os.path.join(D, name + '.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def cuts(s):
    out = {}
    for x in filter(None, (' '.join(x.split()) for x in s.split(';'))):
        i, d = x.split('=') if '=' in x else x.split(' ', 1)
        out[i] = set(d.split())
    return out


def label(kind, s):
    if kind == 'issue':                       # the database's notes to its own coders
        s = re.sub(r'\s+Note:.*|\s*\((?!state\)).*', '', s).strip(' :,.')
        s = re.sub(r'^standing to sue: ', 'standing: ', re.sub(r', the residual code$', '', s))
    return s[:1].upper() + s[1:]


def main():
    draft = json.load(open(os.path.join(ROOT, 'data', 'subject_crosswalk_draft.json'), encoding='utf-8'))
    names, pairs, cut = {}, [], {k: cuts(v) for k, v in CUT.items()}
    doctrines = {r[0]: r[1] for r in load('doctrines-index')['d']}
    unused = {(k, i, d) for k, m in cut.items() for i, ds in m.items() for d in ds}
    draft['pairs'] = [p for p in draft['pairs'] if p['a']['system'] != 'learning_adv']
    for p in draft['pairs']:
        a, b = [(KIND[p[x]['system']], str(p[x]['id'])) for x in 'ab']
        for x, k in (('a', a), ('b', b)):
            names[k] = LABEL.get(k[1]) or label(k[0], p[x]['name'])
        c = cut.get(a[0], {}).get(a[1], set()) if b[0] == 'doctrine' else set()
        hit = c & {'*', b[1]}
        unused -= {(a[0], a[1], d) for d in hit}
        if not hit:
            pairs.append((a, b))
    sys_of = {v: k for k, v in KIND.items()}
    for k, m in ADD.items():
        for i, ds in m.items():
            assert (k, i) in names, f'{sys_of[k]}: no {i}'
            pairs += [((k, i), ('doctrine', d)) for d in ds if ((k, i), ('doctrine', d)) not in pairs]
    assert not unused, f'cuts that match nothing: {sorted(unused)}'
    G, R, S, I = load('guide'), load('rights'), load('state-issues'), load('issues')
    have = {'doctrine': set(doctrines), 'guide': {t['id'] for t in G['topics']},
            'corner': set(load('corner-index')['index']), 'issue': set(I['i']), 'rights': {q['slug'] for g in R['groups'] for q in g['qs']}, 'states': set(S['issues'])}
    href = {'doctrine': '#/doctrines/', 'guide': '#/guide/', 'corner': '#/corner/', 'issue': '#/issue/i', 'rights': '#/rights?q=', 'states': '#/states/',
            'tag': '#/scotus?sub=', 'topic': '#/search?topic='}
    out, order = {}, [k for k, _ in HEAD]
    for a, b in pairs:
        for x, y in ((a, b), (b, a)):
            assert y[0] not in have or y[1] in have[y[0]], f'no such {y[0]}: {y[1]}'
            q = urllib.parse.quote(y[1], safe='/') if y[0] in ('tag', 'topic') else y[1]
            out.setdefault(':'.join(x), []).append([y[0], href[y[0]] + q, doctrines[y[1]] if y[0] == 'doctrine' else names[y]])
    for i, t in load('elements')['t'].items():
        for d in t['d']:
            out.setdefault('doctrine:' + d, []).append(['elements', '#/elements/' + i, t['n']])
    # a doctrine page has its guide, advanced and Corner links at the top already
    for k, L in out.items():
        if k.startswith('doctrine:'):
            L[:] = [r for r in L if r[0] not in ('guide', 'corner')]
        L.sort(key=lambda r: order.index(r[0]))
    out = {k: L for k, L in sorted(out.items()) if L and not k.startswith('guide:')}
    if '--list' in sys.argv:
        for k, L in out.items():
            print(k, '|', '; '.join(f'{r[0]}: {r[2]}' for r in L))
    with open(os.path.join(D, 'subject-links.js'), 'w', encoding='utf-8', newline='') as f:
        f.write('window.SUBJECT_LINKS=' + json.dumps({'n': dict(HEAD), 'd': out}, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{len(pairs)} of {len(draft["pairs"])} pairs shown, on {len(out)} pages')


if __name__ == '__main__':
    main()
