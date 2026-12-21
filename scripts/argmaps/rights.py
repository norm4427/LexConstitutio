"""Argument maps: speech, religion, property, equality and due process. See scripts/argument_maps.py for the format."""
from argmaps.parts import Q, A, SIDE, MAP

M = {}

# ---------------------------------------------------------------------------------------------------------------
K = '2004/04-108'   # Kelo v. City of New London (2005)

M['takings'] = [MAP(
    'kelo', 'Can a city take homes and hand the land to private developers to revive its economy?', K,
    'New London, Connecticut, approved a plan to redevelop a waterfront neighborhood and used eminent domain against owners '
    'who would not sell, including Susette Kelo and Wilhelmina Dery, who was born in her house in 1918. No one claimed that '
    'their homes were blighted. The Fifth Amendment allows takings only "for public use".',
    'The Court held, 5-4, that economic development under a considered plan is a public use, even when private parties end up '
    'with the land. Justice O\'Connor dissented for four Justices, and Justice Thomas also wrote for himself.',
    [
        SIDE('court', 'Yes: economic development serves a public purpose', 'Stevens, for the Court (5 Justices); Kennedy, concurring',
             'For a century the Court has read "public use" to mean "public purpose" and has left the choice of purposes to '
             'legislatures. A city may not take land just to favor a private party, but New London had a comprehensive plan.',
             [
                 A('purpose', 'precedent', 'The Court long ago stopped requiring that the public itself use the land.',
                   [Q(K, 'Not only was the “use by the public” test difficult to administer (e. g., what proportion of the public '
                         'need have access to the property? at what price?), but it proved to be impractical given the diverse and '
                         'always evolving needs of society.')],
                   answers=['actual-use', 'ab-natural']),
                 A('latitude', 'structure', 'Legislatures, not courts, decide what the public needs.',
                   [Q(K, 'For more than a century, our public use jurisprudence has wisely eschewed rigid formulas and intrusive '
                         'scrutiny in favor of affording legislatures broad latitude in determining what public needs justify the '
                         'use of the takings power.')],
                   answers=['check', 'no-deference']),
                 A('no-line', 'precedent', 'Economic development can\'t be told apart from purposes the Court has already accepted.',
                   [Q(K, 'There is, moreover, no principled way of distinguishing economic development from the other public '
                         'purposes that we have recognized.')],
                   answers=['harm']),
                 A('plan', 'facts', 'This was a careful, citywide plan, not a favor to one company.',
                   [Q(K, 'Given the comprehensive character of the plan, the thorough deliberation that preceded its adoption, and '
                         'the limited scope of our review, it is appropriate for us, as it was in Berman, to resolve the challenges '
                         'of the individual owners, not on a piecemeal basis, but rather in light of the entire plan.')]),
                 A('pretext', 'structure', 'Courts can still strike down takings meant to favor a private party.',
                   [Q(K, 'A court confronted with a plausible accusation of impermissible favoritism to private parties should treat '
                         'the objection as a serious one and review the record to see if it has merit, though with the presumption '
                         'that the government’s actions were reasonable and intended to serve a public purpose.', 'concurrence:Kennedy')],
                   answers=['motel']),
                 A('states', 'consequences', 'States remain free to set stricter limits.',
                   [Q(K, 'We emphasize that nothing in our opinion precludes any State from placing further restrictions on its '
                         'exercise of the takings power.')],
                   answers=['fallout']),
             ]),
        SIDE('oconnor', 'No: any property could then be taken for a richer owner', 'O\'Connor, dissenting (4 Justices)',
             'The government may take land for roads and parks, for common carriers, or to end a harmful use. Moving ordinary '
             'property from one private owner to another because it may produce more tax revenue leaves the clause with no meaning.',
             [
                 A('delete', 'text', 'The Court\'s reading takes the words "for public use" out of the Constitution.',
                   [Q(K, 'To reason, as the Court does, that the incidental public benefits resulting from the subsequent ordinary use '
                         'of private property render economic development takings “for public use” is to wash out any distinction '
                         'between private and public use of property — and thereby effectively to delete the words “for public use” '
                         'from the Takings Clause of the Fifth Amendment.', 'dissent:O’Connor')],
                   answers=['purpose']),
                 A('check', 'structure', 'Courts have to enforce the limit, or it is no limit.',
                   [Q(K, 'An external, judicial check on how the public use requirement is interpreted, however limited, is necessary '
                         'if this constraint on government power is to retain any meaning.', 'dissent:O’Connor')],
                   answers=['latitude']),
                 A('harm', 'precedent', 'Berman and Midkiff removed a harmful use of property; there was none here.',
                   [Q(K, 'In moving away from our decisions sanctioning the condemnation of harmful property use, the Court today '
                         'significantly expands the meaning of public use.', 'dissent:O’Connor')],
                   answers=['no-line']),
                 A('motel', 'consequences', 'Nothing would stop a city from replacing any property with a more profitable one.',
                   [Q(K, 'Nothing is to prevent the State from replacing any Motel 6 with a Ritz-Carlton, any home with a shopping '
                         'mall, or any farm with a factory.', 'dissent:O’Connor')],
                   answers=['plan', 'pretext']),
                 A('fallout', 'consequences', 'The winners will be those with political influence.',
                   [Q(K, 'The beneficiaries are likely to be those citizens with disproportionate influence and power in the '
                         'political process, including large corporations and development firms.', 'dissent:O’Connor')],
                   answers=['states']),
             ]),
        SIDE('thomas', 'No: "public use" means use by the public', 'Thomas, dissenting',
             'As first understood, the clause let the government take property only if the government owns it or the public has a '
             'right to use it. The Court\'s "public purpose" cases should be reconsidered.',
             [
                 A('actual-use', 'text', 'The natural reading of the clause requires that the public have a right to use the property.',
                   [Q(K, 'The most natural reading of the Clause is that it allows the government to take property only if the '
                         'government owns, or the public has a legal right to use, the property, as opposed to taking it for any '
                         'public purpose or necessity whatsoever.', 'dissent:Thomas')],
                   answers=['purpose']),
                 A('ab-natural', 'history', 'The Framers saw property as a natural right that government may not hand from one person to another.',
                   [Q(K, 'The Public Use Clause, in short, embodied the Framers’ understanding that property is a natural, '
                         'fundamental right, prohibiting the government from “tak[ing] property from A. and giv[ing] it to B.”',
                      'dissent:Thomas')]),
                 A('no-deference', 'structure', 'Courts do not defer to legislatures on other rights in the Bill of Rights.',
                   [Q(K, 'Though citizens are safe from the government in their homes, the homes themselves are not.', 'dissent:Thomas')],
                   answers=['latitude']),
                 A('poor', 'consequences', 'Poor communities will bear most of the losses.',
                   [Q(K, 'Allowing the government to take property solely for public purposes is bad enough, but extending the concept '
                         'of public purpose to encompass any economically beneficial goal guarantees that these losses will fall '
                         'disproportionately on poor communities.', 'dissent:Thomas')],
                   answers=['states']),
             ]),
    ],
    later=(None, 'Kelo is still the law of the Fifth Amendment. Many states took up the Court\'s invitation and limited takings for '
                 'economic development in their own statutes and constitutions.'),
)]

