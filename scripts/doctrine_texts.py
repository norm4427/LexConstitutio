"""The governing text for each doctrine page (#/doctrines/<id>): constitutional clauses, U.S. Code sections and key
opinion passages. Read by build_doctrine_texts.py, which checks every quotation verbatim against its source before
writing docs/data/doctrine-texts.js.

  con  [(clause id, excerpt or None[, words to highlight])]  None shows the whole clause unit; an excerpt must
       appear word for word in the National Archives text the site already carries
  usc  [(title, section, excerpt)]  checked against the site's U.S. Code text (R2 mirror of the OLRC release)
  ops  [(citation, quote, opinion)]  opinion '' means the opinion of the Court (or plurality / per curiam); otherwise
       'concurrence:Name' or 'dissent:Name'. Checked against the opinion text the site serves (Caselaw Access Project
       or supremecourt.gov slip opinions); only whitespace may differ.
Narrower doctrines with no 'con' entry show their parent's clauses. Picks by Claude (Dec 17, 2026).
"""

T = {}
def t(id, con=(), usc=(), ops=()):
    T[id] = dict(con=list(con), usc=list(usc), ops=list(ops))

AM1 = ('free-speech', None)   # whole First Amendment unit

# ---------------------------------------------------------------- Foundations
t('judicial-review',
  con=[('supremacy', None), ('cases-controversies', 'The judicial Power shall extend to all Cases, in Law and Equity, arising under this Constitution, the Laws of the United States, and Treaties made, or which shall be made, under their Authority')],
  usc=[('28', '1257', 'Final judgments or decrees rendered by the highest court of a State in which a decision could be had, may be reviewed by the Supreme Court by writ of certiorari where the validity of a treaty or statute of the United States is drawn in question')],
  ops=[('5 U.S. 137', 'It is emphatically the province and duty of the judicial department to say what the law is.', ''),
       ('358 U.S. 1', 'the federal judiciary is supreme in the exposition of the law of the Constitution', '')])
t('interpretation',
  con=[('ninth-amendment', None), ('article-v', 'The Congress, whenever two thirds of both Houses shall deem it necessary, shall propose Amendments to this Constitution')],
  ops=[('17 U.S. 316', 'we must never forget, that it is a constitution we are expounding', ''),
       ('252 U.S. 416', 'The case before us must be considered in the light of our whole experience and not merely in that of what was said a hundred years ago.', ''),
       ('554 U.S. 570', 'Constitutional rights are enshrined with the scope they were understood to have when the people adopted them', '')])
t('incorporation',
  con=[('due-process-14', None)],
  ops=[('32 U.S. 243', 'the fifth amendment must be understood as restraining the power of the general government, not as applicable to the states', ''),
       ('391 U.S. 145', 'fundamental to the American scheme of justice', ''),
       ('561 U.S. 742', 'the Due Process Clause of the Fourteenth Amendment incorporates the Second Amendment right recognized in Heller', '')])
t('state-action',
  con=[('privileges-or-immunities', 'No State shall make or enforce any law which shall abridge the privileges or immunities of citizens of the United States; nor shall any State deprive any person of life, liberty, or property, without due process of law; nor deny to any person within its jurisdiction the equal protection of the laws.', 'No State shall')],
  usc=[('42', '1983', 'Every person who, under color of any statute, ordinance, regulation, custom, or usage, of any State or Territory or the District of Columbia, subjects, or causes to be subjected, any citizen of the United States or other person within the jurisdiction thereof to the deprivation of any rights, privileges, or immunities secured by the Constitution and laws, shall be liable to the party injured')],
  ops=[('109 U.S. 3', 'Individual invasion of individual rights is not the subject-matter of the amendment.', ''),
       ('334 U.S. 1', 'the action of state courts and judicial officers in their official capacities is to be regarded as action of the State within the meaning of the Fourteenth Amendment', '')])

# ---------------------------------------------------------------- Judicial power
t('standing',
  con=[('cases-controversies', None)],
  usc=[('5', '702', 'A person suffering legal wrong because of agency action, or adversely affected or aggrieved by agency action within the meaning of a relevant statute, is entitled to judicial review thereof.')],
  ops=[('504 U.S. 555', 'the irreducible constitutional minimum of standing contains three elements', ''),
       ('141 S. Ct. 2190', 'No concrete harm, no standing.', '')])
