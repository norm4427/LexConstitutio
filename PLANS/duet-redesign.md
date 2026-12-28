# Redesign: take the stock AI look and wording out of the site

Asked for on December 28, 2026: redesign the site so it does not look AI-made, drop stock phrases and design habits, use
public design guides, and check the result against known stereotypes. Rules for later work are in `ops/DESIGN.md`;
`tests/style-rules.cjs` checks what a script can.

## Guides read

Read as reference text only. No script from any of them was run, nothing was installed and no wording was copied.

| Guide | Licence | Used for |
| --- | --- | --- |
| impeccable, Paul Bakaus (github.com/pbakaus/impeccable) | Apache 2.0 | list of design anti-patterns |
| 60 signs of AI slop (supercharge.design) | article | second list to check against |
| LLM UI smells (yage.ai) | article | the warning that avoiding one stock look lands you in the next; audit as a separate step |
| humanizer, blader (github.com/blader/humanizer) | MIT | writing patterns, from Wikipedia's "Signs of AI writing" |
| anti-AI-slop notes, referodesign/refero_skill | not stated | cross-check only |
| ux-skill ban list, Laith0003 | not stated | cross-check only |
| Typography for court opinions, Matthew Butterick (practicaltypography.com) | article | how legal text is set |
| Supreme Court Rule 33 (law.cornell.edu) | public domain | Century family for the Court's printed papers |

## What the old pages had

Cream page, rust accent, italic Newsreader and Inter; a hero with an eyebrow, a gradient grid and its last words in rust
italics; glyphs in tinted tiles; every list item in a rounded, shadowed card; pills for years, topics and counts; spaced
capital labels; an arrow after most links; gradient covers; hover lifts; coloured bars down the left of notes.

Counted by script on the same 38 pages at 1280 pixels, light:

| | Before | After |
| --- | ---: | ---: |
| Boxes with corners of 8px or more | 1,875 | 0 |
| Pills and round marks | 1,844 | 325 (304 are the vote dots on a justice's page) |
| Spaced capital labels | 944 | 0 |
| Links ending in an arrow | 503 | 4 (the ends of a chart scale) |
| Left accent bars | 375 | 0 |
| Shadows | 389 | 95 (menus and the search list; mostly invisible until opened) |
| Text under 12px | 1,626 | 114 (chart labels) |
| Text below 4.5 to 1 contrast | 79 | 33 (25 rating stars, whose number is printed beside them, and 8 heat-table cells, since fixed) |
| Height of the home page | 9,720px | 3,207px |
| CSS and font bytes, all 38 pages | 5.4 MB | 2.5 MB |

Reading the interface text found few stock phrases outside the home page, Learning and error messages. Those are
rewritten. "Essential" books and cases are now "recommended" and "leading". No quotation, opinion, statute, citation, case
name, article title or data file was changed, and every label that says a model wrote or checked something is still there.

## The direction

A reference work. Century Schoolbook sets the sources' own words and titles; Libre Franklin sets what the site says. White
page, black ink, one blue for links, violet once visited; red, orange and yellow stay with the citator. Rows with a margin
column instead of cards. Considered and dropped: a cream-and-serif editorial page (the old look), a mock newspaper, a dark
page with a bright accent. All three are on the lists.

## Checked

- 115 pages in light and dark or light alone, at 390 and 1280 pixels, plus menus, the search list, the Companion, keyboard
  focus and print. No page scrolls sideways and none throws a script error.
- `sh scripts/run_tests.sh`: everything that runs without a local browser or PyMuPDF passes; those run on the pull request.

## Also fixed

- `docs/styles-print.css` was no longer linked from `docs/index.html`, so printed pages kept their buttons and tabs. It is
  linked again.
- Two layout fixes from #512 and #511 are carried into the new rules, so either order of merging works by keeping this
  branch's side of a stylesheet conflict. #511's rename of `.cit-note` to `.issue-note` still has to come across.

## Not sure about

- The dark blue header band. It gives the white page an edge, but it is the most conventional part of the design.
- "Recommended books" for the shorter list. The list itself has not changed.
- Course outlines keep covers, now one plain colour, and the course page no longer repeats the cover above its title.
- The new icon is a white Schoolbook L on the header blue, in place of the section sign.

## Steps on the PC

1. After merging, run `sh scripts/stamp.sh code` if `docs/index.html` conflicted.
2. Nothing needs rebuilding. The pages in `docs/browse/` pick up the new `docs/browse.css` by themselves.
