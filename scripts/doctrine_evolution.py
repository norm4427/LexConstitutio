"""How a doctrine's test changed over time, for the Evolution view on doctrine pages (#/doctrines/<id>?by=evolution).
Read by build_doctrine_evolution.py, which checks every quotation word for word against the opinion text before writing
docs/data/doctrine-evolution.js. Pilot: three doctrines (Dec 18, 2026). Picks and summaries by Claude; the page labels
every summary AI.

E[doctrine id] = dict(
  arc    one paragraph: the story from the first test to today (AI)
  now    the standard the Court applies today, in two or three sentences (AI)
  steps  [S(id, years, title, status, summary, cases, quotes, by='')]
         status  origin | replaced | abandoned | rejected | foundation | narrowed | current | applied
         by      the id of the step that replaced this one (for replaced / abandoned / rejected)
         cases   case ids the step rests on (the page shows each with the Court's own holding when the site has it)
  open   [O(question, context, positions)]  questions the Court has left open
         positions [P(label, summary, quotes)] shown side by side
)
A quote is Q(case id, text, opinion). opinion '' is the opinion of the Court (or plurality / per curiam);
otherwise 'concurrence:Name', 'dissent:Name', 'plurality:Name' or 'own:Name' (a part of the lead opinion that no other
Justice joined, as in Bakke and NFIB). An optional third part is the name shown on the page when it differs from the
name the build looks for in the opinion's heading ('dissent:Breyer:Breyer, Sotomayor and Kagan'). Only whitespace and the form of quotation marks,
apostrophes and dashes may differ from the source; scanned (OCR) slips such as "First;" must be copied as they stand.
"""

E = {}

# Cases whose text on the site is incomplete (the scan lost an opinion or ran two together): their quotations are
# checked against the Court's own PDF instead (build_doctrine_evolution.check_pdf).
PDF = {
    '2023/22-915': 'https://www.supremecourt.gov/opinions/23pdf/22-915_8o6b.pdf',     # Rahimi: Thomas dissent missing
    '2018/17-1717': 'https://www.supremecourt.gov/opinions/18pdf/17-1717_4f14.pdf',   # American Legion: Court's opinion missing
    '2021/19-1392': 'https://www.supremecourt.gov/opinions/21pdf/19-1392_6j37.pdf',   # Dobbs: Thomas concurrence run into the Court's
}


def Q(cid, text, who=''):
    return (cid, text, who)


def S(id, years, title, status, summary, cases=(), quotes=(), by=''):
    return dict(id=id, y=years, t=title, st=status, s=summary, cases=list(cases), q=list(quotes), by=by)


def P(label, summary, quotes=()):
    return dict(t=label, s=summary, q=list(quotes))


def O(question, context, positions):
    return dict(t=question, s=context, pos=list(positions))


HELLER, MCDONALD, BRUEN, RAHIMI = '2007/07-290', '2009/08-1521', '2021/20-843', '2023/22-915'
MILLER, WOLFORD, HEMANI = '1900-1940/307us174', '2025/24-1046', '2025/24-1234'

E['second-amendment'] = dict(
    arc='For most of the twentieth century the Court said little about the Second Amendment, and lower courts read '
        'United States v. Miller (1939) to tie the right to service in a militia. District of Columbia v. Heller (2008) '
        'recognized an individual right to keep and bear arms, with self-defense at its core, and refused to subject it '
        'to interest balancing; McDonald v. City of Chicago (2010) applied that right to the states. The courts of '
        'appeals then built a two-step test that ended in means-end scrutiny. New York State Rifle & Pistol Association '
        'v. Bruen (2022) replaced it with a test of text and historical tradition, and United States v. Rahimi (2024) '
        'explained that a modern law must fit the principles behind past regulation, not match a historical twin.',
    now='Text and historical tradition. When the Second Amendment\'s plain text covers the conduct, the government must '
        'show that its law is consistent with the Nation\'s historical tradition of firearm regulation (Bruen). Courts '
        'ask whether the law fits the principles that underpin that tradition, looking at why and how it burdens the '
        'right; a close analogue is enough, a historical twin is not required (Rahimi).',
    steps=[
        S('militia', '1939 to 2008', 'The militia reading of United States v. Miller', 'replaced',
          'Miller upheld a federal charge for carrying an unregistered short-barreled shotgun across state lines, saying '
          'the Court had no evidence that such a weapon was related to a well regulated militia. For decades most lower '
          'courts read Miller to mean that the Amendment protects arms only in connection with militia service. Heller '
          'rejected that reading and limited Miller to the kinds of weapons protected.',
          cases=[MILLER],
          quotes=[Q(HELLER, 'The view of the Amendment we took in Miller—that it protects the right to keep and bear arms '
                            'for certain military purposes, but that it does not curtail the Legislature’s power to regulate the '
                            'nonmilitary use and ownership of weapons — is both the most natural reading of the Amendment’s text '
                            'and the interpretation most faithful to the history of its adoption.', 'dissent:Stevens'),
                  Q(HELLER, 'Miller stands only for the proposition that the Second Amendment right, whatever its nature, '
                            'extends only to certain types of weapons.')],
          by='individual'),
        S('individual', '2008', 'An individual right, not open to interest balancing (Heller)', 'foundation',
          'Heller struck down the District of Columbia\'s ban on handguns in the home. It held that the Amendment protects '
          'an individual right unconnected with militia service, with self-defense at its core. It set no level of '
          'scrutiny but rejected Justice Breyer\'s proposed interest-balancing inquiry, and it said that its holding cast '
          'no doubt on longstanding laws such as bans on possession by felons and on carrying in sensitive places. Bruen '
          'later built its test on this opinion.',
          cases=[HELLER],
          quotes=[Q(HELLER, 'The very enumeration of the right takes out of the hands of government — even the Third Branch of '
                            'Government — the power to decide on a case-by-case basis whether the right is really worth '
                            'insisting upon.'),
                  Q(HELLER, 'nothing in our opinion should be taken to cast doubt on longstanding prohibitions on the possession '
                            'of firearms by felons and the mentally ill, or laws forbidding the carrying of firearms in sensitive '
                            'places such as schools and government buildings, or laws imposing conditions and qualifications on '
                            'the commercial sale of arms.'),
                  Q(HELLER, 'I would simply adopt such an interest-balancing inquiry explicitly.', 'dissent:Breyer')]),
        S('incorporation', '2010', 'The right applies to the states (McDonald)', 'foundation',
          'McDonald struck down Chicago\'s handgun ban, holding that the Fourteenth Amendment makes the Heller right '
          'binding on states and cities. Four Justices relied on the Due Process Clause; Justice Thomas, the fifth vote, '
          'relied on the Privileges or Immunities Clause instead.',
          cases=[MCDONALD],
          quotes=[Q(MCDONALD, 'we hold that the Second Amendment right is fully applicable to the States.'),
                  Q(MCDONALD, 'I believe there is a more straightforward path to this conclusion, one that is more faithful to '
                              'the Fourteenth Amendment’s text and history.', 'concurrence:Thomas')]),
        S('two-step', '2008 to 2022', 'The two-step test in the courts of appeals', 'rejected',
          'After Heller, nearly every federal court of appeals asked first whether a law burdened conduct within the '
          'Amendment\'s historical scope and, if it did, applied intermediate or strict scrutiny depending on how close '
          'the law came to the core of the right. The Supreme Court never adopted this framework. Bruen kept the first, '
          'historical step and rejected the second.',
          quotes=[Q(BRUEN, 'Despite the popularity of this two-step approach, it is one step too many.')],
          by='history'),
        S('history', '2022', 'Text and historical tradition (Bruen)', 'current',
          'Bruen struck down New York\'s rule that an applicant for a license to carry a handgun in public show "proper '
          'cause." When the Amendment\'s plain text covers the conduct, the Constitution presumptively protects it, and '
          'the government must justify its law by showing that it is consistent with the Nation\'s historical tradition '
          'of firearm regulation. Courts may reason by analogy from historical laws, comparing how and why they burdened '
          'the right.',
          cases=[BRUEN],
          quotes=[Q(BRUEN, 'the government must demonstrate that the regulation is consistent with this Nation’s historical '
                           'tradition of firearm regulation'),
                  Q(BRUEN, 'In keeping with Heller, we hold that when the Second Amendment’s plain text covers an individual’s '
                           'conduct, the Constitution presumptively protects that conduct.'),
                  Q(BRUEN, 'analogical reasoning requires only that the government identify a well-established and '
                           'representative historical analogue, not a historical twin.'),
                  Q(BRUEN, 'The Court’s near-exclusive reliance on history is not only unnecessary, it is deeply impractical.',
                    'dissent:Breyer')]),
        S('principles', '2024', 'Principles, not a historical twin (Rahimi)', 'current',
          'Rahimi upheld the federal law that disarms people under a domestic-violence restraining order that finds them a '
          'credible threat to another person\'s safety. The Court said some courts had misread Bruen: the question is '
          'whether a modern law is consistent with the principles that underpin the regulatory tradition, not whether it '
          'has a precise historical match. Justice Thomas, who wrote Bruen, dissented.',
          cases=[RAHIMI],
          quotes=[Q(RAHIMI, 'the appropriate analysis involves considering whether the challenged regulation is consistent '
                            'with the principles that underpin our regulatory tradition.'),
                  Q(RAHIMI, 'These precedents were not meant to suggest a law trapped in amber.'),
                  Q(RAHIMI, 'Why and how the regulation burdens the right are central to this inquiry.'),
                  Q(RAHIMI, 'Not a single historical regulation justifies the statute at issue, 18 U. S. C. §922(g)(8).', 'dissent:Thomas')]),
        S('applied', '2026', 'Later decisions', 'applied',
          'The Court decided two more Second Amendment cases in its 2025 Term. Their holdings are shown as the site\'s case '
          'summaries give them. Their reasoning is not summarized here, because their opinion text could not be read when '
          'this page was built.',
          cases=[WOLFORD, HEMANI]),
    ],
    open=[
        O('Is history the right measure at all?',
          'The Court has chosen text and history. The dissents in Heller, McDonald and Bruen argued for weighing a law\'s '
          'burden on the right against the public-safety interests it serves.',
          [P('History sets the scope of the right',
             'A right\'s scope is fixed by what it meant when adopted; judges may not trim it by weighing costs and '
             'benefits case by case.',
             [Q(HELLER, 'Constitutional rights are enshrined with the scope they were understood to have when the people '
                        'adopted them, whether or not future legislatures or (yes) even future judges think that scope too broad.')]),
           P('Weigh the burden against the interests served',
             'Gun laws involve important interests on both sides, so courts should ask whether a law burdens the right out '
             'of proportion to its public-safety benefits.',
             [Q(HELLER, 'I would simply adopt such an interest-balancing inquiry explicitly.', 'dissent:Breyer'),
              Q(BRUEN, 'The Court’s near-exclusive reliance on history is not only unnecessary, it is deeply impractical.',
                'dissent:Breyer')])]),
        O('Which period\'s understanding counts, 1791 or 1868?',
          'The Second Amendment was ratified in 1791, but it binds the states through the Fourteenth Amendment, ratified in '
          '1868. Bruen noted the debate and did not resolve it.',
          [P('The founding era (1791)',
             'The Court has generally assumed that the right has the same scope against the states and the federal '
             'government, fixed when the Bill of Rights was adopted.',
             [Q(BRUEN, 'we have generally assumed that the scope of the protection applicable to the Federal Government and '
                       'States is pegged to the public understanding of the right when the Bill of Rights was adopted in 1791.')]),
           P('Reconstruction (1868)',
             'Some scholars and courts argue that, for state laws, the understanding when the Fourteenth Amendment was '
             'ratified should control.',
             [Q(BRUEN, 'there is an ongoing scholarly debate on whether courts should primarily rely on the prevailing '
                       'understanding of an individual right when the Fourteenth Amendment was ratified in 1868 when defining '
                       'its scope')])]),
        O('How close must a historical analogue be?',
          'Rahimi said a law need not have a historical twin, but the Justices differ on how general the principle drawn '
          'from history may be.',
          [P('Consistent with the principles behind past laws',
             'A modern law passes if it fits the principles that past regulations reflect, judged by why and how it burdens '
             'the right.',
             [Q(RAHIMI, 'These precedents were not meant to suggest a law trapped in amber.')]),
           P('A closer historical match',
             'Justice Thomas, dissenting in Rahimi, would require historical laws that addressed the same problem in a '
             'comparable way.',
             [Q(RAHIMI, 'Not a single historical regulation justifies the statute at issue, 18 U. S. C. §922(g)(8).', 'dissent:Thomas')])]),
    ])

