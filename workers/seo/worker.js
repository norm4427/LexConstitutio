/* Lex Constitutio: real addresses for Supreme Court cases and law review articles (Cloudflare Worker "lex-seo").
   Routes: lexconstitutio.com/case/* and lexconstitutio.com/article/*.

   scripts/build_seo.py writes each page's title, description and short text into 256 small files per kind
   (/data/seo/c/<xx>.json for cases, /data/seo/a/<xx>.json for articles, picked by the FNV-1a hash of the id). For
   /case/<id>/ this Worker reads the right file, takes the app's own index.html and puts the page's title, description,
   canonical link and text into it, so search engines see a real page and readers get the app at once (no second load).
   The app reads the record from the pathname. Keep that address and resolve assets from the root.
   Anything it does not know goes to GitHub Pages unchanged. Deployed by .github/workflows/workers-deploy.yml when this
   file changes on main; do not edit it in the Cloudflare dashboard. */
const ORIGIN = 'https://lexconstitutio.com';
const KINDS = { case: 'c', article: 'a' };
const TTL = 600;   // seconds, as GitHub Pages

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
function bucket(id) {
  let h = 0x811c9dc5;
  for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return (h % 256).toString(16).padStart(2, '0');
}
const get = (path, type) => fetch(ORIGIN + path, { cf: { cacheTtl: TTL, cacheEverything: true } })
  .then(r => { if (!r.ok) throw new Error(path + ' ' + r.status); return type === 'json' ? r.json() : r.text(); });

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const m = /^\/(case|article)\/(.+?)\/?$/.exec(url.pathname);
    if (request.method !== 'GET' && request.method !== 'HEAD' || !m) return fetch(request);
    let id;
    try { id = decodeURIComponent(m[2]); } catch (e) { return fetch(request); }
    if (!/^[\w.-]+(?:\/[\w.-]+)*$/.test(id) || id.split('/').some(p => p === '.' || p === '..')) return fetch(request);
    const path = '/' + m[1] + '/' + id + '/';
    if (url.pathname !== path) return Response.redirect(ORIGIN + path + url.search, 301);

    const cache = caches.default, key = new Request(ORIGIN + url.pathname, { method: 'GET' });
    const hit = await cache.match(key);
    if (hit) return request.method === 'HEAD' ? new Response(null, hit) : hit;

    let rec, page;
    try {
      const [shard, html] = await Promise.all([get(`/data/seo/${KINDS[m[1]]}/${bucket(id)}.json`, 'json'), get('/index.html', 'text')]);
      rec = Object.hasOwn(shard, id) ? shard[id] : null; page = html;
    } catch (e) {
      // A temporary shard failure must not become a permanent GitHub Pages 404.
      return new Response(request.method === 'HEAD' ? null : 'Please try again shortly.', {
        status: 503, headers: { 'Retry-After': '120', 'Cache-Control': 'no-store' }
      });
    }
    if (!rec) return fetch(request);   // not a page the site has: GitHub Pages answers (404)

    const [title, desc, body] = rec, canon = ORIGIN + path;
    const keep = `<link rel="canonical" href="${esc(canon)}"><meta name="description" content="${esc(desc)}">`
      + `<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(desc)}"><meta property="og:url" content="${esc(canon)}">`;
    const boot = '<base href="/">';
    // replacements are functions, so a "$" in a title or description is kept as written
    page = page
      .replace('<head>', () => '<head>' + boot)
      .replace(/<link rel="canonical"[^>]*>/g, '')
      .replace(/<title>[^<]*<\/title>/, () => `<title>${esc(title)}</title>`)
      .replace(/<meta name="description"[^>]*>/, '').replace(/<meta property="og:(title|description|url)"[^>]*>/g, '')
      .replace('</head>', () => keep + '</head>')
      .replace(/(<main id="app"[^>]*>)[\s\S]*?(<\/main>)/, (_, a, b) => `${a}<div id="stub" class="prose">${body}<div class="loading"><div class="spinner"></div></div></div>${b}`);
    const res = new Response(page, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': `public, max-age=${TTL}` } });
    ctx.waitUntil(cache.put(key, res.clone()));
    return request.method === 'HEAD' ? new Response(null, res) : res;
  }
};
