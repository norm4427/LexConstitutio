# Opinion text cleanup (Dec 2026)

Formatting artifacts in the opinion reader's text, Supreme Court and courts of appeals, and the deterministic fixes for them.
Words stay verbatim: only line-break hyphens, page furniture, spacing and encoding change. Scripts: `scripts/opinion_cleanup.py`
(audit, cleaner, tests, apply) and `scripts/pdftext.py` (paragraph rebuild for opinions CourtListener holds as PDF text).

## Where the text comes from

| Source | Shards | How the text was made | Main artifacts |
|---|---|---|---|
| Supreme Court, CAP (U.S. Reports scans) | ~13,200 (docs/data/op, data/raw/op_r2 -> R2 scotus/op) | OCR of the printed reports, lines already joined | stray hyphens between whole words ("without- its consent"), kept line-break hyphens ("Denaturali-zation"), old typographic spacing before ; and : ("as follows :") |
| Supreme Court, slip opinions 2014-2025 | ~700 | supremecourt.gov PDFs, `build_opinions_slip.py` (already dehyphenates) | a word broken across a paragraph or page break ("fac- / tual") |
| Circuits, CourtListener HTML (harvard/lawbox/columbia) | ~85,600 opinions | HTML with page labels | kept line-break hyphens ("Camp Pendle-ton", "nonfrivo-lous"), "unrea- sonable", inline star pages ("*612 The False Claims Act"), spaces before commas around linked cites ("Arthur , 339 Ark. 149 , 3 S.W.3d"), ligatures |
| Circuits, CourtListener PDF text (`<pre>`) | ~45,100 opinions (34%) | the court's PDF as text, one line per PDF line | every PDF line its own paragraph (double-spaced courts), the text cut at every linked citation, page headers ("USCA11 Case: 21-14454 Document: 35-1 Date Filed: ... Page: 3 of 21"), running heads ("2 Opinion of the Court 21-14454", "No. 11-1888 3", "OSTERGREN v. CUCCINELLI"), page numbers, footnotes printed in the middle of sentences at each page foot, "con- cluded", small capitals split ("U NITED S TATES"), ligatures (ﬁ ﬀ), private-use brace glyphs |

## Audit (sample of 900 shards, Dec 8)

Counts per 300 shards: circuit hyphen-space breaks 1,924, kept in-word hyphens (many real compounds) 5,996, page headers 1,116,
ligatures 483, paragraphs broken mid-sentence 7,259, star pages inline 140; Supreme Court hyphen-space 819 (repo) / 694 (R2),
space before punctuation 2,211 / 1,240. Full counts from the dry run are below.

## Fixes (deterministic)

Word evidence is `data/raw/opclean/vocab.json`: counts of every word and hyphenated word in all 127,000 shards (tokens next to
a "- " break excluded).

1. **Line-break hyphen with a space** ("unrea- sonable"): rejoin when the joined word is on record and at least 5 times as
   common as the hyphenated form; keep the hyphen (drop the space) when the hyphenated compound is on record ("state- created",
   "class- action", "fifteen- page"); leave suspended hyphens ("pre- and post-trial"). Function words never form compounds
   ("it- is"). Supreme Court OCR only: a hyphen between two common whole words with neither form on record is OCR noise and
   becomes a space ("without- its consent"); in circuit PDF text the same pattern was a printed hyphen and stays.
2. **Kept in-word line-break hyphen** ("Pendle-ton", "Gran-dison", "connex-ion"): rejoin only when the joined word is at least
   20 times as common, neither half is a common word on its own, and the first half is not a prefix. Real compounds and old
   spellings stay ("fire-arm", "to-day", "co-operate", "re-entered", "case-by-case").
3. **Paragraph broken on a hyphen** ("fac-" / "tual findings"): merged under rule 1.
4. **Space before , ; :** after a word, number or bracket (not after an ellipsis).
5. **Ligatures** ﬀ ﬁ ﬂ ﬃ ﬄ -> ff fi fl ffi ffl; soft hyphens removed.
6. **Inline star pages** in circuit text ("*612 ") become the reader's page markers when the number falls in the reporter's
   page range for that decision; Westlaw stars ("at *3", "WL 123, *4") and Blackstone ("Commentaries *301") stay.
