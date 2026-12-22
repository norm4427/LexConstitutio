"""Repair misread words in the Supreme Court opinions scanned by the Caselaw Access Project, by comparing two scans.

The older opinions come from one OCR reading of the U.S. Reports ("the several States aud with foreign nations"). The Library of
Congress has scanned the same volumes separately, and its PDFs carry their own OCR text. The two make different mistakes, so where
they disagree the page can usually be settled without guessing. No word is changed on spelling alone: every repair is a reading
the second scan actually has at the same place, with the same words around it. What the second scan does not settle is left as it is.

A word (or a run of up to four) between matching words is replaced by the Library of Congress reading when
  nonword    ours is not a word and theirs is ("aud" / "and"), and the two look alike
  split      the letters are the same and only the spaces differ ("commence ment", "thecourt")
  marks      the letters are the same and ours has a stray mark in or against the word ("com■pensation", "da'ngerous", ".supplying")
  context    both are words, but theirs fits its neighbours in the Court's opinions and ours does not ("in tbe ease of" / "case")

    python scripts/ocr_repair.py --compare            writes data/ocr/fixes-<volume>.jsonl from data/raw/usrep_loc (needs the PDFs' text)
    python scripts/ocr_repair.py --compare DIR NAME   the same for the opinions of one folder -> data/ocr/fixes-<NAME>-<volume>.jsonl
    python scripts/ocr_repair.py --apply [DIR ...]    applies data/ocr/*.jsonl to the opinion files (docs/data/op, data/raw/op_r2)

    python scripts/ocr_repair.py --compare-notes  the same for the headnotes and syllabi used as case summaries -> data/ocr/headnotes.jsonl
    python scripts/ocr_repair.py --apply-notes    applies those to docs/data/headnotes, syllabi, summaries and casesum

A fix line is [case id, part, paragraph, start, old, new, kind]; part is the opinion's number, or "1.f3" for its fourth footnote. A fix is
applied only where the old text still stands at that place, so a rebuilt opinion is never damaged and running twice does nothing.
"""
import collections
import glob
import gzip
import json
import os
import pickle
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opinion_cleanup import apply_para, read_shard  # noqa: E402

LOC = 'data/raw/usrep_loc'
OUT = 'data/ocr'
NGRAMS = 'data/raw/ocr_ngrams.pkl'
DICTS = ('/usr/share/dict/american-english-huge', '/usr/share/dict/british-english-huge', '/usr/share/dict/words')


# ---------------------------------------------------------------- what counts as a word
_L = {}
LATIN = set('''curiam decisis valorem judicata personam partes fortiori scire pauperis minimis sponte bonis conveniens delicto ejusdem
satisfaciendum litem tecum pendente parens nolle prosequi silentio warranto tunc confesso judice damnum patriae unius respondeat debet
venditioni exponas ipse vivos noscitur alios fori verba injuria contractu transitu indebitatus expressio sociis pendens solido alterius
limine exclusio dehors quo certiorari mandamus habeas corpus subpoena duces bona fide mala prohibita obiter dicta dictum supra infra
fieri facias capias assumpsit laches scienter quantum meruit remittitur feme covert cestui que cy pres nisi prius'''.split())


def lexicon():
    if not _L:
        words = set()
        for f in DICTS:
            if os.path.exists(f):
                words |= {w.strip().lower().replace("'s", '') for w in open(f, encoding='utf-8')}
        try:
            from wordfreq import top_n_list
            words |= {w for w in top_n_list('en', 60000) if w.isalpha()}
        except ImportError:
            pass
        # short strings the big lists carry (chemical symbols, variants) that in these books are misreadings
        words -= {w for w in words if len(w) == 2 and w not in TWO}
        words -= MISREAD
        _L['w'] = words | LATIN
        _L['u'], _L['b'] = pickle.load(open(NGRAMS, 'rb')) if os.path.exists(NGRAMS) else ({}, {})
    return _L


TWO = set('am an as at be by do go he if in is it me my no of on or so to up us we ex id re de et al st jr vs ad la le du ab'.split())
MISREAD = set('''tbe tlie tbat tho thc hy ot iu bo wo nob hut aud bis bave tion ment con sion ing tiie tne ths tha cither thp thfe wbicb
fof thq lias bas liis tlic oi ou ol fco tbis tbey tbere tbem whicb whioh wliich sucb eourt couit ofthe inthe tothe bythe onthe mav
sueh whieh ihe ihat ibe tbeir havo liave hava wero wore0 fuch faid fhall muft thofe thefe fame0 alfo againft firft ftate'''.split())


