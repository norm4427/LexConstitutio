# Page speed: home, case and article pages

Asked for on December 28, 2026: make the home page, cases and articles feel basically instant, trying ideas with a team of small
workers. Branch `duet/page-speed`. The pages look and read the same.

## Result

Medians of three loads in Chromium on GitHub's machines, main against this branch (as `publish.yml` would publish it), local copies.
"Shows" is the page's own heading or search box on the screen; "finished" is the whole page drawn.

| Page, first visit | Slow phone, shows | Slow phone, finished | Desktop, shows | Desktop, finished |
| --- | --- | --- | --- | --- |
| Home | 3.69 s → **0.94 s** | 4.17 → 3.26 | 0.39 → **0.15** | 0.47 → 0.41 |
| Case (`#/case/1965/759`) | 4.84 → **0.96** | 7.50 → **3.38** | 0.47 → **0.15** | 0.73 → 0.36 |
| Case from a search engine (`/case/…/`) | 0.98 → 0.92 | 7.45 → **3.36** | 0.13 → 0.15 | 0.71 → 0.37 |
| Article (`#/article/hlr-14622`) | 4.35 → **0.98** | 4.35 → 0.98 | 0.44 → **0.16** | 0.44 → 0.16 |
| Article from a search engine | 0.82 → 0.92 | 4.33 → **0.98** | 0.13 → 0.16 | 0.43 → 0.17 |

