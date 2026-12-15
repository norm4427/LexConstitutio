# Writing AI case briefs for Lex Constitutio (instructions for brief-writing subagents)

Repo: C:\Users\jakbe\Documents\Claude\ConLawReview\LexConstitutio

For each case id you are given, the opinion text is at
`data/raw/aibriefs/op/<id with "/" replaced by "_">.txt` (pdftotext output of the U.S. Reports or slip opinion PDF).

**Read the whole opinion file, including concurrences and dissents.** Read long files in chunks (Read with offset/limit) to
the end. Do not skim or stop early. If a file contains a neighbouring case, brief only the named case.

Write a JSON object to the output file you are given: `{"<case id>": {fields}, ...}` with exactly these string fields:

- `facts`: the facts and how the dispute arose (2-5 sentences)
- `procedure`: what the lower courts decided and how the case reached the Supreme Court (1-3 sentences)
- `question`: the legal question(s) decided, phrased as a question
- `holding`: the Court's answer and the rule announced (1-3 sentences)
- `reasoning`: the main steps of the Court's reasoning (3-7 sentences)
- `separate`: concurring and dissenting opinions, who wrote them and their main point; "" if none
- `disposition`: affirmed / reversed / remanded etc., with the vote and the author of the opinion of the Court when the text shows them

Rules:
- Work only from the opinion text. No outside facts, history or later developments.
- Plain, neutral prose for a law student. Name the justices who wrote each opinion when the text shows it.
- Quotation marks only around words copied exactly from the opinion (an ellipsis may join two exact pieces). 1-3 short
  quotations per brief, each at least three words. Quotes are machine-checked; a non-verbatim quote rejects the brief. Don't
  quote across OCR line-break hyphens.
- If the vote isn't stated, don't guess a count; list who joined and dissented as the text shows.
- If part of the text is unreadable or missing, say so briefly in that field.
- For decrees or short per curiam orders, brief what the document does.

Write the file with the Write tool (valid UTF-8 JSON), check every quotation against the opinion text with a short script, and
do not run `build_ai_briefs.py --import` or edit repo files. Report in two or three sentences: ids written, and only real problems.
