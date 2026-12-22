"""Shared OCR-quality filter and counsel-line stripper for U.S. Reports headnotes, syllabi, and abstracts.

Used by scripts/build_headnotes.py, scripts/case_summaries.py, scripts/build_case_index.py, and
scripts/build_research_index.py so broken OCR transcriptions do not pollute case summaries or hijack search results.

Run directly for self-tests:
    python scripts/ocr_filter.py --test
"""
import glob, json, os, re, collections

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DATA = os.path.join(ROOT, 'docs', 'data')

# Explicit OCR scanning-debris characters (excludes legitimate prose symbols: £ for Blackstone, • for CRS bullets, ° for temps)
NOISE_CHAR_RX = re.compile(r'[\^~<>|¦\\®©¬«»■□▪♦¡]')
BACKSLASH_OCR_RX = re.compile(r'\\[•*]|\\\s')
SPACE_FRAG_RX = re.compile(r'(?:\b[A-Za-z]\s+){4,}[A-Za-z]\b')

# Tokens that are unmistakably OCR errors (never valid English words in Supreme Court headnotes/syllabi).
# Deliberately excludes real words that resemble long-s OCR (e.g. 'fame', 'fine', 'fold', 'fond', 'fast', 'fist').
CLASSIC_OCR_WORDS = frozenset((
    # long-s (f for s)
    'firft prefented iflued diftrict diftridt diftriit diftrieh faid fuch fbould fhall fbew fuit feveral fince fome '
    'thefe thofe alfo feal inftance ftatement qucfiion juftice juft mefne refident bojlon contradled inilituted '
    'preferited furety fentence '
    # h/b/li/ii/rn/m/n substitutions
    'tbe tfie tlie tiie tne tbat tbis tbese tbose tbeir tbem tben tbere tbus tban tbeory tbough tbrough '
    'tliey tliat tlus tliese tliose tliere tlian tlien tliem tlieir tlis '
    'wliich whicb wben wbo wbat wbere wbile wbose wbom whetber witb witbout witbin bave '
    'frorn fmm fcr cbief depuity depiuty opinibn argliment reccord ainomit principios '
    'couit coiirt jiist mctioq uhpoiiia opimon comt qourt '
    'oftbe intbe totbe ontbe bytbe fortbe astbe attbe withtbe fromtbe'
).split())
CLASSIC_OCR_PREFIXES = (
    'exift', 'poffeff', 'conftitut', 'fubject', 'fupreme', 'perfon', 'fpecial', 'fecond', 'felf',
    'affign', 'paffed', 'paffage', 'majfachuf', 'attornie', 'fettl', 'ftatute', 'fuppof',
)
CLASSIC_OCR_FIRST = frozenset(p[0] for p in CLASSIC_OCR_PREFIXES)
CLASSIC_OCR_LITERALS = ('bevc-nue', 'sc-u', 't,_', 'judgés')
AR_FRAGMENT = re.compile(r'\bar (?:sing|verdict|suit|subject)\b')
WORD_ALPHA_RX = re.compile(r'[a-z]+')


def has_classic_ocr(t):
    tl = t.lower()
    if AR_FRAGMENT.search(tl):
        return True
    for lit in CLASSIC_OCR_LITERALS:
        if lit in tl:
            return True
    for w in WORD_ALPHA_RX.findall(tl):
        if w in CLASSIC_OCR_WORDS:
            return True
        if w[0] in CLASSIC_OCR_FIRST and w.startswith(CLASSIC_OCR_PREFIXES):
            return True
    return False
# Also catch OCR'd "ar" attached to punctuation (ar.e, ar.d, ar.t, ar®, ar^, ar&, ar"e")
AR_OCR_RX = re.compile(r'\b[Aa][Rr]\.[a-zA-Z]\b|\b[Aa][Rr]["\'^®&]\w*')

# Mid-word digit corruption (e.g. pr0cee, f0r, t0, 1n, c0urt)
MID_DIGIT_RX = re.compile(r'\b[A-Za-z]+[01][a-z]{2,}\b|\b[a-z]{2,}[01][a-z]+\b')
# Strange mid-word punctuation (e.g. an.enforcement, T.he, ju.dges, ing.w)
WEIRD_PUNCT_RX = re.compile(r'[a-z]\.[a-z]{2,}|[A-Z]\.[a-z]{2,}|[a-z]["\'`_^*][a-z]{2,}|[A-Za-z],[A-Za-z]{2,}')
URL_END_RX = re.compile(r'(?:com|org|gov|edu|net|law|html|php|pdf|www|http)$', re.I)

