"""Doctrine taxonomy for the doctrine landing pages (#/doctrines). Read by build_doctrines.py.

Each doctrine says where its material already lives on the site:
  guide   Beginner's Guide topic ids (docs/data/guide.js)
  adv     Advanced doctrine sections as "part/section" (docs/data/advanced.js)
  corner  Originalist's Corner topic ids (docs/data/corner.js)
  tags    case topic tags from the local-model tagging job (docs/data/case-tags.js)
  scdb    Supreme Court Database issue codes (docs/data/issues.js)
  tag_scdb_in / tag_scdb_out   keep tagged cases only if their SCDB issue is (or is not) in the list; splits the
          one 'commerce clause' tag into Congress's power and the dormant Commerce Clause (state laws)
  re      regex (case-insensitive) that an article's title must match, or its abstract when the article
          also carries one of the topics in atp (site-data/articles/articles.js topic ids)
  camps   the positions people take on the doctrine. Descriptions are written by Claude (labelled AI on
          the site); "ops" are leading opinions by U.S. Reports citation, with the opinion meant; "who"
          names scholars or judges publicly associated with the position.
Camp descriptions are editorial summaries, not holdings. Keep them short and neutral.
"""

GROUPS = [
    ('foundations', 'Foundations'),
    ('judicial', 'Judicial power'),
    ('federalism', 'Congress & federalism'),
    ('executive', 'Executive & separation of powers'),
    ('liberty', 'Liberty & equality'),
    ('expression', 'Speech & religion'),
    ('criminal', 'Criminal procedure'),
    ('democracy', 'Democracy'),
]

D = []
def doc(id, name, group, blurb, **kw):
    D.append(dict(id=id, name=name, group=group, blurb=blurb, **kw))

# ---------------------------------------------------------------- Foundations
doc('judicial-review', 'Judicial review & supremacy', 'foundations',
    "The courts' power to set aside laws that conflict with the Constitution, and who has the last word on its meaning.",
    guide=['judicial-review'], adv=['foundations/supremacy-review', 'judicial/review-of-states'], corner=['judicial-review', 'supremacy'],
    tags=['judicial review'], scdb=[],
    re=r'judicial (review(?! of (administrative|agency|agencies|the administrative))|supremacy)|countermajoritarian|departmentalism|marbury', atp=['court', 'article3'],
    camps=[
        dict(id='supremacy', name='Judicial supremacy', desc="The Court's reading of the Constitution binds the other branches and the states, not just the parties.",
             ops=['358 U.S. 1', '521 U.S. 507'], who=['Larry Alexander', 'Frederick Schauer']),
        dict(id='departmentalism', name='Departmentalism', desc='Each branch interprets the Constitution for itself; a judgment binds the parties but the reasoning does not bind Congress or the President.',
             ops=[], who=['Michael Stokes Paulsen', 'Keith Whittington']),
        dict(id='popular', name='Popular constitutionalism', desc='The people, through politics, should have the final say; courts deserve less deference on contested questions.',
             ops=[], who=['Larry Kramer', 'Mark Tushnet']),
    ])
doc('interpretation', 'Constitutional interpretation', 'foundations',
    'How judges and scholars read the Constitution: text, original meaning, precedent, structure and evolving values.',
    guide=['interpretation'], adv=['foundations/interpretation', 'foundations/functions'], corner=['common-law', 'natural-rights'],
    tags=[], scdb=[],
    re=r'originalis|living constitution|textualis|constitutional interpretation|original (meaning|understanding|intent|public meaning)|stare decisis|common.good constitutionalism', atp=['originalism', 'living', 'method'],
    camps=[
        dict(id='originalism', name='Originalism & textualism', desc='The Constitution means what its words meant to the public when adopted, and that meaning binds until amended.',
             ops=['554 U.S. 570', '142 S. Ct. 2111'], who=['Antonin Scalia', 'Randy Barnett', 'Lawrence Solum']),
        dict(id='living', name='Living constitutionalism', desc="The Constitution's broad principles are applied to new circumstances in light of evolving values and precedent.",
             ops=['347 U.S. 483', '576 U.S. 644'], who=['David Strauss', 'Jack Balkin', 'Ronald Dworkin']),
        dict(id='pragmatism', name='Pragmatism & common good', desc='Interpretation should weigh consequences or the common good, not only text and history.',
             ops=[], who=['Richard Posner', 'Stephen Breyer', 'Adrian Vermeule']),
    ])
