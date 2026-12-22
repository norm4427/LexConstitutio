"""Works added to the library in the December 2026 content review; library_books.py builds them with the rest.

GUTENBERG and COLLECTIONS have the same fields as the lists of the same names in library_books.py. The collections here come
from the Text Creation Partnership (CC0): keyed by hand from the original printings, so far cleaner than scanned text.
Works considered and left out, with the reason, are in PLANS/library-additions.md.
"""
CH = r'^(CHAPTER|LECTURE) ([IVXLC]+)\.? +(?=[“"‘A-Z])'      # "CHAPTER II WHAT IS A NEGRO?" -> "CHAPTER II: WHAT IS A NEGRO?"
CHAPTER_COLON = [(CH, r'\1 \2: ')]
PRESIDENTS = {'min_part': 60, 'head_re': r'^(?:(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH) ANNUAL (?:MESSAGE|ADDRESS)|EXECUTIVE ORDERS?|SPECIAL MESSAGES?|VETO MESSAGES?|PROCLAMATIONS)\.?$', 'title_sub': [(r'^IMPEACHMENT OF ANDREW JOHNSON.*', 'The Impeachment of Andrew Johnson'), (r'^Proclamations?\.?$|^PROCLAMATIONS?\.?$', 'Proclamations'), (r'^BY THE PRESIDENT OF THE UNITED STATES.*', 'Proclamations'), (r'^To the (?:House|Senate).*', 'Special Messages')], 'h_to': {r'(?i)^(?:first|second|third|fourth|fifth|sixth|seventh|eighth) annual (?:message|address)': 'h2'}, 'drop_front': True, 'split': 'h2', 'smart': True, 'number_repeats': True, 'note_digits': True, 'tables': True, 'even': True,
              'nosplit_re': r'^(?:VOLUME|March 4|George Washington|John Adams|Thomas Jefferson|James Madison|James Monroe|John Quincy Adams|Andrew Jackson|Abraham Lincoln|Andrew Johnson)\b',
              'skip_re': r'^(?:prefatory note|declaration of independence|articles of confederation|(?:the )?constitution|errata|addenda|footnotes|volume)'}


def chapters(titles, first=1, label='Chapter'):
    """{'Chapter I': 'Chapter I: Opening Scenes', ...} for an eBook whose chapter titles stand only in its table of contents."""
    roman = 'I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII XXIV XXV'.split()
    return {f'{label} {roman[i]}': f'{label} {roman[i]}: {t}' for i, t in enumerate(titles.split(' | '), first - 1)}


