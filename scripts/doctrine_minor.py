"""Minor (narrower) doctrines for the doctrine pages (#/doctrines/<id>). Read by build_doctrines.py.

Each sits under one major doctrine (parent, an id in doctrine_taxonomy.py), is listed on the parent's page and on the
#/doctrines index, and is left off the home-page map.
  cases    leading cases by citation as scotus.js gives it (U.S. Reports, or S. Ct. for recent cases); "|note" names the
           opinion when it is not the Court's
  case_re  regex (case-insensitive) on the case's name, holding, Oyez description and question that adds more cases
  re       regex an article's title must match (or its abstract, when the article carries a topic of the parent's atp)
  blurb    one sentence, written by Claude (labelled AI on the site)
"""

M = []
def m(id, name, parent, blurb, cases, re, case_re=None):
    M.append(dict(id=id, name=name, parent=parent, blurb=blurb, cases=cases, re=re, case_re=case_re))

# ---------------------------------------------------------------- justiciability, remedies and federal courts
m('munsingwear-vacatur', 'Munsingwear vacatur', 'standing',
  'When a case becomes moot on appeal, the Court usually vacates the judgment below so it carries no precedential weight.',
  ['340 U.S. 36', '513 U.S. 18', '479 U.S. 92'], r'munsingwear|vacat\w* .{0,40}moot|moot\w* .{0,40}vacat', r'munsingwear|vacat\w* as moot|moot\w*.{0,60}vacat')
m('capable-of-repetition', 'Capable of repetition, yet evading review', 'standing',
  'A mootness exception for disputes too short-lived to be fully litigated that are likely to recur for the same party.',
  ['219 U.S. 498', '410 U.S. 113', '455 U.S. 478'], r'capable of repetition|evading review', r'capable of repetition')
m('voluntary-cessation', 'Voluntary cessation', 'standing',
  "A defendant's choice to stop challenged conduct does not moot a case unless it is absolutely clear the conduct will not recur.",
  ['528 U.S. 167', '345 U.S. 629', '137 S. Ct. 2012'], r'voluntary cessation', r'voluntary cessation|voluntarily ceas')
m('taxpayer-standing', 'Taxpayer standing', 'standing',
  'Whether paying taxes gives a person standing to challenge government spending; generally no, with the Flast exception for the Establishment Clause.',
  ['262 U.S. 447', '392 U.S. 83', '551 U.S. 587', '563 U.S. 125'], r'taxpayer standing|taxpayer suit', r'taxpayer')
m('third-party-standing', 'Third-party standing', 'standing',
  "When a litigant may assert the constitutional rights of someone else, such as a doctor for patients or a vendor for customers.",
  ['429 U.S. 190', '543 U.S. 125', '381 U.S. 479'], r'third.party standing|jus tertii', r'third.party standing|rights of third parties')
m('organizational-standing', 'Organizational and associational standing', 'standing',
  'When an organization may sue for itself or on behalf of its members (the Hunt test).',
  ['432 U.S. 333', '455 U.S. 363', '555 U.S. 488'], r'(associational|organizational) standing', r'associational standing|organizational standing')
m('political-question', 'Political question doctrine', 'standing',
  'Some constitutional questions are committed to the political branches or lack judicially manageable standards.',
  ['48 U.S. 1', '369 U.S. 186', '506 U.S. 224', '139 S. Ct. 2484', '566 U.S. 189'], r'political question', r'political question')
m('ripeness', 'Ripeness', 'standing',
  'A claim must be developed enough, and the harm imminent enough, for a court to decide it.',
  ['387 U.S. 136', '523 U.S. 726', '573 U.S. 149'], r'\bripeness\b|\bripe\b', r'\bripe(ness)?\b')
m('advisory-opinions', 'No advisory opinions', 'standing',
  'Federal courts decide only live cases between adverse parties; they do not answer abstract legal questions.',
  ['219 U.S. 346', '2 U.S. 409'], r'advisory opinion', r'advisory opinion')
m('ex-parte-young', 'Ex parte Young', 'sovereign-immunity',
  'Suits for injunctions against state officers to stop ongoing violations of federal law are not barred by state sovereign immunity.',
  ['209 U.S. 123', '415 U.S. 651', '517 U.S. 44', '142 S. Ct. 522'], r'ex parte young', r'ex parte young|prospective (injunctive )?relief against state officials')
