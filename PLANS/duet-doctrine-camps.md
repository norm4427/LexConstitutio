# Duet stream: doctrine sides (duet/doctrine-camps)

Storyboard item "doctrine sides" (idea 9 of "Making existing features work better", Dec 21 2026). 34 of 125 doctrine pages have
camps; none of the 91 narrower doctrines do. This stream drafts two camps for ten of the biggest narrower doctrines and places
the top 20 cases of each, the way data/doctrine_labels.json was first built. **Nothing here is live**: the owner reviews the
camp definitions first.

## How it works

- `data/doctrine_camps_draft.json`: for each doctrine, `status` ("draft"), the camps (id, name, description, leading
  opinions, associated names), notes, and the top 20 cases with their placement (`camp`, `basis`, a `why` for unplaced cases
  and a `check` note on judgment calls); `labels` and `evidence` in the same shape as data/doctrine_labels.json.
- `scripts/build_doctrines.py` reads it and gives a narrower doctrine its camps and labels **only when its status is
  "approved"**. A camp's leading opinions then also join the page's leading cases, so the page's top 20 is the list placed here.
  `DOCTRINE_CAMPS_PREVIEW=1 python scripts/build_doctrines.py` builds every draft for a local look; don't commit that build.
  With nothing approved, the build output is the same as main's script gives today.
- `scripts/check_doctrine_camps.py` checks every quote word for word against the opinion text or official syllabus the
  site holds, that every leading opinion resolves to a case, and that every label names a camp. 60 quotes, 0 problems
  (Dec 21). Set `OPINIONS_BASE` to the bucket's r2.dev address where opinions.lexconstitutio.com is unreachable.
- The page code already draws camps for any doctrine that has them (Doctrine camps view, Justices view), so no page change.

## To approve

Set a doctrine's `status` to `"approved"` (edit any name or description first; drop a doctrine by leaving it "draft"),
then run `python scripts/build_doctrines.py`, `sh scripts/stamp.sh` and `python scripts/fix_text.py` as usual.

## Method

- Doctrines picked: the narrower doctrines with the most material and a real, named debate, spread across the site's groups.
- Top 20: the page's case list as ranked once the camps' leading opinions are added (leading cases first, then by citation
  PageRank). Several pages have fewer than 20.
- A case is placed by what its holding supports, with a quote from the Court's opinion, the official syllabus or the
  U.S. Reports headnote; dissents are never used. A leading opinion that is the Court's own counts for its camp, as on the
  major doctrines. Cases the page picked up by name match (for example Lingle v. Chevron on the Chevron page) or that do
  not decide the question are left unplaced, with the reason.
- 164 case rows in all: 109 placed (60 by a checked quote, 49 as leading opinions) and 55 left unplaced with a reason.
- 70 of the 161 distinct cases have no opinion text on the site yet; for those the quote comes from the syllabus or
  headnote. Three cases are unplaced only because the site's text of them stops before the holding (Danforth, Lorillard)
  or is missing (Beal v. Doe).

## Overlap with other streams

- duet/doctrine-lists (ideas 2-4) also changes build_doctrines.py. This branch touches three spots: a loader block above
  `imp()`, an optional `base` argument to `lab_with_ops`, and the narrower-doctrine loop (camps from the draft, and
  `'camps': mcamps` / `'lab': ...` in its record). If both land, keep both: the draft camps only add to the record.
- Codex idea 5 (doctrine gaps from citations) will add cases to these pages; that changes their top 20, and new cases
  would show unplaced until labelled.

## The drafts


### Qualified immunity (`qualified-immunity`)

- **Strong immunity** (`protective`): Officials are liable only for violating law that was "clearly established" when they acted, usually by a closely matching precedent, so that they can act without fear of suits and courts can end weak cases early. Leading: Harlow v. Fitzgerald (457 U.S. 800); Ashcroft v. Al-Kidd (563 U.S. 731); Pearson, et al. v. Callahan (555 U.S. 223). Associated: Aaron Nielson, Christopher Walker.
- **Narrow it or end it** (`accountability`): Section 1983 has no such defense in its text, and officials should answer for plainly unlawful conduct even when no earlier case matches the facts. Leading: Hope v. Pelzer (536 U.S. 730); Ziglar v. Abbasi (137 S. Ct. 1843, Thomas, J., concurring in part and concurring in the judgment). Associated: William Baude, Joanna Schwartz.

