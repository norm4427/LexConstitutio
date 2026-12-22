"""Phase 5 for cases: local model (qwen3:8b, num_ctx 8192, think false, JSON schema, 3600 s timeout) picks 1-5 subject tags
for a Supreme Court case from the FIXED doctrine vocabulary below, each with a supporting word/phrase quoted from the input.

Input (all sourced text the site already shows, ~3,500 characters max): the case's syllabus / reporter's headnotes /
summary (docs/data/headnotes and summaries, data/syllabi), the Court's "holding" and question presented (scotus.js h, q) and the
Oyez-style description (ds). No AI summary is written: this only classifies text that already has a named source.
Mechanical checks before a tag is kept: the tag must be in VOCAB, and its support phrase (>= 4 characters) must occur
verbatim (case/whitespace-insensitive) in the input text and must itself match a keyword pattern for that tag (TRIG). A case with fewer than 300 characters of input is skipped,
and a case with no surviving tag is recorded as null.

Output (review store, NOT live): data/raw/enrich/case_tags.json {case_id: {"tags": [[tag, phrase], ...]} | null}.
Most-cited cases first (case_impact.js later Supreme Court citations). Resumable. data/raw/enrich/CASE_TAGS_PAUSED stops
the job at the next case and keeps it from starting.
  python scripts/enrich_case_tags.py [--limit N] [--show]
  python scripts/enrich_case_tags.py --publish     writes docs/data/case-tags.js (only cases with 2+ verified tags) for the site;
                                                   rerun after the job adds cases, then sh scripts/stamp.sh

SAMPLE: about 90% of tags right on 25 hand-checked cases, recall about 75% of cases (see SAMPLE_NOTES at the bottom of this file).
"""
import json, os, re, sys, time, urllib.request

OUT = 'data/raw/enrich'; os.makedirs(OUT, exist_ok=True)
P = f'{OUT}/case_tags.json'; PAUSED = f'{OUT}/CASE_TAGS_PAUSED'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')

VOCAB = ['commerce clause', 'taxing and spending', 'necessary and proper clause', 'war powers', 'impeachment', 'elections and voting',
         'apportionment and redistricting', 'contract clause', 'preemption and supremacy clause', 'federalism and state sovereignty',
         'tenth amendment and anticommandeering', 'eleventh amendment and sovereign immunity', 'separation of powers', 'nondelegation',
         'appointments and removal power', 'executive power', 'presidential immunity and privilege', 'treaties and foreign affairs',
         'immigration and citizenship', 'judicial review', 'standing', 'justiciability and political questions',
         'jurisdiction and federal courts', 'habeas corpus', 'administrative law', 'statutory interpretation',
         'free speech', 'free press', 'freedom of assembly and association', 'establishment clause', 'free exercise of religion',
         'second amendment', 'fourth amendment search and seizure', 'exclusionary rule', 'self-incrimination and miranda',
         'right to counsel', 'confrontation clause', 'jury trial', 'double jeopardy', 'cruel and unusual punishment', 'death penalty',
         'criminal procedure', 'plea bargaining and sentencing', 'substantive due process', 'procedural due process',
         'incorporation of the bill of rights', 'equal protection', 'race discrimination', 'sex discrimination', 'affirmative action',
         'school desegregation', 'privacy and reproductive rights', 'marriage and family', 'takings clause', 'property rights',
         'economic regulation', 'antitrust', 'labor and unions', 'taxation', 'bankruptcy', 'intellectual property',
         'civil rights statutes', 'qualified immunity and section 1983', 'class actions and civil procedure', 'obscenity',
         'campaign finance', 'public schools', 'slavery', 'native american law', 'territories', 'admiralty and maritime', 'military and national security']

