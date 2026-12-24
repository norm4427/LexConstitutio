# Federal district courts (#/district-courts)

Pilot: one court, the U.S. District Court for the District of Columbia. Built Dec 24, 2026.

## Why this court

It hears most constitutional challenges to the federal government, and about 1,450 of its decisions were already on the site, filed by
CourtListener under the D.C. Circuit. Those keep working: an old `#/circuit/cadc/...` address of a constitutional decision opens its page here.

CourtListener also files some 130 decisions of the District of Massachusetts (2017-2019) under this court. `massachusetts()` tells them by their
case numbers and leaves them out.

## What a reader gets

- A list by decade: search by name, judge, number or citation; filter by clause, by "With an appeal" and by "In a printed reporter".
- A page per decision: the opinion with its links, the court's later decisions citing it, authorities, and "On appeal".
- "Authority": a trial court's decision binds no other judge. Three-judge courts and magistrate judges are labelled.

## How it is built (`scripts/district_courts.py`)

1. The workflow "State courts build" (courts `dcd,cadc`, build off) streams CourtListener's bulk files and keeps both courts' records. No PACER.
2. `--flag`: the appeals courts' word tally, then a stricter rule, `keep()`, because trial courts recite standing and Bivens in passing.
   In two hand-read samples of flagged decisions about 9 in 10 were right.
3. `--appeals`: a D.C. Circuit decision belongs to a case when it prints the same case number and shares a party, or when it cites the
   decision within four years and shares an uncommon party name (and no case numbers disagree). "Affirmed", "reversed" and "vacated" are shown
   only where the opinion's own words all agree.
4. `--build`: joins second copies, takes out personal details, writes the index and the reader files.
5. `--scan`: stops the run if a personal detail is left; `--scan --show` writes what a person should read to `data/raw/district/dcd-scan.tsv`.

`.github/workflows/district-courts.yml` runs steps 2 to 5 from an extract's run id and, with `upload` on, sends the opinions to R2
(`opinions/district/op/`). Commit its artifact, then run `build_coverage.py`, `build_asof.py` and the stamp.

## Personal details

Taken out of the text and marked "[address left out]" and so on: home addresses, Social Security, account and telephone numbers, birth dates, private
e-mail addresses. Records CourtListener blocks from search engines (480) are left out whole. Addresses of offices, businesses and public
places stay, and so do those inside a case's name. The rule is made to remove too much rather than too little, so some searched buildings are gone as well.

## Cost

About 6,800 uploads and 75 MB compressed for this court, inside the month's free allowance. All 94 districts would be far bigger:
check the upload count before adding one, and add one court at a time.

## Left

- Other districts. `KEY`, `UP` and the page's court list are the places to change; the appeals step reads the circuit's own records.
- Supreme Court review of a district decision (three-judge courts go straight there) is not linked.
- Later history is found only in the D.C. Circuit, and many unpublished judgments give no reasons and no case number.
