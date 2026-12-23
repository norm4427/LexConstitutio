"""The parts of a case brief that can be copied from the opinion itself: docs/data/passages/<shard>.js (256, by the case id's hash), window.CASE_PASSAGES[<case id>].

Why: a review of 269 briefs written by the local model (qwen3:8b) found an error in 182 (wrong outcome, invented dissent, reversed
holding), and in a trial it also chose badly when it only had to pick sentences by number. So no model is used here. Every
line is a sentence copied from the opinion, found by rules, and a part that no sentence clearly fits is left out. The case page puts
these next to the reporter's syllabus, which it splits into facts and "Held" (docs/app.js), so the holding is the official one.

  a  the author of the opinion of the Court, from the opinion's own heading
  q  the question            "The question is whether ...", "We granted certiorari to decide ..."
  h  an express holding      "We hold that ...", only when no syllabus with "Held", Oyez summary or supremecourt.gov holding gives it
  j  the judgment            the closing words ("Judgment reversed.")
  s  separate opinions       [heading, kind, [sentences]]: the opinion's heading and up to two sentences in the writer's own voice
Rows are [text, opinion number, paragraph number, page]. A sentence is never used when it reports a party's argument, a lower court's
view or another case's holding, when it is mostly citations, or when the scan garbled it (words almost no other opinion has).

  python scripts/build_case_passages.py                build every case with opinion text (docs/data/op + data/raw/op_r2)
  python scripts/build_case_passages.py --sample N     print N random results for a hand check (--seed S, --ids a,b)
"""
import collections, glob, json, math, os, random, re, sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ocr_filter import has_classic_ocr  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
OUT = 'docs/data/passages'
VOCAB = 'data/raw/passages_vocab.json'

ABBR = (r"(?:\b(?:v|vs|No|Nos|Mr|Mrs|Ms|Dr|Messrs|Jr|Sr|St|Co|Cos|Constr|Mfg|Ins|Indus|Elec|Tel|Transp|Univ|Hosp|Ry|R\.R|Corp|Inc|Ltd|Bros|Assn|Ass'n|Dept|Gen|Gov|Hon|Capt|Col|Lt|Sgt|Rev|Stat|Const|Art|Arts|Amend|Sec|Secs|"
        r"Ch|ch|cl|pt|pp|p|par|ed|Ed|Cir|Ct|Dist|App|Div|Supp|Cong|Sess|Rep|Repts|Cas|Am|Eng|Eq|Ex|ex|Ann|Fed|Reg|Comm|Commr|Comp|Laws|Rem|Civ|Crim|Proc|Pol|"
        r"Wall|How|Pet|Wheat|Cranch|Dall|Black|Otto|Blatch|Mass|Pa|Va|Md|Conn|Cal|Colo|Ill|Ind|Kan|Ky|La|Mich|Minn|Miss|Mo|Neb|Nev|Okla|Ore|Tenn|Tex|Vt|Wash|Wis|Wyo|Ala|Ariz|Ark|Del|Fla|Ga|"
        r"Jan|Feb|Mar|Apr|Aug|Sept|Oct|Nov|Dec|cf|Cf|et al|al|seq|viz|i\. ?e|e\. ?g|supra|infra|id|Id|Ibid|ibid|op|cit|c|C|R|S|U|N|E|W|D|H|J|A|B|F|G|L|M|O|P|T|I|V|X|K|Q|Y|Z|Cr|Bl|Term|Fla|Neg|approx)\.)$")
