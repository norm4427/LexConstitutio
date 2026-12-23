"""Map current state constitution provisions to federal counterpart clauses (clause-xwalk.js).

Item 32 (today's text; separate from item 25's 1791 & 1868 counterparts).
Covers the nine states with constitutions built in this batch:
  IL (1970), MA (1780), NH (1784), VT (1793), NJ (1947), VA (1971), GA (1983), SC (1895), DE (1897).

Reads today's public text from data/raw/state-const-text/<st>.json (fetched from the site's R2 copy
by `python scripts/build_const_search.py --fetch`; git-ignored). Every federal slug & key is checked
against docs/data/clause-xwalk.js, and every state section key is checked against
data/state-const/reader-keys.json.

Output:
  docs/data/state-federal-clauses.js   (single-line window.STATE_FED_CLAUSES = {...};)

Usage:
  python scripts/build_state_federal_clauses.py
  python scripts/build_state_federal_clauses.py --check
"""
import collections
import datetime
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
RAW_TEXT_DIR = os.path.join(ROOT, 'data', 'raw', 'state-const-text')
READER_KEYS = os.path.join(ROOT, 'data', 'state-const', 'reader-keys.json')
OUT_JS = os.path.join(DATA, 'state-federal-clauses.js')

STATE_ORDER = ['il', 'ma', 'nh', 'vt', 'nj', 'va', 'ga', 'sc', 'de']

STATES_META = {
    'il': {
        'name': 'Illinois',
        'title': 'Illinois Constitution of 1970 (as amended)',
        'code': 'ilcons',
        'source': 'https://www.ilga.gov/legislation/constitution',
        'credit': 'Legislative Reference Bureau, Illinois General Assembly',
    },
    'ma': {
        'name': 'Massachusetts',
        'title': 'Massachusetts Constitution of 1780 (as amended)',
        'code': 'macons',
        'source': 'https://malegislature.gov/Laws/Constitution',
        'credit': 'Massachusetts Legislature',
    },
    'nh': {
        'name': 'New Hampshire',
        'title': 'New Hampshire Constitution of 1784 (as amended)',
        'code': 'nhcons',
        'source': 'https://www.nh.gov/sos/our-office/divisions/archives-records-management/us-and-state-constitutions.html',
        'credit': 'New Hampshire General Court',
    },
    'vt': {
        'name': 'Vermont',
        'title': 'Vermont Constitution of 1793 (as amended)',
        'code': 'vtcons',
        'source': 'https://legislature.vermont.gov/statutes/constitution-of-the-state-of-vermont/',
        'credit': 'Vermont General Assembly',
    },
    'nj': {
        'name': 'New Jersey',
        'title': 'New Jersey Constitution of 1947 (as amended)',
        'code': 'njcons',
        'source': 'https://www.njleg.state.nj.us/constitution',
        'credit': 'New Jersey Legislature',
    },
    'va': {
        'name': 'Virginia',
        'title': 'Virginia Constitution of 1971 (as amended)',
        'code': 'vacons',
        'source': 'https://law.lis.virginia.gov/constitution/',
        'credit': 'Virginia Division of Legislative Services',
    },
    'ga': {
        'name': 'Georgia',
        'title': 'Georgia Constitution of 1983 (as amended)',
        'code': 'gacons',
        'source': 'https://sos.ga.gov/page/georgia-constitution',
        'credit': 'Georgia Secretary of State',
    },
    'sc': {
        'name': 'South Carolina',
        'title': 'South Carolina Constitution of 1895 (as amended)',
        'code': 'sccons',
        'source': 'https://www.scstatehouse.gov/scconstitution/scconst.php',
        'credit': 'South Carolina Legislative Services Agency',
    },
    'de': {
        'name': 'Delaware',
        'title': 'Delaware Constitution of 1897 (as amended)',
        'code': 'decons',
        'source': 'https://delcode.delaware.gov/constitution/index.html',
        'credit': 'Delaware General Assembly',
    },
}

