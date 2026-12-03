"""NOT IN USE: calibration failed (Dec 3). On 14 hand-checked briefs qwen3:8b flagged 3 correct briefs (Agnello,
Gilman v. Philadelphia, Northern Pacific v. North Dakota) and missed the inverted Tennessee v. Davis, so --apply is not run.
Kept for a stronger local model or a Claude reviewer. Hand-review labels: data/raw/aibriefs/holding_calib.log.

Second check on local-model AI briefs: does the brief's holding match the official summary of the case?

brief_disposition.py only catches affirmed-vs-reversed contradictions. A review of 20 live qwen3:8b briefs (Dec 3) found
2 inverted holdings it missed (Tennessee v. Davis said the removal statute was unconstitutional; Bronson v. Kinzie said the
Illinois laws did not impair contracts) and one wrong constitutional basis ("Tenth Amendment" for Art. I, sec. 10).

This asks the local model (Ollama qwen3:8b, same settings as every local job) to compare each brief's question, holding
and disposition with the case's sourced summary on the site (U.S. Reports syllabus or headnotes, Oyez, supremecourt.gov:
docs/data/casesum). A brief is held when the model says the outcome disagrees or the constitutional provision / statute
is a different one. Briefs with no summary are left unchecked. Results are cached by brief text, so reruns only check
new or changed briefs.

Usage (repo root):
  python scripts/brief_holding_check.py [--ids id1,id2] [--limit N]   check and report; writes data/raw/aibriefs/holding_audit.json
  python scripts/brief_holding_check.py --apply                          also marks disagreeing briefs `hold` in the site store and
                                                                         clears earlier holding holds that now pass; then
                                                                         python scripts/build_ai_briefs.py --publish
Only briefs written by the local model are checked (Claude-written briefs had no outcome errors in the Dec 2 audit).
"""
import glob, hashlib, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = 'data/raw/aibriefs/briefs.json'
AUDIT = 'data/raw/aibriefs/holding_audit.json'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
MODEL = 'qwen3:8b'
PREF = ['Syllabus', 'Headnotes', 'Holding', 'Oyez']      # summary kinds, best first

SCHEMA = {'type': 'object', 'properties': {
    'outcome': {'type': 'string', 'enum': ['same', 'opposite', 'unclear']},
    'provision': {'type': 'string', 'enum': ['same', 'different', 'unclear']},
    'official_quote': {'type': 'string'},
    'why': {'type': 'string'}}, 'required': ['outcome', 'provision', 'official_quote', 'why']}

SYSTEM = ('You check AI-written summaries of U.S. Supreme Court cases against the official summary. Be strict but fair: '
          'wording may differ; what matters is whether the Court\'s answer is the same (statute upheld or struck down, '
          'right violated or not, jurisdiction found or not, which party won) and whether the same constitutional '
          'provision or statute is named. If the official summary does not say enough to tell, answer "unclear". '
          "In official_quote copy, word for word, the sentence of the official summary that states the Court's answer "
          '(empty if none does). Answer "opposite" or "different" only when that sentence plainly contradicts the brief.')


def casesum():
    cs = {}
    for f in glob.glob(os.path.join(ROOT, 'docs/data/casesum/*.js')):
        s = open(f, encoding='utf-8').read()
        cs.update(json.loads(s[s.index('{', s.index('assign')):s.rindex('}') + 1]))
    return cs


def official(entries):
    """The best sourced summary text, about 3,500 characters at most."""
    def rank(e):
        return next((i for i, p in enumerate(PREF) if p.lower() in (e[0] + ' ' + e[1]).lower()), len(PREF))
    out = ''
    for e in sorted(entries, key=rank):
        if len(out) > 2500:
            break
        out += f'[{e[0]}, {e[1]}] {e[2]}\n'
    return out[:3500]


def chat(user):
    body = json.dumps({'model': MODEL, 'stream': False, 'think': False, 'format': SCHEMA,
                       'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content'])


def norm(t):
    return re.sub(r'[^a-z0-9]+', ' ', (t or '').lower()).strip()


def flagged_r(r, off):
    """A contradiction counts only when the model quotes, verbatim, the official sentence it relies on (a Dec 3
    calibration run without this flagged 3 of 10 correct briefs on summaries that said nothing about the outcome)."""
    q = norm(r.get('official_quote'))
    return (r['outcome'] == 'opposite' or r['provision'] == 'different') and len(q) >= 40 and q in norm(off)


def brief_text(b):
    return '\n'.join(f'{k.upper()}: {b.get(k, "")}' for k in ('question', 'holding', 'disposition'))


def main():
    os.chdir(ROOT)
    a = sys.argv
    apply = '--apply' in a
    ids = a[a.index('--ids') + 1].split(',') if '--ids' in a else None
    limit = int(a[a.index('--limit') + 1]) if '--limit' in a else None
    st = json.load(open(STORE, encoding='utf-8'))
    audit = json.load(open(AUDIT, encoding='utf-8')) if os.path.exists(AUDIT) else {}
    cs = casesum()
    todo = [k for k, b in st.items() if 'qwen' in str(b.get('model')) and not b.get('skip')
            and not str(b.get('hold', '')).startswith('disposition') and k in cs]
    if ids:
        todo = [k for k in todo if k in ids]
    n = 0
    for k in todo:
        h = hashlib.sha1(brief_text(st[k]).encode()).hexdigest()[:12]
        if audit.get(k, {}).get('h') == h:
            continue
        if limit is not None and n >= limit:
            break
        user = f'OFFICIAL SUMMARY:\n{official(cs[k])}\n\nAI BRIEF:\n{brief_text(st[k])}\n\n' \
               'Is the AI brief\'s outcome the same as or the opposite of the official summary, and does it name the ' \
               'same constitutional provision or statute? Explain in one sentence.'
        try:
            r = chat(user)
        except Exception as e:                      # retried on the next run, never recorded
            print('  error', k, e, flush=True); continue
        r['h'] = h
        r['flag'] = flagged_r(r, official(cs[k]))
        audit[k] = r; n += 1
        flag = flagged_r(r, official(cs[k]))
        print(('FLAG ' if flag else 'ok   ') + k, r['outcome'], r['provision'], '-', r['why'][:160], flush=True)
        if n % 10 == 0:
            json.dump(audit, open(AUDIT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(audit, open(AUDIT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    flagged = {k for k, r in audit.items() if k in st and r.get('flag')}
    print('checked now', n, '| audited', len(audit), '| flagged', len(flagged))
    if apply:
        held = cleared = 0
        for k, b in st.items():
            hold = str(b.get('hold', ''))
            if k in flagged and not hold:
                b['hold'] = 'holding check: ' + audit[k]['why'][:200]; held += 1
            elif k not in flagged and hold.startswith('holding check') and k in audit:
                del b['hold']; cleared += 1
        json.dump(st, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('held', held, 'cleared', cleared, '-> run build_ai_briefs.py --publish')


if __name__ == '__main__':
    main()
