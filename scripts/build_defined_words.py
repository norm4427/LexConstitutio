"""Words the Court has defined: the sentences of Supreme Court opinions that say what a word or phrase means, sorted by the word.

A sentence counts when it puts the word in quotation marks and defines it: 'The term "seaman" means ...', '"Willfully" is defined
as ...', 'we have construed "in custody" to mean ...', 'the ordinary meaning of "tangible object" is ...'. The sentence is copied
unchanged from the opinion, with its page and which opinion it is in. Left out: a party's or a lower court's reading, questions,
conditions ("if 'X' means ..."), sentences the scan garbled, and phrases of more than seven words.

    python scripts/build_defined_words.py                # writes the files below
    python scripts/build_defined_words.py --sample 40    # also prints 40 random entries for a hand check
    python scripts/build_defined_words.py --show WORD    # prints one word's entries, writes nothing

docs/data/defined/index.js     window.DEFINED = {n: sentences, c: cases, t: [[word, cases], ...]}, words in alphabetical order
docs/data/defined/<letter>.js  window.DEFINED_<letter> = {word: [[case id, name, year, cite, sentence, page or 0, opinion, volume the page is in when it is not the cite's], ...]}
data/defined_cases.json        {case id: [word, ...]}, copied into each case's own file by build_case_extras.py

The courts of appeals:
    python scripts/build_defined_words.py --circuits DIR     reads DIR/<court>/<year>/<id>.js (.github/workflows/appeals-defined.yml)
                                                             -> data/raw/defined-circuits.json
    python scripts/build_defined_words.py --circuits-write   from that file (the artifact):
docs/data/defined/cir.js           window.DEFINED_CIR_IX = {n, c, t: [[word, decisions], ...]}
docs/data/defined/usc.js           window.DEFINED_USC = {"18/924": [[word, decisions], ...]}: the Code sections the definitions of either court cite
site-data/defined-by/<0-127>.js    window.DEFINED_BY[n] = {"<court>/<year>/<id>": [[word, sentence, page or 0, opinion], ...]}, for the decision's own page (shard() % 128)
site-data/defined-cir/<ab>.js      window.DEFINED_CIR["ab"] = {word: [["<court>/<year>/<id>", name, year, cite, sentence, page or 0, opinion], ...]},
                                   by the word's first two letters; the most-cited decisions first, at most 40 a word
Opinion letters: m the Court's, c a concurrence, d a dissent, x partly each. The Court's opinions and the most-cited decisions come
first. Reads docs/data/op and data/raw/op_cache (public domain).
"""
import collections, glob, json, math, os, random, re, sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_case_passages as P  # noqa: E402

OUT = 'docs/data/defined'
LETTER = {'majority': 'm', 'plurality': 'm', 'percuriam': 'm', 'concurrence': 'c', 'dissent': 'd', 'part': 'x'}
Q = r'[“"‘] ?(?P<t>[^”"“‘]{2,70}?)[,.]? ?[”"’]'
KIND = r'(?:terms?|words?|phrases?|expressions?)'
ADV = (r'(?:(?:as (?:used|it is used|employed)|in|under|within|when used|for purposes|of itself|itself|alone|standing alone|here|there|then|now|also|clearly|simply|normally|'
       r'ordinarily|generally|usually|typically|commonly|naturally|necessarily|often|thus|therefore|plainly|literally|obviously|merely|properly)\b[^.;:“”"]{0,60}?,? )?')
SOFT = r'(?:ordinarily |generally |commonly |usually |normally |often |typically |broadly |further |itself |there |also |then )?'
VERB = (rf'(?:means(?! (?:of|to|for|by|test)\b)|meant|mean|signif(?:y|ies|ied)|denotes?|connotes?|refers? to|referred to|imports|comprehends|embraces|encompasses|is {SOFT}(?:defined|understood|used|taken|held) (?:to|as|by)|'
        r'has been (?:\w+ )?(?:defined|construed|interpreted|held|understood|read) (?:to|as|by)|does not (?:mean|refer|include|encompass|embrace|import|connote|denote)|is (?:synonymous|equivalent|a term of art))')
WHO = (r'(?:[Ww]e|[Tt]his Court|[Tt]he Court|Congress|[Tt]he (?:Act|statute|Code|Rule|regulation|section|Constitution|Guidelines|Treaty)|§ ?[\w()-]+|[Ss]ection [\w()-]+|[Dd]ictionar(?:y|ies)|'
       r'Webster’s[^.“”]{0,60}|Black’s[^.“”]{0,40})')
