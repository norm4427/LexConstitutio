/* Statutes > the Federal Register (#/code/fedreg), called by app-code.js. Two lists from the Federal Register API
   (Office of the Federal Register; public domain), built by scripts/build_fedreg.py and served from the R2 mirror:
   presidential documents since 1994 (executive orders with the orders they revoke, amend or supersede, proclamations,
   memoranda ...) and the rules the Federal Register marks significant (final and proposed).
   Routes: #/code/fedreg[?y=<year>&k=<type>&p=<president>&q=<words>&eo=<number>]
           #/code/fedreg/rules[?y=<year>&k=R|P&a=<agency>&q=<words>]
           #/code/fedreg/rin/<RIN> and #/code/fedreg/docket/<id> (app-rulemaking.js)
   Data: fedreg/index.js (FR_INDEX), fedreg/pres/<year>.js (FR_PRES), fedreg/rules/<year>.js (FR_RULES). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/fedreg';
  const BASE = () => window.FR_BASE || 'https://statutes.lexconstitutio.com/fedreg/';
  const fmtDate = d => (d ? (C.fmtDate ? C.fmtDate(d) : d) : '');
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('missing')); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  const V = () => 'v=' + (window.LC_VER || '');
  const index = () => script(`${BASE()}index.js?${V()}`, () => window.FR_INDEX);
  const presYear = y => script(`${BASE()}pres/${y}.js?${V()}`, () => (window.FR_PRES || {})[y]);
  const rulesYear = y => script(`${BASE()}rules/${y}.js?${V()}`, () => (window.FR_RULES || {})[y]);

  const frLink = doc => `https://www.federalregister.gov/d/${encodeURIComponent(doc)}`;
  const TYPE_SHORT = { eo: 'EO', proc: 'Proclamation', memo: 'Memorandum', notice: 'Notice', det: 'Determination', order: 'Order', other: 'Document' };
  const REL = {
    revokes: 'Revokes', 'revokes-part': 'Revokes in part', revoked: 'Revoked by', 'revoked-part': 'Revoked in part by',
    amends: 'Amends', amended: 'Amended by', supersedes: 'Supersedes', 'supersedes-part': 'Supersedes in part',
    superseded: 'Superseded by', 'superseded-part': 'Superseded in part by', supplements: 'Supplements', supplemented: 'Supplemented by',
    continues: 'Continues', continued: 'Continued by', extends: 'Extends', extended: 'Extended by', see: 'See'
  };
  // an order is no longer in force as a whole once another order revokes or supersedes it (as the Federal Register notes say)
  const ENDED = new Set(['revoked', 'superseded']);
  const href = (tab, o) => {
    const q = new URLSearchParams();
    Object.entries(o).forEach(([k, v]) => { if (v !== '' && v != null) q.set(k, v); });
    const s = q.toString();
    return `${ROOT}${tab === 'rules' ? '/rules' : ''}${s ? '?' + s : ''}`;
  };
  const today = () => new Date().toISOString().slice(0, 10);

  function tabs(on) {
    return `<div class="seg fr-tabs"><a href="${ROOT}" class="${on === 'pres' ? 'on' : ''}"${on === 'pres' ? ' aria-current="page"' : ''}>Presidential documents</a><a href="${ROOT}/rules" class="${on === 'rules' ? 'on' : ''}"${on === 'rules' ? ' aria-current="page"' : ''}>Significant rules</a></div>`;
  }
  function credit(I) {
    return `<p class="attrib">From the Federal Register API (Office of the Federal Register, National Archives; public domain)${I && I.built ? `, as of ${esc(fmtDate(I.built))}` : ''}. Each title links to the document on federalregister.gov, where the official PDF is. Relations between executive orders come from the Federal Register's disposition notes and may not list every later change. A rule may have been changed or withdrawn since it was published; check the current Code of Federal Regulations.</p>`;
  }
  function unavailable(head, on) {
    app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><span>Federal Register</span>`, 'Federal Register', '')}
      <section class="section">${tabs(on)}<div class="empty"><h3>Not published yet</h3><p>Federal Register listings are currently unavailable. In the meantime, you can <a href="https://www.federalregister.gov/presidential-documents/executive-orders" target="_blank" rel="noopener">browse executive orders</a> or <a href="https://www.federalregister.gov/documents/search" target="_blank" rel="noopener">search the Federal Register</a> on federalregister.gov ↗.</p></div></section></div>`;
  }

  /* ------------------------------------------------------------ presidential documents */
  function eoYear(I, n) {
    const r = (I.eo || []).find(x => n >= x[1] && n <= x[2]);
    return r ? r[0] : null;
  }
  function presRow(r, I, names) {
    const [doc, type, num, title, signed, pub, cite, pres, rel] = r;
    const ended = rel.some(x => ENDED.has(x[0]));
    const id = type === 'eo' && num ? `eo-${num}` : `d-${doc}`;
    const label = type === 'eo' && num ? `EO ${esc(num)}` : `${esc(TYPE_SHORT[type] || 'Document')}${num && type === 'proc' ? ' ' + esc(num) : ''}`;
    const rels = rel.map(([k, n]) => {
      const y = eoYear(I, n);
      const link = y ? `<a href="${href('pres', { eo: n })}">EO ${n}</a>` : `EO ${n}`;
      return `<span class="fr-rel${ENDED.has(k) ? ' end' : ''}">${esc(REL[k] || k)} ${link}</span>`;
    }).join('');
    const meta = [signed ? `Signed ${esc(fmtDate(signed))}` : '', pub ? `published ${esc(fmtDate(pub))}` : '', cite ? esc(cite) : '', esc(names[pres] || '')].filter(Boolean).join(' · ');
    return `<li class="fr-row" id="${esc(id)}"><div class="fr-h"><b class="fr-num">${label}</b><a href="${frLink(doc)}" target="_blank" rel="noopener">${esc(title || 'Untitled')}</a>${ended ? '<span class="fr-chip end">No longer in force as a whole</span>' : ''}</div>
      <div class="fr-meta">${meta}</div>${rels ? `<div class="fr-rels">${rels}</div>` : ''}</li>`;
  }
  function viewPres(head, params) {
    index().then(I => {
      const names = Object.fromEntries((I.presidents || []).map(p => [p[0], p[1]]));
      const years = Object.keys(I.pres || {}).map(Number).sort((a, b) => b - a);
      const eo = +params.get('eo') || 0;
      const p = params.get('p') || '';
      const P = (I.presidents || []).find(x => x[0] === p);
      let y = +params.get('y') || 0;
      if (eo && !y) y = eoYear(I, eo) || 0;
      if (!y && !P) y = years[0];
      const want = y ? [y] : years.filter(x => x >= +P[2] && x <= +P[3]);
      const k = params.get('k') || (eo ? 'eo' : ''), q = (params.get('q') || '').trim();
      const opts = (list, cur, all) => `<option value="">${all}</option>` + list.map(([v, l]) => `<option value="${esc(v)}"${String(v) === String(cur) ? ' selected' : ''}>${esc(l)}</option>`).join('');
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><span>Federal Register</span>`, 'Federal Register',
          `Executive orders, proclamations and other presidential documents published since ${esc(I.first || 1994)}, and the agency rules marked significant. Executive orders show the orders they revoke, amend or supersede.`)}
        <section class="section fr-wrap">${tabs('pres')}
          <form class="code-tools fr-tools" id="fr-f">
            <select class="input" name="p" aria-label="President">${opts((I.presidents || []).slice().reverse().map(x => [x[0], x[1]]), p, 'Any president')}</select>
            <select class="input" name="y" aria-label="Year">${opts(years.filter(x => !P || (x >= +P[2] && x <= +P[3])).map(x => [x, x]), y || '', P ? 'All their years' : 'Year')}</select>
            <select class="input" name="k" aria-label="Kind of document">${opts(Object.entries(I.types || {}).map(([a, b]) => [a, b]), k, 'All kinds')}</select>
            <input type="search" class="input" name="q" placeholder="Words in the title" aria-label="Words in the title" value="${esc(q)}">
            <button class="btn btn-ghost">Show</button>
          </form>
          <form class="code-tools" id="fr-eo"><input type="search" class="input" inputmode="numeric" name="eo" placeholder="Go to an executive order, e.g. 14148" aria-label="Executive order number" value="${eo || ''}"><button class="btn btn-ghost">Go</button></form>
          <p class="muted-line" id="fr-msg"></p>
          <ul class="fr-list" id="fr-list"><li class="muted-line">Loading…</li></ul>
          ${credit(I)}
        </section></div>`;
      const f = document.getElementById('fr-f');
      f.addEventListener('submit', e => {
        e.preventDefault();
        const d = new FormData(f), pp = d.get('p');
        location.hash = href('pres', { p: pp, y: pp && pp !== p ? '' : d.get('y'), k: d.get('k'), q: (d.get('q') || '').trim() });
      });
      f.querySelectorAll('select').forEach(s => s.addEventListener('change', () => f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event('submit'))));
      document.getElementById('fr-eo').addEventListener('submit', e => {
        e.preventDefault();
        const n = +(new FormData(e.target).get('eo') || '').toString().replace(/\D/g, '');
        const msg = document.getElementById('fr-msg');
        if (n && eoYear(I, n)) location.hash = href('pres', { eo: n });
        else msg.textContent = n ? `Executive order ${n} isn't in the Federal Register's online list (it starts with orders published in ${I.first || 1994}).` : 'Type an executive order number, such as 14148.';
      });
      const here = location.hash;
      Promise.all(want.map(presYear)).then(lists => {
        if (location.hash !== here) return;
        const words = q.toLowerCase().split(/\s+/).filter(Boolean);
        const rows = [].concat(...lists).filter(r => (!k || r[1] === k) && (!P || r[7] === p) && words.every(w => r[3].toLowerCase().includes(w)))
          .sort((a, b) => (b[4] || b[5]).localeCompare(a[4] || a[5]) || (+b[2] || 0) - (+a[2] || 0));
        const el = document.getElementById('fr-list'), msg = document.getElementById('fr-msg');
        const span = y ? String(y) : `${P[2]} to ${P[3]}`;
        const what = k && I.types[k] ? I.types[k].toLowerCase() : 'document';
        msg.textContent = `${fmt(rows.length)} ${what}${rows.length === 1 ? '' : 's'} published in ${span}${P ? ' by ' + P[1] : ''}, newest first.`;
        const SHOW = 200;
        let shown = Math.min(rows.length, SHOW);
        const draw = () => {
          el.innerHTML = rows.length ? rows.slice(0, shown).map(r => presRow(r, I, names)).join('') + (shown < rows.length ? `<li><button class="btn btn-ghost" id="fr-more">Show ${fmt(Math.min(SHOW, rows.length - shown))} more</button></li>` : '')
            : '<li class="muted-line">Nothing matches. Try another year or fewer words.</li>';
          const more = document.getElementById('fr-more');
          if (more) more.addEventListener('click', () => { shown += SHOW; draw(); });
        };
        if (eo) { const at = rows.findIndex(r => r[1] === 'eo' && +r[2] === eo); if (at >= shown) shown = at + 1; }
        draw();
        if (eo) {
          const h = document.getElementById('eo-' + eo);
          if (h) { h.classList.add('fr-hit'); const off = (document.querySelector('header') || {}).offsetHeight || 0; window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - off - 12); }
          else msg.textContent = `Executive order ${eo} isn't in this list. It may have been published under another year.`;
        }
      }).catch(() => { const el = document.getElementById('fr-list'); if (el) el.innerHTML = '<li class="muted-line">This year\'s list couldn\'t be loaded. Please try again later.</li>'; });
    }).catch(() => unavailable(head, 'pres'));
  }

  /* ------------------------------------------------------------ significant rules */
  function ruleRow(r, ag) {
    const [doc, kind, title, aids, pub, eff, close, cite, cfr, rin] = r;
    const t = today();
    const status = kind === 'P'
      ? `<span class="fr-chip prop">Proposed rule: not law</span>`
      : `<span class="fr-chip final">Final rule</span>${eff && eff > t ? `<span class="fr-chip">Takes effect ${esc(fmtDate(eff))}</span>` : ''}`;
    const dates = [pub ? `Published ${esc(fmtDate(pub))}` : '',
      kind === 'R' ? (eff ? (eff > t ? '' : `effective ${esc(fmtDate(eff))}`) : 'effective date not stated in the API') : '',
      kind === 'P' && close ? `comments ${close < t ? 'closed' : 'due'} ${esc(fmtDate(close))}` : '', cite ? esc(cite) : ''].filter(Boolean).join(' · ');
    const refs = (cfr || '').split(' ').filter(Boolean).map(x => { const [tt, p] = x.split(':'); return `<a class="tag" href="#/code/cfr/${esc(tt)}/${encodeURIComponent(p)}">${esc(tt)} CFR Part ${esc(p)}</a>`; }).join(' ');
    return `<li class="fr-row"><div class="fr-h">${status}<a href="${frLink(doc)}" target="_blank" rel="noopener">${esc(title || 'Untitled')}</a></div>
      <div class="fr-meta">${esc(aids.map(i => (ag[i] || [])[1]).filter(Boolean).join('; '))}</div>
      <div class="fr-meta">${dates}${rin ? ` · <a href="#/code/fedreg/rin/${encodeURIComponent(rin)}">From proposal to final rule (RIN ${esc(rin)})</a>` : ''}<span data-cites="fr/${esc(doc)}"></span></div>${refs ? `<div class="fr-rels">${refs}</div>` : ''}</li>`;
  }
  function viewRules(head, params) {
    index().then(I => {
      const years = Object.keys(I.rules || {}).map(Number).sort((a, b) => b - a);
      const y = +params.get('y') || years[0], k = params.get('k') || '', a = params.get('a') || '', q = (params.get('q') || '').trim();
      const ag = I.agencies || [];
      const n = (I.rules || {})[y] || [0, 0];
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><a href="${ROOT}">Federal Register</a><span>/</span><span>Significant rules</span>`, 'Significant rules',
          'Rules the Federal Register marks significant under Executive Order 12866: those that the White House Office of Information and Regulatory Affairs reviews, usually because of their cost, their effect on other agencies or new legal or policy questions. A proposed rule is not law. A final rule binds once it takes effect, unless a court, Congress or the agency later sets it aside.')}
        <section class="section fr-wrap">${tabs('rules')}
          <form class="code-tools fr-tools" id="fr-f">
            <select class="input" name="y" aria-label="Year">${years.map(x => `<option${x === y ? ' selected' : ''}>${x}</option>`).join('')}</select>
            <select class="input" name="k" aria-label="Final or proposed"><option value="">Final and proposed</option><option value="R"${k === 'R' ? ' selected' : ''}>Final rules</option><option value="P"${k === 'P' ? ' selected' : ''}>Proposed rules</option></select>
            <select class="input" name="a" aria-label="Agency" id="fr-ag"><option value="">Any agency</option></select>
            <input type="search" class="input" name="q" placeholder="Words in the title" aria-label="Words in the title" value="${esc(q)}">
            <button class="btn btn-ghost">Show</button>
          </form>
          <p class="muted-line" id="fr-msg">${fmt(n[0])} final and ${fmt(n[1])} proposed significant rules published in ${y}.</p>
          <ul class="fr-list" id="fr-list"><li class="muted-line">Loading…</li></ul>
          ${credit(I)}
        </section></div>`;
      const f = document.getElementById('fr-f');
      f.addEventListener('submit', e => { e.preventDefault(); const d = new FormData(f); location.hash = href('rules', { y: d.get('y'), k: d.get('k'), a: d.get('a'), q: (d.get('q') || '').trim() }); });
      f.querySelectorAll('select').forEach(s => s.addEventListener('change', () => f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event('submit'))));
      const here = location.hash;
      rulesYear(y).then(rows => {
        if (location.hash !== here) return;
        const used = new Map();
        rows.forEach(r => r[3].forEach(i => used.set(i, (used.get(i) || 0) + 1)));
        const sel = document.getElementById('fr-ag');
        sel.innerHTML = '<option value="">Any agency</option>' + [...used.keys()].filter(i => ag[i]).sort((x, z) => ag[x][1].localeCompare(ag[z][1]))
          .map(i => `<option value="${esc(ag[i][0])}"${ag[i][0] === a ? ' selected' : ''}>${esc(ag[i][1])} (${used.get(i)})</option>`).join('');
        const ai = ag.findIndex(x => x && x[0] === a);
        const words = q.toLowerCase().split(/\s+/).filter(Boolean);
        const list = rows.filter(r => (!k || r[1] === k) && (ai < 0 || r[3].includes(ai)) && words.every(w => r[2].toLowerCase().includes(w))).reverse();
        if (k || a || q) document.getElementById('fr-msg').textContent = `${fmt(list.length)} of ${fmt(rows.length)} significant rules published in ${y} match, newest first.`;
        const el = document.getElementById('fr-list');
        const SHOW = 150;
        let shown = Math.min(list.length, SHOW);
        const draw = () => {
          el.innerHTML = list.length ? list.slice(0, shown).map(r => ruleRow(r, ag)).join('') + (shown < list.length ? `<li><button class="btn btn-ghost" id="fr-more">Show ${fmt(Math.min(SHOW, list.length - shown))} more</button></li>` : '')
            : '<li class="muted-line">Nothing matches.</li>';
          C.citeCounts(el);
          const more = document.getElementById('fr-more');
          if (more) more.addEventListener('click', () => { shown += SHOW; draw(); });
        };
        draw();
      }).catch(() => { const el = document.getElementById('fr-list'); if (el) el.innerHTML = '<li class="muted-line">This year\'s list couldn\'t be loaded. Please try again later.</li>'; });
    }).catch(() => unavailable(head, 'rules'));
  }

  function view(seg, head) {
    const params = new URLSearchParams((location.hash.split('?')[1]) || '');
    if (seg[2] === 'rin' || seg[2] === 'docket') script(window.lcUrl('app-rulemaking.js'), () => window.LexRulemaking).then(X => X[seg[2]](decodeURIComponent((seg[3] || '').split('?')[0]), head)).catch(() => unavailable(head, 'rules'));
    else if ((seg[2] || '').split('?')[0] === 'rules') viewRules(head, params);
    else viewPres(head, params);
  }
  window.LexFedReg = view;
  window.LexFedReg._test = { eoYear, presRow, ruleRow, href };
})();
