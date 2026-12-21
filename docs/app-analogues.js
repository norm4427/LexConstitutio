/* Historical analogue finder (#/analogues): the early enactments in the library (the acts of the First through Fifth
   Congresses, 1789-1799, and three earlier enactments) sorted by subject, for Bruen-style history-and-tradition tests.
     #/analogues                the subjects, with how many acts fall under each
     #/analogues?s=<subject>    one subject: its acts, each with the sections that matched and a link to each paragraph
     #/analogues?q=<words>      every paragraph of every early enactment that contains all the words
   Data: data/analogues.js (scripts/build_analogues.py) and, for excerpts, data/analogues/<subject>.js. The sorting is by
   keyword rules; every excerpt is checked word for word against the library text when the data is built. State and
   colonial gun laws are not copied: the page links to Duke's Repository of Historical Gun Laws. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, loadScriptOnce } = C;
  const ord = n => n + (['th', 'st', 'nd', 'rd'][(n % 100 - 20) % 10] || ['th', 'st', 'nd', 'rd'][n % 100] || 'th');
  const ROOT = 'analogues';

  function css() {
    if (document.getElementById('an-css')) return;
    const l = document.createElement('link');
    l.id = 'an-css'; l.rel = 'stylesheet'; l.href = `styles-analogues.css?v=${window.LC_VER || ''}`;
    document.head.appendChild(l);
  }

  function view(params) {
    css();
    const here = location.hash, still = () => location.hash === here;
    if (!window.ANALOGUES) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('analogues', 'ANALOGUES').then(A => {
      if (!still()) return;
      const s = params.get('s'), q = (params.get('q') || '').trim();
      const S = s && A.subjects.find(x => x.id === s);
      if (q) return viewSearch(A, q, params, still);
      if (S) return viewSubject(A, S, params, still);
      viewIndex(A);
    }).catch(() => { if (still()) app.innerHTML = '<div class="prose"><h1>Historical analogue finder</h1><p>This page isn’t available right now. Please try again later.</p></div>'; });
  }

  const crumbs = last => `<div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><a href="#/library">Library</a><span>/</span>${last}</div>`;

  function searchForm(q) {
    return `<form class="an-search" id="an-search" role="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      <input id="an-q" type="search" value="${esc(q || '')}" placeholder="Search the text of every early act, e.g. gunpowder, sureties, chaplain" aria-label="Search the text of every early act"></form>`;
  }
  function bindSearch() {
    const f = document.getElementById('an-search');
    if (f) f.addEventListener('submit', e => { e.preventDefault(); const v = document.getElementById('an-q').value.trim(); location.hash = hashFor(ROOT, { q: v }); });
  }

  function dukeBox(A, S) {
    const subj = S && S.duke.length
      ? `<p>For state, colonial and local laws on this subject, search Duke’s repository under ${S.duke.map(d => `<b>${esc(d)}</b>`).join(', ').replace(/, ([^,]*)$/, ' or $1')}.</p>`
      : '<p>The library holds federal acts only. State, colonial and local gun laws, from the 1300s to 1934, are in Duke’s repository, searchable by subject, state and year.</p>';
    return `<aside class="an-duke"><div class="an-duke-h">Duke Center for Firearms Law</div><b class="an-duke-t">Repository of Historical Gun Laws</b>${subj}
      <p class="an-duke-l"><a href="${esc(A.dukeSearch)}" target="_blank" rel="noopener">Search the repository ↗</a><a href="${esc(A.duke)}" target="_blank" rel="noopener">About it ↗</a></p>
      <p class="muted-line">Linked, not copied: the laws and their transcriptions stay on Duke’s site.</p></aside>`;
  }

  function viewIndex(A) {
    const card = S => `<a class="an-card" href="${hashFor(ROOT, { s: S.id })}"><b>${esc(S.name)}</b><span>${fmt(S.n)} ${S.n === 1 ? 'act' : 'acts'}${S.duke.length ? ' · Duke subject' : ''}</span></a>`;
    const covered = Object.keys(A.acts).length;
    app.innerHTML = `<div class="fade-in an-wrap"><div class="page-head">${crumbs('<span>Historical analogues</span>')}
      <h1>Historical analogue finder</h1>
      <p>The early enactments in the library sorted by subject, for tests that ask whether a modern law fits the nation’s historical tradition, as <i>New York State Rifle &amp; Pistol Ass’n v. Bruen</i> does for the Second Amendment. Open a subject to see each act, the sections that bear on it and a link to the exact paragraph.</p>
      <p class="muted-line">${fmt(covered)} of the ${fmt(A.total)} enactments fall under at least one subject: the acts of the First through Fifth Congresses (1789–1799), plus the English Bill of Rights (1689), the Virginia Statute for Religious Freedom (1786) and the Northwest Ordinance (1787). Acts are sorted by keyword rules, so check each one in its text.</p>
      ${searchForm('')}
      ${C.cornerTabs ? C.cornerTabs('analogues') : ''}
    </div>
    <section class="section an-body"><div class="an-main">
      ${A.groups.map(([g, gname]) => `<h2>${esc(gname)}</h2><div class="an-cards">${A.subjects.filter(S => S.g === g).map(card).join('')}</div>`).join('')}
    </div>${dukeBox(A, null)}</section></div>`;
    bindSearch();
  }

  const actHref = (k, p) => k.startsWith('doc:') ? `#/library/doc/${encodeURIComponent(k.slice(4))}${p != null ? '?p=' + p : ''}` : `#/library/statute/${encodeURIComponent(k)}${p != null ? '?p=' + p : ''}`;
  function actMeta(a) {
    if (a.k) return `${esc(a.k)}, ${a.y}`;
    return `${ord(a.c)} Congress, ${ord(a.s)} Session, ${esc(a.ch)}${a.d ? ' · ' + esc(a.d) : ''} · 1 Stat.`;
  }

  function viewSubject(A, S, params, still) {
    const rows = A.list[S.id] || [];
    const cong = params.get('c') || '', sort = params.get('sort') || 'date', f = (params.get('f') || '').toLowerCase();
    const congs = [...new Set(rows.map(([k]) => A.acts[k].c || 0))].sort((a, b) => a - b);
    let list = rows.filter(([k]) => (!cong || String(A.acts[k].c || 0) === cong) && (!f || A.acts[k].t.toLowerCase().includes(f)));
    if (sort === 'hits') list = list.slice().sort((a, b) => b[1] - a[1]);
    const subName = id => (A.subjects.find(x => x.id === id) || {}).name || id;
    const caseLink = c => c[3] ? `<a href="#/case/${esc(c[3])}"><i>${esc(c[0])}</i></a>` : `<i>${esc(c[0])}</i>`;
    const head = `${crumbs(`<a href="#/${ROOT}">Historical analogues</a><span>/</span><span>${esc(S.name)}</span>`)}
      <h1>${esc(S.name)}</h1>
      <div class="ai-warn an-note" role="note"><b>AI-written note</b><span>${esc(S.note)} <em>AI-generated summary; may contain errors. The acts below are the record.</em></span></div>
      <dl class="an-links">
        ${S.cl.length ? `<dt>Constitution</dt><dd>${S.cl.map(([id, n]) => `<a href="${hashFor('corner/constitution', { c: id })}">${esc(n)}</a>`).join(' · ')}</dd>` : ''}
        ${S.co.length ? `<dt>Originalist’s Corner</dt><dd>${S.co.map(([id, n]) => `<a href="#/corner/${esc(id)}">${esc(n)}</a>`).join(' · ')}</dd>` : ''}
        ${S.cases.length ? `<dt>Cases that used such history</dt><dd>${S.cases.map(caseLink).join(' · ')}</dd>` : ''}
      </dl>
      ${C.cornerTabs ? C.cornerTabs('analogues') : ''}`;
    const opt = (v, l, cur) => `<option value="${esc(v)}"${String(cur) === String(v) ? ' selected' : ''}>${esc(l)}</option>`;
    const tools = `<form class="an-tools" id="an-tools">
        <label>Congress <select name="c">${opt('', 'All', cong)}${congs.map(c => opt(c, c ? `${ord(c)} Congress` : 'Before 1789', cong)).join('')}</select></label>
        <label>Order <select name="sort">${opt('date', 'By date', sort)}${opt('hits', 'Most matching sections', sort)}</select></label>
        <input name="f" type="search" value="${esc(params.get('f') || '')}" placeholder="Filter by title" aria-label="Filter by title">
      </form>`;
    app.innerHTML = `<div class="fade-in an-wrap"><div class="page-head">${head}</div>
      <section class="section an-body"><div class="an-main">
        ${tools}
        <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> ${list.length === 1 ? 'act' : 'acts'}${list.length !== rows.length ? ` of ${fmt(rows.length)}` : ''}</div></div>
        <ol class="an-acts" id="an-acts">${list.map(([k, n]) => actItem(A, S, k, n, subName)).join('') || '<li class="an-empty">No act matches these filters.</li>'}</ol>
        <p class="attrib">Texts: <i>United States Statutes at Large</i>, vol. 1, transcribed on Wikisource; the Avalon Project at Yale Law School (public domain). An act is listed when its title or enough of its sections match this subject’s keywords; excerpts are cut from the library text and checked word for word when the page is built.</p>
      </div>${dukeBox(A, S)}</section></div>`;
    const form = document.getElementById('an-tools');
    const go = () => { const d = new FormData(form); location.hash = hashFor(ROOT, { s: S.id, c: d.get('c'), sort: d.get('sort') === 'date' ? '' : d.get('sort'), f: (d.get('f') || '').trim() }); };
    form.querySelectorAll('select').forEach(x => x.onchange = go);
    form.addEventListener('submit', e => { e.preventDefault(); go(); });
    loadScriptOnce(`data/analogues/${S.id}.js`).then(() => {
      if (!still()) return;
      const X = window['ANALOGUES_' + S.id] || {};
      document.querySelectorAll('#an-acts [data-k]').forEach(li => {
        const ex = X[li.dataset.k] || [], el = li.querySelector('.an-ex');
        if (!el) return;
        el.innerHTML = ex.length ? ex.map(([p, sec, t]) => `<li><blockquote><p>${esc(t)}</p></blockquote><a class="link-arrow" href="${actHref(li.dataset.k, p)}">${sec ? esc(sec) + ', ' : ''}read it in the act →</a></li>`).join('')
          : '<li class="muted-line">Listed for its title.</li>';
      });
    }).catch(() => document.querySelectorAll('#an-acts .an-ex').forEach(el => { el.innerHTML = '<li class="muted-line">Excerpts couldn’t be loaded; open the act to read it.</li>'; }));
  }

  function actItem(A, S, k, n, subName) {
    const a = A.acts[k], also = (a.sub || []).filter(x => x !== S.id);
    return `<li class="an-act" data-k="${esc(k)}">
      <a class="an-act-t" href="${actHref(k)}">${esc(a.t)}</a>
      <div class="an-act-m">${actMeta(a)}${n ? ` · ${n} matching ${n === 1 ? 'section' : 'sections'}` : ''}</div>
      <ul class="an-ex"><li class="muted-line">Loading excerpts…</li></ul>
      ${n > 3 ? `<p class="an-more"><a href="${actHref(k)}">${n - 3} more matching ${n - 3 === 1 ? 'section' : 'sections'} in the act →</a></p>` : ''}
      ${also.length ? `<p class="an-also">Also under: ${also.map(x => `<a class="chip" href="${hashFor(ROOT, { s: x })}">${esc(subName(x))}</a>`).join('')}</p>` : ''}
      ${a.ct ? `<p class="an-also">Quoted in Originalist’s Corner: ${a.ct.map(t => `<a href="#/corner/${esc(t)}">${esc(t.replace(/-/g, ' '))}</a>`).join(' · ')}</p>` : ''}
    </li>`;
  }

  // full-text search: every paragraph that holds all the words (whole words, any case), from the library texts themselves
  function viewSearch(A, q, params, still) {
    app.innerHTML = `<div class="fade-in an-wrap"><div class="page-head">${crumbs(`<a href="#/${ROOT}">Historical analogues</a><span>/</span><span>Search</span>`)}
      <h1>Search the early enactments</h1>${searchForm(q)}</div>
      <section class="section an-body"><div class="an-main" id="an-res"><div class="loading" role="status"><div class="spinner"></div><p>Searching…</p></div></div>${dukeBox(A, null)}</section></div>`;
    bindSearch();
    Promise.all([loadData('library-statutes', 'LIB_STATUTES'), loadData('library-documents', 'LIB_DOCUMENTS')]).then(([ST, DOCS]) => {
      if (!still()) return;
      const words = q.toLowerCase().match(/[\p{L}\p{N}’'-]+/gu) || [];
      const rx = words.map(w => new RegExp(`(?<![\\p{L}\\p{N}])${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\p{N}])`, 'iu'));
      const texts = [...DOCS.filter(d => A.acts['doc:' + d.id] || ['engbill', 'vsrf', 'northwest'].includes(d.id)).map(d => ['doc:' + d.id, d.paras]), ...ST.map(s => [s.id, s.paras])];
      const res = [];
      let paras = 0;
      for (const [k, P] of texts) {
        const hit = [];
        P.forEach((p, i) => { if (rx.length && rx.every(r => r.test(p))) hit.push(i); });
        if (hit.length) { res.push([k, hit]); paras += hit.length; }
      }
      const meta = k => A.acts[k] || (k.startsWith('doc:') ? null : (() => { const s = ST.find(x => x.id === k); return s && { t: s.title, c: s.cong, s: s.sess, ch: s.chap, d: s.date || '' }; })());
      const mark = t => { let h = esc(t); for (const w of words) h = h.replace(new RegExp(`(?<![\\p{L}\\p{N}])(${esc(w).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})(?![\\p{L}\\p{N}])`, 'giu'), '<mark>$1</mark>'); return h; };
      const cut = (p) => { const m = rx[0].exec(p); const i = m ? m.index : 0; let a = Math.max(0, i - 70); if (a > 0) { const sp = p.indexOf(' ', a); a = sp >= 0 && sp < i ? sp + 1 : a; } let b = Math.min(p.length, a + 240); if (b < p.length) { const sp = p.lastIndexOf(' ', b); b = sp > i ? sp : b; } return (a > 0 ? '…' : '') + p.slice(a, b) + (b < p.length ? '…' : ''); };
      const textOf = (k, i) => texts.find(t => t[0] === k)[1][i];
      const el = document.getElementById('an-res');
      el.innerHTML = `<div class="toolbar"><div class="count"><b>${fmt(paras)}</b> ${paras === 1 ? 'paragraph' : 'paragraphs'} in <b>${fmt(res.length)}</b> ${res.length === 1 ? 'act' : 'acts'}</div></div>
        ${res.length ? `<ol class="an-acts">${res.slice(0, 150).map(([k, hit]) => { const a = meta(k) || { t: k }; return `<li class="an-act">
          <a class="an-act-t" href="${actHref(k)}">${esc(a.t)}</a><div class="an-act-m">${a.c || a.k ? actMeta(a) : ''}</div>
          <ul class="an-ex">${hit.slice(0, 3).map(i => `<li><blockquote><p>${mark(cut(textOf(k, i)))}</p></blockquote><a class="link-arrow" href="${actHref(k, i)}">Read it in the act →</a></li>`).join('')}</ul>
          ${hit.length > 3 ? `<p class="an-more"><a href="${actHref(k)}">${hit.length - 3} more in the act →</a></p>` : ''}</li>`; }).join('')}</ol>${res.length > 150 ? `<p class="muted-line">Showing the first 150 acts. Add a word to narrow the search.</p>` : ''}`
          : '<p class="an-empty">No paragraph of the early enactments contains all of these words.</p>'}`;
    }).catch(() => { const el = document.getElementById('an-res'); if (el && still()) el.innerHTML = '<p>The texts couldn’t be loaded. Please try again later.</p>'; });
  }

  window.LexAnalogues = { view };
})();
