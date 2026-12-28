# How the site looks and reads

Read this before you change a page, a stylesheet or any words the site says about itself. `tests/style-rules.cjs` checks
the parts a script can check.

## The idea

Lex Constitutio is a reference work: people arrive with a citation, a clause or a question, and leave with a source. Pages
should look like something a law librarian would keep open all day. They should not look like a product announcement.

**Two typefaces, split by who is speaking.**

- **Lex Schoolbook** (`--serif`, a Century Schoolbook) sets the sources: opinions, statutes, the Constitution, quotations,
  abstracts, and the titles of cases, articles and books. The Supreme Court asks for a Century face in the briefs and
  opinions it prints (Rule 33), so lawyers already read this law in it.
- **Franklin** (`--sans`, Libre Franklin) sets everything the site says itself: headings for our pages, menus, labels,
  counts, summaries we or a model wrote, notes, tables and buttons.

A reader can tell the law from our description of it without a label. Keep that true: never set our words in the
Schoolbook to look grand, and never set a quotation in Franklin.

**Colour carries meaning.** The page is white and the ink is black.

| Token | Use |
| --- | --- |
| `--accent` | links, the main button, the chosen tab. Text on it is `--on-accent`, never `#fff` |
| `--visited` | titles already opened |
| `--band` | the header only |
| `--ink`, `--ink-2`, `--ink-3` | text, secondary text, small notes. Nothing lighter for words |
| `--line`, `--line-2` | rules between things; edges of controls |
| red, orange, yellow, striped red | the citator's signals (overruled, limited, questioned, in part) and nothing else |

Map and chart colours are blue and orange plus grey; add a third only if the data has a third thing to say.
The home page's doctrine tiles keep a colour for each group: Jack asked for them back.

**The home page is an exception** (Jack, December 28, 2026). He found the plain version too simple and asked for more of the
old look, so it has a tinted top with a faint grid, large counts, boxed sections with icons
and button-like links, and boxed doctrine groups, topics, articles and journals. Its styles all start with `.home`; the
lists below do not apply to those pieces, and those pieces do not spread to other pages. Keep its order: next
arguments at the Court (always there; "Nothing upcoming" when none is scheduled), On this day (one short fact), search,
counts, sections with their pages, doctrine tiles, topics, new articles, journals. He had the influential articles removed. Keep it that way,
and do not add a headline, a slogan or sentences that explain them: he had those removed. He looks at it on a phone first, so check it there before the desktop.

**Layout.** One left edge. A list is rows with a rule above each; the citation, court and date sit in the margin column
and the title beside them (`.card`), as side notes do in the Statutes at Large. Contents pages use `.ix`: a name, then
what it holds. Pairs of label and value use `.kv` or `.also-k`. On phones the margin column folds above the title.

**Controls.** 3px corners (`--r`), a 1px edge, no shadow. Only things that float over the page (menus, popovers, the
search list) have `--shadow-lg`. One filled button on a page at most, for the thing people came to do.

## Leave these out

Design:

- cards: a box, tint, shadow or big radius round each item of a list
- pills and badges for ordinary facts such as a year, a topic or a count
- small capitals with wide spacing above a heading, or any label over a heading that repeats it
- gradients, glows, blurred glass, grid or dot backgrounds, drop caps
- a thick coloured bar down the left of a note or quotation (indent it instead)
- icons or emoji beside headings or in tiles; an icon belongs only on a control people already know by it
- things that lift, grow or slide on hover, or fade in as you scroll
- an arrow at the end of a link. Keep ↗ for a link that leaves the site
- rows of large figures. Put a count in the sentence it belongs to
- a slogan, or the last words of a heading in italics or another colour
- cream paper with a rust or clay accent and a delicate serif. That was this site's old look, and it is now a stock look
- its usual replacements: near-black with one neon colour, or a mock newspaper with hairlines everywhere and no corners

Words:

- openings that sell: explore, discover, dive into, unlock, everything you need, at a glance, in one place
- praise for our own work: comprehensive, powerful, curated, seamless, robust, essential
- "not just X but Y", a question answered in the next sentence, three adjectives in a row, a last line that sums up
- dashes used for drama, exclamation marks, "Oops", "Sorry", "hiccup"

Say what the page holds, how much of it, where it came from and what it leaves out, in that order. A link says where it
goes. An error says what did not load and what to do next.

## Do not change for looks

Quotations, opinion and statute text, citations, case names and article titles stay exactly as the source has them. Labels
that say a passage was written or checked by a model stay where they are, beside the passage. The citator's colours and
marks keep their meanings. Print styles are in `docs/styles-print.css`.

## Before you finish

Look at the page at 390 and 1280 pixels wide, light and dark, and ask whether you could tell which site it is with the
name covered. Text needs 4.5 to 1 contrast (3 to 1 when large). Keep the focus outline. Then run
`node tests/style-rules.cjs`.

Where the lists came from, with licences, is in `PLANS/duet-redesign.md`. Fonts and their licences are in
`docs/fonts/README.txt`.