ABBR = re.compile(ABBR)
END = re.compile(r'[.?!][”"\'’)\]]*\s+(?=[“"\'‘(\[]?[A-Z])')
CITE = re.compile(r'\d+\s+(?:U\. ?S\.|S\. ?Ct\.|Wall\.|How\.|Pet\.|Wheat\.|Cranch|Dall\.|Otto|Black\b|F\. ?(?:2d|3d|Supp|R)?|Stat\.|[A-Z][a-z]+\. ?(?:St\. )?(?:Rep|App)?\.?)\s*(?:\([^)]*\)\s*)?§?\s*\d+|\b[A-Z][\w.&\' ]{2,40} v\. [A-Z]|\bsupra\b|\bante\b|\bId\.|\bIbid|\bapp(?:endix)?\. \d', re.I)
JUDGE_ONLY = re.compile(r'^\W*(?:Mr\.? )?(?:The )?(?:Chief )?Justice', re.I)
ARGUE = re.compile(r"\b(?:contend|contends|contended|contention|contentions|argue|argues|argued|argument (?:is|that|of)|insist|insists|insisted|urge|urges|urged|claim(?:s|ed)? (?:that|to)|assert(?:s|ed)?|"
                   r"maintain(?:s|ed)? that|suggest(?:s|ed)? that|alleg(?:e|es|ed|ing)|it (?:is|was|has been) (?:said|objected|urged|argued|contended|insisted|suggested|claimed)|submits?|according to|"
                   r"complain(?:s|ed)?|counsel|dissent|theory of the|we are (?:asked|told|urged)|would have us|supposed)\b", re.I)
BELOW = re.compile(r"\b(?:district (?:court|judge)|circuit court|courts? of appeals?|court below|trial (?:court|judge)|lower courts?|state courts?|supreme (?:judicial )?court of|supreme court of the state|"
                   r"(?:three-judge|superior|appellate|county|probate|chancery|common pleas|city|municipal|police) court|appellate division|court of (?:claims|chancery|errors|common pleas|civil|criminal|customs|private)|"
                   r"commission|the board|referee|master|jury|appeals council|the [A-Z][a-z]+ supreme court|chancellor)\b", re.I)
OTHER = re.compile(r"\bin (?:that|those|the) cases?\b|\bin (?:the )?[A-Z][\w.' ]+ v\. |\b(?:we|the court|this court|it was|was there|as) (?:have |has |had )?(?:recently |long |there |also |previously |repeatedly |often |since |consistently |already )*(?:held|decided|said|stated|observed|recognized|declared|ruled|noted|pointed out|explained)\b(?! (?:here|today))", re.I)
NEG = re.compile(r"\b(?:we (?:do not|need not|have no occasion to|express no|intimate no|are not called upon to|assume|may assume)|need not (?:be )?(?:decide|consider|determine)|without deciding|unnecessary to (?:decide|consider|determine|inquire|discuss)|"
                 r"if (?:we|it|this|the)|even if|whether or not we|would (?:be|have|require))\b", re.I)
VAGUE = re.compile(r"^(?:it|this|that|these|those|they|he|she|such|but|and|yet|or|nor|so|for|hence|then|there|his|her|its|their|both|neither|either|the (?:former|latter|same|second|first|other|next|third)|as (?:to|for)|moreover|furthermore|nevertheless|however|again|also|further|similarly|likewise|on the (?:other|contrary)|in (?:such|this|that|these|those)|another|to (?:this|that|the same))\b", re.I)

HOLD1 = re.compile(r"\b(?:we|and|court)\s+(?:(?:therefore|accordingly|thus|now|also|today|hence|consequently|must|further|do|then|so|only|simply|unanimously|here|are constrained to|are compelled to|are required to|have no (?:doubt|hesitation) (?:but|in)?)[, ]+)*(?:hold|holds|conclude|holding|concluding)\b(?:[, ]+(?:therefore|accordingly|then|only|simply|today|now|as we do|also|here|further)[,]?)*\s+(?:that|the|it|only|unconstitutional|invalid)\b", re.I)
HOLD2 = re.compile(r"\b(?:we (?:are|are all|are clearly|are therefore|are accordingly|are unanimously|are also|are,? therefore,?) (?:of (?:the )?opinion|satisfied|clear|clearly of (?:the )?opinion|persuaded|convinced)|we (?:think|find|believe|agree|decide|affirm|reaffirm|have no doubt)(?:,? (?:therefore|then|accordingly|clearly),?)? (?:it (?:is )?(?:clear|plain|evident|manifest)?,? ?)?that|our (?:conclusion|judgment|opinion|holding|view) is|"
                   r"in our (?:opinion|judgment|view)|(?:the )?opinion of (?:the|this) court (?:is )?that|it is the opinion of (?:the|this) court|the court is of (?:the )?opinion|it (?:necessarily |therefore |thus |clearly )?follows,?(?: therefore,?)? that|we (?:cannot|do not) (?:think|agree|doubt|believe|find|say|hold|perceive|see))\b", re.I)
