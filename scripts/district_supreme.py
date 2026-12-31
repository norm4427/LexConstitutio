"""Which Supreme Court cases reviewed a federal district court's decision, for the links both ways (#/district-court <-> #/case, #/ruling).

python scripts/district_supreme.py --find [--court nysd]     # needs site-data/district (a build of district_courts.py); reads opinions from the site's own store
python scripts/district_supreme.py --publish   # docs/data/sc-district.js from data/district-supreme.json, only the decisions the site has

A link needs a printed citation, not a name alone:
  h  the syllabus of the Supreme Court case ends with the decision's citation ("218 F. Supp. 302, reversed")
  r  a summary ruling prints it ("Affirmed on appeal from D. C. D. C. Reported below: 345 F. Supp. 1025")
  o  the opinion cites it with the court and year ("530 F. Supp. 2d 274 (DC 2008)"), not under another case's name, and the two share a party
  u  the case came through the appeals court, whose judgment the Court reviewed: the site already links the appeals court's decision in the case to the Supreme Court's review of it (docs/data/sc-lower.js), or the opinion says so
  m  read by hand (READ below)
data/district-supreme.json (D.C.), data/district-supreme-<court>.json: {district decision: [[Supreme Court case or "ruling/<id>", name, cite, date, what it did, how], ...]}
"""
import argparse, collections, concurrent.futures, glob, json, os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import district_courts as D  # noqa: E402