doc('incorporation', 'Incorporation of the Bill of Rights', 'foundations',
    'How the Fourteenth Amendment made most of the Bill of Rights binding on the states.',
    guide=['incorporation'], adv=['gateway/incorporation', 'economic/p-or-i'], corner=['due-process', 'privileges'],
    tags=['incorporation of the bill of rights'], scdb=[],
    re=r'incorporat(ion|ed) .{0,30}(bill of rights|amendment)|privileges or immunities|slaughter.?house', atp=['dueprocess', 'history', 'citizenship'],
    camps=[
        dict(id='selective', name='Selective incorporation (due process)', desc='Rights "fundamental to our scheme of ordered liberty" apply to the states through the Due Process Clause, one by one.',
             ops=['391 U.S. 145', '561 U.S. 742'], who=['William Brennan']),
        dict(id='total', name='Total incorporation', desc='The Fourteenth Amendment applies the whole Bill of Rights to the states, no more and no less.',
             ops=['332 U.S. 46|Black, J., dissenting'], who=['Hugo Black']),
        dict(id='poi', name='Privileges or Immunities', desc='The textual home for incorporation is the Privileges or Immunities Clause, which Slaughter-House wrongly gutted.',
             ops=['561 U.S. 742|Thomas, J., concurring'], who=['Clarence Thomas', 'Akhil Reed Amar', 'Kurt Lash']),
    ])
doc('state-action', 'State action', 'foundations',
    'Constitutional rights limit the government, not private parties. When does private conduct count as the state?',
    guide=[], adv=['gateway/state-action'], corner=['due-process'],
    tags=['civil rights statutes'], scdb=['20080'],
    re=r'state action', atp=['remedies', 'equality'],
    camps=[
        dict(id='narrow', name='Narrow state action', desc='Only the government or entities performing traditionally exclusive public functions are bound.',
             ops=['419 U.S. 345', '139 S. Ct. 1921'], who=[]),
        dict(id='broad', name='Broad state action', desc='Courts enforcing private agreements or government entanglement with private actors can make private conduct state action.',
             ops=['334 U.S. 1', '365 U.S. 715'], who=['Charles Black']),
    ])

# ---------------------------------------------------------------- Judicial power
doc('standing', 'Standing & justiciability', 'judicial',
    'Who may sue in federal court and when: standing, ripeness, mootness and the political question doctrine.',
    guide=['standing'], adv=['judicial/standing', 'judicial/ripeness', 'judicial/mootness', 'judicial/advisory', 'judicial/political-question'], corner=['judicial-review'],
    tags=['standing', 'justiciability and political questions'], scdb=['90130', '90210', '90220', '90230', '90240', '90250', '90260', '90270', '90300', '90310'],
    re=r'\bstanding\b|justiciab|political question|mootness|\bripeness|case or controversy|cases and controversies', atp=['article3'],
    camps=[
        dict(id='strict', name='Strict standing', desc='Article III requires a concrete, particularized injury; courts should not police the government at large.',
             ops=['504 U.S. 555', '141 S. Ct. 2190'], who=['Antonin Scalia', 'John Roberts']),
        dict(id='open', name='Open courthouse', desc='Standing rules are a judicial invention that should not block suits Congress authorizes or that vindicate the rule of law.',
             ops=['549 U.S. 497', '392 U.S. 83'], who=['Cass Sunstein', 'William Fletcher']),
    ])
doc('sovereign-immunity', 'State sovereign immunity', 'judicial',
    'The Eleventh Amendment and the broader principle that states cannot be sued without their consent.',
    guide=[], adv=['judicial/sovereign-immunity'], corner=['federalism'],
    tags=['eleventh amendment and sovereign immunity'], scdb=[],
    re=r'sovereign immunity|eleventh amendment', atp=['federalism', 'article3', 'remedies'],
    camps=[
        dict(id='broad', name='Broad structural immunity', desc='Immunity is a background principle of sovereignty that the Eleventh Amendment confirms, not the full measure of.',
             ops=['134 U.S. 1', '517 U.S. 44', '527 U.S. 706'], who=['Caleb Nelson']),
        dict(id='textual', name='Textual or diversity reading', desc="The Amendment only bars suits by out-of-state citizens in diversity; it should not shield states from federal-law claims.",
             ops=['491 U.S. 1|Brennan, J., plurality', '517 U.S. 44|Souter, J., dissenting'], who=['William Fletcher', 'John Gibbons']),
    ])
doc('federal-jurisdiction', 'Federal jurisdiction & habeas corpus', 'judicial',
    "Congress's control over the federal courts' jurisdiction, and the writ of habeas corpus.",
    guide=[], adv=['judicial/jurisdiction-control'], corner=['habeas', 'judicial-review'],
    tags=['habeas corpus', 'jurisdiction and federal courts'], scdb=['10020'],
    re=r'habeas|jurisdiction.strip|jurisdiction stripping|exceptions clause|suspension clause', atp=['article3', 'court', 'crimpro'],
    camps=[
        dict(id='plenary', name='Plenary congressional control', desc='Congress may make "exceptions" to appellate jurisdiction and need not create lower courts at all.',
             ops=['74 U.S. 506'], who=['Herbert Wechsler']),
        dict(id='limits', name='Internal limits', desc='Congress cannot use jurisdiction to destroy the essential role of the Supreme Court or to deny any forum for constitutional claims.',
             ops=['553 U.S. 723', '80 U.S. 128'], who=['Henry Hart', 'Akhil Reed Amar']),
    ])