t('sovereign-immunity',
  con=[('eleventh-amendment', None)],
  ops=[('527 U.S. 706', "the States' immunity from suit is a fundamental aspect of the sovereignty which the States enjoyed before the ratification of the Constitution, and which they retain today", ''),
       ('134 U.S. 1', 'The suability of a State without its consent was a thing unknown to the law.', '')])
t('federal-jurisdiction',
  con=[('judicial-vesting', None), ('original-jurisdiction', 'In all the other Cases before mentioned, the supreme Court shall have appellate Jurisdiction, both as to Law and Fact, with such Exceptions, and under such Regulations as the Congress shall make.'), ('habeas', None)],
  usc=[('28', '1331', 'The district courts shall have original jurisdiction of all civil actions arising under the Constitution, laws, or treaties of the United States.')],
  ops=[('74 U.S. 506', 'Without jurisdiction the court cannot proceed at all in any cause.', '')])

# ---------------------------------------------------------------- Congress & federalism
t('commerce-clause',
  con=[('commerce', None), ('necessary-proper', None)],
  ops=[('22 U.S. 1', 'Commerce, undoubtedly, is traffic, but it is something more: it is intercourse.', ''),
       ('514 U.S. 549', 'We start with first principles. The Constitution creates a Federal Government of enumerated powers.', '')])
t('dormant-commerce',
  con=[('commerce', None)],
  ops=[('397 U.S. 137', 'the burden imposed on such commerce is clearly excessive in relation to the putative local benefits', ''),
       ('437 U.S. 617', 'whatever New Jersey\'s ultimate purpose, it may not be accomplished by discriminating against articles of commerce coming from outside the State unless there is some reason, apart from their origin, to treat them differently', '')])
t('spending-taxing',
  con=[('taxing-spending', None), ('sixteenth-amendment', None)],
  ops=[('297 U.S. 1', 'the power of Congress to authorize expenditure of public moneys for public purposes is not limited by the direct grants of legislative power found in the Constitution', ''),
       ('483 U.S. 203', 'the constitutional limitations on Congress when exercising its spending power are less exacting than those on its authority to regulate directly', '')])
t('anticommandeering',
  con=[('tenth-amendment', None)],
  ops=[('505 U.S. 144', 'The Federal Government may not compel the States to enact or administer a federal regulatory program.', ''),
       ('521 U.S. 898', "The Federal Government may neither issue directives requiring the States to address particular problems, nor command the States' officers, or those of their political subdivisions, to administer or enforce a federal regulatory program.", '')])
t('preemption',
  con=[('supremacy', None)],
  ops=[('312 U.S. 52', 'stands as an obstacle to the accomplishment and execution of the full purposes and objectives of Congress', ''),
       ('331 U.S. 218', 'the historic police powers of the States were not to be superseded by the Federal Act unless that was the clear and manifest purpose of Congress', '')])
t('section-five',
  con=[('enforcement-14', None), ('thirteenth-enforcement', None), ('fifteenth-enforcement', None)],
  ops=[('521 U.S. 507', 'There must be a congruence and proportionality between the injury to be prevented or remedied and the means adopted to that end.', ''),
       ('383 U.S. 301', 'As against the reserved powers of the States, Congress may use any rational means to effectuate the constitutional prohibition of racial discrimination in voting.', '')])

# ---------------------------------------------------------------- Executive & separation of powers
t('separation-of-powers',
  con=[('legislative-vesting', None), ('executive-vesting', 'The executive Power shall be vested in a President of the United States of America.'), ('judicial-vesting', 'The judicial Power of the United States, shall be vested in one supreme Court, and in such inferior Courts as the Congress may from time to time ordain and establish.')],
  ops=[('343 U.S. 579', 'When the President acts pursuant to an express or implied authorization of Congress, his authority is at its maximum, for it includes all that he possesses in his own right plus all that Congress can delegate.', 'concurrence:Jackson'),
       ('487 U.S. 654', 'But this wolf comes as a wolf.', 'dissent:Scalia')])
t('appointments-removal',
  con=[('appointments', None), ('take-care', None)],
  ops=[('295 U.S. 602', 'The authority of Congress, in creating quasi-legislative or quasi-judicial agencies, to require them to act in discharge of their duties independently of executive control cannot well be doubted', ''),
       ('561 U.S. 477', 'The President cannot "take Care that the Laws be faithfully executed" if he cannot oversee the faithfulness of the officers who execute them.', '')])
