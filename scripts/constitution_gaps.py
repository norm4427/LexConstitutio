"""Mends the reader's state constitutions where the copy they are built from is cut, mixed up or carries page furniture.

Every constitution in the reader was compared with a second copy, the 50 Constitutions project of the University of Wisconsin Law
School (50constitutions.org; terms allow non-profit use with credit), in December 2026. That turned up what no check of the copy
itself could show: preambles left out in 28 states, articles that have no sections (Rhode Island V, South Dakota II, Hawaii XIV,
Utah III, Washington XXVI), lettered articles whose sections had overwritten or lost to those of the article before (Oklahoma VII-A
to XXVIII-A, Maryland XI-A to XI-I, South Carolina VIII, Tennessee XI), amendments since 2010 missing from Arizona's PDF, and texts that
stop in the middle (Missouri, Georgia, Colorado, Mississippi). data/state-const/gaps.json holds those texts:
{state: {section: [heading, text, article title]}}. Where an official page or PDF could be read (Arizona, Idaho, Iowa, Maine,
Mississippi, Missouri, Nebraska, South Dakota, Washington, Wyoming), samples matched it word for word.

mend() is called for every constitution as it is written (build_state_codes.write_jur); cons_repair.py puts the same changes into the
copies already on R2. Transitional schedules of 1850-1900 that the states no longer print are left out.
Test: tests/test_state_constitutions_junk.py
"""
import html
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'state-const' / 'gaps.json'
SOURCE = '50 Constitutions (State Democracy Research Initiative, University of Wisconsin Law School; 50constitutions.org)'
ROMAN = {'I': 1, 'V': 5, 'X': 10, 'L': 50}
DOTS = {'az': r'([A-Z]|\d{1,2})\.\s+', 'ok': r'([A-Z]|\d{1,2})\.\s+', 'mo': r'(\d{1,2})\.\s+', 'nm': r'([A-Z])\.\s+', 'nd': r'(\d{1,2}|[a-z])\.\s+'}

# (state, section): [heading or None, [(words in the text, what stands there instead)]]
FIXES = {
    ('ms', 'IV-48'): ['Immunity of members from arrest for certain crimes', [(r'^certain crimes ', '')]],
    ('ms', 'VII-200'): [None, [(r'^ART, 8, SEC\. 201$', '')]],
    ('ky', '147'): [None, [(r'^machines -- "Election" defined -- Election laws -- Illiterate and disabled voters\.$', '')]],
    ('la', 'IX-1'): ['Natural Resources and Environment; Public Policy', [(r'^including air', 'The natural resources of the state, including air')]],
    ('oh', 'I-12'): ['Transportation, etc. for crime', [(r'^for crime (?=Effective)', '')]],
    ('ne', 'I-21'): ['Private property compensated for', [(r'^Private property compensated for (?=The)', '')]],
    ('ne', 'IV-27'): ['Executive offices; creation of', [(r'^Executive offices; creation of (?=No)', '')]],
    ('ne', 'XVII-10'): ['Failed to carry at election', [(r'^10\. \(Failed to carry at election\.\) ', ''), (r'there is no section 10 of$', 'there is no section 10 of Article XVII.')]],
    ('ar', 'XVI-1'): [None, [(r' \[As amended in 1918 — see$', '')]],
    ('me', 'IVP3-6'): [None, [(r'^Section 7\.$', '')]],
    ('sc', 'V-4'): ['Powers of Chief Justice; rules; admission to practice of law and discipline of persons admitted',
                    [(r'^Powers of Chief Justice; rules; admission to practice of law and discipline of persons admitted\.$', '')]],
    ('va', 'SCH-4'): [None, [(r'^Schedule Section 5$', '')]],
    ('ok', 'XXVIII-2'): ['Exclusion of beer or cereal malt beverages containing not more than 3.2% of alcohol by weight', [(r'^containing not more .*? by weight (?=Text eff)', '')]],
    ('ok', 'XXVIII-3'): ['Enactment of laws by Legislature - Nondiscriminatory sales to licensed wholesale distributors - Winemakers', [(r'^Nondiscriminatory .*? Winemakers (?=Text eff)', '')]],
    ('ok', 'XXVIII-4'): [None, [(r'^the individual drink (?=Text eff)', '')]],
    ('ok', 'XXVIII-5'): [None, [(r'^Limitation on advertising - Penalties (?=Text eff)', '')]],
    ('ok', 'XXVIII-8'): [None, [(r'^engaging in business (?=Text eff)', '')]],
}
# what the pages of a state leave at the end of a text: the title of the next group, a link, the next heading, the website's footer
TAILS = {'ak': r'\sB$', 'nh': r'^(?:Council|Executive Power Governor)$', 'wy': r'(?<=[.\]:;])\s+(?:APPORTIONMENT|INITIATIVE AND REFERENDUM|CONCERNING LABOR|BOARDS OF ARBITRATION|POLICE POWERS|LABOR CONTRACTS|'
         r'ARBITRATION|HOMESTEADS|INTOXICATING LIQUORS)$', 'nj': r"^Executive Branch\|Judicial Branch.*"}