m('abrogation', 'Abrogation of state immunity', 'sovereign-immunity',
  'When Congress may strip the states of sovereign immunity: under Section 5 of the Fourteenth Amendment, not under Article I.',
  ['427 U.S. 445', '517 U.S. 44', '527 U.S. 627', '546 U.S. 356', '538 U.S. 721'], r'abrogat\w+ .{0,40}immunity', r'abrogat')
m('younger-abstention', 'Younger abstention', 'federal-jurisdiction',
  'Federal courts generally may not enjoin pending state criminal prosecutions and similar state proceedings.',
  ['401 U.S. 37', '420 U.S. 592', '571 U.S. 69'], r'younger abstention|younger v\.? harris|our federalism', r'younger|enjoin.{0,40}state (criminal )?prosecution')
m('pullman-abstention', 'Pullman, Burford and Colorado River abstention', 'federal-jurisdiction',
  'Other abstention doctrines: waiting for state courts to settle unclear state law, deferring to complex state regulatory schemes, and parallel suits.',
  ['312 U.S. 496', '319 U.S. 315', '424 U.S. 800'], r'abstention|pullman|burford|colorado river', r'abstain|abstention')
m('rooker-feldman', 'Rooker-Feldman doctrine', 'federal-jurisdiction',
  'Lower federal courts cannot hear appeals from state-court judgments; only the Supreme Court can.',
  ['263 U.S. 413', '460 U.S. 462', '544 U.S. 280'], r'rooker.feldman', r'rooker|feldman')
m('adequate-state-grounds', 'Adequate and independent state grounds', 'federal-jurisdiction',
  'The Court will not review a state-court judgment that rests on a state-law ground adequate to support it.',
  ['87 U.S. 590', '463 U.S. 1032', '501 U.S. 722'], r'adequate (and|&) independent', r'adequate (and )?independent|adequate non.?federal|adequate state ground')
m('habeas-procedural-default', 'Habeas corpus: default, retroactivity and AEDPA', 'federal-jurisdiction',
  'Limits on federal habeas review of state convictions: procedural default, Teague non-retroactivity and AEDPA deference.',
  ['433 U.S. 72', '489 U.S. 288', '529 U.S. 362', '562 U.S. 86', '141 S. Ct. 1547'], r'procedural default|teague|aedpa|antiterrorism and effective death penalty', r'procedural(ly)? default|teague|aedpa|retroactiv')
m('suspension-clause', 'Suspension Clause', 'federal-jurisdiction',
  'The privilege of habeas corpus may not be suspended except in rebellion or invasion; what it guarantees and to whom.',
  ['71 U.S. 2', '533 U.S. 289', '553 U.S. 723', '140 S. Ct. 1959'], r'suspension clause|suspend\w* (the (privilege of )?)?(writ of )?habeas', r'suspension clause|suspend.{0,30}habeas')
m('article-iii-courts', 'Article III and non-Article III courts', 'federal-jurisdiction',
  'When Congress may assign cases to bankruptcy judges, agencies and other tribunals whose judges lack life tenure.',
  ['458 U.S. 50', '478 U.S. 833', '564 U.S. 462', '138 S. Ct. 1365'], r'non.article iii|public rights|legislative courts?|article iii (courts?|judges|adjudication)|bankruptcy (courts?|judges)', r'article iii court|public rights|non.article iii')
m('qualified-immunity', 'Qualified immunity', 'state-action',
  'Officials sued for damages are immune unless they violated clearly established law.',
  ['457 U.S. 800', '483 U.S. 635', '555 U.S. 223', '563 U.S. 731'], r'qualified immunity', r'qualified immunity|clearly established')
m('bivens', 'Bivens actions', 'state-action',
  'Damages suits against federal officers implied directly from the Constitution, and their steady narrowing.',
  ['403 U.S. 388', '137 S. Ct. 1843', '142 S. Ct. 1793'], r'\bbivens\b', r'bivens|implied (cause of action|damages remedy)')
m('section-1983', 'Section 1983 and Monell liability', 'state-action',
  'Suits against state and local officials under 42 U.S.C. 1983, and when cities themselves are liable.',
  ['365 U.S. 167', '436 U.S. 658', '512 U.S. 477', '489 U.S. 378'], r'section 1983|§ ?1983|monell|heck v\.? humphrey', r'1983|monell|municipal liability')
