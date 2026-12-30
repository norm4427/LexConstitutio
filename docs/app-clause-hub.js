/* Annotated Constitution > clause panel > "Connected": what else on the site turns on this clause, gathered through the
   clause crosswalk (data/clause-xwalk.js, scripts/build_clause_xwalk.py):
     - doctrines that rest on the clause (the doctrine pages' "The text" picks, with hand-checked additions)
     - Originalist's Corner topics
     - circuit splits whose question or sides name the clause (data/split-links.js, scripts/build_split_links.py)
     - cases pending at the Supreme Court on those doctrines (data/pending.js)
     - early federal laws sorted under the clause in the historical analogue finder (data/analogues.js)
   Loaded by renderConstitution in app.js when a clause panel opens; adds a section and a nav link after the scholarship
   (brainstorm idea 9; PLANS/duet-clause-hubs.md). Every part is optional: a part with nothing behind it is left out. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, fmt, hashFor, loadData, fmtDate } = C;
  const open = () => new URLSearchParams(location.hash.split('?')[1] || '').get('c') || '';
  const PSTAGE = { argued: 'Argued', granted: 'Review granted', petition: 'Petition filed' };
  const TL_KIND = {
    draft: 'Drafting', amend: 'Amendment', ratif: 'Ratification', law: 'Early laws',
    statute: 'Statute', case: 'Decision', overrul: 'Overruled', test: 'Test change',
    split_open: 'Split opened', split_close: 'Split resolved',
  };
  const TL_AI = '<span class="dc-ai" title="AI-generated summary; may contain errors.">AI</span>';
  const isSplit = e => e.k === 'split_open' || e.k === 'split_close';   // the split question is AI-written: label it at the title
  const MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'June', 'July', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec'];
  const tlDate = e => {
    const d = e.d || '';
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d);
    if (m) return `${MON[+m[2]]} ${+m[3]}, ${m[1]}`;
    return String(e.y || d);
  };

  function artBarsHtml(art, artN, label) {
    if (!art || !art.length) return '';
    const byY = new Map(art);
    const minY = art[0][0], maxY = art[art.length - 1][0];
    const span = Math.max(1, maxY - minY + 1);
    const binSize = span > 120 ? 10 : span > 45 ? 5 : 1;
    const start = Math.floor(minY / binSize) * binSize;
    const bins = [];
    for (let y = start; y <= maxY; y += binSize) {
      let sum = 0;
      for (let k = y; k < y + binSize; k++) sum += byY.get(k) || 0;
      bins.push([y, sum]);
    }
    const maxV = Math.max(1, ...bins.map(b => b[1]));
    const W = 360, H = 92, padL = 28, padR = 8, padT = 8, padB = 22;
    const iw = W - padL - padR, ih = H - padT - padB;
    const stepW = iw / bins.length;
    const bw = Math.max(2, stepW - (bins.length > 35 ? 0.5 : 1.5));
    const lblEvery = Math.max(1, Math.ceil(bins.length / 5));
    const minGap = Math.max(2, Math.ceil(lblEvery * 0.7));
    const rects = bins.map(([y, v], i) => {
      const h = v ? Math.max(2, Math.round((v / maxV) * ih)) : 0;
      const x = padL + i * stepW;
      const range = binSize > 1 ? `${y}–${Math.min(y + binSize - 1, maxY)}` : String(y);
      const showLbl = i === 0 || i === bins.length - 1 || (i % lblEvery === 0 && i >= minGap && (bins.length - 1 - i) >= minGap);
      const lbl = showLbl
        ? `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="${i === 0 ? 'start' : i === bins.length - 1 ? 'end' : 'middle'}" font-size="11" fill="var(--ink-2)" stroke="none">${y}</text>`
        : '';
      return (v ? `<rect x="${x.toFixed(1)}" y="${(padT + ih - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h}" rx="1" fill="var(--accent)" stroke="none"><title>${range}: ${v} ${label}${v === 1 ? '' : 's'}</title></rect>` : '') + lbl;
    }).join('');
    const yTicks = `<text x="${padL - 4}" y="${padT + 9}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">${maxV}</text>`
      + `<text x="${padL - 4}" y="${padT + ih}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">0</text>`;
    const unit = binSize > 1 ? `${binSize}-year periods` : 'year';
    return `<figure class="tl-bars"><figcaption><span>${esc(label === 'article' ? 'Articles' : 'Proposed amendments')} by ${unit}</span><small>${fmt(artN)} total (${minY}–${maxY})</small></figcaption>
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)} counts by year">${yTicks}<line x1="${padL}" y1="${padT + ih}" x2="${W - padR}" y2="${padT + ih}" stroke="var(--line)" stroke-width="1"/>${rects}</svg></figure>`;
  }

  function timelineBody(tl, opt) {
    if (!tl) return '';
    const evs = tl.events || [], art = tl.art || [];
    if (!evs.length && !art.length) return '';
    const limit = (opt && opt.limit) || 18;
    const counts = {};
    for (const e of evs) counts[e.k] = (counts[e.k] || 0) + 1;
    const kinds = Object.keys(TL_KIND).filter(k => counts[k]);
    const row = (e, idx) => `<li class="ach-tl-ev ach-tl-${esc(e.k)}" data-k="${esc(e.k)}"${idx >= limit ? ' data-extra="1" hidden' : ''}>
      <span class="ach-tl-when">${esc(tlDate(e))}</span>
      <div class="ach-tl-main">
        <span class="ach-tl-k">${esc(TL_KIND[e.k] || e.k)}</span>
        <a class="t" href="${esc(e.h)}">${esc(e.t)}</a>${e.ai && isSplit(e) ? ' ' + TL_AI : ''}
        ${e.r ? `<div class="m">Related: <a href="${esc(e.r)}">${esc(e.rt || 'view record')}</a></div>` : ''}
        ${e.m ? `<div class="m">${esc(e.m)}${e.ai && !e.s && !isSplit(e) ? ' ' + TL_AI : ''}</div>` : ''}
        ${e.s ? `<div class="m">${esc(e.s)}${e.ai ? ' ' + TL_AI : ''}</div>` : ''}
      </div></li>`;
    const chips = kinds.length > 1
      ? `<div class="ach-tl-chips" role="group" aria-label="Filter timeline"><button type="button" class="chip on" data-tlk="">All · ${fmt(evs.length)}</button>${kinds.map(k => `<button type="button" class="chip" data-tlk="${k}">${esc(TL_KIND[k])} · ${fmt(counts[k])}</button>`).join('')}</div>`
      : '';
    const showAll = evs.length > limit
      ? `<button type="button" class="btn btn-ghost btn-sm ach-tl-more">Show all ${fmt(evs.length)} events</button>`
      : '';
    const years = evs.length ? `${evs[0].y}–${evs[evs.length - 1].y}` : '';
    return `<section class="ac-sec ach ach-tl" id="acs-timeline">
      <h4>Timeline${years ? ` <small>${esc(years)}</small>` : ''}</h4>
      <p class="ac-intro">Drafting, amendments, early laws, leading decisions, overrulings, test changes and circuit splits for this clause, sorted by year.</p>
      ${art.length ? artBarsHtml(art, tl.artN || art.reduce((a, b) => a + b[1], 0), 'article') : ''}
      ${chips}
      ${evs.length ? `<ol class="ach-tl-list">${evs.map(row).join('')}</ol>${showAll}` : ''}
      <p class="attrib">Sources: Madison’s notes, Elliot’s Debates, Annals of Congress, Senate Journal, Constitution Annotated, NARA Amending America (CC0), early Congress acts, Supreme Court Database, confirmed overrulings, doctrine evolution maps, circuit splits (CourtListener) and OpenAlex article years.</p>
    </section>`;
  }

  function loadTimelineShard(id) {
    return new Promise((resolve, reject) => {
      if (typeof document === 'undefined' || !document.head) return reject(new Error('no dom'));
      window.TIMELINES_D = window.TIMELINES_D || {};
      const key = 'c:' + id;
      if (window.TIMELINES_D[key]) return resolve(window.TIMELINES_D[key]);
      const s = document.createElement('script');
      s.src = window.lcUrl(`data/timelines/c/${encodeURIComponent(id)}.js`);
      s.onload = () => resolve(window.TIMELINES_D[key] || null);
      s.onerror = () => reject(new Error('no shard'));
      document.head.appendChild(s);
    });
  }

  function wireTimeline(sec) {
    if (!sec) return;
    let active = '', expanded = false;
    const sync = () => {
      const more = sec.querySelector('.ach-tl-more');
      sec.querySelectorAll('.ach-tl-ev').forEach(li => {
        const match = !active || li.dataset.k === active;
        const cap = !active && !expanded && li.dataset.extra === '1';
        li.hidden = !match || cap;
      });
      if (more) more.hidden = !!active || expanded;
    };
    sec.addEventListener('click', e => {
      const btn = e.target.closest('[data-tlk]');
      if (btn) {
        active = btn.dataset.tlk;
        sec.querySelectorAll('[data-tlk]').forEach(b => b.classList.toggle('on', b === btn));
        sync();
        return;
      }
      if (e.target.closest('.ach-tl-more')) { expanded = true; sync(); }
    });
  }

  function body(id, X, DI, L, P, A) {
    const r = X.c[id];
    if (!r) return '';
    const [key, , , dids, topics] = r;
    const dname = new Map((DI ? DI.d : []).map(d => [d[0], d[1]]));
    const parts = [];
    // doctrines: main doctrines first, narrower ones after their parent (as listed in the crosswalk)
    const ds = dids.filter(d => dname.has(d));
    if (ds.length) parts.push(`<h5>Doctrines</h5><div class="tags ach-tags">${ds.map(d => `<a class="tag" href="#/doctrines/${esc(d)}">${esc(dname.get(d))}</a>`).join('')}</div>`);
    if (topics.length) parts.push(`<h5>Originalist's Corner</h5><div class="tags ach-tags">${topics.map(t => `<a class="tag corner-tag" href="#/corner/${esc(t)}">${esc((C.CORNER_NAMES || {})[t] || t)}</a>`).join('')}</div>`);
    // circuit splits: tagged with this clause, or with its constitution key when the key holds only this clause
    const only = (X.u[key] || []).length === 1;
    const sp = L ? Object.entries(L.s).filter(([, x]) => x[0].includes(id) || (only && x[0].includes(key)))
      .sort((a, b) => a[1][5] - b[1][5] || String(b[1][4]).localeCompare(String(a[1][4]))) : [];
    if (sp.length) {
      const open = sp.filter(([, x]) => !x[5]).length;
      parts.push(`<h5>Circuit splits <small>${fmt(sp.length)}${open < sp.length ? `, ${fmt(open)} unresolved` : ''}</small></h5>
        <ul class="mini-list">${sp.slice(0, 5).map(([sid, x]) => `<li><a class="t" href="#/split/${esc(sid)}">${esc(x[2])}</a><div class="m">${x[5] ? 'Resolved by the Supreme Court' : 'Unresolved'} · circuits split ${esc(x[3])}${x[4] ? ' · latest ' + esc(x[4]) : ''}</div></li>`).join('')}</ul>
        ${sp.length > 5 ? `<a class="link-arrow" href="${hashFor('splits', { cl: id })}">All ${fmt(sp.length)} splits</a>` : ''}`);
    }
    // pending at the Supreme Court on the clause's doctrines (one row per docket)
    const seen = new Set(), pend = [];
    for (const d of ds) for (const p of ((P && P.d) || {})[d] || []) if (!seen.has(p[0])) { seen.add(p[0]); pend.push([p, d]); }
    if (pend.length) {
      pend.sort((a, b) => ({ argued: 0, granted: 1 }[a[0][2]] ?? 2) - ({ argued: 0, granted: 1 }[b[0][2]] ?? 2) || String(b[0][3]).localeCompare(String(a[0][3])));
      parts.push(`<h5>Pending at the Supreme Court <small>${fmt(pend.length)}</small></h5>
        <ul class="mini-list">${pend.slice(0, 5).map(([p, d]) => `<li><a class="t" href="${esc(p[5])}"${/^https?:/.test(p[5]) ? ' target="_blank" rel="noopener"' : ''}>${esc(p[1])}</a><div class="m">No. ${esc(p[0])} · ${esc(PSTAGE[p[2]] || p[2])} ${esc(fmtDate(p[3]))} · ${esc(dname.get(d))}</div></li>`).join('')}</ul>`);
    }
    const an = A ? A.subjects.filter(s => (s.cl || []).some(c => c[0] === id)) : [];
    if (an.length) parts.push(`<h5>Early federal laws</h5><ul class="mini-list">${an.map(s => `<li><a class="t" href="${hashFor('analogues', { s: s.id })}">${esc(s.name)}</a><div class="m">${fmt(s.n)} acts of the first Congresses</div></li>`).join('')}</ul>`);
    if (!parts.length) return '';
    return `<section class="ac-sec ach" id="acs-connected"><h4>Connected</h4>
      <p class="ac-intro">Doctrines, circuit splits, pending cases and early laws on this site that turn on this clause.</p>
      ${parts.join('')}
      <p class="attrib">Doctrines: the clauses each doctrine page names under "The text". Circuit splits: found in the courts of appeals' published opinions (CourtListener) and listed when their question or a side names this clause; questions summarized by AI. Pending cases: supremecourt.gov dockets matched to the doctrines by AI. Early laws: the historical analogue finder's subjects for this clause.</p></section>`;
  }

  // the words that find a clause's counterparts in the state constitutions (#/code/constitutions), for clauses the states have too
  const STATE_Q = { establishment: 'preference by law to any religious establishment', 'free-exercise': 'religious freedom', 'free-speech': 'freedom of speech', 'free-press': 'liberty of the press', 'assembly-petition': 'assemble and petition the government',
    'second-amendment': 'right to bear arms', 'third-amendment': 'soldiers quartered in any house', 'fourth-amendment': 'unreasonable searches and seizures', 'grand-jury': 'grand jury indictment', 'double-jeopardy': 'twice put in jeopardy',
    'self-incrimination': 'compelled to be a witness against himself', 'due-process-5': 'due process of law', 'due-process-14': 'due process of law', takings: 'private property taken for public use just compensation', 'sixth-trial': 'speedy public trial impartial jury',
    confrontation: 'confront the witnesses against him', counsel: 'right to appear and defend by counsel', 'seventh-amendment': 'trial by jury in civil cases', 'eighth-amendment': 'excessive bail cruel punishment', 'ninth-amendment': 'enumeration of rights shall not deny others retained by the people',
    'equal-protection': 'equal protection of the laws', 'contract-clause': 'law impairing the obligation of contracts', 'attainder-ex-post-facto': 'ex post facto law bill of attainder', habeas: 'habeas corpus suspended', pardon: 'governor pardons reprieves', impeachment: 'impeachment tried by the senate',
    militia: 'militia', presentment: 'governor veto bill returned', 'speech-debate': 'legislators privileged from arrest speech or debate' };
  const statesLink = id => STATE_Q[id] ? `<a class="link-arrow" href="${hashFor('code/constitutions', { q: STATE_Q[id] })}">Every state’s wording, side by side</a>` : '';

  function statesTodayBody(id, SFC) {
    if (!SFC || !SFC.clauses || !SFC.clauses[id] || !SFC.clauses[id].length)
      return statesLink(id) && `<section class="ac-sec ach ach-states" id="acs-states-today"><h4>How the states word this</h4><p>${statesLink(id)}</p></section>`;
    const rows = SFC.clauses[id].map(r => { const [loc, t, n] = (SFC.provisions || {})[`${r.st}/${r.k}`] || [r.k, '']; return { ...r, loc, t, n }; });
    const stMeta = SFC.states || {};
    const cards = rows.map(r => {
      const st = stMeta[r.st] || { name: r.st.toUpperCase(), code: '' };
      const href = st.code ? `#/code/${encodeURIComponent(st.code)}/${encodeURIComponent(r.k)}` : '';
      const cite = href ? `<a class="t" href="${href}">${esc(st.name)} · ${esc(r.loc)}</a>` : `<b>${esc(st.name)} · ${esc(r.loc)}</b>`;
      const methodBadge = r.m === 'rule'
        ? '<span class="ach-st-m" title="Matched by a keyword rule against the official text">keyword match</span>'
        : '<span class="ach-st-m" title="Matched by an AI model and checked against the official text; may contain errors">AI-checked</span>';
      return `<article class="ach-st-card">
        <header>${cite} ${methodBadge}<div class="m">${esc(r.t)}</div></header>
        <blockquote class="ac-q"><p>${esc(r.q)}</p></blockquote>
        ${r.n ? `<p class="ach-st-note">${esc(r.n)} ${TL_AI}</p>` : ''}
        ${href ? `<a class="link-arrow" href="${href}">Read section &amp; state cases</a>` : ''}
      </article>`;
    });
    // the first few in view, the rest one tap away, so the sections below stay in reach
    const list = cs => `<div class="ach-st-list">${cs.join('')}</div>`, keep = cards.length > 5 ? 4 : cards.length;
    const stateList = [...new Set(rows.map(r => r.st))];
    const stateNames = stateList.length > 12 ? `${stateList.length} states` : stateList.map(k => (stMeta[k] || { name: k }).name).join(', ');
    const credits = [...new Set(rows.map(r => (stMeta[r.st] || {}).credit).filter(Boolean))].join('; ');
    const stCounts = {};
    for (const r of rows) stCounts[r.st] = (stCounts[r.st] || 0) + 1;
    const picker = stateList.length >= 6
      ? `<div class="ach-st-bar">
          <label class="ach-st-label" for="ach-st-pick-${esc(id)}">State</label>
          <select id="ach-st-pick-${esc(id)}" class="ach-st-pick">
            <option value="">All ${stateList.length} states (${cards.length} provisions)</option>
            ${[...stateList].sort((a, b) => ((stMeta[a] || { name: a }).name).localeCompare((stMeta[b] || { name: b }).name)).map(k => `<option value="${esc(k)}">${esc((stMeta[k] || { name: k.toUpperCase() }).name)}${stCounts[k] > 1 ? ` (${stCounts[k]})` : ''}</option>`).join('')}
          </select>
          <span class="ach-st-status" aria-live="polite"></span>
        </div>`
      : '';
    const cardHtml = (r, html) => html.replace('<article class="ach-st-card">', `<article class="ach-st-card" data-st="${esc(r.st)}">`);
    const tagged = cards.map((c, i) => cardHtml(rows[i], c));
    return `<section class="ac-sec ach ach-states" id="acs-states-today">
      <h4>How the states word this <small>${esc(stateNames)} · today’s text</small></h4>
      <p class="ac-intro">Today’s state constitution provisions matched to this federal clause. The matches and the one-line notes are the site’s own, made by an AI model and checked against the official text. The 1791 and 1868 counterparts are a separate section.</p>
      ${picker}
      <div class="ach-st-filtered" hidden></div>
      <div class="ach-st-all">
        ${list(tagged.slice(0, keep))}
        ${keep < tagged.length ? `<details class="ach-st-more"><summary>Show ${tagged.length - keep} more</summary>${list(tagged.slice(keep))}</details>` : ''}
      </div>
      ${statesLink(id) ? `<p>${statesLink(id)}</p>` : ''}
      <p class="attrib">Official current text: ${esc(credits || 'state legislature')}. Matches are Lex Constitutio’s own (AI-made and checked, plus keyword rules), not an official table of counterparts. Updated ${esc(SFC.built || '')}.</p>
    </section>`;
  }

  function wireStatesToday(sec) {
    if (!sec) return;
    const sel = sec.querySelector('.ach-st-pick');
    const allWrap = sec.querySelector('.ach-st-all');
    const filtWrap = sec.querySelector('.ach-st-filtered');
    const status = sec.querySelector('.ach-st-status');
    const det = sec.querySelector('.ach-st-more');
    if (det) {
      const sum = det.querySelector('summary');
      const n = det.querySelectorAll('.ach-st-card').length;
      if (sum) det.addEventListener('toggle', () => { sum.textContent = det.open ? `Hide ${n} more` : `Show ${n} more`; });
    }
    if (!sel || !allWrap || !filtWrap) return;
    sel.addEventListener('change', () => {
      const st = sel.value;
      if (!st) {
        filtWrap.hidden = true;
        filtWrap.innerHTML = '';
        allWrap.hidden = false;
        if (status) status.textContent = '';
        return;
      }
      const matches = [...allWrap.querySelectorAll('.ach-st-card')].filter(el => el.dataset.st === st);
      filtWrap.innerHTML = `<div class="ach-st-list">${matches.map(el => el.outerHTML).join('')}</div>`;
      filtWrap.hidden = false;
      allWrap.hidden = true;
      const label = (sel.options[sel.selectedIndex] || {}).textContent || st.toUpperCase();
      if (status) status.textContent = `${matches.length} provision${matches.length === 1 ? '' : 's'} in ${label.replace(/\s*\(\d+\)\s*$/, '')}`;
    });
  }

  function mount(id) {
    const opt = (n, g) => loadData(n, g).catch(() => null);
    return Promise.all([loadData('clause-xwalk', 'CLAUSE_XWALK'), opt('doctrines-index', 'DOCTRINES_INDEX'), opt('split-links', 'SPLIT_LINKS'),
      opt('pending', 'PENDING'), opt('analogues', 'ANALOGUES'), C.loadScriptOnce(`data/clause-parts/${encodeURIComponent(id)}.js`).then(() => window.CLAUSE_PARTS[id].s).catch(() => null), loadTimelineShard(id).catch(() => null)]).then(([X, DI, L, P, A, SFC, TL]) => {
      const panel = document.getElementById('ac-panel');
      if (!panel || open() !== id) return;
      if (!panel.querySelector('#acs-connected')) {
        const html = body(id, X, DI, L, P, A);
        if (html) C.clauseSection(panel, 'connected', 'Connected', html);
      }
      if (TL && !panel.querySelector('#acs-timeline')) {
        const tlHtml = timelineBody(TL);
        if (tlHtml) {
          C.clauseSection(panel, 'timeline', 'Timeline', tlHtml);
          wireTimeline(panel.querySelector('#acs-timeline'));
        }
      }
      if (SFC && !panel.querySelector('#acs-states-today')) {
        const stHtml = statesTodayBody(id, SFC);
        if (stHtml) {
          C.clauseSection(panel, 'states-today', 'States today', stHtml);
          wireStatesToday(panel.querySelector('#acs-states-today'));
        }
      }
      // state court decisions filed under the clause's place in the Constitution (site/sts/, scripts/build_state_sc_cites.py)
      const unit = (X.c[id] || [])[0];
      if (unit && window.LexCitator && !panel.querySelector('#acs-state-cases')) {
        const box = document.createElement('section'), many = (X.u[unit] || []).length > 1;
        box.className = 'ac-sec ach'; box.id = 'acs-state-cases';
        box.innerHTML = `<h4>State court decisions${many ? ` <small>${esc(X.c[id][2])}, all clauses</small>` : ''}</h4><div></div>`;
        LexCitator.mountClauseStates(box.lastElementChild, unit).then(ok => {
          if (!ok || open() !== id || !panel.isConnected || panel.querySelector('#acs-state-cases')) return;
          C.clauseSection(panel, 'state-cases', 'State cases', box);
        });
      }
      // federal courts of appeals decisions that cite this clause (docs/data/clause-appeals/, solo keys only)
      mountClauseAppeals(panel, id, X);
    }).catch(() => { /* the panel works without this section */ });
  }

  const CT_LABEL = { ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.', ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  const SHARED_APPEAL_KEYS = new Set(['am1', 'am5', 'am6', 'am14s1', 'a2s2c1', 'a2s2c2']);

  function appealsRowsHtml(rows, sort, ct) {
    const filtered = rows.filter(r => !ct || r[0] === ct);
    const sorted = filtered.slice().sort((a, b) => sort === 'cited'
      ? (b[6] - a[6] || String(b[4]).localeCompare(String(a[4])))
      : (String(b[4]).localeCompare(String(a[4])) || b[6] - a[6]));
    if (!sorted.length) return '<li class="muted-line">No decisions in this sample for the selected circuit.</li>';
    return sorted.slice(0, 12).map(([c, y, eid, name, date, cit, cites]) =>
      `<li><a class="t" href="#/circuit/${esc(c)}/${y}/${esc(eid)}">${esc(name)}</a><div class="m">${esc(CT_LABEL[c] || c)} · ${esc(date)}${cit ? ' · ' + esc(cit) : ''}${cites ? ` · ${fmt(cites)} later citation${cites === 1 ? '' : 's'}` : ''}</div></li>`
    ).join('');
  }

  function appealsHtml(id, idx, shard) {
    const meta = idx && idx.c && idx.c[id];
    if (!meta || !meta.n || !shard || !shard.rows || !shard.rows.length) return '';
    const opts = '<option value="">All circuits</option>' + (meta.ct || []).map(([c, n]) =>
      `<option value="${esc(c)}">${esc(CT_LABEL[c] || c)} (${fmt(n)})</option>`
    ).join('');
    const note = meta.n > shard.rows.length
      ? ` Showing a sample of ${fmt(shard.rows.length)} newest and most-cited decisions of ${fmt(meta.n)}.`
      : '';
    return `<div class="ach-ap" id="ach-appeals">
      <h5>Appeals decisions <small>${fmt(meta.n)} cite this clause</small></h5>
      <p class="ac-intro">Federal courts of appeals decisions that cite this clause.</p>
      <div class="ach-ap-bar">
        <div class="seg" role="group" aria-label="Sort appeals decisions">
          <button type="button" class="on" data-ap-sort="new" aria-pressed="true">Newest</button>
          <button type="button" data-ap-sort="cited" aria-pressed="false">Most cited</button>
        </div>
        <select class="ach-ap-ct" aria-label="Filter by circuit">${opts}</select>
      </div>
      <ul class="mini-list ach-ap-list">${appealsRowsHtml(shard.rows, 'new', '')}</ul>
      <p class="attrib">Court of appeals index (CourtListener, public domain).${note}${idx.built ? ` Updated ${esc(idx.built)}.` : ''}</p>
    </div>`;
  }

  function wireClauseAppeals(wrap, rows) {
    if (!wrap || !rows) return;
    let sort = 'new', ct = '';
    const list = wrap.querySelector('.ach-ap-list');
    const btns = wrap.querySelectorAll('[data-ap-sort]');
    const sel = wrap.querySelector('.ach-ap-ct');
    const draw = () => {
      if (list) list.innerHTML = appealsRowsHtml(rows, sort, ct);
      btns.forEach(b => {
        const on = b.dataset.apSort === sort;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    };
    btns.forEach(b => b.addEventListener('click', () => { sort = b.dataset.apSort; draw(); }));
    if (sel) sel.addEventListener('change', () => { ct = sel.value; draw(); });
  }

  function mountClauseAppeals(panel, id, X) {
    const key = ((X && X.c && X.c[id]) || [])[0];
    if (!key || SHARED_APPEAL_KEYS.has(key) || (X.u[key] || []).length !== 1) return;
    if (panel.querySelector('#ach-appeals')) return;
    C.loadScriptOnce('data/clause-appeals/index.js').then(() => {
      const idx = window.CLAUSE_APPEALS;
      if (!idx || !idx.c || !idx.c[id] || !idx.c[id].n || open() !== id || !panel.isConnected) return;
      return C.loadScriptOnce(`data/clause-appeals/${encodeURIComponent(id)}.js`).then(() => {
        const sh = window.CLAUSE_APPEALS_D && window.CLAUSE_APPEALS_D[id];
        if (!sh || !sh.rows || !sh.rows.length || open() !== id || !panel.isConnected || panel.querySelector('#ach-appeals')) return;
        const html = appealsHtml(id, idx, sh);
        if (!html) return;
        const sec = panel.querySelector('#acs-connected');
        if (sec) {
          const attrib = sec.querySelector(':scope > .attrib');
          if (attrib) attrib.insertAdjacentHTML('beforebegin', html);
          else sec.insertAdjacentHTML('beforeend', html);
        } else {
          C.clauseSection(panel, 'connected', 'Connected', `<section class="ac-sec ach" id="acs-connected"><h4>Connected</h4>${html}</section>`);
        }
        wireClauseAppeals(panel.querySelector('#ach-appeals'), sh.rows);
      });
    }).catch(() => {});
  }

  window.LexClauseHub = { mount, body, timelineBody, artBarsHtml, statesTodayBody, appealsHtml };
})();