7. **PDF-text opinions are re-read from the CourtListener rows** (`pdftext.py`, used by `build_circuits.py` when
   `LC_PDF_REBUILD=1`): the `<pre>` pieces and the citation links between them form one text; page headers, recurring running
   heads with a page number, docket lines and page numbers at a page edge are dropped; paragraphs come from first-line indents,
   blank lines (single-spaced courts only), headings and short last lines; words broken at line ends are rejoined (rule 1 with
   the PDF's line structure); footnotes are taken from the page foot (the next footnote number, after the body used it as a
   mark) and become real footnotes with their mark in the text; footnotes whose mark is not found are listed after the opinion;
   split small capitals are rejoined when the joined word is common and the remainder is not a word.
8. The circuit caption compaction now stops at the first full paragraph, so section headings stay on their own line.

Not changed: OCR misreadings inside words ("bahli", "tbe", "Blatchfoed") and stray punctuation, because fixing them would mean
guessing words. Ambiguous "x- y" cases with no evidence either way are left as they are (about 30 per 180 shards).

## Checks

- `python scripts/opinion_cleanup.py --test`: 37 rule cases plus offset, star-page and paragraph-merge tests.
- Hand review of about 200 random fixes across kinds (`--preview`): no false positives found in the final rules (an earlier
  version turned "it- is" into "it-is" and "fifteen- page" into "fifteen page"; both rules were fixed).
- Verbatim check for rebuilt opinions (`word_diff`): every word of the old text must be in the new one, apart from rejoined
  halves and page furniture; a rebuild that loses more than 5% of its words is rejected and the old text is only cleaned.
  In samples the only words lost were running heads (case name and docket repeated on every page).
- Originals of every rewritten shard are copied to `data/raw/opclean/backup/` before the write.

## Applied (Dec 8, owner approved "roll that into the site")

- Supreme Court: 13,948 shards read, 10,282 rewritten (606 in docs/data/op, committed; 9,676 in data/raw/op_r2, uploaded to
  R2 scotus/op). Fixes: 28,367 stray OCR hyphens, 5,348 kept line-break hyphens rejoined, 400 "x- y" rejoined, 185 compounds,
  192 paragraphs merged, 43,709 spaces before , ; : removed, 179 ligatures.
- Circuits: 113,132 shards read, 72,905 rewritten and uploaded to R2 circuit/op; 44,963 PDF-text opinions rebuilt (7 kept their
  old text after failing the verbatim check, listed in data/raw/opclean/apply_circuit.json). On the others: 27,177 inline star
  pages turned into page markers, 51,522 kept line-break hyphens and 10,186 "x- y" breaks rejoined, 2,728 compounds,
  335 paragraphs merged, 480,811 spaces before punctuation removed.
- New shards: `build_circuits.py` reads PDF text with pdftext.py by default (LC_PDF_REBUILD=0 turns it off), and every opinion
  builder (build_opinions, build_opinions_r2, build_opinions_slip, build_circuits, circuit_daily) runs `clean_doc` before writing.
- To undo a file: copy it back from `data/raw/opclean/backup/<same path>` and re-upload it (rclone copy to the same R2 key).
  Changed lists: `data/raw/opclean/changed_scotus.txt`, `changed_circuit.txt`.

## Second pass (Dec 13, owner: "some opinions have random numbers and citations throughout", e.g. Ateba v. Leavitt)

