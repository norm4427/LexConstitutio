# lex-seo Worker

Serves `lexconstitutio.com/case/*` and `lexconstitutio.com/article/*` (about 72,000 pages) from the small files
`scripts/build_seo.py` writes to `docs/data/seo/`, so those pages are not static files in the repo (GitHub Pages
counts files and size). See the comment at the top of `worker.js`.

Deploy the matching site shell first. The Worker needs the pathname router in `docs/index.html` and `docs/app.js`.

Deployed by `.github/workflows/workers-deploy.yml` (wrangler, settings in `wrangler.toml`) whenever this folder changes on
main, once the repository secret `CLOUDFLARE_API_TOKEN` exists. Before that it was deployed by hand in the dashboard:
Workers & Pages > `lex-seo` > Edit code, paste `worker.js`, Deploy.
Routes (Settings > Domains & Routes, zone lexconstitutio.com): `lexconstitutio.com/case/*`, `lexconstitutio.com/article/*`.
Free plan: 100,000 requests a day; pages are cached at Cloudflare for 10 minutes. If the Worker is ever removed, run
`python scripts/build_seo.py --stubs` to bring the static pages back.

## Indexing checks

Run `python scripts/build_seo.py` from the repository root after changing article, case, doctrine or statute data.
Include the regenerated `docs/browse/` directory along with the sitemaps, static records and data shards.
Run `python -m unittest discover -s tests -p test_published_index.py` to check directory reachability, shard selection, uniqueness and canonical URLs.

After Pages and the Worker have both deployed and caches have expired, check these paths in a browser and Search Console's live URL test.

- `/` and `/browse/`
- `/case/1965/759/` and `/article/jlc-14-259/`
- `/doctrines/judicial-review/` and `/statutes/s1981/`

Check for a final 200, a single matching canonical, visible record text and a stable path after JavaScript loads.
A slashless record may redirect once. An unknown ID should return 404. If a known record returns 503, check the upstream shell and shard before requesting a recrawl.
Verify the sitemap index at https://lexconstitutio.com/sitemap.xml in Search Console.
Review the affected URLs individually before validating redirect and duplicate groups. Keep intentional redirects for old links.

## Baseline

The December 20, 2026 Search Console export covers all known pages. Its last populated row is December 17.
Google reported 163 indexed and 184 excluded, including 170 crawled but unindexed, 13 redirects and one duplicate without a selected canonical.
The export contains no URL examples. These counts cannot establish which templates were affected or whether the redirects were intentional.
Compare later reports with this baseline after Google has recrawled the updated pages.