m('state-created-danger', 'State-created danger and DeShaney', 'state-action',
  'The Due Process Clause generally imposes no duty to protect people from private violence, with debated exceptions.',
  ['489 U.S. 189', '545 U.S. 748'], r'deshaney|state.created danger|duty to protect', r'deshaney|failure to protect|duty to protect')

# ---------------------------------------------------------------- Congress, states and federalism
m('major-questions', 'Major questions doctrine', 'administrative-state',
  'Agencies need clear congressional authorization to decide questions of vast economic or political significance.',
  ['529 U.S. 120', '573 U.S. 302', '142 S. Ct. 2587', '600 U.S. 477'], r'major questions?', r'major question')
m('chevron', 'Chevron deference and its end', 'administrative-state',
  'Courts deferred to reasonable agency readings of ambiguous statutes from 1984 until Loper Bright overruled Chevron in 2024.',
  ['467 U.S. 837', '533 U.S. 218', '139 S. Ct. 2400', '144 S. Ct. 2244'], r'\bchevron\b|\bauer\b|\bskidmore\b|agency deference', r'\bchevron\b|\bauer\b|seminole rock|deference to (the )?agenc')
m('legislative-veto', 'Legislative veto and presentment', 'separation-of-powers',
  'Congress must legislate by bicameralism and presentment; it cannot veto executive action by resolution or let the President cancel parts of laws.',
  ['462 U.S. 919', '524 U.S. 417'], r'legislative veto|presentment|line.item veto', r'legislative veto|presentment|line item veto')
m('speech-or-debate', 'Speech or Debate Clause', 'separation-of-powers',
  "Members of Congress cannot be questioned elsewhere for their legislative acts.",
  ['408 U.S. 501', '408 U.S. 606', '421 U.S. 491'], r'speech or debate', r'speech or debate')
m('recess-appointments', 'Recess appointments', 'appointments-removal',
  "When the President may fill offices without Senate confirmation during a recess of the Senate.",
  ['573 U.S. 513'], r'recess appointment', r'recess appointment')
m('officers', 'Officers of the United States', 'appointments-removal',
  'Who counts as a principal or inferior officer, and who must appoint them.',
  ['424 U.S. 1', '520 U.S. 651', '561 U.S. 477', '138 S. Ct. 2044', '141 S. Ct. 1970'], r'inferior officer|principal officer|officers of the united states|appointments clause', r'appointments clause|inferior officer|principal officer')
m('impeachment', 'Impeachment', 'presidential-immunity',
  'The House impeaches and the Senate tries; what counts as an impeachable offense and whether courts can review it.',
  ['506 U.S. 224'], r'impeachment|impeachable|impeaching the president|high crimes', r'impeach\w* (the |a )?(president|judge|federal officer)|articles of impeachment|impeachment trial')
m('intergovernmental-immunity', 'Intergovernmental tax immunity', 'preemption',
  'States may not tax or regulate the federal government directly or discriminate against those who deal with it.',
  ['17 U.S. 316', '306 U.S. 466', '495 U.S. 423', '596 U.S. ___'], r'intergovernmental (tax )?immunity', r'intergovernmental (tax )?immunity|tax.{0,30}federal (government|instrumentalit)')
m('market-participant', 'Market participant exception', 'dormant-commerce',
  'A state acting as a buyer or seller, not as a regulator, may favor its own residents.',
  ['426 U.S. 794', '447 U.S. 429', '460 U.S. 204', '550 U.S. 330'], r'market participant', r'market participant')
m('extraterritoriality', 'Extraterritorial state regulation', 'dormant-commerce',
  'Limits on state laws that control commerce occurring wholly outside the state.',
  ['491 U.S. 324', '598 U.S. 356'], r'extraterritorial', r'extraterritorial')
m('clear-statement', 'Clear statement rules', 'anticommandeering',
  'Congress must speak clearly to upset the federal-state balance, abrogate immunity or attach conditions to federal funds.',
  ['501 U.S. 452', '451 U.S. 1', '572 U.S. 844'], r'clear statement|clear.notice', r'clear statement|unmistakabl')
m('unconstitutional-conditions', 'Unconstitutional conditions', 'spending-taxing',
  'The government may not condition a benefit on giving up a constitutional right, though where the line falls is disputed.',
  ['483 U.S. 203', '570 U.S. 205', '512 U.S. 374', '408 U.S. 593'], r'unconstitutional conditions?', r'unconstitutional condition|condition.{0,40}(federal )?fund')