# A tag is kept only if its support phrase also matches this pattern (the model over-tags: a first sample without it gave
# "fourth amendment" for due-process cases and "separation of powers" for school cases).
TRIG = {'commerce clause': r'commerce', 'taxing and spending': r'tax|spending|appropriat', 'necessary and proper clause': r'necessary and proper',
        'war powers': r'\bwar\b|war power', 'impeachment': r'impeach', 'elections and voting': r'elect|vot|ballot|franchise',
        'apportionment and redistricting': r'apportion|redistrict|gerrymander|district(ing)?\b|one person', 'contract clause': r'contract',
        'preemption and supremacy clause': r'preempt|supremacy|supersede', 'federalism and state sovereignty': r'federalis|sovereign|state power|powers of the states?',
        'tenth amendment and anticommandeering': r'tenth amendment|commandeer', 'eleventh amendment and sovereign immunity': r'eleventh amendment|sovereign immunity|immun',
        'separation of powers': r'separation of powers|executive|legislative power|delegat|congress|president',
        'nondelegation': r'delegat', 'appointments and removal power': r'appoint|remov', 'executive power': r'executive|president',
        'presidential immunity and privilege': r'immun|privilege', 'treaties and foreign affairs': r'treat(y|ies)|foreign|international',
        'immigration and citizenship': r'immigra|citizen|alien|naturaliz|deport|expatriat', 'judicial review': r'judicial review|unconstitutional|constitutionality',
        'standing': r'standing|injury|redress', 'justiciability and political questions': r'political question|justiciab|moot|ripe|advisory',
        'jurisdiction and federal courts': r'jurisdiction|diversity|federal court|removal', 'habeas corpus': r'habeas',
        'administrative law': r'agency|administrative|chevron|rulemaking', 'statutory interpretation': r'statut|construe|interpret|text of',
        'free speech': r'speech|expression|first amendment', 'free press': r'press|publication|libel|prior restraint', 'freedom of assembly and association': r'assembl|associat|petition',
        'establishment clause': r'establishment|religio|church', 'free exercise of religion': r'free exercise|religio|worship|conscience',
        'second amendment': r'second amendment|arms|firearm|militia', 'fourth amendment search and seizure': r'fourth amendment|search|seizure|warrant|probable cause',
        'exclusionary rule': r'exclusionary|suppress|illegally obtained', 'self-incrimination and miranda': r'incriminat|miranda|confession|interrogat|fifth amendment',
        'right to counsel': r'counsel|attorney|lawyer', 'confrontation clause': r'confront|cross-examin|witness', 'jury trial': r'jury|juror',
        'double jeopardy': r'jeopardy', 'cruel and unusual punishment': r'cruel|unusual|eighth amendment|punishment', 'death penalty': r'death|capital|execution',
        'criminal procedure': r'criminal|defendant|prosecut|conviction|indict|arrest|trial', 'plea bargaining and sentencing': r'plea|sentenc|guilty',
        'substantive due process': r'due process|liberty|fundamental right', 'procedural due process': r'due process|hearing|notice',
        'incorporation of the bill of rights': r'incorporat|fourteenth amendment|bill of rights', 'equal protection': r'equal protection|discriminat|classification',
        'race discrimination': r'rac(e|ial)|negro|black|segregat|color', 'sex discrimination': r'\bsex\b|gender|women|woman|female|male',
        'affirmative action': r'affirmative|racial preference|admission', 'school desegregation': r'segregat|desegreg|school',
        'privacy and reproductive rights': r'privacy|abortion|contracepti|reproduct|birth control', 'marriage and family': r'marri|family|parent|child|custody',
        'takings clause': r'taking|just compensation|eminent domain|public use|condemn', 'property rights': r'property|land|title|zoning',
        'economic regulation': r'regulat|rate|price|wage|economic', 'antitrust': r'antitrust|monopol|sherman|restraint of trade|competition',
        'labor and unions': r'labor|union|employ|collective bargaining|strike', 'taxation': r'tax|duties|duty|excise|assessment',
        'bankruptcy': r'bankrupt|insolven', 'intellectual property': r'patent|copyright|trademark', 'civil rights statutes': r'civil rights|title vii|title ix|voting rights act|1983',
        'qualified immunity and section 1983': r'qualified immunity|1983', 'class actions and civil procedure': r'class action|civil procedure|pleading|discovery|summary judgment',
        'obscenity': r'obscen|indecen|pornograph', 'campaign finance': r'campaign|contribution|expenditure', 'public schools': r'school|student|teacher|education',
        'slavery': r'slave|slavery|fugitive', 'native american law': r'indian|tribe|tribal', 'territories': r'territor|puerto rico|philippine|insular',
        'admiralty and maritime': r'admiralty|maritime|seaman|vessel|ship', 'military and national security': r'military|national security|army|navy|armed forces|court.martial'}