t('administrative-state',
  con=[('legislative-vesting', None)],
  usc=[('5', '706', 'To the extent necessary to decision and when presented, the reviewing court shall decide all relevant questions of law, interpret constitutional and statutory provisions, and determine the meaning or applicability of the terms of an agency action.')],
  ops=[('276 U.S. 394', 'If Congress shall lay down by legislative act an intelligible principle to which the person or body authorized to fix such rates is directed to conform, such legislative action is not a forbidden delegation of legislative power.', ''),
       ('144 S. Ct. 2244', 'The deference that Chevron requires of courts reviewing agency action cannot be squared with the APA.', '')])
t('war-foreign-affairs',
  con=[('war-powers', None), ('commander-in-chief', 'The President shall be Commander in Chief of the Army and Navy of the United States, and of the Militia of the several States, when called into the actual Service of the United States')],
  usc=[('50', '1541', 'The constitutional powers of the President as Commander-in-Chief to introduce United States Armed Forces into hostilities, or into situations where imminent involvement in hostilities is clearly indicated by the circumstances, are exercised only pursuant to (1) a declaration of war, (2) specific statutory authorization, or (3) a national emergency created by attack upon the United States, its territories or possessions, or its armed forces.')],
  ops=[('299 U.S. 304', 'the very delicate, plenary and exclusive power of the President as the sole organ of the federal government in the field of international relations', ''),
       ('343 U.S. 579', 'When the President takes measures incompatible with the expressed or implied will of Congress, his power is at its lowest ebb', 'concurrence:Jackson')])
t('presidential-immunity',
  con=[('executive-vesting', 'The executive Power shall be vested in a President of the United States of America.'), ('impeachment', None)],
  ops=[('418 U.S. 683', 'neither the doctrine of separation of powers, nor the need for confidentiality of high-level communications, without more, can sustain an absolute, unqualified Presidential privilege of immunity from judicial process under all circumstances', ''),
       ('144 S. Ct. 2312', 'The President is not above the law.', '')])

# ---------------------------------------------------------------- Liberty & equality
t('equal-protection',
  con=[('equal-protection', None)],
  usc=[('42', '2000d', 'No person in the United States shall, on the ground of race, color, or national origin, be excluded from participation in, be denied the benefits of, or be subjected to discrimination under any program or activity receiving Federal financial assistance.')],
  ops=[('347 U.S. 483', 'Separate educational facilities are inherently unequal.', ''),
       ('163 U.S. 537', 'Our Constitution is color-blind, and neither knows nor tolerates classes among citizens.', 'dissent:Harlan')])
t('affirmative-action',
  con=[('equal-protection', None)],
  usc=[('42', '2000d', 'No person in the United States shall, on the ground of race, color, or national origin, be excluded from participation in, be denied the benefits of, or be subjected to discrimination under any program or activity receiving Federal financial assistance.')],
  ops=[('600 U.S. 181', 'Eliminating racial discrimination means eliminating all of it.', ''),
       ('539 U.S. 306', 'We expect that 25 years from now, the use of racial preferences will no longer be necessary to further the interest approved today.', '')])
t('substantive-due-process',
  con=[('due-process-14', None), ('ninth-amendment', None)],
  ops=[('521 U.S. 702', "deeply rooted in this Nation's history and tradition", ''),
       ('381 U.S. 479', 'specific guarantees in the Bill of Rights have penumbras, formed by emanations from those guarantees that help give them life and substance', ''),
       ('142 S. Ct. 2228', 'The Constitution makes no reference to abortion, and no such right is implicitly protected by any constitutional provision', '')])
t('procedural-due-process',
  con=[('due-process-5', None), ('due-process-14', None)],
  ops=[('424 U.S. 319', 'identification of the specific dictates of due process generally requires consideration of three distinct factors', ''),
       ('339 U.S. 306', 'notice reasonably calculated, under all the circumstances, to apprise interested parties of the pendency of the action and afford them an opportunity to present their objections', '')])
t('economic-liberty',
  con=[('contract-clause', None), ('due-process-14', None)],
  ops=[('198 U.S. 45', "The Fourteenth Amendment does not enact Mr. Herbert Spencer's Social Statics.", 'dissent:Holmes'),
       ('348 U.S. 483', 'The day is gone when this Court uses the Due Process Clause of the Fourteenth Amendment to strike down state laws, regulatory of business and industrial conditions, because they may be unwise, improvident, or out of harmony with a particular school of thought.', '')])
t('takings',
  con=[('takings', None)],
  ops=[('260 U.S. 393', 'if regulation goes too far it will be recognized as a taking', ''),
       ('364 U.S. 40', 'to bar Government from forcing some people alone to bear public burdens which, in all fairness and justice, should be borne by the public as a whole', '')])