| Case | Side | Basis |
|---|---|---|
| Harlow v. Fitzgerald (1982) | Strong immunity | leading opinion |
| Anderson v. Creighton (1987) | Strong immunity | syllabus: "In order to conclude that the right which the official allegedly violated is "clearly established," the contours of the right must be sufficiently clear that a reasonable official would understand that what he is doing violates that right." |
| Pearson, et al. v. Callahan (2009) | Strong immunity | leading opinion |
| Hope v. Pelzer (2002) | Narrow it or end it | leading opinion |
| Ziglar v. Abbasi (2017) | Strong immunity | opinion of the Court: "Petitioners are entitled to qualified immunity with respect to the claims under 42 U.S.C. § 1985(3)." |
| Ashcroft v. Al-Kidd (2011) | Strong immunity | leading opinion |
| Ashcroft v. Iqbal (2009) | Strong immunity | opinion of the Court: "The basic thrust of the qualified-immunity doctrine is to free officials from the concerns of litigation" **Check:** Placed in "Strong immunity": the ruling is about pleading, but it rests on immunity's purpose of sparing officials from discovery. |
| Williams v. Taylor (2000) | (unplaced) | A habeas corpus case (AEDPA); it does not decide qualified immunity. |
| Scott v. Harris (2007) | (unplaced) | Decided on the Fourth Amendment merits, not on what law was clearly established. |
| Devenpeck v. Alford (2004) | (unplaced) | Decided on probable cause, not on qualified immunity. |
| Reichle v. Howards (2012) | Strong immunity | opinion of the Court: "We conclude that, at the time of Howards' arrest, it was not clearly established that an arrest supported by probable cause could violate the First Amendment." |
| Morse v. Frederick (2007) | (unplaced) | A student speech case; the Court did not reach qualified immunity. |
| Richardson v. McKnight (1997) | Narrow it or end it | syllabus: "Held: Prison guards employed by a private firm are not entitled to a qualified immunity from suit by prisoners charging a § 1983 violation." |
| Parker v. Matthews (2012) | (unplaced) | A habeas corpus case; not about qualified immunity. |
| White v. Pauly (2017) | Strong immunity | opinion of the Court: "Today, it is again necessary to reiterate the longstanding principle that "clearly established law" should not be defined "at a high level of generality."" |
| City and County of San Francisco v. Sheehan (2015) | Strong immunity | opinion of the Court: "We decide the second question and hold that the officers are entitled to qualified immunity because they did not violate any clearly established Fourth Amendment rights." |
| Tolan v. Cotton (2014) | Narrow it or end it | syllabus: "Held: The Fifth Circuit failed to apply the proper summary judgment standard." **Check:** Placed in "Narrow it or end it" because the Court took back a grant of immunity; the ruling is about the summary judgment standard. |
| Woods v. Donald (2015) | (unplaced) | A habeas corpus case; not about qualified immunity. |
| Taylor v. Barkes (2015) | Strong immunity | syllabus: "Held: Petitioners are entitled to qualified immunity because they did not contravene clearly establish law." |
| Hernandez v. Mesa (2020) | (unplaced) | About whether a Bivens damages remedy exists, not about qualified immunity. |

### Chevron deference and its end (`chevron`)

- **Deference to agencies** (`deference`): When a statute is silent or ambiguous, courts accept an agency's reasonable reading, because Congress left the gap to the agency and agencies bring expertise and political accountability. Leading: Chevron U. S. A. Inc. v. Natural Resources Defense Council, Inc. (467 U.S. 837); National Cable & Telecommunications Assocation v. Brand X Internet Services (545 U.S. 967); City of Arlington v. FCC (569 U.S. 290). Associated: Cass Sunstein, Adrian Vermeule.
- **Independent judgment** (`independent`): Courts must decide for themselves what a statute means, as Article III and the Administrative Procedure Act require; an agency's view counts only for its power to persuade. Leading: Loper Bright Enterprises v. Raimondo (144 S. Ct. 2244); Skidmore v. Swift and Company (323 U.S. 134); Perez v. Mortgage Bankers Association (575 U.S. 92, Thomas, J., concurring in the judgment). Associated: Philip Hamburger, Neil Gorsuch.

| Case | Side | Basis |
|---|---|---|
| Chevron U. S. A. Inc. v. Natural Resources Defense Counci... (1984) | Deference to agencies | leading opinion |
| Skidmore v. Swift and Company (1944) | Independent judgment | leading opinion |
| United States v. Mead Corporation (2001) | Independent judgment | syllabus: "Administrative implementation of a particular statutory provision qualifies for Chevron deference when it appears that Congress delegated authority to the agency generally to make rules carrying the force of law, and that the agency interpretation claiming deference was promulgated in the exercise of such authority." **Check:** Mead kept Chevron but narrowed it and denied deference to the ruling at issue, so I placed it in "Independent judgment". A reasonable reader could leave it unplaced. |
| National Cable & Telecommunications Assocation v. Brand X... (2005) | Deference to agencies | leading opinion |
| City of Arlington v. FCC (2013) | Deference to agencies | leading opinion |
| Perez v. Mortgage Bankers Association (2015) | (unplaced) | The Court's opinion is about notice-and-comment procedure, not deference; Justice Thomas's concurrence is listed as a leading opinion instead. |
| Kisor v. Wilkie (2019) | Deference to agencies | opinion of the Court: "Auer deference retains an important role in construing agency regulations." **Check:** Kisor kept Auer deference but narrowed it; placed in "Deference to agencies". |
| Loper Bright Enterprises v. Raimondo (2024) | Independent judgment | leading opinion |
| Bowles, Price Administrator, v. Seminole Rock & Sand Co. (1945) | Deference to agencies | headnote: "But the ultimate criterion is the administrative interpretation, which becomes of -controlling weight unless it is plainly erroneous or inconsistent with the regulation." |
| Lingle v. Chevron U. S. A. Inc. (2005) | (unplaced) | A takings case that matched the page by name; not about deference. |
| Watters v. Wachovia Bank, N.A. (2007) | (unplaced) | A preemption case; the Court did not decide the deference question. |
| Sause v. Bauer (2018) | (unplaced) | A free exercise and qualified immunity case that matched by name; not about deference. |