EVERSON, LEMON, LYNCH, WALLACE = '1940-1955/330us1', '1970/89', '1983/82-1256', '1984/83-812'
VAN_ORDEN, MCCREARY, GREECE, SANTA_FE = '2004/03-1500', '2004/03-1693', '2013/12-696', '1999/99-62'
MARSH, ALLEGHENY, AM_LEGION, KENNEDY = '1982/82-23', '1988/87-2050', '2018/17-1717', '2021/21-418'

E['establishment'] = dict(
    arc='The modern cases begin with Everson v. Board of Education (1947), which applied the Establishment Clause to the '
        'states and described a wall between church and state. Lemon v. Kurtzman (1971) gathered earlier cases into a '
        'three-part test of purpose, effect and entanglement, and Justice O\'Connor\'s concurrence in Lynch v. Donnelly '
        '(1984) recast the question as whether government endorses religion. The Court often set Lemon aside and looked '
        'to history instead, for legislative prayer and for long-standing monuments. Kennedy v. Bremerton School '
        'District (2022) said the Court had long ago abandoned Lemon and the endorsement test; the clause is now read by '
        'reference to historical practices and understandings, and coercion remains forbidden.',
    now='Historical practices and understandings. Courts ask whether a practice fits the historical understanding of the '
        'Establishment Clause, as legislative prayer did in Town of Greece, and government may not coerce anyone to '
        'support or take part in religion. Lemon\'s purpose, effect and entanglement test and the endorsement test are no '
        'longer applied.',
    steps=[
        S('wall', '1947', 'A wall of separation (Everson)', 'origin',
          'Everson applied the clause to the states and described it in broad terms: no aid to religion and a high wall '
          'between church and state. It still upheld New Jersey\'s reimbursement of bus fares for children at religious '
          'schools. Later Justices disputed the wall metaphor.',
          cases=[EVERSON],
          quotes=[Q(EVERSON, 'Neither a state nor the Federal Government can set up a church. Neither can pass laws which aid '
                             'one religion, aid all religions, or prefer one religion over another.'),
                  Q(WALLACE, 'The “wall of separation between church and State” is a metaphor based on bad history, a metaphor '
                             'which has proved useless as a guide to judging.', 'dissent:Rehnquist')]),
        S('lemon', '1971 to 2022', 'Purpose, effect and entanglement (Lemon)', 'abandoned',
          'Lemon struck down Rhode Island and Pennsylvania programs that paid part of the cost of teaching secular '
          'subjects in religious schools. It drew three tests from earlier cases: a secular legislative purpose, a primary '
          'effect that neither advances nor inhibits religion, and no excessive government entanglement with religion. '
          'Lower courts applied it for decades, and the Court relied on its purpose prong as late as McCreary County '
          '(2005), though it often declined to use the test.',
          cases=[LEMON, MCCREARY],
          quotes=[Q(LEMON, 'the statute must have a secular legislative purpose; second, its principal or primary effect must '
                           'be one that neither advances nor inhibits religion, Board of Education v. Allen, 392 U. S. 236, 243 '
                           '(1968); finally, the statute must not foster “an excessive government entanglement with religion.”'),
                  Q(LYNCH, 'we have repeatedly emphasized our unwillingness to be confined to any single test or criterion in '
                           'this sensitive area.')],
          by='history'),
        S('endorsement', '1984 to 2022', 'The endorsement test (Justice O\'Connor)', 'abandoned',
          'Concurring in Lynch v. Donnelly, which upheld a city\'s Christmas display that included a crèche, Justice '
          'O\'Connor proposed asking whether government conveys a message that it endorses or disapproves of religion. A '
          'majority later used this approach, notably for holiday displays in County of Allegheny (1989).',
          cases=[LYNCH, ALLEGHENY],
          quotes=[Q(LYNCH, 'Endorsement sends a message to nonadherents that they are outsiders, not full members of the '
                           'political community, and an accompanying message to adherents that they are insiders, favored '
                           'members of the political community.', 'concurrence:O’Connor')],
          by='history'),
        S('practices', '1983 to 2019', 'History for prayer and monuments', 'foundation',
          'In some settings the Court upheld long-standing practices by looking to history rather than Lemon: prayer '
          'opening a legislative session in Marsh v. Chambers (1983) and Town of Greece v. Galloway (2014), a Ten '
          'Commandments monument on the Texas Capitol grounds in Van Orden v. Perry (2005), and a World War I memorial '
          'cross in American Legion v. American Humanist Association (2019). Kennedy made this approach the general rule.',
          cases=[MARSH, VAN_ORDEN, GREECE, AM_LEGION],
          quotes=[Q(VAN_ORDEN, 'Whatever may be the fate of the Lemon test in the larger scheme of Establishment Clause '
                               'jurisprudence, we think it not useful in dealing with the sort of passive monument that Texas '
                               'has erected on its Capitol grounds.', 'plurality:Rehnquist'),
                  Q(GREECE, 'the Establishment Clause must be interpreted "by reference to historical practices and '
                            'understandings."'),
                  Q(AM_LEGION, 'The passage of time gives rise to a strong presumption of constitutionality.')]),
        S('history', '2022', 'Historical practices and understandings (Kennedy)', 'current',
          'Kennedy held that a school district violated a football coach\'s free speech and free exercise rights when it '
          'disciplined him for praying at midfield after games. The Court rejected the district\'s argument that the '
          'Establishment Clause required it to act, saying it had long ago abandoned Lemon and the endorsement test. In '
          'their place courts look to historical practices and understandings, and government may still not coerce '
          'religious exercise.',
          cases=[KENNEDY],
          quotes=[Q(KENNEDY, 'this Court long ago abandoned Lemon and its endorsement test offshoot'),
                  Q(KENNEDY, 'In place of Lemon and the endorsement test, this Court has instructed that the Establishment '
                             'Clause must be interpreted by “‘reference to historical practices and understandings.’”'),
                  Q(KENNEDY, 'This decision does a disservice to schools and the young citizens they serve, as well as to our '
                             'Nation’s longstanding commitment to the separation of church and state.', 'dissent:Sotomayor')]),
    ],
    open=[
        O('What counts as coercion?',
          'Kennedy kept coercion as a limit but did not define it. Earlier cases found it in social pressure on students at '
          'school events; Town of Greece found none in prayer before a town board meeting attended by adults.',
          [P('Social pressure can coerce, at least for students',
             'Students at school events may feel pressed to take part, so official prayer there can coerce even if '
             'attendance is voluntary.',
             [Q(SANTA_FE, 'the delivery of a pregame prayer has the improper effect of coercing those present to participate '
                          'in an act of religious worship.')]),
           P('Offense is not coercion',
             'Adults who hear a prayer they disagree with are not coerced; the question is whether people are pressed to '
             'participate.',
             [Q(GREECE, 'Offense, however, does not equate to coercion.')]),
           P('Only legal coercion',
             'Justice Thomas would limit the clause to the legal compulsion that marked historical establishments, such as '
             'mandatory attendance or taxes for a church.',
             [Q(VAN_ORDEN, 'Much, if not all, of this would be avoided if the Court would return to the views of the Framers '
                           'and adopt coercion as the touchstone for our Establishment Clause inquiry.', 'concurrence:Thomas')])]),
        O('A test from history, a principle of neutrality, or case-by-case judgment?',
          'Kennedy chose history, but how to apply it outside prayer and monuments, such as to new practices or to aid '
          'programs, is still being worked out. Earlier opinions offered other approaches.',
          [P('History and tradition',
             'Practices the Founders accepted, and those like them, are permitted.',
             [Q(GREECE, 'the Establishment Clause must be interpreted "by reference to historical practices and '
                        'understandings."')]),
           P('Neutrality',
             'Government must be neutral between religions and between religion and nonreligion.',
             [Q(MCCREARY, 'The touchstone for our analysis is the principle that the “First Amendment mandates governmental '
                          'neutrality between religion and religion, and between religion and nonreligion.”')]),
           P('Legal judgment in hard cases',
             'Justice Breyer saw no single test that could decide borderline cases.',
             [Q(VAN_ORDEN, 'I see no test-related substitute for the exercise of legal judgment.', 'concurrence:Breyer')])]),
    ])