# ---------------------------------------------------------------- Congress & federalism
doc('commerce-clause', 'Commerce Clause', 'federalism',
    "Congress's power to regulate commerce among the states, the main source of modern federal law.",
    guide=['commerce-clause'], adv=['legislative/commerce', 'legislative/enumerated'], corner=['commerce', 'necessary-proper'],
    tags=['commerce clause', 'necessary and proper clause'], scdb=[],
    tag_scdb_out=['80100', '80110', '80220', '80230', '80240', '80250', '80260', '80270', '80300', '80310', '80340', '100110'],
    re=r'commerce clause|commerce power|interstate commerce|necessary and proper', atp=['congress', 'federalism', 'econreg'],
    camps=[
        dict(id='broad', name='Broad commerce power', desc='Congress may regulate any activity that, in the aggregate, substantially affects interstate commerce.',
             ops=['317 U.S. 111', '545 U.S. 1'], who=['Jack Balkin', 'Andrew Koppelman']),
        dict(id='limited', name='Limited, enumerated power', desc='The power must have judicially enforceable limits, or the enumeration of powers means nothing.',
             ops=['514 U.S. 549', '529 U.S. 598', '567 U.S. 519'], who=['Randy Barnett', 'Richard Epstein']),
    ])
doc('dormant-commerce', 'Dormant Commerce Clause', 'federalism',
    'Limits the Commerce Clause implies on state laws that discriminate against or burden interstate commerce.',
    guide=[], adv=['state-limits/dormant-commerce', 'state-limits/state-tax'], corner=['commerce'],
    tags=['commerce clause'], scdb=[],
    tag_scdb_in=['80100', '80110', '80220', '80230', '80240', '80250', '80260', '80270', '80300', '80310', '80340', '100110'],
    re=r'dormant commerce|negative commerce|commerce clause.{0,40}state (tax|regulation)', atp=['econreg', 'federalism'],
    camps=[
        dict(id='balancing', name='Antidiscrimination plus balancing', desc='Courts strike down discriminatory state laws and weigh burdens on commerce against local benefits.',
             ops=['397 U.S. 137', '437 U.S. 617'], who=[]),
        dict(id='skeptic', name='Skeptics', desc='The doctrine has no basis in the text; regulating commerce is for Congress, not judges balancing state laws.',
             ops=['520 U.S. 564|Thomas, J., dissenting', '598 U.S. 356'], who=['Clarence Thomas', 'Antonin Scalia']),
    ])
doc('spending-taxing', 'Taxing & spending powers', 'federalism',
    "Congress's power to tax and to spend for the general welfare, and the conditions it attaches to federal money.",
    guide=[], adv=['legislative/tax-spend'], corner=['taxing'],
    tags=['taxing and spending'], scdb=[],
    re=r'spending (clause|power)|taxing (clause|power)|general welfare|conditional (federal )?(spending|grants)', atp=['congress', 'econreg', 'federalism'],
    camps=[
        dict(id='broad', name='Hamiltonian (broad)', desc='Congress may tax and spend for any purpose that serves the general welfare, with conditions on grants.',
             ops=['297 U.S. 1', '483 U.S. 203'], who=['Alexander Hamilton']),
        dict(id='limited', name='Madisonian or coercion limits', desc='Spending is tied to the enumerated powers, or at least cannot coerce states into federal programs.',
             ops=['567 U.S. 519'], who=['James Madison', 'Lynn Baker']),
    ])
doc('anticommandeering', 'Tenth Amendment & anticommandeering', 'federalism',
    'The federal government may not commandeer state legislatures or officers to carry out federal programs.',
    guide=['federalism'], adv=['legislative/enumerated'], corner=['federalism'],
    tags=['tenth amendment and anticommandeering', 'federalism and state sovereignty'], scdb=[],
    re=r'tenth amendment|commandeer|dual sovereignty|state sovereignty|cooperative federalism', atp=['federalism'],
    camps=[
        dict(id='dual', name='Dual sovereignty', desc='States are separate sovereigns whose governments the national government may not direct.',
             ops=['505 U.S. 144', '521 U.S. 898', '138 S. Ct. 1461'], who=['Sandra Day O\'Connor']),
        dict(id='process', name='Political-process federalism', desc="States are protected by their role in national politics, not by judicially enforced limits.",
             ops=['469 U.S. 528'], who=['Herbert Wechsler', 'Larry Kramer']),
    ])
doc('preemption', 'Preemption & the Supremacy Clause', 'federalism',
    'When federal law displaces state law: express, field and conflict preemption.',
    guide=[], adv=['state-limits/preemption'], corner=['supremacy'],
    tags=['preemption and supremacy clause'], scdb=['100030'],
    re=r'preempt|pre-empt|supremacy clause', atp=['federalism', 'congress', 'econreg'],
    camps=[
        dict(id='presumption', name='Presumption against preemption', desc='Courts assume Congress does not displace state police powers unless it says so clearly.',
             ops=['331 U.S. 218', '555 U.S. 555'], who=[]),
        dict(id='textual', name='Text-only preemption', desc='Only conflicts with the enacted text preempt; "purposes and objectives" preemption should go.',
             ops=['555 U.S. 555|Thomas, J., concurring in the judgment'], who=['Clarence Thomas', 'Caleb Nelson']),
    ])
