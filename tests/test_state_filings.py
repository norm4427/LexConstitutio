"""python tests/test_state_filings.py: parties' papers listed in scripts/state_filings*.txt are nowhere among the state decisions"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import state_filings as S  # noqa: E402

assert len(S.SHOWN) > 3000 and len(S.IDS) > 25000 and all(re.fullmatch(r'[a-z]+/\d{4}/\d+', x) for x in S.SHOWN)
assert S.is_filing('nd', '4731969') and not S.is_filing('txapp', '4280681')
assert S.keep(['a', 3, [['Tex.', 2015, 'x', '', S.SHOWN[0].split('/')[2]], ['Tex.', 2016, 'y', '', '1']]]) == ['a', 2, [['Tex.', 2016, 'y', '', '1']]]
bad = []
for f, rx in (('state-court-index', r'"i":"(\d+)"'), ('state-court-moved', r'"\d{4}/(\d+)"'), ('state-cites', r'/\d{4}/(\d+)"'),
              ('described', r'"(\d+)"\]'), ('described-cir', r'"(\d+)"\]'), ('older/r', r'"(\d+)"\]'), ('points', r'"(\d+)"\]'), ('points-cir', r'"(\d+)"\]'),
              ('state-const/tx', r'\["(\d{5,9})","\d{4}-'), ('state-const/nd', r'\["(\d{5,9})","\d{4}-'),
              ('sts', r'\["[a-z]+",\d{4},"(\d+)"'), ('state-treat', r'"(\d{6,})"')):
    for p in glob.glob(os.path.join(ROOT, 'site-data', f, '*.js')):
        st = os.path.basename(p).split('-')[0].split('.')[0]
        with open(p, encoding='utf-8') as h:
            for i in re.findall(rx, h.read()):
                if i in S.IDS and (f not in ('state-court-index', 'state-court-moved') or S.is_filing(st, i)):
                    bad.append((f, st, i))
print(len(bad), 'filings left', bad[:8])
sys.exit(bool(bad))