SHERBERT, SMITH, LUKUMI, BOERNE = '1962/526', '1989/88-1213', '1992/91-948', '1996/95-2074'
YODER, FULTON, MAHMOUD = '1971/70-110', '2020/19-123', '2024/24-297'

E['free-exercise'] = dict(
    arc='Sherbert v. Verner (1963) and Wisconsin v. Yoder (1972) required the government to justify a substantial burden '
        'on religious exercise with a compelling interest. Employment Division v. Smith (1990) held that a neutral, '
        'generally applicable law needs no such justification, even when it burdens a religious practice. Congress '
        'answered with the Religious Freedom Restoration Act, which City of Boerne v. Flores (1997) held could not bind '
        'the states. Church of Lukumi Babalu Aye (1993) confirmed that laws that are not neutral or not generally '
        'applicable must survive strict scrutiny. Fulton v. City of Philadelphia (2021) ruled for a Catholic foster agency '
        'without revisiting Smith, and several Justices have asked for it to be reconsidered.',
    now='Smith, with exceptions. A neutral and generally applicable law is valid even if it burdens religious practice. A '
        'law that is not neutral or not generally applicable, for example one with a system of individualized exemptions, '
        'must survive strict scrutiny. Federal action is also subject to the Religious Freedom Restoration Act, a statute.',
    steps=[
        S('compelling', '1963 to 1990', 'A compelling interest for substantial burdens (Sherbert, Yoder)', 'replaced',
          'Sherbert held that South Carolina could not deny unemployment benefits to a Seventh-day Adventist who would not '
          'work on Saturday unless a compelling state interest justified the burden. Yoder applied the same reasoning to '
          'exempt Amish families from compulsory schooling past the eighth grade.',
          cases=[SHERBERT, YODER],
          quotes=[Q(SHERBERT, 'It is basic that no showing merely of a rational relationship to some colorable state interest '
                              'would suffice')],
          by='smith'),
        S('smith', '1990', 'Neutral and generally applicable laws (Smith)', 'current',
          'Smith upheld Oregon\'s denial of unemployment benefits to two men fired for using peyote in a Native American '
          'Church ceremony. The Court held that the Free Exercise Clause does not excuse anyone from a valid, neutral law '
          'of general applicability, and it confined Sherbert\'s compelling-interest test to unemployment cases and laws '
          'combined with other rights.',
          cases=[SMITH],
          quotes=[Q(SMITH, 'the right of free exercise does not relieve an individual of the obligation to comply with a '
                           '“valid and neutral law of general applicability on the ground that the law proscribes (or '
                           'prescribes) conduct that his religion prescribes (or proscribes).”'),
                  Q(SMITH, 'we cannot afford the luxury of deeming presumptively invalid, as applied to the religious objector, '
                           'every regulation of conduct that does not protect an interest of the highest order.')]),
        S('lukumi', '1993', 'Strict scrutiny for laws that are not neutral or general (Lukumi)', 'current',
          'Lukumi struck down a city\'s ordinances against animal sacrifice that were drafted to reach the Santeria '
          'religion\'s rituals while sparing comparable secular killings. A law that targets religion, or that is not '
          'generally applicable, must survive the most rigorous scrutiny.',
          cases=[LUKUMI],
          quotes=[Q(LUKUMI, 'A law burdening religious practice that is not neutral or not of general application must '
                            'undergo the most rigorous of scrutiny.')]),
        S('rfra', '1993 to 1997', 'A statutory restoration, and its limit (RFRA, Boerne)', 'narrowed',
          'Congress passed the Religious Freedom Restoration Act in 1993 to restore the compelling-interest test by statute. '
          'Boerne held that Congress went beyond its power under the Fourteenth Amendment in applying the act to the '
          'states. It still governs the federal government.',
          cases=[BOERNE],
          quotes=[Q(BOERNE, 'Broad as the power of Congress is under the Enforcement Clause of the Fourteenth Amendment, RFRA '
                            'contradicts vital principles necessary to maintain separation of powers and the federal balance.')]),
        S('fulton', '2021', 'Individualized exemptions, with Smith left standing (Fulton)', 'current',
          'Fulton held that Philadelphia could not stop contracting with Catholic Social Services for foster care because '
          'the agency would not certify same-sex couples. The city\'s contract allowed exemptions at an official\'s '
          'discretion, so the rule was not generally applicable and failed strict scrutiny. The Court did not decide '
          'whether to overrule Smith.',
          cases=[FULTON],
          quotes=[Q(FULTON, 'A law is not generally applicable if it “invite[s]” the government to consider the particular '
                            'reasons for a person’s conduct by providing “‘a mechanism for individualized exemptions.’”')]),
        S('applied', '2025', 'Later decisions', 'applied',
          'Mahmoud v. Taylor (2025) concerned parents who sought to opt their children out of public-school lessons that '
          'used certain storybooks. Its holding is shown as the site\'s case summary gives it; its reasoning is not '
          'summarized here, because its opinion text could not be read when this page was built.',
          cases=[MAHMOUD]),
    ],
    open=[
        O('Should Smith be overruled, and what would replace it?',
          'In Fulton three Justices called for overruling Smith; two others agreed that its reasoning is doubtful but '
          'asked what test would take its place.',
          [P('Keep Smith',
             'Requiring a compelling interest for every burdened religious practice would invite exemptions from almost any '
             'law; accommodation is left to the political process.',
             [Q(SMITH, 'that unavoidable consequence of democratic government must be preferred to a system in which each '
                       'conscience is a law unto itself')]),
           P('Return to the compelling-interest test',
             'Justice O\'Connor in Smith, and Justices Alito, Thomas and Gorsuch in Fulton, would require a compelling '
             'interest whenever a law substantially burdens religious exercise.',
             [Q(SMITH, 'The compelling interest test effectuates the First Amendment’s command that religious liberty is an '
                       'independent liberty, that it occupies a preferred position', 'concurrence:O’Connor')]),
           P('Doubt Smith, but settle the replacement first',
             'Justice Barrett, joined by Justice Kavanaugh, found the arguments against Smith strong but was not ready to '
             'swap it for a strict-scrutiny rule for every case.',
             [Q(FULTON, 'In my view, the textual and structural arguments against Smith are more compelling.',
                'concurrence:Barrett')])]),
    ])


# ---- Added Dec 19, 2026 (second round): nine more doctrines, chosen among the site's most-litigated doctrines whose
# governing test the Court has replaced at least once. Picks and summaries by Claude; the page labels every summary AI.

GIBBONS, KNIGHT, HAMMER, SCHECHTER = '1789-1850/22us1', '1850-1900/156us1', '1900-1940/247us251', '1900-1940/295us495'
CARTER_COAL, JONES_LAUGHLIN, DARBY, WICKARD = '1900-1940/298us238', '1900-1940/301us1', '1940-1955/312us100', '1940-1955/317us111'
HEART_ATL, LOPEZ, MORRISON, RAICH, NFIB = '1964/515', '1994/93-1260', '1999/99-5', '2004/03-1454', '2011/11-393'

