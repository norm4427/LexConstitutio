"""Links the judges a courts of appeals decision names to their pages, where the index has only the words: opinions from the courts'
own feeds (circuit_daily.py) come without judge ids, and some older panels are linked in part. A name counts when one judge fits:
in service on that court that day (Federal Judicial Center dates, docs/data/circuit-judges-info.js), the same surname, and given
names or initials that agree. Two judges of one surname (Edward and Julie Carnes) stay as words, and so do visiting judges.

    python scripts/link_panels.py          docs/data/circuit-index/*.js in place ("pi" panel, "ai" author); then
                                           build_circuit_judges.py --counts
scripts/circuit_refresh_build.sh runs it after the daily merge. Safe to run again.
"""
import collections, glob, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLE = re.compile(r"\*|\(.*?\)|,? ?\b(?:Senior |Chief |Associate |Circuit |District |Presiding )*(?:Judges?|Justices?)\b\.?|,? (?:Jr|Sr|II|III|IV)\b\.?")


def fold(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower().replace('’', "'")


def names(j):
    """'Barron, Chief Judge, Kayatta and Dunlap' -> ['Barron', 'Kayatta', 'Dunlap']"""
    out, seen = [], set()
    for x in re.split(r',|;|&|\band\b', TITLE.sub(',', j or '')):
        x = x.strip(' .')
        if x and fold(x) not in seen:
            seen.add(fold(x))
            out.append(x)
    return out


def parts(name):
    ws = [w.strip('.,') for w in fold(name).split()]
    while len(ws) > 1 and ws[-1] in ('jr', 'sr', 'ii', 'iii', 'iv'):
        ws.pop()
    return ws


def bench(info):
    """{court: [(person id, from, to, name parts)]}"""
    out = collections.defaultdict(list)
    for pid, r in info.items():
        for p in r['pos']:
            if p[0] and p[0] != 'scotus' and p[2]:
                out[p[0]].append((int(pid), p[2], p[3] or '9999', parts(r['n'])))
    return out


def fits(token, judge):
    """The words of one name against 'william pryor': the surname, and given names that don't disagree"""
    ws = parts(token)
    if re.fullmatch(r'[A-Z]{2,4}', token):          # 'JES', a short order's initials
        return token[0].lower() == judge[0][0] and token[-1].lower() == judge[-1][0]
    n = 1
    while n < len(judge) and n < len(ws) and ws[-n - 1:] == judge[-n - 1:]:
        n += 1
    if ws[-1:] != judge[-1:]:
        return False
    given = [w for w in ws[:-n] if w]
    first = judge[0]
    return not given or any(g == first or len(g) == 1 and g == first[0] or len(first) == 1 and g[0] == first for g in given)


def in_service(B, court, date, after=400):
    """Those in service that day; an opinion can come out some months after a judge left"""
    from datetime import date as D, timedelta
    try:
        late = (D.fromisoformat(date) - timedelta(days=after)).isoformat()
    except ValueError:
        return []
    return [(i, n) for i, a, b, n in B.get(court, []) if a <= date and b >= late]


def link(e, court, B, info={}):
    """True when the entry gained a judge; one of the same surname who was not on that court then goes"""
    now = in_service(B, court, e.get('d') or '')
    have, new = [int(i) for i in e.get('pi') or []], []
    for t in names(e.get('j')):
        hit = {i for i, n in now if fits(t, n)}
        if len(hit) == 1 and not hit & set(have + new):
            new.append(hit.pop())
    if new:
        last = {parts(n)[-1] for i, ns in now if i in new for n in [' '.join(ns)]}
        have = [i for i in have if i in {x for x, _ in now} or str(i) not in info or parts(info[str(i)]['n'])[-1] not in last]
        of = {i: n for i, n in now}
        spot = lambda i: next((k for k, t in enumerate(names(e['j'])) if i in of and fits(t, of[i])), 99)      # as the opinion lists them
        e['pi'] = sorted(have + new, key=spot)
    author = False
    a = re.sub(r'(?:dissents|concurs|wrote)$', '', e.get('a') or '').strip()
    if a and not e.get('ai') and a == e.get('a') and not re.match(r'(?i)per ?curiam', a) and len(names(a)) == 1:
        hit = {i for i, n in now if i in (e.get('pi') or []) and fits(names(a)[0], n)}
        if len(hit) == 1:
            e['ai'] = hit.pop()
            author = True
    return bool(new) or author


def main():
    os.chdir(ROOT)
    s = open('docs/data/circuit-judges-info.js', encoding='utf-8').read()
    info = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['j']
    B = bench(info)
    C, shown = collections.Counter(), []
    for f in sorted(glob.glob('docs/data/circuit-index/*.js')):
        s = open(f, encoding='utf-8', newline='').read()
        i = s.index(']=[') + 2
        L, court = json.loads(s[i:].rstrip().rstrip(';')), os.path.basename(f).split('-')[0]
        ch = 0
        for e in L:
            p, a = len(e.get('pi') or []), e.get('ai')
            if link(e, court, B, info):
                ch += 1
                C['panels'] += len(e.get('pi') or []) > p
                C['authors'] += e.get('ai') != a
                shown.append((f[-13:-3], e['n'][:34], e['d'], e.get('j'), e.get('pi'), p, e.get('a'), e.get('ai') if e.get('ai') != a else ''))
        if ch:
            C['decisions'] += ch
            C['files'] += 1
            open(f, 'w', encoding='utf-8', newline='').write(s[:i] + json.dumps(L, ensure_ascii=False, separators=(',', ':')) + ';')
    print(dict(C))
    return shown


if __name__ == '__main__':
    main()
