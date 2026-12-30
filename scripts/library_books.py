"""Full texts for the library reader, from Wikisource and Project Gutenberg (public-domain texts; Wikisource
transcriptions are CC BY-SA, Project Gutenberg texts are public domain in the U.S.; the source is credited on every page
of the reader).

Wikisource works (WIKISOURCE): the root page's table of contents is read in order, each chapter page is fetched through
the MediaWiki API (one request every ~2 seconds; cached in data/raw/library/<id>/), headers, footnote markers and
editing links are dropped, and paragraphs and headings are kept.
Project Gutenberg works (GUTENBERG): the HTML edition of each eBook is downloaded once (from gutenberg.org, or from one
of Project Gutenberg's official mirrors when the main site is down; cached in data/raw/library/gutenberg/<n>.html), the
licence header and footer, tables of contents, footnotes and page numbers are dropped, and the text is split into parts
at its chapter headings.
Collections (COLLECTIONS) gather shorter works into one book, a part per essay or letter: pamphlets transcribed by the
Text Creation Partnership's Evans collection (Evans-TCP, Phase I, released under CC0; the TEI XML is read from the TCP
repositories on GitHub and cached in data/raw/library/tcp/; letters the transcribers could not read are shown as ◊) and
single Wikisource pages.
Output, one small file per part so the reader loads only what is read:
  site-data/lib/<id>.js        window.LIB_BOOKS[id] = {id, title, author, year, src, srcName, license, toc: [[title, words], ...]}
  site-data/lib/<id>-<n>.js    window.LIB_CHS['<id>-<n>'] = {id, n, t, b: [[kind, text], ...]}  kind: 'h' heading, 'p' paragraph
  docs/data/lib-index.js       window.LIB_INDEX = [{id, title, author, year, corner, chapters, words, srcName}, ...]
Run from the repo root:  python scripts/library_books.py [book id ...]
"""
import html, json, os, re, sys, time, urllib.parse, urllib.request

UA = {'User-Agent': 'LexConstitutio/1.0 (static site build)'}
RAW = 'data/raw/library'
OUT = 'site-data/lib'
WIKISOURCE = [
    # id, title, author, year, Wikisource root page, Originalist's Corner source id it stands for ('' if none)
    ('story', 'Commentaries on the Constitution of the United States', 'Joseph Story', '1833',
     'Commentaries on the Constitution of the United States', 'story'),
    ('blackstone', 'Commentaries on the Laws of England', 'William Blackstone', '1765–1769',
     'Commentaries on the Laws of England', 'blackstone'),
    ('spirit-of-laws', 'The Spirit of Laws', 'Montesquieu', '1748 (Nugent trans., 1758 ed.)', 'The Spirit of Laws (1758)', ''),
    ('notes-virginia', 'Notes on the State of Virginia', 'Thomas Jefferson', '1785 (1802 ed.)', 'Notes on the State of Virginia (1802)', ''),
    ('cato', "Cato's Letters", 'John Trenchard and Thomas Gordon', '1720–1723', "Cato's Letters", '', "Cato's Letter No. "),
    ('otis', 'The Rights of the British Colonies Asserted and Proved', 'James Otis', '1764',
     'The Rights of the British Colonies Asserted and Proved', ''),
    ('thoughts-government', 'Thoughts on Government', 'John Adams', '1776', 'Thoughts on Government', ''),
    ('summary-view', 'A Summary View of the Rights of British America', 'Thomas Jefferson', '1774',
     'A Summary View of the Rights of British America', ''),
    ('farrand-3', 'The Records of the Federal Convention of 1787, Volume III: Letters, Recollections and Documents',
     'Max Farrand (ed.)', '1787–1837 (pub. 1911)', 'The Records of the Federal Convention of 1787/Volume 3', ''),
]
GUTENBERG = [
    # id, title, author, year, eBook numbers (volumes in order), Corner source id, options
    ('madison', 'The Journal of the Debates in the Convention which Framed the Constitution', 'James Madison',
     '1787 (Hunt ed., 1908)', [40861, 41095], 'madison',
     {'title_re': r'^((?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)[\s,]+\w+\.?\s+\d+(?:st|nd|rd|th|d)?)'}),
    ('tocqueville', 'Democracy in America', 'Alexis de Tocqueville', '1835–1840 (Reeve trans.)', [815, 816], '', {}),
    ('common-sense', 'Common Sense', 'Thomas Paine', '1776', [147], '', {}),
    ('farmer-letters', 'Letters from a Farmer in Pennsylvania', 'John Dickinson', '1767–1768', [47111], '', {}),
    ('novanglus', 'Novanglus and Massachusettensis', 'John Adams and Daniel Leonard', '1774–1775', [45205], '', {}),
    ('grotius', 'The Rights of War and Peace', 'Hugo Grotius', '1625 (Campbell trans.)', [46564], '', {}),
    ('lincoln-speeches', 'Noted Speeches of Abraham Lincoln, Including the Lincoln–Douglas Debate', 'Abraham Lincoln', '1838–1865', [48364], '', {}),
    ('ford-essays', 'Essays on the Constitution of the United States, Published During Its Discussion by the People',
     'Paul Leicester Ford (ed.): Agrippa, Cato, Sydney, Luther Martin, the Landholder and others', '1787–1788 (pub. 1892)', [31891], '',
     {'smart': True, 'drop_front': True, 'rename': {
         'A Letter to the Landholder. by William Williams': 'A Letter to the Landholder, by William Williams',
         'The Letters of a Countryman. Written by Roger Sherman': 'The Letters of a Countryman, Written by Roger Sherman',
         'The Letters of Sydney. Written by Robert Yates': 'The Letters of Sydney, Written by Robert Yates'}}),
    ('ford-pamphlets', 'Pamphlets on the Constitution of the United States, Published During Its Discussion by the People',
     'Paul Leicester Ford (ed.): Gerry, Jay, Dickinson, Mason, Iredell, Richard Henry Lee and others', '1787–1788 (pub. 1888)', [47110], '',
     # part titles in the library's style; Ford's attributions are kept (the Columbian Patriot is now known to be Mercy Otis
     # Warren, and the Federal Farmer is no longer credited to Richard Henry Lee)
     {'invert_name': True, 'drop_front': True, 'rename': {
         'Elbridge Gerry, Observations on the New Constitution, and on the Federal and State Conventions. By a Columbian Patriot':
             '"A Columbian Patriot" (Mercy Otis Warren), Observations on the New Constitution',
         'Noah Webster, An Examination into the leading principles of the Federal Constitution. By a Citizen of America':
             'Noah Webster, An Examination into the Federal Constitution',
         'John Jay, An Address to the People of the State of New York, on the subject of the Constitution. By a Citizen of New York':
             'John Jay, An Address to the People of the State of New York',
         'Melancthon Smith, Address to the People of the State of New York. By a Plebeian':
             'Melancton Smith ("A Plebeian"), Address to the People of the State of New York',
         'Pelatiah Webster, The Weakness of Brutus exposed: or some remarks in vindication of the Constitution. By a Citizen of Philadelphia':
             'Pelatiah Webster, The Weakness of Brutus Exposed',
         'Tench Coxe, An Examination of the Constitution of the United States of America. By an American Citizen':
             'Tench Coxe ("An American Citizen"), An Examination of the Constitution',
         'Alexander Contee Hanson, Remarks on the Proposed Plan of a Federal Government. By Aristides':
             'Alexander Contee Hanson ("Aristides"), Remarks on the Proposed Plan',
         'Richard Henry Lee, Observations of the System of Government proposed by the late Convention. By a Federal Farmer':
             'The Federal Farmer, Observations on the System of Government',
         'James Iredell, Observations on George Mason’s Objections to the Federal Constitution. By Marcus':
             'James Iredell ("Marcus"), Observations on George Mason’s Objections',
         'David Ramsay, An Address to the Freemen of South Carolina on the Federal Constitution. By Civis':
             'David Ramsay ("Civis"), An Address to the Freemen of South Carolina'}}),
    ('hume-political', 'Political Discourses', 'David Hume', '1752 (Scott Library ed.)', [59792], '',
     {'drop_front': True, 'drop_re': r'^NOTES?, ', 'skip_re': r'^alphabetical arrangement'}),
    ('aristotle-politics', 'A Treatise on Government', 'Aristotle', 'c. 335 BC (translated by William Ellis)', [6762], '',
     {'book_re': r'^Book [IVX]+$', 'rename': {'A Treatise on Government': 'Book I', 'By Aristotle': 'Title page'}}),
    ('hobbes-leviathan', 'Leviathan', 'Thomas Hobbes', '1651', [3207], '', {}),
    ('rousseau-social-contract', 'The Social Contract and Discourses', 'Jean-Jacques Rousseau', '1762 (Cole trans.)', [46333], '', {}),
    ('machiavelli-discourses', 'Discourses on the First Decade of Titus Livius', 'Niccolò Machiavelli', 'c. 1517 (Thomson trans.)', [10827], '', {}),
    ('lincoln-douglas', 'The Lincoln–Douglas Debates of 1858', 'Abraham Lincoln and Stephen A. Douglas', '1858 (Lapsley ed.)', [2655, 2656], '',
     {'drop_front': True, 'vol_labels': ['', ''],
      'nosplit_re': r"^(?:VOLUME |THE (?:PAPERS|WRITINGS|LINCOLN-DOUGLAS)|Mr\.? (?:LINCOLN|DOUGLAS)|INTERROGATORIES|CAMPBELL)", 'rename': {
          'First Joint Debate, at Ottawa': 'First Joint Debate, at Ottawa, August 21, 1858',
          'Second Joint Debate, at Freeport': 'Second Joint Debate, at Freeport, August 27, 1858',
          'Third Joint Debate, at Jonesboro': 'Third Joint Debate, at Jonesboro, September 15, 1858',
          'Lincoln and Douglas Fourth Debate, at Charleston, September 18, 1858': 'Fourth Joint Debate, at Charleston, September 18, 1858',
          'Last Debate, at Alton, October 15, 1858': 'Seventh Joint Debate, at Alton, October 15, 1858'}}),
    ('webster-speeches', 'Select Speeches, 1817–1845', 'Daniel Webster', '1817–1845 (George ed.)', [7600], '',
     {'drop_front': True, 'nosplit_re': r'^Select Speeches', 'skip_re': r'^biographical'}),
    ('blaine-congress-2', 'Twenty Years of Congress, Volume II: From Lincoln to Garfield', 'James G. Blaine', '1886', [20065], '',
     {'start_re': r'^Twenty Years of Congress$', 'start_last': True, 'toc_titles': True, 'smart': True,
      'skip_re': r'^(?:twenty years of congress|list of steel portraits)$|^(?:annual production of gold|years\. gold)'}),
    ('douglass-writings', 'Writings and Addresses on Reconstruction and Civil Rights', 'Frederick Douglass', '1866–1886', [99, 67919], '',
     {'drop_front': True, 'nosplit_re': r'^by Frederick', 'vol_labels': ['Collected Articles', 'Three Addresses'], 'rename': {
         'In Louisville, KY': 'Address at Louisville, Kentucky, 1883', 'In Louisville, KY., 1883': 'Address at Louisville, Kentucky, 1883',
         'In Washington, D. C., 1885': 'Address at Washington, D.C., 1885', 'In Washington, D. C., 1886': 'Address at Washington, D.C., 1886'}}),
    # added November 2026: English precedents, the Revolutionary argument, framing histories, early practice, Reconstruction
    ('mckechnie-magna-carta', 'Magna Carta: A Commentary on the Great Charter of King John', 'William Sharp McKechnie',
     '1215 (commentary, 1905)', [65363], '',
     {'drop_front': True, 'stop_re': r'^Select Bibliography', 'resplit': {r'^Magna Carta$': 'h3'},
      'title_sub': [(r'^PART V\.?$', 'Part V. Manuscripts, Editions and Commentaries')],
      'rename': {'Historical Introduction': 'Historical Introduction: Part I. Events Leading to Magna Carta',
                 'Text, Translation, and Commentary': 'Text, Translation and Commentary: Preamble'}}),
    ('hallam-constitutional', 'The Constitutional History of England from Henry VII to George II', 'Henry Hallam',
     '1827 (Everyman ed.)', [39711, 42179, 44410], '',
     {'drop_front': True, 'sub_title': True, 'skip_re': r'^(?:preface|introduction|bibliography)', 'vol_labels': ['', '', ''],
      'vol_opt': {1: {'split': 'h3'}},
      'title_sub': [(r'^CHAPTER ([XVI]+) (?=[A-Z])', r'CHAPTER \1: ')]}),
    ('milton-areopagitica', 'Areopagitica: A Speech for the Liberty of Unlicensed Printing', 'John Milton', '1644', [608], '', {}),
    ('price-civil-liberty', 'Two Tracts on Civil Liberty, the War with America, and the Debts and Finances of the Kingdom', 'Richard Price',
     '1776–1777', [57970], '',
     {'drop_front': True, 'skip_re': r'^(?:corrections|a summary view and comparison)',
      'title_sub': [(r'^PART I\. SUPPLEMENTAL.*', 'Additional Observations, Part I: The Nature and Value of Civil Liberty'),
                    (r'^PART II\. CONTAINING.*', 'Additional Observations, Part II: Remarks on the Budget Speech of 1776')],
      'rename': {'General Introduction': 'General Introduction (1778)',
                 'Observations, &C': 'Observations on the Nature of Civil Liberty (1776), Part I',
                 'Part II': 'Observations on the Nature of Civil Liberty, Part II: The War with America',
                 'Introduction': 'Additional Observations (1777): Introduction',
                 'Part III': 'Additional Observations, Part III: The War and the National Debt',
                 'Supplement to Section III Part II': 'Additional Observations: Supplement on Public Loans'}}),
    ('burke-america', 'Speeches on American Taxation and Conciliation with the Colonies, and to the Electors of Bristol', 'Edmund Burke',
     '1774–1777', [15198], '',
     {'drop_front': True, 'stop_re': r'^Two Letters to Gentlemen', 'skip_re': r'^The Works of', 'nosplit_re': r'^(?:PREFACE|SPEECH)\.$', 'rename': {
         'Speech on American Taxation. April 19, 1774': 'Speech on American Taxation (April 19, 1774)',
         'Speeches at His Arrival at Bristol, and at the Conclusion of the Poll. 1774': 'Speeches at Bristol (1774): Editor’s Advertisement',
         'Speech at His Arrival at Bristol': 'Speech at His Arrival at Bristol (1774)',
         'Speech on Moving His Resolutions for Conciliation with the Colonies. March 22, 1775': 'Speech on Conciliation with the Colonies (March 22, 1775)'},
      'title_sub': [(r'^SPEECH TO THE ELECTORS OF BRISTOL.*', 'Speech to the Electors of Bristol at the Conclusion of the Poll (1774)'),
                    (r'^A LETTER TO JOHN FARR AND JOHN HARRIS.*', 'Letter to the Sheriffs of Bristol on the Affairs of America (1777)')]}),
    ('paine-crisis', 'The American Crisis', 'Thomas Paine', '1776–1783 (Conway ed.)', [3741], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^1774',
      'title_sub': [(r'^THE CRISIS\.? ([IVX]+)\.?\s*\(?([^)]*?)\)?$', r'The Crisis \1: \2'), (r'^THE CRISIS\.? ([IVX]+)\.?$', r'The Crisis \1')]}),
    ('paine-rights', 'Rights of Man', 'Thomas Paine', '1791–1792 (Conway ed.)', [3742], '',
     {'drop_front': True, 'smart': True, 'skip_re': r'^(?:by thomas paine|1779)', 'nosplit_re': r'^RIGHTS OF MAN(?: PART II)?\.?$',
      'title_sub': [(r"^PAINE'S PREFACE TO THE (ENGLISH|FRENCH) EDITION$", r'PART THE FIRST: PREFACE TO THE \1 EDITION'),
                    (r'^RIGHTS OF MAN\. PART THE FIRST.*', 'PART THE FIRST: BEING AN ANSWER TO MR. BURKE’S ATTACK ON THE FRENCH REVOLUTION'),
                    (r'^OBSERVATIONS ON THE DECLARATION OF RIGHTS$', 'PART THE FIRST: OBSERVATIONS ON THE DECLARATION OF RIGHTS'),
                    (r'^RIGHTS OF MAN\. PART SECOND.*', 'PART SECOND: FRENCH TRANSLATOR’S PREFACE'),
                    (r'^(PREFACE|INTRODUCTION|APPENDIX)\.?$', r'PART SECOND: \1'),
                    (r'^CHAPTER ([IV]+)\. ', r'PART SECOND, CHAPTER \1: '),
                    (r"^EDITOR'S INTRODUCTION\.?$", 'EDITOR’S INTRODUCTION (MONCURE D. CONWAY)'),
                    (r"^THE AUTHOR'S NOTES.*", 'THE AUTHOR’S NOTES')]}),
    ('curtis-history', 'History of the Origin, Formation, and Adoption of the Constitution of the United States', 'George Ticknor Curtis',
     '1854–1858', [40400, 40679], '',
     {'drop_front': True, 'sub_title': True, 'book_re': r'^Book [IVX]+\b', 'smart': True, 'skip_re': r'^By George Ticknor'}),
    ('annual-messages', 'Annual Messages to Congress, 1790–1816', 'George Washington, John Adams, Thomas Jefferson and James Madison',
     '1790–1816', [5010, 5011, 5012, 5013], '',
     {'drop_front': True, 'split': 'h2', 'vol_labels': ['', '', '', ''], 'head_text': True,
      'head_re': r'^State of the Union Address (?:George Washington|John Adams|Thomas Jefferson|James Madison) \w+ \d',
      'title_sub': [(r'^State of the Union Address (?:George |John |Thomas |James )?(\w+) (.*)$', r'\1, Annual Message, \2')]}),
    ('marshall-washington', 'The Life of George Washington', 'John Marshall', '1804–1807 (1926 reprint)',
     [18591, 18592, 18593, 18594, 18595], '',
     {'drop_front': True, 'sub_title': True, 'smart': True,
      'skip_re': r"^(?:publisher's preface|illustrations|list of illustrations|the life|george washington|american forces|first president|united states|an introduction|introduction|independence|by john marshall)$"}),
    ('tucker-slavery', 'A Dissertation on Slavery, with a Proposal for the Gradual Abolition of It, in the State of Virginia',
     'St. George Tucker', '1796', [32239], '', {'drop_front': True, 'smart': True}),
    ('dred-scott', 'Dred Scott v. Sandford: The Decision and the Opinions of the Judges', 'Supreme Court of the United States (Howard’s report)',
     '1857', [31425], '',
     {'drop_front': True, 'split': 'h2',
      'head_re': r'^Mr\. (?:Chief )?Justice (?:[A-Z]{2,}|McLEAN)(?: dissenting| delivered the opinion of the court)?\.$',
      'rename': {'December Term, 1856': 'The Case and the Arguments',
                 'Mr. Chief Justice TANEY delivered the opinion of the court': 'Opinion of the Court, Chief Justice Taney',
                 'Mr. Justice WAYNE': 'Justice Wayne, concurring', 'Mr. Justice NELSON': 'Justice Nelson, concurring',
                 'Mr. Justice GRIER': 'Justice Grier, concurring', 'Mr. Justice DANIEL': 'Justice Daniel, concurring',
                 'Mr. Justice CAMPBELL': 'Justice Campbell, concurring', 'Mr. Justice CATRON': 'Justice Catron, concurring',
                 'Mr. Justice McLEAN dissenting': 'Justice McLean, dissenting', 'Mr. Justice CURTIS dissenting': 'Justice Curtis, dissenting'}}),
    ('ross-impeachment', 'History of the Impeachment of Andrew Johnson', 'Edmund G. Ross', '1896', [2442], '',
     {'drop_front': True, 'smart': True, 'title_sub': [(r'^CHAPTER (\w+)\. — ', r'CHAPTER \1: '), (r'^CHAPTER 1:', 'CHAPTER I:')],
      'rename': {'By Edmund G. Ross': 'Preface'}}),
    ('lynch-reconstruction', 'The Facts of Reconstruction', 'John R. Lynch', '1913', [16158], '',
     {'drop_front': True, 'smart': True, 'sub_title': True, 'skip_re': r'^the facts of reconstruction$', 'rename': {'John R. Lynch': 'Preface'}}),
]