doc('section-five', 'Reconstruction enforcement power', 'federalism',
    "Congress's power to enforce the Thirteenth, Fourteenth and Fifteenth Amendments by appropriate legislation.",
    guide=[], adv=['legislative/section-five'], corner=['slavery', 'elections'],
    tags=['civil rights statutes'], scdb=[],
    re=r'section (5|five)|enforcement (clause|power)|congruence and proportionality', atp=['congress', 'equality', 'remedies'],
    camps=[
        dict(id='congruence', name='Congruence and proportionality', desc='Congress may remedy violations the Court recognizes, with remedies proportional to the wrong.',
             ops=['521 U.S. 507', '570 U.S. 529'], who=[]),
        dict(id='deference', name='Deference to Congress', desc="Congress has its own role in defining and enforcing equal citizenship; courts should defer as in McCulloch.",
             ops=['384 U.S. 641', '383 U.S. 301'], who=['Robert Post', 'Reva Siegel']),
    ])

# ---------------------------------------------------------------- Executive & separation of powers
doc('separation-of-powers', 'Separation of powers', 'executive',
    'How the Constitution divides power among Congress, the President and the courts, and how each checks the others.',
    guide=['separation-of-powers'], adv=['executive/separation-of-powers', 'executive/youngstown'], corner=['separation'],
    tags=['separation of powers'], scdb=['130010', '130015'],
    re=r'separation of powers|checks and balances|formalis|functionalis|legislative veto|bicameralism', atp=['seppowers'],
    camps=[
        dict(id='formalism', name='Formalism', desc='Each branch exercises only its own kind of power, in the manner the text prescribes.',
             ops=['462 U.S. 919', '478 U.S. 714', '487 U.S. 654|Scalia, J., dissenting'], who=['Antonin Scalia', 'Martin Redish']),
        dict(id='functionalism', name='Functionalism', desc='Arrangements are valid unless they undermine a core function of a branch or upset the balance of power.',
             ops=['487 U.S. 654', '478 U.S. 833'], who=['Peter Strauss', 'Stephen Breyer']),
    ])
doc('appointments-removal', 'Appointments & removal', 'executive',
    'Who appoints federal officers, and whether the President may fire them at will.',
    guide=['executive-power'], adv=['executive/article-two'], corner=['removal-appointments', 'executive'],
    tags=['appointments and removal power', 'executive power'], scdb=[],
    re=r'removal power|appointments clause|unitary executive|independent agenc|for.cause removal|humphrey', atp=['executive', 'admin', 'seppowers'],
    camps=[
        dict(id='unitary', name='Unitary executive', desc='All executive power is vested in the President, who must be able to remove those who exercise it.',
             ops=['272 U.S. 52', '140 S. Ct. 2183'], who=['Steven Calabresi', 'Saikrishna Prakash']),
        dict(id='independent', name='Independent agencies', desc='Congress may insulate some officers, especially multi-member expert bodies, from at-will removal.',
             ops=['295 U.S. 602', '487 U.S. 654'], who=['Lawrence Lessig', 'Cass Sunstein', 'Peter Shane']),
    ])
doc('administrative-state', 'Nondelegation & the administrative state', 'executive',
    'How much lawmaking Congress may hand to agencies, and how much courts defer to agency interpretations.',
    guide=['administrative-state'], adv=['executive/separation-of-powers'], corner=['separation'],
    tags=['nondelegation', 'administrative law'], scdb=[],
    re=r'nondelegation|non-delegation|chevron|major questions|administrative state|agency deference|intelligible principle', atp=['admin'],
    camps=[
        dict(id='skeptic', name='Administrative skeptics', desc='Broad delegations and judicial deference let unelected agencies make law; Congress must decide major questions.',
             ops=['144 S. Ct. 2244', '142 S. Ct. 2587', '139 S. Ct. 2116|Gorsuch, J., dissenting'], who=['Philip Hamburger', 'Gary Lawson', 'Neil Gorsuch']),
        dict(id='defender', name='Defenders of the administrative state', desc='Delegation is historically grounded and necessary for modern governance; expert agencies merit deference.',
             ops=['467 U.S. 837', '531 U.S. 457'], who=['Adrian Vermeule', 'Cass Sunstein', 'Nicholas Parrillo']),
    ])