m('treaty-power', 'The treaty power', 'war-foreign-affairs',
  'Whether treaties can expand federal power and when they bind as domestic law.',
  ['252 U.S. 416', '354 U.S. 1', '552 U.S. 491', '572 U.S. 844'], r'treaty power|self.executing|treaties', r'treaty|treaties')
m('full-faith-and-credit', 'Full Faith and Credit Clause', 'anticommandeering',
  "Each state must respect the public acts, records and judgments of the others.",
  ['522 U.S. 222', '538 U.S. 488'], r'full faith and credit', r'full faith and credit')
m('article-iv-privileges', 'Article IV Privileges and Immunities', 'dormant-commerce',
  "States may not discriminate against citizens of other states in fundamental matters without substantial reason.",
  ['436 U.S. 371', '465 U.S. 208', '470 U.S. 274', '569 U.S. 221'], r'privileges and immunities clause', r'privileges and immunities')
m('right-to-travel', 'Right to travel', 'equal-protection',
  "The right to move between states and be treated equally on arrival.",
  ['394 U.S. 618', '526 U.S. 489', '415 U.S. 250'], r'right to travel|interstate travel', r'right to travel|interstate travel|durational residen')
m('guarantee-clause', 'Guarantee Clause', 'voting',
  'The guarantee of a republican form of government to every state, and why courts rarely enforce it.',
  ['48 U.S. 1', '223 U.S. 118'], r'guarantee clause|republican form of government', r'republican form of government|guaranty clause|guarantee clause')
m('ex-post-facto', 'Ex post facto laws and bills of attainder', 'procedural-due-process',
  'Bans on retroactive criminal punishment and on legislative punishment of named people.',
  ['3 U.S. 386', '71 U.S. 277', '433 U.S. 425', '538 U.S. 84'], r'ex post facto|bill(s)? of attainder', r'ex post facto|attainder')
m('vagueness', 'Void for vagueness', 'procedural-due-process',
  'A law too vague to give fair notice or to limit enforcement discretion violates due process.',
  ['405 U.S. 156', '461 U.S. 352', '576 U.S. 591', '139 S. Ct. 2319'], r'vague', r'vague')
m('personal-jurisdiction', 'Personal jurisdiction', 'procedural-due-process',
  "Due process limits on when a state's courts may hear a case against an out-of-state defendant.",
  ['95 U.S. 714', '326 U.S. 310', '444 U.S. 286', '571 U.S. 117', '141 S. Ct. 1017'], r'personal jurisdiction|minimum contacts', r'personal jurisdiction|minimum contacts|jurisdiction over (a )?non.?resident')
m('punitive-damages', 'Punitive damages and due process', 'procedural-due-process',
  'Due process caps grossly excessive punitive damages awards.',
  ['517 U.S. 559', '538 U.S. 408', '549 U.S. 346'], r'punitive damages', r'punitive damages')

# ---------------------------------------------------------------- liberty and equality
m('rational-basis-bite', 'Rational basis with bite', 'equal-protection',
  'Cases where the Court struck down laws under rational basis review, often because they rested on animus.',
  ['413 U.S. 528', '473 U.S. 432', '517 U.S. 620', '570 U.S. 744'], r'rational basis with bite|animus|rational.basis review', r'animus|bare .{0,20}desire to harm|irrational prejudice')
m('discriminatory-purpose', 'Discriminatory purpose and disparate impact', 'equal-protection',
  'Equal protection requires proof of discriminatory intent; a law\'s disparate impact alone is not enough.',
  ['426 U.S. 229', '429 U.S. 252', '442 U.S. 256', '118 U.S. 356'], r'disparate impact|discriminatory (purpose|intent)', r'discriminatory (purpose|intent)|disparate impact')
m('alienage', 'Alienage classifications', 'equal-protection',
  'How the Court reviews laws that treat noncitizens differently, from strict scrutiny for states to deference for Congress.',
  ['403 U.S. 365', '457 U.S. 202', '426 U.S. 67', '441 U.S. 68'], r'alienage|aliens?\b.{0,40}equal protection', r'alienage|\baliens?\b.{0,60}(equal protection|state law|welfare|employ|public school)|undocumented (children|immigrants)')