# ---------------------------------------------------------------------------------------------------------------
CU = '2008/08-205'   # Citizens United v. FEC (2010)

M['campaign-finance'] = [MAP(
    'citizens-united', 'Can the government limit what corporations spend on their own election speech?', CU,
    'Citizens United, a nonprofit corporation, wanted to offer a film critical of Senator Hillary Clinton on demand during the '
    '2008 primaries. Federal law barred corporations and unions from paying for such broadcasts from their general funds close '
    'to an election. Austin v. Michigan Chamber of Commerce (1990) and part of McConnell v. FEC (2003) had upheld limits of that kind.',
    'The Court held, 5-4, that the government may not ban independent political spending by corporations, and it overruled '
    'Austin and part of McConnell. Eight Justices upheld the disclosure rules. Four Justices dissented from the main holding.',
    [
        SIDE('court', 'No: political speech is protected whoever the speaker is',
             'Kennedy, for the Court (5 Justices); Roberts and Scalia, concurring',
             'Political speech is the core of the First Amendment, and its protection does not depend on the speaker\'s identity. '
             'Independent spending does not corrupt, and Austin\'s contrary theory would let Congress silence the press.',
             [
                 A('speakers', 'text', 'The Amendment protects speech and makes no exception for kinds of speakers.',
                   [Q(CU, 'We find no basis for the proposition that, in the context of political speech, the Government may impose '
                          'restrictions on certain disfavored speakers.'),
                    Q(CU, 'The Amendment is written in terms of “speech,” not speakers.', 'concurrence:Scalia')],
                   answers=['not-people']),
                 A('history', 'history', 'Nothing from the founding shows that speech through a corporation was left out.',
                   [Q(CU, 'The dissent offers no evidence — none whatever — that the First Amendment’s unqualified text was originally '
                          'understood to exclude such associational speech from its protection.', 'concurrence:Scalia')],
                   answers=['framers']),
                 A('voters', 'structure', 'In a democracy, citizens decide which speakers to believe, not the government.',
                   [Q(CU, 'Speech is an essential mechanism of democracy, for it is the means to hold officials accountable to the '
                          'people.'),
                    Q(CU, 'Factions should be checked by permitting them all to speak, see ibid., and by entrusting the people to '
                          'judge what is true and what is false.')],
                   answers=['self-gov']),
                 A('overrule', 'precedent', 'Austin broke with earlier cases and was poorly reasoned, so it should not be kept.',
                   [Q(CU, 'For the reasons above, it must be concluded that Austin was not well reasoned.'),
                    Q(CU, 'Stare decisis is a doctrine of preservation, not transformation.', 'concurrence:Roberts')],
                   answers=['stare', 'century']),
                 A('no-corruption', 'facts', 'Spending that is not coordinated with a candidate does not corrupt.',
                   [Q(CU, 'we now conclude that independent expenditures, including those made by corporations, do not give rise to '
                          'corruption or the appearance of corruption.')],
                   answers=['corruption']),
                 A('media', 'consequences', 'The theory behind the limits would let Congress ban speech by newspapers.',
                   [Q(CU, 'Austin’s antidistortion rationale would produce the dangerous, and unacceptable, consequence that Congress '
                          'could ban political speech of media corporations.')],
                   answers=['not-people']),
             ]),
        SIDE('dissent', 'Yes: corporations are not voters, and their money can distort elections', 'Stevens, dissenting in part (4 Justices)',
             'Corporations are created by law, cannot vote, and control great wealth that says nothing about public support. Congress '
             'has limited their election spending since 1907, and the Court reached out to overturn settled law.',
             [
                 A('not-people', 'text', 'Corporations are not members of the political community the Constitution serves.',
                   [Q(CU, 'But they are not themselves members of “We the People” by whom and for whom our Constitution was '
                          'established.', 'dissent:Stevens')],
                   answers=['speakers']),
                 A('framers', 'history', 'The Framers would not have assumed that corporations had the same speech rights as people.',
                   [Q(CU, 'In light of these background practices and understandings, it seems to me implausible that the Framers '
                          'believed “the freedom of speech” would extend equally to all corporate speakers, much less that it would '
                          'preclude legislatures from taking limited measures to guard against corporate capture of elections.',
                      'dissent:Stevens')],
                   answers=['history']),
                 A('century', 'precedent', 'Congress has limited corporate money in campaigns since 1907, with the Court\'s approval.',
                   [Q(CU, 'The Court today rejects a century of history when it treats the distinction between corporate and individual '
                          'campaign spending as an invidious novelty born of Austin', 'dissent:Stevens')],
                   answers=['overrule']),
                 A('stare', 'precedent', 'The only thing that changed since Austin is who sits on the Court.',
                   [Q(CU, 'The only relevant thing that has changed since Austin and McConnell is the composition of this Court.',
                      'dissent:Stevens')],
                   answers=['overrule']),
                 A('corruption', 'facts', 'Corruption is wider than outright bribery, and Congress had evidence of it.',
                   [Q(CU, 'Corruption can take many forms.', 'dissent:Stevens'),
                    Q(CU, 'Rather than show any deference to a coordinate branch of Government, the majority thus rejects the '
                          'anticorruption rationale without serious analysis.', 'dissent:Stevens')],
                   answers=['no-corruption']),
                 A('self-gov', 'consequences', 'Voters are not short of corporate speech.',
                   [Q(CU, 'While American democracy is imperfect, few outside the majority of this Court would have thought its flaws '
                          'included a dearth of corporate money in politics.', 'dissent:Stevens')],
                   answers=['voters']),
             ]),
    ],
    later=(None, 'The Court went on to strike down the limit on the total one person may give to all candidates and parties '
                 '(McCutcheon, 2014) and the limits on what a party may spend together with its candidates (NRSC, 2026).',
           ['2013/12-536', '2025/24-621']),
)]

