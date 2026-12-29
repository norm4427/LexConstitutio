"""python tests/test_trade_court.py: reading the trade court's captions, citations and copies (made-up examples)"""
import os
import re
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import trade_court as T  # noqa: E402


def same(got, want):
    assert got == want, f'{got!r}, not {want!r}'


same(T.judge(['BEFORE: SENIOR JUDGE NICHOLAS TSOUCALAS', 'ACME CORP., Plaintiff']), 'Nicholas Tsoucalas')
same(T.judge(['Before: Richard K. Eaton,', 'v. Judge']), 'Richard K. Eaton')
same(T.judge(['Before: Jane A. Restani, Judge', 'RIDGWAY, Judge: The case']), 'Delissa A. Ridgway')       # who opens the opinion wrote it
same(T.judge(['Before: Claire R. Kelly, Jennifer Choe-Groves, and Gary S. Katzmann, Judges']), 'Three-judge panel')
same(T.judge(['nothing here'], 'TJA'), 'Thomas J. Aquilino, Jr.')
same(T.summary(['Court No. 07-1', '[Plaintiff’s motion denied; judgment for defendant.]', 'Dated: May 1, 2008']), 'Plaintiff’s motion denied; judgment for defendant.')
same(T.summary(['[PUBLIC VERSION]', 'Dated: May 1, 2008']), '')
same(T.called('Acme Tool Co., Ltd., et al. v . United States et al', ''), 'Acme Tool Co., Ltd. v. United States')
same([int(x) for x in T.SLIP.search('SLIP OP. 08 - 04 UNITED').groups()], [8, 4])
same([int(x) for x in T.SLIP.search('Slip Op. 11-____136 UNITED').groups()], [11, 136])
same(T.keyed('Slip Op. 07-81'), ('slip', 7, 81))
same(T.keyed('907 F. Supp. 408'), ('fs', 907, 408))
same(T.keyed('222 F. Supp. 3d 1255'), T.keyed('222 F.Supp.3d 1255'))
same(T.keyed('24 C.I.T. 12'), T.keyed('24 CIT 12'))
L = T.Own({('cit', 24, 12): 'a', ('slip', 7, 81): 'b', ('fs3', 222, 1255): 'c'}, {})
cited = []
got = L.mark([['See 24 CIT 12, 118 F. Supp. 2d 9 (2000); Slip Op. 07-81; 222 F. Supp. 3d 1255; pages 24-12.', False]], 2018, 'x', cited)
same([p for p in got if not isinstance(p, str)], [['n:a', '24 CIT 12'], ['n:b', '07-81'], ['n:c', '222 F. Supp. 3d 1255']])
same(T.subjects('nondelegation ' * 3 + 'Section 232 ' * 5, '1581i'), ['Constitution › Lawmaking power given to the President or agencies', 'Tariffs set by the President › National security (Section 232)', 'Other trade cases'])
assert T.same_text('the court sustains the remand results today ' * 9, 'The court sustains the remand results today ' * 9) and not T.same_text('one words here', 'another text altogether, much longer than the first')
assert not re.search('Taronji', ' '.join(T.FIRST))
same(''.join(x for x, _ in T.headless([['the measures of the Consol. ', False], ['Court Nos. 26-01472 & 26-01606   Page 42 “trade balance” as distinct', False]])), 'the measures of the “trade balance” as distinct')
same(T.headless([['in Court No. 15-00081 the parties', False]])[0][0], 'in Court No. 15-00081 the parties')
same([T.seat(x, '1950-01-01') for x in ('Laweence', 'Coleabstract', 'Eao', 'Bichardson', 'Smith')], ['Lawrence', 'Cole', 'Paul P. Rao', 'Scovel Richardson', ''])
same(T.tidy('Fujian MacHinery v. United States', 'Fujian Machinery'), 'Fujian Machinery v. United States')
same(T.tidy('Nsk Ltd. v. United States', 'NSK Ltd. NSK and NSK'), 'NSK Ltd. v. United States')
same(T.tidy('Protest 713796-G of Weymouth v. United States', ''), 'Weymouth v. United States')
assert not T.private('6000 volumes @ 6.60 each, 50 N. W. 1110, 31 Am. St. Rep. 622; 718 Fifth Avenue Corp. v. United States')
print('ok')