### Regulatory takings (`regulatory-takings`)

- **Case-by-case balancing** (`balancing`): Most regulations that lower a property's value are not takings; courts weigh the economic impact, the owner's investment-backed expectations and the character of the government action, looking at the parcel as a whole. Leading: Penn Central Transportation Company v. New York City (438 U.S. 104); Tahoe-Sierra Preservation Council, Inc. v. Tahoe Regional Planning Agency (535 U.S. 302); Murr v. Wisconsin (137 S. Ct. 1933). Associated: John Echeverria.
- **Firm property rules** (`protective`): A regulation that goes "too far" is a taking, and clear rules should protect owners: a permanent physical occupation or the loss of all economic use is a taking without more. Leading: Pennsylvania Coal Company v. Mahon (260 U.S. 393); Lucas v. South Carolina Coast Council (505 U.S. 1003); Loretto v. Teleprompter Manhattan CATV Corporation (458 U.S. 419); Cedar Point Nursery v. Hassid (141 S. Ct. 2063). Associated: Richard Epstein.

| Case | Side | Basis |
|---|---|---|
| Penn Central Transportation Company v. New York City (1978) | Case-by-case balancing | leading opinion |
| Pennsylvania Coal Company v. Mahon (1922) | Firm property rules | leading opinion |
| Lucas v. South Carolina Coast Council (1992) | Firm property rules | leading opinion |
| Loretto v. Teleprompter Manhattan CATV Corporation (1982) | Firm property rules | leading opinion |
| Lingle v. Chevron U. S. A. Inc. (2005) | Case-by-case balancing | syllabus: "Outside these two categories (and the special context of land-use exactions discussed below), regulatory takings challenges are governed by Penn Central" **Check:** Lingle dropped the "substantially advances" test and sent most claims to Penn Central; placed in "Case-by-case balancing". |
| Tahoe-Sierra Preservation Council, Inc. v. Tahoe Regional... (2002) | Case-by-case balancing | leading opinion |
| Murr v. Wisconsin (2017) | Case-by-case balancing | leading opinion |
| Cedar Point Nursery v. Hassid (2021) | Firm property rules | leading opinion |
| Suitum v. Tahoe Regional Planning Agency (1997) | (unplaced) | About ripeness, not about how to judge a taking. |

### Abortion (`abortion`)

- **Protected constitutional right** (`right`): The Fourteenth Amendment's liberty protects a woman's decision to end a pregnancy, at least before viability, and courts strike down laws that unduly burden it. Leading: Roe v. Wade (410 U.S. 113); Planned Parenthood of Southeastern Pennsylvania v. Casey (505 U.S. 833); Whole Woman’s Health v. Hellerstedt (579 U.S. 582). Associated: Laurence Tribe.
- **Room for the states** (`states`): The Constitution does not settle abortion, so states may regulate or restrict it; since Dobbs the question belongs to the people and their elected representatives. Leading: Dobbs v. Jackson Women's Health Organization (142 S. Ct. 2228); Roe v. Wade (410 U.S. 113, Rehnquist, J., dissenting). Associated: John Hart Ely.
- Note: Labels follow what each holding allowed: a case that upheld a restriction or a funding limit under Roe or Casey is placed in "Room for the states" even though it did not reject the right.