- Cause: `build_circuits.py` stripped form feeds from `<pre>` text (CourtListener's html_with_citations rows), so pdftext.py
  never saw a page break. Page numbers stayed in the text as lines of their own, and footnotes stayed in the body.
  Plain-text rows were not affected.
- Fixes: form feeds are kept inside `<pre>` text; a page number right after a form feed counts as one break, not two; the rest
  of a footnote that runs onto the next page is moved back into the footnote (the D.C. Circuit's layout: the block at the page
  foot after a blank line, starting at the margin); a citation line such as "28 U.S.C. § 1291." that continues a sentence is
  not a heading; a footnote mark is never "No. 1:23-cv" or "§ 1"; a separate opinion whose footnotes start again at 1 is
  recognized.
- Two passes over all circuit shards (the second added the restart rule): 28,666 then 6,724 rewritten; lines that are only a number 186,412 -> 73,697 (most of the rest are
  real section numbers or the numbered paragraphs of older CourtListener texts); footnotes 568,144 -> 655,390. Uploaded to R2.
- Copies of the shards as they were before this pass: `data/raw/opclean/backup_dec13/`.

## Third pass (Dec 22, owner: "a general review of opinions and other text to ensure there is no garbled nonsense")

- `scripts/text_check.py PATH` measures how much of any data file cannot be read; it knows Latin, French and early spelling. Run it
  on new text before publishing (`--fail 0.5` stops a job when more than half a percent of paragraphs fail).
- Opinions of 2014 on: 413 read again from the Court's PDFs by page layout (`pdf_layout.py`), which restored missing separate
  opinions and footnotes. Older opinions: 11,726 repaired with 194,855 word fixes (`ocr_repair.py`, lists in `data/ocr/`), each
  one confirmed by the Library of Congress's scan of the same page. A third reading of 60 fixes found 52 right, 4 wrong,
  1 unlike either and 3 not found; the 450 weakest fixes were then dropped. No second scan: 465 cases; lined up poorly: 147.
- Opinions of the 1790s: the long s and joined letters read back (`long_s.py`), 32 opinions, 8,317 words.
- Courts of appeals: bracketed letters split from their words ("[t] he") and cut words (`circuit_text_fix.py`).
- Justice Department opinions and abstracts: lost and stray spaces (`word_spacing.py`; "per se" and lists such as "A, B and C"
  must never be joined, see tests/test_opinion_text.py). Library: 350 passages that cannot be read are marked for the reader
  (`mark_unclear.py`). Headnotes and case summaries: about 6,800 repaired.
- Publishing: the "Opinion text repair" Action, then "Opinion-text index". Replaced files are kept on R2 under
  `opinions/backup/<name>/<time>/`; to put a whole backup back, start the Action with
  `restore` set to `<name>/<time>`. Repairs can be run again safely: a second run changes nothing. The PC's `data/raw/op_r2` is older than R2 now.
- Still poor: 196 of 411,410 paragraphs in the older opinions, most in 2, 3 and 16 U.S. (3 Wheaton, where side notes are mixed
  into the text). They stay in the reader and are left out of the opinion search. law.resource.org refuses crawlers by
  robots.txt, so it is not a source.
- The 14,286 older opinions added the same day (CourtListener's copies of the Harvard scans) were compared with the Library of
  Congress scans too: 109,420 repairs in 11,788 of them (`data/ocr/fixes-cl-*.jsonl`, `ocr_repair.py --compare DIR cl`). Reading
  samples showed that the second scan's line ends and capitals had also made about 1,100 of the earlier repairs worse
  ("common-law" into "com-mon-law", "Stenberg" into "Sten berg", "Brandeis" into capitals). `settle()` now stops those, the lists
  were cleaned, and the opinions, headnotes and summaries put right.

## Fourth pass (Dec 23): separate opinions that ran on inside another

- 1,103 dissents and concurrences in 889 cases began in the middle of another opinion's paragraphs, so the reader showed them as the
  Court's. `split_opinions.py` gives each its own place (rules in its docstring; tests in tests/test_opinion_text.py). About 120 results were
  read and all were right. The Supreme Court Database's list of who wrote separately was the check for ones missed: what is left inside
  another opinion are one- or two-sentence notes of a vote ("Mr. Justice Butler is of opinion that ...").
- Where two opinions of such a case both had a note 1, the files kept only the later opinion's note, and the earlier opinion showed it
  as its own. The note now goes with the later opinion only; about 70 cases lack the earlier opinion's notes.
- Seven cases lacked their main opinion, so a concurrence stood as the opinion of the Court: Ramos, American Legion, Gundy, Jesner, Currier
  (`data/opinions_from_print/`, read from the Court's print with `build_opinions_slip.py --one`), Schuette, and Griffin v. Illinois (set by
  hand from the Library of Congress scan). Haymond's text was whole but credited to the wrong Justice.
- Publishing: the "Opinion text repair" Action with `split`. New opinions from a scan should go through `split_opinions.py` too.
- Not fixed: separate opinions that are not in the files at all (Justice McLean's dissent in Prigg v. Pennsylvania, for one).

## Fifth pass (Dec 24): the Court's words filed under a dissent

- The reverse of the fourth pass. The scans open an opinion at a line that begins with a Justice's name, so a sentence of the Court's such as "Mr. Justice
  Marshall dissented in Rosenbloom ..." (Gertz v. Robert Welch) opened a dissent holding the rest of the Court's opinion. All 28,734 opinion files were
  scanned for it: 18 cases, among them Vieth, Ewing, Santos, Kansas v. Marsh, Payton and Arizona v. Hicks. Each join was checked against the Court's print.
- `court_text.py` also moves nine headings to the dissents they belong to, gives the orders, notes and rulings on rehearing printed after the last dissent
  their own entries (about 160 cases, most before 1865; Marshall's opinion in Ex parte Bollman was under Johnson's dissent), and corrects 53 dissents
  labelled as concurrences. Entries no Justice signed carry a label (LABELS), which docs/app-opinion.js shows in place of "Opinion".
- It is part of the "Opinion text repair" Action's `split`. `--find` lists new suspects; the ones it lists now were read and are right.
