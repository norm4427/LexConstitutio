# Plan: a free AI research assistant

Owner's request: "add an AI research assistant that operates for free, if possible". Planning only; no code written.

## What "free" can realistically mean
The site is static (GitHub Pages) with no server. Three honest kinds of free:
1. **Free to the owner and the visitor, runs entirely on the visitor's device**: retrieval over the site's own data, optionally with a small in-browser model. No keys, no accounts, no per-use bill.
2. **Free hosted tiers**: possible but they need a server-side key. A key in client-side code gets scraped and burned within days, so this needs a proxy (e.g. a Cloudflare Worker, free tier 100k requests/day) holding the key. Free LLM tiers (Gemini, Groq, Cloudflare Workers AI, OpenRouter free models) have changing quotas and terms, often allow training on inputs and forbid heavy public redistribution; one bad day of traffic exhausts them and the feature dies. Not "operates for free" reliably.
3. **Owner's local Ollama** (qwen3:8b on the owner's PC): visitors cannot reach it. Useful only for building things in advance (summaries, embeddings), never as a live backend.

## Options assessed
| Option | Free? | Phones | Quality | Verdict |
|---|---|---|---|---|
| Retrieval-only "research search" over site data (search index, AI briefs, case summaries, holdings, citator, Constitution Annotated, library texts) returning ranked cited passages | Truly free | Fast | No hallucination, exact sources | **Phase 1** |
| Retrieval + in-browser small LLM (WebLLM/WebGPU or transformers.js, 0.5-3B model, 400 MB-2 GB download) writing a short answer from retrieved passages | Free to run | Poor: WebGPU is patchy on phones, multi-hundred-MB download, slow, battery heavy; 1-3B models misquote | Fair on desktop with grounding | Optional **Phase 2**, desktop only, opt-in |
| Small embedding model in browser (e.g. MiniLM, about 25 MB quantised) for semantic search | Free | OK on most phones | Much better matching than keywords | **Phase 1b** |
| Free hosted LLM through a Worker proxy | Free until quota hits; terms may change | Good | Best of the free options | Only as a later, rate-limited, clearly optional upgrade; needs the owner to create an account and key (not done without them) |
| Local Ollama for live answers | Not reachable | n/a | n/a | Use for offline pre-computation only |

## Recommended route: grounded retrieval first, optional generation later
A **Research** page (and Companion entry) where the visitor types a question and gets: ranked cases, the holding/summary with its named source, statutes, constitution clauses and law-review articles, each linked; plus a "How the cases connect" link to the citation network. No free-text generation in Phase 1, so no invented law.

