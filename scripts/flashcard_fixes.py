"""Applies the checked corrections in data/flashcard_fixes.json to docs/data/flashcards.js: wrong vote and author lines (compared
with docs/data/votes.js), sentences of the "Ruling" that were wrong or left over from cutting Oyez's account, and "Importance" texts that were cut off mid-sentence, were about another case or carried footnote numbers.
An empty correction takes the line off the card. Safe to run again. Run after build_flashcards.pl and scripts/summary_fixes.py, before
scripts/fix_text.py:
    python scripts/flashcard_fixes.py
"""
import html, json, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PATH = 'docs/data/flashcards.js'


def main():
    os.chdir(ROOT)
    fixes = json.load(open('data/flashcard_fixes.json', encoding='utf-8'))
    s = open(PATH, encoding='utf-8', newline='').read()
    i = s.index('=') + 1
    F, tail = json.loads(s[i:].rstrip().rstrip(';')), s[len(s.rstrip().rstrip(';')):]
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
            for e in u['edits']:
                if not (e['says'] in e['to'] and e['to'] in text):   # already done
                    text = text.replace(e['says'], e['to'])
            text = re.sub(r'\s+', ' ', text).replace(' <span class="fc-vote">', '<span class="fc-vote">').strip()
            card['b'] = head + rule + text + end + rest
            if u.get('reworded') and 'Ruling corrected by AI.' not in card['b']:
                card['b'] = re.sub(r'(<p class="fc-src">.*?)</p>', r'\1 Ruling corrected by AI.</p>', card['b'], flags=re.S)
        m = fixes['importance'].get(card['c'])
        if m:
            card['b'] = re.sub(r'<div class="fc-sec"><h4>Importance</h4><p>.*?</p></div>',
                               lambda x: f'<div class="fc-sec"><h4>Importance</h4><p>{m["to"]}</p></div>' if m['to'] else '', card['b'], flags=re.S)
        done += card['b'] != was
    open(PATH, 'w', encoding='utf-8', newline='').write(s[:i] + json.dumps(F, ensure_ascii=False, separators=(',', ':')) + tail)
    print(f'flashcard fixes: {done} cards changed')


if __name__ == '__main__':
    main()