assert set(TRIG) == set(VOCAB), set(VOCAB) ^ set(TRIG)
SCHEMA = {'type': 'object', 'properties': {'tags': {'type': 'array', 'items': {'type': 'object', 'properties': {
    'tag': {'type': 'string', 'enum': VOCAB}, 'phrase': {'type': 'string'}}, 'required': ['tag', 'phrase']}}}, 'required': ['tags']}
SYSTEM = ("You tag U.S. Supreme Court cases by subject. From the text given (a syllabus, headnotes or summary), choose 1-5 tags that "
          "the case is clearly about, only from the allowed list. For each tag give 'phrase': a short word or phrase (1-6 words) copied "
          "EXACTLY from the text that shows the case concerns that tag. Do not tag anything the text does not support. If the text is "
          "garbled or too thin, return an empty tags list.")
NORM = lambda s: re.sub(r'\s+', ' ', s.lower().replace('’', "'")).strip()


def load_js(p):
    s = open(p, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


_cache = {}
def keyed(p):
    """{case id: record} from a window.X=...Object.assign(window.X,{...}) decade/year file."""
    if p not in _cache:
        if not os.path.exists(p): _cache[p] = {}
        else:
            s = open(p, encoding='utf-8').read(); i = s.index('Object.assign(')
            j = s.index(',{', i) + 1
            _cache[p] = json.loads(s[j:s.rindex('})') + 1])
    return _cache[p]


def case_text(c):
    y = str(c.get('y') or ''); dec = str(int(y) // 10 * 10) if y.isdigit() else ''
    parts = []
    for p in (f'docs/data/headnotes/{y}.js', f'docs/data/summaries/{y}.js'):
        h = keyed(p).get(c['id'])
        if h and h.get('h'): parts.append(h['h']); break
    else:
        h = keyed(f'data/syllabi/{dec}.js').get(c['id'])
        if h and h.get('h'): parts.append(h['h'])
    for k in ('q', 'h', 'ds'):
        if c.get(k): parts.append(c[k])
    text = re.sub(r'[ \t]+', ' ', '\n'.join(parts)).strip()
    return text[:3500]


def ask(text):
    body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False, 'format': SCHEMA, 'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM + '\nAllowed tags: ' + '; '.join(VOCAB)},
                                    {'role': 'user', 'content': text}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r: return json.loads(json.load(r)['message']['content'])


def check(res, text):
    nt = NORM(text); out = []
    for t in res.get('tags', []):
        tag, ph = t.get('tag'), NORM(t.get('phrase') or '')
        if tag in VOCAB and len(ph) >= 4 and ph in nt and re.search(TRIG[tag], ph) and tag not in [x[0] for x in out]: out.append([tag, ph])
    return {'tags': out[:5]} if out else None


# Third check, at publishing (Dec 22, 2026). A hand check of the live tags found the keyword too loose for constitutional doctrines:
# "breach of contract" gave "contract clause", "district court" gave "apportionment", "removing a case" gave "removal power". For
# these tags the case's sourced text must use the language of the doctrine itself, not just the keyword.
STRICT = {
    'contract clause': r"impair\w*.{0,60}(?:contract|obligation)|(?:obligation|contract).{0,60}impair|contracts? clause|obligations? of (?:a |the |such |any )?contracts?|article (?:i|1),? (?:§|section) ?10",
    'confrontation clause': r'confrontation (?:clause|right|guarantee)|right (?:of|to) confront|(?:confront|confronted with)\b.{0,40}(?:witness|accuser)|sixth amendment.{0,120}(?:confront|cross-examin)',
    'commerce clause': r'commerce clause|(?:interstate|foreign|regulat\w+(?: of)?) (?:and foreign |or foreign |and interstate )?commerce|commerce (?:among|between|with)|commerce power',
    'taxing and spending': r'(?:power|authority|right) (?:of congress |of the united states )?(?:to|of) (?:lay |levy |impose )?(?:and collect )?tax|taxing power|spending (?:power|clause)|general welfare|direct tax|uniform throughout|apportion\w*.{0,40}(?:among the (?:several )?states|population)|apportionment|sixteenth amendment|conditions? (?:on|to) (?:the )?(?:receipt|grant)|excise',
    'war powers': r"war powers?|power to (?:declare|wage|make) war|declaration of war|declare war|war[- ]?time|martial law|enemy (?:property|alien|national)|(?:conduct|prosecution|exigencies|emergency) of (?:the )?war|raise (?:and support )?armies",
    'impeachment': r'impeachment (?:of|proceeding|trial|power|clause|by|and)|impeached (?:by|judge|president)|articles of impeachment',
    'apportionment and redistricting': r"redistrict|gerrymander|reapportion|legislative district|congressional district|one[- ]person|(?:legislative|congressional|legislature|senate|house|seats|representat\w*).{0,60}apportion|apportion\w*.{0,60}(?:legislat|congressional|seats|representat|senate|population of the)",
    'preemption and supremacy clause': r'pre-?empt|supremacy clause|supreme law of the land|supersed\w+.{0,60}state|state.{0,80}supersed|conflict\w* with (?:the )?(?:federal|act of congress)|occup\w+ the field',
    'federalism and state sovereignty': r"federalis|sovereignty|sovereign (?:state|power|right|capacity)|powers? of the states?|state sovereign|reserved (?:to|powers)|dual sovereign|police power|state'?s? (?:police )?power",
    'eleventh amendment and sovereign immunity': r'eleventh amendment|sovereign immunity|suits? against (?:a|the) (?:state|united states|sovereign)|immun\w+ from suit|consent(?:ed)? to be sued|sovereign is exempt',
    'separation of powers': r'separation of powers|separate (?:branches|powers)|(?:legislative|executive|judicial) (?:power|function|branch|department)|encroach|co-?ordinate (?:branch|department)|delegat\w+.{0,40}(?:legislative|power)|article iii (?:court|judge)',
    'nondelegation': r'delegat\w+.{0,80}(?:legislative|power|authority|congress)|(?:legislative|power|authority).{0,60}delegat|intelligible principle',
    'appointments and removal power': r"appointments? clause|(?:inferior|principal) officer|officers? of the united states|removal (?:power|from office|of (?:an? |the )?(?:officer|commissioner|official))|power (?:to|of) (?:remov|appoint)\w*|remov\w+ (?:from|him from) office|removable (?:at|only|by)|advice and consent|removed .{0,40}by the president",
    'executive power': r"executive (?:power|order|authority|branch|department|discretion|action)|(?:power|authority|discretion|order|proclamation) of the president|president'?s? (?:power|authority|proclamation|order)|presidential (?:power|authority|proclamation|order)s?|president (?:has|had|may|is|was|cannot|directed|ordered|proclaimed)",
    'presidential immunity and privilege': r"(?:president\w*).{0,60}(?:immun|privilege)|(?:immun|privilege).{0,60}president|executive privilege",
    'treaties and foreign affairs': r'treat(?:y|ies)\b(?! rock)|foreign (?:affairs|relations|policy|sovereign|state|nation|government|power)|international (?:law|agreement|convention)|law of nations|executive agreement',
    'immigration and citizenship': r'immigra|citizenship|naturaliz|deport|expatriat|\baliens?\b|removal proceeding|noncitizen|chinese exclusion|asylum',
    'judicial review': r"judicial review|review(?:able)? (?:by|in) (?:the )?courts?|power of (?:the |this |federal )?courts? to (?:review|declare|determine)|(?:court|courts|judiciary).{0,60}(?:declare|pronounce|hold|adjudge).{0,60}(?:unconstitutional|void|invalid)|standard of review|repugnant to the constitution",
    'standing': r'\bstanding\b(?! (?:in|on|by|at|timber|committee|order|rule|master|near|there|upon|trees|army|alone|water|beside|over|between))|injury in fact|redressab|case or controversy',
    'free speech': r"free(?:dom)? (?:of |of the )?(?:speech|expression)|first amendment|free speech|liberty of (?:speech|expression)|(?:abridg\w+).{0,40}speech|(?:symbolic|commercial|political|protected|hate) speech|picket",
    'free press': r"(?:freedom|liberty) of (?:the |speech and of the |speech or of the |speech and )?press|free press|newspaper|prior restraint|\bpublish\w*|broadcast|the press\b|reporter'?s? privilege|libel",
    'freedom of assembly and association': r'(?:freedom|right|rights|liberty|free) (?:of |to )?(?:peaceabl[ey] (?:to )?)?(?:assembl|associat)|associational|peaceabl[ey] (?:to )?assembl|expressive association|speech(?:,)? (?:and )?assembly',
    'establishment clause': r'establishment clause|establishment of religion|establish\w* (?:a )?religion|excessive entanglement|church and state|anti-?establishment|religion clauses|religious (?:school|instruction|exercise|display|organization)',
    'free exercise of religion': r'free exercise|religious (?:freedom|liberty|belief|practice|exercise|worship|land use|accommodation|objection)|freedom of (?:religion|worship|conscience)|conscientious object|religion clauses|exercise of (?:his |their |one\'s )?religio',
    'second amendment': r'second amendment|(?:keep and )?bear arms|right to (?:keep|possess|carry) .{0,20}(?:arms|firearm|handgun)',
    'exclusionary rule': r'exclusionary rule|(?:suppress\w*|exclu\w+|inadmissib\w+|admiss\w+|admitted).{0,120}(?:illegal|unlawful|unreasonable|search|seiz|fourth amendment|warrant)|(?:illegal|unlawful|unreasonable|search|seiz|fourth amendment|warrant).{0,120}(?:suppress|exclu|inadmissib)|fruits? of (?:the |an )?(?:poisonous|unlawful|illegal)',
    'self-incrimination and miranda': r'self-?incriminat|incriminat|miranda|confession|interrogat|witness against himself|right to remain silent',
    'right to counsel': r"right to (?:the )?(?:effective |appointed |assistance of |have (?:the )?(?:assistance of )?)?counsel|assistance of (?:\w+ )?counsel|sixth amendment|(?:without|denied|appoint\w*|waiv\w*|absence of|benefit of|effective|ineffective|no) (?:\w+ ){0,3}counsel|indigent.{0,60}counsel|gideon",
    'jury trial': r"(?:trial by|right (?:to|of)(?: a)?(?: trial by)?|impartial|petit|grand) jury|jury trial|seventh amendment|juror|jury (?:selection|service|verdict|instruction)|waive\w* (?:a )?jury|submit\w* to (?:the|a) jury|question (?:of fact )?for the jury|exclu\w+ .{0,40}jur",
    'cruel and unusual punishment': r'cruel (?:and|or) unusual|eighth amendment',
    'death penalty': r'death (?:penalty|sentence)|capital (?:punishment|case|sentenc|murder|offense|crime)|sentence[d]? (?:him |them |petitioner )?to death|execution of (?:the )?(?:sentence of death|prisoner|petitioner)|sentence of death|punish\w* .{0,30}(?:by|with) death|electrocut|lethal injection',
    'plea bargaining and sentencing': r'plea (?:bargain|agreement|of guilty|colloquy)|guilty plea|plead(?:s|ed|ing)? guilty|sentencing|pleas? of (?:guilty|nolo)|sentence[ds]? (?:to|imposed|of|was|for)|nolo contendere',
    'substantive due process': r'due process|fundamental right|liberty (?:interest|of contract)|freedom (?:of|to) contract|liberty (?:secured|guaranteed|protected)',
    'procedural due process': r'due process',
    'incorporation of the bill of rights': r"incorporat\w+.{0,80}(?:fourteenth|bill of rights|amendment|against the states|doctrine)|(?:fourteenth amendment|bill of rights).{0,120}(?:incorporat|applicable to the states|applies to the states|against the states|enforceable)|(?:applicable|appl\w+|enforceable|made obligatory) (?:to|against|on|upon) the states (?:through|by|under|via)",
    'race discrimination': r"\brac(?:e|ial|ially)\b|negro|\bcolored\b|african[- ]american|segregat",
    'sex discrimination': r"sex (?:discrimination|stereotyp|classif)|gender|(?:basis|because|account|based on|reason) (?:of |on )?(?:\w+ )?sex\b|(?:women|female|male|men)\b.{0,120}(?:discriminat|equal|exclu|classif|differen)|(?:discriminat|equal|exclu|classif|differen)\w*.{0,120}(?:women|female|males?\b)|sexual harass|title ix",
    'affirmative action': r'affirmative[- ]action|racial (?:preference|quota)|race[- ]conscious|preferential treatment|minority (?:set-aside|business)',
    'school desegregation': r'desegregat|segregat\w*.{0,100}school|school.{0,100}segregat|dual school|unitary (?:school )?system',
    'privacy and reproductive rights': r'right (?:to|of) (?:personal |marital )?privacy|abortion|contracept|reproductive|birth control|privacy (?:interest|right)',
    'marriage and family': r'right to marry|marriage|parental|custody of|divorce|adoption|family (?:relation|law|integrity|life|court)|illegitima|child support|parent and child',
    'takings clause': r'just compensation|eminent domain|condemnation|condemn(?:ed|ing)? .{0,40}(?:land|property|segment|tract)|takings?\b.{0,30}(?:clause|of (?:private )?property|without|of land)|private property.{0,40}(?:taken|taking)|inverse condemnation|regulatory taking|(?:taken|taking|property|land)\b.{0,60}public use',
    'economic regulation': r'(?:rate|price|wage|economic|maximum|minimum|railroad|utility|utilities|commission).{0,40}(?:regulat|fix|order|rate|prescri|schedule)|regulat\w+.{0,60}(?:rate|price|wage|business|industry|charges|trade|utilit|economic)|interstate commerce commission|hours of labor|minimum wage|usury|rate[- ]making|reasonable(?:ness of)? rates|joint rates',
    'antitrust': r'anti-?trust|sherman|clayton act|restraint of trade|monopol|price[- ]fixing|unfair competition',
    'labor and unions': r"labor (?:union|relations|dispute|organization|practice|board|controversy|agreement|act|law)|trade union|unions?\b(?! pacific| of| soldier| forces| army| trust| bank| station| passenger| street| railway| ry| tank| oil| stock| canal)|collective[- ]bargaining|\bstrikes?\b|picket|bargain collectively",
    'intellectual property': r'letters[- ]patent (?:no|for an? (?:new|improve)|granted to .{0,60}(?:invent|improve))|patent(?:ee|able|ability|ed (?:invention|article|process|machine|device|combination))|invention|infring|copyright|trade-?mark|reissue',
    'civil rights statutes': r'civil rights|title (?:vii|ix|vi)\b|voting rights act|§+ ?198[1358]|americans with disabilities|fair housing|age discrimination in employment|42 u\. ?s\. ?c\. ?§+ ?(?:198|2000)',
    'qualified immunity and section 1983': r'(?:qualified|good[- ]faith|official) immunity|§+ ?1983|section 1983|bivens',
    'class actions and civil procedure': r'class[- ](?:action|certif|suit)|rules? of civil procedure|fed\. ?rules? ?civ|summary judgment|representative suit',
    'campaign finance': r'campaign (?:finance|contribution|expend|expense|reform)|election campaign|political (?:contribution|expenditure|committee|action committee)|expenditure limit|(?:contribut|expend)\w+.{0,80}(?:campaign|candidate|election)|(?:campaign|candidate).{0,80}(?:contribut|expend)',
    'public schools': r'public (?:\w+ ){0,3}schools?|school (?:district|board|official|authorit|prayer|children|teacher)|(?:students?|pupils?|teachers?).{0,80}school',
    'slavery': r'\bslaves?\b|slavery|slave[- ]trade|emancipat|manumi|thirteenth amendment|fugitive (?:from (?:labor|service)|slave)|peonage|involuntary servitude',
    'native american law': r"\bindians?\b(?! ?(?:ocean|corn|territory v))(?!apolis)|tribal|\btribes?\b",
    'territories': r"territor(?:y|ies) (?:of|court|government|legislat|acquired|annexed|belonging)|territorial (?:court|government|legislature|supreme court|law|statute)|puerto rico|porto rico|philippine|hawaii|insular|(?:legislature|laws|court|courts|government) of the territory|ceded",
    'admiralty and maritime': r'admiralty|maritime|\blibel(?:ed|ant|lant)?\b.{0,80}(?:vessel|ship|cargo|steam)|collision.{0,60}(?:vessel|ship|steam|schooner|barge|tug)|seam[ae]n|charter-?party|salvage|bottomry|jones act|prize',
    'military and national security': r'court[s]?[- ]martial|military (?:service|tribunal|commission|personnel|court|justice|officer|reservation|base|occupation|authorit|law|installation)|armed (?:forces|services)|national security|selective service|draft(?:ee| board|ed into)|classified information|subversive|espionage|enlist|\barmy\b|\bnavy\b|communist',
}
STRICT = {k: re.compile(v, re.I | re.S) for k, v in STRICT.items()}


def fits(tag, text):
    """True when the case's sourced text uses the language of the tag's doctrine."""
    return tag not in STRICT or bool(STRICT[tag].search(re.sub(r'\s+', ' ', (text or '').replace('’', "'"))))


def publish():
    st = json.load(open(P, encoding='utf-8')) if os.path.exists(P) else {}
    C = {c['id']: c for c in load_js('docs/data/scotus.js')['cases']}
    out, dropped = {}, 0
    for k, v in st.items():
        tags = (v or {}).get('tags', [])
        if len(tags) < 2 or k not in C:          # one lone tag is not published: too often a passing mention
            continue
        text = case_text(C[k])
        keep = [t for t in tags if fits(t[0], text)]
        dropped += len(tags) - len(keep)
        if keep:
            out[k] = keep
    open('docs/data/case-tags.js', 'w', encoding='utf-8', newline='\n').write('window.CASE_TAGS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    print(len(out), 'cases published of', len(st), 'tagged;', dropped, 'tags dropped by STRICT')


def main():
    if '--publish' in sys.argv: return publish()
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 10**9
    done = json.load(open(P, encoding='utf-8')) if os.path.exists(P) else {}
    C = load_js('docs/data/scotus.js')['cases']; I = load_js('docs/data/case_impact.js')['c']
    C.sort(key=lambda c: -(I.get(c['id']) or [0, 0, 0])[2]); n = 0
    for c in C:
        if os.path.exists(PAUSED): print('paused by flag file', flush=True); break
        if c['id'] in done: continue
        text = case_text(c)
        if len(text) < 300: done[c['id']] = None; continue
        try: res = check(ask(text), text)
        except Exception as e: print('model error', e, flush=True); time.sleep(30); continue
        done[c['id']] = res; n += 1
        if '--show' in sys.argv: print(c['id'], c['n'], '->', res, flush=True)
        if n % 10 == 0:
            json.dump(done, open(P, 'w', encoding='utf-8')); print(n, sum(1 for v in done.values() if v), 'kept', flush=True)
        if n >= lim: break
    json.dump(done, open(P, 'w', encoding='utf-8')); print('finished' if n < lim else 'paused', len(done), flush=True)


if __name__ == '__main__':
    main()

SAMPLE_NOTES = """
Sample, Dec 4 2026: the 25 most-cited cases with text (plus 5 more), qwen3:8b, GPU shared with the abstracts job (~7 s a case).
A first run with only the vocabulary and verbatim-phrase checks over-tagged (about half the tags wrong: "fourth amendment" on
due-process cases, "separation of powers" on school cases, "contract clause" on Erie). Adding the per-tag keyword check (TRIG)
fixed that. Hand-checked result (25 cases): 30 tags kept, 27 right or defensible (90%), 3 wrong (Chevron "economic regulation",
Ashwander "treaties and foreign affairs", Cantwell "establishment clause"); a few right-but-marginal. Recall is the weak side:
6 of 25 cases got no tag (McCulloch, Miranda, Mugler, NAACP v. Patterson ...) and obvious tags were missed (Erie federalism,
Brown v. Board school desegregation). Missing tags are harmless; wrong ones are what a reader would notice, so it is queued.
Scope: 27,172 of 29,115 cases have >= 300 characters of sourced text; about 30 local hours alone on the GPU, 55 shared.
"""
