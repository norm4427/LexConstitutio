"""What a hover card says about a link that isn't a case (docs/app-preview.js): a U.S. Code section, a clause of the Constitution.

  docs/data/prev/usc-<title>.js   PREV_usc_<title> = {section: [heading, act or 0, opening words, {subsection letter: its opening words}]}
                                  the most-cited sections, from data/assistant_sections.json (build_assistant_sections.py);
                                  subsections only where that file holds them
  docs/data/prev/clause.js        PREV_clause = {clause id: [name, where it is, its words]}, from docs/data/constitution.js

    python scripts/build_link_previews.py      (after build_assistant_sections.py or a change to constitution.js)
"""
import collections, glob, json, os, re

OUT, LONG = 'docs/data/prev', 300
BEFORE = {'i': 'h', 'v': 'u', 'x': 'w', 'ii': 'hh', 'iv': '', 'vi': '', 'ix': '', 'xi': ''}   # what a roman-looking letter must follow


def cut(s):
    s = re.sub(r'\s+', ' ', s).strip()
    return s if len(s) <= LONG else re.sub(r'[\s,;:]+\S*$', '', s[:LONG]) + '…'


def main():
    os.makedirs(OUT, exist_ok=True)
    with open('data/assistant_sections.json', encoding='utf-8') as f:
        secs = json.load(f)
    by = collections.defaultdict(dict)
    for key, (head, act, passages) in secs.items():
        t, k = key.split('/', 1)
        subs, last = {}, ''
        for p in passages:
            m = re.match(r'\(([a-z]{1,2})\) ?\S', p)
            # letters in order only: "(i)" is a subsection after (h), otherwise a clause inside one
            if m and (len(m[1]), m[1]) > (len(last), last) and (m[1] not in BEFORE or last == BEFORE[m[1]]):
                last = m[1]
                subs[last] = cut(p)
        by[t][k] = [head, act or 0, cut(passages[0])] + ([subs] if len(subs) > 1 else [])
    files = {'usc_' + t: v for t, v in by.items()}
    with open('docs/data/constitution.js', encoding='utf-8') as f:
        s = f.read()
    con = json.JSONDecoder().raw_decode(s, s.index('=') + 1)[0]
    files['clause'] = {c['id']: [c['name'], c['loc'], cut(c['hl'])] for c in con['clauses'] if c.get('hl')}
    for f in glob.glob(OUT + '/*.js'):
        if os.path.basename(f)[:-3].replace('-', '_') not in files:
            os.remove(f)
    for name, v in files.items():
        with open(f"{OUT}/{name.replace('_', '-')}.js", 'w', encoding='utf-8', newline='') as f:
            f.write(f'window.PREV_{name}=' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(sum(map(len, by.values())), 'sections,', len(files['clause']), 'clauses,', sum(os.path.getsize(f) for f in glob.glob(OUT + '/*.js')) // 1024, 'KB')


if __name__ == '__main__':
    main()
