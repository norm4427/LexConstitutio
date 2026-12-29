"""Build separately addressable Thorpe chapter transcriptions from pinned IA public-domain OCR."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from text_check import words

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/data/historic'
# Postal code, edition label, governing years (approx., not inclusive at end),
# year-end research groups, volume, start and exclusive stop in the pinned OCR.
CHAPTERS = """
al 1867 1868 1875 68 1 10950 12346
ar 1868 1868 1874 68 1 22193 23909
ca 1849 1849 1879 68 1 27673 28773
ct 1662 1662 1818 91 1 36402 36840
ct 1818 1818 1965 68 1 36840 37548
de 1776 1776 1792 91 1 38382 38771
de 1792 1792 1831 - 1 38771 39649
de 1831 1831 1897 68 1 39664 40840
fl 1868 1868 1885 68 2 3644 5185
ga 1777 1777 1789 - 2 8302 8863
ga 1789 1789 1798 91 2 8863 9168
ga 1798 1798 1861 - 2 9223 9935
ga 1868 1868 1877 68 2 11245 12590
il 1848 1848 1870 68 2 21485 23325
in 1851 1851 - 68 2 27173 28574
ia 1857 1857 - 68 2 31114 32485
ks 1859 1861 - 68 2 37889 39267
ky 1792 1792 1799 - 3 175 1023
ky 1799 1799 1850 - 3 1023 2001
ky 1850 1850 1891 68 3 2001 3553
la 1868 1868 1879 68 3 12263 13719
me 1819 1820 - 68 7 23952 25217
md 1776 1776 1851 91 3 27418 28422
md 1867 1867 - 68 3 33408 36397
ma 1780 1780 - both 3 40098 41602
mi 1850 1851 1909 68 4 1362 3328
mn 1857 1858 - 68 4 4379 6608
ms 1832 1832 1869 68 4 8125 9434
mo 1865 1865 1875 68 4 17401 19674
ne 1866 1867 1875 68 4 27388 28209
nv 1864 1864 - 68 4 30747 32800
nh 1776 1776 1784 - 4 33862 33987
nh 1784 1784 1792 91 4 33987 35106
nh 1792 1792 - 68 4 35111 36617
nj 1776 1776 1844 91 5 3778 4105
nj 1844 1844 1947 68 5 4105 5170
ny 1777 1777 1822 91 5 5650 6618
ny 1846 1847 1895 68 5 7596 9037
nc 1776 1776 1868 91 5 17187 17692
nc 1868 1868 1971 68 5 18057 19564
oh 1851 1851 - 68 5 25395 26998
or 1857 1859 - 68 5 30492 31900
pa 1776 1776 1790 - 5 35790 36523
pa 1790 1790 1839 91 5 36523 37279
pa 1838 1839 1874 68 5 37283 38182
ri 1663 1663 1843 91 6 1236 1871
ri 1842 1843 1986 68 6 1871 2720
sc 1776 1776 1778 - 6 3056 3491
sc 1778 1778 1790 - 6 3491 4120
sc 1790 1790 1861 91 6 4120 4624
sc 1868 1868 1895 68 6 5604 7166
tn 1796 1796 1835 - 6 14353 15137
tn 1834 1835 1870 68 6 15141 16601
tx 1866 1866 1869 68 6 24444 25865
vt 1777 1777 1786 - 6 35319 36113
vt 1786 1786 1793 91 6 36113 36946
vt 1793 1793 - 68 6 36946 37599
va 1776 1776 1830 91 7 1839 2305
va 1864 1864 1870 68 7 4491 5712
wv 1863 1863 1872 68 7 14777 16058
wi 1848 1848 - 68 7 18756 20186
"""
NAMES = dict(zip('al ar ca ct de fl ga il in ia ks ky la me md ma mi mn ms mo ne nv nh nj ny nc oh or pa ri sc tn tx vt va wv wi'.split(),
                 'Alabama|Arkansas|California|Connecticut|Delaware|Florida|Georgia|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Nebraska|Nevada|New Hampshire|New Jersey|New York|North Carolina|Ohio|Oregon|Pennsylvania|Rhode Island|South Carolina|Tennessee|Texas|Vermont|Virginia|West Virginia|Wisconsin'.split('|')))
PINS = {
    "1": "0ed1143656580509b425d5150025b563ab2832c932fc2773346275d6d8a32783",
    "2": "bc2b4171e686a18d665186f070a77dc3c8c8cd6fe2057e9d944f38829eb65094",
    "3": "290185f7c7a22b3016bebf5bd67a32ec0eab03d36685ed566b8d31c0158bf3bd",
    "4": "4c224169857e7e0ccacb2933bc680a8a617c1f92ef9a17376f5d5e18049f52b4",
    "5": "2db4ec9569845c064bd2094fb9cd2087ae245dc77232de3b023c60430440e385",
    "6": "36418cb8fad135e537550d4716c5a6ba5dc2ab173a4b92e37dd9a05956756b44",
    "7": "08ba2f06690164cc4b679546e4f258e9b1cfee86552359299ef2f358419f56ca",
}
ARTICLE = re.compile(r'^(?:article|art\.?)\s*\[?([IVXLCDM]+|\d+)\b', re.I)
SECTION = re.compile(r'^(?:(?:section|sec|sect)\.?\s*\[?([IVXLCDM]+|\d+)\b|([IVXLCDM]+|\d+)\.\s)', re.I)


def blocks(lines):
    article = ''
    rows = []
    for paragraph in re.split(r'\n{2,}', '\n'.join(lines)):
        text = re.sub(r'(?<=[a-z])-\n(?=[a-z])', '', paragraph).replace('\n', ' ').strip()
        if not text:
            continue
        if re.fullmatch(r'(?:\d{1,4} [A-Za-z .]+[—-] *\d{4}|[A-Za-z .]+[—-] *\d{4} \d{1,4}|\d{1,4})', text):
            continue
        m = ARTICLE.match(text)
        if m:
            article = m[1]
        s = SECTION.match(text)
        rows.append(dict(article=article, section=(s[1] or s[2]) if s else '', text=text))
    return rows


# How Thorpe's type was misread, over and over. A misread word is replaced only when exactly one real word fits.
MISREAD = [('Av', 'w'), ('A^', 'v'), ("A'", 'v'), ('j^', 'p'), ('i^', 'p'), ('l^', 'p'), ('l^', 'b'), ('}^', 'y'), ('j^', 'y'), ('3^', 'y'), ('h^', 'ly'), ('w^', 'w'),
           ('l)', 'b'), ('])', 'p'), ('i)', 'p'), ('})', 'p'), ('j)', 'p'), ('i:)', 'p'), (']:)', 'p')]
TOKEN = re.compile(r"[A-Za-z][A-Za-z^\'3]*(?:(?:[)}\]:]{1,2}|[ij\]]:\))[A-Za-z^]+|\}\^)*\^?|(?<=\s)[\]}]\)[A-Za-z]+")


def tidy(text):
    """Repair the recurring misreadings (Xo for No, Avhich for which, peoj^le for people) in one paragraph."""
    real = words()

    def fits(word):
        found, todo, seen = set(), [word], {word}
        if len(word) > 3 and word[-1] == '^' and word[:-1].isalpha() and word[-2].islower() and word[:-1].lower() in real - {'lon'}:
            return {word[:-1]}
        while todo:
            w = todo.pop()
            if w != word and w.isalpha() and w.lower() in real - {'pho', 'wien'}:
                found.add(w[0] + w[1:].lower() if w[0].isupper() and not word.startswith('OA') else w.lower())
                continue
            for bad, good in MISREAD:
                i = w.find(bad)
                while i >= 0:
                    new = w[:i] + good + w[i + len(bad):]
                    if new and new not in seen and len(seen) < 400:
                        seen.add(new)
                        todo.append(new)
                    i = w.find(bad, i + 1)
        return found

    def fix(m):
        word = m[0]
        if word.lower() in real or not any(bad in word for bad, _ in MISREAD):
            return word
        found = fits(word)
        if len(found) != 1 or len(min(found)) < 2:
            return word
        new = found.pop()
        before = m.string[:m.start()].rstrip(' “"[')
        starts = word.startswith('Av') and (not before or before[-1] in '.—')
        return new[0].upper() + new[1:] if starts or word.startswith('AA') or new == 'vernon' else new

    text = TOKEN.sub(fix, text)
    text = re.sub(r'\bXo(?=[ ,])(?! *[.\d])', 'No', text)
    text = re.sub(r'\btlie\b', 'the', text)
    text = re.sub(r'\bimtil\b', 'until', re.sub(r'^[•■] ?(?=\w)', '', text))
    return re.sub(r'\b([a-z]{2,})- ([a-z]{2,})\b', lambda m: m[1] + m[2] if len(m[1] + m[2]) > 6
                  and m[1] + m[2] in real and not {m[1], m[2]} <= real else m[0], text)


def write(key, value, name, out):
    js = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    (out / f'{name}.js').write_text(f'window.{key}={js};', encoding='utf8')


def correct(rows, fixes, volume):
    # Paragraphs are zero-based in the pinned OCR. Page is one-based in the PDF.
    seen = set()
    for fix in fixes:
        n = fix['paragraph']
        if (not 0 <= n < len(rows) or n in seen or rows[n]['text'] != fix['was']
                or fix['volume'] != int(volume) or fix['page'] < 1 or not fix['now'].strip()):
            raise ValueError(f"Review correction for {fix['edition']} paragraph {n}")
        seen.add(n)
        row = rows[n]
        row['text'] = fix['now']
        section = SECTION.match(row['text'])
        if section:
            row['section'] = section[1] or section[2]
    return rows


def build(raw, out, download=False):
    fixes = {}
    for fix in json.loads((ROOT / 'data/historic_fixes.json').read_text(encoding='utf8')):
        fixes.setdefault(fix['edition'], []).append(fix)
    out.mkdir(exist_ok=True, parents=True)
    raw.mkdir(exist_ok=True, parents=True)
    volumes = {}
    index = []
    for row in CHAPTERS.strip().splitlines():
        state, edition, start, stop, group, vol, a, b = row.split()
        book = f'federalstatecons0{vol}thor'
        if vol not in volumes:
            path = raw / f'{vol}.txt'
            if download and not path.exists():
                path.write_bytes(urlopen(f'https://archive.org/download/{book}/{book}_djvu.txt', timeout=90).read())
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != PINS[vol]:
                raise ValueError(f'Review changed volume {vol} before adjusting OCR offsets')
            volumes[vol] = [' '.join(line.split()) for line in data.decode('utf8').splitlines()]
        chapter = volumes[vol][int(a):int(b)]
        if not re.search(r'CONSTITUTION|CHA[RКK]TER', chapter[0]):
            raise ValueError(chapter[0])
        doc = f'{state}-{edition}'
        groups = {'91': [1791], '68': [1868], 'both': [1791, 1868], '-': []}[group]
        index.append(dict(id=doc, state=state, name=NAMES[state], edition=int(edition),
                          **{'from': int(start)}, until=None if stop == '-' else int(stop),
                          snapshots=groups, source=f'https://archive.org/details/{book}', volume=int(vol)))
        rows = correct(blocks(chapter), fixes.pop(doc, []), vol)
        for r in rows:
            r['text'] = tidy(r['text'])
        write(f'HISTORIC_TEXT=window.HISTORIC_TEXT||{{}};window.HISTORIC_TEXT["{doc}"]', rows, doc, out)
    if fixes:
        raise ValueError(f"Unknown editions: {list(fixes)}")
    write('HISTORIC_INDEX', index, 'index', out)
    print(len(index), 'editions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--raw', type=Path, default=ROOT / 'data/raw/historic')
    args = parser.parse_args()
    build(args.raw, OUT, args.download)
