/* Statutes > the Code of Federal Regulations, in the U.S. Code reader's format. Called by app-code.js for #/code/cfr.
   Routes: #/code/cfr (titles, go to a citation), #/code/cfr/<title> (chapters and parts),
   #/code/cfr/<title>/<part>[?s=<section>&c=<page>], #/code/cfr/<title>/<part>/history (app-cfr-history.js),
   #/code/cfr/<title>/<part>/rules (app-rulemaking.js)
   Text: scripts/build_cfr.py (GovInfo eCFR bulk XML) -> scripts/package_cfr.py -> branch codex/cfr-data -> scripts/publish_cfr_r2.py,
   which adds eCFR part headings and section lists and uploads to the R2 mirror (bucket "statutes", gzip-encoded):
   cfr/data/titles.js, cfr/data/t<title>.js (outline), cfr/part/<title>/<part>.js (sections, page count),
   cfr/text/<title>/<part>.<page>.js (text, split between sections). docs/data/cfr/t<title>.json gives each title's edition date. */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/cfr';
  let head = null, local = null;
  const R2 = 'https://statutes.lexconstitutio.com/cfr/';
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error("Couldn't load " + url.replace(/\?.*$/, '').replace(/^.*\/cfr\//, 'cfr/'))); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  const V = () => 'v=' + (window.LC_VER || '');
  const titles = () => script(`${R2}data/titles.js?${V()}`, () => window.CFR_TITLES);
  const outline = t => script(`${R2}data/t${t}.js?${V()}`, () => (window.CFR_T || {})[t]);
  const partMeta = (t, p) => script(`${R2}part/${t}/${encodeURIComponent(p)}.js?${V()}`, () => (window.CFR_P || {})[`${t}/${p}`]);
  const chunk = (t, p, i) => script(`${R2}text/${t}/${encodeURIComponent(p)}.${i}.js?${V()}`, () => (window.CFR_X || {})[`${t}/${p}/${i}`]);
  // update status (scripts/ecfr_refresh.py -> docs/data/cfr/status.json) and the Federal Register's significant rules
  // by CFR part (scripts/build_fedreg.py -> R2 fedreg/cfr/<title>.js); both optional
  let statusP = null;
  const status = () => statusP || (statusP = local ? Promise.resolve().then(() => local('cfr/status')).catch(() => null) : Promise.resolve(null));
  const FR = () => (window.FR_BASE || R2.replace(/cfr\/$/, 'fedreg/'));
  const frByPart = t => script(`${FR()}cfr/${t}.js?${V()}`, () => (window.FR_CFR || {})[t]);
  // history, versions, statutes and decisions for a part (app-cfr-history.js, loaded on demand)
  const more = () => script(`app-cfr-history.js?${V()}`, () => window.LexCFRMore);
  // the rulemakings behind a part or section (app-rulemaking.js, loaded on demand)
  const rulemaking = () => script(window.lcUrl('app-rulemaking.js'), () => window.LexRulemaking);
  const fail = e => { app.innerHTML = `<div class="prose"><h1>Couldn't load the regulations</h1><p>${esc(e.message)}</p><p><a href="${ROOT}">All titles</a></p></div>`; };
  const edition = t => local ? Promise.resolve().then(() => local('cfr/t' + t)).then(x => ((x && x.date) || '').replace(/\s*\([^)]*\)\s*$/, '')).catch(() => '') : Promise.resolve('');
  const credit = (T, date, S) => `<p class="attrib">Text: the Electronic Code of Federal Regulations (eCFR), from GovInfo's bulk XML (Office of the Federal Register and Government Publishing Office; public domain)${date ? ` (this title's file is dated ${esc(date)})` : ''}, downloaded December 18, 2026; headings from the eCFR as of ${esc(C.fmtDate ? C.fmtDate(T.ed) : T.ed)}.${S && S.checked ? ` Checked against the eCFR's change log on ${esc(C.fmtDate ? C.fmtDate(S.checked) : S.checked)}.` : ''} The eCFR is an editorial compilation, not the official legal edition. Figures and some formulas appear only on ecfr.gov.</p>`;

  // "40 CFR 52.21", "40 C.F.R. § 52.21(b)", "26 CFR part 1" -> [title, part, section]
  function parseCite(q) {
    const m = /^\s*(\d{1,2})\s*C\.?\s*F\.?\s*R\.?\s*(?:§+|parts?|pt\.?)?\s*([0-9]+[A-Za-z]?)(?:\.([0-9][0-9A-Za-z.\-]*?))?(?:\(.*)?\s*$/i.exec(q);
    return m ? [m[1], m[2], m[3] ? `${m[2]}.${m[3]}` : ''] : null;
  }
  const partHref = (t, p, s) => `${ROOT}/${t}/${encodeURIComponent(p)}${s ? '?s=' + encodeURIComponent(s) : ''}`;

  /* ------------------------------------------------------------ #/code/cfr */
  function viewHome(params) {
    Promise.all([titles(), status()]).then(([T, S]) => {
      const npend = S && S.pending ? Object.values(S.pending).reduce((a, x) => a + Object.keys(x).length, 0) : 0;
      const parts = T.titles.reduce((a, x) => a + x.parts, 0), secs = T.titles.reduce((a, x) => a + x.secs, 0);
      app.innerHTML = `<div class="fade-in">${head('<a href="#/code">Statutes</a><span>/</span><span>Code of Federal Regulations</span>', 'Code of Federal Regulations',
        `Read the federal agencies' regulations: ${fmt(T.titles.length)} titles, ${fmt(parts)} parts and ${fmt(secs)} sections. Go straight to a citation, or open a title.`)}
        <section class="section code-body">
          <form class="code-tools" id="cfr-go"><input type="search" class="input" id="cfr-q" placeholder="Go to a citation, e.g. 40 CFR 52.21 or 26 CFR part 1" aria-label="Go to a CFR citation" value="${esc(params.get('q') || '')}"><button class="btn btn-ghost">Go</button></form>
          <p class="muted-line" id="cfr-msg" hidden></p>
          ${S && S.checked ? `<p class="muted-line">${npend ? `The eCFR shows ${fmt(npend)} part${npend === 1 ? '' : 's'} amended after the text here was taken (checked ${esc(C.fmtDate ? C.fmtDate(S.checked) : S.checked)}); ${npend === 1 ? 'its page says so and links' : 'their pages say so and link'} to the current text.` : `No part has been amended since the text here was taken (checked against the eCFR on ${esc(C.fmtDate ? C.fmtDate(S.checked) : S.checked)}).`} Rulemaking: <a href="#/code/fedreg/rules">significant rules in the Federal Register</a>.</p>` : ''}
          <div class="code-titles">${T.titles.map(x => `<a class="code-title" href="${ROOT}/${esc(x.t)}"><b>${esc(x.t)}</b><span>${esc(x.h)}</span><em>${fmt(x.parts)} part${x.parts === 1 ? '' : 's'} · ${fmt(x.secs)} sections</em></a>`).join('')}</div>
          ${credit(T, '', S)}
        </section></div>`;
      document.getElementById('cfr-go').addEventListener('submit', e => {
        e.preventDefault();
        const c = parseCite(document.getElementById('cfr-q').value), msg = document.getElementById('cfr-msg');
        if (c && T.titles.some(x => x.t === c[0])) location.hash = partHref(c[0], c[1], c[2]);
        else { msg.hidden = false; msg.textContent = c ? `Title ${c[0]} is not in the CFR (Title 35 is reserved).` : 'Type a citation such as 40 CFR 52.21 or 26 CFR part 1.'; }
      });
    }).catch(fail);
  }

  /* ------------------------------------------------------------ #/code/cfr/<title> */
  function viewTitle(t, params) {
    Promise.all([titles(), outline(t), edition(t)]).then(([T, O, date]) => {
      const meta = T.titles.find(x => x.t === t) || { h: '' };
      const leaf = r => r[3] === 0
        ? `<li><a href="${partHref(t, r[0])}"><b>Part ${esc(r[0])}</b> <span>${esc(r[1])}</span></a>${r[2] ? `<em>${fmt(r[2])} §</em>` : ''}</li>`
        : `<li class="gone"><a href="https://www.ecfr.gov/current/title-${esc(t)}" target="_blank" rel="noopener"><b>${/^\d/.test(r[0]) ? 'Part ' + esc(r[0]) : ''}</b> <span>${esc(r[1] || '[Reserved]')}</span></a></li>`;
      const groups = O.map((g, i) => `<details class="code-node"${O.length === 1 ? ' open' : ''}><summary><span class="k">${esc(g[0] || 'Parts')}</span> <span class="h">${esc(g[1])}</span><em>${fmt(g[2].filter(r => r[3] === 0).length)} parts</em></summary><div class="code-kids"><ul class="code-leaves">${g[2].map(leaf).join('')}</ul></div></details>`).join('');
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><a href="${ROOT}">Federal regulations</a><span>/</span><span>Title ${esc(t)}</span>`, `Title ${esc(t)} CFR: ${esc(meta.h)}`, '')}
        <section class="section code-body">
          <div class="code-tools"><input type="search" class="input" id="cfr-filter" placeholder="Filter parts by heading or number" aria-label="Filter parts"><button type="button" class="btn btn-ghost" id="cfr-expand">Expand all</button></div>
          <div id="cfr-tree">${groups}</div>
          ${credit(T, date)}
        </section></div>`;
      const tree = document.getElementById('cfr-tree'), orig = tree.innerHTML, fi = document.getElementById('cfr-filter');
      document.getElementById('cfr-expand').addEventListener('click', () => tree.querySelectorAll('details').forEach(d => { d.open = true; }));
      let tm = 0;
      fi.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => {
        const v = fi.value.trim().toLowerCase().replace(/^part\s+/, '');
        if (v.length < 1) { tree.innerHTML = orig; return; }
        const hits = O.flatMap(g => g[2]).filter(r => r[3] === 0 && (r[0].toLowerCase() === v || (v.length > 1 && r[1].toLowerCase().includes(v))));
        tree.innerHTML = hits.length ? `<ul class="code-leaves">${hits.map(leaf).join('')}</ul>` : '<p class="muted-line">No part in this title matches.</p>';
      }, 150); });
    }).catch(fail);
  }

  /* ------------------------------------------------------------ #/code/cfr/<title>/<part> */
  const USC = /\b(\d{1,2}a?) U\.S\.C\. (?:§+\s*)?(\d+[a-z]?(?:[-–]\d+[a-z]?)?)(?![\w-])/g;
  const CFRX = /\b([1-9]|[1-4]\d|50) CFR (?:part |parts )?(\d+[A-Za-z]?)(\.\d[\w.-]*?)?(?=[\s,;:)]|\.(?:\s|$)|$)/g;
  const FRX = /\b([1-9]\d?\d?) FR (\d{1,6})\b/g;   // Federal Register pages (amendment notes) -> GovInfo's link service
  const linkify = s => esc(s).replace(USC, (m, t, k) => `<a href="#/code/${t}/${k.replace('–', '-')}">${m}</a>`)
    .replace(CFRX, (m, t, p, sec) => +t === 35 ? m : `<a href="${partHref(t, p, sec ? p + sec : '')}">${m}</a>`)
    .replace(FRX, (m, v, pg) => `<a href="https://www.govinfo.gov/link/fr/${v}/${pg}" target="_blank" rel="noopener" title="This page of the Federal Register on GovInfo">${m}</a>`);
  const SECRE = p => new RegExp(`^(§§?\\s*([0-9A-Za-z.\\-]+?)[.,]?|(${p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\.[0-9][0-9A-Za-z.\\-]*?)[.,]?)(\\s|$)`);
  function render(items, p, t) {
    const out = [], re = SECRE(p);
    let rows = [], sec = '';
    const flush = () => { if (rows.length) { out.push(`<div class="usc-table-wrap" tabindex="0"><table class="usc-statute-table"><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`); rows = []; } };
    for (const [k, v] of items) {
      if (k === 'row') { rows.push(Array.isArray(v) ? v : [v]); continue; }
      flush();
      if (k === 'h') {
        const m = re.exec(v);
        if (m) sec = m[2] || m[3];
        if (m) out.push(`<h3 class="cfr-sec" id="s-${esc(m[2] || m[3])}"><a href="#" data-s="${esc(m[2] || m[3])}" class="cfr-anchor" title="Link to this section">${esc(m[1].replace(/[.,]$/, ''))}</a> ${esc(v.slice(m[0].length).trim())}</h3>`);
        else if (/^(Subpart|Subparts|Appendix|Supplement)\b/.test(v)) out.push(`<h2 class="cfr-sub">${esc(v)}</h2>`);
        else if (v) out.push(`<p class="usc-b cfr-h"><b>${esc(v)}</b></p>`);
      } else if (k === 'note') out.push(`<p class="usc-b muted-line">${esc(v)}</p>`);
      // a section's amendment note cites the rules that made it: link the whole history of those rules
      else if (t && sec && /^\[.*\bFR \d/.test(v)) out.push(`<p class="usc-b cfr-src">${linkify(v)} <a class="cfr-rules" href="${ROOT}/${t}/${encodeURIComponent(p)}/rules?s=${encodeURIComponent(sec)}">Rules behind § ${esc(sec)} →</a></p>`);
      else out.push(`<p class="usc-b">${linkify(v)}</p>`);
    }
    flush();
    return out.join('');
  }

  /* the part's update status and its Federal Register rulemaking (below the text) */
  const FRQ = (t, p) => `conditions%5Bcfr%5D%5Btitle%5D=${encodeURIComponent(t)}&conditions%5Bcfr%5D%5Bpart%5D=${encodeURIComponent(p)}`;
  const KIND = { Rule: 'Final rule', 'Proposed Rule': 'Proposed rule: not law', Notice: 'Notice', 'Presidential Document': 'Presidential document' };
  function partExtras(t, p) {
    const here = location.hash, still = () => location.hash === here;
    status().then(S => {
      const el = document.getElementById('cfr-stale'), row = S && S.titles && S.titles[t], when = S && S.pending && S.pending[t] && S.pending[t][p];
      if (!el || !still() || !when) return;
      const d = x => esc(C.fmtDate ? C.fmtDate(x) : x);
      el.hidden = false;
      el.innerHTML = `The eCFR shows this part amended on ${d(when)}, after the text below was taken${row && row.text ? ` (current to ${d(row.text)})` : ''}. <a href="https://www.ecfr.gov/current/title-${esc(t)}/part-${esc(p)}" target="_blank" rel="noopener">Read the current text on ecfr.gov ↗</a>`;
    });
    const draw = rows => {
      const el = document.getElementById('cfr-fr');
      if (!el || !still()) return;
      const today = new Date().toISOString().slice(0, 10);
      const li = r => `<li><span class="fr-chip ${r[1] === 'P' ? 'prop' : 'final'}">${r[1] === 'P' ? 'Proposed rule: not law' : 'Final rule'}</span> <a href="https://www.federalregister.gov/d/${encodeURIComponent(r[0])}" target="_blank" rel="noopener">${esc(r[4])}</a> <em>${esc(r[5] || '')}${r[2] ? ` · published ${esc(C.fmtDate ? C.fmtDate(r[2]) : r[2])}` : ''}${r[1] === 'R' && r[3] ? ` · ${r[3] > today ? 'takes effect' : 'effective'} ${esc(C.fmtDate ? C.fmtDate(r[3]) : r[3])}` : ''}</em></li>`;
      const SHOW = 8;
      el.innerHTML = `<h2>Rulemaking in the Federal Register</h2>
        ${rows.length ? `<p class="muted-line">Significant rules that name ${esc(t)} CFR Part ${esc(p)}, newest first. A proposed rule is not law; a final rule may since have been changed.</p><ul class="fr-mini">${rows.slice(0, SHOW).map(li).join('')}</ul>${rows.length > SHOW ? `<button class="linkish" id="cfr-fr-all">Show all ${fmt(rows.length)}</button>` : ''}` : ''}
        <p><a class="link-arrow" href="${ROOT}/${esc(t)}/${encodeURIComponent(p)}/rules">Every rulemaking on this part →</a></p>
        <p class="muted-line"><button class="linkish" id="cfr-fr-live">Show the latest Federal Register documents for this part</button> · <a href="https://www.federalregister.gov/documents/search?${FRQ(t, p)}" target="_blank" rel="noopener">All of them on federalregister.gov ↗</a></p>
        <ul class="fr-mini" id="cfr-fr-latest" hidden></ul>`;
      const all = document.getElementById('cfr-fr-all');
      if (all) all.addEventListener('click', () => { el.querySelector('.fr-mini').innerHTML = rows.map(li).join(''); all.remove(); });
      document.getElementById('cfr-fr-live').addEventListener('click', e => {
        const b = e.target, ul = document.getElementById('cfr-fr-latest');
        b.disabled = true; b.textContent = 'Asking federalregister.gov…';
        const ctl = window.AbortController ? new AbortController() : null;
        const tm = setTimeout(() => ctl && ctl.abort(), 8000);
        const f = ['document_number', 'type', 'title', 'publication_date', 'effective_on', 'citation'].map(x => 'fields%5B%5D=' + x).join('&');
        fetch(`https://www.federalregister.gov/api/v1/documents.json?per_page=10&order=newest&${f}&${FRQ(t, p)}`, ctl ? { signal: ctl.signal } : {})
          .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
          .then(J => {
            clearTimeout(tm); b.textContent = 'Latest Federal Register documents for this part:';
            ul.hidden = false;
            ul.innerHTML = (J.results || []).map(d => `<li><span class="fr-chip ${d.type === 'Proposed Rule' ? 'prop' : d.type === 'Rule' ? 'final' : ''}">${esc(KIND[d.type] || d.type || '')}</span> <a href="https://www.federalregister.gov/d/${encodeURIComponent(d.document_number)}" target="_blank" rel="noopener">${esc(d.title || '')}</a> <em>${esc(d.citation || '')}${d.publication_date ? ` · published ${esc(C.fmtDate ? C.fmtDate(d.publication_date) : d.publication_date)}` : ''}</em></li>`).join('') || '<li class="muted-line">The Federal Register lists no documents for this part.</li>';
          })
          .catch(() => { clearTimeout(tm); b.textContent = "Couldn't reach federalregister.gov; use the link instead"; });
      });
    };
    frByPart(t).then(M => draw((M && M[p]) || [])).catch(() => draw([]));
  }

  function viewPart(t, p, params) {
    Promise.all([titles(), outline(t), partMeta(t, p), edition(t)]).then(([T, O, M, date]) => {
      const s = params.get('s') || '';
      const hit = s ? M.s.find(x => x[0] === s) || M.s.find(x => s.startsWith(x[0] + '(')) : null;
      let ci = Math.min(+params.get('c') || 0, M.n - 1);
      if (hit) ci = hit[2];
      const tl = T.titles.find(x => x.t === t) || { h: '' };
      const g = O.find(g => g[2].some(r => r[0] === p));
      const flat = O.flatMap(g => g[2]).filter(r => r[3] === 0), at = flat.findIndex(r => r[0] === p);
      const prev = flat[at - 1], next = flat[at + 1];
      const href = c => `${ROOT}/${t}/${encodeURIComponent(p)}${c ? '?c=' + c : ''}`;
      const pager = M.n > 1 ? `<div class="code-pager"><span>${ci > 0 ? `<a class="btn btn-ghost" href="${href(ci - 1)}">← Earlier sections</a>` : ''}</span><span>Sections ${esc(M.s.filter(x => x[2] === ci).slice(0, 1).map(x => x[0]).join(''))}–${esc(M.s.filter(x => x[2] === ci).slice(-1).map(x => x[0]).join(''))} · page ${ci + 1} of ${M.n}</span><span>${ci < M.n - 1 ? `<a class="btn btn-ghost" href="${href(ci + 1)}">Later sections →</a>` : ''}</span></div>` : '';
      const secList = M.s.length ? `<details class="code-node cfr-toc"><summary><span class="k">Sections</span> <span class="h">${fmt(M.s.length)} in this part</span></summary><div class="code-kids"><ul class="code-leaves" id="cfr-secs"></ul></div></details>` : '';
      app.innerHTML = `<div class="fade-in code-sec">${head(`<a href="#/code">Statutes</a><span>/</span><a href="${ROOT}">Federal regulations</a><span>/</span><a href="${ROOT}/${esc(t)}">Title ${esc(t)}</a>${g && g[0] ? `<span>/</span><span>${esc(g[0])}</span>` : ''}`,
          `<span class="code-cite">${esc(t)} CFR Part ${esc(p)}</span>${esc(M.h || 'Part ' + p)}`, '')}
        <section class="section">
          <p class="muted-line">Title ${esc(t)}: ${esc(tl.h)}${g && g[1] ? ' · ' + esc(g[1]) : ''}</p><p class="muted-line"><a href="https://www.ecfr.gov/current/title-${esc(t)}/part-${esc(p)}" target="_blank" rel="noopener">Current text on ecfr.gov ↗</a></p>
          <div id="cfr-more"></div>
          <p class="code-hold" id="cfr-stale" hidden></p>
          <div id="cfr-court" hidden></div>
          ${secList}${pager}
          <div class="usc-text" id="cfr-text"><p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p></div>
          ${pager}
          <div class="code-pager">${prev ? `<a class="btn btn-ghost" href="${partHref(t, prev[0])}">← Part ${esc(prev[0])}</a>` : '<span></span>'}${next ? `<a class="btn btn-ghost" href="${partHref(t, next[0])}">Part ${esc(next[0])} →</a>` : '<span></span>'}</div>
          <div class="cfr-links" id="cfr-links"></div>
          <div class="cfr-fr" id="cfr-fr"></div>
          <section id="cfr-connected" hidden></section>
          <div id="cfr-guidance" hidden></div>
          ${credit(T, date)}
        </section></div>`;
      const toc = app.querySelector('.cfr-toc');
      if (toc) toc.addEventListener('toggle', () => {
        const ul = document.getElementById('cfr-secs'); if (!toc.open || ul.dataset.done) return;
        ul.innerHTML = M.s.map(x => `<li><a href="${partHref(t, p, x[0])}"><b>§ ${esc(x[0])}</b> <span>${esc(x[1])}</span></a></li>`).join(''); ul.dataset.done = 1;
      });
      partExtras(t, p);
      if (C.mountConnected) C.mountConnected(document.getElementById('cfr-connected'), 'cfr', `${t}/${p}`);
      script(window.lcUrl('app-guidance.js'), () => window.LexGuidance).then(G => G.mountRef(document.getElementById('cfr-guidance'), `c:${t}:${p}`)).catch(() => {});
      more().then(X => location.hash.split('?')[0] === `${ROOT}/${t}/${encodeURIComponent(p)}` && X.part(t, p, local)).catch(() => {});
      let drawn = null;
      const text = new Promise(r => { drawn = r; });
      script(window.lcUrl('app-reg-treatment.js'), () => window.LexRegTreatment).then(R => R.part(t, p, document.getElementById('cfr-court'), text)).catch(() => {});
      chunk(t, p, ci).then(X => {
        const el = document.getElementById('cfr-text'); if (!el) return;
        el.innerHTML = render(X, p, t);
        drawn(el);
        el.addEventListener('click', e => {
          const a = e.target.closest('.cfr-anchor'); if (!a) return;
          e.preventDefault();
          const url = location.href.replace(/#.*$/, '') + partHref(t, p, a.dataset.s);
          history.replaceState(null, '', partHref(t, p, a.dataset.s));
          if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => { a.title = 'Link copied'; }).catch(() => {});
        });
        if (hit) { const h = document.getElementById('s-' + hit[0]); if (h) { const off = (document.querySelector('header') || {}).offsetHeight || 0; window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - off - 12); h.classList.add('cfr-hit'); } }
        else if (s) el.insertAdjacentHTML('afterbegin', `<p class="code-status">§ ${esc(s)} is not in this part.</p>`);
      }).catch(e => { const el = document.getElementById('cfr-text'); if (el) el.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
    }).catch(e => {
      // unknown part: back to the title with a note
      if (/Couldn't load cfr\/part/.test(e.message)) app.innerHTML = `<div class="prose"><h1>${esc(t)} CFR Part ${esc(p)} isn't here</h1><p>The part may be reserved, renumbered or removed. <a href="${ROOT}/${esc(t)}">See the parts of Title ${esc(t)}</a> or <a href="https://www.ecfr.gov/current/title-${esc(t)}/part-${esc(p)}" target="_blank" rel="noopener">try ecfr.gov ↗</a>.</p></div>`;
      else fail(e);
    });
  }

  function view(seg, names, h, loc) {
    head = h; local = loc;
    const params = new URLSearchParams((location.hash.split('?')[1]) || '');
    const t = seg[2], p = seg[3] ? decodeURIComponent(seg[3]) : '';
    if (!t) viewHome(params);
    else if (!p) viewTitle(t, params);
    else if (seg[4] === 'history') more().then(X => X.history(t, p, params, head, local)).catch(fail);
    else if (seg[4] === 'rules') rulemaking().then(X => X.part(t, p, params, head)).catch(fail);
    else viewPart(t, p, params);
  }
  window.LexCFR = view;
  window.LexCFR.parseCite = parseCite;
  window.LexCFR.partHref = partHref;
  Object.assign(window.LexCFR, { partMeta, chunk, secRe: SECRE });
})();
