"""State constitutions (#/state-constitution): the text of a state's constitution, section by section, linked to the
state supreme court decisions that cite each section (PLANS/duet-illinois-constitution.md). Illinois so far.

Source text: data/state-const/<st>-<year>/ holds one plain-text file per page of the official copy (for Illinois, the
Legislative Reference Bureau's pages on lrb.ilga.gov: conp = preamble, con1..con14 = articles, contrans = transition
schedule; conampro.tsv = the amendments proposed since 1970 and the votes), with the page's text run together on one line,
each section starting "SECTION n. TITLE" and ending with the bureau's "(Source: ...)" note.

    python scripts/build_state_constitution.py --build          # data/state-const/ -> docs/data/state-const/il-1970.js
    python scripts/build_state_constitution.py --cites          # docs/data/state-court-index/il-*.js -> docs/data/state-const/il-cites.js
    python scripts/build_state_constitution.py --all            # both
    python scripts/build_state_constitution.py --check il       # fetch the official pages again and report any text that differs
    python scripts/build_state_constitution.py --fetch il       # same, and overwrite data/state-const/ with the fresh text

--cites needs the state court index that scripts/build_state_cases.py --index writes (PR #50's PC run); without it the
constitution pages say that the decisions have not been added yet. --check and --fetch make web requests (16 pages, 10 s
apart as ilga.gov's robots.txt asks); the rest work offline.
"""
import argparse
import glob
import html
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, 'data', 'state-const')
OUT_DIR = os.path.join(ROOT, 'docs', 'data', 'state-const')
IX_DIR = os.path.join(ROOT, 'docs', 'data', 'state-court-index')

ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV']

# One entry per constitution: where its text comes from and when it was in force. Only 1970 has text so far; the earlier
# ones are listed so decisions citing them can still be grouped (their pages list the decisions without the text).
STATES = {
    'il': {
        'state': 'Illinois', 'bb': 'Ill.',
        'base': 'https://lrb.ilga.gov/Commission/lrb/',
        'home': 'https://www.ilga.gov/legislation/constitution',
        'credit': 'Legislative Reference Bureau, Illinois General Assembly',
        'cons': [
            # year, in force from (ISO date), text on this site
            ('1818', '1818-08-26', False),
            ('1848', '1848-04-01', False),
            ('1870', '1870-08-08', False),
            ('1970', '1971-07-01', True),
        ],
        '1970': {
            'title': 'Constitution of the State of Illinois',
            'adopted': 'Adopted at special election on December 15, 1970; in force July 1, 1971',
            'pages': ['conp'] + [f'con{i}' for i in range(1, 15)] + ['contrans'],
            'articles': {
                1: 'Bill of Rights', 2: 'The Powers of the State', 3: 'Suffrage and Elections', 4: 'The Legislature',
                5: 'The Executive', 6: 'The Judiciary', 7: 'Local Government', 8: 'Finance', 9: 'Revenue',
                10: 'Education', 11: 'Environment', 12: 'Militia', 13: 'General Provisions', 14: 'Constitutional Revision',
            },
        },
    },
}


def atomic_write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    os.replace(path + '.tmp', path)


def js_assign(var, key, obj):
    """window.VAR=window.VAR||{};window.VAR["key"]={json}; on one line."""
    return f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]=' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + ';'


# ---------------------------------------------------------------- parse the page text

RX_SECTION = re.compile(r'(?:^|\s)SECTION (\d+(?:\.\d+)?)\.\s')
RX_SOURCE = re.compile(r'\s*\(Source: ([^)]*)\)\s*$')
RX_SUB = re.compile(r'\(([a-z])\) ')


def split_title(s):
    """'SEARCHES, SEIZURES, PRIVACY AND INTERCEPTIONS The people shall ...' -> (title, body). The title is the run of
    upper-case words; the body starts at the first word with a lower-case letter (or a lone "A" before one), "(" or a quote."""
    toks = s.split(' ')
    i = 0
    while i < len(toks):
        t = toks[i]
        if not t:
            i += 1
            continue
        if t[0] in '("' or re.search(r'[a-z]', t):
            break
        if t == 'A' and i + 1 < len(toks) and re.search(r'[a-z]', toks[i + 1]):
            break
        i += 1
    title = ' '.join(toks[:i]).strip().rstrip('.').strip()
    return title, ' '.join(toks[i:]).strip()


def paragraphs(body):
    """Break a section into its lettered subsections: a "(a) " that opens the text, then "(b) ", "(c) " ... in order, each
    starting where a sentence ended. Numbered items and "(i)" clauses inside a sentence stay in place."""
    out, start, want = [], 0, 'a'
    for m in RX_SUB.finditer(body):
        if m.group(1) != want:
            continue
        pre = body[:m.start()].rstrip()
        if m.start() and not (pre.endswith(('.', ':', ';', '."')) or pre.endswith('(Removed)')):
            continue
        if m.start() > start:
            out.append(body[start:m.start()].strip())
        start = m.start()
        want = chr(ord(want) + 1)
    out.append(body[start:].strip())
    return [p for p in out if p]


