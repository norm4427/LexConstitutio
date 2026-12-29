# lex-mcp Worker: the Lex Constitutio MCP server

A read-only [Model Context Protocol](https://modelcontextprotocol.io) server at `https://lexconstitutio.com/mcp`, so
people can use the site from inside Claude, ChatGPT, Cursor and other AI apps. The app calls its tools; the Worker
answers from the site's own public data files, fetched from `lexconstitutio.com/data/` and cached at Cloudflare. It
writes nothing, has no accounts and needs no sign-in. Notes: [PLANS/duet-mcp-server.md](../../PLANS/duet-mcp-server.md).

## Tools

| Tool | What it returns | Data |
| --- | --- | --- |
| `search_cases` | Supreme Court cases by name words, U.S. Reports citation or docket number, most cited first; year range | `data/mcp/` (`scripts/build_mcp_data.py`) |
| `get_case` | name, citation, dates, docket, question, summary, holding, links, citator flag, what overruled it or what it overruled, citing counts, doctrine pages | `data/case/`, `data/citator/`, `citator-flags.js`, `overruled.js`, `data/case-doctrines/` |
| `get_citing_decisions` | later decisions citing a case, with date, treatment confidence, depth and available excerpts. Filter by treatment or opinion type | `data/citator/`, `data/citator-parts/` |
| `check_citator_flags` | flags for up to 50 cases at once | `citator-flags.js` |
| `list_doctrines`, `get_doctrine` | doctrine pages, their leading and other cases, related articles (title, citation, link) | `doctrines-index.js`, `data/doctrine-lists/` |
| `find_scholarship_on_case` | law review articles citing a case (title, citation, link) | `data/ft/`, `data/seo/a/` |
| `get_constitution_text` | the Constitution's text by clause id, label ("Fourteenth Amendment") or words | `data/mcp/constitution.json` |

Articles are only named and linked, never quoted or summarised, because many are in copyright. Doctrine sides (camps)
are left out while they are drafts. Oyez summaries are labelled CC BY-NC 4.0.

In `get_citing_decisions`, `opinion` accepts `any`, `court` (including pluralities), `concurrence`, `dissent`,
`separate_only` and `unknown`. A mixed writing matches both separate opinion filters. `cited_in` is a list of the
opinions containing the citation. The locator cannot assign an excerpt to a particular author. A missing location
means unknown. `matching` is calculated over `listed` records. Look at `list_truncated` before using totals.
A treatment signal is a lead to check against the opinion. Verified partial and full overrulings remain distinct.

## Deploy (PC)

1. Merge the PR and let GitHub Pages publish it: the Worker reads `docs/data/mcp/`, so that folder must be live first.
   Check `https://lexconstitutio.com/data/mcp/meta.json` opens.
2. Deploy the Worker, one of:
   - **Automatic:** if the repository secret `CLOUDFLARE_API_TOKEN` exists, the "Deploy Workers" workflow deploys every
     folder in `workers/` when it changes on main, this one included. Check Actions > Deploy Workers.
   - **From the PC:** `cd workers/mcp`, then `npx wrangler@4 login` (first time only; it opens the Cloudflare sign-in in
     the browser), then `npx wrangler@4 deploy`. `wrangler.toml` sets the name `lex-mcp`, the account and the routes
     `lexconstitutio.com/mcp` and `lexconstitutio.com/mcp/*`.
   - **Dashboard only:** Workers & Pages > Create > Worker named `lex-mcp`, Edit code, paste `worker.js`, Deploy, then
     Settings > Domains & Routes > Add route `lexconstitutio.com/mcp` and `lexconstitutio.com/mcp/*` (zone
     lexconstitutio.com). The rate limit binding can only be added from `wrangler.toml`; without it the Worker limits
     each Cloudflare isolate in memory instead, which is looser.
3. Check it:
   ```
   curl -s -X POST https://lexconstitutio.com/mcp -H "Content-Type: application/json" -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}"
   npx @modelcontextprotocol/inspector --cli https://lexconstitutio.com/mcp --transport http --method tools/call --tool-name search_cases --tool-arg query=marbury
   ```
   Opening `https://lexconstitutio.com/mcp` in a browser shows a short page saying how to connect.

If `wrangler deploy` refuses the `[[ratelimits]]` block, delete it from `wrangler.toml` and deploy again.

## Cost and limits

- Free plan: 100,000 Worker requests a day, shared with the `lex-seo` Worker. Each tool call is one request plus a few
  cached reads of small data files.
- The free plan allows 10 ms of CPU per request. The Worker reads only small files (a few hundred KB at most on a cold
  start, less after) and keeps them in memory between requests. If the dashboard shows "exceeded CPU" errors (1102),
  lower the list sizes in `worker.js` or move to Workers Paid ($5 a month, 30 s of CPU).
- 60 requests a minute per IP address, bodies up to 64 KB, batches up to 10 calls, lists up to 20 rows.

## Keeping the data current

`python scripts/build_mcp_data.py` rebuilds `docs/data/mcp/` (case search and the Constitution's text) from
`docs/data/caseindex.js` and `docs/data/constitution.js`. `scripts/scotus_daily.py` runs it whenever it rebuilds
`caseindex.js`. Everything else the Worker reads is the site's own data, so it is current as soon as Pages is.

If the tools' data formats change (for example `data/case/<xx>.js` or `data/citator/<year>.js`), run
`node tests/mcp-worker.mjs`: it runs every tool against the real files in `docs/data`.

## How people connect

The address is `https://lexconstitutio.com/mcp` (remote MCP server, Streamable HTTP, no authentication).

- **Claude (web, desktop, mobile):** Settings > Connectors > Add custom connector, name `Lex Constitutio`, URL above.
  Then turn it on in a chat from the tools menu.
- **Claude Code:** `claude mcp add --transport http lex-constitutio https://lexconstitutio.com/mcp`
- **ChatGPT:** with developer mode on (Settings > Apps & Connectors > Advanced), create a connector with the URL above
  and no authentication. Menus change often; ChatGPT's help pages have the current steps.
- **Cursor, Windsurf and others:** add to the app's MCP settings file
  `{"mcpServers": {"lex-constitutio": {"url": "https://lexconstitutio.com/mcp"}}}`
- **VS Code:** `.vscode/mcp.json`: `{"servers": {"lex-constitutio": {"type": "http", "url": "https://lexconstitutio.com/mcp"}}}`