t('second-amendment',
  con=[('second-amendment', None)],
  ops=[('554 U.S. 570', 'the Second Amendment conferred an individual right to keep and bear arms', ''),
       ('142 S. Ct. 2111', "the government must demonstrate that the regulation is consistent with this Nation's historical tradition of firearm regulation", '')])
t('voting',
  con=[('fifteenth-amendment', None), ('nineteenth-amendment', None), ('elections-clause', None)],
  usc=[('52', '10301', 'No voting qualification or prerequisite to voting or standard, practice, or procedure shall be imposed or applied by any State or political subdivision in a manner which results in a denial or abridgement of the right of any citizen of the United States to vote on account of race or color')],
  ops=[('377 U.S. 533', 'Legislators represent people, not trees or acres.', ''),
       ('570 U.S. 529', 'history did not end in 1965', ''),
       ('139 S. Ct. 2484', 'partisan gerrymandering claims present political questions beyond the reach of the federal courts', '')])
t('campaign-finance',
  con=[AM1],
  ops=[('558 U.S. 310', 'If the First Amendment has any force, it prohibits Congress from fining or jailing citizens, or associations of citizens, for simply engaging in political speech.', '')])

# ---------------------------------------------------------------- Speech & religion
t('free-speech',
  con=[AM1],
  ops=[('250 U.S. 616', 'the best test of truth is the power of the thought to get itself accepted in the competition of the market', 'dissent:Holmes'),
       ('376 U.S. 254', 'debate on public issues should be uninhibited, robust, and wide-open', ''),
       ('319 U.S. 624', 'If there is any fixed star in our constitutional constellation, it is that no official, high or petty, can prescribe what shall be orthodox in politics, nationalism, religion, or other matters of opinion', '')])
t('free-exercise',
  con=[('free-exercise', None)],
  usc=[('42', '2000bb-1', "Government shall not substantially burden a person's exercise of religion even if the burden results from a rule of general applicability")],
  ops=[('494 U.S. 872', 'the right of free exercise does not relieve an individual of the obligation to comply with a "valid and neutral law of general applicability', ''),
       ('141 S. Ct. 1868', 'The creation of a formal mechanism for granting exceptions renders a policy not generally applicable, regardless whether any exceptions have been given', '')])
t('establishment',
  con=[('establishment', None), ('religious-test', None)],
  ops=[('330 U.S. 1', 'The First Amendment has erected a wall between church and state. That wall must be kept high and impregnable.', ''),
       ('142 S. Ct. 2407', 'this Court long ago abandoned Lemon and its endorsement test offshoot', '')])

# ---------------------------------------------------------------- Criminal procedure
t('fourth-amendment',
  con=[('fourth-amendment', None)],
  ops=[('389 U.S. 347', 'the Fourth Amendment protects people, not places', ''),
       ('389 U.S. 347', 'that society is prepared to recognize as "reasonable."', 'concurrence:Harlan'),
       ('367 U.S. 643', 'all evidence obtained by searches and seizures in violation of the Constitution is, by that same authority, inadmissible in a state court', '')])
t('self-incrimination',
  con=[('self-incrimination', None)],
  usc=[('18', '3501', 'In any criminal prosecution brought by the United States or by the District of Columbia, a confession, as defined in subsection (e) hereof, shall be admissible in evidence if it is voluntarily given.')],
  ops=[('384 U.S. 436', 'he has the right to remain silent, that anything he says can be used against him in a court of law, that he has the right to the presence of an attorney, and that if he cannot afford an attorney one will be appointed for him prior to any questioning if he so desires', ''),
       ('530 U.S. 428', 'Miranda announced a constitutional rule that Congress may not supersede legislatively.', '')])
t('trial-rights',
  con=[('sixth-trial', None), ('criminal-jury-venue', 'The Trial of all Crimes, except in Cases of Impeachment, shall be by Jury')],
  ops=[('372 U.S. 335', 'any person haled into court, who is too poor to hire a lawyer, cannot be assured a fair trial unless counsel is provided for him', ''),
       ('391 U.S. 145', 'trial by jury in criminal cases is fundamental to the American scheme of justice', '')])
t('punishment',
  con=[('eighth-amendment', None)],
  ops=[('356 U.S. 86', 'evolving standards of decency that mark the progress of a maturing society', ''),
       ('428 U.S. 153', 'the punishment of death does not invariably violate the Constitution', '')])

