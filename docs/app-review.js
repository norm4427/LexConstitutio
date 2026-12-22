/* Reviewing search results in a research project (My list › Projects). On a search page, "Review these results" lets the reader keep
   a result or rule it out; the marks belong to the project, so the same record is marked in every later search. "Record this search"
   stores what a search found, so the next time it is opened the results that were not there before are tagged New, and two runs
   can be compared (#/saved?tab=projects&id=<project>&runs=<a>,<b>).

   Kept on the project itself (cl-folders, app-projects.js), so backups carry it:
     p.rev  = {"<record address>": [1 kept | 0 ruled out, time, title]}
     p.runs = [{id, h: search address, t: label, at: time, ver: site data version, n: results found, rows: [[address, title], ...],
               more: [address, ...]}] (results past the ones kept with their titles)
   The project under review is remembered in cl-review. LexReview.results({label, rows, total, load}) is called by the search pages each time
   they draw (app.js and app-search.js, through LexCore.review); LexReview.panel(project) draws the project page's section. */
(function () {
  'use strict';
  if (window.LexReview) return;
  const FK = 'cl-folders', ON = 'cl-review', ROWS = 300, MORE = 1000, RUNS = 30;
  const app = document.getElementById('app');
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const n1 = (n, w) => `${n.toLocaleString('en-US')} ${w}${n === 1 ? '' : 's'}`;
  const day = t => new Date(t).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
  const read = () => { try { return JSON.parse(localStorage.getItem(FK)) || { names: [], of: {} }; } catch (e) { return { names: [], of: {} }; } };
  const projects = () => { const f = read(); return Array.isArray(f.projects) ? f.projects : []; };
  const activeId = () => { try { return localStorage.getItem(ON) || ''; } catch (e) { return ''; } };
  const setActive = id => { try { id ? localStorage.setItem(ON, id) : localStorage.removeItem(ON); } catch (e) { /* private browsing */ } };
  // one address for a record, however the result links into it
  const PLACE = ['tab', 'op', 'oid', 'quote', 'hl', 'p', 'page', 'sort'];
  function address(h) {
    const [path, q] = String(h || '').split('?');
    if (!q) return path;
    const u = new URLSearchParams(q);
    PLACE.forEach(k => u.delete(k));
    return path + (String(u) ? '?' + u : '');
  }
  // changes one project in storage; false when it can't be saved
  function change(id, fn) {
    const f = read(), p = (f.projects || []).find(x => x.id === id);
    if (!p) return false;
    fn(p);
    try { localStorage.setItem(FK, JSON.stringify(f)); return true; } catch (e) { return false; }
  }
  const mark = (id, key, v, title) => change(id, p => {
    p.rev = p.rev || {};
    if (v == null) delete p.rev[key]; else p.rev[key] = [v, Date.now(), String(title || '').slice(0, 200)];
  });

  /* ---------------------------------------------------------------- on a search page */
  let now = null, hide = false;
  const FULL = 'This browser’s storage is full or blocked, so that was not saved.';
  function results(o) {
    now = { label: o.label, total: o.total, h: address(location.hash), load: o.load, rows: [], seen: new Set() };
    for (const [h, t] of o.rows) {
      const k = address(h);
      if (!k || now.seen.has(k)) continue;
      now.seen.add(k);
      now.rows.push([k, t]);
    }
    draw();
  }
  const all = r => new Set([...r.rows.map(x => x[0]), ...(r.more || [])]);
  function lastRun(p) { return (p.runs || []).filter(r => r.h === now.h).sort((a, b) => b.at - a.at)[0]; }
  function draw(say) {
    const el = document.getElementById('review-bar');
    if (!el || !now) return;
    const ps = projects(), p = ps.find(x => x.id === activeId());
    app.querySelectorAll('.rv-b').forEach(x => x.remove());
    app.querySelectorAll('.rv-kept,.rv-out,.rv-hide').forEach(x => x.classList.remove('rv-kept', 'rv-out', 'rv-hide'));
    if (!p) {
      el.innerHTML = '<button type="button" class="linklike" data-start>Review these results</button> <small>Keep or rule out each one in a research project</small>';
      el.querySelector('[data-start]').onclick = start;
      return;
    }
    const rev = p.rev || {}, last = lastRun(p), before = last && all(last);
    const fresh = before ? now.rows.filter(r => !before.has(r[0])).length : 0;
    const kept = now.rows.filter(r => rev[r[0]]?.[0] === 1).length, out = now.rows.filter(r => rev[r[0]]?.[0] === 0).length;
    el.innerHTML = `<div class="rv-bar" role="group" aria-label="Review in a project">
      <label>Reviewing for <select class="select">${ps.map(x => `<option value="${esc(x.id)}"${x === p ? ' selected' : ''}>${esc(x.name)}</option>`).join('')}</select></label>
      <span>${kept} kept, ${out} ruled out, ${now.rows.length - kept - out} to review</span>
      <label><input type="checkbox"${hide ? ' checked' : ''}> Hide reviewed</label>
      <span class="rv-act"><button type="button" class="btn btn-ghost btn-sm" data-run>Record this search</button>
      <a class="btn btn-ghost btn-sm" href="#/saved?tab=projects&id=${encodeURIComponent(p.id)}">Open the project</a>
      <button type="button" class="linklike" data-stop>Stop reviewing</button></span></div>
      <p class="rv-note" role="status">${esc(say || (last ? `You last recorded this search on ${day(last.at)}. ${fresh ? `${n1(fresh, 'result')} here ${fresh === 1 ? 'was' : 'were'} not in it, marked New.` : 'Nothing new here since then.'}` : ''))}</p>`;
    el.querySelector('select').onchange = e => { setActive(e.target.value); draw(); };
    el.querySelector('input').onchange = e => { hide = e.target.checked; draw(); };
    el.querySelector('[data-stop]').onclick = () => { setActive(''); draw(); };
    el.querySelector('[data-run]').onclick = async e => {
      const s = now;
      e.target.disabled = true;
      let rows = s.rows;
      try { if (s.load) rows = (await s.load()).map(([h, t]) => [address(h), t]); }
      catch (err) { draw('The rest of the results could not be loaded. Try again.'); return; }
      if (now !== s) return;
      const titled = rows.filter(r => r[1]).slice(0, ROWS), rest = rows.filter(r => !titled.includes(r)).map(r => r[0]).slice(0, MORE);
      const run = { id: Date.now().toString(36), h: s.h, t: s.label, at: Date.now(), ver: window.LC_VER || '', n: s.total, rows: titled.map(([k, t]) => [k, String(t).slice(0, 200)]), ...(rest.length ? { more: rest } : {}) };
      const ok = change(p.id, x => { x.runs = [run, ...(x.runs || [])].slice(0, RUNS); });
      draw(ok ? 'Recorded in the project. Open this search again later to see what is new.' : FULL);
    };
    // the marks on the results themselves
    const titles = new Map(now.rows);
    app.querySelectorAll('.sx-list > li, .cards > *').forEach(li => {
      const a = li.querySelector('a.sx-row') || li.querySelector('h3 a[href^="#/"], a.t[href^="#/"], a[href^="#/article/"]');
      if (!a) return;
      const k = address(a.getAttribute('href')), v = rev[k]?.[0], t = titles.get(k) || a.textContent.trim();
      const b = document.createElement('div');
      b.className = 'rv-b';
      b.innerHTML = `${before && !before.has(k) ? '<b class="rv-new">New</b>' : ''}<button type="button" data-v="1" aria-pressed="${v === 1}" aria-label="Keep ${esc(t)}">Keep</button><button type="button" data-v="0" aria-pressed="${v === 0}" aria-label="Rule out ${esc(t)}">Rule out</button>`;
      b.onclick = e => {
        const x = e.target.closest('button'); if (!x) return;
        const to = +x.dataset.v, y = scrollY;
        const ok = mark(p.id, k, v === to ? null : to, t);
        draw(ok ? '' : FULL);
        scrollTo(0, y);
        if (!hide) [...app.querySelectorAll('.rv-b')].find(z => z.dataset.k === k)?.querySelector(`[data-v="${to}"]`)?.focus({ preventScroll: true });
      };
      b.dataset.k = k;
      li.append(b);
      if (v === 1) li.classList.add('rv-kept');
      if (v === 0) li.classList.add('rv-out');
      if (hide && v != null) li.classList.add('rv-hide');
    });
  }
  function start() {
    const ps = projects(), el = document.getElementById('review-bar');
    el.innerHTML = `<form class="rv-bar"><label>Review for ${ps.length ? `<select class="select" name="p">${ps.map(p => `<option value="${esc(p.id)}">${esc(p.name)}</option>`).join('')}<option value="">New project…</option></select>` : ''}
      <input class="input" name="n" maxlength="120" placeholder="New project name" aria-label="New project name"${ps.length ? ' hidden' : ''}></label>
      <button class="btn btn-primary btn-sm">Start</button> <button type="button" class="linklike">Cancel</button></form>`;
    const form = el.querySelector('form'), sel = form.elements.p, name = form.elements.n;
    if (sel) sel.onchange = () => { name.hidden = !!sel.value; if (!sel.value) name.focus(); };
    (sel || name).focus();
    form.querySelector('.linklike').onclick = () => draw();
    form.onsubmit = e => {
      e.preventDefault();
      let id = sel && sel.value;
      if (!id) {
        const title = name.value.replace(/\s+/g, ' ').trim();
        if (!title) { name.focus(); return; }
        const f = read();
        id = crypto.randomUUID();
        f.projects = [{ id, name: title, memo: '', outline: '', quotes: [], folders: [], articles: [], searches: [], notes: [], books: [] }, ...(f.projects || [])];
        try { localStorage.setItem(FK, JSON.stringify(f)); } catch (err) { draw(); return; }
      }
      setActive(id);
      draw();
    };
  }

  /* ---------------------------------------------------------------- on the project page */
  const link = (k, t) => `<a href="${esc(k)}">${esc(t || k)}</a>`;
  const state = (p, k) => { const v = p.rev?.[k]?.[0]; return v === 1 ? '<small class="rv-s">Kept</small>' : v === 0 ? '<small class="rv-s">Ruled out</small>' : ''; };
  function panel(p) {
    const rev = Object.entries(p.rev || {}).sort((a, b) => b[1][1] - a[1][1]), runs = p.runs || [];
    if (!rev.length && !runs.length) return '';
    const list = v => rev.filter(r => r[1][0] === v);
    const block = (v, name) => { const xs = list(v); return xs.length ? `<details class="rp-group rv-list"${v ? ' open' : ''}><summary><h3>${name} <small>${xs.length}</small></h3></summary><ul>${xs.map(([k, r]) =>
      `<li>${link(k, r[2])} <small>${day(r[1])} · <button type="button" class="linklike" data-rv="${esc(k)}" data-to="${v ? 0 : 1}">${v ? 'Rule out' : 'Keep'}</button> · <button type="button" class="linklike" data-rv="${esc(k)}">Clear</button></small></li>`).join('')}</ul></details>` : ''; };
    return block(1, 'Results you kept') + block(0, 'Results you ruled out') + (runs.length ? `<section class="rp-group rv-runs"><h3>Searches you recorded <small>${runs.length}</small></h3>
      <form><ul>${runs.map(r => `<li>${runs.length > 1 ? `<input type="checkbox" name="run" value="${esc(r.id)}" aria-label="Compare ${esc(r.t)}, ${day(r.at)}">` : ''}<span>${link(r.h, r.t)}<small>${day(r.at)} · ${n1(r.n, 'result')} · <button type="button" class="linklike" data-unrun="${esc(r.id)}">Remove</button></small></span></li>`).join('')}</ul>
      ${runs.length > 1 ? '<button class="btn btn-ghost btn-sm" disabled>Compare two searches</button>' : ''}</form></section>` : '');
  }
  function bind(root, p, again) {
    root.querySelectorAll('[data-rv]').forEach(b => b.onclick = () => { mark(p.id, b.dataset.rv, b.dataset.to == null ? null : +b.dataset.to, p.rev[b.dataset.rv]?.[2]); again(); });
    root.querySelectorAll('[data-unrun]').forEach(b => b.onclick = () => { change(p.id, x => { x.runs = x.runs.filter(r => r.id !== b.dataset.unrun); }); again(); });
    const form = root.querySelector('.rv-runs form');
    if (!form) return;
    const picked = () => [...form.querySelectorAll('input:checked')].map(x => x.value), go = form.querySelector('.btn');
    form.onchange = () => { if (go) go.disabled = picked().length !== 2; };
    form.onsubmit = e => { e.preventDefault(); location.hash = `#/saved?tab=projects&id=${encodeURIComponent(p.id)}&runs=${picked().join(',')}`; };
  }
  // two recorded searches side by side: what both found, and what only one did
  function compare(p, ids) {
    const [a, b] = ids.map(id => (p.runs || []).find(r => r.id === id));
    if (!a || !b) return '<p>One of these searches is no longer in this project.</p>';
    const A = all(a), B = all(b);
    const col = (title, rows) => `<section class="rp-group"><h3>${title} <small>${rows.length}</small></h3>${rows.length ? `<ul>${rows.map(([k, t]) => `<li>${link(k, t)} ${state(p, k)}</li>`).join('')}</ul>` : '<p>None</p>'}</section>`;
    const name = r => `${link(r.h, r.t)} <small>${day(r.at)}</small>`;
    const cut = [a, b].some(r => r.rows.length < r.n);   // the lists show the first results of each search
    return `<p><a href="#/saved?tab=projects&id=${encodeURIComponent(p.id)}">← ${esc(p.name)}</a></p><h2>Compare two searches</h2>${cut ? `<p>These lists show the closest ${Math.max(a.rows.length, b.rows.length)} results of each search.</p>` : ''}
      <div class="rv-cmp">${col('Only in ' + name(a), a.rows.filter(r => !B.has(r[0])))}${col('In both', a.rows.filter(r => B.has(r[0])))}${col('Only in ' + name(b), b.rows.filter(r => !A.has(r[0])))}</div>`;
  }
  // a backup's reviewed results and runs: the known shape, and only addresses on this site
  const ok = k => typeof k === 'string' && k.startsWith('#/') && k.length <= 600, str = x => typeof x === 'string';
  const valid = p => (p.rev == null || (typeof p.rev === 'object' && !Array.isArray(p.rev) && Object.entries(p.rev).every(([k, r]) => ok(k) && Array.isArray(r) && (r[0] === 0 || r[0] === 1) && Number.isFinite(r[1]) && str(r[2])))) &&
    (p.runs == null || (Array.isArray(p.runs) && p.runs.length <= RUNS && p.runs.every(r => str(r?.id) && /^[\w-]+$/.test(r.id) && ok(r.h) && str(r.t) && Number.isFinite(r.at) && Number.isFinite(r.n) && str(r.ver ?? '') &&
      Array.isArray(r.rows) && r.rows.length <= ROWS && (r.more == null || (Array.isArray(r.more) && r.more.length <= MORE && r.more.every(ok))) && r.rows.every(x => Array.isArray(x) && ok(x[0]) && str(x[1])))));

  window.LexReview = { results, panel, bind, compare, valid, address };
})();
