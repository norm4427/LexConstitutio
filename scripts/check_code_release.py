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


def check_historical_text(k, sec, status):
    # The history-first ODT entries can look complete even if the first
    # article has been skipped or the following annotations have been included.
    paragraphs = {'ms3/3-7-1': 78, 'ms47/47-7-71': 16, 'ms49/49-21-1': 44, 'ms83/83-69-1': 166}
    if k in paragraphs:
        rows = [b[2] for b in sec['b']]
        assert len(rows) == paragraphs[k] and not status and not sec.get('st'), k
        assert not any(s in ('Annotations', 'History', 'Text') or s.startswith('HISTORY:') for s in rows), k
    elif k == 'ms93/93-25-303':
        assert [b[1] for b in sec['b']] == ['', '1', '2'] and not status, k
        assert 'SB2301SG.htm' in sec['src'], k
    elif k == 'tn67/67-3-1004':
        assert status == sec['st'] == 'repealed' and len(sec['b']) == 1, k
    elif k == 'ri19/19-14.4-5.1':
        assert not status and 'October 14, 2026' in sec['h'], k
        assert 'January 1, 2027' in sec['editionNote'] and sec['versions'][0]['st'] == 'repealed', k
    elif k == 'ri11/11-1-2':
        assert 'until July 1, 2027' in sec['h'] and 'July 1, 2027' in sec['versions'][0]['h'], k
    elif k == 'ri2/2-7-3':
        assert any(b[2].startswith('<table class="usc-statute-table">') for b in sec['b']), k
    elif k == 'ks32/32-1438':
        assert not status and 'until January 1, 2027' in sec['h'], k
        assert sec['versions'][0]['st'] == 'repealed', k
    elif k == 'ks84/84-4a-105':
        assert sec['h'] == 'Other definitions' and sec['b'][1][1] == 'a/1', k
        assert '<table class="usc-statute-table">' in str(sec['b']), k


def main():
    states = load_js(DATA / 'states.js')
    for title in states['ks']['titles']:
        outline = load_js(DATA / ('t' + title['t'] + '.js'))
        keys = {row[0] for row in leaves(outline['tree'])}
        for alias, key in outline.get('aliases', {}).items():
            assert key in keys and alias not in keys and alias.split('-')[0] == title['num'], (alias, key)
        if title['t'] == 'ks9':
            assert outline['aliases']['9-599'] == outline['aliases']['9-5,100'] == '9-598'
    citations = counts(DATA / 'cc.js')
    pending = {key for key in citations if key[:2] in states}
    examples = {'sd24/24-4-7': 'Inmate labor may be used', 'vt26/661': 'Licenses and registrations',
                'vt24appendix/1/101': 'City of Barre', 'de12/2901': 'Estate Tax Apportionment Act',
                'co1/1-1-101': 'Uniform Election Code', 'ga16/16-5-1': 'malice',
                'ar5/5-1-101': 'Arkansas Criminal Code', 'tn1/1-1-101': 'Tennessee code commission',
                'ms1/1-1-101': 'compilation',
                'id44/44-2801': 'Portable Benefit Plan Act',
                'ri12/12-34-1': 'Protect Our Courts Act',
                'ri6a/6A-9-102': 'Chapter 9 definitions',
                'ri40.1/40.1-5.5-1': 'Oversight of Artificial Intelligence',
                'ri7/7-16.1-101': 'Uniform Limited Liability Company Act',
                'ri19/19-14.4-5.1': 'A check casher may defer',
                'ri11/11-1-2': 'more than one year',
                'ri2/2-7-3': 'Total Nitrogen',
                'ks8/8-1,228': 'pheasants forever',
                'ks16a/16a-1-101': 'uniform consumer credit code',
                'ks32/32-1438': 'For taxable years commencing',
                'ks67/67-1102': 'are declared severable',
                'ks84/84-4a-105': 'Authorized account',
                'ks84/84-8-102': 'Adverse claim',
                'id44/44-2802': 'Unemployment insurance',
                'id44/44-2803': 'opt-out of such withholdings',
                'id44/44-2804': 'applicable tax year',
                'id66/66-337': '18-214. Commitment of acquitted defendant',
                'ms3/3-7-1': 'held for naught',
                'ms47/47-7-71': 'uniform act for out-of-state parolee supervision',
                'ms49/49-21-1': 'Interstate Environmental Compact',
                'ms83/83-69-1': 'Interstate Insurance Product Regulation Compact',
                'ms93/93-25-303': 'support guidelines of this state',
                'tn67/67-3-1004': 'Repealed by Acts 2017, ch. 181, § 24',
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
            if t == 'id66':
                assert all(k != '18-214' for k, *_ in ordered)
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
                        check_historical_text(k, sec, refs[key][0])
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