# Checked state provision -> federal clause slugs (each verified against clause-xwalk.js).
# The pairs and notes are the site's own (AI-made and checked against the official text):
# the page labels them as such.
# Tuple: (state_key, [federal_slugs], brief comparative note)
HAND_CHECKED = {
    'il': [
        ('I-2', ['due-process-14', 'equal-protection'], 'Combines due process and equal protection in one clause.'),
        ('I-3', ['free-exercise', 'establishment'], 'Protects free exercise and bars compelled attendance or support; prohibits preference for any religion.'),
        ('I-4', ['free-speech', 'free-press'], 'States an affirmative right to speak, write and publish freely, with truth as a defense in libel.'),
        ('I-5', ['assembly-petition'], 'Covers assembly, petitioning for redress, and applying to those invested with government powers.'),
        ('I-6', ['fourth-amendment'], 'Adds explicit protections against invasions of privacy and eavesdropping devices.'),
        ('I-7', ['grand-jury'], 'Allows prosecution by information with a prompt preliminary hearing in place of grand jury indictment.'),
        ('I-8', ['sixth-trial', 'confrontation', 'counsel'], 'Lists the right to appear in person and by counsel, a copy of the accusation, confrontation, compulsory process, and a speedy public trial by an impartial jury of the county.'),
        ('I-9', ['eighth-amendment', 'habeas'], 'Guarantees bail for most offenses (with listed exceptions) and bars suspending habeas corpus except in rebellion or invasion.'),
        ('I-10', ['self-incrimination', 'double-jeopardy'], 'Bars compelled self-incrimination and placing any person twice in jeopardy for the same offense.'),
        ('I-11', ['eighth-amendment'], 'Requires penalties proportionate to the seriousness of the offense and oriented toward restoring the offender to useful citizenship.'),
        ('I-13', ['seventh-amendment'], 'Preserves the right of trial by jury as heretofore enjoyed.'),
        ('I-15', ['takings'], 'Requires just compensation when private property is taken or damaged for public use, determined by a jury.'),
        ('I-16', ['attainder-ex-post-facto', 'contract-clause'], 'Bars ex post facto laws, contract impairments, and irrevocable grants of special privileges or immunities.'),
        ('I-18', ['equal-protection'], 'Expressly bars denying or abridging equal protection on account of sex.'),
        ('I-21', ['third-amendment'], 'Bars quartering soldiers in peacetime without owner consent, or in war except as provided by law.'),
        ('I-22', ['second-amendment'], 'Qualifies the individual right to keep and bear arms as "Subject only to the police power."'),
        ('I-24', ['ninth-amendment'], 'Retains unenumerated rights of individual citizens.'),
        ('II-1', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'Expressly states separation of powers: legislative, executive and judicial branches are separate.'),
        ('III-1', ['twenty-sixth-amendment'], 'Sets voting qualifications at U.S. citizenship, age 18 or older, and 30 days residence.'),
        ('III-8', ['fifteenth-amendment', 'nineteenth-amendment'], 'Prohibits racial and sex discrimination in voting.'),
        ('IV-1', ['legislative-vesting'], 'Vests legislative power in the General Assembly (Senate and House of Representatives).'),
        ('IV-9', ['presentment'], "Sets the Governor's veto procedure, including amendatory and item/reduction vetoes."),
        ('IV-12', ['speech-debate'], 'Protects legislators from questioning elsewhere for speech or debate in either house.'),
        ('IV-14', ['impeachment', 'speaker-impeachment-power', 'impeachment-trials', 'impeachment-judgments'], 'Lets the House impeach by a majority of its elected members; the Senate tries impeachments and convicts by two-thirds, with judgment limited to removal and disqualification.'),
        ('V-8', ['executive-vesting', 'take-care'], 'Grants supreme executive power and charges the Governor with faithful execution of the laws.'),
        ('V-9', ['appointments', 'recess-appointments'], 'Sets gubernatorial appointment power with Senate advice and consent, and temporary appointments during a Senate recess.'),
        ('V-12', ['pardon'], 'Lets the Governor grant reprieves, commutations and pardons for all offenses, after conviction.'),
        ('VI-1', ['judicial-vesting'], 'Vests judicial power in a Supreme Court, an Appellate Court and Circuit Courts.'),
        ('VIII-2', ['appropriations'], 'Requires appropriations by law before public funds are expended.'),
        ('X-3', ['establishment'], 'Bars public funds, grants or land for any church or sectarian purpose, including schools controlled by a church.'),
        ('XII-1', ['militia'], 'Defines state militia membership.'),
        ('XII-4', ['commander-in-chief'], "Names the Governor commander-in-chief of the state's organized militia."),
        ('XIV-1', ['article-v'], 'Provides for calling a state constitutional convention.'),
        ('XIV-2', ['article-v'], 'Provides for constitutional amendments proposed by the General Assembly.'),
    ],
    'ma': [
        ('P1-2', ['free-exercise'], 'Protects worshipping God according to conscience so long as public peace and others’ worship are not disturbed.'),
        ('P1-10', ['takings'], 'Requires reasonable compensation when an individual’s property is appropriated to public uses.'),
        ('P1-12', ['due-process-14', 'self-incrimination', 'confrontation', 'counsel', 'sixth-trial'], 'Requires a full description of the charge, bars compelled self-incrimination, and guarantees face-to-face confrontation, defense by counsel, jury trial, and "law of the land" protection.'),
        ('P1-14', ['fourth-amendment'], 'Protects against unreasonable searches and seizures and requires sworn, particularized warrants.'),
        ('P1-15', ['seventh-amendment'], 'Holds trial by jury in property controversies and civil suits sacred, except as heretofore otherwise practiced.'),
        ('P1-17', ['second-amendment'], 'Protects the right to keep and bear arms "for the common defence" and subordinates military power to civil authority.'),
        ('P1-19', ['assembly-petition'], 'Protects peaceable assembly, instructing representatives, and petitioning the legislature for redress of grievances.'),
        ('P1-21', ['speech-debate'], 'Shields legislative deliberation, speech and debate from any accusation, action or complaint in another court or place.'),
        ('P1-24', ['attainder-ex-post-facto'], 'Declares laws punishing prior actions not previously declared crimes unjust, oppressive and inconsistent with free government.'),
        ('P1-25', ['attainder-ex-post-facto'], 'Bars the legislature from declaring any subject guilty of treason or felony.'),
        ('P1-26', ['eighth-amendment'], 'Bars excessive bail or sureties, excessive fines, and cruel or unusual punishments (modified by Amend. Art. 116 on capital punishment).'),
        ('P1-27', ['third-amendment'], 'Bars quartering soldiers in peacetime without owner consent, or in wartime except by civil magistrate under legislative rules.'),
        ('P1-30', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'Expressly bars each branch from exercising the powers of the other two, "to the end it may be a government of laws and not of men."'),
        ('P2C1S1-1', ['legislative-vesting'], 'Establishes the General Court of Massachusetts with two branches, a Senate and House of Representatives.'),
        ('P2C1S1-2', ['presentment'], 'Requires bills and resolves to be laid before the Governor for approval or veto, with two-thirds override (period updated to ten days by Amend. Art. 90).'),
        ('P2C1S2-8', ['impeachment', 'impeachment-trials', 'impeachment-judgments'], 'Makes the Senate the court to hear and determine all impeachments, limiting judgment to removal and disqualification.'),
        ('P2C1S3-6', ['impeachment', 'speaker-impeachment-power'], 'Names the House of Representatives the grand inquest with power to impeach before the Senate.'),
        ('P2C2S1-1', ['executive-vesting'], 'Establishes the Governor as supreme executive magistrate.'),
        ('P2C2S1-9', ['appointments'], 'Provides for gubernatorial nomination and appointment of judicial officers with advice and consent of the Executive Council.'),
        ('P2C2S1-11', ['appropriations'], 'Bars issuing moneys from the treasury except by warrant of the Governor with council consent, agreeably to acts and resolves of the General Court.'),
        ('P2C6-7', ['habeas'], 'Guarantees habeas corpus and bars suspension except upon the most urgent occasions, for no longer than twelve months.'),
        ('AM-11', ['establishment'], 'Puts all religious sects equally under the protection of the law and bars establishing any one by law over another. Replaced Pt. 1, Art. 3, which had allowed public support of Protestant teachers.'),
        ('AM-46', ['free-exercise'], 'Bars laws prohibiting the free exercise of religion.'),
        ('AM-48', ['article-v'], 'Provides for amendments proposed by legislators or by popular initiative, voted on in joint session in two successive legislatures and then approved by the voters.'),
        ('AM-54', ['commander-in-chief'], 'Replaces Pt. 2, Ch. 2, § 1, Art. 7 and makes the Governor commander-in-chief of state military and naval forces.'),
        ('AM-73', ['pardon'], 'Replaces Pt. 2, Ch. 2, § 1, Art. 8, vesting pardoning power (except impeachments) in the Governor with advice of the Council, after conviction.'),
        ('AM-77', ['free-speech', 'free-press'], 'Supersedes Pt. 1, Art. 16 to protect both liberty of the press and the right of free speech.'),
        ('AM-100', ['twenty-sixth-amendment'], 'Lowers the voting age in Amend. Art. 3 to eighteen.'),
        ('AM-103', ['establishment'], 'Bars public money for founding, maintaining or aiding any church or religious society, and for primary or secondary schools not publicly owned. Replaced § 2 of Amend. Art. 46.'),
        ('AM-106', ['equal-protection'], 'Replaces Pt. 1, Art. 1 and expressly bars denying or abridging equality under the law because of sex, race, color, creed or national origin.'),
        ('AM-116', ['eighth-amendment'], 'Amends Pt. 1, Art. 26 to state that no constitutional provision bars the legislature from authorizing the death penalty.'),
    ],
    'nh': [
        ('I-2', ['equal-protection'], 'Declares natural rights and (by 1974 amendment) bars denying or abridging equality of rights under the law on account of race, creed, color, sex or national origin.'),
        ('I-2-a', ['second-amendment'], 'Added in 1982: protects the right of all persons to keep and bear arms in defense of themselves, their families, their property and the state.'),
        ('I-2-b', ['fourth-amendment'], 'Protects a right to live free from governmental intrusion in private or personal information, which the Fourth Amendment does not state in terms.'),
        ('I-5', ['free-exercise'], 'Recognizes the unalienable right to worship God according to conscience, without restraint unless disturbing the public peace or others’ worship.'),
        ('I-6', ['establishment'], 'Bars compelled payments to the schools of any sect and any subordination of one sect or denomination to another.'),
        ('I-11', ['twenty-sixth-amendment', 'twenty-fourth-amendment'], 'Guarantees free elections and an equal right to vote at age 18, and bars denying the vote for non-payment of any tax.'),
        ('I-12', ['takings'], 'Bars taking property for public uses without owner or legislative consent (does not contain an express "just compensation" clause).'),
        ('I-12-a', ['takings'], 'Bars using eminent domain to transfer property to another person for private development or other private use.'),
        ('I-15', ['due-process-14', 'self-incrimination', 'confrontation', 'counsel', 'sixth-trial'], 'Covers the charge, self-incrimination, confrontation, counsel (at state expense if need is shown), and protection by "the judgment of his peers, or the law of the land."'),
        ('I-16', ['double-jeopardy', 'sixth-trial'], 'Bars retrial after acquittal for the same offense and requires jury trial for capital punishment.'),
        ('I-17', ['criminal-jury-venue'], 'Requires trial in the county or judicial district where the crime was committed, unless the defendant seeks a move to get a fair trial.'),
        ('I-18', ['eighth-amendment'], 'Says penalties ought to be proportioned to the offense and that the true design of punishment is to reform.'),
        ('I-19', ['fourth-amendment'], 'Protects against unreasonable searches and seizures and requires oath-supported warrants with special designation.'),
        ('I-20', ['seventh-amendment'], 'Preserves civil jury trial in property controversies and suits exceeding $1,500 (or involving title to real estate).'),
        ('I-22', ['free-speech', 'free-press'], 'Declares free speech (added 1968) and liberty of the press essential and to be inviolably preserved.'),
        ('I-23', ['attainder-ex-post-facto'], 'Bars retrospective laws both for deciding civil causes and for punishing offenses.'),
        ('I-24', ['militia'], 'Declares a well regulated militia the proper, natural and sure defense of a state.'),
        ('I-27', ['third-amendment'], 'Bars quartering soldiers in peacetime without owner consent, or in war except by civil authorities under legislative rules.'),
        ('I-30', ['speech-debate'], 'Protects freedom of deliberation, speech and debate in either house from action, complaint or prosecution elsewhere.'),
        ('I-32', ['assembly-petition'], 'Protects peaceable assembly, instructing representatives, and petitioning the legislature for redress of grievances.'),
        ('I-33', ['eighth-amendment'], 'Bars excessive bail or sureties, excessive fines, and cruel or unusual punishments.'),
        ('I-37', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'States that legislative, executive and judicial powers ought to be kept as separate and independent as free government admits.'),
        ('II-2', ['legislative-vesting'], 'Vests supreme legislative power in the Senate and House of Representatives.'),
        ('II-17', ['impeachment', 'speaker-impeachment-power'], 'Names the House of Representatives the Grand Inquest with power to impeach before the Senate.'),
        ('II-38', ['impeachment', 'impeachment-trials'], 'Makes the Senate a court to try all impeachments for bribery, corruption, malpractice or maladministration in office; it states no two-thirds requirement to convict.'),
        ('II-39', ['impeachment-judgments'], 'Limits judgment to removal and disqualification, leaving the person open to criminal prosecution.'),
        ('II-41', ['executive-vesting', 'take-care'], 'Vests executive power in the Governor and makes the Governor responsible for faithful execution of the laws.'),
        ('II-44', ['presentment'], 'Sets presentment, five-day veto return, and two-thirds override procedure for bills.'),
        ('II-46', ['appointments'], 'Provides for nomination and appointment of judicial officers and the attorney general by the Governor and Executive Council.'),
        ('II-51', ['commander-in-chief'], 'Names the Governor commander-in-chief of all military forces of the state.'),
        ('II-52', ['pardon'], 'Vests pardoning power (except impeachments) in the Governor with advice of the Council, after conviction.'),
        ('II-56', ['appropriations'], 'Bars issuing moneys from the treasury except by warrant of the Governor with council consent, agreeably to General Court acts and resolves.'),
        ('II-72-a', ['judicial-vesting'], 'Vests judicial power in the Supreme Court, the Superior Court, and lower courts established by the legislature.'),
        ('II-83', ['establishment'], 'Bars granting tax money for the schools or institutions of any religious sect or denomination.'),
        ('II-91', ['habeas'], 'Guarantees habeas corpus and bars suspension except on the most urgent occasions, for no longer than three months.'),
        ('II-100', ['article-v'], 'Provides for amending the Constitution through three-fifths legislative proposal or a constitutional convention, each requiring two-thirds voter approval.'),
    ],
    'vt': [
        ('I-1', ['thirteenth-amendment'], 'Declares natural rights and expressly prohibits slavery and indentured servitude in any form.'),
        ('I-2', ['takings'], 'Requires that when private property is taken for public use, the owner receive an equivalent in money.'),
        ('I-3', ['free-exercise', 'establishment'], 'Protects rights of conscience and bars compelled worship or support; retains an older sentence on observing the Sabbath.'),
        ('I-7', ['equal-protection'], 'The Common Benefits Clause: government is for the common benefit of the people, not the particular advantage of any person, family or set of persons. It predates the Fourteenth Amendment and does not use the words "equal protection."'),
        ('I-9', ['takings'], 'States that no part of a person’s property can be justly taken or applied to public uses without owner or legislative consent.'),
        ('I-10', ['sixth-trial', 'confrontation', 'counsel', 'self-incrimination', 'due-process-14'], 'Protects counsel, accusation, confrontation, compulsory process, speedy public jury trial, protection against self-incrimination, and "laws of the land" liberty.'),
        ('I-11', ['fourth-amendment'], 'Protects persons, houses, papers and possessions from search or seizure, and condemns warrants without a sworn foundation or particular description; it does not use the word "unreasonable."'),
        ('I-12', ['seventh-amendment'], 'Holds trial by jury sacred for issues of fact proper for a jury’s cognizance in a court of law.'),
        ('I-13', ['free-speech', 'free-press'], 'Protects freedom of speech and writing and publishing sentiments on government transactions, and bars restraining the press.'),
        ('I-14', ['speech-debate'], 'Protects legislative deliberation, speech and debate from action, complaint or prosecution elsewhere.'),
        ('I-16', ['second-amendment'], 'Protects the people’s right to bear arms "for the defence of themselves and the State" and subordinates military power to civil power.'),
        ('I-20', ['assembly-petition'], 'Protects peaceable assembly, instructing representatives, and applying to the legislature for redress of grievances.'),
        ('II-2', ['legislative-vesting'], 'Vests supreme legislative power in a Senate and House of Representatives.'),
        ('II-3', ['executive-vesting'], 'Vests supreme executive power in the Governor (or Lieutenant-Governor in the Governor’s absence).'),
        ('II-4', ['judicial-vesting'], 'Vests judicial power in a unified judicial system composed of the Supreme Court, Superior Court, and subordinate courts.'),
        ('II-5', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'Requires legislative, executive and judiciary departments to be separate and distinct.'),
        ('II-11', ['presentment'], 'Requires bills passed by both houses to be presented to the Governor, with two-thirds override of a veto.'),
        ('II-20', ['pardon', 'take-care', 'commander-in-chief', 'appointments'], 'Bundles gubernatorial commissioning/appointments, pardon power (with treason and impeachment limits), faithful execution, and commander-in-chief authority.'),
        ('II-27', ['appropriations'], 'Bars drawing money from the treasury unless first appropriated by act of legislation.'),
        ('II-38', ['seventh-amendment'], 'Guarantees jury trial for issues proper for a jury unless the parties otherwise agree.'),
        ('II-40', ['eighth-amendment'], 'Bars excessive bail and sets conditions under which pretrial release may be denied.'),
        ('II-41', ['habeas'], 'Flatly bars suspending the writ of habeas corpus in any case and declares it issuable of right.'),
        ('II-42', ['twenty-sixth-amendment'], 'Grants voting privileges to U.S. citizens age eighteen and older who satisfy residence rules and take the voter’s oath.'),
        ('II-57', ['impeachment', 'speaker-impeachment-power'], 'Gives the House of Representatives power to order impeachments by two-thirds vote.'),
        ('II-58', ['impeachment', 'impeachment-trials', 'impeachment-judgments'], 'Gives the Senate sole power to try impeachments, requiring two-thirds concurrence to convict.'),
        ('II-59', ['militia'], 'Provides for training and arming inhabitants for state defense under federal and state regulations.'),
        ('II-60', ['attainder-ex-post-facto'], 'Bars the legislature from declaring any person guilty of treason or felony, or commuting a felony sentence.'),
        ('II-72', ['article-v'], 'Sets the multi-session legislative proposal and voter-ratification process for amending the Constitution.'),
    ],
    'nj': [
        ('I-3', ['free-exercise', 'establishment'], 'Protects worship according to conscience and bars compelled attendance or taxes to support churches or ministers.'),
        ('I-4', ['establishment', 'religious-test'], 'Bars establishing one religious sect in preference to another and prohibits any religious or racial test for public office.'),
        ('I-5', ['equal-protection'], 'Bars discrimination in civil or military rights and segregation in the militia or public schools because of religion, race, color, ancestry or national origin.'),
        ('I-6', ['free-speech', 'free-press'], 'States an affirmative right to speak, write and publish freely, bars abridging speech or press, and makes truth a libel defense.'),
        ('I-7', ['fourth-amendment'], 'Mirrors the Fourth Amendment’s bar on unreasonable searches and seizures and warrant requirements.'),
        ('I-8', ['grand-jury'], 'Requires presentment or indictment of a grand jury for criminal offenses, with military and impeachment exceptions.'),
        ('I-9', ['seventh-amendment'], 'Preserves civil trial by jury as inviolate while permitting six-person juries and five-sixths verdicts by law.'),
        ('I-10', ['sixth-trial', 'confrontation', 'counsel'], 'Mirrors Sixth Amendment rights to speedy public jury trial, accusation notice, confrontation, compulsory process and counsel.'),
        ('I-11', ['double-jeopardy', 'eighth-amendment'], 'Bars retrial after acquittal for the same offense and establishes eligibility and denial standards for pretrial release.'),
        ('I-12', ['eighth-amendment'], 'Bars excessive bail, excessive fines and cruel and unusual punishments, with a capital punishment proviso.'),
        ('I-14', ['habeas'], 'Bars suspending habeas corpus unless rebellion or invasion requires it for public safety.'),
        ('I-16', ['third-amendment'], 'Bars quartering soldiers in peacetime without owner consent, or in war except as prescribed by law.'),
        ('I-17', ['treason'], 'Defines treason against the State and requires two witnesses to the same overt act or confession in open court.'),
        ('I-18', ['assembly-petition'], 'Protects peaceable assembly, consulting for the common good, and petitioning for redress of grievances.'),
        ('I-20', ['takings'], 'Requires just compensation when private property is taken for public use (first made when taken by individuals or private corporations).'),
        ('I-21', ['ninth-amendment'], 'States that enumerating rights shall not be construed to impair or deny others retained by the people.'),
        ('II-1.3', ['twenty-sixth-amendment'], 'Sets voting qualifications at U.S. citizenship, age 18, and 30 days residence in the state and county.'),
        ('III-1', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'Divides government powers into three distinct branches and bars each from exercising powers belonging to another.'),
        ('IV-1.1', ['legislative-vesting'], 'Vests legislative power in a Senate and General Assembly.'),
        ('IV-4.9', ['speech-debate'], 'Protects legislators from questioning in any other place for speech or debate in either house or a committee meeting.'),
        ('IV-7.3', ['attainder-ex-post-facto', 'contract-clause'], 'Bars bills of attainder, ex post facto laws, contract impairments, and depriving a party of existing contract remedies.'),
        ('V-1.1', ['executive-vesting'], 'Vests executive power in the Governor.'),
        ('V-1.11', ['take-care'], 'Directs the Governor to take care that the laws be faithfully executed and authorizes court actions for compliance.'),
        ('V-1.12', ['commander-in-chief', 'appointments'], 'Names the Governor commander-in-chief of state military forces and grants appointment power with Senate advice and consent.'),
        ('V-1.14', ['presentment'], 'Sets presentment, veto return, conditional veto/amendment, and two-thirds override procedures.'),
        ('V-2.1', ['pardon'], 'Authorizes the Governor to grant pardons and reprieves except for impeachment and treason.'),
        ('V-3.1', ['militia'], 'Provides for organizing, arming and regulating a militia conforming to U.S. armed forces standards.'),
        ('VI-1.1', ['judicial-vesting'], 'Vests judicial power in a Supreme Court, a Superior Court, and other courts of limited jurisdiction.'),
        ('VII-3.2', ['impeachment', 'speaker-impeachment-power', 'impeachment-trials'], 'Gives the General Assembly sole power to impeach and the Senate sole power to try impeachments, requiring two-thirds to convict.'),
        ('VII-3.3', ['impeachment-judgments'], 'Limits judgment to removal and disqualification, leaving the person open to criminal prosecution.'),
        ('VIII-2.2', ['appropriations'], 'Bars drawing money from the State treasury except for appropriations made by law, and requires a balanced general appropriation.'),
        ('IX-1', ['article-v'], 'Allows legislative constitutional amendments by three-fifths vote in one session or majority vote in two successive legislative years.'),
    ],
    'va': [
        ('I-5', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'States that the legislative, executive and judicial departments should be separate and distinct.'),
        ('I-8', ['sixth-trial', 'confrontation', 'self-incrimination', 'double-jeopardy', 'due-process-14'], 'Guarantees accusation notice, confrontation, speedy public jury trial, "law of the land" liberty protection, self-incrimination protection, and double jeopardy protection.'),
        ('I-9', ['eighth-amendment', 'habeas', 'attainder-ex-post-facto'], 'Combines bars on excessive bail/fines and cruel and unusual punishment, habeas suspension, bills of attainder, and ex post facto laws.'),
        ('I-10', ['fourth-amendment'], 'Declares general warrants lacking evidence or particularity grievous and oppressive and forbids granting them.'),
        ('I-11', ['due-process-14', 'contract-clause', 'equal-protection', 'seventh-amendment', 'takings'], 'Combines due process, contract clause, anti-discrimination, civil jury trial, and detailed takings limits including lost profits and lost access.'),
        ('I-12', ['free-speech', 'free-press', 'assembly-petition'], 'Protects freedom of speech and the press, peaceable assembly, and petitioning for redress of grievances.'),
        ('I-13', ['second-amendment', 'militia'], 'Pairs a well regulated militia clause with "the right of the people to keep and bear arms shall not be infringed" and civil subordination.'),
        ('I-16', ['free-exercise', 'establishment', 'religious-test'], 'Guarantees free exercise of religion, bars compelled attendance or religious taxes, and forbids any religious test or sectarian preference.'),
        ('I-17', ['ninth-amendment'], 'Provides that enumerated rights shall not be construed to limit other rights of the people not therein expressed.'),
        ('II-1', ['twenty-sixth-amendment'], 'Sets voting qualifications at U.S. citizenship, age eighteen, residence, and registration.'),
        ('III-1', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'Mandates separate legislative, executive and judicial departments, with an express proviso permitting administrative agencies.'),
        ('IV-1', ['legislative-vesting'], 'Vests legislative power in a General Assembly consisting of a Senate and House of Delegates.'),
        ('IV-9', ['speech-debate'], 'Protects legislators from questioning in any other place for speech or debate in either house.'),
        ('IV-16', ['establishment'], 'Bars appropriations to any church or sectarian society, or to an institution controlled by one.'),
        ('IV-17', ['impeachment', 'speaker-impeachment-power', 'impeachment-trials', 'impeachment-judgments'], 'Lets the House of Delegates impeach and gives the Senate sole power to try impeachments, with two-thirds of senators present needed to convict.'),
        ('V-1', ['executive-vesting'], 'Vests chief executive power in the Governor for a four-year term, barred from consecutive terms.'),
        ('V-6', ['presentment'], 'Sets presentment, seven-day action window, amendatory recommendation, and two-thirds override procedures.'),
        ('V-7', ['take-care', 'commander-in-chief'], 'Charges the Governor with faithful execution of the laws and names the Governor commander-in-chief of state armed forces.'),
        ('V-10', ['appointments'], 'Authorizes the Governor to appoint executive department heads subject to confirmation prescribed by the General Assembly.'),
        ('V-12', ['pardon'], 'Grants reprieves, pardons, commutation of capital punishment, and restoration of political disabilities after conviction (except impeachments).'),
        ('VI-1', ['judicial-vesting'], 'Vests judicial power in a Supreme Court and subordinate courts established by the General Assembly.'),
        ('X-7', ['appropriations'], 'Bars paying money out of the State treasury except in pursuance of appropriations made by law.'),
        ('XII-1', ['article-v'], 'Provides for amendments approved by two successive General Assemblies and a majority of voters.'),
        ('XII-2', ['article-v'], 'Authorizes calling a constitutional convention by two-thirds vote of each house.'),
    ],
    'ga': [
        ('I-1.1', ['due-process-14'], 'Bars depriving any person of life, liberty or property except by due process of law.'),
        ('I-1.2', ['equal-protection'], 'States that protection to person and property shall be impartial and complete and guarantees equal protection of the laws.'),
        ('I-1.3', ['free-exercise'], 'Protects the natural and inalienable right to worship God according to conscience without human interference.'),
        ('I-1.4', ['free-exercise', 'religious-test'], 'Bars molesting inhabitants or barring them from public office on account of religious opinions, subject to peace and safety limits.'),
        ('I-1.5', ['free-speech', 'free-press'], 'Bars laws curtailing or restraining freedom of speech or of the press while holding speakers responsible for abuse.'),
        ('I-1.7', ['citizenship-clause', 'privileges-or-immunities'], 'Declares U.S. citizens resident in Georgia to be citizens of the state and directs the legislature to protect the rights, privileges and immunities of citizenship.'),
        ('I-1.8', ['second-amendment'], 'Protects the right to keep and bear arms while allowing the General Assembly to prescribe the manner in which arms may be borne.'),
        ('I-1.9', ['assembly-petition'], 'Protects peaceable assembly and applying by petition or remonstrance for redress of grievances.'),
        ('I-1.10', ['attainder-ex-post-facto', 'contract-clause'], 'Bars bills of attainder, ex post facto laws, retroactive laws, contract impairments, and irrevocable grants of special privileges.'),
        ('I-1.11', ['seventh-amendment', 'sixth-trial'], 'Preserves civil jury trial (with default-judgment exception) and guarantees criminal defendants a public, speedy trial by an impartial jury.'),
        ('I-1.13', ['fourth-amendment'], 'Mirrors the Fourth Amendment’s ban on unreasonable searches and seizures and warrant requirements.'),
        ('I-1.14', ['counsel', 'confrontation'], 'Guarantees counsel, accusation copy, list of witnesses on demand, compulsory process and confrontation in criminal cases.'),
        ('I-1.15', ['habeas'], 'Bars suspending habeas corpus except when rebellion or invasion requires it for public safety.'),
        ('I-1.16', ['self-incrimination'], 'Bars compelling testimony tending in any manner to be self-incriminating.'),
        ('I-1.17', ['eighth-amendment'], 'Bars excessive bail, excessive fines, cruel and unusual punishments, and abuse during arrest or imprisonment.'),
        ('I-1.18', ['double-jeopardy'], 'Bars putting any person in jeopardy of life or liberty more than once for the same offense, with new-trial and mistrial exceptions.'),
        ('I-1.19', ['treason'], 'Defines treason against the State and requires two witnesses to the same overt act or confession in open court.'),
        ('I-1.22', ['thirteenth-amendment'], 'Bars involuntary servitude except as punishment for crime after legal conviction or for contempt of court.'),
        ('I-1.29', ['ninth-amendment'], 'Provides that enumerating rights shall not deny inherent rights hitherto enjoyed by the people.'),
        ('I-2.3', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'States that legislative, judicial and executive powers shall forever remain separate and distinct.'),
        ('I-2.7', ['establishment'], 'Bars taking money from the public treasury, directly or indirectly, in aid of any church, sect, cult or sectarian institution.'),
        ('I-3.1', ['takings'], 'Requires just and adequate compensation before private property is taken or damaged for public purposes (with listed road/public-project exceptions).'),
        ('II-1.2', ['twenty-sixth-amendment'], 'Grants the right to vote to U.S. citizens who are at least 18 years old and meet Georgia residency and eligibility rules.'),
        ('III-1.1', ['legislative-vesting'], 'Vests legislative power in a General Assembly consisting of a Senate and House of Representatives.'),
        ('III-4.9', ['speech-debate'], 'Shields legislators from answering in any other place for anything spoken in either house or a committee meeting.'),
        ('III-7.1', ['impeachment', 'speaker-impeachment-power'], 'Gives the House of Representatives sole power to vote impeachment charges.'),
        ('III-7.2', ['impeachment', 'impeachment-trials'], 'Gives the Senate sole power to try impeachments, requiring two-thirds concurrence to convict.'),
        ('III-7.3', ['impeachment-judgments'], 'Limits judgment to removal, disqualification and loss of a state pension, without relieving civil or criminal liability.'),
        ('III-9.1', ['appropriations'], 'Bars drawing money from the treasury except by appropriation made by law.'),
        ('IV-2.2', ['pardon'], 'Vests clemency (reprieves, pardons, paroles, commutations) in an independent State Board of Pardons and Paroles rather than the Governor.'),
        ('V-2.1', ['executive-vesting'], 'Vests chief executive powers in the Governor.'),
        ('V-2.2', ['take-care'], 'Directs the Governor to take care that the laws are faithfully executed.'),
        ('V-2.3', ['commander-in-chief'], 'Names the Governor commander in chief of the military forces of the state.'),
        ('V-2.4', ['presentment'], 'Sets gubernatorial review, veto and two-thirds legislative override for bills and resolutions intended to have the effect of law.'),
        ('V-2.9', ['appointments'], 'Authorizes gubernatorial appointments with Senate confirmation where required, and bars renominating a rejected nominee for one year.'),
        ('VI-1.1', ['judicial-vesting'], 'Vests judicial power exclusively in enumerated classes of courts including the Supreme Court and Court of Appeals.'),
        ('X-1.2', ['article-v'], 'Provides for constitutional amendments proposed by two-thirds roll-call vote of each house and ratified by the voters.'),
        ('X-1.4', ['article-v'], 'Authorizes calling a constitutional convention by two-thirds concurrence of each house, subject to voter ratification.'),
    ],
    'sc': [
        ('I-2', ['establishment', 'free-exercise', 'free-speech', 'free-press', 'assembly-petition'], 'Closely parallels the First Amendment: bars laws respecting an establishment of religion, prohibiting free exercise, abridging speech or press, or restricting assembly and petition.'),
        ('I-3', ['privileges-or-immunities', 'due-process-14', 'equal-protection'], 'Protects privileges and immunities, due process of law, and equal protection of the laws in one section.'),
        ('I-4', ['attainder-ex-post-facto', 'contract-clause'], 'Bars bills of attainder, ex post facto laws, contract impairments, and titles of nobility or hereditary emoluments.'),
        ('I-8', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'Declares legislative, executive and judicial powers forever separate and distinct.'),
        ('I-10', ['fourth-amendment'], 'Adds express protection against "unreasonable invasions of privacy" and requires warrants to describe the information to be obtained.'),
        ('I-11', ['grand-jury'], 'Requires presentment or indictment of a grand jury for offenses beyond magistrate jurisdiction, while permitting waiver and a state grand jury.'),
        ('I-12', ['double-jeopardy', 'self-incrimination'], 'Bars placing any person twice in jeopardy for the same offense and bars compelled self-incrimination.'),
        ('I-13', ['takings'], 'Bars taking private property for private use, including for economic development, except to remedy blight, and requires just compensation first made for public use.'),
        ('I-14', ['seventh-amendment', 'sixth-trial', 'confrontation', 'counsel'], 'Preserves trial by jury inviolate and lists speedy public jury trial, accusation notice, confrontation, compulsory process and counsel.'),
        ('I-15', ['eighth-amendment'], 'Sets pretrial bail standards and bars excessive bail, excessive fines, and cruel, corporal or unusual punishment.'),
        ('I-17', ['treason'], 'Defines treason against the State and requires two witnesses to the same overt act or confession in open court.'),
        ('I-18', ['habeas'], 'Bars suspending habeas corpus unless insurrection, rebellion or invasion requires it for public safety.'),
        ('I-20', ['second-amendment', 'third-amendment'], 'Pairs militia-prefaced right to keep and bear arms with bans on peacetime standing armies, military subordination, and peacetime quartering of soldiers.'),
        ('II-4', ['twenty-sixth-amendment'], 'Grants voting rights to U.S. and state citizens age eighteen and older who are properly registered.'),
        ('III-1', ['legislative-vesting'], 'Vests legislative power in a Senate and House of Representatives styled the General Assembly.'),
        ('IV-1', ['executive-vesting'], 'Vests supreme executive authority in the Governor.'),
        ('IV-13', ['commander-in-chief'], 'Names the Governor Commander-in-Chief of the organized and unorganized militia of the State.'),
        ('IV-14', ['pardon'], 'Limits the Governor’s clemency power to reprieves and commuting death sentences to life; other clemency is provided by law.'),
        ('IV-15', ['take-care'], 'Directs the Governor to take care that the laws be faithfully executed, assisted by the Attorney General.'),
        ('IV-21', ['presentment'], 'Sets presentment, line-item veto for appropriations, and two-thirds override procedures.'),
        ('V-1', ['judicial-vesting'], 'Vests judicial power in a unified judicial system including a Supreme Court, Court of Appeals and Circuit Court.'),
        ('VI-2', ['religious-test'], 'The reverse of the federal rule: bars anyone who denies the existence of the Supreme Being from office. In Torcaso v. Watkins (1961) the U.S. Supreme Court held that a state may not require a declaration of belief in God for public office.'),
        ('X-8', ['appropriations'], 'Bars drawing money from the State or local treasury except in pursuance of appropriations made by law.'),
        ('XI-4', ['establishment'], 'Bars using public funds or credit for the direct benefit of any religious or other private educational institution.'),
        ('XIII-1', ['militia'], 'Defines state militia membership and exempts persons with religious scruples against bearing arms.'),
        ('XV-1', ['impeachment', 'speaker-impeachment-power'], 'Gives the House sole power of impeachment by two-thirds vote of all members elected.'),
        ('XV-2', ['impeachment', 'impeachment-trials', 'impeachment-judgments'], 'Gives the Senate sole power to try impeachments, requiring two-thirds vote to convict and limiting judgment to removal.'),
        ('XVI-1', ['article-v'], 'Provides for constitutional amendments proposed by two-thirds vote, approved by voters, and ratified by a majority of the next General Assembly.'),
        ('XVI-3', ['article-v'], 'Authorizes submitting the question of a constitutional convention by two-thirds vote of each branch.'),
    ],
    'de': [
        ('I-1', ['free-exercise', 'establishment'], 'Bars compelled worship or religious support, interference with rights of conscience, and any legal preference for a religious society or denomination.'),
        ('I-2', ['religious-test'], 'Bars requiring any religious test as a qualification for public office or trust.'),
        ('I-4', ['seventh-amendment'], 'Provides concisely that "Trial by jury shall be as heretofore."'),
        ('I-5', ['free-press', 'free-speech'], 'Protects freedom of the press and speaking, writing and printing on any subject, with truth as evidence in public-conduct prosecutions.'),
        ('I-6', ['fourth-amendment'], 'Protects persons, houses, papers and possessions against unreasonable searches and seizures and requires particularized, sworn warrants.'),
        ('I-7', ['sixth-trial', 'confrontation', 'counsel', 'self-incrimination', 'due-process-14'], 'Guarantees counsel, accusation notice, face-to-face confrontation, compulsory process, speedy public jury trial, self-incrimination protection, and "law of the land" protection.'),
        ('I-8', ['grand-jury', 'double-jeopardy', 'takings'], 'Bars criminal information for indictable offenses, double jeopardy, and taking property for public use without consent of representatives and compensation (does not add "just").'),
        ('I-11', ['eighth-amendment'], 'Bars excessive bail, excessive fines and "cruel punishments" (omits "unusual"), and requires regard for prisoners’ health in jail construction.'),
        ('I-13', ['habeas'], 'Bars suspending habeas corpus unless rebellion or invasion requires it for public safety.'),
        ('I-16', ['assembly-petition'], 'Protects orderly assembly and applying to government officers for redress of grievances by petition, remonstrance or address.'),
        ('I-18', ['third-amendment'], 'Bars quartering soldiers in peacetime without owner consent, or in war except by a civil magistrate under law.'),
        ('I-20', ['second-amendment'], 'Protects an individual right to keep and bear arms for defense of self, family, home and State, and for hunting and recreational use.'),
        ('I-21', ['equal-protection'], 'Bars denying or abridging equality of rights under the law on account of race, color, national origin or sex.'),
        ('II-1', ['legislative-vesting'], 'Vests legislative power in a General Assembly consisting of a Senate and House of Representatives.'),
        ('II-13', ['speech-debate'], 'Protects legislators from questioning in any other place for speech or debate in either house.'),
        ('III-1', ['executive-vesting'], 'Vests supreme executive powers of the State in the Governor.'),
        ('III-8', ['commander-in-chief'], 'Names the Governor commander-in-chief of the state’s army, navy and militia except when in U.S. service.'),
        ('III-9', ['appointments', 'recess-appointments'], 'Grants gubernatorial appointment power with Senate consent (for offices exceeding $1,500 annually) and recess appointment authority.'),
        ('III-17', ['take-care'], 'Directs the Governor to take care that the laws be faithfully executed.'),
        ('III-18', ['presentment'], 'Sets presentment, ten-day veto return, and three-fifths override procedure.'),
        ('IV-1', ['judicial-vesting'], 'Vests judicial power in a Supreme Court, Superior Court, Court of Chancery, Family Court, Court of Common Pleas, and other courts.'),
        ('VI-1', ['impeachment', 'speaker-impeachment-power', 'impeachment-trials'], 'Gives the House sole power to impeach (two-thirds vote) and the Senate sole power to try impeachments (two-thirds vote to convict).'),
        ('VI-2', ['impeachment', 'impeachment-judgments'], 'Sets grounds and limits impeachment judgment to removal and disqualification, leaving criminal liability intact.'),
        ('VI-3', ['treason'], 'Defines treason against the State and requires two witnesses to the same overt act or confession in open court.'),
        ('VII-1', ['pardon'], 'Authorizes gubernatorial reprieves, commutations and pardons (except impeachments), requiring written Board of Pardons recommendation for pardons or long reprieves.'),
        ('VIII-6', ['appropriations'], 'Bars drawing money from the treasury except by appropriation Act, and caps General Fund appropriations at 98% of estimated revenue.'),
        ('X-3', ['establishment'], 'Bars using public education funds in aid of any sectarian, church or denominational school.'),
        ('XV-7', ['grand-jury'], 'Lifts the bar on prosecuting by information for the matters covered by Art. IV, § 28 and Art. V, §§ 7 and 8.'),
        ('XVI-1', ['article-v'], 'Provides for constitutional amendments approved by two-thirds vote of two successive General Assemblies (no popular referendum required).'),
        ('XVI-2', ['article-v'], 'Authorizes submitting the question of a constitutional convention by two-thirds vote of each house.'),
    ],
}