# ---------------------------------------------------------------------------------------------------------------
R = '1972/71-1332'   # San Antonio Independent School District v. Rodriguez (1973)

M['equal-protection'] = [MAP(
    'rodriguez', 'Does unequal school funding between rich and poor districts deny equal protection?', R,
    'Texas paid for its schools partly through local property taxes. Edgewood, a poor and mostly Mexican American district in San '
    'Antonio, taxed itself at a higher rate than wealthy Alamo Heights and still had far less to spend on each child. Parents '
    'argued that wealth is a suspect classification and education a fundamental right, so the system needed a compelling reason.',
    'The Court held, 5-4, that wealth differences between districts do not create a suspect class and that education is not a '
    'fundamental right under the federal Constitution. The system needed only a rational basis, and local control was one.',
    [
        SIDE('court', 'No: ordinary, deferential review applies', 'Powell, for the Court (5 Justices); Stewart, concurring',
             'Strict scrutiny is for suspect classes and for rights the Constitution protects. Neither is at stake here, judges '
             'are poor managers of school budgets, and local control of schools is a legitimate goal.',
             [
                 A('no-right', 'text', 'The Constitution does not mention education, and importance alone does not make a right fundamental.',
                   [Q(R, 'Education, of course, is not among the rights afforded explicit protection under our Federal Constitution.'),
                    Q(R, 'It is not the province of this Court to create substantive constitutional rights in the name of '
                         'guaranteeing equal protection of the laws.')],
                   answers=['nexus']),
                 A('class', 'precedent', 'Earlier wealth cases involved people who were shut out completely; these children have schools.',
                   [Q(R, 'Second, neither appellees nor the District Court addressed the fact that, unlike each of the foregoing '
                         'cases, lack of personal resources has not occasioned an absolute deprivation of the desired benefit.')],
                   answers=['adequate']),
                 A('expertise', 'structure', 'Judges lack the knowledge to run state tax and school policy.',
                   [Q(R, 'Thus, we stand on familiar ground when we continue to acknowledge that the Justices of this Court lack both '
                         'the expertise and the familiarity with local problems so necessary to the making of wise decisions with '
                         'respect to the raising and disposition of public revenues.')],
                   answers=['political']),
                 A('tiers', 'structure', 'The clause tests classifications; it does not create rights of its own.',
                   [Q(R, 'Unlike other provisions of the Constitution, the Equal Protection Clause confers no substantive rights and '
                         'creates no substantive liberties.', 'concurrence:Stewart')],
                   answers=['spectrum']),
                 A('upheaval', 'consequences', 'Striking the system down would upend school finance across the country.',
                   [Q(R, 'It cannot be questioned that the constitutional judgment reached by the District Court and approved by our '
                         'dissenting Brothers today would occasion in Texas and elsewhere an unprecedented upheaval in public '
                         'education.')],
                   answers=['retreat']),
             ]),
        SIDE('rational', 'Yes, even under rational basis review', 'White, dissenting (3 Justices)',
             'Local control is a proper goal, but the system does not serve it in poor districts. However much those parents '
             'want to spend, the property tax cannot raise the money.',
             [
                 A('no-choice', 'facts', 'Poor districts have no real choice about how much to spend.',
                   [Q(R, 'In these districts, the Texas system utterly fails to extend a realistic choice to parents because the '
                         'property tax, which is the only revenue-raising mechanism extended to school districts, is practically and '
                         'legally unavailable.', 'dissent:White')],
                   answers=['class']),
                 A('means', 'structure', 'Rational basis review has to check that the means fit the goal.',
                   [Q(R, 'It is not enough that the Texas system before us seeks to achieve the valid, rational purpose of maximizing '
                         'local initiative; the means chosen by the State must also be rationally related to the end sought to be '
                         'achieved.', 'dissent:White')],
                   answers=['expertise']),
             ]),
        SIDE('spectrum', 'Yes: the more important the interest, the closer the review', 'Marshall, dissenting (2 Justices); Brennan, dissenting',
             'The Court\'s two rigid tiers do not describe its own cases. Review should tighten with the importance of the interest '
             'and the unfairness of the classification. Education is tied to speech and voting, and these children lose it because of '
             'where they live.',
             [
                 A('spectrum', 'precedent', 'The Court\'s cases show a range of standards, not two boxes.',
                   [Q(R, 'A principled reading of what this Court has done reveals that it has applied a spectrum of standards in '
                         'reviewing discrimination allegedly violative of the Equal Protection Clause.', 'dissent:Marshall')],
                   answers=['tiers']),
                 A('nexus', 'text', 'Education is bound up with rights the Constitution does protect.',
                   [Q(R, 'Here, there can be no doubt that education is inextricably linked to the right to participate in the electoral '
                         'process and to the rights of free speech and association guaranteed by the First Amendment.', 'dissent:Brennan')],
                   answers=['no-right']),
                 A('adequate', 'facts', 'No one can say how much education is "enough" to excuse the gap.',
                   [Q(R, 'Neither the majority nor appellants inform us how judicially manageable standards are to be derived for '
                         'determining how much education is “enough” to excuse constitutional discrimination.', 'dissent:Marshall')],
                   answers=['class']),
                 A('political', 'structure', 'Hope for a political fix does not relieve the Court of its duty.',
                   [Q(R, 'The possibility of legislative action is, in all events, no answer to this Court’s duty under the Constitution '
                         'to eliminate unjustified state discrimination.', 'dissent:Marshall')],
                   answers=['expertise']),
                 A('retreat', 'consequences', 'The ruling retreats from the promise of equal educational opportunity.',
                   [Q(R, 'More unfortunately, though, the majority’s holding can only be seen as a retreat from our historic commitment '
                         'to equality of educational opportunity', 'dissent:Marshall')],
                   answers=['upheaval']),
             ]),
    ],
    later=(None, 'Challenges to school funding moved to state courts and state constitutions. In Plyler v. Doe the Court kept Rodriguez '
                 'but struck down a Texas law that shut undocumented children out of school altogether.', ['1981/80-1538']),
)]

