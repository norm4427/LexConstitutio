"""Private details in the Middle and Western Districts of Pennsylvania's opinions (scripts/district_courts.py --court pamd, pawd). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'pawd']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['cc: JANE ROE AB-9999 SCI Greene', 'Jane Roe AB 9999 SCI Fayette', 'Inmate Roe AB9999 was', 'cc: Jane Roe 9999 Example Church Rd. Latrobe, PA 15650', 'Linda Roe 9999 Rt. 999 Monongahela, PA 15063',
       'Jane Roe A999 999 999 Moshannon Valley Processing Center', 'resides at 9999 ½ Example Street in', '999 East 99 Street in Erie', 'RD #9, Box 999, in New Castle', 'lives at RD # 9, Box 999, Port',
       'John Roe 129999 Allegheny County Jail', 'John Roe, C-9999 P.O. Box 99901', 'JOHN ROE, K-9999, Plaintiff, v.', 'inmate Roe SX9999 did', 'at inmate number MK 9999 on', '“Register Number” of “99999-052,” was',
       'parents’ home at 99 S. Example St. I was', '9999 ½ W. Example Street, and',
       'cc: JOHN ROE P.O. Box 99 Tobyhanna, PA 18466', 'JOHN ROE (via U.S. Mail)\n9999 NEW EXAMPLE RD.\nWEST MIFFLIN, PA 15122', 'JOHN ROE\n                    \n    AB 9999                \n    SCI FAYETTE']
OUT += ['a call placed by Roe, John to telephone number (999) 999-9999 placed on', 'drive to 9999A East 10th Street. There']
KEEP = ['United States v. 608 Taylor Avenue, 584 F.2d 1297', 'held in cell AB-1234 today', 'placed in cell FA1012. (Id.)', 'under HB 1135 and 1985 WL 5667 and 49 PS 1301', 'House Bill 1521, PN-2561, was', '700 Grant Street, Pittsburgh, PA 15219',
        '48 C.F.R. 252.233-7001', 'the call to (570) 207-5720, and all parties', 'cases 226-2011 and', 'tax map No. 14519-010-020', 'https://ecode360.com/MI1063/home', 'No. 4:18-CV-2002', 'Exhibit 8 (MC00413-415)',
        'Pittsburgh, PA 15219 Allegheny County Jail', 'Grievance # 694670',
        'SCI Forest P.O. Box 945 Marienville, PA 16239', 'Clerk, P.O. Box 1148 Scranton, PA 18501', 'the State House of Delegates, 139 S. Ct. at 1952', 'Act 44 Plan FY2018']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
t = 'were inmates Jane Roe 99999-120 and John Roe 99999-057.'
assert len(D.private(t)) == 2, D.private(t)
# the whole address goes, not the number alone
for t in ('cc: Jane Roe 9999 Example Church Rd. Latrobe, PA 15650', 'resides at 9999 ½ Example Street in'):
    s, e, _ = D.private(t)[0]
    assert 'xample' not in t[:s] + t[e:], (t, D.private(t))
print('ok')