COLLECTIONS = [
    ('locke', 'Two Treatises of Government', 'John Locke', '1690 (first edition)', 'locke', [
        ('First Treatise · {head}', 'tcp', 'A48901', {'type': 'chapter', 'within': {'type': 'book', 'n': '1'}}),
        ('Second Treatise · {head}', 'tcp', 'A48901', {'type': 'chapter', 'within': {'type': 'book', 'n': '2'}}),
    ]),
    ('sidney', 'Discourses Concerning Government', 'Algernon Sidney', '1698', '', [
        ('Chapter I · {head}', 'tcp', 'A60214', {'type': 'section', 'within': {'type': 'chapter', 'n': '1'}}),
        ('Chapter II · {head}', 'tcp', 'A60214', {'type': 'section', 'within': {'type': 'chapter', 'n': '2'}}),
        ('Chapter III · {head}', 'tcp', 'A60214', {'type': 'section', 'within': {'type': 'chapter', 'n': '3'}}),
    ]),
    ('oceana', 'The Commonwealth of Oceana', 'James Harrington', '1656', '', [
        ('{head}', 'tcp', 'A45613', {'type': 'part'}),
        ('The Corollary', 'tcp', 'A45613', {'type': 'corollary'}),
    ]),
    # id, title, author line, year, Corner source id, [(part title, source, page or eBook, selector)]
    # source 'tcp': selector picks divisions of the TEI body: {'type': ..., 'head': regex}; the part title may use {num}
    # (the Roman numeral in the division's heading) or {head}; 'ws': a Wikisource page
    ('antifederalists', 'The Anti-Federalists',
     'Centinel, the Federal Farmer, the Pennsylvania Minority, Edmund Randolph, Mercy Otis Warren, James Monroe', '1787–1788', 'antifederalist', [
        ('Centinel No. {num}', 'tcp', 'N16599', {'type': 'letter', 'head': r'^CENTINEL'}),
        ('Federal Farmer, Letter {num}', 'tcp', 'N15980', {'type': 'letter'}),
        ('The Address and Reasons of Dissent of the Minority of the Convention of Pennsylvania', 'tcp', 'N16599', {'type': 'reasons_of_dissent'}),
        ('Edmund Randolph, Letter on the Federal Constitution', 'tcp', 'N16126', {'type': 'letter', 'head': r'^A LETTER OF HIS EXCELLENCY'}),
        ('Mercy Otis Warren ("A Columbian Patriot"), Observations on the New Constitution', 'tcp', 'N16431', {'type': 'text'}),
        ('James Monroe, Observations upon the Proposed Plan of Federal Government', 'tcp', 'N16547', {'type': 'text'}),
        ('James Monroe, Observations upon the Proposed Plan of Federal Government (continued): the Plan Examined', 'tcp', 'N16547', {'type': 'discussion_of_constitution'}),
    ]),
    ('federalist-pamphlets', 'Federalist Pamphlets', 'James Wilson, Tench Coxe, Alexander Contee Hanson', '1787–1788', '', [
        ("James Wilson, State House Yard Speech (October 6, 1787)", 'tcp', 'N16378', {'type': 'speech'}),
        ('Tench Coxe, An Examination of the Constitution, No. {num}', 'tcp', 'N16378', {'type': 'part'}),
        ('Alexander Contee Hanson ("Aristides"), Remarks on the Proposed Plan of a Federal Government', 'tcp', 'N16445', {'type': 'text'}),
    ]),
    ('wilson-considerations', 'Considerations on the Nature and Extent of the Legislative Authority of the British Parliament', 'James Wilson', '1774', '', [
        ('James Wilson, Considerations on the Nature and Extent of the Legislative Authority of the British Parliament (1774)', 'tcp', 'N10883', {}),
    ]),
    # later periods (the library lists these apart from the founding era: era 'later')
    ('union-slavery-war', 'Union, Slavery and Civil War: Documents, 1830–1865', 'Webster, Jackson, the Seneca Falls Convention, Douglass, Lincoln and others', '1830–1865', '', [
        ("Daniel Webster, Second Reply to Hayne (1830)", 'ws', 'The Great Speeches and Orations of Daniel Webster/The Reply to Hayne', None),
        ("Andrew Jackson, Proclamation Regarding Nullification (1832)", 'ws', 'Proclamation 43', None),
        ('Declaration of Sentiments, Seneca Falls Convention (1848)', 'ws', 'Declaration of Sentiments', None),
        ('Frederick Douglass, What to the Slave Is the Fourth of July? (1852)', 'ws', 'What to the Slave Is the Fourth of July?', None),
        ('Abraham Lincoln, "A House Divided" (1858)', 'ws', 'Life and Works of Abraham Lincoln/Volume 4/A House Divided Against Itself Cannot Stand', None),
        ('South Carolina, Declaration of the Causes of Secession (1860)', 'ws', 'Declaration of the Immediate Causes Which Induce and Justify the Secession of South Carolina from the Federal Union', None),
        ("Abraham Lincoln, First Inaugural Address (1861)", 'ws', "Abraham Lincoln's First Inaugural Address", None),
        ('Alexander H. Stephens, "Cornerstone" Speech (1861)', 'ws', 'Cornerstone Speech', None),
        ('Abraham Lincoln, Emancipation Proclamation (1863)', 'ws', 'Proclamation 95 (1863)', None),
        ('Abraham Lincoln, Gettysburg Address (1863)', 'ws', 'Gettysburg Address (Bliss copy)', None),
        ("Abraham Lincoln, Second Inaugural Address (1865)", 'ws', "Abraham Lincoln's Second Inaugural Address", None),
    ]),
    ('twentieth-century', 'Twentieth-Century Documents', 'Du Bois, Wilson, Roosevelt, Truman, Eisenhower, Johnson', '1903–1965', '', [
        ('W. E. B. Du Bois, "The Talented Tenth" (1903)', 'ws', 'The Talented Tenth', None),
        ('Woodrow Wilson, The Fourteen Points (1918)', 'ws', 'Fourteen Points Speech', None),
        ('Franklin D. Roosevelt, Executive Order 9066 (1942)', 'ws', 'Executive Order 9066', None),
        ('Harry S. Truman, Executive Order 9981 (1948)', 'ws', 'Executive Order 9981', None),
        ("Dwight D. Eisenhower, Farewell Address (1961)", 'ws', "Eisenhower's farewell address (press copy)", None),
        ('Lyndon B. Johnson, "We Shall Overcome" (1965)', 'ws', 'We Shall Overcome (Johnson)', None),
    ]),
    ('state-papers', 'State Papers of the Early Republic', 'Congress, Thomas Jefferson, James Madison', '1789–1800', '', [
        ('Amendments Proposed by Congress to the States (1789)', 'tcp', 'N17725', {'type': 'amendments'}),
        ('Kentucky Resolutions of 1799', 'ws', 'Kentucky Resolutions of 1799', None),
        ("Madison's Report on the Virginia Resolutions (1800)", 'ws', "Madison's Report on the Virginia Resolutions", None),
    ]),
    # early sources assigned in law school syllabi (added Nov 2026): Avalon Project pages ('html', the document between
    # its title and its source note), Wikisource pages ('ws') and constitution.org pages cached for the Corner ('html')
    ('charters-liberty', 'Charters and Declarations of Liberty, 1215–1775', 'King John, Parliament, the Pilgrims, Massachusetts, Connecticut, the Continental Congresses', '1215–1775', '', [
        ('Magna Carta (1215)', 'ws', 'Magna Carta (trans. Davis)', None),
        ('The Petition of Right (1628)', 'ws', 'Petition of Right', None),
        ('The Habeas Corpus Act (1679)', 'ws', 'Habeas Corpus Act 1679', None),
        ('The Mayflower Compact (1620)', 'html', 'https://avalon.law.yale.edu/17th_century/mayflower.asp', None),
        ('The Fundamental Orders of Connecticut (1639)', 'html', 'https://avalon.law.yale.edu/17th_century/order.asp', None),
        ('The Massachusetts Body of Liberties (1641)', 'ws', 'Massachusetts Body of Liberties', None),
        ('The Trial of John Peter Zenger: Andrew Hamilton’s Argument for the Defense (1735)', 'tcp', 'N03372', {'type': 'day', 'start': r'Mr\. Attorney General opened the Information', 'end': r'three Huzzas in the Hall'}),
        ('James Otis, Argument against the Writs of Assistance (1761), as Noted by John Adams', 'ia', 'worksjohnadams02adamrich', {'start': 'The following abstract of the argument in the cause of writs', 'end': 'That of 6 Anne can prove no more.', 'fix': [('those Very places', 'those very places'), ('moment In', 'moment. In'), ('subject And', 'subject. And'), ('sufficient This', 'sufficient. This'), ('Parliament In', 'Parliament. In'), ('account Thus', 'account. Thus'), ('writ Let', 'writ. Let'), ('it Not', 'it. Not'), ('subject No', 'subject. No')]}),
        ('Entick v. Carrington (1765)', 'ws', 'Entick v Carrington', None),
        ('Resolutions of the Stamp Act Congress (1765)', 'html', 'https://avalon.law.yale.edu/18th_century/resolu65.asp', None),
        ('The Virginia Resolves against the Stamp Act (1765)', 'ws', 'Virginia Resolutions Against the Stamp Act', None),
        ('Declaration and Resolves of the First Continental Congress (1774)', 'html', 'https://avalon.law.yale.edu/18th_century/resolves.asp', None),
        ('Declaration of the Causes and Necessity of Taking Up Arms (1775)', 'html', 'https://avalon.law.yale.edu/18th_century/arms.asp', None),
    ]),
    ('state-constitutions', 'The First State Constitutions, 1776–1780', 'The constitutional conventions of Virginia, New Hampshire, New Jersey, Delaware, Georgia, Vermont, South Carolina and Massachusetts', '1776–1780', '', [
        ('Virginia Constitution (1776)', 'ws', 'Constitution of Virginia, 1776', None),
        ('New Hampshire Constitution (1776)', 'html', 'https://avalon.law.yale.edu/18th_century/nh09.asp', None),
        ('New Jersey Constitution (1776)', 'html', 'https://avalon.law.yale.edu/18th_century/nj15.asp', None),
        ('Delaware Constitution (1776)', 'html', 'https://avalon.law.yale.edu/18th_century/de02.asp', None),
        ('Georgia Constitution (1777)', 'html', 'https://avalon.law.yale.edu/18th_century/ga02.asp', None),
        ('Vermont Constitution (1777)', 'html', 'https://avalon.law.yale.edu/18th_century/vt01.asp', None),
        ('South Carolina Constitution (1778)', 'html', 'https://avalon.law.yale.edu/18th_century/sc02.asp', None),
        ('Massachusetts Constitution (1780)', 'ws', 'Constitution of the Commonwealth of Massachusetts (1780)', {'start': r'^Preamble\.$', 'fix': [('proprotection', 'protection')]}),
    ]),
    ('convention-plans', 'Plans for the Federal Convention, 1786–1787', 'The Annapolis commissioners, the Confederation Congress, Randolph, Pinckney, Paterson and Hamilton', '1786–1787', '', [
        ('Report of the Annapolis Convention (1786)', 'html', 'https://avalon.law.yale.edu/18th_century/annapoli.asp', None),
        ('Resolution of Congress Calling the Convention (February 21, 1787)', 'html', 'https://avalon.law.yale.edu/18th_century/const04.asp', None),
        ('The Virginia Plan (Randolph, May 29, 1787)', 'html', 'https://avalon.law.yale.edu/18th_century/vatexta.asp', None),
        ('The Pinckney Plan (May 29, 1787)', 'html', 'https://avalon.law.yale.edu/18th_century/pinckney.asp', None),
        ('The New Jersey Plan (Paterson, June 15, 1787)', 'html', 'https://avalon.law.yale.edu/18th_century/patexta.asp', None),
        ("Hamilton's Plan (June 18, 1787)", 'html', 'https://avalon.law.yale.edu/18th_century/hamtexta.asp', None),
    ]),
    ('brutus', 'The Essays of Brutus', 'Brutus (probably Robert Yates)', '1787–1788', 'antifederalist', [
        ('Brutus No. I', 'html', 'data/raw/corner/antifederalist/brutus01.htm', None),
        ('Brutus No. II', 'html', 'data/raw/corner/antifederalist/brutus02.htm', None),
        ('Brutus No. III', 'html', 'data/raw/corner/antifederalist/brutus03.htm', None),
        ('Brutus No. IV', 'html', 'data/raw/corner/antifederalist/brutus04.htm', None),
        ('Brutus No. V', 'html', 'data/raw/corner/antifederalist/brutus05.htm', None),
        ('Brutus No. VI', 'html', 'data/raw/corner/antifederalist/brutus06.htm', None),
        ('Brutus No. VII', 'html', 'data/raw/corner/antifederalist/brutus07.htm', None),
        ('Brutus No. VIII', 'html', 'data/raw/corner/antifederalist/brutus08.htm', None),
        ('Brutus No. IX', 'html', 'data/raw/corner/antifederalist/brutus09.htm', None),
        ('Brutus No. X', 'html', 'data/raw/corner/antifederalist/brutus10.htm', None),
        ('Brutus No. XI', 'html', 'data/raw/corner/antifederalist/brutus11.htm', None),
        ('Brutus No. XII', 'html', 'data/raw/corner/antifederalist/brutus12.htm', None),
        ('Brutus No. XIII', 'html', 'data/raw/corner/antifederalist/brutus13.htm', None),
        ('Brutus No. XIV', 'html', 'data/raw/corner/antifederalist/brutus14.htm', None),
        ('Brutus No. XV', 'html', 'data/raw/corner/antifederalist/brutus15.htm', None),
        ('Brutus No. XVI', 'html', 'data/raw/corner/antifederalist/brutus16.htm', None),
    ]),
    ('antifederalist-letters', "The Federal Farmer's Additional Letters, with Two Letters of Cato", 'The Federal Farmer; Cato (probably George Clinton)', '1787–1788', 'antifederalist', [
        ('Federal Farmer, Letter VI', 'html', 'data/raw/corner/antifederalist/fedfar06.htm', None),
        ('Federal Farmer, Letter VII', 'html', 'data/raw/corner/antifederalist/fedfar07.htm', None),
        ('Federal Farmer, Letter VIII', 'html', 'data/raw/corner/antifederalist/fedfar08.htm', None),
        ('Federal Farmer, Letter IX', 'html', 'data/raw/corner/antifederalist/fedfar09.htm', None),
        ('Federal Farmer, Letter X', 'html', 'data/raw/corner/antifederalist/fedfar10.htm', None),
        ('Federal Farmer, Letter XI', 'html', 'data/raw/corner/antifederalist/fedfar11.htm', None),
        ('Federal Farmer, Letter XII', 'html', 'data/raw/corner/antifederalist/fedfar12.htm', None),
        ('Federal Farmer, Letter XIII', 'html', 'data/raw/corner/antifederalist/fedfar13.htm', None),
        ('Federal Farmer, Letter XIV', 'html', 'data/raw/corner/antifederalist/fedfar14.htm', None),
        ('Federal Farmer, Letter XV', 'html', 'data/raw/corner/antifederalist/fedfar15.htm', None),
        ('Federal Farmer, Letter XVI', 'html', 'data/raw/corner/antifederalist/fedfar16.htm', None),
        ('Federal Farmer, Letter XVII', 'html', 'data/raw/corner/antifederalist/fedfar17.htm', None),
        ('Federal Farmer, Letter XVIII', 'html', 'data/raw/corner/antifederalist/fedfar18.htm', None),
        ('Cato No. V', 'html', 'data/raw/corner/antifederalist/cato_05.htm', None),
        ('Cato No. VII', 'html', 'data/raw/corner/antifederalist/cato_07.htm', None),
    ]),
    ('early-republic', 'Papers of the Early Republic, 1782–1832', 'Hamilton, Jefferson, Washington, Madison, Jackson, Congress, the courts and South Carolina', '1782–1832', '', [
        ("Commonwealth v. Caton (Virginia, 1782)", 'ws', 'Commonwealth of Virginia v. Caton', None),
        ('The Judiciary Act of 1789', 'ws', 'United States Statutes at Large/Volume 1/1st Congress/1st Session/Chapter 20', None),
        ("Hamilton's Opinion on the Constitutionality of a National Bank (1791)", 'html', 'https://avalon.law.yale.edu/18th_century/bank-ah.asp', None),
        ("Jefferson's Opinion on the Constitutionality of a National Bank (1791)", 'html', 'https://avalon.law.yale.edu/18th_century/bank-tj.asp', None),
        ("Hamilton's Report on Manufactures (1791)", 'ws', 'Report on Manufactures', {'start': r'^The Secretary of the Treasury'}),
        ("Hayburn's Case (1792)", 'ws', "Hayburn's Case", None),
        ("Washington's Proclamation of Neutrality (1793)", 'html', 'https://avalon.law.yale.edu/18th_century/neutra93.asp', None),
        ('The Alien Enemies Act (1798)', 'html', 'https://avalon.law.yale.edu/18th_century/alien.asp', None),
        ('The Sedition Act (1798)', 'html', 'https://avalon.law.yale.edu/18th_century/sedact.asp', None),
        ("Jefferson's First Inaugural Address (1801)", 'html', 'https://avalon.law.yale.edu/19th_century/jefinau1.asp', None),
        ("Madison's Veto of the Bonus Bill (1817)", 'ws', "Debates in the Several State Conventions/Volume 4/Madison's Veto Message", None),
        ('Jefferson, Letter to Spencer Roane (1819)', 'ws', 'Letter To Judge Spencer Roane, Poplar Forest, September 6, 1819', None),
        ("Jackson's Maysville Road Veto (1830)", 'ws', "Debates in the Several State Conventions/Volume 4/Jackson's Turnpike Veto", None),
        ("Jackson's Veto of the Bank Bill (1832)", 'html', 'https://avalon.law.yale.edu/19th_century/ajveto01.asp', None),
        ('John C. Calhoun, The Fort Hill Address (July 26, 1831)', 'ia', 'worksofjohnccalh06calh', {'start': 'The question of the relation which the States and General Government bear to each other is not one of recent origin', 'end': 'Calhoun. Fort Hill, July', 'opt': {'furniture_re': r'REPORTS AND .UBLIC LETTERS|^VOL\. ?V\S*\.? ?[—-]'}, 'drop_re': r'— ?Editor\.$', 'fix': [('July 2&th', 'July 26th'), ('VOL. VL — t it cannot', 'it cannot'), ('tvithin', 'within'), ('limitfi', 'limits'), ('politicar', 'political'), ('laor', 'nor'), ('7iot', 'not'), ('ivitJiout', 'without'), ('oil others', 'all others'), ('loher^e', 'where'), ('looidd he', 'would be'), ('reHef', 'relief'), ('tlie', 'the'), ('imposed/or', 'imposed for'), ('§12,000,000', '$12,000,000'), ('deeplyimportant', 'deeply-important'), ('"^o interpose', '"to interpose'), ('beheve', 'believe'), ('make ^^ its', 'make its'), ('the laios in', 'the laws in'), ('ou7^s', 'ours'), ('sioay', 'sway'), ('i)0\\vei', 'power'), ('the })arties', 'the parties'), ("Constitution *' to", 'Constitution "to'), (']^erverts a ])Oiuer', 'perverts a power'), ('lohich', 'which'), ('may he extende', 'may be extende'), ('looivers', 'powers'), ('&legal', 'a legal'), ('thHr', 'their'), ('from ?i federal', 'from a federal'), ('exereise, hy', 'exercise, by'), ('overthroio, hut', 'overthrow, but'), ('accumidate', 'accumulate'), ('consistent \\\\dth', 'consistent with'), ('consistent \\dth', 'consistent with'), ('attachments.*', 'attachments.'), ('luould', 'would'), ('provinodisastrous', 'proving disastrous'), ('dispensed wath', 'dispensed with'), ('j)lacc', 'place'), ('aflected', 'affected'), (']DOwer', 'power'), ('ivill', 'will')]}),
        ('South Carolina Ordinance of Nullification (1832)', 'html', 'https://avalon.law.yale.edu/19th_century/ordnull.asp', None),
    ]),
    ('founding-letters', 'Letters on the Constitution, 1787–1793', 'Iredell, Jefferson, Madison, Jay and the Justices of the Supreme Court', '1787–1793', '', [
        ('James Iredell, Letter to Richard Dobbs Spaight on Judicial Review (August 26, 1787)', 'ws', 'James Iredell to Richard Dobbs Spaight', None),
        ('Thomas Jefferson, Letter to James Madison on the Proposed Constitution and a Bill of Rights (December 20, 1787)', 'ia', 'writingsoft04jeffiala', {'start': 'My last to you was of Oct. 8 by the Count de Moustier', 'until': 'TO EDWARD CARRINGTON', 'fix': [('the clause I of our', 'the clause of our')]}),
        ('James Iredell ("Marcus"), Answers to Mr. Mason’s Objections to the New Constitution (1788)', 'ws', 'Answer to Mason', None),
        ('James Madison, Letter to Thomas Jefferson on a Bill of Rights: "Parchment Barriers" (October 17, 1788)', 'ia', 'writingsjames05madirich', {'start': 'I have written a number of letters to you since my return here', 'until': 'TO EDMUND RANDOLPH', 'fix': [('\\&j because', '4. because'), ('precaution: j.', 'precaution: 1.'), ('charter j of', 'charter of'), ('rousing &: uniting', 'rousing & uniting'), ('Governments? * I', 'Governments? I'), ('step in jurious', 'step injurious'), ('recom mend', 'recommend'), ('Jt our Governments', 'In our Governments'), ('charter a of popular', 'charter of popular'), ('imply I powers', 'imply powers'), ('light— A be cause', 'light—because'), ('light— A because', 'light—because'), ('enumeration^ At', 'enumeration. At'), ('community./ What', 'community. What'), ('^2} because', '2. because'), ('I The best', 'The best'), ('president. -»', 'president.'), ("/ 'stood", 'stood'), ('Vthe', 'the')]}),
        ('Thomas Jefferson, Letter to James Madison on a Bill of Rights and the Judiciary (March 15, 1789)', 'ia', 'writingsofthomas05jeffiala', {'start': 'I wrote you last on the', 'after': 'PARIS Mar 15', 'until': 'TO DAVID HUMPHREYS', 'fix': [('raised, i. That', 'raised, 1. That'), ('great deal. i. He', 'great deal. 1. He'), ('the m.ore', 'the more'), ('Octob 1 7', 'Octob 17')]}),
        ('Thomas Jefferson, Letter to James Madison: "The earth belongs to the living" (September 6, 1789)', 'ws', 'Letter to James Madison - September 6, 1789', None),
        ('Thomas Jefferson, Letter to the Justices of the Supreme Court Asking Their Advice (July 18, 1793)', 'ia', 'correspondencepu03jayj', {'start': 'The war which has taken place among the powers of', 'end': 'Thos. Jefferson.', 'sub': [(r'^State, passed prior to the adoption.*their re-$', ''), (r'^covery\. The judges .*for the defendants\.$', '')], 'fix': [('a cognisance of the7n', 'a cognisance of them'), ('a cognisance of then', 'a cognisance of them')]}),
        ('The Justices of the Supreme Court, Letter to President Washington Declining to Advise (August 8, 1793)', 'ia', 'correspondencepu03jayj', {'after': 'Philadelphia, 8th August, 1793', 'start': 'Sir', 'end': 'most humble servants.'}),
    ]),
    ('bagehot', 'The English Constitution', 'Walter Bagehot', '1867 (2d ed., 1894 printing)', '', [
        ('Introduction to the Second Edition', 'ws', 'The English Constitution (Bagehot, 1894)/Introduction to the Second Edition', None),
        ('The Cabinet', 'ws', 'The English Constitution (Bagehot, 1894)/The Cabinet', None),
        ('The Pre-Requisites of Cabinet Government', 'ws', 'The English Constitution (Bagehot, 1894)/The Pre-Requisites of Cabinet Government', None),
        ('The Monarchy', 'ws', 'The English Constitution (Bagehot, 1894)/The Monarchy', None),
        ('The Monarchy (continued)', 'ws', 'The English Constitution (Bagehot, 1894)/The Monarchy (continued)', None),
        ('The House of Lords', 'ws', 'The English Constitution (Bagehot, 1894)/The House of Lords', None),
        ('The House of Commons', 'ws', 'The English Constitution (Bagehot, 1894)/The House of Commons', None),
        ('On Changes of Ministry', 'ws', 'The English Constitution (Bagehot, 1894)/On Changes of Ministry', None),
        ('Its Supposed Checks and Balances', 'ws', 'The English Constitution (Bagehot, 1894)/Its Supposed Checks and Balances', None),
        ('Its History, and the Effects of that History: Conclusion', 'ws', 'The English Constitution (Bagehot, 1894)/Its History', {'end': r'^THE END'}),
    ]),
    ('mill-liberty', 'On Liberty', 'John Stuart Mill', '1859', '', [
        ('Chapter 1: Introductory', 'ws', 'On Liberty/Chapter 1', None),
        ('Chapter 2: Of the Liberty of Thought and Discussion', 'ws', 'On Liberty/Chapter 2', None),
        ('Chapter 3: Of Individuality, as One of the Elements of Well-Being', 'ws', 'On Liberty/Chapter 3', None),
        ('Chapter 4: Of the Limits to the Authority of Society over the Individual', 'ws', 'On Liberty/Chapter 4', None),
        ('Chapter 5: Applications', 'ws', 'On Liberty/Chapter 5', {'end': r'^THE END'}),
    ]),
    ('pacificus-helvidius', 'The Letters of Pacificus and Helvidius', 'Alexander Hamilton and James Madison', '1793 (1796 ed.)', '', [
        ('Hamilton, Pacificus No. I', 'tcp', 'N23099', {'type': 'letter', 'head': r'^No\. (?:I|1)\.$'}),
        ('Hamilton, Pacificus No. II', 'tcp', 'N23099', {'type': 'letter', 'head': r'^No\. (?:II|2)\.$'}),
        ('Hamilton, Pacificus No. III', 'tcp', 'N23099', {'type': 'letter', 'head': r'^No\. (?:III|3)\.$'}),
        ('Hamilton, Pacificus No. IV', 'tcp', 'N23099', {'type': 'letter', 'head': r'^No\. (?:IV|4)\.$'}),
        ('Hamilton, Pacificus No. V', 'tcp', 'N23099', {'type': 'letter', 'head': r'^No\. (?:V|5)\.$'}),
        ('Hamilton, Pacificus No. VI', 'tcp', 'N23099', {'type': 'letter', 'head': r'^No\. (?:VI|6)\.$'}),
        ('Hamilton, Pacificus No. VII', 'tcp', 'N23099', {'type': 'letter', 'head': r'^No\. (?:VII|7)\.$'}),
        ('Madison, Helvidius No. I', 'tcp', 'N23248', {'type': 'letter', 'head': r'^No\. I\.$'}),
        ('Madison, Helvidius No. II', 'tcp', 'N23248', {'type': 'letter', 'head': r'^No\. II\.$'}),
        ('Madison, Helvidius No. III', 'tcp', 'N23248', {'type': 'letter', 'head': r'^No\. III\.$'}),
        ('Madison, Helvidius No. IV', 'tcp', 'N23248', {'type': 'letter', 'head': r'^No\. IV\.$'}),
        ('Madison, Helvidius No. V', 'tcp', 'N23248', {'type': 'letter', 'head': r'^No\. V\.$'}),
    ]),
    ('lincoln-constitution', 'Lincoln on the Constitution: Speeches, a Message and a Letter, 1854–1863', 'Abraham Lincoln', '1854–1863', '', [
        ('Speech at Peoria, Illinois (October 16, 1854)', 'txt', 'https://gutenberg.pglaf.org/2/6/5/2654/2654.txt', {'start': 'SPEECH AT PEORIA, ILLINOIS, IN REPLY TO SENATOR DOUGLAS', 'until': 'REQUEST FOR SENATE SUPPORT'}),
        ('Speech at Springfield on the Dred Scott Decision (June 26, 1857)', 'txt', 'https://gutenberg.pglaf.org/2/6/5/2654/2654.txt', {'start': 'SPEECH IN SPRINGFIELD, ILLINOIS, JUNE 26, 1857', 'until': 'TO WILLIAM GRIMES'}),
        ('Message to Congress in Special Session (July 4, 1861)', 'txt', 'https://gutenberg.pglaf.org/2/6/5/2657/2657.txt', {'start': 'MESSAGE TO CONGRESS IN SPECIAL SESSION, JULY 4, 1861', 'end': 'go forward without fear and with manly hearts'}),
        ('Letter to Erastus Corning and Others (June 12, 1863)', 'txt', 'https://gutenberg.pglaf.org/2/6/5/2658/2658.txt', {'start': 'TO ERASTUS CORNING AND OTHERS', 'end': 'A. LINCOLN'}),
    ]),
    ('reconstruction-congress', 'Reconstruction in Congress: Speeches, Reports and Statutes, 1864–1875', 'The Mississippi legislature, John Bingham, Jacob Howard, the Joint Committee on Reconstruction, Congress', '1864–1875', '', [
        ('The Mississippi Black Code (1865), selected sections', 'ia', 'documentaryhisto01inflem', {'after': '(13) North Carolina', 'start': 'A Mississippi "Jim Crow" Law', 'until': 'North Carolina "Black Code', 'heads': r'^(?:A\s+)?Mississippi\s+.{0,30}Law$|^Civil\s+Rights\s+of\s+Freedmen.{0,20}$|^Certain\s+Offenses\s+of\s+Freedmen.{0,20}$|^(?:An\s+)?Act\s+to\s+.{0,80}$', 'fix': [('1SG5', '1865'), ('Sec. i.', 'Sec. 1.'), ('Sec. n.', 'Sec. 11.')]}),
        ('John A. Bingham, Speech on the Proposed Amendment, with the Debate on the Floor, House of Representatives (February 28, 1866)', 'ia', 'congressionalglo7392unit', {'start': 'Mr. BINGHAM. Mr. Speaker, I approach', 'end': 'attribute of the God of nations.', 'opt': {'furniture_re': r'CONGRESSIONAL GLOBE|^\d{3,4}$'}, 'fix': [('the care of the Public', 'the care of the Republic'), ('in its Effect', 'in its effect'), ('WooDDrviDGEJ', 'WOODBRIDGE]'), ('WooDDrviDGE', 'WOODBRIDGE]'), ('peo])le', 'people'), ("au}'", 'any'), ('froin', 'from'), ('wdto', 'who'), ('"Mr. PRO-Eis', 'Mr. ROGERS'), ("HALi'].", 'HALE.'), ('me»', 'men'), ('7\\.nd', 'And'), ('5igreeal)le', 'agreeable'), ('COXKLTNG', 'CONKLING'), ('COXKLING', 'CONKLING'), ('^Ir.', 'Mr.'), ('pooplo', 'people'), ('licsolved bji', 'Resolved by'), ('Ilnuae of Itenrenentativea', 'House of Representatives'), ('excuse ns from', 'excuse us from')]}),
        ('Jacob M. Howard, Speech Introducing the Fourteenth Amendment in the Senate (May 23, 1866): Sections 1 and 2', 'ia', 'congressionalglo7393unit', {'start': 'Mr. HOWARD. Mr. President, I regret that the state of the health of the honorable Senator from Maine', 'until': 'Mr. CLARK. If the Senator will pardon me', 'fix': [('the ! privileges', 'the privileges'), ('the j United', 'the United'), ('distinguished i from', 'distinguished from'), ('Uni- ted', 'United'), ('s ction', 'section'), ('tho3e', 'those'), ('the- ', 'the '), ('privileges and. immunities', 'privileges and immunities')]}),
        ('Report of the Joint Committee on Reconstruction (June 8, 1866)', 'ia', 'reportofjointcom00inunit', {'start': 'COMMITTEE ON RECONSTRUCTION. The Joint Committee', 'end': 'the provisions of this article.', 'opt': {'furniture_re': r'OF THE COMMITTEE\.? ?O?$|^\d+\. EECONSTEUCTION'}, 'fix': [('Looking these views, joint committee', 'Holding these views, your committee'), ('tioo', 'two'), ('t"hey', 'they'), ('GPtlMES', 'GRIMES'), ('Mr, EoGERS', 'Mr. ROGERS'), ('noAv', 'now'), ('th«', 'the'), ('<ind', 'and'), ('theUniied', 'the United'), ("direction '■to", 'direction to'), ('not foi* him', 'not for him'), ("country '^had", 'country had'), ('•worthy', 'worthy'), ('ordered ^by', 'ordered by'), ('(^bmraander-in-chief', 'commander-in-chief'), ('beloi^^s', 'belongs'), ('whole, ^hey', 'whole, they'), ("Union;^'", "Union;'"), ('■faithfully', 'faithfully'), ('cease •and', 'cease and'), ('FESSENDEX', 'FESSENDEN'), ('GEORGE II. WILLIAMS', 'GEORGE H. WILLIAMS'), ('HENRY T. BLOW. MOORITY REPORT.', 'HENRY T. BLOW.'), ('HOUSE OF EEPEESENTATIVES', 'HOUSE OF REPRESENTATIVES'), ('VIEWS OF THE MI]>^ORITY.', 'VIEWS OF THE MINORITY.'), ('EEPOET OF THE MINORITY.', 'REPORT OF THE MINORITY.'), ('REVERDT JOHNSON', 'REVERDY JOHNSON'), ('All persons bom or', 'All persons born or')], 'resub': [('HENRY T\\. BLOW\\.\\s*M\\S*ITY REPORT\\.', 'HENRY T. BLOW.')]}),
        ('The Ku Klux Klan Act (April 20, 1871)', 'ws', 'Ku Klux Klan Act of 1871', {'fix': [('An Actto', 'An Act to')]}),
        ('The Civil Rights Act of 1875', 'ws', 'Civil Rights Act of 1875', {'end': r'^18 Stat\.'}),
        # parts 7-13: proofread by hand from two OCR layers where a second scan exists (PLANS/duet-reconstruction-text.md)
        ('Thirteenth Amendment: Senate Passage (April 8, 1864)', 'proof', 'globe-1864-04-08-senate-13th', {'scan': 'congressionalglo7387unit', 'loc': 'Cong. Globe, 38th Cong., 1st Sess. 1490'}),
        ('Thirteenth Amendment: House Passage (January 31, 1865)', 'proof', 'globe-1865-01-31-house-13th', {'scan': 'congressionalglo7390unit', 'loc': 'Cong. Globe, 38th Cong., 2d Sess. 531'}),
        ('Civil Rights Bill: Senate Debate on Trumbull’s Citizenship Amendment (January 30, 1866)', 'proof', 'globe-1866-01-30-senate-citizenship', {'scan': 'congressionalg7391unit', 'loc': 'Cong. Globe, 39th Cong., 1st Sess. 498–504'}),
        ('Civil Rights Act of 1866: House Veto Override (April 9, 1866)', 'proof', 'globe-1866-04-09-house-override', {'scan': 'congressionalglo7392unit', 'loc': 'Cong. Globe, 39th Cong., 1st Sess. 1861'}),
        ('Fourteenth Amendment: Senate Passage (June 8, 1866)', 'proof', 'globe-1866-06-08-senate-14th', {'scan': 'congressionalglo00unit', 'loc': 'Cong. Globe, 39th Cong., 1st Sess. 3042'}),
        ('Fourteenth Amendment: Final House Passage (June 13, 1866)', 'proof', 'globe-1866-06-13-house-14th', {'scan': 'congressionalglo00unit', 'loc': 'Cong. Globe, 39th Cong., 1st Sess. 3149'}),
        ('Fifteenth Amendment: Senate Judiciary Committee Report (January 15, 1869)', 'proof', 'globe-1869-01-15-senate-15th', {'scan': 'sim_united-states-congress-congressional-globe_1868-12-07', 'loc': 'Cong. Globe, 40th Cong., 3d Sess. 379'}),
    ]),
    ('later-essays', 'Sovereignty, Administration and Judicial Review: Dicey, Wilson and Thayer, 1885–1893', 'A. V. Dicey, Woodrow Wilson, James Bradley Thayer', '1885–1893', '', [
        ('A. V. Dicey, Law of the Constitution, Chapter I: The Nature of Parliamentary Sovereignty (3d ed., 1889)', 'ia', 'introductiontos00dicegoog', {'text': 'dicey-col', 'start': 'THE sovereignty of Parliament is', 'until': 'PARLIAMENT AND NON-SOVEREIGN LAW-MAKING BODIES In my last chapter', 'fix': [('‘‘ Tt', '‘‘ It'), ('woman & man', 'woman a man'), ('inter alva', 'inter alia'), ('now 1s', 'now is'), ('“TI', '“I'), ('®*', ''), ('wrong.’,', 'wrong.’'), (' 1s ', ' is '), ('True itis,', 'True it is,'), ('House of Commons.” !', 'House of Commons.”'), ('«William', 'William'), ('the ~ “', 'the “')], 'opt': {'furniture_re': r'SOVEREIGNTY OF PARLIA|^19A&E|^CHAPTER [IVX]+$|^Part I\.?$|^[A-Z0-9&]{1,6}\.?$'}}),
        ('A. V. Dicey, Law of the Constitution, Chapter IV: The Rule of Law, Its Nature and General Applications (3d ed., 1889)', 'ia', 'introductiontos00dicegoog', {'text': 'dicey-col', 'start': 'Two features have at all times since the Norman', 'until': 'THE RIGHT TO PERSONAL FREEDOM THE seventh article', 'fix': [(' 1s ', ' is ')], 'opt': {'furniture_re': r'THE RULE OF LAW|^CHAPTER [IVX]+$|^Part II\.?$|^[A-Z0-9&]{1,6}\.?$'}}),
        ('Woodrow Wilson, The Study of Administration (1887)', 'ia', 'jstor-2139277', {'start': 'I SUPPOSE that no practical science is ever studied where', 'end': 'I confidently hope.', 'opt': {'furniture_re': r'POLITICAL SCIENCE QUARTERLY|STUDY OF ADMINISTRATION'}, 'fix': [('^//"-government', 'self-government')]}),
        ('James Bradley Thayer, The Origin and Scope of the American Doctrine of Constitutional Law (1893)', 'ia', 'originandscopea00thaygoog', {'text': 'thayer-col', 'start': 'did our American doctrine, which allows to the judi', 'end': 'matter in its true light', 'opt': {'furniture_re': r'AMERICAN DOCTRINE OF|^J-$', 'drop_re': r'^\^'}, 'fix': [('If > c has', 'It has'), ('Trevett z/. Weeden', 'Trevett v. Weeden'), ('onlyas', 'only as'), ('ques- V tion', 'question'), ('i8ii', '1811'), ('i8cx)', '1800'), ('(i)', '(1)'), ('®', ''), ('I. TO W did', 'I. How did'), ('I. T TOW did', 'I. How did'), ('|>ower', 'power'), ('true light.^', 'true light.'), ('to piit the', 'to put the')], 'resub': [("c/ K\\. ' <\\^i,", ''), (':„ 5\\^- >r', '')]}),
    ]),
    ('foreign-constitutions', 'Constitutions and Charters from Other Countries', 'The French National Assembly, the Weimar National Assembly, the Irish Free State, the Government of Japan and the United Nations', '1791–1948', '', [
        ('The French Constitution of 1791, with the Declaration of the Rights of Man and of the Citizen (1789)', 'ws', 'French Constitution of 1791', None),
        ('The Weimar Constitution of the German Reich (1919)', 'ws', 'Weimar constitution', None),
        ('The Constitution of the Irish Free State (1922), consolidated text', 'ws', 'Constitution of the Irish Free State (consolidated text)', None),
        ('The Constitution of Japan (1946)', 'ws', 'Constitution of Japan', None),
        ('The Universal Declaration of Human Rights (1948)', 'ws', 'Universal Declaration of Human Rights', None),
    ]),
    ('religious-liberty', 'Religious Liberty: Writings of Locke, Madison and Washington', 'John Locke, James Madison, George Washington', '1689–1790', '', [
        ('Locke, A Letter Concerning Toleration (1689)', 'ws', 'A Letter Concerning Toleration', None),
        ('Madison, Memorial and Remonstrance against Religious Assessments (1785)', 'ws', 'A Memorial and Remonstrance, on the Religious Rights of Man', {'start': r'^We,? the subscribers'}),
        ('Washington, Letter to the Hebrew Congregation at Newport (1790)', 'ws', 'Letter to Touro Synagogue', None),
        ('Madison, Detached Memoranda: Monopolies, Perpetuities and Ecclesiastical Encroachments (c. 1817), excerpt', 'html', 'https://press-pubs.uchicago.edu/founders/documents/amendI_religions64.html', {'start': r'^The danger of silent accumulations', 'end': r"^The Founders' Constitution"}),
    ]),
    ('slavery-reconstruction', 'Slavery, Secession and Reconstruction: Documents, 1837–1875', 'Calhoun, Lincoln, Taney, Congress, the Confederacy and others', '1837–1875', '', [
        ('The Fugitive Slave Act of 1793', 'ws', 'United States Statutes at Large/Volume 1/2nd Congress/2nd Session/Chapter 7', None),
        ('John C. Calhoun, Slavery a Positive Good (1837)', 'ws', 'Slavery a Positive Good', None),
        ('Abraham Lincoln, The Perpetuation of Our Political Institutions (Lyceum Address, 1838)', 'ws', 'Life and Works of Abraham Lincoln/Volume 3/The Perpetuation of Our Political Institutions', None),
        ('The Fugitive Slave Act (1850)', 'html', 'https://avalon.law.yale.edu/19th_century/fugitive.asp', None),
        ('John C. Calhoun, A Disquisition on Government (1851)', 'ws', 'Works of John C. Calhoun/Disquisition on Government', None),
        ('The Kansas-Nebraska Act (1854)', 'html', 'https://avalon.law.yale.edu/19th_century/kanneb.asp', None),
        ('Frederick Douglass, The Constitution of the United States: Is It Pro-Slavery or Anti-Slavery? (Glasgow, 1860)', 'ws', 'The American Constitution and the Slave', None),
        ('Constitution of the Confederate States (1861)', 'html', 'https://avalon.law.yale.edu/19th_century/csa_csa.asp', None),
        ('Ex parte Merryman (Taney, C.J., in chambers, 1861)', 'ws', 'Ex parte Merryman', None),
        ('The Civil Rights Act of 1866', 'ws', 'Civil Rights Act of 1866', {'end': r'^(?:Presidential Veto|10 Presidential Veto)'}),
        ('Susan B. Anthony, Is It a Crime for a Citizen of the United States to Vote? (1873, excerpt)', 'ws', "On Women's Rights to Vote", None),
    ]),
    # 1868 treatises, selections proofread by hand against later editions' scans (PLANS/duet-reconstruction-text.md)
    ('cooley-limitations-1868', 'A Treatise on the Constitutional Limitations (1868, selections)', 'Thomas M. Cooley', '1868', '', [
        ('Chapter X: Personal Liberty, Slavery and the Thirteenth Amendment (pp. 295–299)', 'proof', 'cooley-1868-slavery', {'scan': 'atreatiseoncons03coolgoog'}),
        ('Chapter XI: “The Law of the Land” and Due Process of Law (pp. 351–356)', 'proof', 'cooley-1868-law-of-the-land', {'scan': 'atreatiseoncons03coolgoog'}),
        ('Chapter XI: Unequal and Partial Legislation (pp. 389–396)', 'proof', 'cooley-1868-unequal-legislation', {'scan': 'atreatiseoncons03coolgoog'}),
    ]),
    ('pomeroy-constitutional-1868', 'An Introduction to the Constitutional Law of the United States (1868, selections)', 'John Norton Pomeroy', '1868', '', [
        ('§§ 116–118: Legality of the Amendment Abolishing Slavery (pp. 76–78)', 'proof', 'pomeroy-1868-s116-118', {'scan': 'introductiontoco00pome'}),
        ('§§ 212–215: The Proposed Second Section of the Fourteenth Amendment and Congressional Suffrage (pp. 134–136)', 'proof', 'pomeroy-1868-s212-215', {'scan': 'introductiontoco00pome'}),
        ('§§ 231–237: Whom the Bill of Rights Binds, and the Proposed Fourteenth Amendment (pp. 145–151)', 'proof', 'pomeroy-1868-s231-237', {'scan': 'introductiontoco00pome'}),
    ]),
]


