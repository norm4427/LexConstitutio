/* Statutes > state regulations: state administrative codes in the CFR reader's format. Called by app-code.js for #/code/regs.
   Routes: #/code/regs (states), #/code/regs/<st> (chapters, heading search), #/code/regs/<st>/<chapter>[?s=<section>&c=<page>]
   Data: data/state-regs.json (states, counts, dates) and, on the R2 mirror, regs/<st>/toc.json, find.json, ch/<chapter>.json
   (sections), tx/<chapter>.<page>.json (text), auth/<title>.json (regulations by the statute they are issued under).
   #/code/regs/compare is app-regs-compare.js; #/code/regs/<st>/changes and earlier versions are
   app-regs-changes.js (files made by scripts/track_state_regs.py).
   Built by scripts/build_state_regs.py from the pages scripts/fetch_state_regs.py saves (PLANS/state-regs.md). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/regs', R2 = 'https://opinions.lexconstitutio.com/regs/';
  const V = () => 'v=' + (window.LC_VER || '');
  const got = {};
  const json = url => got[url] || (got[url] = fetch(url).then(r => { if (!r.ok) throw new Error(r.status === 404 ? 'missing' : 'The regulations could not be loaded right now.'); return r.json(); })
    .catch(e => { delete got[url]; throw e; }));
  const index = () => json(window.lcUrl('data/state-regs.json'));
  // the text changes with each download, so its date is part of the address
  const data = (st, I, name) => json(`${R2}${st}/${name}.json?d=${I.got}`);
  const file = c => encodeURIComponent(c.replace(/:/g, '-'));
  const day = d => C.fmtDate ? C.fmtDate(d) : d;
  const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const month = d => { const m = /^(\d{4})-(\d{2})$/.exec(d || ''); return m ? `${MON[+m[2] - 1]} ${m[1]}` : ''; };
  const href = (st, c, s) => `${ROOT}/${st}/${encodeURIComponent(c)}${s ? '?s=' + encodeURIComponent(s) : ''}`;
  const cite = (I, s) => `${I.cite} ${I.sec}${s}`.trim();
  // {c} the chapter, {c3} the chapter with its number padded to three digits (Nevada's file names)
  const official = (I, c) => I.url.replace('{c}', encodeURIComponent(c).replace(/%3A/g, ':')).replace('{c3}', c.replace(/^\d+/, n => n.padStart(3, '0'))).replace('{ky}', c.split(' KAR ').map(n => n.padStart(3, '0')).join('/')).replace('{ri}', c.replace('-RICR', '')).replace('{iac}', c.replace(' IAC ', '/')).replace('{de}', 'title' + c.replace(/1138-(\d+)\.0$/, '$10').replace(/1302 (?=Part )/, '').split(' DE Admin. Code ').map(encodeURIComponent).join('/'))
    .replace('{wv}', c.replace(/-(\d+)/, (m, n) => '-' + n.padStart(/^126-/.test(c) ? 3 : 2, '0')));   // the state pads its series numbers
  const credit = I => `<p class="attrib">Text: <a href="${esc(I.home)}" target="_blank" rel="noopener">${esc(I.by)} ↗</a>, as published on ${esc(day(I.got))}. This is not the official edition: check the official source before relying on a rule. Pictures and some forms appear only there.</p>`;
  const fail = e => { app.innerHTML = `<div class="prose"><h1>Couldn't load the regulations</h1><p>${esc(e.message === 'missing' ? 'That chapter is not here.' : e.message)}</p><p><a href="${ROOT}">All states</a></p></div>`; };
  const crumbs = (...x) => ['<a href="#/code">Statutes</a>', ...x].join('<span>/</span>');

  // which chapter a section number belongs to, for "go to a citation"
  const CHAPTER = { nv: s => s.split('.')[0], mn: s => s.split('.')[0], sc: s => s.split('-')[0], sd: s => s.split(':').slice(0, 3).join(':'),
    ia: s => s.replace(/\.[^.]*$/, ''), ky: s => s.split(':')[0], nd: s => s.replace(/-[^-]*$/, ''), in: s => s.split('-')[0], wv: s => s.replace(/-[^-]*$/, ''), mt: s => s.replace(/\.[^.]*$/, ''), ri: s => s.replace(/\.[^.]*$/, ''), ut: s => s.split('-').slice(0, 2).join('-') };
  const own = (st, [s, c]) => href(st, c || CHAPTER[st](s), s);
  function sectionOf(st, q) {
    if (st === 'ky') { const m = /^\D*(\d{1,3})\s*(?:KAR|Ky\.?\s*Admin\.?\s*Regs?\.?)\s*(\d{1,3}):(\d{1,3})(E?)/i.exec(q); return m ? `${+m[1]} KAR ${+m[2]}:${m[3].padStart(3, '0')}${m[4].toUpperCase()}` : null; }
    if (st === 'nc') { const m = /^\D*(\d{1,2}[A-Z]?)\s*(?:NCAC|N\.?\s*C\.?\s*Admin\.?\s*Code)\s*(\d{1,2})([A-Z]?)\s*\.(\d{4})/i.exec(q); return m ? `${m[1].toUpperCase()} NCAC ${m[2].padStart(2, '0')}${m[3].toUpperCase()} .${m[4]}` : null; }
    if (st === 'in') { const m = /^\D*([\d.]+)\s*(?:I\.?A\.?C\.?|Ind\.?\s*Admin\.?\s*Code)\s*([\d.]+)[-\u2013]([\d.]+)[-\u2013]([\d.]*\d)/i.exec(q); return m ? `${m[1]} IAC ${m[2]}-${m[3]}-${m[4]}` : null; }
    if (st === 'mi') { const m = /^(?:Mich\.?\s*Admin\.?\s*Code,?\s*)?(?:R\.?|Rule)?\s*(\d{1,3}\.\d+[a-z]*(?:\.\d+[a-z]*)?)/i.exec(q); return m ? `R ${m[1].toLowerCase()}` : null; }
    if (st === 'wv') { const m = /^\D*(\d{1,3})\s*(?:C\.?\s*S\.?\s*R\.?|[-\u2013])\s*0*(\d+[A-Z]*)[-\u2013](\d+[A-Z]?)/i.exec(q); return m ? `${+m[1]}-${m[2].toUpperCase()}-${m[3]}` : null; }
    if (st === 'mo') { const m = /^\D*(\d{1,2})\s*(?:C\.?S\.?R\.?|,?\s*§)\s*(\d+)[-\u2013](\d+[A-Z]?\.\d+)/i.exec(q); return m ? `${m[1]} CSR ${m[2]}-${m[3].toUpperCase()}` : null; }
    if (st === 'de') { const m = /^\D*(\d{1,2})\s*(?:DE|Del\.?)\s*(?:Admin\.?\s*Code|Admin\.?|A\.?C\.?)\s*(?:§+\s*)?(?:Rule )?(\d+[A-Z]?)(?:[-\u2013](\d+)(\.\d+)?[.\d]*)?/i.exec(q); return m ? `${m[1]} DE Admin. Code ${m[1] === '4' && /^(705|90\d|910|1[0-6]\d\d)$/.test(m[2]) && m[2] !== '1005' ? 'Rule ' : ''}${m[2].toUpperCase()}${m[3] ? `-${m[3]}${/^1138|^1302/.test(m[2]) && m[4] || '.0'}` : ''}` : null; }
    if (st === 'ut') { const m = /^\D*(\d{1,4})-(\d+[A-Z]*)(?:-(\d+[A-Z]*))?/i.exec(q); return m ? `R${m[1]}-${m[2].toUpperCase()}${m[3] ? '-' + m[3].toUpperCase() : ''}` : null; }
    if (st === 'ar') { const m = /(\d{1,2})\s*(?:C\.?A\.?R\.?|(?:Code\s*(?:of\s*)?)?Ark\.?(?:ansas)?\s*(?:Code\s*)?R(?:ules|\.)?)\s*(?:(pt\.?|part)\s*(\d+[A-Z]?)|(?:§+\s*)?(\d+[A-Z]?-\d+[A-Z]?))/i.exec(q); return m ? m[2] ? `${m[1]} CAR pt. ${m[3]}` : `${m[1]} CAR § ${m[4]}` : null; }
    if (st === 'ri') { const m = /(\d{3})\s*-?\s*(?:RICR|R\.?\s*I\.?\s*Code\s*R\.?)\s*-?\s*(\d{2,3})-(\d\d)-(\d+(?:\.\d+)?)/i.exec(q); return m ? `${m[1]}-RICR-${m[2]}-${m[3]}-${m[4]}` : null; }
    if (st === 'nh') { const m = /(?:^|[\s.])(?!Rules?\b)([A-Z]{2,5}(?:-[A-Z]{1,4})?)\s*(\d{3,5}\.\d{2,3})/i.exec(q); return m ? `${m[1].toLowerCase().replace(/^\w|-\w/g, x => x.toUpperCase())} ${m[2]}` : null; }
    if (st === 'la') { const m = /^\D*(\d{1,2})\s*[:,]\s*(?:pt\.\s*)?([IVXLC]+)[.,]\s*(?:§\s*)?(\d+[A-Z]?)/i.exec(q); return m ? `${m[1]}:${m[2].toUpperCase()}.${m[3].toUpperCase()}` : null; }
    const s = q.replace(/^[^0-9]*(?:§+\s*)?/, '').replace(/\(.*$/, '').trim().toUpperCase();
    if (st === 'sd') return /^\d+:\d+:\d+:\d+(\.\d+)*$/.test(s) ? s.replace(/^(\d):/, '0$1:') : null;
    if (st === 'ia') { const t = s.replace(/[\u2013\u2014]/, '-'); return /^\d+-\d+[A-Z]?\.\d+[A-Z]*$/.test(t) ? t : null; }
    if (st === 'mt') return /^\d+\.\d+\.\d+[A-Z]?$/.test(s) ? s : null;
    if (st === 'nd') { const t = s.replace(/[\u2013\u2014]/g, '-').replace(/\.$/, ''); return /^\d+(\.\d+)?(-\d+(\.\d+)?){3}$/.test(t) ? t : null; }
    if (st === 'sc') return /^\d+-\d+[0-9A-Z.-]*$/.test(s) ? s : null;
    return /^\d+[A-Z]*\.\d+[A-Z]?$/.test(s) ? s : null;
  }

  /* ------------------------------------------------------------ #/code/regs */
  function viewHome(head) {
    index().then(X => {
      const S = Object.entries(X).sort((a, b) => a[1].state.localeCompare(b[1].state));
      app.innerHTML = `<div class="fade-in">${head(crumbs('<span>State regulations</span>'), 'State regulations',
        `Read state agencies' rules in full, search their headings, and move between a rule and the statute behind it. ${fmt(S.length)} state${S.length === 1 ? '' : 's'} and ${fmt(S.reduce((a, x) => a + x[1].live, 0))} sections so far. To read two states on one subject, such as foster homes or restaurants, <a href="${ROOT}/compare">compare states</a>.`)}
        <section class="section code-body"><div class="code-titles">${S.map(([st, I]) => `<a class="code-title" href="${ROOT}/${st}"><b>${st.toUpperCase()}</b><span>${esc(I.name)}</span><em>${fmt(I.chapters)} chapters · ${fmt(I.live)} sections</em></a>`).join('')}</div>
        <p class="muted-line"><span>For federal agencies, see <a href="#/code/cfr">federal regulations</a>.</span></p></section></div>`;
    }).catch(fail);
  }

  /* ------------------------------------------------------------ #/code/regs/<st> */
  function viewState(st, params, head) {
    index().then(X => { const I = X[st]; if (!I) throw new Error('Regulations for that state are not here yet.'); return data(st, I, 'toc').then(T => [I, T]); }).then(([I, T]) => {
      const leaf = r => `<li class="${r[2] || r[3] === 'scan' ? '' : 'gone'}"><a href="${href(st, r[0])}"><b>${esc(r[0])}</b> <span>${esc(r[1])}</span></a>${r[2] ? `<em>${fmt(r[2])} §</em>` : r[3] === 'scan' ? '<em>scan only</em>' : '<em>none in force</em>'}</li>`;
      const tree = T.length === 1 && !T[0][0] ? `<ul class="code-leaves">${T[0][1].map(leaf).join('')}</ul>`
        : T.map(g => `<details class="code-node"><summary><span class="h">${esc(g[0] || 'Other chapters')}</span><em>${fmt(g[1].length)} chapter${g[1].length === 1 ? '' : 's'}</em></summary><div class="code-kids"><ul class="code-leaves">${g[1].map(leaf).join('')}</ul></div></details>`).join('');
      app.innerHTML = `<div class="fade-in">${head(crumbs(`<a href="${ROOT}">State regulations</a>`, `<span>${esc(I.state)}</span>`), esc(I.name),
        `Browse ${fmt(I.chapters)} chapters and ${fmt(I.live)} sections, or search the headings. The statutes are in the <a href="#/code/${st}">${esc(I.state)} code</a>.${I.changes ? ` See <a href="${ROOT}/${st}/changes">what has changed</a> since ${esc(day(I.since))}.` : ''}`)}
        <section class="section code-body">
          <form class="code-search" id="sr-go"><input type="search" class="input" id="sr-q" value="${esc(params.get('q') || '')}" placeholder="A citation (${esc(cite(I, I.ex))}) or words from a heading" aria-label="Search ${esc(I.name)}"><button class="btn btn-primary">Search</button></form>
          <div id="sr-hits" aria-live="polite"></div><div id="sr-tree">${tree}</div>${credit(I)}
        </section></div>`;
      const q = document.getElementById('sr-q'), hits = document.getElementById('sr-hits'), tr = document.getElementById('sr-tree');
      const search = () => {
        const v = q.value.trim(), sec = sectionOf(st, v);
        if (!v) { hits.innerHTML = ''; tr.hidden = false; return; }
        hits.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Searching…</p>';
        data(st, I, 'find').then(F => {
          if (q.value.trim() !== v) return;
          if (sec) {
            const f = F.find(x => x[0] === sec);
            if (f) { location.hash = href(st, f[2], sec); return; }
            if (T.some(g => g[1].some(r => r[0] === sec))) { location.hash = href(st, sec); return; }
          }
          const words = v.toLowerCase().split(/[^a-z0-9.:]+/).filter(Boolean);
          const has = s => { const l = s.toLowerCase(); return words.every(w => l.includes(w)); };
          const chs = T.flatMap(g => g[1]).filter(r => has(r[0] + ' ' + r[1])), rows = F.filter(x => has(x[0] + ' ' + x[1]));
          tr.hidden = true;
          hits.innerHTML = (chs.length || rows.length ? '' : '<p class="muted-line">No heading matches. Try fewer words.</p>')
            + (chs.length ? `<h2>Chapters</h2><ul class="code-leaves">${chs.slice(0, 30).map(leaf).join('')}</ul>` : '')
            + (rows.length ? `<h2>Sections</h2><p class="muted-line">${rows.length > 200 ? `The first 200 of ${fmt(rows.length)}` : fmt(rows.length)} matching</p><ul class="code-leaves">${rows.slice(0, 200).map(x => `<li><a href="${href(st, x[2], x[0])}"><b>${esc(I.sec)}${esc(x[0])}</b> <span>${esc(x[1])}</span></a></li>`).join('')}</ul>` : '');
        }).catch(e => { hits.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
      };
      document.getElementById('sr-go').addEventListener('submit', e => { e.preventDefault(); search(); });
      q.addEventListener('input', () => { if (!q.value.trim()) search(); });
      if (q.value) search();
    }).catch(fail);
  }

  /* ------------------------------------------------------------ #/code/regs/<st>/<chapter> */
  const say = (st, ps) => ps.map(p => typeof p === 'string' ? esc(p).replace(/\n/g, '<br>')
    : `<a href="${p[0][0] === '@' ? own(st, p[0].slice(1).split('@')) : '#/code/' + esc(p[0].split('/').map(encodeURIComponent).join('/'))}">${esc(p[1])}</a>`).join('');
  function items(st, I, c, list) {
    const out = []; let rows = [];
    const flush = () => { if (rows.length) out.push(`<div class="usc-table-wrap" tabindex="0"><table class="usc-statute-table"><tbody>${rows.map(r => `<tr>${r.map(x => Array.isArray(x) ? `<td${x[1] > 1 ? ` colspan="${x[1]}"` : ''}${x[2] > 1 ? ` rowspan="${x[2]}"` : ''}>${esc(x[0])}</td>` : `<td>${esc(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`); rows = []; };
    for (const x of list) {
      if (x[0] === 'row') { rows.push(x[1]); continue; }
      flush();
      if (x[0] === 'h') out.push(`<p class="usc-b cfr-h"><b>${esc(x[1])}</b></p>`);
      else if (x[0] === 'fig') out.push(`<p class="usc-b muted-line"><a href="${esc(official(I, c))}" target="_blank" rel="noopener">See the picture in the official text ↗</a></p>`);
      else out.push(`<p class="usc-b${x[2] ? ' sr-d' + Math.min(x[2], 4) : ''}">${say(st, x[1])}</p>`);
    }
    flush();
    return out.join('');
  }
  function viewChapter(st, c, params, head) {
    index().then(X => { const I = X[st]; if (!I) throw new Error('Regulations for that state are not here yet.'); return Promise.all([data(st, I, 'toc'), data(st, I, 'ch/' + file(c))]).then(r => [I, ...r]); }).then(([I, T, M]) => {
      const s = params.get('s') || '', hit = s && M.s.find(x => x[0] === s);
      const pg = hit ? hit[2] : Math.max(0, Math.min(+params.get('c') || 0, M.n - 1));
      const all = T.flatMap(g => g[1]).filter(r => r[2]), at = all.findIndex(r => r[0] === c), prev = all[at - 1], next = at >= 0 ? all[at + 1] : null;
      const here = M.s.filter(x => x[2] === pg), live = M.s.filter(x => !x[3]).length;
      const to = n => `${href(st, c)}${n ? '?c=' + n : ''}`;
      const pager = M.n > 1 ? `<div class="code-pager"><span>${pg ? `<a class="btn btn-ghost" href="${to(pg - 1)}">← Earlier sections</a>` : ''}</span><span>${esc(here[0][0])}–${esc(here[here.length - 1][0])} · page ${pg + 1} of ${M.n}</span><span>${pg < M.n - 1 ? `<a class="btn btn-ghost" href="${to(pg + 1)}">Later sections →</a>` : ''}</span></div>` : '';
      app.innerHTML = `<div class="fade-in code-sec">${head(crumbs(`<a href="${ROOT}">State regulations</a>`, `<a href="${ROOT}/${st}">${esc(I.state)}</a>`, `<span>${esc(I.ch)} ${esc(c)}</span>`),
          `<span class="code-cite">${esc(I.cite)} ${esc(I.ch.toLowerCase())} ${esc(c)}</span>${esc(M.h)}`, '')}
        <section class="section" style="padding-top:20px">
          <p class="muted-line"><span>${M.g ? esc(M.g) + ' · ' : ''}${M.d === 'scan' ? 'Scanned copy only' : `${fmt(live)} section${live === 1 ? '' : 's'} in force`}${month(M.d) ? ` · chapter revised ${month(M.d)}` : ''} · <a href="${esc(official(I, c))}" target="_blank" rel="noopener">Official text ↗</a></span></p>
          ${M.s.length > 1 ? `<details class="code-node cfr-toc"><summary><span class="k">Sections</span> <span class="h">${fmt(M.s.length)} in this chapter</span></summary><div class="code-kids"><ul class="code-leaves" id="sr-secs"></ul></div></details>` : ''}${pager}
          <div class="usc-text" id="sr-text"><p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p></div>${pager}
          <div class="code-pager">${prev ? `<a class="btn btn-ghost" href="${href(st, prev[0])}">← ${esc(I.ch)} ${esc(prev[0])}</a>` : '<span></span>'}${next ? `<a class="btn btn-ghost" href="${href(st, next[0])}">${esc(I.ch)} ${esc(next[0])} →</a>` : '<span></span>'}</div>
          ${credit(I)}
        </section></div>`;
      const toc = app.querySelector('.cfr-toc');
      if (toc) toc.addEventListener('toggle', () => {
        const ul = document.getElementById('sr-secs'); if (!toc.open || ul.dataset.done) return;
        ul.innerHTML = M.s.map(x => `${x[4] ? `<li class="sr-group">${esc(x[4])}</li>` : ''}<li class="${x[3] ? 'gone' : ''}"><a href="${href(st, c, x[0])}"><b>${esc(I.sec)}${esc(x[0])}</b> <span>${esc(x[1])}</span></a></li>`).join(''); ul.dataset.done = 1;
      });
      const el = document.getElementById('sr-text');
      if (!M.n) { el.innerHTML = items(st, I, c, M.pre) || '<p class="muted-line">This chapter has no sections in force.</p>'; return; }
      return data(st, I, `tx/${file(c)}.${pg}`).then(P => {
        if (!el.isConnected) return;
        const meta = new Map(here.map(x => [x[0], x]));
        el.innerHTML = (pg ? '' : items(st, I, c, M.pre)) + P.map(([n, a, b, notes]) => {
          const m = meta.get(n) || [n, '', 0, 0, ''];
          return `${m[4] ? `<h2 class="cfr-sub">${esc(m[4])}</h2>` : ''}<h3 class="cfr-sec${m[3] ? ' sr-gone' : ''}" id="s-${esc(n)}"><a href="${href(st, c, n)}" data-s="${esc(n)}" class="cfr-anchor" title="Link to this section">${esc(I.sec)}${esc(n)}</a> ${esc(m[1])}</h3>`
            + items(st, I, c, b) + (a.length ? `<p class="usc-b sr-note"><b>Authority:</b> ${say(st, a)}</p>` : '')
            + notes.map(x => `<p class="usc-b sr-note">${say(st, x)}</p>`).join('');
        }).join('');
        el.addEventListener('click', e => {
          const k = e.target.closest('.cfr-anchor'); if (!k) return;
          e.preventDefault();
          history.replaceState(null, '', href(st, c, k.dataset.s));
          if (navigator.clipboard) navigator.clipboard.writeText(location.href).then(() => { k.title = 'Link copied'; }).catch(() => {});
        });
        if (I.changes) C.loadScriptOnce('app-regs-changes.js').then(() => window.LexRegsChanges.earlier(el, st, I, c, P, meta)).catch(() => {});
        const h = hit && document.getElementById('s-' + hit[0]);
        if (h) { const off = (document.querySelector('header') || {}).offsetHeight || 0; window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - off - 12); h.classList.add('cfr-hit'); }
        else if (s) el.insertAdjacentHTML('afterbegin', `<p class="code-status">${esc(I.sec)}${esc(s)} is not in this chapter.</p>`);
      }).catch(e => { if (el.isConnected) el.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
    }).catch(fail);
  }

  /* the regulations issued under a state statute section, for its page in app-code.js: [I, [[section, heading, chapter]]] or null */
  function under(t, k) {
    const st = t.slice(0, 2);
    return index().then(X => X[st] && X[st].auth.includes(t) ? data(st, X[st], 'auth/' + encodeURIComponent(t)).then(A => A[k] ? [X[st], A[k], st] : null) : null).catch(() => null);
  }
  function pane(el, name, R) {
    const [I, rows, st] = R, by = new Map();
    rows.forEach(r => by.has(r[2]) ? by.get(r[2]).push(r) : by.set(r[2], [r]));
    el.innerHTML = `<h2>State regulations</h2><p class="muted-line"><span>${fmt(rows.length)} section${rows.length === 1 ? '' : 's'} of the <a href="${ROOT}/${st}">${esc(I.name)}</a> cite${rows.length === 1 ? 's' : ''} ${esc(name)} as authority.</span></p>
      ${[...by].map(([c, rs]) => `<details class="code-node"${by.size === 1 || rows.length <= 12 ? ' open' : ''}><summary><span class="k">${esc(I.ch)} ${esc(c)}</span><em>${fmt(rs.length)}</em></summary><div class="code-kids"><ul class="code-leaves">${rs.map(r => `<li><a href="${href(st, c, r[0])}"><b>${esc(I.sec)}${esc(r[0])}</b> <span>${esc(r[1])}</span></a></li>`).join('')}</ul></div></details>`).join('')}
      <p class="attrib">From the authority printed with each rule (${esc(I.by)}), as published on ${esc(day(I.got))}.</p>`;
  }

  function view(seg, params, head) {
    const st = (seg[2] || '').toLowerCase(), c = seg[3] ? decodeURIComponent(seg[3]) : '';
    if (!st) viewHome(head);
    else if (st === 'compare') more('app-regs-compare.js', () => window.LexRegsCompare(params, head));
    else if (c === 'changes') more('app-regs-changes.js', () => window.LexRegsChanges.page(st, params, head));
    else if (!c) viewState(st, params, head);
    else viewChapter(st, c, params, head);
  }
  // pages in files of their own, loaded when asked for: compare states, and what changed in a state's code
  const more = (file, run) => C.loadScriptOnce(file).then(run).catch(() => fail(new Error('The page could not be loaded right now.')));
  window.LexStateRegs = { view, under, pane, kit: { ROOT, json, index, data, file, href, items, say, fail, crumbs, credit, official, day } };
})();
