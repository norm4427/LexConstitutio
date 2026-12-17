"""Offline consistency checks for state readers, printed variants and citation files.

Run from the project root after a statute and citation build.
"""
import collections
import json
from pathlib import Path
from build_usc_cites import TQ_RE, cite_path, load_js, tq_scan, tq_title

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
    elif k == 'ma2/61':
        assert 'Volleyball' in str(sec['versions'][0]['b']) and '206 of 2014' in sec['editionNote']
    elif k == 'ma6/17':
        assert sec['editionNote'] == 'Effective January 1, 2026.' and 'Before' in sec['versions'][0]['editionNote']
    elif k == 'ma23k/7':
        assert sec['editionNote'] == 'Before December 15, 2027.'
    elif k == 'ma12/11I1/2':
        assert 'i' in [b[1] for b in sec['b']] and 'i' not in [b[1] for b in sec['versions'][0]['b']]
    elif k == 'ma149/44E':
        assert '<table ' in str(sec['b'])
    elif k == 'ma6c/49':
        assert status == 'no section'
    elif k in ('ma156d/4.02', 'ma190b/2-302', 'ma6/178F1/2'):
        assert not status and not sec['b'][0][2].startswith(('02.', 'Section '))
    elif k == 'lacc/783':
        assert sec['editionNote'] == 'Effective January 1, 2025.' and 'Before' in sec['versions'][0]['editionNote']
    elif k == 'lachc/1270':
        later = sec['versions'][0]
        assert 'October 1, 2027' in later['editionNote']
        for letter in 'BEF':
            pair = [[b[2] for b in version['b'] if b[1] == letter] for version in (sec, later)]
            assert all(len(part) == 1 for part in pair) and pair[0] != pair[1], k
    elif k == 'laccrp/988':
        assert any('<table ' in b[2] for b in sec['b']), k
    elif k == 'lacc/1095':
        assert not status and 'Louisiana Legislature' in sec['src'], k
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
    elif k == 'vt10appendix/1/10':
        assert '<table class="usc-statute-table">' in str(sec['b']), k
    elif k == 'vt16appendix/23/23-17':
        assert 'Editor’s note' not in str(sec) and 'City elections' not in str(sec), k
    elif k == 'vt16appendix/5/5-5':
        assert status == 'heading only', k
    elif k in ('vt24appendix/3/92', 'vt24appendix/3/330'):
        assert 'until contingency' in sec['h'] and 'January 1, 2031' in sec['versions'][0]['h'], k
    elif k == 'vt24appendix/219/13':
        assert status == 'heading only' and '1886' in sec['src'] and sec['hist'][0][1] == '1886', k
    elif k == 'vt24appendix/151/707':
        assert status == 'earlier edition' and '2031' in sec['editionNote'], k
    elif k == 'vt24appendix/129F/5':
        assert 'a/1' in [b[1] for b in sec['b']] and '24APPENDIX/129F' in sec['src'], k
    elif k == 'vt24appendix/110/1-5':
        assert status == 'repealed' and 'chapter/24APPENDIX/110' in sec['src'], k
    elif k == 'vt10/1395a':
        assert status == 'repealed' and '1395, 1395a' in sec['editionNote'], k
    elif k == 'vt32/7737':
        assert 'July 1, 2027' in sec['editionNote'] and sec['versions'][0]['st'] == 'future change', k
    elif k == 'vt26/661':
        assert 'fullchapter/26/012*' in sec['src'] and sec['versions'][0]['st'] == 'redesignated', k
    elif k == 'vt32/6061':
        assert 'until contingency' in sec['h'] and 'July 1, 2029' in sec['versions'][0]['h'], k
        assert 'fullchapter/32/154*' in sec['versions'][0]['src'], k
    elif k == 'vt3/2822':
        assert '<table class="usc-statute-table">' in str(sec['b']), k
    elif k == 'vt16/201-205':
        assert status == 'repealed' and 'chapter/16/005' in sec['src'], k
    elif k == 'vt18/9700':
        assert status == 'earlier edition' and '2025-session copy' in sec['editionNote'], k
    elif k == 'vt33/5901':
        assert len(sec['versions']) == 2 and 'Contingently enacted' in sec['versions'][1]['h'], k
    elif k == 'vt11/1652':
        assert not status, k
    elif k.startswith(('hi', 'mt')):
        host = 'data.capitol.hawaii.gov' if k.startswith('hi') else 'mca.legmt.gov'
        assert f'https://{host}/' in sec['src'] and sec['hist'], k
        assert 'Rules of Court' not in str(sec['b']) and 'Disclaimer:' not in str(sec['b']), k
        if k == 'hi400/461-10.5':
            assert status == sec['st'] == 'repealed' and 'L 2013, c 184' in sec['src'], k
        if k.startswith('mt35/35-31-'):
            assert 'January 1, 2027' in sec['editionNote'] and 'sosmt.gov/' in sec['src'], k
        if k == 'mt35/35-31-103':
            assert '4/a/ii' in [row[1] for row in sec['b']], k


