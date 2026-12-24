"""Take the Court's own words out of the dissents and concurrences they were filed under.

    python scripts/court_text.py DIR [--write] [--show]

The scans start an opinion wherever a line begins with a Justice's name, so a sentence of the Court's opinion such as "Mr. Justice Marshall
dissented in Rosenbloom ..." (Gertz v. Robert Welch) opened a dissent that held the rest of the Court's opinion. Four repairs:
  JOIN     the text goes back to the end of the opinion it belongs to (each checked against the Court's print, joining words included)
  HEADING  a dissent's heading left at the end of the Court's opinion goes to the top of the dissent
  LATER    what the report prints after the last dissent (the order, a ruling on rehearing, a companion case, counsel's argument) gets an
           entry of its own; ORDER finds the plain ones, "This cause came on to be heard on the transcript of the record ..."
  kind     an opinion headed only "dissenting" is a dissent, not a concurrence
Cases are listed one by one because a sentence and a heading can look the same. To find new ones: --find lists separate opinions that end "It is so
ordered", go on with the previous opinion's sections or note numbers, or share their author with another opinion of the case.
Every paragraph keeps its text; notes, page numbers and links move with it. Safe to run twice. Runs after split_opinions.py
(PLANS/opinion-text-cleanup.md; tests: tests/test_opinion_text.py).
"""
import collections
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opinion_cleanup import read_shard  # noqa: E402
import split_opinions as S  # noqa: E402

COURT = ('majority', 'plurality', 'percuriam')
ORDERED, NOTE, COUNSEL = 'Order of the Court', 'Reporter’s note', 'Arguments of counsel'
REFER, FINAL, APPENDIX = 'Order of reference', 'Final order of the Court', 'Appendix'
LABELS = (ORDERED, NOTE, COUNSEL, REFER, FINAL, APPENDIX)          # entries that no Justice signed; docs/app-opinion.js knows them too

# case: [(name line, how the text after it starts, what the print has between the two, the opinion it belongs to: None = the one before)]
JOIN = {
    '1962/236': [('The Chief Justice', 'concurring in the Court', ' ', None)],
    '1964/240': [('My Brother White', 'while not agreeing', ' joined by The Chief Justice and Mr. Justice Brennan, ', None)],
    '1973/72-617': [('Mr. Justice Marshall', 'dissented in Rosenbloom', ' ', None)],
    '1975/74-676': [('Justices Powell and Stewart', 'concur in this evisceration', ' ', None)],
    '1976/75-353': [('Judge Gurfein', 'Concurring Opinion', ' ', 0), ('Judge Mansfield', 'Concurring and Dissenting Opinion', ' ', 0)],
    '1978/78-5420': [('Mr. Justice Powell', 'concurring in United States v. Watson', ' ', None)],
    '1979/78-1654': [('Mr. Justice Stewart', 'opinion concurring in the judgment avoided', '’s ', None)],
    '1986/85-1027': [('Justice O’Connor', 'dissent suggests', '’s ', None), ('Justice Powell', 'dissent reasonably asks', '’s ', None)],
    '1986/85-971': [('Justice Harlan', 'in dissent, complained', ' ', None)],
    '1989/88-1125': [('Justice White', 'dissented from the Court', ' ', None)],
    '1989/88-1353': [('Justice Stevens', 'concurrence in the judgment takes', '’ ', None)],
    '1991/91-5118': [('Justice Scalia', 'in dissent, insists', ' ', None)],
    '2002/01-6978': [('Justice Kennedy', 'joined by two other Members', ' ', None)],
    '2003/02-1580': [('Justice Stevens', 'concurs in the judgment that we', ' ', None)],
    '2005/04-1170': [('Justice Souter', '(hereinafter dissent)', ' ', None), ('Justice Stevens', 'dissent gives several reasons', '’ ', None)],
    '2007/06-1005': [('Justice Alito', 'dissent (the principal dissent)', '’s ', None)],
    '2007/06-8273': [('Justice Scalia', 'concurred with the plurality', ' ', None)],
    '2007/07-6053': [('Justice Souter', 'concurring in part, says', ' ', None)],
}
# a quotation the scan dropped right at the break, from the print: case: (paragraph it follows, text)
DROPPED = {'1978/78-5420': ('concurring in United States v. Watson, supra, at 429, stated:',
                            '“But logic sometimes must defer to history and experience. The Court’s opinion emphasizes the historical sanction accorded '
                            'warrantless felony arrests [in public places].”')}
