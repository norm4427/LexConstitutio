"""Does a sentence's overruling, questioning or "declined to follow" language aim at the decision it cites?

Used by build_circuit_citator.py on every treatment the local model confirmed. The model mixes up the decision that was overruled
with the one that did the overruling ("abrogated by Bucklew", "we overruled Harp in Simmons") and passes words about a party, a
statute or a third case: read by hand on Dec 22, 2026, close to half of the 183 circuit signals on the site were of that kind. This keeps a signal
only when the decision is named as the object of the words. It misses some real ones ("that holding has been abrogated").

    aimed(case name, citation, sentence, 'o' | 'y')   ->  True / False
"""
import re
import unicodedata

GENERIC = set('united states america state states city county board commission commissioner company corporation corp inc llc ltd department dept secretary attorney general '
              'warden district school university national american international association union bank insurance health medical center service services labor relations '
              'people matter estate trust group holdings financial industries systems north south east west northern southern eastern western new york texas florida '
              'california virginia carolina ohio illinois michigan indiana georgia alabama social security administration director office federal bureau revenue police sheriff '
              'defendant appellant appellee petitioner respondent others other et al the and for of in re ex rel plaintiff plaintiffs applic appl application '
              'john james robert michael william david richard thomas charles joseph daniel paul mark george kevin brian steven edward ronald anthony jason matthew gary jose larry'.split())
WORD = {'o': r'(?:[Oo]verrul\w+|[Aa]brogat\w+|supersed\w+|vacat\w+)',
        'y': r'(?:question\w*|doubt\w*|criticiz\w*|critici[sz]ed|undermin\w+|disagree\w*|declin\w+ to (?:follow|adopt|extend)|part(?:ed|ing)? ways|reject\w*|unpersua\w+|not persuaded|not (?:find|found) .{0,30}persuasive|wrongly decided|disapprov\w+|depart\w* from|break\w* with|not follow)'}
PASSIVE = {'o': r'(?:overruled|abrogated|superseded|vacated|no longer (?:good|binding|valid|controlling)|not good law|undermined to the point of abrogation)',
           'y': r'(?:questioned|criticized|undermined|doubted|called into (?:question|doubt)|no longer|not good law|wrongly decided|unpersuasive|in (?:serious )?doubt|disapproved|on shaky ground)'}
CITES = re.compile(r',? ?(?:No\. [\w-]+, )?\(?\d+ (?:F\.(?: ?(?:2d|3d|4th|App[\'’]x))?|U\.S\.|S\. ?Ct\.|WL|L\. ?Ed\. ?2d)(?: ?at)? ?[\d_*]+(?:, ?[\d–\-—n. ]+)*(?: ?\([^()]*\))*|\((?:[^()]*(?:Cir\.|en banc|19\d\d|20\d\d|internal quotation|emphasis|citation|quoting|quotation)[^()]*)\)')
NOTME = re.compile(r'\b(?:argu\w+|contend\w*|assert\w*|insist\w*|whether|if|unless|until|not been|never been|suggests? that|dissent\'?s?|concurrence\'?s? that|question of|argument that|bound to follow)\b', re.I)


def names(case):
    out = []
    for side in re.split(r'\bv\.?\s', case or ''):
        ws = [w for w in re.findall(r"[A-Z][\w’'-]{2,}", side) if w.lower() not in GENERIC and w.lower().strip("'’s") not in GENERIC]
        out += ws
    return list(dict.fromkeys(out))


def aimed(case, cite, sent, kind):
    plain = lambda t: ''.join(c for c in unicodedata.normalize('NFD', t or '') if not unicodedata.combining(c)).replace('’', "'")
    case, s = plain(case), re.sub(r'\s+', ' ', plain(sent))
    s = re.sub(r'\[(\w)\]', r'\1', s)
    vol = re.match(r'(\d+) (F\.\S*(?: App’x| App\'x)?)', cite or '')
    if vol:                                  # the cite alone also names the decision
        s = re.sub(r'\b' + vol.group(1) + r' ' + re.escape(vol.group(2)) + r' (?:at )?\d+', ' THISCASE ', s)
    s = re.sub(r'\s+([,.;])', r'\1', re.sub(r'\s+', ' ', CITES.sub('', s)))
    ns = names(case) + ['THISCASE']
    T = r'(?<![\w-])(?:' + '|'.join(re.escape(n) for n in ns) + r")(?![\w-])"
    # "... overruled our decision in United States v. T": no other case may stand between the words and the decision
    lead = (r"(?:,? (?:in part|effectively|expressly|implicitly|recently|partially|the|our|its|that|this|court[’']s|circuit[’']s|[A-Z][\w.]+ Circuit(?:[’']s)?|(?:prior|earlier|previous|own|recent|panel|original|now|contrary|split|2-1|then|precedential)|decisions?|"
            r"contrary|holdings?|opinions?|rulings?|reasoning|conclusions?|analysis|approach|view|rule|precedents?|judgment|continu\w+|vitality|validity|applicability|of|in|with|and|on|respectfully|by|which|held|a|portion|part|majority|court|that|soundness|correctness|remains?|to|follow|adopt|extend|into|question|doubt|upon|about|over|case|for|as|"
            r"from|persuaded|state|is|logic|premise|test|the [A-Z]\w+ court|re|In|United|States|America|v\.?|[A-Z][\w.’'&-]*,?(?= (?:v\.|[A-Z][\w.’'&-]* v\.|[A-Z][\w.’'&-]* [A-Z][\w.’'&-]* v\.)))){0,16},? ?")
    for m in re.finditer(r'\b' + WORD[kind] + r'\b' + lead + T + r"(?! (?:dissent|concurrence|majority's reading|argument))", s):
        mid = re.sub(WORD[kind], '', m.group(0), count=1)
        before = s[max(0, m.start() - 70):m.start()]
        if re.search(r'\bby (?!the)', mid) and not re.search(r'not persuaded|unpersua', m.group(0)) or NOTME.search(before) or NOTME.search(mid):
            continue
        if re.search(r'\b(?:been|was|were|is|are|be)(?: \w+)? $', before) and kind == 'o':      # "was overruled in T": T did it
            continue
        if kind == 'o' and re.match(r'\w+ (?:it |them )?(?:in|by|with) ', m.group(0)):
            continue
        return True
    for m in re.finditer(T + r"(?:[’']s [\w\s-]{3,60}?)?,?(?: and (?:its progeny|[A-Z]\w+))?,? (?:\w+,? ){0,4}?(?:has|have|had|was|were|is|are|must)(?: (?:since|now|also|been|be|therefore|thus|likely|effectively|partially|implicitly|subsequently|recently|largely|later|itself|widely|at least|in part|expressly|not|on|called)){0,4} " + PASSIVE[kind], s):
        if NOTME.search(s[max(0, m.start() - 70):m.end()]) or re.search(r'\bin (?:[\w.]+ )?(?:v\. )?$', s[max(0, m.start() - 12):m.start()]) and re.search(r', [\w ]*(?:has|had|was|were|is)', m.group(0)):
            continue
        return True
    return kind == 'o' and bool(re.search(r'\b(?:now|since)[- ](?:abrogated|overruled|superseded|vacated)\b' + lead + T, s))
