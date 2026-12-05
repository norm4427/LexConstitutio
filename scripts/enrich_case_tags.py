"""Phase 5 for cases: local model (qwen3:8b, num_ctx 8192, think false, JSON schema, 3600 s timeout) picks 1-5 subject tags
for a Supreme Court case from the FIXED doctrine vocabulary below, each with a supporting word/phrase quoted from the input.

Input (all sourced text the site already shows, ~3,500 characters max): the case's syllabus / reporter's headnotes /
summary (docs/data/headnotes, summaries, syllabi), the Court's "holding" and question presented (scotus.js h, q) and the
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
        h = keyed(f'docs/data/syllabi/{dec}.js').get(c['id'])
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


def publish():
    st = json.load(open(P, encoding='utf-8')) if os.path.exists(P) else {}
    out = {k: v['tags'] for k, v in st.items() if v and len(v.get('tags', [])) >= 2}
    open('docs/data/case-tags.js', 'w', encoding='utf-8').write('window.CASE_TAGS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    print(len(out), 'cases published of', len(st), 'tagged')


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