# case: (how the heading starts, the author line, how many of the dissent's own paragraphs continue its first sentence)
HEADING = {
    '1972/72-624': ('The Chief Justice, Mr. Justice Stewart, and Mr. Justice Powell',
                    'The Chief Justice, Mr. Justice Stewart, and Mr. Justice Powell, dissenting in part', 2),
    'scdb/1868-053': ('Mr. Justice FIELD delivered the following', 'Mr. Justice Field, dissenting', 1),
    'scdb/1884-252': ('Mr. Justice Blatchford, with whom concurred', None, 1),
    'scdb/1884-253': ('Mr. Justice Harlan, with whom concurred', None, 1),
    'scdb/1890-262': ('Mr. Justice Brewer, with whom concurred', None, 1),
    'scdb/1890-263': ('-Mr. Justice Brewer, with whom concurred', None, 1),
    'scdb/1899-043': ('Mr. Justice Harlan, with whom concurred', None, 0),
    'scdb/1920-112': ('Me. Justice McKenna* with whom concurred', 'Mr. Justice McKenna, with whom concurred The Chief Justice, Mr. Justice Van Devanter '
                      'and Mr. Justice McReynolds, dissenting', 1),
}
# case: [(how the entry's first paragraph starts, author line, kind)]; an entry runs to the next one or to the end of the opinion it was in
LATER = {
    '1850-1900/68us175': [('Note.', NOTE, 'other')],
    '1850-1900/98us145': [('Note. — At a subsequent day', 'Mr. Chief Justice Waite', 'other')],
    'scdb/1799-002': [('BY THE COURT', ORDERED, 'other')],
    'scdb/1800-004': [('By the COURT', ORDERED, 'other')],
    'scdb/1800-009': [('By the COURT', ORDERED, 'other')],
    'scdb/1807-009': [('*February 16th, 1807', COUNSEL, 'other'), ('*February 21st, 1807', 'Marshall, Ch. J', 'majority')],
    'scdb/1807-022': [('Note. —', NOTE, 'other')],
    'scdb/1815-005': [('Marshals, Ch. J', 'Marshall, Ch. J', 'other')],
    'scdb/1830-007': [('This cause came on', ORDERED, 'other'), ('Mr Webster', COUNSEL, 'other'), ('. Mr Chief Justice Marshall', 'Mr. Chief Justice Marshall', 'other')],
    'scdb/1833-023': [('On consideration of the petition', ORDERED, 'other')],
    'scdb/1839-006': [('On appeal from the Circuit Court', ORDERED, 'other')],
    'scdb/1839-048': [('This cause came on', ORDERED, 'other'), ('NOTE,', NOTE, 'other')],
    'scdb/1840-034': [('This cause came on', ORDERED, 'other'), ('Note. —', NOTE, 'other')],
    'scdb/1843-011': [('order:', ORDERED, 'other'), ('While this volume was in press', 'Mr. Justice Catron', 'other')],
    'scdb/1844-040': [('ORDER.', ORDERED, 'other')],
    'scdb/1851-096': [('Motion for another Reference', REFER, 'other'), ('Mr. Justice. McLEAN', 'Mr. Justice McLean', 'other'), ('Decree.', FINAL, 'other'),
                      ('Opinion of Mr. Justice Daniel', 'Mr. Justice Daniel, dissenting', 'dissent')],
    'scdb/1854-051': [('Order.', ORDERED, 'other'), ('Mr. Chief Justice TANEY', 'Mr. Chief Justice Taney', 'other'), ('Final Order', FINAL, 'other')],
    'scdb/1863-044': [('Note.', NOTE, 'other')],
    'scdb/1864-057': [('Note by the Reporter', NOTE, 'other')],
    'scdb/1865-023': [('Note.', NOTE, 'other')],
    'scdb/1867-022': [('Note.', NOTE, 'other')],
    'scdb/1872-147': [('Note.', ORDERED, 'other')],
    'scdb/1873-146': [('Note.', 'Mr. Justice Bradley', 'other')],
    'scdb/1875-158': [('Note. — Missouri', 'Mr. Justice Davis', 'other')],
    'scdb/1877-190': [('Note. — In Jenkins', ORDERED, 'other')],
    'scdb/1879-111': [('Note. — Mount Pleasant', 'Mr. Justice Clifford', 'other')],
    'scdb/1880-044': [('Note. — A motion', 'Mr. Justice Miller', 'other')],
    'scdb/1880-131': [('A petition for a rehearing', 'Mr. Justice Field', 'other')],
    'scdb/1887-191': [('PETITION FOE', COUNSEL, 'other'), ('Mr. Justice Miller, May 14', 'Mr. Justice Miller', 'other')],
    'scdb/1891-125': [('Ieon Silver Mining', 'Mr. Justice Brewer', 'other')],
    'scdb/1906-020': [('The final order', ORDERED, 'other')],
    'scdb/1908-181': [('Appendix to United States v. Shipp', APPENDIX, 'other')],
}
ORDER = re.compile(r"^\W*(?:Final )?Orders?[\Wlv]*$|^\W*Decree\W*$|^\W*(?:Order\W{1,4})?(?:This cause came on|These causes came on|On consideration (?:whereof|of the))", re.I)
OLD = re.compile(r'(?:scdb/|\w+-\w+/)')