def good(w):
    """an ordinary word (or number)"""
    w = w.lower()
    if w.isdigit():
        return True
    w = re.sub(r"['’]s?$", '', w)
    return w in lexicon()['w'] or (len(w) == 1 and w in 'aio')


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))


def key(s):
    return re.sub(r'[^a-z0-9]', '', fold(s).lower())


# ---------------------------------------------------------------- the two texts as word lists
CORE = re.compile(r"[^\W_](?:.*[^\W_])?", re.S)


class Tok:
    __slots__ = ('raw', 's', 'e', 'k', 'join')

    def __init__(self, raw, s=0, join=None):
        self.raw, self.s, self.e, self.k, self.join = raw, s, s + len(raw), key(raw), join

    def core(self):
        m = CORE.search(self.raw)
        return m.group(0) if m else ''


def tokens(text):
    return [t for t in (Tok(m.group(0), m.start()) for m in re.finditer(r'\S+', text)) if t.k]


def witness(text):
    """the Library of Congress text as tokens, words broken at a line end put together"""
    out = []
    for line in text.replace('\f', '\n').split('\n'):
        ws = line.split()
        for i, w in enumerate(ws):
            if i == 0 and out and re.search(r'[A-Za-z]-$', out[-1].raw) and re.match(r'[a-z]', w):
                a = out.pop()
                out.append(Tok(a.raw[:-1] + w, join=len(a.raw) - 1))
            else:
                out.append(Tok(w))
    return [t for t in out if t.k]


def similar(a, b):
    from rapidfuzz.distance import Levenshtein
    d = Levenshtein.distance(a, b)
    n = max(len(a), len(b))
    return d <= 1 or d <= 2 and n >= 4 or d / n <= 0.4


def similar1(a, b):
    from rapidfuzz.distance import Levenshtein
    return Levenshtein.distance(a, b) <= 1


CONFUSED = [('b', 'h'), ('c', 'e'), ('n', 'u'), ('li', 'h'), ('rn', 'm'), ('ri', 'n'), ('l', 'i'), ('l', 't'), ('f', 's'), ('cl', 'd'), ('o', 'e'), ('o', 'c'),
            ('ii', 'n'), ('ii', 'u'), ('in', 'm'), ('ni', 'm'), ('tl', 'th'), ('a', 'o'), ('v', 'y'), ('i', 't'), ('hi', 'm'), ('vv', 'w'), ('ti', 'n'), ('j', 'i'),
            ('t', 'f'), ('e', 'o'), ('g', 'y'), ('m', 'w'), ('u', 'a'), ('a', 'e'), ('r', 't'), ('lt', 'h'), ('k', 'h'), ('d', 'l'), ('b', 'o'), ('n', 'r'), ('i', 'r')]


def confusable(a, b):
    """one shape misread for another, once: 'ease'/'case', 'lie'/'he', 'arid'/'and'"""
    for x, y in CONFUSED:
        for p, q in ((x, y), (y, x)):
            i = a.find(p)
            while i >= 0:
                if a[:i] + q + a[i + len(p):] == b:
                    return True
                i = a.find(p, i + 1)
    return False


def fits(prev, w, nxt):
    """how often the Court's opinions have the word next to these neighbours"""
    b = lexicon()['b']
    return b.get(prev + ' ' + w, 0), b.get(w + ' ' + nxt, 0)


