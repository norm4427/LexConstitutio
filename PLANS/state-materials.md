# State court rules and attorney general opinions

## Dec 20, 2026 · Texas and California

Added 636 Texas civil entries and 81 appellate entries from the Texas Judicial Branch, plus 12 California AG opinions. The reader now has 2,718 rule entries across seven states and 22 opinions (20 California, two Ohio). Counts include labeled repeal and abolition entries.

Headless Chrome at 1280 px in light mode and 390 px in dark mode displayed Texas civil rules 195a and 510.6, Texas appellate rules 20 and 68, California opinion 99-1103 and Minnesota Civil Rule 1. Checked source and find controls, a case link and horizontal fit. Six targeted Python tests passed. Individual California code destinations still need verification.

## Dec 18, 2026 · Minnesota import

Minnesota’s 235 rules are built into the state reader. The four official Revisor PDFs passed checksum and count checks. The reader now includes 2,001 rule entries across seven states. Minnesota adds 87 civil, 37 criminal, 47 civil appellate and 64 evidence entries. Each links to the source PDF page. The four Python tests passed. Reviewed in the browser at desktop and phone width on Dec 18 (Claude).


Dec 18 review found no state court rule sets or state attorney general opinion feeds with documented reuse terms in this checkout. The Supreme Court rules in the library are federal. The statute cache holds congressional and encyclopedia material. The state survey data describes issues.

Keep both Storyboard tasks open. Each state needs review of its court and attorney general websites, terms and automated access rules before writing and testing its fetchers. Start the opinion review with the largest states. Exclude unclear or restricted sources and third-party commentary.

## Dec 18 online import checkpoint

The pre-Minnesota index contains 773 civil, 363 criminal, 221 appellate and 409 evidence entries.
Iowa, Maine, Ohio, Rhode Island and West Virginia have all four categories. Texas has evidence only.
Minnesota has 235 additional records in four raw batches that were not in that build.
See [first state group](rules-a.md), [second state group](rules-z.md) and [AG opinions](ag.md).
Eight California and two historical Ohio opinions are included. California statute target checks
returned HTTP 403 from the existing R2 host. Do not retry blocked requests.

Set PowerShell `$env:PYTHONPATH="$PWD\data\raw\vendor"` for the fetchers. For future updates rerun `python scripts/build_state_materials.py` with the complete raw collection to include
the latest directory links and batches. Check `#/code/materials` and individual sources on desktop
and phone. Directory links are not full-text coverage. Add fetcher commands to README before shipping.

## Earlier offline checkpoint

Implemented the common importer and reader on Dec 18. The index is empty, so no collection links appear yet. No state-specific fetcher, terms review or coverage claim is included.

- Each future adapter should emit one UTF-8 JSON object per reviewed batch in `data/raw/state-materials/*.json`. Each file represents one official host and one collection. The synthetic test shows the exact format.
- Record `state` as a lowercase postal abbreviation and `kind` as civil, criminal, appellate, evidence or ag. Require `official: true`, `reuse: "approved"`, an HTTPS `site` and `terms` URL, ISO `reviewed` date, `credit` and a `documents` array. These are human review decisions. The script cannot establish permission.
- Each document needs a stable lowercase `id`, display `number`, `title`, edition or issue `date`, original plain `text` and official HTTPS `url`. Opinions also require `constitutional: true`. Optional `links` map exact citations in the text to reviewed internal case, circuit or code routes. The importer matches unique U.S. Reports citations against the local case index and sends U.S. Code citations to the existing code parser.
- Run `python scripts/build_state_materials.py` with the complete reviewed collection. Check generated files in `docs/data/state-materials/`, including removal of any retired collection files, before publishing. The importer leaves old output alone if no input files exist. Check links from each state's code page to `#/code/materials/<state>/<kind>/<id>`, including phone layout and source credits.
- Three tests passed with `python -m unittest discover -s tests -p test_state_materials.py`. They cover scope, duplicate and invalid records, review gates, and citation matching. The local case index yielded 28,386 unique reporter targets. The browser smoke test used synthetic civil and AG records at phone width. It checked escaped text and links to a case and a U.S. Code section. Real source verification and previews with reviewed records remain open.
