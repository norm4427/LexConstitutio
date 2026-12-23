# Hearings for the bills that did not become law (Duet stream, Dec 23, 2026)

Storyboard: New feature ideas 3, "bills that did not become law ... bill versions, amendments, committee reports and
hearings by topic". Owner's ask (Dec 22): the part PLANS/duet-failed-bills.md left open, hearings. Built by Duet (PR 388),
reviewed and published by Claude Code.

## What changed from the earlier note

PLANS/duet-failed-bills.md said GovInfo's hearing records don't name the bills they covered in a field a build can
match. They do: the MODS record of every printed hearing (`https://www.govinfo.gov/metadata/pkg/<package>/mods.xml`,
no key) carries `<bill congress= type= number= context=>` for each bill GPO found in it. `context="COVER"` means the
bill is named on the hearing's cover or title page; `context="BODY"` means it is named somewhere in the printed text.
No title matching is needed to find them; the review below checks them against titles.

## What a reader sees

- **A bill's page** (`#/bill/118/hr/1246`): **Hearings on it**, the printed hearings and markups whose cover names the
  bill (title, day held, committee and subcommittee, pages, links to GovInfo's page and the PDF); and, folded,
  **Mentioned in other hearings**, the ones that give its number and title only in their text (the first 30 by date, with the total;
  nomination hearings left out, since they name bills only in passing).
- **Stage.** A hearing on a bill is committee action. Where the bill status actions show no committee step but a
  printed hearing names the bill on its cover, the bill moves from "Introduced" to "Committee action", and the page
  says the hearing is why.
- **The list** (`#/bills`): a filter "Had a printed hearing" (`hg=1`), which with the policy area and subject filters
  gives hearings by topic; a "Hearing" tag on such bills; and a "Hearing" column in the table of Congresses, each count
  linking to its bills.

The filter, tag and column appear only when the summary
(`docs/data/failed-bills.js`) has `hsrc`, and the sections only when a record has `hear`.

## How it works

1. `scripts/build_bill_hearings.py --fetch` reads GovInfo's CHRG sitemaps (one per year, from
   `https://www.govinfo.gov/sitemap/CHRG_sitemap_index.xml`), keeps the 108th-119th Congresses' packages (30,984 on
   Dec 23), and fetches each MODS record that is new or whose sitemap `lastmod` changed, three at a time with a pause.
   It keeps only what the pages use, one line per hearing, in `data/raw/chrg/hearings.jsonl` (gitignored). GovInfo's
   robots.txt allows `/sitemap/` and `/metadata/`; it disallows only search, admin and account pages.
2. `scripts/build_failed_bills.py --build` reads that file (`build_bill_hearings.by_bill()`) and adds `hear` to each
   record: `on` (cover), `in` (text only, first 30), `nin` (how many in the text). Flags: `heard` (index letter `h`)
   and `stage-from-hearing` (`s`). The summary gains `hsrc` and, per Congress, `heard` and `hstage`.

## Counts (build of Dec 23, 2026)

| Congress | hearings printed | with a bill on the cover | bills not enacted with a hearing on them | moved to committee action |
|---|---|---|---|---|
| 108th | 2,371 | 395 | 458 | 15 |
| 109th | 2,886 | 305 | 341 | 6 |
| 110th | 3,630 | 336 | 675 | 42 |
| 111th | 3,240 | 265 | 532 | 17 |
| 112th | 3,127 | 276 | 537 | 5 |
| 113th | 2,778 | 232 | 489 | 30 |
| 114th | 2,726 | 271 | 419 | 11 |
| 115th | 2,443 | 189 | 459 | 4 |
| 116th | 2,102 | 116 | 315 | 7 |
| 117th | 2,226 | 87 | 330 | 2 |
| 118th | 2,268 | 146 | 618 | 8 |
| 119th | 1,187 | 57 | 235 | 1 |

All twelve Congresses: 30,984 printed hearings read; 5,408 of the 142,570 bills that did not become law have a
hearing or markup on them, and 148 of those move from "Introduced" to "Committee action" (the bill status actions
showed no committee step). Counting every kind of bill, enacted ones too, the hearings name 26,621 bill numbers in all. The bill status data was fetched again
the same day, so a few of the 119th Congress's counts moved too (it is still sitting).

**Checks (Dec 23).** 30 random bills with a hearing on them, across all twelve Congresses: all 30 hearings were on the
bill (the cover title names it, or the cover lists it among the bills a "Pending legislation" or "Legislative hearing"
session took up; two such covers read in GovInfo's HTML to confirm). The one kind of error found: GPO misreading a
number on the cover of an appropriations volume (S. 2836, a heritage area, for the D.C. bill S. 2826; H.R. 2804 for
H.R. 4568). A cover of an appropriations hearing now counts only for a bill that is itself an appropriations bill;
otherwise the hearing is listed as a mention. The Library of Congress action lines the build keeps had no "Hearings
held" step for any 108th Congress bill, so the hearings add what the pages had nothing on.

## Review before publishing (Claude, Dec 23)

Checked against the printed text of 1,330 hearings whose title doesn't give the bill's number, and 120 random mentions.

- **Covers.** About 50 links were wrong and are gone. Most were the Ways and Means Human Resources subcommittee's serial numbers
  ("Serial No. 113-HR2") read as H.R. 2, which had put foster care and welfare hearings on H.R. 1 to H.R. 16 of the
  112th to 115th Congresses. The rest were appropriations volumes for another year or agency. Rule: `cover_ok()`.
- **Mentions.** More than one in ten of the 29,335 mentions was held before the bill existed, and others cited an older bill with
  the same number (S. 2155 of the 115th Congress on S. 2155 of the 118th). A mention now counts only where the bill's own title stands
  beside the number in the text (`--mentions`, `says_title()`): 15,436 remain, on 11,360 bills. 50 random ones read, all right.
  Some true mentions that give only the number are lost.
- A hearing held before the bill was introduced no longer moves it to "Committee action", and hearings printed over several
  days show the first and last day.

## Limits

- **Only printed hearings.** Committees print hearings months or years after they are held, and some are never printed,
  so the 118th and 119th Congresses have fewer. Hearings that were held but not printed, and markups not printed with
  a hearing, are not here; the bill status actions ("Hearings held") still show many of them as steps.
- **GPO's reading.** The bill numbers are GPO's machine extraction from the printed text. A hearing that names a bill
  by its short title alone, or as "H.R. ___" (a discussion draft), isn't linked. A bill number cited from an earlier
  Congress may be read as the hearing's own Congress.
- **Enacted bills.** Only the bills that did not become law get the sections; act pages are unchanged.

## Refreshing it

The workflow "Bills that did not become law" (`.github/workflows/failed-bills.yml`, by hand) fetches what is new, builds and
uploads to `statutes/usc/bills/` on R2; no PC is needed. Run it once without the upload and read the counts, then with it.
Its artifact `failed-bills-summary` goes to `docs/data/failed-bills.js`; then `sh scripts/stamp.sh code`, commit, push.

## Tests

`python3 -m unittest tests.test_bill_hearings tests.test_failed_bills` (MODS parsing on two trimmed real records in
`tests/fixtures/chrg/`, grouping by bill, the stage and flags) and `node tests/failed-bills.cjs` (the sections, escaping,
the filter and column appearing only with hearing data).
