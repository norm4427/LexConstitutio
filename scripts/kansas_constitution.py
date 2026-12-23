"""Reads Kansas's constitution (articles 1-15) from the Secretary of State's own booklet into data/state-const/ks-1859.json, which
tocqueville_adapter.build_cons uses in place of the dataset's copy. The dataset was cut from the same booklet, but it lost the
end of sections that cross a page (III-13, XI-1, XII-5 among them) and merged article 15 with the Ordinance and the Bill of
Rights: Article XV, § 8 showed the Ordinance's "Selection of lands" and § 4 the right to bear arms.

    python scripts/kansas_constitution.py Kansas-Constitution.pdf      # https://sos.ks.gov/Pubs/Publications/Kansas-Constitution.pdf

Needs pdftotext.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'data' / 'state-const' / 'ks-1859.json'
SOURCE = 'Kansas Secretary of State, Constitution of the State of Kansas (sos.ks.gov, text updated in 2022, issued 2026), saved December 23, 2026'


def parse(raw):
    """{article number: [{n, h, text}]}; text has one line per paragraph"""
    lines = []
    for page in raw.split('\f'):
        ls = [l.strip() for l in page.split('\n')]
        body = [i for i, l in enumerate(ls) if l]
        if body and re.fullmatch(r'\d+', ls[body[-1]]):
            ls[body[-1]] = '\0'      # a page ends: the paragraph may go on
        elif body:
            ls.append('\0')
        if body and re.fullmatch(r'Constitution of the State of Kansas', ls[body[0]]):
            ls[body[0]] = '\0'
        lines += ls
    text = '\n'.join(lines)
    text = re.sub(r'\n*\0[\n\0]*', '\0', text)
    # a page break inside a paragraph is a line end; where the paragraph was finished, or an article's title follows, it is a blank line
    text = re.sub(r'\0(Article \d+: [^\n]+)\n+', lambda m: '\0@' + m[1] + '\0', text)
    out, art = {}, None
    for part in re.split(r'\0?@Article (?=\d+: )', text)[1:]:
        num, _, rest = part.partition(': ')
        rest = rest.partition('\0')[2]
        rest = re.sub(r'(?<=[.:;%])\0+(?=[§(A-Z])', '\n\n', rest).replace('\0', '\n')
        rest = re.split(r'\n+ARTICLE \d+\n|\nARTICLE \d+', rest)[0]
        out[num] = (out[num] + ('\n\n' if re.search(r'[.:;%]\s*$', out[num]) and re.match(r'\s*[§(A-Z]', rest) else '\n') if num in out else '') + rest
    done = {}

    def para(p):
        def hyphen(m):
            word = f'{m[1]}-{m[2]}'
            whole = m[1].split('-')[-1] + m[2]
            compound = not re.search(r'(?i)\b' + whole + r'\b', raw) and re.search(r'(?i)\b' + re.escape(word) + r'\b', raw)
            return word if compound else m[1] + m[2]
        p = re.sub(r"([\w-]*\w)-\n(\w+)", hyphen, p.strip())
        return re.sub(r'\s*\.{4,}\s*', ' ..... ', ' '.join(p.split()))
    for num, body in out.items():
        secs = done[num] = []
        for s in re.split(r'(?m)^§ (?=\d+[a-z]?\.)', body)[1:]:
            n, _, s = s.partition('.')
            ps = [p for p in re.split(r'\n\s*\n', s.strip()) if p.strip()]
            first = ps[0].split('\n')
            k = next((i for i, l in enumerate(first) if l.endswith('.')), 0)      # the heading, up to its full stop
            head = para('\n'.join(first[:k + 1])).rstrip('.')
            ps[0] = '\n'.join(first[k + 1:])
            secs.append({'n': n, 'h': head, 'text': '\n'.join(para(p) for p in ps if p.strip())})
    return done


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    raw = subprocess.run(['pdftotext', '-layout', sys.argv[1], '-'], capture_output=True, check=True).stdout.decode('utf-8')
    arts = parse(raw)
    OUT.write_text(json.dumps({'source': SOURCE, 'articles': arts}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print({a: len(s) for a, s in arts.items()})