# Where the matching words are not at the start of the section, quote from here instead.
# Checked by (st, k, slug) first, then (st, k).
QUOTE_FROM = {
    ('il', 'VIII-2'): '(b)',   # (a) is the budget; (b) is the appropriations requirement
    ('ma', 'P1-10', 'takings'): 'And whenever the public exigencies',
    ('ma', 'P1-12', 'due-process-14'): 'And no subject shall be arrested',
    ('ma', 'P1-12', 'confrontation'): 'And every subject shall have a right',
    ('ma', 'P1-12', 'counsel'): 'And every subject shall have a right',
    ('ma', 'P1-12', 'sixth-trial'): 'And the legislature shall not make any law',
    ('ma', 'P1-17', 'second-amendment'): 'The people have a right to keep',
    ('ma', 'AM-11', 'establishment'): 'all religious sects and denominations',
    ('ma', 'AM-46', 'free-exercise'): 'No law shall be passed prohibiting',
    ('ma', 'AM-48', 'article-v'): 'If in the next general court a legislative amendment',
    ('ma', 'AM-103', 'establishment'): 'no such grant, appropriation or use of public money',
    ('ma', 'P2C1S2-8', 'impeachment-judgments'): 'Their judgment',
    ('il', 'IV-14', 'impeachment-trials'): 'Impeachments shall be tried',
    ('il', 'IV-14', 'impeachment-judgments'): 'Judgment shall not extend',
    ('il', 'V-9', 'recess-appointments'): '(b) If, during a recess',
    ('nh', 'I-6', 'establishment'): 'But no person shall ever be compelled',
    ('nh', 'I-11', 'twenty-fourth-amendment'): 'The right to vote shall not be denied',
    ('nh', 'II-83', 'establishment'): 'no money raised by taxation',
    ('vt', 'I-3', 'establishment'): 'no person ought to, or of right can be compelled',
    ('vt', 'II-58', 'impeachment-trials'): 'The Senate shall have the sole power',
    ('vt', 'II-58', 'impeachment-judgments'): 'Judgment in cases of impeachment',
    ('nj', 'I-3', 'establishment'): 'nor under any pretense whatever',
    ('nj', 'VII-3.2', 'impeachment-trials'): 'All impeachments shall be tried',
    ('va', 'IV-17', 'impeachment-judgments'): 'Judgment in case of impeachment',
    ('va', 'IV-17', 'impeachment-trials'): 'When sitting for that purpose',
    ('sc', 'I-14', 'sixth-trial'): 'Any person charged',
    ('sc', 'I-14', 'confrontation'): 'Any person charged',
    ('sc', 'I-14', 'counsel'): 'to be fully heard in his defense',
    ('sc', 'I-20', 'second-amendment'): 'A well regulated militia',
    ('sc', 'XV-2', 'impeachment-trials'): 'All impeachments shall be tried',
    ('sc', 'XV-2', 'impeachment-judgments'): 'Judgment in such case',
    ('de', 'I-1', 'free-exercise'): 'no power shall or ought to be vested',
    ('il', 'I-9', 'habeas'): 'The privilege of the writ of habeas corpus',
    ('va', 'X-7'): 'No money shall be paid out',
    ('va', 'IV-9', 'speech-debate'): 'for any speech or debate',
    ('nj', 'IV-4.9', 'speech-debate'): 'for any statement, speech or debate',
    ('de', 'II-13', 'speech-debate'): 'for any speech or debate',
    ('ga', 'III-4.9', 'speech-debate'): 'No member shall be liable to answer',
    ('il', 'IV-12', 'speech-debate'): 'A member shall not be held to answer',
    ('vt', 'II-72'): 'the Senate by a vote of two-thirds',
    ('de', 'I-16'): 'the citizens have a right in an orderly manner',
    ('il', 'I-8', 'sixth-trial'): 'to have a speedy public trial',
    ('de', 'I-7', 'sixth-trial'): 'a speedy and public trial',
    ('de', 'I-7'): 'In all criminal prosecutions',
    ('de', 'III-9', 'recess-appointments'): 'The Governor shall have power to fill all vacancies that may happen during the recess',
    ('de', 'VI-1'): '(a) The House of Representatives',
    ('de', 'VI-1', 'impeachment-trials'): 'All impeachments shall be tried',
    ('de', 'VI-2', 'impeachment-judgments'): 'Judgment in such cases',
    ('de', 'VII-1'): '(a) The Governor shall have power',
    ('de', 'VIII-6'): '(a) No money shall be drawn',
    ('de', 'X-3'): 'No portion of any fund',
    ('ma', 'AM-54', 'commander-in-chief'): 'The governor shall be the commander-in-chief',
    ('ma', 'AM-73', 'pardon'): 'The power of pardoning offences',
    ('ma', 'AM-77', 'free-speech'): 'The liberty of the press',
    ('ma', 'AM-77', 'free-press'): 'The liberty of the press',
    ('ma', 'AM-106', 'equal-protection'): 'Equality under the law',
    ('nh', 'I-2', 'equal-protection'): 'Equality of rights under the law',
    ('nh', 'I-12', 'takings'): "But no part of a man's property",
    ('nh', 'I-15', 'confrontation'): 'Every subject shall have a right',
    ('nh', 'I-15', 'counsel'): 'Every person held to answer',
    ('nh', 'I-15', 'due-process-14'): 'No subject shall be arrested',
    ('nh', 'I-15', 'sixth-trial'): 'No subject shall be arrested',
    ('nh', 'I-16', 'sixth-trial'): 'Nor shall the Legislature make any law',
    ('nh', 'II-41', 'take-care'): 'The governor shall be responsible',
    ('vt', 'I-9', 'takings'): 'but no part of any person’s property',
    ('vt', 'I-10', 'due-process-14'): 'nor can any person be justly deprived',
    ('vt', 'I-10', 'self-incrimination'): 'nor can a person be compelled',
    ('vt', 'II-20', 'pardon'): 'The Governor shall have power to grant pardons',
    ('vt', 'II-20', 'take-care'): 'The Governor is also to take care',
    ('vt', 'II-20', 'commander-in-chief'): 'The Governor shall be Captain-General',
    ('nj', 'I-4', 'religious-test'): 'no religious or racial test',
    ('nj', 'I-11', 'eighth-amendment'): 'All persons shall, before conviction',
    ('nj', 'V-1.12', 'commander-in-chief'): 'He shall be the Commander-in-Chief',
    ('nj', 'V-1.12', 'appointments'): 'He shall nominate and appoint',
    ('va', 'I-8', 'due-process-14'): 'He shall not be deprived of life or liberty',
    ('va', 'I-8', 'self-incrimination'): 'nor be compelled in any criminal proceeding',
    ('va', 'I-8', 'double-jeopardy'): 'nor be put twice in jeopardy',
    ('va', 'I-9', 'habeas'): 'that the privilege of the writ of habeas corpus',
    ('va', 'I-9', 'attainder-ex-post-facto'): 'and that the General Assembly shall not pass',
    ('va', 'I-11', 'contract-clause'): 'that the General Assembly shall not pass any law impairing',
    ('va', 'I-11', 'equal-protection'): 'and that the right to be free from any governmental discrimination',
    ('va', 'I-11', 'seventh-amendment'): 'That in controversies respecting property',
    ('va', 'I-11', 'takings'): 'That the General Assembly shall pass no law whereby private property',
    ('va', 'I-12', 'assembly-petition'): 'nor the right of the people peaceably to assemble',
    ('va', 'I-16', 'establishment'): 'No man shall be compelled to frequent',
    ('va', 'I-16', 'religious-test'): 'And the General Assembly shall not prescribe any religious test',
    ('va', 'V-7', 'commander-in-chief'): 'The Governor shall be commander-in-chief',
    ('ga', 'I-1.11', 'sixth-trial'): 'In criminal cases, the defendant',
    ('ga', 'I-1.14', 'confrontation'): 'and shall be confronted with the witnesses',
    ('sc', 'I-2', 'free-speech'): 'or abridging the freedom of speech',
    ('sc', 'I-2', 'free-press'): 'or abridging the freedom of speech',
    ('sc', 'I-2', 'assembly-petition'): 'or the right of the people peaceably to assemble',
    ('sc', 'I-3', 'due-process-14'): 'nor shall any person be deprived',
    ('sc', 'I-3', 'equal-protection'): 'nor shall any person be denied',
    ('sc', 'I-4', 'contract-clause'): 'law impairing the obligation of contracts',
    ('sc', 'I-15', 'eighth-amendment'): 'Excessive bail shall not be required',
    ('sc', 'I-20', 'third-amendment'): 'No soldier shall in time of peace',
    ('sc', 'XV-2', 'impeachment'): 'All impeachments shall be tried',
    ('de', 'I-1', 'establishment'): 'and no power shall or ought to be vested',
    ('de', 'I-7', 'self-incrimination'): 'the accused shall not be compelled',
    ('de', 'I-7', 'due-process-14'): 'nor shall the accused be deprived',
    ('de', 'I-8', 'double-jeopardy'): 'and no person shall be for the same offense',
    ('de', 'I-8', 'takings'): "nor shall any person's property be taken",
}

