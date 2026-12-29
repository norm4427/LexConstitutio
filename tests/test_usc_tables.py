"""The Popular Name Tool, Table III and classification table readers of scripts/usc_tables.py.
Run: python3 -m unittest tests.test_usc_tables"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import usc_tables as T  # noqa: E402


def entry(name, *ps):
    return f"<div id='x' class='popular-name-table-entry' release-point='119-164' item='1'>\n<p class='popular-name'>{name}</p>{''.join(ps)}</div>"


def cite(key, date, text):
    return f"<p class='popular-name-information' content-type='cite' t3searchkey='{key}' datekey='{date}'>{text}</p>"


class Names(unittest.TestCase):
    def rows(self, *entries):
        return T.read_names('\n'.join(entries))['rows']

    def test_whole_law_part_and_chapter(self):
        r = self.rows(
            entry('Lanham Act', cite('1946:540', '1946-07-05', 'July 5, <a>1946, ch. 540</a>, <a>60 Stat. 427</a> (<a>15 U.S.C. 1051</a> et seq.)')),
            entry('Vessel Hull Design Protection Act', cite('105-304', '1998-10-28', 'Pub. L. 105-304, title V, Oct. 28, 1998, 112 Stat. 2905 (17 U.S.C. 1301 et seq.)')),
            entry('5G SALE Act', "<p class='popular-name-information' content-type='also-known-as'>Also known as the X</p>", cite('118-27', '2023-12-19', 'Pub. L. 118-27, Dec. 19, 2023,137 Stat. 132 (47 U.S.C. 309 note)')))
        self.assertEqual(r[0], ['Lanham Act', '1946-07-05-ch540', '', '', '1946-07-05', '60 Stat. 427', '15/1051'])
        self.assertEqual(r[1][1:4], ['pl-105-304', 'title-v', ''])
        self.assertEqual(r[2][1], 'pl-118-27')

    def test_see_and_renamed_follow_one_law_only(self):
        see = "<p class='popular-name-information' content-type='see'>See {}</p>"
        r = self.rows(entry('A Act', cite('90-1', '1967-01-01', 'Pub. L. 90-1, Jan. 1, 1967, 81 Stat. 1')), entry('B Act', see.format('A Act')),
                      entry('C Acts', cite('90-2', '1967-01-02', 'Pub. L. 90-2'), cite('90-3', '1967-01-03', 'Pub. L. 90-3')), entry('D Act', see.format('C Acts')))
        self.assertIn(['B Act', 'pl-90-1', '', '', '1967-01-01', '81 Stat. 1', ''], r)
        self.assertFalse([x for x in r if x[0] == 'D Act'])

    def test_code_section(self):
        r = self.rows(entry('Privacy Act', "<p class='popular-name-information' content-type='cite'>Title 5, section 552a</p>"))
        self.assertEqual(r[0][1], 'code:5/552a')


class Tables(unittest.TestCase):
    def test_law_page(self):
        td = ''.join
        row = lambda *c: '<tr class="table3row_odd">' + td(f'<td class="{k}">{v}</td>' for k, v in zip(('actsection', 'statutesatlargepage', 'unitedstatescodetitle', 'unitedstatescodesection', 'unitedstatescodestatus'), c)) + '</tr>'
        page = ('<table class="table3act"><caption><span class="statutesatlargevolume"><a>60 Stat.</a></span><span class="textdate">June 11, <a>1946</a> '
                '<a class="t3topyearsview">&uarr;</a></span></caption>' + row('2-12', '237-244', '5', '1001&ndash;1011', 'Rev. T.') + '</table>')
        x = T.read_law('1946:324', page)
        self.assertEqual((x['d'], x['v']), ('1946-06-11', '60'))
        self.assertEqual(x['r'], [['2-12', '237-244', '5', '1001-1011', 'Rev. T.']])
        self.assertEqual(T.law_id('1946:324', x['d']), '1946-06-11-ch324')
        self.assertIsNone(T.read_law('1', '<p>no table</p>'))

    def test_ids_and_labels(self):
        self.assertEqual(T.law_id('1871:Pub. R. 3', '1871-02-21'), 'res-1871-02-21-3')
        self.assertEqual(T.label('pl-92-318'), 'Pub. L. 92\u2013318')
        self.assertEqual(T.label('1946-06-11-ch324'), 'Act of June 11, 1946, ch. 324')

    def test_classification(self):
        page = ('47    1201         nt new           119-100                           <a href="x">845</a>\n'
                '12    1701x                         119-101  101                      <a href="x">847</a>\n'
                '26    104          nt new           119-155  3001(c)                  1322')
        r = T.read_classified(page)
        self.assertEqual(r['119-101'], [['101', '847', '12', '1701x', '']])
        self.assertEqual(r['119-155'], [['3001(c)', '1322', '26', '104 nt', 'new']])


class Major(unittest.TestCase):
    def test_same_name_different_law(self):
        m = T.major_laws()
        self.assertEqual(m['hatch'], '1939-08-02-ch410')     # not the Agricultural Hatch Act of 1887
        self.assertEqual(m['aedpa'], 'pl-104-132')


if __name__ == '__main__':
    unittest.main()