HOLD3 = re.compile(r"\b(?:is|are|was|were|be|as)(?: \w+){0,3}? (?:unconstitutional|invalid|void|valid|constitutional|repugnant to|in conflict with|in violation of|within the (?:power|constitutional power|protection)|beyond the (?:power|reach)|not (?:unconstitutional|entitled|repugnant|liable|subject|barred|within|a violation)|entitled to|(?:a )?(?:denial|deprivation) of|inapplicable|barred by|protected by|subject to)\b|\b(?:violates?|does not (?:violate|deny|deprive|offend|impair|authorize|apply|extend|permit|require|forbid|preclude|bar|confer)|did not (?:violate|deny|deprive|err|offend|impair)|denied (?:him|them|petitioners?|due process|equal protection)|must (?:be |therefore be )?(?:sustained|upheld|stricken|set aside|fail|fall)|cannot (?:stand|be (?:sustained|maintained|upheld)))\b", re.I)
QUEST = re.compile(r"\b(?:the|a|an|our|one|this|sole|only|single|principal|main|first|narrow|precise|ultimate|basic|central|real|primary|important)\s+(?:\w+\s+){0,3}?(?:question|issue|questions|issues|inquiry|point|controversy)\b.{0,140}?\b(?:is|are|was|be|presents?|concerns?|involves?|raised|whether|turns|relates?|arises?)\b|\b(?:granted|allowed|noted|issued|took|grant)\b.{0,90}\b(?:to (?:decide|consider|resolve|determine|review|address|settle)|certiorari .{0,40}(?:whether|question|limited to))|\b(?:present|presents|raise|raises|involve|involves)\b.{0,50}\b(?:question|issue|validity|constitutionality)|\b(?:we (?:must|are (?:called|asked) (?:upon )?to|have to|are to) (?:decide|determine|consider)|this case (?:concerns|involves|requires us|calls (?:on|upon) us|asks))\b", re.I)
DISP2 = re.compile(r"\b(?:affirmed|reversed|vacated|dismissed|remanded|so ordered|discharged|quashed|denied|granted|modified|refused|made absolute|answered|be certified|set aside|awarded|overruled|in the (?:affirmative|negative)|must (?:be )?(?:affirm|revers|dismiss)\w*)\b", re.I)
# closing words that are a separate writer's or not an order
BADJ = re.compile(r"\b(?:I|my|Justices? .{2,80}\b(?:is|are|think|thinks|dissents?|concurs?|would)|in this view|suspect|regret|as from|as though|ought (?:to|not)|should be (?!affirmed|reversed|dismissed|vacated|modified)|if)\b", re.I)
OWNSEP = re.compile(r"\b(?:I (?:would|dissent|concur|agree|cannot|think|believe|am|do not|join|disagree|find|conclude|see|have)|in my (?:view|opinion|judgment)|we (?:dissent|concur|agree|would|think|are of)|my (?:view|opinion|brethren|dissent|reasons?|brothers?)|the majority|the Court (?:today|errs|holds|now)|to my mind)\b", re.I)
# a question that is set aside, already answered, hypothetical or not this Court's
BADQ = re.compile(r"\b(?:not|no|never|nor|without|unnecessary|another|different|other) (?:\w+ ){0,4}?(?:question|issue|whether)|\bquestions? (?:is|was|are) not\b|\bwas (?:then |there )?(?:whether|not)|\bdiscussed\b|\b(?:jury|court below|trial court|state court|district court|court of appeals|circuit court)\b.{0,60}\bquestion|\bquestion\b.{0,50}\b(?:jury|discussed|argued|assumed|reserved|left|settled|foreclosed|answered|disposed)|\bquestions? of (?:fact|law|jurisdiction)\b|\b(?:he|she|they|counsel)\b.{0,30}\b(?:raise|present)|\bin every case\b|\bsubject to the question|question will be|\bnow in question\b|^(?:We|The Court|The court) (?:also |further )?(?:hold|held|conclude)", re.I)
# someone other than this Court is speaking
NOTOWN = re.compile(r"\b(?:district|circuit|appeals|trial|state|lower|below|superior|supreme) (?:court|courts|judge)\b.{0,80}\b(?:held|holds|conclude[ds]?|found|ruled|reasoned|thought|believed|said|stated|rested|relied)\b|\bthe court (?:\w+ )?(?:held|concluded|found|ruled|reasoned|below)\b|\b(?:Court|opinion) in \w+.{0,20}\b(?:held|concluded|said)|^(?!.*\bwe\b)[^,]{0,60}\b(?:concludes|believes|says|thinks|complains|points|relies|responds|replies|objects)\b|\bdefen[cs]es? (?:was|were|is|are)\b|\bcounsel\b|\b(?:he|she|they|petitioners?|respondents?|appellants?|appellees?|plaintiffs?|defendants?|government) (?:also |further |then |now |first |next )?(?:contend|argue|say|assert|urge|insist|claim|maintain|suggest|rel[yi]|point)")
STOP = set('the of to and a in that is it was for be by as on not or which this with are from at an have has his had were been its but they their he any such no if there may can will would all under upon who so we our us you i when than then those these them into other must also only one do does did more what shall should could court case cases'.split())


