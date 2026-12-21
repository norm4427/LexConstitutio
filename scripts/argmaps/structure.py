"""Argument maps: separation of powers, federalism, the courts and democracy. See scripts/argument_maps.py for the format."""
from argmaps.parts import Q, A, SIDE, MAP

M = {}

# ---------------------------------------------------------------------------------------------------------------
Y = '1940-1955/343us579'   # Youngstown Sheet & Tube Co. v. Sawyer (1952)

M['separation-of-powers'] = [MAP(
    'youngstown', 'Could President Truman seize the steel mills to keep them running during the Korean War?', Y,
    'In April 1952, hours before a nationwide steel strike, President Truman ordered the Secretary of Commerce to take over '
    'and run most of the country\'s steel mills. No statute authorized it, and Congress had earlier declined to give '
    'Presidents a general seizure power for labor disputes.',
    'The Court held, 6-3, that the seizure was unlawful. Every Justice in the majority also wrote separately, and Justice '
    'Clark agreed only with the result, so the case rests on more than one line of reasoning. Three Justices dissented.',
    [
        SIDE('formal', 'No: making law belongs to Congress alone', 'Black, for the Court; Douglas, concurring',
             'A President may act only under a statute or a power the Constitution gives him. No statute allowed the seizure, '
             'and ordering it was lawmaking, which Article I gives to Congress in good times and bad.',
             [
                 A('source', 'text', 'Every presidential power must come from a statute or from the Constitution.',
                   [Q(Y, 'The President’s power, if any, to issue the order must stem either from an act of Congress or from '
                         'the Constitution itself.')],
                   answers=['initiative']),
                 A('lawmaker', 'structure', 'The duty to execute the laws shows that the President does not make them.',
                   [Q(Y, 'In the framework of our Constitution, the President’s power to see that the laws are faithfully '
                         'executed refutes the idea that he is to be a lawmaker.')],
                   answers=['messenger']),
                 A('commander', 'structure', 'The Commander in Chief power does not reach labor disputes at home.',
                   [Q(Y, 'This is a job for the Nation’s lawmakers, not for its military authorities.')],
                   answers=['steel']),
                 A('taking', 'structure', 'Only the branch that can pay for a seizure can authorize one.',
                   [Q(Y, 'The branch of government that has the power to pay compensation for a seizure is the only one able to '
                         'authorize a seizure or make lawful one that the President has effected.', 'concurrence:Douglas')]),
                 A('emergency', 'consequences', 'An emergency calls for action, but it does not create new power.',
                   [Q(Y, 'But the emergency did not create power; it merely marked an occasion when power should be exercised.',
                      'concurrence:Douglas')],
                   answers=['steel', 'occasion']),
             ]),
        SIDE('practical', 'No: the President acted against the will of Congress', 'Frankfurter and Jackson, concurring',
             'Presidential power is not fixed; it rises and falls with what Congress has said and with long practice. Congress '
             'had considered seizure and refused it, so the President had to rely on his own powers alone, and they '
             'were not enough.',
             [
                 A('categories', 'structure', 'A President who acts against the will of Congress has the least power.',
                   [Q(Y, 'When the President takes measures incompatible with the expressed or implied will of Congress, his '
                         'power is at its lowest ebb, for then he can rely only upon his own constitutional powers minus any '
                         'constitutional powers of Congress over the matter.', 'concurrence:Jackson')],
                   answers=['no-defiance']),
                 A('vesting', 'text', 'The Vesting Clause is not a grant of every power an executive might have.',
                   [Q(Y, 'I cannot accept the view that this clause is a grant in bulk of all conceivable executive power but '
                         'regard it as an allocation to the presidential office of the generic powers thereafter stated.',
                      'concurrence:Jackson')],
                   answers=['messenger']),
                 A('gloss', 'history', 'Long practice can inform executive power, but no comparable peacetime practice exists.',
                   [Q(Y, 'It is an inadmissibly narrow conception of American constitutional law to confine it to the words of '
                         'the Constitution and to disregard the gloss which life has written upon them.', 'concurrence:Frankfurter'),
                    Q(Y, 'No remotely comparable practice can be vouched for executive seizure of property at a time when this '
                         'country was not at war, in the only constitutional way in which it can be at war.', 'concurrence:Frankfurter')],
                   answers=['source', 'initiative']),
                 A('denied', 'facts', 'Congress had made plain that a President should come and ask for seizure power.',
                   [Q(Y, 'To draw implied approval of seizure power from this history is to make something out of nothing.',
                      'concurrence:Frankfurter')],
                   answers=['no-defiance']),
                 A('free-gov', 'consequences', 'Free government survives only if the Executive stays under the law.',
                   [Q(Y, 'With all its defects, delays and inconveniences, men have discovered no technique for long preserving '
                         'free government except that the Executive be under the law, and that the law be made by parliamentary '
                         'deliberations.', 'concurrence:Jackson')],
                   answers=['messenger', 'occasion']),
             ]),
        SIDE('emergency', 'Yes: the President may act in a crisis until Congress decides', 'Vinson, dissenting (3 Justices)',
             'The nation was at war in Korea and steel was indispensable to it. Presidents have acted first in emergencies since '
             'Washington. This one reported to Congress at once and offered to abide by whatever it decided.',
             [
                 A('steel', 'facts', 'Without the seizure, steel production would have stopped in wartime.',
                   [Q(Y, 'Such considerations arise only when one ignores the central fact of this case — that the Nation’s entire '
                         'basic steel production would have shut down completely if there had been no Government seizure.',
                      'dissent:Vinson')]),
                 A('initiative', 'history', 'Presidents from Washington on have acted on their own in moments of need.',
                   [Q(Y, 'For, in this case, we need only look to history and time-honored principles of constitutional law — '
                         'principles that have been applied consistently by all branches of the Government throughout our history.',
                      'dissent:Vinson')],
                   answers=['source', 'gloss']),
                 A('messenger', 'structure', 'The Court\'s view turns the President into a messenger who can only report a crisis.',
                   [Q(Y, 'Under this messenger-boy concept of the Office, the President cannot even act to preserve legislative '
                         'programs from destruction so that Congress will have something left to act upon.', 'dissent:Vinson')],
                   answers=['lawmaker']),
                 A('no-defiance', 'facts', 'The President was not defying Congress; he asked it to decide.',
                   [Q(Y, 'Consequently, there is no evidence whatever of any Presidential purpose to defy Congress or act in any '
                         'way inconsistent with the legislative will.', 'dissent:Vinson')],
                   answers=['categories', 'denied']),
                 A('occasion', 'consequences', 'Courts should judge the act against the emergency that the President faced.',
                   [Q(Y, 'As the District Judge stated, this is no time for “timorous” judicial action.', 'dissent:Vinson')],
                   answers=['emergency']),
             ]),
    ],
    later=(None, 'Justice Jackson\'s three categories, not Justice Black\'s opinion for the Court, became the usual framework for '
                 'judging presidential power. The Court used it in Zivotofsky v. Kerry.', ['2014/13-628']),
)]