def plain(core):
    if re.search(r'[a-z][A-Z]', core) and not re.match(r"(?:Mc|Mac|De|La|Le|Fitz|O['’])[A-Z]", core):
        return False
    return bool(re.fullmatch(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*|\d[\d,.]*", core))


def reading(t, like=''):
    """the witness word as it should be written: a word joined at a line end keeps its hyphen when ours has one"""
    c = t.core()
    if t.join is not None and '-' in like:
        i = t.join - (len(t.raw) - len(t.raw.lstrip('“"\'‘([')))
        if 0 < i < len(c):
            c = c[:i] + '-' + c[i:]
    return c


def words_of(s):
    return [w for w in re.split(r"[^A-Za-z0-9'’]+", s) if w]


def edges(head, tail, w0, w1):
    """what stands against our word, without marks the second scan does not have"""
    if w0[:1].isalnum():
        head = re.sub(r"[.,;:'’%s-]+$" % re.escape(STRAY), '', head)
    if w1[-1:].isalnum():
        tail = re.sub(r"^['’%s]+$" % re.escape(STRAY), '', tail)
    return re.sub('[%s]' % re.escape(STRAY.replace('*', '')), '', head), re.sub('[%s]' % re.escape(STRAY.replace('*', '')), '', tail)


def judge(O, W, prev, nxt):
    """our tokens O and theirs W between matching words -> (new text for O's span, kind) or None"""
    ok, wk = ''.join(t.k for t in O), ''.join(t.k for t in W)
    if any(ch.isdigit() for ch in ok + wk):          # numbers are never settled this way
        return None
    likes = ' '.join(t.raw for t in O)
    wr = [reading(t, likes) for t in W]
    if not wr or not all(plain(c) for c in wr) or not all(good(x) for c in wr for x in words_of(c)):
        return None
    if '-' in ''.join(wr) and '-' not in likes:
        return None
    if len(W) > 1 and any(re.search(r'[.,;:!?)\]”"]$', t.raw) for t in W[:-1]):
        return None                                  # punctuation inside the run: leave the whole of it
    if len(O) > 1 and any(re.search(r'[a-z][,;:!?)\]”"]$', t.raw) for t in O[:-1]):
        return None
    ours = [x for t in O for x in words_of(t.raw)]
    bad = [x for x in ours if not good(fold(x))]
    a, z = O[0], O[-1]
    m1, m2 = CORE.search(a.raw), CORE.search(z.raw)
    head, tail = edges(a.raw[:m1.start()], z.raw[m2.end():], W[0].raw, W[-1].raw)
    new = head + ' '.join(wr) + tail
    if a.core()[:1].isupper() != wr[0][:1].isupper():
        if ok != wk and not (bad and wr[0].islower()):
            return None
    if ok == wk:
        if any(re.match(r"\W*[A-Z]['’][A-Z]", t.raw) for t in O):
            return None                              # O'Connor
        if len(O) == len(W):
            return None                              # same letters word for word: see marks()
        if len(O) > 1 and len(W) == 1 and '-' in wr[0] or any(x.isupper() and len(x) > 1 for x in wr):
            return None
        if bad:
            return new, 'split'
        ws = [w.lower() for w in words_of(' '.join(wr))]
        os_ = [w.lower() for w in ours]
        b = lexicon()['b']
        seq = lambda s: [b.get(x + ' ' + y, 0) for x, y in zip(s, s[1:])]
        n_, o_ = seq([prev] + ws + [nxt]), seq([prev] + os_ + [nxt])
        return (new, 'split') if min(n_) >= 20 and min(o_) * 20 <= min(n_) else None
    if not similar(ok, wk) or any(x[:1].isupper() for c in wr[1:] for x in [c]):
        return None
    if bad:
        # a name or term of art the dictionaries lack: ours stays unless it is rare on the site
        u = lexicon()['u']
        n = min(u.get(fold(x).lower(), 0) for x in bad)
        w0 = min(u.get(x.lower(), 0) for c in wr for x in words_of(c))
        if any(u.get(x.lower(), 0) < (300 if len(x) < 4 else 5) for c in wr for x in words_of(c)):
            return None
        if w0 < 20 * max(n, 1) and not any(x.lower() in MISREAD for x in bad):
            return None
        if a.core()[:1].isupper() and not a.core().isupper() and len(O) == 1 and n >= 3:
            return None
        if len(O) == 1 and len(W) == 1:
            t = re.search(r"['’](?=s$)", a.core())
            if t and wr[0].endswith('s') and "'" not in wr[0] and '’' not in wr[0]:
                wr = [wr[0][:-1] + t.group(0) + 's']     # "plaintifl's": the second scan lost the apostrophe
                new = head + wr[0] + tail
        if len(ok) < 6 or not similar1(ok, wk):          # a short word or a loose match must also fit its neighbours
            ws = [prev] + [w.lower() for c in wr for w in words_of(c)] + [nxt]
            if max(lexicon()['b'].get(x + ' ' + y, 0) for x, y in zip(ws, ws[1:])) < 20:
                return None
        return new, 'nonword'
    if len(O) == 1 and len(W) == 1 and ours and len(words_of(wr[0])) == 1 and len(ours) == 1:
        o, w = ours[0].lower(), wr[0].lower()
        if not confusable(o, w) or o == w:
            return None
        o1, o2 = fits(prev, o, nxt)
        w1, w2 = fits(prev, w, nxt)
        if min(w1, w2) >= 10 and max(o1, o2) * 1 <= max(w1, w2) / 20 and min(o1, o2) * 50 <= min(w1, w2):
            return new, 'context'
    return None


STRAY = '■•^*~|_\\°¿¡¦«»©®™♦●□▪<>{}'


def marks(o, w, closing=False):
    """same letters in both: drop a stray mark inside or against our word when the second scan has none"""
    oc, wc = o.core(), reading(w, o.raw)
    if oc.replace('’', "'") == wc.replace('’', "'") or re.match(r"[A-Z]['’][A-Z]|o['’]clock", oc) or ('-' in wc and '-' not in oc):
        wc = oc
    raw = o.raw
    if any(c.isdigit() for c in oc):
        return None
    if oc != wc and plain(wc) and oc.lower() != wc.lower():
        inner = re.sub(r"[A-Za-z]", '', oc)
        words = words_of(wc)
        if inner and all(good(x) for x in words):
            acc = fold(oc) != oc
            if acc and not all(x.islower() or i == 0 for i, x in enumerate(words)):
                return None                          # an accent in a name may be the printer's own
            if '-' in inner and '-' not in wc and good(oc.replace('-', '')) and all(good(x) for x in oc.split('-')) and set(inner) == {'-'}:
                return None                          # "fire-arm" is how the page has it as likely as not
            if set(inner) <= set("'’") and re.search(r"['’](?:s|d|ll|re|ve|t|m)$", oc):
                return None
            if set(inner) <= set('.&/,;:?!)(”“"') and not re.search(r'[a-z][.]?[a-z]', oc):
                return None                          # initials and abbreviations
            i = raw.index(oc)
            nc = wc if wc[:1].isupper() == oc[:1].isupper() else (oc[:1] + wc[1:] if oc[:1].lower() == wc[:1].lower() else wc)
            return raw[:i] + nc + raw[i + len(oc):], 'marks'
    i = raw.index(oc)
    head, tail = raw[:i], raw[i + len(oc):]
    h2, t2 = head, tail
    if w.raw[:1].isalnum() and re.match(r'[a-z]{2}|[a-z]$', oc):
        h2 = re.sub(r"[.,;:'’%s-]+$" % re.escape(STRAY), '', head)
        if re.search("['’]", head) and closing:
            h2 = head                                # may open a quotation
    drop = '[%s]' % re.escape(STRAY.replace('*', ''))
    r2 = re.sub(drop, '', h2) + oc + re.sub(drop, '', t2)
    return (r2, 'marks') if r2 != raw and r2 else None


# ---------------------------------------------------------------- lining the texts up
def compare_para(text, W, idx):
    """fixes [(start, old, new, kind)] for one paragraph, plus the number of words lined up"""
    from rapidfuzz.distance import Levenshtein
    O = tokens(text)
    if len(O) < 6:
        return [], 0, 0
    votes = collections.Counter()
    for i in range(len(O) - 2):
        for j in idx.get((O[i].k, O[i + 1].k, O[i + 2].k), ())[:8]:
            votes[(j - i) // 40] += 1
    if not votes:
        return [], 0, len(O)
    top, _ = max(((d, votes[d] + votes[d + 1] + votes[d - 1]) for d in list(votes)), key=lambda x: x[1])
    lo = max(0, top * 40 - 60)
    hi = min(len(W), top * 40 + len(O) + 140 + len(O) // 3)
    V = W[lo:hi]
    ops = Levenshtein.opcodes([t.k for t in O], [t.k for t in V])
    blocks = []                                      # runs of equal and unequal
    for op in ops:
        tag = 'eq' if op.tag == 'equal' else 'ne'
        if blocks and blocks[-1][0] == tag and tag == 'ne':
            blocks[-1][2], blocks[-1][4] = op.src_end, op.dest_end
        else:
            blocks.append([tag, op.src_start, op.src_end, op.dest_start, op.dest_end])
    out, same = [], 0
    for n, (tag, a, b, c, d) in enumerate(blocks):
        if tag == 'eq':
            same += b - a
            if b - a >= 3:
                for i in range(b - a):
                    t = O[a + i]
                    r = marks(t, V[c + i], bool(re.search(r"[a-z.,]['’](?=[\s,.;:”\"]|$)", text[t.e:t.e + 400])))
                    if r:
                        out.append((O[a + i].s, O[a + i].raw, r[0], r[1]))
            continue
        if not (0 < b - a <= 4 and 0 < d - c <= 4) or n == 0 or n == len(blocks) - 1:
            continue
        left, right = blocks[n - 1], blocks[n + 1]
        nl, nr = left[2] - left[1], right[2] - right[1]
        if nl + nr < 4 or min(nl, nr) < 1:
            continue
        # a run of equal length is read word by word, unless words were split or joined
        pairs = [(O[a + i:a + i + 1], V[c + i:c + i + 1], a + i) for i in range(b - a)] if b - a == d - c else [(O[a:b], V[c:d], a)]
        for o, w, at in pairs:
            prev = O[at - 1].k if at else ''
            nxt = O[at + len(o)].k if at + len(o) < len(O) else ''
            r = judge(o, w, prev, nxt)
            if r:
                old = text[o[0].s:o[-1].e]
                if r[0] != old:
                    out.append((o[0].s, old, r[0], r[1]))
    return out, same, len(O)


def index(W):
    idx = collections.defaultdict(list)
    for j in range(len(W) - 2):
        idx[(W[j].k, W[j + 1].k, W[j + 2].k)].append(j)
    return idx


def parts(doc):
    for oi, o in enumerate(doc.get('ops', [])):
        for pi, p in enumerate(o.get('p', [])):
            yield str(oi), pi, p
        for fi, fn in enumerate(o.get('fn') or []):
            for pi, p in enumerate(fn[1]):
                yield f'{oi}.f{fi}', pi, p


_NEAR = {}
LATIN = {'annum', 'officio', 'faire', 'pari', 'modo', 'populi', 'generis'}


def doubtful(old, new):
    """the second scan's reading is itself suspect: a stray letter, a piece that is no word, or a rare word one letter away from a
    common one that fits the first scan as well ("divideg": divides or divided?). Such a fix is left out."""
    from rapidfuzz.distance import Levenshtein
    from text_check import known
    if not _NEAR:
        for w in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'text_common.txt'), encoding='utf-8').read().split():
            if len(w) > 4:
                for i in range(len(w)):
                    _NEAR.setdefault(w[:i] + w[i + 1:], set()).add(w)
                _NEAR.setdefault(w, set()).update({w, '='})
    let = lambda x: re.sub(r'[^a-z]', '', x.lower())
    o, n, toks = let(old), let(new), new.split()
    for i, t in enumerate(toks):
        k = let(t)
        if len(k) == 1 and k not in 'aio' and not (k == 'v' and re.search(r'\bv\.', t)) \
                and not (re.fullmatch(r'[A-Z]\.,?', t) and o == n and i and len(let(toks[i - 1])) > 2):
            return True
        if len(k) > 1 and k not in LATIN and t.strip('.,;:?!”“"’‘\'()[]*-—').isalpha() and not known(k) and (o == n and len(toks) > 1 or t.islower()):
            return True
        if len(k) > 4 and k not in LATIN and '=' not in _NEAR.get(k, ()) and t.islower():
            near = set(_NEAR.get(k, ())) | {w for j in range(len(k)) for w in _NEAR.get(k[:j] + k[j + 1:], ())}
            for w in near - {'=', k}:
                if Levenshtein.distance(w, k) == 1 and Levenshtein.distance(o, n.replace(k, w)) <= Levenshtein.distance(o, n):
                    return True
    return False


# in these the scan has run two words together, though the letters also make a word
JOIN_OK = set('maybe tobe bean ina isa asa nota fora toa tome forthe weare courtis itis iam butin bylaw byname inequity casein aline betaken percent'.split())
TAIL = set('v rev of from when was were had have by to is for with who which that and in at as has did are'.split())
HEAD = set('and but where such for also except my the it in to by of we you i he that there they its on at a if is when while this no not all who'.split())
FOREIGN_NAME = {'jose', 'senor', 'senora', 'jose’s', "jose's"}


def recase(old, new):
    """names set in small capitals come out of the second scan as capitals: "Brandéis" / "BRANDEIS" is still Brandeis"""
    a, b = re.sub(r'[\W\d_]', '', old), re.sub(r'[\W\d_]', '', new)
    if len(b) > 1 and len(a) > 2 and sum(c.islower() for c in a) * 2 >= len(a) and (b.isupper() or b[0].islower() and b[1:].isupper()):
        if not a[0].isupper():
            return new.lower()
        new = re.sub(r"[^\W\d_]+", lambda m: m[0].capitalize(), new.lower())
        new = re.sub(r"(['’])S\b", r'\1s', new)
        return re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m[1].upper(), new)
    return new


def settle(old, new):
    """a last look at a repair: the reading to use, or None where the second scan's own line ends or capitals would make ours worse"""
    from rapidfuzz.distance import Levenshtein
    from word_spacing import rank
    new = recase(old, new)
    if new == old or '—' in old and '—' not in new:
        return None
    bare = re.sub(r'\W', '', new).lower()
    if bare in FOREIGN_NAME and bare != re.sub(r'\W', '', old).lower():
        return None
    if new.count('-') > old.count('-'):          # "common-law" / "com-mon-law": hyphens from the ends of its lines
        bits = lambda t: [x for x in re.split(r"[^\w'’]+", t) if x]
        if not (all((rank(x.lower()) or 1e9) < 20000 for x in bits(new)) and (not all(map(good, bits(old))) or 'day-today' in old)):
            while new.count('-') > old.count('-'):
                c = [new[:m.start(2) - 1] + new[m.start(2):] for m in re.finditer(r"(?=(?<![^\W\d_])([^\W\d_]+)-([^\W\d_]+))", new) if good(m[1] + m[2])]
                if not c:
                    return None
                new = min(c, key=lambda x: Levenshtein.distance(x, old))
        if new == old:
            return None
    core, w = (re.sub(r"['’]s$", '', x.strip('“”‘’"\'.,;:()[]')) for x in (old, new))
    if ' ' in new and core.isalpha():
        w = w.split(' ')
        if ''.join(w).lower() == core.lower():
            if rank(core.lower()) is not None and core.lower() not in JOIN_OK:
                return None
            if core[0].isupper():
                camel = re.fullmatch('[A-Z][a-z]{2,}(?:[A-Z][a-z]{2,})+', core) and core not in ('PruneYard',)
                n, a, b = lexicon()['u'].get(core.lower(), 0), w[0].lower(), w[-1].lower()
                plain = (n < 20 or core.lower() in JOIN_OK) and (len(b) == 1 and w[-1].isupper() and '.' in new and rank(a) is not None or b in TAIL and len(a) > 2 and (rank(a) is not None or lexicon()['u'].get(a, 0) > 20)
                                    or a in HEAD and all(rank(x.lower()) is not None for x in w[1:]) and w[-1] != 'I'
                                    or n < 3 and all(len(x) > 3 and (rank(x.lower()) or 1e9) < 20000 for x in w))
                if not (camel and not re.match('De[A-Z]|Del[A-Z]|Mac[A-Z]', core) or plain):
                    return None
                if w[0][0].islower():
                    new = new.replace(w[0], w[0].capitalize(), 1)
    return new


def compare_file(path):
    _, doc, s = read_shard(path)
    m = re.match(r'(\d+) U\.S\. (\d+)$', doc.get('cite') or '')
    f = m and f'{LOC}/usrep{int(m[1]):03d}{int(m[2]):03d}.txt.gz'
    cid = json.loads(s[s.index('window.OPINIONS[') + 16:s.index(']=', s.index('window.OPINIONS['))])
    if not m or not os.path.exists(f):
        return cid, int(m[1]) if m else 0, None, 0, 0
    W = witness(gzip.open(f, 'rt', encoding='utf-8', errors='replace').read())
    idx = index(W)
    out, same, total = [], 0, 0
    for part, pi, p in parts(doc):
        fx, a, n = compare_para(p[0], W, idx)
        same += a
        total += n
        fx = [[x[0], x[1], settle(x[1], x[2]), *x[3:]] for x in fx if x[-1] == 'marks' or not doubtful(x[1], x[2])]
        out += [[cid, part, pi, *x] for x in fx if x[2]]
    return cid, int(m[1]), out, same, total


def scan_files(dirs=('docs/data/op', 'data/raw/op_r2')):
    return [f for d in dirs for f in glob.glob(d + '/*.js')
            if re.search('Caselaw Access|Harvard Law School Library scans', open(f, encoding='utf-8').read(700))]


def cut_words(path):
    """the repairs of circuit_text_fix.py ("defen dants", "[tjhe"), which need no second scan, as fix rows"""
    from circuit_text_fix import edits
    _, doc, s = read_shard(path)
    cid = json.loads(s[s.index('window.OPINIONS[') + 16:s.index(']=', s.index('window.OPINIONS['))])
    m, rows = re.match(r'(\d+) U\.S\. ', doc.get('cite') or ''), []
    for part, pi, p in parts(doc):
        t = p[0]
        for a, b, new, kind in edits(t):
            lo, hi = t.rfind(' ', 0, a - (kind == 'two')) + 1, t.find(' ', b)
            hi = len(t) if hi < 0 else hi
            if rows and rows[-1][1:3] == [part, pi] and rows[-1][3] + len(rows[-1][4]) > lo:
                continue
            rows.append([cid, part, pi, lo, t[lo:hi], t[lo:a] + new + t[b:hi], kind])
    return int(m[1]) if m else 0, rows


def do_compare(folder='', name=''):
    """folder and name: compare the files of one folder only, into fixes-<name>-<volume>.jsonl, and leave the other lists alone"""
    from multiprocessing import Pool
    lexicon()
    files, vols, st = scan_files(*[[folder]] if folder else []), collections.defaultdict(list), collections.Counter()
    low = []
    with Pool(int(os.environ.get('LC_WORKERS', 0)) or max(1, (os.cpu_count() or 2) - 1)) as pool:
        for cid, vol, out, same, total in pool.imap_unordered(compare_file, files, chunksize=20):
            if out is None:
                st['no second scan'] += 1
                continue
            st['compared'] += 1
            st['words'] += total
            st['lined up'] += same
            if total and same / total < 0.6:
                low.append([cid, round(same / total, 2)])
                if same / total < 0.3:
                    continue                         # not the same text
            vols[vol] += out
            for x in out:
                st[x[-1]] += 1
        if name:                                         # one folder: its cut words and brackets too, where the scan has not settled them
            taken = collections.defaultdict(list)
            for rows in vols.values():
                for r in rows:
                    taken[tuple(r[:3])].append((r[3], r[3] + len(r[4])))
            for vol, rows in pool.imap_unordered(cut_words, files, chunksize=20):
                rows = [r for r in rows if not any(a < r[3] + len(r[4]) and r[3] < b for a, b in taken[tuple(r[:3])])]
                vols[vol] += rows
                st.update(r[-1] for r in rows)
    os.makedirs(OUT, exist_ok=True)
    for vol, rows in vols.items():
        rows.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
        if rows:
            with open(f"{OUT}/fixes-{name + '-' if name else ''}{vol:03d}.jsonl", 'w', encoding='utf-8', newline='\n') as f:
                f.writelines(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows)
    json.dump(sorted(low), open(f"data/raw/ocr_low{'-' + name if name else ''}.json", 'w'))
    print(dict(st), 'poorly lined up:', len(low))


# ---------------------------------------------------------------- headnotes and syllabi (the same scans, shown as case summaries)
NOTES = ('headnotes', 'syllabi', 'summaries')
NOTE_FIXES = f'{OUT}/headnotes.jsonl'


def load_notes():
    """{case id: headnote text} from the data files the case pages read"""
    out = collections.defaultdict(list)
    for d in NOTES:
        for f in glob.glob(f'docs/data/{d}/*.js'):
            s = open(f, encoding='utf-8').read()
            i = s.index('{', s.index('Object.assign('))
            for cid, r in json.JSONDecoder().raw_decode(s, i)[0].items():
                if isinstance(r, dict) and r.get('h') and r['h'] not in out[cid]:
                    out[cid].append(r['h'])
    return out


def compare_notes(arg):
    cid, texts, cite = arg
    f = f'{LOC}/usrep{cite[0]:03d}{cite[1]:03d}.txt.gz'
    if not os.path.exists(f):
        return []
    W = witness(gzip.open(f, 'rt', encoding='utf-8', errors='replace').read())
    idx, out = index(W), []
    for t in texts:
        for m in re.finditer(r'[^\n]+', t):
            for s, old, new, kind in compare_para(m.group(0), W, idx)[0]:
                if kind != 'marks' and doubtful(old, new):
                    continue
                new = settle(old, new)
                if not new:
                    continue
                a = m.start() + s
                before, after = t[max(m.start(), a - 24):a], t[a + len(old):min(m.end(), a + len(old) + 24)]
                out.append([cid, before, old, new, after, kind])
    return out


def do_compare_notes():
    from multiprocessing import Pool
    lexicon()
    cites = {}
    for c in load_js('docs/data/scotus.js')['cases']:
        m = re.match(r'(\d+) U\. ?S\. (\d+)$', c.get('cit') or '')
        if m:
            cites[c['id']] = (int(m[1]), int(m[2]))
    jobs = [(cid, t, cites[cid]) for cid, t in load_notes().items() if cid in cites and cites[cid][0] <= 572]
    st = collections.Counter()
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool, open(NOTE_FIXES, 'w', encoding='utf-8', newline='\n') as f:
        for rows in pool.imap(compare_notes, jobs, chunksize=30):
            for r in rows:
                st[r[-1]] += 1
                f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(len(jobs), 'cases', dict(st))


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s, re.search(r'=\s*(?=[\[{])', s).end())[0]