### Phase 1: grounded semantic search (about 4-6% of a week)
- Offline (owner's PC, local model/embedder, no Claude): build passage embeddings for case summaries, holdings, AI briefs, Constitution clause texts, glossary and article abstracts. About 30-60k passages x 384-dim, quantised to int8 = about 15-25 MB, sharded by corpus and lazy-loaded; keyword BM25 over the existing search index as fallback and hybrid ranking.
- In browser: embed the query with a small ONNX model via transformers.js (loaded from a CDN with a pinned version, or vendored; MIT/Apache licences credited), cosine search, show results with the source label ("Oyez holding", "AI-generated brief, checked quotes", "U.S. Reports syllabus").
- Query understanding by rules: detect case names, citations (123 U.S. 456), clause names and route directly.
- Safety: every result shows its source; never presents an answer as legal advice; shows "AI-generated" notice on briefs as now.
### Phase 2: extractive "answer" (about 2-3%)
Compose an answer from retrieved sentences only (extractive): "The Court held ... (Case, year)", ordered by authority and recency, using the citator flag so overruled cases are marked. Still no free generation; fully deterministic and checkable.
### Phase 3 (optional, owner's call): generated summaries
- Desktop opt-in, WebGPU 1-3B model, strictly prompted to paraphrase only the retrieved passages with inline [n] citations; a verifier re-checks each quoted span against the passage and drops unsupported sentences (same verbatim-check rule as AI briefs). Show a download-size warning; disabled on phones.
- Or a Worker proxy to a free hosted model: only if the owner creates the account and key themselves, with per-visitor rate limits and a kill switch; treat as best-effort.

## Accuracy and safety
- Answers must cite site sources; no source, no answer ("not found in the site's data").
- Citator flags are computed, not editorial; keep the existing disclaimers. Surface "overruled" prominently when a retrieved case is red.
- Not legal advice banner; no storing of queries (no analytics on text); no user data leaves the device in Phases 1-2.
- Terms: embeddings of our own corpus are ours; model licences (MiniLM Apache-2.0, WebLLM Apache-2.0, Qwen Apache-2.0 for small sizes) credited in the site's sources note.
- Test with a fixed set of 50 questions (landmark doctrine, name lookups, edge cases such as overruled cases) before shipping; record precision at 5.

## Costs and risks
- Phase 1 repo size +about 20 MB of index files, lazy-loaded; first query downloads about 25 MB model once (cached); show a progress note. Phone memory is fine for MiniLM-class models.
- Risk: browser model CDN/CORS and WebGPU gaps: Phase 1 falls back to keyword search if the model fails to load.
- Risk: user expectation of chatbot behaviour: label the page "Research search" with answers sourced from the site, and explain why it does not chat.

## Decision for the owner (one)
Go with Phase 1-2 (free, safe, fast) now and leave generated answers as an optional desktop-only Phase 3 (recommended), or also set up a free hosted-model proxy, which needs the owner to create an account and key and may stop working when quotas change.

## Status (Dec 5, 2026): phases 1 and 2 shipped
Owner approved Dec 5 ("tackle the research assistant in claude sub sessions"). Live at `#/ask`, reachable from the Supreme Court
menu, the header search dropdown ("Ask the research assistant"), the search results page (a pointer, stronger when the query
looks like a question) and the site map.

**What shipped**
- `scripts/build_research_index.py` → `docs/data/rs/`: 67,475 passages from 55,118 documents. Cases (26,744): the case-page
  summary blocks with the source each credits (supremecourt.gov holding, Oyez summary/ruling/question, U.S. Reports
  syllabus/headnotes) plus AI briefs' holding and reasoning (labelled). Constitution Annotated: 483 essays by paragraph plus
  the clause overviews and clause texts. Articles: 27,050 (book reviews left out) by title + real abstract, else the labelled
  local-model abstract or "argues" line. The Federalist by paragraph, the Originalist's Corner passages, statute summaries.
- Format: `meta.js` (documents and passage labels; 1.5 MB, 278 KB gzipped), 256 keyword shards (`x-*.js`, BM25 weights,
  sharded by a hash of the term; about 20 KB gzipped each) and 1,055 text shards (`t-*.js`, 64 passages each). Case names come
  from `caseindex.js` and article titles from `articles.js`, both already loaded by the site.
- `docs/app-assistant.js` + `styles-assistant.css`: query words (with a small lay-to-legal expansion table, e.g. fire →
  removal) scored against the shards; documents ranked with a lift for widely cited cases, for a case the query names (via the
  smart search's best match) and, for "is X back / still good law" questions, for recent cases. A case on the overruled list is
  flagged and the overruling case is pulled in right after it (Chevron → Loper Bright, Korematsu → Trump v. Hawaii).
- Phase 2, "What the sources say": up to five sentences quoted verbatim from the top passages, each numbered to its result,
  picked by query-word coverage × source authority (holdings and summaries > Constitution Annotated > syllabus > headnotes),
  at most two per document, near-duplicates dropped. Never quoted: questions, scholars' abstracts, AI-written text (those are
  listed with their labels and the AI tag). Below a coverage threshold it says the sources don't answer directly.
- Segmented filter (All · Cases · Commentary · Articles · Founding · Statutes), numbered results with the source label,
  highlighted words, "How this works" (sources, privacy: nothing leaves the browser, timing).
- `scripts/research_eval.py` mirrors the ranking offline; `scripts/research_questions.json` holds the 50-question test set
  (written by a Sonnet subagent from legal knowledge, not from the search). Result: a relevant source in the top five for
  45 of 50; precision at 5 is 0.29 (most questions list only 3-8 "good" keys, so this understates quality). Misses: hate
  speech, anti-commandeering ("force states"), qualified immunity, right to die, "commerce clause, how far" and
  originalism + Second Amendment (which returns articles rather than Heller/Bruen).

**Choices made where the plan left them open**
- Keyword (BM25) retrieval instead of embeddings for now: the pip install the embedding build needs was refused by the
  session's permission check (decision logged in DECISIONS.md). If approved, use bge-small-en-v1.5 (quantised ONNX, 384
  dimensions; better retrieval than MiniLM for a similar size), vectors built offline with onnxruntime on the CPU and
  reduced by PCA to 128-192 dimensions int8 (about 8-13 MB, sharded), queries embedded in the browser with transformers.js,
  fused with the keyword ranking (reciprocal rank); keyword stays the instant default and the phone default.