WORD_TOKEN = re.compile(
    r"""^[(\["'“‘§]*([A-Za-z][a-z'’-]*|[A-Z][A-Z'’-]+|[A-Z]\.|\d+[a-z]{0,2}|\d+[.,:]\d+|"""
    r"""\d+(?:\([a-zA-Z0-9]+\))+|§+\d*(?:\([a-zA-Z0-9]+\))*|&|[A-Za-z]\.[A-Za-z]\.?)[.,;:)\]"'”’?!]*$"""
)
WORD_LOWER = re.compile(r'(?<![A-Za-z])[a-z]{3,}(?![A-Za-z])')

# Counsel-line leaks in U.S. Reports headnotes/syllabi (including OCR'd Mr. -> Ar./Air./Xir./Mlr./Mir./21r.)
STATED_TAIL_RX = re.compile(
    r"(?:\s+|^)(?:THE|The)\s+(?:case|facts)\s+(?:is|are|axe)\s+(?:sufficiently\s+)?stated\s+in\s+the\s+['‘]?(?:opinion|opinibn|opimon)\b.*$",
    re.S,
)
COUNSEL_LINE_RX = re.compile(
    r"\b(?:Mr|Mrs|Messrs|Ar|Air|Xir|Mlr|Mir|21r)\.\s*(?:Solicitor[- ]General|Attorney[- ]General|[A-Z][\w.]*\s+[A-Z])[^.\n]{0,160}"
    r"\b(?:for\s+(?:the\s+)?(?:plaintiffs?|defendants?|petitioners?|respondents?|appellants?|appellees?|express\s+companies)|on\s+the\s+brief)|"
    r"\b(?:for\s+(?:the\s+)?(?:plaintiffs?|defendants?)\s+in\s+error|was\s+on\s+the\s+brief|were\s+on\s+the\s+brief|"
    r"argued\s+the\s+cause|reargued\s+the\s+cause|submitted\s+the\s+cause)\b",
    re.I,
)
# Also catch OCR'd "Mr. ... delivered the opinion" tail inside a short headnote/syllabus
DELIVERED_TAIL_RX = re.compile(
    r"(?:\s+|^)(?:(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\.?\s+)?"
    r"(?:MR\.?|Mr\.?)\s+(?:CHIEF\s+)?JUSTICE\s+[A-Z\-]+\s+delivered\s+the\s+opinion.*$",
    re.S,
)

# OCR artifacts where "f" or weird chars appear in lowercase words? Handled by clean_vocab OOV ratio!
_VOCAB = None


def _load_js(path):
    s = open(path, encoding='utf-8').read().strip().rstrip(';')
    if 'Object.assign(' in s:
        i = s.index('Object.assign(')
        return json.loads(s[s.index(',', i) + 1:].rstrip().rstrip(')'))
    return json.loads(s[s.index('=') + 1:])


def _strip_tags(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s or '')).strip()


def clean_vocab():
    """Vocabulary built strictly from clean non-OCR sources (NOT docs/data/headnotes/)."""
    global _VOCAB
    if _VOCAB is not None:
        return _VOCAB
    df = collections.Counter()

    def add(s):
        if s:
            df.update(set(re.findall(r'(?<![A-Za-z])[a-z]{2,}(?![A-Za-z])', s.lower())))

    scotus_p = os.path.join(DATA, 'scotus.js')
    if os.path.exists(scotus_p):
        for c in _load_js(scotus_p).get('cases', []):
            add(c.get('q'))
            add(c.get('ds'))
            add(c.get('h'))
    conan_p = os.path.join(DATA, 'commentary.js')
    if os.path.exists(conan_p):
        for essays in _load_js(conan_p).get('sections', {}).values():
            for e in essays:
                for p in e.get('p', []):
                    add(_strip_tags(p))
    fed_p = os.path.join(DATA, 'library-federalist.js')
    if os.path.exists(fed_p):
        for f in _load_js(fed_p):
            for p in f.get('paras', []):
                add(_strip_tags(p))
    stat_p = os.path.join(DATA, 'statutes.js')
    if os.path.exists(stat_p):
        for s in _load_js(stat_p).get('statutes', []):
            add(s.get('blurb'))
    art_p = os.path.join(DATA, '../../site-data/articles/articles.js')
    if os.path.exists(art_p):
        for a in _load_js(art_p).get('articles', []):
            ab = a.get('ab') or ''
            if ab and not NOISE_CHAR_RX.search(ab) and not BACKSLASH_OCR_RX.search(ab):
                add(ab)
    for f in glob.glob(os.path.join(DATA, 'aibriefs', '*.js')):
        for b in _load_js(f).values():
            add(b.get('holding'))
            add(b.get('reasoning'))

    _VOCAB = {w for w, c in df.items() if c >= 2}
    return _VOCAB