| Case | Side | Basis |
|---|---|---|
| Roe v. Wade (1973) | Protected constitutional right | leading opinion |
| Planned Parenthood of Southeastern Pennsylvania v. Casey (1992) | Protected constitutional right | leading opinion |
| Gonzales v. Carhart (2007) | Room for the states | opinion of the Court: "We conclude the Act should be sustained against the objections lodged by the broad, facial attack brought against it." **Check:** Upheld the federal ban while applying Casey; placed in "Room for the states" under the rule in this doctrine's note. |
| Whole Woman’s Health v. Hellerstedt (2016) | Protected constitutional right | leading opinion |
| Dobbs v. Jackson Women's Health Organization (2022) | Room for the states | leading opinion |
| Mazurek v. Armstrong (1997) | Room for the states | syllabus: "Since the physician-only requirement at issue in Casey did not pose a "substantial obstacle to a woman seeking an abortion," it was not an undue burden on the right to abortion." |
| Planned Parenthood of Central Missouri v. Danforth (1976) | (unplaced) | The site holds only the start of the syllabus, which stops before the spousal and parental consent holdings, so no quote could be checked. |
| Bellotti v. Baird (1979) | Protected constitutional right | syllabus: "If a State decides to require a pregnant minor to obtain one or both parents' consent to an abortion, it also must provide an alternative procedure whereby authorization for the abortion can be obtained." |
| Beal v. Doe (1977) | (unplaced) | No opinion text or syllabus on the site to quote. |
| Stenberg v. Carhart (2000) | Protected constitutional right | syllabus: "Held: Nebraska's statute criminalizing the performance of "partial birth abortion[s]" violates the Federal Constitution, as interpreted in Casey and Roe." |
| Webster v. Reproductive Health Services (1989) | Room for the states | syllabus: "This Court has emphasized that Roe implies no limitation on a State's authority to make a value judgment favoring childbirth over abortion" |
| Akron v. Akron Center For Reproductive Health (1983) | Protected constitutional right | syllabus: "Section 1870.03 has the effect of inhibiting the vast majority of abortions after the first trimester and therefore unreasonably infringes upon a woman's constitutional right to obtain an abortion." |
| Gonzales v. Planned Parenthood Federation of America, Inc. (2007) | Room for the states | opinion of the Court: "We conclude the Act should be sustained against the objections lodged by the broad, facial attack brought against it." |
| United States v. Vuitch (1971) | (unplaced) | A pre-Roe vagueness challenge to a criminal statute; it does not speak to these camps. |
| Scheidler v. National Organization for Women, Inc. (2003) | (unplaced) | A RICO and Hobbs Act case about protest at clinics; not about the abortion right. |
| Ayotte v. Planned Parenthood of Northern New England (2006) | (unplaced) | About the remedy for a law lacking a health exception, not about the right itself. |
| Ohio v. Akron Center for Reproductive Health (1990) | Room for the states | syllabus: "on its face, H. B. 319 does not impose an undue, or otherwise unconstitutional, burden on a minor seeking an abortion." |
| Hodgson v. Minnesota (1990) | (unplaced) | Mixed holding: struck the two-parent notice rule without a bypass and upheld it with one. |
| Leavitt v. Jane L. (1996) | (unplaced) | About severability of a state law, not about the right. |
| Williams v. Zbaraz (1980) | Room for the states | opinion of the Court: "Both arguments are foreclosed by our decision today in Harris v. McRae" |

### Sex discrimination and intermediate scrutiny (`sex-discrimination`)

- **Heightened skepticism** (`skeptical`): A law that treats men and women differently needs an "exceedingly persuasive justification" and must not rest on stereotypes about their roles. Leading: United States v. Virginia (518 U.S. 515); Craig v. Boren (429 U.S. 190); Frontiero v. Richardson (411 U.S. 677, Brennan, J., plurality). Associated: Ruth Bader Ginsburg.
- **Real differences** (`differences`): Laws may treat the sexes differently where they are not similarly situated, as with pregnancy, proof of parenthood or combat service. Leading: Rostker v. Goldberg (453 U.S. 57); Michael M. v. Superior Court of Sonoma County (450 U.S. 464); Tuan Anh Nguyen v. Immigration and Naturalization Service (533 U.S. 53).
- Note: Several of the top 20 cases on this page are statutory (Title VII, Title IX) or about gender identity; they are left unplaced unless the holding speaks to these camps.