# Where the matching words end before the section does, stop the quotation here (in Amend. Art. 46 the text that follows was later replaced).
QUOTE_TO = {
    ('ma', 'AM-11', 'establishment'): 'shall ever be established by law.',
    ('ma', 'AM-46', 'free-exercise'): 'the free exercise of religion.',
}

# Clean topic headings where a state's reader copy shows only truncated opening words ("…")
# or placeholder dashes ("_________").
TITLE_OVERRIDES = {
    ('ma', 'P1-2'): 'Freedom of Worship',
    ('ma', 'P1-10'): 'Property and Compensation for Public Use',
    ('ma', 'P1-12'): 'Rights of the Accused; Law of the Land',
    ('ma', 'P1-14'): 'Searches and Seizures',
    ('ma', 'P1-15'): 'Trial by Jury in Civil Cases',
    ('ma', 'P1-17'): 'Right to Keep and Bear Arms',
    ('ma', 'P1-19'): 'Assembly, Instruction and Petition',
    ('ma', 'P1-21'): 'Legislative Speech and Debate',
    ('ma', 'P1-24'): 'Ex Post Facto Laws',
    ('ma', 'P1-25'): 'No Legislative Declaration of Guilt',
    ('ma', 'P1-26'): 'Excessive Bail, Fines and Punishments',
    ('ma', 'P1-27'): 'Quartering of Soldiers',
    ('ma', 'P1-30'): 'Separation of Powers',
    ('ma', 'P2C1S1-1'): 'The General Court',
    ('ma', 'P2C1S1-2'): 'Presentment and Veto',
    ('ma', 'P2C1S2-8'): 'Senate Trial of Impeachments',
    ('ma', 'P2C1S3-6'): 'House Power of Impeachment',
    ('ma', 'P2C2S1-1'): 'The Governor',
    ('ma', 'P2C2S1-9'): 'Appointments',
    ('ma', 'P2C2S1-11'): 'Treasury Warrants and Appropriations',
    ('ma', 'P2C6-7'): 'Habeas Corpus',
    ('ma', 'AM-46'): 'Free Exercise of Religion',
    ('ma', 'AM-11'): 'Equal Protection of Religious Sects',
    ('ma', 'AM-48'): 'Amendments by Legislature and Initiative',
    ('ma', 'AM-103'): 'No Public Aid to Religion or Private Schools',
    ('ma', 'AM-54'): 'Commander-in-Chief and Militia',
    ('ma', 'AM-73'): 'Pardoning Power',
    ('ma', 'AM-77'): 'Freedom of the Press and Speech',
    ('ma', 'AM-100'): 'Voting Age (18)',
    ('ma', 'AM-106'): 'Equality Under the Law',
    ('ma', 'AM-116'): 'Death Penalty Construction',
    ('nj', 'I-3'): 'Freedom of Worship',
    ('nj', 'I-4'): 'No Establishment; No Religious or Racial Test',
    ('nj', 'I-5'): 'No Discrimination in Civil or Military Rights',
    ('nj', 'I-6'): 'Freedom of Speech and Press',
    ('nj', 'I-7'): 'Searches and Seizures',
    ('nj', 'I-8'): 'Grand Jury Indictment',
    ('nj', 'I-9'): 'Trial by Jury',
    ('nj', 'I-10'): 'Rights of the Accused',
    ('nj', 'I-11'): 'Double Jeopardy and Pretrial Release',
    ('nj', 'I-12'): 'Excessive Bail, Fines and Punishments',
    ('nj', 'I-14'): 'Habeas Corpus',
    ('nj', 'I-16'): 'Quartering of Soldiers',
    ('nj', 'I-17'): 'Treason',
    ('nj', 'I-18'): 'Right to Assemble and Petition',
    ('nj', 'I-20'): 'Private Property and Just Compensation',
    ('nj', 'I-21'): 'Rights Retained by the People',
    ('nj', 'II-1.3'): 'Voting Qualifications',
    ('nj', 'III-1'): 'Separation of Powers',
    ('nj', 'IV-1.1'): 'Legislative Power',
    ('nj', 'IV-4.9'): 'Legislative Privilege; Speech or Debate',
    ('nj', 'IV-7.3'): 'Attainder, Ex Post Facto and Contracts',
    ('nj', 'V-1.1'): 'Executive Power',
    ('nj', 'V-1.11'): 'Faithful Execution of the Laws',
    ('nj', 'V-1.12'): 'Commander-in-Chief and Appointments',
    ('nj', 'V-1.14'): 'Presentment and Veto',
    ('nj', 'V-2.1'): 'Pardons and Reprieves',
    ('nj', 'V-3.1'): 'Militia',
    ('nj', 'VI-1.1'): 'Judicial Power',
    ('nj', 'VII-3.2'): 'Impeachment',
    ('nj', 'VII-3.3'): 'Judgment in Impeachments',
    ('nj', 'VIII-2.2'): 'Appropriations and Balanced Budget',
    ('nj', 'IX-1'): 'Constitutional Amendments',
    ('sc', 'I-15'): 'Bail; Excessive Fines; Cruel or Unusual Punishment',
    ('sc', 'I-20'): 'Right to Bear Arms; Military Power; Quartering',
    ('sc', 'X-8'): 'Appropriations Required',
    ('sc', 'XV-2'): 'Trial of Impeachments',
    ('de', 'I-7'): 'Rights of the Accused; Law of the Land',
    ('de', 'VI-1'): 'Impeachment Power and Trial',
    ('de', 'VII-1'): 'Pardons and Board of Pardons',
    ('de', 'X-3'): 'No Education Funds for Religious Schools',
    ('de', 'VIII-6'): 'Appropriations and Spending Limit',
}