# ---------------------------------------------------------------- Narrower doctrines (no 'con': the parent's clauses show)
t('munsingwear-vacatur', ops=[('340 U.S. 36', 'The established practice of the Court in dealing with a civil case from a court in the federal system which has become moot while on its way here or pending our decision on the merits is to reverse or vacate the judgment below and remand with a direction to dismiss.', '')])
t('capable-of-repetition', ops=[('219 U.S. 498', 'capable of repetition, yet evading review', '')])
t('voluntary-cessation', ops=[('528 U.S. 167', 'A case might become moot if subsequent events made it absolutely clear that the allegedly wrongful behavior could not reasonably be expected to recur.', '')])
t('taxpayer-standing', con=[('taxing-spending', None), ('establishment', None)], ops=[('392 U.S. 83', 'a taxpayer will have standing consistent with Article III to invoke federal judicial power when he alleges that congressional action under the taxing and spending clause is in derogation of those constitutional provisions which operate to restrict the exercise of the taxing and spending power', '')])
t('organizational-standing', ops=[('432 U.S. 333', "an association has standing to bring suit on behalf of its members when: (a) its members would otherwise have standing to sue in their own right; (b) the interests it seeks to protect are germane to the organization's purpose; and (c) neither the claim asserted nor the relief requested requires the participation of individual members in the lawsuit", '')])
t('political-question', ops=[('369 U.S. 186', 'a textually demonstrable constitutional commitment of the issue to a coordinate political department', '')])
t('ripeness', ops=[('387 U.S. 136', 'the fitness of the issues for judicial decision and the hardship to the parties of withholding court consideration', '')])
t('ex-parte-young', ops=[('209 U.S. 123', 'he is in that case stripped of his official or representative character and is subjected in his person to the consequences of his individual conduct', '')])
t('abrogation', con=[('eleventh-amendment', None), ('enforcement-14', None)], ops=[('517 U.S. 44', 'Article I cannot be used to circumvent the constitutional limitations placed upon federal jurisdiction', '')])
t('younger-abstention', ops=[('401 U.S. 37', 'the notion of "comity," that is, a proper respect for state functions', '')])
t('rooker-feldman', usc=[('28', '1257', 'Final judgments or decrees rendered by the highest court of a State in which a decision could be had, may be reviewed by the Supreme Court by writ of certiorari')],
  ops=[('544 U.S. 280', "cases brought by state-court losers complaining of injuries caused by state-court judgments rendered before the district court proceedings commenced and inviting district court review and rejection of those judgments", '')])
t('adequate-state-grounds', usc=[('28', '1257', 'Final judgments or decrees rendered by the highest court of a State in which a decision could be had, may be reviewed by the Supreme Court by writ of certiorari')],
  ops=[('463 U.S. 1032', 'If a state court chooses merely to rely on federal precedents as it would on the precedents of all other jurisdictions, then it need only make clear by a plain statement in its judgment or opinion that the federal cases are being used only for the purpose of guidance', '')])
t('habeas-procedural-default', con=[('habeas', None)],
  usc=[('28', '2254', 'shall not be granted with respect to any claim that was adjudicated on the merits in State court proceedings unless the adjudication of the claim')])
t('suspension-clause', con=[('habeas', None)], ops=[('553 U.S. 723', 'The Framers viewed freedom from unlawful restraint as a fundamental precept of liberty, and they understood the writ of habeas corpus as a vital instrument to secure that freedom.', '')])
t('article-iii-courts', con=[('judicial-vesting', None)])
t('qualified-immunity', usc=[('42', '1983', 'Every person who, under color of any statute, ordinance, regulation, custom, or usage, of any State or Territory or the District of Columbia, subjects, or causes to be subjected, any citizen of the United States or other person within the jurisdiction thereof to the deprivation of any rights, privileges, or immunities secured by the Constitution and laws, shall be liable to the party injured')],
  ops=[('457 U.S. 800', 'government officials performing discretionary functions, generally are shielded from liability for civil damages insofar as their conduct does not violate clearly established statutory or constitutional rights of which a reasonable person would have known', '')])
t('bivens', con=[('fourth-amendment', None)], ops=[('403 U.S. 388', 'petitioner is entitled to recover money damages for any injuries he has suffered as a result of the agents\' violation of the Amendment', '')])
t('section-1983', usc=[('42', '1983', 'Every person who, under color of any statute, ordinance, regulation, custom, or usage, of any State or Territory or the District of Columbia, subjects, or causes to be subjected, any citizen of the United States or other person within the jurisdiction thereof to the deprivation of any rights, privileges, or immunities secured by the Constitution and laws, shall be liable to the party injured')],
  ops=[('436 U.S. 658', 'a local government may not be sued under § 1983 for an injury inflicted solely by its employees or agents', '')])
