"""Puts right the one-line case summaries that misstate the ruling, are garbled or stop short of saying what was decided, and the slips in the questions presented.

The line at the top of a Supreme Court case page (scotus.js "ds") comes from Oyez. data/summary_fixes.json lists the lines that
were read against the opinion and found wrong, each in one of these forms:
  "text" + "docket"          an AI disposition from the linked Supreme Court docket, with the order date
  "use": "official holding"  the case has a holding on supremecourt.gov ("h"), so Oyez's line is dropped and the page shows that
  "lead" + "quote"           a short lead-in written by AI, then the Court's own words; the line says so at its end
  "text"                     Oyez's own line put right by AI; the line says so at its end
  "misprint"                 Oyez's own line with a doubled, missing or misspelled word repaired, nothing else
Its "questions" are the questions presented (scotus.js "q"), also Oyez's: misprints repaired, and the few that asked about the wrong
law or issue reworded by AI, which the question then says.
Corrected lines go into scotus.js and into every file that holds a copy (case summaries, research index passages, brief
authorities, flashcards, the ruling game, argument maps, and the pages' small files, whose own builders this script runs).

Safe to run again: a line that is already right is left alone, and a line Oyez has since rewritten is reported, not touched.
build_extras.pl rebuilds scotus.js from the Oyez downloads and brings the old lines back, so run this after it:
    python scripts/summary_fixes.py            apply
    python scripts/summary_fixes.py --check    exit 1 if any old line is still on the site
    python scripts/summary_fixes.py --quotes   also read each opinion and check that its quotation is there word for word
"""
import glob, html, json, os, re, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
D = 'docs/data/'
NOTE_QUOTE = ' (Replaces Oyez’s line: lead-in written by AI, quotation from the opinion.)'
NOTE_TEXT = ' (Oyez’s line, corrected by AI.)'
NOTE_QUESTION = ' (Oyez’s question, corrected by AI.)'
LITERAL = re.compile(r'"(?:[^"\\]|\\.)*"')
OPINIONS = 'https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev/scotus/op/'


def load(name):
    s = open(D + name, encoding='utf-8').read()
    i = s.index('=') + 1
    return s[:i], json.loads(s[i:].rstrip().rstrip(';'))


def save(path, text):
    if open(path, encoding='utf-8', newline='').read() == text:
        return 0
    open(path, 'w', encoding='utf-8', newline='').write(text)
    return 1


def save_js(name, head, data):
    old = open(D + name, encoding='utf-8', newline='').read()
    return save(D + name, head + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + old[len(old.rstrip().rstrip(';')):])


def nest(q):
    """the quotation's own quotation marks become single ones inside ours"""
    q = re.sub(r'(^|[\s(\[—-])"', r'\1“', q).replace('"', '”')
    return q.replace('“', '‘').replace('”', '’')


def new_line(f):
    """the corrected line, or None when the page should fall back to the official holding"""
    if f.get('use'):
        return None
    if f.get('misprint'):
        return f['misprint']
    if f.get('docket'):
        return f"{f['text']} (Corrected by AI from Supreme Court docket {f['docket']}, {f['order_date']}.)"
    if f.get('text'):
        return f['text'] + NOTE_TEXT
    q = nest(f['quote'])
    if not re.search(r'[.?!]’?$', q):   # American style: the full stop goes inside
        q = re.sub(r'[,;:]?(’?)$', r'.\1', q, count=1)
    return f"{f['lead']} “{q}”{NOTE_QUOTE}"


def new_question(f):
    return f['to'] + (NOTE_QUESTION if f['kind'] == 'reworded' else '')


def said(line):
    """the line as the flashcards, games and brief authorities word it ("The Court held ...")"""
    from build_flashcards_terms import holding_text
    return holding_text(line)


def cut_like(old, shown, new):
    """`shown` is `old` cut short with an ellipsis: the new line cut to the same length"""
    n = len(shown) - 1
    return new if len(new) <= n else new[:n].rsplit(' ', 1)[0].rstrip('.,;:') + '…'


def copies(fixes, C, asked):
    """{old wording: new wording} for every way a copy words the line or the question"""
    from build_games import plain
    out = {}
    for f in asked.values():
        for a in {f['was'], plain(f['was'])}:
            out[a] = new_question(f)
            out[html.escape(a, quote=False)] = html.escape(new_question(f), quote=False)
    for i, f in fixes.items():
        new = new_line(f) or C[i]['h']
        for a, b in ((f['was'], new), (said(f['was']), said(new))):
            out[a] = b
            out[html.escape(a, quote=False)] = html.escape(b, quote=False)
    return out


def patch_text(s, to, starts):
    def one(m):
        raw = m.group(0)
        if len(raw) < 40:
            return raw
        t = json.loads(raw)
        if t in to:
            return json.dumps(to[t], ensure_ascii=False)
        if t.endswith('…') and t[:30] in starts:
            for old in starts[t[:30]]:
                if old.startswith(t[:-1]):
                    return json.dumps(cut_like(old, t, to[old]), ensure_ascii=False)
        return raw
    return LITERAL.sub(one, s)


