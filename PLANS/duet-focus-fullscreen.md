# Duet: focus mode takes the whole screen in the side-by-side view

Asked by Jack (Dec 23 2026): an amicus brief opens side by side, which is good, but choosing Focus there focused only the
right-hand side. It should focus the whole screen and go full screen.

## Cause
Each side of the side-by-side view is the site in a frame (app-split.js). Focus mode (app-focus.js) runs inside that frame,
so it could only hide things inside that side.

## Change
- app-split.js: `LexSplit.focusFrame(win, on, keep)`. On: the side holding that frame becomes `position: fixed; inset: 0`
  over everything (class `fx`, body class `ws-fx`), its tab bar, the other side, the divider and the site header are hidden,
  and the page asks the browser for full screen. Off: classes come off and full screen is left. Nothing moves in the DOM,
  so neither frame reloads and both sides come back where they were.
- The browser's own way out of full screen (Esc, F11) also leaves focus mode (fullscreenchange).
- A link followed inside the focused text turns focus off and back on for the next view; `keep` holds the full screen
  6.5 s so it isn't dropped in between (full screen can only be asked for on a click).
- app-focus.js: calls focusFrame on enter and exit when it runs in a side; the notes panel's default (open on wide
  screens) now judges by the window, not the narrow side.
- styles.css: three rules for `ws-fx`.
- Focus mode on a page that isn't side by side is unchanged (no full screen). Phones never split (under 900px).

## Checks
tests/focus-split.cjs (Playwright): side by side at 1400×900, Focus in the right side fills the window, hides the bars,
goes full screen, × and leaving full screen both bring the two sides back at the same widths; single page at 1400 and 390
wide still works as before; no script errors. Passed locally in headless Chromium 158; fails on main.
