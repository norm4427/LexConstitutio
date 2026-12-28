"""Where scholars disagree: the build refuses anything it can't tie to an article's own text.
   Run: python tests/test_scholar_debates.py"""
import copy, json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_scholar_debates as B

src = json.load(open(os.path.join(ROOT, 'data', 'scholar_debates.json'), encoding='utf-8'))
data, errs = B.build(copy.deepcopy(src))
assert not errs, errs[:5]

# the published files are what the source builds
for name, g in (('scholar-debates', 'SCHOLAR_DEBATES'),):
    s = open(os.path.join(ROOT, 'docs', 'data', name + '.js'), encoding='utf-8').read()
    assert json.loads(s[s.index('{'):s.rindex('}') + 1]) == json.loads(json.dumps(data)), name + '.js is stale: run scripts/build_scholar_debates.py'


def broken(change, what):
    s = copy.deepcopy(src)
    change(s['debates'][0])
    assert B.build(s)[1], 'the build let through ' + what


def quote(d):
    q = d['pos'][0]['works'][0]['q'][0]
    w = q['t'].split(' ')
    q['t'] = ' '.join(w[:3] + ['not'] + w[3:])


broken(quote, 'a quotation with a word added')
broken(lambda d: d['pos'][0]['works'][0]['q'][0].update(p=0), 'a quotation from another paragraph')
broken(lambda d: d['pos'][0]['works'][0].update(a='hlr-1'), 'an article whose license is not on file')
broken(lambda d: d['pos'][0]['works'][0].update(q=[]), 'a position with no quotation')
broken(lambda d: d.update(pos=d['pos'][:1]), 'a question with one side')
broken(lambda d: d['doctrines'].append('no-such-doctrine'), 'an unknown doctrine')
broken(lambda d: d['cases'].append('9999/1'), 'an unknown case')
print('scholar debates: %d questions, build and refusals ok' % len(data['d']))