| Case | Side | Basis |
|---|---|---|
| Reed v. Reed (1971) | Heightened skepticism | opinion of the Court: "we have concluded that the arbitrary preference established in favor of males by § 15-314 of the Idaho Code cannot stand in the face of the Fourteenth Amendment's command that no State deny the equal protection of the laws to any person within its jurisdiction." |
| Craig v. Boren (1976) | Heightened skepticism | leading opinion |
| Frontiero v. Richardson (1973) | Heightened skepticism | opinion of the Court: "Traditionally, such discrimination was rationalized by an attitude of "romantic paternalism" which, in practical effect, put women, not on a pedestal, but in a cage." |
| United States v. Virginia (1996) | Heightened skepticism | leading opinion |
| Rostker v. Goldberg (1981) | Real differences | leading opinion |
| Michael M. v. Superior Court of Sonoma County (1981) | Real differences | leading opinion |
| Tuan Anh Nguyen v. Immigration and Naturalization Service (2001) | Real differences | leading opinion |
| Sessions v. Morales-Santana (2017) | Heightened skepticism | opinion of the Court: "Here, the Government has supplied no "exceedingly persuasive justification,"" |
| Oncale v. Sundowner Offshore Services, Inc. (1998) | (unplaced) | A Title VII case; not about the equal protection standard. |
| J.E.B. v. Alabama ex rel T.B. (1994) | Heightened skepticism | syllabus: "Held: The Equal Protection Clause prohibits discrimination in jury selection on the basis of gender, or on the assumption that an individual will be biased in a particular case solely because that person happens to be a woman or a man." |
| Weinberger v. Wiesenfeld (1975) | Heightened skepticism | syllabus: "The distinction is based on an "archaic and overbroad" generalization not tolerated under the Constitution" |
| Pittsburgh Press Company v. Pittsburgh Commission on Huma... (1973) | (unplaced) | A commercial speech case about job advertisements. |
| Califano v. Goldfarb (1977) | Heightened skepticism | syllabus: "JUSTICE POWELL, concluded that the gender-based distinction created by § 402 (f) (1) (D) violates the Due Process Clause of the Fifth Amendment." |
| Heckler v. Matthews (1984) | (unplaced) | Upheld a temporary exception to protect retirees' expectations; it does not rest on either camp's reasoning. |
| Jackson v. Birmingham Board of Education (2005) | (unplaced) | A Title IX retaliation case. |
| Fitzgerald v. Barnstable School Committee (2009) | (unplaced) | About whether Title IX displaces Section 1983 suits. |
| Flores-Villar v. United States (2011) | (unplaced) | Affirmed by an equally divided Court, with no opinion. |
| Little v. Hecox (2026) | Real differences | opinion of the Court: "They may determine eligibility for women's and girls' sports based on biological sex." **Check:** Little v. Hecox (2026) upheld sports eligibility by biological sex; placed in "Real differences". |
| Chiles v. Salazar (2026) | (unplaced) | A free speech case about counseling. |
| United States v. Skrmetti (2025) | (unplaced) | The Court held the law does not classify by sex and applied rational basis review; it could fit "Real differences", but I left it unplaced. |

### Racial gerrymandering (`racial-gerrymandering`)

- **Strict limits on race in districting** (`limits`): Drawing district lines predominantly by race triggers strict scrutiny, even when the aim is to help minority voters, and the Voting Rights Act should not be read to require racial sorting. Leading: Shaw v. Reno (509 U.S. 630); Miller v. Johnson (515 U.S. 900); Alexander v. South Carolina State Conference of the NAACP (144 S. Ct. 1221). Associated: Clarence Thomas.
- **Room for race-conscious districts** (`remedial`): Section 2 of the Voting Rights Act can require districts that give minority voters an equal chance to elect candidates they prefer, and states should have room to draw them. Leading: Thornburg v. Gingles (478 U.S. 30); Allen v. Milligan (599 U.S. 1); Shaw v. Reno (509 U.S. 630, White, J., dissenting). Associated: Lani Guinier, Pamela Karlan.

| Case | Side | Basis |
|---|---|---|
| Thornburg v. Gingles (1986) | Room for race-conscious districts | leading opinion |
| Shaw v. Reno (1993) | Strict limits on race in districting | leading opinion |
| Miller v. Johnson (1995) | Strict limits on race in districting | leading opinion |
| Allen v. Milligan (2023) | Room for race-conscious districts | leading opinion |
| Alexander v. South Carolina State Conference of the NAACP (2024) | Strict limits on race in districting | leading opinion |
| Hunt v. Cromartie (1999) | (unplaced) | Sent the case back for trial on whether politics or race drove the lines; no holding on these camps. |
| Shaw v. Hunt (1996) | Strict limits on race in districting | syllabus: "The North Carolina plan violates the Equal Protection Clause because the State's reapportionment scheme is not narrowly tailored to serve a compelling state interest." |
| Cooper v. Harris (2017) | Strict limits on race in districting | opinion of the Court: "A State may not use race as the predominant factor in drawing district lines unless it has a compelling reason." |
| Abbott v. Perez (2018) | (unplaced) | Mixed: upheld most of Texas's districts on a presumption of good faith but held one to be a racial gerrymander. |
| Bethune-Hill v. Virginia Board of Elections (2017) | (unplaced) | Mixed: rejected the lower court's narrow test for racial predominance but upheld District 75 under strict scrutiny. |
| Louisiana v. Callais (2026) | Strict limits on race in districting | opinion of the Court: "Compliance with §2 thus could not justify the State's use of race-based redistricting here." **Check:** Louisiana v. Callais (2026) held that complying with Section 2 could not justify the map; placed in "Strict limits on race in districting". |

### Commercial speech (`commercial-speech`)

- **More room to regulate** (`regulable`): Advertising gets real but lesser protection: government may restrict it with a substantial interest and a reasonable fit (Central Hudson), and may require factual disclosures. Leading: Central Hudson Gas & Electric Corporation v. Public Service Commission of New York (447 U.S. 557); Zauderer v. Office of Disciplinary Counsel of Supreme Court of Ohio (471 U.S. 626); Florida Bar v. Went For It Inc. (515 U.S. 618).
- **Full protection** (`protected`): Truthful advertising deserves much the same protection as other speech, and laws that keep people uninformed for their own good should face strict review. Leading: 44 Liquormart Inc. v. Rhode Island (517 U.S. 484, Stevens, J., plurality); Sorrell v. IMS Health Inc. (564 U.S. 552); 44 Liquormart Inc. v. Rhode Island (517 U.S. 484, Thomas, J., concurring in part and concurring in the judgment). Associated: Martin Redish.
- Note: Central Hudson struck down the ban before it, but it is listed under "More room to regulate" because its four-part test is that camp's rule. Other cases are placed by holding: a struck restriction counts for "Full protection", an upheld one for "More room to regulate".

