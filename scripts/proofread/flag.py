"""List words not in the vocabulary, with context. usage: flag.py TEXT [extra_ok_words_file] [vocab.json]"""
import sys, re, json
V = set(json.load(open(sys.argv[3] if len(sys.argv) > 3 else 'data/raw/proofread_vocab.json')))  
extra = set()
if len(sys.argv) > 2:
    extra = {w.strip().lower() for w in open(sys.argv[2]) if w.strip()}
t = open(sys.argv[1]).read()
t2 = re.sub(r'\{[^}]*\}', '', t)
seen = set()
for m in re.finditer(r"\S+", t2):
    tok = m.group(0)
    core = re.sub(r"^[^A-Za-z0-9]+|[^A-Za-z0-9]+$", '', tok)
    bad = False
    if re.search(r"[^A-Za-z0-9'’&.,;:!?\"()\-—\[\]]", tok): bad = True
    for w in re.findall(r"[A-Za-z]+", core):
        if w.lower() not in V and w.lower() not in extra and len(w) > 1: bad = True
    if re.search(r"[A-Za-z]\d|\d[A-Za-z]", core) and not re.match(r"^\d+(st|d|th|nd|rd)$", core): bad = True
    if bad:
        ctx = t2[max(0, m.start()-30):m.end()+30].replace('\n', ' ')
        print(f'{tok!r:24} … {ctx}')