def shift(p, by):
    """a paragraph's marks moved `by` characters: [text, page marks, notes, italics, links, flag]"""
    return ([[x[0] + by] + list(x[1:]) for x in p[1]], [[x[0] + by] + list(x[1:]) for x in p[2]], [[a + by, b + by] for a, b in p[3]],
            [[x[0] + by, x[1] + by] + list(x[2:-1]) + [x[-1] + by if x[-1] else 0] for x in p[4]])


def glue(a, b, between):
    """paragraphs a and b as one, with `between` in between"""
    left = a[0].rstrip()
    m = shift(b, len(left) + len(between))
    return [left + between + b[0]] + [list(a[i + 1]) + m[i] for i in range(4)] + [a[5] or b[5]]


def join(cid, d):
    done = []
    for name, start, between, into in JOIN.get(cid, []):
        for i in range(1, len(d['ops'])):
            o = d['ops'][i]
            P = o['p']
            if len(P) > 1 and len(P[0][0]) < 60 and P[0][0].replace("'", '’').startswith(name) and P[1][0].startswith(start):
                to = d['ops'][i - 1 if into is None else into]
                n = len(to['fn'])
                for p in P:
                    p[2] = [[x[0], x[1] + n] + list(x[2:]) for x in p[2]]
                if between.startswith(('’', ' joined')):
                    P[0][0] = P[0][0].rstrip(' ,') + (',' if between.startswith(' ') else '')
                to['p'] += [glue(P[0], P[1], between)] + P[2:]
                to['fn'] += o['fn']
                if cid in DROPPED:
                    at = next(j for j, p in enumerate(to['p']) if p[0].endswith(DROPPED[cid][0]))
                    to['p'].insert(at + 1, [DROPPED[cid][1], [], [], [], [], 0])
                del d['ops'][i]
                done.append(('join', cid, name + between + start))
                break
    return done


def heading(cid, d):
    if cid not in HEADING:
        return []
    start, author, n = HEADING[cid]
    a, b = d['ops'][:2]
    if not a['p'][-1][0].startswith(start):
        return []
    h = a['p'].pop()
    if cid == '1972/72-624':                                       # the heading is itself the start of the sentence
        b['p'].insert(0, h)
    for _ in range(n):
        b['p'][:2] = [glue(b['p'][0], b['p'][1], ' ')]
    if cid != '1972/72-624':
        b['p'].insert(0, h)
    b['a'], b['k'] = author or h[0].strip(' .:-'), 'dissent'
    return [('heading', cid, b['a'])]


def cut(d, i, marks):
    """opinion i of d ends at the first of marks [(paragraph, author line, kind)]; each mark starts an entry of its own after it"""
    o = d['ops'][i]
    P, fn, new = o['p'], o['fn'], []
    edges = [m[0] for m in marks] + [len(P)]
    used = {x[1] for p in P for x in p[2]}
    for n, (a, b) in enumerate(zip([0] + edges, edges)):
        here = {x[1] for p in P[a:b] for x in p[2]}                # a note marked in two parts goes with both
        mine = [j for j in range(len(fn)) if j in here or n == 0 and j not in used]
        num = {j: x for x, j in enumerate(mine)}
        for p in P[a:b]:
            p[2] = [[x[0], num[x[1]]] + list(x[2:]) for x in p[2]]
        part = {'p': P[a:b], 'fn': [fn[j] for j in mine]}
        new.append(dict(o, **part) if n == 0 else dict({'k': marks[n - 1][2], 'a': marks[n - 1][1]}, **part))
    d['ops'][i:i + 1] = new


