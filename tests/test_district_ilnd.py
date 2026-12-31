"""Private details in the Northern District of Illinois's opinions (scripts/district_courts.py --court ilnd). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'ilnd']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['he left his house at 9999 S. Example in Chicago', 'Plaintiff resides at 9999 S. Example in Chicago', 'DOB (*/*/82), address (9999 W. Example), and clothing', 'JANE DOE, M99999 · Petitioner',
       'JOHN ROE (#R-99999), · Plaintiff', 'JOHN ROE (2020-0999999)', 'statement that Roe, N99999, did', 'JOHN B99999 ROE', 'the inmate Roe4 B99999 is on', 'the number “#20151230999” is handwritten',
       'a building at 9999 S. Example, Chicago, Illinois, where he lives in the basement', 'the jacket of I/m Roe, John #R99999 when', 'Jane L. Roe, Y-99999, Example Correctional Center', 'his IR number, 999999',
       'booking number 20139999123', 'SID #IL99999999', 'reveals that victim Roe N99999 and three', 'ILLINOIS · Jane A. Roe ) · (R-99999), ) ·', 'On 8/16/16 Roe N99999 authored', '999 Jane Example Ad Apt 403 aes Example VA', 'people living at 9999 South Example Avenue in Chicago', 'Roe, John 1/2/1950 [number left out]']
KEEP = ['Driscoll Report, B24820; Blackwell Letter, 10/1/80, B28891', 'Bd.Min., 5/9/77, B15721', 'Roe v. Illinois, No. M13767 (Ill. 2012)', 'Chicago Ordinance 2024-0008373 related', 'Roe v. City of Harvey, No. 20106004271 (Cir.Ct.)',
        '126 Cong.Rec. S10115 (daily ed.)', 'left his home at 10 a.m. January', 'call-in number 888-684-8852, access code 746-1053', '446 S.E.2d 921, 930, 191 W. Va. 528', 'In 1972-73, Lincoln Park was at 114% of capacity',
        '14 Penn Plaza LLC v. Pyett', 'Lincoln’s Birthday (February 12)', 'See No. 11-C-1923', 'the 9900 block of South Halsted', 'Cook County Jail, 2700 South California Avenue, Chicago', 'Home Depot U.S.A., Inc. v. Jackson, 139 S. Ct. 1743']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
# the whole address goes, not the number alone
for t in ('a home at 9999 South Example Avenue in Chicago', 'the residence at 9999 Example Avenue, Markham', 'lives at 9999 Example Park Drive in Joliet'):
    assert 'xample' not in ' '.join([t[:D.private(t)[0][0]], t[D.private(t)[0][1]:]]), (t, D.private(t))