# ---------------------------------------------------------------------------------------------------------------
T = '2023/23-939'   # Trump v. United States (2024)

M['presidential-immunity'] = [MAP(
    'trump', 'Can a former President be prosecuted for official acts?', T,
    'A federal indictment charged former President Trump with conspiring to overturn the 2020 election while in office. He '
    'argued that a former President cannot be prosecuted for official acts. The Supreme Court had never faced that question.',
    'The Court held, 6-3, that a former President has absolute immunity for acts within his exclusive constitutional powers '
    'and at least presumptive immunity for other official acts, with none for unofficial acts. Justice Barrett did not join '
    'the part that limits evidence of official acts. Three Justices dissented.',
    [
        SIDE('court', 'Mostly not: the separation of powers requires immunity', 'Roberts, for the Court (6 Justices, in part 5)',
             'The Constitution makes one person the executive branch, and the Framers wanted that person to act with energy. '
             'The threat of prosecution after leaving office would distort official decisions, so official acts need protection.',
             [
                 A('exclusive', 'structure', 'Congress cannot make it a crime to use a power the Constitution gives only to the President.',
                   [Q(T, 'It follows that an Act of Congress—either a specific one targeted at the President or a generally '
                         'applicable one—may not criminalize the President\'s actions within his exclusive constitutional power.')],
                   answers=['core-unneeded']),
                 A('no-clause', 'text', 'The lack of an immunity clause does not settle the question.',
                   [Q(T, 'True, there is no “Presidential immunity clause” in the Constitution.'),
                    Q(T, '“[A] specific textual basis has not been considered a prerequisite to the recognition of immunity.”')],
                   answers=['silence']),
                 A('energy', 'history', 'The Framers wanted a vigorous executive.',
                   [Q(T, 'And the system of separated powers designed by the Framers has always demanded an energetic, '
                         'independent Executive.')],
                   answers=['founding']),
                 A('intrusion', 'precedent', 'As with civil suits, the government must show that a prosecution would not intrude on the office.',
                   [Q(T, 'At a minimum, the President must therefore be immune from prosecution for an official act unless the '
                         'Government can show that applying a criminal prohibition to that act would pose no “dangers of intrusion '
                         'on the authority and functions of the Executive Branch.”')],
                   answers=['fitzgerald']),
                 A('motive', 'consequences', 'Asking about motive would put every official act before a judge.',
                   [Q(T, 'In dividing official from unofficial conduct, courts may not inquire into the President\'s motives.')],
                   answers=['corrupt']),
                 A('cycle', 'consequences', 'Without immunity, each President could prosecute the last one.',
                   [Q(T, 'The dissents overlook the more likely prospect of an Executive Branch that cannibalizes itself, with each '
                         'successive President free to prosecute his predecessors, yet unable to boldly and fearlessly carry out '
                         'his duties for fear that he may be next.')],
                   answers=['king']),
             ]),
        SIDE('narrow', 'Narrower: challenge each charge, and let the jury hear the evidence', 'Barrett, concurring in part',
             'The Constitution bars some prosecutions that intrude on presidential power, but that is a challenge to a statute as '
             'applied, decided case by case. Juries may still hear about official acts.',
             [
                 A('two-step', 'structure', 'Ask first whether the statute covers the act, then whether the prosecution intrudes on the office.',
                   [Q(T, 'Properly conceived, the President\'s constitutional protection from prosecution is narrow.', 'concurrence:Barrett')],
                   answers=['intrusion']),
                 A('blinding', 'consequences', 'Keeping official acts from the jury would cripple cases such as bribery.',
                   [Q(T, 'The Constitution does not require blinding juries to the circumstances surrounding conduct for which '
                         'Presidents can be held liable.', 'concurrence:Barrett'),
                    Q(T, 'Yet excluding from trial any mention of the official act connected to the bribe would hamstring the '
                         'prosecution.', 'concurrence:Barrett')],
                   answers=['motive']),
             ]),
        SIDE('dissent', 'Yes: no one is above the criminal law', 'Sotomayor, dissenting (3 Justices); Jackson, dissenting',
             'Nothing in the text, history or precedent gives a former President immunity from criminal law. The Framers knew how to '
             'write an immunity and gave one only to legislators. The ruling lets a President misuse the office without '
             'criminal consequences.',
             [
                 A('silence', 'text', 'The Constitution gives legislators an immunity and gives the President none.',
                   [Q(T, 'The Constitution\'s text contains no provision for immunity from criminal prosecution for former Presidents.',
                      'dissent:Sotomayor'),
                    Q(T, 'They did provide a narrow immunity for legislators in the Speech or Debate Clause.', 'dissent:Sotomayor')]),
                 A('founding', 'history', 'From the founding on, it was understood that no one is free to break the criminal law.',
                   [Q(T, 'This historical evidence reinforces that, from the very beginning, the presumption in this Nation has always '
                         'been that no man is free to flout the criminal law.', 'dissent:Sotomayor')],
                   answers=['energy']),
                 A('fitzgerald', 'precedent', 'Nixon v. Fitzgerald dealt with civil damages suits, not crimes.',
                   [Q(T, 'The majority\'s bare assertion that the burden of exposure to federal criminal prosecution is more limiting to '
                         'a President than the burden of exposure to civil suits does not make it true, and it is not persuasive.',
                      'dissent:Sotomayor')],
                   answers=['intrusion']),
                 A('core-unneeded', 'facts', 'The case did not call for a rule on core powers.',
                   [Q(T, 'There is plenty of peril and little value in crafting a core immunity doctrine that Trump did not seek and '
                         'that rightly has no application to this case.', 'dissent:Sotomayor')],
                   answers=['exclusive']),
                 A('corrupt', 'consequences', 'With motive off limits, even corrupt uses of office count as official.',
                   [Q(T, 'Under that rule, any use of official power for any purpose, even the most corrupt purpose indicated by '
                         'objective evidence of the most corrupt motives and intent, remains official and immune.', 'dissent:Sotomayor')],
                   answers=['motive']),
                 A('king', 'consequences', 'The ruling puts the President above the law.',
                   [Q(T, 'In every use of official power, the President is now a king above the law.', 'dissent:Sotomayor'),
                    Q(T, 'Under the majority\'s immunity regime, by contrast, the President can commit crimes in the course of his job '
                         'even under circumstances in which no one thinks he has any excuse; the law simply does not apply to him.',
                      'dissent:Jackson')],
                   answers=['cycle']),
             ]),
    ],
)]

