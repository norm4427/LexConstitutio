"""False-positive check for a state code's citing references, judged first by the local model (Ollama), so only the rows
it flags or is unsure about need a hand check.

  python scripts/check_state_cites.py fl --n 30 [--seed 1] [--model qwen3:8b]

Picks N random citing rows (decision, section) for the jurisdiction's titles from data/raw/uscode/cites/<st>*/, takes the
citing sentence stored with the row, and asks the model whether that passage really cites the named state-code section
(the right state, the right section number, not a federal rule, another state's code or a different number). Prints every
verdict; rows judged "no" or "unsure" are listed in full at the end for a hand check. Same request style as
local_llm_cites.py: num_ctx 8192, think off, a JSON format schema, timeout 3600 s. Writes data/raw/statecodes/<st>-cite-check.json.
"""
import glob, json, os, random, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
BATCH = 5
SCHEMA = {'type': 'object', 'properties': {'items': {'type': 'array', 'items': {'type': 'object', 'properties': {
    'i': {'type': 'integer'}, 'verdict': {'type': 'string', 'enum': ['yes', 'no', 'unsure']}, 'reason': {'type': 'string'}},
    'required': ['i', 'verdict', 'reason']}}}, 'required': ['items']}
SYSTEM = """You check citations in court opinions. Each numbered item gives a TARGET (a state statute or constitution provision, with its
official name and section number) and a PASSAGE from an opinion. Decide whether the passage actually cites that exact provision of
that state's code: the right state, and the same section number (a subsection like (3)(b) of the same section is fine). Answer "no"
if the passage cites a different state's law, a federal statute or rule, a different section number, a case citation that only
looks like a section number, or if it is only a page number, date or docket number. Answer "unsure" if the passage is cut off or
ambiguous. Give a very short reason. Return exactly one item per input, in order, with i = the item's number."""

NAMES = {'fl': ('Florida Statutes (Fla. Stat.)', 'Florida Constitution (Fla. Const.)'),
         'nc': ('North Carolina General Statutes (N.C. Gen. Stat.)', 'North Carolina Constitution (N.C. Const.)'),
         'ny': ('New York Consolidated Laws (the named law, e.g. N.Y. Penal Law, N.Y. C.P.L.R., N.Y. Crim. Proc. Law)', 'New York Constitution (N.Y. Const.)'),
         'wi': ('Wisconsin Statutes (Wis. Stat.; the state courts also write "section 943.20, Stats.")', 'Wisconsin Constitution (Wis. Const.)'),
         'nv': ('Nevada Revised Statutes (NRS, Nev. Rev. Stat.)', 'Nevada Constitution (Nev. Const.)'),
         'mn': ('Minnesota Statutes (Minn. Stat.)', 'Minnesota Constitution (Minn. Const.)'),
         'ct': ('Connecticut General Statutes (Conn. Gen. Stat., C.G.S.; the state courts also write "General Statutes § 53a-54a")', 'Connecticut Constitution (Conn. Const.; "article first, § 7")'),
         'pa': ('Pennsylvania Consolidated Statutes (the title number then Pa.C.S., e.g. 18 Pa.C.S. § 2502)', 'Pennsylvania Constitution (Pa. Const.)'),
         'al': ('Code of Alabama 1975 (Ala. Code)', 'Alabama Constitution of 2022 (Ala. Const.)'),
         'ak': ('Alaska Statutes (Alaska Stat., AS)', 'Alaska Constitution (Alaska Const.)'),
         'de': ('Delaware Code (Del. Code Ann. tit. N, 11 Del. C.)', 'Delaware Constitution (Del. Const.)'),
         'hi': ('Hawaii Revised Statutes (Haw. Rev. Stat., HRS)', 'Hawaii Constitution (Haw. Const.)'),
         'id': ('Idaho Code (Idaho Code, I.C.)', 'Idaho Constitution (Idaho Const.)'),
         'in': ('Indiana Code (Ind. Code, IC)', 'Indiana Constitution (Ind. Const.)'),
         'ks': ('Kansas Statutes Annotated (Kan. Stat. Ann., K.S.A.)', 'Kansas Constitution (Kan. Const.)'),
         'la': ('Louisiana Revised Statutes (La. Rev. Stat., La. R.S.)', 'Louisiana Constitution of 1974 (La. Const.)'),
         'md': ('Maryland Code (Md. Code Ann., Crim. Law and the other named articles)', 'Maryland Constitution (Md. Const.)'),
         'ma': ('Massachusetts General Laws (Mass. Gen. Laws ch. N, M.G.L. c. N)', 'Massachusetts Constitution (Mass. Const.)'),
         'mt': ('Montana Code Annotated (Mont. Code Ann., MCA)', 'Montana Constitution (Mont. Const.)'),
         'nh': ('New Hampshire Revised Statutes Annotated (N.H. Rev. Stat. Ann., RSA)', 'New Hampshire Constitution (N.H. Const. pt. I, art. N)'),
         'nj': ('New Jersey Statutes Annotated (N.J. Stat. Ann., N.J.S.A.)', 'New Jersey Constitution (N.J. Const. art. N, § N, para. N)'),
         'nm': ('New Mexico Statutes Annotated 1978 (N.M. Stat. Ann., NMSA)', 'New Mexico Constitution (N.M. Const.)'),
         'nd': ('North Dakota Century Code (N.D. Cent. Code)', 'North Dakota Constitution (N.D. Const.)'),
         'oh': ('Ohio Revised Code (Ohio Rev. Code Ann., R.C.)', 'Ohio Constitution (Ohio Const.)'),
         'ok': ('Oklahoma Statutes (Okla. Stat. tit. N, N O.S.)', 'Oklahoma Constitution (Okla. Const.)'),
         'ri': ('Rhode Island General Laws (R.I. Gen. Laws, G.L. 1956)', 'Rhode Island Constitution (R.I. Const.)'),
         'sc': ('South Carolina Code of Laws (S.C. Code Ann.)', 'South Carolina Constitution (S.C. Const.)'),
         'sd': ('South Dakota Codified Laws (S.D. Codified Laws, SDCL)', 'South Dakota Constitution (S.D. Const.)'),
         'vt': ('Vermont Statutes Annotated (Vt. Stat. Ann. tit. N, N V.S.A.)', 'Vermont Constitution (Vt. Const. ch. I, art. N)'),
         'wv': ('West Virginia Code (W. Va. Code)', 'West Virginia Constitution (W. Va. Const.)'),
         'il': ('Illinois Compiled Statutes (N ILCS N/section, Ill. Comp. Stat.)', 'Illinois Constitution of 1970 (Ill. Const.)')}


