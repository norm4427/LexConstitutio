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