# ---------------------------------------------------------------------------------------------------------------
SC = '2012/12-96'   # Shelby County v. Holder (2013)

M['voting'] = [MAP(
    'shelby', 'Could Congress keep requiring some states to clear voting changes with the federal government first?', SC,
    'Section 5 of the Voting Rights Act of 1965 made certain states and counties get federal approval ("preclearance") before '
    'changing their voting rules. Section 4(b) chose them by voting tests and turnout in the 1960s and early 1970s. Congress '
    'renewed the law in 2006 for 25 years without changing that formula, and Shelby County, Alabama, challenged it.',
    'The Court held, 5-4, that the coverage formula in Section 4(b) is unconstitutional, which left Section 5 with no '
    'jurisdictions to cover. Justice Thomas would have struck down Section 5 too. Four Justices dissented.',
    [
        SIDE('court', 'No: the formula rests on old facts', 'Roberts, for the Court (5 Justices)',
             'Preclearance departs from two basic rules: states make their own laws without asking first, and all states are equal '
             'sovereigns. That was justified in 1965 by extraordinary discrimination, but it has to be justified again by conditions today.',
             [
                 A('veto', 'structure', 'The federal government has no general power to review state laws before they take effect.',
                   [Q(SC, 'The Federal Government does not, however, have a general right to review and veto state enactments before '
                          'they go into effect.')],
                   answers=['height']),
                 A('equal', 'structure', 'States are equal sovereigns, and the Act treats them differently.',
                   [Q(SC, 'And despite the tradition of equal sovereignty, the Act applies to only nine States (and several '
                          'additional counties).')]),
                 A('future', 'text', 'The Fifteenth Amendment looks forward; it does not punish past wrongs.',
                   [Q(SC, 'The Amendment is not designed to punish for the past; its purpose is to ensure a better future.')],
                   answers=['height']),
                 A('changed', 'facts', 'Conditions in the covered states have changed dramatically since 1965.',
                   [Q(SC, 'Nearly 50 years later, things have changed dramatically.'),
                    Q(SC, 'Coverage today is based on decades-old data and eradicated practices.')],
                   answers=['umbrella', 'second-gen']),
                 A('no-link', 'facts', 'Congress gathered a large record but did not use it to write the formula.',
                   [Q(SC, 'But a more fundamental problem remains: Congress did not use the record it compiled to shape a coverage '
                          'formula grounded in current conditions.')],
                   answers=['record']),
                 A('warned', 'precedent', 'The Court had warned Congress in 2009 that current burdens need current needs.',
                   [Q(SC, 'Congress could have updated the coverage formula at that time, but did not do so.')],
                   answers=['katzenbach']),
             ]),
        SIDE('dissent', 'Yes: the choice was for Congress', 'Ginsburg, dissenting (4 Justices)',
             'The Fifteenth Amendment gives Congress the job of ending race discrimination in voting. Congress held long hearings, '
             'found that the covered places still had the worst records, and chose to renew a remedy that was working.',
             [
                 A('height', 'text', 'Congress has its greatest power when it protects the vote from race discrimination.',
                   [Q(SC, 'When confronting the most constitutionally invidious form of discrimination, and the most fundamental '
                          'right in our democratic system, Congress’ power to act is at its height.', 'dissent:Ginsburg')],
                   answers=['veto']),
                 A('katzenbach', 'precedent', 'The equal-sovereignty principle had applied only to the admission of new states.',
                   [Q(SC, 'Today’s unprecedented extension of the equal-sovereignty principle outside its proper domain—the admission of new States—is capable of much mischief.', 'dissent:Ginsburg')],
                   answers=['equal', 'warned']),
                 A('record', 'facts', 'The Court passes over the record that Congress assembled.',
                   [Q(SC, 'The Court makes no genuine attempt to engage with the massive legislative record that Congress assembled.',
                      'dissent:Ginsburg')],
                   answers=['no-link']),
                 A('second-gen', 'facts', 'Discrimination now takes subtler forms, which preclearance was still stopping.',
                   [Q(SC, 'Efforts to reduce the impact of minority votes, in contrast to direct attempts to block access to the '
                          'ballot, are aptly described as “second-generation barriers” to minority voting.', 'dissent:Ginsburg')],
                   answers=['changed']),
                 A('restraint', 'structure', 'The Court should have left the decision with Congress.',
                   [Q(SC, 'Given a record replete with examples of denial or abridgment of a paramount federal right, the Court '
                          'should have left the matter where it belongs: in Congress’ bailiwick.', 'dissent:Ginsburg')],
                   answers=['future', 'no-link']),
                 A('umbrella', 'consequences', 'Ending a remedy because it works invites the problem back.',
                   [Q(SC, 'Throwing out preclearance when it has worked and is continuing to work to stop discriminatory changes is '
                          'like throwing away your umbrella in a rainstorm because you are not getting wet.', 'dissent:Ginsburg')],
                   answers=['changed']),
             ]),
    ],
    later=(None, 'With no formula in force, challenges moved to Section 2 of the Act, which applies nationwide. The Court read '
                 'Section 2 narrowly for voting rules in Brnovich (2021) and for district maps in Callais (2026).',
           ['2020/19-1257', '2025/24-109']),
)]
