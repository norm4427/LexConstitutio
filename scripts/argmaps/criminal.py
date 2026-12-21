"""Argument maps: criminal procedure and punishment. See scripts/argument_maps.py for the format."""
from argmaps.parts import Q, A, SIDE, MAP

M = {}

# ---------------------------------------------------------------------------------------------------------------
K = '1965/759'   # Miranda v. Arizona (1966)

M['self-incrimination'] = [MAP(
    'miranda', 'Must the police warn a suspect of his rights before questioning him in custody?', K,
    'Ernesto Miranda confessed after two hours alone with Phoenix police, who had not told him he could have a lawyer. His case was '
    'decided with three others. Until then, courts had asked whether a confession was voluntary, looking at everything that happened.',
    'The Court held, 5-4, that statements made in custody can\'t be used unless the police first gave warnings about silence and a '
    'lawyer, or used something equally effective. Justice Clark, who dissented in three of the four cases, would have kept a flexible '
    'test that counts missing warnings against the State.',
    [
        SIDE('court', 'Yes: questioning in custody is coercive without safeguards', 'Warren, for the Court (5 Justices)',
             'Being held alone by the police puts pressure on anyone to talk. The right to stay silent means little unless the suspect '
             'knows about it and can use it.',
             [
                 A('settings', 'text', 'The right not to incriminate oneself applies in the police station, not only in court.',
                   [Q(K, 'there can be no doubt that the Fifth Amendment privilege is available outside of criminal court proceedings and '
                         'serves to protect persons in all settings in which their freedom of action is curtailed in any significant way from '
                         'being compelled to incriminate themselves.')],
                   answers=['language']),
                 A('free-choice', 'facts', 'Custody itself presses people to talk.',
                   [Q(K, 'Unless adequate protective devices are employed to dispel the compulsion inherent in custodial surroundings, no '
                         'statement obtained from the defendant can truly be the product of his free choice.')],
                   answers=['blurt', 'manuals']),
                 A('fbi', 'consequences', 'The FBI already gave warnings and still solved crimes.',
                   [Q(K, 'The practice of the FBI can readily be emulated by state and local enforcement agencies.')],
                   answers=['killer', 'harmful']),
                 A('congress', 'structure', 'Legislatures may choose other safeguards that work as well.',
                   [Q(K, 'Congress and the States are free to develop their own safeguards for the privilege, so long as they are fully as '
                         'effective as those described above in informing accused persons of their right of silence and in affording a '
                         'continuous opportunity to exercise it.')],
                   answers=['reform']),
             ]),
        SIDE('harlan', 'No: ask whether the confession was voluntary', 'Harlan and White, dissenting (3 Justices)',
             'Neither the words of the Fifth Amendment nor the cases call for these rules. The old test already kept out coerced '
             'confessions, and the new one will lose honest ones.',
             [
                 A('language', 'history', 'Neither history nor the Amendment\'s words support the rule.',
                   [Q(K, 'has no significant support in the history of the privilege or in the language of the Fifth Amendment.', 'dissent:White')],
                   answers=['settings']),
                 A('blurt', 'text', 'The Amendment bars compelled confessions, not all confessions.',
                   [Q(K, 'Confessions and incriminating admissions, as such, are not forbidden evidence; only those which are compelled are '
                         'banned.', 'dissent:White')],
                   answers=['free-choice']),
                 A('utopian', 'precedent', 'The rules aim past coercion, at a perfect freedom the law never required.',
                   [Q(K, 'The aim in short is toward "voluntariness" in a utopian sense, or to view it from a different angle, voluntariness '
                         'with a vengeance.', 'dissent:Harlan')]),
                 A('reform', 'structure', 'A fixed constitutional rule shuts down other reforms.',
                   [Q(K, 'the practical effect of the decision made today must inevitably be to handicap seriously sound efforts at reform, not '
                         'least by removing options necessary to a just compromise of competing interests.', 'dissent:Harlan')],
                   answers=['congress']),
                 A('harmful', 'consequences', 'The country will pay for the decision in unsolved crimes.',
                   [Q(K, 'I believe the decision of the Court represents poor constitutional law and entails harmful consequences for the '
                         'country at large.', 'dissent:Harlan')],
                   answers=['fbi']),
                 A('killer', 'consequences', 'Some guilty people will go free and offend again.',
                   [Q(K, 'In some unknown number of cases the Court\'s rule will return a killer, a rapist or other criminal to the streets and '
                         'to the environment which produced him, to repeat his crime whenever it pleases him.', 'dissent:White')],
                   answers=['fbi']),
             ]),
        SIDE('clark', 'Not as a fixed rule: weigh missing warnings against the State', 'Clark, dissenting in part',
             'Police should warn suspects, and the State should have to prove a confession was voluntary if they do not. A detailed code '
             'should wait until more is known about how it would work.',
             [
                 A('too-far', 'structure', 'The Court went too far with too little evidence.',
                   [Q(K, 'its opinion goes too far on too little, while my dissenting brethren do not go quite far enough.', 'dissent:Clark')]),
                 A('manuals', 'facts', 'The police manuals the Court relied on were not shown to be in real use.',
                   [Q(K, 'merely writings in this field by professors and some police officers.', 'dissent:Clark')],
                   answers=['free-choice']),
             ]),
    ],
    (None, 'Congress tried to bring back the old test, and in 2000 the Court refused, 7-2, holding that Miranda is a constitutional rule '
           'Congress can\'t overturn. In 2022 it held that a missing warning does not by itself let a suspect sue the officer.',
     ['1999/99-5525', '2021/21-499']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2008/07-591'   # Melendez-Diaz v. Massachusetts (2009)

M['confrontation'] = [MAP(
    'melendez-diaz', 'Can the prosecution use a lab report without calling the analyst to testify?', K,
    'At Luis Melendez-Diaz\'s drug trial, Massachusetts proved that the seized powder was cocaine with sworn certificates from state lab '
    'analysts, who never appeared. The Sixth Amendment gives the accused the right "to be confronted with the witnesses against him". '
    'Crawford (2004) had held that this covers "testimonial" statements.',
    'The Court held, 5-4, that the certificates were testimonial, so the defendant had a right to question the analysts. The majority '
    'crossed the usual lines: Scalia, Stevens, Souter, Thomas and Ginsburg.',
    [
        SIDE('court', 'No: the analyst is a witness and must be available for questioning', 'Scalia, for the Court (5 Justices)',
             'A sworn statement made to prove a fact at trial is testimony. The Constitution\'s way of testing testimony is '
             'cross-examination, even when the evidence is scientific.',
             [
                 A('witnesses', 'precedent', 'This is a simple application of Crawford.',
                   [Q(K, 'In short, under our decision in Crawford the analysts’ affidavits were testimonial statements, and the analysts were '
                         '“witnesses” for purposes of the Sixth Amendment.')],
                   answers=['ninety', 'conventional']),
                 A('two-classes', 'text', 'The Amendment knows only witnesses for and against; there is no third kind.',
                   [Q(K, 'The text of the Amendment contemplates two classes of witnesses—those against the defendant and those in his favor.')],
                   answers=['word', 'conventional']),
                 A('incompetent', 'consequences', 'Questioning catches careless analysts as well as dishonest ones.',
                   [Q(K, 'Confrontation is designed to weed out not only the fraudulent analyst, but the incompetent one as well.')],
                   answers=['errors']),
                 A('neutral', 'facts', 'Forensic testing is not always neutral or reliable.',
                   [Q(K, 'Nor is it evident that what respondent calls “neutral scientific testing” is as neutral or as reliable as respondent '
                         'suggests.')],
                   answers=['errors']),
                 A('binding', 'structure', 'Inconvenience is no reason to set a constitutional right aside.',
                   [Q(K, 'The Confrontation Clause — like those other constitutional provisions — is binding, and we may not disregard it at our '
                         'convenience.')],
                   answers=['windfall']),
                 A('sky', 'consequences', 'Many States already work this way without trouble.',
                   [Q(K, 'Perhaps the best indication that the sky will not fall after today’s decision is that it has not done so already.')],
                   answers=['windfall']),
             ]),
        SIDE('dissent', 'Yes: the clause is about people who saw the crime or the defendant', 'Kennedy, dissenting (4 Justices)',
             'An analyst who tests a sample has no knowledge of the defendant. Lab results had come in without live testimony for generations, '
             'and calling analysts to court will cost much and improve little.',
             [
                 A('word', 'text', '"Testimonial" is the Court\'s own word, not the Constitution\'s.',
                   [Q(K, 'The Court’s reliance on the word “testimonial” is of little help, of course, for that word does not appear in the text '
                         'of the Clause.', 'dissent:Kennedy')],
                   answers=['two-classes']),
                 A('conventional', 'history', 'The Framers had ordinary witnesses in mind.',
                   [Q(K, 'There is no evidence that the Framers understood the Clause to extend to unconventional witnesses.', 'dissent:Kennedy')],
                   answers=['witnesses', 'two-classes']),
                 A('ninety', 'precedent', 'The Court discarded a rule courts had long followed.',
                   [Q(K, 'The Court sweeps away an accepted rule governing the admission of scientific evidence.', 'dissent:Kennedy')],
                   answers=['witnesses']),
                 A('errors', 'consequences', 'Cross-examination is a poor way to find lab mistakes.',
                   [Q(K, 'The Confrontation Clause is not designed, and does not serve, to detect errors in scientific tests.', 'dissent:Kennedy')],
                   answers=['incompetent', 'neutral']),
                 A('windfall', 'consequences', 'Defendants gain a tactical prize with no benefit to fairness.',
                   [Q(K, 'The Court’s holding is a windfall to defendants, one that is unjustified by any demonstrated deficiency in trials, any '
                         'well-understood historical requirement, or any established constitutional precedent.', 'dissent:Kennedy')],
                   answers=['binding', 'sky']),
             ]),
    ],
    ('experts', 'The Court has kept the rule and extended it: a different analyst can\'t stand in for the one who did the test, and in '
                '2024 it held that an expert can\'t pass along an absent analyst\'s statements as the basis for an opinion when they matter '
                'only if true.', ['2010/09-10876', '2023/22-899']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2004/03-633'   # Roper v. Simmons (2005)

M['punishment'] = [MAP(
    'roper', 'Does the Eighth Amendment forbid executing someone for a crime committed before age 18?', K,
    'Christopher Simmons planned and carried out a murder at 17 and was sentenced to death in Missouri. In 1989 the Court had allowed the '
    'death penalty for 16- and 17-year-olds. In 2002, in Atkins, it barred executing people with intellectual disabilities, relying on a '
    'national consensus and its own judgment.',
    'The Court held, 5-4, that no one may be executed for a crime committed before turning 18, and overruled its 1989 decision. Justice '
    'O\'Connor dissented on the evidence, and Justice Scalia on the method as well.',
    [
        SIDE('court', 'Yes: juveniles are less to blame, and the country has moved away from it', 'Kennedy, for the Court (5 Justices)',
             'What counts as cruel and unusual depends on society\'s evolving standards. Most States had rejected the practice, and young '
             'people are less mature, more easily influenced and more able to change.',
             [
                 A('consensus', 'facts', 'Most States forbid it, and those that allow it rarely use it.',
                   [Q(K, 'A majority of States have rejected the imposition of the death penalty on juvenile offenders under 18, and we now hold '
                         'this is required by the Eighth Amendment.')],
                   answers=['changed', 'less-half']),
                 A('reform', 'facts', 'A young person\'s character is still forming.',
                   [Q(K, 'From a moral standpoint it would be misguided to equate the failings of a minor with those of an adult, for a greater '
                         'possibility exists that a minor’s character deficiencies will be reformed.')],
                   answers=['aggregate']),
                 A('risk', 'consequences', 'Case-by-case sentencing risks executing someone who was too immature to deserve it.',
                   [Q(K, 'An unacceptable likelihood exists that the brutality or cold-blooded nature of any particular crime would '
                         'overpower mitigating arguments based on youth as a matter of course, even where the juvenile offender’s '
                         'objective immaturity, vulnerability, and lack of true depravity should require a sentence less severe than '
                         'death.')],
                   answers=['aggregate', 'weigh', 'juries']),
                 A('line', 'structure', 'Eighteen is where society already draws the line.',
                   [Q(K, 'The age of 18 is the point where society draws the line for many purposes between childhood and adulthood.')]),
                 A('world', 'precedent', 'Other nations\' views do not control the answer but do support it.',
                   [Q(K, 'The opinion of the world community, while not controlling our outcome, does provide respected and significant '
                         'confirmation for our own conclusions.')],
                   answers=['alien']),
             ]),
        SIDE('oconnor', 'Not on this evidence', 'O\'Connor, dissenting',
             'The Court\'s method is right, but the proof falls short. Little had changed since 1989, and some 17-year-old killers are mature '
             'enough that a jury could find them fully to blame.',
             [
                 A('changed', 'facts', 'Too little had changed since the Court last decided the question.',
                   [Q(K, 'On this record—and especially in light of the fact that so little has changed since our recent decision in Stanford—I '
                         'would not substitute our judgment about the moral propriety of capital punishment for 17-year-old murderers for the '
                         'judgments of the Nation’s legislatures.', 'dissent:O’Connor')],
                   answers=['consensus']),
                 A('aggregate', 'facts', 'Averages about young people do not hold for every offender.',
                   [Q(K, 'The Court’s analysis is premised on differences in the aggregate between juveniles and adults, which frequently do not '
                         'hold true when comparing individuals.', 'dissent:O’Connor')],
                   answers=['reform']),
                 A('weigh', 'consequences', 'No one has shown that juries fail to weigh youth.',
                   [Q(K, 'Nor has it been shown that capital sentencing juries are incapable of accurately assessing a youthful defendant’s '
                         'maturity or of giving due weight to the mitigating characteristics associated with youth.', 'dissent:O’Connor')],
                   answers=['risk']),
             ]),
        SIDE('scalia', 'No: judges may not update the Amendment', 'Scalia, dissenting (3 Justices)',
             'The Constitution did not change in 15 years. Even on the Court\'s own terms, fewer than half of the States with a death penalty '
             'is no consensus, and foreign law has no place in the answer.',
             [
                 A('mockery', 'history', 'The meaning of the Constitution does not change in 15 years.',
                   [Q(K, 'What a mockery today’s opinion makes of Hamilton’s expectation, announcing the Court’s conclusion that the meaning of our '
                         'Constitution has changed over the past 15 years—not, mind you, that this Court’s decision 15 years ago was wrong, but '
                         'that the Constitution has changed.', 'dissent:Scalia')]),
                 A('less-half', 'facts', 'Fewer than half of the death penalty States is not a national consensus.',
                   [Q(K, 'Words have no meaning if the views of less than 50% of death penalty States can constitute a national consensus.',
                      'dissent:Scalia')],
                   answers=['consensus']),
                 A('nine', 'structure', 'Nine lawyers should not act as the nation\'s conscience.',
                   [Q(K, 'By what conceivable warrant can nine lawyers presume to be the authoritative conscience of the Nation?', 'dissent:Scalia')],
                   answers=['line']),
                 A('juries', 'structure', 'Juries speak for the community\'s values; the Court does not.',
                   [Q(K, 'For a similar reason we have, in our determination of society’s moral standards, consulted the practices of '
                         'sentencing juries: Juries “ ‘maintain a link between contemporary community values and the penal system’ ” that this '
                         'Court cannot claim for itself.', 'dissent:Scalia')],
                   answers=['risk']),
                 A('alien', 'precedent', 'Foreign law is cited only when it agrees.',
                   [Q(K, 'To invoke alien law when it agrees with one’s own thinking, and ignore it otherwise, is not reasoned decisionmaking, but '
                         'sophistry.', 'dissent:Scalia')],
                   answers=['world']),
             ]),
    ],
    (None, 'The Court built on Roper: no life without parole for juveniles whose crimes did not involve killing (Graham), and no mandatory '
           'life without parole for any juvenile (Miller). In 2021 it held that a judge need not find a juvenile beyond reform before '
           'choosing that sentence.', ['2009/08-7412', '2011/10-9646', '2020/18-1259']))]

# ---------------------------------------------------------------------------------------------------------------
K = '2019/18-5924'   # Ramos v. Louisiana (2020)

M['trial-rights'] = [MAP(
    'ramos', 'Can a State convict someone of a serious crime when the jury is not unanimous?', K,
    'A Louisiana jury voted 10-2 to convict Evangelisto Ramos of murder, and he was sentenced to life without parole. Only Louisiana and '
    'Oregon had allowed such verdicts. In Apodaca (1972) a divided Court had let them stand, although five Justices agreed then that the '
    'Sixth Amendment requires unanimity.',
    'The Court held, 6-3, that the Constitution requires a unanimous verdict for a serious crime in state courts, as in federal courts. The '
    'main fight was over precedent: whether Apodaca bound the Court, and whether it should be overruled.',
    [
        SIDE('court', 'No: "trial by jury" has always meant a unanimous jury', 'Gorsuch, for the Court; Kavanaugh and others concurring (6 Justices)',
             'The common law, the founding-era States and the Court\'s own opinions all treated unanimity as part of a jury trial. Apodaca was '
             'an outlier, and keeping it would mean keeping a conviction that no one defends as constitutional.',
             [
                 A('meant', 'history', 'In 1791 a jury trial meant a unanimous jury.',
                   [Q(K, 'All this overlooks the fact that, at the time of the Sixth Amendment’s adoption, the right to trial by jury included a '
                         'right to a unanimous verdict.')]),
                 A('race', 'history', 'The rules were adopted to weaken the votes of Black and other minority jurors.',
                   [Q(K, 'courts in both Louisiana and Oregon have frankly acknowledged that race was a motivating factor in the adoption of their '
                         'States’ respective nonunanimity rules.')],
                   answers=['origins']),
                 A('balance', 'structure', 'Judges may not weigh whether an old right is still useful.',
                   [Q(K, 'As judges, it is not our role to reassess whether the right to a unanimous jury is “important enough” to retain.')]),
                 A('same', 'precedent', 'A right in the Bill of Rights means the same thing in state court.',
                   [Q(K, 'if the Sixth Amendment’s right to a jury trial requires a unanimous verdict to support a conviction in federal court, it '
                         'requires no less in state court.')]),
                 A('egregious', 'precedent', 'Apodaca was plainly wrong, harmful and safe to overrule.',
                   [Q(K, 'In sum, Apodaca is egregiously wrong, it has significant negative consequences, and overruling it would not unduly upset '
                         'reliance interests.', 'concurrence:Kavanaugh')],
                   answers=['rough', 'reliance']),
                 A('perpetuate', 'consequences', 'The cost of retrials can\'t justify keeping a known mistake.',
                   [Q(K, 'But it is something else entirely to perpetuate something we all know to be wrong only because we fear the consequences of '
                         'being right.', 'plurality:Gorsuch')],
                   answers=['burden', 'reliance']),
             ]),
        SIDE('dissent', 'Leave the precedent alone', 'Alito, dissenting (3 Justices)',
             'Whatever the right answer would have been in 1972, two States relied on Apodaca for almost fifty years. The Court gave weak '
             'reasons for casting it aside.',
             [
                 A('rough', 'precedent', 'The Court gave little respect to its own precedent.',
                   [Q(K, 'The doctrine of stare decisis gets rough treatment in today’s decision.', 'dissent:Alito')],
                   answers=['egregious']),
                 A('reliance', 'consequences', 'Two States had relied on the rule in thousands of trials.',
                   [Q(K, 'By striking down a precedent upon which there has been massive and entirely reasonable reliance, the majority sets an '
                         'important precedent about stare decisis.', 'dissent:Alito')],
                   answers=['egregious', 'perpetuate']),
                 A('origins', 'facts', 'Louisiana adopted the rule again in 1974, and no one showed a racist motive then.',
                   [Q(K, 'The majority makes no effort to show either that the delegates to the constitutional convention retained the rule for '
                         'discriminatory purposes or that proponents of the new Constitution made racial appeals when approval was submitted to the '
                         'people.', 'dissent:Alito')],
                   answers=['race']),
                 A('burden', 'consequences', 'Courts in both States face a wave of retrials.',
                   [Q(K, 'imposes a potentially crushing burden on the courts and criminal justice systems of those States.', 'dissent:Alito')],
                   answers=['perpetuate']),
             ]),
    ],
    (None, 'In 2021 the Court held that Ramos does not reach back to help prisoners whose appeals were already over. In 2024 it relied on the '
           'same history of unanimous juries to hold that a jury must decide whether past crimes were separate occasions for a longer '
           'sentence.', ['2020/19-5807', '2023/23-370']))]
