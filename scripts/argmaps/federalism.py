"""Argument maps: the States and federal power. See scripts/argument_maps.py for the format. (The commerce power is there.)"""
from argmaps.parts import Q, A, SIDE, MAP

M = {}

# ---------------------------------------------------------------------------------------------------------------
K = '2009/08-1521'   # McDonald v. Chicago (2010)

M['incorporation'] = [MAP(
    'mcdonald', 'Does the right to keep a gun for self-defense apply against States and cities, and if so, how?', K,
    'Chicago effectively banned handguns at home. Two years earlier, Heller had recognized an individual right to keep a gun for '
    'self-defense, but only against the federal government. Otis McDonald, a retired maintenance engineer, wanted a handgun for '
    'protection and argued that the Fourteenth Amendment makes the right binding on cities too.',
    'The Court held, 5-4, that the right applies to the States. Four Justices relied on the Due Process Clause, as in earlier cases. '
    'Justice Thomas agreed with the result but relied on the Privileges or Immunities Clause.',
    [
        SIDE('court', 'Yes, through due process: the right is fundamental', 'Alito, for the Court; Thomas joined only in part',
             'Most of the Bill of Rights already binds the States through the Due Process Clause. The test is whether a right is '
             'fundamental to the American system of ordered liberty, and this one is.',
             [
                 A('basic', 'history', 'Self-defense has been seen as a basic right since ancient times.',
                   [Q(K, 'Self-defense is a basic right, recognized by many legal systems from ancient times to the present day')],
                   answers=['ambivalent', 'uncertain']),
                 A('framers14', 'history', 'The people who wrote the Fourteenth Amendment counted this right as fundamental.',
                   [Q(K, 'it is clear that the Framers and ratifiers of the Fourteenth Amendment counted the right to keep and bear arms '
                         'among those fundamental rights necessary to our system of ordered liberty.')],
                   answers=['uncertain']),
                 A('same', 'precedent', 'A right that binds the States binds them fully, even when it limits local choices.',
                   [Q(K, 'if a Bill of Rights guarantee is fundamental from an American perspective, then, unless stare decisis counsels '
                         'otherwise, that guarantee is fully binding on the States and thus limits (but by no means eliminates) their '
                         'ability to devise solutions to social problems that suit local needs and values.', 'plurality:Alito')],
                   answers=['toll']),
                 A('safety', 'consequences', 'Other rights also carry risks to public safety.',
                   [Q(K, 'The right to keep and bear arms, however, is not the only constitutional right that has controversial public '
                         'safety implications.', 'plurality:Alito')],
                   answers=['ambivalent', 'threat']),
             ]),
        SIDE('thomas', 'Yes, but through the Privileges or Immunities Clause', 'Thomas, concurring in part and in the judgment',
             'A clause about "process" can\'t explain rights that have nothing to do with process. The clause that protects the privileges '
             'of citizens was written to do this work.',
             [
                 A('process', 'text', 'A promise of fair process says nothing about which rights people have.',
                   [Q(K, 'The notion that a constitutional provision that guarantees only “process” before a person is deprived of life, '
                         'liberty, or property could define the substance of those rights strains credulity for even the most casual user of '
                         'words.', 'judgment:Thomas')],
                   answers=['same']),
                 A('privilege', 'history', 'In 1868, keeping arms was understood as a privilege of citizenship.',
                   [Q(K, 'the right to keep and bear arms is a privilege of American citizenship that applies to the States through the '
                         'Fourteenth Amendment’s Privileges or Immunities Clause.', 'judgment:Thomas')],
                   answers=['uncertain']),
             ]),
        SIDE('dissent', 'No: this right is different, and States should decide', 'Stevens; and Breyer (3 Justices), dissenting',
             'Guns can protect liberty and also destroy it. The history is disputed, and gun policy has long belonged to States and '
             'cities, whose needs differ.',
             [
                 A('ambivalent', 'structure', 'Guns both protect and threaten liberty.',
                   [Q(K, 'firearms have a fundamentally ambivalent relationship to liberty.', 'dissent:Stevens')],
                   answers=['basic', 'safety']),
                 A('threat', 'consequences', 'Other rights in the Bill of Rights do not put others in direct danger.',
                   [Q(K, 'A defendant’s invocation of his right to remain silent, to confront a witness, or to exclude certain evidence '
                         'cannot directly cause any threat.', 'dissent:Stevens')],
                   answers=['safety']),
                 A('toll', 'structure', 'The decision takes more from the States than earlier ones did.',
                   [Q(K, 'Compared with today’s ruling, most if not all of this Court’s decisions requiring the States to comply with other '
                         'provisions in the Bill of Rights did not exact nearly so heavy a toll in terms of state sovereignty.',
                      'dissent:Stevens')],
                   answers=['same']),
                 A('uncertain', 'history', 'The history is unclear, even to experts.',
                   [Q(K, 'Instead, I find no more than ambiguity and uncertainty that perhaps even expert historians would find difficult to '
                         'penetrate.', 'dissent:Breyer')],
                   answers=['basic', 'framers14']),
             ]),
    ],
    (None, 'The Court has gone on to apply the bans on excessive fines (Timbs) and non-unanimous juries (Ramos) to the States, still through '
           'the Due Process Clause. Bruen struck down New York\'s limits on carrying guns in public.',
     ['2018/17-1091', '2019/18-5924', '2021/20-843']))]