m('sex-discrimination', 'Sex discrimination and intermediate scrutiny', 'equal-protection',
  'Sex classifications need an "exceedingly persuasive justification" under intermediate scrutiny.',
  ['404 U.S. 71', '429 U.S. 190', '518 U.S. 515', '137 S. Ct. 1678'], r'sex discrimination|gender discrimination|intermediate scrutiny', r'sex discrimination|gender|on the basis of sex')
m('racial-gerrymandering', 'Racial gerrymandering', 'voting',
  'District lines drawn predominantly by race get strict scrutiny, alongside the Voting Rights Act\'s demands.',
  ['509 U.S. 630', '515 U.S. 900', '478 U.S. 30', '599 U.S. 1'], r'racial gerrymander|majority.minority district|section 2 of the voting rights act', r'racial gerrymander|majority.minority|predominant(ly)? (factor|by race)')
m('one-person-one-vote', 'One person, one vote', 'voting',
  'Districts must have roughly equal populations.',
  ['369 U.S. 186', '376 U.S. 1', '377 U.S. 533', '578 U.S. 54'], r'one person,? one vote|malapportion', r'one person,? one vote|apportion')
m('parental-rights', "Parents' rights", 'substantive-due-process',
  'The liberty of parents to direct the upbringing and education of their children.',
  ['262 U.S. 390', '268 U.S. 510', '530 U.S. 57', '145 S. Ct. 2332'], r'parental rights|rights of parents|parents.? rights', r'parent(al)? rights|rights of parents|upbringing|parents.{0,40}(educat|child)')
m('right-to-marry', 'Right to marry', 'substantive-due-process',
  'Marriage as a fundamental right, from Loving to Obergefell.',
  ['388 U.S. 1', '434 U.S. 374', '482 U.S. 78', '576 U.S. 644'], r'right to marry|same.sex marriage|marriage equality', r'marr(y|iage)')
m('abortion', 'Abortion', 'substantive-due-process',
  'From Roe and Casey to Dobbs, which returned abortion regulation to the states.',
  ['410 U.S. 113', '505 U.S. 833', '550 U.S. 124', '579 U.S. 582', '142 S. Ct. 2228'], r'abortion|roe v\.? wade|dobbs', r'abortion')
m('sexual-intimacy', 'Privacy and sexual intimacy', 'substantive-due-process',
  'Contraception and intimate conduct, from Griswold to Lawrence.',
  ['381 U.S. 479', '405 U.S. 438', '478 U.S. 186', '539 U.S. 558'], r'contracepti|sodomy|lawrence v\.? texas|bowers v\.? hardwick', r'contracepti|sodomy|homosexual')
m('right-to-die', 'Right to die', 'substantive-due-process',
  'Refusing life-sustaining treatment and physician-assisted suicide.',
  ['497 U.S. 261', '521 U.S. 702', '521 U.S. 793'], r'right to die|assisted suicide|refuse (life.sustaining )?treatment', r'assisted suicide|right to die|life.sustaining')
m('exactions', 'Exactions and permit conditions', 'takings',
  'When conditions on land-use permits are takings: the nexus and rough proportionality tests.',
  ['483 U.S. 825', '512 U.S. 374', '570 U.S. 595', '601 U.S. 267'], r'exaction|rough proportionality|nollan|dolan', r'exaction|permit condition|rough proportionality')
m('regulatory-takings', 'Regulatory takings', 'takings',
  'When a regulation goes "too far" and must be paid for: Penn Central balancing and the Lucas per se rule.',
  ['260 U.S. 393', '438 U.S. 104', '505 U.S. 1003', '535 U.S. 302', '544 U.S. 528'], r'regulatory taking|inverse condemnation|too far', r'regulatory taking|goes too far|penn central|economically (viable|beneficial) use')
m('public-use', 'Public use', 'takings',
  'Which purposes justify taking property by eminent domain, from Berman and Midkiff to Kelo.',
  ['348 U.S. 26', '467 U.S. 229', '545 U.S. 469'], r'public use|eminent domain', r'public use|eminent domain|economic development')
m('sensitive-places', 'Gun regulation after Bruen', 'second-amendment',
  'Applying the history-and-tradition test to licensing, sensitive places, prohibited persons and weapons.',
  ['554 U.S. 570', '142 S. Ct. 2111', '144 S. Ct. 1889'], r'sensitive places?|bruen|rahimi|history and tradition', r'second amendment|keep and bear arms')

