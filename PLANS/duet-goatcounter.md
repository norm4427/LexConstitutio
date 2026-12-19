# GoatCounter visit counts (duet/goatcounter)

Storyboard: the parked "usage measurement" item. Jack approved GoatCounter on Dec 18 2026.

## What changed

- `docs/app-count.js` (new): loads GoatCounter's `count.js` and counts page views for the hash routes. No cookies, nothing written to localStorage. The site code lives in one place, `GOATCOUNTER_CODE` at the top of the file. While it is empty (as merged) the file does nothing: no request leaves the page and the footer line stays hidden.
- What is counted: one page view per route, with the part of the hash after `?` or `&` dropped, so `#/case/410-us-113?tab=cites` counts as `/#/case/410-us-113` and `#/search?q=...` as `/#/search` (search terms and filters are never sent). The home page counts as `/`. The count waits 0.7 s after a route change so the view's own title is sent and quick hops through several pages count only where the reader stops; a change that only touches the query is not counted again.
- What is not counted: browsers with Do Not Track or Global Privacy Control on, any host other than lexconstitutio.com and www.lexconstitutio.com (localhost, GitHub Pages previews, copies), and the side-by-side frames (`window !== window.top`, so each pane doesn't double-count).
- `docs/index.html`: the script tag after `app.js`, and a hidden footer sentence ("Visits are counted with GoatCounter, without cookies and without recording what you search for. Browsers set to Do Not Track are not counted.") that `app-count.js` shows once a site code is set. The site has no separate privacy or about page, so the footer is where this is said.
- `count.js` is loaded from GoatCounter's own host (`gc.zgo.at`) by the script, not as a tag in index.html, so `scripts/stamp.sh` doesn't add `?v=` to it.
- README: one bullet under the feature list.

## Jack's steps to switch it on

1. Open a free account at https://www.goatcounter.com/signup. Pick a code (for example `lexconstitutio`); the dashboard is then `https://<code>.goatcounter.com`.
2. In `docs/app-count.js`, set `var GOATCOUNTER_CODE = '<code>';` (lowercase letters, digits and dashes only; anything else is ignored).
3. Run `sh scripts/stamp.sh`, then `python3 scripts/fix_text.py`, commit and push.
4. Visit lexconstitutio.com in a normal window (Do Not Track off) and check the dashboard shows the visit after a minute. Optional: in GoatCounter's settings, add your own browser to "Ignore IPs" so your visits aren't counted.

## Checked

- The script's logic in Node with jsdom (count.js replaced by a stand-in that records calls): with a code set on lexconstitutio.com and www, page views went to `https://<code>.goatcounter.com/count` with `no_onload`, paths and titles as above, a query-only change wasn't re-counted, and two quick hops counted once. Empty or malformed code: no script loaded, footer hidden. localhost, a github.io preview, Do Not Track and Global Privacy Control: nothing loaded, footer shown.
- Not checked: the frame skip (jsdom won't fake `window.top`; the check is one line), and the real `count.js` against a live GoatCounter account (no account yet, and its host is unreachable from the cloud session). No headless Chrome in the cloud session, so the footer line wasn't looked at in a browser; it uses the footer's existing text style.

## Left for the integrator

- Re-run stamp after merging (this PR touches `docs/index.html` and `docs/data/asof.js` like every stream).
- Move this summary into HANDOFF.md and take "usage measurement" off ops/Storyboard.txt.
