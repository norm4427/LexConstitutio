/* The Companion: a button in the bottom-right corner of every page that opens a compact reference panel with three
   tabs: the text of the Constitution (searchable; select a word to look it up; each annotated clause links to its
   annotation); one searchable dictionary combining the site's dictionaries: Johnson (1755), Bailey (1755), Webster
   (1828) and the law dictionaries of Bouvier (1856), Burrill (1860) and Black (1891) from data/founding-dict.js and
   data/founding-dict-more.js (scripts/build_dictionaries.py), and the legal glossary (Wex and the U.S. Courts) from
   data/glossary.js; and a Supreme Court case lookup (name or citation, misspellings tolerated) that shows each case's
   question, summary and ruling from the sources the case page already uses (data/caseindex.js and data/casesum/,
   scripts/build_case_index.py). Data loads the first time the panel needs it. Links open beside the page when the
   side-by-side view is available (app-split.js), otherwise in place. */
(function () {
  'use strict';
  if (window.self !== window.top) return;   // not inside a side-by-side tab
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, "'").trim();
  const loaded = {};
  function load(name, global) {
    if (window[global]) return Promise.resolve(window[global]);
    if (!loaded[name]) loaded[name] = new Promise((res, rej) => {
      const s = document.createElement('script');
      s.src = window.lcUrl(`data/${name}.js`);
      s.onload = () => res(window[global]);
      s.onerror = () => { delete loaded[name]; rej(new Error(`Couldn't load ${name}`)); };
      document.body.appendChild(s);
    });
    return loaded[name];
  }
  function go(route) {
    // open beside the current page when there's room for it, otherwise in place
    if (window.LexSplit && innerWidth >= 900) window.LexSplit.open(route.replace(/^#\/?/, ''));
    else location.hash = route;
  }

  /* ---------------------------------------------------------------- button, menu, panel */
  const btn = document.createElement('button');
  btn.className = 'oc-btn';
  btn.type = 'button';
  btn.setAttribute('aria-haspopup', 'menu');
  btn.setAttribute('aria-expanded', 'false');
  btn.title = 'Companion: the Constitution, a legal dictionary and a Supreme Court case lookup';
  btn.innerHTML = '<span aria-hidden="true">§</span><b>Companion</b>';
  const menu = document.createElement('div');
  menu.className = 'oc-menu';
  menu.hidden = true;
  menu.setAttribute('role', 'menu');
  menu.innerHTML = `<div class="oc-menu-h">Companion</div>
    <button role="menuitem" data-open="cases"><b>Supreme Court cases</b><span>Look up a case by name or citation: what it was about and how the Court ruled</span></button>
    <button role="menuitem" data-open="con"><b>The Constitution</b><span>The full text, searchable; select a word to look it up</span></button>
    <button role="menuitem" data-open="dict"><b>Dictionary</b><span>Johnson, Bailey, Webster, Bouvier, Burrill and Black (1755–1891) and a legal glossary, searched together</span></button>
    <button role="menuitem" data-ask><b>Research assistant</b><span>Ask a question in plain words: quoted answers from cases, the Constitution Annotated, The Federalist and articles, each with its source</span></button>
    <a role="menuitem" href="#/scotus" class="oc-menu-more">Browse all Supreme Court cases →</a>`;
  const panel = document.createElement('aside');
  panel.className = 'oc-panel';
  panel.hidden = true;
  panel.setAttribute('aria-label', 'Companion');
  panel.innerHTML = `<div class="oc-head"><div class="oc-tabs" role="tablist"><button role="tab" data-tab="cases">Cases</button><button role="tab" data-tab="con">Constitution</button><button role="tab" data-tab="dict">Dictionary</button></div>
      <button class="oc-x" title="Close" aria-label="Close the Companion">×</button></div>
    <div class="oc-search"><input type="search" autocomplete="off" spellcheck="false"></div>
    <div class="oc-body" tabindex="-1"></div>`;
  document.body.append(btn, menu, panel);
  const input = panel.querySelector('input'), body = panel.querySelector('.oc-body');
  let tab = 'cases', current = null;   // current: the dictionary entry or case shown, if any

  function openMenu(open) {
    menu.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    if (open) panel.hidden = true;
  }
  function openPanel(which, word) {
    openMenu(false);
    panel.hidden = false;
    setTab(which);
    if (word != null) { input.value = word; current = null; }
    render();
    if (word == null) setTimeout(() => input.focus(), 30);
  }
  function setTab(which) {
    tab = which;
    panel.querySelectorAll('[data-tab]').forEach(b => b.setAttribute('aria-selected', String(b.dataset.tab === tab)));
    input.placeholder = tab === 'con' ? 'Find in the Constitution…' : tab === 'cases' ? 'Case name or citation, e.g. Marbury v. Madison…' : 'Look up a word or phrase…';
    input.setAttribute('aria-label', input.placeholder);
  }
  btn.addEventListener('click', () => { if (!panel.hidden) { panel.hidden = true; return; } openMenu(menu.hidden); });
  menu.addEventListener('click', e => {
    const b = e.target.closest('[data-open]');
    if (b) { input.value = ''; current = null; openPanel(b.dataset.open); }
    else if (e.target.closest('[data-ask]')) { openMenu(false); location.hash = '#/ask'; }
    else if (e.target.closest('a')) openMenu(false);
  });
  panel.addEventListener('click', e => {
    if (e.target.closest('.oc-x')) { panel.hidden = true; btn.focus(); return; }
    const t = e.target.closest('[data-tab]');
    if (t) { setTab(t.dataset.tab); input.value = ''; current = null; render(); input.focus(); return; }
    const w = e.target.closest('.oc-w');
    if (w) { openPanel('dict', w.textContent); return; }
    const r = e.target.closest('[data-entry]');
    if (r) { current = r.dataset.entry; render(); body.scrollTop = 0; return; }
    const qc = e.target.closest('[data-q]');
    if (qc) { input.value = qc.dataset.q; current = null; render(); return; }
    if (e.target.closest('[data-back]')) { current = null; render(); return; }
    const a = e.target.closest('a[href^="#/"]');
    if (a) { e.preventDefault(); e.stopPropagation(); go(a.getAttribute('href')); }
  });
  let tmr = 0;
  input.addEventListener('input', () => { clearTimeout(tmr); current = null; tmr = setTimeout(render, 120); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { if (!menu.hidden) openMenu(false); else if (!panel.hidden && document.activeElement && panel.contains(document.activeElement)) panel.hidden = true; } });
  document.addEventListener('mousedown', e => { if (!menu.hidden && !menu.contains(e.target) && !btn.contains(e.target)) openMenu(false); });

  function render() {
    body.innerHTML = '<div class="oc-load">Loading…</div>';
    (tab === 'con' ? renderCon() : tab === 'cases' ? renderCases() : renderDict()).catch(err => { body.innerHTML = `<p class="oc-empty">${esc(err.message)}. Try again in a moment.</p>`; });
  }

  /* ---------------------------------------------------------------- the Constitution */
  const words = t => t.split(/([A-Za-z]+(?:['’][a-z]+)?)/).map((w, i) => (i % 2 ? `<span class="oc-w">${w}</span>` : esc(w))).join('');
  function mark(t, q) {
    if (!q) return words(t);
    const i = norm(t).indexOf(q);
    if (i < 0) return words(t);
    return words(t.slice(0, i)) + `<mark>${words(t.slice(i, i + q.length))}</mark>` + mark(t.slice(i + q.length), q);
  }
  function renderCon() {
    return load('constitution', 'CONSTITUTION').then(C => {
      if (tab !== 'con') return;
      const q = norm(input.value);
      const byUnit = {};
      (C.clauses || []).forEach(c => { if (c.unit && !byUnit[c.unit]) byUnit[c.unit] = c; });
      const units = C.units.filter(u => !q || norm(u.text).includes(q) || norm(u.label).includes(q));
      let group = '';
      const out = units.map(u => {
        const h = u.group !== group ? `<h4 class="oc-group">${esc(group = u.group)}</h4>` : '';
        const cl = byUnit[u.id];
        return `${h}<div class="oc-unit"><div class="oc-label"><span>${esc(u.label)}</span>${cl ? `<a href="#/corner/constitution?c=${esc(cl.id)}" title="${esc(cl.name)}: what it meant, the leading cases and founding-era commentary">Annotated →</a>` : ''}</div><p>${mark(u.text, q)}</p></div>`;
      }).join('');
      body.innerHTML = (q ? `<p class="oc-count">${units.length} ${units.length === 1 ? 'clause' : 'clauses'} contain “${esc(input.value.trim())}”</p>` : '<p class="oc-hint">Select any word to see how period dictionaries defined it.</p>')
        + (out || '<p class="oc-empty">No clause contains that.</p>')
        + '<p class="oc-src">Text: National Archives transcription. <a href="#/corner/constitution">The Annotated Constitution →</a></p>';
    });
  }

  /* ---------------------------------------------------------------- the dictionary */
  let index = null;
  function buildIndex(D, G) {
    const m = new Map();
    const add = (hw, src, data) => {
      const k = norm(hw);
      if (!m.has(k)) m.set(k, { k, hw, src: {} });
      m.get(k).src[src] = data;
    };
    // a word is listed under the form in the Constitution ("emoluments"); each source keeps its own headword
    Object.entries(D.words || {}).forEach(([w, v]) => { D.order.forEach(s => { if (v[s]) add(w, s, v[s]); }); });
    Object.entries(D.phrases || {}).forEach(([p, v]) => { D.order.forEach(s => { if (v[s]) add(p, s, v[s]); }); });
    Object.entries((G && G.terms) || {}).forEach(([t, v]) => add(t, 'g', v));
    return [...m.values()].sort((a, b) => a.k.localeCompare(b.k));
  }
  let SRC = [];   // [key, "Label, year", short label, OCR?], in date order, then the modern glossary
  function loadDicts() {
    return Promise.all([load('founding-dict', 'FOUNDING_DICT'), load('founding-dict-more', 'FOUNDING_DICT_MORE').catch(() => null), load('glossary', 'GLOSSARY').catch(() => null)]).then(([D, M, G]) => {
      if (M && !D._more) {
        Object.entries(M.words || {}).forEach(([w, v]) => { D.words[w] = Object.assign(D.words[w] || {}, v); });
        D._more = true;
      }
      if (!SRC.length) SRC = D.order.map(s => [s, `${D.meta[s].label}, ${D.meta[s].year}`, D.meta[s].label.replace(/’s .*/, ''), D.meta[s].ocr]).concat([['g', 'Legal glossary (modern)', 'Glossary', false]]);
      return [D, G];
    });
  }
  function renderDict() {
    return loadDicts().then(([D, G]) => {
      if (tab !== 'dict') return;
      if (!index) index = buildIndex(D, G);
      const q = norm(input.value);
      if (current) {
        const e = index.find(x => x.k === current);
        if (e) return showEntry(e, D, G);
      }
      if (!q) {
        const picks = ['commerce', 'militia', 'emolument', 'ex post facto', 'bill of attainder', 'due process', 'natural born', 'regulate', 'necessary', 'arms', 'habeas corpus', 'treason'].map(norm).filter(k => index.some(x => x.k === k));
        body.innerHTML = `<p class="oc-hint">${index.length.toLocaleString('en-US')} words and phrases: every word of the Constitution as Johnson and Bailey (1755), Webster (1828) and the law dictionaries of Bouvier (1856), Burrill (1860) and Black (1891) defined it, and a modern legal glossary. Try:</p>
          <div class="oc-chips">${picks.map(k => `<button class="chip" data-entry="${esc(k)}">${esc(index.find(x => x.k === k).hw)}</button>`).join('')}</div>`;
        return;
      }
      const exact = index.filter(x => x.k === q), starts = index.filter(x => x.k !== q && x.k.startsWith(q)), has = index.filter(x => !x.k.startsWith(q) && x.k.includes(q));
      const list = [...exact, ...starts, ...has].slice(0, 60);
      if (exact.length === 1 && !starts.length) return showEntry(exact[0], D, G);
      body.innerHTML = list.length ? `<ul class="oc-results">${list.map(x => `<li><button data-entry="${esc(x.k)}"><b>${esc(x.hw)}</b><span>${SRC.filter(([s]) => x.src[s]).map(([, , n]) => esc(n)).join(' · ')}</span></button></li>`).join('')}</ul>`
        : `<p class="oc-empty">No entry for “${esc(input.value.trim())}”. The period dictionaries here cover the words of the Constitution and the legal terms of the glossary.</p>`;
    });
  }
  /* ---------------------------------------------------------------- Supreme Court cases */
  // rows: [id, name, cit, year, vote, impact, hasSummary]; texts load per decade (data/casesum/<decade>.js)
  let cases = null;
  const stopw = new Set(['v', 'vs', 'the', 'of', 'and', 'in', 're', 'et', 'al', 'a', 'an', 'for', 'to', 'on']);
  const ctoks = s => norm(s).replace(/[^a-z0-9 ]+/g, ' ').split(/\s+/).filter(Boolean);
  function prepCases(CI) {
    return CI.n.map(r => ({ r, t: ctoks(r[1]).filter(w => !stopw.has(w)), c: norm(r[2]).replace(/[^a-z0-9]+/g, '') }));
  }
  function lev(a, b, max) {   // edit distance, giving up above max
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i]; let lo = i;
      for (let j = 1; j <= b.length; j++) {
        const v = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        cur.push(v); if (v < lo) lo = v;
      }
      if (lo > max) return max + 1;
      prev = cur;
    }
    return prev[b.length];
  }
  // how well one query word matches a case's words: 3 exact, 2 starts with, 1 near miss (a typo), 0 none
  function wordScore(w, toks, fuzzy) {
    let best = 0;
    for (const t of toks) {
      if (t === w) return 3;
      if (t.length > w.length && t.startsWith(w)) best = Math.max(best, 2);
      else if (fuzzy && w.length >= 4) {
        const m = w.length >= 8 ? 2 : 1;
        if (lev(w, t, m) <= m || (t.length > w.length && lev(w, t.slice(0, w.length), m) <= m)) best = Math.max(best, 1);
      }
    }
    return best;
  }
  function findCases(q) {
    const qn = norm(q).replace(/[^a-z0-9 ]+/g, ' ');
    const cite = qn.replace(/\s+/g, '');
    if (/^\d{1,3}us\d*$/.test(cite)) return cases.filter(x => x.c.startsWith(cite)).sort((a, b) => b.r[5] - a.r[5]).slice(0, 40).map(x => x.r);
    let words = qn.split(/\s+/).filter(w => w && !stopw.has(w));
    const yr = words.find(w => /^(1[78]|20)\d\d$/.test(w));
    if (yr && words.length > 1) words = words.filter(w => w !== yr);
    else if (yr) return cases.filter(x => String(x.r[3]) === yr).sort((a, b) => b.r[5] - a.r[5]).slice(0, 40).map(x => x.r);
    if (!words.length) return [];
    const run = fuzzy => {
      const out = [];
      for (const x of cases) {
        if (yr && String(x.r[3]) !== yr) continue;
        let s = 0, ok = true;
        for (const w of words) { const k = wordScore(w, x.t, fuzzy); if (!k) { ok = false; break; } s += k; }
        if (ok) out.push([s / words.length, x]);
      }
      return out;
    };
    let hits = run(false);
    let fuzzy = false;
    if (!hits.length) { hits = run(true); fuzzy = true; }   // nothing matches as typed: allow misspellings
    // a better word match first, then the cases cited most (the citation counts don't reach the newest decisions, so
    // those rank as if cited moderately), then those with a summary
    const rank = x => x.r[3] >= 2015 ? Math.max(x.r[5], 800) : x.r[5];
    hits.sort((a, b) => b[0] - a[0] || (rank(b[1]) - rank(a[1])) || (b[1].r[6] - a[1].r[6]));
    const res = hits.slice(0, 40).map(h => h[1].r);
    res.fuzzy = fuzzy;
    return res;
  }
  const decOf = y => Math.floor(y / 10) * 10;
  function loadSums(y) {
    const d = decOf(y), key = `casesum/${d}`;
    if (!(cases.decs || []).includes(d)) return Promise.resolve(null);
    if (!loaded[key]) loaded[key] = new Promise((res, rej) => {   // every decade fills the same window.CASESUM
      const s = document.createElement('script');
      s.src = window.lcUrl(`data/${key}.js`);
      s.onload = () => res(window.CASESUM);
      s.onerror = () => { delete loaded[key]; rej(new Error("Couldn't load the case summaries")); };
      document.body.appendChild(s);
    });
    return loaded[key];
  }
  function renderCases() {
    return load('caseindex', 'CASE_INDEX').then(CI => {
      if (tab !== 'cases') return;
      if (!cases) { cases = prepCases(CI); cases.decs = CI.decs; }
      const q = input.value.trim();
      if (current) {
        const r = CI.n.find(x => x[0] === current);
        if (r) return showCase(r);
      }
      if (!q) {
        const picks = ['Marbury v. Madison', 'McCulloch v. Maryland', 'Brown v. Board of Education', 'Miranda v. Arizona', 'Roe v. Wade', 'Citizens United', 'Bruen', 'Dobbs v. Jackson', 'Loper Bright', 'Trump v. United States'];
        body.innerHTML = `<p class="oc-hint">A dictionary of Supreme Court cases: ${CI.n.length.toLocaleString('en-US')} decisions since 1791. Type a case name (or part of one, or a citation such as 410 U.S. 113) to see what the case was about and how the Court ruled, with the source of each summary. Try:</p>
          <div class="oc-chips">${picks.map(p => `<button class="chip" data-q="${esc(p)}">${esc(p)}</button>`).join('')}</div>`;
        return;
      }
      const list = findCases(q);
      body.innerHTML = list.length
        ? `${list.fuzzy ? `<p class="oc-count">No exact match for “${esc(q)}”; closest spellings:</p>` : ''}<ul class="oc-results oc-cases">${list.map(r => `<li><button data-entry="${esc(r[0])}"><b>${esc(r[1])}</b><span>${esc(r[2] ? r[2] + ' · ' : '')}${esc(r[3])}${r[6] ? '' : ' · no summary'}</span></button></li>`).join('')}</ul>`
        : `<p class="oc-empty">No case matches “${esc(q)}”. Try a shorter name (one party’s name is enough), or a citation such as 347 U.S. 483.</p>`;
    });
  }
  function showCase(r) {
    const [id, name, cit, year, vote, , has] = r;
    return loadSums(year).then(S => {
      if (tab !== 'cases' || current !== id) return;
      const blocks = (S && S[id]) || [];
      const head = `<button class="oc-back" data-back>← Results</button><h3 class="oc-hw oc-case-hw">${esc(name)}</h3>
        <p class="oc-case-meta">${esc(cit ? cit + ' · ' : '')}${esc(year)}${vote ? ` · Vote ${esc(vote)} <small>(Supreme Court Database)</small>` : ''}</p>`;
      const parts = blocks.map(([label, src, text]) => `<section class="oc-def"><h5>${esc(label)} <small>· ${esc(src)}</small></h5>
        ${src.startsWith('AI') ? '<p class="oc-ai"><b>AI-generated</b> from the opinion, not by an editor; may contain errors. Rely on the opinion itself.</p>' : ''}<p>${esc(text)}</p></section>`).join('');
      const none = `<p class="oc-empty">No summary is available for this case (no Oyez summary, official holding, syllabus, or AI brief). Open the case page to read the opinion.</p>`;
      body.innerHTML = head + (parts || `<div id="oc-later">${none}</div>`) + `<p class="oc-case-link"><a href="#/case/${esc(id)}">Open the full case page →</a></p>
        <p class="oc-src">Each text is quoted from the source named beside it (Oyez under CC BY-NC; the U.S. Reports and supremecourt.gov are public domain), cut at a sentence end. Not legal advice.</p>`;
      // no summary: say what later courts most often say about it
      if (!parts) window.LexCore.loadScriptOnce('app-described.js').then(() => window.LexDescribed.top(id, 'described')).then(d => {
        const el = document.getElementById('oc-later');
        if (d && el && current === id) el.innerHTML = `<section class="oc-def"><h5>Described by later courts <small>· ${esc(d[2])}</small></h5><p>${esc(d[0])}</p></section>`;
      }).catch(() => {});
    });
  }
  function showEntry(e, D, G) {
    const part = (s, name, ocr) => {
      const v = e.src[s];
      if (!v) return '';
      if (s === 'g') {
        const paras = (v.l && v.l.length ? v.l : [v.s]).filter(Boolean);
        const credit = (G && G.src && G.src[v.src]) || '';
        return `<section class="oc-def"><h5>${esc(name)}</h5>${paras.map(p => `<p>${esc(p)}</p>`).join('')}<p class="oc-src">${esc(credit)}${v.url ? ` · <a href="${esc(v.url)}" target="_blank" rel="noopener">Source ↗</a>` : ''}</p></section>`;
      }
      return `<section class="oc-def"><h5>${esc(name)}${ocr ? ' <small title="Text from OCR of the scanned book, cut at the first unreadable passage">· OCR</small>' : ''}</h5>${(v.e || []).map(x => `<p>${v.hw && norm(v.hw) !== e.k ? `<b>${esc(v.hw)}</b> ` : ''}${x.pos ? `<i>${esc(x.pos)}</i> ` : ''}${esc(x.t)}</p>`).join('')}</section>`;
    };
    const used = D.order.filter(s => e.src[s]);
    body.innerHTML = `<button class="oc-back" data-back>← Results</button><h3 class="oc-hw">${esc(e.hw)}</h3>${SRC.map(([s, n, , ocr]) => part(s, n, ocr)).join('')}
      <p class="oc-src">${esc(used.map(s => D.meta[s].cite).join(' · '))}${used.length ? '. ' : ''}<a href="#/corner/constitution?mode=dict">The dictionary beside the Constitution →</a></p>`;
  }
})();