# General keyword rules (for cross-checking and catching any unmapped provisions).
# Kept intentionally narrow to avoid false positives (e.g. judicial-jurisdiction habeas clauses
# or annulled original articles in Massachusetts).
KEYWORD_RULES = [
    ('due-process-14', re.compile(r'deprived of life, liberty,? or property (?:without|except by) due process of law', re.I)),
    ('equal-protection', re.compile(r'\bdenied the equal protection of the laws?\b|\bequal protection of the laws? shall not be denied\b', re.I)),
    ('free-exercise', re.compile(r'\bfree exercise and enjoyment of religious\b|\bfree exercise of religion\b', re.I)),
    ('establishment', re.compile(r'\bpreference shall be given by law to any religious\b|\bestablishment of religion\b', re.I)),
    ('free-speech', re.compile(r'\bfreely speak\b|\bno law .*?(?:abridg|curtail|restrain).*?freedom of speech\b|\bfree speech .*?inviolably preserved\b', re.I)),
    ('free-press', re.compile(r'\bwrite and publish freely\b|\bno law .*?(?:abridg|curtail|restrain).*?freedom of the press\b|\bliberty of the press .*?(?:inviolably preserved|essential)\b', re.I)),
    ('assembly-petition', re.compile(r'\bassemble in a peaceable manner\b|\bpetition for redress\b', re.I)),
    ('fourth-amendment', re.compile(r'\bunreasonable searches\b|\bsearch(?:es)? and seizures?\b', re.I)),
    ('grand-jury', re.compile(r'\bheld to answer .*?(?:presentment or )?indictment of a grand jury\b|\bproceeded against criminally by information\b', re.I)),
    ('self-incrimination', re.compile(r'\bcompelled in any criminal (?:case|proceeding) to (?:give evidence|be a witness)\b|\bcompelled to give testimony tending\b', re.I)),
    ('double-jeopardy', re.compile(r'\btwice put in jeopardy\b|\bjeopardy of life or liberty more than once\b|\bafter (?:an )?acquittal, be tried\b', re.I)),
    ('habeas', re.compile(r'\bhabeas corpus shall not be suspended\b|\bprivilege of the writ of habeas corpus\b', re.I)),
    ('takings', re.compile(r'\btaken (?:or damaged )?for public use without just compensation\b', re.I)),
    ('contract-clause', re.compile(r'\bimpairing the obligation of contracts\b', re.I)),
    ('attainder-ex-post-facto', re.compile(r'\bex post facto law\b|\bbill of attainder\b', re.I)),
    ('third-amendment', re.compile(r'\bquarter(?:ed)? in (?:a|any) house without the consent\b', re.I)),
    ('second-amendment', re.compile(r'\bright .*?to keep and bear arms\b', re.I)),
    ('ninth-amendment', re.compile(r'\bdeny or disparage others retained\b', re.I)),
    ('speech-debate', re.compile(r'\bspeech or debate in either house\b', re.I)),
    ('impeachment', re.compile(r'\bsole power of impeachment\b|\bpower to try all impeachments\b', re.I)),
    ('pardon', re.compile(r'\bgrant reprieves, commutations,? and pardons\b', re.I)),
    ('commander-in-chief', re.compile(r'\bcommander-in-chief of the\b', re.I)),
]


