"""Test bench for the interpretive-method tags (scripts/local_llm_methods.py): how often does a model agree with hand labels?

data/lab/method_gold.json holds passages of real opinions with one method each and a hand label: y (the writing justice reasons that
way here) or n (a party's argument, another case, or only the word). Doubtful passages were left out.
Two prompts are compared: "old" is the one the first job used; "new" shows one passage with the end of the paragraph before it, asks who
is speaking and what the marked words are about, and only then for a verdict. "both" counts a tag only when the two prompts agree.
method_gold2.json is a second set, labelled before any model saw it, to confirm what the first set suggested (LAB_GOLD=its path).
  python scripts/lab_methods.py --model qwen3:8b [--part 1/4]     answers -> $LAB_OUT/methods_<model>.jsonl
  python scripts/lab_methods.py --score FILE...                   precision and recall by model and prompt
"""
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_llm_casebrief as C
import local_llm_methods as M

GOLD = os.environ.get('LAB_GOLD') or 'data/lab/method_gold.json'
NAMES = {'text': 'the wording of a constitution or statute', 'history': 'history or tradition', 'structure': 'the structure of government or of a statute',
         'precedent': 'earlier decisions', 'consequences': 'practical consequences'}
DEFS = {
    'text': 'YES only if the writer interprets the words of a constitutional or statutory provision and uses that reading as a reason. '
            'NO if the words are those of a contract, a pleading, an advertisement, a judge or a precedent, or if a provision is only quoted or defined in passing.',
    'history': 'YES only if the writer uses founding-era, ratification, common-law or legislative history, or a long national tradition, as a reason. '
               'NO for the history of this case, of this statute\'s litigation, or a word such as "historically" or "traditional" in passing.',
    'structure': 'YES only if the writer reasons from federalism, separation of powers, enumerated or reserved powers, or how the parts of a constitution or statute fit together. '
                 'NO if "structure", "scheme" or "police power" just names a law or a thing.',
    'precedent': 'YES only if the writer relies on, extends, distinguishes or criticizes an earlier decision as a reason for the answer in this case. '
                 'NO if a case is only cited for a general rule, or the words "governed by", "distinguished" or "overruling" are not about a precedent.',
    'consequences': 'YES only if the writer argues for or against a legal rule because of the practical results it would have. '
                    'NO if results are only facts of the case, a statute\'s aim, someone else\'s view, or a consequence in logic.'}
NEW = {'type': 'object', 'properties': {'speaker': {'type': 'string', 'enum': ['the writing justice', 'a party', 'another court or justice', 'a quoted document']},
                                        'about': {'type': 'string'}, 'answer': {'type': 'string', 'enum': ['YES', 'NO']}}, 'required': ['speaker', 'about', 'answer']}


def new(model, g):
    cues = list(dict.fromkeys(x.group(0) for x in M.CUES[g['m']].finditer(g['t'])))[:4]
    pre = f"A passage from a Supreme Court opinion ({g['k']}).\n" + (f"End of the paragraph before: ...{g['prev'][-300:]}\n" if g['prev'] else '') + f"PASSAGE: {g['t']}"
    q = (f"Does the writing justice argue from {NAMES[g['m']]} in this passage? A word search stopped at: {', '.join(cues)}. Most passages found that way do not count.\n{DEFS[g['m']]}\n"
         'speaker: whose reasoning is given where those words stand. about: in at most 20 words, what those words refer to and what they are a reason for. Then the answer.')
    r = C.ask(model, pre, q, NEW, 150)
    return r.get('answer') == 'YES' and r.get('speaker') == 'the writing justice', r


def old(model, g):
    keep, C.SYSTEM = C.SYSTEM, M.SYSTEM
    try:
        r = C.ask(model, f"{g['k']} opinion\n\n[1] {g['t']}\n(check [1] for: {g['m']})", 'Check the paragraphs as asked.', M.SCHEMA, 200)
    finally:
        C.SYSTEM = keep
    return any(c.get('verdict') == 'own' and c.get('method') == g['m'] for c in r.get('checks') or []), r


def score(files):
    T = collections.defaultdict(collections.Counter)
    for f in files:
        for line in open(f, encoding='utf-8'):
            r = json.loads(line)
            r['both'] = r['old'] and r['new']
            for p in ('old', 'new', 'both'):
                T[r['model'], p]['tp' if r[p] and r['y'] else 'fp' if r[p] else 'fn' if r['y'] else 'tn'] += 1
    for (m, p), c in sorted(T.items()):
        print(f"{m:14} {p:4}  precision {c['tp']}/{c['tp'] + c['fp']} = {c['tp'] / max(1, c['tp'] + c['fp']):.0%}   recall {c['tp']}/{c['tp'] + c['fn']} = {c['tp'] / max(1, c['tp'] + c['fn']):.0%}")


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--score' in a:
        score(a[a.index('--score') + 1:])
    elif '--model' in a:
        model = a[a.index('--model') + 1]
        i, n = map(int, a[a.index('--part') + 1].split('/')) if '--part' in a else (1, 1)
        os.makedirs(C.OUT, exist_ok=True)
        with open(f'{C.OUT}/methods_{model.replace(":", "_")}_{i}.jsonl', 'w', encoding='utf-8') as f:
            for g in json.load(open(GOLD, encoding='utf-8'))[i - 1::n]:
                (o, ro), (w, rw) = old(model, g), new(model, g)
                f.write(json.dumps({'n': g['n'], 'm': g['m'], 'y': g['y'] == 'y', 'old': o, 'new': w, 'ro': ro, 'rw': rw, 'model': model}, ensure_ascii=False) + '\n'); f.flush()
                print(g['n'], g['m'], g['y'], 'old', o, 'new', w, flush=True)
    else:
        print(__doc__)