_N = {}


def fix_note(cid, text):
    """the headnote or syllabus text of a case with its checked repairs; the summary builders call this on new text"""
    if not _N:
        _N[None] = []
        if os.path.exists(NOTE_FIXES):
            for line in open(NOTE_FIXES, encoding='utf-8'):
                r = json.loads(line)
                _N.setdefault(r[0], []).append(r[1:])
    rows = _N.get(cid, ())
    for _ in range(2):                               # a neighbour's own repair can change the words a row is found by
        for before, old, new, after, kind in rows:
            if before + old + after in text:
                text = text.replace(before + old + after, before + new + after, 1)
            elif before[-10:] + old + after[:10] in text and len(before) >= 10 and len(after) >= 10:
                text = text.replace(before[-10:] + old + after[:10], before[-10:] + new + after[:10], 1)
    return text


def do_apply_notes():
    st = collections.Counter()
    for d in NOTES + ('casesum',):
        for path in glob.glob(f'docs/data/{d}/*.js'):
            with open(path, encoding='utf-8', newline='') as f:
                s = f.read()
            i = s.index('{', s.index('Object.assign('))
            data, end = json.JSONDecoder().raw_decode(s, i)
            n = 0
            for cid, r in data.items():
                if isinstance(r, dict) and r.get('h'):
                    t = fix_note(cid, r['h'])
                    n += t != r['h']
                    r['h'] = t
                elif isinstance(r, list):
                    for b in r:                       # [label, source, text]
                        if len(b) > 2 and b[1] == 'U.S. Reports' and isinstance(b[2], str):
                            t = fix_note(cid, b[2])
                            n += t != b[2]
                            b[2] = t
            if n:
                st[d] += n
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(s[:i] + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + s[end:])
    print('summaries changed:', dict(st))


