"""docs/app-first.js: draws the home page, a case or an article before app.js is there.

app.js (170 KB gzipped) and the scripts it works with take seconds on a slow phone, while the first view of these three pages
needs only its markup and one small data file. docs/index.html loads this small script first, and the others once it has drawn.
The markup is written in one place, docs/app.js: this script copies the parts of app.js and app-research.js that stand between
the lines
    // first view: copy
    // first view: end
and adds what draws them (AFTER below). app.js then finds its own markup on the screen and leaves it there (put()). A part that is
copied may use only what is in another copied part; tests/first-view.cjs draws the three pages with it.
Run by scripts/stamp.sh; by hand, from the repo root:
    python scripts/build_first.py
"""
import re

SOURCES, OUT = ['docs/app-research.js', 'docs/app.js'], 'docs/app-first.js'
PART = re.compile(r'^ *// first view: copy\n(.*?)^ *// first view: end\n', re.S | re.M)

BEFORE = '''/* The first view of the home page, a case and an article, drawn while the other scripts load. Made by scripts/build_first.py
   from the "first view" parts of app.js and app-research.js: change those, not this file. */
(function () {
  'use strict';
  const app = document.getElementById('app'), preview = window.ARTICLE_PREVIEW;
  if (!app || !preview) return window.lcRest();
'''

AFTER = '''
  /* ------------------------------------------------------------ drawing, and handing over to app.js */
  const own = window.lcOwn;   // the case's or article's small file, which index.html asked for
  let over = false;
  const F = window.LexFirst = {
    html: null, route: null, pressed: null,
    // app.js takes over: is what the address asks for on the screen?
    stop() {
      over = true;
      removeEventListener('hashchange', moved);
      document.removeEventListener('click', press, true);
      return F.html != null && F.route === window.lcRoute();
    }
  };
  function draw() {
    if (over || F.html != null) return;
    const r = window.lcFirstPage();
    try {
      let html = null;
      if (r && r.kind === 'home') html = homeHtml(recentItems());
      else if (r) {
        const D = window[(r.kind === 'case' ? 'CASE_S_' : 'ART_S_') + caseShard(r.id)], x = D && D[r.id];
        if (!D && own && !own.done) return;   // its load event comes here again
        if (x && r.kind === 'article') html = articleHtml(shardArticle(x), true, []);
        else if (x && x.dec) html = casePreviewHtml(r.id, x, r.tab);
      }
      if (html != null) { app.innerHTML = html; F.html = html; F.route = window.lcRoute(); }
    } catch (e) { /* app.js draws it */ }
    window.lcRest();
  }
  // a link followed before app.js is there: say that the page is coming
  function moved() {
    F.html = null; over = true;
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    scrollTo(0, 0);
    window.lcRest();
  }
  // the last button pressed: app.js presses it again once it can answer
  function press(e) { const b = e.target.closest('#app button, .topbar button'); F.pressed = b && b.type !== 'submit' ? b : null; }
  addEventListener('hashchange', moved);
  document.addEventListener('click', press, true);
  if (own) for (const t of ['load', 'error']) own.addEventListener(t, draw);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', draw); else draw();
})();
'''


def main():
    parts = []
    for f in SOURCES:
        s = open(f, encoding='utf-8', newline='').read().replace('\r\n', '\n')
        found = PART.findall(s)
        if not found or len(found) != s.count('// first view: copy') or len(found) != s.count('// first view: end'):
            raise SystemExit(f'{f}: the "first view" lines are not in pairs')
        parts += found
    js = BEFORE + ''.join(parts) + AFTER
    try:
        old = open(OUT, encoding='utf-8', newline='').read()
    except FileNotFoundError:
        old = None
    if js != old:
        open(OUT, 'w', encoding='utf-8', newline='').write(js)
    print(f'first view: {len(parts)} parts, {len(js.encode()) // 1024} KB')


if __name__ == '__main__':
    main()
