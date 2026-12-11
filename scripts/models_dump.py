"""Development run of build_models.py that does NOT write docs/data/models.js.

Runs the full build (or --reuse of the cached per-justice predictions) and saves, under data/raw/models_dev/:
  split_arrays.npz  the arrays the vote-split step uses (per-justice probabilities, leans, salience features, votes,
                    terms, case ids) for the validation and test terms (LC_SPLIT_DUMP in build_models.py);
  cases.pkl         the case table (one row per argued case since 1946, with the text used by the classifiers).
Used by scripts/unanimity_model.py (prediction text features, PLANS/prediction-text-features.md).
Run from the repo root:  python scripts/models_dump.py [--reuse]
"""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join('data', 'raw', 'models_dev')
os.makedirs(OUT, exist_ok=True)
os.environ['LC_SPLIT_DUMP'] = os.path.join(OUT, 'split_arrays.npz')
import build_models as B
if '--val-from' in sys.argv:       # longer validation span for development (e.g. --val-from 2010); never for the site
    B.VAL = list(range(int(sys.argv[sys.argv.index('--val-from') + 1]), 2022))
    B.STAGE = os.path.join(OUT, 'stage_val%d.pkl' % B.VAL[0])
    os.environ['LC_SPLIT_DUMP'] = os.path.join(OUT, 'split_arrays_val%d.npz' % B.VAL[0])

_bf = B.build_frames


def build_frames():
    r = _bf()
    C = r[1]
    with open(os.path.join(OUT, 'cases.pkl'), 'wb') as fh:
        pickle.dump(C.drop(columns=[c for c in C.columns if c.startswith('_')]), fh)
    print('saved case table', len(C), flush=True)
    return r


class _Zero:
    def __truediv__(self, o):
        return 0.0


B.build_frames = build_frames
B.write_js = lambda *a, **k: (print('models.js NOT written (development run)', flush=True), _Zero())[1]

if __name__ == '__main__':
    B.main()
