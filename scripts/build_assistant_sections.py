"""The text of the most-cited U.S. Code sections for the research assistant: data/assistant_sections.json.

Takes the TOP federal sections by how often the decisions on this site cite them (usc/data/cc.js: Supreme Court citations
count three times a court of appeals'), and copies the opening passages of each section's own words from the site's
published Code (statutes.lexconstitutio.com, built by build_uscode.py from the Office of the Law Revision Counsel's
files; public domain). Repealed and omitted sections are left out. build_research_index.py reads the result:
    python scripts/build_assistant_sections.py      # about a minute; run after a new Code release
Rows: "title/section": [heading, act name or "", [passages]]
"""
import gzip, html, json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE, OUT = 'https://statutes.lexconstitutio.com/usc/', 'data/assistant_sections.json'
TOP, MOST, PASSAGE = 2500, 3, 900
LONG, ALL = 200, 30       # the LONG most-cited sections keep up to ALL passages, so a question about § 922(g) finds (g)


def get(path):
    req = urllib.request.Request(BASE + path, headers={'Accept-Encoding': 'gzip', 'User-Agent': 'Mozilla/5.0'})
    for turn in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
            return (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
        except OSError:
            if turn == 2:
                raise


def value(s, mark):
    return json.JSONDecoder().raw_decode(s[s.index(mark) + len(mark):])[0]


def leaves(tree):
    for n in tree:
        if isinstance(n[-1], list):
            yield from leaves(n[-1])
        else:
            yield n


def passages(rec, most):
    """the section's words in passages of about PASSAGE characters, each starting at a numbered part and at a new subsection if it can"""
    out, cur = [], ''
    for row in rec.get('b') or []:
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', row[2]))).strip()
        if not t:
            continue
        if cur and (len(cur) + len(t) > PASSAGE or (len(cur) > 300 and re.fullmatch(r'[a-z]{1,2}', row[1] or ''))):
            out.append(cur)
            cur = ''
            if len(out) >= most:
                break
        if len(t) > PASSAGE * 1.6:
            t = t[:int(PASSAGE * 1.6)].rsplit(' ', 1)[0] + ' …'
        cur = (cur + ' ' + t).strip()
    if cur and len(out) < most:
        out.append(cur)
    return out


def main():
    counts = value(get('data/cc.js'), 'USC_CC=')
    top = sorted((k for k in counts if re.match(r'\d+/', k)), key=lambda k: (-(3 * counts[k][0] + counts[k][1]), k))[:TOP]
    titles = sorted({k.split('/')[0] for k in top}, key=int)
    with ThreadPoolExecutor(6) as ex:
        trees = dict(zip(titles, ex.map(lambda t: value(get(f'data/t{t}.js'), f'USC_T["{t}"]='), titles)))
        at = {t: {l[0].strip(): l for l in leaves(T['tree'])} for t, T in trees.items()}
        rows = [(k, *k.split('/', 1)) for k in top]
        rows = [(k, t, s, at[t][s]) for k, t, s in rows if s in at[t] and not at[t][s][2]]
        files = sorted({(t, l[3]) for _, t, _, l in rows})
        texts = dict(zip(files, ex.map(lambda f: value(get(f'text/{f[0]}/{f[1]}.js'), f'USC_S["{f[0]}/{f[1]}"]='), files)))
    s = open('docs/data/act-names.js', encoding='utf-8').read()
    acts = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    out = {}
    for i, (k, t, sec, leaf) in enumerate(rows):
        rec = texts[(t, leaf[3])].get(sec)
        ps = passages(rec, ALL if i < LONG else MOST) if rec else []
        if ps:
            n = acts['s'].get(t, {}).get(sec)
            out[k] = [leaf[1], acts['n'][n][0] if n is not None else '', ps]
    json.dump(out, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(out)} of the {TOP} most-cited sections, {sum(len(v[2]) for v in out.values())} passages, {os.path.getsize(OUT) / 1e6:.1f} MB')


if __name__ == '__main__':
    sys.exit(main())
