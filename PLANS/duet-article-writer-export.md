# Duet stream: article writer, step 3 (branch duet/article-writer-export, on duet/article-writer-cites)

Step 3 of the article writer Jack asked for on 2026-12-21: "once you were finished, there would be the option to export to
PDF in the format that law schools use", with a Word export as its companion (the mockup's build notes).

## What changed
- docs/app-writer-export.js (new): the Export view, beside Write and Check.
  - Settings kept with the draft (st.exp): cover page with abstract and table of contents, anonymous review (name left
    off), the author's name and its starred note, the abstract; a word count with and without footnotes; a warning when
    citations still have a blank first page.
  - Format: the Note manuscript the mockup followed (Texas Law Review and Virginia Law Review Note rules): US Letter,
    1-inch margins, Times 12 pt double-spaced, first-line indents, centered bold part headings, bold italic subheadings,
    single-spaced indented block quotes, Times 10 pt single-spaced footnotes at the foot of each page under a 2-inch rule,
    page numbers bottom right, the title in capitals ("v." kept lower case) at the top of page 1.
  - PDF: its own layout (pure, `layout()`): line breaking with justified lines, superscript references, small caps; a
    body line goes on a page only with the start of each note it cites (two lines, or a shorter note whole), the rest of a
    long note runs on at the foot of the next page under a full-width rule; headings stay with the next line; the cover is
    laid out after the text so its contents have real page numbers. Drawn with pdf-lib and the standard Times fonts.
  - Preview: the same PDF drawn page by page with the site's PDF.js (vendor/pdfjs).
  - Word: WordprocessingML written here, zipped (stored): Word footnotes (Word places them as the author edits), styles
    for the text, headings (outline levels 1 and 2), block quotes, the abstract, footnote text and references, a footer page
    number (the cover unnumbered, the text from 1), and a contents field Word fills in when it updates fields (it lists
    the headings until then).
- docs/vendor/pdf-lib/pdf-lib.min.js (pdf-lib 1.17.1, MIT, LICENSE.md beside it, 525 KB, loaded only when the Export view
  opens).
- docs/app-writer.js loads app-writer-export.js with the check. docs/styles-writer.css: the Export view.
- tests/article-writer-export.cjs (node, with the vendored pdf-lib): every note starts on its page, text stays above the
  notes, notes stay on the page, no heading ends a page, a 700-word note runs on, the contents, the cover's starred note,
  characters the PDF fonts can't draw, the Word parts (footnote count, the starred note first, the contents field) and the
  zip (CRC and central directory).

## Checked
- A sample with 20 notes, a 700-word note, a heading, a block quote and a list was made into a PDF in node and rendered
  with Poppler (pdftoppm): text, footnote placement, continued note, contents with leaders and page numbers, cover note
  all looked right after one fix (the first line of each paragraph was squeezed). The Word file was converted with
  LibreOffice: footnotes numbered from 1 in the text with the starred note on the cover, body page numbers from 1,
  double-spaced text, single-spaced notes.
- jsdom run of the Export view against the site served locally: settings saved with the draft, the model taken from the
  editor (headings, bold/italic, list, block quote, the footnote reference after the quotation), both downloads produced
  (the PDF's text read back with pdftotext).

## Not checked / left for the integrator
- The in-page preview (PDF.js into canvases) can't run in jsdom; please check it in Chrome, with a long draft, on a
  phone too. Also open the Word file in Microsoft Word: it should ask to update fields (that fills the contents).
- The PDF uses the standard Times font PDF readers carry (metrically like Times New Roman) rather than an embedded
  Times New Roman. Characters outside Windows-1252 (Polish Ł, Greek) print as "?" or lose their accent in the PDF; the Word
  file keeps them. Embedding a Unicode font would fix that (about 400 KB more).
- No hyphenation; widows and orphans are not controlled beyond keeping headings with the next line.
- One format preset (the Note manuscript). Other journals' presets would be new entries in PAGE/BODY/NOTE.