| Case | Side | Basis |
|---|---|---|
| Central Hudson Gas & Electric Corporation v. Public Servi... (1980) | More room to regulate | leading opinion |
| Virginia State Board of Pharmacy v. Virginia Citizens Con... (1976) | Full protection | syllabus: "Both the individual consumer and society in general may have strong interests in the free flow of commercial information." **Check:** Virginia Pharmacy first protected commercial speech and struck the ban; placed in "Full protection" though it also said such speech may be regulated more than other speech. |
| Zauderer v. Office of Disciplinary Counsel of Supreme Cou... (1985) | More room to regulate | leading opinion |
| 44 Liquormart Inc. v. Rhode Island (1996) | Full protection | syllabus: "Because Rhode Island has failed to carry its heavy burden of justifying its complete ban on price advertising, that ban is invalid." |
| Florida Bar v. Went For It Inc. (1995) | More room to regulate | leading opinion |
| Sorrell v. IMS Health Inc. (2011) | Full protection | leading opinion |
| Hunt v. Washington State Apple Advertising Commission (1977) | (unplaced) | A standing and dormant Commerce Clause case that matched by name. |
| Bates v. State Bar of Arizona (1977) | Full protection | syllabus: "the justifications advanced by appellee are inadequate to support the suppression of all advertising by attorneys." |
| Metromedia, Inc. v. City of San Diego (1981) | More room to regulate | syllabus: "Insofar as it regulates commercial speech, the ordinance meets the constitutional requirements of Central Hudson" **Check:** Metromedia's plurality upheld the ban on commercial billboards (the ordinance fell for its limits on noncommercial signs); placed in "More room to regulate". |
| Citizens United v. Federal Election Commission (2010) | (unplaced) | A campaign finance case. |
| Ginzburg v. United States (1966) | (unplaced) | An obscenity case. |
| Railway Express Agency, Inc. v. New York (1949) | (unplaced) | An equal protection case about advertising on trucks, decided before commercial speech doctrine. |
| McConnell v. Federal Election Commission (2003) | (unplaced) | A campaign finance case. |
| Pittsburgh Press Company v. Pittsburgh Commission on Huma... (1973) | More room to regulate | syllabus: "The advertisements here, which did not implicate the newspaper's freedom of expression or its financial viability, were "purely commercial advertising," which is not protected by the First Amendment." |
| Lehman v. City of Shaker Heights (1974) | (unplaced) | About political advertising on city buses (public forum), not commercial speech. |
| Federal Election Commission v. Wisconsin Right to Life, I... (2007) | (unplaced) | A campaign finance case. |
| Lorillard Tobacco Company v. Reilly (2001) | (unplaced) | The site's syllabus covers only the preemption holding, so the First Amendment holding could not be quoted. |
| Shapero v. Kentucky Bar Association (1988) | Full protection | syllabus: "a State may not, consistent with the First and Fourteenth Amendments, categorically prohibit lawyers from soliciting business for pecuniary gain by sending truthful and nondeceptive letters to potential clients known to face particular legal problems." |
| Greater New Orleans Broadcasting Assn., Inc. v. United St... (1999) | Full protection | syllabus: "Held, Section 1304 may not be applied to advertisements of lawful private casino gambling that are broadcast by petitioners' radio or television stations located in Louisiana, where such gambling is legal." |
| Rubin v. Coors Brewing Company (1995) | Full protection | syllabus: "Held: Section 5(e)(2) violates the First Amendment's protection of commercial speech." |

### Religious schools and public funding (`religious-funding`)

- **No aid to religion** (`separation`): Public money may not support religious teaching or worship, and states may keep a stricter wall between church and treasury. Leading: Lemon v. Kurtzman (403 U.S. 602); Aguilar v. Felton (473 U.S. 402); Zelman v. Simmons-Harris (536 U.S. 639, Souter, J., dissenting). Associated: Leo Pfeffer.
- **Neutral aid** (`neutrality`): Government may fund religious schools and families on the same terms as everyone else, and shutting them out because they are religious violates the Free Exercise Clause. Leading: Zelman v. Simmons-Harris (536 U.S. 639); Trinity Lutheran Church of Columbia, Inc. v. Comer (137 S. Ct. 2012); Carson v. Makin (142 S. Ct. 1987). Associated: Michael McConnell.

