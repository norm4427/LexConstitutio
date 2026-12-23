/* Custom casebooks (#/casebooks): readers build their own casebooks of Supreme Court cases, grouped into chapters, with a note on
   each case; they can start one from a course outline, print it, copy or download the case list, and share it as a link that
   carries the whole casebook in the URL. Everything is stored in this browser's localStorage (cl-casebooks); nothing is uploaded.
   app.js calls LexCasebooks from its router (#/casebooks, #/casebooks/<id>, #/casebooks/shared?d=…) and from the case page
   (the "Add to casebook" button). */
(function () {
  'use strict';
  const KEY = 'cl-casebooks';
  const $ = id => document.getElementById(id);
  const app = () => $('app');
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const toast = m => { const t = $('toast'); if (!t) return; t.textContent = m; t.classList.add('show'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), 1800); };
  const core = () => window.LexCore || {};
  const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  const fmtDay = ts => new Date(ts).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
  const download = (name, text, type) => {
    const u = URL.createObjectURL(new Blob([text], { type })), l = document.createElement('a');
    l.href = u; l.download = name; document.body.appendChild(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 1000);
  };
  const slug = s => String(s || 'casebook').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) || 'casebook';

  /* ---------------------------------------------------------------- storage
     { v: 1, books: [{ id, name, desc, ts, up, items: [{ h: 'Chapter title' } | { c: caseId, n, cit, y, note }] }] }
     A case keeps a copy of its name, citation and year so a casebook draws without loading the 7 MB case file. */
  function load() {
    try { const d = JSON.parse(localStorage.getItem(KEY)); if (d && Array.isArray(d.books)) return d; } catch (e) { /* storage blocked */ }
    return { v: 1, books: [] };
  }
  function save(d) {
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { toast('Couldn’t save: this browser’s storage is full or blocked.'); return false; }
    updateCount(d); return true;
  }
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  const casesIn = b => b.items.filter(x => x.c);
  const chaptersIn = b => b.items.filter(x => x.h != null);
  function updateCount(d) { const el = $('casebooks-count'); if (el) el.textContent = (d || load()).books.length; }
  function touch(b) { b.up = Date.now(); }
  function newBook(d, name, desc) {
    const b = { id: uid(), name: name || 'Untitled casebook', desc: desc || '', ts: Date.now(), up: Date.now(), items: [] };
    d.books.unshift(b); return b;
  }
  const info = c => ({ c: c.id, n: c.n, cit: c.cit || '', y: c.y || (c.dec ? +String(c.dec).slice(0, 4) : '') || '' });
  const citeLine = x => `${x.n}${x.cit ? ', ' + x.cit : ''}${x.y ? ` (${x.y})` : ''}`;

  /* ---------------------------------------------------------------- case data (loaded only when needed) */
  function scotus() {
    const C = core();
    if (!C.loadData) return Promise.reject(new Error('The site is still loading.'));
    return Promise.all([C.caseNames(), C.loadData('case_impact', 'CASE_IMPACT').catch(() => null)]);
  }
  let IDX = null;
  function caseIndex(S) {
    if (IDX && IDX.S === S) return IDX;
    const byId = new Map(S.cases.map(c => [c.id, c]));
    const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
    const list = S.cases.map(c => ({ c, k: norm(c.n), cit: norm(c.cit) }));
    return (IDX = { S, byId, norm, list });
  }
  function searchCases(q, S, I) {
    const X = caseIndex(S), nq = X.norm(q);
    if (nq.length < 2) return [];
    const words = nq.split(' ');
    const imp = id => (I && I.c[id] ? I.c[id][2] : 0) || 0;
    const hits = [];
    for (const r of X.list) {
      let rank = -1;
      if (r.cit && (r.cit === nq || r.cit.startsWith(nq))) rank = 0;
      else if (r.k.startsWith(nq)) rank = 1;
      else if (words.every(w => r.k.includes(w))) rank = 2;
      if (rank >= 0) hits.push([rank, imp(r.c.id), r.c]);
    }
    hits.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
    return hits.slice(0, 8).map(h => h[2]);
  }

  /* ---------------------------------------------------------------- tabs shared with My list */
  function tabs() {
    return window.LexResearch?.trailTabs('casebooks') || '';
  }

  /* ---------------------------------------------------------------- router entry */
  function view(seg, params) {
    const sub = seg[1] ? decodeURIComponent(seg[1]) : '';
    if (sub === 'shared') return viewShared(params);
    if (sub) return viewBook(sub, params);
    viewIndex();
  }

  /* ---------------------------------------------------------------- #/casebooks */
  function viewIndex() {
    const d = load();
    app().innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a><span>/</span><span>Casebooks</span></div>
      <h1>Casebooks</h1><p>Build your own casebooks: collect Supreme Court cases, group them into chapters, add your notes, then print, download or share them. Stored in this browser only.</p>${tabs()}</div>
      <div class="layout" style="grid-template-columns:1fr"><div>
        <div class="toolbar cb-tools"><div class="count"><b>${d.books.length}</b> casebook${d.books.length === 1 ? '' : 's'}</div>
          <div class="cb-btns"><button class="btn btn-primary btn-sm" id="cb-new">+ New casebook</button>
            <select class="select cb-from" id="cb-from" aria-label="Start a casebook from a course outline"><option value="">Start from a course outline…</option></select>
            <button class="btn btn-ghost btn-sm" id="cb-backup"${d.books.length ? '' : ' disabled'} title="Download every casebook as one file, to keep or move to another browser">Download backup</button>
            <label class="btn btn-ghost btn-sm cb-file" title="Add the casebooks from a backup file">Restore backup<input type="file" id="cb-import" accept=".json,application/json" hidden></label></div></div>
        ${d.books.length ? `<div class="cb-grid">${d.books.map(b => { const nc = casesIn(b).length, nh = chaptersIn(b).length;
          return `<a class="cb-card" href="#/casebooks/${esc(b.id)}"><span class="cb-spine" aria-hidden="true"></span><span class="cb-card-body"><b>${esc(b.name)}</b>${b.desc ? `<span class="cb-desc">${esc(b.desc)}</span>` : ''}<span class="cb-meta">${plural(nc, 'case')}${nh ? ' · ' + plural(nh, 'chapter') : ''} · updated ${esc(fmtDay(b.up))}</span></span></a>`; }).join('')}</div>`
        : `<div class="empty"><h3>No casebooks yet</h3><p>Make a new casebook, or start from one of the site’s course outlines and change it as you like. On any case page, “Add to casebook” puts the case in one of yours.</p></div>`}
      </div></div></div>`;
    $('cb-new').onclick = () => {
      const name = (prompt('Name the new casebook', 'My casebook') || '').trim(); if (!name) return;
      const d2 = load(), b = newBook(d2, name); if (save(d2)) location.hash = '#/casebooks/' + b.id;
    };
    const sel = $('cb-from');
    const C = core();
    if (C.loadData) C.loadData('syllabi', 'SYLLABI').then(Y => { sel.innerHTML += Y.courses.map(c => `<option value="${esc(c.id)}">${esc(c.title)}</option>`).join(''); }).catch(() => { sel.hidden = true; });
    sel.onchange = () => {
      const cid = sel.value; if (!cid) return;
      sel.disabled = true;
      Promise.all([C.loadData('syllabi', 'SYLLABI'), scotus()]).then(([Y, [S]]) => {
        const course = Y.courses.find(c => c.id === cid), X = caseIndex(S);
        const d2 = load(), b = newBook(d2, course.title, 'Started from the site’s course outline, week by week.');
        course.weeks.forEach((w, i) => {
          const cs = w.c.map(id => X.byId.get(id)).filter(Boolean);
          if (!cs.length) return;
          b.items.push({ h: `Week ${i + 1}: ${w.t}` });
          for (const c of cs) b.items.push(info(c));
        });
        if (save(d2)) location.hash = '#/casebooks/' + b.id;
      }).catch(e => { sel.disabled = false; toast(e.message); });
    };
    $('cb-backup').onclick = () => download('casebooks-backup.json', JSON.stringify({ lexconstitutio: 'casebooks', v: 1, saved: new Date().toISOString(), books: load().books }, null, 1), 'application/json');
    $('cb-import').onchange = e => {
      const f = e.target.files[0]; if (!f) return;
      f.text().then(t => {
        const j = JSON.parse(t), books = (j && Array.isArray(j.books) ? j.books : []).filter(b => b && b.name && Array.isArray(b.items));
        if (!books.length) throw new Error('No casebooks found in that file.');
        const d2 = load(), have = new Set(d2.books.map(b => b.id));
        let added = 0;
        for (const b of books) {
          const items = b.items.filter(x => x && (typeof x.h === 'string' || (typeof x.c === 'string' && typeof x.n === 'string')))
            .map(x => x.c ? { c: x.c, n: String(x.n), cit: String(x.cit || ''), y: x.y || '', note: String(x.note || '') } : { h: String(x.h) });
          d2.books.push({ id: have.has(b.id) || !b.id ? uid() : String(b.id), name: String(b.name), desc: String(b.desc || ''), ts: +b.ts || Date.now(), up: +b.up || Date.now(), items });
          added++;
        }
        if (save(d2)) { toast(`Added ${plural(added, 'casebook')}`); viewIndex(); }
      }).catch(err => toast(err.message && err.message.startsWith('No casebooks') ? err.message : 'That file isn’t a casebooks backup.'));
    };
  }

  /* ---------------------------------------------------------------- #/casebooks/<id> */
  let showHold = false;
  function viewBook(id) {
    const d = load(), b = d.books.find(x => x.id === id);
    if (!b) {
      app().innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/casebooks">Casebooks</a></div><h1>Casebook not found</h1>
        <p>It may have been deleted, or made in another browser. Casebooks are stored in the browser where they were made; use a share link or a backup file to move one.</p></div></div>`;
      return;
    }
    const persist = () => { touch(b); return save(d); };
    const nc = casesIn(b).length, nh = chaptersIn(b).length;
    let num = 0;
    const rows = b.items.map((x, i) => {
      const mv = `<button class="cb-ib" data-up="${i}" title="Move up" aria-label="Move up"${i ? '' : ' disabled'}>↑</button><button class="cb-ib" data-down="${i}" title="Move down" aria-label="Move down"${i < b.items.length - 1 ? '' : ' disabled'}>↓</button>`;
      if (x.h != null) {
        const inCh = (() => { let k = 0; for (let j = i + 1; j < b.items.length && b.items[j].h == null; j++) k++; return k; })();
        return `<li class="cb-ch" draggable="true" data-i="${i}"><span class="cb-grip" aria-hidden="true">⋮⋮</span><h2>${esc(x.h)}</h2><span class="cb-chn">${plural(inCh, 'case')}</span>
          <span class="cb-row-btns">${mv}<button class="cb-ib" data-ren="${i}" title="Rename chapter" aria-label="Rename chapter">✎</button><button class="cb-ib" data-rm="${i}" title="Remove chapter heading (its cases stay)" aria-label="Remove chapter heading">✕</button></span></li>`;
      }
      num++;
      return `<li class="cb-case" draggable="true" data-i="${i}"><span class="cb-grip" aria-hidden="true">⋮⋮</span><span class="cb-num">${num}</span>
        <div class="cb-main"><a href="#/case/${esc(x.c)}"><b>${esc(x.n)}</b></a><span class="cb-cit">${[x.cit, x.y].filter(Boolean).map(esc).join(' · ')}</span>
          <div class="cb-hold" data-hold="${esc(x.c)}"></div>
          ${x.note ? `<p class="cb-note">${esc(x.note)}</p>` : ''}
          <div class="cb-note-ed" hidden><textarea class="input" rows="3" aria-label="Your note on this case" placeholder="Your note: why it matters, what to remember…">${esc(x.note || '')}</textarea><div><button class="btn btn-primary btn-sm" data-nsave="${i}">Save note</button> <button class="btn btn-ghost btn-sm" data-ncancel>Cancel</button></div></div></div>
        <span class="cb-row-btns">${mv}<button class="cb-ib" data-note="${i}" title="${x.note ? 'Edit note' : 'Add a note'}" aria-label="${x.note ? 'Edit note' : 'Add a note'}">✎</button><button class="cb-ib" data-rm="${i}" title="Remove from casebook" aria-label="Remove from casebook">✕</button></span></li>`;
    }).join('');
    app().innerHTML = `<div class="fade-in cb-book"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/casebooks">Casebooks</a><span>/</span><span>${esc(b.name)}</span></div>
      <h1>${esc(b.name)}</h1>${b.desc ? `<p class="cb-lede">${esc(b.desc)}</p>` : ''}
      <p class="cb-sub">${plural(nc, 'case')}${nh ? ' · ' + plural(nh, 'chapter') : ''} · Last updated ${esc(fmtDay(b.up))}</p>
      <div class="cb-head-btns cb-tools"><button class="btn btn-ghost btn-sm" id="cb-ren">Rename</button><button class="btn btn-ghost btn-sm" id="cb-desc">${b.desc ? 'Edit description' : 'Add a description'}</button><button class="btn btn-ghost btn-sm" id="cb-del">Delete casebook</button></div></div>
      <div class="layout" style="grid-template-columns:1fr"><div>
        <div class="cb-add cb-tools">
          <div class="cb-search"><input class="input" id="cb-q" type="search" autocomplete="off" placeholder="Add a case: type a name or a citation (e.g. 5 U.S. 137)" aria-label="Add a case by name or citation" aria-controls="cb-res"><ul class="cb-res" id="cb-res" role="listbox" hidden></ul></div>
          <button class="btn btn-ghost btn-sm" id="cb-addch">+ Chapter</button>
        </div>
        <div class="toolbar cb-tools"><label class="cb-toggle" title="Show what each case held, as supremecourt.gov states it, or Oyez’s summary"><input type="checkbox" id="cb-hold"${showHold ? ' checked' : ''}> Show holdings</label>
          <div class="cb-btns"><button class="btn btn-ghost btn-sm" id="cb-print"${nc ? '' : ' disabled'}>Print or save as PDF</button><button class="btn btn-ghost btn-sm" id="cb-copy"${nc ? '' : ' disabled'}>Copy case list</button><button class="btn btn-ghost btn-sm" id="cb-csv"${nc ? '' : ' disabled'}>Download CSV</button><button class="btn btn-ghost btn-sm" id="cb-csl"${nc ? '' : ' disabled'}>CSL-JSON</button><button class="btn btn-ghost btn-sm" id="cb-ris"${nc ? '' : ' disabled'}>RIS</button><button class="btn btn-ghost btn-sm" id="cb-bib"${nc ? '' : ' disabled'}>BibTeX</button><button class="btn btn-ghost btn-sm" id="cb-share"${nc ? '' : ' disabled'} title="A link that carries this casebook; whoever opens it can save their own copy">Copy share link</button>${window.LexFlags ? `<button class="btn btn-ghost btn-sm" id="cb-report"${nc ? '' : ' disabled'} title="Each case with its citator flag, reliance on overruled precedent and citing counts, and the cases often cited with them">Research report</button>` : ''}</div></div>
        ${b.items.length ? `<ol class="cb-list" id="cb-list">${rows}</ol>` : `<div class="empty"><h3>This casebook is empty</h3><p>Search above to add cases, or use “Add to casebook” on any case page. Add chapters to group them.</p></div>`}
        ${showHold ? '<p class="attrib cb-hold-src">Holdings as stated by supremecourt.gov. Summaries from <a href="https://www.oyez.org/" target="_blank" rel="noopener">Oyez</a>, CC BY-NC.</p>' : ''}
      </div></div></div>`;
    const rerender = () => viewBook(id);
    $('cb-ren').onclick = () => { const n = (prompt('Rename casebook', b.name) || '').trim(); if (n && n !== b.name) { b.name = n; persist(); rerender(); } };
    $('cb-desc').onclick = () => { const n = prompt('Describe this casebook (optional)', b.desc || ''); if (n != null) { b.desc = n.trim(); persist(); rerender(); } };
    $('cb-del').onclick = () => { if (!confirm(`Delete the casebook “${b.name}”? This can’t be undone.`)) return; d.books = d.books.filter(x => x !== b); save(d); location.hash = '#/casebooks'; };
    $('cb-addch').onclick = () => { const n = (prompt('Chapter title') || '').trim(); if (!n) return; b.items.push({ h: n }); persist(); rerender(); };
    $('cb-hold').onchange = e => { showHold = e.target.checked; rerender(); };
    $('cb-print').onclick = () => window.print();
    if ($('cb-report')) $('cb-report').onclick = () => LexFlags.report(casesIn(b).map(x => x.c), b.name);
    const textList = () => {
      const out = [b.name, b.desc, ''].filter((s, i) => s || i === 2); let k = 0;
      for (const x of b.items) {
        if (x.h != null) { out.push('', x.h); continue; }
        out.push(`${++k}. ${citeLine(x)}`); if (x.note) out.push('   Note: ' + x.note);
      }
      return out.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
    };
    $('cb-copy').onclick = () => navigator.clipboard.writeText(textList()).then(() => toast('Case list copied'), () => download(slug(b.name) + '.txt', textList(), 'text/plain'));
    [['csl', 'json', 'application/vnd.citationstyles.csl+json'], ['ris', 'ris', 'application/x-research-info-systems'],
      ['bib', 'bib', 'application/x-bibtex']].forEach(([format, ext, mime]) => {
      $('cb-' + format).onclick = () => download(slug(b.name) + '.' + ext, LexResearch.caseFile(b.items, format), mime);
    });
    $('cb-csv').onclick = () => {
      const cell = s => '"' + String(s == null ? '' : s).replace(/"/g, '""') + '"';
      let ch = '', k = 0; const lines = ['﻿number,chapter,case,citation,year,note,link'];
      for (const x of b.items) {
        if (x.h != null) { ch = x.h; continue; }
        lines.push([++k, ch, x.n, x.cit, x.y, x.note || '', location.origin + location.pathname + '#/case/' + x.c].map(cell).join(','));
      }
      download(slug(b.name) + '.csv', lines.join('\n'), 'text/csv');
    };
    $('cb-share').onclick = () => {
      const url = location.origin + location.pathname + '#/casebooks/shared?d=' + encodeShare(b);
      navigator.clipboard.writeText(url).then(() => toast('Share link copied'), () => prompt('Copy this link', url));
    };
    // row buttons
    const list = $('cb-list');
    if (list) {
      list.addEventListener('click', e => {
        const t = e.target.closest('button'); if (!t) return;
        const ds = t.dataset, li = t.closest('li');
        const swap = (i, j) => { [b.items[i], b.items[j]] = [b.items[j], b.items[i]]; persist(); rerender(); };
        if (ds.up) swap(+ds.up, +ds.up - 1);
        else if (ds.down) swap(+ds.down, +ds.down + 1);
        else if (ds.rm) { b.items.splice(+ds.rm, 1); persist(); rerender(); }
        else if (ds.ren) { const x = b.items[+ds.ren], n = (prompt('Rename chapter', x.h) || '').trim(); if (n) { x.h = n; persist(); rerender(); } }
        else if (ds.note) { const ed = li.querySelector('.cb-note-ed'), p = li.querySelector('.cb-note'); ed.hidden = false; if (p) p.hidden = true; ed.querySelector('textarea').focus(); }
        else if (ds.ncancel != null) { const ed = li.querySelector('.cb-note-ed'), p = li.querySelector('.cb-note'); ed.hidden = true; if (p) p.hidden = false; }
        else if (ds.nsave) { b.items[+ds.nsave].note = li.querySelector('textarea').value.trim(); persist(); rerender(); }
      });
      // drag to reorder (mouse); the arrow buttons do the same on phones
      let from = -1;
      list.addEventListener('dragstart', e => { const li = e.target.closest('li[data-i]'); if (!li) return; from = +li.dataset.i; li.classList.add('cb-drag'); e.dataTransfer.effectAllowed = 'move'; try { e.dataTransfer.setData('text/plain', String(from)); } catch (er) { /* old browsers */ } });
      list.addEventListener('dragend', () => { from = -1; list.querySelectorAll('.cb-drag,.cb-over').forEach(n => n.classList.remove('cb-drag', 'cb-over')); });
      list.addEventListener('dragover', e => { if (from < 0) return; const li = e.target.closest('li[data-i]'); if (!li) return; e.preventDefault(); list.querySelectorAll('.cb-over').forEach(n => n !== li && n.classList.remove('cb-over')); li.classList.add('cb-over'); });
      list.addEventListener('drop', e => {
        const li = e.target.closest('li[data-i]'); if (!li || from < 0) return; e.preventDefault();
        const to = +li.dataset.i; if (to === from) return;
        const [x] = b.items.splice(from, 1); b.items.splice(to, 0, x); persist(); rerender();
      });
    }
    // holdings (supremecourt.gov text in the case file), off by default
    if (showHold && nc) core().casesOf(casesIn(b).map(x => x.c), true).then(S => {
      const H = new Map(S.cases.map(c => [c.id, c]));
      document.querySelectorAll('.cb-hold[data-hold]').forEach(el => { const c = H.get(el.dataset.hold); if (c && (c.h || c.ds)) el.innerHTML = c.h ? `<p><span class="cb-hl">Holding</span> ${esc(c.h)}</p>` : `<p><span class="cb-hl">Summary</span> ${esc(c.ds)} <small>Oyez</small></p>`; });
    }).catch(() => {});
    // add-a-case search
    const q = $('cb-q'), res = $('cb-res');
    let data = null, hits = [], act = -1;
    const draw = () => {
      res.hidden = !hits.length;
      const have = new Set(casesIn(b).map(x => x.c));
      res.innerHTML = hits.map((c, i) => `<li role="option" data-k="${i}" class="${i === act ? 'on' : ''}" aria-selected="${i === act}"><b>${esc(c.n)}</b><span>${[c.cit, c.y].filter(Boolean).map(esc).join(' · ')}${have.has(c.id) ? ' · already in this casebook' : ''}</span></li>`).join('');
    };
    const pick = c => {
      if (casesIn(b).some(x => x.c === c.id)) { toast('Already in this casebook'); return; }
      b.items.push(info(c)); persist(); viewBook(id);
      const q2 = $('cb-q'); if (q2) q2.focus();
      toast('Added ' + c.n);
    };
    const run = () => {
      if (!data) { res.hidden = false; res.innerHTML = '<li class="cb-wait">Loading the case list…</li>'; scotus().then(r => { data = r; run(); }).catch(e => { res.innerHTML = `<li class="cb-wait">${esc(e.message)}</li>`; }); return; }
      hits = searchCases(q.value, data[0], data[1]); act = hits.length ? 0 : -1;
      if (!hits.length && q.value.trim().length >= 2) { res.hidden = false; res.innerHTML = '<li class="cb-wait">No Supreme Court case matches</li>'; return; }
      draw();
    };
    let tm = 0;
    q.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(run, 120); });
    q.addEventListener('focus', () => { if (!data) scotus().then(r => { data = r; }).catch(() => {}); });
    q.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown' && hits.length) { act = (act + 1) % hits.length; draw(); e.preventDefault(); }
      else if (e.key === 'ArrowUp' && hits.length) { act = (act - 1 + hits.length) % hits.length; draw(); e.preventDefault(); }
      else if (e.key === 'Enter' && act >= 0) { e.preventDefault(); pick(hits[act]); }
      else if (e.key === 'Escape') { res.hidden = true; }
    });
    res.addEventListener('mousedown', e => { const li = e.target.closest('li[data-k]'); if (li) { e.preventDefault(); pick(hits[+li.dataset.k]); } });
    q.addEventListener('blur', () => setTimeout(() => { res.hidden = true; }, 150));
  }

  /* ---------------------------------------------------------------- share links: the casebook travels in the URL */
  function encodeShare(b) {
    const j = { n: b.name, d: b.desc || undefined, i: b.items.map(x => x.h != null ? { h: x.h } : (x.note ? [x.c, x.note] : x.c)) };
    const bytes = new TextEncoder().encode(JSON.stringify(j));
    let s = ''; bytes.forEach(x => { s += String.fromCharCode(x); });
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function decodeShare(s) {
    const bin = atob(String(s).replace(/-/g, '+').replace(/_/g, '/'));
    const j = JSON.parse(new TextDecoder().decode(Uint8Array.from(bin, ch => ch.charCodeAt(0))));
    if (!j || typeof j.n !== 'string' || !Array.isArray(j.i)) throw new Error('bad');
    return j;
  }
  function viewShared(params) {
    let j;
    try { j = decodeShare(params.get('d') || ''); } catch (e) {
      app().innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/casebooks">Casebooks</a></div><h1>This share link is broken</h1><p>The link may have been cut short when it was copied. Ask for it again.</p></div></div>`;
      return;
    }
    app().innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/casebooks">Casebooks</a><span>/</span><span>Shared casebook</span></div><h1>${esc(j.n)}</h1><p class="muted-line"><span class="spinner sm"></span> Loading the cases…</p></div></div>`;
    scotus().then(([S]) => {
      const X = caseIndex(S);
      const items = [];
      let missing = 0;
      for (const x of j.i) {
        if (x && typeof x === 'object' && !Array.isArray(x) && typeof x.h === 'string') { items.push({ h: x.h }); continue; }
        const [cid, note] = Array.isArray(x) ? x : [x, ''];
        const c = X.byId.get(String(cid));
        if (!c) { missing++; continue; }
        items.push(Object.assign(info(c), note ? { note: String(note) } : {}));
      }
      let k = 0;
      app().innerHTML = `<div class="fade-in cb-book"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/casebooks">Casebooks</a><span>/</span><span>Shared casebook</span></div>
        <h1>${esc(j.n)}</h1>${j.d ? `<p class="cb-lede">${esc(j.d)}</p>` : ''}
        <p class="cb-sub">A casebook someone shared with you · ${plural(items.filter(x => x.c).length, 'case')}${missing ? ` · ${plural(missing, 'case')} not found on this site and left out` : ''}</p>
        <div class="cb-head-btns cb-tools"><button class="btn btn-primary btn-sm" id="cb-keep">Save a copy to my casebooks</button></div></div>
        <div class="layout" style="grid-template-columns:1fr"><div><ol class="cb-list">${items.map(x => x.h != null ? `<li class="cb-ch"><h2>${esc(x.h)}</h2></li>`
          : `<li class="cb-case"><span class="cb-num">${++k}</span><div class="cb-main"><a href="#/case/${esc(x.c)}"><b>${esc(x.n)}</b></a><span class="cb-cit">${[x.cit, x.y].filter(Boolean).map(esc).join(' · ')}</span>${x.note ? `<p class="cb-note">${esc(x.note)}</p>` : ''}</div></li>`).join('')}</ol></div></div></div>`;
      $('cb-keep').onclick = () => { const d = load(), b = newBook(d, j.n, j.d || ''); b.items = items; if (save(d)) location.hash = '#/casebooks/' + b.id; };
    }).catch(e => { app().innerHTML = `<div class="prose"><h1>Couldn't load the cases</h1><p>${esc(e.message)}</p></div>`; });
  }

  /* ---------------------------------------------------------------- "Add to casebook": the case page button and the quick button on case lists */
  function popHTML(cid) {
    const d = load(), inB = d.books.filter(b => b.items.some(x => x.c === cid));
    return `${d.books.length ? `<div class="cb-pop-h">Your casebooks</div><ul>${d.books.map(b => `<li><label><input type="checkbox" data-b="${esc(b.id)}"${inB.includes(b) ? ' checked' : ''}> <span>${esc(b.name)}</span><em>${casesIn(b).length}</em></label></li>`).join('')}</ul>` : '<p class="cb-pop-empty">You have no casebooks yet.</p>'}
      <form class="cb-pop-new"><input class="input" placeholder="New casebook name" aria-label="New casebook name" maxlength="120"><button class="btn btn-primary btn-sm" type="submit">Create</button></form>
      <a class="cb-pop-all" href="#/casebooks">Open my casebooks →</a>`;
  }
  const booksWith = cid => load().books.filter(b => b.items.some(x => x.c === cid)).length;
  // wires the checkboxes and the new-casebook form; done() runs after any change
  function bindPop(pop, c, done) {
    pop.querySelectorAll('input[data-b]').forEach(cb => cb.onchange = () => {
      const d2 = load(), b = d2.books.find(x => x.id === cb.dataset.b); if (!b) return;
      if (cb.checked) { if (!b.items.some(x => x.c === c.id)) b.items.push(info(c)); toast('Added to ' + b.name); }
      else { b.items = b.items.filter(x => x.c !== c.id); toast('Removed from ' + b.name); }
      touch(b); save(d2); done();
    });
    pop.querySelector('.cb-pop-new').onsubmit = e => {
      e.preventDefault();
      const name = e.target.querySelector('input').value.trim(); if (!name) return;
      const d2 = load(), b = newBook(d2, name); b.items.push(info(c));
      if (save(d2)) { toast('Added to ' + name); done(); }
    };
  }
  function mountCase(el, c) {
    if (!el || !c) return;
    const draw = open => {
      const n = booksWith(c.id);
      el.innerHTML = `<div class="cb-pick"><button class="btn btn-ghost btn-sm cb-pick-btn${n ? ' on' : ''}" aria-haspopup="true" aria-expanded="false">${n ? `✓ In ${plural(n, 'casebook')}` : '+ Add to casebook'}</button>
        <div class="cb-pop" hidden role="dialog" aria-label="Add to casebook">${popHTML(c.id)}</div></div>`;
      const btn = el.querySelector('.cb-pick-btn'), pop = el.querySelector('.cb-pop');
      const close = () => { pop.hidden = true; btn.setAttribute('aria-expanded', 'false'); document.removeEventListener('mousedown', outside, true); document.removeEventListener('keydown', onKey, true); };
      const outside = e => { if (!el.contains(e.target)) close(); };
      const onKey = e => { if (e.key === 'Escape') { close(); btn.focus(); } };
      btn.onclick = () => {
        if (!pop.hidden) return close();
        pop.hidden = false; btn.setAttribute('aria-expanded', 'true');
        document.addEventListener('mousedown', outside, true); document.addEventListener('keydown', onKey, true);
      };
      bindPop(pop, c, () => { close(); draw(true); });
      if (open) btn.click();
    };
    draw(false);
  }
  /* quick button on case cards in lists: <button data-cb-add="id" data-n data-cit data-y> (quickBtn), handled for the whole page */
  const quickBtn = c => { const n = booksWith(c.id); return `<button class="cb-quick${n ? ' on' : ''}" data-cb-add="${esc(c.id)}" data-n="${esc(c.n)}" data-cit="${esc(c.cit || '')}" data-y="${esc(c.y || (c.dec ? String(c.dec).slice(0, 4) : ''))}" title="${n ? `In ${plural(n, 'casebook')}: change` : 'Add to a casebook'}" aria-label="${n ? `In ${plural(n, 'casebook')}` : 'Add to a casebook'}" aria-haspopup="true"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19v15H6.5A1.5 1.5 0 0 0 5 19.5z"/><path d="M5 19.5A1.5 1.5 0 0 0 6.5 21H19v-3"/>${n ? '<path d="M9 10.5l2 2 4-4"/>' : '<path d="M12 7.5v6M9 10.5h6"/>'}</svg></button>`; };
  let floatPop = null;
  function closeFloat() { if (floatPop) { floatPop.remove(); floatPop = null; } }
  function openFloat(btn) {
    closeFloat();
    const c = { id: btn.dataset.cbAdd, n: btn.dataset.n, cit: btn.dataset.cit, y: btn.dataset.y ? +btn.dataset.y : '' };
    const pop = document.createElement('div');
    pop.className = 'cb-pop cb-float'; pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', 'Add ' + c.n + ' to a casebook');
    pop.innerHTML = `<div class="cb-pop-case">${esc(c.n)}</div>` + popHTML(c.id);
    document.body.appendChild(pop); floatPop = pop;
    const r = btn.getBoundingClientRect(), w = pop.offsetWidth;
    pop.style.top = (r.bottom + scrollY + 6) + 'px';
    pop.style.left = Math.max(8 + scrollX, Math.min(r.right + scrollX - w, scrollX + document.documentElement.clientWidth - w - 8)) + 'px';
    bindPop(pop, c, () => {
      const tmp = document.createElement('div'); tmp.innerHTML = quickBtn(c); btn.replaceWith(tmp.firstChild); closeFloat();
    });
    const first = pop.querySelector('input'); if (first) first.focus({ preventScroll: true });
  }
  document.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('[data-cb-add]');
    if (b) { e.preventDefault(); e.stopPropagation(); if (floatPop && floatPop._for === b) return closeFloat(); openFloat(b); floatPop._for = b; return; }
    if (floatPop && !floatPop.contains(e.target)) closeFloat();
  }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && floatPop) closeFloat(); });
  window.addEventListener('hashchange', closeFloat);

  updateCount();
  window.addEventListener('storage', e => { if (e.key === KEY) updateCount(); });
  window.LexCasebooks = { view, mountCase, quickBtn, tabs, count: () => load().books.length };
})();