def load_js(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'Object\.assign\([^,]+,', s[:300])
    if m:
        return json.JSONDecoder().raw_decode(s[m.end():])[0]
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def load_op(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'window\.OPINIONS\["([^"]+)"\]\s*=', s)
    return m.group(1), json.loads(s[m.end():].rstrip().rstrip(';'))


def words(t):
    return re.findall(r"[a-z]+", t.lower())


def stems(t):
    return {w[:7] for w in words(t) if len(w) > 2 and w not in STOP}


def sentences(t):
    """[(start, end)] of t's sentences; an abbreviation's or initial's full stop does not end one."""
    out, a = [], 0
    for m in END.finditer(t):
        head = t[a:m.start() + 1]
        if t[m.start()] == '.' and ABBR.search(head[-14:]):
            continue
        if head.count('(') > head.count(')') and len(head) < 900:
            continue
        out.append((a, m.end()))
        a = m.end()
    if t[a:].strip():
        out.append((a, len(t)))
    return out


def page_at(p, off, start):
    pg = start
    for o, n in p[1] or []:
        if o <= off:
            pg = n
    return pg


_V = None
OKCHAR = set('“”‘’—–§¶…éèçêôûüñöâ£½¼¾')
# marks of a bad scan: a comma after an article, a full stop inside a sentence, stray hyphens, words run together
SCAN = re.compile(r"\b(?:a|an|the), |(?<![A-Z.])\b(?!(?:v|vs|al|seq|id|cl|no|p|pp|c|s|ch|ed|supra|infra|ante|post|cit|cf|viz|cir|ct|per cent|cent|e|g|i|art|sec|pt|par|q|et|ibid|op|cert|secs|arts|rem|nos|sub|subd|app|div|dist|stat|const|ann|rev|pet|br|tr|n|nn|f|r|j|jj|u|rep|supp|eq|ex|rel|st|fed|reg|amend)\.)[a-z]+\. [a-z]|[a-z]v\.|(?:^|\s)-(?=[A-Za-z])|[A-Za-z]-(?=[\s,.;])(?! (?:and|or|to)\b)|(?<!-)\b[A-Za-z]+-(?:the|of|and|a|to|that|was|is|on|means)\b(?!-)|-,|,-|[.,;:]{2,}(?<!\.\.\.)(?<!\. \.)|\b[Tt]lie\b|\b[a-z]+(?:tbe|tlie)\b")


