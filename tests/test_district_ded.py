"""Private details in the District of Delaware's opinions (scripts/district_courts.py --court ded). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'ded']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['JANE ROE\n99 EXAMPLE LANE\nDOVER, DE 19999\nAppearing pro se', 'he lives at 499 Example Street, Wilmington', 'JOHN ROE, SBI #00999999, James T. Vaughn Correctional Center', 'the child was born on March- 3, 1978.',
       'call Mr. Roe at (302) 555-0100', 'she was born on March 3, 1980']
KEEP = ['State v. Roe, ID No. 9999999999, Letter Order (Del. Super. Ct.)', 'State v. Roe, ID# 99999999DI, Rep. & Rec.', 'Def. ID# 09999999999 (Del. Super. Ct.)', 'the clerk at 302-573-9999', '844 King Street, Wilmington, Delaware 19801',
        'where the 12 Mile Circle intersects Hopkins Road', '10 De. St. Ti. § 4010(1)', 'In 650 Fifth Avenue, as in this case', 'a motion under Rule 35, Delaware Superior Court Criminal Rules', 'worked at DPI from 1977 to August 15, 1996']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
print('ok')
