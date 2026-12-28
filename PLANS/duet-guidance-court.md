# Court decisions that set agency guidance aside (Dec 24, 2026)

`#/code/guidance/court` lists 34 final rulings, newest first, with the court's own sentence, why it ruled, and what has
happened since. The same rulings show on the guidance document's row (3 of them are Federal Register documents the site
lists), on the Code sections and on the CFR parts they are about.

- List: `data/guidance_court.json`, by hand. Build: `python scripts/guidance_court.py`, about ten seconds. From the cloud,
  where opinions.lexconstitutio.com is unreachable, add `--host` with the bucket's r2.dev address. The build refuses a
  quotation that is not in the opinion word for word, a document that is not on the guidance page, and a Code section or
  CFR part the opinion never names.
- Site file: `docs/data/guidance-court.js`. It is outside `docs/data/guidance/`, which the weekly workflow replaces.
- Outcome. **Set aside** (21): vacated, or an order that vacated it was affirmed. **Set aside in part** (2). **Held unlawful** (11):
  the order reached only the parties (injunctions; Notice 2017-10) or left the remedy to the trial court.
- A ruling is in only if it is final. Preliminary injunctions and stays say a challenger is likely to win, not that the guidance is unlawful.
- The titles, notes and "Later" lines are AI-written from the opinions and the sources below, and are labelled AI on the page.

## How the decisions were found
1. The site's citation lists: 198 of the 9,700 guidance documents are cited in 623 decision entries. All were fetched and scanned.
2. The opinion word index: 3,273 Supreme Court and appeals opinions that mention a guidance-type document, rulemaking and a
   word of invalidity.
3. 5,825 decisions of the D.D.C. and S.D.N.Y. already on the site, and 1,214 older D.D.C. ones. No district court was added.
4. About 60 opinions were read; the lists below say why each one that is not in was left out.

## Later history: where it comes from
Federal Register API: 80 FR 62958, 80 FR 24146, 81 FR 51102, 82 FR 16114, 89 FR 13916, 87 FR 53152, 89 FR 81341. Opinions on the
site: 126 F.4th 392, 933 F.3d 764, 891 F.3d 1041, 86 F.4th 1159, 901 F.3d 378 (herder letters), Hennepin County v. HHS
(D.D.C. Aug. 19, 2026). Agency pages: CMS notice of Dec. 31, 2018 (FAQs 33 and 34); HHS notice of June 18, 2021 (Advisory
Opinion 20-06); Interior M-37085; 74 F.L.R.A. No. 69. 478 F. Supp. 3d 469 is as M-37085 cites it.

Rechecked Dec 28, because these first rested on secondary sources:
- Nashville v. DHS: read in copies of the two orders themselves. Trial court: No. 26-cv-2886 (AHA), document 49, Oct. 26, 2026,
  denying a stay (copy at brennancenter.org). D.C. Circuit: No. 26-5368, document 2208726, Dec. 16, 2026, per curiam (Henderson,
  Wilkins, Pan): "ORDERED that the motion for a stay be denied" (copy at democracydocket.com). Neither copy is on a court's own
  site, and the D.C. Circuit's own copy was not found. A search on Dec 28 turned up no Supreme Court application.
- EMTALA: CMS's rescinded memo QSO-22-22-Hospitals says "effective May 29, 2025"; the CMS statement of June 3, 2025 adds the
  Secretary's letter. The page had said June 3 for both; corrected.
- EEOC: the Commission's own press release, Oct. 29, 2026, "effective immediately".
- Matter of S-S-F-M-, 29 I&N Dec. 207 (A.G. Sept. 2, 2025): the decision at justice.gov, which overrules 28 I&N Dec. 307 and has
  the Board follow the 2018 and January 2021 decisions again.
- Massachusetts v. NIH, 164 F.4th 1: no court opinion citing it was found. A brief filed in D. Mass. (No. 26-cv-11549, Apr. 23,
  2026) and the Civil Rights Litigation Clearinghouse both give it, and other January 2026 First Circuit decisions start at 164 F.4th 28 and 37.

An entry with no "Later" line means nothing was found in the search made, not that nothing happened.

## Left out
- **Before the Supreme Court; look again after it rules.** D.V.D. v. DHS (1st Cir. Sept. 18, 2026, third-country removals; judgment
  stayed and review granted Sept. 29, 2026, No. 26-426). RAICES v. Mullin (D.C. Cir. Apr. 24, 2026, asylum guidance; No. 26-239).
- **Only a preliminary injunction or stay.** Texas v. United States (DAPA, 809 F.3d 134), Tennessee v. Department of Education
  (104 F.4th 577), New York v. Trump and Woonasquatucket (1st Cir. 2026), Massachusetts v. Kennedy (1st Cir. 2025), R.J. Reynolds v.
  FDA (65 F.4th 182), Solutions in Hometown Connections (4th Cir. 2026), Texas Children's Hospital v. Burwell (76 F. Supp. 3d 224),
  NAACP v. Department of Education (2025), National Council of Nonprofits v. OMB (2025), Hennepin County v. HHS (2026).
- **Undone later.** Mortgage Bankers Ass'n v. Harris (reversed, Perez, 575 U.S. 92), Texas v. Biden (20 F.4th 928), Texas v. United States
  (40 F.4th 205; reversed, 599 U.S. 670), Washington Legal Foundation v. Friedman (13 F. Supp. 2d 51; vacated, 202 F.3d 331).
- **Upheld, or not reviewable.** POET Biorefining v. EPA (970 F.3d 392), National Mining Ass'n v. McCarthy (758 F.3d 243), Clarian Health,
  Flytenow, Vertex, Scenic America, California Communities Against Toxics, and others.
- **Not guidance, or no ruling on it.** Azar v. Allina (published payment fractions), Mozilla (a directive inside an order), Physicians for
  Social Responsibility v. Wheeler (956 F.3d 634, sent back without setting the directive aside), Western Watersheds and Montana
  Wildlife v. Haaland (9th Cir. 2025, no ruling on the memoranda), Zhang v. USCIS (978 F.3d 1314: remarks on a conference call held
  inconsistent with the regulation, but the court set aside petition denials, not a document).
- **Outcome not clear enough.** Texas Medical Ass'n v. HHS (5th Cir. en banc, Aug. 11, 2026): the trial court vacated FAQ 14 with
  parts of the July 2021 rule; the en banc judgment is "affirmed in part, reversed in part" and doesn't say what became of the FAQ.
- **The opinion is not on the site, so it could not be read or quoted.** These are the best-known older cases: Appalachian Power v.
  EPA (208 F.3d 1015), General Electric v. EPA (290 F.3d 377), CropLife America v. EPA (329 F.3d 876), Chamber of Commerce v. Department
  of Labor (174 F.3d 206), Syncor v. Shalala (127 F.3d 90), Truckers United for Safety v. FHWA (139 F.3d 934), Hemp Industries Ass'n v.
  DEA (333 F.3d 1082), Hoctor v. USDA (82 F.3d 165), Community Nutrition Institute v. Young (818 F.2d 943), U.S. Telephone Ass'n v.
  FCC (28 F.3d 1232), Pickus v. Board of Parole (507 F.2d 1107). The appeals collection holds constitutional decisions and is thin before 2010.

## Next
- Add those older opinions to the site on the PC, then read and list them. Two are probably about documents on the guidance page.
- Revisit the two Supreme Court cases, and the Nashville appeal.
- The weekly guidance workflow could flag a new decision that cites a listed document next to a word like "vacate", for reading by hand.