def later(cid, d):
    if cid in LATER:
        first = LATER[cid][0][0]
        for i, o in enumerate(d['ops']):
            if i == 0 or o['k'] in COURT or o['a'] in LABELS:
                continue
            at = next((j for j, p in enumerate(o['p']) if j and p[0].startswith(first)), None)
            if at is None:
                continue
            marks, j = [], at
            for start, author, kind in LATER[cid]:
                j = next(x for x in range(j, len(o['p'])) if o['p'][x][0].startswith(start))
                marks.append((j, author, kind))
            cut(d, i, marks)
            return [('later', cid, a) for _, a, _ in marks]
        return []
    if not OLD.match(cid) or not d.get('first'):
        return []
    i, o = len(d['ops']) - 1, d['ops'][-1]
    if i == 0 or o['k'] in COURT or o['a'] == ORDERED:
        return []
    at = next((j for j, p in enumerate(o['p']) if j and ORDER.match(p[0])), None)
    # nothing but orders and case names may follow
    if at is None or len(o['p']) - at > 7 or any(len(p[0]) > 220 and not ORDER.match(p[0]) and 'order' not in p[0].lower() for p in o['p'][at:]):
        return []
    cut(d, i, [(at, ORDERED, 'other')])
    return [('order', cid, o['p'][at][0][:80])]


def kinds(cid, d):
    done = []
    for o in d['ops'][1:]:
        if o['k'] != 'concurrence' or not o['p']:
            continue
        for n in (1, 2, 3):
            m = S.says(' '.join(p[0].strip() for p in o['p'][:n]))
            if m and not m['body']:
                low = m.group().lower()
                if S.kind_of(low, [], 0) == 'dissent':
                    o['k'] = 'dissent'
                    done.append(('kind', cid, m.group()[:90]))
                break
    return done


def odd(cid, d):
    ops = d['ops']
    if cid == 'scdb/1867-006' and ops[1]['k'] == 'dissent':        # the Court's own later opinion in the companion case, by Justice Swayne
        ops[1]['k'] = 'other'
        return [('kind', cid, 'Swayne for the Court')]
    if cid == '1993/93-44' and not ops[2]['a'] and [p[0] for p in ops[-1]['p']] == ['Justice Stevens,']:   # his name stood alone at the end
        ops[2]['a'] = ops[-1]['a']
        ops[2]['p'][:0] = ops.pop()['p']
        return [('heading', cid, ops[2]['a'])]
    return []


def fix(cid, d):
    return join(cid, d) + heading(cid, d) + later(cid, d) + kinds(cid, d) + odd(cid, d)


def find(cid, d, B):
    """signs that a separate opinion holds another opinion's text: [(opinion, signs)]"""
    out, ops = [], d['ops']
    slugs = [B.who(o['a'] or '', cid)[1] for o in ops]
    for i, o in enumerate(ops):
        if i == 0 or o['k'] in COURT + ('other',) or not o['p']:
            continue
        T, prev, sign = [p[0].strip() for p in o['p']], [p[0].strip() for p in ops[i - 1]['p']], []
        if any(re.search(r'\bit is so ordered\W*$|^\W*so ordered\W*$', t[-60:], re.I) for t in T[-3:]):
            sign.append('ends with the order')
        rom = [[x for x in (t.strip(' .') for t in ts) if x in ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII')] for ts in (prev, T)]
        num = [[int(n[0]) for n in x['fn'] if str(n[0]).isdigit()] for x in (ops[i - 1], o)]
        if num[0] and num[1] and num[1][0] > 1 and num[1][0] - num[0][-1] in (1, 2) and not (rom[1] and rom[1][0] == 'I'):
            sign.append('notes go on')
        head = ' '.join(T[:2])[:400]
        if slugs[i] and slugs.count(slugs[i]) > 1 and not S.says(head) and not re.match(r'\W*APPENDIX', head, re.I):
            sign.append('same author twice')
        if sign:
            out.append((i, sign, head[:110]))
    return out


def main():
    B, n, seen = S.Bench() if '--find' in sys.argv else None, 0, collections.Counter()
    for f in sorted(glob.glob(sys.argv[1] + '/*.js')):
        head, d, whole = read_shard(f)
        cid = re.search(r'OPINIONS\["([^"]+)"\]', head).group(1)
        if B:
            for x in find(cid, d, B):
                print(cid, *x, sep=' | ')
            continue
        done = fix(cid, d)
        if not done:
            continue
        n += 1
        seen.update(x[0] for x in done)
        if '--show' in sys.argv:
            for x in done:
                print(*x, sep=' | ')
        if '--write' in sys.argv:
            with open(f, 'w', encoding='utf-8', newline='') as w:
                w.write(head + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + whole[len(whole.rstrip().rstrip(';')):])
    if not B:
        print(n, 'files of', sys.argv[1], dict(seen), '' if '--write' in sys.argv else '(nothing written)')


if __name__ == '__main__':
    main()