- `.js` shards (`window.RSX` / `window.RST`), not binary files, to keep the site's data convention and GitHub Pages gzip.
- Route `#/ask`, page name "Research assistant", in the Supreme Court menu rather than a new top-level header item.

**Measured (headless Edge, local server)**: first question downloads 26 index files, about 560 KB gzipped (meta 278 KB, the
query's keyword shards, text for the 20 results shown); later questions only their new shards. Ranking takes 170-300 ms on
the desktop and the full answer 200-360 ms; expect roughly 3-4× on a mid-range phone. Layout checked at 375 px (in a frame;
headless Edge won't size below 500 px) and desktop, light and dark. The built-in preview pane could not be opened (it needs
approval at the computer over Remote Control), so checks used headless Edge against `scripts/serve.ps1`.

**Left for phase 3 (owner's call, plan above)**
- Semantic layer (DECISIONS.md), then the optional desktop-only WebGPU summary with the verbatim verifier, or a Worker proxy
  only if the owner creates the account and key.
- A Companion entry; glossary (Wex) and the rest of the library texts (Story, Blackstone, Farrand) as passages; citator
  "negative treatment" flags beyond the overruled list; Constitution Annotated text stops at 2022 (newer law comes only from
  case summaries).

## Update (Dec 5, later): matching by meaning shipped
Owner allowed the install ("Yes, allow it"). `pip install onnxruntime tokenizers numpy`; model bge-small-en-v1.5 (BAAI, MIT),
quantised ONNX from Xenova at a pinned revision, vendored in `docs/vendor/models/bge-small-en-v1.5/` (34 MB, NOTICE.txt) so the
offline build and the browser run the identical file.
- `scripts/build_research_vectors.py --embed` embeds all 67,475 passages (title + text, 256 tokens, CLS pooling) on the CPU with
  8 threads (about 150-200 passages a second, 7-8 minutes; resumable cache in `data/raw/research/`, restarted automatically when
  the index changes). `--pack`: PCA to 128 dimensions, int8 with a per-dimension scale, 9 files `rs/v-*.bin` (8.6 MB) and
  `rs/vec.js` (mean, projection, scales; 470 KB). 128 dimensions scored the same as 192 and 384 on the test set.
- Browser: "Words / Words + meaning" switch under the question box (meaning on by default at 900 px and wider unless the browser
  asks to save data, off on phones; the choice is remembered). Words-only results appear at once; with meaning on, the model
  (Transformers.js 2.17.2 from jsDelivr, model from the site) embeds the question, the 300 closest passages are found by a
  dot product over the int8 vectors, and documents are re-ranked by keyword score (scaled to the best) + 0.7 × meaning score.
  The quoted answer stays verbatim: a sentence needs half the question's weighted words, or must be the holding/summary or
  Constitution Annotated text of a document that is close in meaning. Sentence-level similarity was tried and dropped: the model
  rated an 1882 headnote ("I propose to give my house…") above Kelo's holding for "take my house".
- Other fixes from this round: recent cases have no citation-impact score (the data stops about 2020), so Dobbs, Loper Bright and
  other 2018+ cases now get an above-median default instead of none; the case-name boost needs a distinctive word ("Marbury",
  not "house"); a well-known case named as a phrase ("Citizens United ruling") counts as the case asked about when the smart
  search finds none, and other sources are then quoted only where they name it; more lay words (poor → indigent, arrested →
  custodial interrogation, executed → capital, child/sixteen → juvenile).
- Test set now 60 questions (10 paraphrased ones added, worded unlike the sources): ordinary questions 45 of 50 with or without
  meaning; paraphrased 7 of 10 with meaning, 5-6 of 10 without. Precision at 5: 0.29 with meaning, 0.26 without.
- Measured in headless Edge against the local server: a cold first question with meaning on (browser start, page, index, vectors,
  model and runtime) finished in about 3 seconds of wall time on this desktop; the meaning step itself adds well under a second
  once loaded. On a real connection the one-time download (about 50 MB with the runtime) dominates, which is why phones default to
  words only. Still misses: "Do I have to answer police questions after I'm arrested?" (Miranda), the juvenile death penalty
  (Roper), "free lawyer" (Gideon).