doc('war-foreign-affairs', 'War powers & foreign affairs', 'executive',
    'The division of war and foreign-affairs power between Congress and the President, and treaties.',
    guide=['war-powers'], adv=['executive/youngstown', 'legislative/other-powers'], corner=['war', 'treaties'],
    tags=['war powers', 'treaties and foreign affairs', 'military and national security'], scdb=[],
    re=r'war power|foreign affairs|national security|treaty power|commander in chief|authorization for use of military force', atp=['security', 'executive'],
    camps=[
        dict(id='executive', name='Presidential primacy', desc='The President, as Commander in Chief and sole organ in foreign affairs, holds broad independent power.',
             ops=['299 U.S. 304', '576 U.S. 1'], who=['John Yoo', 'Saikrishna Prakash']),
        dict(id='congressional', name='Congressional primacy', desc='Congress decides on war and sets foreign-affairs policy by law; the President executes it.',
             ops=['343 U.S. 579', '548 U.S. 557'], who=['John Hart Ely', 'Louis Fisher', 'Harold Koh']),
    ])
doc('presidential-immunity', 'Presidential immunity & privilege', 'executive',
    "Executive privilege and the President's immunity from suit and prosecution.",
    guide=[], adv=['executive/immunity-privilege'], corner=['executive', 'impeachment'],
    tags=['presidential immunity and privilege'], scdb=[],
    re=r'executive privilege|presidential immunity|impeachment|indict(ing|ment of) (a|the) (sitting )?president', atp=['executive', 'seppowers'],
    camps=[
        dict(id='protective', name='Protective of the office', desc='The presidency needs immunity and confidentiality to function; accountability runs through impeachment and elections.',
             ops=['457 U.S. 731', '144 S. Ct. 2312'], who=[]),
        dict(id='accountable', name='No one above the law', desc='The President answers to ordinary legal process, with only narrow, case-by-case protections.',
             ops=['418 U.S. 683', '520 U.S. 681', '140 S. Ct. 2412'], who=[]),
    ])

# ---------------------------------------------------------------- Liberty & equality
doc('equal-protection', 'Equal protection', 'liberty',
    'The guarantee of equal protection of the laws and the tiers of scrutiny for classifications.',
    guide=['equal-protection'], adv=['equal-protection/ep-framework', 'equal-protection/strict', 'equal-protection/intermediate', 'equal-protection/rational'], corner=['slavery', 'citizenship'],
    tags=['equal protection', 'race discrimination', 'sex discrimination', 'school desegregation'], scdb=['20040', '20050', '20130'],
    re=r'equal protection|strict scrutiny|intermediate scrutiny|rational basis|suspect class|race discrimination|sex discrimination|segregation', atp=['equality'],
    camps=[
        dict(id='anticlassification', name='Anticlassification (colorblindness)', desc='The government may not sort people by race or sex at all, whatever its motive.',
             ops=['163 U.S. 537|Harlan, J., dissenting', '551 U.S. 701', '600 U.S. 181'], who=['John Marshall Harlan', 'Clarence Thomas']),
        dict(id='antisubordination', name='Antisubordination', desc='Equal protection forbids laws that keep groups in a subordinate status, and permits measures that undo it.',
             ops=['347 U.S. 483', '438 U.S. 265'], who=['Owen Fiss', 'Reva Siegel', 'Ruth Bader Ginsburg']),
    ])
doc('affirmative-action', 'Affirmative action', 'liberty',
    'Race-conscious admissions and government programs, from Bakke to SFFA v. Harvard.',
    guide=[], adv=['equal-protection/race-remedies'], corner=['slavery'],
    tags=['affirmative action'], scdb=['20070'],
    re=r'affirmative action|race.conscious|racial preference|diversity in (higher )?education', atp=['equality'],
    camps=[
        dict(id='against', name='Colorblind', desc='Racial preferences are discrimination, whatever their aim, and survive only as narrow remedies for specific wrongs.',
             ops=['488 U.S. 469', '600 U.S. 181'], who=['Antonin Scalia', 'Clarence Thomas']),
        dict(id='for', name='Race-conscious remedies', desc='Taking race into account can serve compelling goals such as diversity or remedying societal discrimination.',
             ops=['438 U.S. 265', '539 U.S. 306'], who=['Thurgood Marshall', 'Sonia Sotomayor']),
    ])
doc('substantive-due-process', 'Substantive due process & privacy', 'liberty',
    'Unenumerated rights the Court has protected under the Due Process Clause: privacy, family, marriage and abortion.',
    guide=['due-process'], adv=['fundamental-rights/identifying', 'fundamental-rights/privacy-family', 'fundamental-rights/other-fundamental'], corner=['due-process', 'marriage-family', 'life-unborn'],
    tags=['substantive due process', 'privacy and reproductive rights', 'marriage and family'], scdb=['50010', '50020', '50030'],
    re=r'substantive due process|unenumerated|right (to|of) privacy|abortion|roe v\.? wade|dobbs|same.sex marriage|fundamental rights?', atp=['dueprocess'],
    camps=[
        dict(id='history', name='History and tradition', desc='Only rights "deeply rooted in this Nation\'s history and tradition" are protected, carefully described.',
             ops=['521 U.S. 702', '142 S. Ct. 2228'], who=['Antonin Scalia', 'Samuel Alito']),
        dict(id='reasoned', name='Reasoned judgment', desc='Liberty is a rational continuum; courts identify fundamental rights through precedent and evolving understanding.',
             ops=['381 U.S. 479', '505 U.S. 833', '576 U.S. 644'], who=['John Marshall Harlan II', 'Anthony Kennedy', 'Laurence Tribe']),
        dict(id='skeptic', name='Rejection of the doctrine', desc='"Substantive due process" is an oxymoron; any such rights belong elsewhere in the text or to the political process.',
             ops=['142 S. Ct. 2228|Thomas, J., concurring'], who=['Clarence Thomas', 'John Hart Ely']),
    ])