# Restrict spacing repairs to ordinary prose in scanned Reports. Avoid
# dotted citations, web addresses and sentence breaks before capitals.
_JOINED = re.compile(
    r'(?<![\w./@-])(the|and|for|that|this|with|from|under|such|which|their|where|'
    r'when|without|upon|between|into|than|more|only|merely|would|could|should)'
    r'\.([a-z]{3,})(?![\w./@-])'
)


def repair_spacing(text):
    return _JOINED.sub(r'\1 \2', text)


# Some scans end in a partial line of appearances or procedural history.
# Only cut at a complete sentence, never at a reporter abbreviation.
_DANGLING = re.compile(r'(?:,|\s(?:and|the|of|a|in|to|that|for|with|from|by))$')
_END = re.compile(r'(?<=[a-z]{3})[.?!](?=\s+[A-Z“"‘*])')


def trim_fragment(text):
    text = text.strip()
    if not _DANGLING.search(text):
        return text
    ends = [m.end() for m in _END.finditer(text)
            if not re.search(r'\b(?:Inc|Corp|Assn|Supp|Gen|Stat|Rev|Reg|Dept|Mass|Misc|Minn|Wash|Pet|Dec|Oct|Sept|Jan|Feb|Aug|Nov|Mar|Apr|Jun|Jul)\.$', text[:m.end()])]
    if ends:
        tail = text[ends[-1]:]
        if len(tail) > 160 or re.search(r'\bHeld:|\n\s*(?:\d+\.|\([a-z]\))', tail):
            return text
        return text[:ends[-1]]
    # Don't present a short, unfinished caption as a summary.
    return '' if len(text) < 160 else text


def strip_counsel(text):
    """Remove leaked counsel lines and 'The case is stated in the opinion.' tails from headnotes/syllabi."""
    if not text:
        return ''
    out = []
    for line in text.replace('\r', '').split('\n'):
        s = repair_spacing(line.strip())
        if not s:
            continue
        # Cut off "THE case is stated in the opinion. Mr. ..." tail
        s = STATED_TAIL_RX.sub('', s).strip()
        # Cut off inline counsel blocks starting with ". Mr. ... for plaintiff/defendant in error"
        if not s:
            continue
        m = re.search(
            r"(?:(?<=[.])|\s)(?:(?:MR|Mr|Mrs|Messrs|Ar|Air|Xir|Mlr|Mir|21r|Ab)['’.]?\s*"
            r"(?:Solicitor|Attorney|[A-Z][\w.]*\s+[A-Z]|\s*J\.)|(?:\.?\.?Y\.|\.?Xh\.|\.?Xr2\.)\s+[A-Z])",
            s,
        )
        if m and COUNSEL_LINE_RX.search(s[m.start():]):
            s = s[:m.start()].strip()
        if s and DELIVERED_TAIL_RX.search(s):
            # Only strip when it's a tail after a preceding syllabus sentence, or starts the line with date + delivered
            dm = DELIVERED_TAIL_RX.search(s)
            if dm.start() > 0 or len(s) < 600:
                s = s[:dm.start()].strip()
        if s and COUNSEL_LINE_RX.search(s) and len(s) < 260:
            continue
        if s:
            out.append(s)
    return trim_fragment('\n'.join(out))