| Case | Side | Basis |
|---|---|---|
| Lemon v. Kurtzman (1971) | No aid to religion | leading opinion |
| Everson v. Board of Education of the Township of Ewing (1947) | Neutral aid | opinion of the Court: "That wall must be kept high and impregnable. We could not approve the slightest breach. New Jersey has not breached it here." **Check:** Everson upheld the bus fare program while describing a "wall of separation"; placed in "Neutral aid" by its holding. |
| Aguilar v. Felton (1985) | No aid to religion | leading opinion |
| Trinity Lutheran Church of Columbia, Inc. v. Comer (2017) | Neutral aid | leading opinion |
| Zelman v. Simmons-Harris (2002) | Neutral aid | leading opinion |
| Espinoza v. Montana Department of Revenue (2020) | Neutral aid | opinion of the Court: "The Montana Constitution discriminates based on religious status just like the Missouri policy in Trinity Lutheran" |
| Carson v. Makin (2022) | Neutral aid | leading opinion |
| Agostini v. Felton (1997) | Neutral aid | syllabus: "A federally funded program providing supplemental, remedial instruction to disadvantaged children on a neutral basis is not invalid under the Establishment Clause" |
| Lemon v. Kurtzman (1973) | (unplaced) | About whether schools could be paid for services given before Lemon I was decided; a remedy question. |
| Board of Ed. of Central School Dist. No. 1 v. Allen (1968) | Neutral aid | syllabus: "Held: The statute does not violate the Establishment or the Free Exercise Clause of the First Amendment." |
| Arizona Christian School Tuition Organization v. Winn (2011) | (unplaced) | Decided on taxpayer standing. |
| Oklahoma Statewide Charter School Board v. Drummond (2025) | (unplaced) | Affirmed by an equally divided Court, with no opinion. |

### Exclusionary rule and its exceptions (`exclusionary-exceptions`)

- **A last resort, weighed by deterrence** (`deterrence`): Exclusion is a judge-made remedy used only where its deterrent benefit outweighs the cost of letting evidence of guilt go unused, so good faith, independent source, inevitable discovery and attenuation all save evidence. Leading: United States v. Leon (468 U.S. 897); Herring v. United States (555 U.S. 135); Hudson v. Michigan (547 U.S. 586). Associated: Akhil Reed Amar.
- **Part of the right** (`integrity`): Evidence the government gets by violating the Constitution should be excluded, to give the right meaning and to keep courts from taking part in the violation. Leading: Mapp v. Ohio (367 U.S. 643); Weeks v. United States (232 U.S. 383); United States v. Leon (468 U.S. 897, Brennan, J., dissenting). Associated: Yale Kamisar.

| Case | Side | Basis |
|---|---|---|
| Mapp v. Ohio (1961) | Part of the right | leading opinion |
| United States v. Leon (1984) | A last resort, weighed by deterrence | leading opinion |
| Weeks v. United States (1914) | Part of the right | leading opinion |
| Nix v. Williams (1984) | A last resort, weighed by deterrence | syllabus: "Held: The evidence pertaining to the discovery and condition of the victim's body was properly admitted" |
| Herring v. United States (2009) | A last resort, weighed by deterrence | leading opinion |
| Hudson v. Michigan (2006) | A last resort, weighed by deterrence | leading opinion |
| Utah v. Strieff (2016) | A last resort, weighed by deterrence | opinion of the Court: "We hold that the evidence the officer seized as part of the search incident to arrest is admissible because the officer's discovery of the arrest warrant attenuated the connection between the unlawful stop and the evidence seized incident to arrest." |
| Moran v. Burbine (1986) | (unplaced) | A Miranda waiver case. |
| New Jersey v. T.L.O. (1985) | (unplaced) | About the standard for school searches, not exclusion. |
| Illinois v. Rodriguez (1990) | (unplaced) | About apparent authority to consent; decided on reasonableness. |
| United States v. Raddatz (1980) | (unplaced) | About magistrate judges and suppression hearings. |
| Minnesota v. Murphy (1984) | (unplaced) | A Fifth Amendment case. |
| INS v. Lopez-Mendoza (1984) | A last resort, weighed by deterrence | syllabus: "The exclusionary rule does not apply in a deportation proceeding" |
| Murray v. United States (1988) | A last resort, weighed by deterrence | syllabus: "The "independent source" doctrine permits the introduction of evidence initially discovered during, or as a consequence of, an unlawful search, but later obtained independently from lawful activities untainted by the initial illegality." |
| United States v. Giordano (1974) | (unplaced) | Suppression under the federal wiretap statute, not the constitutional rule. |
| Illinois v. Krull (1987) | A last resort, weighed by deterrence | syllabus: "The Fourth Amendment exclusionary rule does not apply to evidence obtained by police who acted in objectively reasonable reliance upon a statute authorizing warrantless administrative searches" |
| Arizona v. Evans (1995) | A last resort, weighed by deterrence | syllabus: "The exclusionary rule does not require suppression of evidence seized in violation of the Fourth Amendment where the erroneous information resulted from clerical errors of court employees." |
| Virginia v. Moore (2008) | (unplaced) | Held there was no Fourth Amendment violation, so exclusion was not reached. |
| H. P. Hood & Sons, Inc. v. Du Mond (1949) | (unplaced) | A dormant Commerce Clause case that matched by name. |
| Pennsylvania Bd. of Probation and Parole v. Scott (1998) | A last resort, weighed by deterrence | syllabus: "this Court has never suggested that the exclusionary rule must apply in every circumstance in which it might provide marginal deterrence" |