doc('procedural-due-process', 'Procedural due process', 'liberty',
    'What notice and hearing the government must give before taking life, liberty or property.',
    guide=[], adv=['procedural-dp/pdp-interests', 'procedural-dp/mathews', 'procedural-dp/pdp-timing'], corner=['due-process'],
    tags=['procedural due process'], scdb=['40020', '40030', '40040', '40050'],
    re=r'procedural due process|mathews v\.? eldridge|notice and (a )?hearing|right to a hearing', atp=['dueprocess'],
    camps=[
        dict(id='balancing', name='Mathews balancing', desc="Process is weighed case by case: the private interest, the risk of error and the government's burden.",
             ops=['424 U.S. 319', '397 U.S. 254'], who=[]),
        dict(id='historical', name='Historical "law of the land"', desc='Due process means the traditional procedures of the common law, not open-ended balancing.',
             ops=['59 U.S. 272'], who=['Nathan Chapman', 'Michael McConnell']),
    ])
doc('economic-liberty', 'Economic liberty & the Contracts Clause', 'liberty',
    'Liberty of contract, Lochner and its fall, and the ban on state laws impairing contracts.',
    guide=[], adv=['economic/economic-sdp', 'economic/contracts-clause'], corner=['contracts', 'property'],
    tags=['contract clause', 'economic regulation'], scdb=[],
    re=r'contract(s)? clause|lochner|liberty of contract|economic (liberty|due process|substantive due process)|impair(ing|ment of) (the obligation of )?contracts', atp=['econreg', 'takings', 'dueprocess'],
    camps=[
        dict(id='deference', name='Rational-basis deference', desc='Economic regulation is for legislatures; courts uphold it if any rational basis is conceivable.',
             ops=['300 U.S. 379', '348 U.S. 483', '290 U.S. 398'], who=['Oliver Wendell Holmes']),
        dict(id='engagement', name='Judicial engagement', desc='Economic liberty deserves real protection; Lochner was closer to right than its reputation.',
             ops=['198 U.S. 45'], who=['Randy Barnett', 'Richard Epstein', 'David Bernstein']),
    ])
doc('takings', 'Takings', 'liberty',
    'The Fifth Amendment rule that private property may be taken only for public use with just compensation.',
    guide=['takings'], adv=['economic/takings'], corner=['property'],
    tags=['takings clause', 'property rights'], scdb=['40070', '80150'],
    re=r'taking(s)? clause|just compensation|eminent domain|regulatory taking|public use', atp=['takings'],
    camps=[
        dict(id='broad', name='Robust property protection', desc='"Public use" means actual public use, and regulations that gut property value are takings.',
             ops=['505 U.S. 1003', '141 S. Ct. 2063'], who=['Richard Epstein', 'Ilya Somin']),
        dict(id='deferential', name='Deference to public purpose', desc='"Public use" means public purpose; most regulation adjusts benefits and burdens without compensation.',
             ops=['545 U.S. 469', '438 U.S. 104'], who=['Frank Michelman', 'Joseph Sax']),
    ])
doc('second-amendment', 'Second Amendment', 'liberty',
    'The right to keep and bear arms, and the history-and-tradition test for gun laws.',
    guide=['second-amendment'], adv=['fundamental-rights/other-fundamental'], corner=['arms'],
    tags=['second amendment'], scdb=[],
    re=r'second amendment|right to (keep and )?bear arms|gun (control|rights)|firearm', atp=['guns'],
    camps=[
        dict(id='individual', name='Individual right', desc='The Amendment protects an individual right to arms for self-defense, measured by text, history and tradition.',
             ops=['554 U.S. 570', '142 S. Ct. 2111'], who=['Antonin Scalia', 'Eugene Volokh', 'Sanford Levinson']),
        dict(id='militia', name='Militia-centred or regulatory', desc='The right is tied to militia service, or gun laws should be judged by balancing their public-safety benefits.',
             ops=['307 U.S. 174'], who=['John Paul Stevens', 'Stephen Breyer', 'Saul Cornell']),
    ])