def garble_reason(text, min_words=8):
    """Return a short reason string if text is broken/garbled OCR, else None."""
    if not text or not text.strip():
        return 'empty'
    t = text.strip()
    if SPACE_FRAG_RX.search(t):
        return 'space_frag'
    if BACKSLASH_OCR_RX.search(t):
        bs_hits = len(BACKSLASH_OCR_RX.findall(t))
        if '\\•' in t or '\\*' in t or bs_hits >= 2:
            return 'backslash_ocr'
    if AR_OCR_RX.search(t):
        return 'ar_ocr'
    if has_classic_ocr(t):
        return 'classic_ocr'

    toks = t.split()
    n_tok = len(toks)
    if not n_tok:
        return 'empty'
    vocab = clean_vocab()
    words = WORD_LOWER.findall(t)
    nw = len(words)
    oov_rate = sum(1 for w in words if w not in vocab) / nw if nw else 0.0
    tok_bad = sum(1 for tk in toks if not WORD_TOKEN.match(tk)) / n_tok
    noise = len(NOISE_CHAR_RX.findall(t))
    mid_dig = len(MID_DIGIT_RX.findall(t))
    wp = [w for w in WEIRD_PUNCT_RX.findall(t) if not URL_END_RX.search(w)]

    if noise >= 6:
        return f'noise={noise}'
    if noise >= 3 and (oov_rate >= 0.06 or tok_bad >= 0.12 or len(wp) >= 1 or mid_dig >= 1):
        return f'noise={noise},oov={oov_rate:.2f}'
    if noise >= 2 and (oov_rate >= 0.10 or tok_bad >= 0.15 or len(wp) >= 2 or mid_dig >= 2):
        return f'noise={noise},oov={oov_rate:.2f}'
    if n_tok >= 6 and tok_bad >= 0.25 and oov_rate >= 0.10:
        return f'tok_bad={tok_bad:.2f},oov={oov_rate:.2f}'
    if n_tok >= 6 and tok_bad >= 0.35:
        return f'tok_bad={tok_bad:.2f}'
    if nw >= 12 and oov_rate >= 0.30:
        return f'oov={oov_rate:.2f}'
    if nw >= min_words and oov_rate >= 0.38:
        return f'oov={oov_rate:.2f}'
    if nw >= min_words and oov_rate >= 0.22 and (tok_bad >= 0.10 or len(wp) >= 1 or mid_dig >= 1 or noise >= 1):
        return f'oov={oov_rate:.2f},mix'
    if nw >= min_words and oov_rate >= 0.16 and (len(wp) >= 2 or mid_dig >= 2 or noise >= 1 or tok_bad >= 0.15):
        return f'oov={oov_rate:.2f},sig'
    if len(wp) >= 2 and oov_rate >= 0.12:
        return f'wp={len(wp)},oov={oov_rate:.2f}'
    if mid_dig >= 2 and oov_rate >= 0.12:
        return f'mid_dig={mid_dig},oov={oov_rate:.2f}'
    return None


def is_garbled(text, min_words=8):
    return garble_reason(text, min_words=min_words) is not None


def drop_noise_lines(text):
    """Leave out single lines that are mostly scanning noise (e.g. a smudged first headnote)."""
    if not text:
        return ''
    vocab = clean_vocab()
    keep = []
    for line in text.replace('\r', '').split('\n'):
        s = line.strip()
        if not s:
            continue
        if SPACE_FRAG_RX.search(s) or BACKSLASH_OCR_RX.search(s) or AR_OCR_RX.search(s) or has_classic_ocr(s):
            continue
        toks = s.split()
        words = WORD_LOWER.findall(s)
        oov = (sum(1 for w in words if w not in vocab) / len(words)) if words else 0.0
        tok_bad = (sum(1 for tk in toks if not WORD_TOKEN.match(tk)) / len(toks)) if toks else 0.0
        noise = len(NOISE_CHAR_RX.findall(s))
        if noise >= 2 and (len(words) < 6 or oov >= 0.10 or tok_bad >= 0.15):
            continue
        if len(words) >= 4 and oov >= 0.28:
            continue
        if len(toks) >= 4 and tok_bad >= 0.30:
            continue
        keep.append(s)
    return '\n'.join(keep).strip()


