# Proofreading tools (storyboard item 29)

Small helpers used to make the proofread texts in `data/library_proofread/`. They read archive.org OCR text layers
(`iatext.py` saves an item's text from its stream view) and never change a text by themselves; every correction is a
reviewed `[old, new]` pair in `data/library_proofread/corrections/<text>.json`, or, for the short Congressional Globe
records, a hand-written text checked word by word against the scans' OCR. Method and results:
`PLANS/duet-reconstruction-text.md`.

- `bookx.py` cuts a book passage out of a djvu text, page by page, dropping running heads and footnotes (small type).
- `join.py` joins the body text into paragraphs and marks footnote numbers as `{n}` for review.
- `globex.py` cuts a passage out of a two-column Congressional Globe page and joins it into paragraphs.
- `wdiff.py` compares a text word by word with one or more other transcriptions (another scan, a later edition).
- `flag.py` lists words that are not in a vocabulary built from the library's clean texts (likely OCR errors).
- `finalize.py` applies a corrections file, takes out footnote marks and tidies spacing and quotation marks.
