/* Loader for the static pages that give cases and doctrines real URLs (scripts/build_seo.py writes them).
   The page carries its own title, description and canonical link for search engines; this script moves the address to
   the matching #/ route at the site root and loads the app in place, keeping its description and canonical link
   until the reader goes to another page. */
(function () {
  var me = document.currentScript, route = (me && me.getAttribute('data-route')) || '#/';
  var hash = /^#\//.test(location.hash) ? location.hash : route;
  var keep = [];
  ['link[rel="canonical"]', 'meta[name="description"]', 'meta[property="og:title"]', 'meta[property="og:url"]'].forEach(function (s) {
    var el = document.querySelector(s); if (el) keep.push(el.outerHTML);
  });
  try { history.replaceState(null, '', '/' + hash); } catch (e) { location.replace('/' + hash); return; }
  fetch('/index.html', { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (h) {
    h = h.replace(/<meta name="description"[^>]*>/, '').replace(/<meta property="og:(title|description|url)"[^>]*>/g, '')
      .replace('</head>', keep.join('') + '<script>addEventListener("hashchange",function f(){removeEventListener("hashchange",f);var c=document.querySelector(\'link[rel="canonical"]\');if(c)c.remove();},{once:true});</script></head>');
    document.open(); document.write(h); document.close();
  }).catch(function () { location.replace('/' + hash); });
})();