E['commerce-clause'] = dict(
    arc='Gibbons v. Ogden (1824) read "commerce among the several States" broadly, but from the 1890s to 1936 the Court '
        'drew lines that kept Congress out of manufacturing, mining and other local activity: production was not '
        'commerce, and only "direct" effects on interstate commerce could be reached. In 1937 NLRB v. Jones & Laughlin '
        'Steel turned to whether an activity has a close and substantial relation to interstate commerce, and Wickard v. '
        'Filburn (1942) let Congress add up the effects of many small acts. For more than fifty years no federal statute '
        'fell under the Commerce Clause. United States v. Lopez (1995) and United States v. Morrison (2000) set limits: '
        'the activity must be economic for its effects to be aggregated. NFIB v. Sebelius (2012) added that Congress may '
        'regulate commercial activity but may not compel people to engage in it.',
    now='Congress may regulate the channels of interstate commerce, its instrumentalities and the persons and things in '
        'it, and activities that substantially affect it (Lopez). Economic activity may be judged in the aggregate, and '
        'local activity may be reached as part of a broader regulatory scheme (Wickard, Raich). Noneconomic activity, '
        'such as gun possession near a school or gender-motivated violence, may not be reached on a chain of inferences, '
        'and five Justices in NFIB concluded that the power does not extend to compelling people to buy a product.',
    steps=[
        S('categories', '1895 to 1937', 'Commerce, not production; direct, not indirect effects (E. C. Knight to Carter Coal)',
          'replaced',
          'United States v. E. C. Knight (1895) held that the Sherman Act did not reach a monopoly of sugar refining, '
          'because manufacturing comes before commerce. Hammer v. Dagenhart (1918) struck down a federal ban on '
          'shipping goods made with child labor. Schechter Poultry (1935) and Carter Coal (1936) struck down New Deal '
          'statutes on the ground that the regulated activity affected interstate commerce only indirectly.',
          cases=[KNIGHT, HAMMER, SCHECHTER, CARTER_COAL],
          quotes=[Q(KNIGHT, 'Commerce succeeds to manufacture, and is not a part of it.'),
                  Q(SCHECHTER, 'the distinction between direct and indirect effects of intrastate transactions upon '
                               'interstate commerce must be recognized as a fundamental one, essential to the maintenance of '
                               'our constitutional system.')],
          by='substantial'),
        S('substantial', '1937 to 1995', 'Substantial effects, added up (Jones & Laughlin, Darby, Wickard)', 'foundation',
          'Jones & Laughlin upheld the National Labor Relations Act as applied to a steel maker, asking whether labor '
          'disputes in its plants had a close and substantial relation to interstate commerce. Darby (1941) upheld the '
          'Fair Labor Standards Act and overruled Hammer. Wickard (1942) held that a farmer\'s wheat grown for use on his '
          'own farm could be regulated, because such wheat, taken together with all like it, substantially affected the '
          'national market. Heart of Atlanta Motel (1964) relied on the same power for the Civil Rights Act\'s ban on '
          'discrimination in public accommodations. Lopez and Raich still build on these cases.',
          cases=[JONES_LAUGHLIN, DARBY, WICKARD, HEART_ATL],
          quotes=[Q(JONES_LAUGHLIN, 'Although activities may be intrastate in character when separately considered, if they '
                                    'have such a close and substantial relation to interstate commerce that their control is '
                                    'essential or appropriate to protect that commerce from burdens and obstructions, Congress '
                                    'cannot be denied the power to exercise that control.'),
                  Q(WICKARD, 'even if appellee’s activity be local and though it may not be regarded as commerce, it may '
                             'still, whatever its nature, be reached by Congress if it exerts a substantial economic effect on '
                             'interstate commerce')]),
        S('lopez', '1995 to today', 'Three categories, and a limit for noneconomic activity (Lopez, Morrison)', 'current',
          'Lopez struck down the Gun-Free School Zones Act, the first federal statute held to exceed the commerce power '
          'since 1937. The Court sorted the power into three categories and held that possessing a gun near a school is '
          'not economic activity that substantially affects interstate commerce. Morrison (2000) applied the same reasoning '
          'to the civil remedy in the Violence Against Women Act.',
          cases=[LOPEZ, MORRISON],
          quotes=[Q(LOPEZ, 'We conclude, consistent with the great weight of our case law, that the proper test requires an '
                           'analysis of whether the regulated activity “substantially affects” interstate commerce.'),
                  Q(LOPEZ, 'To uphold the Government’s contentions here, we would have to pile inference upon inference in a '
                           'manner that would bid fair to convert congressional authority under the Commerce Clause to a '
                           'general police power of the sort retained by the States.')]),
        S('raich', '2005', 'Local activity inside a national scheme (Raich)', 'current',
          'Gonzales v. Raich upheld the federal ban on marijuana as applied to plants grown at home for medical use allowed '
          'by California law. Growing and using marijuana is part of a class of economic activity, the national market '
          'in a commodity, that Congress may regulate as a whole.',
          cases=[RAICH],
          quotes=[Q(RAICH, 'Our case law firmly establishes Congress’ power to regulate purely local activities that are '
                           'part of an economic “class of activities” that have a substantial effect on interstate commerce.')]),
        S('nfib', '2012', 'Regulating activity, not compelling it (NFIB v. Sebelius)', 'current',
          'In NFIB v. Sebelius, Chief Justice Roberts concluded that the Affordable Care Act\'s individual mandate could '
          'not be upheld under the Commerce Clause, because it compelled people to buy insurance rather than regulating '
          'something they were already doing; four dissenting Justices reached the same conclusion. The mandate was '
          'upheld as a tax.',
          cases=[NFIB],
          quotes=[Q(NFIB, 'The power to regulate commerce presupposes the existence of commercial activity to be regulated.',
                    'own:Chief Justice Roberts:Chief Justice Roberts')]),
    ],
    open=[
        O('Should the substantial-effects test remain?',
          'Lopez kept the substantial-effects test and added limits. Justice Thomas has argued that the test departs from '
          'the original meaning of "commerce," while the Lopez dissenters would have upheld any law Congress could '
          'rationally think affects commerce.',
          [P('Keep the test, with limits',
             'The Lopez majority kept the modern cases but refused to let the commerce power become a general police power.',
             [Q(LOPEZ, 'The Constitution creates a Federal Government of enumerated powers.')]),
           P('Return to the original meaning',
             'Justice Thomas would read "commerce" as trade and exchange, and would reconsider the substantial-effects test.',
             [Q(LOPEZ, 'our case law has drifted far from the original understanding of the Commerce Clause',
                'concurrence:Thomas')]),
           P('Defer to Congress',
             'Justice Breyer, for four Justices, would ask only whether Congress could have had a rational basis for finding '
             'a significant effect on interstate commerce.',
             [Q(LOPEZ, 'the specific question before us, as the Court recognizes, is not whether the “regulated activity '
                       'sufficiently affected interstate commerce,” but, rather, whether Congress could have had “a rational '
                       'basis” for so concluding.', 'dissent:Breyer')])]),
    ])

SCHENCK, ABRAMS, GITLOW, WHITNEY = '1900-1940/249us47', '1900-1940/250us616', '1900-1940/268us652', '1900-1940/274us357'
DENNIS, YATES, BRANDENBURG, HESS = '1940-1955/341us494', '1956/6', '1968/492', '1973/73-5290'
HLP, COUNTERMAN = '2009/08-1498', '2022/22-138'

