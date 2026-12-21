# MCP server (Duet stream, branch duet/mcp-server)

Jack asked on Dec 21, 2026 to start an MCP server: a first, read-only server so people's AI apps can use the site,
hosted as a Cloudflare Worker next to the site.

## What changed
- `workers/mcp/worker.js` (new, Worker `lex-mcp`): an MCP server at `https://lexconstitutio.com/mcp`. Streamable HTTP
  transport, stateless, JSON responses (no SSE), protocol versions 2024-11-05 to 2025-11-25. Eight read-only tools:
  `search_cases`, `get_case`, `get_citing_decisions`, `check_citator_flags`, `list_doctrines`, `get_doctrine`,
  `find_scholarship_on_case`, `get_constitution_text`. Every tool carries `readOnlyHint`. A GET from a browser shows a
  short "how to connect" page; a GET for an event stream gets 405, as the spec allows.
- It reads the site's existing small files over HTTPS from lexconstitutio.com (`data/case/`, `data/citator/`,
  `citator-flags.js`, `overruled.js`, `data/case-doctrines/`, `doctrines-index.js`, `data/doctrine-lists/`, `data/ft/`,
  `data/seo/a/`), cached at Cloudflare for an hour and in memory per isolate. Nothing new is written for those.
- `scripts/build_mcp_data.py` (new): writes `docs/data/mcp/` (about 4.2 MB, 248 files): case search terms in 128
  hashed files, rows of [id, year, name, citation] in impact order (250 per file), years for year-limited searches, the
  Constitution's text without the commentary (56 KB), and meta.json. The search can't use `caseindex.js` directly:
  decoding and parsing its 2.8 MB takes about 20 ms of CPU, over the free plan's 10 ms a request.
- `scripts/scotus_daily.py`: runs build_mcp_data.py after build_case_index.py and commits `docs/data/mcp`.
- `workers/mcp/wrangler.toml`: name, account, routes `lexconstitutio.com/mcp` and `/mcp/*`, a rate limit binding (60
  requests a minute per IP) and logs. The existing "Deploy Workers" workflow picks the folder up.
- `workers/mcp/README.md`: tools, deploy steps for the PC, limits, and how users add the server in Claude, Claude Code,
  ChatGPT, Cursor and VS Code.
- `tests/mcp-worker.mjs` (new): 16 tests running every tool against the real files in docs/data, plus protocol errors,
  batches, body size, CORS, HTTP methods and the rate limit. `node tests/mcp-worker.mjs`.
- README: one line for build_mcp_data.py.

## Choices
- Read-only, no accounts, no keys. The data is the site's public data.
- Law review articles are link-only: title, citation (journal, volume, page, year) and the site's article page. No
  abstracts or text, even where the site shows an abstract.
- Doctrine sides (camps) are left out: they stay drafts until Jack approves them (data/doctrine_camps_draft.json).
- Oyez's question and summary are labelled "Oyez (CC BY-NC 4.0)"; the holding "supremecourt.gov".
- Citator flags say which come from the verified overruled list and which are computed from opinions' words.
- Routes on the existing zone (lexconstitutio.com/mcp) rather than a new subdomain: the same kind of route lex-seo
  already uses, so the deploy token needs no DNS rights.
- List sizes are capped (20 cases, 8 articles, 50 flags) to keep each request within the free plan's CPU time. Measured
  in Node on a cold isolate: the largest call reads about 1.2 MB of data files; default calls 0.3 to 0.6 MB.

## Tested (cloud)
- `node tests/mcp-worker.mjs`: 16 of 16 pass against the real data.
- The official MCP TypeScript SDK client (1.32.3, Streamable HTTP transport) connected, listed the tools, called five,
  got a tool error for a bad id, and pinged, against the Worker served from Node.
- MCP Inspector CLI (`@modelcontextprotocol/inspector --cli ... --transport http`) called `check_citator_flags`.
- `wrangler dev --local` (wrangler 4.176.1, the real workerd runtime) with the data served from a local copy of docs/:
  the SDK client run passed, and the rate limit binding returned 429 from the 61st request in a minute.

## Not tested
- Not deployed: no access to the Cloudflare account from the cloud. The routes, the rate limit binding on the real
  account and the deploy token's rights are unchecked.
- Real CPU time on Cloudflare is unmeasured (local runs don't report it). If the dashboard shows error 1102, lower the
  list caps or move to Workers Paid.
- Not tried in the Claude, ChatGPT or Cursor apps themselves (they need a public address).
- lexconstitutio.com was not reachable from the cloud, so tests read the repository's docs/ files, not the live site.

## For Claude Code at integration
1. Review and merge; run `sh scripts/stamp.sh` and `python scripts/fix_text.py` as usual (neither touches the new files).
2. After Pages publishes, check `https://lexconstitutio.com/data/mcp/meta.json`, then deploy the Worker (README steps).
3. Check with the Inspector CLI command in `workers/mcp/README.md`, then add the address in Claude as a custom connector
   and try a question such as "Is Lochner v. New York still good law?".
4. Optional, not done: a "Use Lex Constitutio in your AI app" note on the site's About or Help page.
