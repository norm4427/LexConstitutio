# lex-seo Worker

Serves `lexconstitutio.com/case/*` and `lexconstitutio.com/article/*` (about 72,000 pages) from the small files
`scripts/build_seo.py` writes to `docs/data/seo/`, so those pages are not static files in the repo (GitHub Pages
counts files and size). See the comment at the top of `worker.js`.

Deployed by `.github/workflows/workers-deploy.yml` (wrangler, settings in `wrangler.toml`) whenever this folder changes on
main, once the repository secret `CLOUDFLARE_API_TOKEN` exists. Before that it was deployed by hand in the dashboard:
Workers & Pages > `lex-seo` > Edit code, paste `worker.js`, Deploy.
Routes (Settings > Domains & Routes, zone lexconstitutio.com): `lexconstitutio.com/case/*`, `lexconstitutio.com/article/*`.
Free plan: 100,000 requests a day; pages are cached at Cloudflare for 10 minutes. If the Worker is ever removed, run
`python scripts/build_seo.py --stubs` to bring the static pages back.