E['incitement'] = dict(
    arc='The Court first took up speech urging law-breaking in prosecutions under the Espionage Act of 1917. Schenck v. '
        'United States (1919) asked whether words create a "clear and present danger" of harms Congress may prevent, '
        'but in the 1920s Gitlow v. New York and Whitney v. California upheld convictions for advocacy that merely tended '
        'toward unlawful action, over the dissents and concurrences of Justices Holmes and Brandeis. Dennis v. United '
        'States (1951) upheld the convictions of Communist Party leaders by weighing the gravity of the evil against its '
        'improbability. Brandenburg v. Ohio (1969) overruled Whitney and set the test still used: advocacy may be punished '
        'only when it is directed to inciting imminent lawless action and is likely to produce it.',
    now='Brandenburg. The government may not punish advocacy of force or law-breaking unless the speech is directed to '
        'inciting or producing imminent lawless action and is likely to incite or produce it. Abstract teaching of '
        'doctrine, and advocacy of illegal action at some indefinite future time, are protected.',
    steps=[
        S('clear-present', '1919', 'Clear and present danger (Schenck)', 'replaced',
          'Schenck upheld the conviction of Socialist Party officials for mailing leaflets that urged resistance to the '
          'draft. Justice Holmes wrote that the character of every act depends on the circumstances in which it is done. '
          'Later that year, dissenting in Abrams, he argued for a stricter version of the test.',
          cases=[SCHENCK, ABRAMS],
          quotes=[Q(SCHENCK, 'The question in every case is whether the words used are used in such circumstances and are of '
                             'such a nature as to. create a clear and present danger that they will bring about the substantive '
                             'evils that Congress has a right to prevent.')],
          by='brandenburg'),
        S('bad-tendency', '1925 to 1927', 'Bad tendency (Gitlow, Whitney)', 'abandoned',
          'Gitlow upheld a conviction under New York\'s criminal anarchy law for publishing a manifesto, deferring to the '
          'legislature\'s judgment that such advocacy was dangerous. Whitney upheld a conviction for helping to organize '
          'the Communist Labor Party in California. Justice Brandeis concurred in Whitney only because the defendant had not '
          'raised the right objection, and his opinion became the basis of the later law.',
          cases=[GITLOW, WHITNEY],
          quotes=[Q(GITLOW, 'A single revolutionary spark may kindle a fire that, smouldering for a time, may burst into a '
                            'sweeping and destructive conflagration.'),
                  Q(WHITNEY, 'Only an emergency can justify repression. Such must be the rule if authority is to be reconciled '
                             'with freedom.',
                    'concurrence:Brandeis')],
          by='brandenburg'),
        S('gravity', '1951 to 1969', 'Gravity of the evil, discounted by its improbability (Dennis)', 'replaced',
          'Dennis upheld the Smith Act convictions of leaders of the Communist Party for conspiring to advocate the '
          'overthrow of the government. Chief Justice Vinson, for a plurality, adopted Judge Learned Hand\'s reading of '
          'clear and present danger. Yates v. United States (1957) narrowed the Smith Act to advocacy of action, not of '
          'abstract doctrine.',
          cases=[DENNIS, YATES],
          quotes=[Q(DENNIS, 'In each case [courts] must ask whether the gravity of the ‘evil,’ discounted by its improbability, '
                            'justifies such invasion of free speech as is necessary to avoid the danger.',
                    'plurality:Vinson')],
          by='brandenburg'),
        S('brandenburg', '1969 to today', 'Incitement to imminent lawless action (Brandenburg)', 'current',
          'Brandenburg reversed the conviction of a Ku Klux Klan leader under Ohio\'s criminal syndicalism law and overruled '
          'Whitney. Hess v. Indiana (1973) applied the imminence requirement to a protester\'s shout, during a campus '
          'demonstration, about taking the street later.',
          cases=[BRANDENBURG, HESS],
          quotes=[Q(BRANDENBURG, 'the constitutional guarantees of free speech and free press do not permit a State to forbid or '
                                 'proscribe advocacy of the use of force or of law violation except where such advocacy is '
                                 'directed to inciting or producing imminent lawless action and is likely to incite or produce '
                                 'such action.')]),
        S('applied', '2010 to 2023', 'Neighboring lines: material support and true threats', 'applied',
          'Holder v. Humanitarian Law Project (2010) upheld a ban on material support to foreign terrorist groups as applied '
          'to training and advice given in coordination with them, without applying Brandenburg. Counterman v. Colorado '
          '(2023) held that a conviction for true threats requires proof that the speaker was at least reckless about how '
          'the words would be taken.',
          cases=[HLP, COUNTERMAN],
          quotes=[Q(COUNTERMAN, 'The State must show that the defendant consciously disregarded a substantial risk that his '
                                'communications would be viewed as threatening violence.')]),
    ],
    open=[
        O('How far does Brandenburg reach speech coordinated with dangerous groups?',
          'Humanitarian Law Project upheld a ban on some speech to foreign terrorist groups without asking whether it '
          'incited imminent lawless action. The dissent would have required the government to show more.',
          [P('Deference on national security',
             'The majority held that Congress may bar expert advice and training given to such groups, even for lawful ends, '
             'because the support frees up other resources and lends legitimacy.',
             [Q(HLP, 'We conclude that the material-support statute is constitutional as applied to the particular activities '
                     'plaintiffs have told us they wish to pursue.')]),
           P('Speech protections apply in full',
             'Justice Breyer, for three Justices, would have read the statute not to reach this speech unless the speakers '
             'knew or intended that it would help the groups\' violence.',
             [Q(HLP, 'I cannot agree with the Court’s conclusion that the Constitution permits the Government to prosecute the '
                     'plaintiffs criminally for engaging in coordinated teaching and advocacy furthering the designated '
                     'organizations’ lawful political objectives.', 'dissent:Breyer')])]),
    ])

OLMSTEAD, KATZ, SMITH_MD, MILLER_BANK = '1900-1940/277us438', '1967/35', '1978/78-5374', '1975/74-1179'
KYLLO, JONES, JARDINES, CARPENTER = '2000/99-8508', '2011/10-1259', '2012/11-564', '2017/16-402'

E['fourth-amendment'] = dict(
    arc='What counts as a "search" has changed twice. Olmstead v. United States (1928) held that wiretapping was no search, '
        'because officers did not enter the defendant\'s property. Katz v. United States (1967) rejected that view and, '
        'through Justice Harlan\'s concurrence, gave the test of a reasonable expectation of privacy. In the 1970s the '
        'Court held that people have no such expectation in information they give to others, such as bank records and '
        'dialed telephone numbers. United States v. Jones (2012) revived the property test alongside Katz, and Carpenter v. '
        'United States (2018) refused to apply the third-party rule to a week of cell-site location records.',
    now='Two tests, either of which is enough. Government action is a search if it physically intrudes on a person\'s '
        'property to gather information (Jones, Jardines), or if it violates an expectation of privacy that society '
        'recognizes as reasonable (Katz). Information given to third parties is generally unprotected, but Carpenter '
        'held that a warrant is required for historical cell-site location records.',
    steps=[
        S('trespass', '1928 to 1967', 'Physical trespass (Olmstead)', 'replaced',
          'Olmstead held that tapping telephone wires outside the defendants\' homes and offices was not a search, because '
          'there was no entry and nothing tangible was seized. Justice Brandeis dissented, arguing that the Amendment '
          'protects privacy against new means of intrusion.',
          cases=[OLMSTEAD],
          quotes=[Q(OLMSTEAD, 'There was no searching. There was no seizure.'),
                  Q(OLMSTEAD, 'the right to be let alone—the most comprehensive of rights', 'dissent:Brandeis')],
          by='katz'),
        S('katz', '1967 to today', 'A reasonable expectation of privacy (Katz)', 'foundation',
          'Katz held that FBI agents searched a man by recording his calls with a device attached to the outside of a public '
          'phone booth. The Court said the Amendment protects people, not places. Justice Harlan\'s concurrence stated the '
          'two-part test that later cases adopted.',
          cases=[KATZ],
          quotes=[Q(KATZ, 'the Fourth Amendment protects people, not places.'),
                  Q(KATZ, 'there is a twofold requirement, first that a person have exhibited an actual (subjective) '
                          'expectation of privacy and, second, that the expectation be one that society is prepared to '
                          'recognize as “reasonable.”', 'concurrence:Harlan')]),
        S('third-party', '1976 to 2018', 'Information shared with others (Miller, Smith v. Maryland)', 'narrowed',
          'United States v. Miller (1976) held that a depositor has no reasonable expectation of privacy in bank records, '
          'and Smith v. Maryland (1979) said the same of the numbers a person dials, which the phone company records. '
          'Carpenter declined to extend these cases to cell-site location records.',
          cases=[MILLER_BANK, SMITH_MD],
          quotes=[Q(CARPENTER, 'We decline to extend Smith and Miller to cover these novel circumstances.')],
          by='carpenter'),
        S('technology', '2001', 'Technology aimed at the home (Kyllo)', 'current',
          'Kyllo held that using a thermal imager from the street to detect heat lamps inside a house was a search, because '
          'it revealed details of the home that could not otherwise be learned without entering.',
          cases=[KYLLO],
          quotes=[Q(KYLLO, 'obtaining by sense-enhancing technology any information regarding the interior of the home that '
                           'could not otherwise have been obtained without physical “intrusion into a constitutionally '
                           'protected area,”')]),
        S('property', '2012 to today', 'Property, restored beside Katz (Jones, Jardines)', 'current',
          'Jones held that attaching a GPS tracker to a car and tracking it for four weeks was a search because the '
          'government physically occupied private property to obtain information. Florida v. Jardines (2013) applied the '
          'same rule to a drug-sniffing dog brought to the front porch of a house.',
          cases=[JONES, JARDINES],
          quotes=[Q(JONES, 'The Government physically occupied private property for the purpose of obtaining information.')]),
        S('carpenter', '2018 to today', 'Digital location records (Carpenter)', 'current',
          'Carpenter held that the government needs a warrant to obtain seven days or more of a person\'s historical '
          'cell-site location records from a wireless carrier, because such records give a detailed picture of a person\'s '
          'movements over time.',
          cases=[CARPENTER],
          quotes=[Q(CARPENTER, 'an individual maintains a legitimate expectation of privacy in the record of his physical '
                               'movements as captured through CSLI.')]),
    ],
    open=[
        O('Privacy, property, or something else?',
          'Carpenter drew four dissents. Some of the Justices would keep the third-party rule; others would drop the Katz '
          'test and look to property law and the text.',
          [P('Reasonable expectations, updated for technology',
             'The majority applies Katz and asks what digital records reveal about a person\'s life.',
             [Q(CARPENTER, 'We decline to grant the state unrestricted access to a wireless carrier’s database of physical '
                           'location information.')]),
           P('Property and the text',
             'Justice Thomas would ask only whether the records are the defendant\'s own papers or effects, and would '
             'abandon the Katz test.',
             [Q(CARPENTER, 'The Katz test has no basis in the text or history of the Fourth Amendment.', 'dissent:Thomas')]),
           P('Positive law, with the third-party rule in doubt',
             'Justice Gorsuch doubted both Katz and the third-party rule, and would ask whether positive law gives a person '
             'a property interest in data held by others, which could protect more than the majority does.',
             [Q(CARPENTER, 'Katz’s problems start with the text and original understanding of the Fourth Amendment',
                'dissent:Gorsuch')])]),
    ])