def _test():
    bad = [
        "These ar.e -'.actions by tfie plaintiffs in error to recover tbe value of certain packages",
        "1. Tbe Act of October 15, 1914, known as the Clayton Act, is applicable.",
        "On the record in this case, che Depiuty Commissioner was justified in finding notice within § 12 (d) of the Ar.t.",
        "While in strictly criminal prosecutions the jury may not return ar verdict against the defendant",
        "Central Pacific Railroad Company v. California, ante 91, affirmed and followed. THE case is stated in the opinibn. Air. J. Rubley Ashton",
        "ON the firft day of the term, Bradford prefented to the court, a writ, purporting to be a writ of error, iflued out",
        "Fede ral a n cl st ate go\\•ernments haYe commit t ed inten sified concern a n d en ergy",
        "1:T.he purpose of.the Food and DrugnAct inforbidding misbranding is to prevent misleading statements",
        ",%eilf...,T0DD, J. THIS was a case certified from the Circuit Court, to Pmh;h;t Ar\"e\" f,.om pr0cee<ijng to",
    ]
    good = [
        "The AR-15 is the best-selling rifle in the United States, with as many as 16 million Americans owning an AR-15-style firearm.",
        "Does the refusal to register a trademark under 15 U.S.C. § 1052(c) violate the Free Speech Clause of the First Amendment?",
        "Section 1322(b)(2) prohibits a Chapter 13 debtor from relying on §506(a) to reduce an undersecured homestead mortgage.",
        "The court heard arguments regarding the sale of goods without a license in the State of Missouri.",
        "Over the last century, humans have warmed the planet by approximately 1.0°C.",
        "2. THE executor, or the administrator durante minore aetate, must pay £50 to the heir.",
        "The three respondent railroads sued the United States in the Court of Claims under the Tucker Act.",
        "Ashwander Rules include: • Rule 1) The Rule against friendly, non-adversarial suits.",
        "Must sergeants and lieutenants in the St. Louis Police Department be paid for working overtime pursuant to the Fair Labor Standards Act of 1938?",
    ]
    ok = True
    for s in bad:
        r = garble_reason(s)
        if not r:
            print('FAIL (expected bad):', s[:90])
            ok = False
    for s in good:
        r = garble_reason(s)
        if r:
            print('FAIL (expected good, got %s):' % r, s[:90])
            ok = False
    assert strip_counsel("Where the.court and.the parties agreed.") == "Where the court and the parties agreed."
    assert strip_counsel("See U.S.C. § 12 and https://the.court.gov.") == "See U.S.C. § 12 and https://the.court.gov."
    assert trim_fragment("The judgment is reversed. Assistant Attorney General Mitchell,") == "The judgment is reversed."
    assert not trim_fragment("Barnes, one of the defendants,")
    assert trim_fragment("An appeal from the U.S. Court of Appeals.") == "An appeal from the U.S. Court of Appeals."
    assert not has_classic_ocr("A particular subject or a popular singer.")
    assert not has_classic_ocr("A similar suit involving the same rule.")
    assert trim_fragment("The court affirmed. Held: The statute violates the") == "The court affirmed. Held: The statute violates the"
    # Counsel stripping
    c1 = "United States v. Jones, ante, 1, affirmed. THE case is stated in the opinion..Ab'. Solicitor General for plaintiff in error..Mr. James I. Bradfordfor defendant in error."
    assert strip_counsel(c1) == "United States v. Jones, ante, 1, affirmed.", strip_counsel(c1)
    c2 = "Decided on authority of Bacon v. Walker, ante, p. 311. 9 Idaho, 740, affirmed. THE facts are stated in the opinion. Mr. S. Stockslager, with whom Mr. W. E. Borah was on the brief, for plaintiff in error."
    assert strip_counsel(c2) == "Decided on authority of Bacon v. Walker, ante, p. 311. 9 Idaho, 740, affirmed.", strip_counsel(c2)
    c3 = "1. The judgment is reversed for the reasons stated in Smith v. Jones.\nMr. John Doe for plaintiff in error."
    assert strip_counsel(c3) == "1. The judgment is reversed for the reasons stated in Smith v. Jones.", strip_counsel(c3)
    if ok:
        print(f'ocr_filter tests passed ({len(bad)} bad, {len(good)} good, 3 counsel-strip)')
    else:
        raise SystemExit(1)


if __name__ == '__main__':
    import sys
    if '--test' in sys.argv:
        _test()