def garbled(s):
    """True when the scan broke the sentence: odd characters, split or unknown lower-case words."""
    if re.search(r'[\^~<>|\\®©¬■□▪♦¡•{}_=]|\w[.,;:!](?=[a-z]{2})(?!\w?\.)|\b[a-z]+\d+[a-z]*\b|\s[,;.](?!\s?\.)|[a-z][A-Z]{2,}|--[a-z]?-', s):
        return True
    if has_classic_ocr(s) or SCAN.search(s) or re.search(r"[a-z]['’](?!(?:s|t|re|ve|ll|d|m|clock|er|em)\b)[a-z]", s) or re.search(r"(?<!s)['’] (?=[a-z])", re.sub(r"[‘'][^‘’']{2,}['’]", ' ', s)):
        return True
    if any(c not in OKCHAR and (ord(c) > 127) for c in s):
        return True
    if s.count('“') != s.count('”') or s.count('(') != s.count(')') or s.count('[') != s.count(']') or s.count('"') % 2:
        return True
    ws = [w for w in re.findall(r"(?<![A-Za-z'’.-])[a-z]{2,}(?![A-Za-z'’-])", s)]
    if not ws:
        return True
    bad = [w for w in ws if _V.get(w, 0) < 40]
    if any(_V.get(w, 0) < 8 for w in bad) or len(bad) > 1:
        return True
    return bool(re.search(r"\b(?!(?:a|A|I|O|v|c|d|s|p|n|q|b|e|x|C|J)\b)[a-zA-Z]\b(?![.’'\-)&])", re.sub(r"[§“”‘’'\"(][a-zA-Z]\b|\b[A-Z]\.|’[a-z]\b|'[a-z]\b", ' ', s)))