def load_js(rel):
    s = open(os.path.join(DATA, rel), encoding='utf-8').read().strip()
    m = re.match(r'^window\.\w+\s*=\s*', s)
    return json.loads(s[m.end():].rstrip(';'))


def plain(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or '')).replace('\xad', '')).strip()


# Editors' notes the reader prints after a section's own words (amendment history, cross-references): never part of a quotation.
EDITOR_NOTES = {
    'ma': re.compile(r'\s*\[(?:See Amendments|For provision)\b.*$', re.S),
    'nh': re.compile(r'\s*(?:(?:January|February|March|April|May|June|July|August|September|October|November|December) [\dl]{1,2}, [\dl]{4}\b'
                     r'|\*"Cases"|\*The date on which|(?:Also )?[Aa]mended [\dl]{4} |Amended in [\dl]{4} ).*$', re.S),
    'nj': re.compile(r'\s*Article [IVXL]+, Section [IVXL]+, paragraph \d+ amended effective.*$', re.S),
    'va': re.compile(r'\s*The amendments? ratified November .*$', re.S),
    'sc': re.compile(r'\s*(?:HISTORY:|\((?:18|19|20)\d\d (?:\(\d+\)|Act No)).*$', re.S),
}


def own_words(st, t):
    pat = EDITOR_NOTES.get(st)
    t = pat.sub('', t) if pat else t
    if st == 'nh':   # the state's copy types the numeral one as a letter ("l8 years"), and marks a word with a footnote star
        t = re.sub(r'\bl(?=\d)', '1', t).replace('cases* ', 'cases ')
    return t.strip()