# ---------------------------------------------------------------- speech and religion
m('overbreadth', 'Overbreadth', 'free-speech',
  'A speech law that sweeps in a substantial amount of protected speech can be struck down on its face.',
  ['413 U.S. 601', '535 U.S. 234', '553 U.S. 285', '559 U.S. 460', '599 U.S. 762'], r'overbreadth|overbroad', r'overbr(oad|eadth)')
m('prior-restraint', 'Prior restraints', 'free-speech',
  'Advance bans on publication carry a heavy presumption against their validity.',
  ['283 U.S. 697', '403 U.S. 713', '427 U.S. 539'], r'prior restraint', r'prior restraint|restrain.{0,30}publi')
m('incitement', 'Incitement and true threats', 'free-speech',
  'Speech directed to producing imminent lawless action, and serious threats of violence, are unprotected.',
  ['249 U.S. 47', '274 U.S. 357', '395 U.S. 444', '538 U.S. 343', '600 U.S. 66'], r'incitement|true threats?|clear and present danger|brandenburg', r'incite|true threat|clear and present danger|imminent lawless')
m('fighting-words', 'Fighting words and hate speech', 'free-speech',
  'Face-to-face insults likely to provoke violence, and the limits on banning hateful expression.',
  ['315 U.S. 568', '505 U.S. 377', '562 U.S. 443', '137 S. Ct. 1744'], r'fighting words|hate speech|offensive speech', r'fighting words|hate speech|offensive')
m('defamation', 'Defamation and actual malice', 'free-speech',
  'Public officials and figures must prove actual malice to recover for defamation.',
  ['376 U.S. 254', '418 U.S. 323', '485 U.S. 46', '472 U.S. 749'], r'defamation|libel|actual malice', r'defam|libel|actual malice')
m('commercial-speech', 'Commercial speech', 'free-speech',
  'Advertising and other commercial speech receive intermediate protection under the Central Hudson test.',
  ['425 U.S. 748', '447 U.S. 557', '564 U.S. 552', '471 U.S. 626'], r'commercial speech|advertis', r'commercial speech|advertis')
m('public-forum', 'Public forum doctrine', 'free-speech',
  "How speech rules depend on the place: traditional public forums, designated forums and nonpublic forums.",
  ['307 U.S. 496', '460 U.S. 37', '491 U.S. 781', '555 U.S. 460', '573 U.S. 464'], r'public forum|time,? place,? (and|or) manner|forum analysis', r'public forum|time, place|sidewalk|park')
m('government-speech', 'Government speech', 'free-speech',
  "When the government speaks for itself, the Free Speech Clause does not require viewpoint neutrality.",
  ['555 U.S. 460', '576 U.S. 200', '142 S. Ct. 1583', '137 S. Ct. 1744'], r'government speech', r'government speech|government.s own speech')
m('compelled-speech', 'Compelled speech', 'free-speech',
  'The government may not force people to express messages they disagree with.',
  ['319 U.S. 624', '430 U.S. 705', '515 U.S. 557', '138 S. Ct. 2361', '600 U.S. 570'], r'compelled speech|compel\w* .{0,30}(speech|expression|message)', r'compel\w* .{0,40}(speech|speak|salute|message|express)')
m('school-speech', 'Student speech', 'free-speech',
  'Students keep free-speech rights at school, within limits for disruption, vulgarity, drug messages and school-sponsored speech.',
  ['393 U.S. 503', '478 U.S. 675', '484 U.S. 260', '551 U.S. 393', '141 S. Ct. 2038'], r'student speech|tinker|school speech', r'student.{0,40}(speech|expression|armband|banner|newspaper)|school.{0,40}speech|speech.{0,40}school')
m('public-employee-speech', 'Public employee speech', 'free-speech',
  "When the government as employer may discipline employees for what they say.",
  ['391 U.S. 563', '461 U.S. 138', '547 U.S. 410', '573 U.S. 228'], r'public employee|government employee|pickering|garcetti', r'public employee|government employee|employee.{0,30}speech')