CUTS = {'oh': r'^Article [IVXL]+, Section \S+ \|', 'wv': r'^(?:\d+\.\s*)?.*Certain Provisions to be Operable at Time Specified; Effect of Article'}      # from here on, another section
DROP = {'ga': ['XI'], 'sd': ['XXX-23'], 'az': ['IX-2.1', 'IX-2.2', 'IX-2.3'],
        'de': [f'XVII-{n}' for n in range(2, 20)]}      # a garbled certificate, the index's end, repealed in 2022, the Schedule's headings without their text
# texts that stood under another section's number: {state: {right key: (where it stands, heading, article title)}}
MOVED = {'ga': {'IX-7.5': ('IX-5.5', 'Cooperation with local governments', ''), 'VII-2A.1': ('VII-2.1', 'State grants; adjustment amount', '')},
         'sc': {'VIIIA-1': ('VIII-1', 'Powers of General Assembly', 'Alcoholic Liquors and Beverages')}}
# headings that swallowed the first sentence: where the heading ends
HEAD_ENDS = {('ga', 'VIII-5.5'): 'Power of boards to contract with each other', ('mo', 'IV-22'): 'Department of revenue, duties of — director, appointment of',
             ('mo', 'IV-51'): 'Appointments, how made — failure to confirm, effect of',
             ('mo', 'VI-19'): 'Certain cities may adopt charter form of government — procedure to frame and adopt — notice required — effect of'}
# sections printed inside the one before: "Section 6-A. Discrimination against persons prohibited. No person shall be ..."
INSIDE = {'me': r'Section (\d+)-([A-Z])\. (.+?)\. (?=[A-Z])', 'wa': r'<b>SECTION (\d+)(\([a-z]\)) ([A-Z ]+)\.</b> '}
# numbers read wrongly: Alabama's 93.10 as 93.1; in Georgia "Section VI, Article IX of the Constitution of 1976" as the start of a section
RENUMBER = {'al': {'IV-93.1': 'IV-93.10', 'XI-213.1': 'XI-213.10', 'XI-213.2': 'XI-213.20', 'XI-213.3': 'XI-213.30', 'XI-213.4': 'XI-213.40'},
            'ga': {f'VII-6.{n}': f'VII-4.{n}' for n in range(6, 14)}}
ENDED = {'ok': {f'XXVIII-{n}' for n in ('1', '1.a', '2', '3', '4', '5', '6', '7', '8', '9', '10')}}      # "Text effective until Oct. 1, 2018" (now XXVIII-A)


CREDIT = ('Preambles, newer amendments and constitution sections missing from that copy: State Democracy Research Initiative, University of Wisconsin '
          'Law School, 50 Constitutions, 50constitutions.org (last visited Dec. 29, 2026).')
BOOKLET = {'nm': ('New Mexico', 'Secretary of State', 'sos.nm.gov, as amended through 2024'), 'nd': ('North Dakota', 'Legislative Council', 'ndlegis.gov')}


def credit(st, src):
    """The state's source line, with the credit for its constitution's text."""
    if st in BOOKLET:
        name, body, site = BOOKLET[st]
        return src.replace(' and the constitution from its official copy, as collected', ', as collected').replace(
            ' No case annotations', f' Constitution from the PDF of the {name} {body} ({site}). No case annotations')
    return src if st not in load() or CREDIT in src else f'{src.rstrip()} {CREDIT}'