COURT = D.KEY
OUT, CACHE = 'data/district-supreme.json' if COURT == 'dcd' else f'data/district-supreme-{COURT}.json', 'data/raw/district/sc'
BELOW = {'dcd': r'D\. ?C\. D\. ?C\.', 'nysd': r'D\. ?C\. S\. ?D\. ?N\. ?Y\.', 'cand': r'D\. ?C\. N\. ?D\. ?Cal\.', 'mad': r'D\. ?C\. (?:D\. ?)?Mass\.', 'vaed': r'D\. ?C\. E\. ?D\. ?Va\.', 'paed': r'D\. ?C\. E\. ?D\. ?Pa\.', 'pamd': r'D\. ?C\. M\. ?D\. ?Pa\.', 'pawd': r'D\. ?C\. W\. ?D\. ?Pa\.', 'mdd': r'D\. ?C\. (?:D\. ?)?Md\.', 'njd': r'D\. ?C\. (?:D\. ?)?N\. ?J\.', 'ded': r'D\. ?C\. (?:D\. ?)?Del\.', 'nyed': r'D\. ?C\. E\. ?D\. ?N\. ?Y\.', 'nywd': r'D\. ?C\. W\. ?D\. ?N\. ?Y\.', 'nynd': r'D\. ?C\. N\. ?D\. ?N\. ?Y\.', 'ilnd': r'D\. ?C\. N\. ?D\. ?Ill\.'}[COURT]          # as the Court's order lists name it
IN_CITE = {'dcd': r'(?:D\. ?C\.|D\. ?D\. ?C\.|DC|DDC) ?(?:D\. ?C\. )?', 'nysd': r'(?:S\. ?D\. ?N\. ?Y\.|SDNY|DC ?SDNY|D\. ?C\. S\. ?D\. ?N\. ?Y\.) ?', 'cand': r'(?:N\. ?D\. ?Cal\.|ND ?Cal\.?|D\. ?C\. N\. ?D\. ?Cal\.) ?', 'mad': r'(?:(?:D\. ?C\. |DC ?)?(?:D\. ?)?Mass\.) ?', 'vaed': r'(?:(?:D\. ?C\. |DC ?)?E\. ?D\. ?Va\.) ?', 'paed': r'(?:(?:D\. ?C\. |DC ?)?E\. ?D\. ?Pa\.) ?', 'pamd': r'(?:(?:D\. ?C\. |DC ?)?M\. ?D\. ?Pa\.) ?', 'pawd': r'(?:(?:D\. ?C\. |DC ?)?W\. ?D\. ?Pa\.) ?', 'mdd': r'(?:(?:D\. ?C\. |DC ?)?(?:D\. ?)?Md\.) ?', 'njd': r'(?:(?:D\. ?C\. |DC ?)?(?:D\. ?)?N\. ?J\.) ?', 'ded': r'(?:(?:D\. ?C\. |DC ?)?(?:D\. ?)?Del\.) ?', 'nyed': r'(?:E\. ?D\. ?N\. ?Y\.|EDNY|DC ?EDNY|D\. ?C\. E\. ?D\. ?N\. ?Y\.) ?', 'nywd': r'(?:W\. ?D\. ?N\. ?Y\.|WDNY|DC ?WDNY|D\. ?C\. W\. ?D\. ?N\. ?Y\.) ?', 'nynd': r'(?:N\. ?D\. ?N\. ?Y\.|NDNY|DC ?NDNY|D\. ?C\. N\. ?D\. ?N\. ?Y\.) ?', 'ilnd': r'(?:(?:D\. ?C\. |DC ?)?N\. ?D\. ?Ill\.) ?'}[COURT]
SUPP = re.compile(r"(\d{1,4}) F\. ?Supp\.? ?(2d|3d)? ?(\d{1,4})\b")
# Read by hand Dec 24, 2026. The citation is there, but it is another case, an earlier round, or review was denied.
NOT = {('1457052', '1975/74-1047'), ('1982538', '1975/74-1047'), ('2491668', '2002/01-1572'), ('8737186', '1956/475'), ('9681177', '2025/24-568'), ('2353159', '1978/77-742'), ('2148708', '1996/96-6133'),   # Northern Illinois: earlier rounds of the same case, another man's case
       ('2352149', '1996/95-1065'), ('2433133', '2004/03-855'),   # Western New York: a later round of the same case, another nation's case
       ('1570174', 'ruling/o106059'), ('1457102', 'ruling/o106059'), ('2366088', '1988/87-1022'), ('1816195', '1988/87-1022'), ('8791032', '1969/540'), ('8791034', '1969/540'), ('1884377', '1992/91-2024'), ('1897296', '1979/78-873'), ('8771672', '1968/258'), ('1769889', '1979/79-1268'),   # Eastern New York: earlier rounds (Morris, Rosado, Lamb's Chapel), a petition denied, another case
       ('1453575', 'scdb/1949-093'), ('1733703', 'scdb/1965-114'), ('2004541', 'ruling/o109159'),   # Maryland: earlier rounds, another man's case
       ('1409398', 'ruling/o110635'), ('1429657', 'ruling/v553-1051-07A304'), ('1453290', '1997/97-8214'), ('1950256', 'ruling/o110988'), ('2262792', 'scdb/1963-042'), ('2182321', '1973/72-1322'),   # Eastern Virginia
       ('2595807', '1956/422'), ('1965060', '1996/95-992'), ('1444560', '1981/79-1738'), ('1416762', '1981/79-1738'), ('2263771', 'ruling/o111458'),
       # New York: an earlier round of the case, a later grand jury, another court's order, or a petition denied
       ('1968195', '1957/9'), ('1895773', '1967/416'), ('2248600', '1968/238'), ('2095986', '1971/71-32'), ('8806617', '1972/71-1222'), ('1425632', '1977/76-635'), ('1503096', '1976/75-812'),
       ('8803229', '1977/77-25'), ('2155515', '1977/75-1914'), ('2185002', '1982/81-431'), ('1571975', '1981/81-770'), ('2351844', '1980/80-608'), ('1888869', '1987/87-416'), ('1758624', '1988/88-226'),
       ('2401395', '1964/1218'), ('1606605', 'ruling/o108750'), ('1430157', 'ruling/o109990'), ('2520614', 'ruling/o145932'), ('2339837', 'ruling/o108945'),
       # Northern California: an earlier round of the case
       ('7301430', 'scdb/1937-086'),
       # Massachusetts: an earlier round of the case, or a stay refused by one justice
       ('1891636', '1975/74-1044'), ('1792333', '1978/78-329'), ('7326245', '2022/20-1199'), ('7332379', '2021/20-1800'), ('9730401', '2021/20-1800'), ('2309545', '2013/12-1168'), ('2375357', 'ruling/o111035'),
       # Eastern Pennsylvania: earlier rounds (Schempp, Gobitis, Smith v. Baldi, Cort v. Ash, Zenith, Georgine), the first internet law and not the second, a stay, petitions denied
       ('1884504', '1962/142'), ('8750416', '1962/142'), ('1943607', '1940-1955/310us586'), ('2011444', 'scdb/1952-044'), ('2005093', '1974/73-1908'), ('1899071', '1985/83-2004'), ('2149781', '1985/83-2004'), ('9046625', '1996/96-270'),
       ('1812782', '2001/00-1293'), ('1362393', 'ruling/o117828'), ('2002337', 'ruling/o117828'), ('1889025', 'ruling/o111707'), ('2303420', 'ruling/o109036'),
       # New Jersey: a stay refused before the Court affirmed (Karcher v. Daggett)
       ('1450161', 'ruling/o111176'), ('1737537', 'ruling/o111176'),
       # Delaware: earlier rounds (Playboy, Roman v. Sincock), a stay and petitions refused in Evans v. Buchanan, a petition denied
       ('1457821', '1999/98-1682'), ('2262849', '1963/307'), ('1963388', '1963/307'), ('8754061', '1963/307'), ('7307749', 'ruling/v579-953-151234'),
       ('1378055', 'ruling/o110007'), ('1452656', 'ruling/o110007'), ('1500647', 'ruling/o110007'), ('1620310', 'ruling/o110007'), ('1452656', 'ruling/o110277'), ('1620310', 'ruling/o110277'),
       ('7328350', '2020/20-255'), ('2247791', '1955/323')}   # Middle Pennsylvania: earlier rounds
