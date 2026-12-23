/* State session laws: the laws named in the state codes' history lines ("Source: P.A. 97-1108", "Acts 2023, 88th Leg.,
   R.S., Ch. 765"), each with the sections it enacted, amended or repealed. Built by scripts/state_session_laws.py into
   usc/state-laws/<st>/<n>.js (USC_STATE_LAWS["<st>/<n>"], 64 files per state, a law is in file fnv1a(id) % 64),
   usc/state-laws/<st>/index.js (every law of a state) and usc/state-laws/rules.js (the patterns, from
   data/state_laws/rules.json, which this file applies the same way as the build).

   Routes: #/state-laws (states), #/state-laws/<st> (a state's laws by year), #/state-law/<st>/<id> (one law).
   Code section pages: mountSection() puts "Enacted by ..." under a state section's heading, with the named state act
   the section is part of, and linkHist() links the history lines. */
(function () {
  'use strict';
  const C = window.LexCore;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const R2 = 'https://statutes.lexconstitutio.com/usc/';
  const base = () => window.USC_ACTS_BASE || R2;
  const V = () => 'v=' + (window.LC_VER || '');
  const NB = 64;
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('The session law data could not be loaded right now.')); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  function fnv(s) {
    let h = 0x811c9dc5;
    for (const b of new TextEncoder().encode(s)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
    return h >>> 0;
  }
  const rulesP = () => script(`${base()}state-laws/rules.js?${V()}`, () => window.USC_STATE_LAW_RULES);
  const index = st => script(`${base()}state-laws/${st}/index.js?${V()}`, () => (window.USC_STATE_LAWS_INDEX || {})[st]);
  const law = (st, id) => script(`${base()}state-laws/${st}/${fnv(id) % NB}.js?${V()}`, () => (window.USC_STATE_LAWS || {})[`${st}/${fnv(id) % NB}`]).then(B => B[id] || null);
  const states = () => window.USC_STATES ? Promise.resolve(window.USC_STATES) : script(`${base()}data/states.js?${V()}`, () => window.USC_STATES);

  /* ------------------------------------------------------------ the parser (same as scripts/state_session_laws.py) */
  const ORD = { First: '1', Second: '2', Third: '3', Fourth: '4', Fifth: '5', Sixth: '6', Seventh: '7', Eighth: '8' };
  const ADDED = /\b(?:added|enacted|en\.|new|created|adopted|add\.)\b|^as added|\(NEW\)/i;
  const REPEALED = /\b(?:repealed|rep\.|rp\.?|\(RP\)|\(RPR\))/i;
  let RX = null;
  const compile = R => (RX = { last: new Set(R.lastOnly || []), st: Object.fromEntries(Object.entries(R.states).map(([st, rules]) => [st, rules.map(r => [new RegExp(r.re, 'g'), r])])) });
  function year(rule, g, carry) {
    const how = rule.year || '', y = g.y || '';
    const two = v => (v > 30 ? 1900 + v : 2000 + v);
    if (how === 'y' && y) return y.length === 4 ? +y : two(+y);
    if (how === 'yy' && g.yy) return two(+g.yy);
    if (how === 'fl') { const m = /^(\d{2}|\d{4})-/.exec(g.n || ''); if (m) return +m[1] > 999 ? +m[1] : two(+m[1]); return y ? +y : carry; }
    if (how.startsWith('ga:')) { const n = +(g.ga || g.leg || 0); return n ? +how.slice(3) + 2 * n : carry; }
    return carry;
  }
  function session(st, g) {
    if (st === 'tx') { const m = /(\d)\w\w C\.S\./.exec(g.ses || ''); return m ? `-${m[1]}cs` : ''; }
    if (st === 'ut') { const m = /^(\w+) Special Session/.exec(g.ses || ''); return m ? `-ss${ORD[m[1]] || ''}` : ''; }
    if (st === 'wv') { const m = /^(?:(\d)\^?\w\w )?Ex/.exec(g.ses || ''); return m ? `-es${m[1] || ''}` : ''; }
    if (st === 'la') return g.ex ? `-es${(g.x || '').slice(0, 1)}` : '';
    if (st === 'ca') return g.x ? `-es${g.x[0]}` : '';
    if (st === 'va') return g.sp ? `-sp${g.sp.toLowerCase()}` : '';
    if (st === 'wa') { const m = /(\d)?\w*\s*(ex|sp)\./.exec(g.sp || ''); return m ? `-${m[2]}${m[1] || ''}` : ''; }
    return '';
  }
  const fill = (tpl, g) => tpl.replace(/\{(\w+)\}/g, (_, k) => g[k] || '');
  function parse(st, text) {
    const R = RX && RX.st[st];
    if (!R || !text) return [];
    const hits = [];
    for (const [rx, rule] of R) { rx.lastIndex = 0; let m; while ((m = rx.exec(text))) { hits.push([m.index, -(m[0].length), m, rule]); if (!m[0].length) rx.lastIndex++; } }
    hits.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const out = []; let end = -1, carry = 0, prev = 0;
    for (const [start, , m, rule] of hits) {
      if (start < end) continue;
      const raw = m.groups || {}, g = {};
      for (const k of Object.keys(raw)) g[k] = raw[k] || '';
      if (rule.carry) { if (!carry) continue; g.y = String(carry); }
      const y = year(rule, g, carry);
      if (y) carry = y;
      let Y = g.y || '';
      if (Y.length === 2) Y = String(y);
      const k0 = g.k || '';
      Object.assign(g, { Y, y: g.y || (y ? String(y) : ''), kb: { House: 'hb', Senate: 'sb' }[k0] || '', K: { a: 'Act', c: 'ch.' }[k0] || '',
        c: g.n ? `c${g.n}` : `lb${g.lb || ''}`, cl: g.n ? `c. ${g.n}` : `LB ${g.lb || ''}`, s: session(st, g), xl: g.ex || (st === 'ca' && g.x) ? `${g.x ? g.x + ' ' : ''}Ex. Sess., ` : '',
        k: st === 'me' ? (k0.includes('P&') ? 'psl' : 'pl') : k0 });
      const id = fill(rule.id, g).toLowerCase();
      const label = fill(rule.label, Object.assign({}, g, { k: k0, ses: st === 'tx' && g.ses ? g.ses + ', ' : (g.ses || '') })).replace(/\^/g, '').replace(/\s+/g, ' ').replace(/\s+,/g, ',').trim()
        .replace(/\b(\d*)([123])th\b/g, (w, a, d) => a.endsWith('1') ? w : a + d + { 1: 'st', 2: 'nd', 3: 'rd' }[d]);
      if (y && (y < 1770 || y > new Date().getUTCFullYear() + 1)) { end = prev = m.index + m[0].length; continue; }   // a misprinted year names no real law
      const before = text.slice(prev, start), mend = start + m[0].length;
      const after = rule.verbAfter ? text.slice(mend, mend + 40).split(';')[0].split('. ')[0] : '';
      const v = /repealed and (?:added|re-?enacted)/i.test(after || before.slice(-60)) ? 'e' : REPEALED.test(after || before.slice(-60)) ? 'r' : (ADDED.test(after || before.slice(-60)) || (!out.length && !RX.last.has(st))) ? 'e' : 'a';
      out.push([id, label, y || 0, v, start, mend]);
      end = mend; prev = mend;
    }
    return out;
  }
  // the history line a section prints (scripts/state_session_laws.line_of)
  const lineOf = s => s.src && !/^<a /.test(s.src) && !/Public\.Resource\.Org/.test(s.src) ? s.src.replace(/<[^>]+>/g, '').replace(/&amp;/g, '&') : (s.hist || []).map(h => h[0]).join('; ');

  /* ------------------------------------------------------------ links */
  const lawHref = (st, id) => `#/state-law/${st}/${encodeURIComponent(id)}`;
  // history text (plain text inside HTML) with each session law it names linked to that law's page
  function linkHist(st, html) {
    if (!RX || !RX.st[st]) return html;
    let depth = 0;
    return String(html || '').split(/(<[^>]+>)/).map(part => {
      if (part[0] === '<') { if (/^<a\b/i.test(part)) depth++; else if (/^<\/a>/i.test(part)) depth = Math.max(0, depth - 1); return part; }
      if (depth) return part;
      const text = part.replace(/&amp;/g, '&'), P = parse(st, text);
      if (!P.length) return part;
      let o = '', at = 0;
      for (const [id, label, , , a, b] of P) o += esc(text.slice(at, a)) + `<a class="act-ref" href="${lawHref(st, id)}" title="${esc(label)}: the sections it changed">${esc(text.slice(a, b))}</a>`, at = b;
      return o + esc(text.slice(at));
    }).join('');
  }
  const ready = () => RX ? Promise.resolve(RX) : rulesP().then(compile);
  // under a state section's heading: the law that enacted it (or, where the code lists only the latest laws, the
  // latest), and the named state act the section is part of (scripts/build_state_acts.py)
  function mountSection(line, st, t, k, s, pidx) {
    if (!line || !s) return;
    Promise.all([ready().catch(() => null), window.LexActs && window.LexActs.stateActsAt ? window.LexActs.stateActsAt(t, pidx).catch(() => []) : []]).then(([R, acts]) => {
      if (!line.isConnected && line.isConnected !== undefined) return;
      const P = R ? parse(st, lineOf(s)) : [], bits = [];
      if (acts && acts.length) { const a = acts[acts.length - 1]; bits.push(`Part of the <a href="${a.href}">${esc(a.name)}</a>`); }
      const last = RX && RX.last.has(st);
      const e = P.find(x => x[3] === 'e'), z = P[P.length - 1];
      if (!last && e) bits.push(`enacted by <a href="${lawHref(st, e[0])}">${esc(e[1])}</a>${P.length > 1 ? `, amended by ${fmt(P.filter(x => x[3] === 'a').length)} later law${P.filter(x => x[3] === 'a').length === 1 ? '' : 's'}` : ''}`);
      else if (z) bits.push(`${last ? 'latest change' : 'last named'}: <a href="${lawHref(st, z[0])}">${esc(z[1])}</a>`);
      if (!bits.length) return;
      line.innerHTML = `<span>${bits.join(' · ').replace(/^./, c => c.toUpperCase())}</span>`;   // one child: the line is a flex row
      line.hidden = false;
    });
  }

  /* ------------------------------------------------------------ pages */
  const STNAME = { al: 'Alabama', ak: 'Alaska', az: 'Arizona', ar: 'Arkansas', ca: 'California', co: 'Colorado', ct: 'Connecticut', de: 'Delaware', dc: 'District of Columbia', fl: 'Florida', ga: 'Georgia', hi: 'Hawaii', id: 'Idaho', il: 'Illinois', in: 'Indiana', ia: 'Iowa', ks: 'Kansas', ky: 'Kentucky', la: 'Louisiana', me: 'Maine', md: 'Maryland', ma: 'Massachusetts', mi: 'Michigan', mn: 'Minnesota', ms: 'Mississippi', mo: 'Missouri', mt: 'Montana', ne: 'Nebraska', nv: 'Nevada', nh: 'New Hampshire', nj: 'New Jersey', nm: 'New Mexico', ny: 'New York', nc: 'North Carolina', nd: 'North Dakota', oh: 'Ohio', ok: 'Oklahoma', or: 'Oregon', pa: 'Pennsylvania', ri: 'Rhode Island', sc: 'South Carolina', sd: 'South Dakota', tn: 'Tennessee', tx: 'Texas', ut: 'Utah', vt: 'Vermont', va: 'Virginia', wa: 'Washington', wv: 'West Virginia', wi: 'Wisconsin', wy: 'Wyoming' };
  const VERB = { e: 'Enacted or added', a: 'Amended', r: 'Repealed' };
  // links to the bill a law came from rather than the law itself (California, Texas, Virginia from 2025)
  const BILL = /leginfo\.legislature\.ca\.gov\/faces\/billNavClient|capitol\.texas\.gov\/tlodocs|lis\.virginia\.gov\/bill-details/;
  const head = (crumbs, h1, intro) => `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/code/states">State codes</a><span>/</span>${crumbs}</div><h1>${h1}</h1>${intro ? `<p>${intro}</p>` : ''}</div>`;
  const ATTRIB = '<p class="attrib">From the history lines the state codes on this site print under each section (the sources are on the State codes page). Each law is identified by how the code cites it; the law\'s own text is not on the site. "Enacted or added" means the first law in a section\'s line, or one the line marks as adding it.</p>';
  function secLabel(J, t, k) {
    const T = (J.titles || []).find(x => x.t === t) || {};
    if (J.short === 'ILCS') return `${T.num} ILCS ${k}`;
    if (!J.codes && /§$/.test(J.cite || '') && !/\d/.test(J.cite)) return `${J.cite} ${k}`;
    return `${J.codes ? (T.cite || T.h || J.short) : `${J.short} ${T.num || ''}`} § ${k}`.replace(/\s+/g, ' ');
  }
  function viewLaw(st, id) {
    const app = C.app;
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all([law(st, id), states()]).then(([L, S]) => {
      const J = S[st] || {};
      if (!L) { app.innerHTML = `<div class="fade-in prose">${head(`<a href="#/state-laws/${st}">${esc(STNAME[st] || st)}</a>`, esc(id), '')}<p>No section of the ${esc(J.name || 'state code')} on this site names this law in its history line.</p></div>`; return; }
      document.title = `${L.l} · ${STNAME[st] || st} · Lex Constitutio`;
      const by = { e: [], a: [], r: [] };
      for (const x of L.s) (by[x[2]] || by.a).push(x);
      const titles = new Map((J.titles || []).map(T => [T.t, T]));
      const list = xs => {
        const g = new Map();
        for (const x of xs) { if (!g.has(x[0])) g.set(x[0], []); g.get(x[0]).push(x); }
        return [...g].map(([t, ys]) => `<h3>${esc((titles.get(t) || {}).h || t)} <small>${fmt(ys.length)}</small></h3><ul class="code-hits">${ys.slice(0, 400).map(x => `<li><a href="#/code/${encodeURIComponent(x[0])}/${encodeURIComponent(x[1])}"><b>${esc(secLabel(J, x[0], x[1]))}</b></a></li>`).join('')}</ul>${ys.length > 400 ? `<p class="muted-line">The first 400 of ${fmt(ys.length)}.</p>` : ''}`).join('');
      };
      app.innerHTML = `<div class="fade-in"><div class="article act-page"><div>
        <div class="crumbs"><a href="#/code/states">State codes</a><span>/</span><a href="#/state-laws/${st}">${esc(STNAME[st] || st)} session laws</a></div>
        <h1>${esc(L.l)}</h1>
        <div class="publine">${esc([STNAME[st], L.y ? (st === 'il' || st === 'oh' ? `General Assembly of ${L.y}–${L.y + 1}` : String(L.y)) : '', `${fmt(L.s.length)} section${L.s.length === 1 ? '' : 's'} of the ${J.name || 'state code'}`].filter(Boolean).join(' · '))}</div>
        ${(L.nm || []).length ? `<p>Enacted the <b>${L.nm.map(esc).join('</b>, the <b>')}</b> (the name its short-title section gives).</p>` : ''}
        ${['e', 'a', 'r'].filter(v => by[v].length).map(v => `<h2>${VERB[v]} <small>${fmt(by[v].length)}</small></h2>${list(by[v])}`).join('')}
        ${ATTRIB}</div>
        <aside><div class="panel"><h4>Details</h4><dl class="kv"><dt>Cited as</dt><dd>${esc(L.l)}</dd>${L.y ? `<dt>Year</dt><dd>${L.y}</dd>` : ''}<dt>Sections</dt><dd>${fmt(L.s.length)}</dd></dl>
        ${L.u ? `<p><a class="link-arrow" href="${esc(L.u)}" target="_blank" rel="noopener">${BILL.test(L.u) ? 'The enacted bill' : 'The law'} at the state's site ↗</a></p>` : ''}</div>
        <div class="panel"><h4>More</h4><ul class="mini-list"><li><a class="t" href="#/state-laws/${st}">All ${esc(STNAME[st] || st)} session laws</a></li><li><a class="t" href="#/acts/states?st=${st}">${esc(STNAME[st] || st)} acts by name</a></li></ul></div></aside></div></div>`;
    }).catch(fail);
  }
  function viewState(st, params) {
    const app = C.app, q = (params.get('q') || '').trim().toLowerCase(), y = params.get('y') || '';
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all([index(st), states()]).then(([I, S]) => {
      const J = S[st] || {};
      document.title = `${STNAME[st] || st} session laws · Lex Constitutio`;
      const years = [...new Set(I.laws.map(r => r[2]).filter(Boolean))].sort((a, b) => b - a);
      let rows = I.laws;
      if (y) rows = rows.filter(r => String(r[2]) === y);
      if (q) rows = rows.filter(r => (r[1] + ' ' + (r[4] || '')).toLowerCase().includes(q));
      const show = (y || q ? rows : rows.filter(r => r[2] === years[0])).slice().sort((a, b) => b[2] - a[2] || a[1].localeCompare(b[1], 'en', { numeric: true }));
      app.innerHTML = `<div class="fade-in">${head(`<span>${esc(STNAME[st] || st)} session laws</span>`, `${esc(STNAME[st] || st)} session laws`,
        `The laws that the ${esc(J.name || 'state code')} names in its history lines, each with the sections it enacted, amended or repealed. ${fmt(I.laws.length)} laws; the history lines of ${fmt(I.parsed)} of the ${fmt(I.n)} sections read.`)}
        <section class="section">
          <form class="code-search" data-sl><select name="y" class="input" aria-label="Year"><option value="">${years.length ? 'Latest year' : 'All years'}</option>${years.map(v => `<option${String(v) === y ? ' selected' : ''}>${v}</option>`).join('')}</select><input type="search" name="q" class="input" value="${esc(q)}" placeholder="A law's citation or an act's name" aria-label="Find a session law"><button class="btn btn-primary">Find</button></form>
          <h2>${esc(y || (q ? 'Found' : String(years[0] || '')))} <small>${fmt(show.length)}</small></h2>
          <ul class="code-hits">${show.slice(0, 500).map(r => `<li><a href="${lawHref(st, r[0])}"><b>${esc(r[1])}</b> <span>${r[4] ? esc(r[4]) + ' · ' : ''}${fmt(r[3])} section${r[3] === 1 ? '' : 's'}</span></a></li>`).join('')}</ul>
          ${show.length > 500 ? '<p class="muted-line">The first 500, newest first. Pick a year or type a citation to narrow the list.</p>' : ''}
          ${ATTRIB}
        </section></div>`;
      const f = app.querySelector('[data-sl]');
      f.addEventListener('submit', e => { e.preventDefault(); const p = new URLSearchParams(); if (f.y.value) p.set('y', f.y.value); if (f.q.value.trim()) p.set('q', f.q.value.trim()); location.hash = `#/state-laws/${st}` + (p.toString() ? '?' + p : ''); });
      f.y.addEventListener('change', () => f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event('submit')));
    }).catch(fail);
  }
  function viewStates() {
    rulesP().then(R => states().then(S => {
      const have = Object.keys(R.states).filter(st => S[st]).sort((a, b) => (STNAME[a] || a).localeCompare(STNAME[b] || b));
      const not = Object.keys(S).filter(st => !R.states[st]).sort((a, b) => (STNAME[a] || a).localeCompare(STNAME[b] || b));
      document.title = 'State session laws · Lex Constitutio';
      C.app.innerHTML = `<div class="fade-in">${head('<span>Session laws</span>', 'State session laws', 'The session laws each state code on this site names in its history lines, with the sections each law enacted, amended or repealed.')}
        <section class="section"><ul class="code-hits">${have.map(st => `<li><a href="#/state-laws/${st}"><b>${esc(STNAME[st] || st)}</b> <span>${esc((S[st] || {}).name || '')}</span></a></li>`).join('')}</ul>
        ${not.length ? `<p class="muted-line">Not here yet: ${not.map(st => esc(STNAME[st] || st)).join(', ')}. ${'The site\'s copies of these codes print no history lines, or (Nevada) cite pages of the session laws rather than the laws themselves.'}</p>` : ''}
        ${ATTRIB}</section></div>`;
    })).catch(fail);
  }
  function fail(e) {
    C.app.innerHTML = `<div class="ui-error-card"><h1>The session laws couldn’t load</h1><p>${esc((e && e.message) || 'Please try again.')}</p><div class="ui-error-actions"><button type="button" class="btn btn-primary" onclick="location.reload()">Try again</button><a class="btn btn-ghost" href="#/code/states">State codes</a></div></div>`;
  }
  function view(seg, params) {
    if (seg[0] === 'state-law' && seg[1] && seg[2]) return viewLaw(seg[1], decodeURIComponent(seg[2]));
    if (seg[1]) return viewState(seg[1], params);
    return viewStates();
  }
  window.LexStateLaws = { view, parse, linkHist, mountSection, ready, lineOf, compile, _test: { fnv } };
})();