def flashcards(fixes, C, asked):
    from build_flashcards_terms import esc, mask
    from build_games import plain
    n = 0
    for path in ['flashcards.js'] + sorted(os.path.basename(p) for p in glob.glob(D + 'fc-court-*.js')):
        head, F = load(path)
        for card in F['cards']:
            q = asked.get(card['c'])
            if q:
                for a in (esc(q['was']), esc(plain(q['was']))):
                    if a in card['f'] and esc(new_question(q)) not in card['f']:
                        card['f'] = card['f'].replace(a, esc(new_question(q)))
            f = fixes.get(card['c'])
            if not f:
                continue
            c = C[card['c']]
            old, new = esc(said(f['was'])), esc(said(new_line(f) or c['h']))
            if old in card['b']:
                b = card['b'].replace(old, new)
                if f.get('use'):   # the official holding now is the answer: don't give it twice, and credit it
                    b = b.replace(f'<span class="fc-sub">Official holding: {new}</span>', '')
                    b = re.sub(r'Summary from <a href="https://www\.oyez\.org.*?CC BY-NC 4\.0</a>\)\.', 'Holding from <a href="https://www.supremecourt.gov/opinions/slipopinion.aspx" target="_blank" rel="noopener">supremecourt.gov</a>.', b)
                card['b'] = b
            if f.get('docket') and new in card['b'] and f['source'] not in card['b']:
                source = html.escape(f['source'], quote=True)
                link = f'<a href="{source}" target="_blank" rel="noopener">Supreme Court docket</a>.'
                card['b'] = card['b'].replace('<p class="fc-src">', f'<p class="fc-src">Disposition from the {link} ', 1)
            if card['k'] == 'which' and card['f'].startswith('Which case? '):
                name = F['cases'][card['c']]['n']
                if card['f'] != 'Which case? ' + mask(new, name):
                    card['f'] = 'Which case? ' + mask(new, name)
        n += save_js(path, head, F)
    return n


def games(fixes, C, asked):
    """The ruling game shows no sources, so it leaves out the cases whose line now holds AI words or a quotation; and no wrong
    answer may be a line that was wrong for its own case."""
    from build_games import holding, plain
    slips = {i: f for i, f in fixes.items() if f.get('misprint')}   # these keep Oyez's words, so they can stay
    fixes = {i: f for i, f in fixes.items() if not f.get('misprint')}
    mend = {holding(f['was']): holding(f['misprint']) for f in slips.values()}
    head, G = load('games.js')
    bad = {holding(f['was']) for f in fixes.values()}
    for r in G['ruling']:
        r['a'], r['d'] = mend.get(r['a'], r['a']), [mend.get(x, x) for x in r['d']]
    spare = [r['a'] for r in G['ruling'] if r['c'] not in fixes and r['a'] not in bad]
    keep = []
    for r in G['ruling']:
        if r['c'] in fixes:
            continue
        if r['c'] in asked and r['q'] == plain(asked[r['c']]['was']):
            r['q'] = new_question(asked[r['c']])
        if any(x in bad for x in r['d']):
            r['d'] = [x for x in r['d'] if x not in bad]
            near = sorted((x for x in spare if x != r['a'] and x not in r['d']), key=lambda x: (abs(len(x) - len(r['a'])), x))
            r['d'] += near[:3 - len(r['d'])]
        keep.append(r)
    G['ruling'] = keep
    for o in G['overruled']:
        if o['old'] in fixes and o.get('h') == holding(fixes[o['old']]['was']):
            o['h'] = said(new_line(fixes[o['old']]) or C[o['old']]['h'])
    return save_js('games.js', head, G)


