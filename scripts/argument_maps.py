"""Argument maps for the Argument map view on doctrine pages (#/doctrines/<id>?by=arguments). Read by
build_argument_maps.py, which checks every quotation word for word against the opinion text before writing
docs/data/argument-maps.js. Pilot (Dec 20, 2026): one landmark clash each for four doctrines. Picks, claims and
summaries by Claude; the page labels every one AI.

An argument map lays out the competing answers to one question the Court decided, the arguments each side made
(sorted by kind), and which argument answers which. It sits beside "How the test changed" (doctrine_evolution.py):
that view follows the test over time; this one opens a single decision and shows how its opinions argued.

M[doctrine id] = [MAP(id, question, case, context, held, sides, later)]
  question  the question the Justices disagreed about, in plain words
  case      the decision (scotus.js id); its holding line comes from casesum, as in the evolution view
  context   what the case was about (AI)
  held      how the Court answered, in one or two sentences, with the vote (AI)
  sides     [SIDE(id, label, who, summary, args)]: the competing answers, shown side by side
            who      which Justices took this side, in a few words
  args      [A(id, kind, claim, quotes, answers=())]
            kind     one of KINDS below
            claim    the argument in one sentence (AI)
            quotes   the opinion's own words that make it (Q, as in doctrine_evolution.py)
            answers  ids of arguments on another side that this one responds to (the page links them both ways)
  later     (evolution step id, sentence): what became of the question, linked to "How the test changed" (AI)

A quote is Q(case id, text, opinion), exactly as in doctrine_evolution.py, plus one more opinion kind:
'judgment:Name' for an opinion concurring in the judgment only (checked as a concurrence by that Justice). The
build also requires the Justice named in the pick to be the author of the opinion that holds the words, not only one
of the Justices who joined it.
"""

KINDS = [
    ('text', 'Text and principle'),
    ('history', 'History'),
    ('structure', 'Structure and the courts’ role'),
    ('precedent', 'Precedent'),
    ('facts', 'The facts and the record'),
    ('consequences', 'Purposes and consequences'),
]


def Q(cid, text, who=''):
    return (cid, text, who)


def A(id, kind, claim, quotes, answers=()):
    return dict(id=id, k=kind, t=claim, q=list(quotes), ans=list(answers))


def SIDE(id, label, who, summary, args):
    return dict(id=id, t=label, who=who, s=summary, args=list(args))


def MAP(id, question, case, context, held, sides, later=None):
    return dict(id=id, t=question, c=case, s=context, held=held, sides=list(sides), later=later)


M = {}

# ---------------------------------------------------------------------------------------------------------------
H = '2007/07-290'   # District of Columbia v. Heller (2008)

