# Fast case pages (Duet stream 1, branch duet/fast-case-pages)

Storyboard: features track item 1, the part left after "findable by search engines": case pages that render before the
1.4 MB case list (docs/data/scotus.js) arrives.

## What changed
- `scripts/build_case_shards.py` (new, in README): writes `docs/data/case/<xx>.js`, 256 one-line files
  (`window.CASE_S_<xx> = {...};`) holding what a case page's header, Overview and Details box show for every case in
  scotus.js (name, citation, dates, docket, description, holding, PDF/transcript/Justia links, areas, impact from
  case_impact.js). Values are copied unchanged; no new text. A case's file is the FNV-1a hash of its id, mod 256.
  About 7.0 MB in all (27 KB per file, about 7 KB gzipped), against 1.41 MB gzipped for scotus.js.
- `docs/app.js`: `viewCase` keeps its spinner and full render; when the case list isn't loaded yet it also calls
  `casePreview`, which loads the case's small file and draws the header, the Overview (description, buttons, holding)
  and the Details box at once, with a "Loading the rest of the case page…" line where the tabs go. `renderCase` replaces
  it unchanged when scotus.js arrives. Cases only on the current docket (and the 29 in scotus.js with no decision date)
  have no preview and keep the spinner, because their page needs docket.js.
- `docs/index.html`: the existing preload for case routes now also preloads the case's small file, first.
- `scripts/scotus_daily.py`: reruns build_case_shards.py when scotus.js changes and commits docs/data/case.

## Measured (local, throttled)
Local server with gzip, one shared link at 1.6 Mbps and 150 ms per request (Lighthouse's mobile setting), page run in
jsdom with script-inserted scripts async and `<link rel=preload>` honoured, as in a browser. Time from navigation:

| Page | Case name shown, before | after | Full page, before | after |
|---|---|---|---|---|
| Baker v. Carr (1960/6) | 12.5 s | 4.7 s | 12.5 s | 12.6 s |
| Friedman v. New York (scdb/1966-135) | 12.6 s | 4.7 s | 12.6 s | 12.6 s |
| Salazar v. Paramount Global (2026/25-459) | 12.5 s | 4.7 s | 12.5 s | 12.7 s |
| Baker v. Carr, Citations tab | 12.5 s | 4.7 s | 12.5 s | 12.6 s |
| Suncor v. Boulder County (docket only) | 12.6 s | 12.6 s (spinner, by design) | 12.6 s | 12.6 s |

The full page's HTML, 6 s after it was drawn (Precedents panel filled), is byte-for-byte the same before and after for
the first, third and fourth rows. The small file arrives at about 1.7 s; the preview now waits on app.js and the other
app scripts (about 4.6 s), which is the next thing to shrink if more speed is wanted.

## Not checked
- No real Chrome in the cloud session (browser downloads are blocked there), so the layout of the preview was not seen
  at 1200 px or 360 px. It reuses renderCase's own markup and classes, so it should match; please look at a case page
  on a throttled phone profile before merging.
- docs/data/asof.js left as on main: build_asof.py dates files by their modification time, and a fresh clone makes
  every file look new. Rerun stamp.sh after merging, as usual.

## For the integrator
- Size: adds about 7 MB to the published site (the site was at about 0.93 GB of GitHub Pages' 1 GB on Dec 18).
- Rerun `python scripts/build_case_shards.py` after rebasing if scotus.js or case_impact.js changed on main.