CASE_STATES = {'ky': 'KRS ', 'mo': 'Mo. Rev. Stat. § ', 'me': '{num} M.R.S. § ',
               'ne': 'Neb. Rev. Stat. § ', 'wy': 'Wyo. Stat. Ann. § '}


def check_state_forms():
    for year in (0, 1929):
        hits = {}
        tq_scan('Louisiana Civil Code, Art. 2315', year, {'lacc/2315': ''}, hits, [])
        assert not hits

    for text, expected, sub in [
        ('Mass. Gen. Laws ch. 266, § 120E ½(a)', 'ma266/120E1/2', 'a'),
        ('Mass. Gen. Laws ch. 92A½, § 1', 'ma92a12/1', ''),
        ('Mass. Gen. Laws ch. 118E, § 10H1/2', 'ma118e/10H.5', ''),
        ('M.G.L. c. 6, § 178F3/4', 'ma6/178F3/4', ''),
        ('M.G.L. c. 190B, § 3–1001', 'ma190b/3-1001', ''),
        ('LA. CIV. CODE art. 3462', 'lacc/3462', ''),
        ('La. C.C. art. 2315(A)', 'lacc/2315', 'A'),
        ('Louisiana Code of Civil Procedure article 966(A)(1)', 'laccp/966', 'A/1'),
        ('La. C.Cr.P. art. 930.8', 'laccrp/930.8', ''),
        ('La. Code Evid. art. 404', 'lace/404', ''),
        ('La. Ch.C. art. 101', 'lachc/101', ''),
        ('Ky. Rev. Stat. Ann. § 189A.010(1)(a)', 'kyxvi/189A.010', '1/a'),
        ('Me. Rev. Stat. Ann., tit. 17-A, § 207(1)(A)', 'me17a/207', '1/A'),
        ('17-A M.R.S.A. § 207-A', 'me17a/207-A', ''),
        ('Mo. Rev. Stat. § 571.030.1(1)', 'moxxxviii/571.030', '1/1'),
        ('§ 571.030.1(1), RSMo', 'moxxxviii/571.030', '1/1'),
        ('Neb.Rev.Stat. § 30-24,117(b)', 'ne30/30-24,117', 'b'),
        ('Wyo. Stat. Ann. § 6–8–104(b)', 'wy6/6-8-104', 'b'),
    ]:
        hits = {}
        tq_scan(text, 2026, {expected: ''}, hits, [])
        assert list(hits) == [expected] and hits[expected][:2] == [1, {sub} if sub else set()], text
    for text, expected in [
        ('17-A M.R.S. §§ 207, 208', {'me17a/207', 'me17a/208'}),
        ('Neb. Rev. Stat. §§ 30-24,117(b), 28-105', {'ne30/30-24,117', 'ne28/28-105'}),
        ('17-A M.R.S. § 207, 2010', {'me17a/207'}),
        ('§ 571.030.1(1)', set()),
        ('Mass. Gen. Laws ch. 93A, § 2.3,4', set()),
        ('Mass. Gen. Laws ch. 266, § 120E½', set()),
        ('C.C. art. 2315', set()),
        ('La. Const. art. 2315', set()),
        ('La. Code Civ. Proc. art. 2315', set()),
        ('La. Civ. Code art. 2315.1', set()),
        ('28 U.S.C. § 105', set()),
        ('KRS 189A.010-99', set()),
    ]:
        hits = {}
        keys = expected | {'ma266/120E', 'ma93a/4', 'lacc/2315', 'me17a/2010', 'moxxxviii/571.030', 'ne28/28-105', 'kyxvi/189A.010'}
        tq_scan(text, 2026, dict.fromkeys(keys), hits, [])
        assert set(hits) == expected, (text, hits)