# ---------------------------------------------------------------------------------------------------------------
V = '1995/94-1941'   # United States v. Virginia (1996)

M['sex-discrimination'] = [MAP(
    'vmi', 'Could Virginia keep its military college for men only?', V,
    'The Virginia Military Institute, a state college, trained "citizen-soldiers" with a harsh "adversative" method and admitted '
    'only men. After a court found a violation, Virginia set up a separate leadership program for women at a private college.',
    'The Court held, 7-1, that Virginia had not shown the "exceedingly persuasive justification" needed to exclude women, and that '
    'the separate program did not cure the violation. Chief Justice Rehnquist agreed only with the result. Justice Scalia '
    'dissented, and Justice Thomas did not take part.',
    [
        SIDE('court', 'No: women able to do the work may not be shut out', 'Ginsburg, for the Court (6 Justices)',
             'Sex classifications need an exceedingly persuasive justification based on the state\'s real purposes, not on '
             'generalizations about men and women. Some women want this training and can meet its demands.',
             [
                 A('generalize', 'text', 'Equal protection looks at the person, not at what suits most women.',
                   [Q(V, 'generalizations about “the way women are,” estimates of what is appropriate for most women, no longer justify '
                         'denying opportunity to women whose talent and capacity place them outside the average description.')],
                   answers=['every-instance']),
                 A('volumes', 'history', 'Close review answers a long history of official discrimination against women.',
                   [Q(V, 'Today’s skeptical scrutiny of official action denying rights or opportunities based on sex responds to volumes '
                         'of history.')],
                   answers=['tradition']),
                 A('genuine', 'precedent', 'The state\'s justification must be its real one, not one thought up for the lawsuit.',
                   [Q(V, 'The justification must be genuine, not hypothesized or invented post hoc in response to litigation.')],
                   answers=['standard']),
                 A('prophecy', 'facts', 'Predictions that women would destroy the program repeat old, disproved fears.',
                   [Q(V, 'Neither the goal of producing citizen-soldiers nor VMI’s implementing methodology is inherently unsuitable to '
                         'women.')],
                   answers=['findings']),
                 A('extension', 'consequences', 'The Constitution\'s story is the widening of rights to people once left out.',
                   [Q(V, 'A prime part of the history of our Constitution, historian Richard Morris recounted, is the story of the '
                         'extension of constitutional rights and protections to people once ignored or excluded.')],
                   answers=['smug']),
             ]),
        SIDE('separate', 'No, but a truly comparable women\'s school could have been enough', 'Rehnquist, concurring in the judgment',
             'The Court should have kept to the usual test and faulted Virginia for something narrower: running a men\'s school '
             'without offering women anything comparable.',
             [
                 A('violation', 'structure', 'The violation was offering nothing comparable to women, not excluding them from VMI.',
                   [Q(V, 'it is not the “exclusion of women” that violates the Equal Protection Clause, but the maintenance of an '
                         'all-men school without providing any — much less a comparable — institution for women.', 'judgment:Rehnquist')],
                   answers=['generalize']),
                 A('vwil', 'facts', 'The women\'s program was not in the same league as VMI.',
                   [Q(V, 'VWIL simply is not, in any sense, the institution that VMI is.', 'judgment:Rehnquist')],
                   answers=['findings']),
             ]),
        SIDE('dissent', 'Yes: the people may keep a long tradition of single-sex education', 'Scalia, dissenting',
             'The Constitution takes no side on single-sex schools, which have a long history. The Court changed the test for sex '
             'classifications while claiming to apply it, and ignored what the trial court found.',
             [
                 A('no-sides', 'text', 'The Constitution is silent on this debate.',
                   [Q(V, 'Since it is entirely clear that the Constitution of the United States — the old one — takes no sides in this '
                         'educational debate, I dissent.', 'dissent:Scalia')],
                   answers=['generalize']),
                 A('tradition', 'history', 'A practice this old and open should not be struck down.',
                   [Q(V, 'More specifically, it is my view that “when a practice not expressly prohibited by the text of the Bill of '
                         'Rights bears the endorsement of a long tradition of open, widespread, and unchallenged use that dates back to '
                         'the beginning of the Republic, we have no proper basis for striking it down.”', 'dissent:Scalia')],
                   answers=['volumes']),
                 A('every-instance', 'precedent', 'A sex classification need not be right about every person.',
                   [Q(V, 'There is simply no support in our cases for the notion that a sex-based classification is invalid unless it '
                         'relates to characteristics that hold true in every instance.', 'dissent:Scalia')],
                   answers=['generalize']),
                 A('standard', 'precedent', 'The Court quietly replaced intermediate scrutiny with something stricter.',
                   [Q(V, 'We have no established criterion for “intermediate scrutiny” either, but essentially apply it when it seems '
                         'like a good idea to load the dice.', 'dissent:Scalia')],
                   answers=['genuine']),
                 A('findings', 'facts', 'The Court cast aside what two lower courts found about the program.',
                   [Q(V, 'To achieve that desired result, it rejects (contrary to our established practice) the factual findings of two '
                         'courts below, sweeps aside the precedents of this Court, and ignores the history of our people.', 'dissent:Scalia')],
                   answers=['prophecy']),
                 A('smug', 'structure', 'Each age\'s certainties belong in politics, where they can be changed.',
                   [Q(V, 'That system is destroyed if the smug assurances of each age are removed from the democratic process and written '
                         'into the Constitution.', 'dissent:Scalia')],
                   answers=['extension']),
                 A('dead', 'consequences', 'No state will be able to offer single-sex public education.',
                   [Q(V, 'In any event, regardless of whether the Court’s rationale leaves some small amount of room for lawyers to argue, '
                         'it ensures that single-sex public education is functionally dead.', 'dissent:Scalia')],
                   answers=['violation']),
             ]),
    ],
    later=('applied', 'The Court has kept asking for an "exceedingly persuasive justification" when a law classifies by sex. In '
                      'Skrmetti (2025) the question was whether a law classified by sex at all.'),
)]