# ---------------------------------------------------------------------------------------------------------------
K = '1998/98-436'   # Alden v. Maine (1999)

M['sovereign-immunity'] = [MAP(
    'alden', 'Can Congress let people sue a State for money in the State\'s own courts?', K,
    'Maine probation officers sued the State for overtime pay owed under the federal Fair Labor Standards Act. The Court had already '
    'held, in Seminole Tribe (1996), that Congress usually can\'t open federal courts to such suits, so they sued in state court. The '
    'Eleventh Amendment speaks only of the federal courts.',
    'The Court held, 5-4, that States are immune from these suits in their own courts too, and that Congress can\'t take the immunity away '
    'when it uses its Article I powers.',
    [
        SIDE('court', 'No: immunity came with statehood', 'Kennedy, for the Court (5 Justices)',
             'States were immune from private suits before the Constitution and did not give that up by joining. The Eleventh Amendment '
             'confirms the rule; it is not its source.',
             [
                 A('retained', 'history', 'The people who argued for the Constitution promised that States would keep their immunity.',
                   [Q(K, 'The leading advocates of the Constitution assured the people in no uncertain terms that the Constitution would not '
                         'strip the States of sovereign immunity.')],
                   answers=['font']),
                 A('silence', 'text', 'The Eleventh Amendment\'s words do not settle a question they do not address.',
                   [Q(K, 'the fact that the Eleventh Amendment by its terms limits only “[t]he Judicial power of the United States” does not '
                         'resolve the question.')],
                   answers=['no-evidence']),
                 A('dignity', 'structure', 'States keep the dignity of sovereigns in the federal system.',
                   [Q(K, 'They are not relegated to the role of mere provinces or political corporations, but retain the dignity')],
                   answers=['king']),
                 A('treasury', 'consequences', 'Private money suits could overwhelm state budgets and give Congress too much leverage.',
                   [Q(K, 'an unlimited congressional power to authorize suits in state court to levy upon the treasuries of the States for '
                         'compensatory damages, attorney’s fees, and even punitive damages could create staggering burdens, giving Congress a '
                         'power and a leverage over the States that is not contemplated by our constitutional design.')],
                   answers=['remedy', 'whimsy']),
             ]),
        SIDE('dissent', 'Yes: a valid federal right comes with a remedy', 'Souter, dissenting (4 Justices)',
             'Immunity was never thought of as something every State has by nature. Federal law binds the States here, so they can be made to '
             'pay what they owe.',
             [
                 A('no-evidence', 'text', 'Nothing in the Tenth Amendment makes immunity part of being a State.',
                   [Q(K, 'There is no evidence that the Tenth Amendment constitutionalized a concept of sovereign immunity as inherent in the '
                         'notion of statehood, and no evidence that any concept of inherent sovereign immunity was understood historically to '
                         'apply when the sovereign sued was not the font of the law.', 'dissent:Souter')],
                   answers=['silence']),
                 A('font', 'history', 'The Framers expected the law to grow with the country.',
                   [Q(K, 'The Framers’ intentions and expectations count so far as they point to the meaning of the Constitution’s text or the fair '
                         'implications of its structure, but they do not hover over the instrument to veto any application of its principles '
                         'to a world that the Framers could not have anticipated.', 'dissent:Souter')],
                   answers=['retained']),
                 A('king', 'structure', 'A government chosen by the people should be held to at least a king\'s standard.',
                   [Q(K, 'To the Americans of the founding generation it would have been clear (as it was to Chief Justice Marshall) that if the '
                         'King would do right, the democratically chosen Government of the United States could do no less.', 'dissent:Souter')],
                   answers=['dignity']),
                 A('remedy', 'precedent', 'The Court gives up the old rule that every right has a remedy.',
                   [Q(K, 'So there is much irony in the Court’s profession that it grounds its opinion on a deeply rooted historical tradition of '
                         'sovereign immunity, when the Court abandons a principle nearly as inveterate, and much closer to the hearts of the '
                         'Framers: that where there is a right, there must be a remedy.', 'dissent:Souter')],
                   answers=['treasury']),
                 A('whimsy', 'consequences', 'The federal government can\'t realistically bring all these cases itself.',
                   [Q(K, 'the allusion to enforcement of private rights by the National Government is probably not much more than whimsy.',
                      'dissent:Souter')],
                   answers=['treasury']),
             ]),
    ],
    (None, 'In 2019 the Court held that States are immune in each other\'s courts as well. It has also found that States gave up immunity in some '
           'areas when they ratified the Constitution, such as suits under Congress\'s power to raise armies.',
     ['2018/17-1299', '2021/20-603']))]