Repeat visits more than ten minutes later, slow phone: home 0.95 → 0.58, case 1.03 → 0.53, article 0.91 → 0.54. Desktop: 0.19–0.21 → 0.12–0.13.
Slow phone: 1.6 Mbps, 150 ms, processor slowed four times (Lighthouse's phone). Desktop: 20 Mbps, 30 ms.

**How close to instant.** On a desktop line, yes: about 0.15 s. On a slow phone it is about a second, and what is left is the
connection itself: some three round trips and about 100 KB before the page shows. These figures leave out the first connection to the
server (name look-up and encryption, about 0.3 to 0.45 s more on that phone) and any distance to GitHub, because the live site could not
be reached from the cloud. In exchange, the header alone appears a little later than before in some rows (0.75 → 0.78 s), and
`/case/` and `/article/` addresses, whose text the Worker already sends, are about the same or up to 0.1 s later on some rows.
Measure again: `node scripts/page_speed.cjs`, or push to a branch named `duet/speed-…` (`.github/workflows/page-speed.yml`).

## What changed

1. **First view first** (`docs/app-first.js`, 10 KB gzipped, made by `scripts/build_first.py`, run by `stamp.sh`). The 23 scripts
   (430 KB gzipped) had to arrive before anything was drawn. The parts of `app.js` between `// first view: copy` and `// first view: end`
   are copied into a small script that draws the home page, a case's or an article's first view; then the other scripts load in their
   old order, and `app.js` leaves on the screen what is already right (`put()`). Edit `app.js`, never `app-first.js`. Every other page
   loads as before. The script list in `index.html` is now `<script type="text/plain" data-src=…>`: add new scripts there.
2. **Cases don't wait for the list of every case** (`viewCaseLite`, `named()` in `app.js`; `app-citator.js`, `app-flags.js`). A decided
   case is finished from its own small file; `scotus-lite.js` (620 KB) follows and fills in what names other cases. Pending cases as before.
3. **Small article files, on the published copy only** (`scripts/publish_small.py`, a step in `publish.yml`). An article's page downloaded
   155 KB for one record; `data/art/` is split into 4,096 files of about 10 KB when the site is published. The repository keeps the 256.
   The old files stay published until February 1, 2027 for tabs opened before. If the step fails, the site publishes as it is.
4. **Not switched on (review, December 29): minified scripts and stylesheets, on the published copy only** (same script, `--minify`): 430 → 340 KB gzipped for the first 23 scripts, with esbuild 0.28.2 by `npx`.
5. **Page stylesheets that aren't needed wait** (`data-href` and `data-r` in `index.html`; `~page` means used there for something small).
   Order is unchanged. The footer no longer jumps while a page loads.

Undo 3 and 4 by removing the step from `publish.yml`; 1, 2 and 5 by reverting the merge.

## For review

- Decided December 29: minifying stays off, so no npm code runs in the publishing job; the figures above include it. `npx esbuild` runs code from npm in the job that holds the Pages permissions. The version is pinned and install scripts are off. If
  that is not acceptable, drop `minify` (the split needs only Python): it costs about 0.05 to 0.1 s on the first view, more on the rest.
- `?v=` does not change when only the minifying changes, so a browser may keep a readable copy. Both behave the same.
- Following a link in the first seconds, before `app.js` is there, shows "Loading…" until it is.
- A case page's boxes still move as they fill in, as on main.
- Pictures of 20 finished pages (phone, desktop, dark, opened and reached from the home page) match main's, compared by script. One justice
  page came out 10 pixels taller once in a dozen loads and not again in nine more; the cause was not found.
- Flags beside appeals decisions in an opinion were missing on some loads on main, and on most here, because nothing noticed when a
  link was turned into one to our page. `app-flags.js` now watches for that.
- On cases that share a U.S. Reports page, the "Also at" line comes a moment later than the rest.
- PRs open on December 28 that touch `docs/index.html` (#531, #533–#535, #537–#540) will conflict on the version stamps only: rerun `stamp.sh`.
- Not checked: Safari and Firefox, side-by-side view, the live Worker, `publish.yml` itself (it has not run with the new step).

## Needs Cloudflare (Claude Code or Jack)

The site's present settings are not known here, so look before changing. `H` below is
`curl -s -o /dev/null -D - -H 'accept-encoding: zstd, br, gzip' URL`, run twice. All of this is on the free plan.

**The danger to keep in mind.** GitHub Pages ignores `?v=`. While a publish rolls out (GitHub says up to 10 minutes) an address with a new
version can still return the old file, and a long cache would keep it. So nothing below keeps a Pages file for longer than a day.

1. **Keep the page shell at Cloudflare.** Every visit now goes back to GitHub for `index.html`, because Cloudflare doesn't cache HTML by default.
   - Caching > Cache Rules > Create rule: `(http.host eq "lexconstitutio.com" and http.request.uri.path in {"/" "/index.html"})`;
     Eligible for cache; Edge TTL "Use cache-control header if present, use default Cloudflare caching behavior if not"; Browser TTL "Respect origin".
   - At the end of `publish.yml`, after the deploy: `POST /zones/<zone id>/purge_cache` with
     `{"files":["https://lexconstitutio.com/","https://lexconstitutio.com/index.html"]}`, and once more about 10 minutes later (a separate
     workflow, so it doesn't hold up the next publish). Needs an API token with Zone > Cache Purge; Jack makes the token.
   - Only once the purge works: Cache Rules > Cache Response Rules > Modify cache-control directives, `stale-while-revalidate` = 3600. The first
     visitor after ten quiet minutes then gets the kept copy at once.
   - Check: `H` on `/` shows `cf-cache-status: HIT` the second time. Undo: disable the rules, purge `/`.
   - Gain: one trip to GitHub on every visit (not measurable here).
2. **Let browsers keep versioned files for a day.** GitHub sends ten minutes, so a later visit asks about 65 to 100 files again.
   - Cache Rule: `(starts_with(http.request.uri.query, "v="))`; Eligible; Edge TTL "Use cache-control header if present…"; Browser TTL
     "Override origin", 1 day. Then ask for a made-up file with `?v=1`: its 404
     must not carry the day-long `cache-control`. If it does, turn the rule off again.
   - Measured with every file kept: slow phone, finished page on a repeat visit, home 1.18 → 0.66 s, case 0.91 → 0.69, article 0.54 → 0.51.
   - Check: `H https://lexconstitutio.com/app.js?v=<current>` shows `cache-control: max-age=86400`. Undo: disable the rule (browsers keep
     what they have for up to a day).
   - A year instead of a day is safe only when the version is part of the file's name (see the proposals).
3. **The storage address** (`opinions.lexconstitutio.com`): the same rule covers it, since those addresses carry `?v=` too. JSON there isn't
   cached at all without a rule. `publish.yml` stops waiting for the copies in storage after 6 minutes and goes on: make it stop with an error.
4. **Compression.** If `H` on `app.js` shows `content-encoding: gzip`, GitHub's gzip is being passed through. Rules > Compression Rules: file
   type JavaScript, CSS, JSON, HTML; Custom order Zstandard, Brotli, Gzip. The docs don't say whether a gzip answer is packed again: look
   at `content-length` before and after, and remove the rule if nothing changes.
5. **Connection.** Speed > Settings > Protocol: HTTP/3 on, 0-RTT Connection Resumption on (repeat visitors save a round trip).
   Caching > Tiered Cache: Smart Tiered Cache on. Check `alt-svc: h3` in `H`. Undo: switch off.
6. **Leave off:** Rocket Loader (it delays and reorders every script and would undo this work). Early Hints isn't worth it yet: Pages can't send
   the headers it needs.
7. **The `lex-seo` Worker** (`workers/seo/worker.js`): `cacheTtl: 600` also keeps error answers. Use
   `cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': 600, '400-599': -1 } }`. Check with a made-up case id. Undo: revert.

Sources: developers.cloudflare.com, read December 28, 2026: cache/how-to/cache-rules/settings, cache/how-to/cache-response-rules/settings,
cache/how-to/configure-cache-status-code, cache/how-to/purge-cache, changelog/post/2026-02-26-async-stale-while-revalidate,
speed/optimization/content/compression, speed/optimization/protocol/0-rtt-connection-resumption, cache/how-to/tiered-cache. GitHub Docs: Creating a
GitHub Pages site.

No step here needs R2 uploads or Jack's PC. The PC should pull main; `stamp.sh` now also runs `build_first.py`.

## Proposals for Jack (not built)

- **Version in the file's name** (`/h/3fddc3/app.js`), with the previous publish's files kept: browsers and Cloudflare could then keep files for a
  year with no risk of an old file under a new address. Work in `publish.yml` and `lcUrl` only. The gain is on repeat visits.
- **Finished pages from Cloudflare.** The Worker could send the home page, a case or an article already drawn, so it shows with the first answer, before
  any script: about 0.3 s sooner on a slow phone. Trade-offs: the markup would also have to be built on the server side, every visit would count
  toward the Worker's 100,000 free requests a day, and a layout change could be up to ten minutes behind.
- **Tab facts in each case's small file** (which tabs a case has; today `op-index.js` and `auth-index.js`, 88 KB): finished case pages about 0.4 s
  sooner on a slow phone (estimate). It rewrites the 256 files in `data/case/` and ties them to the opinion index.
- **Split `app.js`** (170 KB gzipped, every page's code): the larger pages would be finished sooner. A big change with many open branches.

## The workers

Jack asked for low-cost models. This channel offers no Sonnet or Haiku, so the five workers were Opus, kept to one narrow job each, and scripts did the timing.

| Worker | Proposed | Alone, slow phone, first visit | Kept |
| --- | --- | --- | --- |
| First view | draw the page before the other scripts | home shows 3.70 → 0.94, case 4.88 → 0.96, article 4.31 → 2.16 | yes |
| Case page | finish without the list of every case | finished 7.51 → 4.27 | yes |
| Publishing | small article files, minified scripts | article 4.37 → 3.21; home 3.70 → 3.16 | yes |
| Styles and fonts | unneeded stylesheets later, no footer jump | home 3.70 → 3.26, page shift 1.33 → 0.22 | yes; loading case stylesheets early was slower and was undone |
| Cloudflare reader | settings from Cloudflare's docs | not measurable here | checked three of its main claims against the docs; long caching on Pages files cut to a day |