RULES = [
    re.compile(rf'\b(?:[Tt]he |[Tt]his |[Tt]hat |[Ii]ts )?(?:\w+ )?{KIND},? {Q},? {ADV}{VERB}\b'),
    re.compile(rf'(?:^|, |; |[Tt]hat |[Tt]hus,? |[Hh]ere,? |[Ss]ince |[Bb]ecause |[Aa]nd ){Q},? {ADV}{VERB}\b'),
    re.compile(rf'\b{WHO} (?:itself |also |has |have |then |long |generally |expressly |specifically |further |now |today |therefore |thus |consistently |previously |repeatedly )*'
               rf'(?:defines?|defined|construed?|construes|interpret(?:s|ed)?|read|understood|understands?) (?:the |that |this )?(?:statutory )?(?:{KIND} )?{Q},? '
               r'(?:[^.;“”"]{0,60}? )?(?:as (?!used|it|we|an? matter|amended|applied|written)|to (?:mean|be|include|refer|encompass|require|cover|embrace|describe|exclude|apply|reach)\b)'),
    re.compile(rf'\b(?:ordinary|plain|common|natural|usual|accepted|normal|everyday|settled|primary|dictionary|literal) (?:\w+ )?(?:meaning|sense|definition|understanding)s? of (?:the |that )?(?:{KIND} )?{Q}'
               r'[^.;“”"]{0,50}? (?:is|was|includes|encompasses|means) '),
    re.compile(rf'\b[Bb]y (?:the )?(?:{KIND} )?{Q},? (?:is meant|we mean|was meant)\b'),
    re.compile(rf'\b(?:[Dd]efinition|[Mm]eaning) of (?:the )?(?:{KIND} )?{Q},? (?:is|as|was) (?:“|"|the |an? |any |to )'),
]
# a party's, a lower court's or another opinion's reading; a condition; a refusal to say
OFF = re.compile(r'\b(?:petitioners?|respondents?|appell(?:ants?|ees?)|plaintiffs?|defendants?|the (?:Government|State|majority|dissent|plurality|Solicitor|parties|Commissioner|Board|Commission|Secretary|company|union)|counsel|amic[iu]s?)\b[^.;]{0,90}$'
                 r'|\b(?:[Aa]ccording to|[Ww]hether|[Ss]uppose|[Aa]ssum(?:e|ing)|[Ee]ven if|[Uu]nless|[Aa]s if|[Ii]nsofar|would|could|might|cannot|not|nor|never|no|[Ii]f)\b[^.;]{0,60}$|^(?:If|Whether|Insofar|Were|Had|To (?:hold|say|read|conclude|argue|suggest))\b|\b[Ww]hat (?:the |a )?$|\b(?:view|theory|notion|belief|assumption|arguable|hard pressed|fair to say|odd to|suggestion|idea|proposition|resists?|(?:they|he|she|it) sees?)\b[^.;]{0,40}$')
THIN = re.compile(r'^\W*(?:unclear|ambiguous|different|the same|what it says|clear|plain|settled|expansive|narrow|broad|at issue|not|in dispute|in question|more than|something|a question|a matter|used|both|exactly|just|precisely|by|nothing)\b')
SMALL = {'a', 'an', 'the'}
KEEP_S = re.compile(r'(?:ss|us|is|ics|ings|news|means)$')

PLACE = re.compile(r'^(?:(?:this|these|such) )?(?:sub)?(?:part|title|chapter|section|paragraph|rule)s?(?: \(?\w{1,4}\)?)?(?: of this .*)?$')      # "this subchapter", "subparagraph (a)": a place in a code


def place(w):
    return bool(PLACE.match(w) and re.search(r'^(?:this|these|such) |\(|\bthis ', w))


def word(t):
    """How a word is filed: lower case, no article, brackets or edge punctuation; '' when it isn't a word or phrase."""
    t = P.clean(re.sub(r'\[(\w{1,2})\]', r'\1', t)).strip(' ,.;:’‘\'')
    if '[' in t or '…' in t or '. .' in t or '*' in t or re.search(r'\d{3}|[§=<>/]|\w-$', t):
        return ''
    ws = t.lower().split()
    while ws and ws[0] in SMALL:
        ws = ws[1:]
    if not ws or len(ws) > 7 or not re.match(r'[a-z]', ws[0]) or len(''.join(ws)) < 2 or place(' '.join(ws)):
        return ''
    return ' '.join(ws)


