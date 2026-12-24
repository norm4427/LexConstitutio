"""python tests/test_fisa_court.py: reading the surveillance court's scanned pages (made-up examples)"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import fisa_court as F  # noqa: E402


def same(got, want):
    assert got == want, f'{got!r}, not {want!r}'


same(F.mend('Jd. at 4'), 'Id. at 4')
same(F.mend('See id, at 7'), 'See id. at 7')
same(F.mend('SO ORDERED, this A2%ay of October, 2013.'), 'SO ORDERED, this ___ day of October, 2013.')
same(F.mend('SO ORDERED, this 23rd day of December, 2014.'), 'SO ORDERED, this 23rd day of December, 2014.')
same(F.mend('“[gliven the complexity”'), '“[g]iven the complexity”')
same(F.mend('█████ xpires on the 3rd day'), '█████ expires on the 3rd day')
same(F.joined('the govern-', 'ment asks'), 'the government asks')
same(F.joined('a well-', 'known rule'), 'a well-known rule')
assert F.titled('II. The Operation of the Court') and not F.titled('On June 12, 2013, the Media')
# notes: a misread number between two sure ones is filled in, one that cannot be placed gets a dot, and a second document starts again
same([x[0][0] for x in F.numbered([[0, 1, 'a'], [0, 0, 'b'], [0, 3, 'c'], [1, 1, 'd'], [1, 2, 'e']])], ['¹', '²', '³', '¹', '²'])
same([x[0][0] for x in F.numbered([[0, 1, 'a'], [0, 0, 'b'], [0, 5, 'c']])], ['¹', '•', '⁵'])
same(F.order('¹² See above.'), 12)
# a printed decision: caption and judge's line gone, a publisher's paragraph numbers gone, notes out of the text
run = lambda k, t: [k, [[t, False]], 0]
items, notes = F.tidy([run('p', '1 F.3d 1'), run('h', 'MEMORANDUM OPINION[1]'), run('p', 'JOHN DOE, Judge.'), run('p', 'The motion is denied.[2]See below.'), run('h', 'NOTES'), run('p', '[1] First.'), run('p', '[2] Second.')], [], 'MEMORANDUM OPINION')
same([x[1][0][0] for x in items], ['MEMORANDUM OPINION¹', 'The motion is denied.² See below.'])
same([n[0][0] for n in notes], ['¹ First.', '² Second.'])
print('ok')