FARRAND_DAY = r'^(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY),?\s+(?:MAY|JUNE|JULY|AUGUST|SEPTEMBER)\.?\s+[\w ]{1,4}?[,.]?\s*1\s?7\s?8\s?7\b'

ELLIOT_DAY = r'^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday),?\s+(?:(?:January|February|March|April|May|June|July|August|September|October|November|December|J\w{1,3}/?\w?)\.?,?\s*)?[\dIilSoQ\^/AhtTHn]{1,5}(?:th|st|d)?[.,;]'
ELLIOT_HEADS = (r'^(?:[\w\[\]. ]{0,25}\]\s*)?(?:MASSACHUSETTS|CONNECTICUT|NEW\s+HAMPSHIRE|NEW\s+YORK|PENNSYLVANIA|MARYLAND|VIRGINIA|'
                r'NORTH\s+CAROLINA|SOUTH\s+CAROLINA|DEBATES|PROCEEDINGS|CONSTITUTIONAL\s+PRINCIPLES|OPINIONS)\.?(?:\s+[\w\[\]^.,"\'-]{1,14}){0,3}\s*$'
                r'|^\d+\s+[A-Z][A-Z .]+\.\s*\[')

# Wilson's Lectures on Law: the chapter titles as printed in the tables of contents of the 1804 edition
WILSON_CHAPTERS = {f'{part} · Chapter {num}': f'{part} · Chapter {num}: {title}' for part, chapters in (
    ('Part I', ['Of the Study of the Law in the United States', 'Of the General Principles of Law and Obligation', 'Of the Law of Nature',
                'Of the Law of Nations', 'Of Municipal Law', 'Of Man, as an Individual', 'Of Man, as a Member of Society',
                'Of Man, as a Member of a Confederation', 'Of Man, as a Member of the Great Commonwealth of Nations', 'Of Government',
                'Comparison of the Constitution of the United States, with That of Great Britain', 'Of the Common Law',
                'Of the Nature and Philosophy of Evidence']),
    ('Part II', ['Of the Constitutions of the United States and of Pennsylvania. Of the Legislative Department', 'Of the Executive Department',
                 'Of the Judicial Department', 'Of the Nature of Courts', 'Of the Constituent Parts of Courts. Of the Judges',
                 'The Subject Continued. Of Juries', 'The Subject Continued. Of Sheriffs and Coroners',
                 'The Subject Continued. Of Counsellors and Attornies', 'The Subject Continued. Of Constables', 'Of Corporations',
                 'Of Citizens and Aliens', 'Of the Natural Rights of Individuals']),
    ('Part III', ['Of the Nature of Crimes; and the Necessity and Proportion of Punishments',
                  'Of Crimes against the Right of Individuals to Their Property', 'Of Crimes against the Right of Individuals to Liberty, and to Reputation',
                  'Of Crimes against the Right of Individuals to Personal Safety', 'Of Crimes Immediately against the Community',
                  'Of Crimes Affecting Several of the Natural Rights of Individuals', 'Of Crimes against the Rights of Individuals Acquired under Civil Government',
                  'Of the Persons Capable of Committing Crimes; and of the Different Degrees of Guilt Incurred in the Commission of the Same Crime',
                  'Of the Direct Means Used by the Law to Prevent Offences',
                  'Of the Different Steps Prescribed by the Law, for Apprehending, Detaining, Trying, and Punishing Offenders']))
    for num, title in zip(['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII'], chapters)}


# Kent's lectures in volume I and the page of the original edition each begins on (the scan misses most LECTURE headings)
KENT_LECTURES = [
    ('Lecture I: Of the Foundation and History of the Law of Nations', 1),
    ('Lecture II: Of the Rights and Duties of Nations in a State of Peace', 21),
    ('Lecture III: Of the Declaration and Early Measures of War', 47),
    ('Lecture IV: Of the Various Kinds of Property Liable to Capture', 73),
    ('Lecture V: Of the Rights of Belligerents', 89),
    ('Lecture VI: Of the Rights and Duties of Neutrals', 115),
    ('Lecture VII: Of Restrictions upon Neutral Trade', 135),
    ('Lecture VIII: Of Truces, Passports, and Treaties of Peace', 159),
    ('Lecture IX: Of Offences against the Law of Nations', 181),
    ('Lecture X: Of the History of the American Union', 201),
    ('Lecture XI: Of Congress', 221),
    ('Lecture XII: Of Judicial Constructions of the Powers of Congress', 243),
    ('Lecture XIII: Of the President', 271),
    ('Lecture XIV: Of the Judiciary Department', 291),
    ('Lecture XV: Of the Original and Appellate Jurisdiction of the Supreme Court', 313),
    ('Lecture XVI: Of the Jurisdiction of the Federal Courts, in Respect to the Common Law, and in Respect to Parties', 331),
    ('Lecture XVII: Of the District and Territorial Courts of the United States', 353),
    ('Lecture XVIII: Of the Concurrent Jurisdiction of the State Governments', 387),
    ('Lecture XIX: Of Constitutional Restrictions on the Powers of the States', 407),
    ('Lecture XX: Of Statute Law', 447),
    ('Lecture XXI: Of Reports of Judicial Decisions', 471),
    ('Lecture XXII: Of the Principal Publications of the Common Law', 499),
    ('Lecture XXIII: Of the Civil Law', 515),
]