def check_case_links(k, record, inverse):
    # The saved excerpt should reproduce the match. Each reference should
    # also lead back to this section from the correct court and year.
    for row, snippet in zip(record['rows'], record['sn']):
        hits = {}
        tq_scan(snippet, int(row[2][:4] or 0), {k: ''}, hits, [])
        assert k in hits, (k, row[:2])
    for court, case, date, _, _, count, *_ in record['rows']:
        group = 'sc-' + case.split('/')[0] if court == 'sc' else f'{court}-{date[:4]}'
        if group not in inverse:
            inverse[group] = load_js(RAW / 'bycase' / f'{group}.js')
        assert [k, count] in inverse[group][str(case)], (k, case)


def main():
    check_state_forms()
    inverse = {}
    states = load_js(DATA / 'states.js')
    for text, expected in [('Hawai‘i Revised Statutes section 205-4.5', 'hi200/205-4.5'),
                           ('H.R.S. § 291C-130.5', 'hi200/291C-130.5'),
                           ('M.C.A. § 30-2A-404(1)', 'mt30/30-2A-404'),
                           ('Montana Code § 30-4A-404', 'mt30/30-4A-404')]:
        hits = {}
        tq_scan(text, 2026, {expected: ''}, hits, [])
        assert list(hits) == [expected], text
    for text, key in [('H.R. 586-11', 'hi500/586-11'), ('Mont. Code §§ 50-46.301', 'mt50/50-46-301')]:
        hits = {}
        tq_scan(text, 2026, {key: ''}, hits, [])
        assert not hits, text
    for title in states['ks']['titles']:
        outline = load_js(DATA / ('t' + title['t'] + '.js'))
        keys = {row[0] for row in leaves(outline['tree'])}
        for alias, key in outline.get('aliases', {}).items():
            assert key in keys and alias not in keys and alias.split('-')[0] == title['num'], (alias, key)
        if title['t'] == 'ks9':
            assert outline['aliases']['9-599'] == outline['aliases']['9-5,100'] == '9-598'
    citations = counts(DATA / 'cc.js')
    pending = {key for key in citations if key[:2] in states}
    examples = {'ma2/61': 'official groundhog', 'ma6/17': 'The armory commission',
                'ma12/11I1/2': 'attorney general', 'ma23k/7': 'shall administer',
                'ma6c/49': 'There is no', 'ma149/44E': 'Sub-bidder', 'ma190b/2-302': 'Omitted Children',
                'ma156d/4.02': 'RESERVED NAME', 'ma6/178F1/2': 'An incarcerated',
                'ma272/95': '2½ years', 'ma96/11A': 'D²',
                'lacc/2315': 'Every act whatever', 'laccp/966': 'A party may move',
                'laccrp/930.8': 'No application for post conviction relief', 'lace/404': 'Character evidence',
                'lachc/101': 'The people of Louisiana', 'lacc/783': 'Doubt as to the existence',
                'lachc/1270': 'Adoption is based', 'laccrp/988': 'STATE OF LOUISIANA',
                'lacc/1095': 'A succession is called vacant',
                'sd24/24-4-7': 'Inmate labor may be used', 'vt26/661': 'Licenses and registrations',
                'vt10/1395a': 'Licenses. The Dep', 'vt32/7737': 'When the Commissioner',
                'vt1/379': 'Vermont Libraries Day', 'vt3/2822': 'The Secretary',
                'vt11/1652': 'reserve the exclusive use', 'vt16/201-205': 'Repealed',
                'vt16/1692': 'Except for a substitute teacher', 'vt18/9700': 'fundamental right',
                'vt32/6061': 'As used in this chapter', 'vt33/5901': 'purpose and policy of the party states',
                'vt10appendix/1/10': 'This rule is adopted', 'vt10appendix/1/24': 'Repealed',
                'vt16appendix/23/23-17': 'The School District Treasurer shall',
                'vt16appendix/5/5-5': 'heading without provision text',
                'vt24appendix/3/92': 'Board of Tax Appeals', 'vt24appendix/3/330': 'Board of Tax Appeals',
                'vt24appendix/3/374': 'Office of Racial Equity', 'vt24appendix/110/1-5': 'Repealed',
                'vt24appendix/129F/5': 'Any elected Town officer', 'vt24appendix/151/707': 'A person aggrieved',
                'vt24appendix/219/13': 'heading without provision text',
                'vt24appendix/171/21': 'professionally qualified assessors',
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
                'hi200/291C-106': 'Mauna Kea county park entrance',
                'hi200/291C-130.5': 'equipped with dangerous wheels',
                'hi300/342H-11': 'Hawaii rules of civil procedure',
                'hi400/461-10.5': 'REPEALED.',
                'mt30/30-2A-404': 'If without fault of the lessee',
                'mt30/30-4A-404': 'Subject to 30-4A-211(5)',
                'mt30/30-9A-404': 'Unless an account debtor',
                'mt35/35-31-101': 'Montana Plan Act',
                'mt35/35-31-102': 'people of the state of Montana',
                'mt35/35-31-103': 'Artificial-person powers',
                'mt35/35-31-104': 'Except as expressly provided by law',
                'mt35/35-31-105': 'applies to all artificial persons',
                'mt35/35-31-106': 'An act by an artificial person',
                'mt35/35-31-107': 'perpetual duration',
                'mt35/35-31-108': 'secretary of state shall adopt',
                'mt35/35-31-109': 'powers of an artificial person',
                'mt35/35-31-110': 'articles of incorporation',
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
            if st in CASE_STATES and not t.endswith('cons'):
                pattern = TQ_RE[st]['full']
                prefix = CASE_STATES[st].format(num=entry['num'])
                for key, *_ in ordered:
                    m = pattern.fullmatch(prefix + key)
                    assert m and m['k'] == key and tq_title(st, m) == t, (t, key)
            assert len(ordered) == entry['n'], t
            if t.startswith('vt') and t.endswith('appendix'):
                keys = {k for k, *_ in ordered}
                assert all('/' in k for k in keys)
                for alias, key in outline.get('aliases', {}).items():
                    assert key in keys and alias not in keys and alias.split('/')[0] == key.split('/')[0]
                if t == 'vt24appendix':
                    assert outline['aliases']['3/3-92'] == '3/92'
                    assert sum(status == 'earlier edition' for _, _, status, _ in ordered) == 40
            articles = st == 'la' and entry.get('art')
            if articles:
                assert not {'laccp/1067', 'laccrp/1021'}.intersection(t + '/' + row[0] for row in ordered)
            if st == 'ma' and not t.endswith('cons'):
                if t == 'ma92a12':
                    assert '/Chapter92A1~2/' in entry['sec']
                if t == 'ma6':
                    assert entry['secKeys']['178F1/2'] == '178F1~2'
                for key, *_ in ordered:
                    if ',' in key:  # combined notices are lists in ordinary citations
                        continue
                    m = TQ_RE['ma']['full'].fullmatch(entry['cite'] + ' § ' + key)
                    assert m and m['k'] == key and tq_title('ma', m) == t, (t, key)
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
                    if st in ('hi', 'mt') and not t.endswith('cons'):
                        prefix = 'HRS § ' if st == 'hi' else 'MCA '
                        match = TQ_RE[st]['full'].fullmatch(prefix + key)
                        assert match and match['k'] == key and tq_title(st, match) == t, k
                    totals['sections'] += 1
                    if k in examples:
                        assert examples.pop(k).lower() in str(sec['b']).lower(), k
                        check_historical_text(k, sec, refs[key][0])
                    totals['alternatives'] += len(sec.get('versions', []))
                    if sec.get('st') == 'text unavailable':
                        totals['unavailable'] += 1
                    if articles:
                        hits = {}
                        tq_scan(entry['cite'] + ' art. ' + key, 2026, {k: ''}, hits, [])
                        assert list(hits) == [k] and 'https://legis.la.gov/Legis/Law.aspx?d=' in sec['src'], k
                    if k in pending:
                        path = Path(cite_path(t, key))
                        record = load_js(path)
                        assert len(record['rows']) == sum(citations[k]), k
                        if st in CASE_STATES or articles:
                            check_case_links(k, record, inverse)
                        for i in range(1, record['chunks']):
                            assert Path(cite_path(t, key, i)).is_file(), (t, key, i)
                        pending.remove(k)
                        totals['cited'] += 1
        if st in CASE_STATES:
            assert totals['cited'], f'Missing case index for {st}'
        print(st, dict(totals), flush=True)
    assert not examples, examples
    assert not pending, (len(pending), sorted(pending)[:10])
    print('Verified', len(states), 'jurisdictions')


if __name__ == '__main__':
    main()
