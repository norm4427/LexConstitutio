# Duet stream: research projects and tags (branch duet/research-projects)

Storyboard, features track item 5: "research projects: tags across saved items; '+ Project' quotations in the
library/article readers too (opinion reader, outline, export, backup done)". Built in Claude Duet on 2026-12-18 for review.

## What changed
- docs/app-projects.js
  - Tags on folders, saved articles, saved searches, notes, casebooks and project quotations, stored in
    `cl-tags = {v: 1, of: {"<kind>:<id>": [tags]}}`. Highlight tags stay on the highlight (`cl-hl:<doc>`, as app-annot.js
    already does) and are shown and edited here too. Same rules as highlight tags: lower case, 30 characters, 8 per item.
  - Project page: Projects | Tags switch, "+ Tag" / "Edit tags" on every item and quotation, tag chips to narrow the
    project (`&tag=`), tags in the Markdown and HTML exports.
  - Tags page (`#/saved?tab=projects&view=tags`): everything tagged, grouped by kind, a chip per tag with counts,
    "Untagged", a filter box and a Markdown export.
  - `LexProjects.pick({rect, t, c, h})`: the "Add this quotation to" picker the readers call (choose a project or name a
    new one; duplicates refused; links kept only if they start with `#/`).
  - Backup: tags are saved and restored (merged with tags already in this browser). The restore check is stricter:
    quotations must be text with a `#/` link (a backup can no longer plant a `javascript:` link), outline must be text,
    tag keys and sizes are checked.
  - The file guards against loading twice (app-research.js and LexCore keep separate script caches).
  - Export links use `location.origin + location.pathname`, so they also work off the site root.
- docs/app-annot.js (library reader): "+ Project" in the selection bar and in a highlight's bar. The link opens the
  chapter at the paragraph (`?p=`, which paraJump in app.js already reads).
- docs/app.js (PDF reader, the article reader): selecting text on a page shows a small bar with "Copy quote" and
  "+ Project". The citation is the article's plain cite when the PDF is a known article's (`pdf` or `oa`), the case
  name and cite for a Court PDF, else the reader's title; it adds "PDF p. N". The link carries `&pg=N`, and the reader
  now opens at that page.
- docs/styles-research.css: picker, PDF selection bar, tag chips and editor.
- tests/research-projects.cjs (node, no browser): tag rules, storage, backup check. README lists it.

## Checked
- `node --check` on the three scripts; all tests/*.cjs pass.
- A jsdom run (not committed, jsdom isn't a repo dependency) drove the project page, tag editor, tag filter, Tags page,
  filter box, Markdown export, the picker (add, duplicate, new project, non-site link dropped, Esc) and the library reader:
  select text, "+ Project", choose a project; the stored quotation had the chapter cite and `#/library/book/story/3?p=1`.

## Not checked / left for the integrator
- No real browser was available in the Duet environment, so nothing was looked at in Chrome at 1200px or 360px, light or
  dark. Please check: the picker beside a selection in a book chapter and a Federalist paper (desktop and phone), the PDF
  selection bar on a law review PDF (including dark pages and inside the side-by-side pane), and the Tags page at 360px.
- The PDF bar was not run at all (PDF.js can't run in jsdom); it was reviewed by reading only.
- My list (#/saved) cards don't show tags yet; that is app-research.js, outside this stream.
- Run `sh scripts/stamp.sh` then `python3 scripts/fix_text.py` again after merging. stamp.sh was run here for docs/index.html, but its docs/data/asof.js change was left out: in a fresh clone every data file is dated today, which would misstate the "Data as of" dates.