def apply_fixes(doc, rows):
    """apply fix rows to a shard; returns how many held. Offsets of notes, italics, page marks and links move with the text."""
    at, n = collections.defaultdict(list), 0
    for r in rows:
        at[(r[1], r[2])].append(r)
    for part, pi, p in parts(doc):
        rs = at.get((part, pi))
        if not rs:
            continue
        rs = sorted(rs, key=lambda r: r[3])
        done = fresh = shift = 0                 # a repaired paragraph can hold an old spelling again by chance ("tha" in "that"): leave it
        for r in rs:
            was, now = p[0].startswith(r[4], r[3]), p[0].startswith(r[5], r[3] + shift)
            if was and now:                      # the longer spelling is the one that is there
                was, now = len(r[4]) > len(r[5]), len(r[5]) > len(r[4])
            fresh, done = fresh + was, done + now
            shift += len(r[5]) - len(r[4])
        if done > fresh or not fresh:
            continue
        ed, end = [], -1
        for r in rs:
            s, old, new = r[3], r[4], r[5]
            if s < end or p[0][s:s + len(old)] != old:
                continue
            # only the letters that change, so a link or italic beside them keeps its edge
            a = 0
            while a < min(len(old), len(new)) and old[a] == new[a]:
                a += 1
            z = 0
            while z < min(len(old), len(new)) - a and old[-1 - z] == new[-1 - z]:
                z += 1
            ed.append((s + a, s + len(old) - z, new[a:len(new) - z], r[6]))
            end = s + len(old)
            n += 1
        if ed:
            p[:] = apply_para(p, ed, [])
    return n


def load_fixes():
    by = collections.defaultdict(list)
    for f in sorted(glob.glob(f'{OUT}/fixes-*.jsonl')):
        for line in open(f, encoding='utf-8'):
            r = json.loads(line)
            by[r[0]].append(r)
    return by


def do_apply(dirs):
    by, st = load_fixes(), collections.Counter()
    for cid, rows in by.items():
        for d in dirs:
            path = f"{d}/{cid.replace('/', '_')}.js"
            if not os.path.exists(path):
                continue
            head, doc, _ = read_shard(path)
            n = apply_fixes(doc, rows)
            if n:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(head + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';')
                st['opinions changed'] += 1
            st['fixes applied'] += n
            st['already done or moved'] += len(rows) - n
    print(dict(st))


if __name__ == '__main__':
    if '--compare' in sys.argv:
        do_compare(*[a for a in sys.argv[2:] if not a.startswith('-')])
    elif '--compare-notes' in sys.argv:
        do_compare_notes()
    elif '--apply-notes' in sys.argv:
        do_apply_notes()
    elif '--apply' in sys.argv:
        do_apply([a for a in sys.argv[2:] if not a.startswith('-')] or ['docs/data/op', 'data/raw/op_r2'])
    else:
        print(__doc__)
