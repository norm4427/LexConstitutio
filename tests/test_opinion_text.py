"""Rules of the opinion text readers: python tests/test_opinion_text.py (no network, no PDFs)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import ocr_repair as R
import pdf_layout as P


def line(text, x=155.0, y=0.0, size=11.0, sup=()):
    L = P.Line()
    L.x, L.y, L.size, L.x1 = x, y, size, x + 5 * len(text)
    L.ch = [[c, False, i in sup] for i, c in enumerate(text)]
    return L


# a word broken at a page end: one word, the page mark after it
p = P.Para()
p.add(line('convicted Twyford of aggra\xad'))
p.add(line('vated murder'), [815])
t, stars, marks, ital = p.finish()
assert t == 'convicted Twyford of aggravated murder' and stars == [[32, 815]], (t, stars)
# a raised number is a note only when there is such a note
p = P.Para()
p.add(line('the first.1', sup={10}))
assert p.finish({'1': []})[0] == 'the first.' and p.finish()[0] == 'the first.1'
# block quotes line up inside the column; a centred heading does not
body = [line('body text that runs across', 155, 0), line('quoted words that fill their column here', 177, 13), line('and go on', 177, 26), line('II', 299, 45)]
assert [P.is_quote(body, i, 155) for i in range(4)] == [False, True, True, False]

# comparing two scans (uses a small word list so the test does not depend on the machine's dictionaries)
R._L.update(w=set('the several states and with foreign nations of a case in this court was held to be void for want jurisdiction plaintiff'.split()),
            u={'and': 9000, 'case': 9000, 'the': 9000, 'aud': 3}, b={'states and': 100, 'and with': 100, 'this case': 500, 'case was': 500})
W = R.witness('the several States and with foreign nations of this case was held to be void for want of juris-\ndiction')
ours = 'the several States aud with foreign nations of this ease was held to be void for want of .jurisdiction'
R._L['w'].add('ease')
fx = R.compare_para(ours, W, R.index(W))[0]
assert [(x[1], x[2], x[3]) for x in fx] == [('aud', 'and', 'nonword'), ('ease', 'case', 'context'), ('.jurisdiction', 'jurisdiction', 'marks')], fx
assert R.compare_para('the several States 1892 with foreign nations of this case', R.witness('the several States 1893 with foreign nations of this case'), R.index(W))[0] == []
# fixes hold only where the old words still stand, and move the notes after them
doc = {'ops': [{'p': [[ours, [], [[30, 0]], [], [], 0]], 'fn': []}]}
rows = [['x', '0', 0, x[0], x[1], x[2], x[3]] for x in fx]
assert R.apply_fixes(doc, rows) == 3 and 'this case was' in doc['ops'][0]['p'][0][0] and R.apply_fixes(doc, rows[:2]) == 0
# gaps inside words close; phrases and lettered lists stay apart
import word_spacing as S  # noqa: E402
assert S.close_gaps('o f th e P ocket V eto C lause is a per se rule under Exhibits A, B and C') == 'of the Pocket Veto Clause is a per se rule under Exhibits A, B and C'
assert S.open_runs('equality ofthe states under theConstitution in thecourts and forthe people; Levinson said Levinson') == \
    'equality of the states under the Constitution in the courts and for the people; Levinson said Levinson'
import text_check as T  # noqa: E402
assert not T.is_garbled('Nullus liber homo capiatur vel imprisonetur aut disseisiatur aut utlagetur aut exuletur nisi per legale judicium parium suorum')
assert T.is_garbled('But why, Mr. Chi^r should we hasten on this business of fuii ^^e our debts ascertaiov? The report C^ ^^^ Secretary froin untu awume payi')
import circuit_text_fix as C  # noqa: E402


def cfix(t):
    for a, b, r, _ in reversed(C.edits(t)):
        t = t[:a] + r + t[b:]
    return t


assert cfix('“[tjhe court exam ined” the pro se claim, makfing] it plain [Plaintiff] and [Elmore] en suite') == '“[t]he court examined” the pro se claim, mak[ing] it plain [Plaintiff] and [Elmore] en suite'
import long_s as Q  # noqa: E402
assert [Q.read(w) for w in ('fubjedt', 'ihall', 'Conjlitution', 'neceflary', 'found', 'Mr', 'of', 'Jefferson')] == ['subject', 'shall', 'Constitution', 'necessary', None, None, None, None]
# repairs applied a second time change nothing, also when the misread word begins the right one
import ocr_repair
rows = [['x', '0', 0, 4, 'tha', 'that', ''], ['x', '0', 0, 8, 'tbe', 'the', '']]
doc = {'ops': [{'p': [['and tha tbe court', [], [], [], []]]}]}
if [ocr_repair.apply_fixes(doc, rows) for _ in range(2)] != [2, 0] or doc['ops'][0]['p'][0][0] != 'and that the court':
    sys.exit('repairs applied twice: ' + doc['ops'][0]['p'][0][0])
print('ok')