# ---------------------------------------------------------------------------------------------------------------
D = '2021/19-1392'   # Dobbs v. Jackson Women's Health Organization (2022)
JOINT = 'dissent:Breyer:Breyer, Sotomayor and Kagan'

M['abortion'] = [MAP(
    'dobbs', 'Should the Court overrule Roe and Casey?', D,
    'Mississippi banned most abortions after fifteen weeks, well before a fetus can live outside the womb. Roe v. Wade (1973) and '
    'Planned Parenthood v. Casey (1992) did not allow bans before that point. The state asked the Court to overrule both.',
    'Six Justices upheld the Mississippi law. Five of them overruled Roe and Casey and returned the question to the states and '
    'Congress. Chief Justice Roberts would have dropped only the viability line. Three Justices dissented together.',
    [
        SIDE('court', 'Yes: the Constitution does not protect a right to abortion',
             'Alito, for the Court (5 Justices); Kavanaugh and Thomas, concurring',
             'The text does not mention abortion, and the right is not deeply rooted in the nation\'s history. Roe was badly '
             'reasoned, Casey\'s test did not work, and precedent does not require the Court to keep them.',
             [
                 A('no-text', 'text', 'The Constitution says nothing about abortion.',
                   [Q(D, 'The Constitution makes no reference to abortion, and no such right is implicitly protected by any '
                         'constitutional provision, including the one on which the defenders of Roe and Casey now chiefly rely—the Due '
                         'Process Clause of the Fourteenth Amendment.')],
                   answers=['women-1868']),
                 A('rooted', 'history', 'When the Fourteenth Amendment was ratified, most states made abortion a crime.',
                   [Q(D, 'By 1868, the year when the Fourteenth Amendment was ratified, three-quarters of the States, 28 out of 37, had '
                         'enacted statutes making abortion a crime even if it was performed before quickening.'),
                    Q(D, 'The inescapable conclusion is that a right to abortion is not deeply rooted in the Nation\'s history and '
                         'traditions.')],
                   answers=['women-1868']),
                 A('wrong', 'precedent', 'Roe was so wrong, and so weakly reasoned, that precedent does not save it.',
                   [Q(D, 'Roe was egregiously wrong from the start.'),
                    Q(D, 'Its reasoning was exceptionally weak, and the decision has had damaging consequences.')],
                   answers=['composition', 'narrow']),
                 A('unworkable', 'precedent', 'Courts could not apply Casey\'s "undue burden" test in a consistent way.',
                   [Q(D, 'Casey\'s “undue burden” test has scored poorly on the workability scale.')],
                   answers=['composition']),
                 A('people', 'structure', 'The question belongs to voters and their representatives.',
                   [Q(D, 'It is time to heed the Constitution and return the issue of abortion to the people\'s elected representatives.'),
                    Q(D, 'Because the Constitution is neutral on the issue of abortion, this Court also must be scrupulously neutral.',
                      'concurrence:Kavanaugh')],
                   answers=['curtail']),
                 A('others-safe', 'consequences', 'Abortion is different from other privacy rights, so those are not in danger.',
                   [Q(D, 'Nothing in this opinion should be understood to cast doubt on precedents that do not concern abortion.')],
                   answers=['others']),
             ]),
        SIDE('middle', 'Not yet: drop the viability line and stop there', 'Roberts, concurring in the judgment',
             'The viability line made no sense and should go, but fifteen weeks gives women a fair chance to choose. The Court could '
             'uphold this law without deciding whether to overrule Roe entirely.',
             [
                 A('narrow', 'structure', 'A court should not decide more than the case requires.',
                   [Q(D, 'If it is not necessary to decide more to dispose of a case, then it is necessary not to decide more.',
                      'judgment:Roberts')],
                   answers=['wrong']),
                 A('jolt', 'consequences', 'Overruling both cases shakes the legal system, whatever one thinks of them.',
                   [Q(D, 'The Court\'s decision to overrule Roe and Casey is a serious jolt to the legal system—regardless of how you view '
                         'those cases.', 'judgment:Roberts')],
                   answers=['wrong', 'people']),
             ]),
        SIDE('dissent', 'No: women\'s liberty and equality depend on the right', 'Breyer, Sotomayor and Kagan, dissenting together',
             'Liberty in the Fourteenth Amendment includes control over one\'s own body and life. Fifty years of precedent balanced that '
             'against the state\'s interest in fetal life. Nothing changed except the membership of the Court.',
             [
                 A('women-1868', 'history', 'The men who ratified the amendment in 1868 did not see women as equals, so their practices can\'t settle the question.',
                   [Q(D, 'Those responsible for the original Constitution, including the Fourteenth Amendment, did not perceive women as '
                         'equals, and did not recognize women\'s rights.', JOINT)],
                   answers=['no-text', 'rooted']),
                 A('composition', 'precedent', 'The Court gives no reason for the change except its own new members.',
                   [Q(D, 'The Court reverses course today for one reason and one reason only: because the composition of this Court has '
                         'changed.', JOINT)],
                   answers=['wrong', 'unworkable']),
                 A('curtail', 'structure', 'Protecting a right means keeping it from majority vote.',
                   [Q(D, 'Whatever the exact scope of the coming laws, one result of today\'s decision is certain: the curtailment of '
                         'women\'s rights, and of their status as free and equal citizens.', JOINT)],
                   answers=['people']),
                 A('fewer', 'consequences', 'Women lose control over the course of their lives.',
                   [Q(D, 'After today, young women will come of age with fewer rights than their mothers and grandmothers had.', JOINT)],
                   answers=['people']),
                 A('others', 'consequences', 'The same reasoning threatens contraception and marriage rights.',
                   [Q(D, 'no one should be confident that this majority is done with its work.', JOINT)],
                   answers=['others-safe']),
             ]),
    ],
    later=('dobbs', 'Laws on abortion now get rational basis review under the federal Constitution, and the fight has moved to state '
                    'constitutions, statutes and ballot measures.'),
)]

