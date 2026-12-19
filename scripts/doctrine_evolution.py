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
otherwise 'concurrence:Name', 'dissent:Name' or 'plurality:Name'. Only whitespace and the form of quotation marks,
apostrophes and dashes may differ from the source; scanned (OCR) slips such as "First;" must be copied as they stand.
"""

E = {}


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
                  Q(RAHIMI, 'Not a single historical regulation justifies the statute at issue.', 'dissent:Thomas')]),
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
             [Q(BRUEN, 'we have generally assumed that the scope for both purposes is pegged to the public understanding of '
                       'the right when the Bill of Rights was adopted in 1791.')]),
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
             [Q(RAHIMI, 'Not a single historical regulation justifies the statute at issue.', 'dissent:Thomas')])]),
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
                             'Clause must be interpreted by ‘reference to historical practices and understandings.’'),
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
                            'reasons for a person’s conduct by providing “a mechanism for individualized exemptions.”')]),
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
