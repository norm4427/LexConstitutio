# Subject Crosswalk — First Draft for Owner Review

The owner approved the draft on Dec 23, 2026, and it is live as the "Also see" boxes. `scripts/build_subject_links.py` holds the pairs left out as wrong and
the few added by hand; edit those lists there, not the draft.

Generated **2026-12-22** by `scripts/build_subject_crosswalk.py` (read-only across the site's data files; nothing is shown on the site yet).
Structured output: `data/subject_crosswalk_draft.json`.

## Systems covered

| System | Items | Matched | Unmatched |
|---|---:|---:|---:|
| `doctrine` | 125 | 86 | 39 |
| `scdb_issue` | 278 | 101 | 177 |
| `learning_adv` | 49 | 49 | 0 |
| `guide_topic` | 20 | 20 | 0 |
| `corner_topic` | 37 | 32 | 5 |
| `case_tag` | 72 | 72 | 0 |
| `article_topic` | 37 | 35 | 2 |
| `state_issue` | 7 | 7 | 0 |
| `rights_question` | 21 | 21 | 0 |

## Pair summary

- **Total suggested pairs:** 592
- **High confidence:** 324 (explicit links in `doctrines.js` / `doctrine-learn.js`, or strong case/article overlap)
- **Medium confidence:** 142 (moderate case/article overlap, shared doctrine, or keyword rule)
- **Low confidence (review below):** 126

| System pair | Count |
|---|---:|
| `case_tag -> doctrine` | 135 |
| `scdb_issue -> doctrine` | 132 |
| `article_topic -> doctrine` | 94 |
| `learning_adv -> doctrine` | 57 |
| `rights_question -> doctrine` | 55 |
| `corner_topic -> doctrine` | 50 |
| `guide_topic -> corner_topic` | 31 |
| `guide_topic -> doctrine` | 22 |
| `state_issue -> doctrine` | 16 |

## Method

1. **Explicit links (`high`, score `1.00`):** curated mappings already present in `docs/data/doctrines.js` (`guide`, `adv`, `corner`) and `docs/data/doctrine-learn.js`.
2. **Case overlap (`scdb_issue`, `case_tag`, `rights_question` → `doctrine`):** compares shared Supreme Court case IDs using precision against the source item and Jaccard overlap against the doctrine's full case list (`docs/data/doctrine-lists/*.js`).
3. **Article overlap (`article_topic` → `doctrine`):** compares shared article IDs from `site-data/articles/articles.js` (`tp` tags, read-only) against each doctrine's full article list.
4. **Token / name matching:** fallback for unlinked items or items without case/article overlap; uses stemmed content words from names/descriptions.
5. **Rule hints (`state_issue` → `doctrine`):** transparent keyword mappings for the seven 50-state legal issues (none carry a Supreme Court Database case list).
6. **Transitive `guide_topic` → `corner_topic`:** added when both already have a high-confidence link to the same doctrine.

## Low-confidence pairs to review (126)

Every `low`-confidence pair in `data/subject_crosswalk_draft.json`, sorted by system and item name.

| Source | Target | Score | Reason |
|---|---|---:|---|
| `article_topic`: Amendment & Popular Constitutionalism (`amendment`) | `doctrine`: Judicial review & supremacy (`judicial-review`) | 0.03 | 31 shared articles (7% of topic, 2% of doctrine; Jaccard 0.02) |
| `article_topic`: Amendment & Popular Constitutionalism (`amendment`) | `doctrine`: Constitutional interpretation (`interpretation`) | 0.03 | 23 shared articles (5% of topic, 2% of doctrine; Jaccard 0.01) |
| `article_topic`: Campaign Finance & Political Money (`campaign`) | `doctrine`: Voting rights & redistricting (`voting`) | 0.02 | 18 shared articles (5% of topic, 2% of doctrine; Jaccard 0.01) |
| `article_topic`: Citizenship & Immigration (`citizenship`) | `doctrine`: Incorporation of the Bill of Rights (`incorporation`) | 0.06 | 12 shared articles (1% of topic, 13% of doctrine; Jaccard 0.01) |
| `article_topic`: Comparative & Global Constitutionalism (`comparative`) | `doctrine`: The treaty power (`treaty-power`) | 0.13 | 46 shared articles (2% of topic, 26% of doctrine; Jaccard 0.02) |
| `article_topic`: Comparative & Global Constitutionalism (`comparative`) | `doctrine`: Extraterritorial state regulation (`extraterritoriality`) | 0.06 | 12 shared articles (1% of topic, 13% of doctrine; Jaccard 0.01) |
| `article_topic`: Comparative & Global Constitutionalism (`comparative`) | `doctrine`: State sovereign immunity (`sovereign-immunity`) | 0.05 | 54 shared articles (3% of topic, 9% of doctrine; Jaccard 0.02) |
| `article_topic`: Constitutional History (`history`) | `doctrine`: Incorporation of the Bill of Rights (`incorporation`) | 0.11 | 22 shared articles (1% of topic, 23% of doctrine; Jaccard 0.01) |
| `article_topic`: Constitutional History (`history`) | `doctrine`: Constitutional interpretation (`interpretation`) | 0.09 | 176 shared articles (9% of topic, 12% of doctrine; Jaccard 0.05) |
| `article_topic`: Constitutional History (`history`) | `doctrine`: Gun regulation after Bruen (`sensitive-places`) | 0.07 | 18 shared articles (1% of topic, 15% of doctrine; Jaccard 0.01) |
| `article_topic`: Constitutionalism & Democratic Theory (`democratic`) | `doctrine`: Constitutional interpretation (`interpretation`) | 0.06 | 117 shared articles (6% of topic, 8% of doctrine; Jaccard 0.04) |
| `article_topic`: Constitutionalism & Democratic Theory (`democratic`) | `doctrine`: Judicial review & supremacy (`judicial-review`) | 0.06 | 107 shared articles (6% of topic, 7% of doctrine; Jaccard 0.03) |
| `article_topic`: Constitutionalism & Democratic Theory (`democratic`) | `doctrine`: Voting rights & redistricting (`voting`) | 0.05 | 85 shared articles (5% of topic, 7% of doctrine; Jaccard 0.03) |
| `article_topic`: Democracy & Elections (`democracy`) | `doctrine`: Voting rights & redistricting (`voting`) | 0.38 | Shared terms: vot |
| `article_topic`: Democracy & Elections (`democracy`) | `doctrine`: Political question doctrine (`political-question`) | 0.38 | Shared terms: political |
| `article_topic`: Interpretive Method & Precedent (`method`) | `doctrine`: Second Amendment (`second-amendment`) | 0.07 | 68 shared articles (3% of topic, 11% of doctrine; Jaccard 0.02) |
| `article_topic`: Jurisprudence & Legal Philosophy (`jurisprudence`) | `doctrine`: Constitutional interpretation (`interpretation`) | 0.07 | 95 shared articles (9% of topic, 6% of doctrine; Jaccard 0.04) |
| `article_topic`: Jurisprudence & Legal Philosophy (`jurisprudence`) | `doctrine`: Substantive due process & privacy (`substantive-due-process`) | 0.04 | 56 shared articles (5% of topic, 4% of doctrine; Jaccard 0.02) |
| `article_topic`: Living & Common-Good Constitutionalism (`living`) | `doctrine`: Cruel & unusual punishment (`punishment`) | 0.07 | 22 shared articles (16% of topic, 2% of doctrine; Jaccard 0.02) |
| `article_topic`: Living & Common-Good Constitutionalism (`living`) | `doctrine`: Death penalty procedure (`death-penalty-procedure`) | 0.05 | 13 shared articles (10% of topic, 3% of doctrine; Jaccard 0.02) |
| `article_topic`: Originalism (`originalism`) | `doctrine`: Gun regulation after Bruen (`sensitive-places`) | 0.10 | 22 shared articles (2% of topic, 18% of doctrine; Jaccard 0.02) |
| `article_topic`: Originalism (`originalism`) | `doctrine`: Incorporation of the Bill of Rights (`incorporation`) | 0.05 | 10 shared articles (1% of topic, 11% of doctrine; Jaccard 0.01) |
| `article_topic`: Rights & Liberties (`rights`) | `doctrine`: Reconstruction enforcement power (`section-five`) | 0.50 | Shared terms: reconstruct |
| `article_topic`: Rights & Liberties (`rights`) | `doctrine`: Economic liberty & the Contracts Clause (`economic-liberty`) | 0.40 | Shared terms: liberty |
| `article_topic`: Second Amendment (`guns`) | `doctrine`: Tenth Amendment & anticommandeering (`anticommandeering`) | 0.14 | 10 shared articles (1% of topic, 3% of doctrine; Jaccard 0.01) |
| `article_topic`: State Constitutional Law (`statecon`) | `doctrine`: Religious schools and public funding (`religious-funding`) | 0.04 | 12 shared articles (1% of topic, 8% of doctrine; Jaccard 0.01) |
| `article_topic`: State Constitutional Law (`statecon`) | `doctrine`: Exclusionary rule and its exceptions (`exclusionary-exceptions`) | 0.04 | 13 shared articles (1% of topic, 7% of doctrine; Jaccard 0.01) |
| `article_topic`: Taxation & Economic Regulation (`econreg`) | `doctrine`: Economic liberty & the Contracts Clause (`economic-liberty`) | 0.21 | 44 shared articles (1% of topic, 19% of doctrine; Jaccard 0.01) |
| `article_topic`: Theory & Interpretation (`theory`) | `doctrine`: Constitutional interpretation (`interpretation`) | 0.61 | Shared terms: interprete |
| `case_tag`: administrative law (`administrative law`) | `doctrine`: Judicial review & supremacy (`judicial-review`) | 0.37 | 36/151 tagged cases overlap (24%; Jaccard 0.15) |
| `case_tag`: admiralty and maritime (`admiralty and maritime`) | `doctrine`: Economic liberty & the Contracts Clause (`economic-liberty`) | 0.17 | 13/123 tagged cases overlap (11%; Jaccard 0.02) |
| `case_tag`: antitrust (`antitrust`) | `doctrine`: Economic liberty & the Contracts Clause (`economic-liberty`) | 0.30 | 22/109 tagged cases overlap (20%; Jaccard 0.04) |
| `case_tag`: bankruptcy (`bankruptcy`) | `doctrine`: Takings (`takings`) | 0.34 | 51/212 tagged cases overlap (24%; Jaccard 0.05) |
| `case_tag`: confrontation clause (`confrontation clause`) | `doctrine`: Confrontation Clause (`confrontation`) | 0.34 | 9/43 tagged cases overlap (21%; Jaccard 0.15) |
| `case_tag`: contract clause (`contract clause`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.32 | 74/388 tagged cases overlap (19%; Jaccard 0.05) |
| `case_tag`: criminal procedure (`criminal procedure`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.30 | 51/297 tagged cases overlap (17%; Jaccard 0.03) |
| `case_tag`: double jeopardy (`double jeopardy`) | `doctrine`: Double jeopardy (`double-jeopardy`) | 0.55 | 17/74 tagged cases overlap (23%; Jaccard 0.20) |
| `case_tag`: equal protection (`equal protection`) | `doctrine`: Substantive due process & privacy (`substantive-due-process`) | 0.32 | 86/525 tagged cases overlap (16%; Jaccard 0.12) |
| `case_tag`: exclusionary rule (`exclusionary rule`) | `doctrine`: Exclusionary rule and its exceptions (`exclusionary-exceptions`) | 0.35 | 9/40 tagged cases overlap (22%; Jaccard 0.13) |
| `case_tag`: free press (`free press`) | `doctrine`: Freedom of the press (`press-freedom`) | 0.29 | 9/67 tagged cases overlap (13%; Jaccard 0.11) |
| `case_tag`: immigration and citizenship (`immigration and citizenship`) | `doctrine`: Nondelegation & the administrative state (`administrative-state`) | 0.18 | 10/63 tagged cases overlap (16%; Jaccard 0.05) |
| `case_tag`: impeachment (`impeachment`) | `doctrine`: Search & seizure (`fourth-amendment`) | 0.38 | 2/3 tagged cases overlap (67%; Jaccard 0.00) |
| `case_tag`: intellectual property (`intellectual property`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.14 | 4/20 tagged cases overlap (20%; Jaccard 0.00) |
| `case_tag`: intellectual property (`intellectual property`) | `doctrine`: Freedom of speech (`free-speech`) | 0.07 | 2/20 tagged cases overlap (10%; Jaccard 0.00) |
| `case_tag`: jury trial (`jury trial`) | `doctrine`: Procedural due process (`procedural-due-process`) | 0.24 | 19/124 tagged cases overlap (15%; Jaccard 0.03) |
| `case_tag`: justiciability and political questions (`justiciability and political questions`) | `doctrine`: Political question doctrine (`political-question`) | 0.27 | 4/26 tagged cases overlap (15%; Jaccard 0.14) |
| `case_tag`: labor and unions (`labor and unions`) | `doctrine`: Commerce Clause (`commerce-clause`) | 0.14 | 6/39 tagged cases overlap (15%; Jaccard 0.02) |
| `case_tag`: native american law (`native american law`) | `doctrine`: War powers & foreign affairs (`war-foreign-affairs`) | 0.57 | 2/2 tagged cases overlap (100%; Jaccard 0.01) |
| `case_tag`: plea bargaining and sentencing (`plea bargaining and sentencing`) | `doctrine`: Ineffective assistance of counsel (`ineffective-assistance`) | 0.13 | 3/19 tagged cases overlap (16%; Jaccard 0.07) |
| `case_tag`: preemption and supremacy clause (`preemption and supremacy clause`) | `doctrine`: Commerce Clause (`commerce-clause`) | 0.24 | 15/75 tagged cases overlap (20%; Jaccard 0.04) |
| `case_tag`: property rights (`property rights`) | `doctrine`: Economic liberty & the Contracts Clause (`economic-liberty`) | 0.29 | 39/260 tagged cases overlap (15%; Jaccard 0.05) |
| `case_tag`: public schools (`public schools`) | `doctrine`: Student speech (`school-speech`) | 0.25 | 2/12 tagged cases overlap (17%; Jaccard 0.10) |
| `case_tag`: public schools (`public schools`) | `doctrine`: School prayer and religious displays (`religious-displays`) | 0.25 | 2/12 tagged cases overlap (17%; Jaccard 0.08) |
| `case_tag`: qualified immunity and section 1983 (`qualified immunity and section 1983`) | `doctrine`: Qualified immunity (`qualified-immunity`) | 0.46 | 10/53 tagged cases overlap (19%; Jaccard 0.13) |
| `case_tag`: qualified immunity and section 1983 (`qualified immunity and section 1983`) | `doctrine`: Section 1983 and Monell liability (`section-1983`) | 0.37 | 6/53 tagged cases overlap (11%; Jaccard 0.08) |
| `case_tag`: school desegregation (`school desegregation`) | `doctrine`: Student speech (`school-speech`) | 0.31 | 3/13 tagged cases overlap (23%; Jaccard 0.15) |
| `case_tag`: self-incrimination and miranda (`self-incrimination and miranda`) | `doctrine`: Counsel, jury & confrontation (`trial-rights`) | 0.30 | 21/90 tagged cases overlap (23%; Jaccard 0.03) |
| `case_tag`: separation of powers (`separation of powers`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.32 | 38/188 tagged cases overlap (20%; Jaccard 0.03) |
| `case_tag`: slavery (`slavery`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.13 | 3/16 tagged cases overlap (19%; Jaccard 0.00) |
| `case_tag`: statutory interpretation (`statutory interpretation`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.33 | 103/489 tagged cases overlap (21%; Jaccard 0.06) |
| `case_tag`: statutory interpretation (`statutory interpretation`) | `doctrine`: Economic liberty & the Contracts Clause (`economic-liberty`) | 0.29 | 67/489 tagged cases overlap (14%; Jaccard 0.07) |
| `case_tag`: substantive due process (`substantive due process`) | `doctrine`: Procedural due process (`procedural-due-process`) | 0.50 | 23/186 tagged cases overlap (12%; Jaccard 0.04) |
| `case_tag`: takings clause (`takings clause`) | `doctrine`: Economic liberty & the Contracts Clause (`economic-liberty`) | 0.34 | 33/141 tagged cases overlap (23%; Jaccard 0.05) |
| `case_tag`: taxation (`taxation`) | `doctrine`: Dormant Commerce Clause (`dormant-commerce`) | 0.34 | 131/728 tagged cases overlap (18%; Jaccard 0.15) |
| `case_tag`: territories (`territories`) | `doctrine`: War powers & foreign affairs (`war-foreign-affairs`) | 0.17 | 10/67 tagged cases overlap (15%; Jaccard 0.03) |
| `rights_question`: Can my school punish me for what I say? (`can-my-school-punish-me-for-what-i-say`) | `doctrine`: Section 1983 and Monell liability (`section-1983`) | 0.47 | 1/3 curated cases overlap (33%; doctrine has 29 cases) |
| `rights_question`: Can the police search my car? (`can-the-police-search-my-car`) | `doctrine`: Stop and frisk (`terry-stops`) | 0.49 | 1/3 curated cases overlap (33%; doctrine has 16 cases) |
| `rights_question`: Can the police track where I go? (`can-the-police-track-where-i-go`) | `doctrine`: Vehicle searches (`automobile-exception`) | 0.45 | 1/3 curated cases overlap (33%; doctrine has 36 cases) |
| `scdb_issue`: comity: criminal procedure Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies (`90020`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.15 | 4/18 SCDB cases overlap (22%; Jaccard 0.00) |
| `scdb_issue`: comity: First Amendment Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies (`90030`) | `doctrine`: Younger abstention (`younger-abstention`) | 0.22 | 2/12 SCDB cases overlap (17%; Jaccard 0.11) |
| `scdb_issue`: comity: habeas corpus Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies (`90040`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.95 | Shared terms: corpu, habea |
| `scdb_issue`: discovery and inspection (in the context of criminal litigation only, otherwise Freedom of Information Act and related federal or state statutes or regulations) (`10160`) | `doctrine`: Brady disclosure (`brady`) | 0.21 | 9/51 SCDB cases overlap (18%; Jaccard 0.15) |
| `scdb_issue`: double jeopardy (`10170`) | `doctrine`: Double jeopardy (`double-jeopardy`) | 0.45 | 24/149 SCDB cases overlap (16%; Jaccard 0.16) |
| `scdb_issue`: due process: jurisdiction (jurisdiction over non-resident litigants) (`40060`) | `doctrine`: Procedural due process (`procedural-due-process`) | 0.63 | Shared terms: due, process |
| `scdb_issue`: due process: miscellaneous (cf. loyalty oath), the residual code (`40010`) | `doctrine`: Procedural due process (`procedural-due-process`) | 0.92 | Shared terms: due, process |
| `scdb_issue`: employability of aliens (cf. immigration and naturalization) (`20120`) | `doctrine`: Equal protection (`equal-protection`) | 0.13 | 4/23 SCDB cases overlap (17%; Jaccard 0.00) |
| `scdb_issue`: employment discrimination: on basis of race, age, religion, illegitimacy, national origin, or working conditions. Note: Not alienage, which is employability of aliens, or gender, which is sex discrimination in employment. (`20060`) | `doctrine`: Reconstruction enforcement power (`section-five`) | 0.32 | 27/113 SCDB cases overlap (24%; Jaccard 0.14) |
| `scdb_issue`: employment discrimination: on basis of race, age, religion, illegitimacy, national origin, or working conditions. Note: Not alienage, which is employability of aliens, or gender, which is sex discrimination in employment. (`20060`) | `doctrine`: State action (`state-action`) | 0.32 | 27/113 SCDB cases overlap (24%; Jaccard 0.12) |
| `scdb_issue`: ex post facto (state) (`10180`) | `doctrine`: Ex post facto laws and bills of attainder (`ex-post-facto`) | 0.47 | 6/26 SCDB cases overlap (23%; Jaccard 0.18) |
| `scdb_issue`: extra-legal jury influences: jurors and death penalty (cf. cruel and unusual punishment) (`10250`) | `doctrine`: Cruel & unusual punishment (`punishment`) | 0.40 | 5/23 SCDB cases overlap (22%; Jaccard 0.02) |
| `scdb_issue`: extra-legal jury influences: miscellaneous Note: no question regarding the right to a jury trial or to a speedy trial (these belong in jury trial and speedy trial, respectively); the focus, rather, is on the fairness to the accused when jurors are exposed to the influences specified (`10190`) | `doctrine`: Counsel, jury & confrontation (`trial-rights`) | 0.30 | 4/21 SCDB cases overlap (19%; Jaccard 0.01) |
| `scdb_issue`: extra-legal jury influences: pretrial publicity (`10260`) | `doctrine`: Counsel, jury & confrontation (`trial-rights`) | 0.21 | 2/10 SCDB cases overlap (20%; Jaccard 0.00) |
| `scdb_issue`: federal and some few state regulation of transportation regulation:truck, or motor carrier (`80240`) | `doctrine`: Dormant Commerce Clause (`dormant-commerce`) | 0.15 | 8/51 SCDB cases overlap (16%; Jaccard 0.03) |
| `scdb_issue`: federal or state internal security legislation: Smith, Internal Security, and related federal statutes (`30060`) | `doctrine`: Freedom of speech (`free-speech`) | 0.21 | 11/51 SCDB cases overlap (22%; Jaccard 0.02) |
| `scdb_issue`: free exercise of religion (`30160`) | `doctrine`: Establishment Clause (`establishment`) | 0.29 | 17/71 SCDB cases overlap (24%; Jaccard 0.11) |
| `scdb_issue`: illegitimates, rights of (cf. juveniles): typically inheritance and survivor's benefits, and paternity suits (`20200`) | `doctrine`: Equal protection (`equal-protection`) | 0.18 | 7/31 SCDB cases overlap (23%; Jaccard 0.01) |
| `scdb_issue`: immigration and naturalization: miscellaneous Note: cf. statutory construction of criminal laws: immigration, deportation, and employability of aliens (`20310`) | `doctrine`: War powers & foreign affairs (`war-foreign-affairs`) | 0.15 | 6/33 SCDB cases overlap (18%; Jaccard 0.02) |
| `scdb_issue`: immigration and naturalization: welfare benefits Note: cf. statutory construction of criminal laws: immigration, deportation, and employability of aliens (`20300`) | `doctrine`: Alienage classifications (`alienage`) | 0.39 | 2/4 SCDB cases overlap (50%; Jaccard 0.33) |
| `scdb_issue`: immigration and naturalization: welfare benefits Note: cf. statutory construction of criminal laws: immigration, deportation, and employability of aliens (`20300`) | `doctrine`: Equal protection (`equal-protection`) | 0.29 | 2/4 SCDB cases overlap (50%; Jaccard 0.00) |
| `scdb_issue`: incorporation of foreign territories Note: prior to 2014 Release 01, id = 10595 (`110033`) | `doctrine`: Tenth Amendment & anticommandeering (`anticommandeering`) | 0.20 | 2/6 SCDB cases overlap (33%; Jaccard 0.01) |
| `scdb_issue`: indigents: costs or filing fees Note: procedural protections for indigents because of their indigency. Typically in matters pertaining to criminal justice. cf. poverty law, constitutional and poverty law, statutory. (`20350`) | `doctrine`: Equal protection (`equal-protection`) | 0.13 | 4/22 SCDB cases overlap (18%; Jaccard 0.00) |
| `scdb_issue`: indigents: transcript Note: procedural protections for indigents because of their indigency. Typically in matters pertaining to criminal justice. cf. poverty law, constitutional and poverty law, statutory. (`20370`) | `doctrine`: Counsel, jury & confrontation (`trial-rights`) | 0.12 | 3/17 SCDB cases overlap (18%; Jaccard 0.01) |
| `scdb_issue`: involuntary confession (`10010`) | `doctrine`: Counsel, jury & confrontation (`trial-rights`) | 0.24 | 16/76 SCDB cases overlap (21%; Jaccard 0.03) |
| `scdb_issue`: judicial administration: federal question (cf. no merits: dismissed for want of a substantial or properly presented federal question) Note: jurisdiction of the federal courts or of the Supreme Court (`90400`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.21 | 3/16 SCDB cases overlap (19%; Jaccard 0.00) |
| `scdb_issue`: legislative investigations: concerning internal security only (`30050`) | `doctrine`: Freedom of speech (`free-speech`) | 0.15 | 5/24 SCDB cases overlap (21%; Jaccard 0.01) |
| `scdb_issue`: legislative veto (`130010`) | `doctrine`: Nondelegation & the administrative state (`administrative-state`) | 0.57 | 2/2 SCDB cases overlap (100%; Jaccard 0.01) |
| `scdb_issue`: legislative veto (`130010`) | `doctrine`: Separation of powers (`separation-of-powers`) | 0.57 | 2/2 SCDB cases overlap (100%; Jaccard 0.01) |
| `scdb_issue`: liability, other than as in sufficiency of evidence, election of remedies, punitive damages (`80070`) | `doctrine`: Punitive damages and due process (`punitive-damages`) | 0.55 | Shared terms: damag, punitive |
| `scdb_issue`: liability, punitive damages (`80080`) | `doctrine`: Punitive damages and due process (`punitive-damages`) | 0.33 | 4/24 SCDB cases overlap (17%; Jaccard 0.15) |
| `scdb_issue`: line-up Note: admissibility into evidence of identification obtained after accused was taken into custody, or after indictment or information (`10150`) | `doctrine`: Search & seizure (`fourth-amendment`) | 0.11 | 2/12 SCDB cases overlap (17%; Jaccard 0.00) |
| `scdb_issue`: miscellaneous criminal procedure (cf. due process, prisoners' rights, comity: criminal procedure) (`10600`) | `doctrine`: Gun regulation after Bruen (`sensitive-places`) | 0.21 | 5/23 SCDB cases overlap (22%; Jaccard 0.19) |
| `scdb_issue`: national supremacy: intergovernmental tax immunity Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision. (`100060`) | `doctrine`: Intergovernmental tax immunity (`intergovernmental-immunity`) | 0.95 | Shared terms: immunity, intergovernmental, tax |
| `scdb_issue`: national supremacy: miscellaneous Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision. (`100120`) | `doctrine`: Tenth Amendment & anticommandeering (`anticommandeering`) | 0.33 | 16/84 SCDB cases overlap (19%; Jaccard 0.07) |
| `scdb_issue`: national supremacy: public utilities (cf. federal public utilities regulation) Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision. (`100100`) | `doctrine`: Tenth Amendment & anticommandeering (`anticommandeering`) | 0.21 | 4/23 SCDB cases overlap (17%; Jaccard 0.02) |
| `scdb_issue`: national supremacy: public utilities (cf. federal public utilities regulation) Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision. (`100100`) | `doctrine`: Commerce Clause (`commerce-clause`) | 0.21 | 4/23 SCDB cases overlap (17%; Jaccard 0.01) |
| `scdb_issue`: no merits: adequate non-federal grounds for decision Note: use only if the syllabus or the summary holding specifies one of the following bases. (`90180`) | `doctrine`: Adequate and independent state grounds (`adequate-state-grounds`) | 0.71 | Shared terms: adequate, ground |
| `scdb_issue`: obscenity, federal (`30200`) | `doctrine`: Obscenity (`obscenity`) | 0.24 | 6/39 SCDB cases overlap (15%; Jaccard 0.12) |
| `scdb_issue`: standing to sue: justiciable question (`90250`) | `doctrine`: Separation of powers (`separation-of-powers`) | 0.15 | 6/34 SCDB cases overlap (18%; Jaccard 0.02) |
| `scdb_issue`: standing to sue: legal injury (`90230`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.16 | 4/17 SCDB cases overlap (24%; Jaccard 0.00) |
| `scdb_issue`: standing to sue: parens patriae standing (`90270`) | `doctrine`: Standing & justiciability (`standing`) | 0.65 | 2/2 SCDB cases overlap (100%; Jaccard 0.01) |
| `scdb_issue`: statutory construction of criminal laws: Mann Act and related statutes Note: these codes, by definition exclude the constitutionality of these laws (`10500`) | `doctrine`: Commerce Clause (`commerce-clause`) | 0.14 | 3/14 SCDB cases overlap (21%; Jaccard 0.01) |
| `scdb_issue`: statutory construction of criminal laws: perjury (other than as pertains to statutory construction of criminal laws: false statements) Note: these codes, by definition exclude the constitutionality of these laws (`10530`) | `doctrine`: Counsel, jury & confrontation (`trial-rights`) | 0.12 | 3/18 SCDB cases overlap (17%; Jaccard 0.01) |
| `scdb_issue`: statutory construction of criminal laws: sentencing guidelines Note: these codes, by definition exclude the constitutionality of these laws (`10560`) | `doctrine`: Jury findings and sentencing (Apprendi) (`apprendi`) | 0.29 | 10/63 SCDB cases overlap (16%; Jaccard 0.15) |
| `scdb_issue`: subconstitutional fair procedure: fugitive from justice Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories. (`10320`) | `doctrine`: Federal jurisdiction & habeas corpus (`federal-jurisdiction`) | 0.16 | 8/45 SCDB cases overlap (18%; Jaccard 0.01) |
| `scdb_issue`: voting (`20010`) | `doctrine`: Equal protection (`equal-protection`) | 0.23 | 16/82 SCDB cases overlap (20%; Jaccard 0.02) |
| `scdb_issue`: zoning: constitutionality of such ordinances, or restrictions on owners' or lessors' use of real property (`80150`) | `doctrine`: Equal protection (`equal-protection`) | 0.13 | 3/15 SCDB cases overlap (20%; Jaccard 0.00) |
| `state_issue`: Anti-SLAPP laws (`anti-slapp`) | `doctrine`: Defamation and actual malice (`defamation`) | 0.40 | Keyword rule for state issue "Anti-SLAPP laws" (no SCDB case list; verify by hand) |
| `state_issue`: Anti-SLAPP laws (`anti-slapp`) | `doctrine`: Counsel, jury & confrontation (`trial-rights`) | 0.40 | Keyword rule for state issue "Anti-SLAPP laws" (no SCDB case list; verify by hand) |
| `state_issue`: Assault weapons bans (`assault-weapons`) | `doctrine`: Gun regulation after Bruen (`sensitive-places`) | 0.40 | Keyword rule for state issue "Assault weapons bans" (no SCDB case list; verify by hand) |
| `state_issue`: Medical aid in dying (`aid-in-dying`) | `doctrine`: Substantive due process & privacy (`substantive-due-process`) | 0.40 | Keyword rule for state issue "Medical aid in dying" (no SCDB case list; verify by hand) |
| `state_issue`: Permitless carry (`permitless-carry`) | `doctrine`: Gun regulation after Bruen (`sensitive-places`) | 0.40 | Keyword rule for state issue "Permitless carry" (no SCDB case list; verify by hand) |
| `state_issue`: Red-flag laws (`red-flag`) | `doctrine`: Procedural due process (`procedural-due-process`) | 0.40 | Keyword rule for state issue "Red-flag laws" (no SCDB case list; verify by hand) |
| `state_issue`: Religious freedom restoration acts (`rfra`) | `doctrine`: Free exercise of religion (`free-exercise`) | 0.40 | Keyword rule for state issue "Religious freedom restoration acts" (no SCDB case list; verify by hand) |
| `state_issue`: Religious freedom restoration acts (`rfra`) | `doctrine`: Establishment Clause (`establishment`) | 0.40 | Keyword rule for state issue "Religious freedom restoration acts" (no SCDB case list; verify by hand) |
| `state_issue`: The death penalty (`death-penalty`) | `doctrine`: Cruel & unusual punishment (`punishment`) | 0.40 | Keyword rule for state issue "The death penalty" (no SCDB case list; verify by hand) |
| `state_issue`: The death penalty (`death-penalty`) | `doctrine`: Juvenile sentencing (`juvenile-sentencing`) | 0.40 | Keyword rule for state issue "The death penalty" (no SCDB case list; verify by hand) |

## Unmatched items

### `article_topic` (2)

- `frontiers` — Frontiers & Comparative
- `structure` — Structure & Powers

### `corner_topic` (5)

- `amendment` — Amendment & Constitutional Change
- `bankruptcy-ip` — Bankruptcy, Patents & Copyright
- `indians` — Indian Tribes
- `money` — Money, Coinage & Banking
- `territories` — Territories & New States

### `doctrine` (39)

- `abrogation` — Abrogation of state immunity
- `advisory-opinions` — No advisory opinions
- `article-iii-courts` — Article III and non-Article III courts
- `article-iv-privileges` — Article IV Privileges and Immunities
- `batson` — Jury selection and Batson
- `bivens` — Bivens actions
- `capable-of-repetition` — Capable of repetition, yet evading review
- `clear-statement` — Clear statement rules
- `ex-parte-young` — Ex parte Young
- `exactions` — Exactions and permit conditions
- `expressive-association` — Freedom of association
- `full-faith-and-credit` — Full Faith and Credit Clause
- `government-speech` — Government speech
- `guarantee-clause` — Guarantee Clause
- `habeas-procedural-default` — Habeas corpus: default, retroactivity and AEDPA
- `legislative-veto` — Legislative veto and presentment
- `market-participant` — Market participant exception
- `ministerial-exception` — Church autonomy and the ministerial exception
- `munsingwear-vacatur` — Munsingwear vacatur
- `officers` — Officers of the United States
- `organizational-standing` — Organizational and associational standing
- `overbreadth` — Overbreadth
- `parental-rights` — Parents' rights
- `personal-jurisdiction` — Personal jurisdiction
- `prior-restraint` — Prior restraints
- `public-employee-speech` — Public employee speech
- `pullman-abstention` — Pullman, Burford and Colorado River abstention
- `rational-basis-bite` — Rational basis with bite
- `recess-appointments` — Recess appointments
- `regulatory-takings` — Regulatory takings
- `right-to-travel` — Right to travel
- `rooker-feldman` — Rooker-Feldman doctrine
- `sexual-intimacy` — Privacy and sexual intimacy
- `speech-or-debate` — Speech or Debate Clause
- `state-created-danger` — State-created danger and DeShaney
- `suspension-clause` — Suspension Clause
- `third-party-standing` — Third-party standing
- `vagueness` — Void for vagueness
- `voluntary-cessation` — Voluntary cessation

### `scdb_issue` (177)

- `100010` — federal-state ownership dispute (cf. Submerged Lands Act)
- `100020` — federal pre-emption of state court jurisdiction Note: almost always found in the context of labor union activity. Does not involve constitutional interpretation. Rests rather on a primary jurisdiction rationale
- `100040` — Submerged Lands Act (cf. federal-state ownership dispute)
- `100050` — national supremacy: commodities Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision.
- `100070` — national supremacy: marital and family relationships and property, including obligation of child support Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision.
- `100080` — national supremacy: natural resources (cf. natural resources - environmental protection) Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision.
- `100110` — national supremacy: state tax (cf. state tax) Note: in the context of federal-state conflicts involving the general welfare, supremacy, or interstate commerce clauses, the 11th or 21st Amendments, or the enforcement clause of the 14th Amendment. Distinguishable from federal pre-emption because of a constitutional basis for decision.
- `100130` — miscellaneous federalism Note: cf. Indians, state jurisdiction over; comity; adequate non-federal grounds for decision; remand to determine basis of state court decision; judicial administration: Supreme Court jurisdiction or authority on appeal from highest state court, change in state law, or ancillary or pendent jurisdiction
- `10040` — retroactivity (of newly announced or newly enacted constitutional or statutory rights)
- `10080` — contempt of court or congress
- `10220` — extra-legal jury influences: jury instructions (not necessarily in criminal cases)
- `10230` — extra-legal jury influences: voir dire (not necessarily a criminal case)
- `10240` — extra-legal jury influences: prison garb or appearance
- `10280` — subconstitutional fair procedure: confession of error Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10290` — subconstitutional fair procedure: conspiracy (cf. Federal Rules of Criminal Procedure: conspiracy) Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10300` — subconstitutional fair procedure: entrapment Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10310` — subconstitutional fair procedure: exhaustion of remedies Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10330` — subconstitutional fair procedure: presentation, admissibility, or sufficiency of evidence (not necessarily a criminal case) Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10340` — subconstitutional fair procedure: stay of execution Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10350` — subconstitutional fair procedure: timeliness Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10360` — subconstitutional fair procedure: miscellaneous Note: nonsubstantive rules and procedures pertaining to the administration of justice that do not rise to the level of a constitutional matter. This is the residual category insofar as criminal procedure is concerned. Note that this issue need not necessarily pertain to a criminal action. If the case involves an indigent, consider indigent categories.
- `10370` — Federal Rules of Criminal Procedure Note: including application of the Federal Rules of Evidence in criminal proceedings and criminal rules of a court of appeals or state supreme court
- `10380` — statutory construction of criminal laws: assault Note: these codes, by definition exclude the constitutionality of these laws
- `10390` — statutory construction of criminal laws: bank robbery Note: these codes, by definition exclude the constitutionality of these laws
- `10400` — statutory construction of criminal laws: conspiracy (cf. subconstitutional fair procedure: conspiracy) Note: these codes, by definition exclude the constitutionality of these laws
- `10410` — statutory construction of criminal laws: escape from custody Note: these codes, by definition exclude the constitutionality of these laws
- `10420` — statutory construction of criminal laws: false statements (cf. statutory construction of criminal laws: perjury) Note: these codes, by definition exclude the constitutionality of these laws
- `10430` — statutory construction of criminal laws: financial (other than in fraud or internal revenue) Note: these codes, by definition exclude the constitutionality of these laws
- `10440` — statutory construction of criminal laws: firearms Note: these codes, by definition exclude the constitutionality of these laws
- `10450` — statutory construction of criminal laws: fraud Note: these codes, by definition exclude the constitutionality of these laws
- `10460` — statutory construction of criminal laws: gambling Note: these codes, by definition exclude the constitutionality of these laws
- `10470` — statutory construction of criminal laws: Hobbs Act; i.e., 18 USC 1951 Note: these codes, by definition exclude the constitutionality of these laws; not 28 USC 2341, the Administrative Orders Review Act
- `10480` — statutory construction of criminal laws: immigration (cf. immigration and naturalization) Note: these codes, by definition exclude the constitutionality of these laws
- `10490` — statutory construction of criminal laws: internal revenue (cf. Federal Taxation) Note: these codes, by definition exclude the constitutionality of these laws
- `10510` — statutory construction of criminal laws: narcotics includes regulation and prohibition of alcohol Note: these codes, by definition exclude the constitutionality of these laws
- `10520` — statutory construction of criminal laws: obstruction of justice Note: these codes, by definition exclude the constitutionality of these laws
- `10540` — statutory construction of criminal laws: Travel Act, 18 USC 1952 Note: these codes, by definition exclude the constitutionality of these laws
- `10550` — statutory construction of criminal laws: war crimes Note: these codes, by definition exclude the constitutionality of these laws
- `10570` — statutory construction of criminal laws: miscellaneous Note: these codes, by definition exclude the constitutionality of these laws
- `110010` — boundary dispute between states
- `110020` — non-real property dispute between states
- `110030` — miscellaneous interstate relations conflict
- `120010` — federal taxation, typically under provisions of the Internal Revenue Code Note: except as pertains to federal taxation of gifts or priority of federal fiscal claims
- `120020` — federal taxation of gifts, personal, business, or professional expenses
- `120030` — priority of federal fiscal claims: over those of the states or private entities
- `120040` — miscellaneous federal taxation (cf. national supremacy: state tax)
- `140010` — real property
- `140020` — personal property
- `140030` — contracts
- `140040` — evidence
- `140050` — civil procedure
- `140060` — torts
- `140070` — wills and trusts
- `140080` — commercial transactions
- `20075` — slavery or indenture
- `20100` — debtors' rights
- `20110` — deportation (cf. immigration and naturalization)
- `20150` — Indians (other than pertains to state jurisdiction over)
- `20160` — Indians, state jurisdiction over
- `20170` — juveniles (cf. rights of illegitimates)
- `20190` — poverty law, statutory: welfare benefits, typically under some Social Security Act provision. Note: Excludes rights of illegitimates and rights of handicapped
- `20210` — handicapped, rights of: under Rehabilitation, Americans with Disabilities Act, and related statutes
- `20220` — residency requirements: durational, plus discrimination against nonresidents
- `20230` — military: draftee, or person subject to induction Note: cf. conscientious objectors and comity: military
- `20240` — military: active duty Note: cf. conscientious objectors and comity: military
- `20250` — military: veteran Note: cf. conscientious objectors and comity: military
- `20260` — immigration and naturalization: permanent residence Note: cf. statutory construction of criminal laws: immigration, deportation, and employability of aliens
- `20270` — immigration and naturalization: citizenship Note: cf. statutory construction of criminal laws: immigration, deportation, and employability of aliens
- `20280` — immigration and naturalization: loss of citizenship, denaturalization Note: cf. statutory construction of criminal laws: immigration, deportation, and employability of aliens
- `20290` — immigration and naturalization: access to public education Note: cf. statutory construction of criminal laws: immigration, deportation, and employability of aliens
- `20340` — indigents: payment of fine Note: procedural protections for indigents because of their indigency. Typically in matters pertaining to criminal justice. cf. poverty law, constitutional and poverty law, statutory.
- `20360` — indigents: U.S. Supreme Court docketing fee Note: procedural protections for indigents because of their indigency. Typically in matters pertaining to criminal justice. cf. poverty law, constitutional and poverty law, statutory.
- `20380` — indigents: assistance of psychiatrist Note: procedural protections for indigents because of their indigency. Typically in matters pertaining to criminal justice. cf. poverty law, constitutional and poverty law, statutory.
- `20390` — indigents: miscellaneous Note: procedural protections for indigents because of their indigency. Typically in matters pertaining to criminal justice. cf. poverty law, constitutional and poverty law, statutory.
- `20400` — liability, civil rights acts (cf. liability, governmental and liability, nongovernmental; cruel and unusual punishment, non-death penalty) Note: tort actions involving liability that are based on a civil rights act
- `20410` — miscellaneous civil rights (cf. comity: civil rights)
- `30070` — loyalty oath or non-Communist affidavit (other than bar applicants, government employees, political party, or teacher)
- `30080` — loyalty oath: bar applicants (cf. admission to bar, state or federal or U.S. Supreme Court)
- `30090` — loyalty oath: government employees
- `30100` — loyalty oath: political party
- `30110` — loyalty oath: teachers
- `30120` — security risks: denial of benefits or dismissal of employees for reasons other than failure to meet loyalty oath requirements
- `30130` — conscientious objectors (cf. military draftee or military active duty) to military service
- `50040` — Freedom of Information Act and related federal or state statutes or regulations
- `60010` — attorneys' and governmental employees' or officials' fees or compensation or licenses
- `60030` — admission to a state or federal bar, disbarment, and attorney discipline (cf. loyalty oath: bar applicants)
- `60040` — admission to, or disbarment from, Bar of the U.S. Supreme Court
- `70010` — arbitration (in the context of labor-management or employer-employee relations) (cf. arbitration)
- `70020` — union antitrust: legality of anticompetitive union activity
- `70030` — union or closed shop: includes agency shop litigation
- `70040` — Fair Labor Standards Act
- `70050` — Occupational Safety and Health Act
- `70060` — union-union member dispute (except as pertains to union or closed shop)
- `70070` — labor-management disputes: bargaining
- `70080` — labor-management disputes: employee discharge
- `70090` — labor-management disputes: distribution of union literature
- `70100` — labor-management disputes: representative election
- `70110` — labor-management disputes: antistrike injunction
- `70120` — labor-management disputes: jurisdictional dispute
- `70130` — labor-management disputes: right to organize
- `70140` — labor-management disputes: picketing
- `70150` — labor-management disputes: secondary activity
- `70160` — labor-management disputes: no-strike clause
- `70170` — labor-management disputes: union representatives
- `70180` — labor-management disputes: union trust funds (cf. ERISA)
- `70190` — labor-management disputes: working conditions
- `70200` — labor-management disputes: miscellaneous dispute
- `70210` — miscellaneous union
- `80010` — antitrust (except in the context of mergers and union antitrust)
- `80020` — mergers
- `80030` — bankruptcy (except in the context of priority of federal fiscal claims)
- `80040` — sufficiency of evidence: typically in the context of a jury's determination of compensation for injury or death
- `80050` — election of remedies: legal remedies available to injured persons or things
- `80060` — liability, governmental: tort or contract actions by or against government or governmental officials other than defense of criminal actions brought under a civil rights action.
- `80090` — Employee Retirement Income Security Act (cf. union trust funds)
- `80100` — state or local government tax Note: those challenged on the basis of the supremacy clause and the 21st Amendment may also locate in national supremacy: intergovernmental tax immunity or national supremacy: state tax
- `80105` — state and territorial land claims Note: those challenged on the basis of the supremacy clause and the 21st Amendment may also locate in national supremacy: intergovernmental tax immunity or national supremacy: state tax
- `80110` — state or local government regulation, especially of business (cf. federal pre-emption of state court jurisdiction, federal pre-emption of state legislation or regulation)
- `80120` — federal or state regulation of securities
- `80130` — natural resources - environmental protection (cf. national supremacy: natural resources, national supremacy: pollution)
- `80140` — corruption, governmental or governmental regulation of other than as in campaign spending
- `80160` — arbitration (other than as pertains to labor-management or employer-employee relations (cf. union arbitration)
- `80170` — federal or state consumer protection: typically under the Truth in Lending; Food, Drug and Cosmetic; and Consumer Protection Credit Acts
- `80180` — patents and copyrights: patent
- `80190` — patents and copyrights: copyright
- `80200` — patents and copyrights: trademark
- `80210` — patents and copyrights: patentability of computer processes
- `80220` — federal or state regulation of transportation regulation: railroad
- `80230` — federal and some few state regulations of transportation regulation: boat
- `80250` — federal and some few state regulation of transportation regulation: pipeline (cf. federal public utilities regulation: gas pipeline)
- `80260` — federal and some few state regulation of transportation regulation: airline
- `80270` — federal and some few state regulation of public utilities regulation: electric power
- `80280` — federal and some few state regulation of public utilities regulation: nuclear power
- `80290` — federal and some few state regulation of public utilities regulation: oil producer
- `80300` — federal and some few state regulation of public utilities regulation: gas producer
- `80310` — federal and some few state regulation of public utilities regulation: gas pipeline (cf. federal transportation regulation: pipeline)
- `80320` — federal and some few state regulation of public utilities regulation: radio and television (cf. cable television)
- `80330` — federal and some few state regulation of public utilities regulation: cable television (cf. radio and television)
- `80340` — federal and some few state regulations of public utilities regulation: telephone or telegraph company
- `80350` — miscellaneous economic regulation
- `90010` — comity: civil rights Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies
- `90050` — comity: military Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies
- `90060` — comity: obscenity Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies
- `90070` — comity: privacy Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies
- `90080` — comity: miscellaneous Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies
- `90090` — comity primarily removal cases, civil procedure (cf. comity, criminal and First Amendment); deference to foreign judicial tribunals Note: propriety of federal court deference to ongoing state judicial or state or federal quasi-judicial proceedings, the abstention doctrine, exhaustion of state provided remedies
- `90100` — assessment of costs or damages: as part of a court order
- `90110` — Federal Rules of Civil Procedure including Supreme Court Rules, application of the Federal Rules of Evidence, Federal Rules of Appellate Procedure in civil litigation, Circuit Court Rules, and state rules and admiralty rules
- `90120` — judicial review of administrative agency's or administrative official's actions and procedures
- `90140` — venue
- `90150` — no merits: writ improvidently granted Note: use only if the syllabus or the summary holding specifies one of the following bases.
- `90160` — no merits: dismissed or affirmed for want of a substantial or properly presented federal question, or a nonsuit Note: use only if the syllabus or the summary holding specifies one of the following bases.
- `90170` — no merits: dismissed or affirmed for want of jurisdiction (cf. judicial administration: Supreme Court jurisdiction or authority on appeal from federal district courts or courts of appeals) Note: use only if the syllabus or the summary holding specifies one of the following bases.
- `90190` — no merits: remand to determine basis of state or federal court decision (cf. judicial administration: state law) Note: use only if the syllabus or the summary holding specifies one of the following bases.
- `90200` — no merits: miscellaneous Note: use only if the syllabus or the summary holding specifies one of the following bases.
- `90280` — standing to sue: statutory standing
- `90290` — standing to sue: private or implied cause of action
- `90320` — judicial administration: jurisdiction or authority of federal district courts or territorial courts Note: jurisdiction of the federal courts or of the Supreme Court (cf. no merits: dismissed for want of jurisdiction)
- `90330` — judicial administration: jurisdiction or authority of federal courts of appeals Note: jurisdiction of the federal courts or of the Supreme Court
- `90340` — judicial administration: Supreme Court jurisdiction or authority on appeal or writ of error, from federal district courts or courts of appeals (cf. 753) Note: jurisdiction of the federal courts or of the Supreme Court
- `90350` — judicial administration: Supreme Court jurisdiction or authority on appeal or writ of error, from highest state court Note: jurisdiction of the federal courts or of the Supreme Court
- `90360` — judicial administration: jurisdiction or authority of the Court of Claims Note: jurisdiction of the federal courts or of the Supreme Court
- `90370` — judicial administration: Supreme Court's original jurisdiction Note: jurisdiction of the federal courts or of the Supreme Court
- `90380` — judicial administration: review of non-final order Note: jurisdiction of the federal courts or of the Supreme Court
- `90390` — judicial administration: change in state law (cf. no merits: remand to determine basis of state court decision) Note: jurisdiction of the federal courts or of the Supreme Court
- `90410` — judicial administration: ancillary or pendent jurisdiction Note: jurisdiction of the federal courts or of the Supreme Court
- `90420` — judicial administration: extraordinary relief (e.g., mandamus, injunction) Note: jurisdiction of the federal courts or of the Supreme Court
- `90430` — judicial administration: certification (cf. objection to reason for denial of certiorari or appeal) Note: jurisdiction of the federal courts or of the Supreme Court
- `90440` — judicial administration: resolution of circuit conflict, or conflict between or among other courts Note: jurisdiction of the federal courts or of the Supreme Court
- `90450` — judicial administration: objection to reason for denial of certiorari or appeal Note: jurisdiction of the federal courts or of the Supreme Court
- `90460` — judicial administration: collateral estoppel or res judicata Note: jurisdiction of the federal courts or of the Supreme Court
- `90470` — judicial administration: interpleader Note: jurisdiction of the federal courts or of the Supreme Court
- `90480` — judicial administration: untimely filing Note: jurisdiction of the federal courts or of the Supreme Court
- `90490` — judicial administration: Act of State doctrine Note: jurisdiction of the federal courts or of the Supreme Court
- `90500` — judicial administration: miscellaneous Note: jurisdiction of the federal courts or of the Supreme Court
- `90510` — Supreme Court's certiorari, writ of error, or appeals jurisdiction Note: jurisdiction of the federal courts or of the Supreme Court
- `90520` — miscellaneous judicial power, especially diversity jurisdiction

## Next step

Review the low-confidence list above (approve, edit target, or drop). Once approved, a follow-up item can compile the reviewed JSON into a compact site data file and add "Also see" links across the subject pages.