# ---------------------------------------------------------------------------------------------------------------
LW = '2002/02-102'   # Lawrence v. Texas (2003)

M['substantive-due-process'] = [MAP(
    'lawrence', 'Can a state make private, consensual same-sex intimacy a crime?', LW,
    'Houston police entered John Lawrence\'s apartment on a reported weapons disturbance and arrested two men under a Texas law '
    'against same-sex sexual conduct. Bowers v. Hardwick (1986) had upheld a Georgia sodomy law by asking whether there was a '
    'fundamental right to that conduct.',
    'The Court struck down the Texas law, 6-3. Five Justices overruled Bowers and rested on due process; Justice O\'Connor '
    'relied on equal protection instead. Three Justices dissented.',
    [
        SIDE('court', 'No: liberty covers intimate choices made in private', 'Kennedy, for the Court (5 Justices)',
             'Bowers asked the wrong question. The issue is not a right to a particular act but whether the state may control a personal '
             'relationship in the home. Later cases and changing laws had already undercut Bowers.',
             [
                 A('autonomy', 'text', 'The liberty in the Due Process Clause includes intimate conduct.',
                   [Q(LW, 'Liberty presumes an autonomy of self that includes freedom of thought, belief, expression, and certain intimate '
                          'conduct.')],
                   answers=['no-liberty']),
                 A('demeans', 'precedent', 'Bowers framed the right too narrowly.',
                   [Q(LW, 'To say that the issue in Bowers was simply the right to engage in certain sexual conduct demeans the claim the '
                          'individual put forward, just as it would demean a married couple were it to be said marriage is simply about the '
                          'right to have sexual intercourse.')],
                   answers=['not-fundamental']),
                 A('no-history', 'history', 'There was no long tradition of laws aimed at same-sex conduct, and recent history matters most.',
                   [Q(LW, 'At the outset it should be noted that there is no longstanding history in this country of laws directed at '
                          'homosexual conduct as a distinct matter.'),
                    Q(LW, 'In all events we think that our laws and traditions in the past half century are of most relevance here.')],
                   answers=['rooted']),
                 A('bowers', 'precedent', 'Bowers was wrong from the day it was decided.',
                   [Q(LW, 'Bowers was not correct when it was decided, and it is not correct today.')],
                   answers=['stare']),
                 A('moral', 'structure', 'The majority may not use the criminal law to enforce its moral views on everyone.',
                   [Q(LW, '“Our obligation is to define the liberty of all, not to mandate our own moral code.”')],
                   answers=['morals', 'democracy']),
                 A('later-gens', 'history', 'The Constitution\'s authors left room for later generations to see injustice more clearly.',
                   [Q(LW, 'They knew times can blind us to certain truths and later generations can see that laws once thought necessary and '
                          'proper in fact serve only to oppress.')],
                   answers=['rooted']),
             ]),
        SIDE('equal', 'No, because Texas singled out one group', 'O\'Connor, concurring in the judgment',
             'Bowers need not be overruled. Texas punished same-sex couples for what it allowed other couples to do, and moral disapproval '
             'of a group is not a legitimate reason for unequal treatment.',
             [
                 A('ep-text', 'text', 'The Equal Protection Clause, not due process, decides the case.',
                   [Q(LW, 'Rather than relying on the substantive component of the Fourteenth Amendment’s Due Process Clause, as the Court does, '
                          'I base my conclusion on the Fourteenth Amendment’s Equal Protection Clause.', 'judgment:O’Connor')],
                   answers=['autonomy']),
                 A('disapproval', 'precedent', 'Dislike of a group is not a legitimate state interest.',
                   [Q(LW, 'Moral disapproval of a group cannot be a legitimate governmental interest under the Equal Protection Clause because '
                          'legal classifications must not be “drawn for the purpose of disadvantaging the group burdened by the law.”',
                      'judgment:O’Connor')],
                   answers=['morals']),
             ]),
        SIDE('dissent', 'Yes: the question is for voters', 'Scalia, dissenting (3 Justices); Thomas, dissenting',
             'Only rights deeply rooted in history get special protection, and this is not one. If morality cannot support a law, many other '
             'laws fall too. People may repeal such laws, but judges should not do it for them.',
             [
                 A('no-liberty', 'text', 'Due process lets the state limit liberty; it does not create a general right to it.',
                   [Q(LW, 'But there is no right to “liberty” under the Due Process Clause, though today’s opinion repeatedly makes that claim.',
                      'dissent:Scalia')],
                   answers=['autonomy']),
                 A('rooted', 'history', 'An "emerging awareness" is not a deeply rooted tradition.',
                   [Q(LW, 'In any event, an “emerging awareness” is by definition not “deeply rooted in this Nation’s history and tradition[s],” '
                          'as we have said “fundamental right” status requires.', 'dissent:Scalia')],
                   answers=['no-history']),
                 A('not-fundamental', 'precedent', 'The Court never says that the right is fundamental.',
                   [Q(LW, 'Not once does it describe homosexual sodomy as a “fundamental right” or a “fundamental liberty interest,” nor does it '
                          'subject the Texas statute to strict scrutiny.', 'dissent:Scalia')],
                   answers=['demeans']),
                 A('stare', 'precedent', 'The Court follows precedent when it likes the result and drops it when it does not.',
                   [Q(LW, 'I do not myself believe in rigid adherence to stare decisis in constitutional cases; but I do believe that we should be '
                          'consistent rather than manipulative in invoking the doctrine.', 'dissent:Scalia')],
                   answers=['bowers']),
                 A('democracy', 'structure', 'Persuade your fellow citizens; do not impose the change through courts.',
                   [Q(LW, 'But persuading one’s fellow citizens is one thing, and imposing one’s views in absence of democratic majority will is '
                          'something else.', 'dissent:Scalia'),
                    Q(LW, 'If I were a member of the Texas Legislature, I would vote to repeal it.', 'dissent:Thomas')],
                   answers=['moral']),
                 A('morals', 'consequences', 'Without morality as a reason, laws on many subjects lose their footing.',
                   [Q(LW, 'Every single one of these laws is called into question by today’s decision; the Court makes no effort to cabin the '
                          'scope of its decision to exclude them from its holding.', 'dissent:Scalia')],
                   answers=['moral', 'disapproval']),
             ]),
    ],
    later=(None, 'Obergefell (2015) extended the reasoning to same-sex marriage. Dobbs (2022) went back to asking whether a right is '
                 'deeply rooted in history, but said that it cast no doubt on Lawrence or Obergefell.', ['2014/14-556', '2021/19-1392']),
)]