ARCHIVE = [
    # id, title, author, year, Internet Archive identifiers (volumes in order), Corner source id, options (build_archive)
    ('farrand-1-2', 'The Records of the Federal Convention of 1787, Volumes I–II: The Daily Records', 'Max Farrand (ed.)',
     '1787 (pub. 1911)', ['recordsoffederal01unit', 'recordsoffederal02unit'], '',
     {'head_re': FARRAND_DAY, 'start_re': r'^(?:May 14|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday)\b', 'stop_re': r'^(?:Index|Appendix)',
      'vol_opt': {1: {'head_re': FARRAND_DAY + r'|^In f\w{1,3}deral-Convention\.\s*$'}},
      'sub_re': r'^(?:JOURNAL|MADISON|YATES|KING|PATERSON|HAMILTON|PIERCE|McHENRY|MASON|LANSING|WILSON|BREARLEY|BREARLY|PINCKNEY|RANDOLPH|DETAIL OF AYES AND NOES|COMMITTEE OF DETAIL|COMMITTEE OF STYLE|[IVX]+\.)\s*$',
      'title_sub': [(r'^In f\w{1,3}deral-Convention\.\s*$', 'May 14–25, 1787'), (r'^(\w+),?\s+(\w+)\.?\s+([\w ]{1,4}?)[,.]?\s*1\s?7\s?8\s?7.*$', lambda m: f'{m.group(1)}, {m.group(2)} {ocr_num(m.group(3).replace(" ", ""))}, 1787')],
      'furniture_re': r'^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday)\s+[A-Z][A-Za-z]+\s+(?:May|June|July|August|September)\s+[\w ]{1,4}\.?$|^(?:May|June|July|August|September)\s+[\dIil]{1,2}\.?$',
      'smart': True, 'merge_below': 20, 'min_words': 10}),
    ('elliot-debates', "The Debates in the Several State Conventions on the Adoption of the Federal Constitution (Elliot's Debates), Volumes II–IV",
     'Jonathan Elliot (ed.)', '1787–1788 (2d ed., 1836; 1888 printing)', ['debatesinseveral02elli', 'debatesinseveral03elli', 'debatesinseveral04elli'], '',
     {'head_re': ELLIOT_DAY, 'head_inline': True, 'merge_below': 40, 'vol_labels': ['', '', ''],
      'furniture_re': ELLIOT_HEADS,
      # dates the scanner misread, checked against the convention journals
      'rename': {'Friday, 11': 'Friday, January 11', 'Saturday, 12': 'Saturday, January 12', 'Saturday, Juli /': 'Saturday, July 19', 'Saturday, 5': 'Saturday, July 5', 'Thursday, 10': 'Thursday, July 10',
                 'Monday, November 2': 'Monday, November 26', 'Wednesday, October 2': 'Wednesday, November 28',
                 'Friday, June 16': 'Friday, June 6', 'Monday, June 14': 'Monday, June 16', 'Tuesday, June 15': 'Tuesday, June 17',
                 'Tuesday, Jult /': 'Tuesday, July 29'},
      'title_sub': [(r'^(\w+day),?\s+([A-Z][a-z]+)?\.?,?\s*([\w/^\\]{1,5})[.,;]?.*$',
                     lambda m: f'{m.group(1)}, {m.group(2) + " " if m.group(2) and m.group(2) not in ("A", "P") else ""}{(re.sub(r"[^0-9]", "", ocr_num(m.group(3))) or m.group(3))[:2]}')],
      'vol_opt': {
          1: {'start_re': r'^Massachusetts', 'groups': [
              (r'^COMMONWEALTH\s+OF\s+MASSACHUSETTS,', 'Massachusetts (January–February 1788)'),
              (r'^STATE\s+O[FP]\s+CONNECTICUT,', 'Connecticut (January 1788)'),
              (r'^NEW\s+HAMPSHIRE\s+CONVENTION\.', 'New Hampshire (February–June 1788)'),
              (r'^THE\s+STATE\s+OF\s+NEW\s+YORK,', 'New York (June–July 1788)'),
              (r'^STATE\s+OF\s+PENNSYLVANIA,', 'Pennsylvania (November–December 1787)'),
              (r'^THE\s+MARYLAND\s+CONVENTION', 'Maryland (April 1788)')]},
          2: {'start_re': r'^Virginia', 'groups': [(r'^COMMONWEALTH\s+OF\s+VIRGINIA,', 'Virginia (June 1788)')]},
          3: {'start_re': r'^North Carolina', 'stop_re': r'^Stop', 'groups': [
              (r'^STATE\s+OF\s+NORTH\s+CAROLINA,', 'North Carolina (July–August 1788)'),
              (r'^STATE\s+O[EF]\s+SOUTH\s+CAROLINA,', 'South Carolina (January and May 1788)'),
              (r'^SELECTED\s+FROM\s+DEBATES\s+IN\s+CONGRESS', 'Debates in Congress on Constitutional Principles, 1789–1836'),
              (r'^PRONOUNCING\s+THE\s+ALIEN', 'The Virginia and Kentucky Resolutions and the Replies of the States, 1798–1800'),
              (r'^THE\s+TARIFF\.\s+SOUTH\s+CAROLINA', 'Nullification and the Tariff, 1828–1833'),
              (r'^MADISON\s+ON\s+THE\s+TARIFF', 'Madison on the Tariff and the Bank; Hamilton on the Bank'),
              (r'^LIST\s+OF\s+THE\s+VETOES', 'Stop')]}}}),
    ('wilson-lectures', 'Lectures on Law, Delivered in the College of Philadelphia', 'James Wilson', '1790–1791 (pub. 1804)',
     ['DKC0006', 'DKC0007', 'DKC0008'], '',
     {'head_re': r'^CHAPTER\s+[\wIVXL]{1,6}[.,]?\s*$', 'seq': 'Chapter', 'start_last': True, 'merge_below': 0, 'vol_labels': ['', '', ''],
      'groups': [(r'^PART\s+I\.\s*$', 'Part I'), (r'^PART\s+II\.\s*$', 'Part II'), (r'^PART\s+III\.\s*$', 'Part III')],
      'names': WILSON_CHAPTERS,
      'note_re': r'^(?:\d{1,3}|[a-z]|[*†‡§])\s+(?:[A-Z0-9"“‘(\[]|ibid|id\.)',
      'strip_re': [r'(?<=[.,;:”"’!?])\s[b-hj-z](?=\s[A-Z“"])', r'(?<=\w)\*+(?=[\s.,;:”"’]|$)', r'\s[\^°•■«»\\]+(?=\s)', r'(?<=\s)[\^•°■«»](?=\w)',
                   r'(?<=\w)\^ (?=[a-z])', r'(?<=\w)[°•■«»]+(?=[\s.,;:])'],
      'furniture_re': r'^\W{0,3}\d{0,3}\s*LECTURES\s+ON\b.{0,12}$|^[VY]OL\.\s+[IVl]+\.?(?:\s+\S{1,4}){0,3}\s*$',
      # the scanner's misreadings, corrected wherever they occur (period spellings such as "errour" and "publick" are kept)
      'text_fix': [(r'\blav/', 'law'), (r'\bLAV[/^]', 'LAW'), (r'\blor\b', 'for'), (r'\bior\b', 'for'), (r'(?:\^|\b1 |\bI )hey\b', 'They'),
                   (r'\bw T hich\b', 'which'), (r'\bT hich\b', 'which'), (r'\bwdiich\b', 'which'), (r'\bwinch\b', 'which'),
                   (r'\bFie (?=enjoyed|favoured|says|was)', 'He '), (r'\bfie was\b', 'he was'), (r'\bshall fie deemed\b', 'shall be deemed'),
                   (r'^([A-Z]) (?=[A-Z]{1,12}\b)', r'\1'), (r'(?<=\s)u (?=[a-z])', '“'),      # a drop capital set apart; an opening quote read as "u"
                   (r'\bo£', 'of'), (r'\bajudge\b', 'a judge'), (r'\beveiy\b', 'every'), (r'\bthfe\b', 'the'), (r'\bothei\b', 'other'),
                   (r'\b1 he\b', 'The'), (r'\bT he\b', 'The')],
      'vol_opt': {1: {'start_re': r'^Part I$'}, 2: {'start_re': r'^Part I$', 'seq_start': {'Part I': 11}},
                  3: {'start_re': r'^Part III$', 'cut_re': r'^ON\s*\n\s*\n+\s*THE HISTORY OF\s*$'}}}),
    ('kent-commentaries-1', 'Commentaries on American Law, Volume I: The Law of Nations, the Government and Constitutional Jurisprudence of the United States, and the Sources of Municipal Law',
     'James Kent', '1826 (rev. ed., 1889)', ['commentariesonam01kentuoft'], 'kent',
     {'start_re': r'^Lecture I\b', 'star_splits': KENT_LECTURES, 'merge_below': 0,
      'strip_re': [r'\s*\[\s*\*\s*\d+\s*\]', r'\s?\((?:[a-z]{1,2}|\d)\)(?=[\s.,;:]|$)', r'^\*\s*'],
      'furniture_re': r'^\S{1,6}\.?\s+[\w.]{1,6}\]\s+[A-Z]|^\d+\s+[A-Z ,.]+\[\s*(?:PART|LECT)',
      'note_re': r'^(?:\([a-z]{1,2}\)|\(\d\)|[*"^]+\s*[A-Z]|\d{1,3}\s+[A-Z])'}),
]



def ocr_num(s):
    # a date the scanner misread: "i" -> 1, "n" -> 11, "io" -> 10
    return s.translate(str.maketrans({'i': '1', 'l': '1', 'I': '1', 'o': '0', 'O': '0', 'n': '11', 'z': '2', 'S': '5'})).replace('1111', '11')


def api(**p):
    p.update(format='json', formatversion=2)
    url = 'https://en.wikisource.org/w/api.php?' + urllib.parse.urlencode(p)
    for a in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))
            time.sleep(2)
            return r
        except Exception as e:
            if getattr(e, 'code', 0) in (429, 503):
                time.sleep(20 * (a + 1))
                continue
            raise
    raise RuntimeError('Wikisource unavailable')


def page_html(bid, title):
    os.makedirs(f'{RAW}/{bid}', exist_ok=True)
    p = f"{RAW}/{bid}/{re.sub(r'[^A-Za-z0-9]+', '_', title)[-150:]}.html"
    if not os.path.exists(p):
        r = api(action='parse', page=title, prop='text', disableeditsection=1, redirects=1)
        open(p, 'w', encoding='utf-8').write(r.get('parse', {}).get('text', ''))
    return open(p, encoding='utf-8').read()


def toc(bid, root, prefix=None):
    """Chapter pages linked from the root page, in the order they appear; book-level pages are expanded the same way."""
    out, seen = [], set()

    def walk(title, depth):
        h = page_html(bid, title)
        for m in re.finditer(r'<a href="/wiki/([^"#?]+)"[^>]*>', h):
            t = urllib.parse.unquote(m.group(1)).replace('_', ' ')
            if not t.startswith(prefix or root + '/') or t in seen or re.search(r'/(Index|Contents|Table of Contents)$', t):
                continue
            seen.add(t)
            sub = page_html(bid, t)
            # a "Book I" page that is only a list of its chapters: follow it instead of keeping it
            kids = sum(1 for k in re.finditer(r'<a href="/wiki/([^"#?]+)"', sub) if urllib.parse.unquote(k.group(1)).replace('_', ' ').startswith(t + '/'))
            if depth < 2 and kids >= 2 and len(text_blocks(sub)) < 12:
                walk(t, depth + 1)
            else:
                out.append(t)
    walk(root, 0)
    return out


DROP = re.compile(r'<(?:sup class="reference|span class="mw-editsection|div class="(?:wst-header|ws-header|ws-noexport|licenseContainer|wst-license|mw-references|navbox))[^>]*>.*?</(?:sup|span|div)>', re.S)


def clean(s):
    s = re.sub(r'<[^>]+>', '', s)
    s = html.unescape(s).replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def text_blocks(h):
    h = re.sub(r'<(style|script)[^>]*>.*?</\1>', '', h, flags=re.S)
    h = re.sub(r'<table[^>]*>.*?</table>', '', h, flags=re.S)
    h = drop_elements(h, 'div', 'wst-header|ws-header|ws-noexport|licenseContainer|wst-license|reflist|references')
    h = re.sub(r'<br\s*/?>\s*<br\s*/?>', '</p><p>', h)      # paragraphs separated only by blank lines
    # a block quotation holding paragraphs is read as those paragraphs (not as one block running to its end)
    h = re.sub(r'<blockquote[^>]*>(.*?)</blockquote>', lambda m: m.group(1) if '<p' in m.group(1) else m.group(0), h, flags=re.S)
    h = re.sub(r'<sup[^>]*class="[^"]*reference[^"]*"[^>]*>.*?</sup>', '', h, flags=re.S)
    h = re.sub(r'<span[^>]*class="[^"]*(?:pagenum|ws-pagenum|mw-editsection)[^"]*"[^>]*>.*?</span>', '', h, flags=re.S)
    h = re.sub(r'<ol class="references">.*?</ol>', '', h, flags=re.S)
    out = []
    for m in re.finditer(r'<(h[2-5]|p|blockquote)[^>]*>(.*?)</\1>', h, re.S):
        t = clean(m.group(2))
        if not t or re.fullmatch(r'[\W\d]{0,4}', t):
            continue
        if re.fullmatch(r'Layout \d+', t):
            continue
        letters = [c for c in t if c.isalpha()]
        caps = letters and sum(c.isupper() for c in letters) > 0.85 * len(letters) and len(t) <= 120
        out.append(['h' if m.group(1).startswith('h') or caps else 'p', t])
    # the short title lines that open a chapter ("Book the first.", "Chapter the first.", "Of the Rights of Persons.")
    for x in out:
        if len(x[1]) > 140:
            break
        if len(x[1]) <= 90:
            x[0] = 'h'
    return out


def smart_title(s):
    small = {'a', 'an', 'the', 'of', 'and', 'or', 'in', 'on', 'to', 'for', 'by', 'at', 'as', 'with', 'from'}
    w = s.lower().rstrip('.').split()
    roman = re.compile(r'^(?=[ivxlc]+\W*$)c{0,3}(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})\W*$')

    def cap(x):      # first letter, letters after a hyphen and initials: "Hayes-Tilden", "B.K. Bruce", '"Negro'
        return x if re.match(r'^\d', x) or x in ('v.', 'vs.', 'et', 'al', 'al.') else re.sub(r'^([^a-z]*)([a-z])|(?<=[-.—])([a-z])', lambda m: (m.group(1) or '') + (m.group(2) or m.group(3)).upper(), x)
    out = []
    for i, x in enumerate(w):
        after_break = i and re.search(r'[:.!?—]$', w[i - 1]) and ((roman.match(w[i - 1]) and x not in ('and', 'or', 'to')) or not re.fullmatch(r'(?:[a-z]\.)+|mr\.|st\.|no\.|vol\.', w[i - 1]))
        if x == 'v.' and i and w[i - 1] not in ('chapter', 'article', 'book', 'part', 'volume', 'section', 'title', 'appendix', 'lecture', 'no.'):
            out.append(x)      # "Marbury v. Madison"
            continue
        out.append(x.upper() if roman.match(x) or (i and w[i - 1] in ('appendix', 'exhibit') and len(x.rstrip(':.')) == 1) else x if i and x in small and not after_break and not x.startswith('(') else cap(x))
    return ' '.join(out)


TOC_LINE = re.compile(r"^(Book|Chapter|Chap|Letter|Part|Section|Query|Article|Number|No\.|[IVXLC]+\.)\b", re.I)


def drop_apparatus(blocks):
    """Remove what a modern editor or transcriber added: transcriber's notes, a printed table of contents, and the
    printer's "End of this Book" / "End of the First Volume" lines."""
    out, i = [], 0
    while i < len(blocks):
        kind, t = blocks[i]
        if re.match(r"^Transcriber.?s? notes?\b", t, re.I):
            i += 1
            while i < len(blocks) and blocks[i][0] != 'h':
                i += 1
            continue
        if re.fullmatch(r"(?:TABLE OF )?CONTENTS\.?", t.strip(), re.I) and i + 1 < len(blocks) and TOC_LINE.match(blocks[i + 1][1]):
            i += 1
            while i < len(blocks) and TOC_LINE.match(blocks[i][1]) and len(blocks[i][1]) < 220:
                i += 1
            continue
        t = re.sub(r"\s*End of (?:this|the \w+) (?:Book|Volume)\.?\s*$", "", t)
        if t:
            out.append([kind, t])
        i += 1
    return out