# Found by reading what the rules leave out: cited under its own name ("see Parker v. District of Columbia, 311 F. Supp. 2d 103"), consolidated
# under another name, or affirmed in one line that prints no citation ("Affirmed on appeal from D. C. D. C."). What the Court did to this judgment.
READ = {('1953041', '1940-1955/328us549'): 'affirmed', ('2344261', '1973/72-6609'): 'vacated and remanded', ('1432685', '1976/75-1407'): 'reversed', ('1733914', 'ruling/o8953385'): 'affirmed', ('2254326', 'ruling/o8997165'): 'affirmed', ('1416660', 'ruling/o9005577'): 'affirmed', ('2594242', 'ruling/o8984300'): 'affirmed', ('1367220', 'ruling/o9006587'): 'affirmed', ('2186423', 'ruling/o9126983'): 'affirmed', ('1447156', 'ruling/o9174169'): 'affirmed', ('1412445', 'ruling/o8995399'): 'affirmed', ('1428161', 'ruling/o8986801'): 'affirmed', ('2431153', 'ruling/o9201726'): 'affirmed', ('8799065', 'ruling/o8986800'): 'affirmed', ('1481015', 'ruling/o8984105'): 'affirmed', ('8711954', 'ruling/o9236610'): 'affirmed', ('2142839', '1979/79-703'): 'affirmed', ('1498070', '1985/85-6593'): 'affirmed', ('1903670', '1985/85-6593'): 'affirmed', ('1568872', '1971/70-5037'): 'affirmed', ('2246474', '2009/08-1521'): 'reversed and remanded', ('2312483', '2006/05-1240'): 'affirmed', ('1658055', '2000/99-1178'): 'reversed', ('2373753', 'ruling/o105568'): 'reversed', ('1819111', '1985/84-1379'): '',   # Northern Illinois
        ('2143986', '1976/76-208'): 'affirmed', ('2596251', 'ruling/o8986513'): 'affirmed', ('1606690', 'ruling/o8988315'): 'affirmed', ('1559248', 'ruling/o9128479'): 'affirmed',   # Western and Northern New York
        ('8854114', 'ruling/o8994321'): 'affirmed', ('8802367', 'ruling/o8983902'): 'affirmed', ('7333705', '2021/20-843'): 'reversed and remanded', ('9847007', '2023/22-842'): 'vacated and remanded',
        ('1509666', '1968/258'): 'reversed', ('2147218', '1968/370'): 'reversed and remanded', ('2510454', '2007/06-766'): 'reversed', ('7334567', '2021/20-659'): 'reversed and remanded', ('1425429', '1973/73-191'): 'reversed', ('1461249', '1970/301'): 'reversed and remanded', ('7301663', 'scdb/1934-132'): 'reversed and remanded', ('1874776', '1966/176'): 'affirmed', ('1457980', '1974/74-453'): 'reversed', ('2258977', '1974/74-337'): 'affirmed in part, reversed in part', ('1798718', '1979/79-1268'): 'reversed and remanded', ('2363858', '1985/84-1923'): 'affirmed', ('1604445', 'ruling/o9006054'): 'affirmed', ('1601875', 'ruling/o8995789'): 'affirmed', ('1691607', 'ruling/o8990540'): 'affirmed', ('8849778', 'ruling/o9010977'): 'affirmed', ('1429379', 'ruling/o9002299'): 'affirmed', ('1739012', 'ruling/o9012039'): 'affirmed', ('1966677', 'ruling/o9004337'): 'affirmed', ('1367516', 'ruling/o9006268'): 'affirmed', ('1404456', 'ruling/o8993525'): 'affirmed in part, vacated in part', ('8801819', 'ruling/o8998890'): 'affirmed', ('1428892', 'ruling/o8957624'): 'affirmed', ('8825622', 'ruling/o8182044'): 'affirmed', ('2183771', 'ruling/o9029663'): 'affirmed', ('2401459', 'ruling/o8961873'): 'dismissed', ('2349351', '1966/624'): 'vacated and remanded', ('8746298', '1961/21'): 'vacated and remanded', ('2134863', '1972/71-5685'): 'vacated and remanded', ('7328870', '2019/18-587'): 'affirmed in part', ('7328510', '2019/18-587'): 'reversed in part', ('9838560', '2020/20a87'): '',   # Eastern New York
        ('8859205', '1976/75-1255'): 'affirmed', ('1479720', '1991/91-542'): 'reversed', ('2154732', '1974/74-751'): 'reversed', ('1363046', '1979/79-198'): 'vacated and remanded', ('2098134', '1975/74-895'): 'affirmed',
        ('1568467', 'ruling/o9007319'): 'affirmed', ('1412975', 'ruling/o106926'): 'affirmed', ('1449605', 'ruling/o8985551'): 'affirmed', ('2262792', '1963/592'): 'reversed and remanded', ('8799056', '1973/72-1322'): 'vacated and remanded',
        ('2182321', '1972/72-549'): 'affirmed', ('2096057', '1971/70-188'): 'reversed', ('1469032', '1940-1955/347us483'): 'reversed', ('2246546', '1987/86-1034'): '', ('1975936', 'scdb/1936-092'): 'affirmed', ('7331620', '2018/18-281'): 'dismissed',
        
    ('2314354', '2007/07-290'): 'affirmed', ('2453223', '2007/06-1195'): 'reversed and remanded', ('2453368', '2007/06-1195'): 'reversed and remanded', ('1668378', '1987/87-1279'): 'reversed',
    ('1531559', '1983/81-757'): 'reversed', ('7329146', '2019/18-587'): 'affirmed', ('1797191', '1992/91-740'): 'affirmed', ('1873745', '1976/75-1605'): 'affirmed',
    ('2346552', '1967/9'): 'affirmed', ('1438290', '1963/461'): 'reversed and remanded', ('1441655', '1940-1955/348us26'): 'affirmed, as modified', ('1756035', 'scdb/1953-080'): 'reversed',
    ('2309270', '2008/08-322'): 'reversed and remanded', ('10635330', '2025/25-332'): 'reversed and remanded', ('4888805', '2021/21-12'): 'affirmed',
    ('8775814', 'ruling/o8192445'): 'affirmed', ('2593538', 'ruling/o8192670'): 'affirmed', ('2183136', 'ruling/o8940213'): 'affirmed', ('2002244', 'ruling/o105614'): 'reversed',
    ('1441873', 'ruling/o2466390'): 'affirmed', ('1643512', 'ruling/o9010971'): 'affirmed', ('1413548', 'ruling/o9007467'): 'affirmed', ('2245251', 'ruling/o9001967'): 'affirmed',
    ('1421743', 'ruling/o9000269'): 'affirmed', ('2339637', 'ruling/o8990541'): 'affirmed', ('1606801', 'ruling/o8987427'): 'affirmed', ('2126265', 'ruling/o8986115'): 'affirmed',
    ('2594228', 'ruling/o8984802'): 'affirmed', ('1886114', 'ruling/o9063697'): 'affirmed', ('1677640', 'ruling/o9064610'): 'affirmed', ('1791783', 'ruling/o9043255'): 'affirmed',
    ('1867561', 'ruling/o9045114'): 'affirmed', ('2478923', 'ruling/o9262325'): 'affirmed', ('2450111', 'ruling/o9259358'): 'affirmed',
    # New York
    ('8753012', '1963/62'): 'reversed and remanded', ('1603064', '1976/76-180'): 'reversed', ('1428158', '1970/1873'): 'reversed and remanded', ('2339320', '1964/50'): 'affirmed', ('1414646', '1974/74-453'): 'reversed', ('8873158', '1979/78-1369'): 'affirmed',
    ('2427150', '2008/08-453'): 'affirmed in part, reversed in part', ('2567151', '2008/08-453'): 'affirmed in part, reversed in part', ('1623344', '1970/69'): 'reversed and remanded',
    ('1575304', 'ruling/o8972449'): 'affirmed', ('1606605', 'ruling/o8987083'): 'affirmed', ('1795668', 'ruling/o8988013'): 'affirmed', ('8806728', 'ruling/o8988403'): 'affirmed', ('1743347', 'ruling/o8987429'): 'affirmed',
    ('1964126', 'ruling/o9167321'): 'affirmed', ('1472541', 'ruling/o8980497'): 'affirmed', ('2133809', 'ruling/o9000384'): 'affirmed', ('2491210', 'ruling/o140276'): 'affirmed', ('2353076', 'ruling/o8999338'): 'affirmed',
    ('8806683', 'ruling/o8986200'): 'affirmed', ('1595264', 'ruling/o9013187'): 'affirmed', ('2254592', 'ruling/o8997029'): 'affirmed', ('2290214', 'ruling/o8998277'): 'affirmed', ('2093709', 'ruling/o9022250'): 'affirmed',
    ('2125911', 'ruling/o9025869'): 'affirmed', ('2127089', 'ruling/o8979413'): 'affirmed',
    # Northern California
    ('1409448', '1959/49'): 'reversed and remanded', ('1982752', '1969/14'): 'reversed', ('8788073', '1968/438'): 'affirmed', ('1466795', '1981/81-212'): 'reversed', ('7329213', '2019/18-587'): 'vacated in part, reversed in part',
    ('1505838', 'ruling/v519-918-951830'): 'vacated and remanded', ('2284803', 'ruling/o9034251'): 'affirmed', ('2530268', 'ruling/o9185640'): 'affirmed', ('2142847', 'ruling/o109789'): 'affirmed', ('1416725', 'ruling/o9008253'): 'affirmed',
    ('1560084', 'ruling/o9006267'): 'affirmed', ('1481362', 'ruling/o8968679'): 'affirmed', ('2595682', 'ruling/o8981280'): 'affirmed', ('8806602', 'ruling/o8985980'): 'affirmed', ('2344687', 'ruling/o8993529'): 'affirmed', ('1874541', 'ruling/o9083890'): 'affirmed',
    # Massachusetts
    ('1904970', '1900-1940/297us1'): 'affirmed', ('8772152', 'scdb/1938-081'): 'affirmed', ('1820324', '1978/78-329'): 'affirmed', ('1897262', '1978/78-233'): 'reversed and remanded', ('1554969', '1978/77-69'): 'reversed and remanded', ('1463274', '1978/77-69'): 'reversed and remanded',
    ('2377911', '1981/81-213'): 'reversed and remanded', ('1461728', '1991/90-954'): 'vacated and remanded', ('1400702', '1981/80-2102'): 'affirmed', ('9731758', '2021/20-1800'): 'reversed and remanded', ('9733963', '2024/23-1141'): 'reversed and remanded',
    ('1425365', 'ruling/o8997789'): 'affirmed', ('1470941', 'ruling/o8992824'): 'affirmed', ('1428369', 'ruling/o8982959'): 'affirmed', ('2368103', 'ruling/o9010015'): 'affirmed', ('1643394', 'ruling/o9009187'): 'affirmed', ('8796684', 'ruling/o8981704'): 'affirmed',
    ('1878636', 'ruling/o8990854'): 'affirmed', ('1421410', 'ruling/o8999339'): 'affirmed', ('2362694', 'ruling/o8987505'): 'affirmed', ('1532118', 'ruling/o9014209'): 'affirmed', ('8854591', 'ruling/o9013182'): 'affirmed', ('1687991', 'ruling/o9025441'): 'affirmed',
    # Eastern Pennsylvania
    ('1868773', '1967/9'): 'affirmed', ('1367317', '1976/76-37'): 'affirmed', ('2245133', '1974/74-165'): 'reversed', ('8721932', '2013/13-354'): 'reversed and remanded', ('7333488', '2019/19-431'): 'reversed and remanded', ('2155097', '1975/74-942'): 'reversed',
    ('2154820', '1974/73-1395'): 'reversed and remanded', ('2281978', '1955/35'): 'affirmed', ('1427579', '1980/78-1841'): 'affirmed', ('1975734', '1940-1955/345us22'): 'reversed',
    ('1604484', 'ruling/o9008678'): 'affirmed', ('9342924', 'ruling/o9008443'): 'affirmed', ('1624614', 'ruling/o8987182'): 'affirmed', ('1404765', 'ruling/o8991895'): 'affirmed', ('2005366', 'ruling/o8992984'): 'affirmed', ('1953657', 'ruling/o9017271'): 'affirmed',
    ('2009624', 'ruling/o9040869'): 'affirmed', ('1489348', 'ruling/o9007024'): 'affirmed',
    # Maryland
    ('1411531', 'ruling/o9121524'): 'affirmed', ('1951608', 'ruling/o8980972'): 'affirmed', ('1878537', 'ruling/o8991215'): 'affirmed', ('1445651', 'ruling/o8990308'): 'affirmed', ('8711426', 'ruling/o9063408'): 'affirmed', ('1801253', 'ruling/o9008252'): 'affirmed', ('8849658', 'ruling/o9009196'): 'affirmed',
    ('9048874', 'ruling/o8937894'): 'affirmed', ('1893901', 'ruling/o8941815'): 'affirmed', ('1671308', 'ruling/o8960538'): 'affirmed', ('1962227', 'ruling/o9035397'): 'affirmed', ('8843668', 'scdb/1923-130'): 'affirmed', ('8728604', '2015/14-614'): 'affirmed', ('7305698', '2015/14-990'): 'reversed and remanded',
    ('10373345', 'ruling/v604-1248-24A949'): '', ('7324706', '2017/16-1436'): '', ('1739308', '1977/77-154'): '', ('1739308', '1978/77-154'): 'vacated and remanded', ('1966014', '1975/74-6212'): 'affirmed', ('7326710', '2017/17-333'): 'affirmed', ('2080834', '1971/70-5276'): 'dismissed',
        # New Jersey
        ('1682877', '1986/85-1722'): 'reversed and remanded', ('1737537', '1982/81-2057'): 'affirmed', ('1450161', 'ruling/o9048280'): 'affirmed', ('7310019', '2017/16-476'): 'reversed',
        ('8760003', 'scdb/1938-096'): 'dismissed', ('2293797', '1967/284'): 'reversed', ('1502049', '1972/72-6258'): 'reversed', ('2004647', 'ruling/o8993528'): 'affirmed',
        ('2567884', 'ruling/o9271794'): 'affirmed', ('1412533', 'ruling/o8998658'): 'affirmed', ('1460324', 'ruling/o108449'): 'affirmed', ('2149436', 'ruling/o9022518'): 'affirmed',
        # Delaware
        ('2005405', 'ruling/o8993085'): 'affirmed', ('1452656', 'ruling/o109365'): 'affirmed', ('1621413', '1963/307'): 'affirmed and remanded', ('2417282', '1999/98-1682'): 'affirmed',
        # Western and Middle Pennsylvania
        ('1409114', '1983/82-792'): 'affirmed', ('2348494', '1983/83-95'): 'reversed', ('1468392', '1976/75-554'): 'reversed and remanded', ('1460755', '1974/73-64'): 'affirmed', ('8837815', 'scdb/1942-155'): 'affirmed', ('8799479', 'ruling/o8983504'): 'affirmed', ('1502828', 'ruling/o8997527'): 'affirmed', ('1969240', 'ruling/o8982263'): 'affirmed',
        ('8770832', '1968/646'): 'reversed', ('2010936', '1974/73-5845'): 'affirmed', ('2378529', '1983/82-862'): 'affirmed', ('2289544', '2011/11-1053'): 'reversed and remanded', ('2347964', '1959/58'): 'reversed', ('1554806', '1979/78-572'): 'vacated and remanded', ('2578206', '2003/02-1580'): 'affirmed', ('2247495', '1985/84-780'): 'vacated and remanded', ('8842605', 'ruling/o9004340'): 'affirmed', ('8797500', 'ruling/o8982506'): 'affirmed', ('2011110', 'ruling/o8991900'): 'affirmed', ('1738076', 'ruling/o8985646'): 'affirmed', ('2485298', 'ruling/o9247524'): 'dismissed',
}
# the outcome where the closing words don't give it plainly
DID = {'2001/01-1385': 'reversed and remanded', '1979/79-4': 'vacated and remanded', 'scdb/1963-176': 'reversed and remanded', '1986/86-108': 'vacated and remanded', '2015/14-1280': 'reversed and remanded', '1970/89': 'reversed and remanded', '1962/142': 'affirmed', 'ruling/o9003911': 'vacated and remanded', 'scdb/1935-159': 'affirmed', '1968/3': 'vacated and remanded', '1963/69': 'affirmed', '2016/15-680': 'affirmed in part, vacated in part, and remanded', '1961/648': 'vacated and remanded', '1975/75-436': 'affirmed in part, reversed in part', '1972/72-634': 'reversed', '2003/02-1674': 'affirmed in part, reversed in part', '2007/07-320': 'reversed and remanded',
       '1981/81-395': 'reversed and remanded', 'ruling/o110906': 'affirmed',
       '1961/836': 'vacated and remanded', '1940-1955/347us439': 'affirmed', '1973/72-5704': 'vacated and remanded', '1972/72-694': 'affirmed in part, reversed in part', '1970/49': 'affirmed', '1964/491': 'reversed',
       '1983/82-729': 'affirmed in part, reversed in part', '1900-1940/299us304': 'reversed and remanded', '1969/66': 'dismissed',
       '1973/73-640': 'reversed', '1971/70-57': 'reversed', '1983/82-2083': 'vacated and remanded',
       '1960/11': 'reversed', '1969/83': 'vacated and remanded', 'scdb/1937-034': 'affirmed',
       '1977/77-653': 'reversed', '1975/74-1607': 'reversed', '1969/131': 'reversed', '2018/17-1717': 'reversed and remanded', '2018/18-726': 'vacated and remanded', 'ruling/o109159': 'affirmed'}