M['second-amendment'] = [MAP(
    'heller', 'Does the Second Amendment protect a right to keep a gun for self-defense, or only for militia service?', H,
    'The District of Columbia banned handguns and required other guns in the home to be kept unloaded and '
    'disassembled or locked. Dick Heller, a special police officer, was refused a license to keep a handgun at home. '
    'The case turned on what the Amendment\'s two clauses mean together, and on whether a court may weigh a gun law\'s '
    'benefits against its burden on the right.',
    'Five Justices held that the Amendment protects an individual right to keep and bear arms, with self-defense at its '
    'core, and struck down the handgun ban. Four dissented in two opinions: Justice Stevens on the meaning of the right, '
    'Justice Breyer on how a court should test gun laws even if the right is individual.',
    [
        SIDE('court', 'An individual right, with self-defense at its core', 'Scalia, for the Court (5 Justices)',
             'The operative clause guarantees a pre-existing personal right; the preface states one purpose for writing it '
             'down but does not narrow it. A ban on the most popular weapon for defending the home fails under any '
             'standard, and judges may not weigh the right away case by case.',
             [
                 A('preface', 'text', 'The opening clause states a purpose; it does not limit the right that follows.',
                   [Q(H, 'The former does not limit the latter grammatically, but rather announces a purpose.')]),
                 A('people', 'text', '"The people" elsewhere in the Bill of Rights means every member of the community, not '
                   'members of a militia.',
                   [Q(H, 'Reading the Second Amendment as protecting only the right to “keep and bear Arms” in an organized '
                         'militia therefore fits poorly with the operative clause’s description of the holder of that right '
                         'as “the people.”')]),
                 A('bear', 'text', '"Bear arms" had a purely military sense only in the phrase "bear arms against".',
                   [Q(H, 'But it unequivocally bore that idiomatic meaning only when followed by the preposition “against,” '
                         'which was in turn followed by the target of the hostilities.')],
                   answers=['bear-mil']),
                 A('preexisting', 'history', 'The Amendment wrote down a right that already existed in English and colonial law.',
                   [Q(H, 'it has always been widely understood that the Second Amendment, like the First and Fourth '
                         'Amendments, codified a pre-existing right.')]),
                 A('purpose', 'history', 'Protecting the militia was the reason for writing the right down, not the only '
                   'reason people valued it.',
                   [Q(H, 'The prefatory clause does not suggest that preserving the militia was the only reason Americans '
                         'valued the ancient right; most undoubtedly thought it even more important for self-defense and '
                         'hunting.')],
                   answers=['drafting']),
                 A('colonial-reply', 'history', 'Founding-era fire-safety laws were nothing like a ban on handguns in the home.',
                   [Q(H, 'Nothing about those fire-safety laws undermines our analysis; they do not remotely burden the right '
                         'of self-defense as much as an absolute ban on handguns.')],
                   answers=['colonial']),
                 A('miller', 'precedent', 'United States v. Miller decided only which weapons are protected, not who holds the right.',
                   [Q(H, 'Miller stands only for the proposition that the Second Amendment right, whatever its nature, '
                         'extends only to certain types of weapons.'),
                    Q(H, 'It is particularly wrongheaded to read Miller for more than what it said, because the case did not '
                         'even purport to be a thorough examination of the Second Amendment.')],
                   answers=['miller-reliance']),
                 A('no-balancing', 'structure', 'A right that judges may balance away case by case is no guarantee at all.',
                   [Q(H, 'We know of no other enumerated constitutional right whose core protection has been subjected to a '
                         'freestanding “interest-balancing” approach.'),
                    Q(H, 'A constitutional guarantee subject to future judges’ assessments of its usefulness is no '
                         'constitutional guarantee at all.')],
                   answers=['balance', 'defer']),
                 A('off-table', 'consequences', 'The Constitution takes some policy choices away from legislatures, and a '
                   'handgun ban in the home is one of them.',
                   [Q(H, 'It is enough to note, as we have observed, that the American people have considered the handgun to '
                         'be the quintessential self-defense weapon.'),
                    Q(H, 'But the enshrinement of constitutional rights necessarily takes certain policy choices off the '
                         'table.')],
                   answers=['problems']),
             ]),
        SIDE('militia', 'A right tied to service in a state militia', 'Stevens, dissenting (4 Justices)',
             'Read as a whole, with its preamble given full effect, the Amendment protects the people\'s right to keep and '
             'use arms as part of a well-regulated militia. Its drafting history and seventy years of reliance on Miller '
             'point the same way.',
             [
                 A('preamble', 'text', 'The preamble tells the reader what the right is for and how to read the rest.',
                   [Q(H, 'The preamble thus both sets forth the object of the Amendment and informs the meaning of the '
                         'remainder of its text.', 'dissent:Stevens'),
                    Q(H, 'Perhaps the Court’s approach to the text is acceptable advocacy, but it is surely an unusual '
                         'approach for judges to follow.', 'dissent:Stevens')],
                   answers=['preface']),
                 A('people-militia', 'text', '"The people" here points back to the militia named in the preamble.',
                   [Q(H, 'Similarly, the words “the people” in the Second Amendment refer back to the object announced in '
                         'the Amendment’s preamble.', 'dissent:Stevens')],
                   answers=['people']),
                 A('bear-mil', 'text', 'Standing alone, "bear arms" was a familiar idiom for military service.',
                   [Q(H, 'The term “bear arms” is a familiar idiom; when used unadorned by any additional words, its meaning '
                         'is “to serve as a soldier, do military service, fight.”', 'dissent:Stevens')],
                   answers=['bear']),
                 A('drafting', 'history', 'Madison chose the military wording and set aside drafts that protected civilian use.',
                   [Q(H, 'Madison’s decision to model the Second Amendment on the distinctly military Virginia proposal is '
                         'therefore revealing, since it is clear that he considered and rejected formulations that would have '
                         'unambiguously protected civilian uses of firearms.', 'dissent:Stevens'),
                    Q(H, 'Madison’s initial inclusion of an exemption for conscientious objectors sheds revelatory light on '
                         'the purpose of the Amendment.', 'dissent:Stevens')],
                   answers=['preexisting', 'purpose']),
                 A('miller-reliance', 'precedent', 'Judges and legislatures relied on Miller\'s militia reading for seventy years.',
                   [Q(H, 'Since our decision in Miller, hundreds of judges have relied on the view of the Amendment we '
                         'endorsed there; we ourselves affirmed it in 1980.', 'dissent:Stevens'),
                    Q(H, 'Standing alone, that is insufficient reason to disregard a unanimous opinion of this Court, upon '
                         'which substantial reliance has been placed by legislators and citizens for nearly 70 years.',
                      'dissent:Stevens')],
                   answers=['miller']),
                 A('judicial-role', 'structure', 'The new right will move national policy on guns from legislatures to courts.',
                   [Q(H, 'I do not know whether today’s decision will increase the labor of federal judges to the “breaking '
                         'point” envisioned by Justice Cardozo, but it will surely give rise to a far more active judicial '
                         'role in making vitally important national policy decisions than was envisioned at any time in the '
                         '18th, 19th, or 20th centuries.', 'dissent:Stevens')],
                   answers=['off-table']),
             ]),
        SIDE('balancing', 'Even if the right is individual, weigh the law\'s benefits against its burden', 'Breyer, dissenting (4 Justices)',
             'Assuming the Amendment protects self-defense, it still allows reasonable regulation. Colonial cities restricted '
             'guns too, and a court should ask whether a law burdens the right out of proportion to its benefits, giving '
             'weight to the legislature\'s judgment about crime.',
             [
                 A('colonial', 'history', 'Colonial cities regulated guns and gunpowder; history shows the right was never absolute.',
                   [Q(H, 'This historical evidence demonstrates that a self-defense assumption is the beginning, rather than '
                         'the end, of any constitutional inquiry.', 'dissent:Breyer'),
                    Q(H, 'insofar as we look to history to discover how we can constitutionally regulate a right to '
                         'self-defense, we must look, not to what 18th-century legislatures actually did enact, but to what '
                         'they would have thought they could enact.', 'dissent:Breyer')]),
                 A('balance', 'precedent', 'The Court already balances interests in other areas of constitutional law.',
                   [Q(H, 'I would simply adopt such an interest-balancing inquiry explicitly.', 'dissent:Breyer'),
                    Q(H, 'As I have previously explained, this is an approach that the Court has taken in other areas of '
                         'constitutional law.', 'dissent:Breyer')],
                   answers=['no-balancing']),
                 A('defer', 'structure', 'Legislatures are better placed than courts to judge the evidence about gun violence.',
                   [Q(H, 'In applying this kind of standard the Court normally defers to a legislature’s empirical judgment '
                         'in matters where a legislature is likely to have greater expertise and greater institutional '
                         'factfinding capacity.', 'dissent:Breyer')],
                   answers=['no-balancing']),
                 A('problems', 'consequences', 'The decision invites lawsuits against gun laws everywhere and leaves no clear test.',
                   [Q(H, 'The decision will encourage legal challenges to gun regulation throughout the Nation.', 'dissent:Breyer'),
                    Q(H, 'As important, the majority’s decision threatens severely to limit the ability of more '
                         'knowledgeable, democratically elected officials to deal with gun-related problems.', 'dissent:Breyer')],
                   answers=['off-table']),
             ]),
    ],
    later=('history', 'Bruen (2022) built on the Court\'s side of this map: it kept the individual right, rejected '
                      'balancing of the kind Justice Breyer proposed, and made text and historical tradition the test.'),
)]

