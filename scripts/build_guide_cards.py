#!/usr/bin/env python3
"""Build docs/data/guide-cards.js: flashcards drawn only from the Guide's own text.

Sources (all shown on the Guide topic pages):
  - guide.js            tagline + the Wikipedia overview (CC BY-SA 4.0)      -> 'ov' cards
  - quizzes.js 'guide'  the five quiz questions per topic, with explanations -> 'quiz' cards
  - foundations.js      OpenStax American Government 3e reading (CC BY 4.0)  -> 'sec' cards
Each card carries 't' (Guide topic id) so the app can link back to the passage. Nothing is invented:
answers are the Guide's own sentences (trimmed at sentence boundaries) or the quiz's marked-correct option.
Run:  python scripts/build_guide_cards.py   (then sh scripts/stamp.sh)
"""
import json, re, html, os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'data')


def load(f):
    s = open(os.path.join(D, f), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


SPLIT = re.compile(r'(?<=[a-z0-9\)\"”]\.)\s+(?=[A-Z“\"])')
ABBR = re.compile(r'\b(v|vs|No|Nos|Inc|Co|Corp|St|Mr|Mrs|Dr|Jr|Sr|cf|ed|e\.g|i\.e)\.$')


def sentences(text):
    parts, cur = [], ''
    for p in SPLIT.split(text.strip()):
        cur = (cur + ' ' + p).strip() if cur else p
        if ABBR.search(cur):
            continue
        parts.append(cur); cur = ''
    if cur:
        parts.append(cur)
    return parts


def lead(text, n_max=2, char_max=420):
    out = ''
    for i, s in enumerate(sentences(text)):
        if i >= n_max or (out and len(out) + len(s) > char_max):
            break
        out = (out + ' ' + s).strip()
    return out


e = lambda s: html.escape(s, quote=False)


def main():
    G = load('guide.js')['topics']
    Q = load('quizzes.js')['guide']
    FO = load('foundations.js')['topics']
    cards = []
    for t in G:
        tid, title = t['id'], t['title']
        ov = lead(t['wiki']['text'])
        cards.append({'id': f'g:{tid}|ov', 't': tid, 'k': 'ov',
                      'f': f'<p>The Guide topic <b>{e(title)}</b>: what is it about?</p>',
                      'b': f'<p><b>{e(t["tagline"])}</b></p><p>{e(ov)}</p>'})
        for i, q in enumerate(Q.get(tid, [])):
            ans = q['o'][q['a']]
            cards.append({'id': f'g:{tid}|q{i}', 't': tid, 'k': 'quiz',
                          'f': f'<p>{e(q["q"])}</p>',
                          'b': f'<p><b>{e(ans)}</b></p><p>{e(q["e"])}</p>'})
        for j, sec in enumerate(FO.get(tid, {}).get('basics', [])):
            h = sec.get('h')
            if not h or not sec.get('paras'):
                continue
            body = lead(sec['paras'][0], 2, 480)
            cards.append({'id': f'g:{tid}|s{j}', 't': tid, 'k': 'sec',
                          'f': f'<p>In the Guide’s reading for <b>{e(title)}</b>, how does the section “{e(h)}” begin?</p>',
                          'b': f'<p>{e(body)}</p>'})
    out = {'cards': cards, 'topics': {t['id']: t['title'] for t in G}}
    open(os.path.join(D, 'guide-cards.js'), 'w', encoding='utf-8').write(
        'window.GUIDE_CARDS = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    from collections import Counter
    print(len(cards), Counter(c['k'] for c in cards))


if __name__ == '__main__':
    main()
