"""Applies the checked corrections in data/flashcard_fixes.json to the flashcards.

docs/data/flashcards.js: wrong vote and author lines (compared
with docs/data/votes.js), sentences of the "Ruling" that were wrong or left over from cutting Oyez's account, and "Importance" texts that were cut off mid-sentence, were about another case or carried footnote numbers,
and "Background" sentences that were wrong or broken.
docs/data/fc-court-*.js ("Every case, term by term"): sentences of Oyez's conclusion that were wrong, cut off or about another case, on both the
"held" and the "which" card, and in the other places that quote it (docs/data/casesum, the research assistant's passages in docs/data/rs, the brief
authorities in site-data/auth); on the cards it also drops a bare "Yes." at the start and an ending cut off inside a case name.
An empty correction takes the line off the card. Safe to run again. Run after build_flashcards.pl,
build_flashcards_terms.py, build_case_index.py and scripts/summary_fixes.py, before scripts/fix_text.py:
    python scripts/flashcard_fixes.py
"""
import glob, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_flashcards_terms import ANSWER, mask, tidy, vote_line

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PATH = 'docs/data/flashcards.js'


def read(path):
    s = open(path, encoding='utf-8', newline='').read()
    i = s.index('=') + 1
    return s[:i], json.loads(s[i:].rstrip().rstrip(';')), s[len(s.rstrip().rstrip(';')):]


def write(path, head, data, tail):
    open(path, 'w', encoding='utf-8', newline='').write(head + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + tail)


def edit(text, edits):
    """replaces each wrong sentence with its correction, or drops it when the correction is empty."""
    for e in edits:
        if not (e['to'] and e['says'] in e['to'] and e['to'] in text):   # already done
            text = text.replace(e['says'], e['to'])
    return re.sub(r'\s+', ' ', text).replace(' <span class="fc-vote">', '<span class="fc-vote">').strip()


def note(back, words):
    """adds "Ruling corrected by AI." or the like to the card's source line, once."""
    if words in back:
        return back
    return re.sub(r'(<p class="fc-src">.*?)</p>', lambda m: f'{m[1]} {words}</p>', back, count=1, flags=re.S)


def term_cards(fixes):
    """corrects the cards of "Every case, term by term". The "which" card repeats the "held" text with the parties' names hidden."""
    done, V = 0, read('docs/data/votes.js')[1]
    for path in sorted(glob.glob('docs/data/fc-court-*.js')):
        head, F, tail = read(path)
        which = {c['c']: c for c in F['cards'] if c['k'] == 'which'}
        changed = 0
        for card in F['cards']:
            if card['k'] != 'held':
                continue
            m = re.search(r'<span class="fc-(?:sub|vote)">|<p class="fc-src">', card['b'])
            text, rest = (card['b'][:m.start()], card['b'][m.start():]) if m else (card['b'], '')
            rest = re.sub(r'(<span class="fc-vote">).*?(</span>)', lambda v: v[1] + html.escape(vote_line(V, card['c']), quote=False) + v[2], rest) if card['c'] in V['c'] else rest
            u = fixes['terms'].get(card['c'])
            new = tidy(edit(text, u['edits'] if u else []))
            if u and u.get('reworded'):
                rest = note(rest, 'Corrected by AI.')
            w = which.get(card['c'])
            front = 'Which case? ' + mask(new, F['cases'][card['c']]['n'])
            if new + rest == card['b'] and (not w or w['f'] == front):
                continue
            card['b'] = new + rest
            if w:
                w['f'] = front
            changed += 1
        if changed:
            write(path, head, F, tail)
        done += changed
    return done


COPY_NOTE = ' (Oyez’s account, corrected by AI.)'
bare = lambda t: ANSWER.sub('', t.strip(), count=1) if ANSWER.match(t.strip()) else t.strip()


