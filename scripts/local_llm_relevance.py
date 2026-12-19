"""Constitutional-law relevance check for the additional journals' articles (PLANS/more-journals.md).

build.ps1 keeps an article from data/raw/new_articles.js when its title, its repository subjects or two keywords in its
abstract look constitutional. `strong(a)` below marks the clear cases: a specialist journal, a repository subject such as
"Constitutional Law", or a constitutional term in the title (a bare "Supreme Court", which also names state courts, does
not count). Everything else is asked of the local model (qwen3:8b): is constitutional law a central subject? The answer must
quote a phrase of at least three words that appears verbatim in the title or abstract; an answer whose quote is not found is
stored as "unsure". merge_new.py adds only strong articles and those answered "yes".

Review store: data/raw/lrc/relevance.json {id: {"v": "yes"|"no"|"unsure", "q": quote, "why": reason}}. Resumable.
data/raw/lrc/PAUSED stops the job at the next article. Requests use num_ctx 8192, think false, a JSON schema and a 3600 s
timeout; a timeout or connection error is retried, never stored.
    python scripts/local_llm_relevance.py            # run
    python scripts/local_llm_relevance.py --stats    # counts
    python scripts/local_llm_relevance.py --sample N # N random answers for hand checking
"""
import json, os, random, re, sys, time, urllib.request

SRC = 'data/raw/new_articles.js'
OUT = 'data/raw/lrc'
STORE = f'{OUT}/relevance.json'
PAUSE = f'{OUT}/PAUSED'
MODEL = 'qwen3:8b'
SPECIALIST = {'djclpp', 'scr', 'pajcl', 'falr'}
CONLAW = re.compile(r'constitution|first amendment|second amendment|fourth amendment|fifth amendment|sixth amendment|eighth amendment|'
                    r'ninth amendment|tenth amendment|eleventh amendment|thirteenth amendment|fourteenth amendment|fifteenth amendment|'
                    r'bill of rights|equal protection|due process|establishment clause|free exercise|commerce clause|spending clause|'
                    r'separation of powers|judicial review|article iii|article ii\b|federalism|free speech|freedom of speech|takings clause|'
                    r'originalis|nondelegation|appointments clause|war powers|habeas|qualified immunity|section 1983|state action|gerrymander|'
                    r'voting rights|unitary executive|anticommandeering|sovereign immunity|justiciab|political question', re.I)
SUBJ = re.compile(r'Constitutional Law|First Amendment|Fourteenth Amendment|Supreme Court of the United States|Civil Rights and Discrimination|Election Law')
SCHEMA = {'type': 'object', 'properties': {'verdict': {'type': 'string', 'enum': ['yes', 'no', 'unsure']},
                                           'quote': {'type': 'string'}, 'reason': {'type': 'string'}},
          'required': ['verdict', 'quote', 'reason']}
PROMPT = """You sort law review articles for a constitutional law index.

Answer "yes" only if United States constitutional law is a central subject of the article: constitutional rights, the
structure of government under a constitution (federal or state), constitutional interpretation, theory or history, or how
courts decide constitutional questions. Answer "no" if the article is mainly about another field (tax, contracts, corporate,
patent, family, criminal procedure under statutes, administrative practice, etc.) and the Constitution comes up only in
passing. Answer "unsure" if the title and abstract do not say enough.

Give "quote": a phrase of 3 to 12 words copied exactly from the title or abstract that best supports your answer, and
"reason": one short sentence.

Title: {t}
Abstract: {ab}"""


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[‘’“”"\']', '', (s or '').lower())).strip()


def load_new():
    s = open(SRC, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['articles']


def strong(a):
    if a['j'] in SPECIALIST or SUBJ.search(' | '.join(a.get('kw') or [])):
        return True
    return bool(CONLAW.search(a['t'] or ''))


def load_store():
    return json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}


def save(st):
    tmp = STORE + '.tmp'
    json.dump(st, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
    os.replace(tmp, STORE)


def ask(t, ab):
    body = json.dumps({'model': MODEL, 'stream': False, 'think': False, 'format': SCHEMA,
                       'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'user', 'content': PROMPT.format(t=t, ab=ab[:5000] or '(none)')}]}).encode()
    req = urllib.request.Request('http://127.0.0.1:11434/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


def run():
    arts = [a for a in load_new() if not strong(a)]
    st = load_store()
    todo = [a for a in arts if a['id'] not in st]
    print(f'{len(arts)} articles need a check; {len(todo)} to do', flush=True)
    done = 0
    for a in todo:
        if os.path.exists(PAUSE):
            print('paused by flag', flush=True); return
        for attempt in range(6):
            try:
                r = ask(a['t'], a.get('ab') or ''); break
            except Exception as e:  # timeouts and connection errors are retried, never stored
                print('retry', a['id'], e, flush=True); time.sleep(30 * (attempt + 1))
        else:
            print('giving up for this run', a['id'], flush=True); return
        v, q = r.get('verdict'), (r.get('quote') or '').strip()
        hay = norm(a['t'] + ' ' + (a.get('ab') or ''))
        if v == 'yes' and (len(q.split()) < 3 or norm(q) not in hay):
            v = 'unsure'
        st[a['id']] = {'v': v, 'q': q, 'why': (r.get('reason') or '')[:300]}
        save(st); done += 1
        if done % 50 == 0:
            print(f'{done}/{len(todo)} checked', flush=True)
    print(f'finished {done} articles', flush=True)


def main():
    if '--stats' in sys.argv:
        arts = load_new(); st = load_store()
        from collections import Counter
        print(f'{sum(map(strong, arts))} strong of {len(arts)}; checked', Counter(x['v'] for x in st.values()))
    elif '--sample' in sys.argv:
        n = int(sys.argv[sys.argv.index('--sample') + 1]); st = load_store()
        by = {a['id']: a for a in load_new()}
        for k in random.sample(sorted(st), min(n, len(st))):
            print(st[k]['v'], '|', by[k]['t'], '|', st[k]['q'], '|', st[k]['why'])
    else:
        run()


if __name__ == '__main__':
    main()