def find(s):
    for i, r in enumerate(RULES):
        m = r.search(s)
        if not m:
            continue
        rest = s[m.end():]
        if len(rest.split()) < 2 or THIN.search(rest) or OFF.search(s[:m.start()].replace('no doubt', '').replace('not only', '')) or P.ARGUE.search(s[max(0, m.start() - 110):m.start('t')]) or P.BELOW.search(s[max(0, m.start() - 110):m.start('t')]):
            continue
        w = word(m['t'])
        if w:
            return w, i
    return None


def slanted(s):
    """An italic word counts only when the sentence calls it a word, term or phrase: case names are in italics too."""
    hit = find(s)
    return hit if hit and re.search(rf'\b{KIND},? “', s) and hit[0] == hit[0].lower() else None


def tidy(s):
    """The sentence without a quotation mark that opens here and closes in a later sentence, and without the old spaces inside marks."""
    s = re.sub(r'(?<=[“‘]) (?=\w)', '', re.sub(r'(?<=[\w.,;]) (?=[”’](?:\W|$))', '', s))
    if s.count('“') == s.count('”') + 1 and re.match(r'“ ?(?:\(\w+\) )?(?:The|In|For|As|Section|When|Any|\()', s) and s.find('“', 1) != -1 or s.count('“') == 1 and '”' not in s:
        s = re.sub('^“', '', s)
    return s.strip()


def sound(s):
    """No scan error in it; ellipses, brackets and inner quotation marks, normal in a definition, don't count as one."""
    c = re.sub(r'\[(\w+)\]', r'\1', re.sub(r'\s*(?:\. ?){3,4}|…', '', s))
    if re.search(r'[“‘]f[a-z]n ', s):   # “fin common usage”: a bracket the scan misread
        return False
    c = re.sub(r'‘([^‘’]{2,80})’', r'\1', c)
    c = P.clean(re.sub(r"(?<![a-z])[`'] ?([^'`]{2,80})'", r'\1', c))
    return P.usable(c if re.search(r'[.?!][”"’\')\]]*$', c) else c + ('.' if s.endswith(('.', '.”', '."')) else ''), 6, 110)


# in a court of appeals: what a lawyer, witness or colleague says, and a sentence that is only a citation of another opinion
CIR_OFF = re.compile(r'\b(?:lawyer|counsel|colleague|witness|expert|testif|argu(?:es?|ed|ing)|contends?|contended|asserts?|without explaining|first impression|term of art|limiting factor)|^\W*(?:Id\.|See |Cf\.|Accord |Compare |But see |(?!In |Under |As |But |Since |After |The |Thus|For |And )[A-Z][^“”"]{2,90} v\. )')


# a decision's own names for the parties and the record, not words of law
OWN = re.compile(r'(?:co-)?(?:plaintiffs?|defendants?|appell(?:ants?|ees?)|petitioners?|respondents?|transcripts?|records?|dkt|doc|docs|ecf|secretary|tr|app|r|id|j\.?a|a\.?r|we|us|our|you|your|i|it|its|he|she|they|this|that|the)\.?')
USC = re.compile(r'\b(\d{1,2}) U\. ?S\. ?C\.(?:A\.)? ?(?:§+|[Ss]ections?|[Ss]ec\.)? ?(\d+[a-z]{0,4}(?:[-–]\d+[a-z]{0,2})?)')


# a sentence that begins with the tail of a citation ("Op. 27, but the Court ...") or names a part of the record ("“App. Dkt.” refers to")
TAIL = re.compile(r'\W*(?:Op|P|T|L\.J|Trans|App|STAT|J\.A|Br|Tr|Dkt|S\. ?C|S\.C\.Code|Reg|Rev|Supp)\.? ?(?:at |§+ ?|Dkt|-|"|”)? ?(?:\d|”|"|-|\.)')


def fit(r):
    """an appeals court's sentence worth keeping: not a name for a party or the record, an abbreviation, or a slip opinion with its line numbers in the text"""
    w, s = r[2], r[4]
    if TAIL.match(s):
        return False
    if OWN.fullmatch(w) or re.search(r'(?:^| )\d+ ', w) or CIR_OFF.search(s) or len(re.findall(r'(?<!section)(?<!Section)(?<!Rule)(?<!Title)(?<!§)\b[a-z]+ \d{1,2} [a-z]+', s)) > 1:
        return False
    m = re.search(re.escape(w), s, re.I)
    return not (m and re.fullmatch(r'[A-Z][A-Z&.-]+s?', m.group(0)) and re.search(r'refers? to|stands? for', s))