# ---------------------------------------------------------------------------------------------------------------
L = '1994/93-1260'   # United States v. Lopez (1995)

M['commerce-clause'] = [MAP(
    'lopez', 'Can Congress ban guns near schools under its power to regulate interstate commerce?', L,
    'The Gun-Free School Zones Act of 1990 made it a federal crime to have a gun within 1,000 feet of a school. A '
    'twelfth-grader who brought a handgun to his San Antonio high school was charged under it. For the first time since '
    '1937 the Court had to say whether there is any activity the Commerce Clause cannot reach through its effects.',
    'Five Justices held that the Act exceeded the commerce power because carrying a gun near a school is not economic '
    'activity that substantially affects interstate commerce. Four dissented.',
    [
        SIDE('court', 'No: carrying a gun is not economic activity', 'Rehnquist, for the Court (5 Justices); Kennedy, concurring',
             'Congress has only the powers the Constitution lists. The modern cases let it reach local activity that is '
             'economic and, added up, substantially affects interstate commerce; possessing a gun near a school is neither, '
             'and the Government\'s theory would leave nothing beyond federal reach.',
             [
                 A('not-commerce', 'text', 'The statute has nothing to do with commerce or any economic enterprise.',
                   [Q(L, 'Section 922(q) is a criminal statute that by its terms has nothing to do with “commerce” or any sort '
                         'of economic enterprise, however broadly one might define those terms.')]),
                 A('enumerated', 'structure', 'The Constitution grants limited powers; upholding the Act would create a '
                   'federal police power.',
                   [Q(L, 'The Constitution creates a Federal Government of enumerated powers.'),
                    Q(L, 'To uphold the Government’s contentions here, we would have to pile inference upon inference in a '
                         'manner that would bid fair to convert congressional authority under the Commerce Clause to a general '
                         'police power of the sort retained by the States.')],
                   answers=['rational']),
                 A('states', 'structure', 'Education is a traditional concern of the States, which can try different solutions.',
                   [Q(L, 'An interference of these dimensions occurs here, for it is well established that education is a '
                         'traditional concern of the States.', 'concurrence:Kennedy'),
                    Q(L, 'In this circumstance, the theory and utility of our federalism are revealed, for the States may '
                         'perform their role as laboratories for experimentation to devise various solutions where the best '
                         'solution is far from clear.', 'concurrence:Kennedy')]),
                 A('limits', 'precedent', 'Even the broadest New Deal cases set outer limits and involved economic activity.',
                   [Q(L, 'But even these modern-era precedents which have expanded congressional power under the Commerce '
                         'Clause confirm that this power is subject to outer limits.'),
                    Q(L, 'Even Wickard, which is perhaps the most far reaching example of Commerce Clause authority over '
                         'intrastate activity, involved economic activity in a way that the possession of a gun in a school zone '
                         'does not.')],
                   answers=['cumulative', 'wickard']),
                 A('stare', 'precedent', 'The settled cases on commercial transactions stay; this case only marks their edge.',
                   [Q(L, 'Stare decisis operates with great force in counseling us not to call in question the essential '
                         'principles now in place respecting the congressional power to regulate transactions of a commercial '
                         'nature.', 'concurrence:Kennedy')],
                   answers=['innovation']),
                 A('no-limit', 'consequences', 'The Government\'s reasoning would let Congress regulate family law or schooling itself.',
                   [Q(L, 'Under the theories that the Government presents in support of § 922(q), it is difficult to perceive '
                         'any limitation on federal power, even in areas such as criminal law enforcement or education where '
                         'States historically have been sovereign.'),
                    Q(L, 'Similarly, under the Government’s “national productivity” reasoning, Congress could regulate any '
                         'activity that it found was related to the economic productivity of individual citizens: family law '
                         '(including marriage, divorce, and child custody), for example.')],
                   answers=['education']),
                 A('uncertainty', 'consequences', 'Some uncertainty is the price of a government whose powers have limits.',
                   [Q(L, 'But, so long as Congress’ authority is limited to those powers enumerated in the Constitution, and so '
                         'long as those enumerated powers are interpreted as having judicially enforceable outer limits, '
                         'congressional legislation under the Commerce Clause always will engender “legal uncertainty.”')],
                   answers=['unsettles']),
             ]),
        SIDE('original', 'No, and the substantial-effects test itself should be reconsidered', 'Thomas, concurring',
             'The Commerce Clause gives power over commerce, not over everything that affects it. The substantial-effects '
             'test is a twentieth-century invention, and its logic would let Congress regulate every part of life.',
             [
                 A('no-clause', 'text', 'The Framers wrote no "substantially affects commerce" clause.',
                   [Q(L, 'Clearly, the Framers could have drafted a Constitution that contained a “substantially affects '
                         'interstate commerce” Clause had that been their objective.', 'concurrence:Thomas'),
                    Q(L, 'Indeed, if a “substantial effects” test can be appended to the Commerce Clause, why not to every '
                         'other power of the Federal Government?', 'concurrence:Thomas')]),
                 A('founders', 'history', 'The founding generation expected most of life, even matters affecting commerce, to '
                   'stay outside federal power.',
                   [Q(L, 'The Founding Fathers confirmed that most areas of life (even many matters that would have '
                         'substantial effects on commerce) would remain outside the reach of the Federal Government.',
                      'concurrence:Thomas')]),
                 A('innovation', 'precedent', 'No case before the New Deal read the clause so broadly.',
                   [Q(L, 'My review of the case law indicates that the substantial effects test is but an innovation of the '
                         '20th century.', 'concurrence:Thomas')],
                   answers=['cumulative']),
                 A('omnibus', 'consequences', 'Adding up effects can always draw the circle wide enough to cover anything.',
                   [Q(L, 'But one always can draw the circle broadly enough to cover an activity that, when taken in isolation, '
                         'would not have substantial effects on commerce.', 'concurrence:Thomas'),
                    Q(L, 'Under our jurisprudence, if Congress passed an omnibus “substantially affects interstate commerce” '
                         'statute, purporting to regulate every aspect of human existence, the Act apparently would be '
                         'constitutional.', 'concurrence:Thomas')],
                   answers=['cumulative']),
             ]),
        SIDE('deference', 'Yes: Congress could rationally find that guns in schools affect the economy', 'Breyer, dissenting (4 Justices); Souter, dissenting',
             'Courts ask only whether Congress had a rational basis, and they look at the combined effect of all similar acts. '
             'Gun violence harms education, and education is tied to the national economy; the Court\'s line between '
             'commercial and noncommercial activity is new and will unsettle the law.',
             [
                 A('rational', 'structure', 'The question is only whether Congress could rationally find a substantial effect.',
                   [Q(L, 'Thus, the specific question before us, as the Court recognizes, is not whether the “regulated '
                         'activity sufficiently affected interstate commerce,” but, rather, whether Congress could have had “a '
                         'rational basis” for so concluding.', 'dissent:Breyer')],
                   answers=['enumerated']),
                 A('lochner-lesson', 'history', 'The Court\'s attempts before 1937 to police economic legislation failed.',
                   [Q(L, 'In any event, there is no reason to hope that the Court’s qualification of rational basis review will '
                         'be any more successful than the efforts at substantive economic review made by our predecessors as '
                         'the century began.', 'dissent:Souter')],
                   answers=['not-commerce']),
                 A('cumulative', 'precedent', 'Courts must count the combined effect of all similar acts, not one gun.',
                   [Q(L, 'Second, in determining whether a local activity will likely have a significant effect upon '
                         'interstate commerce, a court must consider, not the effect of an individual act (a single instance '
                         'of gun possession), but rather the cumulative effect of all similar instances (i. e., the effect of '
                         'all guns possessed in or near schools).', 'dissent:Breyer')]),
                 A('wickard', 'precedent', 'Wickard and the other cases did not turn on whether the activity was economic.',
                   [Q(L, 'Although the majority today attempts to categorize Perez, McClung, and Wickard as involving '
                         'intrastate “economic activity,” ante, at 559, the Courts that decided each of those cases did not '
                         'focus upon the economic nature of the activity regulated.', 'dissent:Breyer')],
                   answers=['limits']),
                 A('education', 'facts', 'School violence harms education, and education drives the national economy.',
                   [Q(L, 'Congress could therefore have found a substantial educational problem — teachers unable to teach, '
                         'students unable to learn — and concluded that guns near schools contribute substantially to the size '
                         'and scope of that problem.', 'dissent:Breyer'),
                    Q(L, 'Education, although far more than a matter of economics, has long been inextricably intertwined with '
                         'the Nation’s economy.', 'dissent:Breyer')],
                   answers=['no-limit']),
                 A('unsettles', 'consequences', 'The new line between commercial and noncommercial activity unsettles settled law.',
                   [Q(L, 'The third legal problem created by the Court’s holding is that it threatens legal uncertainty in an '
                         'area of law that, until this case, seemed reasonably well settled.', 'dissent:Breyer')],
                   answers=['uncertainty']),
             ]),
    ],
    later=('raich', 'Morrison (2000) applied the same economic-activity line to violence against women; Raich (2005) '
                    'then upheld federal power over homegrown marijuana as part of a national market, and Justice Thomas '
                    'repeated his call to revisit the test.'),
)]