# ---------------------------------------------------------------------------------------------------------------
G = '1969/62'   # Goldberg v. Kelly (1970)

M['procedural-due-process'] = [MAP(
    'goldberg', 'Must the government hold a hearing before it cuts off welfare benefits?', G,
    'New York stopped welfare payments after an informal review and offered a full hearing only afterward. Recipients who lost their '
    'benefits argued that due process entitled them to be heard first.',
    'The Court held, 5-3, that a recipient must get notice of the reasons and a chance to answer in person, with a lawyer if they have '
    'one, before benefits stop. Justice Black wrote the main dissent; Chief Justice Burger and Justice Stewart also dissented.',
    [
        SIDE('court', 'Yes: people who depend on benefits must be heard first', 'Brennan, for the Court (5 Justices)',
             'Calling benefits a privilege does not take them outside due process. How much process is due depends on what the person stands to '
             'lose, and a family without other means loses what it lives on.',
             [
                 A('privilege', 'text', 'Due process does not turn on whether a benefit is called a "right" or a "privilege".',
                   [Q(G, 'The constitutional challenge cannot be answered by an argument that public assistance benefits are “a ‘privilege’ and not a '
                         '‘right.’ ”')],
                   answers=['gratuity']),
                 A('need', 'facts', 'Cutting off aid can leave an eligible person with nothing to live on.',
                   [Q(G, 'termination of aid pending resolution of a controversy over eligibility may deprive an eligible recipient of the very '
                         'means by which to live while he waits.')],
                   answers=['fraud']),
                 A('general-welfare', 'consequences', 'Welfare serves the whole nation, not only those who receive it.',
                   [Q(G, 'Public assistance, then, is not mere charity, but a means to “promote the general Welfare, and secure the Blessings of '
                         'Liberty to ourselves and our Posterity.”')],
                   answers=['gratuity']),
                 A('balance', 'structure', 'The recipient\'s need outweighs the state\'s interest in saving money.',
                   [Q(G, 'Thus, the interest of the eligible recipient in uninterrupted receipt of public assistance, coupled with the State’s '
                         'interest that his payments not be erroneously terminated, clearly outweighs the State’s competing concern to prevent any '
                         'increase in its fiscal and administrative burdens.')],
                   answers=['fairness', 'backfire']),
                 A('tailored', 'facts', 'Written objections are not enough for people who may not be able to write well.',
                   [Q(G, 'The opportunity to be heard must be tailored to the capacities and circumstances of those who are to be heard.')]),
             ]),
        SIDE('dissent', 'No: this is a policy choice for legislatures', 'Black, dissenting',
             'Nothing in the Constitution bars the government from stopping payments it believes it does not owe. The Court is weighing '
             'fairness for itself, and the new burden may end up hurting the poor.',
             [
                 A('gratuity', 'text', 'A promised payment is not the recipient\'s property.',
                   [Q(G, 'The Court, however, relies upon the Fourteenth Amendment and in effect says that failure of the government to pay a promised '
                         'charitable instalment to an individual deprives that individual of his own property, in violation of the Due Process Clause of '
                         'the Fourteenth Amendment.', 'dissent:Black')],
                   answers=['privilege']),
                 A('fairness', 'structure', 'Due process does not outlaw whatever judges find unfair.',
                   [Q(G, 'If they did, they would leave the majority of Justices free to hold any conduct unconstitutional that they should conclude on '
                         'their own to be unfair or shocking to them.', 'dissent:Black')],
                   answers=['balance']),
                 A('fraud', 'facts', 'The government will keep paying some people who were never eligible.',
                   [Q(G, 'I do not believe there is any provision in our Constitution that should thus paralyze the government’s efforts to protect '
                         'itself against making payments to people who are not entitled to them.', 'dissent:Black')],
                   answers=['need']),
                 A('experiment', 'structure', 'Welfare is a new experiment, and its procedures should stay open to change.',
                   [Q(G, 'For this reason, among others, I feel that new experiments in carrying out a welfare program should not be frozen into our '
                         'constitutional structure.', 'dissent:Black')],
                   answers=['general-welfare']),
                 A('backfire', 'consequences', 'Agencies will respond by making it slower and harder to get on the rolls.',
                   [Q(G, 'Since this process will usually entail a delay of several years, the inevitable result of such a constitutionally imposed '
                         'burden will be that the government will not put a claimant on the rolls initially until it has made an exhaustive '
                         'investigation to determine his eligibility.', 'dissent:Black')],
                   answers=['need', 'balance']),
             ]),
    ],
    later=(None, 'Mathews v. Eldridge turned the weighing in Goldberg into a three-part test and found that no prior hearing was needed '
                 'before ending disability benefits. That test now governs most questions about what process is due.', ['1975/74-204']),
)]

