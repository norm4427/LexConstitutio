"""Argument maps: the courts, the President and the agencies. See scripts/argument_maps.py for the format."""
from argmaps.parts import Q, A, SIDE, MAP

M = {}

# ---------------------------------------------------------------------------------------------------------------
K = '1999/99-5525'   # Dickerson v. United States (2000)

M['judicial-review'] = [MAP(
    'dickerson', 'Can Congress pass a law that overrides Miranda?', K,
    'Two years after Miranda, Congress passed a law telling federal courts to admit any confession that was voluntary, with or without '
    'warnings. It was hardly used until a federal appeals court relied on it in the case of Charles Dickerson, a bank robbery suspect. By '
    'then the Court itself had often called the warnings "prophylactic", meaning protective rather than required by the Constitution.',
    'The Court held, 7-2, that Miranda is a constitutional decision, so Congress can\'t override it, and declined to overrule it.',
    [
        SIDE('court', 'No: only the Court can undo a constitutional ruling', 'Rehnquist, for the Court (7 Justices)',
             'Congress may change rules of evidence, but it may not replace the Court\'s reading of the Constitution. Miranda was such a '
             'reading, because the Court applied it to the States.',
             [
                 A('supersede', 'structure', 'Congress has no say over what the Constitution means.',
                   [Q(K, 'But Congress may not legislatively supersede our decisions interpreting and applying the Constitution.')],
                   answers=['frightening', 'marbury']),
                 A('states', 'precedent', 'The Court imposed Miranda on state courts, which it could do only under the Constitution.',
                   [Q(K, 'It is beyond dispute that we do not hold a supervisory power over the courts of the several States.')],
                   answers=['prophylactic']),
                 A('settled', 'precedent', 'Even Justices who might not have written Miranda should keep it.',
                   [Q(K, 'were we addressing the issue in the first instance, the principles of stare decisis weigh heavily against overruling it now.')],
                   answers=['wash']),
                 A('culture', 'consequences', 'The warnings are now part of police work and of the culture.',
                   [Q(K, 'become embedded in routine police practice to the point where the warnings have become part of our '
                         'national culture.')],
                   answers=['wash']),
             ]),
        SIDE('dissent', 'Yes, unless the Constitution itself requires the warnings', 'Scalia, dissenting (2 Justices)',
             'Courts may set aside a law only when it conflicts with the Constitution. The majority never says that a missing warning violates '
             'the Constitution, so it has no ground for refusing to apply the law.',
             [
                 A('marbury', 'structure', 'Judicial review covers laws that conflict with the Constitution, and nothing more.',
                   [Q(K, 'this Court established the sound proposition that constitutional government in a system of separated powers requires '
                         'judges to regard as inoperative any legislative Act, even of Congress itself, that is "repugnant to the '
                         'Constitution."', 'dissent:Scalia')],
                   answers=['supersede']),
                 A('frightening', 'structure', 'A power to bind Congress with rules the Constitution does not contain does not exist.',
                   [Q(K, 'That is an immense and frightening antidemocratic power, and it does not exist.', 'dissent:Scalia')],
                   answers=['supersede']),
                 A('prophylactic', 'precedent', 'The decision lets the Court write rules that go beyond the Constitution.',
                   [Q(K, 'what today\'s decision will stand for, whether the Justices can bring themselves to say it or not, is the power of the '
                         'Supreme Court to write a prophylactic, extraconstitutional Constitution, binding on Congress and the States.',
                      'dissent:Scalia')],
                   answers=['states']),
                 A('wash', 'precedent', 'Precedent cuts both ways, because later cases said Miranda was not constitutionally required.',
                   [Q(K, 'So the stare decisis argument is a wash.', 'dissent:Scalia')],
                   answers=['settled', 'culture']),
             ]),
    ],
    (None, 'Miranda still binds the police and Congress. But in 2022 the Court held that a missing warning is not itself a violation of the Fifth '
           'Amendment, so it does not support a suit for damages (Vega v. Tekoh).', ['2021/21-499']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2023/22-915'   # United States v. Rahimi (2024)

M['interpretation'] = [MAP(
    'rahimi', 'How closely must a modern law match history to be constitutional?', K,
    'Federal law bars people under certain domestic violence restraining orders from having guns. Zackey Rahimi was under such an order after '
    'he assaulted his girlfriend. Two years earlier, Bruen had said that gun laws must fit the nation\'s historical tradition, and an appeals '
    'court found no old law close enough. Several Justices used the case to explain how they read the Constitution.',
    'The Court upheld the law, 8-1. It said that a modern law must fit the principles behind the tradition and does not need an exact historical '
    'match.',
    [
        SIDE('court', 'It must fit the principles behind the old laws', 'Roberts, for the Court (8 Justices)',
             'From the start, the law could disarm people who threatened others. This law fits that principle, even though no founding-era law was '
             'just like it.',
             [
                 A('amber', 'precedent', 'The Court\'s gun cases did not freeze the law in the past.',
                   [Q(K, 'These precedents were not meant to suggest a law trapped in amber.')],
                   answers=['closer']),
                 A('twin', 'history', 'A modern law needs a similar reason and burden, not an exact match.',
                   [Q(K, 'The law must comport with the principles underlying the Second Amendment, but it need not be a “dead ringer” or a '
                         '“historical twin.”')],
                   answers=['closer', 'principles']),
             ]),
        SIDE('methods', 'History guides, but how it does so needs care', 'Kavanaugh and Barrett, each concurring',
             'Both joined the Court. Justice Kavanaugh explained why judges should turn to history, including later history, instead of policy. '
             'Justice Barrett warned against asking for history that is too specific or too general.',
             [
                 A('policy', 'structure', 'Without precedent, the choice is between history and the judge\'s own policy views.',
                   [Q(K, 'But absent precedent, there are really only two potential answers to the question of how to determine exceptions to broadly '
                         'worded constitutional rights: history or policy.', 'concurrence:Kavanaugh')],
                   answers=['means-ends']),
                 A('mold', 'history', 'Old laws reveal a principle; they are not a mold.',
                   [Q(K, '“Analogical reasoning” under Bruen demands a wider lens: Historical regulations reveal a principle, not a mold.',
                      'concurrence:Barrett')],
                   answers=['principles']),
                 A('general', 'structure', 'A principle stated too broadly would weaken the right.',
                   [Q(K, 'To be sure, a court must be careful not to read a principle at such a high level of generality that it waters down the '
                         'right.', 'concurrence:Barrett')]),
             ]),
        SIDE('critics', 'History alone is the wrong test', 'Sotomayor and Jackson, each concurring',
             'Both agreed with the result under Bruen but doubted Bruen itself. A test based only on history ignores present dangers and leaves '
             'judges and legislators guessing.',
             [
                 A('means-ends', 'consequences', 'Looking only backward ignores the problems people face now.',
                   [Q(K, 'I remain troubled by Bruen\'s myopic focus on history and tradition, which fails to give full consideration to the real and '
                         'present stakes of the problems facing our society today.', 'concurrence:Sotomayor')],
                   answers=['policy']),
                 A('troves', 'consequences', 'Judges and lawmakers must dig through centuries of old papers.',
                   [Q(K, 'This means legislators must locate and produce—and courts must sift through—troves of centuries-old documentation looking for '
                         'supportive historical evidence.', 'concurrence:Jackson')],
                   answers=['policy']),
             ]),
        SIDE('dissent', 'It must match a real historical law closely', 'Thomas, dissenting',
             'The government must point to old laws with a similar purpose and a similar burden. It found none that disarmed people without a '
             'criminal conviction in this way.',
             [
                 A('single', 'facts', 'No historical law did what this one does.',
                   [Q(K, 'Not a single historical regulation justifies the statute at issue, 18 U. S. C. §922(g)(8).', 'dissent:Thomas')],
                   answers=['twin']),
                 A('closer', 'history', 'The old laws the government cited were not close enough.',
                   [Q(K, 'While the Second Amendment does not demand a historical twin, it requires something closer than affray laws, which expressly '
                         'carve out the very conduct §922(g)(8) was designed to prevent (interpersonal violence in the home).', 'dissent:Thomas')],
                   answers=['twin', 'amber']),
                 A('principles', 'structure', 'A test of general principles hands the right to Congress.',
                   [Q(K, 'Instead of a substantive right guaranteed to every individual against Congress, we would have a right controlled by Congress.',
                      'dissent:Thomas')],
                   answers=['twin', 'mold']),
             ]),
    ],
    (None, 'The same argument runs through other rights. The Court also looks to history and tradition for the Establishment Clause (Kennedy v. '
           'Bremerton) and for unlisted rights (Dobbs).', ['2021/21-418', '2021/19-1392']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2020/20-297'   # TransUnion LLC v. Ramirez (2021)

M['standing'] = [MAP(
    'transunion', 'Can people sue in federal court because a law gives them the right to, even if the error did them no real harm?', K,
    'TransUnion wrongly flagged thousands of people in its credit files as possible matches for a list of terrorists and drug traffickers. Sergio '
    'Ramirez, who was refused a car sale because of it, sued for a class of 8,185. The false alerts had been sent to businesses for only 1,853 of '
    'them. The Fair Credit Reporting Act lets consumers sue over such violations.',
    'The Court held, 5-4, that only the people whose reports went to a third party had standing on the main claim, and that only Ramirez had it on '
    'two others. Justice Thomas dissented with the three more liberal Justices.',
    [
        SIDE('court', 'No: there must be concrete harm', 'Kavanaugh, for the Court (5 Justices)',
             'Federal courts decide real disputes, not whether companies follow the law in general. Congress may point to harms that courts had '
             'not recognized, but it can\'t declare an injury where there is none.',
             [
                 A('power', 'text', 'Article III courts fix harms; they do not police compliance.',
                   [Q(K, 'As then-Judge Barrett succinctly summarized, “Article III grants federal courts the power to redress harms that defendants '
                         'cause plaintiffs, not a freewheeling power to hold defendants accountable for legal infractions.”')],
                   answers=['own-rights', 'modesty']),
                 A('sayso', 'structure', 'Congress can\'t make an injury real by saying so.',
                   [Q(K, 'As Judge Katsas has rightly stated, “we cannot treat an injury as `concrete\' for Article III purposes based only on '
                         'Congress\'s say-so.”')],
                   answers=['never', 'better']),
                 A('letter', 'facts', 'A false note that stays in a file harms no one.',
                   [Q(K, 'A letter that is not sent does not harm anyone, no matter how insulting the letter is.')],
                   answers=['world']),
                 A('convenient', 'consequences', 'A useful way to enforce a law still has to be constitutional.',
                   [Q(K, 'But as the Court has often stated, “the fact that a given law or procedure is efficient, convenient, and useful in '
                         'facilitating functions of government, standing alone, will not save it if it is contrary to the Constitution.”')],
                   answers=['better']),
             ]),
        SIDE('thomas', 'Yes, when the right belongs to the person suing', 'Thomas, dissenting (4 Justices)',
             'At the founding, someone whose own legal right was violated could sue without showing more. Actual damage mattered only for duties owed '
             'to the public as a whole.',
             [
                 A('own-rights', 'history', 'What mattered historically was whose right was violated.',
                   [Q(K, 'Key to the scope of the judicial power, then, is whether an individual asserts his or her own rights.', 'dissent:Thomas')],
                   answers=['power']),
                 A('first-congress', 'history', 'The First Congress let copyright holders sue without proof of loss.',
                   [Q(K, 'The First Congress enacted a law defining copyrights and gave copyright holders the right to sue infringing persons in order to '
                         'recover statutory damages, even if the holder “could not show monetary loss.”', 'dissent:Thomas')],
                   answers=['sayso']),
                 A('never', 'precedent', 'The Court had never before said that a legal injury can\'t be enough.',
                   [Q(K, 'Never before has this Court declared that legal injury is inherently insufficient to support standing.', 'dissent:Thomas')],
                   answers=['sayso']),
             ]),
        SIDE('kagan', 'Yes, unless Congress had no reason to see a harm', 'Kagan, dissenting (3 Justices)',
             'Standing does require a real harm or risk of one, but Congress is good at spotting those. A credit file that calls someone a possible '
             'terrorist is plainly such a harm.',
             [
                 A('modesty', 'structure', 'A rule meant to restrain judges now gives them more power.',
                   [Q(K, 'The Court here transforms standing law from a doctrine of judicial modesty into a tool of judicial aggrandizement.',
                      'dissent:Kagan')],
                   answers=['power']),
                 A('world', 'facts', 'The harms here were real.',
                   [Q(K, 'To say, as the majority does, that the resulting injuries did not “ `exist\' in the real world” is to inhabit a world I don\'t '
                         'know.', 'dissent:Kagan')],
                   answers=['letter']),
                 A('better', 'structure', 'Congress is better than courts at judging what causes harm.',
                   [Q(K, 'And as today\'s decision definitively proves, Congress is better suited than courts to determine when something causes a harm or '
                         'risk of harm in the real world.', 'dissent:Kagan')],
                   answers=['sayso', 'convenient']),
             ]),
    ],
    (None, 'Federal courts now dismiss many suits over violations that caused no concrete harm, and some move to state courts, which need not follow '
           'Article III. The rule builds on Lujan and Spokeo.', ['1991/90-1424', '2015/13-1339']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2018/17-1702'   # Manhattan Community Access Corp. v. Halleck (2019)

M['state-action'] = [MAP(
    'halleck', 'Does the First Amendment bind a private group that runs a city\'s public access TV channels?', K,
    'New York requires cable companies to set aside channels for the public. New York City chose a private nonprofit, MNN, to run them in Manhattan. '
    'Two producers said MNN suspended them because of a film critical of it. The Constitution limits the government, not private parties, so the '
    'question was whether MNN counted as the government.',
    'The Court held, 5-4, that MNN is a private actor, so the First Amendment does not limit it.',
    [
        SIDE('court', 'No: it is private, and running a forum for speech is not a government job', 'Kavanaugh, for the Court (5 Justices)',
             'Few activities belong only to the government, and hosting speech is not one of them. Being regulated or licensed by the State does not '
             'make a private group part of it.',
             [
                 A('private', 'text', 'The Free Speech Clause limits only the government.',
                   [Q(K, 'The Free Speech Clause does not prohibit private abridgment of speech.')],
                   answers=['shoes']),
                 A('forum', 'precedent', 'Opening a place for speech does not make its owner the government.',
                   [Q(K, 'Therefore, a private entity who provides a forum for speech is not transformed by that fact alone into a state actor.')],
                   answers=['ventured']),
                 A('regulated', 'precedent', 'Being regulated by the State does not make a group part of the State.',
                   [Q(K, 'Put simply, being regulated by the State does not make one a state actor.')],
                   answers=['agent']),
                 A('swath', 'consequences', 'Otherwise many private businesses would face constitutional limits.',
                   [Q(K, 'If those facts sufficed to transform a private entity into a state actor, a large swath of private entities in America would '
                         'suddenly be turned into state actors and be subject to a variety of constitutional constraints on their activities.')],
                   answers=['agent']),
                 A('sphere', 'structure', 'The line between public and private protects individual freedom.',
                   [Q(K, 'the state-action doctrine enforces a critical boundary between the government and the individual, and thereby protects a robust '
                         'sphere of individual liberty.')],
                   answers=['accountable']),
             ]),
        SIDE('dissent', 'Yes: the city handed its own duty to a private agent', 'Sotomayor, dissenting (4 Justices)',
             'The city had a right to these channels and a duty to keep them open to all. When it picked MNN to do that job, the duty came with it.',
             [
                 A('agent', 'facts', 'This was a delegation by the government, not a private business choice.',
                   [Q(K, 'the majority mistakes a case about the government choosing to hand off responsibility to an agent for a case about a private '
                         'entity that simply enters a marketplace.', 'dissent:Sotomayor')],
                   answers=['regulated', 'swath']),
                 A('ventured', 'facts', 'MNN did not open its own forum; the city chose it.',
                   [Q(K, 'MNN is not a private entity that simply ventured into the marketplace.', 'dissent:Sotomayor')],
                   answers=['forum']),
                 A('shoes', 'precedent', 'A group using government power stands in the government\'s place.',
                   [Q(K, 'But as long as MNN continues to wield the power it was given by the government, it stands in the government’s shoes and must abide '
                         'by the First Amendment like any other government actor.', 'dissent:Sotomayor')],
                   answers=['private']),
                 A('accountable', 'consequences', 'Governments should not escape the Constitution by hiring someone else.',
                   [Q(K, 'private actors who have been delegated constitutional responsibilities like this one should be accountable to the Constitution’s '
                         'demands.', 'dissent:Sotomayor')],
                   answers=['sphere']),
             ]),
    ],
    (None, 'In 2024 the Court turned to officials who block people on their personal social media pages. It is state action only if the official had '
           'authority to speak for the government and used it in the post (Lindke v. Freed).', ['2023/22-611']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2007/06-1195'   # Boumediene v. Bush (2008)

M['federal-jurisdiction'] = [MAP(
    'boumediene', 'Can prisoners held at Guantanamo Bay ask a federal court for habeas corpus?', K,
    'Lakhdar Boumediene and others were seized abroad and held for years at the U.S. naval base at Guantanamo Bay, Cuba. Congress took away the federal '
    'courts\' power to hear their habeas petitions and gave them a limited review instead. The Constitution lets Congress suspend habeas only in '
    'cases of rebellion or invasion.',
    'The Court held, 5-4, that the constitutional right to habeas corpus reaches Guantanamo and that the review Congress provided was not an adequate '
    'substitute.',
    [
        SIDE('court', 'Yes: the government can\'t choose where the Constitution applies', 'Kennedy, for the Court (5 Justices); Souter, concurring',
             'The United States has complete control over Guantanamo, whatever the lease with Cuba says. Habeas is a basic check on the power to jail, '
             'and these men had waited six years.',
             [
                 A('switch', 'structure', 'The political branches can\'t turn the Constitution on and off.',
                   [Q(K, 'To hold the political branches have the power to switch the Constitution on or off at will is quite another.')],
                   answers=['abroad']),
                 A('safeguard', 'history', 'Habeas was one of the few rights in the original Constitution.',
                   [Q(K, 'protection for the privilege of habeas corpus was one of the few safeguards of liberty specified in a Constitution that, at the '
                         'outset, had no Bill of Rights.')],
                   answers=['never-run']),
                 A('delay', 'facts', 'The prisoners had waited too long already.',
                   [Q(K, 'the costs of delay can no longer be borne by those who are held in custody.')],
                   answers=['generous', 'exhaust']),
                 A('survive', 'consequences', 'The Constitution is made to last through hard times.',
                   [Q(K, 'The laws and Constitution are designed to survive, and remain in force, in extraordinary times.')],
                   answers=['killed']),
             ]),
        SIDE('roberts', 'No need to decide: the process they had was fair', 'Roberts, dissenting (4 Justices)',
             'Congress and the President had set up hearings with review by a federal court. The Court should have let that system work before striking '
             'it down.',
             [
                 A('generous', 'facts', 'No enemy prisoners had ever been given more protection.',
                   [Q(K, 'Today the Court strikes down as inadequate the most generous set of procedural protections ever afforded aliens detained by this '
                         'country as enemy combatants.', 'dissent:Roberts')],
                   answers=['delay']),
                 A('exhaust', 'structure', 'The Court acted before anyone had used the system Congress created.',
                   [Q(K, 'without explaining how the statute fails to vindicate those rights, and before a single petitioner has exhausted the procedures '
                         'under the law.', 'dissent:Roberts')],
                   answers=['delay']),
             ]),
        SIDE('scalia', 'No: habeas has never reached foreigners held abroad', 'Scalia, dissenting (4 Justices)',
             'History shows no case of the writ running to aliens held outside the country. The Court is taking a wartime decision away from the '
             'elected branches.',
             [
                 A('never-run', 'history', 'The writ never covered foreigners held abroad.',
                   [Q(K, 'The writ of habeas corpus does not, and never has, run in favor of aliens abroad; the Suspension Clause thus has no application, and '
                         'the Court’s intervention in this military matter is entirely ultra vires.', 'dissent:Scalia')],
                   answers=['safeguard']),
                 A('abroad', 'precedent', 'The old rule was clear, and the new test is not.',
                   [Q(K, 'The rule that aliens abroad are not constitutionally entitled to habeas corpus has not proved unworkable in practice; if anything, '
                         'it is the Court’s “functional” test that does not (and never will) provide clear guidance for the future.', 'dissent:Scalia')],
                   answers=['switch']),
                 A('killed', 'consequences', 'The decision will cost lives.',
                   [Q(K, 'It will almost certainly cause more Americans to be killed.', 'dissent:Scalia')],
                   answers=['survive']),
             ]),
    ],
    (None, 'The Court has not extended the ruling to other places. In 2020 it held that a person stopped just inside the border has no constitutional right '
           'to use habeas to seek another chance at asylum (Thuraissigiam).', ['2019/19-161']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2025/25-332'   # Trump v. Slaughter (2026)

M['appointments-removal'] = [MAP(
    'slaughter', 'Can Congress protect the heads of an independent agency from being fired by the President?', K,
    'President Trump removed Rebecca Slaughter from the Federal Trade Commission without claiming any of the causes the law requires. In Humphrey\'s '
    'Executor (1935), the Court had upheld that same protection for the same agency. Congress had since built many other agencies on that model.',
    'The Court held, 6-3, that the protection violates the separation of powers, and overruled what was left of Humphrey\'s Executor.',
    [
        SIDE('court', 'No: those who use the President\'s power answer to the President', 'Roberts, for the Court (6 Justices)',
             'The Constitution gives the executive power to one President. The Commission uses that power, so its members must be removable by the person '
             'the voters hold responsible.',
             [
                 A('power', 'text', 'Commissioners use the President\'s power, not their own.',
                   [Q(K, 'The answer, then as now, is that these officers exercise the President\'s power, not their own, and thus must be responsible to '
                         'him.')],
                   answers=['nothing-text', 'license']),
                 A('settle', 'history', 'Text, history and structure all point the same way.',
                   [Q(K, 'What text, history, and structure settle, our precedent confirms—the President may remove his subordinates at will.')],
                   answers=['english', 'nothing-text']),
                 A('adverse', 'structure', 'Long practice can\'t hand one branch another\'s power.',
                   [Q(K, 'No branch may rely on adverse possession to claim power that the Constitution vests elsewhere.')],
                   answers=['centuries']),
                 A('ftc', 'facts', 'The Commission plainly uses executive power today.',
                   [Q(K, 'The FTC unquestionably exercises executive power, and must therefore be controlled by the Chief Executive, in whom such power is '
                         'vested.')]),
                 A('reliance', 'precedent', 'Congress\'s reliance on a mistake does not count for much.',
                   [Q(K, 'Congress may well have relied on Humphrey\'s in taking more power for itself, but that is hardly one of the “legitimate” reliance '
                         'interests that our precedents contemplate.')],
                   answers=['relied']),
             ]),
        SIDE('gorsuch', 'No, and the agencies\' other powers are now in question', 'Gorsuch, concurring',
             'Independent agencies also make rules and decide cases. With the President now in control of them, the Court should enforce the limits on '
             'handing those powers to agencies.',
             [
                 A('forward', 'consequences', 'Either Presidents hold all these powers, or courts must limit them.',
                   [Q(K, 'Now, we face only two ways forward: Let Presidents exercise all those powers or begin subjecting them to the Constitution\'s '
                         'constraints.', 'concurrence:Gorsuch')],
                   answers=['balance']),
             ]),
        SIDE('dissent', 'Yes: Congress may keep some decisions out of partisan politics', 'Sotomayor, dissenting (3 Justices)',
             'The Constitution says nothing about removing officers, except by impeachment. Congress and Presidents have built independent agencies for '
             'more than a century, and the Court had approved.',
             [
                 A('nothing-text', 'text', 'The words of the Constitution give no unlimited power to fire.',
                   [Q(K, 'In sum, nothing in the text of the Constitution, as understood at the time of the founding by those who ratified it, suggests the '
                         'illimitable removal power the Court today endorses.', 'dissent:Sotomayor')],
                   answers=['power', 'settle']),
                 A('english', 'history', 'Not even the English king had this power.',
                   [Q(K, 'The powers held by the English Crown and state governors before ratification did not include a removal power that the legislature '
                         'could not modify.', 'dissent:Sotomayor')],
                   answers=['settle']),
                 A('centuries', 'history', 'The decision discards centuries of practice.',
                   [Q(K, 'Today, this Court undoes centuries of political practice and concludes that all three branches of Government have been acting in open '
                         'defiance of the Constitution all this time.', 'dissent:Sotomayor')],
                   answers=['adverse']),
                 A('license', 'structure', 'A duty to carry out the laws is not a license to ignore them.',
                   [Q(K, 'Nor does the Take Care Clause serve as a plausible source for the expansive removal power the majority posits.',
                      'dissent:Sotomayor')],
                   answers=['power']),
                 A('relied', 'precedent', 'The Court passed over how much has been built on Humphrey\'s.',
                   [Q(K, 'Begin with a consideration the majority all but ignores: the tremendous reliance interests engendered by Humphrey\'s.',
                      'dissent:Sotomayor')],
                   answers=['reliance']),
                 A('balance', 'consequences', 'The President comes out with far more power than before.',
                   [Q(K, 'The result is a President who emerges with far greater power than ever before.', 'dissent:Sotomayor')],
                   answers=['power', 'forward']),
             ]),
    ],
    (None, 'The decision reaches many other agencies built on the same model. The Court left open the possibility that a few bodies with a special '
           'history, such as the Federal Reserve, are different.', []))]

# ---------------------------------------------------------------------------------------------------------------
K = '2021/20-1530'   # West Virginia v. EPA (2022)

M['administrative-state'] = [MAP(
    'west-virginia', 'Can an agency make a decision of great national importance without clear permission from Congress?', K,
    'The Clean Air Act tells the Environmental Protection Agency to set limits using the "best system of emission reduction". In 2015 the EPA read that '
    'to include moving the country from coal toward gas, wind and solar power. That plan never took effect, but the States that challenged it wanted '
    'a ruling on the EPA\'s authority.',
    'The Court held, 6-3, that the Act does not give the EPA that power. For the first time it relied by name on the "major questions doctrine", which '
    'asks for clear permission from Congress in extraordinary cases.',
    [
        SIDE('court', 'No: Congress has to say so clearly', 'Roberts, for the Court (6 Justices)',
             'Agencies have only the power Congress gives them. When one finds a huge new power in an old and rarely used part of a law, courts should '
             'doubt that Congress meant it.',
             [
                 A('clear', 'precedent', 'In extraordinary cases, the agency must show clear permission.',
                   [Q(K, 'The agency instead must point to “clear congressional authorization” for the power it claims.')],
                   answers=['canon', 'broad']),
                 A('enabling', 'structure', 'Agencies can\'t add to the law that created them.',
                   [Q(K, 'Agencies have only those powers given to them by Congress, and “enabling legislation” is generally not an “open book to which the '
                         'agency [may] add pages and change the plot line.”')],
                   answers=['knows']),
                 A('unheralded', 'history', 'The EPA had found a sweeping new power in an old law.',
                   [Q(K, 'In arguing that Section 111(d) empowers it to substantially restructure the American energy market, EPA “claim[ed] to discover in a '
                         'long-extant statute an unheralded power” representing a “transformative expansion in [its] regulatory authority.”')],
                   answers=['lane']),
                 A('vague', 'text', 'The words "best system" are too vague for so large a power.',
                   [Q(K, 'Such a vague statutory grant is not close to the sort of clear authorization required by our precedents.')],
                   answers=['broad']),
             ]),
        SIDE('gorsuch', 'No: the Constitution gives lawmaking to Congress alone', 'Gorsuch, concurring (2 Justices)',
             'Making law is supposed to be hard and to be done by elected representatives. Asking for a clear statement keeps agencies from doing it '
             'instead.',
             [
                 A('hard', 'structure', 'The Framers made lawmaking difficult on purpose.',
                   [Q(K, 'As a result, the framers deliberately sought to make lawmaking difficult by insisting that two houses of Congress must agree to any '
                         'new law and the President must concur or a legislative supermajority must override his veto.', 'concurrence:Gorsuch')],
                   answers=['knows']),
                 A('officials', 'consequences', 'Otherwise laws would follow the will of whoever holds office.',
                   [Q(K, 'Legislation would risk becoming nothing more than the will of the current President, or, worse yet, the will of unelected officials '
                         'barely responsive to him.', 'concurrence:Gorsuch')],
                   answers=['appoints']),
             ]),
        SIDE('dissent', 'Yes: Congress used broad words on purpose', 'Kagan, dissenting (3 Justices)',
             'Congress told an expert agency to find the best system for problems it could not foresee. The Court invented a special rule to get around '
             'those words and put itself in charge.',
             [
                 A('broad', 'text', 'A broad term is not a vague one.',
                   [Q(K, 'And contra the majority, a broad term is not the same thing as a “vague” one.', 'dissent:Kagan')],
                   answers=['vague', 'clear']),
                 A('canon', 'precedent', 'The major questions rule lets judges ignore the text when they dislike the result.',
                   [Q(K, 'When that method would frustrate broader goals, special canons like the “major questions doctrine” magically appear as '
                         'get-out-of-text-free cards.', 'dissent:Kagan')],
                   answers=['clear']),
                 A('knows', 'structure', 'Congress gives experts room because it can\'t foresee everything.',
                   [Q(K, 'Congress knows what it doesn\'t and can\'t know when it drafts a statute; and Congress therefore gives an expert agency the power to '
                         'address issues—even significant ones—as and when they arise.', 'dissent:Kagan')],
                   answers=['enabling', 'hard']),
                 A('lane', 'facts', 'Earlier cases involved agencies outside their field; this one was within it.',
                   [Q(K, 'First, an agency was operating far outside its traditional lane, so that it had no viable claim of expertise or experience.',
                      'dissent:Kagan')],
                   answers=['unheralded']),
                 A('appoints', 'consequences', 'The Court made itself the one to decide climate policy.',
                   [Q(K, 'The Court appoints itself—instead of Congress or the expert agency—the decision-maker on climate policy.', 'dissent:Kagan')],
                   answers=['officials']),
             ]),
    ],
    (None, 'The Court used the same doctrine to strike down student loan forgiveness in 2023 (Biden v. Nebraska). In 2025 it upheld a program that lets the '
           'FCC set phone fees, showing that broad grants of power to agencies can still survive.', ['2022/22-506', '2024/24-354']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2023/22-451'   # Loper Bright Enterprises v. Raimondo (2024)

M['chevron'] = [MAP(
    'loper-bright', 'When a law is unclear, should courts accept the agency\'s reasonable reading of it?', K,
    'Fishing companies challenged a federal rule that made them pay for observers on their boats. Lower courts upheld it under Chevron (1984), which '
    'told courts to defer to an agency\'s reasonable reading of an unclear law. The companies asked the Court to overrule Chevron.',
    'The Court overruled Chevron, 6-3 (6-2 in one of the two cases, where Justice Jackson did not take part). Courts must use their own judgment about '
    'what a law means, though an agency\'s view may still help persuade them.',
    [
        SIDE('court', 'No: saying what the law means is the judge\'s job', 'Roberts, for the Court (6 Justices)',
             'The Administrative Procedure Act tells courts to decide questions of law for themselves. An unclear law is not a silent gift of power to an '
             'agency.',
             [
                 A('apa', 'text', 'The Act that governs agencies leaves legal questions to courts.',
                   [Q(K, 'But courts need not and under the APA may not defer to an agency interpretation of the law simply because a statute is ambiguous.')],
                   answers=['no-resolve']),
                 A('best', 'structure', 'Every law has a best reading, and courts must find it.',
                   [Q(K, 'Courts instead understand that such statutes, no matter how impenetrable, do— in fact, must—have a single, best meaning.')],
                   answers=['gaps']),
                 A('competence', 'structure', 'Agencies are not experts in reading laws.',
                   [Q(K, 'Perhaps most fundamentally, Chevron\'s presumption is misguided because agencies have no special competence in resolving statutory '
                         'ambiguities.')],
                   answers=['expertise']),
                 A('era', 'history', 'Nothing like Chevron existed when Congress passed the Act.',
                   [Q(K, 'Nothing in the New Deal era or before it thus resembled the deference rule the Court would begin applying decades later to all '
                         'varieties of agency interpretations of statutes.')],
                   answers=['no-resolve']),
                 A('change', 'consequences', 'Chevron let agencies keep changing what the law meant.',
                   [Q(K, 'Chevron thus allows agencies to change course even when Congress has given them no power to do so.')],
                   answers=['precedent']),
             ]),
        SIDE('thomas', 'No: deference also violates the Constitution', 'Thomas, concurring',
             'Deference takes judicial power from judges and gives agencies power that Article II does not allow. Congress could not bring it back.',
             [
                 A('hands', 'structure', 'Deference stops judges from checking the executive branch.',
                   [Q(K, 'By tying a judge\'s hands, Chevron prevents the Judiciary from serving as a constitutional check on the Executive.',
                      'concurrence:Thomas')],
                   answers=['accountable']),
             ]),
        SIDE('dissent', 'Yes: Congress would rather have experts fill the gaps', 'Kagan, dissenting (3 Justices)',
             'Laws always leave gaps, and many turn on science or policy. Agencies know those fields and answer to an elected President; courts do '
             'neither. Forty years of law rested on Chevron.',
             [
                 A('expertise', 'structure', 'Agencies know the subject; judges do not.',
                   [Q(K, 'Agencies have expertise in those areas; courts do not.', 'dissent:Kagan')],
                   answers=['competence']),
                 A('gaps', 'text', 'Congress knows its laws leave gaps that someone must fill.',
                   [Q(K, 'It knows that those statutes will inevitably contain ambiguities that some other actor will have to resolve, and gaps that some '
                         'other actor will have to fill.', 'dissent:Kagan')],
                   answers=['best']),
                 A('no-resolve', 'text', 'The Administrative Procedure Act does not settle the question.',
                   [Q(K, 'That text, contra the majority, “does not resolve the Chevron question.”', 'dissent:Kagan')],
                   answers=['apa', 'era']),
                 A('accountable', 'structure', 'Agencies answer to voters through the President; courts do not.',
                   [Q(K, 'Agencies report to a President, who in turn answers to the public for his policy calls; courts have no such accountability and no '
                         'proper basis for making policy.', 'dissent:Kagan')],
                   answers=['hands']),
                 A('precedent', 'precedent', 'Chevron deserved extra respect as a precedent that Congress could have changed.',
                   [Q(K, 'In fact, Chevron is entitled to the supercharged version of that doctrine because Congress could always overrule the decision, and '
                         'because so many governmental and private actors have relied on it for so long.', 'dissent:Kagan')],
                   answers=['change']),
             ]),
    ],
    ('loper', 'Courts now decide unclear laws for themselves. An agency\'s view still counts for its power to persuade, and Congress can still give an agency '
              'room to choose, in which case courts check that it stayed within bounds.'))]

# ---------------------------------------------------------------------------------------------------------------
K = '2003/03-6696'   # Hamdi v. Rumsfeld (2004)

M['war-foreign-affairs'] = [MAP(
    'hamdi', 'Can the President hold an American citizen as an enemy fighter without a trial?', K,
    'Yaser Hamdi, an American citizen, was captured in Afghanistan in 2001 and held in Navy jails in the United States with no charges. The government '
    'relied on a short written statement by a Defense Department official and said courts should ask for nothing more. After the September 11 '
    'attacks, Congress had authorized "all necessary and appropriate force".',
    'There was no majority opinion. Eight Justices rejected the government\'s claim that it could hold Hamdi on its own word. The controlling '
    'opinion, for four Justices, let the detention stand only if he had a fair chance to dispute the facts.',
    [
        SIDE('plurality', 'Yes, but only with a fair hearing', 'O\'Connor, for a plurality (4 Justices)',
             'Congress\'s authorization of force includes holding enemy fighters during the conflict. A citizen still has due process rights: notice of the '
             'facts and a chance to answer them before someone neutral.',
             [
                 A('blank', 'structure', 'War does not give the President unlimited power over citizens.',
                   [Q(K, 'We have long since made clear that a state of war is not a blank check for the President when it comes to the rights of the Nation’s '
                         'citizens.', 'plurality:O’Connor')],
                   answers=['second-guess']),
                 A('force', 'text', 'Authorizing force includes holding those captured in the fight.',
                   [Q(K, 'In light of these principles, it is of no moment that the AUMF does not use specific language of detention.',
                      'plurality:O’Connor')],
                   answers=['suspension', 'clearly']),
                 A('notice', 'precedent', 'Due process requires notice and a fair chance to respond.',
                   [Q(K, 'We therefore hold that a citizen-detainee seeking to challenge his classification as an enemy combatant must receive notice of the '
                         'factual basis for his classification, and a fair opportunity to rebut the Government’s factual assertions before a neutral '
                         'decisionmaker.', 'plurality:O’Connor')],
                   answers=['second-guess', 'expedient']),
             ]),
        SIDE('souter', 'No: Congress never clearly allowed it', 'Souter, joined by Ginsburg',
             'A federal law bars holding citizens without an act of Congress, and a general authorization of force is not enough. They joined the '
             'plurality\'s order so that there would be a result.',
             [
                 A('clearly', 'text', 'Congress would have wanted a clear reason for holding a citizen at home.',
                   [Q(K, 'It is very difficult to believe that the same Congress that carefully circumscribed Executive power over alien terrorists on home '
                         'soil would not have meant to require the Government to justify clearly its detention of an American citizen held on home soil '
                         'incommunicado.', 'judgment:Souter')],
                   answers=['force']),
             ]),
        SIDE('scalia', 'No: charge him or suspend habeas corpus', 'Scalia, dissenting, joined by Stevens',
             'The Constitution leaves two choices for a citizen accused of helping the enemy: a criminal trial, or a suspension of habeas by Congress. The '
             'plurality made up a third.',
             [
                 A('core', 'history', 'Freedom from jail on the executive\'s word is the core of liberty.',
                   [Q(K, 'The very core of liberty secured by our Anglo-Saxon system of separated powers has been freedom from indefinite imprisonment at the '
                         'will of the Executive.', 'dissent:Scalia')],
                   answers=['second-guess']),
                 A('suspension', 'text', 'Without a suspension of habeas, there must be charges.',
                   [Q(K, 'Absent suspension, however, the Executive’s assertion of military exigency has not been thought sufficient to permit detention '
                         'without charge.', 'dissent:Scalia')],
                   answers=['force', 'choose']),
                 A('silence', 'structure', 'The Constitution was written with war in mind.',
                   [Q(K, 'Whatever the general merits of the view that war silences law or modulates its voice, that view has no place in the interpretation and '
                         'application of a Constitution designed precisely to confront war and, in a manner that accords with democratic principles, to '
                         'accommodate it.', 'dissent:Scalia')],
                   answers=['second-guess']),
             ]),
        SIDE('thomas', 'Yes: courts should not second-guess the President in war', 'Thomas, dissenting',
             'Holding enemy fighters is part of waging war. Judges lack the information and skill to review those decisions.',
             [
                 A('second-guess', 'structure', 'War decisions belong to the political branches.',
                   [Q(K, 'This detention falls squarely within the Federal Government’s war powers, and we lack the expertise and capacity to second-guess that '
                         'decision.', 'dissent:Thomas')],
                   answers=['blank', 'core', 'silence']),
                 A('choose', 'precedent', 'The government is not limited to a trial or a suspension.',
                   [Q(K, 'I therefore cannot agree with Justice Scalia’s conclusion that the Government must choose between using standard criminal processes and '
                         'suspending the writ.', 'dissent:Thomas')],
                   answers=['suspension']),
                 A('expedient', 'consequences', 'The same reasoning would call for hearings in many other military actions.',
                   [Q(K, 'I see no principled distinction between the military operation the plurality condemns today (the holding of an enemy combatant based on '
                         'the process given Hamdi) from a variety of other military operations.', 'dissent:Thomas')],
                   answers=['notice']),
             ]),
    ],
    (None, 'The government released Hamdi to Saudi Arabia months later and never charged him. In 2006 the Court struck down the military commissions set up '
           'for Guantanamo prisoners (Hamdan), and in 2008 it gave those prisoners access to habeas corpus (Boumediene).',
     ['2005/05-184', '2007/06-1195']))]