def booklet(st):
    """(outline, sections) of the constitutions read from the states' own PDFs (constitution_booklets.py): New Mexico, North Dakota."""
    f = {'nm': 'nm-1911', 'nd': 'nd-1889'}[st]
    d = json.loads((DATA.parent / f'{f}.json').read_text(encoding='utf-8'))
    out = [('Preamble', section(st, 'Preamble', 'Preamble', d['preamble']))]
    tree = [['Preamble', 'Preamble', '', 0]]
    for a in d['articles']:
        kids = []
        if not a['secs']:
            out.append((a['a'], section(st, a['a'], a['t'], a['intro'])))
            kids.append([a['a'], a['t'], '', 0])
        for i, s in enumerate(a['secs']):
            k = f"{a['a']}-{s['n']}"
            sec = section(st, k, s['h'], s['text'])
            if s.get('st'):
                sec['st'] = s['st']
            if not i and a.get('intro'):
                sec['notes'] = [['Introductory text', 'Introductory text', f"<p>{html.escape(a['intro'], quote=False)}</p>"]]
            out.append((k, sec))
            kids.append([k, sec['h'], sec.get('st', ''), 0])
        tree.append(['schedule', '', a['t'], kids] if a['a'] == 'SCH' else ['article', a['a'], a['t'], kids])
    return tree, out


SC_4A = 'Submission of Supreme Court rules to judiciary committees; disapproval by General Assembly'


def load():
    return json.loads(DATA.read_text(encoding='utf-8'))


def value(a):
    """'XI' -> 11, 'XIA' -> 11.1, 'XII0' (Maryland's article XI-I) -> 11.9, whose own letter would read as article XII"""
    if a == 'XII0':
        return 11.9
    m = re.match(r'([IVXL]*)([A-H]?)', a)
    n = prev = 0
    for c in reversed(m[1]):
        n += -ROMAN[c] if ROMAN[c] < prev else ROMAN[c]
        prev = max(prev, ROMAN[c])
    return n + (ord(m[2]) - 64) / 10 if m[2] else n


def order(k):
    """Sorts the sections of one article: 3, 3a, 3.1, 4, 25(b), 25(c)(1)"""
    return [(0, int(x), '') if x.isdigit() else (1, 0, x.lower()) for x in re.findall(r'\d+|[A-Za-z]+', k.split('-', 1)[-1])]


def label(st, k):
    if k == 'Preamble':
        return 'Preamble.'
    if k.startswith('SCH-'):
        return f'Transition Schedule, § {k[4:]}.' if st in ('il', 'mt', 'nd') else f'Schedule, § {k[4:]}.'
    if k.startswith('AM'):
        return f'Amend. {k[2:]}.'
    a, _, s = k.partition('-')
    a = 'XI-I' if a == 'XII0' else re.sub(r'^([IVXL]+)([A-H])$', r'\1-\2', a)
    if not s:
        return f'Art. {a}.'
    m = re.match(r'(\d+A?)\.(\d+)$', s) if st in ('ga', 'nj') else None
    return f'Art. {a}, § {m[1]}, ¶ {m[2]}.' if m else f'Art. {a}, § {s}.'


def clean(st, k, sec):
    """Takes page furniture out of one section, in place."""
    head, subs = FIXES.get((st, k), [None, []])
    end = HEAD_ENDS.get((st, k))
    if end and sec['h'].startswith(end + ' '):
        first = sec['h'][len(end) + 1:].rstrip('.') + '.'
        m = re.match(r'\(([a-z])\) ', first)
        sec['b'] = [[1, m[1], f'<b class="usc-num">({m[1]})</b> {first[m.end():]}'] if m else [0, '', first], *sec['b']]
        sec['h'] = end
    was = sec.get('h')
    if head:
        sec['h'] = head
    b = []
    for row in sec.get('b') or []:
        if st in CUTS and re.match(CUTS[st], row[2]):
            break
        t = row[2]
        for old, new in subs:
            t = re.sub(old, new, t)
        if st in TAILS:
            t = re.sub(TAILS[st], '', t)
        if t:
            b.append(row if t == row[2] else [*row[:2], t])
    if b or not sec.get('b'):
        if 'b' in sec:
            sec['b'] = b
    if k in ENDED.get(st, ()):
        sec['st'] = 'repealed'
    return sec['h'] != was