t('state-created-danger', con=[('due-process-14', None)], ops=[('489 U.S. 189', 'nothing in the language of the Due Process Clause itself requires the State to protect the life, liberty, and property of its citizens against invasion by private actors', '')])
t('major-questions', ops=[('142 S. Ct. 2587', 'Congress intends to make major policy decisions itself, not leave those decisions to agencies', '')])
t('chevron', usc=[('5', '706', 'To the extent necessary to decision and when presented, the reviewing court shall decide all relevant questions of law, interpret constitutional and statutory provisions, and determine the meaning or applicability of the terms of an agency action.')],
  ops=[('467 U.S. 837', 'If the intent of Congress is clear, that is the end of the matter', ''),
       ('144 S. Ct. 2244', 'The deference that Chevron requires of courts reviewing agency action cannot be squared with the APA.', '')])
t('legislative-veto', con=[('presentment', None)], ops=[('462 U.S. 919', 'the legislative power of the Federal Government be exercised in accord with a single, finely wrought and exhaustively considered, procedure', '')])
t('speech-or-debate', con=[('speech-debate', None)])
t('recess-appointments', con=[('recess-appointments', None)], ops=[('573 U.S. 513', 'the Senate is in session when it says it is, provided that, under its own rules, it retains the capacity to transact Senate business', '')])
t('officers', con=[('appointments', None)], ops=[('520 U.S. 651', 'Whether one is an "inferior" officer depends on whether he has a superior.', '')])
t('impeachment', con=[('impeachment', None), ('speaker-impeachment-power', None), ('impeachment-trials', None), ('impeachment-judgments', None)])
t('intergovernmental-immunity', con=[('supremacy', None)], ops=[('17 U.S. 316', 'the power to tax involves the power to destroy', '')])
t('market-participant', con=[('commerce', None)])
t('extraterritoriality', con=[('commerce', None)])
t('clear-statement', con=[('tenth-amendment', None)], ops=[('501 U.S. 452', 'Congressional interference with this decision of the people of Missouri, defining their constitutional officers, would upset the usual constitutional balance of federal and state powers.', '')])
t('unconstitutional-conditions', con=[('taxing-spending', None)], ops=[('567 U.S. 519', 'a gun to the head', '')])
t('treaty-power', con=[('treaty', None), ('supremacy', None)], ops=[('252 U.S. 416', 'It is not lightly to be assumed that, in matters requiring national action, "a power which must belong to and somewhere reside in every civilized government" is not to be found.', '')])
t('full-faith-and-credit', con=[('full-faith-credit', None)],
  usc=[('28', '1738', 'shall have the same full faith and credit in every court within the United States and its Territories and Possessions as they have by law or usage in the courts of such State, Territory or Possession from which they are taken')])
t('article-iv-privileges', con=[('privileges-immunities-iv', None)])
t('right-to-travel', con=[('privileges-or-immunities', None), ('privileges-immunities-iv', None)], ops=[('526 U.S. 489', 'The "right to travel" discussed in our cases embraces at least three different components.', '')])
t('guarantee-clause', con=[('guarantee', None)], ops=[('48 U.S. 1', 'it rests with Congress to decide what government is the established one in a State', '')])
t('ex-post-facto', con=[('attainder-ex-post-facto', None), ('contract-clause', None)])
t('vagueness', con=[('due-process-5', None), ('due-process-14', None)], ops=[('269 U.S. 385', 'men of common intelligence must necessarily guess at its meaning and differ as to its application', '')])
t('personal-jurisdiction', con=[('due-process-14', None)], ops=[('326 U.S. 310', 'traditional notions of fair play and substantial justice', '')])
t('punitive-damages', con=[('due-process-14', None)], ops=[('517 U.S. 559', 'a person receive fair notice not only of the conduct that will subject him to punishment, but also of the severity of the penalty that a State may impose', '')])
t('rational-basis-bite', con=[('equal-protection', None)], ops=[('413 U.S. 528', 'a bare congressional desire to harm a politically unpopular group cannot constitute a legitimate governmental interest', '')])
t('discriminatory-purpose', con=[('equal-protection', None)], ops=[('442 U.S. 256', 'at least in part "because of," not merely "in spite of," its adverse effects upon an identifiable group', '')])
t('alienage', con=[('equal-protection', None)])
t('sex-discrimination', con=[('equal-protection', None)], ops=[('518 U.S. 515', 'Parties who seek to defend gender-based government action must demonstrate an "exceedingly persuasive justification" for that action.', '')])
t('racial-gerrymandering', con=[('equal-protection', None), ('fifteenth-amendment', None)],
  usc=[('52', '10301', 'No voting qualification or prerequisite to voting or standard, practice, or procedure shall be imposed or applied by any State or political subdivision in a manner which results in a denial or abridgement of the right of any citizen of the United States to vote on account of race or color')],
  ops=[('509 U.S. 630', 'Racial gerrymandering, even for remedial purposes, may balkanize us into competing racial factions', '')])
