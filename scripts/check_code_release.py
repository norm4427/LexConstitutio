"""Offline consistency checks for state readers, printed variants and citation files.

Run from the project root after a statute and citation build.
"""
import collections
import json
from pathlib import Path
from build_usc_cites import cite_path, load_js

DATA = Path('docs/data/usc')
RAW = Path('data/raw/uscode')


def leaves(rows):
    for row in rows:
        if isinstance(row[3], list):
            yield from leaves(row[3])
        else:
            yield row


def counts(path):
    return json.JSONDecoder().raw_decode(path.read_text(encoding='utf8').split('window.USC_CC=', 1)[1])[0]


def main():
    states = load_js(DATA / 'states.js')
    citations = counts(DATA / 'cc.js')
    pending = {key for key in citations if key[:2] in states}
    examples = {'sd24/24-4-7': 'Inmate labor may be used', 'vt26/661': 'Licenses and registrations',
                'vt24appendix/1/101': 'City of Barre', 'de12/2901': 'Estate Tax Apportionment Act',
                'co1/1-1-101': 'Uniform Election Code', 'ga16/16-5-1': 'malice',
                'ar5/5-1-101': 'Arkansas Criminal Code', 'tn1/1-1-101': 'Tennessee code commission',
                'ms1/1-1-101': 'compilation',
                'nj34/34:1A-53.6': 'New Jersey Film Trail',
                'nj18a/18A:62-56': 'baccalaureate',
                'nj18a/18A:73-25a': 'Task Force on New Jersey History',
                'nj14/14:8-22(1)': 'manufacturing company',
                'njapp.a/App.A:11-6': 'Commissioner of Labor and Industry',
                'ar10/10-2-221': 'Each house shall control',
                'ar26/26-37-109': 'A county collector may charge',
                'tn10/10-1-103': 'state library system shall consist',
                'ms47/47-1-55': 'In the case of a jail'}
    for st, state in states.items():
        totals = collections.Counter()
        for entry in state['titles']:
            t = entry['t']
            outline = load_js(DATA / f't{t}.js')
            assert t == outline['t']
            ordered = list(leaves(outline['tree']))
            assert len(ordered) == entry['n'], t
            # A repealed entry can be indexed under multiple headings (Minn. 136.13).
            # They must point to the same shard. Live keys must be unique.
            refs = {}
            aliases = set()
            for key, _, status, ix in ordered:
                if key in refs:
                    assert status and refs[key] == (status, ix), (t, key)
                    aliases.add(key)
                refs[key] = (status, ix)
            shards = collections.defaultdict(set)
            for key, _, _, ix in ordered:
                shards[ix].add(key)
            for ix, expected in shards.items():
                data = load_js(RAW / 'shards' / t / f'{ix}.js')
                # The original repealed stub may also be retained in an earlier shard.
                redundant = {k for k in aliases & data.keys() if data[k].get('st') == refs[k][0]}
                assert expected <= data.keys() <= expected | redundant, (t, ix, list(expected ^ set(data))[:3])
                for key in expected:
                    sec = data[key]
                    k = t + '/' + key
                    totals['sections'] += 1
                    if k in examples:
                        assert examples.pop(k).lower() in str(sec['b']).lower(), k
                    totals['alternatives'] += len(sec.get('versions', []))
                    if sec.get('st') == 'text unavailable':
                        totals['unavailable'] += 1
                    if k in pending:
                        path = Path(cite_path(t, key))
                        record = load_js(path)
                        assert len(record['rows']) == sum(citations[k]), k
                        for i in range(1, record['chunks']):
                            assert Path(cite_path(t, key, i)).is_file(), (t, key, i)
                        pending.remove(k)
                        totals['cited'] += 1
        print(st, dict(totals), flush=True)
    assert not examples, examples
    assert not pending, (len(pending), sorted(pending)[:10])
    print('Verified', len(states), 'jurisdictions')


if __name__ == '__main__':
    main()
