#!/usr/bin/env python3
"""State case names printed in capitals, in ordinary spelling: "WHITE v. CITY OF MABLETON" -> "White v. City of Mableton".

Only a party written in capitals throughout is touched. How a word is written is learned from the names that are not in capitals, so
"KPMG", "SCDC" and "AFSCME" stay as they are and a word never seen otherwise keeps its capitals when it is short or has no vowel.

    python scripts/state_names.py            # rewrites the names in site-data/state-court-index, prints how many and a sample
    python scripts/state_names.py --dry 60   # writes nothing, prints 60 random changes
Run after build_state_cases.py --collect, before the builds that copy names from the index.
"""
import collections, glob, json, os, random, re, sys

INDEX = 'site-data/state-court-index'
SMALL = {'of', 'the', 'and', 'for', 'in', 'on', 'at', 'to', 'by', 'a', 'an', 'as', 'or', 'from', 'with', 'his', 'her', 'its', 'their', 'between', 'against', 'through', 'is', 'ex', 'rel', 'et', 'al', 'etc', 'aka', 'dba', 'nka', 'fka'}
UPPER = {'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'llc', 'llp', 'lp', 'pllc', 'pc', 'pa', 'usa', 'u.s.a', 'n.a', 'aaa', 'aarp', 'gmac', 'nlrb', 'hhr', 'dps', 'dhss', 'dhs', 'dcf', 'cys', 'chins', 'ooida', 'nrap', 'ifpte', 'seiu', 'ipalco', 'dotd', 'afscme'}
WORD = re.compile(r"(?<!\d)[A-Za-z][A-Za-z'’]*(?:\.[A-Za-z]+)*")
SPLIT, SPLIT_UP = re.compile(r'(,?\s+vs?\.?\s+)'), re.compile(r'(,?\s+(?:V\.|VS\.?)\s+)')


def table(path):
    s = open(path, encoding='utf-8').read()
    i = s.index(']=') + 2
    return s[:i], json.loads(s[i:].rstrip().rstrip(';'))


# CourtListener writes every word in Mac- like MacDonald: "MacHine", "MacK Trucks", "MacOmb County"
MAC = re.compile(r"\bMac(?=(?:H|O|E(?!w|v|ach)|I(?!n|v)|K\b|Key\b|Kie\b|Kin(?:aw|ac)\b|Kall|Krill|Klin|Kool|Kle\b|Y\b|Lin\b|Aluso|Ri\b|Umber|Cabees|Carone|Rander))(.)")


def sides(n):
    """[party, ' v. ', party]: "V." divides only where nothing else does ("Bobby V. Summers v. Fitz")"""
    return SPLIT.split(n) if SPLIT.search(n) else SPLIT_UP.split(n, maxsplit=1)


def shouted(party):
    """In capitals throughout: a word of four letters or more in capitals and none (but "of", "the") in small letters"""
    w = [x for x in WORD.findall(party) if '.' not in x and x.lower() not in SMALL and not re.match('Mc[A-Z]', x)]
    return any(len(x) > 3 and x.isupper() for x in w) and not any(len(x) > 1 and not re.sub(r"['’]s$", '', x).isupper() for x in w)


class Names:
    def __init__(self, names):
        names = [MAC.sub(lambda m: 'Mac' + m[1].lower(), n) for n in names]
        self.low, self.up = collections.Counter(), collections.Counter()
        for n in names:
            for p in sides(n)[::2]:
                if not shouted(p):
                    for x in WORD.findall(p):
                        if '.' not in x:
                            (self.up if x.isupper() else self.low)[x if not x.isupper() else x.lower()] += 1
        self.best = {}
        for x, k in self.low.items():
            b = self.best.get(x.lower())
            if not b or k > b[1]:
                self.best[x.lower()] = (x, k)

    def word(self, x, first, dot):
        k = x.lower().replace('’', "'")
        if '.' in x or len(x) == 1:
            return x
        if k in UPPER:
            return x
        if k in SMALL:
            return k.capitalize() if first or dot and k in ('or', 'in', 'on', 'a', 'to', 'at', 'as') else k
        if not dot and len(x) < 5 and not re.search(r'[AEIOUY]', x):
            return x
        b = self.best.get(x.lower())
        if b and b[1] >= max(1, self.up[x.lower()] / 3):
            return b[0][0].upper() + b[0][1:]
        if not b and (len(x) < 5 or not re.search(r'[AEIOUY]', x)) or b and self.up[x.lower()] > 3 * b[1]:
            return x
        m = re.match(r"(MC|O['’]|D['’])(?=[A-Z]{3})", x)
        return x[:1] + x[1:len(m[1])].lower() + x[len(m[1])] + x[len(m[1]) + 1:].lower() if m else x[0] + x[1:].lower()

    def party(self, p):
        """Each part between commas and brackets by itself: "JOEL W. WALTERS, Respondent" """
        p = re.sub(r"\bMc([A-Z])([A-Z]+)\b", lambda m: 'Mc' + m[1] + m[2].lower(), p)
        if shouted(p):
            return self.words(p)
        return ''.join(self.words(x, not i) if shouted(x) else x for i, x in enumerate(re.split(r'([,(])', p)))

    def words(self, p, first=True):
        first = [first]

        def one(m):
            f, first[0] = first[0], False
            return self.word(m[0], f, bool(re.match(r'\.| &', p[m.end():])) or p[:m.start()].endswith('& '))
        p = re.sub(r'(\d)(ST|ND|RD|TH)\b', lambda m: m[1] + m[2].lower(), p)
        return re.sub(r'\b(?:Llc|Llp|Lp|Pllc|It(?= Div))\b', lambda m: m[0].upper(), WORD.sub(one, p))

    def fix(self, n):
        n = MAC.sub(lambda m: 'Mac' + m[1].lower(), n)
        n = re.sub(r'\s*\((?:ORDER|Slip Opinion|MEMO\.?|MEMORANDUM)\)$', '', n)
        n = re.sub(r'^(The )?PEOPLE\b', r'\1People', n)
        n = re.sub(r'\bDOE(?=(?: \d+)? v\. )', 'Doe', n)       # ("Weaver v. DOE" may be a department)
        # "HARPER, BRANDON E., PEOPLE v": the caption as New York's docket turns it around
        m = re.fullmatch(r'([^,]+, [^,]+?),? (?:THE )?PEOPLE v\.?', n)
        if m:
            n = 'People v. ' + m[1]
        parts = sides(n)
        out = [self.party(p) if i % 2 == 0 else ' v. ' for i, p in enumerate(parts)]
        return ''.join(out) if any(out[i] != parts[i] for i in range(0, len(parts), 2)) or len(parts) == 3 and parts[1].strip(', ') in ('V.', 'VS.', 'VS') else n


def main():
    files = sorted(glob.glob(INDEX + '/*.js'))
    T = {p: table(p) for p in files}
    N = Names(e['n'] for _, L in T.values() for e in L)
    diff = []
    for p, (head, L) in T.items():
        hit = 0
        for e in L:
            new = N.fix(e['n'])
            if new != e['n']:
                diff.append((os.path.basename(p)[:-8], e['n'], new))
                e['n'], hit = new, 1
        if hit and '--dry' not in sys.argv:
            tail = ';' if open(p, encoding='utf-8').read().rstrip().endswith(';') else ''
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(head + json.dumps(L, ensure_ascii=False, separators=(',', ':')) + tail)
    print(len(diff), 'names')
    random.seed(4)
    for d in random.sample(diff, min(len(diff), int(sys.argv[-1]) if sys.argv[-1].isdigit() else 15)):
        print(' | '.join(d))


if __name__ == '__main__':
    main()