def clean_body_tail(t):
    # Trim stray source artifacts like MA P2C6-7's trailing ">" or GA I-1.15's trailing footnote numeral " 3"
    t = re.sub(r'\s*>\s*$', '', t)
    t = re.sub(r'(\.)\s+\d{1,2}\s*$', r'\1', t)
    return t.strip()


def load_state_sections(st):
    p = os.path.join(RAW_TEXT_DIR, f'{st}.json')
    if not os.path.exists(p):
        raise FileNotFoundError(
            f'Missing {p}. Run `python scripts/build_const_search.py --fetch` first.'
        )
    rows = json.load(open(p, encoding='utf-8'))
    secs = {}
    for idx, r in enumerate(rows):
        k = r['k']
        loc = plain(r.get('n') or k).rstrip('.')
        h = plain(r.get('h') or '').rstrip('.')
        raw = clean_body_tail(plain(' '.join(r.get('b') or [])))
        if re.search(r'\[Annulled (?:and superseded )?by Amendments', raw):
            continue   # no longer in force: the amendment that replaced it is mapped instead
        b = own_words(st, raw)
        if (st, k) in TITLE_OVERRIDES:
            title = TITLE_OVERRIDES[(st, k)]
        elif h and not h.endswith('…') and not re.match(r'^_+$', h):
            title = h
        else:
            title = plain(r.get('part') or loc)
        secs[k] = (loc, title, b, idx)
    return secs