LOCHNER, ADKINS, NEBBIA, WEST_COAST = '1900-1940/198us45', '1900-1940/261us525', '1900-1940/291us502', '1900-1940/300us379'
CAROLENE, LEE_OPTICAL, SKRUPA = '1900-1940/304us144', '1940-1955/348us483', '1962/111'

E['economic-liberty'] = dict(
    arc='From Lochner v. New York (1905) to the mid-1930s the Court read the Due Process Clause to protect a liberty of '
        'contract and struck down maximum-hour, minimum-wage and other economic laws it found unreasonable. Nebbia v. New '
        'York (1934) and West Coast Hotel v. Parrish (1937) abandoned that approach, and United States v. Carolene Products '
        '(1938) stated the deferential rule that replaced it. Williamson v. Lee Optical (1955) and Ferguson v. Skrupa (1963) '
        'confirmed that courts do not weigh the wisdom of economic regulation. The Court treats Lochner as repudiated. This '
        'map follows the due process line; the Contracts Clause cases are on the Material tab.',
    now='Rational basis. A law regulating business or economic activity is valid if it is rationally related to a '
        'legitimate government interest, and courts presume a reasonable basis for it even if the legislature gave none.',
    steps=[
        S('lochner', '1905 to 1937', 'Liberty of contract (Lochner, Adkins)', 'abandoned',
          'Lochner struck down a New York law limiting bakers\' hours to sixty a week as an unreasonable interference with '
          'the freedom of employers and employees to contract. Adkins v. Children\'s Hospital (1923) struck down a minimum '
          'wage for women in the District of Columbia. Justice Holmes\'s dissent in Lochner became the classic answer.',
          cases=[LOCHNER, ADKINS],
          quotes=[Q(LOCHNER, 'The general right to make a contract in relation to his business is part of the liberty of the '
                             'individual protected by the Fourteenth Amendment of the Federal Constitution.'),
                  Q(LOCHNER, 'The Fourteenth Amendment does not enact Mr. Herbert Spencer’s Social Statics.',
                    'dissent:Holmes')],
          by='rational'),
        S('rational', '1934 to today', 'Any rational basis (Nebbia, West Coast Hotel, Carolene Products)', 'current',
          'Nebbia upheld New York\'s minimum price for milk, holding that a state may adopt any economic policy that may '
          'reasonably be thought to promote the public welfare. West Coast Hotel (1937) upheld Washington\'s minimum wage '
          'for women and overruled Adkins. Carolene Products (1938) presumed that economic regulation rests on a rational '
          'basis; its footnote 4 suggested closer review for laws touching enumerated rights, the political process, or '
          'discrete and insular minorities.',
          cases=[NEBBIA, WEST_COAST, CAROLENE],
          quotes=[Q(NEBBIA, 'a state is free to adopt whatever economic policy may reasonably be deemed to promote public '
                            'welfare'),
                  Q(CAROLENE, 'legislation affecting ordinary commercial transactions is not to be pronounced '
                              'unconstitutional unless in the light of the facts made known or generally assumed it is of such a '
                              'character as to preclude the assumption that it rests upon some rational basis within the '
                              'knowledge and experience of the legislators.')]),
        S('deference', '1955 to today', 'No review of economic wisdom (Lee Optical, Skrupa)', 'current',
          'Lee Optical upheld an Oklahoma law that kept opticians from fitting lenses without a prescription, imagining '
          'reasons the legislature might have had. Ferguson v. Skrupa upheld a Kansas law limiting the business of debt '
          'adjusting to lawyers.',
          cases=[LEE_OPTICAL, SKRUPA],
          quotes=[Q(LEE_OPTICAL, 'The day is gone when this Court uses the Due Process Clause of the Fourteenth Amendment to strike '
                                 'down state laws, regulatory of business and industrial conditions, because they may be unwise, '
                                 'improvident, or out of harmony with a particular school of thought.'),
                  Q(SKRUPA, 'We refuse to sit as a “superlegislature to weigh the wisdom of legislation,”')]),
    ],
    open=[])

ROE, CASEY, CARHART, WWH = '1971/70-18', '1991/91-744', '2006/05-380', '2015/15-274'
JUNE_MED, DOBBS = '2019/18-1323', '2021/19-1392'

E['abortion'] = dict(
    arc='Roe v. Wade (1973) held that the right of privacy covers the decision whether to have an abortion and set a '
        'trimester framework for state regulation. Planned Parenthood v. Casey (1992) kept what it called Roe\'s essential '
        'holding but replaced the trimester framework with an "undue burden" standard. Dobbs v. Jackson Women\'s Health '
        'Organization (2022) overruled both cases, holding that the Constitution confers no right to abortion and returning '
        'the question to legislatures.',
    now='No federal constitutional right to abortion (Dobbs). Abortion laws are reviewed like other health and welfare laws: '
        'they are valid if there is a rational basis on which the legislature could have thought they would serve '
        'legitimate state interests.',
    steps=[
        S('roe', '1973 to 1992', 'A fundamental right and the trimester framework (Roe)', 'replaced',
          'Roe struck down a Texas law that banned abortion except to save the woman\'s life. It held that the right of '
          'privacy is broad enough to cover the decision and divided pregnancy into trimesters, allowing more regulation as '
          'pregnancy advances and allowing bans after viability with exceptions for life and health.',
          cases=[ROE],
          quotes=[Q(ROE, 'This right of privacy, whether it be founded in the Fourteenth Amendment’s concept of personal liberty '
                         'and restrictions upon state action, as we feel it is, or, as the District Court determined, in the '
                         'Ninth Amendment’s reservation of rights to the people, is broad enough to encompass a woman’s '
                         'decision whether or not to terminate her pregnancy.')],
          by='casey'),
        S('casey', '1992 to 2022', 'Undue burden (Casey)', 'replaced',
          'Casey reaffirmed a right to choose abortion before viability but rejected the trimester framework. The joint '
          'opinion of Justices O\'Connor, Kennedy and Souter allowed regulations that did not place a substantial obstacle in '
          'the woman\'s path. Whole Woman\'s Health v. Hellerstedt (2016) applied the standard to strike down Texas clinic '
          'rules, and June Medical (2020) struck down a similar Louisiana law.',
          cases=[CASEY, CARHART, WWH, JUNE_MED],
          quotes=[Q(CASEY, 'A finding of an undue burden is a shorthand for the conclusion that a state regulation has the '
                           'purpose or effect of placing a substantial obstacle in the path of a woman seeking an abortion of a '
                           'nonviable fetus.', 'plurality:Kennedy:O’Connor, Kennedy and Souter (joint opinion)')],
          by='dobbs'),
        S('dobbs', '2022 to today', 'No constitutional right; rational basis (Dobbs)', 'current',
          'Dobbs upheld Mississippi\'s ban on most abortions after fifteen weeks. It held that a right to abortion is not '
          'deeply rooted in the Nation\'s history and tradition or implicit in ordered liberty, overruled Roe and Casey, and '
          'held that abortion laws get rational-basis review. The Chief Justice concurred only in the judgment.',
          cases=[DOBBS],
          quotes=[Q(DOBBS, 'We therefore hold that the Constitution does not confer a right to abortion. Roe and Casey must be '
                           'overruled, and the authority to regulate abortion must be returned to the people and their elected '
                           'representatives.'),
                  Q(DOBBS, 'A law regulating abortion, like other health and welfare laws, is entitled to a “strong presumption '
                           'of validity.”')]),
    ],
    open=[
        O('What does Dobbs mean for other rights?',
          'Dobbs relied on the history-and-tradition test for unenumerated rights. The opinions disagree about whether its '
          'reasoning reaches contraception, intimacy and marriage.',
          [P('Abortion is different',
             'The majority said that abortion is unique because it destroys what the law calls potential life, and that its '
             'decision casts no doubt on other precedents.',
             [Q(DOBBS, 'Nothing in this opinion should be understood to cast doubt on precedents that do not concern abortion.')]),
           P('Reconsider substantive due process',
             'Justice Thomas, concurring, would reconsider all of the Court\'s substantive due process precedents.',
             [Q(DOBBS, 'in future cases, we should reconsider all of this Court’s substantive due process precedents, including '
                       'Griswold, Lawrence, and Obergefell.', 'concurrence:Thomas')]),
           P('Other rights are at risk',
             'The joint dissent argued that the majority\'s reasoning cannot be confined to abortion.',
             [Q(DOBBS, 'Either the mass of the majority’s opinion is hypocrisy, or additional constitutional rights are under '
                       'threat.', 'dissent:Breyer:Breyer, Sotomayor and Kagan')])]),
    ])

BRADWELL, GOESAERT, REED, FRONTIERO = '1850-1900/83us130', '1940-1955/335us464', '1971/70-4', '1972/71-1694'
CRAIG, HOGAN, VMI, MORALES_SANTANA, SKRMETTI = '1976/75-628', '1981/81-406', '1995/94-1941', '2016/15-1191', '2024/23-477'

