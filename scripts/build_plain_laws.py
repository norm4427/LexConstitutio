"""Everyday questions and the federal law that answers them: data/plain_laws.txt -> docs/data/plain-laws.js (PLAIN_LAWS), the "Federal law"
card of the research assistant and the search (docs/app-plain.js).

    python scripts/build_plain_laws.py           # reads the sections from the Code pages' own text (R2) and writes the file
    python scripts/build_plain_laws.py --show    # also prints every heading and quotation

A law: {t: name, k: [[section, citation, heading], ...], q: quotation, a: its subsection, p: patterns}. Names and patterns are kept by hand;
headings and quotations are the Code's own words. Stops when a section or subsection is not in the Code. The matching rule is
build_plain_topics.py's.
"""
import collections, gzip, html, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build_usc_search import cite, leaves  # noqa: E402

R2, MAX = 'https://statutes.lexconstitutio.com/usc/', 420
UA = {'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'}


def js(path):
    with urllib.request.urlopen(urllib.request.Request(R2 + path, headers=UA), timeout=60) as r:
        b = r.read()
    s = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
    return json.JSONDecoder().raw_decode(s, re.search(r'\]\s*=\s*(?=\{)', s).end())[0]


def plain(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xad', '')).strip()


def quotation(sec, at):
    """The text of a subsection with the words that lead into it: "(a) ... an employer- (1) to fail or refuse to hire ..." """
    want = at.split('/') if at else []
    path = {'/'.join(want[:i]) for i in range(1, len(want) + 1)}
    took = []
    for _, anchor, text in sec['b']:
        if not at or anchor in path or anchor.startswith(at + '/') or not anchor and not took:
            # without the subsection's own heading and the Code's footnotes, which its text carries in line
            text = plain(re.sub(r'<span class="usc-sh">.*?</span>', ' ', text))
            text = re.sub(r'\s\d\d?\s(?:See References in Text note below|So in original)\.(?: Probably should [^.]*\.)?', '', text)
            took.append(re.sub(r',\d (?=[a-z])', ', ', text))
    if at and not any(x[1] == at for x in sec['b']):
        return None
    s = ' '.join(x for x in took if x)
    if len(s) > MAX:
        s = re.sub(r'[\s,;:—-]+\S*$', '', s[:MAX]) + ' …'
    return s


def main():
    laws = []
    for i, line in enumerate(open(os.path.join(ROOT, 'data/plain_laws.txt'), encoding='utf-8'), 1):
        line = line.strip()
        if line.startswith('= '):
            name, first, more = (x.strip() for x in line[2:].split('|'))
            key, _, at = first.partition('#')
            laws.append({'t': name, 'keys': list(dict.fromkeys([key] + [x.strip() for x in more.split(',') if x.strip()])), 'a': at, 'p': [], 'line': i})
        elif line.startswith('~'):
            sure = line.startswith('~!')
            laws[-1]['p'].append((['!'] if sure else []) + line[2 if sure else 1:].split())
    need = collections.defaultdict(set)
    for x in laws:
        for k in x['keys']:
            t, s = k.split('/', 1)
            need[t].add(s)
    with ThreadPoolExecutor(8) as ex:
        heads = {t: {str(n[0]): (n[1], n[3]) for n in leaves(o['tree'])} for t, o in zip(need, ex.map(lambda t: js(f'data/t{t}.js'), need))}
        shards = sorted({(x['keys'][0].split('/', 1)[0], heads[x['keys'][0].split('/', 1)[0]].get(x['keys'][0].split('/', 1)[1], ('', None))[1]) for x in laws}, key=str)
        texts = dict(zip(shards, ex.map(lambda k: js(f'text/{k[0]}/{k[1]}.js') if k[1] is not None else {}, shards)))
    bad, out = [], []
    for x in laws:
        k = []
        for key in x['keys']:
            t, s = key.split('/', 1)
            if s not in heads[t] or re.match(r'\W*(?:repealed|omitted|transferred|renumbered)', heads[t][s][0], re.I):
                bad.append(f"line {x['line']}: {key} is not in the Code")
                continue
            k.append([key, cite(t, s), plain(heads[t][s][0])])
        if not x['p']:
            bad.append(f"line {x['line']}: no pattern")
        t, s = x['keys'][0].split('/', 1)
        q = quotation(texts[(t, heads[t][s][1])][s], x['a']) if s in heads[t] else ''
        if not q:
            bad.append(f"line {x['line']}: {x['keys'][0]} has no {x['a']}")
        out.append({'t': x['t'], 'k': k, 'q': q, 'a': x['a'], 'p': x['p']})
        if '--show' in sys.argv:
            print(f"{x['t']}\n  {'; '.join(c + ' ' + h for _, c, h in k)}\n  {q}")
    if bad:
        sys.exit('\n'.join(bad))
    with open(os.path.join(ROOT, 'docs/data/plain-laws.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.PLAIN_LAWS=' + json.dumps({'generated': time.strftime('%Y-%m-%d'), 't': out}, ensure_ascii=False, separators=(',', ':')) + ';')
    print(len(out), 'laws,', sum(len(x['p']) for x in out), 'patterns')


if __name__ == '__main__':
    main()