def title_case(t):
    small = {'and', 'or', 'of', 'the', 'to', 'for', 'in', 'on', 'by', 'from', 'a', 'an', 'other', 'than'}
    words = t.lower().split(' ')
    res = []
    for i, w in enumerate(words):
        if i and w in small and w not in ('other', 'than'):
            res.append(w)
        else:
            res.append('-'.join(p if j and p in small else p[:1].upper() + p[1:] for j, p in enumerate(w.split('-'))))
    s = ' '.join(res)
    return s.replace("State'S", "State's").replace("Victims'", "Victims'").replace("Workers'", "Workers'")


def parse_page(text, art):
    """-> list of units: {id, art, sec, title, label, p: [paragraphs], src}"""
    text = ' '.join(text.split())
    units = []
    ms = list(RX_SECTION.finditer(text))
    intro = text[:ms[0].start()].strip() if ms else text.strip()
    if art in ('pre', 'ts') and intro:
        src = RX_SOURCE.search(intro)
        body = intro[:src.start()] if src else intro
        if art == 'pre':
            body = re.sub(r'^PREAMBLE\s+', '', body)
        units.append({'id': 'pre' if art == 'pre' else 'ts.0', 'art': art, 'sec': '', 'title': 'Preamble' if art == 'pre' else 'Schedule provisions',
                      'p': [body.strip()], 'src': src.group(1).strip() if src else ''})
    for i, m in enumerate(ms):
        chunk = text[m.end():ms[i + 1].start() if i + 1 < len(ms) else len(text)].strip()
        src = RX_SOURCE.search(chunk)
        if src:
            chunk = chunk[:src.start()].strip()
        title, body = split_title(chunk)
        sec = m.group(1)
        uid = f'{art}.{sec}'
        units.append({'id': uid, 'art': art, 'sec': sec, 'title': title_case(title), 'p': paragraphs(body), 'src': src.group(1).strip() if src else ''})
    return units


def build(st, year):
    S = STATES[st]
    C = S[year]
    d = os.path.join(SRC_DIR, f'{st}-{year}')
    units = []
    for page in C['pages']:
        with open(os.path.join(d, page + '.txt'), encoding='utf-8') as f:
            text = f.read()
        art = 'pre' if page == 'conp' else 'ts' if page == 'contrans' else page[3:]
        for u in parse_page(text, art):
            a = u['art']
            if a == 'pre':
                u['label'] = 'Preamble'
            elif a == 'ts':
                u['label'] = 'Transition Schedule' + (f', Section {u["sec"]}' if u['sec'] else '')
            else:
                u['label'] = f'Article {ROMAN[int(a)]}, Section {u["sec"]}'
            u['url'] = S['base'] + page + '.htm'
            units.append(u)
    amend = []
    p = os.path.join(d, 'conampro.tsv')
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f:
            for line in f:
                c = line.rstrip('\n').split('\t')
                if len(c) == 6:
                    amend.append([int(c[0]), c[1], c[2], int(c[3]), int(c[4]), int(c[5])])
    ids = [u['id'] for u in units]
    dup = {x for x in ids if ids.count(x) > 1}
    if dup:
        sys.exit(f'duplicate section ids: {sorted(dup)}')
    bad = [u['id'] for u in units if not u['p'] or (u['art'] not in ('pre', 'ts') and not u['title'])]
    if bad:
        sys.exit(f'sections without a title or text: {bad}')
    arts = [{'n': n, 'r': ROMAN[n], 't': t} for n, t in C['articles'].items()]
    out = {'state': S['state'], 'st': st, 'year': year, 'title': C['title'], 'adopted': C['adopted'], 'bb': S['bb'],
           'home': S['home'], 'credit': S['credit'], 'arts': arts, 'units': units, 'amend': amend,
           'cons': [[y, frm, has] for y, frm, has in S['cons']]}
    atomic_write(os.path.join(OUT_DIR, f'{st}-{year}.js'), js_assign('STATE_CONST', f'{st}-{year}', out))
    n_am = sum(1 for u in units if u['src'].startswith('Amendment'))
    print(f'{st}-{year}: {len(units)} units ({n_am} as amended), {len(amend)} proposed amendments -> docs/data/state-const/{st}-{year}.js')


# ---------------------------------------------------------------- decisions citing each section

def con_year(st, date, given):
    """The constitution a provision refers to: the year the opinion names, else the one in force on the decision date."""
    if given:
        return given
    cur = STATES[st]['cons'][0][0]
    for y, frm, _ in STATES[st]['cons']:
        if (date or '') >= frm:
            cur = y
    return cur