def section(st, k, head, text, old=None):
    """A section in the reader's form; what the old copy says of its adoption ("(Adopted November 5, 2024)") is kept."""
    from tocqueville_adapter import blocks, first_words
    lines = [' '.join(l.split()) for l in re.sub(r'(?m)^_+$|(?<!\w)_{2,}(?!\w)', '', text).split('\n')]
    b = blocks([l for l in lines if l], DOTS.get(st), False, join=False)
    was = (old or {}).get('b') or []
    words = lambda s: set(re.findall(r'[a-z]{4,}', s.lower()))  # noqa: E731
    have = words(' '.join(r[2] for r in was))
    if have and len(have & words(text)) > .6 * len(have):      # not when the old text was another section's
        m = re.search(r'\((?:Adopted|[Aa]mended|Added)\b[^a-z]*(?:by|at|[A-Z]\w+ \d).*$', was[-1][2])
        if m and m[0] not in text:
            b.append([0, '', m[0]])
    sec = {'n': (old or {}).get('n') or label(st, k), 'h': head or first_words(text), 'b': b}
    for f in ('hist', 'src', 'notes'):
        if (old or {}).get(f):
            sec[f] = old[f]
    if (st, k) == ('mo', 'XII-1'):      # the old copy ran a sentence of the 1945 schedule into its source line
        sec['src'], sec['hist'] = 'Const. of 1945.', [['Source: Const. of 1945', '1945', '', '']]
    return sec


def rows(nodes):
    for n in nodes:
        if isinstance(n[3], list):
            yield from rows(n[3])
        else:
            yield nodes, n