def main(check=False, quotes=False):
    os.chdir(ROOT)
    J = json.load(open('data/summary_fixes.json', encoding='utf-8'))
    fixes, asked = J['cases'], J['questions']
    head, S = load('scotus.js')
    C = {c['id']: c for c in S['cases']}
    skip = [i for i, f in fixes.items() if i not in C or C[i].get('ds') not in (f['was'], new_line(f)) or (f.get('use') and not C[i].get('h'))]
    for i in skip:
        print('  left alone (the line on the site is no longer the one that was checked):', i)
    fixes = {i: f for i, f in fixes.items() if i not in skip}
    old = [i for i, f in fixes.items() if C[i].get('ds') == f['was']]
    late = [i for i, f in asked.items() if i not in C or C[i].get('q') not in (f['was'], new_question(f))]
    for i in late:
        print('  question left alone (no longer the one that was checked):', i)
    asked = {i: f for i, f in asked.items() if i not in late}
    old_q = [i for i, f in asked.items() if C[i]['q'] == f['was']]
    # Replace a conflicting date only when it is still the specific value that was reviewed.
    dates = {i: f for i, f in fixes.items() if 'was_date' in f and C[i].get('d') == f['docket']}
    stale_dates = [i for i, f in dates.items() if C[i].get('dec') != f['order_date']]
    for i in stale_dates:
        if C[i].get('dec') != dates[i]['was_date']:
            print('  date left alone (no longer the reviewed date):', i)
        elif not check:
            C[i]['dec'] = dates[i]['order_date']
    if quotes:
        check_quotes(fixes)
    if check:
        print(f'summary fixes: {len(fixes)} lines and {len(asked)} questions checked, {len(old)} and {len(old_q)} old ones still in scotus.js')
        return 1 if old or old_q or stale_dates else 0
    for i in old:
        new = new_line(fixes[i])
        if new is None:
            del C[i]['ds']
        else:
            C[i]['ds'] = new
    for i in old_q:
        C[i]['q'] = new_question(asked[i])
    n = save_js('scotus.js', head, S)
    to, starts = copies(fixes, C, asked), {}
    for a in to:
        starts.setdefault(a[:30], []).append(a)
    # case summaries: a dropped line leaves the official holding, already the first block
    for p in glob.glob(D + 'casesum/*.js'):
        s = open(p, encoding='utf-8', newline='').read()
        for i, f in fixes.items():
            if f.get('use'):
                s = s.replace('["Summary","Oyez",' + json.dumps(f['was'], ensure_ascii=False) + '],', '')
        n += save(p, patch_text(s, to, starts))
    official = {json.dumps(said(f['was']), ensure_ascii=False): json.dumps(C[i]['h'], ensure_ascii=False) for i, f in fixes.items() if f.get('use')}
    for p in glob.glob('site-data/auth/*.js'):
        s = open(p, encoding='utf-8', newline='').read()
        for a in re.findall(r'"sum":("(?:[^"\\]|\\.)*"),"sumSrc":"Oyez"', s):
            if a in official:
                s = s.replace(f'"sum":{a},"sumSrc":"Oyez"', f'"sum":{official[a]},"sumSrc":"Holding (supremecourt.gov)"')
        n += save(p, patch_text(s, to, starts))
    p = D + 'doctrine-evolution.js'   # "How the test changed": [text, source] beside each case
    if os.path.exists(p):
        s = open(p, encoding='utf-8', newline='').read()
        for i, f in fixes.items():
            if f.get('use'):
                s = s.replace('[' + json.dumps(f['was'], ensure_ascii=False) + ',"Summary (Oyez)"]', '[' + json.dumps(C[i]['h'], ensure_ascii=False) + ',"Holding (supremecourt.gov)"]')
        n += save(p, patch_text(s, to, starts))
    for p in glob.glob(D + 'rs/t-*.js') + glob.glob(D + 'argument-maps/*.js') + glob.glob(D + 'doctrine-paths/*.js'):
        s = open(p, encoding='utf-8', newline='').read()
        for i, f in fixes.items():
            if f.get('use') and 'doctrine-paths' in p:
                s = s.replace('["Summary","Oyez",' + json.dumps(said(f['was']), ensure_ascii=False), '["Holding","supremecourt.gov",' + json.dumps(C[i]['h'], ensure_ascii=False))
        n += save(p, patch_text(s, to, starts))
    n += flashcards(fixes, C, asked) + games(fixes, C, asked)
    for b in ('build_case_shards.py', 'build_page_picks.py', 'build_timelines.py'):
        subprocess.run([sys.executable, 'scripts/' + b], check=True, stdout=subprocess.DEVNULL)
    print(f'summary fixes: {len(old)} lines and {len(old_q)} questions corrected, {len(fixes) + len(asked) - len(old) - len(old_q)} already right, {n} files changed (and the small files the page builders write)')
    return 0


def check_quotes(fixes):
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    norm = lambda t: re.sub(r"[\s“”\"‘’'`]+", '', t).replace('—', '-').replace('–', '-').lower()

    def one(x):
        i, f = x
        if not f.get('quote'):
            return None
        name = i.replace('/', '_') + '.js'
        try:
            if os.path.exists(D + 'op/' + name):
                s = open(D + 'op/' + name, encoding='utf-8').read()
            else:
                s = urllib.request.urlopen(urllib.request.Request(OPINIONS + name, headers={'User-Agent': 'LexConstitutio-build/1.0'}), timeout=40).read().decode('utf-8')
        except Exception as e:
            return f'{i}: opinion not read ({e})'
        o = json.loads(s[s.rindex('={') + 1:].rstrip().rstrip(';'))
        court = ' '.join(p[0] if isinstance(p, list) else p for x in o['ops'] if x['k'] in ('majority', 'plurality', 'lead', 'percuriam', 'unanimous') for p in x['p'])
        return None if norm(f['quote']) in norm(court) else f'{i}: quotation not found in the opinion of the Court'
    with ThreadPoolExecutor(6) as ex:
        bad = [b for b in ex.map(one, fixes.items()) if b]
    print('quotations:', sum(1 for f in fixes.values() if f.get('quote')), 'checked,', len(bad), 'to look at')
    for b in bad:
        print('  ', b)


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv, '--quotes' in sys.argv))