E['sex-discrimination'] = dict(
    arc='For a century the Court upheld laws that treated women differently, from Bradwell v. Illinois (1873), which let a '
        'state bar women from practicing law, to Goesaert v. Cleary (1948), which upheld a ban on most women working as '
        'bartenders. Reed v. Reed (1971) was the first case to strike down a sex-based law under the Equal Protection '
        'Clause. Frontiero v. Richardson (1973) came one vote short of making sex a suspect class. Craig v. Boren (1976) set '
        'the intermediate standard still applied, and United States v. Virginia (1996) required an "exceedingly '
        'persuasive justification."',
    now='Intermediate scrutiny. A law that classifies by sex must serve important governmental objectives, and the means '
        'must be substantially related to them (Craig). The government must show an exceedingly persuasive justification, '
        'which may not rest on overbroad generalizations about men and women (VMI).',
    steps=[
        S('deference', '1873 to 1971', 'Deference to separate spheres (Bradwell, Goesaert)', 'abandoned',
          'Bradwell upheld Illinois\'s refusal to admit Myra Bradwell to the bar; a concurrence spoke of women\'s '
          '"paramount destiny" as wives and mothers. Goesaert upheld a Michigan law barring most women from bartending. '
          'Laws like these were upheld under the most lenient review.',
          cases=[BRADWELL, GOESAERT],
          quotes=[Q(FRONTIERO, 'There can be no doubt that our Nation has had a long and unfortunate history of sex '
                               'discrimination.', 'plurality:Brennan')],
          by='craig'),
        S('reed', '1971', 'Arbitrary preferences fail (Reed)', 'foundation',
          'Reed struck down an Idaho law preferring men over women as administrators of estates. The Court said it applied '
          'ordinary review but found the preference arbitrary.',
          cases=[REED],
          quotes=[Q(REED, 'merely to accomplish the elimination of hearings on the merits, is to make the very kind of arbitrary '
                          'legislative choice forbidden by the Equal Protection Clause of the Fourteenth Amendment')]),
        S('frontiero', '1973', 'Strict scrutiny, one vote short (Frontiero)', 'rejected',
          'Frontiero struck down military benefit rules that presumed wives, but not husbands, were dependents. Four '
          'Justices would have treated sex like race; three concurring Justices declined to go that far while the Equal '
          'Rights Amendment was before the states.',
          cases=[FRONTIERO],
          quotes=[Q(FRONTIERO, 'classifications based upon sex, like classifications based upon race, alienage, or national '
                               'origin, are inherently suspect, and must therefore be subjected to strict judicial scrutiny.',
                    'plurality:Brennan')],
          by='craig'),
        S('craig', '1976 to today', 'Intermediate scrutiny (Craig v. Boren)', 'foundation',
          'Craig struck down an Oklahoma law that let women buy 3.2 percent beer at eighteen but men only at twenty-one. '
          'Mississippi University for Women v. Hogan (1982) applied the standard to a women-only nursing school.',
          cases=[CRAIG, HOGAN],
          quotes=[Q(CRAIG, 'To withstand constitutional challenge, previous cases establish that classifications by gender must '
                           'serve important governmental objectives and must be substantially related to achievement of '
                           'those objectives.')]),
        S('vmi', '1996 to today', 'An exceedingly persuasive justification (United States v. Virginia)', 'current',
          'United States v. Virginia held that the Virginia Military Institute could not exclude women, and that a separate '
          'program at another college was not an adequate remedy. Sessions v. Morales-Santana (2017) applied the standard '
          'to a citizenship rule that treated unwed mothers and fathers differently.',
          cases=[VMI, MORALES_SANTANA],
          quotes=[Q(VMI, 'Parties who seek to defend gender-based government action must demonstrate an “exceedingly '
                         'persuasive justification” for that action.')]),
        S('applied', '2025', 'Later decisions', 'applied',
          'United States v. Skrmetti (2025) concerned a Tennessee law on medical treatments for transgender minors. Its '
          'holding is shown as the site\'s case summary gives it; its reasoning is not summarized here.',
          cases=[SKRMETTI]),
    ],
    open=[
        O('Has "exceedingly persuasive justification" changed the test?',
          'VMI restated intermediate scrutiny in stronger words. Justice Scalia argued that the Court had in effect moved '
          'toward strict scrutiny; Chief Justice Rehnquist concurred in the judgment but would have kept the familiar '
          'wording of the Craig test.',
          [P('A demanding form of intermediate scrutiny',
             'The majority said the justification must be genuine, not invented after the fact, and must not rely on '
             'generalizations about the sexes.',
             [Q(VMI, 'The justification must be genuine, not hypothesized or invented post hoc in response to litigation.')]),
           P('The Court changed the standard',
             'Justice Scalia, dissenting, argued that the majority\'s wording departed from the settled test.',
             [Q(VMI, 'It drastically revises our established standards for reviewing sex-based classifications.',
                'dissent:Scalia')])]),
    ])

BAKKE, CROSON, ADARAND, GRUTTER, GRATZ = '1979/76-811', '1988/87-998', '1994/93-1841', '2002/02-241', '2002/02-516'
FISHER1, FISHER2, SFFA = '2012/11-345', '2015/14-981', '2022/20-1199'

E['affirmative-action'] = dict(
    arc='Regents of the University of California v. Bakke (1978) struck down a medical school\'s set-aside of seats for '
        'minority applicants, but Justice Powell\'s controlling opinion allowed race to be considered as one factor to '
        'obtain a diverse student body. City of Richmond v. Croson (1989) and Adarand Constructors v. Peña (1995) held that '
        'every racial classification, including one meant to help minorities, gets strict scrutiny. Grutter v. Bollinger '
        '(2003) held that student-body diversity is a compelling interest. Students for Fair Admissions v. Harvard (2023) '
        'held that the admissions programs of Harvard and the University of North Carolina violated the Equal Protection '
        'Clause and Title VI.',
    now='Strict scrutiny for every racial classification, with no exception for benign ones (Adarand). After SFFA, the '
        'educational benefits of diversity, as universities described them, are not measurable enough to justify using '
        'race in admissions. Applicants may still write about how race affected their lives, if a university treats each '
        'one as an individual and not on the basis of race.',
    steps=[
        S('bakke', '1978 to 2023', 'Diversity as a goal (Bakke)', 'abandoned',
          'Bakke ordered the University of California at Davis to admit Allan Bakke, striking down its quota of sixteen '
          'seats. Four Justices would have allowed the program; four would have decided under Title VI alone. Justice '
          'Powell, alone in this part of his opinion, said a university may consider race as a "plus" to achieve '
          'diversity.',
          cases=[BAKKE],
          quotes=[Q(BAKKE, 'the attainment of a diverse student body', 'own:Justice Powell:Justice Powell')],
          by='sffa'),
        S('strict', '1989 to today', 'Strict scrutiny for every racial classification (Croson, Adarand)', 'current',
          'Croson struck down Richmond\'s set-aside of city contracts for minority-owned businesses. Adarand held that '
          'federal programs get the same strict scrutiny as state ones.',
          cases=[CROSON, ADARAND],
          quotes=[Q(ADARAND, 'all racial classifications, imposed by whatever federal, state, or local governmental actor, '
                             'must be analyzed by a reviewing court under strict scrutiny.')]),
        S('grutter', '2003 to 2023', 'Diversity is compelling (Grutter, Gratz)', 'abandoned',
          'Grutter upheld the University of Michigan Law School\'s holistic consideration of race, deferring to its judgment '
          'that diversity is essential to its mission. The same day, Gratz struck down the undergraduate college\'s award '
          'of points for race. Grutter expected such programs to end within twenty-five years.',
          cases=[GRUTTER, GRATZ],
          quotes=[Q(GRUTTER, 'We expect that 25 years from now, the use of racial preferences will no longer be necessary to '
                             'further the interest approved today.')],
          by='sffa'),
        S('fisher', '2013 to 2016', 'Scrutiny without deference on means (Fisher)', 'narrowed',
          'Fisher v. University of Texas (2013) sent the university\'s plan back, holding that courts must not defer to a '
          'university on whether its use of race is narrowly tailored. On return, Fisher II (2016) upheld the plan.',
          cases=[FISHER1, FISHER2],
          quotes=[Q(FISHER1, 'Strict scrutiny must not be strict in theory but feeble in fact.')],
          by='sffa'),
        S('sffa', '2023 to today', 'Race-conscious admissions end (SFFA)', 'current',
          'SFFA held that Harvard\'s and the University of North Carolina\'s programs lacked measurable objectives, used race '
          'as a negative and as a stereotype, and had no end point. The Court did not say in terms that Grutter was '
          'overruled; Justice Thomas wrote that it was in effect.',
          cases=[SFFA],
          quotes=[Q(SFFA, 'Eliminating racial discrimination means eliminating all of it.')]),
    ],
    open=[
        O('What may a university still consider?',
          'SFFA allows applicants to discuss how race has affected their lives but forbids admissions offices to do '
          'indirectly what the Court held unlawful. The Justices disagreed about what the Constitution requires.',
          [P('Individual experience, not race',
             'The majority allowed essays about race to be read for what they say about the applicant\'s character or '
             'abilities, but not as a route to the old system.',
             [Q(SFFA, 'universities may not simply establish through application essays or other means the regime we hold '
                      'unlawful today.')]),
           P('A colorblind Constitution',
             'Justice Thomas, concurring, read the Fourteenth Amendment to forbid all government use of race.',
             [Q(SFFA, 'I write separately to offer an originalist defense of the colorblind Constitution',
                'concurrence:Thomas')]),
           P('Race-conscious equality',
             'Justice Sotomayor, joined by Justice Kagan and, in the North Carolina case, Justice Jackson, argued that the '
             'Equal Protection Clause allows race to be considered to achieve equality.',
             [Q(SFFA, 'Equal educational opportunity is a prerequisite to achieving racial equality in our Nation.',
                'dissent:Sotomayor')])]),
    ])

