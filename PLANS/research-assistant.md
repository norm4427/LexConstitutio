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