def mend(tk, tree, sections):
    """Mends the outline and the list of (key, section) of one constitution in place; returns the keys it changed or added."""
    st = tk[:-4]
    if not tk.endswith('cons') or len(st) != 2:
        return []
    G, S, changed = load().get(st, {}), dict(sections), []
    before = {k: json.dumps(s, ensure_ascii=False) for k, s in S.items()}
    for k in DROP.get(st, []):
        S.pop(k, None)
    if st == 'oh':      # two sections hold only their heading; their text stands at the end of the section before (VIII-6, XIII-3)
        for s in list(S.values()):
            for r in s.get('b') or []:
                m = re.match(r'Article ([IVXL]+), Section (\S+) \| (.+?) Effective: (\w+ \d+, \d{4}) (.+)', r[2])
                own = S.get(f'{m[1]}-{m[2]}') if m else None
                if own and [x[2] for x in own['b']] == [m[3]]:
                    own.update(h=m[3], b=[[0, '', m[5]]], hist=[[f'Effective: {m[4]}', m[4][-4:], '', '']], src=f'Effective: {m[4]}')
    for old, new in RENUMBER.get(st, {}).items():
        if old in S and new not in S:
            S = {new if k == old else k: {**s, 'n': label(st, new)} if k == old else s for k, s in S.items()}
    for k, s in S.items():
        clean(st, k, s)
    for k, (frm, head, title) in MOVED.get(st, {}).items():
        if frm in S and k not in S and json.dumps(S[frm].get('b')) != json.dumps(section(st, frm, *G[frm][:2])['b']):
            S[k] = {**S[frm], 'n': label(st, k), 'h': head}
            G = {**G, k: [head, '', title]}
            S[frm] = {'n': S[frm]['n'], 'h': S[frm]['h']}
    for k, (head, text, _title) in G.items():
        if text:
            old = S.get(k)
            if old and old.get('st'):
                old = {'n': old['n']}
            was = (old or {}).get('h', '')      # "On demand of the Mayor of …" are only the first words of the text that stood here
            S[k] = section(st, k, head or ('' if was.endswith('…') else was), text, old)
    for k in [k for k in S if st in INSIDE or (st, k) == ('sc', 'V-4')]:
        b, last = S[k].get('b') or [], None
        for i, r in enumerate(list(b)):
            m = re.match(INSIDE[st], r[2]) if st in INSIDE else re.match(r'(?=All rules and amendments to rules governing)', r[2])
            if m:
                a = k.split('-')[0]
                last = 'V-4A' if st == 'sc' else f'{a}-{m[1]}-{m[2]}' if st == 'me' else f'{a}-{m[1]}{m[2]}'
                h = SC_4A if st == 'sc' else m[3] if st == 'me' else m[3].capitalize().replace('supreme court', 'Supreme Court').replace('superior court', 'Superior Court')
                S[last] = {'n': label(st, last), 'h': h, 'b': [[*r[:2], r[2][m.end():]]]}
                S[k] = {**S[k], 'b': b[:i]} if len(S[k]['b']) == len(b) else S[k]
            elif last:
                S[last]['b'].append(r)
    # the outline
    for home, n in rows(tree):
        n[0] = RENUMBER.get(st, {}).get(n[0], n[0])
    if st == 'ga':      # words of the text taken for the titles of sections, and the section that never was
        for art in [n for n in tree if isinstance(n[3], list)]:
            groups = [g for g in art[3] if isinstance(g[3], list)]
            for g in groups:
                if g[2] == 'A' or g[2][:1] == ',' or g[2][:1].islower():
                    g[2] = ''
            if art[1] == 'VII' and [g[1] for g in groups][-2:] == ['4', '6']:
                groups[-2][3] += groups[-1][3]
                art[3].remove(groups[-1])
    at = {n[0]: (home, n) for home, n in rows(tree)}
    for k in [k for k in at if k not in S]:
        home, n = at.pop(k)
        home.remove(n)
    for k, s in S.items():
        if k in at:
            if before.get(k) != json.dumps(s, ensure_ascii=False):
                at[k][1][1:3] = [s['h'], s.get('st', '')]
            continue
        row = [k, s['h'], s.get('st', ''), 0]
        a = k.split('-')[0]
        if k == 'Preamble':
            tree.insert(0, row)
            home = tree
        else:
            pre = k.rsplit('.', 1)[0] + '.' if st in ('ga', 'nj') and '.' in k else a + '-'      # Georgia's outline has the sections of an article as groups
            home = next((h for x, (h, _) in at.items() if x.startswith(pre)), None) if '-' in k else None
            if home is None and st == 'ga' and '-' in k:      # Article VII, Section II-A
                art = next(n for n in tree if n[1] == a and isinstance(n[3], list))
                sec_no = pre.split('-')[1][:-1]
                home = []
                art[3].insert(next(i for i, g in enumerate(art[3]) if order(g[1]) > order(sec_no)), ['section', sec_no, '', home])
            if home is None:      # a new article
                keys = [next(rows([n]))[1][0].split('-')[0] for n in tree]
                if a[:2] == 'AM':
                    node = ['amendment', a[2:], G[k][2], []]
                    i = next((i for i, n in enumerate(tree) if n[0] == 'amendment' and int(re.match(r'\d+', n[1])[0]) > int(a[2:])), len(tree))
                elif a == 'SCH':
                    node, i = ['schedule', '', G[k][2], []], len(tree)
                else:
                    art = 'XI-I' if a == 'XII0' else re.sub(r'^([IVXL]+)([A-H])$', r'\1-\2', a)
                    node = ['article', art, G[k][2], []]
                    i = next((i for i in reversed(range(len(keys))) if re.fullmatch(r'[IVXL]+[A-H0]?', keys[i]) and value(keys[i]) < value(a)), keys[:1].count('Preamble') - 1) + 1
                tree.insert(i, node)
                home = node[3]
            i = next((i for i, n in enumerate(home) if not isinstance(n[3], list) and order(n[0]) > order(k)), len(home))
            home.insert(i, row)
        at[k] = (home, row)
    if st == 'oh':
        for n in tree:
            if isinstance(n[3], list) and all(not isinstance(x[3], list) for x in n[3]):
                n[3].sort(key=lambda x: order(x[0]))
    keep = [n[0] for _, n in rows(tree)]
    changed = [k for k in keep if before.get(k) != json.dumps(S[k], ensure_ascii=False)]
    sections[:] = [(k, S[k]) for k in keep]
    return changed
