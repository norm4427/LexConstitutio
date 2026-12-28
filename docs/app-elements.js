/* Elements & standards (#/elements, #/elements/<id>): what each legal test requires, one element at a time, each with the
   Court's sentence that states it and a link to that passage. Loaded by app.js on first visit.
   Data: data/elements.js, built from the hand-kept data/elements.txt by scripts/build_elements.py, which checks every quotation
   word for word against the Court's own opinion. A quote row is [case, "court", author, words, opinion index, opinion id, page, check]. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, hashFor } = C;
  const AI = '<span class="dc-ai" title="Names and descriptions written by AI; may contain errors. The quotations are the Court’s own words.">AI</span>';
  const cite = (D, id, pg) => {
    const [, c, y] = D.cases[id], m = /^\d+ U\.S\. (\d+)$/.exec(c || '');
    return esc(c || '') + (m && pg && String(pg) !== m[1] ? `, ${esc(pg)}` : '') + (y ? ` (${y})` : '');
  };
  const quote = (D, [id, , , t, oi, oid, pg]) => {
    const read = oi === null || oi === undefined ? '' : hashFor('case/' + id, { tab: 'opinion', op: oi, oid, quote: t });
    return `<figure class="dv-q"><blockquote>“${esc(t.replace(/“/g, '‘').replace(/”/g, '’'))}”</blockquote><figcaption><a href="#/case/${esc(id)}"><i>${esc(D.cases[id][0])}</i></a>, ${cite(D, id, pg)}${read ? ` · <a href="${esc(read)}">Read it in the opinion</a>` : ''}</figcaption></figure>`;
  };
  const crumbs = last => `<div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span>${last ? '<a href="#/elements">Elements &amp; standards</a>' : '<span>Elements &amp; standards</span>'}</div>`;
  const src = D => `<p class="attrib">${esc(D.src)}. General information, not legal advice; later decisions may refine a test.</p>`;

  function index(D) {
    const n = Object.keys(D.t).length;
    app.innerHTML = `<div class="fade-in"><div class="page-head">${crumbs()}
      <h1>Elements &amp; standards</h1>
      <p>What each of ${n} legal tests requires, one element at a time, in the Supreme Court’s own words. ${AI}</p>
      <div class="rq-find"><input type="search" id="el-find" placeholder="Filter the tests, e.g. injunction, standing, search" aria-label="Filter the tests"></div>
      ${C.learnTabs('elements')}
    </div><section class="section el-wrap">
      ${D.groups.map(([g, ids]) => `<div class="el-group"><h2>${esc(g)}</h2><ul class="el-list">${ids.map(id => {
        const t = D.t[id], names = t.e.map(e => e[0]);
        return `<li data-text="${esc([g, t.n, t.x, t.w, ...names].join(' ').toLowerCase())}"><a href="#/elements/${esc(id)}"><b>${esc(t.n)}</b><span>${esc(names.join(' · '))}</span></a></li>`;
      }).join('')}</ul></div>`).join('')}
      <p class="muted-line" id="el-none" hidden>No test matches those words.</p>
      ${src(D)}
    </section></div>`;
    const f = document.getElementById('el-find');
    f.oninput = () => {
      const words = f.value.toLowerCase().split(/\s+/).filter(Boolean);
      app.querySelectorAll('.el-list li').forEach(li => { li.hidden = !words.every(w => li.dataset.text.includes(w)); });
      app.querySelectorAll('.el-group').forEach(g => { g.hidden = !g.querySelector('li:not([hidden])'); });
      document.getElementById('el-none').hidden = !!app.querySelector('.el-list li:not([hidden])');
    };
  }

  function one(D, id) {
    const t = D.t[id], order = D.groups.flatMap(g => g[1]), i = order.indexOf(id);
    const nav = (j, label, right) => order[j] ? `<a href="#/elements/${esc(order[j])}"${right ? ' style="text-align:right"' : ''}><small>${label}</small>${esc(D.t[order[j]].n)}</a>` : '<span></span>';
    app.innerHTML = `<div class="fade-in"><div class="page-head">${crumbs(true)}
      <h1>${esc(t.n)}</h1><p>${esc(t.x)} ${AI}</p></div>
    <section class="section el-wrap">
      <ol class="el-steps">${t.e.map(([name, Q]) => `<li><h2>${esc(name)}</h2>${Q.map(q => quote(D, q)).join('')}</li>`).join('')}</ol>
      <div class="el-next"><h2>Next steps</h2><ul class="mini-list">
        <li><a class="t" href="${esc(hashFor('authority', { q: t.w }))}">Find decisions applying this test</a></li>
        ${t.d.map(d => `<li><a class="t" href="#/doctrines/${esc(d)}">${esc(D.d[d][0])}: leading cases</a></li>${D.d[d][1] ? `<li><a class="t" href="#/doctrines/${esc(d)}?by=arguments">${esc(D.d[d][0])}: arguments on each side</a></li>` : ''}`).join('')}
      </ul></div>
      ${src(D)}
      <div class="guide-nav">${nav(i - 1, '← Previous')}${nav(i + 1, 'Next →', true)}</div>
    </section></div>`;
  }

  function view(id) {
    const here = location.hash;
    app.innerHTML = '<p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p>';
    C.loadData('elements', 'ELEMENTS').then(D => {
      if (location.hash !== here) return;
      if (id && !D.t[id]) { app.innerHTML = '<div class="prose"><h1>Test not found</h1><p><a href="#/elements">All elements and standards</a></p></div>'; return; }
      id ? one(D, id) : index(D);
      document.title = `${id ? D.t[id].n + ': elements' : 'Elements & standards'} · Lex Constitutio`;
    }).catch(() => { if (location.hash === here) app.innerHTML = '<div class="prose"><h1>Couldn’t load this page</h1><p>Please try again.</p></div>'; });
  }
  window.LexElements = { view };
})();