def js(path, mark='='):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index(mark) + len(mark):].rstrip().rstrip(';'))


def cite_key(m):
    return f"{m[1]} F. Supp. {m[2] + ' ' if m[2] else ''}{m[3]}"


def district(court=COURT):
    out = {}
    for f in sorted(glob.glob(f'site-data/district/{court}-*.js')):
        out.update({e['i']: e for e in js(f, ']=')})
    return out


def text_of(cid):
    """The Supreme Court opinion's plain text, from the site's own store"""
    name = cid.replace('/', '_') + '.js'
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        here = os.path.join('docs/data/op', name)
        try:
            s = open(here, encoding='utf-8').read() if os.path.exists(here) else urllib.request.urlopen(urllib.request.Request('https://opinions.lexconstitutio.com/scotus/op/' + name, headers={'User-Agent': 'Mozilla/5.0 (site build)'}), timeout=60).read().decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            s = ''
        os.makedirs(CACHE, exist_ok=True)
        open(p, 'w', encoding='utf-8').write(s)
    s = open(p, encoding='utf-8').read()
    if not s:
        return '', ''
    d = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
    body = '\n'.join(q[0] for o in d['ops'] for q in o['p'] + [q for f in o.get('fn') or [] for q in f[1]])
    lead = next((o for o in d['ops'] if o['k'] in ('majority', 'plurality', 'per curiam', 'percuriam', 'opinion')), d['ops'][0])
    return body, ' '.join(q[0] for q in lead['p'][-4:])