def load_js(p):
    """window.X["key"]={json}; -> (key, object)"""
    s = open(p, encoding='utf-8-sig').read()
    m = re.search(r'\["([^"]+)"\]=', s)
    return m.group(1), json.loads(s[m.end():].rstrip().rstrip(';'))


def heads(st):
    out = {}

    def walk(tree, t):
        for c in tree:
            if isinstance(c[3], list):
                walk(c[3], t)
            else:
                out[f'{t}/{c[0]}'] = c[1]
    for p in glob.glob(os.path.join(ROOT, 'docs', 'data', 'usc', f't{st}*.js')):
        _, o = load_js(p)
        walk(o['tree'], o['t'])
    return out


def ny_cites():
    """title key -> Bluebook form of the New York law, from states.js"""
    s = open(os.path.join(ROOT, 'docs', 'data', 'usc', 'states.js'), encoding='utf-8').read()
    return {t['t']: t.get('cite', '') for t in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['ny']['titles']}


def ask(model, items):
    body = json.dumps({'model': model, 'stream': False, 'think': False, 'format': SCHEMA,
                       'options': {'num_ctx': 8192, 'temperature': 0},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'{len(items)} items; return {len(items)} items.\n' + '\n\n'.join(
                                        f'[{i}] TARGET: {t}\nPASSAGE: {p}' for i, (t, p) in enumerate(items))}]}).encode()
    req = urllib.request.Request(f'{OLLAMA}/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(json.load(r)['message']['content']).get('items', [])


def main():
    a = sys.argv[1:]
    st = a[0]
    n = int(a[a.index('--n') + 1]) if '--n' in a else 30
    seed = int(a[a.index('--seed') + 1]) if '--seed' in a else 1
    model = a[a.index('--model') + 1] if '--model' in a else 'qwen3:8b'
    hd = heads(st)
    nm = NAMES.get(st, (st.upper() + ' code', st.upper() + ' constitution'))
    rows = []
    for p in glob.glob(os.path.join(ROOT, 'data', 'raw', 'uscode', 'cites', st + '*', '*.js')):
        if 'USC_CS' in open(p, encoding='utf-8-sig').read(80):
            continue            # a chunk file of sentences (<key>.<n>.js), not the section's own file
        key, v = load_js(p)
        for r, sn in zip(v['rows'], v.get('sn', [])):
            rows.append((key, r, sn))
    print(len(rows), 'citing rows with a stored sentence for', st)
    random.Random(seed).shuffle(rows)
    pick = rows[:n]
    res = []
    for i in range(0, len(pick), BATCH):
        chunk = pick[i:i + BATCH]
        items = []
        for key, r, sn in chunk:
            t, num = key.split('/', 1)
            if t.endswith('cons'):
                art, sec = num.rsplit('-', 1)
                target = f'{nm[1]}, Article {art}, Section {sec} ("{hd.get(key, "")}")'
            elif st == 'ny':     # one title per law: name the law (e.g. "N.Y. Penal Law") in the target
                target = f'{ny_cites().get(t, nm[0])} section {num} ("{hd.get(key, "")}")'
            else:
                target = f'{nm[0]} section {num} ("{hd.get(key, "")}")'
            items.append((target, sn))
        out = ask(model, items)
        for j, (key, r, sn) in enumerate(chunk):
            o = next((x for x in out if x.get('i') == j), None) or {'verdict': 'unsure', 'reason': 'no answer'}
            res.append({'key': key, 'case': r[3], 'cite': r[4], 'court': r[0], 'date': r[2], 'verdict': o['verdict'], 'reason': o['reason'], 'sentence': sn})
            print(f"{o['verdict']:6} {key:22} {r[3][:40]:40} {o['reason'][:70]}", flush=True)
    json.dump(res, open(os.path.join(ROOT, 'data', 'raw', 'statecodes', f'{st}-cite-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    cnt = {v: sum(1 for x in res if x['verdict'] == v) for v in ('yes', 'no', 'unsure')}
    print('\nTOTAL', len(res), cnt)
    for x in res:
        if x['verdict'] != 'yes':
            print('\n--- FLAGGED', x['verdict'], x['key'], '|', x['case'], x['cite'], x['date'], '|', x['reason'])
            print(x['sentence'])


if __name__ == '__main__':
    main()