SKIDMORE, CHEVRON, MEAD, KING, KISOR, LOPER = '1940-1955/12', '1983/82-1005', '2000/99-1434', '2014/14-114', '2018/18-15', '2023/22-451'

E['chevron'] = dict(
    arc='Skidmore v. Swift & Co. (1944) gave an agency\'s reading of a statute weight according to its power to persuade. '
        'Chevron U.S.A. v. Natural Resources Defense Council (1984) required courts to accept an agency\'s reasonable '
        'reading of an ambiguous statute it administers. United States v. Mead (2001) limited Chevron to agency action '
        'with the force of law, and King v. Burwell (2015) refused to apply it to a question of deep economic and political '
        'significance. Loper Bright Enterprises v. Raimondo (2024) overruled Chevron, holding that the Administrative '
        'Procedure Act requires courts to decide for themselves what a statute means.',
    now='Courts exercise independent judgment on what a statute means and may not defer to an agency\'s reading just '
        'because the statute is ambiguous (Loper Bright). An agency\'s view can still inform the court in proportion to '
        'its power to persuade (Skidmore), and where a statute delegates discretion to the agency, the court sets the '
        'bounds of the delegation and checks that the agency acted within them.',
    steps=[
        S('skidmore', '1944 to today', 'Respect in proportion to persuasiveness (Skidmore)', 'foundation',
          'Skidmore held that the Wage and Hour Administrator\'s views on whether firemen\'s on-call time was work were not '
          'binding but deserved weight. Loper Bright pointed back to Skidmore.',
          cases=[SKIDMORE],
          quotes=[Q(SKIDMORE, 'The weight of such a judgment in a particular case will depend upon the thoroughness evident in '
                              'its consideration, the validity of its reasoning, its consistency with earlier and later '
                              'pronouncements, and all those factors which give it power to persuade, if lacking power to '
                              'control.')]),
        S('chevron', '1984 to 2024', 'Two steps: clear text, else a permissible reading (Chevron)', 'replaced',
          'Chevron upheld the EPA\'s plantwide definition of a "stationary source" under the Clean Air Act. If Congress had '
          'spoken directly to the question, that ended the matter; if the statute was silent or ambiguous, the court asked '
          'only whether the agency\'s answer was permissible.',
          cases=[CHEVRON],
          quotes=[Q(CHEVRON, 'If the intent of Congress is clear, that is the end of the matter'),
                  Q(CHEVRON, 'if the statute is silent or ambiguous with respect to the specific issue, the question for the '
                             'court is whether the agency’s answer is based on a permissible construction of the statute.')],
          by='loper'),
        S('limits', '2001 to 2024', 'Limits on Chevron (Mead, King v. Burwell)', 'narrowed',
          'Mead held that Chevron applies only when Congress gave the agency power to act with the force of law and the '
          'agency used it; a customs ruling letter did not qualify. King v. Burwell decided for itself that tax credits '
          'were available on federal exchanges, because a question of such significance was unlikely to have been left to '
          'the IRS. Kisor v. Wilkie (2019) narrowed the related deference to agencies\' readings of their own rules.',
          cases=[MEAD, KING, KISOR],
          quotes=[Q(KING, 'In extraordinary cases, however, there may be reason to hesitate before concluding that Congress has '
                          'intended such an implicit delegation.')],
          by='loper'),
        S('loper', '2024 to today', 'Independent judgment (Loper Bright)', 'current',
          'Loper Bright held that the National Marine Fisheries Service could not rely on Chevron to require herring '
          'fishermen to pay for federal monitors. The Court said that prior cases decided under Chevron keep their '
          'statutory holdings.',
          cases=[LOPER],
          quotes=[Q(LOPER, 'Chevron defies the command of the APA that “the reviewing court”—not the agency whose action it '
                           'reviews—is to “decide all relevant questions of law”'),
                  Q(LOPER, 'we do not call into question prior cases that relied on the Chevron framework.')]),
    ],
    open=[
        O('Who should resolve statutory ambiguity?',
          'The majority and the dissent in Loper Bright disagree about whether gaps in a statute are questions of law for '
          'courts or policy choices Congress meant agencies to make.',
          [P('Courts decide what the law is',
             'The majority held that the APA, and the courts\' traditional role, require judges to find the best reading of '
             'the statute.',
             [Q(LOPER, 'agencies have no special competence in resolving statutory ambiguities. Courts do.')]),
           P('Agencies fill the gaps',
             'Justice Kagan, for three Justices, argued that Congress often leaves gaps for expert agencies and that the '
             'majority took that power for the courts.',
             [Q(LOPER, 'In one fell swoop, the majority today gives itself exclusive power over every open issue—no matter how '
                       'expertise-driven or policy-laden—involving the meaning of regulatory law.', 'dissent:Kagan')])]),
    ])

OHIO_ROBERTS, CRAWFORD, DAVIS, MELENDEZ, BRYANT, SMITH_AZ = '1979/78-756', '2003/02-9410', '2005/05-5224', '2008/07-591', '2010/09-150', '2023/22-899'

E['confrontation'] = dict(
    arc='Ohio v. Roberts (1980) let prosecutors use an absent witness\'s out-of-court statement if the witness was '
        'unavailable and the statement bore adequate "indicia of reliability," which a firmly rooted hearsay exception or '
        'other guarantees of trustworthiness could supply. Crawford v. Washington (2004) replaced that test with one drawn '
        'from the Clause\'s history: testimonial statements of a witness who does not appear at trial may be admitted only '
        'if the witness is unavailable and the defendant had a prior chance to cross-examine. Later cases have worked out '
        'what makes a statement testimonial.',
    now='Crawford. A testimonial statement by a witness who does not testify at trial is admissible only if the witness is '
        'unavailable and the defendant had a prior opportunity for cross-examination. Statements made mainly to meet an '
        'ongoing emergency are not testimonial (Davis, Bryant); forensic reports made for use at trial are (Melendez-Diaz); '
        'and an expert may not relay an absent analyst\'s statements as the basis of an opinion if they support it only if '
        'true (Smith v. Arizona).',
    steps=[
        S('reliability', '1980 to 2004', 'Unavailability and reliability (Ohio v. Roberts)', 'replaced',
          'Roberts allowed the prosecution to use the preliminary-hearing testimony of a witness who could not be found '
          'for trial, holding that the Clause is satisfied by reliable hearsay.',
          cases=[OHIO_ROBERTS],
          quotes=[Q(OHIO_ROBERTS, 'Even then, his statement is admissible only if it bears adequate “indicia of reliability.”')],
          by='crawford'),
        S('crawford', '2004 to today', 'Testimonial statements need cross-examination (Crawford)', 'current',
          'Crawford reversed a conviction based on a recorded police statement by the defendant\'s wife, who did not testify '
          'because of the marital privilege. The Court held that judges may not admit testimonial statements because they '
          'seem reliable.',
          cases=[CRAWFORD],
          quotes=[Q(CRAWFORD, 'Where testimonial evidence is at issue, however, the Sixth Amendment demands what the common law '
                              'required: unavailability and a prior opportunity for cross-examination.'),
                  Q(CRAWFORD, 'Dispensing with confrontation because testimony is obviously reliable is akin to dispensing with '
                              'jury trial because a defendant is obviously guilty.')]),
        S('testimonial', '2006 to 2011', 'What is testimonial (Davis, Melendez-Diaz, Bryant)', 'current',
          'Davis v. Washington (2006) held that a 911 call describing an emergency in progress is not testimonial, while a '
          'statement to police about past events is. Melendez-Diaz (2009) held that a lab analyst\'s sworn certificate '
          'identifying a drug is testimonial. Michigan v. Bryant (2011) applied the primary-purpose test to a dying '
          'victim\'s statements to police.',
          cases=[DAVIS, MELENDEZ, BRYANT],
          quotes=[Q(MELENDEZ, 'the analysts’ affidavits were testimonial statements, and the analysts were “witnesses” for '
                              'purposes of the Sixth Amendment.')]),
        S('experts', '2024', 'Experts who relay absent analysts (Smith v. Arizona)', 'current',
          'Smith v. Arizona held that a substitute expert who testified to a nontestifying analyst\'s lab notes, as the basis '
          'for his own opinion, put those notes before the jury for their truth. The Court sent back whether the notes were '
          'testimonial.',
          cases=[SMITH_AZ],
          quotes=[Q(SMITH_AZ, 'When an expert conveys an absent analyst’s statements in support of his opinion, and the '
                              'statements provide that support only if true, then the statements come into evidence for their '
                              'truth.')]),
    ],
    open=[
        O('What makes a statement testimonial?',
          'The Court asks for a statement\'s primary purpose. Justice Thomas would count only formal, solemn statements, '
          'such as affidavits and depositions.',
          [P('Primary purpose',
             'The Court looks at whether the statement\'s primary purpose was to establish past facts for a later prosecution.',
             [Q(SMITH_AZ, 'The latter, this Court has stated, focuses on the “primary purpose” of the statement, and in '
                          'particular on how it relates to a future criminal proceeding.')]),
           P('Formality',
             'Justice Thomas would apply the Clause only to statements with the formality of testimony.',
             [Q(SMITH_AZ, 'the Arizona Court of Appeals should consider on remand whether the statements at issue have the '
                          'requisite formality and solemnity to qualify as testimonial.', 'concurrence:Thomas')])]),
    ])
