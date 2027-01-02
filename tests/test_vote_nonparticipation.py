"""Offline tests for the R2 opinion review. No published data changes."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import case_lookup
import vote_fixes as vf

BASE = 'https://opinions.lexconstitutio.com/scotus/op/'
IDS = ['1991/1', '1991/2']
VOTES = {'j': [['Clarence Thomas'], ['Sandra Day O\'Connor']],
         'c': {IDS[0]: [1, 1, [[0, 1]], [[1, 3]]]}}


def opinion(cid):
    ops = [{'k': 'majority', 'p': [['Justice THOMAS and Justice O’Connor', [], [], [], [], 0],
                                   'took NO part in this decision.']},
           {'k': 'dissent', 'p': ['The Chief Justice took no part.']}]
    return ('window.OPINIONS=window.OPINIONS||{};window.OPINIONS[' + json.dumps(cid) + ']='
            + json.dumps({'ops': ops}) + ';').encode()


class Nonparticipation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name) / 'data/raw/op_lookup'
        files = {'op-index.js': {'r2': IDS, 'ids': ['1991/3'], 'base': BASE}, 'votes.js': VOTES}
        self.files = files

        def patched(p):
            self.addCleanup(p.stop)
            return p.start()

        patched(patch.object(vf, 'ROOT', tmp.name))
        patched(patch.object(case_lookup, 'KEEP', str(self.cache)))
        patched(patch.object(case_lookup, 'load', side_effect=files.__getitem__))
        self.fetch = patched(patch('urllib.request.build_opener')).return_value.open
        self.sleep = patched(patch('time.sleep'))

    def run_scan(self, limit, **kwargs):
        report, status = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(report), contextlib.redirect_stderr(status):
            vf.scan_r2(limit, **kwargs)
        return [json.loads(line) for line in report.getvalue().splitlines()], status.getvalue()

    def test_cache_only_then_resume(self):
        self.fetch.side_effect = [io.BytesIO(opinion(cid)) for cid in IDS]
        self.assertIn('0/2 scanned', self.run_scan(0)[1])
        self.fetch.assert_not_called()
        rows, status = self.run_scan(1)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['listed_names'], ['Clarence Thomas', "Sandra Day O'Connor"])
        self.assertEqual(rows[0]['vote'], [1, 1])
        self.assertEqual(rows[1]['listed_names'], [])
        self.assertIn('1/2 scanned', status)
        rows, status = self.run_scan(1)
        self.assertEqual(len(rows), 4)
        self.assertIsNone(rows[2]['vote'])
        self.assertIn('2/2 scanned, 1 fetched', status)
        self.assertEqual(self.run_scan(0)[0], rows)
        self.assertEqual([x.args[0].full_url for x in self.fetch.call_args_list],
                         [BASE + '1991_1.js', BASE + '1991_2.js'])
        self.assertEqual([x.args for x in self.sleep.call_args_list], [(1,), (1,)])

    def test_undisclosed_sides_still_check_participation(self):
        votes = {'j': [['Clarence Thomas'], ['Sonia Sotomayor'], ['Elena Kagan']],
                 'c': {IDS[0]: [1, 1, [], [], 0, [0, 1]]}}
        text = 'Justice Thomas and Justice Kagan took no part in this case.'
        hit, = vf.participation_hits(IDS[0], text, votes)
        self.assertEqual(hit['participants'], ['Clarence Thomas', 'Sonia Sotomayor'])
        self.assertEqual(hit['listed_names'], ['Clarence Thomas'])
        self.assertEqual((hit['majority'], hit['dissent']), ([], []))
        self.assertEqual(hit['vote'], [1, 1])

    def test_tie_with_disclosed_sides_and_missing_vote(self):
        text = 'Justice Thomas took no part.'
        hit, = vf.participation_hits(IDS[0], text, VOTES)
        self.assertEqual(hit['participants'], hit['majority'] + hit['dissent'])
        self.assertEqual(hit['listed_names'], ['Clarence Thomas'])
        missing, = vf.participation_hits(IDS[1], text, VOTES)
        self.assertIsNone(missing['vote'])
        self.assertEqual(missing['participants'], [])
        self.assertEqual(missing['listed_names'], [])

    def test_footnote_context_does_not_leak_across_opinions_or_notes(self):
        # A footnote may describe participation in a different case (298 U.S. 617).
        ops = [{'p': ['Justice Thomas took'], 'fn': [['1', [['no part.']]], ['2', ['Justice Thomas']]]},
               {'p': ['no part.'], 'fn': [['3', [['Justice O’Connor took'], ['no part in the earlier case.']]]]}]
        raw = ('window.OPINIONS["1991/1"]=' + json.dumps({'ops': ops}) + ';').encode()
        self.fetch.return_value = io.BytesIO(raw)
        rows, _ = self.run_scan(1)
        hit, = rows
        self.assertEqual((hit['part'], hit['footnote']), (1, '3'))
        self.assertEqual(hit['listed_names'], ["Sandra Day O'Connor"])
        self.assertEqual(hit['passage'], 'Justice O’Connor took no part in the earlier case.')
        self.assertEqual(rows, self.run_scan(0)[0])
        # A footnote about another judgment cannot explain a short lineup.
        rows, status = self.run_scan(0, short_lineups=True)
        self.assertEqual(rows, [hit, {'id': IDS[0], 'vote': [1, 1], 'review': 'short lineup without body match'}])
        self.assertIn('for print review: 1', status)

    def test_short_lineups_are_opt_in_and_require_recorded_votes(self):
        self.fetch.side_effect = [io.BytesIO(('window.OPINIONS["' + cid + '"]={"ops":[{"p":["Reversed."]}]}').encode())
                                  for cid in IDS]
        self.assertEqual(self.run_scan(2)[0], [])
        rows, _ = self.run_scan(0, short_lineups=True)
        self.assertEqual([row['id'] for row in rows], [IDS[0]])
        for split in ([0, 0], [6, 3]):
            with patch.dict(VOTES['c'], {IDS[0]: split + [[], []]}):
                self.assertEqual(self.run_scan(0, short_lineups=True)[0], [])
        self.assertEqual(self.fetch.call_count, 2)

    def test_body_match_suppresses_extra_short_lineup_row(self):
        self.fetch.return_value = io.BytesIO(opinion(IDS[0]))
        rows, status = self.run_scan(1, short_lineups=True)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all('passage' in row for row in rows))
        self.assertIn('for print review: 0', status)

    def test_unlisted_signers_of_dismissal_dissent_are_review_leads(self):
        # Triangle Improvement Council, 402 U.S. 497, 502. SCDB records
        # five votes on the order and no side for the four dissenters.
        cid = '1970/712'
        names = 'Burger Harlan Stewart White Blackmun Douglas Black Brennan Marshall'.split()
        self.files['op-index.js']['r2'] = [cid]
        self.files['scotus.js'] = {'cases': [{'id': cid, 'dec': '1971-05-17'}]}
        self.files['justices.js'] = {'justices': [
            {'id': n.lower(), 'last': n, 'roles': [{'start': 'June 9, 1970'}]} for n in names]}
        self.files['votes.js'] = {'j': [[n, n.lower()] for n in names],
                                  'c': {cid: [5, 0, [[i, 2 if i == 1 else 0] for i in range(5)], []]}}
        heading = ('Mr. Justice Douglas, with whom Mr. Justice Black, Mr. Justice Brennan, '
                   'and Mr. Justice Marshall concur, dissenting.')
        raw = {'ops': [{'p': ['Per Curiam. The writ is dismissed.']},
                       {'p': ['Mr. Justice Harlan, concurring.']},
                       {'p': [heading, 'This case involves two projects.']}]}
        self.cache.mkdir(parents=True)
        (self.cache / '1970_712.js').write_text('window.OPINIONS["1970/712"]=' + json.dumps(raw))
        (lead,), status = self.run_scan(0, roster=True, short_lineups=True)
        self.assertEqual(lead['vote'], [5, 0])
        self.assertEqual(lead['roster']['unlisted'], ['black', 'brennan', 'douglas', 'marshall'])
        self.assertEqual(lead['separate_opinions'], [
            dict(part=2, heading=heading, unlisted=lead['roster']['unlisted'])])
        self.assertIn('0 passages for review', status)
        self.assertNotIn('separate_opinions', self.run_scan(0, short_lineups=True)[0][0])
        # The cached text omits the three joiners named on the printed page.
        raw['ops'][2]['p'][0] = 'Mr. Justice Douglas dissenting.'
        (self.cache / '1970_712.js').write_text('window.OPINIONS["1970/712"]=' + json.dumps(raw))
        (short,), _ = self.run_scan(0, roster=True, short_lineups=True)
        self.assertEqual(short['separate_opinions'], [
            dict(part=2, heading='Mr. Justice Douglas dissenting.', unlisted=['douglas'])])
        self.assertEqual(short['roster'], lead['roster'])
        self.fetch.assert_not_called()

    def test_heading_check_ignores_footnotes_quotations_and_ambiguous_names(self):
        heading = 'Mr. Justice Black, dissenting.'
        sections = [(0, None, heading), (1, '1', heading), (1, None, 'As quoted: ' + heading),
                    (2, None, 'Mr. Justice Black wrote earlier. Justice White, dissenting.'),
                    (3, None, 'Mr. Justice Smith, dissenting.'),
                    (4, None, 'Mr. Justice Black wrote a dissenting opinion in the earlier case.'),
                    (5, None, 'Justice Black, quoting Justice White’s dissenting opinion, explained.')]
        self.assertEqual(vf.unlisted_headings(sections, {'black': 'b'}, ['b', 'smith']), [])

    def test_roster_uses_decision_date_for_vacancy_and_later_appointment(self):
        self.files['justices.js'] = {'justices': [
            {'id': 'old', 'roles': [{'start': 'March 25, 1957', 'end': 'March 31, 1962'}]},
            {'id': 'continuing', 'roles': [{'start': 'October 14, 1958'}]},
            {'id': 'new', 'roles': [{'start': 'April 16, 1962'}]}]}
        self.files['scotus.js'] = {'cases': [{'id': IDS[0], 'dec': '1962-04-09'},
                                            {'id': IDS[1], 'dec': '1962-04-16'}]}
        self.files['votes.js'] = {'j': [['Example', 'continuing']],
                                  'c': {cid: [1, 0, [[0, 1]], []] for cid in IDS}}
        self.cache.mkdir(parents=True)
        (self.cache / '1991_1.js').write_text('window.OPINIONS["1991/1"]={"ops":[{"p":["Affirmed."]}]}')
        (self.cache / '1991_2.js').write_bytes(opinion(IDS[1]))
        rows, _ = self.run_scan(0, short_lineups=True, roster=True)
        self.assertEqual(rows[0]['roster'], {'date': '1962-04-09', 'serving': 1, 'unlisted': [], 'outside_tenure': []})
        self.assertEqual([r['roster']['unlisted'] for r in rows[1:]], [['new'], ['new']])
        for row in rows:
            row.pop('roster')
        self.assertEqual(rows, self.run_scan(0, short_lineups=True)[0])
        self.fetch.assert_not_called()

    def test_roster_reports_unrecorded_orders_without_inferring_absences(self):
        self.files['justices.js'] = {'justices': []}
        self.files['scotus.js'] = {'cases': [{'id': IDS[0], 'dec': '1991-10-07'}]}
        self.files['votes.js'] = {'j': [], 'c': {IDS[1]: [0, 0, [], []]}}
        self.cache.mkdir(parents=True)
        for cid in IDS:
            raw = f'window.OPINIONS["{cid}"]={{"ops":[{{"p":["Motion granted."]}}]}}'
            (self.cache / (cid.replace('/', '_') + '.js')).write_text(raw)
        self.assertEqual(self.run_scan(0, short_lineups=True)[0], [])
        rows, status = self.run_scan(0, roster=True, short_lineups=True)
        self.assertEqual(rows, [dict(id=cid, vote=None, review='no recorded votes', date=date, roster=None)
                                for cid, date in zip(IDS, ['1991-10-07', None])])
        self.assertIn('Opinions without recorded votes: 2', status)
        self.assertIn('for print review: 0', status)
        self.fetch.assert_not_called()

    def test_original_docket_keeps_order_opinion_and_decree_separate(self):
        # Nebraska v. Iowa used No. 17 throughout. The 1965 order lacks a
        # vote record. Neither later 9–0 lineup supplies the missing vote.
        ids = ['1964/17-orig', '1971/17_orig', '1972/17_orig']
        data = Path(__file__).resolve().parents[1] / 'docs/data'
        for name in ('scotus.js', 'votes.js', 'justices.js'):
            self.files[name] = vf.read(data / name)[1]
        self.files['votes.js']['c'].pop(ids[0], None)  # Preserve the gap even if later researched.
        self.files['op-index.js']['r2'] = ids
        self.cache.mkdir(parents=True)
        for cid in ids:
            path = self.cache / (cid.replace('/', '_') + '.js')
            path.write_text(f'window.OPINIONS["{cid}"]=' + '{"ops":[{"p":["Ordered."]}]}')
        rows, status = self.run_scan(0, roster=True, short_lineups=True)
        self.assertIn('3/3 scanned', status)
        self.assertEqual(rows, [dict(id=ids[0], vote=None, review='no recorded votes',
                                     date='1965-02-01', roster=None)])
        # A valid response from the same docket but another term must fail.
        (self.cache / '1972_17_orig.js').write_bytes((self.cache / '1971_17_orig.js').read_bytes())
        with self.assertRaisesRegex(SystemExit, '1972/17_orig: .*unexpected opinion ID'):
            self.run_scan(0, start=ids[2], roster=True)
        self.fetch.assert_not_called()

    def test_missing_vote_does_not_suppress_passages_or_repeat_gap(self):
        self.files['justices.js'] = {'justices': []}
        self.files['scotus.js'] = {'cases': []}
        self.cache.mkdir(parents=True)
        (self.cache / '1991_2.js').write_bytes(opinion(IDS[1]))
        rows, status = self.run_scan(0, start=IDS[1], roster=True)
        gap, first, second = rows
        self.assertEqual(gap['review'], 'no recorded votes')
        self.assertEqual([first['part'], second['part']], [0, 1])
        self.assertTrue(all(r['vote'] is None and r['roster'] is None for r in rows))
        self.assertIn('Opinions without recorded votes: 1', status)
        self.fetch.assert_not_called()

    def test_roster_flags_outside_tenure_even_in_a_full_lineup(self):
        self.files['justices.js'] = {'justices': [
            {'id': str(i), 'roles': [{'start': 'October 1, 1992' if i == 8 else 'October 1, 1990'}]}
            for i in range(9)]}
        self.files['scotus.js'] = {'cases': [{'id': IDS[0], 'dec': '1991-11-01'}]}
        self.files['votes.js'] = {'j': [[str(i), str(i)] for i in range(9)],
                                  'c': {IDS[0]: [9, 0, [[i, 0] for i in range(9)], []]}}
        self.cache.mkdir(parents=True)
        (self.cache / '1991_1.js').write_text('window.OPINIONS["1991/1"]={"ops":[{"p":["Affirmed."]}]}')
        self.assertEqual(self.run_scan(0, short_lineups=True)[0], [])
        rows, _ = self.run_scan(0, short_lineups=True, roster=True)
        lead, = rows
        self.assertEqual(lead['review'], 'voter outside recorded tenure')
        self.assertEqual(lead['roster']['outside_tenure'], ['8'])

    def test_named_justice_in_order_without_recorded_votes(self):
        # Central Bank, 391 U.S. 469. The order names Fortas but reports no vote count.
        self.files['justices.js'] = {'justices': [
            {'id': 'abe-fortas', 'last': 'Fortas', 'roles': [{'start': 'October 4, 1965'}]}]}
        self.files['scotus.js'] = {'cases': [{'id': IDS[1], 'dec': '1968-05-27'}]}
        self.cache.mkdir(parents=True)
        text = 'MR. JUSTICE FORTAS took no part in the consideration or decision of these cases.'
        raw = {'ops': [{'p': [text]}]}
        (self.cache / '1991_2.js').write_text('window.OPINIONS["1991/2"]=' + json.dumps(raw))
        (gap, hit), _ = self.run_scan(0, roster=True)
        self.assertEqual(gap['review'], 'no recorded votes')
        self.assertEqual(hit['notice_ids'], ['abe-fortas'])
        self.assertIsNone(hit['vote'])
        self.assertIsNone(hit['roster'])
        self.assertEqual(hit['participants'], [])
        self.assertEqual(hit['listed_names'], [])
        self.assertNotIn('notice_ids', self.run_scan(0)[0][0])
        self.fetch.assert_not_called()

    def test_notice_names_require_title_and_service_on_decision_date(self):
        judges = [
            {'id': 'john-marshall', 'last': 'Marshall', 'roles': [{'start': 'February 4, 1801', 'end': 'July 6, 1835'}]},
            {'id': 'thurgood-marshall', 'last': 'Marshall', 'roles': [{'start': 'October 2, 1967'}]},
            {'id': 'harlan', 'last': 'Harlan II', 'roles': [{'start': 'March 28, 1955'}]}]
        self.files['scotus.js'] = {'cases': [{'id': IDS[0], 'dec': '1967-12-11'}]}
        self.files['justices.js'] = {'justices': judges}
        self.files['votes.js'] = {'j': [['John Marshall Harlan II', 'harlan']],
                                  'c': {IDS[0]: [1, 0, [], [], 0, [0]]}}
        self.cache.mkdir(parents=True)
        raw = {'ops': [{'p': ['Mr. Justice Marshall took no part. Marshall took no part.',
                              'Mr. Justice Harlan took no part in the earlier case.']}]}
        (self.cache / '1991_1.js').write_text('window.OPINIONS["1991/1"]=' + json.dumps(raw))
        (first, bare, earlier), _ = self.run_scan(0, roster=True)
        self.assertEqual(first['notice_ids'], ['thurgood-marshall'])
        self.assertEqual(first['listed_names'], [])
        self.assertNotIn('notice_ids', bare)
        self.assertEqual(earlier['notice_ids'], ['harlan'])
        self.assertEqual(earlier['listed_names'], ['John Marshall Harlan II'])

    def test_judicial_suffix_after_a_separate_concurrence(self):
        names = {'field': 'stephen-johnson-field', 'miller': 'samuel-freeman-miller'}
        notice = 'MILLER, J., was not present at the argument, and took no part.'
        text = 'FIELD, J., concurred in the result of this opinion. ' + notice
        hit, = vf.participation_hits('1850-1900/68us243', text, VOTES, names)
        self.assertEqual(hit['notice_ids'], ['samuel-freeman-miller'])
        self.assertEqual(hit['passage'], notice)
        short, = vf.participation_hits('other', 'Miller, J. took no part.', VOTES, names)
        self.assertEqual(short['notice_ids'], hit['notice_ids'])
        unresolved, = vf.participation_hits('other', notice, VOTES, {'field': names['field']})
        self.assertNotIn('notice_ids', unresolved)
        for subject in ('Miller', 'Counsel for Miller, J.', 'Miller, John', 'MILLER, J., reported that counsel'):
            with self.subTest(subject=subject):
                other, = vf.participation_hits('other', subject + ' took no part.', VOTES, names)
                self.assertNotIn('notice_ids', other)

    def test_notice_surnames_distinguish_role_change_from_ambiguous_name(self):
        day = '1900-01-01'
        roles = [('a', '1899-01-01', day), ('a', day, '1902-01-01'),
                 ('b', day, day), ('c', day, day)]
        names = {'a': 'smith', 'b': 'jones', 'c': 'jones'}
        self.assertEqual(vf.notice_surnames(day, names, roles), {'smith': 'a'})
        self.assertEqual(vf.notice_surnames(None, names, roles), {})

    def test_kramer_lineups_distinguish_absence_from_vacancy(self):
        # The same eight voted in 394 U.S. 823 and 395 U.S. 621. Only the
        # first decision predates Fortas's departure on May 14, 1969.
        first, second = '1968/156', '1968/258'
        self.files['op-index.js']['r2'] = [first, second]
        self.files['scotus.js'] = {'cases': [{'id': first, 'dec': '1969-05-05'},
                                             {'id': second, 'dec': '1969-06-16'}]}
        names = 'Douglas Marshall Brennan White Warren Harlan Black Stewart'.split()
        self.files['justices.js'] = {'justices': [
            {'id': name, 'roles': [{'start': 'October 2, 1967'}]} for name in names
        ] + [{'id': 'abe-fortas', 'roles': [{'start': 'October 4, 1965', 'end': 'May 14, 1969'}]}]}
        voters = [[i, 0] for i in range(8)]
        self.files['votes.js'] = {'j': [[name, name] for name in names],
                                  'c': {first: [8, 0, voters, []], second: [5, 3, voters[:5], voters[5:]]}}
        self.cache.mkdir(parents=True)
        for cid in (first, second):
            path = self.cache / (cid.replace('/', '_') + '.js')
            path.write_text(f'window.OPINIONS["{cid}"]=' + '{"ops":[{"p":["Judgment."]}]}')
        (may, june), _ = self.run_scan(0, short_lineups=True, roster=True)
        self.assertEqual(may['roster']['serving'], 9)
        self.assertEqual(may['roster']['unlisted'], ['abe-fortas'])
        self.assertEqual(june['roster']['serving'], 8)
        self.assertEqual(june['roster']['unlisted'], [])
        self.fetch.assert_not_called()

    def test_seven_votes_across_the_two_january_1972_appointments(self):
        # Chevron Oil and Groppi have the same seven voters. In Kastigar
        # Powell wrote for the Court while Brennan and Rehnquist sat out.
        data = Path(__file__).resolve().parents[1] / 'docs/data'
        votes = vf.read(data / 'votes.js')[1]
        ranges = vf.tenure_ranges(vf.read(data / 'justices.js')[1]['justices'])
        for cid, day, missing in [
                ('1971/70-11', '1971-12-06', []),
                ('1971/70-112', '1972-01-13', ['lewis-f-powell-jr', 'william-rehnquist']),
                ('1971/70-117', '1972-05-22', ['william-j-brennan-jr', 'william-rehnquist'])]:
            with self.subTest(cid=cid):
                row = votes['c'][cid]
                self.assertEqual(sum(row[:2]), 7)
                self.assertEqual(vf.roster_context(day, row, votes['j'], ranges),
                                 dict(date=day, serving=7 + len(missing), unlisted=missing, outside_tenure=[]))

    def test_june_23_decisions_preceded_burger_oath(self):
        # Shipley and Von Cleef were decided before the change of Chief Justice.
        day = '1969-06-23'
        ranges = [('earl-warren', '1953-10-05', day), ('warren-e-burger', day, '1986-09-26')]
        judges = [['Earl Warren', 'earl-warren'], ['Warren Burger', 'warren-e-burger']]
        for name in 'Black Douglas Harlan Brennan Stewart White Marshall'.split():
            ranges.append((name, '1967-10-02', '1970-01-01'))
            judges.append([name, name])
        row = [6, 2, [[i, 0] for i in (0, 3, 4, 5, 6, 8)], [[2, 0], [7, 0]]]
        self.assertEqual(vf.roster_context(day, row, judges, ranges),
                         dict(date=day, serving=8, unlisted=[], outside_tenure=[]))
        surnames = {jid: vf.surname(name) for name, jid in judges}
        self.assertNotIn('burger', vf.notice_surnames(day, surnames, ranges))
        self.assertIn('warren', vf.notice_surnames(day, surnames, ranges))
        later = vf.roster_context('1969-06-24', row, judges, ranges)
        self.assertEqual(later['unlisted'], ['warren-e-burger'])
        self.assertEqual(later['outside_tenure'], ['earl-warren'])

    def test_roster_tie_uses_ids_and_respects_separate_periods_of_service(self):
        ranges = vf.tenure_ranges([
            {'id': 'a', 'roles': [{'start': 'May 1, 1900', 'end': 'June 1, 1901'}, {'start': 'June 1, 1905'}]},
            {'id': 'b', 'roles': [{'start': 'June 1, 1901'}]}])
        judges = [['A', 'a'], ['B', 'b'], ['A', 'a']]
        tie = [1, 1, [], [], 0, [1, 2]]
        self.assertEqual(vf.roster_context('1901-06-01', tie, judges, ranges)['outside_tenure'], [])
        self.assertEqual(vf.roster_context('1903-06-01', tie, judges, ranges)['outside_tenure'], ['a'])
        self.assertEqual(vf.roster_context('1905-06-01', tie, judges, ranges)['unlisted'], [])
        self.assertIsNone(vf.roster_context(None, tie, judges, ranges))
        self.assertIsNone(vf.roster_context('1903-06-01', None, judges, ranges))
        self.assertIsNone(vf.roster_context('1903-06-01', [0, 0, [], []], judges, ranges))

    def test_joint_absence_and_unnamed_chief(self):
        votes = {'j': [['Earl Warren'], ['John Marshall Harlan II'], ['Hugo Black']],
                 'c': {'1955/156': [2, 1, [[0, 1], [2, 0]], [[1, 3]]]}}
        text = ('Mr. Justice Black dissents. Mr. Chief Justice Warren and Mr. Justice Harlan '
                'took no-part in the consideration or decision of this case.')
        hit, = vf.participation_hits('1955/156', text, votes)
        self.assertEqual(hit['listed_names'], ['Earl Warren', 'John Marshall Harlan II'])
        self.assertTrue(hit['passage'].startswith('Mr. Chief Justice Warren'))
        self.assertTrue(hit['chief_mentioned'])
        upper, = vf.participation_hits('1955/156', text.upper(), votes)
        self.assertEqual(upper['listed_names'], hit['listed_names'])
        self.assertTrue(upper['passage'].startswith('MR. CHIEF JUSTICE WARREN'))
        hit, = vf.participation_hits('1955/156', 'The Chief Justice took no part.', votes)
        self.assertEqual(hit['listed_names'], [])
        self.assertTrue(hit['chief_mentioned'])

    def test_ocr_titles_and_spacing_keep_both_names(self):
        votes = {'j': [['Stanley Forman Reed'], ['William J. Brennan Jr.']],
                 'c': {'1956/18': [1, 1, [[0, 1]], [[1, 3]]]}}
        for phrase in ('Mr. Justice Reed and Me. Justice Brennan took no part',
                       'REED,BRENNAN took no‑part', 'Reed and Brennan took no - part'):
            hit, = vf.participation_hits('1956/18', 'Affirmed. ' + phrase, votes)
            self.assertEqual(hit['listed_names'], ['Stanley Forman Reed', 'William J. Brennan Jr.'])
            self.assertEqual(hit['passage'], phrase)

    def test_companion_and_joint_notices_stay_separate(self):
        # Graham, 383 U.S. 1, 37. Stewart participated in No. 11.
        votes = {'j': [['Potter Stewart'], ['Abe Fortas']],
                 'c': {'1965/11': [1, 0, [[0, 0]], []]}}
        companion = 'Me. Justice Stewart took no part in the consideration or decision of Nos. 37 and 43.'
        joint = 'Mb. Justice Fortas took no part in the consideration or decision of these cases.'
        hits = list(vf.participation_hits('1965/11', companion + ' ' + joint, votes))
        self.assertEqual([h['passage'] for h in hits], [companion, joint])
        self.assertEqual([h['listed_names'] for h in hits], [['Potter Stewart'], []])

    def test_two_exclusions_in_one_sentence_keep_separate_scopes(self):
        # 399 U.S. 350, 373. Stewart's notice concerns only the decision.
        decision = 'Mr. Justice Stewart took no part in the decision of this case'
        both = 'Mr. Justice Blackmun took no part in its consideration or decision.'
        names = {'stewart': 'potter-stewart', 'blackmun': 'harry-blackmun'}
        hits = list(vf.participation_hits('1969/1093', decision + ', and ' + both, VOTES, names))
        self.assertEqual([h['passage'] for h in hits], [decision, both])
        self.assertEqual([h['notice_ids'] for h in hits], [['potter-stewart'], ['harry-blackmun']])
        joint = 'Mr. Justice Stewart and Mr. Justice Blackmun took no part.'
        hit, = vf.participation_hits('joint', joint, VOTES, names)
        self.assertEqual(hit['passage'], joint)
        self.assertEqual(hit['notice_ids'], ['harry-blackmun', 'potter-stewart'])
        joint = 'Mr. Justice Stewart, and Mr. Justice Blackmun took no part.'
        hits = list(vf.participation_hits('joint', 'Justice Black took no part. ' + joint, VOTES, names))
        self.assertEqual(hits[1]['passage'], joint)
        self.assertEqual(hits[1]['notice_ids'], ['harry-blackmun', 'potter-stewart'])

    def test_alternate_judicial_notices(self):
        names = {'black': 'hugo-black', 'field': 'stephen-johnson-field', 'catron': 'john-catron'}
        for text, justice in [
                ('Mr. Justice Black did not take part in the decision of this case.', 'hugo-black'),
                ('Mr. Justice Field did not take part in the decision of this case.', 'stephen-johnson-field'),
                ('Mr. Justice Catron, having been indisposed, did not sit in this case.', 'john-catron'),
                ('The Chief Justice did not participate in this proceeding.', None)]:
            with self.subTest(text=text):
                hit, = vf.participation_hits('order', text, VOTES, names)
                self.assertEqual(hit['passage'], text)
                self.assertEqual(hit.get('notice_ids'), [justice] if justice else None)
                self.assertEqual(hit['chief_mentioned'], justice is None)

    def test_withdrawal_after_argument(self):
        # Laird v. Nelms, 406 U.S. 797, 803. Douglas heard argument but did not vote.
        cid = '1971/71-573'
        notice = ('Mr. Justice Douglas, having heard the argument, withdrew from '
                  'participation in the consideration or decision of this case.')
        names = {'douglas': 'william-o-douglas'}
        hit, = vf.participation_hits(cid, 'Reversed. ' + notice, VOTES, names)
        self.assertEqual(hit['passage'], notice)
        self.assertEqual(hit['notice_ids'], ['william-o-douglas'])
        for other in [notice.replace('Mr. Justice Douglas', 'Counsel'),
                      'Justice Douglas withdrew from participation in the conference.',
                      'Justice Douglas noted that counsel ' + notice[notice.index('withdrew'):]]:
            self.assertEqual(list(vf.participation_hits(cid, other, VOTES, names)), [])

    def test_other_actors_and_duplicated_verbs(self):
        for text in ['The witness did not take part in the decision.',
                     'And one Justice did not participate in the cases.',
                     'Justice Black wrote that the agency did not participate in the hearing.']:
            self.assertEqual(list(vf.participation_hits('other', text, VOTES)), [])
        text = 'Mr. Justice Day did not sit in these cases and took no part in their decision.'
        hit, = vf.participation_hits('order', text, VOTES)
        self.assertEqual(hit['passage'], text)

    def test_one_downloader_allows_offline_review_and_restart(self):
        with vf.downloader_lock(self.cache):
            with self.assertRaisesRegex(SystemExit, 'Cannot lock'):
                self.run_scan(1)
            self.assertIn('0/2 scanned', self.run_scan(0)[1])
            self.fetch.assert_not_called()
        self.fetch.return_value = io.BytesIO(opinion(IDS[0]))
        self.assertIn('1/2 scanned', self.run_scan(1)[1])

    def test_interrupted_batch_reuses_only_completed_downloads(self):
        from http.client import IncompleteRead
        self.fetch.side_effect = [io.BytesIO(opinion(IDS[0])),
                                  IncompleteRead(b'partial'), IncompleteRead(b'partial')]
        with self.assertRaisesRegex(SystemExit, '1991/2: stopped after 1 opinions: IncompleteRead'):
            self.run_scan(2)
        self.assertEqual((self.cache / '1991_1.js').read_bytes(), opinion(IDS[0]))
        self.assertFalse((self.cache / '1991_2.js').exists())
        prefix, status = self.run_scan(0)
        self.assertIn('1 scanned, next: 1991/2.', status)

        self.fetch.reset_mock()
        self.fetch.side_effect = [io.BytesIO(opinion(IDS[1]))]
        resumed, status = self.run_scan(1)
        self.assertIn('2/2 scanned, 1 fetched', status)
        self.assertEqual(resumed[:len(prefix)], prefix)
        self.assertEqual(resumed, self.run_scan(0)[0])
        self.fetch.assert_called_once()
        self.assertEqual(self.fetch.call_args.args[0].full_url, BASE + '1991_2.js')

    def test_retry_timeout_with_rate_limit(self):
        self.fetch.side_effect = [TimeoutError(), io.BytesIO(opinion(IDS[0]))]
        self.assertIn('1/2 scanned', self.run_scan(1)[1])
        self.assertEqual([x.args for x in self.sleep.call_args_list], [(1,), (1,)])

    def test_truncated_response_retries_once_without_caching_partial_data(self):
        from http.client import IncompleteRead
        self.fetch.side_effect = [IncompleteRead(b'a'), IncompleteRead(b'b')]
        with self.assertRaisesRegex(SystemExit, '1991/1: stopped after 0 opinions: IncompleteRead'):
            self.run_scan(2)
        self.assertEqual(self.fetch.call_count, 2)
        self.assertFalse(self.cache.exists())
        self.fetch.side_effect = [IncompleteRead(b'a'), io.BytesIO(opinion(IDS[0]))]
        self.assertIn('1/2 scanned', self.run_scan(1)[1])
        self.assertEqual(self.sleep.call_count, 4)

    def test_stop_at_denial(self):
        self.fetch.side_effect = HTTPError(BASE, 403, 'Forbidden', {}, None)
        with self.assertRaisesRegex(SystemExit, '1991/1.*403'):
            self.run_scan(2)
        self.fetch.assert_called_once()
        self.assertFalse(self.cache.exists())

    def test_wrong_id_or_challenge_never_cached(self):
        for body in [opinion(IDS[1]), b'<html>Captcha</html>']:
            self.fetch.return_value = io.BytesIO(body)
            with self.assertRaisesRegex(SystemExit, 'unexpected opinion'):
                self.run_scan(2)
            self.assertFalse(self.cache.exists())

    def test_checkpoint_stops_at_first_gap_and_counts_cached_tail_separately(self):
        self.cache.mkdir(parents=True)
        (self.cache / '1991_2.js').write_bytes(opinion(IDS[1]))
        rows, status = self.run_scan(0)
        self.assertEqual(len(rows), 2)
        self.assertIn('Contiguous from beginning: 0 scanned, next: 1991/1.', status)
        self.assertIn('First 0 index IDs SHA-256: ' + hashlib.sha256(b'').hexdigest(), status)
        self.fetch.assert_not_called()
        self.fetch.return_value = io.BytesIO(opinion(IDS[0]))
        _, status = self.run_scan(1)
        self.assertIn('Contiguous from beginning: 2 scanned, next: end of index.', status)
        self.assertIn(hashlib.sha256(b'1991/1\n1991/2').hexdigest(), status)
        self.fetch.assert_called_once()

    def test_checkpoint_after_start_hashes_full_index_prefix(self):
        _, status = self.run_scan(0, start=IDS[1])
        self.assertIn('Contiguous from 1991/2: 0 scanned, next: 1991/2.', status)
        self.assertIn('First 1 index IDs SHA-256: ' + hashlib.sha256(b'1991/1').hexdigest(), status)
        self.fetch.assert_not_called()

    def test_existing_mirror(self):
        mirror = self.cache.parent / 'op_r2'
        mirror.mkdir(parents=True)
        (mirror / '1991_2.js').write_bytes(opinion(IDS[1]))
        rows, status = self.run_scan(0)
        self.assertIn('1/2 scanned', status)
        self.assertEqual(rows[0]['id'], IDS[1])
        self.fetch.assert_not_called()