t('one-person-one-vote', con=[('equal-protection', None), ('house-composition', None)], ops=[('376 U.S. 1', "as nearly as is practicable one man's vote in a congressional election is to be worth as much as another's", ''),
       ('377 U.S. 533', 'Legislators represent people, not trees or acres.', '')])
t('right-to-marry', ops=[('388 U.S. 1', 'The freedom to marry has long been recognized as one of the vital personal rights essential to the orderly pursuit of happiness by free men.', '')])
t('abortion', ops=[('142 S. Ct. 2228', 'The Constitution makes no reference to abortion, and no such right is implicitly protected by any constitutional provision', '')])
t('sexual-intimacy', ops=[('539 U.S. 558', 'The State cannot demean their existence or control their destiny by making their private sexual conduct a crime.', '')])
t('right-to-die', ops=[('497 U.S. 261', 'a competent person has a constitutionally protected liberty interest in refusing unwanted medical treatment', '')])
t('exactions', ops=[('512 U.S. 374', 'rough proportionality', '')])
t('regulatory-takings', ops=[('260 U.S. 393', 'if regulation goes too far it will be recognized as a taking', ''),
       ('505 U.S. 1003', 'when the owner of real property has been called upon to sacrifice all economically beneficial uses in the name of the common good', '')])
t('public-use', ops=[('545 U.S. 469', 'The disposition of this case therefore turns on the question whether the City\'s development plan serves a "public purpose."', '')])
t('sensitive-places', ops=[('142 S. Ct. 2111', "the government must demonstrate that the regulation is consistent with this Nation's historical tradition of firearm regulation", '')])
t('overbreadth', ops=[('413 U.S. 601', "the overbreadth of a statute must not only be real, but substantial as well, judged in relation to the statute's plainly legitimate sweep", '')])
t('prior-restraint', ops=[('403 U.S. 713', 'Any system of prior restraints of expression comes to this Court bearing a heavy presumption against its constitutional validity.', '')])
t('incitement', ops=[('395 U.S. 444', 'directed to inciting or producing imminent lawless action and is likely to incite or produce such action', '')])
t('fighting-words', ops=[('315 U.S. 568', 'those which by their very utterance inflict injury or tend to incite an immediate breach of the peace', '')])
t('defamation', ops=[('376 U.S. 254', 'with "actual malice"—that is, with knowledge that it was false or with reckless disregard of whether it was false or not', '')])
t('commercial-speech', ops=[('447 U.S. 557', 'The First Amendment\'s concern for commercial speech is based on the informational function of advertising.', '')])
t('public-forum', ops=[('307 U.S. 496', 'have immemorially been held in trust for the use of the public and, time out of mind, have been used for purposes of assembly, communicating thoughts between citizens, and discussing public questions', 'opinion:Roberts')])
t('government-speech', ops=[('555 U.S. 460', 'The Free Speech Clause restricts government regulation of private speech; it does not regulate government speech.', '')])
t('compelled-speech', ops=[('319 U.S. 624', 'If there is any fixed star in our constitutional constellation, it is that no official, high or petty, can prescribe what shall be orthodox in politics, nationalism, religion, or other matters of opinion', '')])
t('school-speech', ops=[('393 U.S. 503', 'It can hardly be argued that either students or teachers shed their constitutional rights to freedom of speech or expression at the schoolhouse gate.', '')])
t('public-employee-speech', ops=[('547 U.S. 410', 'when public employees make statements pursuant to their official duties, the employees are not speaking as citizens for First Amendment purposes', '')])
t('expressive-association', con=[('assembly-petition', None)], ops=[('357 U.S. 449', 'Effective advocacy of both public and private points of view, particularly controversial ones, is undeniably enhanced by group association', '')])
t('obscenity', ops=[('413 U.S. 15', 'whether the work, taken as a whole, lacks serious literary, artistic, political, or scientific value', '')])
t('press-freedom', con=[('free-press', None)], ops=[('283 U.S. 697', 'liberty of the press, historically considered and taken up by the Federal Constitution, has meant, principally although not exclusively, immunity from previous restraints or censorship', '')])
t('ministerial-exception', ops=[('565 U.S. 171', 'The Establishment Clause prevents the Government from appointing ministers, and the Free Exercise Clause prevents it from interfering with the freedom of religious groups to select their own.', '')])
t('religious-funding', ops=[('142 S. Ct. 1987', 'a "State need not subsidize private education. But once a State decides to do so, it cannot disqualify some private schools solely because they are religious."', '')])
t('religious-displays', ops=[('370 U.S. 421', 'it is no part of the business of government to compose official prayers for any group of the American people to recite as a part of a religious program carried on by government', '')])
t('rfra', usc=[('42', '2000bb-1', "Government shall not substantially burden a person's exercise of religion even if the burden results from a rule of general applicability"),
               ('42', '2000cc', 'No government shall impose or implement a land use regulation in a manner that imposes a substantial burden on the religious exercise of a person')])