m('expressive-association', 'Freedom of association', 'free-speech',
  'The right to associate for expressive purposes, including the right to exclude and donor privacy.',
  ['357 U.S. 449', '468 U.S. 609', '530 U.S. 640', '141 S. Ct. 2373'], r'freedom of association|expressive association|right of association', r'freedom of association|expressive association|associational|membership list|donor (list|disclosure|information)')
m('obscenity', 'Obscenity', 'free-speech',
  'Obscene material is unprotected under the Miller test; child pornography is a separate category.',
  ['354 U.S. 476', '413 U.S. 15', '458 U.S. 747', '535 U.S. 234'], r'obscen|pornograph', r'obscen|pornograph')
m('press-freedom', 'Freedom of the press', 'free-speech',
  'What, if anything, the Press Clause adds: reporters\' privilege, access to trials and taxes on the press.',
  ['408 U.S. 665', '448 U.S. 555', '297 U.S. 233', '418 U.S. 241'], r'freedom of the press|press clause|reporter.s privilege|journalis', r'freedom of the press|press clause|newspaper|reporter|journalist')
m('ministerial-exception', 'Church autonomy and the ministerial exception', 'free-exercise',
  "Religious organizations choose their own ministers and govern their internal affairs free of state interference.",
  ['80 U.S. 679', '565 U.S. 171', '140 S. Ct. 2049'], r'ministerial exception|church autonomy', r'ministerial exception|church autonomy|minister')
m('religious-funding', 'Religious schools and public funding', 'establishment',
  "Whether states may, or must, include religious schools in aid programs, from Everson to Carson v. Makin.",
  ['330 U.S. 1', '536 U.S. 639', '137 S. Ct. 2012', '140 S. Ct. 2246', '142 S. Ct. 1987'], r'parochial|school (choice|voucher)|religious schools?|blaine amendment', r'parochial|religious school|voucher|tuition|church.?(related|affiliated) school')
m('religious-displays', 'School prayer and religious displays', 'establishment',
  'Prayer in public schools, Ten Commandments displays, nativity scenes and legislative prayer.',
  ['370 U.S. 421', '374 U.S. 203', '465 U.S. 668', '545 U.S. 677', '139 S. Ct. 2067'], r'school prayer|ten commandments|nativity|cr[eè]che|legislative prayer|religious display', r'prayer|ten commandments|nativity|cr[eè]che|bible reading|religious display')
m('rfra', 'RFRA and RLUIPA', 'free-exercise',
  'The statutes Congress passed after Smith to restore strict scrutiny for burdens on religion.',
  ['521 U.S. 507', '546 U.S. 418', '573 U.S. 682', '574 U.S. 352'], r'religious freedom restoration|rfra|rluipa|religious land use', r'religious freedom restoration|rfra|rluipa|religious land use')

# ---------------------------------------------------------------- criminal procedure
m('terry-stops', 'Stop and frisk', 'fourth-amendment',
  'Brief stops and pat-downs on reasonable suspicion, short of probable cause.',
  ['392 U.S. 1', '528 U.S. 119', '542 U.S. 177', '579 U.S. 232'], r'stop and frisk|terry stop|reasonable suspicion|terry v\.? ohio', r'stop and frisk|reasonable suspicion|frisk')
m('automobile-exception', 'Vehicle searches', 'fourth-amendment',
  'The automobile exception, searches incident to arrest in cars and traffic stops.',
  ['267 U.S. 132', '517 U.S. 806', '556 U.S. 332', '575 U.S. 348'], r'automobile exception|vehicle search|traffic stop', r'automobile|vehicle|traffic stop')
m('digital-privacy', 'Digital searches and the third-party doctrine', 'fourth-amendment',
  'Records held by third parties, cell phones, GPS and location data.',
  ['425 U.S. 435', '442 U.S. 735', '565 U.S. 400', '573 U.S. 373', '138 S. Ct. 2206'], r'third.party doctrine|cell.?phone|gps|location data|digital|electronic surveillance|wiretap', r'cell phone|gps|location|records|wiretap|pen register')
m('exclusionary-exceptions', 'Exclusionary rule and its exceptions', 'fourth-amendment',
  'Suppressing illegally obtained evidence, and the good-faith, inevitable-discovery and attenuation exceptions.',
  ['232 U.S. 383', '367 U.S. 643', '468 U.S. 897', '467 U.S. 431', '579 U.S. 232'], r'exclusionary rule|good.faith exception|fruit of the poisonous tree|inevitable discovery', r'exclusionary|suppress|good.faith|fruit of')
