"""Argument maps: religion and speech. See scripts/argument_maps.py for the format. (Campaign finance is in rights.py.)"""
from argmaps.parts import Q, A, SIDE, MAP

M = {}

# ---------------------------------------------------------------------------------------------------------------
K = '1989/88-1213'   # Employment Division v. Smith (1990)

M['free-exercise'] = [MAP(
    'smith', 'Must the government excuse religious believers from a law that applies to everyone?', K,
    'Alfred Smith and Galen Black were fired from a drug rehabilitation center for taking peyote at a ceremony of the Native '
    'American Church, and Oregon denied them unemployment benefits. Oregon made peyote a crime for everyone, with no exception '
    'for worship. Earlier cases had asked the government for a compelling reason before it burdened religious practice.',
    'The Court held, 6-3, that Oregon could deny the benefits. Five Justices went further and held that a neutral law that '
    'applies to everyone needs no special justification when it burdens religion. Justice O\'Connor agreed with the result but not '
    'with that rule.',
    [
        SIDE('court', 'No: a neutral law for everyone binds believers too', 'Scalia, for the Court (5 Justices)',
             'The clause forbids laws aimed at religion. It does not let each person\'s faith decide which general laws apply. '
             'Exemptions are for legislatures to grant.',
             [
                 A('object', 'text', 'A law does not "prohibit" religious exercise when the burden is only a side effect of a general rule.',
                   [Q(K, 'It is a permissible reading of the text, in the one case as in the other, to say that if prohibiting the '
                         'exercise of religion (or burdening the activity of printing) is not the object of the tax but merely the '
                         'incidental effect of a generally applicable and otherwise valid provision, the First Amendment has not been '
                         'offended.')],
                   answers=['conduct']),
                 A('never', 'precedent', 'The Court had never excused anyone from a valid criminal law on religious grounds alone.',
                   [Q(K, 'We have never held that an individual\'s religious beliefs excuse him from compliance with an otherwise valid '
                         'law prohibiting conduct that the State is free to regulate.')],
                   answers=['settled']),
                 A('central', 'structure', 'Judges can\'t weigh how important a practice is to someone\'s faith.',
                   [Q(K, 'As we reaffirmed only last Term, "[i]t is not within the judicial ken to question the centrality of '
                         'particular beliefs or practices to a faith, or the validity of particular litigants\' interpretations of '
                         'those creeds."')],
                   answers=['conduct']),
                 A('anarchy', 'consequences', 'Testing every law against every belief would invite endless exceptions.',
                   [Q(K, 'Any society adopting such a system would be courting anarchy, but that danger increases in direct proportion '
                         'to the society\'s diversity of religious beliefs, and its determination to coerce or suppress none of them.')],
                   answers=['narrow']),
                 A('politics', 'structure', 'Small faiths may fare worse in politics, but that is better than each conscience being its own law.',
                   [Q(K, 'It may fairly be said that leaving accommodation to the political process will place at a relative disadvantage '
                         'those religious practices that are not widely engaged in; but that unavoidable consequence of democratic '
                         'government must be preferred to a system in which each conscience is a law unto itself or in which judges weigh '
                         'the social importance of all laws against the centrality of all religious beliefs.')],
                   answers=['minority', 'luxury']),
             ]),
        SIDE('oconnor', 'Only with a compelling reason, which Oregon had', 'O\'Connor, concurring in the judgment; Brennan, Marshall and Blackmun joined the parts on the test',
             'The compelling interest test is the settled rule and it works. Applying it here, Oregon wins, because a uniform ban on '
             'a dangerous drug is essential.',
             [
                 A('conduct', 'text', 'The clause protects religious conduct, not only belief.',
                   [Q(K, 'Because the First Amendment does not distinguish between religious belief and religious conduct, conduct '
                         'motivated by sincere religious belief, like the belief itself, must be at least presumptively protected by the '
                         'Free Exercise Clause.', 'judgment:O\'Connor')],
                   answers=['object']),
                 A('settled', 'precedent', 'The Court had been applying this test all along.',
                   [Q(K, 'The Court today gives no convincing reason to depart from settled First Amendment jurisprudence.', 'judgment:O\'Connor')],
                   answers=['never']),
                 A('minority', 'history', 'The clause was written for faiths the majority does not share.',
                   [Q(K, 'In my view, however, the First Amendment was enacted precisely to protect the rights of those whose religious '
                         'practices are not shared by the majority and may be viewed with hostility.', 'judgment:O\'Connor')],
                   answers=['politics']),
             ]),
        SIDE('dissent', 'Yes: Oregon had no good reason to refuse an exception', 'Blackmun, dissenting (3 Justices)',
             'The right comparison is not the whole war on drugs against one ceremony. It is Oregon\'s interest in refusing one narrow '
             'exception, and Oregon had never even prosecuted worshippers.',
             [
                 A('narrow', 'precedent', 'The interest to weigh is the State\'s interest in refusing this one exception.',
                   [Q(K, 'that must be weighed against respondents\' claim, but the State\'s narrow interest in refusing to make an exception for the religious, '
                         'ceremonial use of peyote.', 'dissent:Blackmun')],
                   answers=['anarchy']),
                 A('symbolic', 'facts', 'Oregon never enforced the ban against worshippers, so its interest was only symbolic.',
                   [Q(K, 'The State\'s asserted interest thus amounts only to the symbolic preservation of an unenforced prohibition.',
                      'dissent:Blackmun')]),
                 A('traffic', 'facts', 'Ceremonial peyote has nothing to do with the drug trade.',
                   [Q(K, 'Peyote simply is not a popular drug; its distribution for use in religious rituals has nothing to do with the '
                         'vast and violent traffic in illegal narcotics that plagues this country.', 'dissent:Blackmun')]),
                 A('luxury', 'history', 'The Founders did not see religious intolerance as an unavoidable cost of democracy.',
                   [Q(K, 'I do not believe the Founders thought their dearly bought freedom from religious persecution a "luxury," but an '
                         'essential element of liberty-and they could not have thought religious intolerance "unavoidable," for they '
                         'drafted the Religion Clauses precisely in order to avoid that intolerance.', 'dissent:Blackmun')],
                   answers=['politics']),
             ]),
    ],
    ('fulton', 'Congress answered with the Religious Freedom Restoration Act of 1993, which brings back the compelling interest test '
               'for federal law. The Court has kept Smith but narrowed it: a law that allows other exceptions, or singles religion '
               'out, still gets strict scrutiny.', ['1992/91-948', '2020/19-123']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2021/21-418'   # Kennedy v. Bremerton School District (2022)

M['establishment'] = [MAP(
    'kennedy', 'May a public school stop a coach from praying on the field after games?', K,
    'Joseph Kennedy, a high school football coach in Bremerton, Washington, knelt at midfield to pray after games, at times with '
    'players around him. The district told him to stop, worried that it would seem to endorse religion, and put him on leave '
    'when he went on. He sued under the Free Exercise and Free Speech Clauses.',
    'The Court held, 6-3, that the district violated the coach\'s rights and that the Establishment Clause did not require it to '
    'stop him. It said courts should read that clause by history, not by the Lemon and endorsement tests.',
    [
        SIDE('court', 'No: it was his own prayer, and allowing it establishes nothing', 'Gorsuch, for the Court (6 Justices)',
             'The coach prayed quietly, in his own time, as other staff made calls or greeted friends. Letting him do so is not '
             'establishing a religion, so fear of the Establishment Clause can\'t justify punishing him.',
             [
                 A('together', 'text', 'The First Amendment\'s clauses work together; one does not cancel another.',
                   [Q(K, 'A natural reading of that sentence would seem to suggest the Clauses have “complementary” purposes, not warring '
                         'ones where one Clause is always sure to prevail over the others.')],
                   answers=['tension']),
                 A('history', 'history', 'The Establishment Clause is read by historical practice, not by the Lemon test.',
                   [Q(K, 'In place of Lemon and the endorsement test, this Court has instructed that the Establishment Clause must be '
                         'interpreted by “ ‘reference to historical practices and understandings.’ ”')],
                   answers=['lemon', 'vague']),
                 A('quiet', 'facts', 'The prayers at issue were quiet and apart from the students.',
                   [Q(K, 'The District disciplined him only for his decision to persist in praying quietly without his players after '
                         'three games in October 2015.')],
                   answers=['misread']),
                 A('second', 'precedent', 'Teachers keep their speech rights at school, and religious speech is no less protected.',
                   [Q(K, 'To hold differently would be to treat religious expression as second-class speech and eviscerate this Court\'s '
                         'repeated promise that teachers do not “shed their constitutional rights to freedom of speech or expression at the '
                         'schoolhouse gate.”')]),
                 A('phantom', 'consequences', 'A feared violation is no excuse for a real one.',
                   [Q(K, 'And in no world may a government entity\'s concerns about phantom constitutional violations justify actual '
                         'violations of an individual\'s First Amendment rights.')],
                   answers=['pressure']),
                 A('respect', 'consequences', 'A free society lives with public expressions of faith.',
                   [Q(K, 'Respect for religious expressions is indispensable to life in a free and diverse Republic—whether those '
                         'expressions take place in a sanctuary or on a field, and whether they manifest through the spoken word or a '
                         'bowed head.')],
                   answers=['backstop']),
             ]),
        SIDE('dissent', 'Yes: a school official\'s public prayer at a school event', 'Sotomayor, dissenting (3 Justices)',
             'The coach led prayers at the center of school events for years and invited others to join. Schools must protect students, '
             'who feel pressure to please a coach, from prayer led by officials.',
             [
                 A('misread', 'facts', 'The prayers were neither private nor quiet.',
                   [Q(K, 'To the degree the Court portrays petitioner Joseph Kennedy\'s prayers as private and quiet, it misconstrues the '
                         'facts.', 'dissent:Sotomayor')],
                   answers=['quiet']),
                 A('pressure', 'facts', 'Some players joined because they felt they had to.',
                   [Q(K, 'The District Court found, in the evidentiary record, that some students reported joining Kennedy\'s prayer because '
                         'they felt social pressure to follow their coach and teammates.', 'dissent:Sotomayor')],
                   answers=['phantom']),
                 A('lemon', 'precedent', 'The Court threw out a long-standing test while claiming nothing had changed.',
                   [Q(K, 'The Court relies on an assortment of pluralities, concurrences, and dissents by Members of the current majority to '
                         'effect fundamental changes in this Court\'s Religion Clauses jurisprudence, all the while proclaiming that nothing '
                         'has changed at all.', 'dissent:Sotomayor')],
                   answers=['history']),
                 A('vague', 'structure', 'A history-only test tells schools and courts very little.',
                   [Q(K, 'The Court reserves any meaningful explanation of its history-and-tradition test for another day, content for now to '
                         'disguise it as established law and move on.', 'dissent:Sotomayor')],
                   answers=['history']),
                 A('tension', 'text', 'When the two religion clauses pull apart, courts must face the tension.',
                   [Q(K, 'The proper response where tension arises between the two Clauses is not to ignore it, which effectively silently '
                         'elevates one party\'s right above others.', 'dissent:Sotomayor')],
                   answers=['together']),
                 A('backstop', 'consequences', 'Official prayer puts students\' own religious freedom at risk.',
                   [Q(K, 'Official-led prayer strikes at the core of our constitutional protections for the religious liberty of students and '
                         'their parents, as embodied in both the Establishment Clause and the Free Exercise Clause of the First Amendment.',
                      'dissent:Sotomayor')],
                   answers=['respect']),
             ]),
    ],
    ('history', 'Courts now look to historical practices and understandings in place of the Lemon test. How closely a modern practice '
                'must match an old one is still being worked out in the lower courts.'))]

# ---------------------------------------------------------------------------------------------------------------
K = '1988/88-155'   # Texas v. Johnson (1989)

M['free-speech'] = [MAP(
    'johnson', 'Can a State make it a crime to burn the American flag in protest?', K,
    'Gregory Lee Johnson burned a flag outside the 1984 Republican National Convention in Dallas while protesters chanted. No one '
    'was hurt. Texas convicted him of desecrating a venerated object and sentenced him to a year in prison.',
    'The Court held, 5-4, that the conviction violated the First Amendment. The vote did not follow the usual lines: Justices Scalia '
    'and Kennedy joined Justice Brennan\'s opinion, and Justice Stevens dissented.',
    [
        SIDE('court', 'No: the government can\'t punish an idea because it offends', 'Brennan, for the Court (5 Justices); Kennedy, concurring',
             'Burning the flag at a political protest is expression. Texas punished it because of the message onlookers would take from '
             'it, and neither keeping the peace nor protecting the flag\'s meaning is a good enough reason.',
             [
                 A('bedrock', 'text', 'The government may not ban an idea because people find it offensive.',
                   [Q(K, 'If there is a bedrock principle underlying the First Amendment, it is that the government may not prohibit the '
                         'expression of an idea simply because society finds the idea itself offensive or disagreeable.')],
                   answers=['evil', 'unique']),
                 A('expressive', 'facts', 'The burning was plainly political expression.',
                   [Q(K, 'The expressive, overtly political nature of this conduct was both intentional and overwhelmingly apparent.')],
                   answers=['grunt']),
                 A('peace', 'facts', 'Offended onlookers are not the same as a breach of the peace.',
                   [Q(K, 'The State\'s position, therefore, amounts to a claim that an audience that takes serious offense at particular '
                         'expression is necessarily likely to disturb the peace and that the expression may be prohibited on this basis.')]),
                 A('boundaries', 'structure', 'If one symbol can be reserved for approved messages, there is no stopping point.',
                   [Q(K, 'To conclude that the government may permit designated symbols to be used to communicate only a limited set of '
                         'messages would be to enter territory having no discernible or defensible boundaries.')],
                   answers=['unique', 'monument']),
                 A('dilute', 'consequences', 'Punishing the burning weakens the freedom the flag stands for.',
                   [Q(K, 'We do not consecrate the flag by punishing its desecration, for in doing so we dilute the freedom that this '
                         'cherished emblem represents.'),
                    Q(K, 'It is poignant but fundamental that the flag protects those who hold it in contempt.', 'concurrence:Kennedy')],
                   answers=['worthy']),
             ]),
        SIDE('rehnquist', 'Yes: the flag is unlike any other symbol', 'Rehnquist, dissenting (3 Justices)',
             'Two centuries of history give the flag a unique place. Johnson could say anything he liked about the country in words; '
             'Texas ruled out only one especially provocative act.',
             [
                 A('unique', 'history', 'The flag\'s place in the nation\'s history justifies a special rule.',
                   [Q(K, 'For more than 200 years, the American flag has occupied a unique position as the symbol of our Nation, a uniqueness '
                         'that justifies a governmental prohibition against flag burning in the way respondent Johnson did here.',
                      'dissent:Rehnquist')],
                   answers=['bedrock', 'boundaries']),
                 A('grunt', 'text', 'Burning a flag provokes people; it does not express an idea.',
                   [Q(K, 'flag burning is the equivalent of an inarticulate grunt or roar that, it seems fair to say, is most likely to be '
                         'indulged in not to express any particular idea, but to antagonize others.', 'dissent:Rehnquist')],
                   answers=['expressive']),
                 A('evil', 'structure', 'Voters may outlaw conduct that most people find deeply offensive.',
                   [Q(K, 'Surely one of the high purposes of a democratic society is to legislate against conduct that is regarded as evil and '
                         'profoundly offensive to the majority of people-whether it be murder, embezzlement, pollution, or flag burning.',
                      'dissent:Rehnquist')],
                   answers=['bedrock']),
             ]),
        SIDE('stevens', 'Yes: the State was protecting a national asset, not silencing a view', 'Stevens, dissenting',
             'The flag\'s value as a symbol belongs to everyone, like a monument. A rule against damaging it applies whatever the '
             'protester wants to say.',
             [
                 A('monument', 'consequences', 'More room for expression is not worth any price.',
                   [Q(K, 'The creation of a federal right to post bulletin boards and graffiti on the Washington Monument might enlarge the '
                         'market for free expression, but at a cost I would not pay.', 'dissent:Stevens')],
                   answers=['boundaries']),
                 A('neutral', 'facts', 'The law did not depend on what Johnson was trying to say.',
                   [Q(K, 'The content of respondent\'s message has no relevance whatsoever to the case.', 'dissent:Stevens')],
                   answers=['bedrock']),
                 A('worthy', 'consequences', 'If the flag\'s ideals are worth fighting for, the flag is worth protecting.',
                   [Q(K, 'If those ideas are worth fighting for-and our history demonstrates that they are-it cannot be true that the flag that '
                         'uniquely symbolizes their power is not itself worthy of protection from unnecessary desecration.', 'dissent:Stevens')],
                   answers=['dilute']),
             ]),
    ],
    (None, 'Congress passed a federal Flag Protection Act months later, and the Court struck it down by the same 5-4 vote in 1990. '
           'Proposals to amend the Constitution have not passed Congress.', ['1989/89-1433']))]

# ---------------------------------------------------------------------------------------------------------------
K = '1940-1955/341us494'   # Dennis v. United States (1951)

M['incitement'] = [MAP(
    'dennis', 'Can people be jailed for teaching that the government should be overthrown?', K,
    'Eugene Dennis and other leaders of the Communist Party were convicted under the Smith Act of conspiring to organize a party that '
    'would teach and advocate violent overthrow of the government. No one charged them with planning any particular attack. Earlier '
    'opinions had allowed punishment only for speech that posed a "clear and present danger".',
    'The Court upheld the convictions, 6-2, with no majority opinion. Four Justices weighed how grave the danger was against how '
    'likely it was. Justices Frankfurter and Jackson each gave other reasons, and Justices Black and Douglas dissented.',
    [
        SIDE('plurality', 'Yes: the government need not wait for the revolt', 'Vinson, for a plurality (4 Justices)',
             'When the harm feared is the overthrow of the government, the danger need not be close at hand. A disciplined group ready to '
             'act when its leaders give the word is danger enough.',
             [
                 A('putsch', 'structure', 'The government need not show that the revolt was likely to succeed.',
                   [Q(K, 'We must therefore reject the contention that success or probability of success is the criterion.')],
                   answers=['no-act', 'no-evidence']),
                 A('absolutes', 'precedent', 'No legal test is absolute; the phrase has to be read in context.',
                   [Q(K, 'Nothing is more certain in modern society than the principle that there are no absolutes, that a name, a phrase, a '
                         'standard has meaning only when associated with the considerations which gave birth to the nomenclature.')],
                   answers=['repudiate']),
                 A('discussion', 'facts', 'The jury was told that study and discussion of ideas are protected.',
                   [Q(K, 'Thus, the trial judge properly charged the jury that they could not convict if they found that petitioners did “no '
                         'more than pursue peaceful studies and discussions or teaching and advocacy in the realm of ideas.”')],
                   answers=['intent']),
                 A('helpless', 'consequences', 'A government that can\'t act against preparations for revolt can\'t survive.',
                   [Q(K, 'We reject any principle of governmental helplessness in the face of preparation for revolution, which principle, '
                         'carried to its logical conclusion, must lead to anarchy.')],
                   answers=['orthodox']),
             ]),
        SIDE('defer', 'Yes: it is Congress\'s call, or simply a conspiracy', 'Frankfurter and Jackson, each concurring in the judgment',
             'Justice Frankfurter would leave the balance between speech and security to Congress. Justice Jackson would treat the case '
             'as an ordinary conspiracy, with no need to predict how dangerous the group was.',
             [
                 A('legislators', 'structure', 'Judges should not remake a policy choice that Congress made reasonably.',
                   [Q(K, 'Free-speech cases are not an exception to the principle that we are not legislators, that direct policy-making is not '
                         'our province.', 'judgment:Frankfurter')],
                   answers=['reasonable']),
                 A('forecast', 'structure', 'Courts are not able to judge how real a worldwide threat is.',
                   [Q(K, 'The judicial process simply is not adequate to a trial of such far-flung issues.', 'judgment:Jackson')],
                   answers=['no-evidence']),
                 A('gang', 'precedent', 'Conspiracy to commit a crime can be punished, whether or not it would have worked.',
                   [Q(K, 'There is no constitutional right to “gang up” on the Government.', 'judgment:Jackson')],
                   answers=['no-act']),
             ]),
        SIDE('dissent', 'No: they were punished for teaching ideas', 'Black and Douglas, each dissenting',
             'The defendants agreed to teach and publish; they did not act. There was no proof of a real and near danger, and fear of a '
             'hated group is exactly when the First Amendment matters.',
             [
                 A('no-act', 'facts', 'They were not charged with trying to overthrow anything.',
                   [Q(K, 'These petitioners were not charged with an attempt to overthrow the Government.', 'dissent:Black')],
                   answers=['putsch', 'gang']),
                 A('no-evidence', 'facts', 'Nothing in the record showed a clear and present danger.',
                   [Q(K, 'This record, however, contains no evidence whatsoever showing that the acts charged, viz., the teaching of the Soviet '
                         'theory of revolution with the hope that it will be realized, have created any clear and present danger to the Nation.',
                      'dissent:Douglas')],
                   answers=['putsch', 'forecast']),
                 A('repudiate', 'precedent', 'The convictions stand only if the clear and present danger rule is thrown out.',
                   [Q(K, 'Even on this radical assumption, the other opinions in this case show that the only way to affirm these convictions is '
                         'to repudiate directly or indirectly the established “clear and present danger” rule.', 'dissent:Black')],
                   answers=['absolutes']),
                 A('intent', 'text', 'Speech should not become a crime because of the speaker\'s purpose.',
                   [Q(K, 'That is to make freedom of speech turn not on what is said, but on the intent with which it is said.',
                      'dissent:Douglas')],
                   answers=['discussion']),
                 A('reasonable', 'structure', 'A law limiting speech needs more than being reasonable.',
                   [Q(K, 'So long as this Court exercises the power of judicial review of legislation, I cannot agree that the First Amendment '
                         'permits us to sustain laws suppressing freedom of speech and press on the basis of Congress’ or our own notions of '
                         'mere “reasonableness.”', 'dissent:Black')],
                   answers=['legislators']),
                 A('orthodox', 'consequences', 'Read this way, the First Amendment protects only views that need no protection.',
                   [Q(K, 'The Amendment as so construed is not likely to protect any but those “safe” or orthodox views which rarely need its '
                         'protection.', 'dissent:Black')],
                   answers=['helpless']),
             ]),
    ],
    ('brandenburg', 'The Court soon read the Smith Act more narrowly, in Yates. In 1969 Brandenburg replaced the Dennis approach: '
                    'advocacy can be punished only when it is meant to bring about lawless action right away and is likely to do so.',
     ['1956/6', '1968/492']))]