# ---------------------------------------------------------------------------------------------------------------
J = '2011/10-1259'   # United States v. Jones (2012)

M['fourth-amendment'] = [MAP(
    'jones', 'Why is tracking a car with a GPS device a search: because of the trespass, or because of the privacy lost?', J,
    'Police attached a GPS tracker to the underside of a Jeep used by a suspected drug dealer and followed its movements '
    'for 28 days. All nine Justices agreed that this was a search. They split over why, and the answer decides what '
    'happens when the police track people without touching anything they own.',
    'The Court held, 9-0, that installing the device and using it to monitor the car was a search. Five Justices rested '
    'on the physical trespass; four, concurring in the judgment, would have asked whether long-term monitoring defeated '
    'reasonable expectations of privacy. Justice Sotomayor joined the Court and wrote separately on both points.',
    [
        SIDE('court', 'A search, because the police physically occupied private property to gather information',
             'Scalia, for the Court (5 Justices)',
             'The Amendment protects "persons, houses, papers, and effects", and for most of its history a search meant a '
             'government trespass on them. Katz added a privacy test beside that rule without taking it away, so the case '
             'can be decided without saying how long tracking may last.',
             [
                 A('effects', 'text', 'The Amendment lists the property it protects, which shows its tie to property.',
                   [Q(J, 'The text of the Fourth Amendment reflects its close connection to property, since otherwise it would '
                         'have referred simply to “the right of the people to be secure against unreasonable searches and '
                         'seizures”; the phrase “in their persons, houses, papers, and effects” would have been superfluous.')],
                   answers=['terms']),
                 A('guarantee', 'history', 'The Amendment must give at least the protection it gave in 1791, when a trespass was a search.',
                   [Q(J, 'Consistent with this understanding, our Fourth Amendment jurisprudence was tied to common-law '
                         'trespass, at least until the latter half of the 20th century.'),
                    Q(J, 'What we apply is an 18th-century guarantee against unreasonable searches, which we believe must '
                         'provide at a minimum the degree of protection it afforded when it was adopted.')],
                   answers=['tort']),
                 A('added', 'precedent', 'Katz added the privacy test; it did not replace the trespass rule.',
                   [Q(J, 'Katz did not narrow the Fourth Amendment’s scope.'),
                    Q(J, 'For unlike the concurrence, which would make Katz the exclusive test, we do not make trespass the '
                         'exclusive test.')],
                   answers=['katz']),
                 A('not-now', 'consequences', 'There is no need to draw a line on how long tracking may last in this case.',
                   [Q(J, 'And even accepting that novelty, it remains unexplained why a 4-week investigation is “surely” too '
                         'long and why a drug-trafficking conspiracy involving substantial amounts of cash and narcotics is '
                         'not an “extraordinary offens[e]” which may permit longer observation.'),
                    Q(J, 'We may have to grapple with these “vexing problems” in some future case where a classic trespassory '
                         'search is not involved and resort must be had to Katz analysis; but there is no reason for rushing '
                         'forward to resolve them here.')],
                   answers=['long-term', 'incongruous']),
             ]),
        SIDE('privacy', 'A search, because weeks of tracking defeat reasonable expectations of privacy',
             'Alito, concurring in the judgment (4 Justices)',
             'Since Katz, a trespass is neither needed nor enough. Attaching the device found nothing; following the car '
             'for four weeks is what intruded, because such tracking used to be too costly to do. Where technology changes '
             'quickly, legislatures may be better placed to set the rules.',
             [
                 A('terms', 'text', 'Attaching the device was not itself a search or a seizure under the Amendment\'s words.',
                   [Q(J, 'The Fourth Amendment prohibits “unreasonable searches and seizures,” and the Court makes very little '
                         'effort to explain how the attachment or use of the GPS device fits within these terms.',
                      'judgment:Alito'),
                    Q(J, 'It is clear that the attachment of the GPS device was not itself a search; if the device had not '
                         'functioned or if the officers had not used it, no information would have been obtained.',
                      'judgment:Alito')],
                   answers=['effects']),
                 A('tort', 'history', 'Eighteenth-century trespass law has no real analogue for electronic tracking.',
                   [Q(J, 'Ironically, the Court has chosen to decide this case based on 18th-century tort law.', 'judgment:Alito'),
                    Q(J, 'But it is almost impossible to think of late-18thcentury situations that are analogous to what took '
                         'place in this case.', 'judgment:Alito')],
                   answers=['guarantee']),
                 A('katz', 'precedent', 'Katz replaced the trespass rule.',
                   [Q(J, 'Katz v. United States, 389 U. S. 347 (1967), finally did away with the old approach, holding that a '
                         'trespass was not required for a Fourth Amendment violation.', 'judgment:Alito')],
                   answers=['added']),
                 A('long-term', 'facts', 'Long-term tracking used to be impractical, so people did not expect it.',
                   [Q(J, 'Traditional surveillance for any extended period of time was difficult and costly and therefore '
                         'rarely undertaken.', 'judgment:Alito'),
                    Q(J, 'But the use of longer term GPS monitoring in investigations of most offenses impinges on '
                         'expectations of privacy.', 'judgment:Alito')]),
                 A('incongruous', 'consequences', 'The trespass rule covers a brief touch but not tracking without one.',
                   [Q(J, 'Second, the Court’s approach leads to incongruous results.', 'judgment:Alito'),
                    Q(J, 'If the police attach a GPS device to a car and use the device to follow the car for even a brief '
                         'time, under the Court’s theory, the Fourth Amendment applies.', 'judgment:Alito')],
                   answers=['not-now']),
                 A('legislature', 'structure', 'Legislatures may be better placed to set rules for new surveillance technology.',
                   [Q(J, 'In circumstances involving dramatic technological change, the best solution to privacy concerns may '
                         'be legislative.', 'judgment:Alito'),
                    Q(J, 'A legislative body is well situated to gauge changing public attitudes, to draw detailed lines, and '
                         'to balance privacy and public safety in a comprehensive way.', 'judgment:Alito')]),
             ]),
        SIDE('both', 'Both: trespass is the minimum, and aggregated data needs its own answer', 'Sotomayor, concurring',
             'The trespass rule is a floor that Justice Alito\'s approach would remove. But most tracking needs no touch, so '
             'the privacy test must take account of what GPS data reveals, and the rule that information shared with others '
             'is unprotected may need rethinking.',
             [
                 A('minimum', 'precedent', 'The trespass rule is an irreducible minimum that Katz added to, not replaced.',
                   [Q(J, 'As the majority’s opinion makes clear, however, Katz’s reasonable-expectation-of-privacy test '
                         'augmented, but did not displace or diminish, the common-law trespassory test that preceded it.',
                      'concurrence:Sotomayor'),
                    Q(J, 'By contrast, the trespassory test applied in the majority’s opinion reflects an irreducible '
                         'constitutional minimum: When the government physically invades personal property to gather '
                         'information, a search occurs.', 'concurrence:Sotomayor')],
                   answers=['katz']),
                 A('aggregated', 'consequences', 'GPS records can reveal a person\'s beliefs and habits, even over a short time.',
                   [Q(J, 'I would ask whether people reasonably expect that their movements will be recorded and aggregated '
                         'in a manner that enables the government to ascertain, more or less at will, their political and '
                         'religious beliefs, sexual habits, and so on.', 'concurrence:Sotomayor')],
                   answers=['not-now']),
                 A('third-parties', 'precedent', 'The third-party rule may not fit an age when everyone shares data to get through the day.',
                   [Q(J, 'More fundamentally, it may be necessary to reconsider the premise that an individual has no '
                         'reasonable expectation of privacy in information voluntarily disclosed to third parties.',
                      'concurrence:Sotomayor'),
                    Q(J, 'This approach is ill suited to the digital age, in which people reveal a great deal of information '
                         'about themselves to third parties in the course of carrying out mundane tasks.',
                      'concurrence:Sotomayor')]),
             ]),
    ],
    later=('carpenter', 'Carpenter (2018) took up the questions left open here: it held that collecting a week or more of '
                        'cell-phone location records is a search, citing the concurrences on long-term tracking.'),
)]