m('home-searches', 'Home searches and warrants', 'fourth-amendment',
  'The home at the core of the Fourth Amendment: warrants, exigent circumstances, knock-and-announce and thermal imaging.',
  ['445 U.S. 573', '533 U.S. 27', '547 U.S. 398', '547 U.S. 586', '141 S. Ct. 1596'], r'knock.and.announce|exigent circumstances|warrantless (entry|search) of (a|the) home|curtilage', r'\bhomes?\b|dwelling|exigent|knock')
m('brady', 'Brady disclosure', 'trial-rights',
  'Prosecutors must disclose evidence favorable to the defense that is material to guilt or punishment.',
  ['373 U.S. 83', '427 U.S. 97', '514 U.S. 419'], r'\bbrady\b|exculpatory evidence|prosecutorial disclosure', r'brady|exculpatory|suppress\w* .{0,30}evidence favorable')
m('batson', 'Jury selection and Batson', 'trial-rights',
  'Striking jurors because of race or sex violates equal protection.',
  ['100 U.S. 303', '476 U.S. 79', '511 U.S. 127', '139 S. Ct. 2228'], r'batson|peremptory (challenge|strike)|jury selection', r'peremptory|batson|jury selection|venire')
m('apprendi', 'Jury findings and sentencing (Apprendi)', 'trial-rights',
  'Any fact that increases the maximum punishment must be found by a jury beyond a reasonable doubt.',
  ['530 U.S. 466', '542 U.S. 296', '543 U.S. 220', '570 U.S. 99'], r'apprendi|sentencing guidelines|blakely|booker', r'apprendi|jury.{0,60}(find|fact).{0,60}(sentenc|punish)|sentencing guidelines')
m('ineffective-assistance', 'Ineffective assistance of counsel', 'trial-rights',
  'The Strickland test for deficient performance and prejudice, including in plea bargaining.',
  ['466 U.S. 668', '559 U.S. 356', '566 U.S. 156', '566 U.S. 134'], r'ineffective assistance|strickland', r'ineffective assistance|effective assistance')
m('confrontation', 'Confrontation Clause', 'trial-rights',
  'The right to cross-examine witnesses; testimonial hearsay after Crawford.',
  ['541 U.S. 36', '547 U.S. 813', '557 U.S. 305', '144 S. Ct. 1785'], r'confrontation clause|testimonial hearsay|crawford v\.? washington', r'confront|testimonial|cross.examin')
m('double-jeopardy', 'Double jeopardy', 'trial-rights',
  'No second prosecution or punishment for the same offense, and the dual-sovereignty rule.',
  ['284 U.S. 299', '395 U.S. 784', '474 U.S. 82', '139 S. Ct. 1960'], r'double jeopardy|dual sovereign', r'double jeopardy|twice (put )?in jeopardy')
m('juvenile-sentencing', 'Juvenile sentencing', 'punishment',
  'The Eighth Amendment limits on death and life-without-parole sentences for juveniles.',
  ['543 U.S. 551', '560 U.S. 48', '567 U.S. 460', '577 U.S. 190', '141 S. Ct. 1307'], r'juvenile.{0,40}(sentenc|life without parole|death penalty)', r'juvenile')
m('death-penalty-procedure', 'Death penalty procedure', 'punishment',
  'Furman, Gregg and the rules that structure capital sentencing.',
  ['408 U.S. 238', '428 U.S. 153', '428 U.S. 280', '481 U.S. 279', '536 U.S. 304'], r'capital sentencing|death penalty|capital punishment', r'death (penalty|sentence)|capital')
m('excessive-fines', 'Excessive fines and bail', 'punishment',
  'Limits on fines, forfeitures and bail under the Eighth Amendment.',
  ['342 U.S. 1', '481 U.S. 739', '524 U.S. 321', '139 S. Ct. 682'], r'excessive fines?|civil forfeiture|excessive bail', r'excessive fine|forfeiture|bail')
m('miranda-exceptions', 'Miranda exceptions', 'self-incrimination',
  "Public safety, impeachment and other limits on Miranda's exclusion of statements.",
  ['401 U.S. 222', '467 U.S. 649', '470 U.S. 298', '560 U.S. 370'], r'miranda', r'miranda|public safety exception|invoke.{0,30}(right to )?(silence|counsel)')