# ---------------------------------------------------------------------------------------------------------------
K = '1996/95-1478'   # Printz v. United States (1997)

M['anticommandeering'] = [MAP(
    'printz', 'Can Congress order local police to carry out a federal program?', K,
    'The Brady Act told local chief law enforcement officers to check the backgrounds of handgun buyers until a national system was ready. '
    'Two sheriffs, Jay Printz of Montana and Richard Mack of Arizona, objected.',
    'The Court held, 5-4, that Congress may not order state or local officers to run a federal program. It had already held, in New York v. '
    'United States (1992), that Congress can\'t order state legislatures to pass laws.',
    [
        SIDE('court', 'No: Congress regulates people, not States', 'Scalia, for the Court (5 Justices)',
             'No clause speaks to the question, so the Court looks to history, structure and precedent. All three point to States that answer '
             'to their own citizens and can\'t be drafted as federal staff.',
             [
                 A('early', 'history', 'Early Congresses never claimed this power.',
                   [Q(K, 'Not only do the enactments of the early Congresses, as far as we are aware, contain no evidence of an assumption that '
                         'the Federal Government may command the States’ executive power in the absence of a particularized constitutional '
                         'authorization, they contain some indication of precisely the opposite assumption.')],
                   answers=['mentioned', 'hamilton']),
                 A('individuals', 'structure', 'The Constitution gave Congress power over individuals, not over States.',
                   [Q(K, 'the Framers explicitly chose a Constitution that confers upon Congress the power to regulate individuals, not States.')],
                   answers=['clause']),
                 A('fifty', 'structure', 'Free use of 50 States\' police would vastly expand federal power.',
                   [Q(K, 'The power of the Federal Government would be augmented immeasurably if it were able to impress into its service — and at '
                         'no cost to itself — the police officers of the 50 States.')],
                   answers=['aggrandize']),
                 A('blame', 'consequences', 'Local officers would take the blame for federal choices.',
                   [Q(K, 'And it will likely be the CLEO, not some federal official, who will be blamed for any error (even one in the designated '
                         'federal database) that causes a purchaser to be mistakenly rejected.')],
                   answers=['respect']),
                 A('circumvent', 'precedent', 'If Congress can\'t command the legislature, it can\'t go around it to the officers.',
                   [Q(K, 'Today we hold that Congress cannot circumvent that prohibition by conscripting the States’ officers directly.')],
                   answers=['constables']),
             ]),
        SIDE('dissent', 'Yes: a valid federal law binds state officers too', 'Stevens, dissenting (4 Justices); Souter and Breyer also wrote',
             'Congress may regulate gun sales, and the Supremacy Clause makes its laws binding on everyone, sheriffs included. A brief duty to '
             'help is a small burden.',
             [
                 A('clause', 'text', 'No words in the Constitution let a local officer ignore a valid federal law.',
                   [Q(K, 'There is not a clause, sentence, or paragraph in the entire text of the Constitution of the United States that supports '
                         'the proposition that a local police officer can ignore a command contained in a statute enacted by Congress pursuant '
                         'to an express delegation of power enumerated in Article I.', 'dissent:Stevens')],
                   answers=['individuals']),
                 A('mentioned', 'history', 'If the Framers wanted this rule, someone would have said so.',
                   [Q(K, 'Absent even a modicum of textual foundation for its judicially crafted constitutional rule, there should be a presumption '
                         'that if the Framers had actually intended such a rule, at least one of them would have mentioned it.',
                      'dissent:Stevens')],
                   answers=['early']),
                 A('hamilton', 'history', 'Hamilton wrote that state officers would help carry out federal law.',
                   [Q(K, 'I cannot persuade myself that the statements from No. 27 speak of anything less than the authority of the National '
                         'Government, when exercising an otherwise legitimate power (the commerce power, say), to require state “auxiliaries” to '
                         'take appropriate action.', 'dissent:Souter')],
                   answers=['early']),
                 A('constables', 'precedent', 'State judges must apply federal law, so asking less of constables is no insult.',
                   [Q(K, 'The notion that the Framers would have had no reluctance to “press state judges into federal service” against their will '
                         'but would have regarded the imposition of a similar — indeed, far lesser— burden on town constables as an intolerable '
                         'affront to principles of state sovereignty can only be considered perverse.', 'dissent:Stevens')],
                   answers=['circumvent']),
                 A('aggrandize', 'consequences', 'The rule pushes Washington to build a bigger bureaucracy of its own.',
                   [Q(K, 'the Court creates incentives for the National Government to aggrandize itself.', 'dissent:Stevens')],
                   answers=['fifty']),
                 A('respect', 'structure', 'The choice deserved more respect as a response to gun violence.',
                   [Q(K, 'the congressional decision surely warrants more respect than it is accorded in today’s unprecedented decision.',
                      'dissent:Stevens')],
                   answers=['blame']),
             ]),
    ],
    (None, 'The Court extended the rule in 2018, holding that Congress can\'t bar States from legalizing sports betting (Murphy). In 2023 it held '
           'that laws that treat States and private parties alike do not commandeer anyone (Brackeen).', ['2017/16-476', '2022/21-376']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2011/11-393'   # National Federation of Independent Business v. Sebelius (2012)

M['spending-taxing'] = [MAP(
    'nfib', 'Can Congress take away all of a State\'s Medicaid money if it won\'t expand Medicaid?', K,
    'The Affordable Care Act asked States to cover far more low-income adults under Medicaid. A State that refused could lose all of its '
    'Medicaid funds, not only the new money. Earlier cases let Congress attach conditions to grants as long as the offer was not coercive. '
    'The same decision upheld the law\'s insurance mandate as a tax.',
    'Seven Justices held that the threat was coercive. A different majority let the expansion stand for States that chose it, by barring the '
    'government from cutting off existing funds.',
    [
        SIDE('roberts', 'No, but the expansion can stand as a real choice', 'Roberts, joined on this point by Breyer and Kagan',
             'Congress may offer money with strings. It may not threaten so much existing money that a State has no real choice. The cure is to '
             'forbid the threat, not to strike the program.',
             [
                 A('gun', 'facts', 'Threatening all existing Medicaid money left States no choice.',
                   [Q(K, 'it is a gun to the head.', 'plurality:Roberts')],
                   answers=['ritual']),
                 A('dragoon', 'precedent', 'In Dole, a State risked under half of one percent of its budget; here it risked over ten percent.',
                   [Q(K, 'The threatened loss of over 10 percent of a State’s overall budget, in contrast, is economic dragooning that leaves the '
                         'States with no real option but to acquiesce in the Medicaid expansion.', 'plurality:Roberts')],
                   answers=['same-program']),
                 A('transform', 'text', 'The right to amend a program does not cover remaking it.',
                   [Q(K, 'A State could hardly anticipate that Congress’s reservation of the right to “alter” or “amend” the Medicaid program '
                         'included the power to transform it so dramatically.', 'plurality:Roberts')],
                   answers=['same-program', 'ritual']),
                 A('fall', 'consequences', 'Congress would not have wanted the whole law to fall.',
                   [Q(K, 'We have no way of knowing how many States will accept the terms of the expansion, but we do not believe Congress would '
                         'have wanted the whole Act to fall, simply because some may choose not to participate.', 'plurality:Roberts')],
                   answers=['rewrite']),
             ]),
        SIDE('joint', 'No, and the whole expansion must fall', 'Scalia, Kennedy, Thomas and Alito, dissenting jointly',
             'Without a real choice for the States, federal grants could swallow every state power. The Court should not rewrite the law to save '
             'part of it.',
             [
                 A('threat', 'structure', 'Unchecked, the spending power would undo federalism.',
                   [Q(K, 'This formidable power, if not checked in any way, would present a grave threat to the system of federalism created by our '
                         'Constitution.', 'dissent:Scalia')],
                   answers=['obligation']),
                 A('coercive', 'precedent', 'If States really can\'t refuse, the condition is invalid.',
                   [Q(K, 'Therefore, if States really have no choice other than to accept the package, the offer is coercive, and the conditions '
                         'cannot be sustained under the spending power.', 'dissent:Scalia')]),
                 A('rewrite', 'structure', 'Courts may strike a law but not amend it.',
                   [Q(K, 'Such a judicial power would not be called the doctrine of severability but perhaps the doctrine of amendatory '
                         'invalidation', 'dissent:Scalia')],
                   answers=['fall']),
             ]),
        SIDE('ginsburg', 'Yes: Medicaid is one program, and Congress sets its terms', 'Ginsburg, joined by Sotomayor',
             'Congress has changed Medicaid many times, and States always knew it could. The money belongs to the federal government, which may '
             'decide what it pays for.',
             [
                 A('same-program', 'facts', 'The expansion made one program bigger; it did not create a second one.',
                   [Q(K, 'Medicaid, as amended by the ACA, however, is not two spending programs; it is a single program with a constant '
                         'aim—to enable poor persons to receive basic health care when they need it.', 'dissent:Ginsburg')],
                   answers=['dragoon', 'transform']),
                 A('ritual', 'consequences', 'Congress could repeal Medicaid and pass a new one, so the limit is empty.',
                   [Q(K, 'A ritualistic requirement that Congress repeal and reenact spending legislation in order to enlarge the population served '
                         'by a federally funded program would advance no constitutional principle and would scarcely serve the interests of '
                         'federalism.', 'dissent:Ginsburg')],
                   answers=['gun', 'transform']),
                 A('obligation', 'structure', 'Congress need not give States any money at all.',
                   [Q(K, 'Congress “has no obligation to use its Spending Clause power to disburse funds to the States,”', 'dissent:Ginsburg')],
                   answers=['threat']),
             ]),
    ],
    (None, 'It was the first time the Court struck down a funding condition as coercive. The Court has since leaned on another limit: funding '
           'conditions work like a contract, so recipients must have clear notice of what they agree to (Cummings).', ['2021/20-219']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2011/11-182'   # Arizona v. United States (2012)

M['preemption'] = [MAP(
    'arizona', 'Can a State make its own rules to enforce immigration law?', K,
    'Arizona\'s S.B. 1070 made it a state crime to go without federal registration papers or to look for work without authorization. It also '
    'let police arrest people who might be deportable, and told them to check immigration status during stops. The United States sued, '
    'arguing that federal law left no room for these rules.',
    'The Court struck down three of the four parts, by votes of 5-3 or more, because federal law displaced them. All eight Justices who took '
    'part let the status checks go into effect for the time being. Justice Kagan did not take part.',
    [
        SIDE('court', 'Mostly no: federal law fills the field or gets in the way', 'Kennedy, for the Court (5 Justices)',
             'Immigration touches foreign relations and calls for one national policy. A State may not add its own penalties where Congress chose '
             'a complete system or decided against them.',
             [
                 A('field', 'precedent', 'Where Congress covers a whole subject, even matching state rules are barred.',
                   [Q(K, 'Where Congress occupies an entire field, as it has in the field of alien registration, even complementary state regulation '
                         'is impermissible.')],
                   answers=['no-text', 'enforce-same']),
                 A('choice', 'history', 'Congress chose not to make unauthorized work a crime for the worker.',
                   [Q(K, 'The legislative background of IRCA underscores the fact that Congress made a deliberate choice not to impose criminal '
                         'penalties on aliens who seek, or engage in, unauthorized employment.')],
                   answers=['purposes']),
                 A('discretion', 'structure', 'Deciding whom to remove is for federal officials.',
                   [Q(K, 'A principal feature of the removal system is the broad discretion exercised by immigration officials.')],
                   answers=['executive']),
                 A('frustration', 'consequences', 'A State\'s frustration is real but does not let it undercut federal law.',
                   [Q(K, 'Arizona may have understandable frustrations with the problems caused by illegal immigration while that process continues, '
                         'but the State may not pursue policies that undermine federal law.')],
                   answers=['sovereign']),
             ]),
        SIDE('scalia', 'Yes: a sovereign State may protect its borders', 'Scalia, dissenting in part',
             'Keeping out people who have no right to be there is what sovereigns do. Arizona was helping to enforce federal law, not changing it.',
             [
                 A('sovereign', 'structure', 'A State that can\'t do this is not a sovereign.',
                   [Q(K, 'If securing its territory in this fashion is not within the power of Arizona, we should cease referring to it as a sovereign '
                         'State.', 'dissent:Scalia')],
                   answers=['frustration']),
                 A('joined', 'history', 'The States would never have joined a Union with this rule.',
                   [Q(K, 'Would the States conceivably have entered into the Union if the Constitution itself contained the Court’s holding?',
                      'dissent:Scalia')]),
             ]),
        SIDE('text', 'Mostly yes: only the words of federal law can displace state law', 'Thomas and Alito, each dissenting in part',
             'Nothing Congress wrote forbids most of what Arizona did. Courts should not guess at Congress\'s goals or treat the executive '
             'branch\'s priorities as law. Justice Alito agreed with the Court that the registration rule was displaced.',
             [
                 A('purposes', 'text', 'Laws displace state rules; purposes guessed at by judges do not.',
                   [Q(K, 'Under the Supremacy Clause, pre-emptive effect is to be given to congressionally enacted laws, not to judicially divined '
                         'legislative purposes.', 'dissent:Thomas')],
                   answers=['choice']),
                 A('no-text', 'text', 'Congress never said that only it may enforce these rules.',
                   [Q(K, 'Here, nothing in the text of the relevant federal statutes indicates that Congress intended enforcement of its registration '
                         'requirements to be exclusively the province of the Federal Government.', 'dissent:Thomas')],
                   answers=['field']),
                 A('enforce-same', 'facts', 'Arizona was enforcing Congress\'s own requirements.',
                   [Q(K, 'But here, Arizona is merely seeking to enforce the very registration requirements that Congress created.', 'dissent:Thomas')],
                   answers=['field']),
                 A('executive', 'structure', 'The executive branch can\'t cancel state laws it dislikes.',
                   [Q(K, 'If accepted, the United States’ pre-emption argument would give the Executive unprecedented power to invalidate state laws '
                         'that do not meet with its approval, even if the state laws are otherwise consistent with federal statutes and duly '
                         'promulgated regulations.', 'dissent:Alito')],
                   answers=['discretion']),
             ]),
    ],
    (None, 'The Court has since read preemption more narrowly in this area: in 2020 it let Kansas prosecute people who used someone else\'s Social '
           'Security number on tax forms for a job (Kansas v. Garcia).', ['2019/17-834']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2003/02-1667'   # Tennessee v. Lane (2004)

M['section-five'] = [MAP(
    'lane', 'Can Congress let people with disabilities sue States that keep them out of court?', K,
    'George Lane, who uses a wheelchair, crawled up two flights of stairs to answer criminal charges in a Tennessee courthouse with no '
    'elevator. When he refused to do it again, he was arrested for failing to appear. He sued under Title II of the Americans with Disabilities '
    'Act. States are immune from such suits unless the law is "appropriate legislation" to enforce the Fourteenth Amendment.',
    'The Court held, 5-4, that Title II is valid enforcement legislation where access to the courts is at stake. Under Boerne (1997), such a law '
    'must be congruent and proportional to the wrongs it addresses.',
    [
        SIDE('court', 'Yes, at least when access to the courts is at stake', 'Stevens, for the Court (5 Justices)',
             'Congress may prevent violations as well as punish them. It had long evidence of people shut out of public services, and the law asks '
             'only for reasonable changes.',
             [
                 A('record', 'facts', 'Congress had a large record of discrimination in public services.',
                   [Q(K, 'Given the sheer volume of evidence demonstrating the nature and extent of unconstitutional discrimination against persons '
                         'with disabilities in the provision of public services, the dissent’s contention that the record is insufficient to justify '
                         'Congress’ exercise of its prophylactic power is puzzling, to say the least.')],
                   answers=['nothing', 'buildings']),
                 A('long', 'history', 'The courts themselves had a long history of unequal treatment that earlier laws did not cure.',
                   [Q(K, 'The unequal treatment of disabled persons in the administration of judicial services has a long history, and has persisted '
                         'despite several legislative efforts to remedy the problem of disability discrimination.')],
                   answers=['nothing']),
                 A('effect', 'precedent', 'Congress may ban practices that shut people out in effect, even without bad intent.',
                   [Q(K, 'When Congress seeks to remedy or prevent unconstitutional discrimination, §5 authorizes it to enact prophylactic legislation '
                         'proscribing practices that are discriminatory in effect, if not in intent, to carry out the basic objectives of the Equal '
                         'Protection Clause.')],
                   answers=['enforce']),
                 A('reasonable', 'consequences', 'The law asks only for reasonable changes.',
                   [Q(K, 'It requires only “reasonable modifications” that would not fundamentally alter the nature of the service provided, and only when '
                         'the individual seeking modification is otherwise eligible for the service.')]),
             ]),
        SIDE('rehnquist', 'No: Congress had no record of States violating this right', 'Rehnquist, dissenting (3 Justices)',
             'The law must answer real constitutional violations by States. Congress had almost no evidence about courthouses, and a building without '
             'a ramp is not by itself a violation.',
             [
                 A('nothing', 'facts', 'Congress was not responding to widespread violations of this right.',
                   [Q(K, 'But the majority identifies nothing in the legislative record that shows Congress was responding to widespread violations of '
                         'the due process rights of disabled persons.', 'dissent:Rehnquist')],
                   answers=['record', 'long']),
                 A('buildings', 'text', 'A person\'s rights are violated only when the person is actually kept out.',
                   [Q(K, 'A violation of due process occurs only when a person is actually denied the constitutional right to access a given judicial '
                         'proceeding.', 'dissent:Rehnquist')],
                   answers=['record']),
                 A('as-applied', 'structure', 'Judging a broad law one use at a time goes against precedent and the judge\'s role.',
                   [Q(K, 'The majority’s as-applied approach simply cannot be squared with either our recent precedent or the proper role of the '
                         'Judiciary.', 'dissent:Rehnquist')]),
             ]),
        SIDE('scalia', 'No, and the test itself should go', 'Scalia, dissenting',
             'A test of "proportionality" lets judges vote their preferences. To "enforce" the Amendment means to stop what it forbids, with a broader '
             'power only for race.',
             [
                 A('flabby', 'structure', 'A vague test invites judges to follow their own policy views.',
                   [Q(K, 'The “congruence and proportionality” standard, like all such flabby tests, is a standing invitation to judicial arbitrariness '
                         'and policy-driven decisionmaking.', 'dissent:Scalia')]),
                 A('enforce', 'text', 'Congress should not face courts using a test with no basis in the text.',
                   [Q(K, 'with a test (“congruence and proportionality”) that has no demonstrable basis in the text of the Constitution and cannot '
                         'objectively be shown to have been met or failed.', 'dissent:Scalia')],
                   answers=['effect']),
             ]),
    ],
    (None, 'The Court still uses the congruence and proportionality test, and most laws have failed it since: it barred suits over self-care leave in '
           '2012 and over copyright in 2020.', ['2011/10-1016', '2019/18-877']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2022/21-468'   # National Pork Producers Council v. Ross (2023)

M['dormant-commerce'] = [MAP(
    'pork', 'Can California ban pork raised in ways it thinks cruel, when almost all of it comes from other States?', K,
    'California voters passed Proposition 12, which bars the sale of pork from pigs kept in very tight spaces. California imports nearly all of '
    'its pork, so producers elsewhere would have to change or give up the market. They argued that the Commerce Clause, even with no act of '
    'Congress, forbids a State to burden trade this much.',
    'The Court upheld the dismissal of the suit. All nine Justices rejected a flat rule against state laws that affect business elsewhere. They '
    'split 5-4 on whether the producers could go on with a claim that the burden outweighed the benefits, and the five gave different reasons.',
    [
        SIDE('gorsuch', 'Yes: the law treats everyone alike, and voters may choose', 'Gorsuch, for the Court; in part for a plurality',
             'The rule against state trade barriers is aimed at discrimination, and California holds its own farmers to the same standard. Judges have '
             'no way to weigh moral values against dollars.',
             [
                 A('comply', 'structure', 'Those who sell in a State must follow its laws.',
                   [Q(K, 'Companies that choose to sell products in various States must normally comply with the laws of those various States.')],
                   answers=['market']),
                 A('weigh', 'structure', 'Costs to some can\'t be measured against moral benefits to others.',
                   [Q(K, 'How is a court supposed to compare or weigh economic costs (to some) against noneconomic benefits (to others)?',
                      'plurality:Gorsuch')],
                   answers=['possible']),
                 A('text', 'text', 'Nothing in the Constitution\'s words or history supports the producers\' project.',
                   [Q(K, 'Petitioners point to nothing in the Constitution\'s text or history that supports such a project.', 'plurality:Gorsuch')],
                   answers=['free-trade']),
                 A('congress', 'structure', 'Congress can step in if it wants one national rule.',
                   [Q(K, 'Under the (wakeful) Commerce Clause, that body enjoys the power to adopt federal legislation that may preempt conflicting state '
                         'laws.')],
                   answers=['free-trade']),
             ]),
        SIDE('sotomayor', 'Yes, but only because the producers did not show a big enough burden', 'Sotomayor, joined by Kagan',
             'Courts can and do weigh burdens against benefits. This claim fails for a narrower reason: the complaint did not show a substantial burden '
             'on trade between the States.',
             [
                 A('narrow', 'precedent', 'The balancing test stays as it was.',
                   [Q(K, 'In short, I vote to affirm the judgment because petitioners fail to allege a substantial burden on interstate commerce as '
                         'required by Pike, not because of any fundamental reworking of that doctrine.', 'concurrence:Sotomayor')],
                   answers=['harms']),
             ]),
        SIDE('dissent', 'The producers should get their day in court', 'Roberts, dissenting in part (4 Justices)',
             'The Court has long let challengers argue that a neutral law\'s burden on national trade clearly outweighs its local benefits. These '
             'producers described harm to the whole market, which is enough to go forward.',
             [
                 A('free-trade', 'history', 'The balancing test protects a national market free of state barriers.',
                   [Q(K, 'it also reflects the basic concern of our Commerce Clause jurisprudence that there be “free private trade in the national '
                         'marketplace.”', 'dissent:Roberts')],
                   answers=['text', 'congress']),
                 A('harms', 'facts', 'The producers described harm to the whole market, not just their own costs.',
                   [Q(K, 'Petitioners identify broader, market-wide consequences of compliance— economic harms that our precedents have recognized can '
                         'amount to a burden on interstate commerce.', 'dissent:Roberts')],
                   answers=['narrow']),
                 A('possible', 'precedent', 'Cases already treat this kind of harm as something courts can weigh.',
                   [Q(K, 'Our cases provide no license to chalk up every economic harm—no matter how derivative—to a mere cost of compliance.',
                      'dissent:Roberts')],
                   answers=['weigh']),
                 A('market', 'consequences', 'One State\'s rule can govern farms across the country.',
                   [Q(K, 'But due to the nature of the national pork market, California has enacted rules that carry implications for producers as '
                         'far flung as Indiana and North Carolina, whether or not they sell in California.', 'dissent:Roberts')],
                   answers=['comply']),
             ]),
    ],
    (None, 'Six Justices said that courts may still weigh a neutral law\'s burden on trade against its benefits, so challenges of this kind can still '
           'be brought. They are hard to win.', []))]