def did(t):
    """what the Court did, from its last words; '' when they don't say it plainly"""
    s = re.sub(r'\s+', ' ', t)[-420:]
    hit = re.findall(r"\b(affirmed(?: in part)?|reversed(?: in part)?|vacated(?: in part)?|remanded|dismissed)\b", s, re.I)
    w = [x.lower() for x in hit]
    if not w or 'dismissed' in w and len(set(w)) > 1:
        return 'dismissed' if w and w[-1] == 'dismissed' else ''
    main = [x for x in dict.fromkeys(w) if x != 'remanded']
    if len(main) > 1:
        return 'affirmed in part, reversed in part' if {x.split()[0] for x in main} == {'affirmed', 'reversed'} else ''
    return ' and '.join(main + (['remanded'] if 'remanded' in w and main and main[0].split()[0] in ('reversed', 'vacated') else [])) if main else ''


def find():
    dd = district()
    by_cite, often = collections.defaultdict(list), collections.Counter()
    for i, e in dd.items():
        for m in SUPP.finditer(e.get('c') or ''):
            by_cite[cite_key(m)].append(i)
        often.update(D.words(e['n']))
    cases = {c['id']: c for c in js('docs/data/scotus.js')['cases']}
    out, n = collections.defaultdict(dict), collections.Counter()
    party = lambda i, name: D.words(dd[i]['n']) & D.words(name) - D.OFFICES  # noqa: E731
    date = lambda c: str(c.get('dec') or c['y'])  # noqa: E731

    def add(i, sid, name, cite, when, disp, how):
        if (i, sid) in NOT or not 0 <= int(when[:4]) - int(dd[i]['d'][:4]) <= 14 or len(when) > 4 and when < dd[i]['d']:
            return
        old = out[i].get(sid)
        if not old or 'hrou'.index(how) < 'hrou'.index(old[5]):
            out[i][sid] = [sid, name, cite, when, disp or (old[4] if old and old[5] != 'u' else ''), how]
            n[how] += not old

    for f in sorted(glob.glob('docs/data/headnotes/*.js')):
        if 'HEADNOTES,' not in open(f, encoding='utf-8').read():
            continue
        s = open(f, encoding='utf-8').read()
        for sid, v in json.loads(s[s.index('HEADNOTES,') + 10:s.rindex('}') + 1]).items():
            h = (v.get('h') or '')[-700:]
            for m in SUPP.finditer(h):
                for i in by_cite.get(cite_key(m), []):
                    c = cases.get(sid)
                    if c and party(i, c['n']):
                        w = re.match(r"[,;]? (?:decree |judgments? )?((?:reversed|affirmed|vacated)[a-z ,]{0,50})\.", h[m.end():], re.I)
                        add(i, sid, c['n'], c.get('cit') or '', date(c), w[1].lower() if w else '', 'h')
    rows = {r[0]: r for r in js('site-data/rulings/index.js')['rows']}
    for f in sorted(glob.glob('site-data/rulings/t/*.js')):
        for rid, v in js(f, ']=').items():
            t = ' '.join(q[0] for o in v['ops'] for q in o['p'])
            r = rows.get(rid)
            for m in SUPP.finditer(t) if r else ():
                if re.search(r'(?:Reported below|below, see|' + BELOW + r')[^A-Z]{0,8}(?:[^.]{0,60}[;,] )?(?:No\. [\w-]+, )?$', t[:m.start()]) or party_in(D, dd, by_cite, m, r[2]):
                    for i in by_cite.get(cite_key(m), []):
                        add(i, 'ruling/' + rid, r[2], r[3], r[4], (r[7] or '').lower(), 'r')
    # through the appeals court
    lower = js('docs/data/sc-lower.js')
    up = collections.defaultdict(list)
    for sid, v in lower['c'].items():
        if v[0].startswith(D.UP + '-'):
            up[str(v[1])].append((sid, lower['disp'].get(str(v[3]), '')))
    for i, e in dd.items():
        for a in e.get('ap') or []:
            for sid, disp in up.get(str(a[0]), []):
                c = cases[sid]
                add(i, sid, c['n'], c.get('cit') or '', date(c), disp, 'u')
    # in the opinion
    named = collections.defaultdict(list)
    for c in cases.values():
        for w in D.words(c['n']):
            named[w].append(c)
    cand = collections.defaultdict(set)
    for i, e in dd.items():
        if SUPP.search(e.get('c') or ''):
            for w in D.words(e['n']) - D.OFFICES:
                for c in named[w] if often[w] <= 200 else ():
                    if 0 <= int(date(c)[:4]) - int(e['d'][:4]) <= 9:
                        cand[c['id']].add(i)
    D.log(f'{len(cand)} Supreme Court opinions to read')
    with concurrent.futures.ThreadPoolExecutor(16) as p:
        texts = dict(zip(cand, p.map(text_of, cand)))
    for sid, (t, last) in texts.items():
        c = cases[sid]
        for m in SUPP.finditer(t):
            for i in set(by_cite.get(cite_key(m), [])) & cand[sid]:
                before, after = t[max(0, m.start() - 90):m.start()], t[m.end():m.end() + 60]
                year = re.match(r",? ?(?:(?:at )?\d+(?:[-–]\d+)?(?:, n\. ?\d+)?,? ?)?(?:and n\. \d+ )?\((?:" + IN_CITE + r")?(\d{4})", after)
                if ' v. ' not in before and 'In re' not in before and (year and year[1] in (dd[i]['d'][:4], str(int(dd[i]['d'][:4]) + 1)) or re.match(r'\.? ?(?:[;,.\n]|$)', after)):
                    add(i, sid, c['n'], c.get('cit') or '', date(c), did(last), 'o')
    for (i, sid), disp in READ.items():
        if i in dd:
            r = rows[sid[7:]] if sid.startswith('ruling/') else None
            c = cases.get(sid)
            out[i][sid] = [sid, r[2] if r else c['n'], r[3] if r else c.get('cit') or '', r[4] if r else date(c), disp, 'm']
    for i, m in out.items():
        for sid, x in m.items():
            low = lower['c'].get(sid)
            if low and x[5] != 'm' and low[0].startswith(D.UP + '-'):      # the judgment before the Court was the appeals court's
                x[4], x[5] = lower['disp'].get(str(low[3]), '') or x[4], 'u'
            x[4] = DID.get(sid, x[4])
    for (i, sid) in (('2142839', '1979/79-703'), ('1498070', '1985/85-6593'), ('1903670', '1985/85-6593'), ('1568872', '1971/70-5037'), ('2246474', '2009/08-1521'), ('2312483', '2006/05-1240'), ('1658055', '2000/99-1178'), ('2373753', 'ruling/o105568'), ('1819111', '1985/84-1379'),
                     ('2510454', '2007/06-766'), ('7334567', '2021/20-659'), ('1425429', '1973/73-191'), ('1461249', '1970/301'), ('7301663', 'scdb/1934-132'), ('2258977', '1974/74-337'), ('2363858', '1985/84-1923'), ('8801819', 'ruling/o8998890'), ('2183771', 'ruling/o9029663'), ('8746298', '1961/21'), ('2134863', '1972/71-5685'),
                     ('2314354', '2007/07-290'), ('2453223', '2007/06-1195'), ('2453368', '2007/06-1195'), ('1668378', '1987/87-1279'), ('1531559', '1983/81-757'), ('1797191', '1992/91-740'), ('2002244', 'ruling/o105614'), ('1604159', '1975/75-436'),
                     ('1599785', '1994/93-1170'), ('2662368', '2014/13-1080'),
                     ('1428158', '1970/1873'), ('2339320', '1964/50'), ('1414646', '1974/74-453'), ('2427150', '2008/08-453'), ('2567151', '2008/08-453'), ('1468212', '1991/90-1059'), ('8768753', '1966/456'),
                     ('2347562', '1979/78-1654'), ('1416904', '1978/77-961'),
                     ('2127361', '1971/70-57'), ('1460765', '1983/82-2083'), ('7329213', '2019/18-587'), ('1505838', 'ruling/v519-918-951830'), ('2284803', 'ruling/o9034251'), ('8753012', '1963/62'),
                     ('1400702', '1981/80-2102'), ('1461728', '1991/90-954'), ('1904970', '1900-1940/297us1'), ('1735853', 'scdb/1937-034'), ('9731758', '2021/20-1800'), ('9733963', '2024/23-1141'),
                     ('1981212', '1982/82-411'), ('1479720', '1991/91-542'), ('2154732', '1974/74-751'), ('2262792', '1963/592'), ('8799056', '1973/72-1322'), ('2182321', '1972/72-549'), ('2096057', '1971/70-188'), ('2246546', '1987/86-1034'),
                     ('1975936', 'scdb/1936-092'), ('1367317', '1976/76-37'), ('8721932', '2013/13-354'), ('7333488', '2019/19-431'), ('2155097', '1975/74-942'), ('2154820', '1974/73-1395'), ('2281978', '1955/35'),
                     ('1427579', '1980/78-1841'), ('7331061', '2020/19-123'),
                     ('1409114', '1983/82-792'), ('2348494', '1983/83-95'), ('1468392', '1976/75-554'), ('1460755', '1974/73-64'), ('8837815', 'scdb/1942-155'), ('8770832', '1968/646'), ('2010936', '1974/73-5845'), ('2378529', '1983/82-862'), ('2289544', '2011/11-1053'), ('2347964', '1959/58'), ('1554806', '1979/78-572'),
                     ('7317047', '2018/17-1717'), ('8728604', '2015/14-614'), ('7305698', '2015/14-990'), ('7324706', '2017/16-1436'), ('10373345', 'ruling/v604-1248-24A949'), ('1739308', '1977/77-154'), ('1739308', '1978/77-154'),
                     ('2080834', '1971/70-5276'), ('1962227', 'ruling/o9035397'),
                     ('1682877', '1986/85-1722'), ('7310019', '2017/16-476'), ('2293797', '1967/284'), ('2149436', 'ruling/o9022518'), ('8802367', 'ruling/o8983902'), ('7333705', '2021/20-843'), ('9847007', '2023/22-842')):
        if sid in out.get(i, {}):
            out[i][sid][5] = 'u'
    res = {i: sorted(m.values(), key=lambda x: x[3]) for i, m in sorted(out.items()) if m}
    open(OUT, 'w', encoding='utf-8', newline='').write('{\n' + ',\n'.join(json.dumps(k) + ':' + json.dumps(v, ensure_ascii=False) for k, v in res.items()) + '\n}\n')
    D.log(f"{len(res)} district decisions, {len({x[0] for v in res.values() for x in v})} Supreme Court cases and rulings, first evidence {dict(n)}")


def party_in(D, dd, by_cite, m, name):
    return any(D.words(dd[i]['n']) & D.words(name) - D.OFFICES for i in by_cite.get(cite_key(m), []))


def publish():
    out = {}
    index = {k: district(k) for k in D.COURTS}
    for k, i, v in ((k, i, v) for k in D.COURTS for i, v in D.supreme(k).items()):
        e = index[k].get(i)
        for sid, name, cite, when, disp, how in v if e else ():
            out.setdefault(sid, []).append([k, e['d'][:4], i, e['n'], e.get('c') or e.get('no') or '', disp, how])
    for v in out.values():
        v.sort(key=lambda x: (x[1], x[2]), reverse=True)
    open('docs/data/sc-district.js', 'w', encoding='utf-8', newline='').write('window.SC_DISTRICT=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
    D.log(f'sc-district.js: {len(out)} Supreme Court cases and rulings')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--find', action='store_true')
    ap.add_argument('--publish', action='store_true')
    ap.add_argument('--court', choices=list(D.COURTS), default='dcd')
    a = ap.parse_args()
    if a.find:
        find()
    if a.publish:
        publish()
