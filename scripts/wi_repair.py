"""Repairs the reader's Wisconsin Statutes and Constitution (#/code/wi) in place on R2 (Dec 2026).

The first build took one letter too many into the label of numbered items ("1. T The circuit court"), kept the end of titles that
close with a parenthesis or quotation mark at the head of the text ("). In this chapter:"), and left headings in capitals broken
at line ends ("NOTICE OF AP- PEAL"). build_state_codes.py no longer does any of these, but the source site can't be reached
from GitHub, so this puts the published text through the corrected steps.

    python scripts/wi_repair.py --check     # what would change, with samples
    python scripts/wi_repair.py --upload    # replace the files that change (needs the R2 keys; GitHub: workflow "Wisconsin statutes repair")

Safe to run again: repaired text comes out unchanged. A Wisconsin build with today's scripts doesn't need it.
Test: tests/test_wisconsin_labels.py
"""
import collections
import concurrent.futures
import gzip
import html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_state_codes as B   # noqa: E402
from cons_rights import R2, get, read_js   # noqa: E402

LABEL = re.compile(r'<b class="usc-num">((?:\d{1,2}[a-z]{0,2}|[a-z]{1,2})\.|\([A-Z]{1,2}\)) (?:&#?\w+;|[^<])</b>')
CAPS = re.compile(r'\b[A-Z]+-(?= [A-Z]+\b)')
TAIL = re.compile(r'^[)\]”’]+(?:\.\s*|\s+|$)')


def plain(h):
    return html.unescape(re.sub(r'<[^>]+>', '', LABEL.sub(r'<b class="usc-num">\1</b>', h)))


def caps(t):
    """Joins words in capitals that a line end had split."""
    out, at = '', 0
    for m in CAPS.finditer(t):
        out += t[at:m.end()]
        rest = t[m.end() + 1:]
        joined = B.wi_caps_join(out, rest)
        if joined:
            out, at = joined[:len(joined) - len(rest)], m.end() + 1
        else:
            at = m.end()
    return out + t[at:]


def section(sec, have):
    """The section with its text put through the corrected steps."""
    old = sec.get('b')
    if not old:
        return sec
    texts = [plain(b[2]) for b in old]
    texts[0] = TAIL.sub('', texts[0])
    new = B.wi_blocks([caps(t) for t in texts])
    for b in new:
        b[2] = B.wi_link(b[2], have)
    out = {**sec, 'b': new}
    if not new:
        del out['b']
    return out


def leaves(nodes):
    for n in nodes:
        if isinstance(n[3], list):
            yield from leaves(n[3])
        else:
            yield n


def main():
    stamp = int(time.time())
    states = json.loads(get(f'{R2}data/states.js?x={stamp}').split('=', 1)[1].rstrip().rstrip(';'))
    titles = [t['t'] for t in states['wi']['titles']]
    with concurrent.futures.ThreadPoolExecutor(16) as ex:
        trees = dict(zip(titles, ex.map(lambda t: read_js(get(f'{R2}data/t{t}.js?x={stamp}')), titles)))
        files = sorted({(t, str(n[3])) for t in titles for n in leaves(trees[t]['tree'])})
        shards = dict(zip(files, ex.map(lambda f: read_js(get(f'{R2}text/{f[0]}/{f[1]}.js?x={stamp}')), files)))
    have = {n[0]: t for t in titles if t != 'wicons' for n in leaves(trees[t]['tree'])}
    words = collections.Counter()
    hyph = collections.Counter()
    for d in shards.values():
        for sec in d.values():
            for b in sec.get('b', []):
                t = plain(b[2]).lower()
                words.update(re.findall(r'[a-z]+', t))
                hyph.update(re.findall(r'[a-z]+-[a-z]+', t))
    B.WI_VOCAB['plain'], B.WI_VOCAB['hyph'] = words, hyph

    changed, count, samples = {}, collections.Counter(), []
    for f, d in shards.items():
        new = {k: section(s, have) for k, s in d.items()}
        for k, s in d.items():
            if new[k] != s:
                count['sections'] += 1
                count['labels'] += sum(len(LABEL.findall(b[2])) for b in s['b'])
                if count['sections'] % 900 == 1:
                    samples.append((k, s['b'][:3], new[k].get('b', [])[:3]))
        if new != d:
            changed[f] = new
    print(f'{len(shards)} files read, {len(changed)} change; {count["sections"]} sections, {count["labels"]} labels')
    for s in samples:
        print(*s, sep='\n   ')
    if '--upload' not in sys.argv:
        return shards, changed
    import boto3
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')

    def put(item):
        (t, i), d = item
        body = f'window.USC_S=window.USC_S||{{}};window.USC_S["{t}/{i}"]=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';'
        s3.put_object(Bucket='statutes', Key=f'usc/text/{t}/{i}.js', Body=gzip.compress(body.encode(), 9, mtime=0),
                      ContentEncoding='gzip', ContentType='application/javascript; charset=utf-8')
    with concurrent.futures.ThreadPoolExecutor(16) as ex:
        list(ex.map(put, changed.items()))
    print(f'uploaded {len(changed)} files')


if __name__ == '__main__':
    main()