def write_book(meta, parts):
    """parts: [(name, blocks)] or [(name, blocks, extra chapter fields)]; writes the per-part files and the book file, returns the index entry."""
    bid = meta['id']
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if re.fullmatch(re.escape(bid) + r'(-\d+)?\.js', f):
            os.remove(os.path.join(OUT, f))
    tocout, words = [], 0
    for n, part in enumerate(parts, 1):
        name, b0, extra = part[0], drop_apparatus(part[1]), (part[2] if len(part) > 2 else {})  # extra: e.g. a part's own source
        b = []
        for kind, t in b0:
            t = t.replace('ſ', 's')            # the long s of 18th-century printing
            # a paragraph cut by a page break (it goes on in lower case after one that doesn't end a sentence)
            if b and kind == 'p' and b[-1][0] == 'p' and re.match(r'^[a-z]', t) and not re.search(r'[.!?:"”’)\]]$', b[-1][1]):
                b[-1][1] = b[-1][1][:-1] + t if re.search(r'[a-z]-$', b[-1][1]) else b[-1][1] + ' ' + t
                continue
            b.append([kind, t])
        w = sum(len(x[1].split()) for x in b)
        words += w
        tocout.append([name, w])
        open(f'{OUT}/{bid}-{n}.js', 'w', encoding='utf-8').write('window.LIB_CHS=window.LIB_CHS||{};window.LIB_CHS[' + json.dumps(f'{bid}-{n}') + ']=' + json.dumps(dict({'id': bid, 'n': n, 't': name, 'b': b}, **extra), ensure_ascii=False, separators=(',', ':')) + ';')
    meta = dict(meta, toc=tocout)
    open(f'{OUT}/{bid}.js', 'w', encoding='utf-8').write('window.LIB_BOOKS=window.LIB_BOOKS||{};window.LIB_BOOKS[' + json.dumps(bid) + ']=' + json.dumps(meta, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{bid}: {len(parts)} parts, {words:,} words', flush=True)
    return {'id': bid, 'title': meta['title'], 'author': meta['author'], 'year': meta['year'], 'corner': meta['corner'],
            'chapters': len(parts), 'words': words, 'srcName': meta['srcName']}


APPENDIX_NAMES = {'farrand-3': {
    'Appendix B': 'Appendix B: The Delegates, Their Credentials and Attendance',
    'Appendix C': 'Appendix C: The Virginia Plan (Randolph Resolutions)',
    'Appendix D': 'Appendix D: The Pinckney Plan',
    'Appendix E': 'Appendix E: The New Jersey Plan',
    'Appendix F': "Appendix F: Hamilton's Plan",
}}
# works whose short pages are real documents (a two-line letter), not navigation pages
SHORT_PAGES_OK = {'farrand-3'}


def build(bid, title, author, year, root, corner, prefix=None):
    chapters = toc(bid, root, prefix) or [root]
    # appendices in letter order (the root page can link them out of order), source order within each
    order = {t: i for i, t in enumerate(chapters)}
    chapters.sort(key=lambda t: ((re.search(r'/Appendix ([A-Z])\b', t) or re.search(r'$', '')).group(0), order[t]))
    parts = []
    for t in chapters:
        b = text_blocks(page_html(bid, t))
        if sum(len(x[1].split()) for x in b) < (20 if bid in SHORT_PAGES_OK else 150):
            continue
        name = t[len(root) + 1:] if t.startswith(root + '/') else t[len(prefix) - 4:] if prefix and t.startswith(prefix) else title
        name = name.replace('/', ' · ')
        if re.search(r'Chapter \d+$', name):          # "Book 3 · Chapter 8" -> "Book 3 · Chapter 8: The Legislature"
            hs = [x[1] for x in b[:6] if x[0] == 'h']
            k = next((i for i, h in enumerate(hs) if re.match(r'^CHAPTER\b', h, re.I)), None)
            if k is not None and k + 1 < len(hs) and not re.match(r'^(CHAPTER|BOOK)\b', hs[k + 1], re.I):
                name += ': ' + smart_title(hs[k + 1])
        if re.search(r'· [IVXLC]+$', name):          # "Appendix A · CLVII" -> "Appendix A · CLVII: Gerry to ..."
            first = next((x[1] for x in b if x[0] == 'h' and not re.fullmatch(r'[IVXLCⅠ-ↈ]+[a-z]?\.?', x[1].strip())), '')
            first = re.sub(r'^[IVXLCⅠ-ↈ]+[a-z]?\.\s*', '', first)      # "IX. James Madison to ..." -> "James Madison to ..."
            if first:
                name += ': ' + (first if len(first) <= 90 else first[:88].rsplit(' ', 1)[0] + '…')
        name = APPENDIX_NAMES.get(bid, {}).get(name, name)
        parts.append((name, b))
    src = 'https://en.wikisource.org/wiki/' + urllib.parse.quote(root.replace(' ', '_'))
    return write_book({'id': bid, 'title': title, 'author': author, 'year': year, 'src': src, 'srcName': 'Wikisource',
                       'license': 'Public-domain text; Wikisource transcription, CC BY-SA 4.0', 'corner': corner}, parts)


# ---------------------------------------------------------------------------------------------- Project Gutenberg
MIRRORS = ['https://www.gutenberg.org/cache/epub/{n}/pg{n}-images.html',
           'http://mirrors.xmission.com/gutenberg/{p}/{n}/{n}-h/{n}-h.htm',
           'https://gutenberg.pglaf.org/{p}/{n}/{n}-h/{n}-h.htm']


def gutenberg_html(n):
    """The eBook's page. Letters an old file encoded twice ("Ã©" for "é", "Â£" for "£") are put right."""
    return re.sub(r'[\xc2\xc3][\x80-\xbf]', lambda m: m.group(0).encode('latin-1').decode('utf-8'), gutenberg_page(n))


def gutenberg_page(n):
    os.makedirs(f'{RAW}/gutenberg', exist_ok=True)
    path = f'{RAW}/gutenberg/{n}.html'
    if not os.path.exists(path):
        s = str(n)
        p = '/'.join(s[:-1]) if len(s) > 1 else '0'
        for m in MIRRORS:
            try:
                data = urllib.request.urlopen(urllib.request.Request(m.format(n=n, p=p), headers=UA), timeout=120).read()
                if b'START OF TH' in data:
                    open(path, 'wb').write(data)
                    break
            except Exception as e:
                print(f'  {n}: {m.split("/")[2]}: {e}', flush=True)
            time.sleep(2)
        else:
            data = gutenberg_txt_html(n)      # some older eBooks exist only as plain text on the mirrors
            if not data:
                raise RuntimeError(f'eBook {n}: no copy found')
            open(path, 'wb').write(data)
    raw = open(path, 'rb').read()
    m = re.search(rb'charset=["\']?([\w-]+)', raw[:3000])
    enc = (m.group(1).decode() if m else 'utf-8').lower()
    try:
        return raw.decode(enc)
    except (LookupError, UnicodeDecodeError):
        return raw.decode('cp1252', errors='replace')


def drop_elements(h, tag, cls):
    """Remove every <tag class="...cls..."> element with its contents (nesting-aware)."""
    opener = re.compile(r'<%s\b[^>]*class=["\'][^"\']*\b(?:%s)\b[^"\']*["\'][^>]*>' % (tag, cls), re.I)
    tok = re.compile(r'<(/?)%s\b[^>]*>' % tag, re.I)
    while True:
        m = opener.search(h)
        if not m:
            return h
        depth, i = 1, m.end()
        while depth:
            t = tok.search(h, i)
            if not t:
                i = len(h)
                break
            depth += -1 if t.group(1) else 1
            i = t.end()
        h = h[:m.start()] + h[i:]


def drop_inline_notes(h):
    """Remove footnotes printed inside the text, "[Footnote: ... [see] ...]", brackets within them included."""
    out, i = [], 0
    for m in re.finditer(r'\[Footnote\b', h):
        if m.start() < i:
            continue
        depth, j = 0, m.start()
        while j < len(h):
            depth += (h[j] == '[') - (h[j] == ']')
            j += 1
            if not depth:
                break
        if depth or j - m.start() > 8000:      # never closed: leave the text alone
            continue
        out.append(h[i:m.start()])
        i = j
    return ''.join(out) + h[i:]


NOTE_DIGIT = re.compile(r'(?<=[a-z][.,;:?!)"”’\'])\d{1,2}(?=\s|$)|(?<=[a-z]{3})\d{1,2}(?=[\s.,;]|$)')


def drop_note_digits(blocks):
    """The note numbers left in the text ("the aforesaid,2 and"), and the notes themselves ("1B. P. Poore, The Federal ...")."""
    out = []
    for k, t in blocks:
        if k == 'p' and re.match(r'\d{1,2} ?[A-Z“"\'(](?!\w*day\b)', t) and not re.match(r'\d{1,2} (?:[A-Z][a-z]+ )?\d', t):
            continue
        t = NOTE_DIGIT.sub('', t) if k == 'p' else re.sub(r'(?<=[A-Za-z.,"”\]])\d{1,2}$', '', t)
        out.append([k, t])
    return out


def table_lines(m):
    """A table as paragraphs, one per row, cells joined by a middle dot; a table that only lays out the page is unwrapped."""
    t = m.group(0)
    if len(re.findall(r'<(?:p|h[1-6])\b', t, re.I)) >= 20:
        return re.sub(r'</?(?:table|tbody|thead|tr|t[dh])\b[^>]*>', ' ', t, flags=re.I)
    rows = []
    for row in re.findall(r'<tr\b[^>]*>(.*?)(?=<tr\b|</tr>|</table>|$)', t, re.S | re.I):
        cells = [clean(c) for c in re.findall(r'<t[dh]\b[^>]*>(.*?)(?=<t[dh]\b|</t[dh]>|$)', row, re.S | re.I)]
        rows.append(' · '.join(c for c in cells if c))
    return ''.join(f'<p>{html.escape(x)}</p>' for x in rows if x)


def gutenberg_blocks(h, tables=False):
    a = re.search(r'\*\*\* ?START OF TH[^*]*\*\*\*', h)
    z = re.search(r'\*\*\* ?END OF TH[^*]*\*\*\*', h)
    h = h[a.end() if a else 0: z.start() if z else len(h)]
    h = re.sub(r'<(style|script)[^>]*>.*?</\1>', '', h, flags=re.S | re.I)
    h = re.sub(r'<table[^>]*>.*?</table>', table_lines if tables else '', h, flags=re.S | re.I)
    for tag in ('div', 'p', 'span'):
        h = drop_elements(h, tag, 'footnotes?|pagenum|pageno|tei-pb|toc|transnote|tnotes?|figcenter|caption|blockquot-toc')
    h = re.sub(r'<a\b[^>]*(?:fnanchor|#Footnote|#FN|#fn|#note_)[^>]*>.*?</a>', '', h, flags=re.S | re.I)
    # other note markers: a link or superscript that holds only a number, a letter in brackets or a mark
    h = re.sub(r'<a\b[^>]*href=["\']?#[^>]*>\s*(?:<[^>]+>\s*)*(?:[\[(]?\d{1,4}[\])]?|\[\w{1,3}\]|[*†‡§]+)\s*(?:</[^a][^>]*>\s*)*</a>', '', h, flags=re.S | re.I)
    h = re.sub(r'<sup\b[^>]*>\s*[\[(]?\d{1,3}[\])]?\s*</sup>', '', h, flags=re.S | re.I)
    h = drop_inline_notes(re.sub(r'<br\s*/?>', ' ', h, flags=re.I))
    out = []
    for m in re.finditer(r'<(h[1-6]|p)\b[^>]*>(.*?)</\1>', h, re.S | re.I):
        t = clean(m.group(2)).replace('\xad', '').replace('​', '')
        t = re.sub(r'\s*\[(?:Footnote:? ?)?(?:\d+|[a-z])\]', '', t).strip()
        t = re.sub(r'\s*\[Footnote \w{1,3}: [^\]]*\]', '', t).strip()      # a footnote printed inline: [Footnote s: ...]
        if not t or re.fullmatch(r'[\W\d]{0,4}|[\W_]+', t) or re.fullmatch(r'\[Illustration[^\]]*\]', t):
            continue
        if re.match(r'^(?:E-text prepared by|Produced by)\b', t):      # the transcribers' credit line
            continue
        if re.match(r'^(?:End of )?(?:The )?Project Gutenberg(?:’s|\'s| e-?Book,?) ', t, re.I):      # the eBook's own title line
            continue
        out.append([m.group(1).lower(), t])
    return out


SKIP_PART = re.compile(r'^(contents|table of contents|list of|index|footnotes?|notes?|illustrations|transcriber|errata|advertisements?|bibliography|reference list)\b', re.I)


def part_title(t, opt):
    t = re.sub(r'\s*[—–-]+\s*$', '', t).strip()
    for pat, rep in opt.get('title_sub', []):
        t = re.sub(pat, rep, t)
    if opt.get('title_re'):
        m = re.match(opt['title_re'], t)
        if m:
            return m.group(1)
    if opt.get('invert_name'):          # "Gerry, Elbridge. Observations ..." -> "Elbridge Gerry, Observations ..."
        t = re.sub(r'^([A-Z][\w’\']+), ([A-Z][\w. ]+?)\. ', r'\2 \1, ', t)
    letters = [c for c in t if c.isalpha()]
    if opt.get('smart') or (letters and sum(c.isupper() for c in letters) > 0.85 * len(letters)):
        t = smart_title(t)
    t = t.rstrip('.,;: ')
    t = opt.get('rename', {}).get(t, t)
    if len(t) > 80:
        t = t[:78].rsplit(' ', 1)[0] + '…'
    return t


def split_long(parts, even=False):
    """A very long division (Oceana's "Model", 72,000 words) is read in pieces of about 12,000 words, cut at a heading
    where there is one nearby, otherwise between paragraphs. even: the length still to come is shared out again after every cut, so the last piece is not the longest."""
    split = []
    for n, b in parts:
        w = sum(len(x[1].split()) for x in b)
        if w <= 20000:
            split.append((n, b))
            continue
        k = -(-w // 12000)
        target, pieces, cur, cw = w / k, [], [], 0
        for x in b:
            xw = len(x[1].split())
            if cur and cw >= target * (0.8 if x[0] == 'h' else 1.0) and len(pieces) < k - 1:
                pieces.append(cur)
                if even:
                    w -= cw
                    target = w / (k - len(pieces))
                cur, cw = [], 0
            cur.append(x)
            cw += xw
        pieces.append(cur)
        split.extend((f'{n} ({i} of {len(pieces)})', pc) for i, pc in enumerate(pieces, 1))
    return split


def sub_title(name, b):
    """'Chapter IV' -> 'Chapter IV: Origin and Necessity of the Power to Regulate Commerce', from the short lines under
    the heading (a date line becomes a parenthesis: 'Chapter I: Organization of the First Continental Congress (1774-1775)')."""
    if not re.fullmatch(r"(?:.* · )?(?:Chapter|Book|Part|Section|Letter|Number|No\.)\s+[IVXLC\d]+", name, re.I):
        return name
    nxt = [x[1] for x in b[1:3] if len(x[1]) <= 400 or '....' in x[1][:400]]
    date = ''
    if nxt and len(nxt[0]) <= 40 and re.match(r'(?:\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?,? ?\d)', nxt[0]):
        date, nxt = nxt[0].rstrip('.'), nxt[1:]
    sub = re.split(r'\.\s*[—–-]|\.{3,}|\.$', nxt[0])[0].strip() if nxt else ''
    if nxt and '....' in nxt[0] and sub:      # a chapter's printed summary ("Greene invests Camden.... Battle of ..."): its first item
        sub += '…'
    elif not sub or len(sub) > 120 or (b[1][0] == 'p' and len(nxt[0]) > 200 and not date):
        return name + (f' ({date})' if date else '')
    else:      # the opening sentence of the text is not a subtitle: a subtitle capitalizes most of its longer words
        long_words = [x for x in sub.split() if len(x) > 3]
        if long_words and sum(x[0].isupper() for x in long_words) < 0.35 * len(long_words):
            return name + (f' ({date})' if date else '')
    letters = [c for c in sub if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) > 0.85 * len(letters):
        sub = smart_title(sub)
    return f'{name}: {sub}' + (f' ({date})' if date else '')


MONTH = 'January|February|March|April|May|June|July|August|September|October|November|December'


def group_label(names, parts):
    """'March to May 1771: To Arthur Lee, Article Signed "Candidus," and 4 more', from the dates printed under the headings."""
    dates, own, names = [], [], list(names)
    pat = r'\b(%s|Jan|Feb|Mar|Apr|Aug|Sept?|Oct|Nov|Dec)[a-z.]*,?(?: \d{1,2}(?:st|nd|rd|th|d)?)?[.,]* +(1[78]\d\d)\b' % MONTH
    for i, b in enumerate(parts):
        m = re.search(pat, names[i], re.I)      # "To John Page, January 22, 1779": the title's own date, said once in the label
        if m:
            names[i] = re.sub(r'[\s,.*—-]+$', '', names[i][:m.start()] + names[i][m.end():]) or names[i]
            own.append((next(x for x in MONTH.split('|') if x.lower().startswith(m.group(1)[:3].lower())), m.group(2)))
        else:
            m = re.search(pat, ' '.join(x[1][:160] for x in b[1:7]), re.I)
        if m:
            dates.append((next(x for x in MONTH.split('|') if x.lower().startswith(m.group(1)[:3].lower())), m.group(2)))
    if own:      # the dates in the titles are the letters' own; one found in a text may be of something it cites
        dates = sorted(own, key=lambda d: (d[1], MONTH.split('|').index(d[0])))
    seen = list(dict.fromkeys(re.sub(r'\.(?=["”]$)', '', re.sub(r'\[(.*)\]$', r'\1', n)) for n in names))
    what = seen[0] if len(seen) == 1 else f'{seen[0]} and {seen[1]}' if len(seen) == 2 else f'{seen[0]}, {seen[1]}, and {len(seen) - 2} more'
    if not dates:
        return what
    (m1, y1), (m2, y2) = dates[0], dates[-1]
    when = f'{m1} {y1}' if (m1, y1) == (m2, y2) else f'{m1} to {m2} {y1}' if y1 == y2 else f'{m1} {y1} to {m2} {y2}'
    return f'{when}: {what}'


def group_small(vparts, size, skip):
    """Runs of short letters and articles joined into parts of about `size` words, named from their dates and first titles."""
    out, cur, names, own, w = [], [], [], [], 0
    titled = []      # whether the part's date stands in its letters' own titles
    def flush():
        if cur:
            out.append((group_label(names, own), list(cur)))
            titled.append(any(re.search(r'\b1[78]\d\d\b', n) for n in names))
    for n, b in vparts:
        if SKIP_PART.match(n) or (skip and skip.match(n)):
            continue
        bw = sum(len(x[1].split()) for x in b)
        if cur and w + bw > size * 1.5:
            flush()
            cur, names, own, w = [], [], [], 0
        cur.extend(b)
        names.append(n)
        own.append(b)
        w += bw
        if w >= size:
            flush()
            cur, names, own, w = [], [], [], 0
    flush()
    # a date later than the next part's came from a citation, not from the letter itself: leave it off
    when = lambda n: (lambda m: m and (int(m.group(2)), MONTH.split('|').index(m.group(1))))(re.match(r'(%s)(?: \d{4})?(?: to \w+)? (\d{4})' % MONTH, n))
    for i in range(len(out) - 1):
        a, b = when(out[i][0]), when(out[i + 1][0])
        if a and b and a > b and not titled[i]:
            out[i] = (out[i][0].split(': ', 1)[1], out[i][1])
    return out


DAY_HEAD = re.compile(r'^(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,? (?:evening, )?((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2})\b', re.I)


CONGRESS_START = {  # the month and year each session of the first twelve Congresses opened
    (1, 1): (3, 1789), (1, 2): (1, 1790), (1, 3): (12, 1790), (2, 1): (10, 1791), (2, 2): (11, 1792), (3, 1): (12, 1793), (3, 2): (11, 1794),
    (4, 1): (12, 1795), (4, 2): (12, 1796), (5, 1): (5, 1797), (5, 2): (11, 1797), (5, 3): (12, 1798), (6, 1): (12, 1799), (6, 2): (11, 1800),
    (7, 1): (12, 1801), (7, 2): (12, 1802), (8, 1): (10, 1803), (8, 2): (11, 1804), (9, 1): (12, 1805), (9, 2): (12, 1806), (10, 1): (10, 1807),
    (10, 2): (11, 1808), (11, 1): (5, 1809), (11, 2): (11, 1809), (11, 3): (12, 1810), (12, 1): (11, 1811), (12, 2): (11, 1812)}
ORDINAL = ['', '1st', '2d', '3d'] + [f'{n}th' for n in range(4, 13)]
ORDINAL_WORDS = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split()


def congress_titles(vparts):
    """'FIRST CONGRESS.—FIRST SESSION.' -> '1st Congress, 1st Session · House' or '· Senate', from the lines under it."""
    out, last = [], ''
    for n, b in vparts:
        m = re.match(r'(\w+) Congress\W+(\w+) Session', n, re.I)
        if m:
            last = '%s Congress, %s Session' % tuple(ORDINAL[ORDINAL_WORDS.index(x.lower()) + 1] for x in m.groups())
            top = ' '.join(x[1] for x in b[:7] if len(x[1]) < 200)
            n = last + (' · House' if re.search('HOUSE OF REPRESENTATIVES', top) else ' · Senate')
        elif last and not re.match('Index', n):
            n = f'{last} · {n}'
        out.append((n, b))
    return out


def name_by_days(name, b):
    """'1st Congress, 1st Session · House (3 of 12)' -> '1st Congress, 1st Session · House: April 21 to May 6, 1789'."""
    m = re.match(r'(.*?) \(\d+ of \d+\)$', name)
    days = [d.group(1) for d in (DAY_HEAD.match(t) for k, t in b if k == 'h') if d]
    c = re.match(r'(\d+)\w+ Congress, (\d+)', name)
    if not days or not c:
        return name
    month, year = CONGRESS_START[int(c.group(1)), int(c.group(2))]
    ds = [d.title() for d in (days[0], days[-1])]
    y = [year + (MONTH.split('|').index(d.split()[0]) + 1 < month) for d in ds]
    when = f'{ds[0]}, {y[0]}' if ds[0] == ds[1] else f'{ds[0]} to {ds[1]}, {y[1]}' if y[0] == y[1] else f'{ds[0]}, {y[0]} to {ds[1]}, {y[1]}'
    return f'{m.group(1) if m else name}: {when}'


def name_dates(name, b, y1, y2):
    """'Special Messages (2 of 3)' -> 'Special Messages (January to April 1802)', from the dates printed between y1 and y2 on
    the short lines of the part (the date and place of each message)."""
    found = []
    for _, t in b:
        if len(t) < 120:
            found += [(m, int(y)) for m, y in re.findall(r'\b(%s) \d{1,2}, (1[78]\d\d)\b' % MONTH, t, re.I) if y1 <= int(y) <= y2]
        # "Given under my hand ... this 22d day of April, A.D. 1793"
        found += [(m, int(y)) for m, y in re.findall(r'^(?:Done|Given|In (?:testimony|witness)|By the President|\[SEAL).*\bday of (%s),?[^.]{0,40}?(?:A\. ?D\. ?)?(1[78]\d\d)\b' % MONTH, t, re.I) if y1 <= int(y) <= y2]
    if not found or re.search('Impeachment', name):
        return name
    if re.search(r'^(?!.*Special).*(?:Annual|Inaugural)', name):      # one document: its own date, not those of the events it tells of
        if re.search(r'\(\d+ of \d+\)$', name):
            return name
        ends = [x for x in b[:4] + b[-4:] if len(x[1]) < 120]
        own = [(m, y) for _, t in ends for m, y in re.findall(r'\b(%s) \d{1,2}, (1[789]\d\d)\b' % MONTH, t, re.I) if y1 <= int(y) <= y2]
        return f'{name} ({own[0][0].title()} {own[0][1]})' if own else name
    key = lambda d: (d[1], MONTH.lower().split('|').index(d[0].lower()))
    (m1, a), (m2, z) = min(found, key=key), max(found, key=key)
    m1, m2 = m1.title(), m2.title()
    when = f'{m1} {a}' if (m1, a) == (m2, z) else f'{m1} to {m2} {a}' if a == z else f'{m1} {a} to {m2} {z}'
    return f"{re.sub(r' [(][0-9]+ of [0-9]+[)]$', '', name)} ({when})"


def cut_at(blocks, marks):
    """[(regex, part title)]: a part opens at the first block after the last one that matches; what precedes the first is left
    out. A title of None ends the book there."""
    parts, i = [], 0
    for pat, title in marks:
        j = next((k for k in range(i, len(blocks)) if re.match(pat, blocks[k][1])), None)
        if j is None:
            raise RuntimeError(f'no block matches {pat!r}')
        if parts:
            parts[-1][1].extend(blocks[i:j])
        if title is None:
            return parts
        parts.append((title, [['h', blocks[j][1]] if blocks[j][0] != 'p' or len(blocks[j][1]) < 90 else ['p', blocks[j][1]]]))
        i = j + 1
    parts[-1][1].extend(blocks[i:])
    return parts


def build_gutenberg(bid, title, author, year, nums, corner, opt):
    """opt: title_re (part title = its first group), smart (title-case every part title), invert_name, rename
    ({part title: new title}), nosplit_re (split-level headings that stay inside the part: "Mr. Lincoln's Rejoinder"),
    drop_re (sub-headings dropped with what follows them up to the next heading of the same or a higher level: an
    editor's notes), skip_re (more part titles to leave out), drop_front (leave out what precedes the first part),
    vol_labels (part-title prefix for each eBook instead of "Vol. I · "; '' for none), split (the heading level to split
    at, instead of the highest one used three times), head_re (paragraphs that open a part, as if they were headings:
    an eBook without headings), title_sub ([(regex, replacement)] applied to part titles first), stop_re (the part whose
    title matches and everything after it in that eBook are left out), keep_re (only parts whose title matches are
    kept), book_re (part titles that name a book: they prefix the parts that follow, "Book II · Chapter III"), sub_title
    (a bare "Chapter IV" takes the subtitle printed under it), resplit ({part-title regex: heading level}: such a part
    is split again at that level, "Magna Carta · Chapter Thirty-Nine"), head_text (a head_re paragraph is shown as its part
    title: an editor's label such as "State of the Union Address George Washington ..."), marks (the parts given one by one, see cut_at), note_digits (strip
    note numbers left bare in the text), text_sub ([(regex, replacement)] for a transcription's own slips), tables (rows of a table
    become lines of text), even (see split_long), congress and name_by_days (Benton's debates), name_dates ((first, last year):
    see name_dates; or {volume label: (first, last year)}), min_part (a part shorter than this
    many words joins the next; 120), vol_opt ({volume number: options for that eBook only})."""
    parts = []
    for v, num in enumerate(nums, 1):
        vo = dict(opt, **opt.get('vol_opt', {}).get(v, {}))
        nosplit = re.compile(vo['nosplit_re'], re.I) if vo.get('nosplit_re') else None
        drop = re.compile(vo['drop_re'], re.I) if vo.get('drop_re') else None
        skip = re.compile(vo['skip_re'], re.I) if vo.get('skip_re') else None
        heads = re.compile(vo['head_re']) if vo.get('head_re') else None
        blocks = gutenberg_blocks(gutenberg_html(num), vo.get('tables'))
        if vo.get('note_digits'):
            blocks = drop_note_digits(blocks)
        for pat, rep in vo.get('text_sub', []):
            blocks = [[k, t] for k, t in ((k, re.sub(pat, rep, t).strip()) for k, t in blocks) if t]
        if vo.get('marks'):
            prefix = vo['vol_labels'][v - 1] + ' · ' if vo.get('vol_labels') and vo['vol_labels'][v - 1] else ''
            parts.extend((prefix + n, [['p' if k == 'p' else 'h', t] for k, t in b]) for n, b in cut_at(blocks, vo['marks']))
            continue
        levels = [x[0] for x in blocks if x[0] != 'p' and not (nosplit and nosplit.match(x[1]))]
        # split at the highest heading level used at least three times (h1 is usually only the title page)
        split = vo.get('split') or next((l for l in ('h1', 'h2', 'h3', 'h4') if levels.count(l) >= 3), None)
        if heads:
            blocks = [[split, part_title(t, vo) if vo.get('head_text') else t] if k == 'p' and heads.match(t) else [k, t] for k, t in blocks]
        for pat, lvl in vo.get('h_to', {}).items():
            blocks = [[lvl, t] if k != 'p' and re.match(pat, t) else [k, t] for k, t in blocks]
        cur, name, vparts, dropping = [], vo.get('front_title', 'Front matter'), [], None
        for kind, t in blocks:
            if dropping and kind != 'p' and kind <= dropping:
                dropping = None
            if dropping:
                continue
            if drop and kind != 'p' and kind != split and drop.match(t):
                dropping = kind
                continue
            if kind == split and not (nosplit and nosplit.match(t)):
                vparts.append((name, cur))
                cur, name = [], part_title(t, vo)
                cur.append(['h', t])
            else:
                cur.append([kind, t])      # heading levels kept until the part is written (resplit reads them)
        vparts.append((name, cur))
        if vo.get('drop_front') and vparts and vparts[0][0] == 'Front matter':
            vparts = vparts[1:]
        if vo.get('start_re'):      # begin at the (last, with start_last: past a table of contents) part whose title matches
            ks = [i for i, (n, _) in enumerate(vparts) if re.match(vo['start_re'], n, re.I)] or [0]
            k0 = ks[-1] if vo.get('start_last') else ks[0]
            if vo.get('toc_titles'):      # chapter titles from the summaries printed in the table of contents
                toc = {}
                for n, b in vparts[:k0]:
                    if re.fullmatch(r'Chapter [IVXLC]+', n) and len(b) > 1:
                        first = re.split(r'\.\s*--|\.\s*—', b[1][1])[0].strip().rstrip('.')
                        toc[n] = f'{n}: {smart_title(first)}' if len(first) < 110 else n
                vparts = [(toc.get(n, n), b) for n, b in vparts]
            vparts = vparts[k0:]
        if vo.get('stop_re'):
            k = next((i for i, (n, _) in enumerate(vparts) if re.match(vo['stop_re'], n, re.I)), None)
            vparts = vparts[:k] if k is not None else vparts
        if vo.get('keep_re'):
            vparts = [(n, b) for n, b in vparts if re.match(vo['keep_re'], n, re.I)]
        for pat, lvl in vo.get('resplit', {}).items():      # a very long part read in its own sections
            out = []
            for n, b in vparts:
                if not re.match(pat, n, re.I):
                    out.append((n, b))
                    continue
                cur, cn = [], n
                for x in b:
                    if x[0] == lvl and cur:
                        out.append((cn, cur))
                        cur, cn = [], f'{n} · {part_title(x[1], vo)}'
                    cur.append(x)
                out.append((cn, cur))
            vparts = out
        if vo.get('sub_title'):
            vparts = [(sub_title(n, b), b) for n, b in vparts]
        if vo.get('group_small'):      # letters and articles too short to be parts of their own: several to a part
            vparts = group_small(vparts, vo['group_small'], skip)
        bookre = re.compile(vo['book_re'], re.I) if vo.get('book_re') else None
        if bookre:
            book, named = '', []
            for n, b in vparts:
                if bookre.match(n):
                    book = bookre.match(n).group(0)
                elif book and not SKIP_PART.match(n) and not (skip and skip.match(n)):
                    n = f'{book} · {n}'
                named.append((n, b))
            vparts = named
        if vo.get('congress'):
            vparts = congress_titles(vparts)
        merged = []
        for name, b in vparts:
            w = sum(len(x[1].split()) for x in b)
            if SKIP_PART.match(name) or (skip and skip.match(name)) or not b:
                continue
            # a part that is only headings or a few lines (a "Book I" divider, a half-title) joins the next one
            if merged and merged[-1][2] < vo.get('min_part', 120):
                pn, pb, pw = merged.pop()
                keep_prev = pn != 'Front matter' and not (bookre and bookre.match(pn))
                name, b, w = (pn if keep_prev else name), pb + b, pw + w
            merged.append((name, b, w))
        if merged and merged[-1][2] < 120 and len(merged) > 1:
            pn, pb, pw = merged.pop()
            merged[-1] = (merged[-1][0], merged[-1][1] + pb, merged[-1][2] + pw)
        if opt.get('vol_labels'):
            prefix = opt['vol_labels'][v - 1] + ' · ' if opt['vol_labels'][v - 1] else ''
        else:
            prefix = f'Vol. {["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][v - 1]} · ' if len(nums) > 1 else ''
        for name, b, w in merged:
            while b and b[-1][0] != 'p':      # a heading whose text was left out ("NOTES")
                b = b[:-1]
            if w < 60:
                continue
            parts.append((prefix + name, [['p' if k == 'p' else 'h', t] for k, t in b]))
    if len(parts) == 1 and parts[0][0] == 'Front matter':      # a single essay or speech: the part is the work
        parts = [(title, parts[0][1])]
    parts = split_long(parts, opt.get('even'))
    if opt.get('name_by_days'):
        parts = [(name_by_days(n, b), b) for n, b in parts]
    if opt.get('name_dates'):
        nd = opt['name_dates']      # (first, last year), or those years for each volume label
        span = lambda n: nd if isinstance(nd, tuple) else nd[n.split(' · ')[0]]
        parts = [(name_dates(n, b, *span(n)), b) for n, b in parts]
    if opt.get('number_repeats'):      # "Special Messages" once for every session of Congress: "Special Messages (3)"
        seen, total = {}, {}
        for n, _ in parts:
            total[n] = total.get(n, 0) + 1
        for i, (n, b) in enumerate(parts):
            if total[n] > 1:
                seen[n] = seen.get(n, 0) + 1
                parts[i] = (f'{n} ({seen[n]})', b)
    src = f'https://www.gutenberg.org/ebooks/{nums[0]}'
    lic = 'Public-domain text from Project Gutenberg (eBook' + ('s ' if len(set(nums)) > 1 else ' ') + ', '.join(f'#{n}' for n in dict.fromkeys(nums)) + ')'
    return write_book({'id': bid, 'title': title, 'author': author, 'year': year, 'src': src, 'srcName': 'Project Gutenberg',
                       'license': lic, 'corner': corner}, parts)


# ---------------------------------------------------------------------------------------------- Evans-TCP (CC0)
TEI = '{http://www.tei-c.org/ns/1.0}'


def tcp_xml(n):
    import xml.etree.ElementTree as ET
    os.makedirs(f'{RAW}/tcp', exist_ok=True)
    path = f'{RAW}/tcp/{n}.xml'
    if not os.path.exists(path):
        data = urllib.request.urlopen(urllib.request.Request(f'https://raw.githubusercontent.com/textcreationpartnership/{n}/master/{n}.xml', headers=UA), timeout=120).read()
        if b'publicdomain/zero' not in data:
            raise RuntimeError(f'{n}: not marked CC0')
        open(path, 'wb').write(data)
        time.sleep(1)
    return ET.parse(path).getroot()


def tcp_text(el):
    """An element's text: notes and page breaks dropped, end-of-line hyphens joined, illegible letters shown as ◊."""
    out = [el.text or '']
    for c in el:
        tag = c.tag.replace(TEI, '')
        if tag in ('note', 'pb', 'figure'):
            pass
        elif tag == 'g' and (c.get('ref') or '').startswith('char:EOL'):
            pass
        elif tag == 'gap':
            m = re.match(r'(\d+) letters?', c.get('extent') or '')
            out.append('◊' * int(m.group(1)) if m else '◊◊◊')
        else:
            out.append(tcp_text(c))
        out.append(c.tail or '')
    return ''.join(out)


def tcp_blocks(div):
    blocks = []
    for c in div:
        tag = c.tag.replace(TEI, '')
        if tag in ('note', 'pb', 'figure', 'table'):
            continue
        if tag in ('div', 'floatingText', 'body', 'group', 'text'):
            blocks.extend(tcp_blocks(c))
        elif tag in ('opener', 'closer', 'list', 'lg', 'sp'):
            for k in c:
                t = re.sub(r'\s+', ' ', tcp_text(k)).strip()
                if t:
                    blocks.append(['p', t])
        else:
            t = re.sub(r'\s+', ' ', tcp_text(c)).strip()
            if t:
                blocks.append(['h' if tag == 'head' else 'p', t])
    return blocks


def tcp_divs(n, sel):
    whole = tcp_xml(n).find(f'{TEI}text')
    if sel.get('text'):      # a volume that binds several texts
        whole = whole.findall(f'{TEI}group/{TEI}text')[sel['text'] - 1]
    body = whole.find(f"{TEI}{sel['zone']}") if sel.get('zone') else whole.find(f'{TEI}body')
    if body is None:
        body = whole.find(f'.//{TEI}body')
    if sel.get('whole'):
        return [('', body)]
    roots = [body]
    if sel.get('within'):
        w = sel['within']
        roots = [d for d in body.iter(f'{TEI}div') if d.get('type') == w.get('type') and (not w.get('n') or d.get('n') == w['n'])]
    out = []
    for d in (x for r in roots for x in (r.findall(f'{TEI}div') if sel.get('top') else r.iter(f'{TEI}div'))):
        if sel.get('type') and d.get('type') != sel['type'] or sel.get('n') and d.get('n') != sel['n']:
            continue
        h = d.find(f'{TEI}head')
        head = re.sub(r'\s+', ' ', tcp_text(h)).strip() if h is not None else ''
        if sel.get('head') and not re.search(sel['head'], head):
            continue
        out.append((head, d))
    return out


def tidy_head(h):
    """'CHAP. III. Of  Adams  Title to Sovereignty' -> 'Chapter III: Of Adams Title to Sovereignty'"""
    h = re.sub(r'\s+', ' ', h.replace('ſ', 's')).strip().rstrip('.')
    h = re.sub(r'^SKETCH ([IVX]+)\.\s*', r'Sketch \1: ', h)
    h = re.sub(r'^(?:CHAP|Chap)\.?\s*([IVXLC]+)\.?\s*', r'Chapter \1: ', h)
    h = re.sub(r'^(?:SECTION|SECT|Sect)\.?\s*([IVXLC]+)\.?\s*', r'Section \1: ', h)
    h = re.sub(r'^(Chapter|Section) ([IVXLC]+): (?:INTRODUCTION)?$', r'\1 \2', h)
    if re.sub(r'[^A-Za-z]', '', h).isupper() or len(re.findall(r'\b[A-Z]{2,}\b', h)) >= 2:
        h = smart_title(h)
    return h.rstrip(': ')


HTML_HOSTS = {'antifederalist': 'constitution.org'}      # cached folders of data/raw/corner and the site they were read from


def html_blocks(bid, ref, sel):
    """Paragraphs of a plain HTML page from another public-domain site (fetched once and cached in data/raw/library/<bid>/,
    or read from a local cached copy). sel may give 'start' and 'end' regexes: the text kept begins at the first block
    matching start and stops before the first later block matching end."""
    if ref.startswith('http'):
        os.makedirs(f'{RAW}/{bid}', exist_ok=True)
        p = f"{RAW}/{bid}/{re.sub(r'[^A-Za-z0-9]+', '_', ref.split('//', 1)[1])[-150:]}"
        if not os.path.exists(p):
            raw = urllib.request.urlopen(urllib.request.Request(ref, headers=UA), timeout=60).read()
            open(p, 'wb').write(raw)
            time.sleep(2)
        ref = p
    raw = open(ref, 'rb').read()
    h = raw.decode('utf-8') if raw[:3] == b'\xef\xbb\xbf' or b'charset=utf-8' in raw[:3000].lower() else raw.decode('cp1252', errors='replace')
    h = re.sub(r'</?[A-Za-z][A-Za-z0-9]*', lambda m: m.group(0).lower(), h)
    if '<hr' in h and h.rindex('<hr') > 0.6 * len(h):
        h = h[:h.rindex('<hr')]      # the site's links after the last rule
    if '<div class="document-title"' in h:      # the Avalon Project: the document between its title and its source note
        h = h[h.index('<div class="document-title"'):]
        h = h[h.index('</div>') + 6:]
        for end in ('<table class="sourcetable"', '<div class="FooterContainer"'):
            if end in h:
                h = h[:h.index(end)]
        h = re.sub(r'<p\b[^>]*>\s*<a name="[^"]*">\(\d+\)</a>.*?(?=<p\b|<h\d|<div|$)', '', h, flags=re.S)      # editors' notes
        h = re.sub(r'<sup>\s*<a href="#[^"]*">.*?</a>\s*</sup>|<a href="#b?\d+"[^>]*>.*?</a>', '', h, flags=re.S)  # note markers
        h = re.sub(r'<(p|h\d|div)\b', r'</p><\1', h)       # paragraphs left open
    if h.count('</p>') * 2 < h.count('<p'):      # paragraphs left open
        h = re.sub(r'<(p|h\d|div|table|hr)\b', r'</p><\1', h)
    b = text_blocks(h)
    if sum(len(x[1].split()) for x in b) < 150:      # a page laid out in a table
        b = text_blocks(re.sub(r'</?(?:table|tbody|thead|tr|td|th)\b[^>]*>', '', h))
    if sel.get('start'):
        k = next((i for i, x in enumerate(b) if re.search(sel['start'], x[1])), 0)
        b = b[k:]
    if sel.get('end'):
        k = next((i for i, x in enumerate(b) if i and re.search(sel['end'], x[1])), len(b))
        b = b[:k]
    return b


def tidy_blocks(b):
    """Site leftovers out of a collection's document: the Avalon Project's notes (each ends in a "Back" link to its
    marker, and the markers are gone), constitution.org's links, Wikisource's "Contents" box; a title set one word to a
    line ("A" / "MEMORIAL" / "AND" ...) becomes one heading; Avalon's "[Quoted from ...]" source line is a paragraph."""
    out = []
    for k, t in b:
        if re.search(r'\bBack\.?$', t) or re.search(r'Liberty Library \| Home', t) or (k == 'h' and t.strip() == 'Contents'):
            continue
        if t.startswith('[Quoted from'):
            k = 'p'
        t = re.sub(r'\[\?\]\(\d+\)|\[\d{1,2}\]', '', t)      # note markers whose notes are gone
        t = re.sub(r'^[†‡]\s*', '', t).strip()
        if not t or re.fullmatch(r'(?:Before:|Between:|\s)+', t):
            continue
        if k == 'h' and out and out[-1][0] == 'h' and len(t) <= 15 and not re.search(r'\d', t + out[-1][1]) and len(out[-1][1].split()[-1]) <= 15 and len(out[-1][1]) <= 60:
            out[-1] = ['h', out[-1][1] + ' ' + t]
            continue
        out.append([k, t])
    while out and out[-1][0] == 'h':      # headings left with nothing under them
        out.pop()
    return out


def phrase_re(ph):
    # words may be broken across OCR lines ("Informa- tion") and quotation marks may be misread
    QUOTES = '"\'“”‘’'
    word = lambda w: r'(?:[-¬]\s*)?'.join('.' if c in QUOTES else re.escape(c) for c in w)
    return re.compile(r'\s+'.join(word(w) for w in ph.split()), re.I)


def text_end(txt, m, sel, name):
    """Where a passage that starts at match m ends: after the line holding sel['end'], or before the line holding
    sel['until']."""
    if sel.get('until'):
        z = phrase_re(sel['until']).search(txt, m.end())
        if not z:
            raise ValueError(f"{name}: until {sel['until']!r} not found")
        return txt.rfind('\n', 0, z.start())
    z = phrase_re(sel['end']).search(txt, m.end())
    if not z:
        raise ValueError(f"{name}: end {sel['end']!r} not found")
    j = txt.find('\n', z.end())
    return j if j > 0 else len(txt)


def txt_passage(url, sel):
    """A passage of a plain-text e-book (Project Gutenberg; fetched once, cached in data/raw/library/txt/): from the
    line holding sel['start'] to sel['end'] / before sel['until']; paragraphs are separated by blank lines, and short
    lines in capitals are headings."""
    os.makedirs(f'{RAW}/txt', exist_ok=True)
    path = f"{RAW}/txt/{url.rstrip('/').split('/')[-1]}"
    if not os.path.exists(path):
        open(path, 'wb').write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=900).read())
    txt = open(path, encoding='utf-8', errors='replace').read().replace('\r', '')
    m = phrase_re(sel['start']).search(txt)
    if not m:
        raise ValueError(f"{url}: start {sel['start']!r} not found")
    i = txt.rfind('\n', 0, m.start()) + 1
    out = []
    for para in re.split(r'\n\s*\n', txt[i:text_end(txt, m, sel, url)]):
        t = re.sub(r'\s+', ' ', para).strip()
        if not t:
            continue
        letters = [c for c in t if c.isalpha()]
        out.append(['h' if len(t) <= 100 and letters and sum(c.isupper() for c in letters) > 0.8 * len(letters) else 'p', t])
    return out


def ia_passage(ident, sel):
    """The passage of an Internet Archive item's OCR text (its _djvu.txt) from the line holding sel['start'] to the line
    holding sel['end'] (both kept; sel['after'] skips ahead to a first occurrence of another phrase), split into
    paragraphs by ocr_blocks (running heads, page numbers and footnotes dropped), then each paragraph corrected by the
    local model (ocr_fix). sel['opt'] passes options to ocr_blocks; sel['heads'] is a regex for lines kept as headings."""
    txt = ia_text(sel.get('text', ident)).replace('\r', '')      # sel['text']: a cleaned copy of the item's OCR (margin notes dropped by word position)
    pat = phrase_re
    a = 0
    if sel.get('after'):
        a = pat(sel['after']).search(txt).end()
    m = pat(sel['start']).search(txt, a)
    if not m:
        raise ValueError(f"{ident}: start {sel['start']!r} not found")
    i = txt.rfind('\n', 0, m.start()) + 1
    j = text_end(txt, m, sel, ident)
    opt = dict(sel.get('opt', {}))
    if sel.get('heads'):
        opt['sub_re'] = sel['heads']
    opt.setdefault('head_freq', 3)
    blocks = ocr_blocks(txt[i:j if j > 0 else len(txt)], opt)
    src = [t for k, t in blocks if k == 'p']
    def fixes(t):
        for bad, good in sel.get('fix', []):      # misreadings the model left (applied before and after the mark clean-up)
            t = t.replace(bad, good)
        return t
    first = [ocr_marks(ocr_guard(o, f)) for o, f in zip(src, ocr_fix_all(src))]
    fixed = iter([ocr_marks(ocr_guard(o, f)) for o, f in zip(first, ocr_fix_all(first))])      # a second pass for what is still suspect
    out = [[k, next(fixed) if k == 'p' else t] for k, t in blocks]
    for pat, rep in sel.get('sub', []):      # regex repairs: a footnote run into the text
        out = [[k, re.sub(pat, rep, t)] for k, t in out if re.sub(pat, rep, t).strip()]
    out = ocr_tidy(out, sel)
    for bad, good in sel.get('fix', []):      # misreadings the model left
        out = [[k, t.replace(bad, good)] for k, t in out]
    for pat, rep in sel.get('resub', []):      # a damaged passage restored, matched by the clean words around it
        out = [[k, re.sub(pat, lambda m: rep, t)] for k, t in out]
    return out


PERIOD_SPELLING = re.compile(r"(?i)^(?:shew\w*|controul\w*|acknoleg\w*|it's|altho\.?|tho'?|thro'?|chear\w*|compleat\w*|connexion\w*|"
                             r"oeconom\w*|honour\w*|favour\w*|labour\w*|publick\w*|musick|stile\w*|meer\w*|cloathe?\w*|"
                             r"Octob|Novr|Decr|Septr|Pennsylv\w*|Virga|Philada|[A-Za-z]+[*'’])$")


def ocr_guard(ocr, fixed):
    """The model's corrections of a paragraph, kept only where it repaired a misreading: a change to a word that was already
    a real word (in the clean books' vocabulary), a period spelling (shew, controul, it's), an abbreviation, an ampersand
    or a number is undone, so the text stays as printed. Joining a word split in two is kept."""
    import difflib
    if ocr == fixed:
        return fixed
    ocr_suspect('')      # builds the vocabulary
    a, b = ocr.split(' '), fixed.split(' ')
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal':
            out += a[i1:i2]
            continue
        old, new = a[i1:i2], b[j1:j2]
        keep = bool(old) and bool(new)
        if keep:
            joined = ''.join(old).replace('-', '').replace('¬', '')
            if len(old) > 1 and re.sub(r'\W', '', joined) == re.sub(r'\W', '', ''.join(new)):
                pass                                                    # a word split at a line end, joined
            else:
                for w in old:
                    core = re.sub(r'^[\W_]+|[\W_]+$', '', w)
                    if ('&' in w and not any('&' in x for x in new)) or PERIOD_SPELLING.match(core or w) \
                            or re.search(r'\d', w) and len(re.findall(r'\d', ' '.join(new))) < len(re.findall(r'\d', ' '.join(old))):
                        keep = False
                        break
                    if core.isalpha() and (core.lower() in _VOCAB or len(core) <= 2) and core[1:] == core[1:].lower():
                        keep = False                                    # already a real word: not a misreading
                        break
        out += new if keep else old
    return ' '.join(out)


def ocr_marks(t):
    """Marks the scanner picked up and the model left: margin strokes standing alone (/ [ { |), stray bullets, a caret for a
    comma at a word's end, and words with a mark or a capital inside them that are one clear step from a known word."""
    import difflib
    t = re.sub(r'(?<=\s)(?:[/\[\]{}|\\■•]+|\^[\^\'"]*)(?=\s)\s*', '', ' ' + t + ' ').strip()
    t = re.sub(r'(?<=[.,;:!?"”])\^+|■', '', t)                              # a footnote mark read as a caret; a stray block
    t = re.sub(r'\s[‘“*][‘“«é*]?\s(?=[a-z])', ' ', t)                       # running quotation marks at the head of each line
    t = re.sub(r'(?<=[a-z])\^(?=[\s"\'”’)]|$)', ',', t)
    t = re.sub(r'(?<=\s)[*■•^/]+(?=[A-Za-z])', '', t)
    ocr_suspect('')
    common = getattr(ocr_marks, 'common', None)
    if common is None:
        v = long_s_vocab()
        common = ocr_marks.common = {}
        for w, n in v.items():
            if n >= 20 and len(w) > 2 and w in _VOCAB:
                common.setdefault(len(w), []).append(w)
    def fix(m):
        w = m.group(0)
        core = re.sub(r'[^A-Za-z]', '', w)
        if len(core) < 4 or re.match(r"(?:Mc|Mac|De|La|Le|Van|O')[A-Z]", core) or not (re.search(r'[A-Za-z][^A-Za-z\s]+[A-Za-z]', w) or (core[1:] != core[1:].lower() and not core.isupper())):
            return w
        low = core.lower()
        if low in _VOCAB and w.isalpha():
            return w
        cands = [c for L in (len(low) - 1, len(low), len(low) + 1) for c in common.get(L, [])]
        best = difflib.get_close_matches(low, cands, n=2, cutoff=0.8)
        if not best or (len(best) > 1 and difflib.SequenceMatcher(None, low, best[1]).ratio() > difflib.SequenceMatcher(None, low, best[0]).ratio() - 0.05):
            return w                                                    # none, or no clear winner
        r = best[0]
        return r.capitalize() if core[0].isupper() else r
    t = re.sub(r"[A-Za-z][A-Za-z0-9^*■•|}{\[\])>/\\]*[A-Za-z]", fix, t)
    t = re.sub(r"(?<![\w'’])[A-Za-z][A-Za-z0-9|\\/^(){}\[\]-]*[A-Za-z0-9](?![\w'’])", ocr_confuse, t)
    t = re.sub(r"[A-Za-z]{9,}", ocr_split, t)
    t = re.sub(r'\b([a-z]{2,})- ([a-z]{2,})\b', lambda m: m.group(1) + m.group(2) if (m.group(1) + m.group(2)) in _VOCAB else m.group(0), t)
    ws, out, i = t.split(' '), [], 0
    while i < len(ws):      # a word split at a line end whose hyphen was lost: ques tion, improb able
        a, b = ws[i], ws[i + 1] if i + 1 < len(ws) else ''
        ca, cb = re.sub(r'^\W+', '', a), re.sub(r'\W+$', '', b)
        if ca.isalpha() and cb.isalpha() and cb.islower() and len(ca) > 1 and len(cb) > 1 \
                and (ca + cb).lower() in _VOCAB and (ca.lower() not in _VOCAB or cb not in _VOCAB):
            out.append(a + b)
            i += 2
            continue
        out.append(a)
        i += 1
    return ' '.join(out)




# what the scanner reads for what was printed (OCR -> print), tried one or two at a time on a word no clean book uses
OCR_CONFUSIONS = [('li', 'h'), ('ii', 'u'), ('ii', 'n'), ('rn', 'm'), ('in', 'm'), ('iu', 'm'), ('c', 'e'), ('e', 'c'), ('f', 't'), ('t', 'f'),
                  ('l', 'i'), ('i', 'l'), ('1', 'l'), ('1', 'i'), ('I', 'l'), ('0', 'o'), ('6', 'o'), ('(5', 'e'), ('5', 's'), ('vv', 'w'),
                  ('v/', 'w'), ('\\v', 'w'), ('cl', 'd'), ('d', 'cl'), ('h', 'b'), ('b', 'h'), ('u', 'n'), ('n', 'u'), ('lf', 'ff'),
                  ('fi', 'q'), ('IJ', 'U'), ('AV', 'W'), ('tl', 'd'), ('ri', 'n'), ('o', 'e'), ('a', 'o'), ('j', 'g'), ('y', 'g'), ('|', 'l'),
                  ('/', 'l'), ('^', ''), ('-', ''), ('}', 'y'), (')', 'j'), ('i)', 'p'), (']', 'j'), ('8', 's'), ('3', 's')]


def ocr_confuse(m):
    """A misread word repaired by the scanner's usual confusions (tlie -> the, riglit -> right, IJnitcd -> United): the
    word must be unknown to the clean books, and exactly one repair must give a common word (the commonest wins only
    when it is far commoner than the next)."""
    w = m.group(0)
    if len(w) < 4 or w.isupper() or (w.isalpha() and w.lower() in _VOCAB) or PERIOD_SPELLING.match(w):
        return w
    if not (re.search(r'[0-9|\/^(){}\[\]]|li|ii|rn|vv|lf|IJ|AV', w) or (w[1:] != w[1:].lower() and not w.isupper())):
        return w      # no mark of the scanner on it: it may be a rare or foreign word (dross, ley)
    freq = long_s_vocab()
    name = w[0].isupper() and w[1:].islower()
    seen, frontier = {w}, [w]
    for _ in range(2):
        nxt = []
        for x in frontier:
            for a, b in OCR_CONFUSIONS:
                i = x.find(a)
                while i >= 0:
                    y = x[:i] + b + x[i + len(a):]
                    if y not in seen:
                        seen.add(y)
                        nxt.append(y)
                    i = x.find(a, i + 1)
        frontier = nxt
    cands = sorted(((freq.get(y.lower(), 0), y) for y in seen if y != w and y.isalpha() and y.lower() in _VOCAB), reverse=True)
    need = 200 if name else 50       # a capitalized unknown is more often a name: only a common word replaces it
    if not cands or cands[0][0] < need or (len(cands) > 1 and cands[1][0] * 5 > cands[0][0]):
        return w
    y = cands[0][1].lower()
    return y.upper() if w.isupper() else y.capitalize() if w[0].isupper() or w[0] in 'IJ' and len(w) > 1 and w[1].isupper() else y


def ocr_split(m):
    """Words the scanner ran together (andnottheStates, respectivecovenantsand) split into common words, when the run is not
    a word itself and divides into at most five common words of two letters or more (a and I alone)."""
    w = m.group(0)
    if w.lower() in _VOCAB or (w[0].isupper() and w[1:].islower()):
        return w      # a word, or a capitalized one (more often a name: Woodbridge)
    common = getattr(ocr_split, 'common', None)
    if common is None:
        v = long_s_vocab()
        common = ocr_split.common = {x for x, n in v.items() if n >= 50 and x in _VOCAB and (len(x) > 1 or x in ('a', 'i'))}
    import math
    freq = long_s_vocab()
    low = w.lower()
    best = [None] * (len(low) + 1)
    best[0] = []
    for i in range(1, len(low) + 1):
        for j in range(max(0, i - 16), i):
            if best[j] is not None and low[j:i] in common:
                cand = best[j] + [(j, i)]
                score = lambda c: (len(c), -sum(math.log(freq.get(low[x:y], 1)) for x, y in c))
                if best[i] is None or score(cand) < score(best[i]):
                    best[i] = cand
    if best[-1] is None or len(best[-1]) > 5 or len(best[-1]) < 2:
        return w
    return ' '.join(w[j:i] for j, i in best[-1])


def ocr_tidy(out, sel):
    """Page breaks undone: a running head left as a heading (VOL. V.— 18., JAY TO PRESIDENT WASHINGTON.) that interrupts a
    sentence is dropped, and a paragraph that stops mid-sentence at the foot of a page is joined to the next one."""
    heads = re.compile(sel['heads']) if sel.get('heads') else None
    end = re.compile(r'[.?!:;"”’\')\]—]$')
    res = []
    for k, t in out:
        if k == 'h' and not (heads and heads.match(t)):
            if re.search(r'\bVOL\b', t) or (res and res[-1][0] == 'p' and not end.search(res[-1][1])):
                continue
        if k == 'p' and res and res[-1][0] == 'p' and re.search(r'(?:[a-z,&]|[a-z]-)$', res[-1][1]) and len(res[-1][1]) > 40:
            prev = res[-1][1]
            res[-1] = ['p', prev[:-1] + t if prev.endswith('-') and t[:1].islower() else prev + ' ' + t]
            continue
        if sel.get('drop_re') and re.search(sel['drop_re'], t):
            continue
        res.append([k, t])
    return res


OCR_FIX = f'{RAW}/ocr_fixed.json'      # cache: sha1 of the OCR paragraph -> corrected text (or the OCR text when rejected)
OCR_SYSTEM = ('You find OCR errors in a paragraph of a public-domain historical text (18th-19th century English) scanned '
              'from a printed book. List only words the scanner clearly misread (wrong letters, a word split in two or two '
              'words run together, stray marks inside a word) with the correct printed word. Do not touch period spelling, '
              'capitals, punctuation, names or wording that could be what was printed; never modernize or rephrase. '
              'Return JSON {"fixes": [{"ocr": "<exact text as it appears>", "fixed": "<correct text>"}]}; an empty list if '
              'there is nothing to fix.')


def ocr_pieces(t):
    """A paragraph in pieces of at most about 2,500 characters, cut at sentence breaks."""
    if len(t) <= 2800:
        return [t]
    pieces, cur = [], ''
    for sen in re.split(r'(?<=[.;?!])\s+', t):
        if cur and len(cur) + len(sen) > 2500:
            pieces.append(cur); cur = sen
        else:
            cur = (cur + ' ' + sen).strip()
    return pieces + ([cur] if cur else [])


def ocr_fix_all(texts):
    """OCR paragraphs corrected by the local model (Ollama qwen3:8b, num_ctx 8192). Only paragraphs with a word that no
    clean library text uses are sent, several at a time (up to about 2,500 characters). The model lists misread words
    with their corrections; the script applies each only where it occurs and only if it is a small change (difflib ratio
    >= 0.6, at most 30 characters), and a corrected paragraph must still match its OCR closely (character ratio >= 0.9,
    length within 6%), or the OCR stays. Results are cached by the OCR text (data/raw/library/ocr_fixed.json)."""
    import difflib, hashlib
    global _ocr_cache
    if '_ocr_cache' not in globals():
        _ocr_cache = json.load(open(OCR_FIX, encoding='utf-8')) if os.path.exists(OCR_FIX) else {}
    key = lambda x: hashlib.sha1(x.encode('utf-8')).hexdigest()
    split = [ocr_pieces(t) for t in texts]
    todo = [x for ps in split for x in ps if len(x) >= 40 and key(x) not in _ocr_cache and ocr_suspect(x)]
    batches, cur = [], []
    for x in todo:
        if cur and sum(len(y) for y in cur) + len(x) > 2500:
            batches.append(cur); cur = []
        cur.append(x)
    if cur:
        batches.append(cur)
    for bi, batch in enumerate(batches):
        OCR_STATS['n'] += len(batch)
        if os.environ.get('OCR_DRY'):
            continue
        body = json.dumps({'model': 'qwen3:8b', 'stream': False, 'think': False,
                           'format': {'type': 'object', 'properties': {'fixes': {'type': 'array', 'items': {
                               'type': 'object', 'properties': {'ocr': {'type': 'string'}, 'fixed': {'type': 'string'}},
                               'required': ['ocr', 'fixed']}}}, 'required': ['fixes']},
                           'options': {'num_ctx': 8192, 'temperature': 0, 'num_predict': 2500},
                           'messages': [{'role': 'system', 'content': OCR_SYSTEM}, {'role': 'user', 'content': '\n\n'.join(batch)}]}).encode()
        try:
            req = urllib.request.Request(os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434') + '/api/chat', body, {'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=3600) as r:
                fixes = json.loads(json.load(r)['message']['content']).get('fixes') or []
        except Exception as e:
            if len(batch) > 1:      # a runaway answer: try the paragraphs one at a time
                print(f'  ocr batch {bi + 1} failed ({e}); one paragraph at a time', flush=True)
                OCR_STATS['n'] -= len(batch)
                for x in batch:
                    ocr_fix_all([x])
                continue
            OCR_STATS['failed'] += 1
            print(f'  ocr paragraph failed: {e}; the OCR stays', flush=True)
            fixes = []
        fixes = [((f.get('ocr') or '').strip(), (f.get('fixed') or '').strip()) for f in fixes]
        fixes = [(o, n) for o, n in fixes if o and n and o != n and len(o) <= 30 and len(n) <= 30
                 and difflib.SequenceMatcher(None, o, n).ratio() >= 0.6]
        for x in batch:
            out = x
            for o, n in fixes:
                if o in out:
                    out = re.sub(r'(?<![A-Za-z])' + re.escape(o) + r'(?![A-Za-z])', lambda m: n, out)
            if out != x and not (difflib.SequenceMatcher(None, x, out, autojunk=False).ratio() >= 0.9
                                 and abs(len(out) - len(x)) <= 0.06 * len(x)):
                OCR_STATS['rejected'] += 1
                out = x
            OCR_STATS['fixed'] += out != x
            _ocr_cache[key(x)] = out
        tmp = OCR_FIX + '.tmp'
        json.dump(_ocr_cache, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
        os.replace(tmp, OCR_FIX)
        print(f'  ocr batch {bi + 1}/{len(batches)}: {len(fixes)} fixes', flush=True)
    return [' '.join(_ocr_cache.get(key(x), x) for x in ps) for ps in split]


OCR_STATS = {'n': 0, 'fixed': 0, 'rejected': 0, 'failed': 0}
_VOCAB = None


def ocr_suspect(t):
    """True when a paragraph has a word that no clean (transcribed, not OCR) library text uses: a likely misreading.
    The vocabulary is built once from the Wikisource, Gutenberg and Text Creation Partnership books."""
    global _VOCAB
    if _VOCAB is None:
        _VOCAB = set()
        idx = json.loads((lambda x: x[x.index('=') + 1:].rstrip().rstrip(';'))(open('docs/data/lib-index.js', encoding='utf-8').read()))
        ocr_books = {c[0] for c in COLLECTIONS if any(it[1] == 'ia' for it in c[5])}      # books with OCR parts are not clean
        for b in idx:
            if b['id'] in ocr_books or b.get('srcName') not in ('Wikisource', 'Project Gutenberg', 'Text Creation Partnership', 'avalon.law.yale.edu'):
                continue
            for n in range(1, (b.get('chapters') or 0) + 1):
                f = f'{OUT}/{b["id"]}-{n}.js'
                if os.path.exists(f):
                    _VOCAB.update(w.lower() for w in re.findall(r"[A-Za-z]+", open(f, encoding='utf-8').read()))
    for w in re.findall(r"[A-Za-z]+(?:[^\sA-Za-z,.;:!?'’()\[\]\"“”-]+[A-Za-z]*)?", t):
        if not w.isalpha():
            return True      # a mark inside a word: Co?igrcss
        if len(w) > 2 and w.lower() not in _VOCAB and not (w[0].isupper() and (w[1:].islower() or w.isupper())):
            return True      # an unknown lower-case word (a capitalized one is more often a name than a misreading)
        if len(w) > 2 and w[1:] != w[1:].lower() and not w.isupper():
            return True      # capitals inside a word: opiAion, whicJi
    return False


PROOF = 'data/library_proofread'


def proof_blocks(ref):
    """A proofread passage: paragraphs separated by blank lines, '## ' marks a heading. How each text was made (the
    scans compared, the corrections and the checks) is in PLANS/duet-reconstruction-text.md."""
    t = open(f'{PROOF}/{ref}.txt', encoding='utf-8').read()
    return [['h', x[3:].strip()] if x.startswith('## ') else ['p', ' '.join(x.split())] for x in re.split(r'\n\s*\n', t) if x.strip()]


def build_collection(bid, title, author, year, corner, items):
    parts, srcs = [], []
    for fmt, src, ref, sel in items:
        if src == 'tcp':
            for head, d in tcp_divs(ref, sel):
                m = re.search(r'\b(?:NUMBER|LETTER|No\.)\s*([IVXL]+)\b', head, re.I)
                b = tcp_blocks(d)
                if sel.get('start'):      # a passage of the division: from the block matching start to the one matching end
                    i = next((i for i, x in enumerate(b) if re.search(sel['start'], x[1])), None)
                    if i is None:
                        continue
                    j = next((j for j in range(i, len(b)) if sel.get('end') and re.search(sel['end'], b[j][1])), len(b) - 1)
                    b = b[i:j + 1]
                if b and re.fullmatch(r'THE END\.?', b[-1][1].strip()):
                    b = b[:-1]
                parts.append((fmt.format(num=m.group(1).upper() if m else '', head=tidy_head(head)), b))
            srcs.append(f"{ {'A': 'EEBO-TCP', 'B': 'EEBO-TCP', 'K': 'ECCO-TCP'}.get(ref[0], 'Evans-TCP')} {ref}")
        elif src == 'txt':       # a passage of a plain-text e-book
            b = txt_passage(ref, sel)
            if b:
                parts.append((fmt, b))
                srcs.append(f"gutenberg.org ({ref.split('/')[-1]})")
        elif src == 'proof':     # a passage proofread by hand from scans' OCR (data/library_proofread/<ref>.txt)
            b = proof_blocks(ref)
            parts.append((fmt, ([['h', sel['loc']]] if sel.get('loc') else []) + b))      # a debate's citation heads it
            srcs.append(f"archive.org ({sel['scan']}, proofread)")
        elif src == 'ia':        # a passage of an Internet Archive scan's OCR text, corrected by the local model
            b = ia_passage(ref, sel)
            if b:
                parts.append((fmt, b))
                srcs.append(f"archive.org ({ref})")
        elif src == 'html':      # a page from another public-domain site (or its cached copy): ref is a URL or a local path
            b = html_blocks(bid, ref, sel or {})
            if sum(len(x[1].split()) for x in b) >= 150:
                parts.append((fmt, b))
                srcs.append(f"{urllib.parse.urlparse(ref).netloc.replace('www.', '') if ref.startswith('http') else HTML_HOSTS.get(ref.split('/')[-2], 'local copy')} ({ref.split('/')[-1]})")
        else:
            h = page_html(bid, ref)
            h = drop_elements(re.sub(r'<(/?)dd\b', r'<\1p', h), 'div', 'toc|mw-toc')      # indented text; the page's own contents box
            b = text_blocks(h)
            if sum(len(x[1].split()) for x in b) < 150:      # some documents are laid out in a table
                b = text_blocks(re.sub(r'<(/?)li\b', r'<\1p', re.sub(r'</?(?:table|tbody|thead|tr|td|th)\b[^>]*>', '', h)))
            # Wikisource's own notes and references at the end of a document
            k = next((i for i, x in enumerate(b) if x[0] == 'h' and re.fullmatch(r'(?:Notes|References|See also|External links|Sources)', x[1].strip()) and i > len(b) * 0.5), None)
            if k is not None:
                b = b[:k]
            if sel and sel.get('start'):
                b = b[next((i for i, x in enumerate(b) if re.search(sel['start'], x[1])), 0):]
            for bad, good in (sel or {}).get('fix', []):      # page-break catchwords run into the text
                b = [[k, t.replace(bad, good)] for k, t in b]
            if sel and sel.get('end'):
                b = b[:next((i for i, x in enumerate(b) if i and re.search(sel['end'], x[1])), len(b))]
            if sum(len(x[1].split()) for x in b) >= 150:
                parts.append((fmt, b))
                srcs.append(f'Wikisource ({ref})')
    parts = [(n, tidy_blocks(b)) for n, b in parts]
    parts = [(n, b) for n, b in parts if sum(len(x[1].split()) for x in b) >= 60]
    parts = split_long(parts, bid in EVEN)
    names = ' and '.join(dict.fromkeys([s.split(' ')[0] + ' (CC0)' if '-TCP' in s else 'Wikisource (CC BY-SA 4.0)' if s.startswith('Wikisource') else s.split(' ')[0] for s in srcs]))
    host = next((s.split(' ')[0] for s in srcs if '-TCP' not in s and not s.startswith('Wikisource')), '')
    meta = {'id': bid, 'title': title, 'author': author, 'year': year, 'corner': corner,
            'src': 'https://textcreationpartnership.org/tcp-texts/' + ('evans-tcp-evans-early-american-imprints/' if 'Evans' in names else 'eebo-tcp-early-english-books-online/') if 'TCP' in names else 'https://en.wikisource.org/' if 'Wikisource' in names else f'https://{host}/',
            'srcName': 'Text Creation Partnership' if 'TCP' in names else 'Wikisource' if 'Wikisource' in names else host,
            'license': f'Public-domain texts; transcriptions from {names}: ' + '; '.join(dict.fromkeys(srcs)) + '. Letters the transcribers could not read are shown as ◊'}
    entry = write_book(meta, parts)
    if OCR_STATS['n'] or OCR_STATS['failed']:
        print(f"  OCR paragraphs sent to the local model: {OCR_STATS['n']}, corrected {OCR_STATS['fixed']}, "
              f"kept as OCR (drifted) {OCR_STATS['rejected']}, failed {OCR_STATS['failed']}", flush=True)
        for k in OCR_STATS:
            OCR_STATS[k] = 0
    return entry



# ---------------------------------------------------------------------------------------------- plain-text Gutenberg
TXT_MIRRORS = ['https://gutenberg.pglaf.org/{p}/{n}/{n}-0.txt', 'https://gutenberg.pglaf.org/{p}/{n}/{n}.txt',
               'https://gutenberg.pglaf.org/{p}/{n}/{n}-8.txt', 'http://mirrors.xmission.com/gutenberg/{p}/{n}/{n}.txt']


def gutenberg_txt_html(n):
    """An eBook that Project Gutenberg has only as plain text: fetched once and turned into simple HTML (a paragraph per
    blank-line-separated block; a short line in capitals on its own is a heading), so gutenberg_html can read it."""
    s = str(n)
    p = '/'.join(s[:-1]) if len(s) > 1 else '0'
    for m in TXT_MIRRORS:
        try:
            data = urllib.request.urlopen(urllib.request.Request(m.format(n=n, p=p), headers=UA), timeout=120).read()
        except Exception as e:
            print(f'  {n}: {m}: {e}', flush=True)
            time.sleep(2)
            continue
        if b'START OF TH' not in data:
            continue
        txt = data.decode('utf-8') if m.endswith('-0.txt') else data.decode('latin-1')
        txt = txt.replace('\r\n', '\n')
        out = ['<html><head><meta charset="utf-8"></head><body>']
        for blk in re.split(r'\n\s*\n', txt):
            lines = [x.strip() for x in blk.strip().split('\n') if x.strip()]
            if not lines:
                continue
            t = html.escape(' '.join(lines))
            letters = [c for c in t if c.isalpha()]
            if len(lines) <= 2 and len(t) <= 90 and letters and sum(c.isupper() for c in letters) > 0.85 * len(letters) and not t.startswith('***'):
                out.append(f'<h2>{t}</h2>')
            else:
                out.append(f'<p>{t}</p>')
        out.append('</body></html>')
        return '\n'.join(out).encode('utf-8')
    return None


# ---------------------------------------------------------------------------------------------- the Avalon Project
LONG_S_VOCAB = None


def long_s_vocab():
    """Word counts from the library's modern-spelled texts, used to undo the long s printed as f ("poffeffion")."""
    global LONG_S_VOCAB
    if LONG_S_VOCAB is None:
        from collections import Counter
        c = Counter()
        for bid in ('story', 'tocqueville', 'madison', 'ford-essays', 'ford-pamphlets', 'curtis-history', 'hallam-constitutional',
                    'mckechnie-magna-carta', 'marshall-washington', 'webster-speeches', 'lincoln-douglas', 'cato', 'spirit-of-laws'):
            for f in os.listdir(OUT):
                if re.fullmatch(re.escape(bid) + r'-\d+\.js', f):
                    c.update(re.findall(r'[a-z]+', open(os.path.join(OUT, f), encoding='utf-8').read().lower()))
        LONG_S_VOCAB = c
    return LONG_S_VOCAB


def fix_long_s(text):
    v = long_s_vocab()

    def fix(m):
        w = m.group(0)
        low = w.lower()
        pos = [i for i, ch in enumerate(w[:-1]) if ch == 'f']      # a long s never ends a word, and is never a capital
        if not pos or len(pos) > 6:
            return w
        best, best_n = w, v.get(low, 0)
        for mask in range(1, 1 << len(pos)):
            cand = list(w)
            for k, i in enumerate(pos):
                if mask >> k & 1:
                    cand[i] = 's'
            cand = ''.join(cand)
            n = v.get(cand.lower(), 0)
            if n > best_n * 2 or (best_n == 0 and n > 0):
                best, best_n = cand, n
        if best == w and best_n == 0:      # a word not in the library at all: f before a consonant no English f precedes is a long s
            best = re.sub(r'^ft|f(?=[pcbkmnwhqd])', lambda x: 'st' if x.group(0) == 'ft' else 's', w)
        return best
    return re.sub(r"[A-Za-z]+", fix, text)


def avalon_blocks(url, key):
    os.makedirs(f'{RAW}/avalon', exist_ok=True)
    path = f'{RAW}/avalon/{key}.html'
    if not os.path.exists(path):
        open(path, 'wb').write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read())
        time.sleep(2)
    h = open(path, encoding='utf-8', errors='replace').read()
    a = h.find('</div>', h.find('class="document-title"'))
    z = h.rfind('class="page-menu"')      # the contents link printed again below the text
    h = h[a + 6: h.rfind('<div', 0, z) if z > 0 else len(h)]
    h = re.sub(r'<table class="page-menu".*?</table>', '', h, flags=re.S)
    h = re.sub(r'\.?\{FS\}.*?\.?\{FE\}', '', h, flags=re.S)      # footnotes
    h = re.sub(r'\.?\{\.?\{?F[SE]\}\}?', '', h)      # a footnote marker left unpaired in the transcription
    h = re.sub(r'<table.*?</table>', '', h, flags=re.S)          # the printer's signature and catchword line
    h = re.sub(r'<sup>.*?</sup>', '', h, flags=re.S)
    h = re.sub(r'</?font[^>]*>', '', h)
    # a page marker and the running head that follows it ("PRIVATE WRONGS. / BOOK III. / Ch. 1")
    h = re.sub(r'\.P \d+\s*<br>(?:\s*(?:[A-Z][A-Z ,.;\'&-]{0,40}|BOOK [IVX]+\.?|Ch\. ?\d+\.?)\s*<br>){0,3}', '\n', h)
    h = re.sub(r'\.P \d+', '', h)
    out = []
    for para in re.split(r'<br>\s*<br>', h):
        lines = [clean(x) for x in re.split(r'<br>|\n', para)]
        lines = [x for x in lines if x]
        if not lines:
            continue
        caps = all(re.sub(r'[^A-Za-z]', '', x).isupper() and len(x) <= 90 for x in lines)
        if caps:
            out.extend(['h', fix_long_s(x)] for x in lines)
        else:
            out.append(['p', fix_long_s(' '.join(lines))])
    return out


# ---------------------------------------------------------------------------------------------- Internet Archive OCR
def ia_text(ident):
    os.makedirs(f'{RAW}/ia', exist_ok=True)
    path = f'{RAW}/ia/{ident}.txt'
    if not os.path.exists(path):
        data = urllib.request.urlopen(urllib.request.Request(f'https://archive.org/download/{ident}/{ident}_djvu.txt', headers=UA), timeout=600).read()
        open(path, 'wb').write(data)
        time.sleep(2)
    return open(path, encoding='utf-8', errors='replace').read()


def ocr_blocks(txt, opt):
    """OCR text (one line per printed line, blank lines between paragraphs) -> [[kind, text]]: running heads and page
    numbers dropped (short lines that recur through the volume), words broken at line ends joined, footnotes dropped."""
    from collections import Counter
    head = re.compile(opt['head_re']) if opt.get('head_re') else None
    sub = re.compile(opt['sub_re']) if opt.get('sub_re') else None
    note = re.compile(opt.get('note_re', r'^(?:\d{1,3}|[*†‡§])\s+[A-Z"“‘(\[]'))
    furn = re.compile(opt['furniture_re']) if opt.get('furniture_re') else None
    groups = [(re.compile(g), label) for g, label in opt.get('groups', [])]
    group_of = lambda x: next((label for g, label in groups if g.match(x)), None)
    inline = opt.get('head_inline')
    lines = [re.sub(r'[ \t]+', ' ', x).strip() for x in txt.replace('\r', '').split('\n')]
    norm = lambda x: re.sub(r'[\W\d_]+', ' ', x.lower()).strip()
    freq = Counter(norm(x) for x in lines if 0 < len(x) <= 70)
    keep = []
    for x in lines:
        if x and not (head and head.match(x)) and not (sub and sub.match(x)) and not group_of(x):
            n = norm(x)
            if (len(x) <= 70 and freq[n] >= opt.get('head_freq', 4) and n.count(' ') <= 6) or not n \
                    or re.fullmatch(r'[ivxlc]{1,6}\.?', n) or (furn and furn.search(x)):
                x = ''      # a running head, page number or stray mark
                keep.append(None)
                continue
        keep.append(x)
    # paragraphs: consecutive lines; a dropped line (page furniture) does not end a paragraph
    paras, cur = [], []
    for x in keep:
        if x is None:
            continue
        if x == '':
            if cur:
                paras.append(cur)
                cur = []
            continue
        if (head and head.match(x) and not inline) or (sub and sub.match(x)) or group_of(x):
            if cur:
                paras.append(cur)
            paras.append([x])
            cur = []
            continue
        cur.append(x)
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        t = p[0]
        for x in p[1:]:
            if re.search(r'[-¬]$', t) and re.match(r'[a-z]', x):
                t = t + x if re.search(r'(?:\bto|\bco|\bself|\bwell|\bill|\bnon|\bfellow)-$', t) and re.match(r'(?:day|morrow|night|ordinate|operat|equal|government|defence|preservation|being|informed|citizen|men)', x) else t[:-1] + x
            else:
                t += ' ' + x
        t = t.replace('¬', '')
        t = re.sub(r'(?<!\d[,.])(?<=[a-z,.;:)”"’\]])\d{1,3}(?=[\s,.;:]|$)', '', t)      # a note number set against a word
        t = re.sub(r'(?<=[.;:)”"’\]*])\s\d{1,2}(?=\s[A-Z(“"]|$)', '', t)       # ... or set after the sentence
        t = re.sub(r'\s+([,.;:])', r'\1', t).strip()
        if not t:
            continue
        if group_of(t):
            out.append(['group', group_of(t)])
            continue
        if head and head.match(t):
            out.append(['split', t])
            if inline:      # the date opens a paragraph of the text: it names the part and the paragraph stays
                out.append(['p', t])
            continue
        if sub and sub.match(t):
            out.append(['h', t])
            continue
        if note.match(t) and not re.match(r'^\d{1,3}\.', t):
            continue                                                            # a footnote
        if opt.get('drop_re') and re.search(opt['drop_re'], t):
            continue
        letters = [c for c in t if c.isalpha()]
        if len(t) <= 80 and letters and sum(c.isupper() for c in letters) > 0.85 * len(letters):
            out.append(['h', t])
        elif len(letters) < 0.5 * len(t) and len(t) < 200 and not re.search(r'\[\s*\*\s*\d+\s*\]', t):
            continue                                                            # a vote table or OCR debris
        else:
            out.append(['p', t])
    return out


def fix_ocr_words(title):
    """Misread words in a part title ("Op the Eight of Indivrdijals") replaced by the closest common word in the library."""
    import difflib
    v = long_s_vocab()
    common = getattr(fix_ocr_words, 'common', None)
    if common is None:
        common = fix_ocr_words.common = {}
        for w, n in v.items():
            if n >= 20 and len(w) > 1:
                common.setdefault(len(w), []).append(w)
    def fix(m):
        w = m.group(0)
        low = w.lower()
        if v.get(low, 0) >= 5 or len(w) < 2 or re.fullmatch(r'[IVXLC]+', w):
            return w
        cands = [c for L in (len(low) - 1, len(low), len(low) + 1) for c in common.get(L, [])]
        best = difflib.get_close_matches(low, cands, n=1, cutoff=0.7)
        if not best:
            return w
        b = best[0]
        return b.capitalize() if w[0].isupper() else b
    title = title.replace('£', 'e').replace('«', '').replace('"', '')
    return re.sub(r"[A-Za-z]+", fix, title)


def _roman(n):
    out = ''
    for v, r in ((1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        out += r * (n // v)
        n %= v
    return out


def build_archive(bid, title, author, year, idents, corner, opt):
    """opt: head_re (a line that opens a part), sub_re (lines kept as headings inside a part), start_re / stop_re (the
    text begins at the first part whose title matches / ends before it, per volume), note_re (footnote paragraphs),
    furniture_re (more lines to drop), drop_re, head_freq, vol_labels, title_sub, rename, smart, sub_title, vol_opt,
    groups ([(regex, label)]: a line naming a section, such as a state's convention; it opens a part and prefixes the part
    titles that follow), head_inline (head_re matches the start of a paragraph, which stays in the text), merge_below,
    min_words, star_splits ([(part title, page)]: parts open where the original edition's page, marked [*n] in the text,
    begins: the lecture headings of Kent's Commentaries that the scanner missed), strip_re (patterns removed from the text
    after splitting), seq (parts numbered in order, "Chapter" -> Chapter I, II, ..., restarting at each group, instead of
    the misread numerals)."""
    parts, group, seq_n = [], '', 0
    for v, ident in enumerate(idents, 1):
        vo = dict(opt, **opt.get('vol_opt', {}).get(v, {}))
        txt = ia_text(ident)
        if vo.get('cut_re'):      # the work ends where another begins in the same volume
            m = re.search(vo['cut_re'], txt, re.M)
            txt = txt[:m.start()] if m else txt
        for bad, good in vo.get('ocr_fix', []):      # misreadings corrected by hand, each listed in the work's entry
            if bad not in txt:
                raise ValueError(f'ocr_fix {bad!r} not found in {ident}')
            txt = txt.replace(bad, good)
        blocks = ocr_blocks(txt, vo)
        if vo.get('star_splits'):
            marks, last = {}, -1
            for title_, page in vo['star_splits']:
                find = lambda pg: next((i for i, (_, t) in enumerate(blocks) if i > last and re.search(r'\[\s*\*\s*%d\s*\]' % pg, t)), None)
                k = find(page)
                if k is None and page > 1:      # the first page's marker was lost: go back from the next page's to the title
                    k = find(page + 1)
                    if k is not None:
                        k = next((j for j in range(k, max(last, k - 25), -1) if blocks[j][0] == 'h' and re.match(r'^\W*OF\s', blocks[j][1])), k)
                if k is None:      # no page marker at all: the lecture's own title line, as printed ("OF THE GENERAL RIGHTS ...")
                    import difflib
                    want = re.sub(r'^.*?:\s*', '', title_).lower()
                    sim = lambda t: difflib.SequenceMatcher(None, want, re.sub(r'[^a-z ]', '', t.lower())).ratio()
                    cands = [(sim(t), i) for i, (kind, t) in enumerate(blocks) if i > last and kind == 'h' and re.match(r'^\W*O[FP]\s', t)][:40]
                    best = max(cands, default=(0, None))
                    k = best[1] if best[0] >= 0.6 else None
                if k is not None and k > last:
                    marks[k], last = title_, k
            out = []
            for i, b in enumerate(blocks):
                if i in marks:
                    out.append(['split', marks[i]])
                    if re.match(r'^\W*L\s?E\s?C', b[1]) and len(b[1]) < 40:      # the misread "LECTURE VI." line itself
                        continue
                out.append(b)
            blocks = out
        for pat in vo.get('strip_re', []):
            blocks = [[k, re.sub(pat, '', t).strip()] for k, t in blocks]
        for pat, good in vo.get('text_fix', []):      # misread words corrected by hand, each listed in the work's entry
            blocks = [[k, re.sub(pat, good, t)] for k, t in blocks]
        blocks = [[k, re.sub(r'(?<=[a-z])- (?=[a-z])', '', t)] if k == 'p' else [k, t] for k, t in blocks]      # "permit- ted"
        blocks = [b for b in blocks if b[1]]
        vparts, cur, name = [], [], None
        for kind, t in blocks:
            if kind == 'group':      # a new section (a state's convention): its opening text is a part of its own
                if name is not None or cur:
                    vparts.append((name or 'Front matter', cur))
                group, seq_n = t, vo.get('seq_start', {}).get(t, 0)
                name, cur = t, [['h', t]]
            elif kind == 'split':
                if name is not None or cur:
                    vparts.append((name or 'Front matter', cur))
                seq_n += 1
                ttl = f"{vo['seq']} {_roman(seq_n)}" if vo.get('seq') else part_title(t, vo)
                if vo.get('fix_titles'):
                    ttl = fix_ocr_words(ttl)
                name = (f'{group} · ' if group else '') + ttl
                cur = [] if vo.get('head_inline') or vo.get('star_splits') else [['h', ttl if vo.get('seq') else t]]
            else:
                cur.append([kind, t])
        vparts.append((name or 'Front matter', cur))
        if vo.get('start_re'):
            ks = [i for i, (n, _) in enumerate(vparts) if re.match(vo['start_re'], n, re.I)] or [0]
            vparts = vparts[ks[-1] if vo.get('start_last') else ks[0]:]      # start_last: past a table of contents
        if vo.get('stop_re'):
            k = next((i for i, (n, _) in enumerate(vparts) if re.match(vo['stop_re'], n, re.I)), None)
            vparts = vparts[:k] if k is not None else vparts
        if vo.get('sub_title'):
            vparts = [(sub_title(n, b), b) for n, b in vparts]
        if vo.get('fix_titles'):
            vparts = [(fix_ocr_words(n), b) for n, b in vparts]
        if vo.get('names'):      # chapter titles as printed in the volume's table of contents
            vparts = [(vo['names'].get(n, n), b) for n, b in vparts]
        if vo.get('word_fix'):      # misread words in titles, corrected by hand
            wf = vo['word_fix']
            vparts = [(re.sub(r"[^\s]+", lambda m: wf.get(m.group(0), m.group(0)), n), b) for n, b in vparts]
        merged = []
        for n, b in vparts:
            w = sum(len(x[1].split()) for x in b)
            if merged and merged[-1][2] < vo.get('merge_below', 120):
                pn, pb, pw = merged.pop()
                n, b, w = (pn if pn != 'Front matter' else n), pb + b, pw + w
            merged.append((n, b, w))
        labels = vo.get('vol_labels')
        prefix = (labels[v - 1] + ' · ' if labels[v - 1] else '') if labels else (f'Vol. {["I", "II", "III", "IV", "V"][v - 1]} · ' if len(idents) > 1 else '')
        parts.extend((prefix + n, b) for n, b, w in merged if w >= vo.get('min_words', 60))
    parts = split_long(parts)
    lic = ('Public-domain text; OCR of the Internet Archive scan' + ('s ' if len(idents) > 1 else ' ') + ', '.join(idents) +
           ', cleaned automatically (running heads, page numbers and footnotes removed). OCR errors remain; check quotations against the page images')
    return write_book({'id': bid, 'title': title, 'author': author, 'year': year, 'src': f'https://archive.org/details/{idents[0]}',
                       'srcName': 'Internet Archive', 'license': lic, 'corner': corner}, parts)


# ---------------------------------------------------------------------------------------------- supplements
def read_book(bid):
    s = open(f'{OUT}/{bid}.js', encoding='utf-8').read()
    meta = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
    parts = []
    for n in range(1, len(meta['toc']) + 1):
        c = open(f'{OUT}/{bid}-{n}.js', encoding='utf-8').read()
        c = json.loads(c[c.index(']=') + 2:].rstrip().rstrip(';'))
        parts.append((c['t'], c['b']))
    return meta, parts


def supplement(bid, cut_re, label, src_note, new_parts):
    """Add parts from another source to the end of a built work (Blackstone's Books III-IV from Avalon, Montesquieu's
    second volume from an Internet Archive scan), first dropping its own parts from the first whose title matches
    cut_re; the earlier parts keep their numbers, so readers' places and highlights stay put."""
    meta, parts = read_book(bid)
    k = next((i for i, (n, _) in enumerate(parts) if cut_re and re.match(cut_re, n)), len(parts))
    parts = parts[:k] + [(f'{label}{n}', b) for n, b in new_parts]
    meta = {x: meta[x] for x in ('id', 'title', 'author', 'year', 'src', 'srcName', 'license', 'corner')}
    meta['license'] = meta['license'].split(' · Supplemented')[0] + f' · Supplemented: {src_note}'
    return write_book(meta, parts)


SUPPLEMENTS = [
    # id, parts of the work to drop from (regex on part title, '' for none), part-title prefix, source note, builder
    ('blackstone', r'^(?:Of Redress by the mere operation of Law|Book III · )', '', 'Books III and IV from the Avalon Project (Yale Law School), '
     'transcribed from the first edition (1768–1769); the long s, printed there as f, is restored automatically',
     lambda: avalon_blackstone()),
    ('spirit-of-laws', r'^Volume II · ', 'Volume II · ', 'Books XX–XXXI from the Internet Archive scans spiritoflawsincl01mont and spiritoflawsincl02montuoft (Nugent '
     'trans., Colonial Press ed., 1900), OCR cleaned automatically', lambda: montesquieu_vol2()),
]


def avalon_blackstone():
    idx = urllib.request.urlopen(urllib.request.Request('https://avalon.law.yale.edu/subject_menus/blackstone.asp', headers=UA), timeout=60).read().decode('utf-8', 'replace')
    parts = []
    for m in re.finditer(r'href="\.\./18th_century/(blackstone_bk([34])(ch\d+|app\d*|supp))\.asp">([^<]+)', idx):
        key, book, name = m.group(1), m.group(2), clean(m.group(4))
        b = avalon_blocks(f'https://avalon.law.yale.edu/18th_century/{key}.asp', key)
        name = re.sub(r'^Chapter the ([\w-]+)\s*:\s*', lambda x: f'Chapter {x.group(1).title()}: ', name)
        parts.append((f'Book {"III" if book == "3" else "IV"} · {name}', b))
    return parts


MONTESQUIEU_BOOKS = {
    'XX': 'Of Laws in Relation to Commerce, Considered in Its Nature and Distinctions',
    'XXI': 'Of Laws in Relation to Commerce, Considered in the Revolutions It Has Met With in the World',
    'XXII': 'Of Laws in Relation to the Use of Money',
    'XXIII': 'Of Laws in the Relation They Bear to the Number of Inhabitants',
    'XXIV': 'Of Laws in Relation to Religion, Considered in Itself and in Its Doctrines',
    'XXV': 'Of Laws in Relation to the Establishment of Religion and Its External Polity',
    'XXVI': 'Of Laws in Relation to the Order of Things Which They Determine',
    'XXVII': 'Of the Origin and Revolutions of the Roman Laws on Successions',
    'XXVIII': 'Of the Origin and Revolutions of the Civil Laws Among the French',
    'XXIX': 'Of the Manner of Composing Laws',
    'XXX': 'Theory of the Feudal Laws Among the Franks, in the Relation They Bear to the Establishment of the Monarchy',
    'XXXI': 'Theory of the Feudal Laws Among the Franks, in the Relation They Bear to the Revolutions of Their Monarchy',
}


def montesquieu_vol2():
    """Books XX-XXXI (the Wikisource transcription stops at Book XIX) from the Colonial Press edition's two volumes,
    each read up to its index."""
    opt = {'head_re': r'^BOOK\s+[XVIL]{2,6}\.?\s*$', 'note_re': r'^(?:\d{1,3}|[a-z]|[*†‡§])\s+(?:[A-Z"“‘(\[]|ibid|see\b)'}
    blocks = []
    for ident in ('spiritoflawsincl01mont', 'spiritoflawsincl02montuoft'):
        txt = ia_text(ident)
        a = re.search(r'^BOOK\s+XX\s*$', txt, re.M) if ident.endswith('01mont') else None
        txt = txt[a.start():] if a else txt
        last = list(re.finditer(r'^BOOK\s+[XVIL]+\s*$', txt, re.M))      # the index or the publisher's pages after the last book
        z = re.compile(r"^(?:INDEX|THE\s+WORLD'S)\s*$", re.M).search(txt, last[-1].end() if last else 0)
        blocks += ocr_blocks(txt[:z.start()] if z else txt, opt)
    parts, cur, name = [], [], None
    for kind, t in blocks:
        if kind == 'split':
            if name:
                parts.append((name, cur))
            num = re.sub(r'[^XVIL]', '', t.split(None, 1)[1])
            name, cur = f'Book {num}: {MONTESQUIEU_BOOKS.get(num, "")}'.rstrip(': '), [['h', f'Book {num}']]
        elif name:
            cur.append([kind, t])
    if name:
        parts.append((name, cur))
    k = next((i for i, (n, _) in enumerate(parts) if n.startswith('Book XX:')), 0)
    return split_long([(n, b) for n, b in parts[k:] if sum(len(x[1].split()) for x in b) >= 60])



# ---------------------------------------------------------------------------------------------- Annals of Congress
ANNALS_DAY = re.compile(r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday),?\s+([A-Z][a-zA-Z^]{2,9})\.?,?\s+([\dIilSoO ]{1,4})[.,]?\s*$', re.I)
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']


def build_annals(bid, title, author, year, ident, first_year):
    """The Annals of Congress from an Internet Archive scan: each chamber's proceedings read a day per part. The scanner
    misreads many day numbers ("June 33"), so each date is worked out from its weekday and month, the day falling on or
    after the previous sitting; a date that goes back marks the next chamber or session, named from the running heads."""
    import datetime
    lines = ia_text(ident).replace('\r', '').split('\n')
    heads = []
    for i, x in enumerate(lines):
        m = ANNALS_DAY.match(re.sub(r'[ \t]+', ' ', x).strip())
        if not m:
            continue
        wd = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'].index(m.group(1).lower())
        mon = next((k for k, name in enumerate(MONTHS, 1) if difflib_ratio(m.group(2).lower(), name) >= 0.7), None)
        if mon:
            heads.append((i, wd, mon, re.sub(r'\D', '', ocr_num(m.group(3).replace(' ', '')))))
    # sessions of the First Congress: a misread date can only fall inside one of them
    sessions = [(datetime.date(1789, 3, 4), datetime.date(1789, 9, 29), 'First Session'),
                (datetime.date(1790, 1, 4), datetime.date(1790, 8, 12), 'Second Session'),
                (datetime.date(1790, 12, 6), datetime.date(1791, 3, 3), 'Third Session')]
    in_session = lambda d: next((name for a_, z_, name in sessions if a_ <= d <= z_), None)
    dated, prev = [], None
    for i, wd, mon, num in heads:
        days = [datetime.date(y, mon, d) for y in (1789, 1790, 1791) for d in range(1, 32)
                if _valid(y, mon, d) and datetime.date(y, mon, d).weekday() == wd and in_session(datetime.date(y, mon, d))]
        if not days:
            continue
        after = [d for d in days if prev and 0 <= (d - prev).days <= 14]
        if not after and prev:      # the month misread too ("Monday, January 31" for February 1): the same weekday soon after
            after = [prev + datetime.timedelta(days=k) for k in range(1, 8) if (prev + datetime.timedelta(days=k)).weekday() == wd]
            after = [d for d in after if in_session(d)] if (int(num or 0) > 28 or not num) else []
        if after:
            d = after[0]
        else:      # the next chamber begins its record again: the session day nearest the printed number
            n = int(num) if num else 1
            sidx = lambda x: next(k for k, (a_, z_, _) in enumerate(sessions) if a_ <= x <= z_)
            d = min(days, key=lambda x: (abs(x.day - n) + (3 * abs(sidx(x) - sidx(prev)) if prev else 0), x))
        dated.append((i, d))
        prev = d
    # sections where the dates go back; each named from its running heads ("[Senate." or "H. OF R.")
    sections, start = [], 0
    for k in range(1, len(dated)):
        gap = (dated[k][1] - dated[k - 1][1]).days
        if gap < -3 or gap > 30:      # back to the start of a session, or on to the next session
            sections.append((start, k))
            start = k
    sections.append((start, len(dated)))
    parts = []
    for a, z in sections:
        lo = dated[a][0]
        hi = dated[z][0] if z < len(dated) else len(lines)
        seg = '\n'.join(lines[lo:hi])
        senate = len(re.findall(r'\[Senate\.|Senate\.\]', seg))
        house = len(re.findall(r'H\.\s*(?:OF|of)\s*R', seg))
        chamber = 'Senate' if senate > house else 'House of Representatives'
        sess = in_session(dated[a][1])
        for k in range(a, z):
            lo = dated[k][0]
            hi = dated[k + 1][0] if k + 1 < len(dated) else len(lines)
            b = ocr_blocks('\n'.join(lines[lo + 1:hi]), {'furniture_re': r'^\S{0,14}(?:Senate|SENATE|H\.\s*(?:OF|of)\s*R)\S{0,3}\s*$|^\S{0,4}\s*[A-Z]{3,9},\s*1\s?7\s?[89]\s?\d\.?\]?\s*\S{0,10}$|^\d{2,4}\s*$'})
            d = dated[k][1]
            parts.append((f'{chamber} ({sess}) · {d.strftime("%A")}, {d.strftime("%B")} {d.day}, {d.year}', [['h', lines[lo].strip()]] + b))
    merged = []
    for n, b in parts:      # a day whose page ended up empty is joined to the next
        w = sum(len(x[1].split()) for x in b)
        if merged and merged[-1][2] < 40:
            pn, pb, pw = merged.pop()
            b, w = pb + b, pw + w
        merged.append((n, b, w))
    parts = split_long([(n, b) for n, b, w in merged])
    lic = (f'Public-domain text; OCR of the Internet Archive scan {ident} (Gales and Seaton, 1834), cleaned automatically; dates '
           'reconstructed from the weekday where the scan misread them. OCR errors remain; check quotations against the page images')
    return write_book({'id': bid, 'title': title, 'author': author, 'year': year, 'src': f'https://archive.org/details/{ident}',
                       'srcName': 'Internet Archive', 'license': lic, 'corner': ''}, parts)


def _valid(y, m, d):
    import datetime
    try:
        datetime.date(y, m, d)
        return True
    except ValueError:
        return False


def difflib_ratio(a, b):
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio()


ANNALS = [
    ('annals-1', 'Annals of Congress, Volume I: The First Congress, March 1789–February 1790 (with the Bill of Rights Debates)', 'Joseph Gales (comp.)',
     '1789–1790 (pub. 1834)', 'debatesandproce00galegoog', 1789),
]


from library_additions import GUTENBERG as MORE_GUTENBERG, COLLECTIONS as MORE_COLLECTIONS      # noqa: E402
EVEN = {b[0] for b in MORE_COLLECTIONS}      # long parts cut evenly (split_long); older works keep the cuts their links rely on
GUTENBERG += MORE_GUTENBERG
COLLECTIONS += MORE_COLLECTIONS


def main():
    only = sys.argv[1:]
    idx_path = 'docs/data/lib-index.js'
    index = {}
    if os.path.exists(idx_path):
        s = open(idx_path, encoding='utf-8').read()
        index = {x['id']: x for x in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))}
    for b in WIKISOURCE:
        if only and b[0] not in only:
            continue
        try:
            index[b[0]] = build(*b)
        except Exception as e:
            print(f'{b[0]}: FAILED {e}', flush=True)
    for b in GUTENBERG:
        if only and b[0] not in only:
            continue
        try:
            index[b[0]] = build_gutenberg(*b)
        except Exception as e:
            print(f'{b[0]}: FAILED {e}', flush=True)
    for b in COLLECTIONS:
        if only and b[0] not in only:
            continue
        try:
            index[b[0]] = build_collection(*b)
        except Exception as e:
            print(f'{b[0]}: FAILED {e}', flush=True)
    for b in ARCHIVE:
        if only and b[0] not in only:
            continue
        try:
            index[b[0]] = build_archive(*b)
        except Exception as e:
            print(f'{b[0]}: FAILED {e}', flush=True)
    for b in ANNALS:
        if only and b[0] not in only:
            continue
        try:
            index[b[0]] = build_annals(*b)
        except Exception as e:
            print(f'{b[0]}: FAILED {e}', flush=True)
    for bid, cut, label, note, fn in SUPPLEMENTS:      # after the work itself is built (or on its own: "blackstone+")
        if only and bid not in only and bid + '+' not in only:
            continue
        try:
            index[bid] = supplement(bid, cut, label, note, fn())
        except Exception as e:
            print(f'{bid} supplement: FAILED {e}', flush=True)
    # re-read the index before writing: another run may have added works meanwhile; keep theirs, update ours
    built = {k: v for k, v in index.items() if not only or k in only or k + '+' in only}
    if os.path.exists(idx_path):
        s = open(idx_path, encoding='utf-8').read()
        index = {x['id']: x for x in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))}
    index.update(built)
    open(idx_path, 'w', encoding='utf-8').write('window.LIB_INDEX=' + json.dumps(list(index.values()), ensure_ascii=False, separators=(',', ':')) + ';')


if __name__ == '__main__':
    main()
