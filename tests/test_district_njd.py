"""Private details in the District of New Jersey's opinions (scripts/district_courts.py --court njd). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'njd']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['JOHN ROE\n12 EXAMPLE PLACE\nTRENTON, NJ 08699\nAppearing pro se', 'JANE ROE 1299 EXAMPLE HIGHWAY EXAMPLE HEIGHTS, NJ 08099\nAppearing pro se.', 'RICHARD ROE, 399 E. EXAMPLE STREET ELMIRA, NY 14999\nPlaintiff, pro se',
       'JANE ROE\n99 EXAMPLE AVE\nBRIDGETON, NEW JERSEY 08399\nPro se Plaintiff', 'John Roe, No. 999999-C/999998 New Jersey State Prison P.O. Box 861', 'John Roe 999999/999998-B South Woods State Prison', 'Richard Roe 000999999C South Woods State Prison',
       'JOHN ROE, 999999 Atlantic County Jail', 'John Roe 4999999 Camden County Correctional Facility', 'John Roe 17999999 Otisville Federal Correctional Institution', 'John Roe, No. 99999-037 F.C.I. Seagoville', 'Richard Roe 99999-054 Fairton FCI',
       'SBI No. 999999C', 'the plaintiffs’ home at 599 Examples, which was damaged', 'Jane Roe 199 Beach 199th Street Apartment 1', 'she lives at 499 Example Street, Roselle', 'call him at (973) 555-0100', 'he was born on March 3, 1980']
KEEP = ['United States Courthouse, 402 East State Street, Trenton, NJ 08608', '50 Walnut Street, Newark, NJ 07101', '4th & Cooper Streets', '970 Broad Street, Newark, New Jersey 07102', 'South Woods State Prison 215 South Burlington Road Bridgeton, NJ 08302', 'the prison at 215 Burlington Road South',
        'ROBERT ROE 3000 EXAMPLE WAY SUITE 299 MOUNT LAUREL, NJ 08099\nAppearing pro se', 'Tellez v. Warden, 318 F.3d 575, 580-81 Gd Cir. 2003)', 'Trans ID: LCV2099999999', 'EEOC Charge # 1799999', 'Byproduct Material License No. 29-99999-02', 'a USM-S-285 service form',
        'chambers at 973-645-9999', '21 Okl. St. § 97', 'under 4 Comp. St. N. J. 1910', '110 Stat. 30009-546', 'the 2018 Asbury Park Press article', 'In re Card, No. 24-9999, 2025 WL 2017284', 'the 12 East Jersey cases']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
print('ok')
