"""Private details in the Northern District of California's opinions (scripts/district_courts.py --court cand). Invented examples."""
import os, sys
sys.argv = ['x', '--court', 'cand']
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import district_courts as D  # noqa: E402

OUT = ['She lives at 55 Via Verde, San Mateo', 'officers searched 1299 El Camino Real, Apt 4', 'his home at 400 Example Way in Oakland', 'evicted from 88 EXAMPLE COURT', 'his residence, 9001 Highway 9, Felton',
       'JOHN ROE, K-12345, Plaintiff', 'Richard Roe (AB1234), a prisoner', 'CDCR No. V-54321', 'inmate booking number 201200345']
KEEP = ['United States Courthouse, 450 Golden Gate Avenue, San Francisco', 'the Hall of Justice at 850 Bryant Street', 'filed 12 Los Angeles cases', 'Form (CV-1234 is a docket)', 'Exhibit K-12345 shows']
for t in OUT:
    assert D.private(t), t
for t in KEEP:
    assert not D.private(t), (t, D.private(t))
print('ok')