GUTENBERG = [
    # philosophy and English law the founders read
    ('cicero-republic', 'The Republic', 'Marcus Tullius Cicero', 'c. 51 BC (Featherstonhaugh trans., 1829)', [54161], '',
     {'drop_front': True, 'skip_re': r'^(?:southern district|to roderick)', 'title_sub': [(r'^PREFACE.*', 'Translator’s Preface'), (r'^INTRODUCTION.*', 'Translator’s Introduction')]}),
    ('beccaria', 'On Crimes and Punishments', 'Cesare Beccaria', '1764 (Farrer trans., 1880)', [58700], '',
     {'split': 'h3', 'drop_front': True, 'title_sub': CHAPTER_COLON}),
    ('burke-reflections', 'Reflections on the Revolution in France', 'Edmund Burke', '1790', [15679], '',
     {'marks': [(r'^REFLECTIONS ON THE REVOLUTION IN FRANCE, AND', 'Reflections on the Revolution in France'), (r'^END OF VOL', None)]}),
    ('glanville', 'A Treatise on the Laws and Customs of the Kingdom of England', 'Attributed to Ranulf de Glanville', 'c. 1188 (Beames trans., 1812)', [71142], '',
     {'drop_front': True, 'split': 'h2', 'keep_re': r'^(?:Book [IVX]+|Preface)', 'nosplit_re': r'^a treatise'}),
    ('sullivan-lectures', 'Lectures on the Constitution and Laws of England, with a Commentary on Magna Charta', 'Francis Stoughton Sullivan', '1776 (2d ed.)', [69351], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:lectures on the laws)'}),
    ('penn-mead-trial', 'The Trial of William Penn and William Mead', 'William Penn (Don C. Seitz ed.)', '1670 (1919 ed.)', [7360], '',
     {'text_sub': [(r'\[Sidenote: ([^\]]*)\]', r'[\1]')], 'drop_front': True, 'smart': True, 'rename': {'Foreword': 'Editor’s Foreword (1919)', 'Present': 'The Trial', 'L’Envoie': 'Afterword', "L'envoie": 'Afterword'}}),
    # the Revolution and early practice
    ('samuel-adams', 'The Writings of Samuel Adams, 1770–1802', 'Samuel Adams (Cushing ed.)', '1770–1802', [2092, 2093, 2094], '',
     {'drop_front': True, 'split': 'h3', 'smart': True, 'group_small': 2500, 'note_digits': True, 'skip_re': r'^(?:the writings of|collected|volume|contents)', 'text_sub': [(r'&c;', '&c.')], 'vol_labels': ['', '', '']}),
    ('debates-congress', 'Abridgment of the Debates of Congress, 1789–1813', 'Thomas Hart Benton (ed.)', '1789–1813 (pub. 1857)', [40499, 40851, 54345, 47289], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'congress': True, 'name_by_days': True, 'even': True, 'vol_labels': ['', '', '', ''],
      'skip_re': r'^(?:the author|abridgment|preface|introduction|index)'}),
    ('presidents-early', 'Messages and Papers of the Presidents: Washington to Madison', 'James D. Richardson (ed.)', '1789–1817', [11314, 10894, 10893, 10895], '',
     dict(PRESIDENTS, name_dates=(1789, 1817), vol_labels=['Washington', 'Adams', 'Jefferson', 'Madison'])),
    ('presidents-monroe-jackson', 'Messages and Papers of the Presidents: Monroe to Jackson', 'James D. Richardson (ed.)', '1817–1837', [10919, 10879, 10858, 11202], '',
     dict(PRESIDENTS, name_dates=(1817, 1837), vol_labels=['Monroe', 'J. Q. Adams', 'Jackson, First Term', 'Jackson, Second Term'])),
    ('presidents-lincoln-johnson', 'Messages and Papers of the Presidents: Lincoln and Johnson', 'James D. Richardson (ed.)', '1861–1869', [12462, 12755], '',
     dict(PRESIDENTS, name_dates=(1861, 1869), vol_labels=['Lincoln', 'Johnson'])),
    ('inaugural-addresses', 'Inaugural Addresses of the Presidents', 'The Presidents of the United States', '1789–2013', [4938], '',
     {'drop_front': True, 'split': 'h2', 'title_sub': [(r'^(.*?),? (?:(First|Second|Third|Fourth) )?Inaugural Address,? .*?((?:January|March|April) \d+, \d{4}).*$', r'\1, \2 Inaugural Address (\3)'),
                                                       (r',  Inaugural', ', Inaugural'), (r',  ', ' ')]}),
    ('jubilee-constitution', 'The Jubilee of the Constitution', 'John Quincy Adams', '1839', [896], '', {'text_sub': [(r'^"Orations"$|^By John Quincy Adams$', '')]}),
    # slavery and the Constitution
    ('spooner-slavery', 'The Unconstitutionality of Slavery', 'Lysander Spooner', '1845', [31844], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'sub_title': True}),
    ('crandall-trial', 'The Trial of Reuben Crandall for Circulating Seditious and Incendiary Papers', 'Circuit Court of the District of Columbia', '1836', [28197], '',
     {'marks': [(r'^THE TRIAL OF REUBEN CRANDALL.*ON A CHARGE', 'The Case for the Prosecution'), (r'^The case for the prosecution was here closed', 'The Case for the Defence, and the Verdict')]}),
    ('hanway-trial', 'The Christiana Treason Trials: A History of the Trial of Castner Hanway and Others', 'A Member of the Philadelphia Bar', '1851 (pub. 1852)', [57255], '',
     {'drop_front': True, 'split': 'h2', 'smart': True}),
    ('parker-defence', 'The Trial of Theodore Parker for the “Misdemeanor” of a Speech in Faneuil Hall against Kidnapping', 'Theodore Parker', '1855', [31298], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:for the|contents|errata|other works)'}),
    ('mcdougall-fugitive-slaves', 'Fugitive Slaves, 1619–1865', 'Marion Gleason McDougall', '1891', [34594], '',
     {'drop_front': True, 'split': 'h2', 'keep_re': r'^(?:chapter|author)', 'smart': True, 'title_sub': [(r'^(CHAPTER [IVX]+)\. ', r'\1: ')]}),
    ('peace-conference-1861', 'Debates and Proceedings of the Peace Conference of 1861', 'Lucius E. Chittenden', '1861 (pub. 1864)', [24561], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:by l|contents|index)', 'stop_re': r'^index'}),
    ('lieber-code', 'The Lieber Code: Instructions for the Government of Armies of the United States in the Field', 'Francis Lieber; War Department General Orders No. 100', '1863', [53699], '',
     {'drop_front': True, 'split': 'h2', 'smart': True}),
    # Reconstruction and civil rights
    ('thirty-ninth-congress', 'History of the Thirty-Ninth Congress of the United States', 'William H. Barnes', '1868', [24596], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'sub_title': True, 'skip_re': r'^(?:history|contents|list of|biographical|analytical)',
      'rename': chapters('Opening Scenes | Locations of the Members and Cast of the Committees | Formation of the Joint Committee on Reconstruction | Suffrage in the District of Columbia | The Freedmen | The Freedmen’s Bureau Bill in the Senate | The Freedmen’s Bureau Bill in the House | The Senate and the Veto Message | The Civil Rights Bill in the Senate | The Civil Rights Bill in the House | The Civil Rights Bill and the Veto | The Second Freedmen’s Bureau Bill Becomes a Law | First Words on Reconstruction | The Basis of Representation in the House | The Basis of Representation in the Senate | Representation of the Southern States | The Reconstruction Amendment in the House | The Reconstruction Amendment in the Senate | Report of the Committee on Reconstruction | Restoration of Tennessee | Negro Suffrage | The Military Reconstruction Act | Other Important Acts | The President and Congress | Personal')}),
    ('wells-lynching', 'Southern Horrors and The Red Record', 'Ida B. Wells', '1892–1895', [14975, 14977], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:by ida|contents|tabulated)', 'vol_labels': ['Southern Horrors', 'The Red Record']}),
    ('smalls-speeches', 'Speeches at the South Carolina Constitutional Convention of 1895', 'Robert Smalls', '1895', [63610], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'rename': {'Telegram': 'Telegrams and Letters of Congratulation'}}),
    ('race-distinctions', 'Race Distinctions in American Law', 'Gilbert Thomas Stephenson', '1910', [65083], '',
     {'tables': True, 'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:contents|table of|index)', 'title_sub': CHAPTER_COLON}),
    # Indian nations
    ('indian-nullification', 'Indian Nullification of the Unconstitutional Laws of Massachusetts Relative to the Marshpee Tribe', 'William Apess', '1835', [12486], '',
     {'marks': [(r'^TO THE WHITE PEOPLE', 'To the White People of Massachusetts'), (r'^BOSTON, OCTOBER 2, 1834', 'Letter of Benjamin F. Hallett, October 2, 1834'),
                (r'^INTRODUCTION', 'Introduction'), (r'^INDIAN NULLIFICATION, &c', 'The Narrative'), (r'^AN INQUIRY INTO THE EDUCATION', 'An Inquiry into the Education and Religious Instruction of the Marshpee Indians'),
                (r'^OPINION AS TO THE TITLE', 'Opinion on the Title to the Parsonage'), (r'^CONCLUDING OBS', 'Concluding Observations')]}),
    ('century-dishonor', 'A Century of Dishonor', 'Helen Hunt Jackson', '1881', [50560], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:contents|index)', 'title_sub': [(r'^(CHAPTER [IVX]+)\. ', r'\1: '), (r'^XIV\. AN ACCOUNT$', 'Appendix XIV: Numbers, Location and Condition of the Indian Tribes (1872)'),
                                                                                                                       (r'^XV\.$', 'Appendix XV: Report on the Mission Indians of Southern California (1883)'), (r'^([IVX]+)\. ', r'Appendix \1: ')]}),
    # suffrage and elections
    ('anthony-trial', 'The Trial of Susan B. Anthony, on the Charge of Illegal Voting', 'Susan B. Anthony; Circuit Court, Northern District of New York', '1873 (pub. 1874)', [18281], '',
     {'marks': [(r'^PREFACE', 'Preface'), (r'^INDICTMENT$', 'The Indictment of Susan B. Anthony'), (r'^UNITED STATES$', 'The Trial: Evidence'),
                (r'^ARGUMENT OF MR\. SELDEN', 'Henry R. Selden’s Argument for the Defense'), (r'^The Court addressed the jury', 'The Directed Verdict, the Motion for a New Trial and the Sentence'),
                (r'^INDICTMENT AGAINST BEVERLY', 'The Trial of the Election Inspectors: Jones, Marsh and Hall'), (r'^APPENDIX', 'Susan B. Anthony’s Speech before the Trial'),
                (r'^SPEECH OF', 'Matilda Joslyn Gage’s Speech: The United States on Trial'), (r'^JUDGE HUNT,', 'John Hooker, Judge Hunt and the Right of Trial by Jury')]}),
    ('woman-suffrage-2', 'History of Woman Suffrage, Volume II: 1861–1876', 'Elizabeth Cady Stanton, Susan B. Anthony and Matilda Joslyn Gage (eds.)', '1861–1876 (pub. 1881)', [28039], '',
     {'text_sub': [(r'\[A\]', '')], 'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:contents|list of)', 'sub_title': True}),
    ('senate-suffrage-debate', 'Debate on Woman Suffrage in the Senate of the United States', 'United States Senate', '1886–1887', [11114], '', {'marks': [(r'^Wednesday, December 8, 1886', 'Senator Blair, December 8, 1886'), (r'^Tuesday, January 25, 1887', 'Senator Brown, January 25, 1887'),
                (r'^Mr\. DOLPH\. Mr\. President, I shall not', 'Senator Dolph'), (r'^Mr\. VEST\. Mr\. President, any measure', 'Senator Vest'),
                (r'^Mr\. BLAIR\. Mr\. President, before the vote', 'Senator Blair’s Reply'), (r'^Mr\. HOAR\. Mr\. President, I do not propose', 'Senator Hoar, and the Vote')]}),
    ('catt-suffrage', 'Woman Suffrage by Federal Constitutional Amendment', 'Carrie Chapman Catt (ed.)', '1917', [13568], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^table of', 'text_sub': [(r'\[[AB]\]', '')],
      'rename': chapters('Why the Federal Amendment? | State Constitutional Obstructions (Mary Sumner Boyd) | Election Laws and Referenda | The Story of the 1916 Referenda | Federal Action and State Rights (Henry Wade Rogers) | Objections to the Federal Amendment')}),
    ('field-electoral-votes', 'The Electoral Votes of 1876 and The Vote That Made the President', 'David Dudley Field', '1877', [29460, 30231], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r"^(?:appletons)", 'vol_labels': ['', '']}),
    ('mill-representative', 'Considerations on Representative Government', 'John Stuart Mill', '1861', [5669], '',
     {'drop_front': True, 'split': 'h2', 'skip_re': r'^by john', 'title_sub': [(r'^Chapter ([IVX]+)—', r'Chapter \1: ')]}),
    # judges, lawyers and constitutional theory
    ('spooner-jury', 'An Essay on the Trial by Jury', 'Lysander Spooner', '1852', [1201], '',
     {'split': 'h4', 'h_to': {r'^CHAPTER V\.': 'h4'}, 'smart': True, 'nosplit_re': r'^note$', 'front_title': 'Chapter I: The Right of Juries to Judge of the Justice of Laws',
      'title_sub': [(r'^(CHAPTER [IVX]+)\. ', r'\1: ')], 'text_sub': [(r'&[ce];', '&c.')]}),
    ('holmes-common-law', 'The Common Law', 'Oliver Wendell Holmes Jr.', '1881', [2449], '',
     {'note_digits': True, 'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^by oliver', 'title_sub': [(r'^LECTURE X\. — SUCCESSIONS INTER VIVOS', 'Lecture X, continued: Successions Inter Vivos'), (r'^LECTURE ([IVX]+)\. — ', r'LECTURE \1: '), (r'(CONTRACT|SUCCESSIONS)\.(?:—| )(?=[IVX]+\. )', r'\1, ')]}),
    ('holmes-path', 'The Path of the Law', 'Oliver Wendell Holmes Jr.', '1897', [2373], '', {}),
    ('right-to-privacy', 'The Right to Privacy', 'Samuel D. Warren and Louis D. Brandeis', '1890', [37368], '', {}),
    ('sharswood-ethics', 'An Essay on Professional Ethics', 'George Sharswood', '1854 (5th ed., 1884)', [22359], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^george', 'title_sub': [(r'^(No\. I+)\.$', r'Appendix \1')]}),
    ('baldwin-judiciary', 'The American Judiciary', 'Simeon E. Baldwin', '1905', [8691], '',
     {'drop_front': True, 'split': 'h3', 'h_to': {r'^CHAPTER VIII$': 'h3'}, 'sub_title': True, 'smart': True, 'skip_re': r'^table of'}),
    ('wilson-congressional', 'Congressional Government: A Study in American Politics', 'Woodrow Wilson', '1885', [35861], '',
     {'drop_front': True, 'split': 'h3', 'smart': True, 'title_sub': [(r'^([IVX]+)\. ', r'Chapter \1: ')], 'skip_re': r'^(?:contents|index|congressional)'}),
    ('cleveland-problems', 'Presidential Problems', 'Grover Cleveland', '1904', [56060], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^publisher'}),
    ('thayer-marshall', 'John Marshall', 'James Bradley Thayer', '1901', [56088], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:prefatory|contents|transcriber)', 'title_sub': CHAPTER_COLON}),
    ('corwin-marshall', 'John Marshall and the Constitution: A Chronicle of the Supreme Court', 'Edward S. Corwin', '1919', [3291], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:the chronicles|transcriber|bibliograph)', 'sub_title': True}),
    ('beard-economic', 'An Economic Interpretation of the Constitution of the United States', 'Charles A. Beard', '1913', [70677], '',
     {'drop_front': True, 'split': 'h2', 'smart': True, 'title_sub': CHAPTER_COLON}),
    ('chafee-speech', 'Freedom of Speech', 'Zechariah Chafee Jr.', '1920', [77769], '',
     {'tables': True, 'drop_front': True, 'split': 'h2', 'smart': True, 'skip_re': r'^(?:contents|index|general index|bibliograph)', 'title_sub': CHAPTER_COLON + [(r'^(APPENDIX [IVX]+) ', r'\1: ')]}),
]

# source 'tcp', new selectors: {'whole': True} the whole body as one part; {'top': True} the body's own divisions, one part
# each ('type' and 'head' still filter); 'text': k reads the k-th text of a volume that binds several.
COLLECTIONS = [
    ('early-cases', 'Early American Cases on Judicial Power, 1764–1795', 'The courts of New York, Rhode Island and Virginia, and the federal Circuit Court', '1764–1795', '', [
        ('Forsey v. Cunningham (New York, 1764): the Jury’s Verdict and Appeal to the Crown', 'tcp', 'N31326', {'whole': True}),
        ('Rutgers v. Waddington (New York Mayor’s Court, 1784)', 'tcp', 'N14804', {'whole': True}),
        ('Trevett v. Weeden (Rhode Island, 1786): James Varnum’s Argument', 'tcp', 'N16246', {'top': True, 'type': 'case', 'head': r'^$'}),
        ('Trevett v. Weeden: The Case of the Judges', 'tcp', 'N16246', {'top': True, 'head': r'CASE of the JUDGES'}),
        ('Kamper v. Hawkins (Virginia General Court, 1793)', 'tcp', 'N21145', {'top': True, 'type': 'trial_proceedings'}),
        ('The Remonstrance of the Virginia Court of Appeals (1788)', 'tcp', 'N21145', {'top': True, 'type': 'remonstrance'}),
        ('VanHorne’s Lessee v. Dorrance: Justice Paterson’s Charge to the Jury (1795)', 'tcp', 'N23391', {'whole': True}),
    ]),
    ('sedition-act', 'Liberty of the Press and the Sedition Act, 1798–1800', 'George Hay, Alexander Addison, Thomas Cooper', '1798–1800', '', [
        ('Alexander Addison, Liberty of Speech and of the Press: A Charge to the Grand Juries (1798)', 'tcp', 'N25101', {'whole': True}),
        ('George Hay (“Hortensius”), An Essay on the Liberty of the Press (1799)', 'tcp', 'N26756', {'whole': True}),
        ('Alexander Addison, Analysis of the Report of the Virginia Assembly (1800)', 'tcp', 'N27582', {'whole': True}),
        ('The Trial of Thomas Cooper for Seditious Libel (Circuit Court, 1800)', 'tcp', 'N27958', {'whole': True}),
    ]),
    ('fries-trials', 'The Two Trials of John Fries for Treason', 'Thomas Carpenter (reporter); Circuit Court of the United States', '1799–1800', '', [
        ('The First Trial (1799)', 'tcp', 'N27848', {'top': True, 'type': 'document', 'head': r'^$'}),
        ('The Second Trial (1800)', 'tcp', 'N27848', {'top': True, 'type': 'document', 'head': r'^TRIAL OF JOHN FRIES'}),
        ('The Trial of Henry Shiffert and Others for Conspiracy (1799)', 'tcp', 'N27848', {'top': True, 'type': 'proceedings', 'head': r'BRIEF REPORT'}),
        ('The Trial of Jacob Eyerman (1799)', 'tcp', 'N27848', {'top': True, 'type': 'proceedings', 'head': r'EYERMAN'}),
        ('Appendix I: Motion to Remove the Trial', 'tcp', 'N27848', {'top': True, 'type': 'appendix', 'n': '1'}),
        ('Appendix II: Motion for a New Trial', 'tcp', 'N27848', {'top': True, 'type': 'appendix', 'n': '2'}),
    ]),
    ('pennsylvania-impeachments', 'The Pennsylvania State Trials: Impeachments of Francis Hopkinson and John Nicholson', 'Edmund Hogan (ed.)', '1780–1794 (pub. 1794)', '', [
        ('The Impeachment of Judge Francis Hopkinson (1780)', 'tcp', 'N20663', {'whole': True, 'text': 1}),
        ('The Impeachment of Comptroller-General John Nicholson (1792–1794)', 'tcp', 'N20663', {'whole': True, 'text': 2}),
    ]),
    ('chipman-sketches', 'Sketches of the Principles of Government', 'Nathaniel Chipman', '1793', '', [
        ('{head}', 'tcp', 'N19425', {'top': True, 'type': 'sketch'}),
    ]),
    ('republic-pamphlets', 'Constitutional Pamphlets of the Early Republic, 1784–1797',
     'Alexander Hamilton, John Taylor, James Madison, James Hay, Alexander Addison, Robert Goodloe Harper', '1784–1797', '', [
        ('Hamilton (“Phocion”), A Letter to the Considerate Citizens of New-York (1784)', 'tcp', 'N14593', {'whole': True}),
        ('Hamilton (“Phocion”), A Second Letter (1784)', 'tcp', 'N14599', {'whole': True}),
        ('John Taylor of Caroline, An Enquiry into Certain Public Measures (1794)', 'tcp', 'N21148', {'whole': True}),
        ('James Madison, Political Observations (1795)', 'tcp', 'N22013', {'whole': True}),
        ('James Hay, Remarks on the Virginia Bill of Rights and Constitution (1796)', 'tcp', 'N36565', {'whole': True}),
        ('Alexander Addison, On the House of Representatives and Treaties (1796)', 'tcp', 'N36490', {'whole': True}),
        ('Robert Goodloe Harper, The Case of the Georgia Sales (1797)', 'tcp', 'N26742', {'whole': True}),
    ]),
    ('founding-antislavery', 'Against Slavery: Founding-Era Arguments, 1783–1793', 'David Cooper, Zephaniah Swift, Noah Webster', '1783–1793', '', [
        ('David Cooper, A Serious Address to the Rulers of America (1783)', 'tcp', 'N14096', {'whole': True}),
        ('Zephaniah Swift, An Oration on Domestic Slavery (1791)', 'tcp', 'N18358', {'whole': True}),
        ('Noah Webster, Effects of Slavery on Morals and Industry (1793)', 'tcp', 'N20179', {'whole': True}),
    ]),
    ('dissenters-conscience', 'Liberty of Conscience: The American Dissenters, 1744–1794', 'Elisha Williams, Isaac Backus, Isaac Foster, John Leland', '1744–1794', '', [
        ('Elisha Williams, The Essential Rights and Liberties of Protestants (1744)', 'tcp', 'N04455', {'whole': True}),
        ('Isaac Backus, A Seasonable Plea for Liberty of Conscience (1770)', 'tcp', 'N09053', {'whole': True}),
        ('Isaac Foster, A Defence of Religious Liberty (1780)', 'tcp', 'N13265', {'top': True, 'type': 'text'}),
        ('John Leland, The Rights of Conscience Inalienable (1791)', 'tcp', 'N18125', {'whole': True}),
        ('John Leland, The Yankee Spy (1794)', 'tcp', 'N20723', {'top': True, 'type': 'text'}),
    ]),
    ('colonial-rights', 'The Rights of the Colonies: Pamphlets, 1764–1775',
     'Thomas Fitch, Stephen Hopkins, Daniel Dulany, Richard Bland, Josiah Quincy Jr., Alexander Hamilton, Joseph Galloway', '1764–1775', '', [
        ('Thomas Fitch, Reasons Why the British Colonies Should Not Be Charged with Internal Taxes (1764)', 'tcp', 'N07567', {'whole': True}),
        ('Stephen Hopkins, The Rights of Colonies Examined (1764)', 'tcp', 'N07846', {'whole': True}),
        ('Daniel Dulany, Considerations on Imposing Taxes in the British Colonies (1765)', 'tcp', 'N07805', {'top': True, 'type': 'text'}),
        ('Richard Bland, An Inquiry into the Rights of the British Colonies (1766)', 'tcp', 'N08027', {'whole': True}),
        ('Josiah Quincy Jr., Observations on the Boston Port-Bill, with Thoughts on Standing Armies (1774)', 'tcp', 'N10697', {'whole': True}),
        ('Alexander Hamilton, A Full Vindication of the Measures of the Congress (1774)', 'tcp', 'N10500', {'whole': True}),
        ('Joseph Galloway, A Candid Examination of the Mutual Claims of Great-Britain and the Colonies (1775)', 'tcp', 'N11095', {'whole': True}),
    ]),
    ('burgh-disquisitions', 'Political Disquisitions', 'James Burgh', '1774–1775 (Philadelphia ed.)', '', [
        (f'Vol. {v} · Book {r} · {{head}}', 'tcp', 'N10941', {'text': k, 'type': 'chapter', 'within': {'type': 'book', 'n': str(b)}})
        for k, v, books in ((1, 'I', 'I II III IV V'), (2, 'II', 'I II III'), (3, 'III', 'I')) for b, r in enumerate(books.split(), 1)
    ] + [('Conclusion', 'tcp', 'N10941', {'zone': 'back', 'top': True, 'type': 'conclusion'})]),
    ('care-english-liberties', 'English Liberties, or the Free-Born Subject’s Inheritance', 'Henry Care', '1680', '', [
        ('English Liberties', 'tcp', 'A33823', {'whole': True}),
    ]),
    ('jury-tracts', 'The Rights and Duties of Juries: Two Tracts', 'John Hawles and “A Person of Quality”', '1680–1699', '', [
        ('John Hawles, The English-man’s Right: A Dialogue between a Barrister at Law and a Jury-man (1680)', 'tcp', 'A43105', {'whole': True}),
        ('A Guide to Juries (1699)', 'tcp', 'A42295', {'whole': True}),
    ]),
    ('five-knights', 'The Five Knights’ Case: Arguments upon the Writ of Habeas Corpus', 'Court of King’s Bench', '1627 (pub. 1649)', '', [
        ('Sir Thomas Darnell’s Case', 'tcp', 'A75552', {'top': True, 'head': r'Sir Thomas Darnell'}),
        ('The Arguments of Counsel, November 22', 'tcp', 'A75552', {'top': True, 'head': r'22 November'}),
        ('The Attorney General’s Argument, November 27', 'tcp', 'A75552', {'top': True, 'head': r'On Munday the 27'}),
        ('The Judgment, November 28', 'tcp', 'A75552', {'top': True, 'head': r'twenty eight of November'}),
        ('The Petition of Sir John Eliot', 'tcp', 'A75552', {'zone': 'back', 'top': True, 'type': 'petition'}),
    ]),
    ('sidney-trial', 'The Trial of Algernon Sidney for High Treason', 'Court of King’s Bench', '1683 (pub. 1684)', '', [
        ('The Arraignment', 'tcp', 'A25871', {'top': True, 'type': 'arraignment'}),
        ('The Trial', 'tcp', 'A25871', {'top': True, 'type': 'trial'}),
    ]),
    ('bloudy-tenent', 'The Bloudy Tenent of Persecution for Cause of Conscience', 'Roger Williams', '1644', '', [
        ('To Both Houses of Parliament', 'tcp', 'A66445', {'zone': 'front', 'top': True, 'type': 'dedication'}),
        ('To Every Courteous Reader', 'tcp', 'A66445', {'zone': 'front', 'top': True, 'type': 'to_the_reader'}),
        ('Arguments against Persecution', 'tcp', 'A66445', {'top': True, 'head': r'^SCRIPTURES'}),
        ('John Cotton’s Answer', 'tcp', 'A66445', {'top': True, 'head': r'^THE ANSWER'}),
        ('A Reply to Mr. Cotton', 'tcp', 'A66445', {'top': True, 'head': r'^A REPLY'}),
        ('A Model of Church and Civil Power, Examined', 'tcp', 'A66445', {'top': True, 'head': r'^A MODEL'}),
    ]),
    ('english-toleration', 'English Pleas for Toleration, 1644–1687', 'William Walwyn and William Penn', '1644–1687', '', [
        ('William Walwyn, The Compassionate Samaritane (1644)', 'tcp', 'A97096', {'whole': True}),
        ('William Penn, The Great Case of Liberty of Conscience (1670)', 'tcp', 'A54146', {'whole': True}),
        ('William Penn, The Reasonableness of Toleration (1687)', 'tcp', 'A54203', {'whole': True}),
    ]),
    ('milton-commonwealth', 'The Tenure of Kings and Magistrates and The Readie and Easie Way to Establish a Free Commonwealth', 'John Milton', '1649–1660', '', [
        ('The Tenure of Kings and Magistrates (1649)', 'tcp', 'A50955', {'whole': True}),
        ('The Readie and Easie Way to Establish a Free Commonwealth (1660)', 'tcp', 'A50948', {'whole': True}),
    ]),
    ('sharp-militia', 'Tracts on National Defence by a Free Militia', 'Granville Sharp', '1781', '', [
        ('{head}', 'tcp', 'K101190.000', {'top': True, 'type': 'tract'}),
    ]),
]