def sections(rows):
    """{'18/924': {word: decisions}}: the Code sections a definition cites after the word it defines"""
    out = collections.defaultdict(lambda: collections.defaultdict(set))
    for cid, w, s in rows:
        at = s.lower().find(w)
        for m in USC.finditer(s, max(0, at)):
            out[f'{m[1]}/{m[2].replace("–", "-")}'][w].add(cid)
    return out


def read_circuit(path):
    out = []
    for r in read(path):
        if not CIR_OFF.search(r[4]):
            out.append(['/'.join(path.replace(os.sep, '/')[:-3].split('/')[-3:])] + r[1:])
    return out


def do_circuits(where):
    files = sorted(glob.glob(where + '/*/*/*.js'))
    with Pool() as pool:
        rows = [r for x in pool.imap(read_circuit, files, 100) for r in x]
        P._V = collections.Counter()
        for c in pool.imap_unordered(count, files, 100):
            P._V.update(c)
    good, seen = [], set()
    for r in rows:
        if all(P._V[w] >= 8 for w in re.findall(r'[a-z]{4,}', r[2])) and sound(r[4]) and (r[0], r[4]) not in seen:
            seen.add((r[0], r[4]))
            good.append(r)
    os.makedirs('data/raw', exist_ok=True)
    json.dump(good, open('data/raw/defined-circuits.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'{len(files)} opinions, {len(rows)} sentences, {len(good)} kept')


def write_circuits():
    """Leaves out decisions later reversed, overruled or superseded (site-data/ccit)."""
    from build_points_index import fates
    from fix_circuit_courts import SAME
    good = json.load(open('data/raw/defined-circuits.json', encoding='utf-8'))
    for r in good:      # a second copy of a decision speaks for the kept one
        m = SAME.get(r[0].split('/')[2])
        r[0] = m[1].replace('-', '/') + '/' + m[2] if m else r[0]
    good = [r for r in good if not place(r[2])]
    gone, info, cited = fates({r[0] for r in good}), {}, collections.Counter()
    for f in glob.glob('docs/data/circuit-index/*.js'):
        t = open(f, encoding='utf-8').read()
        key = os.path.basename(f)[:-3].replace('-', '/')
        for r in json.loads(t[t.index(']=[') + 2:].rstrip().rstrip(';')):
            info[f'{key}/{r["i"]}'] = r
    for f in glob.glob('site-data/ccit/*.js'):
        t = open(f, encoding='utf-8').read()
        for i, r in json.loads(t[t.index('})(') + 3:].rstrip().rstrip(';').rstrip(')')).items():
            if i != '_':
                cited[f'{os.path.basename(f)[:-3].replace("-", "/")}/{i}'] = r.get('n') or 0
    good = [r for r in good if r[0] in info and r[0] not in gone and fit(r)]
    to, by = one_name([r[2] for r in good]), collections.defaultdict(lambda: collections.defaultdict(list))
    known = {r[0] for r in P.load_js('docs/data/defined/index.js')['t']}
    for r in good:
        w = to.get(r[2], r[2])
        if w not in known:      # filed as the Supreme Court's list files it
            w = next((x for x in (w + 's', w[:-1] if w.endswith('s') else '') if x in known), w)
        by[w][r[0]].append(r)
    held = [(r[0], w, r[4]) for w, C in by.items() for rs in C.values() for r in rs]
    for f in glob.glob(OUT + '/?.js'):
        held += [(r[0], w, r[4]) for w, L in P.load_js(f).items() for r in L]
    SEC = {k: sorted(([w, len(c)] for w, c in W.items()), key=lambda x: (-x[1], x[0])) for k, W in sorted(sections(held).items())}
    shards, total, cases, terms = collections.defaultdict(dict), 0, set(), []
    for w in sorted(by):
        L = []
        for cid, rs in by[w].items():
            r, n = min(rs, key=lambda r: ('mxcd'.index(r[1]), r[3] == 1)), info[cid]
            page = int(r[5]) if str(r[5]).isdigit() else 0
            L.append(((r[1] != 'm'), -math.log10(3 + cited[cid]) - (.3 if r[3] in (0, 2, 3) else 0), cid,
                      [cid, n['n'], int(cid.split('/')[1]), n.get('c') or n.get('no') or '', r[4], page, r[1]]))
        L = [x[-1] for x in sorted(L, key=lambda x: x[:3])]
        terms.append([w, len(L)])
        shards[(re.sub('[^a-z]', '_', w) + '_')[:2]][w] = L[:40]
        total += len(L)
        cases.update(x[0] for x in L)
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    out = 'site-data/defined-cir'
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(out + '/*.js'):
        os.remove(f)
    for k, D in shards.items():
        open(f'{out}/{k}.js', 'w', encoding='utf-8', newline='\n').write(f'window.DEFINED_CIR=window.DEFINED_CIR||{{}};window.DEFINED_CIR["{k}"]={dump(D)};\n')
    from build_parentheticals import shard
    own = collections.defaultdict(dict)     # the same by decision, for its own page
    for w in sorted(by):
        for cid, rs in by[w].items():
            r = min(rs, key=lambda r: ('mxcd'.index(r[1]), r[3] == 1))
            own[shard(cid) % 128].setdefault(cid, []).append([w, r[4], int(r[5]) if str(r[5]).isdigit() else 0, r[1]])
    os.makedirs('site-data/defined-by', exist_ok=True)
    for k in range(128):
        open(f'site-data/defined-by/{k}.js', 'w', encoding='utf-8', newline='\n').write(f'window.DEFINED_BY=window.DEFINED_BY||{{}};window.DEFINED_BY[{k}]={dump(own[k])};\n')
    open(OUT + '/cir.js', 'w', encoding='utf-8', newline='\n').write('window.DEFINED_CIR_IX=' + dump({'n': total, 'c': len(cases), 't': terms}) + ';\n')
    open(OUT + '/usc.js', 'w', encoding='utf-8', newline='\n').write('window.DEFINED_USC=' + dump(SEC) + ';\n')
    print(f'{len(SEC)} Code sections named in a definition')
    print(f'{total} definitions of {len(terms)} words in {len(cases)} decisions ({len(gone)} set aside or reversed left out); largest file {max(os.path.getsize(f) for f in glob.glob(out + "/*.js")) // 1024} KB')


def read(path):
    try:
        cid, d = P.load_op(path)
    except (AttributeError, ValueError):
        return []
    out = []
    for op in d['ops']:
        k = LETTER.get(op['k'])
        if not k:
            continue
        paras = [(p, 0) for p in op['p']] + [(p, n) for n, ps in op.get('fn') or [] for p in ps]
        page = d.get('first') or 0
        for p, fn in paras:
            t = p[0]
            if not fn and p[1]:
                last = p[1][-1][1]
            else:
                last = page
            slant = [x for x in p[3] or [] if x[1] - x[0] <= 60 and ' v. ' not in t[x[0]:x[1]]]   # older opinions put the word in italics
            if re.search(r'[“"‘]', t) or slant:
                for a, b in P.sentences(t):
                    s, hit = tidy(P.clean(t[a:b])), None
                    if not 40 <= len(s) <= 620 or s.endswith('?'):
                        continue
                    hit = find(s)
                    for x in () if hit else [x for x in slant if a <= x[0] and x[1] <= b]:
                        hit = hit or slanted(P.clean(f'{t[a:x[0]]}“{t[x[0]:x[1]].strip()}”{t[x[1]:b]}'.replace('””', '”').replace('““', '“')))
                    if hit and not (k != 'm' and re.search(r'\b(?:[Tt]he Court|majority|plurality)(?: \w+)? (?:define|constru|interpret|read|understood)', s)):   # a dissent's account of the Court's reading
                        out.append([cid, k, hit[0], hit[1], s, 0 if fn else P.page_at(p, a, page), d.get('cite') or ''])
            if not fn:
                page = last
    return out


def count(path):
    c = collections.Counter()
    try:
        for op in P.load_op(path)[1]['ops']:
            for p in op['p']:
                c.update(set(re.findall(r'[a-z]{2,}', p[0])))
    except (AttributeError, ValueError):
        pass
    return c


def one_name(words):
    """'employees' and 'employee' are filed together when both are defined, under the commoner one."""
    n, to = collections.Counter(words), {}
    for w in n:
        if w.endswith('s') and not KEEP_S.search(w) and w[:-1] in n:
            a, b = (w[:-1], w) if n[w[:-1]] >= n[w] else (w, w[:-1])
            to[b] = a
    return to


def main():
    files = sorted(glob.glob('docs/data/op/*.js')) + sorted(glob.glob('data/raw/op_cache/*.js'))
    S = P.load_js('docs/data/scotus-lite.js')['cols']
    names = {S['id'][i]: {k: S[k][i] for k in S} for i in range(len(S['id']))}
    impact = P.load_js('docs/data/case_impact.js')['c']
    with Pool() as pool:
        rows = [r for x in pool.imap(read, files, 100) for r in x]
        P._V = collections.Counter()
        for c in pool.imap_unordered(count, files, 100):
            P._V.update(c)
    print(f'{len(files)} opinions files, {len(rows)} sentences found')
    if '--rejected' in sys.argv:
        for r in random.Random(2).sample([r for r in rows if not sound(r[4])], 40):
            print(r[2], '|', len(r[4].split()), '|', r[4][:300], '| BAD', [w for w in re.findall(r"(?<![A-Za-z'’.-])[a-z]{2,}(?![A-Za-z'’-])", r[4]) if P._V[w] < 40], bool(P.SCAN.search(r[4])))
        return
    good, seen = [], set()
    for r in rows:
        known = all(P._V[w] >= 8 for w in re.findall(r'[a-z]{4,}', r[2]))   # a word few other opinions have is a scan error
        if r[0] in names and known and sound(r[4]) and (r[0], r[4]) not in seen:
            seen.add((r[0], r[4]))
            good.append(r)
    to = one_name([r[2] for r in good])
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in good:
        by[to.get(r[2], r[2])][r[0]].append(r)
    out, cases, total = {}, collections.defaultdict(list), 0
    for w, C in by.items():
        L = []
        for cid, rs in C.items():
            n, rs = names[cid], sorted(rs, key=lambda r: ('mxcd'.index(r[1]), r[3] == 1))
            cite = n.get('citUS') or n.get('cit') or ''
            for r in [x for i, x in enumerate(rs) if x[1] not in {y[1] for y in rs[:i]}][:2]:
                m = re.match(r'\d+ (?:U\. ?S\.|S\. ?Ct\.)', r[6])
                own = m.group(0) if m and not cite.startswith(m.group(0)) else ''
                L.append((('m' != r[1]), -math.log10(10 + (impact.get(cid) or [0, 0, 0])[2]) - (.3 if r[3] in (0, 2, 3) else 0),
                          [cid, n['n'], n['y'] or n['t'], cite, r[4], int(r[5]) if str(r[5]).isdigit() else 0, r[1]] + ([own] if own else [])))
            cases[cid].append(w)
        out[w] = [x[2] for x in sorted(L, key=lambda x: x[:2])]
        total += len(L)
    if '--show' in sys.argv:
        for r in out.get(sys.argv[sys.argv.index('--show') + 1], []):
            print(r[6], r[1], r[2], 'p.', r[5], '|', r[4])
        return
    if '--sample' in sys.argv:
        flat = [(w, r) for w, L in out.items() for r in L]
        for w, r in random.sample(flat, int(sys.argv[sys.argv.index('--sample') + 1])):
            print(f'[{w}] {r[6]} {r[1][:40]} {r[2]} p.{r[5]}: {r[4]}')
    os.makedirs(OUT, exist_ok=True)
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    shards = collections.defaultdict(dict)
    for w in sorted(out):
        shards[w[0]][w] = out[w]
    for f in glob.glob(OUT + '/?.js'):
        os.remove(f)
    for c, D in shards.items():
        open(f'{OUT}/{c}.js', 'w', encoding='utf-8', newline='\n').write(f'window.DEFINED_{c}={dump(D)};\n')
    open(f'{OUT}/index.js', 'w', encoding='utf-8', newline='\n').write('window.DEFINED=' + dump({'n': total, 'c': len(cases), 't': [[w, len({r[0] for r in out[w]})] for w in sorted(out)]}) + ';\n')
    json.dump({c: sorted(v) for c, v in sorted(cases.items())}, open('data/defined_cases.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    print(f'{total} sentences defining {len(out)} words in {len(cases)} cases; {sum(os.path.getsize(f) for f in glob.glob(OUT + "/*.js")) // 1024} KB')


if __name__ == '__main__':
    if '--circuits' in sys.argv:
        do_circuits(sys.argv[sys.argv.index('--circuits') + 1])
    elif '--circuits-write' in sys.argv:
        write_circuits()
    else:
        main()
