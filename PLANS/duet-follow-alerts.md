# Follow and alerts (storyboard features item 7, Duet stream 3)

Branch `duet/follow-alerts`. Everything a reader follows stays in their browser (localStorage). No server, account,
sign-in or email; the only way out of the site is the Atom feeds, which a reader adds to their own feed reader.

## What was already there (not rebuilt)

- Following a Supreme Court case: `docs/app-flags.js` (localStorage `cl-following`), the "Follow this case" box under the
  citator flag, and `#/following`, which lists followed cases with changes in their Supreme Court citator record.
- Research alerts for saved article searches: `LexAlerts` in `docs/app-alerts.js`, shown on `#/saved`.
- Feeds: `scripts/build_feeds.py` (new articles, decided cases, overruled precedents, one per topic, one per author).

## What this stream adds

- **Follow a doctrine, a major federal statute or a circuit split.** A "Follow this doctrine / statute / circuit split"
  box near the top of each page (`LexFollow.mount`). It shows what changed since the reader followed it or last marked
  it seen, a Feed link where one exists, and a link to `#/following`.
- **More news for followed cases.** Followed cases also report new courts of appeals decisions citing them (from
  `data/csc/`), which the existing case list doesn't cover. Their baselines are kept as shadow entries `c:<id>` in
  `cl-follow`, created silently the first time, so `app-flags.js` and its storage key are unchanged.
- **A notice on each visit.** When anything followed changed, a small card at the bottom of the page lists it once per
  browser session (sessionStorage `cl-follow-notice`), with "See what changed". A dot on the My list star and a
  "Following (n)" item in its menu stay until the reader marks the changes as seen.
- **`#/following`** now covers everything: the existing case list, then (from `LexFollow.section`) courts of appeals
  news for followed cases and the followed doctrines, statutes and splits, each with "×" to stop following and
  "Mark these as seen".
- **Feeds.** New Atom feeds: one per doctrine (newest cases and articles), one per journal with 25+ articles, one per
  constitutional clause, and one for circuit splits (latest activity). On `#/saved`, saved searches with no words and
  one topic, journal or clause (or no filter at all) get a feed link; other searches can't be a static feed.

## How "what changed" works

`scripts/build_follow.py` writes a digest, `docs/data/follow/<0-31>.js` (`window.FOLLOW`), keyed `c:`, `d:`, `s:`,
`p:` + id and split into 32 shards by an FNV-1a hash of the key, so a visit loads only the shards it needs (22-26 KB
each, 780 KB in all). The browser keeps each followed item's signature from when it was followed or last seen and
compares it with today's (`changes()` in `app-alerts.js`). Signatures are documented at the top of the script.

The digest is only as fresh as the data under it. It must be rebuilt after the citator, `csc`, doctrines, statutes or
splits data are rebuilt. `build_feeds.py` now runs it at the end (it also clears `docs/feeds/`, so the follow feeds have
to be rewritten there anyway).

## Files

- New: `scripts/build_follow.py`, `docs/data/follow/0.js` to `31.js`, `docs/styles-follow.css`,
  `docs/feeds/doctrine-*.xml` (125), `journal-*.xml` (77), `clause-*.xml` (125), `circuit-splits.xml`.
- Changed: `docs/app-alerts.js` (LexFollow added at the end; one line in LexAlerts.render for saved-search feeds),
  `docs/app.js` (mountFollow helper, check on load, statute hook, split hook, `LexCore.follow`), `docs/app-doctrines.js`
  (one line), `docs/app-flags.js` (`#/following` heading and the LexFollow section under the cases),
  `docs/index.html` (menu item, dot, stylesheet), `docs/data/feeds.js`, `scripts/build_feeds.py`, `README.md`.

## For integration

- **Split page.** `app-circuits.js` belongs to stream 4, so the split hook is in `app.js`: after the split route draws,
  `LexFollow.watchSplit(id)` waits for `.sp-detail .sp-row-top` and puts the box after it. Whichever of streams 3 and 4
  merges second can replace that with one line at the end of `viewSplit`:
  `window.LexCore.follow && LexCore.follow(row, 'p', s.id, s.q)` and drop the `watchSplit` call in `app.js`.
- **Daily run.** `scotus_daily.py` runs `build_feeds.py`, which now rebuilds the digest too, but its list of files to
  commit doesn't include `docs/data/follow`. Add it there (not changed here: the file isn't this stream's).
- `build_feeds.py`, run today, would also refresh about 46 author feeds that are stale on main; those were left alone so
  this PR shows only this stream's changes.
- U.S. Code sections (`#/code/...`) have no follow button; only the major federal statutes do.
- The case page's follow box still shows Supreme Court changes only; courts of appeals news shows on `#/following`.

## Checked

- `node --check` on every changed JS file; every digest key sits in the shard the browser computes.
- jsdom run of `LexFollow`: follow and unfollow a doctrine, the box text, the visit notice and its count and dot,
  shadow baselines for followed cases, courts of appeals news, statute and split changes (including petitions and
  "agreed to hear"), "Mark these as seen", the saved-search feed links and the split watcher.
- Every `docs/feeds/*.xml` parses.
- Not checked: a real browser at 1200 px and 360 px. This environment has no browser to run (downloading one is
  blocked), so the layout of the box, the notice and `#/following`, light and dark, still needs a look.