def excerpt(text, limit=340):
    t = re.sub(r'\s+', ' ', (text or '')).strip()
    if len(t) <= limit:
        return t
    sent = re.search(r'^(.{80,' + str(limit) + r'}[.!?])(?:\s|$)', t)
    if sent:
        return sent.group(1)
    cut = t[:limit].rsplit(' ', 1)[0].rstrip(',;:')
    return (cut or t[:limit].rstrip()) + '…'


def main():
    check = '--check' in sys.argv
    today = datetime.date.today().isoformat()

    cx = load_js('clause-xwalk.js')['c']
    all_rkeys = json.load(open(READER_KEYS, encoding='utf-8'))

    clauses = collections.defaultdict(list)
    used_pairs = set()
    states_out = {}
    state_order_idx = {st: i for i, st in enumerate(sorted(STATE_ORDER, key=lambda st: STATES_META[st]['name']))}
    sec_order = {}
    checked_count = 0
    rule_count = 0
    per_state_counts = {}

    for st in STATE_ORDER:
        meta = STATES_META[st]
        rkeys = set(all_rkeys.get(st, []))
        if not rkeys:
            raise ValueError(f'State {st} missing from {READER_KEYS}')
        secs = load_state_sections(st)
        states_out[st] = {
            **meta,
            'nSections': len(secs),
        }
        sec_order[st] = {k: v[3] for k, v in secs.items()}
        st_checked = 0
        st_rule = 0

        # 1. Hand-checked mappings (validated against reader-keys.json + clause-xwalk.js)
        for k, fed_slugs, note in HAND_CHECKED[st]:
            if k not in secs:
                raise ValueError(f'{st.upper()} section {k} missing from fetched reader text')
            if k not in rkeys:
                raise ValueError(f'{st.upper()} section {k} missing from {READER_KEYS}')
            loc, title, body, _ = secs[k]
            if not body:
                raise ValueError(f'{st.upper()} section {k} has empty body')
            for slug in fed_slugs:
                if slug not in cx:
                    raise ValueError(f'Federal slug {slug} not in clause-xwalk.js')
                if (slug, st, k) in used_pairs:
                    continue
                marker = QUOTE_FROM.get((st, k, slug), QUOTE_FROM.get((st, k)))
                if marker is not None:
                    start = body.find(marker)
                    if start < 0:
                        raise ValueError(f'{st.upper()} {k} ({slug}): quote start {marker!r} not in text')
                else:
                    start = 0
                end = QUOTE_TO.get((st, k, slug))
                if end is not None:
                    if end not in body[start:]:
                        raise ValueError(f'{st.upper()} {k} ({slug}): quote end {end!r} not in text')
                    q = body[start:body.index(end, start) + len(end)]
                else:
                    q = excerpt(body[start:], 340)
                if start and q[0].islower():
                    q = '…' + q   # starts inside a sentence
                used_pairs.add((slug, st, k))
                clauses[slug].append({
                    'st': st,
                    'k': k,
                    'loc': loc,
                    't': title,
                    'q': q,
                    'm': 'checked',
                    'n': note,
                })
                st_checked += 1

        # 2. Keyword rule check across all sections for any unmapped matches
        for k, (loc, title, body, _) in secs.items():
            if k not in rkeys or not body:
                continue
            # Skip repealed/deleted/reserved stubs and bracketed annulled MA articles
            if re.match(r'^\W*(?:repealed|reserved|deleted|omitted|expired)\b', body, re.I):
                continue
            for slug, pat in KEYWORD_RULES:
                if slug not in cx:
                    continue
                if (slug, st, k) in used_pairs:
                    continue
                if pat.search(title + ' ' + body):
                    used_pairs.add((slug, st, k))
                    clauses[slug].append({
                        'st': st,
                        'k': k,
                        'loc': loc,
                        't': title,
                        'q': excerpt(body, 340),
                        'm': 'rule',
                    })
                    st_rule += 1

        checked_count += st_checked
        rule_count += st_rule
        per_state_counts[st] = (st_checked, st_rule)

    def sort_key(e):
        return (state_order_idx.get(e['st'], 99), sec_order.get(e['st'], {}).get(e['k'], 9999))

    out_clauses = {slug: sorted(rows, key=sort_key) for slug, rows in sorted(clauses.items())}
    # a provision's place, heading and note are stored once, though it may answer to several federal clauses (a smaller download)
    provisions = {}
    for rows in out_clauses.values():
        for e in rows:
            provisions[f'{e["st"]}/{e["k"]}'] = [e['loc'], e['t']] + ([e['n']] if e.get('n') else [])
    payload = {
        'v': 2,
        'built': today,
        'states': states_out,
        'provisions': provisions,
        'clauses': {slug: [{f: e[f] for f in ('st', 'k', 'q', 'm')} for e in rows] for slug, rows in out_clauses.items()},
    }

    js = 'window.STATE_FED_CLAUSES=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';'
    if not check:
        with open(OUT_JS, 'w', encoding='utf-8', newline='\n') as f:
            f.write(js + '\n')
        import split_clause_data   # the file each clause page reads
        split_clause_data.split()

    action = 'Checked' if check else 'Wrote'
    print(f'{action} {len(out_clauses)} federal clauses in {checked_count + rule_count} matches with {len({(st, k) for _, st, k in used_pairs})} state provisions '
          f'across {len(states_out)} states ({checked_count} checked, {rule_count} keyword-only), '
          f'{len(js.encode("utf-8")):,} B')
    for st in STATE_ORDER:
        c, r = per_state_counts[st]
        print(f'  {st.upper()}: {c + r:3d} ({c:2d} checked, {r:2d} keyword-only)')
    if rule_count:
        print('Keyword-only additions:')
        for slug, rows in out_clauses.items():
            for row in rows:
                if row['m'] == 'rule':
                    print(f'  {slug:24s} <- {row["st"].upper()} {row["k"]:10s} {row["t"]}')


if __name__ == '__main__':
    main()