# ---------------------------------------------------------------------------------------------------------------
LO = '1900-1940/198us45'   # Lochner v. New York (1905)

M['economic-liberty'] = [MAP(
    'lochner', 'Can a state limit how many hours bakers may work?', LO,
    'New York barred bakery employees from working more than ten hours a day or sixty hours a week. Joseph Lochner, who owned a bakery in '
    'Utica, was fined for letting an employee work longer. He argued that the law took away the liberty to make contracts.',
    'The Court struck down the hours limit, 5-4, as an unreasonable interference with liberty of contract. Justice Harlan dissented for '
    'three Justices and Justice Holmes for himself.',
    [
        SIDE('court', 'No: it interferes with the liberty of contract', 'Peckham, for the Court (5 Justices)',
             'The Fourteenth Amendment protects the freedom to buy and sell labor. A state may limit it for real reasons of health or safety, but '
             'baking is not unusually dangerous and bakers can look after themselves.',
             [
                 A('liberty', 'text', 'The liberty that the Fourteenth Amendment protects includes making contracts to work.',
                   [Q(LO, 'The general right to make a contract in relation to his business is part of the liberty of the individual protected by the '
                          'Fourteenth Amendment of the Federal Constitution.')],
                   answers=['theory']),
                 A('pretext', 'structure', 'If courts accept any health claim, the state\'s power has no limit.',
                   [Q(LO, 'The claim of the police power would be a mere pretext')],
                   answers=['wisdom']),
                 A('baker', 'facts', 'Baking is not an especially unhealthy trade.',
                   [Q(LO, 'Clean and wholesome bread does not depend upon whether the baker works but ten hours per day or only sixty hours a week.')],
                   answers=['health']),
                 A('wards', 'facts', 'Bakers are as able as other workers to protect their own interests.',
                   [Q(LO, 'They are in no sense wards of the State.')],
                   answers=['footing']),
                 A('meddle', 'consequences', 'The same reasoning would let the state control the hours of every occupation.',
                   [Q(LO, 'Statutes of the nature of that under review, limiting the hours in which grown and intelligent men may labor to earn their '
                          'living, are mere meddlesome interferences with the rights of the individual')],
                   answers=['health']),
             ]),
        SIDE('harlan', 'Yes: it is a reasonable health law', 'Harlan, dissenting (3 Justices)',
             'Liberty of contract exists but gives way to reasonable health and safety laws. There was real evidence that long hours in bakeries '
             'harm workers, and in a case of doubt the legislature\'s judgment stands.',
             [
                 A('police', 'precedent', 'The states\' power to protect health has always been accepted.',
                   [Q(LO, 'All the cases agree that this power extends at least to the protection of the lives, the health and the safety of the public '
                          'against the injurious exercise by any citizen of his own rights.', 'dissent:Harlan')],
                   answers=['liberty']),
                 A('wisdom', 'structure', 'Courts do not judge whether a law is wise.',
                   [Q(LO, 'Under our systems of government, the courts are not concerned with the wisdom or policy of legislation.', 'dissent:Harlan')],
                   answers=['pretext']),
                 A('health', 'facts', 'Experience shows that more than ten hours a day in a bakery can ruin a worker\'s health.',
                   [Q(LO, 'may endanger the health, and shorten the lives', 'dissent:Harlan')],
                   answers=['baker', 'meddle']),
                 A('footing', 'facts', 'Employers and workers may not bargain as equals.',
                   [Q(LO, 'It may be that the statute had its origin, in part, in the belief that employers and employes in such establishments were not '
                          'upon an equal footing', 'dissent:Harlan')],
                   answers=['wards']),
             ]),
        SIDE('holmes', 'Yes: the Constitution does not choose an economic theory', 'Holmes, dissenting',
             'The Court is reading its own economics into the Constitution. Many laws limit contracts, and a majority may adopt policies that '
             'judges think unwise unless a reasonable person would say that they break fundamental principles.',
             [
                 A('spencer', 'text', 'The Fourteenth Amendment does not write laissez-faire economics into law.',
                   [Q(LO, 'The Fourteenth Amendment does not enact Mr. Herbert Spencer’s Social Statics.', 'dissent:Holmes')],
                   answers=['liberty']),
                 A('theory', 'structure', 'A constitution is made for people who disagree about economics.',
                   [Q(LO, 'It is made for people of fundamentally differing views', 'dissent:Holmes')],
                   answers=['liberty', 'pretext']),
                 A('many-laws', 'precedent', 'The Court has upheld many laws that limit the liberty to contract.',
                   [Q(LO, 'The other day we sustained the Massachusetts vaccination law.', 'dissent:Holmes')],
                   answers=['liberty']),
             ]),
    ],
    later=('rational', 'The dissents won in the 1930s. After Nebbia and West Coast Hotel, economic laws get only rational basis review, and '
                       '"Lochner" became shorthand for judges writing their own policy into the Constitution.'),
)]