def copies(fixes):
    """the same sentences in the case summaries, the research passages and the brief authorities. A case whose account is word for word that of
    another case with no correction of its own (Roth and Alberts) is only changed where the file names the case."""
    from summary_fixes import LITERAL
    plain = {i: ([{k: html.unescape(e[k]) for k in ('says', 'to')} for e in u['edits']], u.get('reworded')) for i, u in fixes['terms'].items()}

    def new(i, t):
        edits, reworded = plain[i]
        out = edit(t, edits)
        if out == t or len(out) < 40:
            return t
        return out + COPY_NOTE if reworded and COPY_NOTE not in out else out

    done, starts = 0, {}
    key = lambda t: bare(t)[:45]
    files = {}
    for path in sorted(glob.glob('docs/data/casesum/*.js')):
        s = open(path, encoding='utf-8', newline='').read()
        i = s.index('Object.assign(window.CASESUM,') + len('Object.assign(window.CASESUM,')
        D, end = json.JSONDecoder().raw_decode(s, i)
        files[path] = s[:i], D, s[end:]
        for cid, blocks in D.items():
            for b in blocks:
                if b[0] == 'Ruling' and b[1] == 'Oyez':
                    starts.setdefault(key(b[2]), set()).add(cid)
    only = {k: next(iter(v)) for k, v in starts.items() if len(v) == 1 and next(iter(v)) in plain}

    def one(m):
        t = json.loads(m[0]) if len(m[0]) > 60 else ''
        cid = only.get(key(t)) if t else None
        u = new(cid, t) if cid else t
        return m[0] if u == t else json.dumps(u, ensure_ascii=False)

    for path in glob.glob('docs/data/rs/t-*.js') + glob.glob('site-data/auth/*.js'):
        s = open(path, encoding='utf-8', newline='').read()
        t = LITERAL.sub(one, s)
        if t != s:
            open(path, 'w', encoding='utf-8', newline='').write(t)
            done += 1
    for path, (head, D, tail) in files.items():
        n = 0
        for cid, blocks in D.items():
            for b in blocks if cid in plain else ():
                if b[0] == 'Ruling' and b[1] == 'Oyez' and new(cid, b[2]) != b[2]:
                    b[2] = new(cid, b[2])
                    n += 1
        if n:
            write(path, head, D, tail)
            done += 1
    return done


def main():
    os.chdir(ROOT)
    fixes = json.load(open('data/flashcard_fixes.json', encoding='utf-8'))
    start, F, tail = read(PATH)
    done = 0
    for card in F['cards']:
        was = card['b']
        v = fixes['votes'].get(card['c'])
        if v:
            card['b'] = re.sub(r'<span class="fc-vote">.*?</span>', lambda m: f'<span class="fc-vote">{html.escape(v["to"], quote=False)}</span>' if v['to'] else '', card['b'])
        u = fixes['rulings'].get(card['c'])
        if u:
            head, rule, rest = card['b'].partition('<h4>Ruling</h4><p>')
            text, end, rest = rest.partition('</p>')
            text = edit(text, u['edits'])
            card['b'] = head + rule + text + end + rest
            if u.get('reworded'):
                card['b'] = note(card['b'], 'Ruling corrected by AI.')
        u = fixes['backgrounds'].get(card['c'])
        if u:
            head, title, rest = card['b'].partition('<h4>Background</h4><p>')
            text, end, rest = rest.partition('</p>')
            card['b'] = head + title + edit(text, u['edits']) + end + rest
            if u.get('reworded'):
                card['b'] = note(card['b'], 'Background corrected by AI.')
        m = fixes['importance'].get(card['c'])
        if m:
            card['b'] = re.sub(r'<div class="fc-sec"><h4>Importance</h4><p>.*?</p></div>',
                               lambda x: f'<div class="fc-sec"><h4>Importance</h4><p>{m["to"]}</p></div>' if m['to'] else '', card['b'], flags=re.S)
        done += card['b'] != was
    write(PATH, start, F, tail)
    print(f'flashcard fixes: {done} cards changed, and {term_cards(fixes)} cases in the term decks; {copies(fixes)} other files')


if __name__ == '__main__':
    main()