doc('voting', 'Voting rights & redistricting', 'democracy',
    'The right to vote, one person one vote, the Voting Rights Act, racial and partisan gerrymandering.',
    guide=['voting'], adv=['fundamental-rights/other-fundamental', 'judicial/political-question'], corner=['elections', 'guarantee'],
    tags=['elections and voting', 'apportionment and redistricting'], scdb=['20010', '20020', '20030', '20090'],
    re=r'voting rights|gerrymander|redistricting|apportionment|one person,? one vote|right to vote|election law', atp=['voting', 'districting'],
    camps=[
        dict(id='restraint', name='Judicial restraint', desc='Districting and election rules are political questions for legislatures; courts should intervene rarely.',
             ops=['139 S. Ct. 2484', '570 U.S. 529'], who=['Felix Frankfurter']),
        dict(id='protection', name='Representation-reinforcement', desc='Courts must police the political process itself, since those in power will entrench themselves.',
             ops=['369 U.S. 186', '377 U.S. 533'], who=['John Hart Ely', 'Richard Pildes', 'Pamela Karlan']),
    ])
doc('campaign-finance', 'Campaign finance', 'democracy',
    'Limits on contributions and spending in elections, and how the First Amendment treats political money.',
    guide=[], adv=['speech/special-contexts'], corner=['speech-press', 'elections'],
    tags=['campaign finance'], scdb=['30140'],
    re=r'campaign financ|citizens united|campaign contribution|political (spending|money)|super pac|buckley v\.? valeo', atp=['campaign'],
    camps=[
        dict(id='speech', name='Money as speech', desc='Spending on political speech is speech; limits are valid only to prevent quid-pro-quo corruption.',
             ops=['424 U.S. 1', '558 U.S. 310'], who=['Floyd Abrams', 'Bradley Smith']),
        dict(id='equality', name='Political equality', desc='Government may limit money in politics to protect equal voice and the integrity of elections.',
             ops=['540 U.S. 93', '494 U.S. 652'], who=['Richard Hasen', 'Lawrence Lessig', 'Zephyr Teachout']),
    ])

# ---------------------------------------------------------------- Speech & religion
doc('free-speech', 'Freedom of speech', 'expression',
    'Content-based and content-neutral regulation, unprotected categories, public forums and prior restraints.',
    guide=['free-speech'], adv=['speech/speech-coverage', 'speech/content', 'speech/forums', 'speech/prior-restraints', 'speech/categories', 'speech/special-contexts'], corner=['speech-press'],
    tags=['free speech', 'free press', 'obscenity', 'freedom of assembly and association'], scdb=['30010', '30020', '30030', '30150', '30190', '30200'],
    re=r'free(dom of)? speech|first amendment|freedom of the press|prior restraint|public forum|content.(based|neutral)|hate speech|defamation|obscenity|commercial speech', atp=['speech'],
    camps=[
        dict(id='categorical', name='Categorical / near-absolutist', desc='Speech is protected unless it falls in a narrow, historically recognised unprotected category.',
             ops=['395 U.S. 444', '559 U.S. 460', '376 U.S. 254'], who=['Hugo Black', 'Alexander Meiklejohn', 'Floyd Abrams']),
        dict(id='balancing', name='Balancing', desc="Courts weigh the speech interest against the government's interest, with more room to regulate harmful speech.",
             ops=['341 U.S. 494|Frankfurter, J., concurring', '391 U.S. 367'], who=['Felix Frankfurter', 'Catharine MacKinnon']),
    ])
doc('free-exercise', 'Free exercise of religion', 'expression',
    'Religious liberty claims against laws that burden religious practice, from Sherbert and Smith to Fulton.',
    guide=['religion'], adv=['religion/free-exercise', 'religion/religion-interaction'], corner=['religion'],
    tags=['free exercise of religion'], scdb=['30160'],
    re=r'free exercise|religious (liberty|freedom|exemption)|employment division v\.? smith|rfra|religious freedom restoration', atp=['religion'],
    camps=[
        dict(id='smith', name='Neutral laws of general applicability', desc='Neutral, generally applicable laws apply to everyone; exemptions are for legislatures to grant.',
             ops=['494 U.S. 872'], who=['Antonin Scalia', 'William Marshall']),
        dict(id='exemptions', name='Religious exemptions', desc='Laws that substantially burden religion must satisfy strict scrutiny, as before Smith.',
             ops=['374 U.S. 398', '406 U.S. 205', '141 S. Ct. 1868'], who=['Michael McConnell', 'Douglas Laycock', 'Samuel Alito']),
    ])
doc('establishment', 'Establishment Clause', 'expression',
    'The ban on an established church: school prayer, religious displays and aid to religious schools.',
    guide=['religion'], adv=['religion/establishment', 'religion/religion-interaction'], corner=['religion'],
    tags=['establishment clause'], scdb=['30170', '30180'],
    re=r'establishment clause|separation of church and state|church and state|school prayer|lemon v\.? kurtzman|parochial', atp=['religion'],
    camps=[
        dict(id='separationist', name='Separationist', desc='A "wall of separation" bars government from endorsing or funding religion.',
             ops=['330 U.S. 1', '370 U.S. 421', '403 U.S. 602'], who=['Hugo Black', 'Leo Pfeffer']),
        dict(id='accommodationist', name='Accommodationist / historical', desc='Government may acknowledge and even aid religion on equal terms, judged by historical practice.',
             ops=['142 S. Ct. 2407', '536 U.S. 639', '463 U.S. 783'], who=['William Rehnquist', 'Michael McConnell', 'Neil Gorsuch']),
    ])