def cites(st, ix_dir=IX_DIR, out_dir=OUT_DIR):
    files = sorted(glob.glob(os.path.join(ix_dir, f'{st}-*.js')))
    if not files:
        print(f'{st}: no state court index in docs/data/state-court-index/ yet (scripts/build_state_cases.py --index {st}); nothing written')
        return
    by = {}
    n = 0
    for fn in files:
        with open(fn, encoding='utf-8') as f:
            s = f.read()
        m = re.search(r'\]=(\[.*\]);\s*$', s, re.S)
        if not m:
            print(f'  skipped {os.path.basename(fn)}: unexpected format')
            continue
        for e in json.loads(m.group(1)):
            for p in e.get('ik') or []:
                pm = re.match(r'^(?:(\d{4}) )?(\d+)\.(\d+)$', p)
                if not pm:
                    continue
                y = con_year(st, e.get('d'), pm.group(1))
                key = f'{pm.group(2)}.{pm.group(3)}'
                by.setdefault(y, {}).setdefault(key, []).append([e.get('i'), (e.get('d') or '')[:10], e.get('n'), e.get('c') or ''])
                n += 1
    for y in by:
        for key in by[y]:
            by[y][key].sort(key=lambda r: r[1], reverse=True)
    atomic_write(os.path.join(out_dir, f'{st}-cites.js'), js_assign('STATE_CONST_CITES', st, by))
    print(f'{st}: {n} section citations from {len(files)} index files -> docs/data/state-const/{st}-cites.js '
          + ', '.join(f'{y}: {sum(len(v) for v in by[y].values())}' for y in sorted(by)))


# ---------------------------------------------------------------- compare with the official pages

def page_text(raw):
    """The official page's text, run together on one line as the files in data/state-const/ keep it."""
    s = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', raw)
    s = re.sub(r'(?s)<[^>]+>', ' ', s)
    s = html.unescape(s).replace('\xa0', ' ')
    s = ' '.join(s.split())
    # keep what lies between the page headings and the "to preceding/next Article" links
    s = re.sub(r'^.*?Constitution of the State of Illinois\s+(?:ARTICLE [IVX]+\s+[A-Z ,\-]+?\s+(?=SECTION)|TRANSITION SCHEDULE\s+|PREAMBLE\s+(?=We,))', '', s, count=1)
    s = re.split(r'\s+to (?:preceding|next) Article|\s+to Preamble|\s+to Transition Schedule|\s+to main Constitution page', s)[0]
    return s.strip()


def fetch(st, write):
    try:
        import truststore  # the OS certificate store fills in intermediate certificates the server does not send
        truststore.inject_into_ssl()
    except ImportError:
        pass
    S = STATES[st]
    year = '1970'
    d = os.path.join(SRC_DIR, f'{st}-{year}')
    diffs = 0
    for i, page in enumerate(S[year]['pages']):
        if i:
            time.sleep(10)
        req = urllib.request.Request(S['base'] + page + '.htm', headers={'User-Agent': 'LexConstitutio/1.0 (state constitution reader)'})
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode('utf-8', 'replace')
        new = page_text(raw)
        if page == 'conp':
            new = 'PREAMBLE ' + new if not new.startswith('PREAMBLE') else new
        p = os.path.join(d, page + '.txt')
        old = ' '.join(open(p, encoding='utf-8').read().split()) if os.path.exists(p) else ''
        if new != old:
            diffs += 1
            a, b = old.split(' '), new.split(' ')
            k = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
            print(f'{page}: differs at word {k}: ...{" ".join(a[max(0, k - 6):k + 8])}...  vs  ...{" ".join(b[max(0, k - 6):k + 8])}...')
            if write:
                atomic_write(p, new + '\n')
        else:
            print(f'{page}: same')
    print(f'{diffs} page(s) differ' + (' (written; run --build)' if write and diffs else ''))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--cites', action='store_true')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--check', metavar='ST')
    ap.add_argument('--fetch', metavar='ST')
    ap.add_argument('--ix', default=IX_DIR, help='state court index folder for --cites (default docs/data/state-court-index; for tests)')
    ap.add_argument('--out', default=OUT_DIR, help='output folder for --cites (default docs/data/state-const; for tests)')
    a = ap.parse_args()
    if a.check or a.fetch:
        return fetch(a.check or a.fetch, bool(a.fetch))
    if not (a.build or a.cites or a.all):
        ap.print_help()
        return
    for st, S in STATES.items():
        if a.build or a.all:
            for y, _, has in S['cons']:
                if has:
                    build(st, y)
        if a.cites or a.all:
            cites(st, a.ix, a.out)


if __name__ == '__main__':
    main()