# ---------------------------------------------------------------------------------------------------------------
G = '2002/02-241'   # Grutter v. Bollinger (2003)

M['affirmative-action'] = [MAP(
    'grutter', 'May a public law school consider race to enroll a diverse class?', G,
    'Barbara Grutter, a white Michigan resident, was turned down by the University of Michigan Law School, which '
    'considered race as one factor in seeking a "critical mass" of underrepresented minority students. The Court had not '
    'ruled on race in university admissions since Bakke, where Justice Powell alone had accepted diversity as a reason.',
    'Five Justices held that the Law School had a compelling interest in a diverse student body and that its '
    'individualized, holistic review was narrowly tailored. Four dissented in three opinions.',
    [
        SIDE('court', 'Yes, as one factor in individualized review', 'O’Connor, for the Court (5 Justices); Ginsburg, concurring',
             'Following Justice Powell, the Court accepted diversity as a compelling interest and gave weight to the '
             'school\'s educational judgment. A flexible "plus" in a full review of each file is not a quota, and race-'
             'conscious admissions should end in time.',
             [
                 A('powell', 'precedent', 'Justice Powell\'s opinion in Bakke has guided admissions for 25 years; the Court now adopts it.',
                   [Q(G, 'Since this Court’s splintered decision in Bakke, Justice Powell’s opinion announcing the judgment of '
                         'the Court has served as the touchstone for constitutional analysis of race-conscious admissions '
                         'policies.'),
                    Q(G, 'Today, we hold that the Law School has a compelling interest in attaining a diverse student body.')]),
                 A('defer', 'structure', 'Courts give weight to a university\'s educational judgment without weakening strict scrutiny.',
                   [Q(G, 'The Law School’s educational judgment that such diversity is essential to its educational mission is '
                         'one to which we defer.'),
                    Q(G, 'Our scrutiny of the interest asserted by the Law School is no less strict for taking into account '
                         'complex educational judgments in an area that lies primarily within the expertise of the university.')],
                   answers=['unprecedented', 'scrutiny']),
                 A('holistic', 'facts', 'The school reviews every applicant as an individual; seeking a critical mass is not a quota.',
                   [Q(G, 'Here, the Law School engages in a highly individualized, holistic review of each applicant’s file, '
                         'giving serious consideration to all the ways an applicant might contribute to a diverse educational '
                         'environment.'),
                    Q(G, 'The Law School\'s goal of attaining a critical mass of underrepresented minority students does not '
                         'transform its program into a quota.')],
                   answers=['sham', 'powell-half']),
                 A('leaders', 'consequences', 'Diverse classes break down stereotypes and keep the path to leadership open to all.',
                   [Q(G, 'As the District Court emphasized, the Law School’s admissions policy promotes “cross-racial '
                         'understanding,” helps to break down racial stereotypes, and “enables [students] to better understand '
                         'persons of different races.”'),
                    Q(G, 'In order to cultivate a set of leaders with legitimacy in the eyes of the citizenry, it is necessary '
                         'that the path to leadership be visibly open to talented and qualified individuals of every race and '
                         'ethnicity.')],
                   answers=['elite']),
                 A('end-point', 'consequences', 'The Court expects racial preferences to be unnecessary in 25 years.',
                   [Q(G, 'We expect that 25 years from now, the use of racial preferences will no longer be necessary to further '
                         'the interest approved today.')]),
                 A('legacy', 'history', 'Legal segregation ended only a generation before Bakke, and bias persists.',
                   [Q(G, 'Moreover, it was only 25 years before Bakke that this Court declared public school segregation '
                         'unconstitutional, a declaration that, after prolonged resistance, yielded an end to a law-enforced '
                         'racial caste system, itself the legacy of centuries of slavery.', 'concurrence:Ginsburg'),
                    Q(G, 'It is well documented that conscious and unconscious race bias, even rank discrimination based on '
                         'race, remain alive in our land, impeding realization of our highest values and ideals.',
                      'concurrence:Ginsburg')]),
             ]),
        SIDE('balancing', 'No: this program is racial balancing, and the review was not strict', 'Rehnquist, dissenting (4 Justices); Kennedy, dissenting',
             'Even accepting diversity as a goal, the school\'s numbers show it admitted each minority group in proportion to '
             'its share of applicants, and the Court deferred where strict scrutiny required proof.',
             [
                 A('sham', 'facts', 'The admissions numbers track each group\'s share of applicants, which "critical mass" cannot explain.',
                   [Q(G, 'Stripped of its “critical mass” veil, the Law School’s program is revealed as a naked effort to '
                         'achieve racial balancing.', 'dissent:Rehnquist'),
                    Q(G, 'But the Law School’s disparate admissions practices with respect to these minority groups demonstrate '
                         'that its alleged goal of “critical mass” is simply a sham.', 'dissent:Rehnquist')],
                   answers=['holistic']),
                 A('unprecedented', 'structure', 'The Court used the words of strict scrutiny but deferred as never before.',
                   [Q(G, 'Although the Court recites the language of our strict scrutiny analysis, its application of that '
                         'review is unprecedented in its deference.', 'dissent:Rehnquist')],
                   answers=['defer']),
                 A('powell-half', 'precedent', 'The Court took Justice Powell\'s approval of race but dropped his safeguard of '
                   'individual review.',
                   [Q(G, 'It is unfortunate, however, that the Court takes the first part of Justice Powell’s rule but abandons '
                         'the second.', 'dissent:Kennedy'),
                    Q(G, 'The Law School has not demonstrated how individual consideration is, or can be, preserved at this '
                         'stage of the application process given the instruction to attain what it calls critical mass.',
                      'dissent:Kennedy')],
                   answers=['powell', 'holistic']),
             ]),
        SIDE('colorblind', 'No: the Constitution forbids the State to sort by race at all', 'Thomas, concurring in part and dissenting in part',
             'Every racial classification demeans, whatever its aim. An elite law school is not a compelling necessity, '
             'preferences stigmatize those they are meant to help, and the Constitution means the same thing now as it '
             'will in 25 years.',
             [
                 A('abhors', 'text', 'The Equal Protection Clause condemns every racial classification, whatever its purpose.',
                   [Q(G, 'The Constitution abhors classifications based on race, not only because those classifications can '
                         'harm favored races or are based on illegitimate motives, but also because every time the government '
                         'places citizens on racial registers and makes race relevant to the provision of burdens or benefits, '
                         'it demeans us all.', 'part:Thomas')]),
                 A('same-thing', 'text', 'If the program is unconstitutional in 25 years, it is unconstitutional now.',
                   [Q(G, 'I respectfully dissent from the remainder of the Court’s opinion and the judgment, however, because I '
                         'believe that the Law School’s current use of race violates the Equal Protection Clause and that the '
                         'Constitution means the same thing today as it will in 300 months.', 'part:Thomas')],
                   answers=['end-point']),
                 A('equality', 'history', 'The founding principle of equality, and Frederick Douglass, reject such help.',
                   [Q(G, 'Like Douglass, I believe blacks can achieve in every avenue of American life without the meddling of '
                         'university administrators.', 'part:Thomas'),
                    Q(G, 'For the immediate future, however, the majority has placed its imprimatur on a practice that can only '
                         'weaken the principle of equality embodied in the Declaration of Independence and the Equal Protection '
                         'Clause.', 'part:Thomas')],
                   answers=['legacy']),
                 A('scrutiny', 'structure', 'Deference to the school is the opposite of strict scrutiny.',
                   [Q(G, 'Nor does the Constitution countenance the unprecedented deference the Court gives to the Law School, '
                         'an approach inconsistent with the very concept of “strict scrutiny.”', 'part:Thomas')],
                   answers=['defer']),
                 A('elite', 'consequences', 'The real interest is keeping an elite school while marginally improving its classes.',
                   [Q(G, 'Instead the Court upholds the use of racial discrimination as a tool to advance the Law School’s '
                         'interest in offering a marginally superior education while maintaining an elite institution.',
                      'part:Thomas')],
                   answers=['leaders']),
                 A('stigma', 'consequences', 'Preferences stigmatize every member of the group, whether or not they benefited.',
                   [Q(G, 'This problem of stigma does not depend on determinacy as to whether those stigmatized are actually '
                         'the “beneficiaries” of racial discrimination.', 'part:Thomas')]),
             ]),
    ],
    later=('sffa', 'Students for Fair Admissions (2023) held race-conscious admissions at Harvard and North Carolina '
                   'unconstitutional, adopting much of the dissents\' reasoning without formally overruling Grutter.'),
)]
