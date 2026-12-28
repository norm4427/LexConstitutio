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


# Pages of the U.S. Reports for quotations where the site's text has lost or wrong page marks: (case id, first words) ->
# page, read from the Library of Congress copy.
PAGE = {
    ('1965/759', 'Prior to any questioning'): '444',
    ('1963/23', 'Legislators represent people'): '562',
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
        S('applied', '2026', 'Close comparison with the old laws (Wolford, Hemani)', 'applied',
          'Wolford, six to three, struck down Hawaii\'s rule that a person carrying a gun may enter private property open to '
          'the public only with the owner\'s express consent. The Court said colonial laws against hunting on others\' land were '
          'too different, and gave no weight to a single law from Louisiana\'s 1865 Black Code; Justice Kagan, and Justice '
          'Jackson joined by Justice Sotomayor, dissented, saying the old laws set the same rule. Hemani held that the '
          'government could not prosecute a man for owning a gun solely because he uses marijuana a few times a week, since '
          'founding-era laws on habitual drunkards were not comparable. No Justice dissented in Hemani, and the Court left open '
          'cases with proof that a drug user is dangerous.',
          cases=[WOLFORD, HEMANI],
          quotes=[Q(WOLFORD, 'in considering the probative value of a historical analogue, we must consider whether it was '
                             'widespread, well-known, and widely accepted.'),
                  Q(HEMANI, 'The historical laws on which it relies targeted different kinds of people, did so for '
                            'different reasons, and operated in different ways.')]),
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


# ---- Added Dec 23, 2026 (third round, batch 1): takings, standing, Miranda, the dormant Commerce Clause and cruel and
# unusual punishment. Picks and summaries by Claude; the page labels every summary AI.

MAHON, PENN_CENTRAL, LORETTO, LUCAS = '1900-1940/260us393', '1977/77-444', '1981/81-244', '1991/91-453'
AGINS, LINGLE, NOLLAN, DOLAN, KOONTZ, SHEETZ = '1979/79-602', '2004/04-163', '1986/86-133', '1993/93-518', '2012/11-1447', '2023/22-1074'
BERMAN, MIDKIFF, KELO = '1940-1955/348us26', '1983/83-141', '2004/04-108'
WILLIAMSON, KNICK, CEDAR_POINT = '1984/84-4', '2018/17-647', '2020/20-107'

E['takings'] = dict(
    arc='The Takings Clause first reached only physical appropriation. Pennsylvania Coal Co. v. Mahon (1922) held that a '
        'regulation that goes "too far" is a taking too, and Penn Central Transportation Co. v. New York City (1978) '
        'turned that idea into a weighing of economic impact, investment-backed expectations and the character of the '
        'government action. The Court then added rules that need no weighing: a permanent physical occupation (Loretto, '
        '1982) and a regulation that wipes out all economically beneficial use (Lucas, 1992) are takings. Lingle v. '
        'Chevron (2005) dropped a test that asked whether a regulation substantially advances a legitimate interest. '
        'Nollan, Dolan, Koontz and Sheetz set limits on conditions attached to permits, and Cedar Point Nursery (2021) '
        'treated a right of access granted to others as a physical taking. On public use, Kelo v. City of New London '
        '(2005) upheld a taking for economic development.',
    now='A physical appropriation, permanent occupation or granted right of access is generally a taking per se (Loretto, Cedar '
        'Point), though not a stray trespass or most health and safety inspections. So is a regulation that deprives land of all economically beneficial use, unless background principles '
        'of property law already forbade the use (Lucas). Other regulations are judged under Penn Central\'s factors. A '
        'permit condition must have an essential nexus and rough proportionality to the project\'s impact (Nollan, '
        'Dolan), including monetary and legislative conditions (Koontz, Sheetz). An owner may sue in federal court as soon '
        'as the taking occurs (Knick).',
    steps=[
        S('too-far', '1922 to today', 'A regulation that goes too far (Mahon)', 'foundation',
          'Mahon held that a Pennsylvania law forbidding coal mining that caused houses to sink took the coal company\'s '
          'property, because it made mining certain coal commercially impracticable. Justice Brandeis dissented, '
          'arguing that a restriction protecting the public from a noxious use is not a taking.',
          cases=[MAHON],
          quotes=[Q(MAHON, 'while property may be regulated to a certain extent, if '
                           'regulation goes too far it will be recognized as a taking.')]),
        S('penn-central', '1978 to today', 'Ad hoc factors (Penn Central)', 'current',
          'Penn Central upheld New York City\'s landmarks law as applied to Grand Central Terminal, which barred an office '
          'tower above the station. The Court named the factors that guide the inquiry and found that the railroad could '
          'still use the terminal profitably.',
          cases=[PENN_CENTRAL],
          quotes=[Q(PENN_CENTRAL, 'The economic impact of the regulation on the claimant and, particularly, the extent to which '
                                  'the regulation has interfered with distinct investment-backed expectations are, of '
                                  'course, relevant considerations.')]),
        S('per-se', '1982 to today', 'Rules without weighing (Loretto, Lucas)', 'current',
          'Loretto held that a law requiring landlords to let a cable company install its equipment on their buildings '
          'was a taking, however small the space. Lucas involved a South Carolina law that barred '
          'a beachfront owner from building any house on his lots. The Court held that such a total loss of use is a taking '
          'unless state property law already ruled the use out, and sent the case back to the state courts on that point.',
          cases=[LORETTO, LUCAS],
          quotes=[Q(LORETTO, 'a permanent physical occupation authorized by government is a taking without regard to the '
                             'public interests that it may serve.'),
                  Q(LUCAS, 'when the owner of real property has been called upon to sacrifice all economically beneficial '
                           'uses in the name of the common good, that is, to leave his property economically idle, he has '
                           'suffered a taking.')]),
        S('advance', '1980 to 2005', '"Substantially advances a legitimate interest" (Agins)', 'abandoned',
          'Agins v. City of Tiburon (1980) said a zoning law takes property if it does not substantially advance legitimate '
          'state interests or denies the owner economically viable use. Lingle held that the first half of that test asks a due process question, not a takings one. A challenge to a regulation '
          'must now rest on one of the other tests here.',
          cases=[AGINS],
          quotes=[Q(LINGLE, 'We conclude that this formula prescribes an inquiry in the nature of a due process, not a takings, '
                            'test, and that it has no proper place in our takings jurisprudence.')]),
        S('exactions', '1987 to today', 'Conditions on permits (Nollan, Dolan, Koontz, Sheetz)', 'current',
          'Nollan held that California could not require owners to let the public walk along their beach as the price of a '
          'permit to rebuild their house, because the condition had no connection to the project\'s effects. Dolan added that the condition must be '
          'roughly proportional to those effects. Koontz (2013) applied the rules to demands for money and to permits '
          'denied, and Sheetz (2024) applied them to conditions set by legislation.',
          cases=[NOLLAN, DOLAN, KOONTZ, SHEETZ],
          quotes=[Q(DOLAN, 'We think a term such as “rough proportionality” best encapsulates what we hold to be the '
                           'requirement of the Fifth Amendment.')]),
        S('ripeness', '1985 to 2019', 'Sue in state court first (Williamson County)', 'replaced',
          'Williamson County held that an owner could not bring a federal takings claim until a state court had denied '
          'compensation. Knick v. Township of Scott (2019) overruled that requirement. '
          'Williamson County\'s other rule still stands: the agency must first reach a final decision on the property.',
          cases=[WILLIAMSON],
          quotes=[Q(KNICK, 'The state-litigation requirement of Williamson County is overruled.')],
          by='access'),
        S('access', '2019 to today', 'A right to invade, and a claim at once (Knick, Cedar Point)', 'current',
          'Knick held that a property owner may sue in federal court as soon as the government takes property without '
          'paying. Cedar Point Nursery held that a California rule giving union organizers access to farms for up to three '
          'hours a day, 120 days a year, was a physical taking.',
          cases=[KNICK, CEDAR_POINT],
          quotes=[Q(CEDAR_POINT, 'The access regulation appropriates a right to invade the growers’ property and therefore '
                                 'constitutes a per se physical taking.')]),
        S('public-use', '1954 to today', 'Public use as public purpose (Berman, Midkiff, Kelo)', 'current',
          'Berman v. Parker (1954) upheld the condemnation of a store in a blighted area of Washington, D.C. Midkiff (1984) '
          'upheld Hawaii\'s transfer of land from lessors to tenants. Kelo upheld New London\'s taking of homes for a '
          'development plan, reading "public use" as public purpose and deferring to the city\'s judgment.',
          cases=[BERMAN, MIDKIFF, KELO],
          quotes=[Q(KELO, 'Promoting economic development is a traditional and long-accepted function of government.')]),
    ],
    open=[
        O('Does economic development count as a public use?',
          'Kelo was decided five to four. Many states then limited takings for economic development by statute or '
          'amendment, and the dissents argued that the Constitution itself forbids them.',
          [P('Defer to the legislature',
             'The majority read the clause to cover any public purpose and left it to legislatures to judge which takings '
             'serve one.',
             [Q(KELO, 'For more than a century, our public use jurisprudence has wisely eschewed rigid formulas and intrusive '
                      'scrutiny in favor of affording legislatures broad latitude in determining what public needs justify the '
                      'use of the takings power.')]),
           P('Not a transfer to another private owner',
             'Justice O\'Connor, for four Justices, would not allow a taking from one private owner for another merely '
             'because the new use would bring in more taxes or jobs.',
             [Q(KELO, 'Under the banner of economic development, all private property is now vulnerable to being taken and '
                      'transferred to another private owner, so long as it might be upgraded', 'dissent:O’Connor')]),
           P('Return to the original meaning',
             'Justice Thomas would limit the clause to takings where the public will own or actually use the property.',
             [Q(KELO, 'In my view, the Public Use Clause, originally understood, is a meaningful limit on the government’s '
                      'eminent domain power.', 'dissent:Thomas')])]),
    ])

MELLON, FLAST, HEIN, DATA_PROC, SIERRA = '1900-1940/262us447', '1967/416', '2006/06-157', '1969/85', '1971/70-34'
ALLEN_W, LUJAN, MASS_EPA, LEXMARK, SPOKEO, TRANSUNION = '1983/81-757', '1991/90-1424', '2006/05-1120', '2013/12-873', '2015/13-1339', '2020/20-297'

E['standing'] = dict(
    arc='Article III gives federal courts power over "cases" and "controversies." Massachusetts v. Mellon (1923) held that '
        'a taxpayer\'s interest in how federal money is spent is too remote to support a suit, and for decades standing '
        'turned on whether the plaintiff had a legal right at stake. Association of Data Processing v. Camp (1970) '
        'replaced that inquiry with injury in fact and a zone-of-interests test, and Flast v. Cohen (1968) opened a narrow '
        'door for taxpayers raising the Establishment Clause. Lujan v. Defenders of Wildlife (1992) stated the three '
        'elements still used: injury in fact, causation and redressability. Spokeo (2016) and TransUnion (2021) held '
        'that a statutory violation alone is not a concrete injury.',
    now='A plaintiff must show an injury in fact that is concrete, particularized and actual or imminent, fairly traceable '
        'to the defendant\'s conduct and likely to be redressed by a favorable decision (Lujan). A bare violation of a '
        'statute is not enough without a concrete harm (TransUnion). Whether a statute gives a plaintiff a cause of action '
        'is a question of statutory interpretation, not of standing (Lexmark).',
    steps=[
        S('direct-injury', '1923 to 1970', 'A direct injury, not one shared with people generally (Mellon)', 'foundation',
          'Mellon turned away suits by Massachusetts and a taxpayer, Harriet Frothingham, against a federal program of grants '
          'for maternal and infant health. The Court said a taxpayer\'s interest in the Treasury is shared with millions '
          'and too remote. The bar on generalized grievances still stands.',
          cases=[MELLON],
          quotes=[Q(MELLON, 'The party who invokes the power must be able to show not only that the statute is invalid but '
                            'that he has sustained or is immediately in danger of sustaining some direct injury as the result '
                            'of its enforcement, and not merely that he suffers in some indefinite way in common with people '
                            'generally.')]),
        S('flast', '1968 to today', 'Taxpayers and the Establishment Clause (Flast, Hein)', 'narrowed',
          'Flast let taxpayers challenge federal aid to religious schools, because the Establishment Clause limits the '
          'spending power itself. Hein v. Freedom From Religion Foundation (2007) refused to extend Flast to spending by the '
          'executive branch that Congress had not specifically directed.',
          cases=[FLAST, HEIN],
          quotes=[Q(FLAST, 'a taxpayer will have standing consistent with Article III to invoke federal judicial power when he '
                           'alleges that congressional action under the taxing and spending clause is in derogation of those '
                           'constitutional provisions which operate to restrict the exercise of the taxing and spending '
                           'power.')]),
        S('injury-in-fact', '1970 to today', 'Injury in fact, not a legal right (Data Processing)', 'foundation',
          'Data Processing let data-processing companies challenge a ruling that allowed banks to compete with them. The '
          'Court said the question was whether the plaintiffs were injured in fact and arguably within the zone of '
          'interests the statute protects, not whether they had a legal right. Sierra Club v. Morton (1972) held that an '
          'organization must show that it or its members are among the injured.',
          cases=[DATA_PROC, SIERRA],
          quotes=[Q(DATA_PROC, 'The first question is whether the plaintiff alleges that the challenged action has caused him '
                               'injury in fact, economic or otherwise.')]),
        S('lujan', '1992 to today', 'Three elements (Allen v. Wright, Lujan)', 'current',
          'Allen v. Wright (1984) tied standing to the separation of powers. Lujan held that wildlife groups lacked standing '
          'to challenge a rule limiting the Endangered Species Act to projects in the United States, because their members '
          'had no concrete plans to visit the places affected abroad.',
          cases=[ALLEN_W, LUJAN],
          quotes=[Q(LUJAN, 'the irreducible constitutional minimum of standing contains three elements.'),
                  Q(ALLEN_W, 'standing is built on a single basic idea—the idea of separation of powers.')]),
        S('concrete', '2016 to today', 'A concrete harm, not a bare statutory violation (Spokeo, TransUnion)', 'current',
          'Spokeo held that a plaintiff suing over a false online profile had to show a concrete injury, not only a '
          'violation of the Fair Credit Reporting Act. TransUnion held that class members whose misleading credit files '
          'were never sent to anyone had no standing to seek damages.',
          cases=[SPOKEO, TRANSUNION],
          quotes=[Q(TRANSUNION, 'No concrete harm, no standing.')]),
        S('zone', '2014 to today', 'Zone of interests is a question of the statute (Lexmark)', 'current',
          'Lexmark held that whether a plaintiff falls within a statute\'s zone of interests is a question of whether the '
          'statute gives that plaintiff a cause of action, not a matter of "prudential standing."',
          cases=[LEXMARK],
          quotes=[Q(LEXMARK, 'Whether a plaintiff comes within “the ‘zone of interests’” is an issue that requires us to '
                             'determine, using traditional tools of statutory interpretation, whether a legislatively '
                             'conferred cause of action encompasses a particular plaintiff’s claim.')]),
    ],
    open=[
        O('Do states get special solicitude?',
          'Massachusetts v. EPA held that a state could challenge the EPA\'s refusal to regulate greenhouse gases, saying states are owed '
          'special solicitude. The dissent saw no basis for treating states differently.',
          [P('States are not normal litigants',
             'The majority relied on Massachusetts\'s interest in its own coastline and its sovereign role.',
             [Q(MASS_EPA, 'It is of considerable relevance that the party seeking review here is a sovereign State and not, as '
                          'it was in Lujan, a private individual.')]),
           P('The same test for everyone',
             'Chief Justice Roberts, for four Justices, would have applied Lujan without any special rule for states.',
             [Q(MASS_EPA, 'Relaxing Article III standing requirements because asserted injuries are pressed by a State, '
                          'however, has no basis in our jurisprudence', 'dissent:Roberts')])]),
        O('Who decides what counts as a concrete injury?',
          'TransUnion held that courts, looking to harms traditionally recognized at law, decide what is concrete. The '
          'dissent would give more weight to Congress\'s judgment in creating a right.',
          [P('Courts, by analogy to traditional harms',
             'The majority asked whether the asserted harm has a close relationship to one traditionally recognized as a '
             'basis for a lawsuit.',
             [Q(TRANSUNION, 'Only those plaintiffs who have been concretely harmed by a defendant’s statutory violation may sue '
                            'that private defendant over that violation in federal court.')]),
           P('Congress, by creating a right',
             'Justice Thomas, for four Justices, would let a plaintiff sue over a violation of a private right Congress '
             'created, as the common law allowed.',
             [Q(TRANSUNION, 'Never before has this Court declared that legal injury is inherently insufficient to support '
                            'standing.', 'dissent:Thomas')])]),
    ])

MIRANDA, HARRIS_NY, INNIS, QUARLES, DICKERSON, BERGHUIS, VEGA = '1965/759', '1970/206', '1979/78-1076', '1983/82-1213', '1999/99-5525', '2009/08-1470', '2021/21-499'

E['self-incrimination'] = dict(
    arc='Before 1966 the Court asked whether a confession was voluntary, looking at all the circumstances of the '
        'questioning. Miranda v. Arizona (1966) held that the Fifth Amendment privilege applies in the police station and '
        'required warnings before custodial interrogation. Later cases allowed unwarned statements to impeach a '
        'defendant (Harris, 1971), created a public-safety exception (Quarles, 1984) and required suspects to invoke '
        'their rights clearly (Berghuis, 2010). Dickerson v. United States (2000) held that Miranda is a constitutional '
        'rule Congress cannot overrule, but Vega v. Tekoh (2022) held that a Miranda violation alone does not support a '
        'suit for damages.',
    now='Statements made in custodial interrogation are inadmissible in the prosecution\'s case in chief unless the suspect '
        'was warned and waived the rights (Miranda, Dickerson). Exceptions cover impeachment and threats to public '
        'safety, and a suspect must invoke the right to silence or to counsel unambiguously. A confession must also be '
        'voluntary under due process.',
    steps=[
        S('voluntariness', '1936 to today', 'Voluntariness in all the circumstances', 'foundation',
          'Before Miranda the Court excluded confessions obtained by force or by pressure that overbore the suspect\'s will, '
          'under the Due Process Clause and the Fifth Amendment. Dickerson described this test, which still applies '
          'alongside the warnings.',
          cases=[DICKERSON],
          quotes=[Q(DICKERSON, 'Over time, our cases recognized two constitutional bases for the requirement that a confession '
                               'be voluntary to be admitted into evidence: the Fifth Amendment right against self-incrimination '
                               'and the Due Process Clause of the Fourteenth Amendment.')]),
        S('miranda', '1966 to today', 'Warnings before custodial interrogation (Miranda)', 'current',
          'Miranda decided four cases together and ruled for the defendant in each, because statements taken without full '
          'warnings had been used at trial. The Court held that custodial '
          'interrogation is inherently coercive and set out the warnings that must precede it, unless other equally '
          'effective safeguards are adopted.',
          cases=[MIRANDA],
          quotes=[Q(MIRANDA, 'Prior to any questioning, the person must be warned that he has a right to remain silent, that '
                             'any statement he does make may be used as evidence against him, and that he has a right to the '
                             'presence of an attorney, either retained or appointed.')]),
        S('exceptions', '1971 to 2010', 'Exceptions and limits (Harris, Innis, Quarles, Berghuis)', 'narrowed',
          'Harris let the prosecution use unwarned statements to impeach a defendant who testifies. Rhode Island v. Innis '
          '(1980) defined interrogation to include words or actions the police should know are likely to draw an incriminating '
          'response. Quarles allowed questions about a gun before warnings when public safety required it. Berghuis held '
          'that a suspect who sat mostly silent for hours had not invoked the right to remain silent.',
          cases=[HARRIS_NY, INNIS, QUARLES, BERGHUIS],
          quotes=[Q(QUARLES, 'We conclude that the need for answers to questions in a situation posing a threat to the public '
                             'safety outweighs the need for the prophylactic rule protecting the Fifth Amendment’s privilege '
                             'against self-incrimination.')]),
        S('dickerson', '2000 to today', 'A constitutional rule (Dickerson)', 'current',
          'Dickerson struck down a 1968 federal statute that made voluntariness the only test for admitting confessions in '
          'federal court. The Court declined to overrule Miranda.',
          cases=[DICKERSON],
          quotes=[Q(DICKERSON, 'Miranda announced a constitutional rule that Congress may not supersede legislatively.')]),
        S('vega', '2022 to today', 'No damages for a Miranda violation alone (Vega v. Tekoh)', 'narrowed',
          'Vega held that a man whose unwarned statement was used at his trial, and who was acquitted, could not sue the '
          'officer under 42 U.S.C. § 1983 for the Miranda violation. The Court described the warnings as rules that protect '
          'the Fifth Amendment right rather than the right itself.',
          cases=[VEGA],
          quotes=[Q(VEGA, 'a violation of Miranda does not necessarily constitute a violation of the Constitution')]),
    ],
    open=[
        O('What kind of rule is Miranda?',
          'Dickerson called Miranda a constitutional rule; Vega called it a prophylactic rule. The opinions disagree about '
          'how the two descriptions fit together.',
          [P('A constitutional rule',
             'Dickerson held that Congress cannot replace the warnings with a voluntariness test.',
             [Q(DICKERSON, 'we decline to overrule Miranda ourselves.')]),
           P('Not required by the Constitution',
             'Justice Scalia, dissenting in Dickerson, argued that later cases had already held that a violation of Miranda '
             'is not a violation of the Constitution, so the Court had no ground for setting aside the statute.',
             [Q(DICKERSON, 'today’s decision is not a reaffirmation of Miranda, but a radical revision of the most significant '
                           'element of Miranda', 'dissent:Scalia')]),
           P('A right that should carry a remedy',
             'Justice Kagan, for three Justices in Vega, argued that a right the Constitution secures should support a suit '
             'under § 1983.',
             [Q(VEGA, 'The majority here, as elsewhere, injures the right by denying the remedy.', 'dissent:Kagan')])]),
    ])

COOLEY, DEAN_MILK, PIKE, COMPLETE_AUTO, PHILA_NJ = '1850-1900/53us299', '1940-1955/340us349', '1969/301', '1976/76-29', '1977/77-404'
QUILL, WAYFAIR, PORK = '1991/91-194', '2017/17-494', '2022/21-468'

E['dormant-commerce'] = dict(
    arc='The Commerce Clause grants a power to Congress, but the Court has long read it to limit the states as well. '
        'Cooley v. Board of Wardens (1852) let states regulate local subjects of commerce while national subjects were left '
        'to Congress. In the twentieth century the Court turned to two questions that are still used: whether a state law '
        'discriminates against interstate commerce, which is almost always fatal (Dean Milk, Philadelphia v. New Jersey), '
        'and whether a neutral law burdens commerce clearly out of proportion to its local benefits (Pike, 1970). For '
        'taxes, Complete Auto Transit (1977) set a four-part test, and South Dakota v. Wayfair (2018) overruled the rule '
        'that a seller must be physically present before a state can make it collect sales tax. National Pork Producers v. '
        'Ross (2023) refused to strike down a California law only because of its effects outside the state.',
    now='A state law that discriminates against interstate commerce is virtually per se invalid, unless the state shows it '
        'serves a legitimate local purpose that cannot be served by nondiscriminatory means. A neutral law may still fail '
        'Pike balancing, though after Pork Producers the Justices are divided on how that weighing works. There is no '
        'freestanding rule against laws with effects outside the state. A state tax must satisfy Complete Auto, and a '
        'seller\'s economic and virtual contacts can be enough to require it to collect sales tax (Wayfair).',
    steps=[
        S('cooley', '1852 to the 1930s', 'National and local subjects (Cooley)', 'replaced',
          'Cooley upheld a Pennsylvania law requiring ships in the port of Philadelphia to take on local pilots. The Court '
          'said that subjects needing one uniform national rule belong to Congress alone, while local subjects such as '
          'pilotage may be regulated by states until Congress acts.',
          cases=[COOLEY],
          quotes=[Q(COOLEY, 'Whatever subjects of this power are in their nature national, or admit only of one uniform system, '
                            'or plan of regulation, may justly be said to be of such a nature as to require exclusive '
                            'legislation by Congress.')],
          by='discrimination'),
        S('discrimination', '1951 to today', 'No discrimination against out-of-state commerce (Dean Milk, Philadelphia)',
          'current',
          'Dean Milk struck down a Madison, Wisconsin ordinance that kept out milk pasteurized more than five miles from the '
          'city. Philadelphia v. New Jersey struck down New Jersey\'s ban on garbage from other states, holding that a state '
          'may not isolate itself from the national economy.',
          cases=[DEAN_MILK, PHILA_NJ],
          quotes=[Q(PHILA_NJ, 'whatever New Jersey’s ultimate purpose, it may not be accomplished by discriminating against '
                              'articles of commerce coming from outside the State unless there is some reason, apart from '
                              'their origin, to treat them differently.')]),
        S('pike', '1970 to today', 'Balancing for neutral laws (Pike)', 'current',
          'Pike held that Arizona could not require a grower to pack its cantaloupes in the state, at a cost of about '
          '$200,000 for a new plant, only so that they would carry an Arizona label.',
          cases=[PIKE],
          quotes=[Q(PIKE, 'Where the statute regulates evenhandedly to effectuate a legitimate local public interest, and its '
                          'effects on interstate commerce are only incidental, it will be upheld unless the burden imposed on '
                          'such commerce is clearly excessive in relation to the putative local benefits.')]),
        S('quill', '1967 to 2018', 'Physical presence for sales tax collection (Quill)', 'replaced',
          'Complete Auto Transit (1977) set a test that still applies: a state tax is valid if it applies to an activity with a substantial nexus '
          'to the state, is fairly apportioned, does not discriminate and is fairly related to state services. Quill (1992) '
          'kept an earlier rule that a state could not make a mail-order seller with no physical presence collect its '
          'sales tax.',
          cases=[COMPLETE_AUTO, QUILL],
          quotes=[Q(WAYFAIR, 'the physical presence rule of Quill is unsound and incorrect.')],
          by='wayfair'),
        S('wayfair', '2018 to today', 'Economic and virtual contacts are enough (Wayfair)', 'current',
          'Wayfair overruled Quill and held that a seller with no physical presence in South Dakota could have a substantial '
          'nexus there. The state\'s law reached only sellers with more than $100,000 in sales or 200 transactions a year in the '
          'state. The case went back to the state court for any other objections.',
          cases=[WAYFAIR],
          quotes=[Q(WAYFAIR, 'the nexus is clearly sufficient based on both the economic and virtual contacts respondents have with the State.')]),
        S('pork', '2023', 'No rule against effects outside the state (Pork Producers)', 'narrowed',
          'National Pork Producers rejected a challenge to California\'s Proposition 12, which bars the sale of pork from pigs confined in '
          'small spaces, even though most such pork is raised elsewhere. The Court rejected a rule against laws with '
          'extraterritorial effects, and the Justices divided over Pike balancing.',
          cases=[PORK],
          quotes=[Q(PORK, 'In our interconnected national marketplace, many (maybe most) state laws have the “practical effect of '
                          'controlling” extraterritorial behavior.')]),
    ],
    open=[
        O('Can judges weigh burdens against benefits?',
          'In Pork Producers, Justice Gorsuch, for three Justices, said courts are not suited to weigh incommensurable '
          'goods such as economic costs and moral concerns. Chief Justice Roberts, for four, would have let the challenge go forward under Pike. '
          'Justices Sotomayor and Kagan agreed that courts can do the weighing but found no substantial burden alleged, so six '
          'Justices kept the Pike test.',
          [P('Not a judicial task',
             'Justice Gorsuch would leave such weighing to legislatures.',
             [Q(PORK, 'How is a court supposed to compare or weigh economic costs (to some) against noneconomic benefits (to '
                      'others)?', 'plurality:Gorsuch')]),
           P('Keep Pike balancing',
             'Chief Justice Roberts would have held that the pork producers alleged a substantial burden on interstate '
             'commerce.',
             [Q(PORK, 'I would find that petitioners have plausibly alleged a substantial burden against interstate commerce',
                'part:Roberts')])]),
    ])

TROP, FURMAN, GREGG, WOODSON, COKER, PENRY, STANFORD = '1956/70', '1971/69-5030', '1975/74-6257', '1975/75-5491', '1976/75-5444', '1988/87-6177', '1988/87-5765'
ATKINS, ROPER, KENNEDY_LA, GRAHAM, MILLER_AL, BAZE, GLOSSIP, BUCKLEW = '2001/00-8452', '2004/03-633', '2007/07-343', '2009/08-7412', '2011/10-9646', '2007/07-5439', '2014/14-7955', '2018/17-8151'

E['punishment'] = dict(
    arc='Trop v. Dulles (1958) said the Eighth Amendment draws its meaning from "the evolving standards of decency that '
        'mark the progress of a maturing society." Furman v. Georgia (1972) struck down the death penalty as then '
        'administered, and Gregg v. Georgia (1976) allowed it again under statutes that guide the sentencer\'s discretion. '
        'The Court then barred death for certain crimes and offenders by counting state laws and applying its own '
        'judgment, overruling its own recent decisions for intellectually disabled offenders (Atkins, 2002) and juveniles '
        '(Roper, 2005). For methods of execution, Baze, Glossip and Bucklew require a prisoner to show a feasible '
        'alternative that would significantly reduce a substantial risk of severe pain.',
    now='Death is a permitted punishment if the sentencing scheme guides discretion and allows individualized consideration '
        '(Gregg, Woodson). It may not be imposed for a crime against a person that does not take a life (Kennedy v. '
        'Louisiana), on juvenile offenders (Roper) or on intellectually disabled offenders (Atkins). Juveniles may not be '
        'sentenced to life without parole for crimes other than homicide (Graham), or to mandatory life without parole '
        '(Miller). A method of execution is cruel only if a known, available alternative would significantly reduce a '
        'substantial risk of severe pain (Bucklew).',
    steps=[
        S('evolving', '1958 to today', 'Evolving standards of decency (Trop)', 'foundation',
          'Trop struck down a law that took away the citizenship of wartime deserters. Four Justices called that a cruel and '
          'unusual punishment; Justice Brennan supplied the fifth vote on another ground. The plurality\'s formula became the starting point for later cases.',
          cases=[TROP],
          quotes=[Q(TROP, 'The Amendment must draw its meaning from the evolving standards of decency that mark the progress of '
                          'a maturing society.', 'plurality:Warren')]),
        S('furman', '1972 to 1976', 'Arbitrary death sentences (Furman)', 'replaced',
          'Furman set aside three death sentences in a one-paragraph opinion for the Court, with each of the nine Justices '
          'writing separately. Justices Brennan and Marshall would have held the death penalty always unconstitutional; '
          'Justices Douglas, Stewart and White objected to its arbitrary and rare imposition.',
          cases=[FURMAN],
          quotes=[Q(FURMAN, 'These death sentences are cruel and unusual in the same way that being struck by lightning is '
                            'cruel and unusual.', 'concurrence:Stewart')],
          by='gregg'),
        S('gregg', '1976 to today', 'Guided discretion and individual consideration (Gregg, Woodson)', 'foundation',
          'Gregg upheld Georgia\'s new law, which required a finding of at least one aggravating circumstance and gave '
          'automatic appeal. Woodson v. North Carolina struck down a mandatory death sentence for first-degree murder.',
          cases=[GREGG, WOODSON],
          quotes=[Q(GREGG, 'We now hold that the punishment of death does not invariably violate the Constitution.',
                    'plurality:Stewart:Stewart, Powell and Stevens (joint opinion)')]),
        S('deference', '1989 to 2005', 'No national consensus yet (Penry, Stanford)', 'replaced',
          'Penry v. Lynaugh (1989) held that executing an intellectually disabled offender was not categorically barred, and '
          'Stanford v. Kentucky (1989) said the same of offenders aged sixteen or seventeen, because few states forbade '
          'it. Atkins and Roper overruled them.',
          cases=[PENRY, STANFORD],
          quotes=[Q(STANFORD, 'This does not establish the degree of national consensus this Court has previously thought '
                              'sufficient to label a particular punishment cruel and unusual.')],
          by='categorical'),
        S('categorical', '1977 to today', 'Categorical limits (Coker, Atkins, Roper, Kennedy v. Louisiana)', 'current',
          'Coker v. Georgia (1977) barred death for the rape of an adult woman, and Kennedy v. Louisiana (2008) for the rape '
          'of a child where the victim did not die. Atkins and Roper barred death for intellectually disabled and juvenile '
          'offenders. Graham (2010) and Miller (2012) extended the reasoning to life without parole for juveniles.',
          cases=[COKER, ATKINS, ROPER, KENNEDY_LA, GRAHAM, MILLER_AL],
          quotes=[Q(ROPER, 'The Eighth and Fourteenth Amendments forbid imposition of the death penalty on offenders who were '
                           'under the age of 18 when their crimes were committed.')]),
        S('method', '2008 to today', 'Methods of execution (Baze, Glossip, Bucklew)', 'current',
          'Baze upheld Kentucky\'s three-drug lethal injection, and Glossip (2015) upheld Oklahoma\'s use of midazolam, '
          'requiring a prisoner to identify a known and available alternative. Bucklew (2019) applied the same test to a '
          'prisoner with a rare medical condition.',
          cases=[BAZE, GLOSSIP, BUCKLEW],
          quotes=[Q(BUCKLEW, 'the Eighth Amendment does not guarantee a prisoner a painless death')]),
    ],
    open=[
        O('Whose judgment decides what is cruel and unusual?',
          'Roper relied on counts of state laws, international opinion and the Court\'s own independent judgment. Justice '
          'O\'Connor, dissenting, agreed that the Court must use its own judgment but would have reached a different result. '
          'Justice Scalia rejected that role for the Court.',
          [P('The Court\'s independent judgment',
             'The Roper majority started with the laws legislatures had passed, then asked for itself whether the punishment '
             'was disproportionate.',
             [Q(ROPER, 'We then must determine, in the exercise of our own independent judgment, whether the death penalty is a '
                       'disproportionate punishment for juveniles.')]),
           P('The judgment of the people and their laws',
             'Justice Scalia, dissenting, objected that the Court had set aside the laws of the states that still allowed the '
             'punishment.',
             [Q(ROPER, 'the Court says in so many words that what our people’s laws say about the issue does not, in the last '
                       'analysis, matter', 'dissent:Scalia')])]),
    ])


# ---- Added Dec 23, 2026 (third round, batch 2): voting and districting, appointments and removal, nondelegation, the
# Tenth Amendment and anticommandeering, and counsel and jury. Picks and summaries by Claude; the page labels every
# summary AI.

COLEGROVE, BAKER, WESBERRY, REYNOLDS = '1940-1955/328us549', '1960/6', '1963/22', '1963/23'
BANDEMER, VIETH, RUCHO = '1985/84-1244', '2003/02-1580', '2018/18-422'
GINGLES, SHELBY, BRNOVICH, MILLIGAN, CALLAIS = '1985/83-1968', '2012/12-96', '2020/19-1257', '2022/21-1086', '2025/24-109'

E['voting'] = dict(
    arc='Colegrove v. Green (1946) kept federal courts out of the "political thicket" of legislative districting. Baker v. '
        'Carr (1962) held that malapportionment claims can be heard, and Wesberry v. Sanders and Reynolds v. Sims (1964) '
        'required districts of equal population: one person, one vote. Davis v. Bandemer (1986) held that partisan '
        'gerrymandering claims could be heard too, but no standard won a majority, and Rucho v. Common Cause (2019) held '
        'that such claims are political questions beyond the federal courts. Under the Voting Rights Act, Thornburg v. '
        'Gingles (1986) set the test for vote dilution, Shelby County v. Holder (2013) struck down the formula that decided '
        'which states needed federal approval to change their election laws, and Louisiana v. Callais (2026) rewrote the Gingles test so that a claim against districts succeeds '
        'only when the evidence strongly suggests they were drawn to give voters less opportunity because of '
        'their race.',
    now='Districts must have substantially equal population: strictly for congressional seats (Wesberry), with some '
        'leeway for state legislatures (Reynolds). Claims of partisan gerrymandering cannot be heard in federal court '
        '(Rucho), while districts drawn mainly by race get strict scrutiny. Section 2 of the Voting Rights Act forbids rules that '
        'deny or dilute the vote on account of race. A challenge to districts must meet the Gingles test as Callais changed it: sample '
        'maps drawn without using race that serve the state\'s other goals as well as its own map does, racial '
        'voting patterns that party loyalty does not explain, and evidence focused on present-day intentional '
        'discrimination. Preclearance is not in effect because no coverage formula stands (Shelby County).',
    steps=[
        S('thicket', '1946 to 1962', 'Stay out of the political thicket (Colegrove)', 'replaced',
          'Colegrove affirmed the dismissal of a challenge to Illinois\'s congressional districts, which had not been redrawn since 1901. '
          'Justice Frankfurter, for three Justices, said courts ought not to enter this political thicket.',
          cases=[COLEGROVE],
          quotes=[Q(COLEGROVE, 'Courts ought not to enter this political thicket.', 'plurality:Frankfurter')],
          by='equal-population'),
        S('equal-population', '1962 to today', 'Justiciable, and one person, one vote (Baker, Wesberry, Reynolds)', 'current',
          'Baker held that Tennessee voters could challenge a legislature last apportioned in 1901 under the Equal '
          'Protection Clause. Wesberry required congressional districts of equal population under Article I, and Reynolds '
          'required both houses of a state legislature to be apportioned by population.',
          cases=[BAKER, WESBERRY, REYNOLDS],
          quotes=[Q(BAKER, 'the mere fact that the suit seeks protection of a political right does not mean it presents a '
                           'political question.'),
                  Q(REYNOLDS, 'Legislators represent people, not trees or acres.')]),
        S('partisan', '1986 to 2019', 'Partisan gerrymandering is justiciable, without a standard (Bandemer, Vieth)', 'replaced',
          'Bandemer held that Indiana\'s partisan districting could be challenged but rejected the claim. In Vieth (2004) '
          'four Justices would have held such claims nonjusticiable, and Justice Kennedy kept the door open in case a '
          'workable standard emerged.',
          cases=[BANDEMER, VIETH],
          quotes=[Q(VIETH, 'Eighteen years of judicial effort with virtually nothing to show for it justify us in revisiting '
                           'the question whether the standard promised by Bandemer exists.', 'plurality:Scalia')],
          by='rucho'),
        S('rucho', '2019 to today', 'Partisan gerrymandering is a political question (Rucho)', 'current',
          'Rucho held that claims against North Carolina\'s and Maryland\'s congressional maps could not be decided by '
          'federal courts, leaving the problem to states and Congress.',
          cases=[RUCHO],
          quotes=[Q(RUCHO, 'We conclude that partisan gerrymandering claims present political questions beyond the reach of '
                           'the federal courts.')]),
        S('vra', '1986 to today', 'The Voting Rights Act (Gingles, Shelby County, Brnovich, Milligan)', 'narrowed',
          'Gingles set three preconditions for a claim that districts dilute minority votes under Section 2. Shelby County '
          'held that the formula in Section 4(b), based on data from the 1960s and 1970s, could no longer be used to decide '
          'which places needed preclearance. Brnovich (2021) upheld two Arizona voting rules under Section 2, and Allen v. '
          'Milligan (2023) affirmed a ruling that Alabama\'s map likely violated it.',
          cases=[GINGLES, SHELBY, BRNOVICH, MILLIGAN],
          quotes=[Q(SHELBY, 'Our country has changed, and while any racial discrimination in voting is too much, Congress must '
                            'ensure that the legislation it passes to remedy that problem speaks to current conditions.')],
          by='callais'),
        S('callais', '2026 to today', 'The vote-dilution test rewritten (Callais)', 'current',
          'Louisiana drew a second majority-Black congressional district because it expected a federal court to order one '
          'under Section 2. The Court held, six to three, that the Act did not require the district, so nothing justified '
          'drawing it by race. It kept the Gingles framework but changed what each part demands: sample maps may not use '
          'race and must meet the state\'s other goals, including political ones, and proof of racially divided voting must '
          'account for party. The Court said it was not overruling Allen v. Milligan.',
          cases=[CALLAIS],
          quotes=[Q(CALLAIS, 'In short, § 2 imposes liability only when the evidence supports a strong inference that the State '
                             'intentionally drew its districts to afford minority voters less opportunity because of their '
                             'race.')]),
    ],
    open=[
        O('Can courts police partisan gerrymanders?',
          'Rucho was decided five to four. The dissent argued that lower courts had found workable standards.',
          [P('No manageable standard',
             'The majority held that there is no limited and precise standard for deciding how much partisanship is too '
             'much.',
             [Q(RUCHO, 'Federal judges have no license to reallocate political power between the two major political parties, '
                       'with no plausible grant of authority in the Constitution, and no legal standards to limit and direct '
                       'their decisions.')]),
           P('Courts can and must act',
             'Justice Kagan, for four Justices, argued that extreme gerrymanders deprive citizens of the most fundamental of '
             'their constitutional rights.',
             [Q(RUCHO, 'For the first time ever, this Court refuses to remedy a constitutional violation because it thinks the '
                       'task beyond judicial capabilities.', 'dissent:Kagan')])]),
        O('What is left of Section 2 in districting?',
          'Callais said it was updating the Gingles test to fit the text of the Act and later developments. The dissent said '
          'the new requirements leave the Act unable to stop vote dilution.',
          [P('An updated test',
             'Justice Alito, for the Court, said that plaintiffs must separate race from politics, because Rucho lets states '
             'pursue partisan goals in districting.',
             [Q(CALLAIS, 'This interpretation of § 2 does not require abandonment of the Gingles framework.')]),
           P('An end to the protection',
             'Justice Kagan, for three Justices, argued that states can now defend maps that dilute minority votes by '
             'pointing to party.',
             [Q(CALLAIS, 'Under the Court’s new view of Section 2, a State can, without legal consequence, systematically '
                         'dilute minority citizens’ voting power.', 'dissent:Kagan')])]),
    ])

MYERS, HUMPHREY, WIENER, BUCKLEY, BOWSHER, MORRISON_OLSON = '1900-1940/272us52', '1900-1940/295us602', '1957/52', '1975/75-436', '1985/85-1377', '1987/87-1279'
FREE_ENT, LUCIA, SEILA, ARTHREX, COLLINS, SLAUGHTER = '2009/08-861', '2017/17-130', '2019/19-7', '2020/19-1434', '2020/19-422', '2025/25-332'

E['appointments-removal'] = dict(
    arc='Myers v. United States (1926) held that the President may remove executive officers he appoints, and that '
        'Congress may not require the Senate\'s consent. Humphrey\'s Executor v. United States (1935) made an exception '
        'for multimember commissions such as the Federal Trade Commission, which it called quasi-legislative and '
        'quasi-judicial. Morrison v. Olson (1988) upheld protection for an independent counsel by asking whether it '
        'impeded the President\'s duties. Free Enterprise Fund (2010) and Seila Law (2020) refused to extend those '
        'exceptions, and Trump v. Slaughter (2026) held the FTC\'s own removal protection unconstitutional and overruled '
        'what was left of Humphrey\'s Executor. On appointments, Lucia (2018) and Arthrex (2021) asked whether officials '
        'wield significant authority and whether their decisions are reviewable by a principal officer.',
    now='The President may remove officers who wield executive power. Congress may not limit that power for the head of '
        'such an agency, whether one director (Seila Law) or a commission such as the FTC (Slaughter). Slaughter did not decide the status of the Federal '
        'Reserve or of courts such as the Tax Court. Officers with '
        'significant authority under federal law must be appointed under the Appointments Clause, and inferior officers\' '
        'final decisions must be reviewable by a principal officer (Lucia, Arthrex). Seila Law left Morrison standing for '
        'inferior officers with limited duties.',
    steps=[
        S('myers', '1926 to today', 'The President may remove those he appoints (Myers)', 'foundation',
          'Myers held that President Wilson could fire a postmaster despite a statute requiring the Senate\'s consent. Chief '
          'Justice Taft, a former President, wrote that the power of removal is incident to the power of appointment.',
          cases=[MYERS],
          quotes=[Q(MYERS, 'the power of removal of executive officers was incident to the power of appointment')]),
        S('humphrey', '1935 to 2026', 'Independent commissions (Humphrey\'s Executor, Wiener)', 'replaced',
          'Humphrey\'s Executor held that President Roosevelt could not fire a Federal Trade Commissioner over policy '
          'differences, because the Commission was meant to be independent and exercised no part of the executive power in '
          'the constitutional sense. Wiener (1958) applied the same idea to the War Claims Commission.',
          cases=[HUMPHREY, WIENER],
          quotes=[Q(HUMPHREY, 'The Federal Trade Commission is an administrative body created by Congress to carry into effect '
                              'legislative policies embodied in the statute')],
          by='slaughter'),
        S('functional', '1986 to 2010', 'Whether the President can still do his job (Bowsher, Morrison)', 'narrowed',
          'Bowsher v. Synar (1986) held that Congress may not keep for itself the power to remove an officer who executes '
          'the laws. Morrison upheld a for-cause limit on removing the independent counsel, an inferior officer, because it '
          'did not impede the President\'s ability to perform his duties. Justice Scalia dissented alone.',
          cases=[BOWSHER, MORRISON_OLSON],
          quotes=[Q(MORRISON_OLSON, 'the real question is whether the removal restrictions are of such a nature that they '
                                    'impede the President’s ability to perform his constitutional duty')],
          by='seila'),
        S('seila', '2010 to today', 'No new exceptions (Free Enterprise Fund, Seila Law, Collins)', 'current',
          'Free Enterprise Fund struck down two layers of for-cause protection for the Public Company Accounting Oversight '
          'Board. Seila Law struck down the protection for the single director of the Consumer Financial Protection Bureau, '
          'and Collins v. Yellen (2021) did the same for the director of the Federal Housing Finance Agency.',
          cases=[FREE_ENT, SEILA, COLLINS],
          quotes=[Q(SEILA, 'Such an agency has no basis in history and no place in our constitutional structure.')]),
        S('slaughter', '2026 to today', 'Humphrey\'s Executor overruled (Slaughter)', 'current',
          'Trump v. Slaughter held that the statute protecting Federal Trade Commissioners from removal except for cause is contrary to the separation of powers, because the agency writes '
          'binding rules, decides cases and brings enforcement suits, all of which are executive power. The '
          'Court said its opinion does not reach the Federal Reserve or judges of courts such as the Tax Court.',
          cases=[SLAUGHTER],
          quotes=[Q(SLAUGHTER, 'If anything more is left of Humphrey’s, we overrule it.')]),
        S('officers', '1976 to today', 'Who is an officer, and who reviews them (Buckley, Lucia, Arthrex)', 'current',
          'Buckley v. Valeo (1976) held that members of the Federal Election Commission chosen by Congress could not '
          'exercise enforcement power. Lucia held that the SEC\'s administrative law judges are officers who must be '
          'appointed by the Commission. Arthrex held that patent judges\' final decisions must be reviewable by the '
          'Director of the Patent and Trademark Office.',
          cases=[BUCKLEY, LUCIA, ARTHREX],
          quotes=[Q(ARTHREX, 'the unreviewable authority wielded by APJs during inter partes review is incompatible with their '
                             'appointment by the Secretary to an inferior office.')]),
    ],
    open=[
        O('What follows from overruling Humphrey\'s Executor?',
          'Slaughter decided the case of the FTC. The dissent warned about the many agencies built on Humphrey\'s model.',
          [P('Executive power answers to the President',
             'The majority held that the Constitution gives the President power to remove those who wield executive power '
             'for him.',
             [Q(SLAUGHTER, 'Humphrey’s has for decades been a result in search of a rationale.')]),
           P('Respect for Congress\'s design and precedent',
             'Justice Sotomayor, for three Justices, argued that the Court discarded a precedent on which Congress had long relied in designing agencies.',
             [Q(SLAUGHTER, 'In this case, the Court takes one of the oldest debates in American history and decides that the six '
                           'Justices in the majority, alone, ought to be the ones to settle it for all time.',
                'dissent:Sotomayor')])]),
    ])

HAMPTON, PANAMA, SCHECHTER_P, YAKUS, MISTRETTA = '1900-1940/276us394', '1900-1940/293us388', '1900-1940/295us495', '1940-1955/321us414', '1988/87-7028'
WHITMAN, GUNDY, WV_EPA, NEBRASKA, CONSUMERS, LEARNING = '2000/99-1257', '2018/17-6086', '2021/20-1530', '2022/22-506', '2024/24-354', '2025/24-1287'

E['administrative-state'] = dict(
    arc='Article I vests "all legislative Powers" in Congress, which may not hand them to others. J. W. Hampton, Jr. & Co. '
        'v. United States (1928) held that Congress may leave details to the executive if it lays down an "intelligible '
        'principle." Panama Refining and Schechter Poultry (1935) are the only cases in which the Court found no intelligible principle. Since then the Court has upheld broad standards, from Yakus (1944) to Whitman v. '
        'American Trucking (2001) and FCC v. Consumers\' Research (2025). In Gundy (2019) several Justices called for a '
        'stricter test. Meanwhile the major questions doctrine, stated in West Virginia v. EPA (2022), reads statutes not to '
        'grant agencies power over questions of vast economic and political significance without clear authorization.',
    now='A delegation is valid if Congress lays down an intelligible principle to which the agency must conform, setting the '
        'general policy and the boundaries of the authority it grants. Separately, an agency claiming power over a major '
        'question must point to clear congressional authorization (West Virginia v. EPA, Biden v. Nebraska).',
    steps=[
        S('intelligible', '1928 to today', 'An intelligible principle (J. W. Hampton)', 'foundation',
          'Hampton upheld a tariff law that let the President adjust duties to equalize foreign and domestic costs of '
          'production.',
          cases=[HAMPTON],
          quotes=[Q(HAMPTON, 'If Congress shall lay down by legislative act an intelligible principle to which the person or '
                             'body authorized to fix such rates is directed to conform, such legislative action is not a '
                             'forbidden delegation of legislative power.')]),
        S('1935', '1935', 'The two statutes struck down (Panama Refining, Schechter)', 'applied',
          'Panama Refining struck down a provision letting the President ban interstate shipment of "hot oil" with no '
          'standard for when to do so. Schechter struck down the National Industrial Recovery Act\'s codes of fair '
          'competition, which industry groups drafted and the President approved.',
          cases=[PANAMA, SCHECHTER_P],
          quotes=[Q(PANAMA, 'The Congress manifestly is not permitted to abdicate, or to transfer to others, the essential '
                            'legislative functions with which it is thus vested.')]),
        S('broad', '1944 to today', 'Broad standards upheld (Yakus, Mistretta, Whitman, Consumers\' Research)', 'current',
          'Yakus upheld wartime price controls set at levels "fair and equitable." Mistretta (1989) upheld the Sentencing '
          'Commission. Whitman upheld the Clean Air Act\'s direction to set air quality standards "requisite to protect the '
          'public health." FCC v. Consumers\' Research (2025) upheld the universal-service contribution scheme.',
          cases=[YAKUS, MISTRETTA, WHITMAN, CONSUMERS],
          quotes=[Q(WHITMAN, 'we have found the requisite “intelligible principle” lacking in only two statutes')]),
        S('major', '2022 to today', 'Clear authorization for major questions (West Virginia v. EPA)', 'current',
          'West Virginia v. EPA held that the Clean Air Act did not authorize the EPA to shift electricity generation away '
          'from coal through emissions limits. Biden v. Nebraska (2023) held that the HEROES Act did not authorize '
          'cancelling about $430 billion in student loans. Learning Resources v. Trump (2026) held that the '
          'International Emergency Economic Powers Act does not authorize tariffs; three of the six Justices in '
          'the majority relied on this doctrine, and the other three found ordinary reading of the statute '
          'enough.',
          cases=[WV_EPA, NEBRASKA, LEARNING],
          quotes=[Q(WV_EPA, 'in certain extraordinary cases, both separation of powers principles and a practical understanding '
                            'of legislative intent make us “reluctant to read into ambiguous statutory text” the delegation '
                            'claimed to be lurking there.')]),
    ],
    open=[
        O('Should the intelligible principle test be replaced?',
          'Gundy upheld the delegation to the Attorney General in the sex offender registration law, with Justice Kagan '
          'writing for four Justices. Justice Gorsuch, for three, proposed a stricter test, and Justice Alito said he would '
          'support reconsidering the doctrine with a full Court.',
          [P('Keep the intelligible principle',
             'Justice Kagan\'s plurality said that if this delegation were unconstitutional, most of Government would be too.',
             [Q(GUNDY, 'if SORNA’s delegation is unconstitutional, then most of Government is unconstitutional', 'plurality:Kagan')]),
           P('A stricter test',
             'Justice Gorsuch would allow Congress to let others fill up details, find facts and exercise non-legislative '
             'powers, but not to make the policy itself.',
             [Q(GUNDY, 'The framers understood, too, that it would frustrate “the system of government ordained by the '
                       'Constitution” if Congress could merely announce vague aspirations and then assign others the '
                       'responsibility of adopting legislation to realize its goals.', 'dissent:Gorsuch')])]),
    ])

DARBY_T, NLC, GARCIA, GREGORY, NEW_YORK, PRINTZ, MURPHY = '1940-1955/312us100', '1974/74-878', '1983/82-1913', '1990/90-50', '1991/91-543', '1996/95-1478', '2017/16-476'

E['anticommandeering'] = dict(
    arc='United States v. Darby (1941) called the Tenth Amendment "but a truism" that leaves to the states what is not '
        'granted to the federal government. National League of Cities v. Usery (1976) held that Congress could not apply '
        'federal wage rules to states in areas of traditional governmental functions, but Garcia v. San Antonio '
        'Metropolitan Transit Authority (1985) overruled it and left the protection of states to the political process. '
        'New York v. United States (1992) and Printz v. United States (1997) then held that Congress may not commandeer '
        'state legislatures or officers, and Murphy v. NCAA (2018) applied that rule to a law barring states from '
        'authorizing sports betting.',
    now='Congress may apply generally applicable laws to states as it does to private parties (Garcia). It may not order '
        'state legislatures to enact or administer a federal program, command state officers to enforce federal law, or '
        'dictate what a state legislature may and may not do (New York, Printz, Murphy). It may encourage states with '
        'conditions on federal money and offer them a choice to regulate or be preempted.',
    steps=[
        S('truism', '1941 to today', 'A truism (Darby)', 'foundation',
          'Darby upheld the Fair Labor Standards Act and held that the Tenth Amendment adds no limit beyond those in the '
          'powers granted.',
          cases=[DARBY_T],
          quotes=[Q(DARBY_T, 'The amendment states but a truism that all is retained which has not been surrendered.')]),
        S('traditional', '1976 to 1985', 'Traditional governmental functions (National League of Cities)', 'replaced',
          'National League of Cities held that the Fair Labor Standards Act could not be applied to state and city '
          'employees performing traditional governmental functions.',
          cases=[NLC],
          quotes=[Q(GARCIA, 'We therefore now reject, as unsound in principle and unworkable in practice, a rule of state '
                            'immunity from federal regulation that turns on a judicial appraisal of whether a particular '
                            'governmental function is “integral” or “traditional.”')],
          by='political'),
        S('political', '1985 to today', 'The political safeguards of federalism (Garcia, Gregory)', 'current',
          'Garcia upheld applying federal wage rules to a city transit authority, relying on the states\' role in the '
          'national government to protect their interests. Gregory v. Ashcroft (1991) added a clear-statement rule: a '
          'federal statute will not be read to intrude on core state functions unless it says so plainly.',
          cases=[GARCIA, GREGORY],
          quotes=[Q(GARCIA, 'the principal and basic limit on the federal commerce power is that inherent in all congressional '
                            'action—the built-in restraints that our system provides through state participation in federal '
                            'governmental action.')]),
        S('commandeering', '1992 to today', 'No commandeering of states (New York, Printz, Murphy)', 'current',
          'New York struck down a provision that forced states either to regulate low-level radioactive waste as Congress '
          'directed or to take title to it. Printz struck down the Brady Act\'s requirement that local sheriffs run '
          'background checks. Murphy struck down a federal ban on states authorizing sports gambling.',
          cases=[NEW_YORK, PRINTZ, MURPHY],
          quotes=[Q(NEW_YORK, 'The Federal Government may not compel the States to enact or administer a federal regulatory '
                              'program.'),
                  Q(PRINTZ, 'The Federal Government may neither issue directives requiring the States to address particular '
                            'problems, nor command the States’ officers, or those of their political subdivisions, to '
                            'administer or enforce a federal regulatory program.')]),
    ],
    open=[
        O('May Congress give orders to state officers?',
          'Printz was decided five to four. The dissent saw no textual basis for the rule and pointed to early federal '
          'statutes that relied on state officers.',
          [P('Dual sovereignty protects liberty',
             'The majority said the rule keeps lines of accountability clear and preserves the states\' separate sovereignty.',
             [Q(MURPHY, 'the anticommandeering rule promotes political accountability.')]),
           P('Congress may use state officers',
             'Justice Stevens, for four Justices, would let Congress impose duties on state officers as on private citizens.',
             [Q(PRINTZ, 'When Congress exercises the powers delegated to it by the Constitution, it may impose affirmative '
                        'obligations on executive and judicial officers of state and local governments as well as ordinary '
                        'citizens.', 'dissent:Stevens')])]),
    ])

POWELL_AL, BETTS, GIDEON, ARGERSINGER, SCOTT_IL = '1900-1940/287us45', '1940-1955/316us455', '1962/155', '1971/70-5015', '1978/77-1177'
STRICKLAND, PADILLA, FRYE, LAFLER, APODACA, RAMOS = '1983/82-1554', '2009/08-651', '2011/10-444', '2011/10-209', '1971/69-5046', '2019/18-5924'

E['trial-rights'] = dict(
    arc='Two lines of this doctrine changed course. On counsel, Powell v. Alabama (1932) required appointed lawyers in '
        'capital cases where defendants could not defend themselves, Betts v. Brady (1942) left other cases to a test of '
        'special circumstances, and Gideon v. Wainwright (1963) overruled Betts and required counsel for anyone too poor '
        'to hire a lawyer in a felony case. Strickland v. Washington (1984) set the test for when counsel\'s help is so '
        'poor that a conviction must fall. On juries, Apodaca v. Oregon (1972) let states convict by nonunanimous '
        'verdicts, until Ramos v. Louisiana (2020) held that the Sixth Amendment requires unanimity in state as well as '
        'federal trials.',
    now='A defendant who cannot afford a lawyer must be given one in any felony case and in any misdemeanor case that '
        'results in imprisonment (Gideon, Argersinger, Scott). Counsel is ineffective when performance falls below an '
        'objective standard of reasonableness and there is a reasonable probability that the result would have been '
        'different (Strickland), including in plea bargaining. A conviction for a serious offense requires a unanimous '
        'jury, in state and federal court (Ramos).',
    steps=[
        S('powell', '1932', 'Counsel in capital cases (Powell v. Alabama)', 'foundation',
          'Powell reversed the convictions of the "Scottsboro Boys," young Black men sentenced to death in Alabama after '
          'trials in which no lawyer took real responsibility for their defense.',
          cases=[POWELL_AL],
          quotes=[Q(POWELL_AL, 'in a capital case, where the defendant is unable to employ counsel, and is incapable adequately of '
                               'making his own defense because of ignorance, feeble mindedness, illiteracy, or the like, it is the '
                               'duty of the court, whether requested or not, to assign counsel for him as a necessary requisite '
                               'of due process of law')]),
        S('betts', '1942 to 1963', 'Special circumstances only (Betts v. Brady)', 'replaced',
          'Betts upheld a Maryland robbery conviction of a man who asked for a lawyer and was refused, holding that due '
          'process required counsel in state cases only when special circumstances made a trial without one unfair.',
          cases=[BETTS],
          quotes=[Q(BETTS, 'appointment of counsel is not a fundamental right, essential to a fair trial')],
          by='gideon'),
        S('gideon', '1963 to today', 'Counsel for every felony defendant, and more (Gideon, Argersinger, Scott)', 'current',
          'Gideon overruled Betts in the case of a man tried without a lawyer for breaking into a Florida pool hall. '
          'Argersinger (1972) extended the right to any case in which the defendant is imprisoned, and Scott v. Illinois '
          '(1979) held that it does not reach cases ending only in a fine.',
          cases=[GIDEON, ARGERSINGER, SCOTT_IL],
          quotes=[Q(GIDEON, 'in our adversary system of criminal justice, any person haled into court, who is too poor to hire a '
                            'lawyer, cannot be assured a fair trial unless counsel is provided for him.')]),
        S('strickland', '1984 to today', 'Effective assistance (Strickland, Padilla, Frye, Lafler)', 'current',
          'Strickland set a two-part test of deficient performance and prejudice. Padilla v. Kentucky (2010) held that '
          'counsel must tell a noncitizen client that a guilty plea carries a risk of deportation, and Missouri v. Frye and '
          'Lafler v. Cooper (2012) applied the right to plea offers.',
          cases=[STRICKLAND, PADILLA, FRYE, LAFLER],
          quotes=[Q(STRICKLAND, 'The benchmark for judging any claim of ineffectiveness must be whether counsel’s conduct so '
                                'undermined the proper functioning of the adversarial process that the trial cannot be relied '
                                'on as having produced a just result.')]),
        S('apodaca', '1972 to 2020', 'Nonunanimous state juries allowed (Apodaca)', 'replaced',
          'Apodaca upheld Oregon convictions by votes of eleven to one and ten to two. Justice Powell, who supplied the fifth '
          'vote, thought the Sixth Amendment required unanimity in federal but not in state trials.',
          cases=[APODACA],
          quotes=[Q(RAMOS, 'if the Sixth Amendment’s right to a jury trial requires a unanimous verdict to support a conviction in '
                           'federal court, it requires no less in state court.')],
          by='ramos'),
        S('ramos', '2020 to today', 'Unanimity in every court (Ramos)', 'current',
          'Ramos reversed a Louisiana conviction by a ten-to-two vote and held that the unanimity requirement applies to '
          'the states through the Fourteenth Amendment.',
          cases=[RAMOS]),
    ],
    open=[
        O('How much should precedent count in criminal procedure?',
          'Ramos overruled Apodaca. The Justices disagreed about how much weight states\' reliance on it deserved.',
          [P('Follow the Amendment\'s meaning',
             'Justice Gorsuch, for the Court, found that unanimity was part of the jury trial right as the Sixth Amendment '
             'was understood when adopted.',
             [Q(RAMOS, 'A jury must reach a unanimous verdict in order to convict.')]),
           P('Respect settled reliance',
             'Justice Alito, for three Justices, would have kept Apodaca because Louisiana and Oregon had relied on it for '
             'decades.',
             [Q(RAMOS, 'The doctrine of stare decisis gets rough treatment in today’s decision.', 'dissent:Alito')])]),
    ])


# ---- Added Dec 23, 2026 (third round, batch 3): procedural due process, substantive due process, state sovereign
# immunity, the Section 5 enforcement power and campaign finance. Picks and summaries by Claude; the page labels every
# summary AI.

GOLDBERG, ROTH, SINDERMANN, ARNETT, MATHEWS, LOUDERMILL, HAMDI = '1969/62', '1971/71-162', '1971/70-36', '1973/72-1118', '1975/74-204', '1984/83-1362', '2003/03-6696'

E['procedural-due-process'] = dict(
    arc='For much of the twentieth century, government benefits and public jobs were treated as privileges that could be '
        'withdrawn without a hearing. Goldberg v. Kelly (1970) held that welfare recipients are entitled to an '
        'evidentiary hearing before their benefits are cut off. Board of Regents v. Roth (1972) then asked whether a '
        'person has a property interest, defined by state law or a mutual understanding, rather than whether the benefit '
        'is a right or a privilege. Mathews v. Eldridge (1976) set the balancing test that decides how much process is '
        'due, and Cleveland Board of Education v. Loudermill (1985) held that the government that creates a property '
        'interest cannot also fix the procedures that satisfy due process.',
    now='A court asks two questions. First, whether there is a protected liberty or property interest; property interests '
        'come from independent sources such as state law (Roth). Second, what process is due, weighing the private '
        'interest, the risk of error and the value of more safeguards, and the government\'s interest (Mathews). Some '
        'notice and opportunity to respond usually come before a deprivation (Loudermill).',
    steps=[
        S('goldberg', '1970', 'A hearing before benefits end (Goldberg)', 'foundation',
          'Goldberg held that New York could not end welfare payments without first giving the recipient an evidentiary '
          'hearing, because the recipient might be left without the means to live while waiting.',
          cases=[GOLDBERG],
          quotes=[Q(GOLDBERG, 'Such benefits are a matter of statutory entitlement for persons qualified to receive them.')]),
        S('entitlement', '1972 to today', 'Property defined by law, not by labels (Roth, Sindermann)', 'current',
          'Roth held that a teacher hired for one year with no promise of renewal had no property interest in being rehired. '
          'Perry v. Sindermann, decided the same day, held that a college\'s practice of de facto tenure could create one.',
          cases=[ROTH, SINDERMANN],
          quotes=[Q(ROTH, 'To have a property interest in a benefit, a person clearly must have more than an abstract need or '
                          'desire for it.')]),
        S('bitter', '1974 to 1985', 'The bitter with the sweet (Arnett)', 'rejected',
          'In Arnett v. Kennedy (1974), Justice Rehnquist, for three Justices, said a federal employee whose job protection '
          'came with statutory procedures had to take those procedures as part of the bargain. Loudermill rejected that '
          'view.',
          cases=[ARNETT],
          quotes=[Q(LOUDERMILL, 'The point is straightforward: the Due Process Clause provides that certain substantive rights—'
                                'life, liberty, and property—cannot be deprived except pursuant to constitutionally adequate '
                                'procedures.')],
          by='loudermill'),
        S('mathews', '1976 to today', 'Balancing three factors (Mathews v. Eldridge)', 'current',
          'Mathews held that Social Security disability benefits could be ended without a prior evidentiary hearing, because '
          'the written procedures and later hearing were enough given the interests at stake.',
          cases=[MATHEWS],
          quotes=[Q(MATHEWS, 'identification of the specific dictates of due process generally requires consideration of three '
                             'distinct factors')]),
        S('loudermill', '1985 to today', 'The Constitution, not the statute, sets the process (Loudermill)', 'current',
          'Loudermill held that a public school security guard with civil service protection was entitled to notice and a '
          'chance to respond before he was fired, even though the statute provided only a later hearing.',
          cases=[LOUDERMILL],
          quotes=[Q(LOUDERMILL, 'The categories of substance and procedure are distinct.')]),
        S('applied', '2004', 'Mathews in wartime (Hamdi)', 'applied',
          'Hamdi v. Rumsfeld held that an American citizen detained as an enemy combatant must be given notice of the '
          'factual basis for his detention and a fair chance to rebut it before a neutral decisionmaker, applying Mathews. '
          'Justice O\'Connor wrote for four Justices.',
          cases=[HAMDI],
          quotes=[Q(HAMDI, 'a state of war is not a blank check for the President when it comes to the rights of the Nation’s '
                           'citizens.', 'plurality:O’Connor')]),
    ],
    open=[])

PIERCE, GRISWOLD, LOVING, BOWERS, GLUCKSBERG, LAWRENCE, OBERGEFELL = '1900-1940/268us510', '1964/496', '1966/395', '1985/85-140', '1996/96-110', '2002/02-102', '2014/14-556'

E['substantive-due-process'] = dict(
    arc='The Due Process Clauses protect some rights that the Constitution does not list. In the 1920s, Meyer v. Nebraska '
        'and Pierce v. Society of Sisters protected parents\' choices about their children\'s education. Griswold v. '
        'Connecticut (1965) recognized a right of privacy in marriage, and Loving v. Virginia (1967) a right to marry. '
        'Bowers v. Hardwick (1986) refused to extend these cases to same-sex intimacy, and Washington v. Glucksberg (1997) '
        'limited unenumerated rights to those deeply rooted in history and tradition and carefully described. Lawrence v. '
        'Texas (2003) overruled Bowers, and Obergefell v. Hodges (2015) recognized same-sex marriage without applying '
        'Glucksberg\'s method. Dobbs v. Jackson Women\'s Health Organization (2022) returned to Glucksberg and overruled '
        'Roe and Casey.',
    now='The Court asks whether an asserted right, carefully described, is deeply rooted in the Nation\'s history and '
        'tradition and implicit in the concept of ordered liberty (Glucksberg, Dobbs). Rights already recognized, such as '
        'those of parents, marriage, contraception and intimacy, remain, and Dobbs said its holding concerns abortion only. '
        'Other laws need only a rational basis.',
    steps=[
        S('parents', '1923 to today', 'Parents and children (Meyer, Pierce)', 'foundation',
          'Pierce struck down an Oregon law requiring children to attend public schools, following Meyer v. Nebraska (1923), '
          'which struck down a ban on teaching foreign languages to young children.',
          cases=[PIERCE],
          quotes=[Q(PIERCE, 'The child is not the mere creature of the State')]),
        S('privacy', '1965 to today', 'Privacy in marriage, and the right to marry (Griswold, Loving)', 'foundation',
          'Griswold struck down Connecticut\'s ban on contraceptives as applied to married couples, finding a zone of privacy '
          'in several guarantees of the Bill of Rights. Loving struck down Virginia\'s ban on interracial marriage under both '
          'the Equal Protection and Due Process Clauses.',
          cases=[GRISWOLD, LOVING],
          quotes=[Q(GRISWOLD, 'specific guarantees in the Bill of Rights have penumbras, formed by emanations from those '
                              'guarantees that help give them life and substance.'),
                  Q(LOVING, 'The freedom to marry has long been recognized as one of the vital personal rights essential to the '
                            'orderly pursuit of happiness by free men.')]),
        S('bowers', '1986 to 2003', 'No right to same-sex intimacy (Bowers)', 'replaced',
          'Bowers upheld Georgia\'s sodomy law as applied to a gay man, saying the claimed right had no roots in the Nation\'s '
          'history. Lawrence overruled it.',
          cases=[BOWERS],
          quotes=[Q(LAWRENCE, 'Bowers was not correct when it was decided, and it is not correct today.')],
          by='lawrence'),
        S('glucksberg', '1997 to today', 'Deeply rooted and carefully described (Glucksberg)', 'current',
          'Glucksberg upheld Washington\'s ban on assisted suicide, holding that the right claimed was not deeply rooted in '
          'history and tradition. Dobbs relied on this test.',
          cases=[GLUCKSBERG],
          quotes=[Q(GLUCKSBERG, 'the Due Process Clause specially protects those fundamental rights and liberties which are, '
                                'objectively, “deeply rooted in this Nation’s history and tradition,”')]),
        S('lawrence', '2003 to today', 'Liberty and reasoned judgment (Lawrence, Obergefell)', 'narrowed',
          'Lawrence struck down Texas\'s ban on same-sex intimacy. Obergefell held that states must license and recognize '
          'same-sex marriages, saying that history and tradition guide but do not set the outer limits of the inquiry. '
          'Dobbs left these decisions in place but returned to Glucksberg\'s method.',
          cases=[LAWRENCE, OBERGEFELL],
          quotes=[Q(OBERGEFELL, 'History and tradition guide and discipline this inquiry but do not set its outer boundaries.')],
          by='dobbs'),
        S('dobbs', '2022 to today', 'History and tradition again (Dobbs)', 'current',
          'Dobbs held that the right to abortion is not deeply rooted in history and tradition, overruled Roe and Casey, and '
          'said the decision does not cast doubt on precedents that do not concern abortion.',
          cases=[DOBBS],
          quotes=[Q(DOBBS, 'Historical inquiries of this nature are essential whenever we are asked to recognize a new component '
                           'of the “liberty” protected by the Due Process Clause')]),
    ],
    open=[
        O('History and tradition, or reasoned judgment?',
          'The Justices disagree about how courts should find rights the Constitution does not name.',
          [P('Reasoned judgment',
             'Obergefell said the Court must exercise reasoned judgment in identifying interests of the person so fundamental '
             'that the State must respect them.',
             [Q(OBERGEFELL, 'The nature of injustice is that we may not always see it in our own times.')]),
           P('History and tradition',
             'Chief Justice Roberts, dissenting in Obergefell, would have held to Glucksberg and left the question to '
             'legislatures.',
             [Q(OBERGEFELL, 'The majority’s decision is an act of will, not legal judgment.', 'dissent:Roberts')]),
           P('Reconsider the doctrine itself',
             'Justice Thomas would reconsider substantive due process altogether.',
             [Q(DOBBS, 'in future cases, we should reconsider all of this Court’s substantive due process precedents, including '
                       'Griswold, Lawrence, and Obergefell.', 'concurrence:Thomas')])]),
    ])

FITZPATRICK, UNION_GAS, SEMINOLE, ALDEN, ALLEN_COOPER = '1975/75-251', '1988/87-1241', '1995/94-12', '1998/98-436', '2019/18-877'

KATZ_VA, PENNEAST, TORRES = '2005/04-885', '2020/19-1039', '2021/20-603'

E['sovereign-immunity'] = dict(
    arc='After Chisholm v. Georgia (1793) let a citizen of another state sue Georgia, the Eleventh Amendment was ratified to '
        'bar such suits, and Hans v. Louisiana (1890) extended the bar to suits by a state\'s own citizens. Fitzpatrick v. '
        'Bitzer (1976) held that Congress may abrogate state immunity when it enforces the Fourteenth Amendment. '
        'Pennsylvania v. Union Gas (1989) said Congress could also do so under the Commerce Clause, but Seminole Tribe of '
        'Florida v. Florida (1996) overruled it. Alden v. Maine (1999) held that the immunity also protects states from '
        'federal claims in their own courts, and Allen v. Cooper (2020) applied Seminole Tribe to copyright. In a few fields, among them '
        'bankruptcy and the military, the Court has held that the states gave up their immunity when they '
        'ratified the Constitution.',
    now='States may not be sued by private parties without their consent, in federal or state court, on federal claims (Seminole Tribe, Alden), except where the states gave up immunity in the '
        'Constitution itself, as for bankruptcy, federally licensed eminent domain and the military (Katz, '
        'PennEast, Torres). Otherwise Congress may abrogate the immunity only by clear statement and under its power to enforce '
        'the Fourteenth Amendment (Fitzpatrick), within the limits of congruence and proportionality. Suits for '
        'prospective relief against state officers remain available under Ex parte Young.',
    steps=[
        S('chisholm', '1793 to 1795', 'Suits against states allowed (Chisholm)', 'replaced',
          'Chisholm let a South Carolina citizen sue Georgia for a debt. The Eleventh Amendment, ratified in 1795, overturned the result.',
          cases=['1789-1850/2us419'],
          by='hans'),
        S('hans', '1795 to today', 'The Eleventh Amendment, read broadly (Hans)', 'foundation',
          'The Amendment bars federal suits against a state by citizens of another state or country. Hans v. Louisiana (1890) '
          'held that a state\'s own citizens may not sue it in federal court either, even on a claim under the '
          'Constitution, although the Amendment does not say so.',
          cases=['scdb/1889-145'],
          quotes=[Q('scdb/1889-145', 'If this is the necessary consequence of the language of the Constitution and the law, the '
                                     'result is no less startling and unexpected than was the original decision of this court')]),
        S('fourteenth', '1976 to today', 'Abrogation under the Fourteenth Amendment (Fitzpatrick)', 'current',
          'Fitzpatrick held that Congress could authorize back-pay suits against states under Title VII, because Section 5 of '
          'the Fourteenth Amendment limits the states\' sovereignty.',
          cases=[FITZPATRICK],
          quotes=[Q(FITZPATRICK, 'necessarily limited by the enforcement provisions of § 5 of the Fourteenth Amendment.')]),
        S('commerce', '1989 to 1996', 'Abrogation under the Commerce Clause (Union Gas)', 'replaced',
          'Union Gas held, through a plurality and Justice White\'s concurrence, that Congress could make states liable for '
          'environmental cleanup costs under the Commerce Clause.',
          cases=[UNION_GAS],
          quotes=[Q(SEMINOLE, 'We feel bound to conclude that Union Gas was wrongly decided and that it should be, and now is, '
                              'overruled.')],
          by='seminole'),
        S('seminole', '1996 to today', 'Article I cannot abrogate (Seminole Tribe, Alden, Allen v. Cooper)', 'current',
          'Seminole Tribe held that Congress could not use the Indian Commerce Clause to let tribes sue states over gaming '
          'compacts. Alden held that Congress could not subject states to suits in their own courts, and Allen v. Cooper '
          'held that Congress could not abrogate immunity for copyright infringement.',
          cases=[SEMINOLE, ALDEN, ALLEN_COOPER],
          quotes=[Q(SEMINOLE, 'The Eleventh Amendment restricts the judicial power under Article III, and Article I cannot be '
                              'used to circumvent the constitutional limitations placed upon federal jurisdiction.'),
                  Q(ALDEN, 'the sovereign immunity of the States neither derives from, nor is limited by, the terms of the '
                           'Eleventh Amendment.')]),
        S('convention', '2006 to today', 'Immunity given up in the Constitution itself (Katz, PennEast, Torres)', 'current',
          'Some federal powers need no abrogation, because the states accepted them when they joined the Union. Central '
          'Virginia Community College v. Katz (2006) said so of bankruptcy, PennEast Pipeline v. New Jersey (2021) of '
          'eminent domain used by a federally licensed pipeline, and Torres v. Texas (2022) of the power to build a '
          'national military.',
          cases=[KATZ_VA, PENNEAST, TORRES],
          quotes=[Q(KATZ_VA, 'States agreed in the plan of the Convention not to assert any sovereign immunity defense they might '
                             'have had in proceedings brought pursuant to “Laws on the subject of Bankruptcies.”')]),
    ],
    open=[
        O('Text or structure?',
          'Seminole Tribe and Alden read the immunity as a principle of the constitutional structure. The dissents read the '
          'Eleventh Amendment as limited to its words.',
          [P('A principle older than the Amendment',
             'The majority in Alden treated the Eleventh Amendment as one example of a broader immunity the states kept at the '
             'founding.',
             [Q(ALDEN, 'a fundamental aspect of the sovereignty which the States enjoyed before '
                       'the ratification of the Constitution, and which they retain today')]),
           P('Limited to the text',
             'Justice Souter, joined by Justices Ginsburg and Breyer, argued that the Amendment bars only suits by '
             'citizens of other states in federal court on the basis of diversity.',
             [Q(SEMINOLE, 'The adoption of the Eleventh Amendment soon changed the result in Chisholm, not by mentioning '
                'sovereign immunity, but by eliminating citizen-state diversity jurisdiction over cases with state '
                'defendants.', 'dissent:Souter')])]),
    ])

SC_KATZ, MORGAN, KIMEL, GARRETT, HIBBS, LANE = '1965/22_orig', '1965/847', '1999/98-791', '2000/99-1240', '2002/01-1368', '2003/02-1667'

E['section-five'] = dict(
    arc='The Fourteenth and Fifteenth Amendments give Congress power to enforce them by "appropriate legislation." South '
        'Carolina v. Katzenbach (1966) upheld the Voting Rights Act under the Fifteenth Amendment, using the broad test for '
        'necessary and proper laws, and Katzenbach v. Morgan (1966) suggested that Congress could decide for itself what '
        'the Equal Protection Clause forbids. City of Boerne v. Flores (1997) rejected that reading: Congress may enforce '
        'the rights the Court has defined, and its remedies must show congruence and proportionality to the violations. '
        'The Court then struck down abrogations of state immunity for age and disability discrimination (Kimel, Garrett) '
        'and upheld others for family leave and access to courts (Hibbs, Lane).',
    now='Section 5 legislation must enforce rights as the Court interprets them, and there must be congruence and '
        'proportionality between the injury to be prevented and the means adopted (Boerne). Congress is on firmest ground '
        'when it targets classifications that get heightened scrutiny or fundamental rights, backed by a record of state '
        'violations.',
    steps=[
        S('rational-means', '1966 to 1997', 'Any rational means, and perhaps more (South Carolina v. Katzenbach, Morgan)',
          'replaced',
          'South Carolina v. Katzenbach upheld the Voting Rights Act\'s suspension of literacy tests and its preclearance '
          'rules. Katzenbach v. Morgan upheld a ban on English literacy tests for voters educated in Puerto Rico, though the '
          'Court had upheld such tests itself, saying Congress could make its own judgment.',
          cases=[SC_KATZ, MORGAN],
          quotes=[Q(SC_KATZ, 'As against the reserved powers of the States, Congress may use any rational means to effectuate the '
                             'constitutional prohibition of racial discrimination in voting.')],
          by='boerne'),
        S('boerne', '1997 to today', 'Congruence and proportionality (Boerne)', 'current',
          'Boerne struck down the Religious Freedom Restoration Act as applied to the states. The Court held that Congress '
          'may remedy or prevent violations of rights the Court recognizes, but may not change what those rights are.',
          cases=[BOERNE],
          quotes=[Q(BOERNE, 'a congruence and proportionality between the injury to be prevented or remedied and '
                            'the means adopted to that end.')]),
        S('applied', '2000 to 2004', 'Applied: some laws fail, some pass (Kimel, Garrett, Hibbs, Lane)', 'applied',
          'Kimel (2000) and Garrett (2001) held that Congress could not let state employees sue for damages under the age '
          'discrimination law or Title I of the Americans with Disabilities Act, because the record showed little '
          'unconstitutional state conduct. Hibbs (2003) upheld the family-care leave provision, which addressed sex '
          'discrimination, and Lane (2004) upheld Title II of the ADA as applied to access to the courts.',
          cases=[KIMEL, GARRETT, HIBBS, LANE],
          quotes=[Q(HIBBS, 'the States’ record of unconstitutional participation in, and fostering of, gender-based discrimination '
                           'in the administration of leave benefits is weighty enough to justify the enactment of prophylactic '
                           '§ 5 legislation.')]),
    ],
    open=[
        O('Is congruence and proportionality the right test?',
          'Justice Scalia, who joined most of Boerne, later called the test a standing invitation to judicial arbitrariness and '
          'proposed a different line.',
          [P('Keep the test',
             'The Lane majority applied congruence and proportionality and found Title II valid as applied to courts.',
             [Q(LANE, 'Title II unquestionably is valid § 5 legislation as it applies to the class of cases implicating the '
                      'accessibility of judicial services')]),
           P('Replace it',
             'Justice Scalia would limit Section 5 to laws regulating conduct that itself violates the Fourteenth Amendment, '
             'except for measures against racial discrimination.',
             [Q(LANE, 'The “congruence and proportionality” standard, like all such flabby tests, is a standing invitation to '
                      'judicial arbitrariness and policy-driven decisionmaking.', 'dissent:Scalia')])]),
    ])

BELLOTTI, AUSTIN, MCCONNELL, CITIZENS, AZ_FREE, MCCUTCHEON, CRUZ, NRSC, COLORADO_1, COLORADO_2 = '1977/76-1172', '1989/88-1569', '2003/02-1674', '2008/08-205', '2010/10-238', '2013/12-536', '2021/21-12', '2025/24-621', '1995/95-489', '2000/00-191'

E['campaign-finance'] = dict(
    arc='Buckley v. Valeo (1976) held that spending money on political speech is protected and drew the line the Court still '
        'uses: limits on contributions to candidates can be justified by the interest in preventing corruption, but limits '
        'on independent expenditures cannot. First National Bank of Boston v. Bellotti (1978) protected corporate speech '
        'on ballot measures. Austin v. Michigan Chamber of Commerce (1990) and McConnell v. FEC (2003) upheld limits on '
        'corporate spending in candidate elections, until Citizens United v. FEC (2010) overruled Austin and part of '
        'McConnell. McCutcheon v. FEC (2014) struck down aggregate contribution limits, in an opinion saying that only quid pro quo corruption or its appearance justifies limits, and NRSC v. FEC '
        '(2026) struck down limits on what political parties spend in coordination with their candidates.',
    now='Contribution limits are valid if closely drawn to prevent quid pro quo corruption or its appearance, '
        'which means they must be necessary and not disproportionate (McCutcheon, NRSC v. FEC). Limits on a '
        'party\'s spending in coordination with its candidates fail that test (NRSC v. FEC). Limits on '
        'independent expenditures, including by corporations and unions, are not (Citizens United). Disclosure '
        'requirements get exacting scrutiny and are usually upheld. The government may not limit money to level the '
        'playing field (Arizona Free Enterprise).',
    steps=[
        S('buckley', '1976 to today', 'Contributions versus expenditures (Buckley)', 'foundation',
          'Buckley upheld the Federal Election Campaign Act\'s limits on contributions and its disclosure rules, and struck '
          'down its limits on spending by candidates and independent groups.',
          cases=[BUCKLEY],
          quotes=[Q(BUCKLEY, 'the concept that government may restrict the speech of some elements of our society in order to '
                             'enhance the relative voice of others is wholly foreign to the First Amendment')]),
        S('distortion', '1990 to 2010', 'Corporate wealth may be limited (Austin, McConnell)', 'replaced',
          'Austin upheld Michigan\'s ban on corporate spending from general treasury funds in candidate elections, relying on '
          'the corrosive effect of wealth amassed in the corporate form. McConnell upheld most of the Bipartisan Campaign '
          'Reform Act, including its limits on electioneering communications by corporations and unions.',
          cases=[AUSTIN, MCCONNELL],
          quotes=[Q(AUSTIN, 'the corrosive and distorting effects of immense aggregations of wealth that are accumulated with the '
                            'help of the corporate form')],
          by='citizens'),
        S('coordinated', '2001 to 2026', 'Party spending with candidates may be limited (Colorado II)', 'replaced',
          'FEC v. Colorado Republican Federal Campaign Committee (2001), known as Colorado II, upheld limits on what a '
          'party may spend in coordination with its candidates, so that donors could not use the party to get around the '
          'limits on gifts to candidates. Colorado I (1996) had already protected what a party spends independently. NRSC v. '
          'FEC overruled whatever was left of Colorado II.',
          cases=[COLORADO_1, COLORADO_2],
          quotes=[Q(NRSC, 'To the extent that Colorado II has retained any vitality, it is now overruled.')],
          by='nrsc'),
        S('citizens', '2010 to today', 'No limits on independent expenditures (Bellotti, Citizens United)', 'current',
          'Citizens United held that a nonprofit corporation could air a film critical of Hillary Clinton during the 2008 '
          'primaries, overruling Austin and the part of McConnell that upheld the corporate spending limits. It relied on '
          'Bellotti.',
          cases=[BELLOTTI, CITIZENS],
          quotes=[Q(CITIZENS, 'independent expenditures, including those made by corporations, do not give rise to corruption '
                              'or the appearance of corruption.')]),
        S('quid-pro-quo', '2011 to today', 'Only quid pro quo corruption (Arizona Free Enterprise, McCutcheon, Cruz)', 'current',
          'Arizona Free Enterprise struck down matching funds that rose with an opponent\'s spending. McCutcheon struck down '
          'limits on the total a donor could give to all candidates and committees, and FEC v. Ted Cruz for Senate (2022) '
          'struck down a limit on repaying a candidate\'s loans to his campaign after the election.',
          cases=[AZ_FREE, MCCUTCHEON, CRUZ],
          quotes=[Q(MCCUTCHEON, 'Congress may target only a specific type of corruption—“quid pro quo ” corruption.',
                    'plurality::Roberts')]),
        S('nrsc', '2026 to today', 'No limits on coordinated party spending (NRSC v. FEC)', 'current',
          'The Court held, six to three, that federal limits on a party\'s spending in coordination with its candidates '
          'violate the First Amendment. It agreed that the government may stop donors from evading the limits on '
          'contributions to candidates, but found that those limits, the rules on earmarked gifts and disclosure are enough. '
          'Justice Kagan, dissenting, argued that a party can now pay a candidate\'s bills with large gifts the candidate '
          'could not accept directly.',
          cases=[NRSC],
          quotes=[Q(NRSC, 'we conclude that the political-party coordinated-expenditure limits are “disproportionate” and are '
                          'not “necessary” and “narrowly tailored” for the circumvention interest it seeks to protect.'),
                  Q(NRSC, 'But today, the Court rewrites the rules, to allow circumvention of the contribution limits.',
                    'dissent:Kagan')]),
    ],
    open=[
        O('What counts as corruption?',
          'Citizens United and McCutcheon limited the government\'s interest to quid pro quo corruption. The dissents would '
          'include undue influence and access bought with money.',
          [P('Quid pro quo only',
             'The majority said that ingratiation and access are not corruption.',
             [Q(CITIZENS, 'Ingratiation and access, in any event, are not corruption.')]),
           P('A broader view',
             'Justice Stevens, for four Justices, argued that corporate spending can corrupt the political process without an '
             'explicit exchange.',
             [Q(CITIZENS, 'The Court’s ruling threatens to undermine the integrity of elected institutions across the Nation.',
                'part:Stevens')])]),
    ])


# ---- Added Dec 24, 2026 (fourth round, batch 4): equal protection, free speech, separation of powers, presidential
# immunity, and war powers and foreign affairs. Picks and summaries by Claude; the page labels every summary AI.

PLESSY, BROWN1, KOREMATSU, TRUMP_HAWAII = '1850-1900/163us537', '1940-1955/347us483', '1940-1955/323us214', '2017/17-965'
BEACH, MORENO, CLEBURNE, ROMER = '1992/92-603', '1972/72-534', '1984/84-468', '1995/94-1039'
WASH_DAVIS, ARLINGTON, FEENEY, RODRIGUEZ = '1975/74-1492', '1976/75-616', '1978/78-233', '1972/71-1332'
CRAIG, ADARAND, VMI, SFFA_H, SKRMETTI, BPJ = '1976/75-628', '1994/93-1841', '1995/94-1941', '2022/20-1199', '2024/23-477', '2025/24-43'

E['equal-protection'] = dict(
    arc='Plessy v. Ferguson (1896) upheld laws requiring "equal but separate" railway cars, and Brown v. Board of Education '
        '(1954) held that separate public schools are inherently unequal. Korematsu v. United States (1944) said that '
        'racial restrictions are "immediately suspect" yet upheld the wartime exclusion of Japanese Americans; the Court '
        'repudiated Korematsu in Trump v. Hawaii (2018). Over the twentieth century the Court sorted classifications into '
        'tiers: strict scrutiny for race and national origin, intermediate scrutiny for sex, and rational-basis review for '
        'everything else, a test that is sometimes applied with more force where a law rests on animus (Moreno, Cleburne, '
        'Romer). West Virginia v. B.P.J. (2026) applied intermediate scrutiny to uphold laws keeping girls\' and women\'s '
        'school sports teams for biological females. Washington v. Davis (1976) held that a law neutral on its face violates the Clause only if adopted with a '
        'discriminatory purpose, and San Antonio v. Rodriguez (1973) declined to make wealth a suspect class or education a '
        'fundamental right.',
    now='Classifications by race or national origin get strict scrutiny; classifications by sex get intermediate scrutiny, '
        'which asks whether the line drawn fits the government\'s interests in general, not for each person (B.P.J.); '
        'others are upheld if there is any reasonably conceivable rational basis for them (Beach Communications, Skrmetti). A law that '
        'is neutral on its face is reviewed as a racial or sex classification only if it was adopted because of, not merely '
        'in spite of, its effect on a group (Davis, Feeney). A law born of a bare desire to harm a politically unpopular '
        'group fails even rational-basis review (Moreno, Romer).',
    steps=[
        S('separate', '1896 to 1954', 'Separate but equal (Plessy)', 'replaced',
          'Plessy upheld Louisiana\'s law requiring railways to provide "equal but separate" cars for white and Black '
          'passengers, by a vote of seven to one. Justice Harlan dissented alone.',
          cases=[PLESSY],
          quotes=[Q(PLESSY, 'Our Constitution is color-blind, and neither knows nor tolerates classes among citizens.',
                    'dissent:Harlan')],
          by='brown'),
        S('brown', '1954 to today', 'Separate is inherently unequal (Brown)', 'foundation',
          'Brown held unanimously that state laws segregating public schools by race violate the Equal Protection Clause, '
          'and set the question of relief for further argument, decided the next year in Brown II.',
          cases=[BROWN1],
          quotes=[Q(BROWN1, 'We conclude that in the field of public education the doctrine of “separate but equal” has no '
                            'place. Separate educational facilities are inherently unequal.')]),
        S('suspect', '1944 to 2018', 'Suspect, yet upheld (Korematsu)', 'abandoned',
          'Korematsu, decided six to three, upheld the conviction of Fred Korematsu for staying in a military zone in '
          'California from which people of Japanese ancestry had been excluded, ruling on the exclusion order alone and leaving '
          'the detention orders undecided. Justice Roberts, dissenting, said the conflicting orders were a trap to put Korematsu '
          'in a camp; Justice Murphy called the decision a legalization of racism; Justice Jackson warned that the principle '
          'would lie about like a loaded weapon. In Trump v. Hawaii (2018), a five to four decision that reversed an injunction against a presidential ban on '
          'entry from several countries, finding a sufficient national-security reason under rational-basis review, the '
          'majority said that Korematsu was gravely wrong the day it was decided and has been overruled in '
          'the court of history. Justice Sotomayor, dissenting, said the Court had replaced one gravely wrong decision with '
          'another.',
          cases=[KOREMATSU],
          quotes=[Q(KOREMATSU, 'all legal restrictions which curtail the civil rights of a single racial group are immediately '
                               'suspect.'),
                  Q(TRUMP_HAWAII, 'Korematsu was gravely wrong the day it was decided')]),
        S('race', '1995 to today', 'Strict scrutiny for every racial classification (Adarand, Students for Fair Admissions)',
          'current',
          'Adarand Constructors v. Pena (1995), five to four, held that every racial classification, federal or state, gets '
          'strict scrutiny, overruled Metro Broadcasting\'s lighter test for benign federal preferences and sent the case back; '
          'Justice Stevens, dissenting, said the Court ignored the difference between oppression and assistance. Students for Fair Admissions (2023), six to three in '
          'the North Carolina case and six to two in Harvard\'s, where Justice Jackson took no part, applied that test to '
          'strike down race-conscious admissions at both schools; Justices Sotomayor, Kagan and Jackson dissented.',
          cases=[ADARAND, SFFA_H],
          quotes=[Q(ADARAND, 'all racial classifications, imposed by whatever federal, state, or local governmental actor, must '
                  'be analyzed by a reviewing court under strict scrutiny.')]),
        S('sex', '1976 to today', 'Intermediate scrutiny for sex (Craig, Virginia, B.P.J.)', 'current',
          'Craig v. Boren (1976), seven to two, struck down an Oklahoma law that barred selling 3.2 percent beer to men under '
          '21 but to women only under 18, and set the intermediate standard for sex classifications. United States v. Virginia (1996), seven '
          'to one, held that Virginia Military Institute\'s exclusion of women lacked an exceedingly persuasive justification '
          'and that a separate program for women at Mary Baldwin College did not cure it; Chief Justice Rehnquist concurred '
          'only in the judgment, and Justice Scalia, dissenting alone, said the Court had in effect made intermediate scrutiny '
          'strict. '
          'United States v. Skrmetti (2025), six to three, '
          'upheld Tennessee\'s ban on certain medical treatments for transgender minors under rational-basis review, '
          'holding that the law classifies by age and medical use, not by sex or transgender status; Justice Sotomayor, '
          'dissenting with Justice Jackson and in part Justice Kagan, said the law plainly classifies by sex and by '
          'transgender status. Justice Alito joined only part, assuming the law classifies by transgender status but '
          'finding that status does not call for heightened review, and Justice Kagan would have sent the case back without '
          'deciding how the law fares under that review. West Virginia v. B.P.J. (2026), six to three on this question, upheld '
          'West Virginia and Idaho laws limiting girls\' and women\'s school teams to biological females. The Court applied '
          'intermediate scrutiny, found the sex line substantially related to safety and fair competition, and said no exception was '
          'required for transgender athletes who had taken puberty blockers or hormones; it left open which level of review '
          'applies to classifications by transgender status. Justice Sotomayor, for three Justices, said the majority had weakened '
          'heightened scrutiny and should have let the trial court resolve the disputed facts first.',
          cases=[CRAIG, VMI, SKRMETTI, BPJ],
          quotes=[Q(CRAIG, 'classifications by gender must serve important governmental objectives and must be substantially '
                  'related to achievement of those objectives.'),
                  Q(SKRMETTI, 'SB1 does not classify on any bases that warrant heightened review.'),
                  Q(BPJ, 'as long as the relationship is sufficient as a general matter, the State is not constitutionally '
                  'required to grant individualized exemptions to specific athletes or subclasses.'),
                  Q(BPJ, 'the Equal Protection Clause demands much more when a State deploys a sex classification to achieve '
                  'legislative aims.', 'part:Sotomayor')]),
        S('tiers', '1970s to today', 'Tiers of review, with rational basis for most laws (Beach Communications)', 'current',
          'Beach Communications (1993) reversed a ruling against the Cable Act\'s exemption for cable systems serving buildings '
          'under common ownership, holding that a federal classification that neither burdens a fundamental right nor '
          'targets a suspect class is valid if any reasonably conceivable state of facts could justify it. San Antonio v. Rodriguez (1973), decided five to four, upheld Texas\'s school-funding system, holding that '
          'wealth is not a suspect class and education is not a fundamental right under the Constitution. Justice White, for '
          'three Justices, said the system failed even rational-basis review because poor districts had no real way to '
          'raise more, and Justices Brennan and Marshall would have treated education as fundamental.',
          cases=[BEACH, RODRIGUEZ],
          quotes=[Q(BEACH, 'equal protection is not a license for courts to judge the wisdom, fairness, or logic of '
                           'legislative choices.')]),
        S('animus', '1973 to today', 'Rational basis with bite where a law rests on animus (Moreno, Cleburne, Romer)',
          'current',
          'Moreno (1973) struck down a provision of the Food Stamp Act aimed at "hippie communes," over a dissent by '
          'Justice Rehnquist and the Chief Justice. Cleburne (1985) struck down a city\'s refusal of a '
          'permit for a group home for people with intellectual disabilities, while declining to treat intellectual '
          'disability as a quasi-suspect class; it held the permit rule invalid only as applied to that home. Justice Marshall, '
          'for three Justices, would have called the review what it was, heightened scrutiny, and struck the rule down on its face. '
          'Romer v. Evans (1996), six to three, struck down a Colorado constitutional amendment barring protections for gay, lesbian '
          'and bisexual people; Justice Scalia, dissenting for three Justices, called it a modest attempt to preserve traditional '
          'mores that Bowers v. Hardwick allowed.',
          cases=[MORENO, CLEBURNE, ROMER],
          quotes=[Q(MORENO, 'a bare congressional desire to harm a politically unpopular group cannot constitute a legitimate '
                            'governmental interest.')]),
        S('purpose', '1976 to today', 'Discriminatory purpose, not impact alone (Davis, Arlington Heights, Feeney)', 'current',
          'Washington v. Davis (1976) upheld the District of Columbia\'s police recruiting test, which more Black applicants '
          'failed, holding that disparate impact alone does not deny equal protection; Justices Brennan and Marshall '
          'dissented on the statutory question. Arlington Heights (1977) listed the evidence courts may use to find a '
          'purpose, and Feeney (1979) upheld a veterans\' preference that favored men, because the state did not adopt it '
          'because of its effect on women.',
          cases=[WASH_DAVIS, ARLINGTON, FEENEY],
          quotes=[Q(WASH_DAVIS, 'our cases have not embraced the proposition that a law or other official act, without regard to '
                                'whether it reflects a racially discriminatory purpose, is unconstitutional solely because it has '
                                'a racially disproportionate impact.')]),
    ],
    open=[
        O('Fixed tiers or a sliding scale?',
          'Rodriguez kept the tiers and refused to add wealth or education to them. Justice Marshall argued that the Court '
          'already applied a spectrum of standards.',
          [P('Keep the tiers',
             'The majority said that it is not for the Court to create substantive constitutional rights in the name of '
             'guaranteeing equal protection.',
             [Q(RODRIGUEZ, 'It is not the province of this Court to create substantive constitutional rights in the name of '
                           'guaranteeing equal protection of the laws.')]),
           P('A spectrum of standards',
             'Justice Marshall, dissenting with Justice Douglas, said the degree of care should depend on the importance of the interest and the '
             'invidiousness of the classification.',
             [Q(RODRIGUEZ, 'this Court’s decisions in the field of equal protection defy such easy categorization.', 'dissent:Marshall')])]),
    ])

CHAPLINSKY, OBRIEN, MOSLEY, WARD, RAV, STEVENS_US, BROWN_EMA, REED_G, AUSTIN_REAGAN = (
    '1940-1955/315us568', '1967/232', '1971/70-87', '1988/88-226', '1991/90-7675', '2009/08-769', '2010/08-1448',
    '2014/13-502', '2021/20-1029')
FSC_PAXTON, CHILES = '2024/23-1122', '2025/24-539'

E['free-speech'] = dict(
    arc='Chaplinsky v. New Hampshire (1942) described "certain well-defined and narrowly limited classes of speech," such '
        'as obscenity and fighting words, whose punishment raises no constitutional problem. Outside those classes the Court '
        'came to sort laws by whether they target what is said. Police Department of Chicago v. Mosley (1972) said the '
        'government may not restrict expression because of its message or content, and Ward v. Rock Against Racism (1989) '
        'let content-neutral rules of time, place and manner stand if narrowly tailored. United States v. Stevens (2010) '
        'refused to add new unprotected categories. Reed v. Town of Gilbert (2015) held that a law is content based if it '
        'draws distinctions by subject or message on its face, and City of Austin v. Reagan National Advertising (2022) '
        'held that a rule based on a sign\'s location is not content based just because one must read the sign to apply it. '
        'Chiles v. Salazar (2026) held that a ban on conversion therapy, applied to a counselor who only talks with her clients, '
        'discriminates by viewpoint, the most serious kind of content-based rule.',
    now='Content-based laws are presumptively unconstitutional and must survive strict scrutiny (Reed). Laws that favor one '
        'viewpoint over another are the most suspect of all, even when the speaker is a licensed professional (Chiles). Content-neutral '
        'rules of time, place and manner are valid if narrowly tailored to a significant interest and leave ample other '
        'channels (Ward). A small set of historically recognized categories, such as incitement, true threats, obscenity and '
        'defamation, is outside the protection, and the Court will not create new ones by weighing value against harm '
        '(Stevens).',
    steps=[
        S('categories', '1942 to today', 'Narrow unprotected categories (Chaplinsky)', 'foundation',
          'Chaplinsky upheld the conviction of a Jehovah\'s Witness who called a city marshal a "damned Fascist," holding '
          'that fighting words are not protected.',
          cases=[CHAPLINSKY],
          quotes=[Q(CHAPLINSKY, 'There are certain well-defined and narrowly limited classes of speech, the prevention and '
                                'punishment of which have never been thought to raise any Constitutional problem.')]),
        S('conduct', '1968 to today', 'Conduct with a speech element (O\'Brien)', 'current',
          'O\'Brien (1968), seven to one, upheld a conviction for burning a draft card, holding that a regulation of conduct that incidentally '
          'limits expression is valid if it furthers an important interest unrelated to suppressing speech and is no greater '
          'than essential. Free Speech Coalition v. Paxton (2025), six to three, relied on O\'Brien to apply intermediate scrutiny to a '
          'Texas law requiring sexually explicit websites to check visitors\' ages, calling the burden on adults incidental; '
          'Justice Kagan, dissenting for three Justices, said the law regulates speech by content and called for strict scrutiny.',
          cases=[OBRIEN, FSC_PAXTON],
          quotes=[Q(OBRIEN, 'when “speech” and “nonspeech” elements are combined in the same course of conduct, a sufficiently '
                            'important governmental interest in regulating the nonspeech element can justify incidental '
                            'limitations on First Amendment freedoms.')]),
        S('content', '1972 to today', 'No restriction because of content (Mosley, Ward)', 'current',
          'Mosley struck down, under the Equal Protection Clause read with the First Amendment, a Chicago ordinance that '
          'barred picketing near schools except for labor picketing. Ward (1989) upheld '
          'New York City\'s requirement that concerts in Central Park use the city\'s sound system and technician, as a '
          'content-neutral rule of time, place and manner, over a dissent by Justice Marshall.',
          cases=[MOSLEY, WARD],
          quotes=[Q(MOSLEY, 'above all else, the First Amendment means that government has no power to restrict expression '
                            'because of its message, its ideas, its subject matter, or its content.'),
                  Q(WARD, 'a regulation of the time, place, or manner of protected speech must be narrowly tailored to serve '
                          'the government’s legitimate, content-neutral interests but that it need not be the least restrictive '
                          'or least intrusive means of doing so.')]),
        S('no-new', '2010 to today', 'No new categories (Stevens, Brown v. EMA)', 'current',
          'United States v. Stevens (2010), eight to one, struck down a federal ban on depictions of animal cruelty as overbroad, refusing to treat such depictions as '
          'a new unprotected category; Justice Alito, dissenting alone, would have read the law narrowly and held that crush '
          'videos, so closely tied to the crimes they record, may be banned. Brown v. Entertainment Merchants Association (2011), '
          'seven to two, struck down California\'s ban on selling violent video games to minors; Justice Alito, joined by the '
          'Chief Justice, agreed only that the law was too vague. Justice Thomas, dissenting, said the founders saw no right to '
          'speak to children without going through their parents, and Justice Breyer would have upheld the law. R.A.V. v. St. Paul (1992) had already held, for five Justices, that even within an unprotected category '
          'the government may not single out disfavored viewpoints; the other four agreed only that the ordinance was overbroad.',
          cases=[STEVENS_US, BROWN_EMA, RAV],
          quotes=[Q(STEVENS_US, 'The First Amendment’s guarantee of free speech does not extend only to categories of speech that '
                                'survive an ad hoc balancing of relative social costs and benefits.')]),
        S('reed', '2015 to today', 'Content based on its face (Reed v. Town of Gilbert)', 'narrowed',
          'Reed struck down a town sign code that treated directional signs for church services more strictly than '
          'political or ideological signs. The Court held that a law that draws distinctions based on the message a speaker '
          'conveys is content based, whatever the government\'s motive. The judgment was unanimous, but Justices Breyer and '
          'Kagan (with Justice Ginsburg) concurred only in the judgment.',
          cases=[REED_G],
          quotes=[Q(REED_G, 'Government regulation of speech is content based if a law applies to particular speech because of '
                            'the topic discussed or the idea or message expressed.')],
          by='austin'),
        S('austin', '2022 to today', 'Location is not content (City of Austin)', 'current',
          'City of Austin held, six to three, that a sign code distinguishing signs on the premises of a business from '
          'off-premises signs is not content based just because one must read the sign to apply it, and sent the case back '
          'for intermediate scrutiny. Justice Thomas, dissenting for three Justices, said the Court had rewritten Reed\'s clear '
          'rule; Justice Alito agreed the facial ruling had to be reversed but said the code discriminates by content in '
          'some applications.',
          cases=[AUSTIN_REAGAN],
          quotes=[Q(AUSTIN_REAGAN, 'This Court’s First Amendment precedents and doctrines have consistently recognized that '
                                   'restrictions on speech may require some evaluation of the speech and nonetheless remain '
                                   'content neutral.')]),
        S('viewpoint', '2026 to today', 'Viewpoint discrimination in a licensed profession (Chiles v. Salazar)', 'current',
          'Chiles held, eight to one, that Colorado\'s ban on conversion therapy for minors, as applied to a licensed counselor '
          'who uses only talk therapy, regulates what she says and which views she may express. The Court rejected the '
          'argument that the law regulates professional conduct and touches speech only incidentally, reversed a ruling that had '
          'used rational-basis review, and sent the case back. Justice Kagan, joined by Justice Sotomayor, concurred, saying a '
          'content-based but viewpoint-neutral law on health care would be a harder question. Justice Jackson, dissenting alone, '
          'would have treated the law as ordinary regulation of medical treatment.',
          cases=[CHILES],
          quotes=[Q(CHILES, 'Her speech does not become conduct just because the State may call it that.'),
                  Q(CHILES, 'Because viewpoint-based laws always raise that specter, they are the most suspect of all speech '
                            'regulations.', 'concurrence:Kagan'),
                  Q(CHILES, 'she is providing therapy to minors as a licensed healthcare professional.', 'dissent:Jackson')]),
    ],
    open=[
        O('How broad is the content-based rule?',
          'Reed read "content based" broadly; Justice Kagan, concurring in the judgment, warned that it would doom ordinary '
          'sign laws. City of Austin said it was applying Reed and rejected the reading that any rule requiring one to read a sign is content based; the dissent said it departed from Reed.',
          [P('Any distinction by subject or message',
             'Justice Thomas, dissenting in City of Austin, would have held to Reed\'s reading.',
             [Q(AUSTIN_REAGAN, 'This misinterprets Reed’s clear rule for content-based restrictions and replaces it with an '
                               'incoherent and malleable standard.', 'dissent:Thomas')]),
           P('Strict scrutiny where censorship is a real risk',
             'Justice Kagan, concurring in the judgment in Reed, would reserve strict scrutiny for laws that threaten to '
             'suppress ideas.',
             [Q(REED_G, 'We can administer our content-regulation doctrine with a dose of common sense', 'concurrence:Kagan')])]),
    ])

YOUNGSTOWN, CHADHA, CLINTON_NY, ZIVOTOFSKY = '1940-1955/343us579', '1981/80-1832', '1997/97-1374', '2014/13-628'

E['separation-of-powers'] = dict(
    arc='Youngstown Sheet & Tube Co. v. Sawyer (1952) held that President Truman could not seize the steel mills without '
        'authority from Congress, and Justice Jackson\'s concurrence set out three categories of presidential power that '
        'courts still use. Since then the Court has moved between two approaches. INS v. Chadha (1983) and Clinton v. City of '
        'New York (1998) applied the text strictly, striking down the legislative veto and the line item veto as departures '
        'from bicameralism and presentment. Morrison v. Olson (1988) and Mistretta v. United States (1989) asked instead '
        'whether an arrangement disrupted the balance among the branches. Zivotofsky v. Kerry (2015) applied Jackson\'s '
        'third category and upheld the President\'s exclusive power to recognize foreign governments.',
    now='The President\'s power is at its height when he acts with Congress\'s authorization, uncertain when Congress is '
        'silent, and at its lowest when he acts against Congress\'s will, where he may rely only on powers Congress cannot '
        'touch (Youngstown, Zivotofsky). Congress may act with legal effect only through bicameral passage and presentment '
        'to the President (Chadha, Clinton). Removal and appointment questions have their own map.',
    steps=[
        S('youngstown', '1952 to today', 'Three categories of presidential power (Youngstown)', 'foundation',
          'Youngstown, decided six to three, held that President Truman\'s order to seize the steel mills during the Korean '
          'War was not authorized by statute or the Constitution. Justice Black wrote for the Court; the other five '
          'Justices in the majority each wrote separately, Justice Clark concurring only in the judgment because Congress had '
          'laid down other ways to meet the crisis. Chief Justice Vinson, joined by Justices Reed and Minton, dissented, '
          'saying the President had acted only to keep Congress\'s defense and price-control programs from collapse until '
          'Congress could act.',
          cases=[YOUNGSTOWN],
          quotes=[Q(YOUNGSTOWN, 'When the President acts pursuant to an express or implied authorization of Congress, his '
                                'authority is at its maximum, for it includes all that he possesses in his own right plus all '
                                'that Congress can delegate.', 'concurrence:Jackson')]),
        S('formal', '1983 to today', 'Bicameralism and presentment (Chadha, Clinton v. City of New York)', 'current',
          'INS v. Chadha (1983), seven to two, struck down a provision that let one house of Congress overturn the Attorney '
          'General\'s decision to let a deportable alien stay; Justice Powell concurred only in the judgment, on the narrower '
          'ground that the House had acted as a court. Justice White dissented, warning that it doomed nearly 200 such provisions, and Justice Rehnquist dissented on '
          'severability. Clinton (1998), six to three, struck '
          'down the Line Item Veto Act, which let the President cancel spending items and narrow tax breaks after signing a '
          'bill, holding that a cancellation repealed part of a law without the steps Article I requires. Justice Scalia, '
          'joined by Justice O\'Connor, would have upheld cancelling spending as no different from letting the President '
          'decline to spend, and Justice Breyer said the Act broke neither the text nor the separation of powers.',
          cases=[CHADHA, CLINTON_NY],
          quotes=[Q(CHADHA, 'the legislative power of the Federal Government be exercised in accord with a single, finely '
                            'wrought and exhaustively considered, procedure.')]),
        S('functional', '1988 to today', 'Balance among the branches (Morrison, Mistretta)', 'narrowed',
          'Morrison v. Olson (1988), seven to one, upheld the independent counsel law, holding the counsel an inferior officer '
          'whom a special court could appoint and asking whether the removal limit impeded the President\'s ability to '
          'perform his constitutional duty; Justice Scalia, dissenting alone, said prosecution is purely executive power, '
          'all of which the Constitution gives the President, and that the Court had put a standardless balancing test in '
          'its place. Mistretta (1989), '
          'eight to one, upheld the Sentencing Commission, a rulemaking body placed in the Judicial Branch with judges among '
          'its members, finding neither an excessive delegation nor a threat to the Judiciary\'s integrity; Justice Scalia, '
          'dissenting, said Congress had created a body with no power except making law, a sort of junior-varsity Congress. Later removal cases have '
          'confined Morrison: Seila Law (2020) declined to extend it beyond inferior officers with limited duties, and Trump v. '
          'Slaughter (2026) overruled Humphrey\'s Executor, the older case on independent agencies.',
          cases=['1987/87-1279', '1988/87-7028'],
          quotes=[Q('1987/87-1279', 'the real question is whether the removal restrictions are of such a nature that they '
                                    'impede the President’s ability to perform his constitutional duty'),
                  Q('1987/87-1279', 'But this wolf comes as a wolf.', 'dissent:Scalia'),
                  Q('1988/87-7028', 'our constitutional system imposes upon the Branches a degree of overlapping responsibility, '
                                    'a duty of interdependence as well as independence')]),
        S('zivotofsky', '2015 to today', 'Power at its lowest ebb, and still enough (Zivotofsky)', 'current',
          'Zivotofsky, six to three, held that a statute letting Americans born in Jerusalem list "Israel" on their passports '
          'intruded on the President\'s exclusive power to recognize foreign states, though the President\'s power was at its '
          'lowest ebb. Justice Kennedy wrote for five; Justice Thomas concurred in the judgment only as to passports, which he '
          'placed in the President\'s residual foreign-affairs power, and would have upheld the law for consular birth reports. '
          'Chief Justice Roberts, joined by Justice Alito, said the Court had for the first time let a President defy an Act of '
          'Congress in foreign affairs, and Justice Scalia, joined by both, said the passport entry had nothing to do with '
          'recognition.',
          cases=[ZIVOTOFSKY],
          quotes=[Q(ZIVOTOFSKY, 'The text and structure of the Constitution grant the President the power to recognize foreign '
                                'nations and governments.')]),
    ],
    open=[
        O('Text or function?',
          'Chadha read the Constitution\'s procedures strictly. Justice White, dissenting, argued that the legislative veto '
          'was a practical response to the growth of delegated power.',
          [P('Follow the procedures the text sets out',
             'The majority said that convenience and efficiency are not the primary objectives of democratic government.',
             [Q(CHADHA, 'Convenience and efficiency are not the primary objectives—or the hallmarks—of democratic government')]),
           P('Allow practical arrangements',
             'Justice White said the legislative veto let Congress keep control over lawmaking it had delegated.',
             [Q(CHADHA, 'Today the Court not only invalidates § 244(c)(2) of the Immigration and Nationality Act, but also sounds '
                        'the death knell for nearly 200 other statutory provisions', 'dissent:White')])]),
    ])

US_NIXON, FITZGERALD, CLINTON_JONES, VANCE, MAZARS, TRUMP_US = '1973/73-1766', '1981/79-1738', '1996/95-1853', '2019/19-635', '2019/19-715', '2023/23-939'

E['presidential-immunity'] = dict(
    arc='United States v. Nixon (1974) held, eight to zero, that executive privilege is presumptive but must yield to a '
        'demonstrated need for evidence in a criminal trial. Nixon v. Fitzgerald (1982), decided five to four, gave a former '
        'President absolute immunity from damages suits for acts within the outer perimeter of his official '
        'responsibility. Clinton v. Jones (1997) refused to extend that immunity to suits over conduct before taking '
        'office. Trump v. Vance and Trump v. Mazars (2020) rejected absolute immunity from a state grand jury subpoena and '
        'set a test for congressional subpoenas of presidential records. Trump v. United States (2024) held that a former '
        'President has absolute immunity from prosecution for acts within his conclusive and preclusive authority, at least '
        'presumptive immunity for other official acts, and none for unofficial acts.',
    now='A President has absolute immunity from civil damages for official acts (Fitzgerald), but not for unofficial '
        'conduct (Clinton v. Jones). In criminal cases, a former President has absolute immunity for acts within his '
        'conclusive and preclusive constitutional authority and at least presumptive immunity for his other official acts; '
        'there is no immunity for unofficial acts (Trump v. United States). Executive privilege is presumptive and can yield '
        'to the needs of a criminal proceeding (United States v. Nixon).',
    steps=[
        S('privilege', '1974 to today', 'A presumptive privilege that yields in a criminal trial (United States v. Nixon)',
          'foundation',
          'United States v. Nixon ordered President Nixon to comply with a trial subpoena for the White House tapes. Justice '
          'Rehnquist did not take part.',
          cases=[US_NIXON],
          quotes=[Q(US_NIXON, 'neither the doctrine of separation of powers, nor the need for confidentiality of high-level '
                              'communications, without more, can sustain an absolute, unqualified Presidential privilege of '
                              'immunity from judicial process under all circumstances.')]),
        S('civil', '1982 to today', 'Absolute civil immunity for official acts (Fitzgerald)', 'current',
          'Nixon v. Fitzgerald (1982), five to four, barred a damages suit against a former President by an Air Force '
          'analyst who said he was fired for testifying to Congress about cost overruns, holding the immunity reaches the '
          'outer perimeter of the President\'s official responsibility. Justice White, dissenting for four Justices, said '
          'attaching absolute immunity to the office rather than to particular functions places the President above the law.',
          cases=[FITZGERALD],
          quotes=[Q(FITZGERALD, 'we hold that petitioner, as a former President of the United States, is entitled to absolute '
                                'immunity from damages liability predicated on his official acts.')]),
        S('unofficial', '1997 to today', 'No immunity for unofficial conduct (Clinton v. Jones, Vance, Mazars)', 'current',
          'Clinton v. Jones held, without dissent, that a sitting President has no immunity from a civil suit over events before '
          'he took office, and that putting off the trial until his term ended was an abuse of discretion; Justice Breyer, '
          'concurring in the judgment, would have courts schedule around the President\'s duties once he shows a conflict. Trump v. Vance (2020), decided seven to two, held that a sitting President is not absolutely immune '
          'from a state criminal subpoena for his personal records; Justices Thomas and Alito dissented, Thomas because he '
          'would let courts block enforcement while the President\'s duties demand it, and Alito because he would require the '
          'prosecutor to make a heightened showing of need. All nine agreed there was no absolute immunity, and Justices '
          'Kavanaugh and Gorsuch, concurring in the judgment, would have applied the Nixon demonstrated, specific need test. Trump v. Mazars (2020), also seven to '
          'two, sent back House subpoenas for those records for the lower courts to weigh four considerations it set out; '
          'Justice Thomas, dissenting, said Congress may seek such private papers only through impeachment, and Justice Alito '
          'would have required the House to show much more first.',
          cases=[CLINTON_JONES, VANCE, MAZARS],
          quotes=[Q(CLINTON_JONES, 'we have never suggested that the President, or any other official, has an immunity that '
                                   'extends beyond the scope of any action taken in an official capacity.')]),
        S('criminal', '2024 to today', 'Immunity from prosecution for official acts (Trump v. United States)', 'current',
          'Trump v. United States, decided six to three, held that a former President is absolutely immune for acts within '
          'his conclusive and preclusive constitutional authority, at least presumptively immune for his other official '
          'acts, and not immune for unofficial acts. It held the former President absolutely immune for his alleged '
          'dealings with the Justice Department and presumptively immune for pressing the Vice President, sent the rest of '
          'the indictment back for the courts below to sort, and barred using immune acts as evidence. Justice Barrett '
          'joined all but that evidence ruling; Justice Thomas, concurring, also questioned whether the Special Counsel '
          'held a lawful office. Justice Sotomayor dissented for three Justices, and Justice Jackson dissented separately.',
          cases=[TRUMP_US],
          quotes=[Q(TRUMP_US, 'As for a President’s unofficial acts, there is no immunity.')]),
    ],
    open=[
        O('Should a former President be immune from criminal prosecution?',
          'Trump v. United States divided the Court six to three.',
          [P('Immunity protects an energetic executive',
             'The majority said the President must be able to act without fear of later prosecution for his official '
             'decisions.',
             [Q(TRUMP_US, 'The President is not above the law.')]),
           P('No one is above the law',
             'Justice Sotomayor, for three Justices, argued that the decision makes the President a king above the law in '
             'every use of official power.',
             [Q(TRUMP_US, 'In every use of official power, the President is now a king above the law.', 'dissent:Sotomayor')])]),
    ])

PRIZE, CURTISS, QUIRIN, DAMES, HAMDAN, BOUMEDIENE = '1850-1900/67us635', '1900-1940/299us304', '1940-1955/317us1', '1980/80-2078', '2005/05-184', '2007/06-1195'

E['war-foreign-affairs'] = dict(
    arc='The Prize Cases (1863) upheld President Lincoln\'s blockade of Southern ports without a declaration of war. United '
        'States v. Curtiss-Wright Export Corp. (1936) spoke of the President as the "sole organ" of the nation in foreign '
        'relations, language the Court later declined to follow in full (Zivotofsky, 2015). Youngstown (1952) set limits on '
        'the President at home, and Dames & Moore v. Regan (1981) upheld the agreement that ended the Iran hostage crisis on '
        'the strength of congressional acquiescence. After 2001 the Court held that detainees have rights the courts will '
        'enforce: Hamdi v. Rumsfeld (2004), where a plurality held that a citizen held in this country as an enemy combatant '
        'must have a meaningful chance to contest the factual basis before a neutral decisionmaker, Hamdan v. Rumsfeld (2006) '
        'and Boumediene v. Bush (2008).',
    now='The President has broad but not unlimited power in foreign affairs and war. Courts look to what Congress has '
        'authorized or acquiesced in (Youngstown, Dames & Moore), and read emergency statutes by their terms even when foreign '
        'affairs are involved (Learning Resources). The President\'s exclusive powers, such as '
        'recognition, are read narrowly (Zivotofsky). Military commissions must comply with statutes and the laws of war '
        '(Hamdan), and detainees at Guantanamo Bay may seek habeas corpus (Boumediene).',
    steps=[
        S('prize', '1863 to today', 'Meeting an attack without waiting for Congress (Prize Cases)', 'foundation',
          'The Prize Cases upheld, five to four, the capture of ships and cargoes under Lincoln\'s blockade before Congress '
          'acted, holding that the President could meet a war begun by others and adding that Congress had since ratified his '
          'acts. Justice Nelson, for the four dissenters, said only Congress could put the country in a legal state of war, '
          'so captures before its act of July 13, 1861 were void.',
          cases=[PRIZE],
          quotes=[Q(PRIZE, 'is bound to accept the challenge without waiting for any special legislative authority.')]),
        S('sole-organ', '1936 to 2015', 'The "sole organ" of foreign relations (Curtiss-Wright)', 'narrowed',
          'Curtiss-Wright upheld a joint resolution letting the President ban arms sales to countries at war in the Chaco, '
          'seven to one, describing broad presidential power in foreign affairs. Zivotofsky (2015) declined to accept the sweeping '
          'foreign-affairs power the Government drew from the "sole organ" passage, calling it unnecessary to '
          'Curtiss-Wright\'s holding, which dealt with action Congress had authorized.',
          cases=[CURTISS, ZIVOTOFSKY],
          quotes=[Q(CURTISS, 'the very delicate, plenary and exclusive power of the President as the sole organ of the federal '
                             'government in the field of international relations'),
                  Q(ZIVOTOFSKY, 'This Court declines to acknowledge that unbounded power.')]),
        S('acquiescence', '1981 to today', 'Congressional acquiescence (Dames & Moore)', 'current',
          'Dames & Moore upheld the orders that carried out the agreement ending the Iran hostage crisis. President Carter\'s '
          'orders nullifying attachments of Iranian assets rested on an emergency powers statute; President Reagan\'s order '
          'suspending claims in American courts rested on Congress\'s long acceptance of claims settlements by executive '
          'agreement. Justice Powell dissented in part, on whether the nullified attachments were a taking. In Learning '
          'Resources v. Trump (2026), six to three, the Court held that the same emergency powers statute does not let the '
          'President impose tariffs, and called Dames & Moore exceedingly narrow. Justice Kavanaugh, dissenting for three '
          'Justices, said courts should not demand specially clear authority from Congress in foreign affairs.',
          cases=[DAMES, LEARNING],
          quotes=[Q(DAMES, 'Past practice does not, by itself, create power, but “long-continued practice, known to and '
                           'acquiesced in by Congress, would raise a presumption that the [action] had been [taken] in pursuance '
                           'of its consent'),
                  Q(LEARNING, 'We claim only, as we must, the limited role assigned to us by Article III of the Constitution.')]),
        S('detention', '1942 to today', 'Military trials and detention (Quirin, Hamdan, Boumediene)', 'current',
          'Ex parte Quirin (1942) upheld military commissions for German saboteurs. Hamdan (2006) held that the commissions '
          'set up for Guantanamo detainees violated the Uniform Code of Military Justice and the Geneva Conventions. '
          'Hamdan was five to three, with the Chief Justice not taking part, and parts of Justice Stevens\'s opinion spoke '
          'only for four. Justice Breyer, for four, wrote that Congress had not given the President a blank check and that he could '
          'ask it for the power. Justice Scalia, for three, said the Detainee Treatment Act had taken away the Court\'s '
          'jurisdiction; Justice Thomas said the Court had second-guessed the Commander in Chief in wartime; and Justice Alito '
          'said the commission was a regularly constituted court. Boumediene (2008), decided five to four, held that the Suspension Clause reaches Guantanamo detainees and that the '
          'Detainee Treatment Act\'s review process was not an adequate substitute for habeas corpus, so the Military '
          'Commissions Act\'s removal of the courts\' jurisdiction was an unconstitutional suspension of the writ.',
          cases=[QUIRIN, HAMDAN, BOUMEDIENE],
          quotes=[Q(HAMDAN, 'the Executive is bound to comply with the rule of law that prevails in this jurisdiction.'),
                  Q(BOUMEDIENE, 'The laws and Constitution are designed to survive, and remain in force, in extraordinary times.')]),
    ],
    open=[
        O('How far do the courts reach in wartime?',
          'Boumediene drew two dissents, each for four Justices. Chief Justice Roberts said the review Congress had provided '
          'was adequate and the detainees should have used it first; Justice Scalia said habeas had never reached aliens '
          'held outside the country\'s sovereign territory.',
          [P('Habeas reaches Guantanamo',
             'The majority held that the political branches cannot switch the Constitution on or off at will.',
             [Q(BOUMEDIENE, 'The Constitution grants Congress and the President the power to acquire, dispose of, and govern '
                            'territory, not the power to decide when and where its terms apply.')]),
           P('Leave it to the political branches',
             'Justice Scalia, dissenting, warned that the decision would make the war harder to prosecute and cost American '
             'lives.',
             [Q(BOUMEDIENE, 'The Nation will live to regret what the Court has done today.', 'dissent:Scalia')])]),
    ])


BUTLER, STEWARD, DREXEL, DOLE, NFIB = '1900-1940/297us1', '1900-1940/301us548', '1900-1940/259us20', '1986/86-260', '2011/11-393'
JOINT_NFIB = 'dissent:Scalia:Scalia, Kennedy, Thomas and Alito (joint dissent)'

E['spending-taxing'] = dict(
    arc='The Child Labor Tax Case (1922) held that a so-called tax on employers of child labor was a penalty that regulated '
        'a matter left to the states. United States v. Butler (1936) read the power to spend for the general welfare broadly, '
        'as Hamilton had, yet struck down the Agricultural Adjustment Act as a plan to regulate farming. A year later Steward '
        'Machine Co. v. Davis upheld the unemployment tax in the Social Security Act, refusing to treat an inducement to the '
        'states as coercion. South Dakota v. Dole (1987) listed the limits on conditions attached to federal grants, and '
        'National Federation of Independent Business v. Sebelius (2012) was the first case to hold a condition coercive, while '
        'upholding the individual mandate\'s payment as a tax.',
    now='Congress may tax and spend for the general welfare and may attach conditions to grants to the states. A condition '
        'must be unambiguous, related to the federal interest in the program, and not used to make the states do something '
        'the Constitution forbids (Dole). It may not threaten money so large, from a separate program, that the states have no '
        'real choice (NFIB). An exaction counts as a tax if, judged by how it works and not by its label, it raises revenue '
        'and does not punish an unlawful act (NFIB, applying the Child Labor Tax Case).',
    steps=[
        S('tax-penalty', '1922 to today', 'When a tax is really a penalty (Child Labor Tax Case, NFIB)', 'current',
          'The Child Labor Tax Case struck down a tax of 10 percent of net profits on employers who knowingly used child labor, '
          'whatever the extent of the violation, enforced in part by the Labor Department; Chief Justice Taft held it a penalty '
          'regulating a matter reserved to the states. In NFIB v. Sebelius, Chief Justice Roberts, for five Justices on this '
          'point, held that the payment owed by people without health insurance could be upheld as a tax, reasoning from the '
          'same features: it was far less than the price of insurance, required no knowledge of wrongdoing and was collected '
          'by the IRS through ordinary means. Justices Scalia, Kennedy, Thomas and Alito, in a joint dissent, said it was a '
          'penalty for breaking the law, not a tax.',
          cases=[DREXEL, NFIB],
          quotes=[Q(DREXEL, 'there comes a time in the extension of the penalizing features of the so-called tax when it loses '
                            'its character as such and becomes a mere penalty with the characteristics of regulation and '
                            'punishment.'),
                  Q(NFIB, 'may reasonably be characterized as a tax.'),
                  Q(NFIB, 'to say that the Individual Mandate merely imposes a tax is not to interpret the statute but to '
                          'rewrite it.', JOINT_NFIB)]),
        S('general-welfare', '1936 to today', 'Spending for the general welfare (Butler)', 'foundation',
          'Butler adopted Hamilton\'s reading of the General Welfare Clause over Madison\'s: Congress may spend for public '
          'purposes beyond the subjects of its other powers. Even so, the Court struck down the Agricultural Adjustment Act\'s '
          'processing tax and payments to farmers who cut production, holding that the plan regulated agriculture, a matter '
          'reserved to the states. Justice Stone dissented, saying the power to tax and spend includes the power to attach '
          'conditions to the money.',
          cases=[BUTLER],
          quotes=[Q(BUTLER, 'the power of Congress to authorize expenditure of public moneys for public purposes is not limited '
                            'by the direct grants of legislative power found in the Constitution.'),
                  Q(BUTLER, 'Threat of loss, not hope of gain, is the essence of economic coercion.', 'dissent:Stone')]),
        S('inducement', '1937 to today', 'Temptation is not coercion (Steward Machine)', 'foundation',
          'Steward Machine upheld the Social Security Act\'s tax on employers, with a credit of up to 90 percent for payments '
          'into state unemployment funds that met federal standards. Justice Cardozo rejected the claim that the credit '
          'coerced the states, while leaving open where pressure turns into compulsion. Justices McReynolds, Van Devanter, '
          'Sutherland and Butler dissented; Justice Sutherland, joined by Justice Van Devanter, agreed the tax did not coerce the states but objected to the conditions on how '
          'state funds were run.',
          cases=[STEWARD],
          quotes=[Q(STEWARD, 'to hold that motive or temptation is equivalent to coercion is to plunge the law in endless '
                             'difficulties.')]),
        S('dole', '1987 to today', 'Limits on conditional grants (South Dakota v. Dole)', 'current',
          'Dole upheld a law withholding 5 percent of federal highway funds from states that let people under 21 buy alcohol. '
          'Chief Justice Rehnquist set out the limits: spending must be for the general welfare, conditions must be '
          'unambiguous and related to the federal interest in the program, and they may not require something another part '
          'of the Constitution forbids. He added that an offer could be so coercive that pressure turns into compulsion, but '
          'this one was not. Justice Brennan dissented on the ground that the Twenty-first Amendment leaves the drinking age to '
          'the states; Justice O\'Connor dissented on the ground that the condition was not reasonably related to highway '
          'spending and so was regulation, not spending.',
          cases=[DOLE],
          quotes=[Q(DOLE, 'Here Congress has offered relatively mild encouragement to the States to enact higher minimum '
                          'drinking ages than they would otherwise choose.')]),
        S('nfib-medicaid', '2012 to today', 'A threat to existing Medicaid funds held coercive (NFIB v. Sebelius)', 'current',
          'NFIB was the first case to hold a spending condition unconstitutionally coercive. Seven Justices agreed that the '
          'Medicaid expansion could not be enforced by withdrawing a state\'s existing Medicaid funds, which were over 10 '
          'percent of the average state\'s budget. Chief Justice Roberts, joined on this point by Justices Breyer and Kagan, '
          'treated the expansion as a new program and held that the Secretary could not withhold the old funds from a state '
          'that declined it, leaving the expansion as an offer. The four joint dissenters would have struck down the expansion '
          'and the whole Act. Justice Ginsburg, joined by Justice Sotomayor, would have upheld the expansion as Congress '
          'enacted it.',
          cases=[NFIB, DOLE],
          quotes=[Q(NFIB, 'The threatened loss of over 10 percent of a State\'s overall budget, in contrast, is economic '
                          'dragooning that leaves the States with no real option but to acquiesce in the Medicaid expansion.',
                    'plurality:Roberts')]),
    ],
    open=[
        O('When does a condition on federal money coerce a state?',
          'NFIB held the Medicaid expansion beyond the line but, like Steward Machine, declined to say where the line is.',
          [P('A real choice is required',
             'Chief Justice Roberts said a state must be free to turn down a new program without losing a separate, existing '
             'grant; the joint dissent agreed that the offer was one no state could refuse.',
             [Q(NFIB, 'Congress may offer the States grants and require the States to comply with accompanying conditions, but '
                      'the States must have a genuine choice whether to accept the offer.', 'plurality:Roberts')]),
           P('Congress sets the terms of its own programs',
             'Justice Ginsburg said Medicaid as amended is one program that Congress had reserved the right to change, and '
             'that the coercion test cannot be applied by judges.',
             [Q(NFIB, 'The coercion inquiry, therefore, appears to involve political judgments that defy judicial calculation.',
                'part:Ginsburg')])]),
    ])


CIVIL_RIGHTS_CASES, SHELLEY, MARSH_AL, BURTON = '1850-1900/109us3', '1940-1955/334us1', '1940-1955/326us501', '1960/164'
JACKSON_ME, HALLECK, LINDKE = '1974/73-5845', '2018/17-1702', '2023/22-611'

E['state-action'] = dict(
    arc='The Civil Rights Cases (1883) held that the Fourteenth Amendment reaches only action by the states, not private '
        'wrongs, and struck down the public-accommodations sections of the Civil Rights Act of 1875. The Court then found '
        'state action in several settings: a company town that ran like a city (Marsh v. Alabama, 1946), court enforcement '
        'of racially restrictive covenants (Shelley v. Kraemer, 1948) and a restaurant leasing space in a public parking '
        'building (Burton v. Wilmington Parking Authority, 1961). Jackson v. Metropolitan Edison Co. (1974) held that '
        'regulation and a monopoly do not make a utility a state actor and confined the public-function test to powers '
        'traditionally and exclusively reserved to the state. Manhattan Community Access Corp. v. Halleck (2019) applied that '
        'test to a private operator of public-access cable channels, and Lindke v. Freed (2024) set a test for officials\' '
        'social-media accounts.',
    now='The Constitution\'s guarantees bind the government, not private parties. A private party\'s conduct counts as the '
        'state\'s only in limited cases, such as when it performs a function traditionally and exclusively reserved to the '
        'state, when the government compels the conduct, or when the government acts jointly with it (Halleck). Regulation, '
        'licensing, funding or a monopoly is not enough by itself (Jackson, Halleck). A public official\'s social-media post '
        'is state action only if the official had actual authority to speak for the state on that matter and purported to '
        'use it (Lindke).',
    steps=[
        S('private-wrongs', '1883 to today', 'The Amendment reaches the states, not private wrongs (Civil Rights Cases)',
          'foundation',
          'The Civil Rights Cases struck down the sections of the Civil Rights Act of 1875 that barred race discrimination by '
          'inns, public conveyances and places of amusement. Justice Bradley held that the Fourteenth Amendment forbids state '
          'action and lets Congress correct state laws and acts, not write rules for private conduct, and that a private '
          'refusal of service is not a badge of slavery the Thirteenth Amendment lets Congress reach. Justice Harlan dissented, '
          'saying such businesses are agents of the state and that Congress could act under both Amendments.',
          cases=[CIVIL_RIGHTS_CASES],
          quotes=[Q(CIVIL_RIGHTS_CASES, 'Individual invasion of individual rights is not the subject-matter of the amendment.')]),
        S('public-function', '1946 to today', 'Private parties doing the state\'s work (Marsh, Jackson, Halleck)', 'narrowed',
          'Marsh v. Alabama reversed a trespass conviction for handing out religious literature on the sidewalk of a '
          'company-owned town that had all the features of an ordinary town; Justice Reed, joined by the Chief Justice and '
          'Justice Burton, dissented. Jackson (1974) limited the public-function cases to powers "traditionally exclusively '
          'reserved to the State," and Halleck (2019), five to four, held that running public-access channels is not such a '
          'function and that a private entity does not become a state actor by opening its property to speech. Justice '
          'Sotomayor, for the four dissenters, said the city had a property interest in the channels and had handed their '
          'administration to the operator.',
          cases=[MARSH_AL, JACKSON_ME, HALLECK],
          quotes=[Q(MARSH_AL, 'There is no more reason for depriving these people of the liberties guaranteed by the First and '
                              'Fourteenth Amendments than there is for curtailing these freedoms with respect to any other '
                              'citizen.'),
                  Q(HALLECK, 'merely hosting speech by others is not a traditional, exclusive public function and does not '
                             'alone transform private entities into state actors subject to First Amendment constraints.')]),
        S('enforcement', '1948 to today', 'Courts enforcing private discrimination (Shelley v. Kraemer)', 'applied',
          'Shelley held that the agreements themselves did not violate the Fourteenth Amendment, but that state courts denied '
          'equal protection when they enforced racially restrictive covenants against Black buyers whose sellers were willing '
          'to sell. Three Justices took no part, and no one dissented.',
          cases=[SHELLEY],
          quotes=[Q(SHELLEY, 'That Amendment erects no shield against merely private conduct, however discriminatory or '
                             'wrongful.'),
                  Q(SHELLEY, 'the States have made available to such individuals the full coercive power of government to '
                             'deny to petitioners, on the grounds of race or color, the enjoyment of property rights')]),
        S('entanglement', '1961 to today', 'Joint participation and regulation (Burton, Jackson)', 'narrowed',
          'Burton held that a restaurant that refused to serve a Black customer acted for the state, because it leased space '
          'in a building owned by a state parking agency and was an integral part of it; Justices Frankfurter, Harlan and Whittaker '
          'dissented, preferring to send the case back to the state court to learn the basis of its decision. Jackson (1974), '
          'six to three, held that a heavily regulated utility with a partial monopoly did not act for the state when it cut '
          'off a customer\'s power, and read Burton as limited to lessees of public property. Justices Douglas and Marshall '
          'would have found state action from all the ties taken together; Justice Brennan said the case presented no '
          'controversy fit for decision.',
          cases=[BURTON, JACKSON_ME],
          quotes=[Q(BURTON, 'indicates that degree of state participation and involvement in discriminatory action which it '
                            'was the design of the Fourteenth Amendment to condemn.'),
                  Q(JACKSON_ME, 'The mere fact that a business is subject to state regulation does not by itself convert its '
                                'action into that of the State for purposes of the Fourteenth Amendment.'),
                  Q(JACKSON_ME, 'It is the aggregate that is controlling.', 'dissent:Douglas')]),
        S('officials', '2024 to today', 'Officials on social media (Lindke v. Freed)', 'current',
          'Lindke involved a city manager who deleted a critic\'s comments on his Facebook page and blocked him. Justice '
          'Barrett\'s opinion for the Court held that an official\'s posts are state action only if the official had actual '
          'authority, from written law or settled custom, to speak for the state on the matter, and purported to use it in '
          'the posts at issue. The Court sent the case back for the lower courts to apply that test.',
          cases=[LINDKE],
          quotes=[Q(LINDKE, 'We hold that such speech is attributable to the State only if the official (1) possessed actual '
                            'authority to speak on the State\'s behalf, and (2) purported to exercise that authority when he '
                            'spoke on social media.')]),
    ],
    open=[
        O('When does a private party that runs something for the government become the government?',
          'Halleck was decided five to four. The majority said it decided only the case on its record, and the dissent said '
          'those limits narrowed the decision\'s immediate effect.',
          [P('Regulation and designation are not enough',
             'Justice Kavanaugh, for the majority, said a license, contract, monopoly or detailed regulation does not make a '
             'private entity a state actor unless it performs a traditional, exclusive public function.',
             [Q(HALLECK, 'Put simply, being regulated by the State does not make one a state actor.')]),
           P('An agent stands in the government\'s shoes',
             'Justice Sotomayor, dissenting, said that when a government takes on a constitutional duty and hires a private '
             'entity to carry it out, the entity is bound as the government would be.',
             [Q(HALLECK, 'The First Amendment does not fall silent simply because a government hands off the administration of '
                         'its constitutional duties to a private actor.', 'dissent:Sotomayor')])]),
    ])


BARRON, SLAUGHTERHOUSE, PALKO, ADAMSON = '1789-1850/32us243', '1850-1900/83us36', '1900-1940/302us319', '1940-1955/332us46'
MALLOY, DUNCAN_LA, BENTON, TIMBS = '1963/110', '1967/410', '1968/201', '2018/17-1091'

E['incorporation'] = dict(
    arc='Barron v. Baltimore (1833) held that the Bill of Rights limits only the federal government. After the Fourteenth '
        'Amendment, the Slaughter-House Cases (1873) read its Privileges or Immunities Clause narrowly, and the Court instead '
        'asked case by case whether due process protected a right against the states. Gitlow v. New York (1925) assumed that '
        'it protected freedom of speech, and Palko v. Connecticut (1937) asked whether a right was implicit in the concept '
        'of ordered liberty. In the 1960s the Court moved to selective incorporation: a right fundamental to the American '
        'scheme of justice applies to the states by the same standards as to the federal government (Malloy v. Hogan, 1964; '
        'Duncan v. Louisiana, 1968), and Benton v. Maryland (1969) overruled Palko. McDonald v. City of Chicago (2010) '
        'incorporated the Second Amendment, Timbs v. Indiana (2019) the Excessive Fines Clause, and Ramos v. Louisiana (2020) '
        'held that the jury-unanimity rule binds the states.',
    now='A guarantee of the Bill of Rights applies to the states through the Due Process Clause of the Fourteenth Amendment '
        'if it is fundamental to the Nation\'s scheme of ordered liberty or deeply rooted in its history and tradition '
        '(McDonald). An incorporated right has the same content against a state as against the federal government (Ramos). '
        'Nearly every guarantee has been incorporated. Some Justices would rest incorporation on the Privileges or '
        'Immunities Clause instead.',
    steps=[
        S('barron', '1833 to 1868', 'The Bill of Rights binds only the federal government (Barron v. Baltimore)', 'origin',
          'Barron, a wharf owner, claimed that Baltimore had taken his property without just compensation. Chief Justice '
          'Marshall held that the Fifth Amendment limits only the federal government and dismissed the case for want of '
          'jurisdiction.',
          cases=[BARRON],
          quotes=[Q(BARRON, 'These amendments contain no expression indicating an intention to apply them to the state '
                            'governments. This court cannot so apply them.')]),
        S('privileges', '1873 to today', 'A narrow reading of privileges or immunities (Slaughter-House Cases)', 'current',
          'The Slaughter-House Cases upheld a Louisiana law giving one company a monopoly on butchering in New Orleans and read '
          'the Privileges or Immunities Clause to protect only a short list of rights of national citizenship. Justices '
          'Field, Bradley and Swayne wrote dissents. In McDonald (2010) a plurality declined to reconsider that reading, so '
          'incorporation has proceeded under the Due Process Clause.',
          cases=[SLAUGHTERHOUSE, MCDONALD],
          quotes=[Q(MCDONALD, 'We therefore decline to disturb the Slaughter-House holding.', 'plurality:Alito')]),
        S('ordered-liberty', '1925 to 1969', 'Rights implicit in ordered liberty (Gitlow, Palko)', 'replaced',
          'Gitlow assumed that freedom of speech and of the press is among the liberties the Due Process Clause protects '
          'against the states, while upholding a conviction for criminal anarchy over a dissent by Justices Holmes and '
          'Brandeis. Palko held that a state could retry a defendant after its own appeal: the Court asked whether a right was '
          'implicit in the concept of ordered liberty, and found double jeopardy of that kind was not; Justice Butler '
          'dissented without an opinion. In Adamson v. California (1947) Justice Black, dissenting, argued that the Amendment '
          'made the whole Bill of Rights binding on the states, a view the Court never adopted. Benton v. Maryland (1969) '
          'overruled Palko.',
          cases=[GITLOW, PALKO, ADAMSON, BENTON],
          quotes=[Q(PALKO, 'have been found to be implicit in the concept of ordered liberty, and thus, through the Fourteenth '
                           'Amendment, become valid as against the states.'),
                  Q(BENTON, 'Insofar as it is inconsistent with this holding, Palko v. Connecticut is overruled.')]),
        S('selective', '1964 to today', 'Selective incorporation by the same standards (Malloy, Duncan)', 'current',
          'Malloy v. Hogan (1964) applied the privilege against self-incrimination to the states and rejected a "watered-down" '
          'version of the Bill of Rights for them. Duncan (1968) held that a state must give a jury trial for serious crimes '
          'because jury trial is fundamental to the American scheme of justice. Justice Black, joined by Justice Douglas, '
          'concurred, repeating his view that the whole Bill of Rights applies; Justice Harlan, joined by Justice Stewart, '
          'dissented, saying due process requires only fundamental fairness and the State\'s bench trial for simple battery '
          'was fair.',
          cases=[MALLOY, DUNCAN_LA],
          quotes=[Q(DUNCAN_LA, 'we believe that trial by jury in criminal cases is fundamental to the American scheme of '
                               'justice')]),
        S('same-content', '2010 to today', 'The same right against the states (McDonald, Timbs, Ramos)', 'current',
          'McDonald held that the Second Amendment right recognized in Heller applies to the states; Justice Alito wrote for '
          'the Court in most parts and for four Justices in others, and Justice Thomas supplied the fifth vote under the Privileges or '
          'Immunities Clause. Justice Stevens and Justice Breyer, joined by Justices Ginsburg and Sotomayor, dissented. Timbs '
          '(2019) incorporated the Excessive Fines Clause. Ramos (2020) held that the Sixth Amendment\'s unanimity rule '
          'applies in state trials, rejecting the view, from Justice Powell\'s deciding vote in Apodaca v. Oregon (1972), that '
          'a right can mean less against a state. Justice Alito, joined by the Chief Justice and in part by Justice Kagan, '
          'dissented on the ground that Apodaca should stand as precedent.',
          cases=[MCDONALD, TIMBS, RAMOS],
          quotes=[Q(MCDONALD, 'In sum, it is clear that the Framers and ratifiers of the Fourteenth Amendment counted the right '
                              'to keep and bear arms among those fundamental rights necessary to our system of ordered '
                              'liberty.'),
                  Q(RAMOS, 'There can be no question either that the Sixth Amendment\'s unanimity requirement applies to state '
                           'and federal criminal trials equally.')]),
    ],
    open=[
        O('Which clause of the Fourteenth Amendment carries the Bill of Rights to the states?',
          'In McDonald, Timbs and Ramos, Justice Thomas wrote separately to rest incorporation on the Privileges or Immunities '
          'Clause, and in Timbs Justice Gorsuch wrote that it may be the appropriate vehicle as an original matter.',
          [P('The Due Process Clause',
             'The McDonald plurality kept to the Court\'s long practice of incorporating rights through due process rather '
             'than reopen the Slaughter-House Cases.',
             [Q(MCDONALD, 'For many decades, the question of the rights protected by the Fourteenth Amendment against state '
                          'infringement has been analyzed under the Due Process Clause of that Amendment and not under the '
                          'Privileges or Immunities Clause.', 'plurality:Alito')]),
           P('The Privileges or Immunities Clause',
             'Justice Thomas said the right to keep and bear arms is a privilege of American citizenship, and that a clause '
             'guaranteeing only process cannot define the substance of rights.',
             [Q(MCDONALD, 'I do so because the right to keep and bear arms is guaranteed by the Fourteenth Amendment as a '
                          'privilege of American citizenship.', 'concurrence:Thomas')])]),
    ])

RICE_SF, CROSBY, WYETH, ARIZONA_US = 'scdb/1946-098', '1999/99-474', '2008/06-1249', '2011/11-182'
PR_FRANKLIN, HENCELY, DURNELL = '2015/15-233', '2025/24-924', '2025/24-1068'

E['preemption'] = dict(
    arc='Rice v. Santa Fe Elevator (1947) started from the assumption that federal law does not displace the historic '
        'police powers of the States unless that was the clear and manifest purpose of Congress, and listed the ways a '
        'federal law can occupy a field. Crosby v. National Foreign Trade Council (2000) struck down a Massachusetts law '
        'against companies doing business with Burma because it stood as an obstacle to a federal sanctions statute. Wyeth '
        'v. Levine (2009) held that federal approval of a drug label did not bar a state failure-to-warn claim, and gave no '
        'weight to the agency\'s new view that such claims were preempted. Arizona v. United States (2012) used both field '
        'and obstacle preemption to strike down three provisions of a state immigration law. In 2026 the Court held that a '
        'federal pesticide law expressly preempts a claim that Roundup should have carried a cancer warning (Monsanto v. Durnell), '
        'and that a soldier\'s injury suit against a military contractor was not preempted (Hencely v. Fluor).',
    now='State law gives way when Congress says so expressly, when Congress has occupied a field, or when state law '
        'conflicts with federal law, either because obeying both is impossible or because the state law stands as an '
        'obstacle to the full purposes and objectives of Congress (Crosby, Arizona). In Wyeth and Arizona the Court began '
        'from the Rice presumption in favor of the States\' historic police powers, but where a statute has an express '
        'preemption clause the Court reads its words without that presumption (Puerto Rico v. Franklin California Tax-Free '
        'Trust, 2016). Justice Thomas would no longer apply the obstacle branch.',
    steps=[
        S('rice', '1947 to today', 'A presumption for state police powers, and the ways to occupy a field (Rice)',
          'foundation',
          'Illinois regulated grain warehouses that also held federal licenses under the United States Warehouse Act. Justice '
          'Douglas, for the Court, started from the assumption that federal law leaves the States\' historic police powers in '
          'place unless Congress clearly means otherwise, and listed ways that purpose can appear: a pervasive federal scheme, '
          'a dominant federal interest, the object of the federal law, or a state policy at odds with it. Because a 1931 '
          'amendment made the Secretary of Agriculture\'s authority exclusive, every matter the federal Act regulated was '
          'closed to Illinois, but matters it did not reach stayed open. Justice Frankfurter, joined by Justice Rutledge, '
          'dissented: he would have displaced only state rules that conflicted with the Secretary\'s powers.',
          cases=[RICE_SF],
          quotes=[Q(RICE_SF, 'So we start with the assumption that the historic police powers of the States were not to be '
                             'superseded by the Federal Act unless that was the clear and manifest purpose of Congress.'),
                  Q(RICE_SF, 'Into these fields it has not moved.')]),
        S('obstacle', '2000', 'A state law that stands as an obstacle to a federal statute (Crosby)', 'applied',
          'Massachusetts barred its agencies from buying from companies doing business with Burma. Three months later '
          'Congress passed its own Burma sanctions, which gave the President power to add, lift or waive them. Justice Souter, '
          'for the Court, held the state law preempted because it undercut the President\'s discretion, reached companies and '
          'contracts the federal Act left alone, and complicated the President\'s effort to build a multilateral strategy. '
          'The Court rejected the argument that shared goals, or Congress\'s silence, saved the state law. Justice Scalia, '
          'joined by Justice Thomas, concurred only in the judgment, objecting to the Court\'s use of legislative history when '
          'the statute was clear on its face.',
          cases=[CROSBY],
          quotes=[Q(CROSBY, 'What is a sufficient obstacle is a matter of judgment, to be informed by examining the federal '
                            'statute as a whole and identifying its purpose and intended effects'),
                  Q(CROSBY, 'Sanctions are drawn not only to bar what they prohibit but to allow what they permit, and the '
                            'inconsistency of sanctions here undermines the congressional calibration of force.')]),
        S('agency-views', '2009', 'Federal approval of a drug label does not bar a state warning claim (Wyeth)', 'applied',
          'A Vermont jury found that the label on Wyeth\'s drug Phenergan, used to treat nausea, failed to warn adequately against '
          'injecting it directly into a vein. Justice Stevens, for the Court, held the claim not preempted. It was not '
          'impossible to obey both laws, because an FDA rule let Wyeth strengthen the warning before the agency approved the '
          'change, and Wyeth offered no clear evidence the FDA would have rejected it. Nor was the claim an obstacle: Congress '
          'had never preempted drug claims, and the FDA\'s 2006 preamble saying otherwise was adopted without notice and '
          'reversed its earlier view, so the Court gave it no weight. Justice Breyer concurred, and Justice Thomas concurred '
          'only in the judgment. Justice Alito, joined by the Chief Justice and Justice Scalia, dissented, saying the FDA had '
          'weighed the risks of injecting it that way and that Geier v. American Honda (2000) required preemption.',
          cases=[WYETH],
          quotes=[Q(WYETH, 'Impossibility pre-emption is a demanding defense.'),
                  Q(WYETH, 'The weight we accord the agency\'s explanation of state law\'s impact on the federal scheme '
                           'depends on its thoroughness, consistency, and persuasiveness.'),
                  Q(WYETH, 'The Court holds that a state tort jury, rather than the Food and Drug Administration (FDA), is '
                           'ultimately responsible for regulating warning labels for prescription drugs.', 'dissent:Alito')]),
        S('arizona', '2012', 'Field and obstacle preemption of a state immigration law (Arizona)', 'applied',
          'The United States sued to stop four provisions of Arizona\'s S.B. 1070 before they took effect. Justice Kennedy, '
          'for the Court, held that federal law occupies the field of alien registration, so Arizona could not add its own '
          'crime for failing to carry registration papers. Making it a state crime for an unauthorized alien to seek work, and '
          'letting officers arrest without a warrant anyone they had probable cause to believe had committed an offense making them removable, were obstacles to the system Congress '
          'chose. The requirement that officers check immigration status could not be blocked before state courts had read '
          'it. Justices Scalia, Thomas and Alito each concurred in part and dissented in part: Justice Scalia and Justice '
          'Thomas would have upheld all four provisions, and Justice Alito would have upheld all but the registration crime. '
          'Justice Kagan took no part.',
          cases=[ARIZONA_US],
          quotes=[Q(ARIZONA_US, 'Where Congress occupies an entire field, as it has in the field of alien registration, '
                                'even complementary state regulation is impermissible.'),
                  Q(ARIZONA_US, 'It follows that a state law to the contrary is an obstacle to the regulatory system '
                                'Congress chose.'),
                  Q(ARIZONA_US, 'Neither the Constitution itself nor even any law passed by Congress supports this result.',
                    'part:Scalia')]),
        S('express', '2016 to today', 'Express clauses are read by their words (Franklin, Monsanto v. Durnell)', 'current',
          'Franklin (2016) said that when a statute contains an express preemption clause the Court invokes no presumption against '
          'preemption and looks to the clause\'s plain wording. Monsanto v. Durnell (2026), seven to two, held that the federal '
          'pesticide law, which bars state labeling requirements "in addition to or different from" federal ones, preempts a '
          'claim that Roundup\'s label should have warned of cancer, because federal rules required the label the '
          'Environmental Protection Agency had approved. Justice Jackson, joined by Justice Gorsuch, dissented, saying the state '
          'claim matched the federal ban on misbranded pesticides and that approving a label creates no requirement.',
          cases=[PR_FRANKLIN, DURNELL],
          quotes=[Q(PR_FRANKLIN, 'we do not invoke any presumption against preemption'),
                  Q(DURNELL, 'FIFRA therefore expressly preempts Durnell’s claim.'),
                  Q(DURNELL, 'the EPA’s registration of a pesticide and approval of its label does not create a labeling '
                             'requirement under FIFRA.', 'dissent:Jackson')]),
        S('source', '2026 to today', 'Preemption needs a source in federal law (Hencely v. Fluor)', 'current',
          'Hencely (2026), six to three, let a soldier hurt in a suicide bombing at Bagram Airfield pursue state-law negligence '
          'claims against a military contractor. The Court found no constitutional or statutory text displacing the claims, and '
          'no conflict where the military had neither ordered nor authorized the conduct. Justice Alito, dissenting for three '
          'Justices, said the Constitution gives war powers to the federal government alone, so state tort law cannot '
          'govern security on a base in a war zone.',
          cases=[HENCELY],
          quotes=[Q(HENCELY, 'No provision of the Constitution and no federal statute justifies that preemption of the State’s '
                             'ordinary authority over tort suits.')]),
    ],
    open=[
        O('Should state law give way because it obstructs the purposes of a federal law?',
          'Justice Thomas, concurring only in the judgment in Wyeth, said he could no longer join "purposes and objectives" '
          'preemption, and in Arizona he would have upheld all four provisions because none conflicted with the ordinary '
          'meaning of a federal statute. The Court applied obstacle preemption in Crosby and Arizona.',
          [P('Obstacles count',
             'The Court asks whether the state law frustrates what Congress set out to do, judged from the federal statute as '
             'a whole.',
             [Q(CROSBY, 'What is a sufficient obstacle is a matter of judgment, to be informed by examining the federal '
                        'statute as a whole and identifying its purpose and intended effects')]),
           P('Only the text preempts',
             'Justice Thomas would give preemptive effect only to what the enacted text says or necessarily implies.',
             [Q(WYETH, 'Because implied pre-emption doctrines that wander far from the statutory text are inconsistent '
                       'with the Constitution, I concur only in the judgment.', 'concurrence:Thomas'),
              Q(ARIZONA_US, 'Under the Supremacy Clause, pre-emptive effect is to be given to congressionally enacted laws, '
                            'not to judicially divined legislative purposes.', 'part:Thomas')])]),
    ])

MCCARDLE, KLEIN, MARKAZI, PATCHAK = '1850-1900/74us506', 'scdb/1871-072', '2015/14-770', '2017/16-498'

E['federal-jurisdiction'] = dict(
    arc='Ex parte McCardle (1869) held that Congress may take away the Supreme Court\'s appellate jurisdiction, even over '
        'a case already argued, because the Constitution gives that jurisdiction with such exceptions as Congress makes. '
        'United States v. Klein (1872) held that Congress may not use a withdrawal of jurisdiction to prescribe how the '
        'courts decide pending cases or to undo the effect of a presidential pardon. Boumediene v. Bush (2008) held that '
        'removing habeas jurisdiction over Guantanamo detainees, without an adequate substitute, violated the Suspension '
        'Clause. Bank Markazi v. Peterson (2016) read Klein narrowly, upholding a statute written for one consolidated '
        'enforcement proceeding, and Patchak v. Zinke (2018) upheld, without a majority opinion, a law ending suits over one '
        'parcel of land.',
    now='Congress may make exceptions to the Supreme Court\'s appellate jurisdiction and limit the jurisdiction of the lower '
        'federal courts, and it may change the law that governs pending cases even when the change decides them (McCardle, '
        'Bank Markazi). It may not tell a court how to decide a case under the old law, impair a pardon, or take away habeas '
        'corpus without an adequate substitute (Klein, Boumediene). Whether a law aimed at a single pending case crosses '
        'that line divided the Court in Bank Markazi and Patchak.',
    steps=[
        S('mccardle', '1869 to today', 'Congress may make exceptions to the Court\'s appellate jurisdiction (McCardle)',
          'foundation',
          'William McCardle, a military prisoner, appealed the denial of habeas corpus under an 1867 Act. While his appeal '
          'was pending, Congress repealed the part of that Act giving the Supreme Court appellate jurisdiction in such cases. Chief Justice '
          'Chase, for the Court, held that the Constitution gives appellate jurisdiction subject to the exceptions Congress '
          'makes, that the Court could not inquire into Congress\'s motives, and that without jurisdiction it could only '
          'dismiss the appeal. The opinion added that the repeal left untouched the appellate power in habeas cases that the '
          'Court had exercised before 1867.',
          cases=[MCCARDLE],
          quotes=[Q(MCCARDLE, 'The act of 1868 does not except from that jurisdiction any cases but appeals from Circuit '
                              'Courts under the act of 1867.')]),
        S('klein', '1872 to today', 'No rule of decision for pending cases dressed as a jurisdiction rule (Klein)',
          'narrowed',
          'The Court had held that a pardon proved loyalty for a claim to the proceeds of property seized in the Civil War. '
          'While the government\'s appeal in Klein\'s case was pending, Congress provided that a pardon would instead prove '
          'disloyalty and that the courts would lose jurisdiction over claims resting on pardons. Chief Justice Chase, for the '
          'Court, held that this was not an exception to appellate jurisdiction but a rule for deciding pending cases in the '
          'government\'s favor, and that it impaired the President\'s pardon power. Justice Miller, joined by Justice Bradley, '
          'agreed that Congress could not limit the effect of a pardon but dissented on the ground that a disloyal owner kept '
          'no right to the proceeds. In Bank Markazi (2016) the Court said Klein does not stop Congress from amending the law '
          'that governs pending cases.',
          cases=[KLEIN, MARKAZI],
          quotes=[Q(KLEIN, 'We must think that Congress has inadvertently passed the limit which separates the legislative '
                           'from the judicial power.'),
                  Q(KLEIN, 'Now it is clear that the legislature cannot change the effect of such a pardon any more than '
                           'the executive can change a law.'),
                  Q(MARKAZI, 'Congress, our decisions make clear, may amend the law and make the change applicable to '
                             'pending cases, even when the amendment is outcome determinative.')]),
        S('suspension', '2008', 'Removing habeas jurisdiction requires an adequate substitute (Boumediene)', 'applied',
          'The Military Commissions Act of 2006 took away the federal courts\' jurisdiction over habeas petitions from '
          'detainees at Guantanamo Bay. Justice Kennedy, for five Justices, held that the Suspension Clause applies there and '
          'that the review the Detainee Treatment Act provided was not an adequate substitute for habeas corpus, so the '
          'Act operated as an unconstitutional suspension of the writ. Chief Justice Roberts and Justice Scalia each wrote a '
          'dissent for four Justices.',
          cases=[BOUMEDIENE],
          quotes=[Q(BOUMEDIENE, 'We hold that those procedures are not an adequate and effective substitute for habeas '
                                'corpus.')]),
        S('one-case', '2016 to 2018', 'Laws aimed at particular pending litigation (Bank Markazi, Patchak)', 'applied',
          'Bank Markazi upheld a statute that made assets named in one consolidated enforcement proceeding, brought by more '
          'than 1,000 victims of terrorism sponsored by Iran, available to pay their judgments. Justice Ginsburg, for the '
          'Court, said the statute changed the law and left the District Court to apply it; Chief Justice Roberts, joined by '
          'Justice Sotomayor, dissented, saying Congress had decided the case. Patchak v. Zinke (2018) upheld a law directing '
          'courts to dismiss suits relating to one parcel of land held in trust for a tribe. Justice Thomas wrote for four '
          'Justices that the law validly stripped jurisdiction; Justice Ginsburg, joined by Justice Sotomayor, and Justice '
          'Sotomayor separately concurred in the judgment, reading the law as restoring the government\'s immunity from suit; '
          'Chief Justice Roberts, joined by Justices Kennedy and Gorsuch, dissented.',
          cases=[MARKAZI, PATCHAK],
          quotes=[Q(MARKAZI, 'In short, § 8772 changed the law by establishing new substantive standards, entrusting to the '
                             'District Court application of those standards to the facts (contested or uncontested) found '
                             'by the court.')]),
    ],
    open=[
        O('When does a law aimed at one pending case decide it for the courts?',
          'Bank Markazi was decided over a dissent by Chief Justice Roberts and Justice Sotomayor. In Patchak no opinion '
          'drew a majority, and three Justices dissented on the ground that Congress had decided a single pending case.',
          [P('Congress changed the law',
             'The Bank Markazi majority said a statute that sets a new legal standard and leaves its application to the '
             'court is valid even when it governs a small number of cases.',
             [Q(MARKAZI, 'Congress, our decisions make clear, may amend the law and make the change applicable to pending '
                         'cases, even when the amendment is outcome determinative.')]),
           P('Congress decided the case',
             'Chief Justice Roberts said a statute tailored to one proceeding, removing every defense in it, is no '
             'different from a law saying which side wins.',
             [Q(MARKAZI, 'Section 8772 decides this case no less certainly than if Congress had directed entry of judgment '
                         'for respondents.', 'dissent:Roberts')])]),
    ])

MARBURY, MARTIN_HL, COOPER_AARON, CASA, BARBARA = '1789-1850/5us137', '1789-1850/14us304', '1957/1_misc', '2024/24a884', '2025/25-365'

E['judicial-review'] = dict(
    arc='Marbury v. Madison (1803) held that a court must refuse to apply an act of Congress that conflicts with the '
        'Constitution. Martin v. Hunter\'s Lessee (1816) held that the Supreme Court may review state court judgments on '
        'federal questions. Cooper v. Aaron (1958) told Arkansas officials resisting Brown v. Board of Education that the '
        'Court\'s reading of the Constitution binds the states, and City of Boerne v. Flores (1997) held that Congress cannot '
        'change that reading by statute. Rucho v. Common Cause (2019) marked a limit: partisan gerrymandering claims are '
        'political questions that federal courts may not decide. Trump v. CASA (2025) limited remedies: federal courts likely '
        'lack authority to block a policy for everyone rather than for the parties before them.',
    now='Federal courts decide whether laws conflict with the Constitution and refuse to apply those that do (Marbury), and '
        'the Supreme Court reviews state court judgments on federal questions (Martin). The Court treats its constitutional '
        'rulings as binding on state officials and as beyond change by ordinary legislation (Cooper, Boerne). Courts will '
        'not decide questions that the Constitution leaves to the political branches or that lack judicially manageable '
        'standards (Rucho), and an injunction should go no further than needed to give the plaintiffs complete relief (CASA).',
    steps=[
        S('marbury', '1803 to today', 'A law repugnant to the Constitution is void (Marbury v. Madison)', 'foundation',
          'William Marbury\'s commission as a justice of the peace had been signed and sealed but not delivered, and he '
          'asked the Supreme Court for a writ of mandamus ordering the Secretary of State to deliver it. The Court held that '
          'Marbury had a right to the commission and a remedy for its withholding, but that the Court could not issue the '
          'writ: the Judiciary Act\'s grant of power to issue mandamus in such a case gave the Court original jurisdiction '
          'that Article III does not allow. Because the Constitution is paramount law, a court faced with a conflicting '
          'statute must follow the Constitution. Cooper v. Aaron later described the opinion as Chief Justice Marshall\'s '
          'for a unanimous Court.',
          cases=[MARBURY, COOPER_AARON],
          quotes=[Q(MARBURY, 'It is emphatically the province and duty of the judicial department to say what the law is.'),
                  Q(MARBURY, 'a law repugnant to the constitution is void; and that courts, as well as other departments, '
                             'are bound by that instrument.')]),
        S('state-courts', '1816 to today', 'Supreme Court review of state courts on federal questions (Martin)',
          'foundation',
          'The Virginia Court of Appeals refused to obey the Supreme Court\'s mandate in a dispute over land claimed under a '
          'treaty, holding that the Court\'s appellate power did not reach state courts. Justice Story, for the Court, held '
          'that Article III extends the judicial power to all cases arising under federal law wherever they are first heard, '
          'and that section 25 of the Judiciary Act, which allows review of state court judgments, is constitutional. He '
          'stressed the need for uniform decisions on federal law across the states. Justice Johnson concurred, noting that '
          'the Court had not claimed power to issue compulsory process to state courts.',
          cases=[MARTIN_HL],
          quotes=[Q(MARTIN_HL, 'It is the case, then, and not the Court, that gives the jurisdiction.'),
                  Q(MARTIN_HL, 'On the whole, the court are of opinion, that the appellate power of the United States does '
                               'extend to cases pending in the state courts')]),
        S('supremacy', '1958 to today', 'The Court\'s reading binds the states, and Congress cannot redefine it (Cooper, '
          'Boerne)', 'foundation',
          'After the Governor of Arkansas sent the National Guard to keep Black students out of Little Rock\'s Central High '
          'School, the school board asked to suspend its desegregation plan. In Cooper v. Aaron (1958), an opinion of all '
          'the members of the Court, the Court refused, holding that state officials are bound by its interpretation of the '
          'Fourteenth Amendment in Brown v. Board of Education. Justice Frankfurter, while joining that opinion, wrote '
          'separately. City of Boerne v. Flores (1997) held that the Religious Freedom Restoration Act exceeded Congress\'s '
          'enforcement power, because Congress may enforce constitutional rights but not change what they are. Justice '
          'O\'Connor, dissenting, agreed with that point but would have reconsidered the free exercise ruling the Act was '
          'meant to undo.',
          cases=[COOPER_AARON, BOERNE],
          quotes=[Q(COOPER_AARON, 'This decision declared the basic principle that the federal judiciary is supreme in the '
                                  'exposition of the law of the Constitution, and that principle has ever since been '
                                  'respected by this Court and the Country as a permanent and indispensable feature of our '
                                  'constitutional system.'),
                  Q(BOERNE, 'Congress does not enforce a constitutional right by changing what the right is.'),
                  Q(BOERNE, 'Congress lacks the ability independently to define or expand the scope of constitutional '
                            'rights by statute.', 'dissent:O\'Connor')]),
        S('political-question', '1962 to today', 'Questions courts may not decide (Baker v. Carr, Rucho)', 'applied',
          'Baker v. Carr (1962) held that a claim of unequal legislative districts could be decided, and listed signs of a '
          'nonjusticiable political question, among them a lack of judicially discoverable and manageable standards. In '
          'Rucho v. Common Cause (2019), voters challenged congressional maps drawn to favor Republicans in North Carolina and '
          'Democrats in Maryland. Chief Justice Roberts, for five Justices, held that partisan gerrymandering claims present '
          'political questions, because the Constitution supplies no standard for deciding how much partisanship is too '
          'much, and ordered the cases dismissed. Justice Kagan, joined by Justices Ginsburg, Breyer and Sotomayor, '
          'dissented.',
          cases=[RUCHO],
          quotes=[Q(RUCHO, 'We conclude that partisan gerrymandering claims present political questions beyond the reach '
                           'of the federal courts.'),
                  Q(RUCHO, 'But we have no commission to allocate political power and influence in the absence of a '
                           'constitutional directive or legal standards to guide us in the exercise of such authority.')]),
        S('remedy', '2025 to today', 'Relief for the parties, not for everyone (Trump v. CASA)', 'current',
          'Three district courts had blocked an executive order on birthright citizenship across the whole country. Without '
          'deciding whether the order was lawful, the Court, six to three, held that such universal injunctions likely exceed '
          'the power Congress gave federal courts in the Judiciary Act of 1789, and stayed them so far as they went beyond '
          'complete relief for each plaintiff. Justice Sotomayor, dissenting for three Justices, said the ruling leaves '
          'people who are not parties to a lawsuit without protection. In 2026, in a class action, the Court held the order '
          'itself unconstitutional (Trump v. Barbara).',
          cases=[CASA, BARBARA],
          quotes=[Q(CASA, 'federal courts do not exercise general oversight of the Executive Branch; they resolve cases and '
                          'controversies consistent with the authority Congress has given them.'),
                  Q(CASA, 'No right is safe in the new legal regime the Court creates.', 'dissent:Sotomayor')]),
    ],
    open=[
        O('Can courts find manageable standards for extreme partisan gerrymanders?',
          'Rucho was decided five to four. The majority pointed to state courts, state constitutions and Congress as places '
          'for reform; the dissent said the lower courts had already applied neutral standards that caught only the worst '
          'maps.',
          [P('No federal standard',
             'The majority said any test would require judges to choose among contested ideas of political fairness and '
             'then decide how much deviation is too much.',
             [Q(RUCHO, 'We conclude that partisan gerrymandering claims present political questions beyond the reach of '
                       'the federal courts.')]),
           P('Courts can police the worst cases',
             'Justice Kagan said a test built on the State\'s own districting criteria, requiring predominant intent and '
             'substantial effects, is neutral and limited to extreme gerrymanders.',
             [Q(RUCHO, 'For the first time ever, this Court refuses to remedy a constitutional violation because it thinks '
                       'the task beyond judicial capabilities.', 'dissent:Kagan')])]),
    ])

MCCULLOCH, BLAISDELL = '1789-1850/17us316', '1900-1940/290us398'

E['interpretation'] = dict(
    arc='McCulloch v. Maryland (1819) read the Constitution as a charter of great powers meant to endure, not a detailed '
        'code, and let Congress choose any appropriate means to carry out its powers. Home Building & Loan Assn. v. '
        'Blaisdell (1934) split five to four over whether the Contract Clause must be read as the framers would have '
        'applied it. District of Columbia v. Heller (2008) read the Second Amendment by the ordinary meaning of its words '
        'to the founding generation. New York State Rifle & Pistol Assn. v. Bruen (2022) made text and historical '
        'tradition the test for gun laws, and United States v. Rahimi (2024) said that a modern law need fit the '
        'principles of that tradition, not copy a historical law. In 2026 the Justices read the same history differently over '
        'guns on private property (Wolford v. Lopez) and birthright citizenship (Trump v. Barbara).',
    now='In its recent rights cases the Court reads the Constitution\'s words by their public meaning when adopted, treats '
        'that meaning as fixed, and applies it to new circumstances by analogy to history and tradition (Heller, Bruen, '
        'Rahimi). Justices still disagree about how much later practice counts, which era matters, and whether history '
        'alone can decide hard cases. For the powers of Congress, McCulloch\'s broad reading of the Necessary and Proper '
        'Clause remains the starting point.',
    steps=[
        S('mcculloch', '1819 to today', 'A constitution, not a legal code (McCulloch v. Maryland)', 'foundation',
          'The Court reviewed a Maryland judgment against James McCulloch under the state\'s tax on the Bank of the United '
          'States. Chief Justice Marshall, writing for a unanimous Court, held that Congress could charter the bank even though the Constitution names no such power, '
          'because the Necessary and Proper Clause lets Congress choose any appropriate means of carrying out its listed '
          'powers, and "necessary" does not mean indispensable. He pointed to the first Congress\'s charter of a bank and '
          'to the nature of a constitution, which marks only great outlines. The Court also held that a state may not tax '
          'the operations of an instrument the federal government uses to carry out its powers.',
          cases=[MCCULLOCH],
          quotes=[Q(MCCULLOCH, 'Let the end be legitimate, let it be within the scope of the constitution, and all means '
                               'which are appropriate, which are plainly adapted to that end, which are not prohibited, but '
                               'consist with the letter and spirit of the constitution, are constitutional.'),
                  Q(MCCULLOCH, 'To have prescribed the means by which government should, in all future time, execute its '
                               'powers, would have been to change, entirely, the character of the instrument, and give it '
                               'the properties of a legal code.')]),
        S('original-meaning', '2008 to today', 'Ordinary meaning to the founding generation (Heller)', 'foundation',
          'Justice Scalia, for a five-Justice majority, struck down the District of Columbia\'s ban on handguns in the home. '
          'He read the Second Amendment\'s words by their normal meaning to ordinary citizens of the founding era, treated '
          'the prefatory clause about the militia as announcing a purpose without limiting the operative clause, and used '
          'later commentary and practice as evidence of the public understanding. Justice Stevens, joined by Justices '
          'Souter, Ginsburg and Breyer, read the same text and the drafting history as protecting a right tied to militia '
          'service. Justice Breyer, joined by the same three, would have weighed the law\'s burdens against its benefits '
          'and asked how it compared with laws the founders thought possible.',
          cases=[HELLER],
          quotes=[Q(HELLER, 'Normal meaning may of course include an idiomatic meaning, but it excludes secret or technical '
                            'meanings that would not have been known to ordinary citizens in the founding generation.'),
                  Q(HELLER, 'The Second Amendment was adopted to protect the right of the people of each of the several '
                            'States to maintain a well-regulated militia.', 'dissent:Stevens'),
                  Q(HELLER, 'The question should not be whether a modern restriction on a right to self-defense '
                            'duplicates a past one, but whether that restriction, when compared with restrictions '
                            'originally thought possible, enjoys a similarly strong justification.', 'dissent:Breyer')]),
        S('text-history', '2022 to today', 'Fixed meaning, applied by historical analogy (Bruen)', 'current',
          'Justice Thomas, for six Justices, struck down New York\'s requirement that a person show special need to carry '
          'a handgun in public. When the Second Amendment\'s text covers the conduct, the government must show that its '
          'law fits the nation\'s historical tradition of firearm regulation; courts may not weigh the law\'s benefits. '
          'The Court said the Constitution\'s meaning is fixed when ratified but reaches circumstances the founders did not '
          'foresee, through reasoning by analogy, and it gave less weight to history long after 1791 or 1868. Justice '
          'Barrett, concurring, noted questions the Court left open about later practice and which era counts. Justice '
          'Breyer, joined by Justices Sotomayor and Kagan, dissented, saying a history-only test is unworkable for judges.',
          cases=[BRUEN],
          quotes=[Q(BRUEN, 'Although its meaning is fixed according to the understandings of those who ratified it, the '
                           'Constitution can, and must, apply to circumstances beyond those the Founders specifically '
                           'anticipated.'),
                  Q(BRUEN, 'How long after ratification may subsequent practice illuminate original public meaning?',
                    'concurrence:Barrett'),
                  Q(BRUEN, 'Courts are, after all, staffed by lawyers, not historians.', 'dissent:Breyer')]),
        S('principles', '2024 to today', 'A principle, not a historical twin (Rahimi)', 'current',
          'Chief Justice Roberts, for the Court, upheld the federal ban on gun possession by a person under a restraining '
          'order that finds a credible threat to an intimate partner, relying on founding-era surety and "going armed" laws. '
          'He said some lower courts had misread Bruen: a modern law must fit the principles underlying the tradition, not '
          'match a historical law exactly. Five Justices wrote concurrences. Justice Barrett described history as revealing '
          'principles; Justice Kavanaugh set out the roles of text, history before and after ratification, and precedent; '
          'Justice Jackson said lower courts were struggling to apply Bruen. Justice Thomas, the only dissenter, found no '
          'historical law with a comparable burden and justification.',
          cases=[RAHIMI],
          quotes=[Q(RAHIMI, 'Holding otherwise would be as mistaken as applying the protections of the right only to '
                            'muskets and sabers.'),
                  Q(RAHIMI, 'Historical regulations reveal a principle, not a mold.', 'concurrence:Barrett'),
                  Q(RAHIMI, 'History, not policy, is the proper guide.', 'concurrence:Kavanaugh')]),
        S('history-2026', '2026', 'Same method, different readings (Wolford, Barbara)', 'applied',
          'Trump v. Barbara held that children born in the United States to parents present unlawfully or temporarily are '
          'citizens at birth. Chief Justice Roberts, for five Justices, relied on the Citizenship Clause\'s words, the common '
          'law behind them and the debates over it, and said later history cannot override the text. Justice Kavanaugh would have '
          'rested only on a statute, reasoning that the clause\'s exceptions, like its rule, reach new circumstances. Justices '
          'Thomas, Alito and Gorsuch dissented, reading the same era\'s sources to require more than birth here. In Wolford v. Lopez, six to '
          'three, the majority and the dissents disagreed over whether colonial laws on hunting supported Hawaii\'s limit on '
          'carrying guns onto private property.',
          cases=[BARBARA, WOLFORD],
          quotes=[Q(BARBARA, 'postenactment history cannot override the text.'),
                  Q(BARBARA, 'So ordinarily, both the relevant constitutional rule and the constitutional exceptions (as of '
                             '1787, 1791, or 1868, as the case may be) apply to new circumstances.', 'part:Kavanaugh')]),
    ],
    open=[
        O('Does the Constitution\'s meaning change with new conditions, or only its application?',
          'In Blaisdell (1934) Chief Justice Hughes, for five Justices, upheld Minnesota\'s Depression-era moratorium on '
          'mortgage foreclosures against a Contract Clause challenge, and Justice Sutherland, joined by Justices Van '
          'Devanter, McReynolds and Butler, dissented. The Court\'s recent cases treat meaning as fixed at ratification, but '
          'Justices still divide over how far history should decide cases.',
          [P('Meaning grows with experience',
             'Chief Justice Hughes said the clause must not be confined to the framers\' outlook and that later decisions '
             'had kept its spirit while meeting new public needs. In Rahimi, Justice Sotomayor, joined by Justice Kagan, '
             'warned against rigid reliance on history.',
             [Q(BLAISDELL, 'This development is a growth from the seeds which the fathers planted.'),
              Q(RAHIMI, 'History has a role to play in Second Amendment analysis, but a rigid adherence to history '
                        '(particularly history predating the inclusion of women and people of color as full members of '
                        'the polity) impoverishes constitutional interpretation and hamstrings our democracy.',
                'concurrence:Sotomayor')]),
           P('Meaning is fixed when adopted',
             'Justice Sutherland said a provision means the same in an emergency as when adopted, and that the remedy for a '
             'provision that no longer suits is amendment. Heller said rights keep the scope they had when adopted.',
             [Q(BLAISDELL, 'A provision of the Constitution, it is hardly necessary to say, does not admit of two '
                           'distinctly opposite interpretations. It does not mean one thing at one time and an entirely '
                           'different thing at another time.', 'dissent:Sutherland'),
              Q(HELLER, 'Constitutional rights are enshrined with the scope they were understood to have when the people '
                        'adopted them, whether or not future legislatures or (yes) even future judges think that scope '
                        'too broad.')])]),
    ])
