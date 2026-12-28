/* Citator flags everywhere, "relies on overruled precedent", and followed cases.

   1. Inline flags (the public-data analogue of Westlaw's inline KeyCite flags and flagged tables of authorities): every link
      to a Supreme Court case in an opinion's text and table of authorities, the Precedents panel, search results and case
      lists gets a small flag when the case is overruled (red), overruled in part (striped red), repudiated or abandoned
      without being expressly overruled (gray), limited or possibly overruled (orange), questioned (yellow), or relies on a precedent the Court later overruled (orange ring). Positive
      treatment gets no flag, as in Westlaw. Data: data/citator-flags.js (scripts/build_citator_extras.py), about 18 KB,
      loaded the first time a page shows a case link.
   2. Relies on overruled precedent (Westlaw's Overruling Risk, Shepard's At Risk): on a case page, the precedents the
      case discussed in three or more sentences that the Court overruled later in full, with the sentence that discusses them.
      Data: data/at-risk.js, loaded on case pages.
   3. Follow a case (KeyCite Alert, Shepard's Alert): a button on the case page keeps a snapshot of the case's citator
      record (status, citing decisions, in-depth discussions, reliance on overruled precedent) in this browser; the case
      page and #/following say what changed since the last look. Nothing is uploaded; changes appear when the site's data
      is rebuilt.
   4. Research report (Westlaw's Research Report and Folder Analysis): LexFlags.report(ids, title) renders a printable
      report of a list of cases (a casebook): each case with its flag, reliance on overruled precedent, how often later
      decisions cite it, and the cases most often cited together with the list that are not in it.
   Hooks: app.js calls LexFlags.mountCase() from viewCase and routes #/following here; app-casebooks.js calls
   LexFlags.report(). Everything is computed from public data and says so. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const scripts = {};
  const loadScript = src => scripts[src] || (scripts[src] = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = src.includes('?') ? src : window.lcUrl(src);
    s.onload = () => res(); s.onerror = () => { delete scripts[src]; rej(new Error('load ' + src)); };
    document.body.appendChild(s);
  }));
  const data = (name, glob) => window[glob] ? Promise.resolve(window[glob]) : loadScript(`data/${name}.js`).then(() => window[glob]);

  /* ---------------------------------------------------------------- flag index */
  // strongest first: a case overruled outright is not also shown as "relies on overruled precedent"
  const ORDER = ['r', 'p', 'd', 'o', 'y', 'a'];
  const FLAG = {
    r: ['Overruled', 'Overruled by a later Supreme Court decision (verified list)'],
    p: ['Overruled in part', 'Overruled in part by a later Supreme Court decision (verified list)'],
    d: ['Repudiated, not expressly overruled', 'Later Supreme Court decisions repudiated or abandoned it without expressly overruling it (see the note on its page)'],
    o: ['Limited', 'A later majority opinion may have limited or overruled it (computed from the opinion’s words)'],
    y: ['Questioned', 'A later majority opinion questioned it (computed from the opinion’s words)'],
    a: ['Relies on overruled precedent', 'Discusses at length a precedent the Court later overruled (computed)']
  };
  let flagMap = null, flagP = null;
  function flags() {
    if (flagMap) return Promise.resolve(flagMap);
    if (!flagP) flagP = data('citator-flags', 'CITATOR_FLAGS').then(F => {
      const m = new Map();
      for (const k of ORDER.slice().reverse()) for (const id of (F && F[k]) || []) m.set(id, k);   // stronger letters overwrite
      return (flagMap = m);
    }).catch(() => (flagMap = new Map()));
    return flagP;
  }
  const flagOf = id => flagMap ? flagMap.get(id) || '' : '';
  function badge(id, opt) {
    const k = flagOf(id);
    if (!k) return '';
    const [label, title] = FLAG[k];
    return `<span class="lcf lcf-${k}${opt && opt.text ? ' lcf-text' : ''}" role="img" aria-label="${esc(label)}" title="${esc(title)}">${opt && opt.text ? esc(label) : ''}</span>`;
  }

  // court of appeals decisions (data/ccit-flags.js, scripts/build_circuit_citator.py): reversed, vacated, overruled or abrogated
  // according to the Supreme Court's review or a later court's own words; loaded only when a page shows such a link
  const CC_FLAG = {
    r: ['Negative history', 'Reversed, vacated, overruled or abrogated, according to the Supreme Court or a later decision of the courts of appeals'],
    p: ['Negative history in part', 'Overruled, abrogated, reversed or vacated in part or on other grounds, according to a later decision'],
    o: ['Superseded, disapproved or possibly limited', 'A later decision says it was superseded by statute or rule or disapproved, or may have limited it (read by an AI model)'],
    y: ['Questioned', 'A later decision questioned it or declined to follow it (read by an AI model)']
  };
  let ccMap = null, ccP = null;
  function ccFlags() {
    if (ccMap) return Promise.resolve(ccMap);
    if (!ccP) ccP = data('ccit-flags', 'CCIT_FLAGS').then(F => {
      const m = new Map();
      for (const [k, l] of [['y', 'y'], ['o', 'o'], ['rp', 'p'], ['r', 'r']]) for (const id of (F && F[k]) || []) m.set(String(id), l);
      return (ccMap = m);
    }).catch(() => (ccMap = new Map()));
    return ccP;
  }
  const CC_SEL = '.cc-card h3 a[href^="#/circuit/"], .cc-sclist a[href^="#/circuit/"], .cit-list a[href^="#/circuit/"], a.op-cite[href^="#/circuit/"], .sx-list a[href^="#/circuit/"], .lcf-auto a[href^="#/circuit/"]';
  function decorateCC(root) {
    if (!ccMap || !root || !root.querySelectorAll) return;
    root.querySelectorAll(CC_SEL).forEach(a => {
      if (a.dataset.lcf) return;
      a.dataset.lcf = '1';
      if (a.closest('.lcf-off, .cit-flagwrap')) return;
      const m = /^#\/circuit\/[a-z0-9]+\/\d{4}\/(\d+)/.exec(a.getAttribute('href') || '');
      const k = m && ccMap.get(m[1]);
      if (k) a.insertAdjacentHTML('afterend', `<span class="lcf lcf-${k}" role="img" aria-label="${esc(CC_FLAG[k][0])}" title="${esc(CC_FLAG[k][1])}"></span>`);
    });
  }

  // links that get a flag: list rows (a.t), the opinion's citations and table of authorities, search results
  const SEL = 'a.t[href^="#/case/"], a.op-cite[href^="#/case/"], .sx-list a[href^="#/case/"], .cit-list a[href^="#/case/"], .lcf-auto a[href^="#/case/"]';
  const idOf = a => { try { return decodeURIComponent(a.getAttribute('href').slice(7).split('?')[0]); } catch (e) { return ''; } };
  function decorate(root) {
    if (!flagMap || !root || !root.querySelectorAll) return 0;
    let n = 0;
    root.querySelectorAll(SEL).forEach(a => {
      if (a.dataset.lcf) return;
      a.dataset.lcf = '1';
      if (a.closest('.lcf-off, .cit-flagwrap, .rc-table')) return;   // the brief checker has its own status column
      const b = badge(idOf(a));
      if (b) { a.insertAdjacentHTML('afterend', b); n++; }
    });
    return n;
  }
  // watch the page: decorate whatever the router or a module draws, once the flag index is in
  let queued = false;
  function schedule() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      const app = document.getElementById('app');
      if (!app) return;
      if (app.querySelector(CC_SEL)) { if (ccMap) decorateCC(app); else ccFlags().then(() => decorateCC(document.getElementById('app'))); }
      if (!app.querySelector(SEL)) return;
      if (flagMap) decorate(app); else flags().then(() => decorate(document.getElementById('app')));
    });
  }
  function watch() {
    const app = document.getElementById('app');
    if (!app || typeof MutationObserver === 'undefined') return;
    // href: an opinion's link to a reporter page becomes a link to the decision here once that is looked up (app-opinion.js)
    new MutationObserver(schedule).observe(app, { childList: true, subtree: true, attributes: true, attributeFilter: ['href'] });
    schedule();
  }

  /* ---------------------------------------------------------------- relies on overruled precedent */
  function atRiskHtml(c, rows, byId) {
    if (!rows || !rows.length) return '';
    const name = id => { const k = byId && byId.get(id); return k ? k.n : id; };
    const link = id => id ? `<a href="#/case/${esc(id)}">${esc(name(id))}</a>` : '';
    const head = rows.length === 1
      ? `Relies on ${esc(name(rows[0][0]))}, overruled ${rows[0][3] ? 'in part ' : ''}in ${esc(rows[0][2])}`
      : `Relies on ${rows.length} precedents later overruled`;
    const items = rows.map(r => {
      const [pid, gid, year, part, depth, , snip] = r;
      return `<li><p class="cit-why-h">${link(pid)} is discussed in ${fmt(depth)} sentence${depth === 1 ? '' : 's'} of this case. ${gid ? link(gid) : 'A later decision'} overruled it${part ? ' in part' : ''} in ${esc(year)}.</p>${snip ? `<blockquote class="cit-quote">${esc(snip)}</blockquote>` : ''}</li>`;
    }).join('');
    return `<div class="cit-flagwrap lcf-risk"><button type="button" class="cit-flag cit-risk" aria-expanded="false" title="Computed from the citator, not editorial. Click for details."><i></i>${head}<span class="cit-i" aria-hidden="true">i</span></button>
      <div class="cit-pop" hidden><ul class="lcf-risk-list">${items}</ul><p class="cit-note"><b>Computed, not editorial.</b> This case discussed each precedent above in three or more sentences before the Court overruled it in full, the two decisions deal with the same kind of question (Supreme Court Database issue area), and its majority opinion did not distinguish, question or limit it. The holding may rest on other grounds, and the count includes sentences in concurrences and dissents. Read the passages, and check whether later decisions still follow this case, before relying on it.</p></div></div>`;
  }

  /* ---------------------------------------------------------------- following */
  const FKEY = 'cl-following';
  const store = {
    get() { try { const v = JSON.parse(localStorage.getItem(FKEY)); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; } catch (e) { return {}; } },
    set(v) { try { localStorage.setItem(FKEY, JSON.stringify(v)); return true; } catch (e) { return false; } }
  };
  const followCount = () => Object.keys(store.get()).length;
  function loadCitatorYear(year) {
    return data('citator-index', 'CITATOR_INDEX').catch(() => []).then(ix => (ix || []).includes(String(year))
      ? loadScript(`data/citator/${year}.js`).catch(() => {}) : null).then(() => window.CITATOR || {});
  }
  function loadRisk() { return data('at-risk', 'AT_RISK').catch(() => ({})); }
  // the snapshot kept for a followed case: only what the citator says, so a later rebuild can be compared with it
  function snapshot(rec, risk, flag) {
    return { s: (rec && rec.s) || '', n: (rec && rec.n) || 0, dp: (rec && rec.dp) || 0, a: (risk || []).length, f: flag || '', l: ((rec && rec.l) || []).map(r => r[0]).slice(0, 60), t: Date.now() };
  }
  const STATUS = { r: 'overruled', o: 'limited', y: 'questioned', g: 'followed', '': 'no treatment signal' };
  function changes(old, now) {
    if (!old) return [];
    const out = [];
    if ((old.s || '') !== (now.s || '')) out.push({ k: 'neg', t: `Treatment changed from ${STATUS[old.s || ''] || old.s} to ${STATUS[now.s || ''] || now.s}` });
    if (now.n > old.n) out.push({ k: 'new', t: `${fmt(now.n - old.n)} more later decision${now.n - old.n === 1 ? '' : 's'} cite${now.n - old.n === 1 ? 's' : ''} it` });
    if (now.dp > old.dp) out.push({ k: 'new', t: `${fmt(now.dp - old.dp)} more discuss${now.dp - old.dp === 1 ? 'es' : ''} it in depth` });
    if (now.a > old.a) out.push({ k: 'neg', t: 'Now relies on a precedent the Court has overruled' });
    const seen = new Set(old.l || []), fresh = (now.l || []).filter(id => !seen.has(id));
    if (fresh.length && !(now.n > old.n)) out.push({ k: 'new', t: `${fmt(fresh.length)} new decision${fresh.length === 1 ? '' : 's'} among those that discuss it most` });
    return out;
  }
  const changeHtml = ch => ch.length ? `<ul class="lcf-changes">${ch.map(x => `<li class="lcf-ch-${x.k}">${esc(x.t)}</li>`).join('')}</ul>` : '';

  function followBox(c, snap) {
    const F = store.get(), old = F[c.id];
    const ch = old ? changes(old, snap) : [];
    return `<div class="lcf-follow">${old
      ? `<button type="button" class="btn btn-ghost btn-sm" data-follow="off" aria-pressed="true" title="Stop following this case">Following</button>
         ${ch.length ? `<span class="lcf-follow-new">Since you last looked (${esc(new Date(old.t).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }))}):</span>${changeHtml(ch)}<button type="button" class="btn btn-ghost btn-sm" data-follow="seen">Mark as seen</button>`
           : '<span class="muted-line lcf-follow-note">No change in its citator record since you last looked.</span>'}`
      : `<button type="button" class="btn btn-ghost btn-sm" data-follow="on" aria-pressed="false" title="Keep a note of this case's citator record in this browser and show what changes">Follow this case</button>`}
      <a class="lcf-follow-all" href="#/following">Followed cases${followCount() ? ` (${followCount()})` : ''}</a></div>`;
  }

  // c: the case; byId: the site's case map; alive(): false once the reader has left the page; named(ids): when byId holds them
  function mountCase(c, byId, alive, named) {
    const year = parseInt(String(c.y || '').slice(0, 4), 10);
    const anchor = document.getElementById('case-citator');
    if (!anchor) return;
    let box = document.getElementById('case-lcf');
    if (!box) { box = document.createElement('div'); box.id = 'case-lcf'; anchor.insertAdjacentElement('afterend', box); }
    Promise.all([year ? loadCitatorYear(year) : Promise.resolve({}), loadRisk().then(R => { const r = (R || {})[c.id]; return named(r ? r.flatMap(x => [x[0], x[1]]) : []).then(() => R); }), flags()]).then(([CT, RISK]) => {
      if (!alive()) return;
      const rec = CT[c.id] || null, risk = (RISK || {})[c.id] || null;
      const snap = snapshot(rec, risk, flagOf(c.id));
      const draw = () => {
        box.innerHTML = (flagOf(c.id) === 'r' || flagOf(c.id) === 'p' ? '' : atRiskHtml(c, risk, byId)) + followBox(c, snap);
        const b = box.querySelector('.cit-risk'), pop = box.querySelector('.lcf-risk .cit-pop');
        if (b) b.addEventListener('click', () => { const open = pop.hidden; pop.hidden = !open; b.setAttribute('aria-expanded', String(open)); });
        box.querySelectorAll('[data-follow]').forEach(x => x.addEventListener('click', () => {
          const F = store.get(), act = x.dataset.follow;
          if (act === 'off') delete F[c.id];
          else F[c.id] = Object.assign(snap, { n0: c.n, c0: c.cit || '', y: year || 0 });
          if (!store.set(F)) { x.textContent = 'This browser’s storage is full or blocked'; return; }
          draw();
        }));
      };
      draw();
    });
    // the most-cited passages sit with the opinion (app-opinion.js); a case with no Opinion tab shows them at the top of
    // its Citations tab instead, so the Overview opens on the summary
    if (!(window.LC_OPINION && window.LC_OPINION.has(c.id))) {
      const cp = document.querySelector('#case-article [data-panel="citations"]');
      if (cp) keyPassages(c, cp, alive);
    }
  }

  /* Key pages and passages (data/key-passages.js, scripts/build_key_passages.py): the pages of this decision that later
     decisions pin-cite most, and the sentences they quote most, in the Court's own words. */
  // [kind, justice] of the opinion a quotation comes from (build_key_passages.py)
  const who = ([k, j]) => k === 'majority' ? 'Opinion of the Court' : k === 'dissent' ? (j ? `Justice ${j}, dissenting` : 'A dissent')
    : k === 'concurrence' ? (j ? `Justice ${j}, concurring` : 'A concurrence') : (j ? `Justice ${j}, concurring or dissenting in part` : 'An opinion concurring or dissenting in part');
  // the box itself, for a case and its KEY_PASSAGES record (also drawn in the opinion reader, app-opinion.js)
  function keyPassagesEl(c, k) {
    const el = document.createElement('details');
    el.id = 'case-keyp'; el.className = 'lcf-keyp';
    // page numbers link into the Opinion tab; a case with no opinion text on the site has nowhere to link them to
    const linked = !!(window.LC_OPINION && window.LC_OPINION.has(c.id));
    const page = p => linked ? `<a href="#/case/${c.id}?tab=opinion&pg=${p}">page ${p}</a>` : `page ${p}`;
    const many = n => `${n} later decision${n === 1 ? '' : 's'}`;
    const nq = (k.q || []).length, ng = (k.g || []).length;
    const count = [nq ? `${nq} passage${nq === 1 ? '' : 's'}` : '', ng ? `${ng} page${ng === 1 ? '' : 's'}` : ''].filter(Boolean).join(', ');
    el.innerHTML = `<summary><h3>Most-cited pages and passages</h3>${count ? `<span class="m">${count}</span>` : ''}</summary>
        ${ng ? `<p class="lcf-keyp-pages">Later Supreme Court decisions pin-cite ${k.g.map(([p, n]) => `${page(p)} <span class="m" title="${esc(many(n))}">(${n})</span>`).join(', ')}.</p>` : ''}
        ${nq ? `<ol class="lcf-keyp-q">${k.q.map(([q, n, p, , w]) => `<li><blockquote>“${esc(q)}”</blockquote><div class="m">${w ? `<b class="lcf-keyp-who${w[0] === 'majority' ? '' : ' sep'}">${esc(who(w))}</b> · ` : ''}Quoted in ${esc(many(n))}${p ? ` · ${page(p)}` : ''}</div></li>`).join('')}</ol>` : ''}
        <p class="m">Counted from later majority opinions that cite this case. Each passage is labelled with the opinion it comes from; read it in context before relying on it.</p>`;
    return el;
  }
  // into: element the box goes at the top of (the Citations tab of a case with no opinion text)
  function keyPassages(c, into, alive) {
    // one file per decade of decisions (data/key-passages/<decade>.js), so a case page loads only its own decade
    const dec = Math.floor((+c.y || 0) / 10) * 10;
    const loaded = keyPassages.done || (keyPassages.done = new Set());
    (!dec ? Promise.resolve() : loaded.has(dec) ? Promise.resolve() : loadScript(`data/key-passages/${dec}.js`).then(() => loaded.add(dec)))
      .catch(() => {}).then(() => window.KEY_PASSAGES || {}).then(K => {
      const k = (K || {})[c.id];
      if (!alive() || !k || !into.isConnected || document.getElementById('case-keyp')) return;
      into.insertBefore(keyPassagesEl(c, k), into.firstChild);
    });
  }

  function viewFollowing() {
    const app = document.getElementById('app');
    const F = store.get(), ids = Object.keys(F);
    const tabs = window.LexResearch && LexResearch.trailTabs ? LexResearch.trailTabs('following') : '';
    const head = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a><span>/</span><span>Following</span></div>
      <h1>Following</h1><p>Cases, doctrines, statutes, circuit splits and searches you follow, with what changed since you last looked. Kept in this browser only. Follow a case from the button under its treatment flag, a doctrine, statute or split from the button near the top of its page, and a search of the opinions from its results.</p>${tabs}</div>`;
    // doctrines, statutes, splits and courts of appeals news come from app-alerts.js (LexFollow), drawn under the cases
    const more = () => { const el = document.getElementById('lfw-more'); if (!el) return; (window.LexFollow ? Promise.resolve() : (window.LexCore ? LexCore.loadScriptOnce('app-alerts.js') : Promise.reject())).then(() => window.LexFollow && LexFollow.section(el)).catch(() => {}); };
    if (!ids.length) {
      app.innerHTML = `<div class="fade-in">${head}<div class="wrap"><div class="empty"><h3>You aren’t following any cases</h3><p>Open a case and choose “Follow this case”. When later decisions cite it, question it or overrule it, this page will say so after the site’s next data update.</p></div><div id="lfw-more"></div></div></div>`;
      more();
      return;
    }
    app.innerHTML = `<div class="fade-in">${head}<div class="loading" role="status"><div class="spinner"></div><p>Checking ${ids.length} case${ids.length === 1 ? '' : 's'}…</p></div></div>`;
    const years = [...new Set(ids.map(id => F[id].y).filter(Boolean))];
    Promise.all([data('caseindex', 'CASE_INDEX').catch(() => null), loadRisk(), flags()]).then(([IX, RISK]) => {
      const byId = new Map(((IX && IX.n) || []).map(e => [e[0], e]));
      const ys = new Set(years);
      ids.forEach(id => { const e = byId.get(id); if (e && e[3]) ys.add(e[3]); });
      // a case's citator file is the year of its decision; CASE_INDEX gives the year, and the term may be a year earlier
      const tryYears = [...ys].flatMap(y => [y, y - 1]);
      return Promise.all(tryYears.map(y => loadCitatorYear(y))).then(() => [byId, RISK]);
    }).then(([byId, RISK]) => {
      const CT = window.CITATOR || {};
      const rows = ids.map(id => {
        const e = byId.get(id) || [id, F[id].n0 || id, F[id].c0 || '', ''];
        const now = snapshot(CT[id], (RISK || {})[id], flagOf(id));
        return { id, e, ch: changes(F[id], now), old: F[id] };
      }).sort((a, b) => b.ch.length - a.ch.length || String(a.e[1]).localeCompare(String(b.e[1])));
      const nCh = rows.filter(r => r.ch.length).length;
      app.innerHTML = `<div class="fade-in">${head}<div class="wrap">
        <div class="toolbar"><div class="count"><b>${rows.length}</b> followed · <b>${nCh}</b> with changes</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">${nCh ? '<button class="btn btn-ghost btn-sm" id="lcf-seen-all">Mark all as seen</button>' : ''}<button class="btn btn-ghost btn-sm" id="lcf-report">Research report</button></div></div>
        <ul class="mini-list lcf-following">${rows.map(r => `<li><a class="t" href="#/case/${esc(r.id)}">${esc(r.e[1])}</a><div class="m">${esc(r.e[2] || '')}${r.e[3] ? ' · ' + esc(r.e[3]) : ''} · followed since ${esc(new Date(r.old.t).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }))}
          <button type="button" class="lcf-x" data-unfollow="${esc(r.id)}" aria-label="Stop following ${esc(r.e[1])}" title="Stop following">×</button></div>${r.ch.length ? changeHtml(r.ch) : ''}</li>`).join('')}</ul>
        <p class="attrib">Changes come from the site’s citator (computed from later Supreme Court opinions) and its list of overruled decisions, compared with the record when you followed the case or last marked it seen. They appear after the site’s data is rebuilt.</p><div id="lfw-more"></div></div></div>`;
      decorate(app);
      more();
      app.querySelectorAll('[data-unfollow]').forEach(b => b.addEventListener('click', () => { const G = store.get(); delete G[b.dataset.unfollow]; store.set(G); viewFollowing(); }));
      const all = document.getElementById('lcf-seen-all');
      if (all) all.addEventListener('click', () => {
        const G = store.get();
        rows.forEach(r => { if (G[r.id]) G[r.id] = Object.assign(snapshot(CT[r.id], (RISK || {})[r.id], flagOf(r.id)), { n0: G[r.id].n0, c0: G[r.id].c0, y: G[r.id].y }); });
        store.set(G); viewFollowing();
      });
      document.getElementById('lcf-report').addEventListener('click', () => report(rows.map(r => r.id), 'Followed cases', app));
    }).catch(() => { app.innerHTML = `<div class="fade-in">${head}<div class="wrap"><p class="muted-line">Couldn’t load the citator. Check your connection and reload.</p></div></div>`; });
  }

  /* ---------------------------------------------------------------- research report */
  // ids: case ids; title: the list's name; into: element to draw into (defaults to #app)
  function report(ids, title, into) {
    const el = into || document.getElementById('app');
    el.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Building the report…</p></div>';
    Promise.all([data('caseindex', 'CASE_INDEX'), data('case_impact', 'CASE_IMPACT').catch(() => null), loadRisk(), flags(),
      data('precedents-index', 'PRECEDENTS_INDEX').catch(() => [])]).then(([IX, IMP, RISK, , PI]) => {
      const byId = new Map(IX.n.map(e => [e[0], e]));
      const list = ids.map(id => byId.get(id)).filter(Boolean);
      const years = [...new Set(list.map(e => e[3]).flatMap(y => [y, y - 1]))];
      const pyears = years.filter(y => (PI || []).includes(String(y)) || (PI || []).includes(y));
      return Promise.all([...years.map(y => loadCitatorYear(y)), ...pyears.map(y => loadScript(`data/precedents/${y}.js`).catch(() => {}))])
        .then(() => ({ byId, list, IMP, RISK }));
    }).then(({ byId, list, IMP, RISK }) => {
      const CT = window.CITATOR || {}, PR = window.PRECEDENTS || {};
      const have = new Set(list.map(e => e[0]));
      // cases cited with the list: precedents relied on, later citing cases and related decisions of each case, counted
      const together = new Map();
      for (const e of list) {
        const p = PR[e[0]];
        if (!p) continue;
        for (const k of ['c', 'b', 'r']) for (const x of p[k] || []) {
          const id = Array.isArray(x) ? x[0] : x;
          if (!id || have.has(id) || !byId.has(id)) continue;
          const t = together.get(id) || { n: 0, from: new Set() };
          t.n++; t.from.add(e[0]); together.set(id, t);
        }
      }
      const sugg = [...together].filter(([, t]) => t.from.size >= Math.min(2, list.length)).sort((a, b) => b[1].from.size - a[1].from.size || b[1].n - a[1].n).slice(0, 12);
      const cites = id => IMP && IMP.c && IMP.c[id] ? IMP.c[id][0] : '';
      const negative = list.filter(e => ['r', 'p', 'd', 'o', 'y', 'a'].includes(flagOf(e[0])));
      const today = new Date().toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
      const rowsHtml = list.map(e => {
        const rec = CT[e[0]], risk = (RISK || {})[e[0]] || [];
        const st = flagOf(e[0]);
        const status = st ? FLAG[st][0] : rec && rec.s === 'g' ? 'Followed' : 'No signal';
        return `<tr><td><a href="#/case/${esc(e[0])}">${esc(e[1])}</a> ${badge(e[0])}</td><td>${esc(e[2] || '')}</td><td>${esc(e[3] || '')}</td><td>${esc(e[4] || '')}</td>
          <td>${esc(status)}${risk.length ? `<div class="m">Relies on ${risk.map(r => esc((byId.get(r[0]) || [, r[0]])[1])).join('; ')}</div>` : ''}</td><td class="num">${rec ? fmt(rec.n) : '—'}</td><td class="num">${rec ? fmt(rec.dp || 0) : '—'}</td><td class="num">${cites(e[0]) === '' ? '—' : fmt(cites(e[0]))}</td></tr>`;
      }).join('');
      const csv = '﻿case,citation,year,vote,status,relies on overruled,later SC decisions citing,discussed in depth,citations (all)\n' + list.map(e => {
        const rec = CT[e[0]], st = flagOf(e[0]), risk = (RISK || {})[e[0]] || [];
        return [e[1], e[2] || '', e[3] || '', e[4] || '', st ? FLAG[st][0] : rec && rec.s === 'g' ? 'Followed' : 'No signal', risk.map(r => (byId.get(r[0]) || [, r[0]])[1]).join('; '), rec ? rec.n : '', rec ? rec.dp || 0 : '', cites(e[0])]
          .map(v => /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : v).join(',');
      }).join('\n');
      el.innerHTML = `<article class="lcf-report fade-in">
        <div class="page-head"><h1>Research report: ${esc(title || 'Cases')}</h1><p>${fmt(list.length)} case${list.length === 1 ? '' : 's'} · prepared ${esc(today)} from Lex Constitutio’s public data.</p>
          <div class="lcf-report-tools"><button class="btn btn-ghost btn-sm" onclick="window.print()">Print or save as PDF</button><a class="btn btn-ghost btn-sm" download="research-report.csv" href="data:text/csv;charset=utf-8,${encodeURIComponent(csv)}">Download CSV</a></div></div>
        <section><h2>Check first</h2>${negative.length ? `<p>${negative.length} case${negative.length === 1 ? ' has' : 's have'} negative treatment or rel${negative.length === 1 ? 'ies' : 'y'} on overruled precedent:</p><ul class="mini-list">${negative.map(e => `<li><a class="t" href="#/case/${esc(e[0])}">${esc(e[1])}</a><div class="m">${esc(FLAG[flagOf(e[0])][1])}</div></li>`).join('')}</ul>` : '<p>No case in the list is flagged as overruled, limited, questioned or relying on overruled precedent.</p>'}</section>
        <section><h2>The cases</h2><div class="table-wrap"><table class="lcf-table"><thead><tr><th>Case</th><th>Citation</th><th>Year</th><th>Vote</th><th>Status</th><th>Later Supreme Court decisions citing</th><th>Discussed in depth</th><th>Citations, all sources</th></tr></thead><tbody>${rowsHtml}</tbody></table></div></section>
        ${sugg.length ? `<section><h2>Often cited with these cases</h2><p class="muted-line">Supreme Court decisions linked to ${list.length > 1 ? 'two or more cases in the list' : 'this case'} (as a precedent relied on, a later decision citing it, or a related decision)${list.length > 1 ? ' and not in it' : ''}.</p><ul class="mini-list">${sugg.map(([id, t]) => { const e = byId.get(id); return `<li><a class="t" href="#/case/${esc(id)}">${esc(e[1])}</a><div class="m">${esc(e[2] || '')}${e[3] ? ' · ' + esc(e[3]) : ''} · linked to ${list.length > 1 ? `${t.from.size} case${t.from.size === 1 ? '' : 's'} in the list` : 'this case'}</div></li>`; }).join('')}</ul></section>` : ''}
        <p class="attrib">Status and counts come from the site’s citator, computed from later Supreme Court opinions (not editorial), and its verified list of overruled decisions. “Citations, all sources” counts citing Supreme Court decisions, appellate opinions and articles in the site’s data. Confirm every authority in the opinions themselves before relying on it.</p>
      </article>`;
      decorate(el);
    }).catch(() => { el.innerHTML = '<p class="muted-line">Couldn’t build the report. Check your connection and try again.</p>'; });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watch); else watch();
  const ccFlagOf = id => ccMap ? ccMap.get(String(id)) || '' : '';
  window.LexFlags = { flags, flagOf, badge, decorate, mountCase, keyPassages, keyPassagesEl, viewFollowing, report, followCount, FLAG, ccFlags, ccFlagOf, CC_FLAG,
    _test: { changes, snapshot, atRiskHtml } };
})();