def usable(s, lo=6, hi=95):
    n = len(s.split())
    return lo <= n <= hi and s[0] in '“"\'‘[($§' + 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' and re.search(r'[.?!][”"’\')\]]*$', s) and not garbled(s)


def clean(s):
    return re.sub(r'\s+', ' ', s).strip()


def overlap(a, b):
    return len(a & b) / (math.sqrt(len(a) * len(b)) + 1e-9) if a and b else 0


def build(args):
    path, official, first_official, held = args
    cid, d = load_op(path)
    ops = d.get('ops') or []
    if not ops or ops[0]['k'] not in ('majority', 'plurality', 'percuriam'):
        return cid, None
    off = stems(official) if official else set()
    foff = stems(first_official) if first_official else set()
    S = []           # (text, para, page, flags) of the majority
    pg = d.get('first')
    for pi, p in enumerate(ops[0]['p']):
        t = p[0]
        for a, b in sentences(t):
            S.append((clean(t[a:b]), pi, page_at(p, a, pg)))
        if p[1]:
            pg = p[1][-1][1]
    n = len(S)
    if not n:
        return cid, None
    used = set()

    def row(i):
        used.add(i)
        return [S[i][0], 0, S[i][1], S[i][2]]
    R = {}
    # the judgment: the last sentence among the closing ones that disposes of the case
    for i in range(n - 1, max(-1, n - 7), -1):
        s = S[i][0]
        if DISP2.search(s) and len(s.split()) <= 60 and not garbled_short(s) and not BADJ.search(s) and not ARGUE.search(s) and not OTHER.search(s):
            j = i
            while j - 1 >= 0 and j > n - 5 and re.fullmatch(r'\W*(?:it is )?so ordered\W*', S[j][0], re.I) and DISP2.search(S[j - 1][0]) and len(S[j - 1][0].split()) <= 60 and not garbled_short(S[j - 1][0]):
                j -= 1
            # consolidated cases: one order per docket number, so all of them or none
            while re.search(r'\bNos?\. ?\d', S[j][0]) and j and re.search(r'\bNos?\. ?\d', S[j - 1][0]) and DISP2.search(S[j - 1][0]) and i - j < 5:
                j -= 1
            if any(garbled_short(S[x][0]) for x in range(j, i + 1)) or re.search(r'\bshould be\b', S[i][0]) and not re.search(r'\b(?:we|therefore|accordingly|opinion)\b', S[i][0], re.I):
                break
            if not re.fullmatch(r'\W*(?:it is )?so ordered\W*', S[j][0], re.I):
                R['j'] = [row(x) for x in range(j, i + 1)]
            break
    info = []
    for i, (s, pi, pgn) in enumerate(S):
        ok = usable(s) and not (len(CITE.findall(s)) > 2)
        info.append((ok, stems(s) if ok else set(), i / n))
    ques = []
    for i, (s, pi, pgn) in enumerate(S):
        ok, st, pos = info[i]
        if not ok or i in used or not QUEST.search(s) or BADQ.search(s) or not re.search(r'\bwhether\b|\?$|\b(?:constitutionality|validity) of\b', s):
            continue
        v = 1.0 + (1.2 if re.search(r'\bwhether\b', s, re.I) else 0) + (.5 if s.endswith('?') else 0) + (1.0 if re.search(r'(?:question|issue)s?\b.{0,60}\b(?:is|are|presented|before us|for (?:our )?decision)|certiorari|for decision|presented', s, re.I) else 0)
        v += 1.5 * overlap(st, off) + (.8 if pos < .35 else 0) - (.8 if VAGUE.match(s) else 0) - (2 if NEG.search(s) else 0) - (.7 if ARGUE.search(s) else 0) - (1.5 if OTHER.search(s) else 0) - (.5 if CITE.search(s) else 0) - (.6 if len(s.split()) > 65 else 0)
        ques.append((v, i))
    if ques and max(ques)[0] >= 3.2:
        R['q'] = [row(max(ques, key=lambda x: (x[0], -x[1]))[1])]
    hold = []
    qst = stems(R['q'][0][0]) if 'q' in R else set()
    for i, (s, pi, pgn) in enumerate(S):
        ok, st, pos = info[i]
        if not ok or i in used or s.rstrip('”"’)').endswith('?'):
            continue
        if NOTOWN.search(s):
            continue
        k = 2.4 if HOLD1.search(s) or re.search(r'\b(?:concluding|holding|because|since)\b.{10,250}\bwe (?:now |therefore |accordingly )?(?:affirm|reverse)\b', s, re.I) else 1.5 if HOLD2.search(s) else .7 if HOLD3.search(s) else 0
        if not k:
            continue
        if HOLD3.search(s) and k > 1:
            k += .4
        v = k + 2.6 * overlap(st, foff) + 1.4 * overlap(st, off) + 1.2 * overlap(st, qst)
        v += (.6 if pos > .7 else 0) + (.4 if pos > .9 else 0)
        v -= (1.6 if NEG.search(s) else 0) + (1.8 if ARGUE.search(s) else 0) + (1.8 if OTHER.search(s) and not re.search(r'\bwe (?:now |therefore |today )?hold\b', s, re.I) else 0)
        v -= (1.3 if re.search(BELOW.pattern + r'.{0,60}\b(?:held|hold|holds|conclude[ds]?|ruled|found|said|thought)', s, re.I) else 0)
        v -= (.9 if VAGUE.match(s) else 0) + (.5 if CITE.search(s) else 0) + (.5 if len(s.split()) > 70 else 0) + (.8 if len(st) < 7 else 0) - (1 if re.search(r'\b(?:this|it|that) (?:is|was|cannot|does)\b', s[:60], re.I) else 0)
        hold.append((v, i))
    hold.sort(reverse=True)
    hold = [x for x in hold if HOLD1.search(S[x[1]][0]) and not VAGUE.match(S[x[1]][0])]
    if hold and hold[0][0] >= 3.2 and not held:
        pick = [hold[0][1]]
        for v, i in hold[1:4]:
            if v >= 3.4 and v >= hold[0][0] - .7 and overlap(info[i][1], info[pick[0]][1]) < .5:
                pick.append(i); break
        R['h'] = [row(i) for i in sorted(pick)]
    # separate opinions
    sep = []
    for oi, o in enumerate(ops[1:], 1):
        T, pg2 = [], None
        for pi, p in enumerate(o['p']):
            for a, b in sentences(p[0]):
                T.append((clean(p[0][a:b]), pi, page_at(p, a, pg2)))
            if p[1]:
                pg2 = p[1][-1][1]
        c = []
        for i, (s, pi, pgn) in enumerate(T):
            if not usable(s, 4, 90) or JUDGE_ONLY.match(s) or not OWNSEP.search(s):
                continue
            v = (1.5 if re.search(r'\bI (?:would (?:hold|reverse|affirm|vacate|dismiss|remand)|dissent (?:because|from)|concur (?:because|in)|therefore|cannot (?:agree|join|concur)|agree)\b|in my (?:view|opinion|judgment)', s, re.I) else .7)
            v += (.5 if re.search(r'\bbecause|\bthat\b', s) else 0) + (.6 if i < 6 or i > len(T) - 5 else 0) + 1.5 * overlap(stems(s), off) + .8 * overlap(stems(s), qst) - (.6 if CITE.search(s) else 0) - (.7 if VAGUE.match(s) else 0) - (.8 if OTHER.search(s) else 0) - (.6 if len(stems(s)) < 6 else 0)
            c.append((v, i))
        c.sort(reverse=True)
        pick = sorted(i for v, i in c[:2] if v >= 1.6)
        sep.append([o['a'], o['k'], [[T[i][0], oi, T[i][1], T[i][2]] for i in pick]])
    if sep:
        R['s'] = sep
    if not any(x in R for x in 'qh') and not any(o[2] for o in sep):
        return cid, None
    R['a'] = ops[0]['a']
    return cid, R


def garbled_short(s):
    return not s[0].isalnum() or bool(re.search(r"[a-z]['’][a-z]{4,}", s)) or bool(re.search(r'[\^~<>|\\®©■□•{}_=]', s)) or any(_V.get(w, 0) < 12 for w in re.findall(r"(?<![A-Za-z'’.-])[a-z]{2,}(?![A-Za-z'’-])", s))


def count(path):
    d = load_op(path)[1]
    return set(re.findall(r"(?<![A-Za-z'’.-])[a-z]{2,}(?![A-Za-z'’-])", ' '.join(p[0] for o in d.get('ops') or [] for p in o['p'])))


def init(v):
    global _V
    _V = v


def run(a):
    """{case id: brief} for the cases the arguments name (all when none), and the summaries used for matching."""
    files = {os.path.basename(p): p for p in glob.glob('data/raw/op_r2/*.js')}
    files.update({os.path.basename(p): p for p in glob.glob('docs/data/op/*.js')})
    if os.path.exists(VOCAB) and '--sample' in a:
        V = json.load(open(VOCAB))
    else:                                    # in how many opinions each lower-case word occurs
        V = collections.Counter()
        with Pool() as pool:
            for s in pool.imap_unordered(count, files.values(), 64):
                V.update(s)
        json.dump(V, open(VOCAB, 'w'))
    cs = {}
    for f in glob.glob('docs/data/casesum/*.js'):
        cs.update(load_js(f))

    def job(p):
        k = load_id(p)
        e = [x for x in cs.get(k, []) if 'AI' not in x[1]]
        h = ' '.join(x[2] for x in e if x[0] in ('Holding', 'Ruling')) or (e[0][2][-700:] if e else '')
        held = any(x[0] in ('Holding', 'Ruling', 'Summary') or re.search(r'\bHeld\b', x[2]) for x in e)
        return p, ' '.join(x[2] for x in e), h, held
    todo = sorted(files.values())
    if '--ids' in a:
        want = {x.replace('/', '_') + '.js' for x in a[a.index('--ids') + 1].split(',')}
        todo = [p for p in todo if os.path.basename(p) in want]
    elif '--sample' in a:
        random.seed(int(a[a.index('--seed') + 1]) if '--seed' in a else 0)
        todo = random.sample(todo, int(a[a.index('--sample') + 1]))
    with Pool(initializer=init, initargs=(V,)) as pool:
        res = [r for r in pool.imap(build, map(job, todo), 32)]
    ok = {k: r for k, r in res if r}
    print(len(res), 'cases read;', len(ok), 'written;', dict(collections.Counter(x for r in ok.values() for x in r)), flush=True)
    return ok, cs


def name_authors(recs, S):
    """The opinions' authors as plain names: 'Mr. Justice JuJlice' in a scan becomes the justice sitting that day."""
    import build_opinion_authors as B
    bench = B.seats()
    for k, r in recs.items():
        c = S.get(k) or {}
        day = c.get('dec') or f"{c.get('y') or 0}-06-30"
        for o in r.get('s', []):
            o[0] = B.who(o[0], day, bench)[0] or o[0]
        r['a'] = B.who(r.get('a') or '', day, bench)[0] or r.get('a') or ''


def write(recs):
    from build_case_shards import bucket       # the same 256 groups as the case pages' other small files
    out = collections.defaultdict(dict)
    for k in sorted(recs):
        out[bucket(k)][k] = recs[k]
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(f'{OUT}/*.js'):
        os.remove(f)
    for n, r in out.items():
        with open(f'{OUT}/{n}.js', 'w', encoding='utf-8', newline='\n') as f:
            f.write('window.CASE_PASSAGES=Object.assign(window.CASE_PASSAGES||{},' + json.dumps(r, ensure_ascii=False, separators=(',', ':')) + ');')
    print(len(recs), 'cases ->', OUT)


def main():
    a = sys.argv[1:]
    if '--names' in a:                       # only the names, in the files already built
        S = {c['id']: c for c in load_js('docs/data/scotus.js')['cases']}
        recs = {}
        for f in glob.glob(f'{OUT}/*.js'):
            t = open(f, encoding='utf-8').read()
            recs.update(json.loads(t[t.index('},') + 2:t.rindex(')')]))
        name_authors(recs, S)
        write(recs)
        return
    ok, _ = run(a)
    if '--sample' not in a and '--ids' not in a:
        S = {c['id']: c for c in load_js('docs/data/scotus.js')['cases']}
        name_authors(ok, S)
        write({k: r for k, r in ok.items() if k in S})
    if '--sample' in a or '--ids' in a:
        for k, r in ok.items():
            print('\n##', k)
            for x in 'qhj':
                for y in r.get(x, []):
                    print(f'  {x} [{y[3]}] {y[0]}')
            for o in r.get('s', []):
                print('  s', o[1], o[0], '|', ' // '.join(y[0] for y in o[2]))


def load_id(p):
    with open(p, encoding='utf-8') as f:
        return re.search(r'window\.OPINIONS\["([^"]+)"\]', f.read(300)).group(1)


if __name__ == '__main__':
    main()