# ---------------------------------------------------------------- Criminal procedure
doc('fourth-amendment', 'Search & seizure', 'criminal',
    'The Fourth Amendment: warrants, probable cause, reasonable expectations of privacy and the exclusionary rule.',
    guide=['fourth-amendment'], adv=[], corner=['search'],
    tags=['fourth amendment search and seizure', 'exclusionary rule'], scdb=['10050', '10060', '10070'],
    re=r'fourth amendment|search and seizure|exclusionary rule|probable cause|warrant(less)?|expectation of privacy|third.party doctrine', atp=['crimpro', 'tech'],
    camps=[
        dict(id='property', name='Property and originalist', desc="The Amendment protects persons, houses, papers and effects as the founders understood them; trespass is the baseline.",
             ops=['565 U.S. 400', '569 U.S. 1'], who=['Antonin Scalia', 'Orin Kerr']),
        dict(id='privacy', name='Privacy-based', desc='The Amendment protects reasonable expectations of privacy, which must adapt to new technology.',
             ops=['389 U.S. 347', '138 S. Ct. 2206', '573 U.S. 373'], who=['John Marshall Harlan II', 'Anthony Amsterdam']),
        dict(id='remedy', name='Remedy skeptics', desc='The exclusionary rule is a costly, judge-made remedy that should apply only when it deters misconduct.',
             ops=['468 U.S. 897', '555 U.S. 135'], who=['Akhil Reed Amar']),
    ])
doc('self-incrimination', 'Self-incrimination & Miranda', 'criminal',
    'The privilege against compelled self-incrimination, confessions and Miranda warnings.',
    guide=['trial-rights'], adv=[], corner=['criminal-process'],
    tags=['self-incrimination and miranda'], scdb=['10010', '10090', '10100', '10110'],
    re=r'self.incrimination|miranda|confession|fifth amendment privilege|right to remain silent', atp=['crimpro'],
    camps=[
        dict(id='prophylactic', name='Strong prophylactic rules', desc='Custodial interrogation is inherently coercive; bright-line warnings are needed to protect the privilege.',
             ops=['384 U.S. 436', '530 U.S. 428'], who=['Yale Kamisar']),
        dict(id='voluntariness', name='Voluntariness', desc='The Constitution forbids only compelled statements; Miranda is an over-broad, judge-made rule.',
             ops=['142 S. Ct. 2095'], who=['Paul Cassell', 'Joseph Grano']),
    ])
doc('trial-rights', 'Counsel, jury & confrontation', 'criminal',
    'The Sixth Amendment rights of the accused: counsel, jury trial, confrontation and speedy trial.',
    guide=['trial-rights'], adv=[], corner=['jury', 'criminal-process'],
    tags=['right to counsel', 'jury trial', 'confrontation clause', 'plea bargaining and sentencing'], scdb=['10120', '10270', '10580', '10590', '20320', '20330'],
    re=r'right to counsel|sixth amendment|jury trial|confrontation clause|ineffective assistance|speedy trial|plea bargain', atp=['crimpro'],
    camps=[
        dict(id='formalist', name='Historical / formalist', desc='The rights mean what they meant in 1791: juries find every fact that raises punishment; testimony must be confronted.',
             ops=['530 U.S. 466', '541 U.S. 36', '140 S. Ct. 1390'], who=['Antonin Scalia', 'Neil Gorsuch']),
        dict(id='pragmatic', name='Reliability and fairness', desc='The rights aim at accurate, fair outcomes, applied with attention to practical effects.',
             ops=['372 U.S. 335', '466 U.S. 668'], who=['William Brennan', 'Stephen Breyer']),
    ])
doc('punishment', 'Cruel & unusual punishment', 'criminal',
    'The Eighth Amendment: the death penalty, proportionality, juvenile sentences and prison conditions.',
    guide=['punishment'], adv=[], corner=['punishment'],
    tags=['cruel and unusual punishment', 'death penalty'], scdb=['10130', '10140'],
    re=r'eighth amendment|cruel and unusual|death penalty|capital punishment|excessive (fines|bail)|proportionality', atp=['crimpro'],
    camps=[
        dict(id='evolving', name='Evolving standards of decency', desc='The Amendment draws meaning from the evolving standards that mark the progress of a maturing society.',
             ops=['356 U.S. 86', '543 U.S. 551', '560 U.S. 48'], who=['William Brennan', 'Anthony Kennedy']),
        dict(id='original', name='Original meaning', desc='The clause forbids only punishments that are cruel and unusual by long usage, not ones judges think excessive.',
             ops=['501 U.S. 957|Scalia, J.', '139 S. Ct. 1112'], who=['Antonin Scalia', 'John Stinneford']),
    ])
