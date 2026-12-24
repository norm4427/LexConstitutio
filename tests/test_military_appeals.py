"""python tests/test_military_appeals.py: names, numbers and authors in the military court's opinions (made-up examples)"""
import collections, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import military_appeals as M  # noqa: E402

SMALL = collections.Counter()
SEX = 'He was tried for rape and sodomy and indecent acts.'


def hidden(text, accused=('doe',), i='x'):
    return M.protect(i, [SEX, text], set(accused), {'cox'}, SMALL)


def cleaned(text, hide=()):
    log = []
    return ''.join(a for a, _ in M.clean([[text, 0]], set(hide), set(), log))


assert {'Tammy', 'Orville'} <= hidden('The victim, Tammy Orville, was asleep.')
assert 'Orville' in hidden('He met Miss Orville at the club.')
assert 'Doe' not in hidden('The victim, Tammy Doe, was his daughter.')                      # the accused's own name is the case's name
assert 'Baxter' not in hidden('Special Agent Baxter spoke to her.')
assert M.protect('x', ['He struck his son Barnaby with a belt.'], {'doe'}, set(), SMALL) == {'Barnaby'}
assert M.protect('x', ['He sold the radio to Barnaby Orville.'], {'doe'}, set(), SMALL) == set()
i, w = '1900-c1', 'Orville'
M.HIDE[i] = M.hashed(i, w)
assert M.protect(i, ['Then Orville left.'], set(), set(), SMALL) == {w}

assert cleaned('Tammy Orville’s mother left.', ('Tammy', 'Orville')) == 'T. O.’s mother left.'
assert 'Orville v. United States' in cleaned('See Orville v. United States, 1 U.S. 1. Orville left.', ('Orville',))
for n in ('RA 12 345 678', '123-45-6789', '123 45 6789', '123 45 67'):
    assert n not in cleaned(f'Private Doe, {n}, U.S. Army') and M.LEFT in cleaned(f'Private Doe, {n}, U.S. Army'), n
assert '7479073' in cleaned('a carbine, serial number 7479073, was his')
assert '106 Ohio St 151' in cleaned('In State v Doe, 106 Ohio St 151, the court')

assert M.bench('Feeguson') == 'Ferguson' and M.bench('Brosmán') == 'Brosman' and M.bench('Hodgson') == ''
R = {'ops': []}
assert M.judge(R, ['Opinion of the Court', 'Cox, Judge:']) == 'Cox'
assert M.judge(R, ['Opinion of the Court', 'PER CURIAM:']) == 'Per curiam'
assert M.judge(R, ['Everett, Chief Judge:']) == 'Chief Judge Everett'
assert M.judge(R, ['Sentelle, Circuit Judge:']) == 'Sentelle'
print('ok')
