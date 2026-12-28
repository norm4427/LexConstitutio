"""Private details in the Northern District of California's opinions (scripts/district_courts.py --court cand). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'cand']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['She lives at 55 Via Verde, San Mateo', 'officers searched 1299 El Camino Real, Apt 4', 'his home at 400 Example Way in Oakland', 'evicted from 88 EXAMPLE COURT', 'his residence, 9001 Highway 9, Felton',
       'JOHN ROE, K-12345, Plaintiff', 'Richard Roe (AB1234), a prisoner', 'CDCR No. V-54321', 'inmate booking number 201200345',
       'RICHARD ROE, ABC123, Case No. 25-cv-00001', 'JOHN ROE, #0123456, Case No. 23-cv-00001', 'inmates John Roe #ZZ1234 and', 'his residence, 4540 19 Example Avenue, San Jose']
KEEP = ['United States Courthouse, 450 Golden Gate Avenue, San Francisco', 'the Hall of Justice at 850 Bryant Street', 'filed 12 Los Angeles cases', 'Form (CV-1234 is a docket)', 'Exhibit K-12345 shows',
        'claims against 5 Alameda County officers', '12 THE COURT: Okay', '18 California Highway Patrol officers', 'call the Legal Help Center at 415-782-8982 or fedpro@sfbar.org', 'currently detained at 630 Sansome Street in San Francisco',
        'Dkt. No. 40, Case No. 21-cv-00001', '78 F.Supp.3d 1051, 1073, Case No. C-12-MD-2330', 'Rules Violation Report #6835346']
assert D.private('his home at 4540 19 Example Avenue')[0][0] == 12
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
print('ok')
