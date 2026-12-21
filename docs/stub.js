/* Enhance the static document in place. Leave its readable HTML and normal
   links intact if the app shell cannot be loaded. */
(function () {
  const hash = location.hash;
  const selectors = 'link[rel="canonical"],meta[name="description"],meta[property="og:title"],meta[property="og:url"]';
  const keep = Array.from(document.querySelectorAll(selectors), el => el.outerHTML).join('');
  fetch('/index.html', { cache: 'no-cache' }).then(r => {
    if (!r.ok) throw new Error(r.status);
    return r.text();
  }).then(html => {
    if (hash !== location.hash || !html.includes('window.lcRoute')) return;
    const shell = html.replace('<head>', () => '<head><base href="/">')
      .replace(/<title>[^<]*<\/title>/, () => document.querySelector('title').outerHTML)
      .replace(/<link rel="canonical"[^>]*>/g, '')
      .replace(/<meta name="description"[^>]*>/g, '')
      .replace(/<meta property="og:(title|description|url)"[^>]*>/g, '')
      .replace('</head>', () => keep + '</head>');
    const record = document.getElementById('stub');
    const page = record ? shell.replace(/(<main id="app"[^>]*>)[\s\S]*?(<\/main>)/,
      (_, start, end) => start + '<div id="stub" class="prose">' + record.innerHTML + '</div>' + end) : shell;
    document.open();
    document.write(page);
    document.close();
  }).catch(() => {});
})();