### Confrontation Clause (`confrontation`)

- **Formal confrontation (Crawford)** (`formal`): The Clause bars a witness's testimonial statements unless the witness testifies or was unavailable and cross-examined before; a judge's view that the statement is reliable is no substitute. Leading: Crawford v. Washington (541 U.S. 36); Melendez-Diaz v. Massachusetts (557 U.S. 305); Smith v. Arizona (144 S. Ct. 1785). Associated: Richard Friedman.
- **Reliability and flexibility** (`reliability`): Out-of-court statements may come in when they carry adequate signs of reliability, and face-to-face confrontation can give way to important interests such as protecting child witnesses. Leading: Ohio v. Roberts (448 U.S. 56); Maryland v. Craig (497 U.S. 836); Melendez-Diaz v. Massachusetts (557 U.S. 305, Kennedy, J., dissenting).

| Case | Side | Basis |
|---|---|---|
| Crawford v. Washington (2004) | Formal confrontation (Crawford) | leading opinion |
| Ohio v. Roberts (1980) | Reliability and flexibility | leading opinion |
| Hammon v. Indiana (2006) | Formal confrontation (Crawford) | syllabus: "They are testimonial when the circumstances objectively indicate that there is no such ongoing emergency, and that the primary purpose of the interrogation is to establish or prove past events potentially relevant to later criminal prosecution." |
| Melendez-Diaz v. Massachusetts (2009) | Formal confrontation (Crawford) | leading opinion |
| Maryland v. Craig (1990) | Reliability and flexibility | leading opinion |
| Smith v. Arizona (2024) | Formal confrontation (Crawford) | leading opinion |
| Chambers v. Mississippi (1973) | (unplaced) | A due process case about presenting a defense. |
| Davis v. Washington (2006) | Formal confrontation (Crawford) | syllabus: "They are testimonial when the circumstances objectively indicate that there is no such ongoing emergency, and that the primary purpose of the interrogation is to establish or prove past events potentially relevant to later criminal prosecution." |
| Idaho v. Wright (1990) | Reliability and flexibility | syllabus: "The reliability requirement can be met where the statement either falls within a firmly rooted hearsay exception or is supported by a showing of "particularized guarantees of trustworthiness."" |
| Richardson v. Marsh (1987) | (unplaced) | About redacting a codefendant's confession (Bruton); neither camp's test. |
| Dutton v. Evans (1970) | Reliability and flexibility | syllabus: "the out-of-court statement bore indicia of reliability that fully warranted its being placed before the jury." |
| Coy v. Iowa (1988) | Formal confrontation (Crawford) | syllabus: "The Confrontation Clause by its words provides a criminal defendant the right to "confront" face-to-face the witnesses giving evidence against him at trial." |
| White v. Illinois (1992) | Reliability and flexibility | syllabus: "such out-of-court declarations are made in contexts that provide substantial guarantees of their trustworthiness." |
| Lilly v. Virginia (1999) | Reliability and flexibility | opinion of the Court: ""The central concern of the Confrontation Clause is to ensure the reliability of the evidence against a criminal defendant by subjecting it to rigorous testing in the context of an adversary proceeding before the trier of fact."" **Check:** Lilly found a violation but under the Roberts reliability test; placed by its test, not its outcome. |
| Pennsylvania v. Muniz (1990) | (unplaced) | A Miranda case. |
| Holmes v. South Carolina (2006) | (unplaced) | A due process case about presenting a defense. |
| Williams v. Illinois (2012) | Reliability and flexibility | opinion of the Court: "We also decide whether Crawford substantially impedes the ability of prosecutors to introduce DNA evidence and thus may effectively relegate the prosecution in some cases to reliance on older, less reliable forms of proof." **Check:** Williams v. Illinois had no majority rationale; the plurality admitted the report, so it is placed in "Reliability and flexibility". Smith v. Arizona (2024) later rejected its main reasoning. |
| Giles v. California (2008) | Formal confrontation (Crawford) | syllabus: "Held: The California Supreme Court's theory of forfeiture by wrongdoing is not an exception to the Sixth Amendment's confrontation requirement because it was not an exception established at the founding." |
| White v. Pauly (2017) | (unplaced) | A qualified immunity case that matched by name. |
| Briscoe v. Virginia (2010) | (unplaced) | Vacated and remanded in light of Melendez-Diaz, with no opinion on the merits. |