t('terry-stops', ops=[('392 U.S. 1', 'where a police officer observes unusual conduct which leads him reasonably to conclude in light of his experience that criminal activity may be afoot', '')])
t('automobile-exception', ops=[('267 U.S. 132', 'the guaranty of freedom from unreasonable searches and seizures by the Fourth Amendment has been construed, practically since the beginning of the Government, as recognizing a necessary difference between a search of a store, dwelling house or other structure', '')])
t('digital-privacy', ops=[('138 S. Ct. 2206', "We decline to grant the state unrestricted access to a wireless carrier's database of physical location information.", '')])
t('exclusionary-exceptions', ops=[('468 U.S. 897', 'the marginal or nonexistent benefits produced by suppressing evidence obtained in objectively reasonable reliance on a subsequently invalidated search warrant cannot justify the substantial costs of exclusion', '')])
t('home-searches', ops=[('445 U.S. 573', 'the Fourth Amendment has drawn a firm line at the entrance to the house', '')])
t('brady', con=[('due-process-14', None)], ops=[('373 U.S. 83', 'the suppression by the prosecution of evidence favorable to an accused upon request violates due process where the evidence is material either to guilt or to punishment, irrespective of the good faith or bad faith of the prosecution', '')])
t('batson', con=[('equal-protection', None), ('sixth-trial', None)], ops=[('476 U.S. 79', 'the Equal Protection Clause forbids the prosecutor to challenge potential jurors solely on account of their race', '')])
t('apprendi', con=[('sixth-trial', None)], ops=[('530 U.S. 466', 'Other than the fact of a prior conviction, any fact that increases the penalty for a crime beyond the prescribed statutory maximum must be submitted to a jury, and proved beyond a reasonable doubt.', '')])
t('ineffective-assistance', con=[('counsel', None)], ops=[('466 U.S. 668', 'whether counsel\'s conduct so undermined the proper functioning of the adversarial process that the trial cannot be relied on as having produced a just result', '')])
t('confrontation', con=[('confrontation', None)], ops=[('541 U.S. 36', 'Testimonial statements of witnesses absent from trial have been admitted only where the declarant is unavailable, and only where the defendant has had a prior opportunity to cross-examine.', '')])
t('double-jeopardy', con=[('double-jeopardy', None)], ops=[('284 U.S. 299', 'the test to be applied to determine whether there are two offenses or only one, is whether each provision requires proof of a fact which the other does not', '')])
t('juvenile-sentencing', ops=[('543 U.S. 551', 'The Eighth and Fourteenth Amendments forbid imposition of the death penalty on offenders who were under the age of 18 when their crimes were committed.', '')])
t('death-penalty-procedure', ops=[('428 U.S. 153', 'the punishment of death does not invariably violate the Constitution', '')])
t('excessive-fines', ops=[('139 S. Ct. 682', 'The Excessive Fines Clause is therefore incorporated by the Due Process Clause of the Fourteenth Amendment.', '')])
t('miranda-exceptions', con=[('self-incrimination', None)], ops=[('467 U.S. 649', 'the need for answers to questions in a situation posing a threat to the public safety outweighs the need for the prophylactic rule protecting the Fifth Amendment\'s privilege against self-incrimination', '')])
