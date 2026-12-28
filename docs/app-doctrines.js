/* Doctrine landing pages (#/doctrines, #/doctrines/<id>) and the home-page doctrine map. Loaded by app.js on first use.
   Data: data/doctrines-index.js (groups, names, counts; for the map) and data/doctrines.js (each doctrine's guide sections,
   cases, articles and stance camps), both from scripts/build_doctrines.py and scripts/doctrine_taxonomy.py.
   Stance views: Doctrine camps (descriptions written by Claude, labelled AI; leading opinions; AI-assigned camp labels
   for cases and articles once scripts/doctrine_stances.py has run), Interpretive method (the site's keyword topics plus
   AI labels), and Justices (Supreme Court Database vote lineups, data/votes.js). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, withData } = C;
  const GROUP_HUE = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
  const GROUP_HUE_DARK = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];
  const CAMP_HUE = ['var(--ck0)', 'var(--ck1)', 'var(--ck2)'];   // the palette's first three slots (safe for any pairing), stepped per theme in styles-doctrines.css
  const SRC = { 1: 'Guide or leading opinion', 2: 'Topic tag (AI)', 4: 'Supreme Court Database issue', 8: 'Named in the summary', 32: 'Question presented (AI)', 64: 'Question presented names it', 128: 'Matched by citations' };
  const QP_NOTE = 'Recent decisions also keep the doctrines matched to them when review was granted: assigned by AI from the question presented, or, for a case not assigned by hand, because the question presented names the clause or doctrine.';
  const majors = X => X.d.filter(d => !d[6]), minorsOf = (X, pid) => X.d.filter(d => d[6] === pid);
  const AI_NOTE = '<span class="dc-ai" title="AI-generated summary or classification; may contain errors.">AI</span>';

  const groupStyle = (G, gid) => { const i = G.findIndex(g => g[0] === gid); return `--g:${GROUP_HUE[i]};--gd:${GROUP_HUE_DARK[i]}`; };

  /* ---------------------------------------------------------------- the map (home page and index) */
  function mapHtml(X, big) {
    const max = Math.max(...majors(X).map(d => d[4] + d[5]));
    return `<div class="dmap${big ? ' dmap-big' : ''}" role="list">${X.groups.map(([gid, gname]) => {
      const ds = majors(X).filter(d => d[2] === gid);
      return `<div class="dmap-g" style="${groupStyle(X.groups, gid)}" role="listitem">
        <${big ? 'h2' : 'h3'} class=\"dmap-gh\"><i aria-hidden="true"></i>${esc(gname)}</${big ? 'h2' : 'h3'}>
        <div class="dmap-tiles">${ds.map(d => {
          const n = d[4] + d[5], k = Math.sqrt(n / max), w = Math.round(90 + 140 * k), h = Math.round(58 + 46 * k);
          return `<a class="dmap-t" href="#/doctrines/${esc(d[0])}" style="flex:${w} 1 ${w}px;min-height:${h}px" data-tip="${esc(d[3])}" data-n="${fmt(d[4])} cases · ${fmt(d[5])} articles">
            <b>${esc(d[1])}</b><span>${fmt(d[4])} cases · ${fmt(d[5])} articles</span></a>`;
        }).join('')}</div></div>`;
    }).join('')}</div>`;
  }
  // a tooltip beside the pointer with the doctrine's one-line description (tiles already show the counts)
  let tip;
  function wireTips(root) {
    if (!tip) { tip = document.createElement('div'); tip.className = 'dmap-tip'; tip.setAttribute('role', 'tooltip'); tip.hidden = true; document.body.appendChild(tip); }
    root.addEventListener('pointermove', e => {
      const t = e.target.closest('.dmap-t');
      if (!t || e.pointerType === 'touch') { tip.hidden = true; return; }
      tip.innerHTML = `<b>${t.querySelector('b').innerHTML}</b><span>${esc(t.dataset.tip)}</span><em>${esc(t.dataset.n)}</em>`;
      tip.hidden = false;
      const r = tip.getBoundingClientRect(), x = e.clientX + 14 + r.width > innerWidth ? e.clientX - r.width - 14 : e.clientX + 14;
      tip.style.left = Math.max(6, x) + 'px'; tip.style.top = Math.min(e.clientY + 14, innerHeight - r.height - 6) + 'px';
    });
    root.addEventListener('pointerleave', () => { tip.hidden = true; });
    addEventListener('hashchange', () => { if (tip) tip.hidden = true; }, { once: true });
  }
  function mountHome(el) {
    loadData('doctrines-index', 'DOCTRINES_INDEX').then(X => {
      if (!el.isConnected) return;
      el.innerHTML = `<div class="section-head"><div><h2>Explore by doctrine</h2><p>${majors(X).length} doctrines in ${X.groups.length} groups. Larger tiles hold more material; select any doctrine to explore its cases, articles, guides, and competing viewpoints.</p></div><a class="link-arrow" href="#/doctrines">All doctrines →</a></div>${mapHtml(X)}`;
      wireTips(el);
    }).catch(() => { el.remove(); });
  }

  /* ---------------------------------------------------------------- index page */
  function viewIndex() {
    withData([['doctrines-index', 'DOCTRINES_INDEX']], X => {
      app.innerHTML = `<div class="fade-in"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><span>Doctrines</span></div>
        <h1>Doctrines</h1>
        <p>${majors(X).length} major doctrines of constitutional law, each with its leading cases, the scholarship, the Guide and advanced doctrine sections that teach it, and the competing viewpoints, plus ${X.d.length - majors(X).length} narrower doctrines listed under them below. Select a tile to explore it.</p>${C.learnTabs ? C.learnTabs('doctrines') : ''}</div>
        <section class="section" style="padding-top:28px">${mapHtml(X, true)}</section>
        <section class="section"><div class="dlist">${X.groups.map(([gid, gname]) => `<div class="dlist-g" style="${groupStyle(X.groups, gid)}"><h2><i aria-hidden="true"></i>${esc(gname)}</h2><ul class="mini-list">${majors(X).filter(d => d[2] === gid).map(d => { const mn = minorsOf(X, d[0]); return `<li><a class="t" href="#/doctrines/${esc(d[0])}">${esc(d[1])}</a><div class="m">${esc(d[3])}</div>${mn.length ? `<div class="dl-minor">${mn.map(x => `<a href="#/doctrines/${esc(x[0])}" title="${esc(x[3])}">${esc(x[1])}</a>`).join('')}</div>` : ''}</li>`; }).join('')}</ul></div>`).join('')}</div>
        <p class="attrib">Doctrine descriptions are AI-generated. Counts reflect the cases and articles linked on each page.</p></section></div>`;
      wireTips(app);
    });
  }

  /* ---------------------------------------------------------------- doctrine page */
  const caseLi = (D, cid, extra) => { const c = D.cases[cid]; if (!c) return ''; return `<li><a class="t" href="#/case/${esc(cid)}">${esc(c[0])}</a><div class="m">${[c[1], c[2]].filter(Boolean).map(esc).join(' · ')}${extra || ''}</div></li>`; };
  function artLi(a) {
    const cites = a.c != null && !a.rv ? ` · ${fmt(a.c)} citations` : '';
    const jn = (C.journalName && C.journalName(a.j)) || a.j;
    return `<li><a class="t" href="#/article/${encodeURIComponent(a.id)}">${esc(a.t)}</a><div class="m">${esc(a.a.slice(0, 3).join(', '))}${a.a.length > 3 ? ' et al.' : ''} · ${esc(jn)}${a.y ? ' ' + a.y : ''}${cites}${a.rv ? ' · Book review' : ''}</div></li>`;
  }
  const more = (id, n, shown, step) => n > shown ? `<button class="btn dc-more" data-more="${id}">Show ${fmt(Math.min(n - shown, step || 25))} more of ${fmt(n - shown)}</button>` : '';

  // Selected opinions, independent of keyword matches and the material list's ranking cutoff.
  // Use decision dates (not docket terms), U.S. Reports pinpoints and the Court's own words.
  // doctrines with an Evolution view (data/doctrine-evolution.js; scripts/build_doctrine_evolution.py checks this list)
  const ARGMAPS = new Set(['judicial-review', 'interpretation', 'incorporation', 'state-action', 'standing', 'sovereign-immunity', 'federal-jurisdiction', 'commerce-clause', 'dormant-commerce', 'spending-taxing', 'anticommandeering', 'preemption', 'section-five', 'separation-of-powers', 'appointments-removal', 'administrative-state', 'war-foreign-affairs', 'presidential-immunity', 'equal-protection', 'affirmative-action', 'substantive-due-process', 'procedural-due-process', 'economic-liberty', 'takings', 'second-amendment', 'voting', 'campaign-finance', 'free-speech', 'free-exercise', 'establishment', 'fourth-amendment', 'self-incrimination', 'trial-rights', 'punishment', 'sex-discrimination', 'abortion', 'incitement', 'confrontation', 'chevron']);   // data/argument-maps/<id>.js (build_argument_maps.py checks this list)
  const EVOLUTION = new Set(['second-amendment', 'establishment', 'free-exercise', 'commerce-clause', 'incitement', 'fourth-amendment', 'economic-liberty', 'abortion', 'sex-discrimination', 'affirmative-action', 'chevron', 'confrontation', 'takings', 'standing', 'self-incrimination', 'dormant-commerce', 'punishment', 'voting', 'appointments-removal', 'administrative-state', 'anticommandeering', 'trial-rights', 'procedural-due-process', 'substantive-due-process', 'sovereign-immunity', 'section-five', 'campaign-finance', 'equal-protection', 'free-speech', 'separation-of-powers', 'presidential-immunity', 'war-foreign-affairs', 'spending-taxing', 'state-action', 'incorporation', 'preemption', 'federal-jurisdiction', 'judicial-review', 'interpretation']);
  const timelines = new Map([
    ['chevron', [
      { date: '1944-12-04', cid: '1940-1955/12', name: 'Skidmore v. Swift & Co.',
        topic: 'Weight of agency guidance', cite: '323 U.S. 134, 140',
        pdf: 'https://tile.loc.gov/storage-services/service/ll/usrep/usrep323/usrep323134/usrep323134.pdf',
        excerpts: ['power to persuade, if lacking power to control.'] },
      { date: '1984-06-25', cid: '1983/82-1005', name: 'Chevron U.S.A. Inc. v. Natural Resources Defense Council, Inc.',
        topic: 'When the statute is silent or ambiguous', cite: '467 U.S. 837, 843',
        pdf: 'https://tile.loc.gov/storage-services/service/ll/usrep/usrep467/usrep467837/usrep467837.pdf',
        excerpts: ['the question for the court is whether the agency’s answer is based on a permissible construction of the statute.'] },
      { date: '2001-06-18', cid: '2000/99-1434', name: 'United States v. Mead Corp.',
        topic: 'Does Chevron apply to tariff classifications?', cite: '533 U.S. 218, 221',
        pdf: 'https://tile.loc.gov/storage-services/service/ll/usrep/usrep533/usrep533218/usrep533218.pdf',
        excerpts: ['We agree that a tariff classification has no claim to judicial deference under Chevron',
          'the ruling is eligible to claim respect according to its persuasiveness.'] },
      { date: '2015-06-25', cid: '2014/14-114', name: 'King v. Burwell',
        topic: 'Who interprets the health insurance tax credit?', cite: '576 U.S. 473, 486',
        pdf: 'https://www.supremecourt.gov/opinions/boundvolumes/576US2PP_Web.pdf#page=58',
        excerpts: ['This is not a case for the IRS. It is instead our task to determine the correct reading of Section 36B.'] },
      { date: '2024-06-28', cid: '2023/22-451', name: 'Loper Bright Enterprises v. Raimondo',
        topic: 'What happens to Chevron and cases that relied on it?', cite: '603 U.S. 369, 412',
        pdf: 'https://www.supremecourt.gov/opinions/23pdf/603us1r54_o7jp.pdf',
        excerpts: ['Chevron is overruled.', 'we do not call into question prior cases that relied on the Chevron framework.'] },
    ]],
  ]);

  // Only the Guide and leading opinions (source bit 1) qualify. Keyword matches alone
  // can feature a doctrine without deciding it. Keep bespoke selections intact.
  function chronology(d, S, O, artById, ST, P) {
    const cases = new Map(S.cases.map(c => [c.id, c]));
    const selected = timelines.get(d.id);
    const ids = new Set(selected ? selected.map(e => e.cid) : d.cases.filter(([, s]) => s & 1).map(([id]) => id));
    const events = [];
    for (const cid of ids) {
      const c = cases.get(cid);
      if (!c || !/^\d{4}-\d{2}-\d{2}$/.test(c.dec) || !Number.isFinite(Date.parse(c.dec))) continue;
      const special = selected && selected.find(e => e.cid === cid);
      const notes = d.camps.flatMap(camp => camp.ops.filter(([id, text]) => id === cid && text).map(([, text]) => text));
      // Require confirmation in the opinion and a distinct, earlier decision.
      const changes = O.pairs.filter(p => p.v === 2 && p.g[0] === cid && ids.has(p.o[0]) && cases.get(p.o[0])?.dec < c.dec);
      events.push({ cid, date: c.dec, name: c.n, cite: c.cit, pdf: c.pdf, ...special,
        notes: [...new Set(notes)], changes, holding: !special && c.h, summary: !special && !c.h && c.ds });
    }
    const articles = d.articles.map(id => artById.get(id)).filter(a => a && !a.rv && !a.cx && a.c > 0 && /^\d{4}$/.test(a.y))
      .sort((a, b) => b.c - a.c).slice(0, 5);
    // A year-only publication follows all decisions that year. Never invent a publication day.
    for (const a of articles) events.push({ article: a, date: String(a.y) });
    // Statutes the doctrine's cases construe, dated by enactment (scripts/build_doctrine_statutes.py)
    for (const r of (ST && ST.d && ST.d[d.id]) || []) events.push({ statute: r, date: r[2] });
    // Pending Supreme Court cases (data/pending.js), placed after every decision
    for (const r of (P && P.d && P.d[d.id]) || []) if (/^\d{4}-\d{2}-\d{2}$/.test(r[3] || '')) events.push({ pending: r, date: r[3] });
    const key = e => e.pending ? '9999' + e.date : e.article ? e.date + '-99' : e.date;
    const id = e => e.cid || (e.article && e.article.id) || (e.statute && e.statute[0]) || (e.pending && e.pending[0]) || '';
    return events.sort((a, b) => key(a).localeCompare(key(b)) || id(a).localeCompare(id(b)));
  }

  const KINDS = [
    ['draft', 'Drafting', 'Drafting'],
    ['amend', 'Amendments', 'Amendment'],
    ['law', 'Early laws', 'Early law'],
    ['statute', 'Statutes', 'Statute'],
    ['case', 'Decisions', 'Decision'],
    ['overrul', 'Overrulings', 'Overruled'],
    ['test', 'Test changes', 'Test change'],
    ['split', 'Splits', 'Circuit split'],
    ['article', 'Articles', 'Article'],
    ['pending', 'Pending', 'Pending'],
  ];
  const EXTRA_SHARD_KINDS = new Set(['draft', 'amend', 'ratif', 'law', 'overrul', 'test', 'split_open', 'split_close']);
  const kindOf = e => {
    if (e.article) return 'article';
    if (e.statute) return 'statute';
    if (e.pending) return 'pending';
    if (e.shard) {
      const sk = e.shard.k;
      if (sk === 'ratif') return 'amend';
      if (sk === 'split_open' || sk === 'split_close') return 'split';
      return sk;
    }
    return 'case';
  };
  const STAGE = { argued: 'Argued', granted: 'Cert granted', petition: 'Petition docketed' };

  function loadTimelineShard(id) {
    return new Promise((resolve, reject) => {
      if (typeof document === 'undefined' || !document.head) return reject(new Error('no dom'));
      window.TIMELINES_D = window.TIMELINES_D || {};
      const key = 'd:' + id;
      if (window.TIMELINES_D[key]) return resolve(window.TIMELINES_D[key]);
      const s = document.createElement('script');
      s.src = window.lcUrl(`data/timelines/d/${encodeURIComponent(id)}.js`);
      s.onload = () => resolve(window.TIMELINES_D[key] || null);
      s.onerror = () => reject(new Error('no shard'));
      document.head.appendChild(s);
    });
  }

  function artBarsHtml(art, artN) {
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
    const W = 420, H = 96, padL = 32, padR = 10, padT = 8, padB = 22;
    const iw = W - padL - padR, ih = H - padT - padB;
    const stepW = iw / bins.length;
    const bw = Math.max(2, stepW - (bins.length > 35 ? 0.5 : 1.5));
    const lblEvery = Math.max(1, Math.ceil(bins.length / 6));
    const minGap = Math.max(2, Math.ceil(lblEvery * 0.7));
    const rects = bins.map(([y, v], i) => {
      const h = v ? Math.max(2, Math.round((v / maxV) * ih)) : 0;
      const x = padL + i * stepW;
      const range = binSize > 1 ? `${y}–${Math.min(y + binSize - 1, maxY)}` : String(y);
      const showLbl = i === 0 || i === bins.length - 1 || (i % lblEvery === 0 && i >= minGap && (bins.length - 1 - i) >= minGap);
      const lbl = showLbl
        ? `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="${i === 0 ? 'start' : i === bins.length - 1 ? 'end' : 'middle'}" font-size="11" fill="var(--ink-2)" stroke="none">${y}</text>`
        : '';
      return (v ? `<rect x="${x.toFixed(1)}" y="${(padT + ih - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h}" rx="1" fill="var(--hue, var(--g))" stroke="none"><title>${range}: ${v} article${v === 1 ? '' : 's'}</title></rect>` : '') + lbl;
    }).join('');
    const yTicks = `<text x="${padL - 4}" y="${padT + 9}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">${maxV}</text>`
      + `<text x="${padL - 4}" y="${padT + ih}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">0</text>`;
    const unit = binSize > 1 ? `${binSize}-year periods` : 'year';
    return `<figure class="tl-bars"><figcaption><span>Articles indexed by ${unit}</span><small>${fmt(artN)} total (${minY}–${maxY})</small></figcaption>
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Articles indexed by year">${yTicks}<line x1="${padL}" y1="${padT + ih}" x2="${W - padR}" y2="${padT + ih}" stroke="var(--line)" stroke-width="1"/>${rects}</svg></figure>`;
  }

  // A compact overview: one lane per kind, a mark per event at its date. Marks are HTML (not a scaled SVG), so labels keep
  // their size on phones. Hover or tap shows the event beside the pointer; a click jumps to it in the list below.
  function overviewHtml(events, kinds) {
    const yr = e => +e.date.slice(0, 4) + (e.date.length > 4 ? (Date.parse(e.date) - Date.UTC(+e.date.slice(0, 4), 0, 1)) / 31557600000 : 0.99);
    const ys = events.map(yr);
    let lo = Math.floor(Math.min(...ys)), hi = Math.ceil(Math.max(...ys, new Date().getUTCFullYear()));
    const span = Math.max(hi - lo, 10), pad = span * 0.03;
    const step = [10, 20, 25, 50, 100].find(x => span / x <= 6) || 100;
    const ticks = []; for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) ticks.push(t);
    const x = v => ((v - lo + pad) / (span + 2 * pad) * 100).toFixed(2) + '%';
    const label = e => e.article ? e.article.t : e.statute ? e.statute[1] : e.pending ? e.pending[1] : e.shard ? e.shard.t : e.name;
    const lanes = kinds.map(([k, name]) => `<div class="dc-lane" data-k="${k}"><span class="dc-lane-n">${name}</span><div class="dc-lane-t">${
      events.map((e, i) => kindOf(e) === k ? `<button type="button" class="dc-mark dc-m-${k}" style="left:${x(yr(e))}" data-i="${i}" aria-label="${esc(label(e))}, ${esc(e.date.slice(0, 4))}"></button>` : '').join('')}</div></div>`).join('');
    return `<div class="dc-overview" aria-label="Timeline overview">${lanes}
      <div class="dc-axis"><span class="dc-lane-n"></span><div class="dc-lane-t">${ticks.map(t => `<span style="left:${x(t)}">${t}</span>`).join('')}</div></div>
      <div class="dc-tip" role="tooltip" hidden></div></div>`;
  }

  function renderTimeline(body, d, S, O, artById, ST, P, TL) {
    const events = chronology(d, S, O, artById, ST, P);
    if (TL && TL.events) {
      // an overruling already shown under its decision ("changes" from the precedent table) is not listed twice
      const shown = new Set(events.flatMap(e => (e.changes || []).map(p => `#/case/${p.g[0]}|#/case/${p.o[0]}`)));
      for (const se of TL.events) {
        if (!EXTRA_SHARD_KINDS.has(se.k)) continue;
        if (se.k === 'overrul' && shown.has(`${se.h}|${se.r || ''}`)) continue;
        events.push({ shard: se, date: se.d || String(se.y) });
      }
      const key = e => e.pending ? '9999' + e.date : e.article ? e.date + '-99' : (e.date.length === 4 ? e.date + '-98' : e.date);
      const id = e => e.cid || (e.article && e.article.id) || (e.statute && e.statute[0]) || (e.pending && e.pending[0]) || (e.shard && (e.shard.h + e.shard.t)) || '';
      events.sort((a, b) => key(a).localeCompare(key(b)) || id(a).localeCompare(id(b)));
    }
    const format = new Intl.DateTimeFormat('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' });
    const fdate = iso => /^\d{4}-\d{2}-\d{2}$/.test(iso) ? format.format(new Date(iso)) : iso;
    const cases = new Map(S.cases.map(c => [c.id, c]));
    const count = k => events.filter(e => kindOf(e) === k).length;
    const kinds = KINDS.filter(([k]) => count(k));
    const decisions = count('case');
    const SHARD_LABEL = { draft: 'Drafting', amend: 'Amendment', ratif: 'Ratification', law: 'Early law', overrul: 'Overruled', test: 'Test change', split_open: 'Circuit split', split_close: 'Split resolved' };
    function row(e, i) {
      const a = e.article, st = e.statute, pd = e.pending, sh = e.shard;
      if (sh) return `<li class="dc-shard dc-${esc(sh.k)}" id="dc-ev-${i}">
        <time datetime="${esc(e.date)}">${esc(fdate(e.date))} · ${esc(SHARD_LABEL[sh.k] || sh.k)}</time>
        <div><h2><a href="${esc(sh.h)}">${esc(sh.t)}</a>${sh.ai && /^split/.test(sh.k) ? ' ' + AI_NOTE : ''}</h2>
          ${sh.m ? `<p class="dc-source">${esc(sh.m)}${sh.ai && !sh.s && !/^split/.test(sh.k) ? ' ' + AI_NOTE : ''}</p>` : ''}
          ${sh.s ? `<p class="dc-summary">${esc(sh.s)}${sh.ai ? ' ' + AI_NOTE : ''}</p>` : ''}
          ${sh.r ? `<p class="dc-source">Related: <a href="${esc(sh.r)}">${esc(sh.rt || 'view record')}</a></p>` : ''}
        </div></li>`;
      if (a) return `<li class="dc-paper" id="dc-ev-${i}">
        <time datetime="${esc(e.date)}">${esc(e.date)} · Article</time>
        <div><h2><a href="#/article/${encodeURIComponent(a.id)}">${esc(a.t)}</a></h2>
          <p class="dc-source">${esc(a.a.join(', '))} · ${esc(C.journalName?.(a.j) || a.j)} · ${fmt(a.c)} citations</p>
        </div></li>`;
      if (st) return `<li class="dc-statute" id="dc-ev-${i}">
        <time datetime="${esc(e.date)}">${fdate(e.date)} · Statute</time>
        <div><h2><a href="#/statutes/${esc(st[0])}">${esc(st[1])}</a></h2>
          <p class="dc-source">Enacted. Construed in ${st[3].map(c => cases.get(c)).filter(Boolean).map(c => `<a href="#/case/${esc(c.id)}">${esc(c.n)}</a> (${esc((c.dec || '').slice(0, 4))})`).join(', ')}</p>
        </div></li>`;
      if (pd) {
        const href = pd[5] || (pd[2] !== 'petition' ? '#/docket' : '');
        return `<li class="dc-pending" id="dc-ev-${i}">
        <time datetime="${esc(e.date)}">${fdate(e.date)} · Pending</time>
        <div><h2>${href ? `<a href="${esc(href)}"${/^https?:/.test(href) ? ' target="_blank" rel="noopener"' : ''}>${esc(pd[1])}</a>` : esc(pd[1])}</h2>
          <p class="dc-source">${esc(STAGE[pd[2]] || pd[2])}${pd[2] === 'argued' ? ', awaiting decision' : ''} · No. ${esc(pd[0])}${pd[4] ? ` · <a href="#/split/${esc(pd[4])}">Circuit split</a>` : ''}</p>
        </div></li>`;
      }
      return `<li id="dc-ev-${i}">
        <time datetime="${esc(e.date)}">${fdate(e.date)}</time>
        <div><h2><a href="#/case/${esc(e.cid)}">${esc(e.name)}</a></h2>
          ${e.topic ? `<p class="dc-topic">${esc(e.topic)}</p>` : ''}
          ${(e.excerpts || []).map(q => `<blockquote cite="${esc(e.pdf)}">“${esc(q)}”</blockquote>`).join('')}
          ${e.holding || e.summary ? `<p class="dc-summary">${esc(e.holding || e.summary)} <small>— ${e.holding ? 'Supreme Court holding' : 'Oyez'}</small></p>` : ''}
          ${e.changes.map(p => `<p class="dc-topic">Overruled${p.p ? ' in part' : ''} · <a href="#/case/${esc(p.o[0])}">${esc(p.o[1])}</a></p>`).join('')}
          ${e.notes.map(n => `<p class="dc-source">${esc(n)} ${AI_NOTE}</p>`).join('')}
          ${e.pdf ? `<a class="dc-opinion" href="${esc(e.pdf)}" target="_blank" rel="noopener">${esc(e.cite || 'Opinion')} · PDF</a>` : esc(e.cite || '')}
        </div></li>`;
    }
    const n = (k, one, many) => count(k) ? `${count(k)} ${count(k) === 1 ? one : many}` : '';
    const what = [n('draft', 'drafting step', 'drafting steps'), n('amend', 'amendment milestone', 'amendment milestones'), n('law', 'early law entry', 'early law entries'),
      n('case', 'Supreme Court decision', 'Supreme Court decisions') + (decisions ? (timelines.has(d.id) ? ' in the Court’s own words' : d.parent ? ' from the AI-selected leading cases' : ' from the Guide and leading opinions') : ''),
      n('overrul', 'confirmed overruling', 'confirmed overrulings'), n('test', 'test change', 'test changes'),
      n('statute', 'federal statute the Court construed', 'federal statutes the Court construed'), n('split', 'circuit split event', 'circuit split events'),
      n('article', 'most cited article', 'most cited articles'), n('pending', 'case pending at the Supreme Court', 'cases pending at the Supreme Court')].filter(Boolean);
    const lede = (what.length > 1 ? what.slice(0, -1).join(', ') + ' and ' + what[what.length - 1] : what[0] || 'Nothing to show yet') + '. Statutes appear on the day they were enacted, articles at the end of their publication year. Tap a mark to jump to it.';
    const seg = kinds.length > 1 ? `<nav class="seg dc-kinds" aria-label="Show"><a href="#" data-k="" class="on" aria-current="true">All</a>${kinds.map(([k, n]) => `<a href="#" data-k="${k}">${n} · ${count(k)}</a>`).join('')}</nav>` : '';
    const bars = TL && TL.art && TL.art.length ? artBarsHtml(TL.art, TL.artN || TL.art.reduce((s, x) => s + x[1], 0)) : '';
    body.innerHTML = `<section class="dc-timeline" aria-label="Doctrine timeline">
      <p class="dc-lede">${lede}</p>
      ${bars}
      ${events.length ? overviewHtml(events, kinds) : ''}
      ${seg}
      <ol role="list">${events.map(row).join('')}</ol>
      <p class="attrib">Decision dates and opinions from the Supreme Court case index. Oyez descriptions are CC BY-NC. Selected overrulings confirmed in opinion text come from the <a href="#/overruled">precedent table</a> (Constitution Annotated and Wikipedia, CC BY-SA). Statute enactment dates from Congress.gov and Wikipedia; statute–case links from the Supreme Court Database. ${TL ? 'Drafting history from the founding-era debates; proposed amendments from the National Archives; circuit splits from CourtListener opinions. ' : ''}${count('pending') ? 'Pending cases from the Supreme Court docket. ' : ''}Article counts from OpenAlex. The timeline is selective and does not establish current law.</p>
    </section>`;
    let only = '';
    const draw = () => { body.querySelector('ol').innerHTML = events.map((e, i) => !only || kindOf(e) === only ? row(e, i) : '').join(''); };
    body.querySelector('.dc-kinds')?.addEventListener('click', ev => {
      const a = ev.target.closest('a[data-k]'); if (!a) return; ev.preventDefault();
      only = a.dataset.k;
      a.parentNode.querySelectorAll('a').forEach(x => { x.classList.toggle('on', x === a); x.toggleAttribute('aria-current', x === a); });
      draw();
    });
    const ov = body.querySelector('.dc-overview'); if (!ov) return;
    const tip = ov.querySelector('.dc-tip');
    const tipText = e => { const k = kindOf(e); const when = e.article ? e.date : fdate(e.date);
      const t = e.article ? e.article.t : e.statute ? e.statute[1] : e.pending ? e.pending[1] : e.shard ? e.shard.t : e.name;
      return `<small>${esc(KINDS.find(x => x[0] === k)[2])} · ${esc(when)}</small><b>${esc(t)}</b>`; };
    const show = (m, cx, cy) => {
      tip.innerHTML = tipText(events[+m.dataset.i]); tip.hidden = false;
      const r = ov.getBoundingClientRect(), w = tip.offsetWidth;
      let left = cx - r.left + 12; if (left + w > r.width) left = Math.max(0, cx - r.left - w - 12);
      tip.style.left = left + 'px'; tip.style.top = (cy - r.top + 12) + 'px';
    };
    ov.addEventListener('pointermove', ev => { const m = ev.target.closest('.dc-mark'); if (m) show(m, ev.clientX, ev.clientY); else tip.hidden = true; });
    ov.addEventListener('pointerleave', () => { tip.hidden = true; });
    ov.addEventListener('focusin', ev => { const m = ev.target.closest('.dc-mark'); if (m) { const b = m.getBoundingClientRect(); show(m, b.right, b.top); } });
    ov.addEventListener('focusout', () => { tip.hidden = true; });
    ov.addEventListener('click', ev => {
      const m = ev.target.closest('.dc-mark'); if (!m) return;
      const i = +m.dataset.i;
      if (only && kindOf(events[i]) !== only) body.querySelector('.dc-kinds a[data-k=""]')?.click();
      const li = document.getElementById('dc-ev-' + i);
      if (li) { li.scrollIntoView({ behavior: 'smooth', block: 'center' }); li.classList.remove('dc-flash'); void li.offsetWidth; li.classList.add('dc-flash'); }
    });
  }

  // the timeline's own cases, with what each held, and its optional parts
  const timelineParts = (d, ST) => Promise.all([
    C.casesOf([...(timelines.get(d.id) || []).map(e => e.cid), ...d.cases.filter(([, s]) => s & 1).map(([id]) => id), ...((ST && ST.d && ST.d[d.id]) || []).flatMap(r => r[3])], true),
    loadData('pending', 'PENDING').catch(() => null), loadTimelineShard(d.id).catch(() => null)]);

  function view(id, params) {
    const specs = [['doctrines', 'DOCTRINES'], ['doctrine-paths/index', 'DOCTRINE_PATHS_INDEX']];
    if (params.get('by') === 'timeline') specs.push(['overruled', 'OVERRULED'], ['doctrine-statutes', 'DOCTRINE_STATUTES']);
    withData(specs, (D, PATHS, O, ST) => {
      const d = D.d.find(x => x.id === id);
      if (!d) { app.innerHTML = '<div class="prose"><h1>Doctrine not found</h1><p><a href="#/doctrines">All doctrines →</a></p></div>'; return; }
      document.title = `${d.name} · Lex Constitutio`;
      const events = timelines.has(d.id) || d.cases.some(([, s]) => s & 1) || !d.minor;
      const tabs = [['', 'Material']];
      if (PATHS.includes(d.id)) tabs.push(['path', 'Reading order']);
      if (events) tabs.push(['timeline', 'Timeline']);
      if (EVOLUTION.has(d.id)) tabs.push(['evolution', 'How the test changed']);
      if (ARGMAPS.has(d.id)) tabs.push(['arguments', 'Argument map']);
      if (d.camps.length) tabs.push(['camps', 'Doctrine camps']);
      tabs.push(['method', 'Interpretive method'], ['justices', 'Justices']);
      const by = tabs.some(([k]) => k === params.get('by')) ? params.get('by') : '';
      const parent = d.parent && D.d.find(x => x.id === d.parent), minors = D.d.filter(x => x.parent === d.id);
      const gname = (D.groups.find(g => g[0] === d.group) || [0, ''])[1];
      // the articles this page opens with come in a small file; the whole list only for "All articles", a filter or "Newest"
      const whole = !by && (params.get('src') || params.get('sort') === 'new' || params.get('all') === '1');
      const small = !whole && window.ARTICLE_SUB?.['d/' + d.id];
      const artLoaded = small || C.articleList().length > 0;
      const artById = small ? new Map(small.map(a => [a.id, a])) : artLoaded ? (C.articleById || (C.articleById = new Map(C.articleList().map(a => [a.id, a])))) : new Map();
      const tab = (k, t) => `<a href="${hashFor('doctrines/' + d.id, k ? { by: k } : {})}" class="${by === k ? 'on' : ''}"${by === k ? ' aria-current="page"' : ''}>${t}</a>`;
      const cornerNames = C.CORNER_NAMES || {};
      const study = [
        ...d.guide.map(([g, t]) => `<a class="dc-study" href="#/guide/${esc(g)}"><small>Beginner's Guide</small><b>${esc(t)}</b></a>`),
        ...d.adv.map(([a, t, p]) => `<a class="dc-study" href="#/doctrine/${esc(a)}"><small>Advanced doctrine · ${esc(p.replace(/^[IVXL]+\.\s*/, ''))}</small><b>${esc(t.replace(/^[A-Z]\d?\.\s*/, ''))}</b></a>`),
        ...d.corner.map(c => `<a class="dc-study" href="#/corner/${esc(c)}"><small>Originalist's Corner</small><b>${esc(cornerNames[c] || c)}</b></a>`),
      ].join('');
      app.innerHTML = `<div class="fade-in dc" style="${groupStyle(D.groups, d.group)}"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/doctrines">Doctrines</a><span>/</span>${parent ? `<a href="#/doctrines/${esc(parent.id)}">${esc(parent.name)}</a>` : `<span>${esc(gname)}</span>`}</div>
        <h1>${esc(d.name)}</h1>
        <p class="dc-blurb">${esc(d.blurb)} ${AI_NOTE}</p>
        <div class="dc-counts"><span><b>${fmt(d.nCases)}</b> cases</span><span><b>${fmt(d.nArticles)}</b> articles</span>${d.camps.length ? `<span><b>${d.camps.length}</b> camps</span>` : ''}${parent ? `<span>Part of <a href="#/doctrines/${esc(parent.id)}">${esc(parent.name)}</a></span>` : ''}</div>
        ${minors.length ? `<div class="dc-minors"><span>Narrower doctrines</span>${minors.map(x => `<a class="chip" href="#/doctrines/${esc(x.id)}" title="${esc(x.blurb)}">${esc(x.name)}</a>`).join('')}</div>` : ''}
        ${study ? `<div class="dc-studyrow">${study}</div>` : ''}
        <div id="dc-texts"></div>
        <div data-also="doctrine:${esc(d.id)}"></div>
        <div class="dc-by"><span>Organize by</span><nav class="seg${events ? ' dc-with-timeline' : ''}" aria-label="Organize by">${tabs.map(([k, t]) => tab(k, t)).join('')}</nav></div>
      </div><div class="section dc-body" id="dc-body"></div></div>`;
      renderTexts(document.getElementById('dc-texts'), D, d);
      renderAnalogues(d);
      renderDebates(d);
      if (C.follow) C.follow(app.querySelector('.dc-counts'), 'd', d.id, d.name);   // the follow box (app-alerts.js)
      const body = document.getElementById('dc-body');
      if (by === 'timeline') {
        // pending cases and the merged sharded timeline are optional: renders without them if missing or offline
        const tk = location.hash;
        timelineParts(d, ST)
          .then(([S, P, TL]) => { if (location.hash === tk) renderTimeline(body, d, S, O, artById, ST, P, TL); });
      }
      else if (by === 'path') renderPath(body, d);
      else if (by === 'evolution') renderEvolution(body, d, params);
      else if (by === 'arguments') renderArguments(body, d, params);
      else if (by === 'camps') renderCamps(body, D, d, artById);
      else if (by === 'method') renderMethod(body, D, d, artById);
      else if (by === 'justices') renderJustices(body, D, d);
      else renderMaterial(body, D, d, artById, params);
      if (!artLoaded && C.ensureArticles && !['path', 'evolution', 'arguments', 'justices'].includes(by)) {
        const tk = location.hash;
        const rows = () => window.ARTICLE_SUB?.['d/' + d.id];
        const all = () => C.ensureArticles(false).then(() => { delete C.articleById; return C.articleList(); });
        (whole ? all() : C.loadScriptOnce(`data/doctrine-arts/${d.id}.js`).then(rows).catch(all)).then(list => {
          if (location.hash !== tk || !list || !list.length) return;
          const map = new Map(list.map(a => [a.id, a]));
          if (whole) C.articleById = map;
          if (by === 'timeline') timelineParts(d, ST)
            .then(([S, P, TL]) => { if (location.hash === tk) renderTimeline(body, d, S, O, map, ST, P, TL); });
          else if (by === 'camps') renderCamps(body, D, d, map);
          else if (by === 'method') renderMethod(body, D, d, map);
          else if (!by) renderMaterial(body, D, d, map, params);
        }).catch(() => {});
      }
    });
  }

  /* Reading order: a short set of the key cases, oldest first, with a counted reason for each (data/doctrine-paths/,
     scripts/build_reading_paths.py). */
  function renderPath(el, d) {
    const tk = location.hash;
    el.innerHTML = '<p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p>';
    C.loadScriptOnce(`data/doctrine-paths/${d.id}.js`).then(() => {
      if (location.hash !== tk || !el.isConnected) return;
      const P = window.DOCTRINE_PATHS[d.id], at = new Map(P.s.map((s, i) => [s.i, i])), top = Math.max(...P.s.map(s => s.by || 0));
      const name = (id, n) => `<a href="#/case/${esc(id)}"><i>${esc(n.replace(/\s*\(\d\)$/, ''))}</i></a>`;
      const why = (s, k) => {
        const w = [];
        if (!k) w.push('The earliest of the key cases to start from.');
        for (const [o, n, part] of s.ov || []) w.push(`Overruled ${name(o, n)}${part ? ' in part' : ''}.`);
        for (const [g, n, y, part] of s.ob || []) w.push(`<b>Overruled${part ? ' in part' : ''}</b> by ${name(g, n)} (${y}): read it to see what changed.`);
        if (s.by > 1) w.push(`${fmt(s.by)} other cases on this doctrine cite it${s.by === top ? ', more than any other here' : ''}.`);
        if (s.on) w.push(`Cites step${s.on.length > 1 ? 's' : ''} ${s.on.map(i => at.get(i) + 1).sort((a, b) => a - b).join(', ').replace(/, ([^,]*)$/, ' and $1')}.`);
        if (k === P.s.length - 1) w.push('The latest of the key cases.');
        return w.join(' ');
      };
      el.innerHTML = `<p class="dc-path-in">${P.s.length} key cases that take you through the doctrine, oldest first.</p>
        <ol class="dc-path">${P.s.map((s, k) => `<li><span class="dc-path-n" aria-hidden="true">${k + 1}</span><div>
          <h3><a href="#/case/${esc(s.i)}">${esc(s.n)}</a> <small>${esc([s.c, s.y].filter(Boolean).join(' · '))}</small></h3>
          ${s.h ? `<p>${esc(s.h[2])} <small>${esc(/AI/.test(s.h[1]) ? 'AI-generated brief, may contain errors' : s.h[1])}</small></p>` : ''}
          <p class="dc-path-w">${why(s, k)}</p></div></li>`).join('')}</ol>
        <p class="attrib">Chosen from this page’s key cases by how often the other cases here cite them, with the earliest, the latest and any that overruled another. Citations are counted in the opinions on the site.</p>`;
    }).catch(() => { el.innerHTML = '<p class="muted-line">The reading order could not be loaded.</p>'; });
  }

  /* Historical laws: the historical analogue finder's subjects (#/analogues) tied to this doctrine page, as study-row
     cards beside the Guide and Corner links (data/analogue-links.js, scripts/build_analogue_links.py). */
  function renderAnalogues(d) {
    const tk = location.hash;
    loadData('analogue-links', 'ANALOGUE_LINKS').then(X => {
      const ids = X && (X.d[d.id] || []).filter(k => X.s[k]);
      if (!ids || !ids.length || location.hash !== tk) return;
      const head = app.querySelector('.dc .page-head'), texts = document.getElementById('dc-texts');
      if (!head || !texts || head.querySelector('.dc-hist')) return;
      let row = head.querySelector('.dc-studyrow');
      if (!row) { row = document.createElement('div'); row.className = 'dc-studyrow'; texts.before(row); }
      row.insertAdjacentHTML('beforeend', ids.map(k => `<a class="dc-study dc-hist" href="${hashFor('analogues', { s: k })}" title="Founding-era enactments on this subject (chiefly the acts of the first five Congresses), from the historical analogue finder"><small>Historical laws · ${fmt(X.s[k][1])} enactments</small><b>${esc(X.s[k][0])}</b></a>`).join(''));
    }).catch(() => {});
  }

  /* The questions on "Where scholars disagree" that this doctrine is tagged with (scripts/build_scholar_debates.py) */
  function renderDebates(d) {
    const tk = location.hash;
    loadData('scholar-debate-links', 'SCHOLAR_DEBATE_LINKS').then(X => {
      const ids = X && X.d[d.id];
      if (!ids || location.hash !== tk) return;
      const head = app.querySelector('.dc .page-head'), texts = document.getElementById('dc-texts');
      if (!head || !texts || head.querySelector('.dc-debates')) return;
      texts.insertAdjacentHTML('beforebegin', `<div class="dc-debates"><h2>Where scholars disagree</h2><ul>${ids.map(k => `<li><a href="${hashFor('debates/' + k, {})}">${esc(X.q[k])}</a></li>`).join('')}</ul></div>`);
    }).catch(() => {});
  }

  /* The governing text (data/doctrine-texts.js, scripts/build_doctrine_texts.py): the constitutional clauses, U.S. Code
     sections and key opinion passages for the doctrine, each quotation checked word for word against its source. Narrower
     doctrines without clauses of their own show their parent's. Open by default on wider screens. */
  const OPK = { court: () => 'Opinion of the Court', opinion: a => `Opinion of ${a}, J.`, concurrence: a => `${a}, J., concurring`, dissent: a => `${a}, J., dissenting` };
  function renderTexts(el, D, d) {
    if (!el) return;
    const tk = location.hash;
    loadData('doctrine-texts', 'DOCTRINE_TEXTS').then(X => {
      if (location.hash !== tk) return;
      const r = X.d[d.id] || {}, con = r.con || (r.inh && (X.d[r.inh] || {}).con) || [], usc = r.usc || [], ops = r.ops || [];
      if (!con.length && !usc.length && !ops.length) return;
      const mark = (t, hl) => { const i = hl ? t.indexOf(hl) : -1; return i < 0 ? esc(t) : esc(t.slice(0, i)) + `<mark>${esc(hl)}</mark>` + esc(t.slice(i + hl.length)); };
      const card = (kind, head, sub, quote, foot) => `<figure class="dc-tx dc-tx-${kind}"><figcaption><small>${sub}</small>${head}</figcaption><blockquote>${quote}</blockquote>${foot ? `<div class="dc-tx-by">${foot}</div>` : ''}<button type="button" class="dc-tx-more" hidden>Show all</button></figure>`;
      const cards = [
        ...con.map(([cl, name, loc, t, part, hl]) => card('con', `<a href="${hashFor('corner/constitution', { c: cl })}">${esc(name)}</a>`, `Constitution · ${esc(loc)}`, (part ? '… ' : '') + mark(t, hl) + (part && !/[.;:]$/.test(t) ? ' …' : ''), '')),
        ...usc.map(([ti, sec, h, t]) => card('usc', `<a href="#/code/${esc(ti)}/${esc(sec)}">${esc(ti)} U.S.C. § ${esc(sec)}</a>`, `U.S. Code${h ? ' · ' + esc(h) : ''}`, '… ' + esc(t) + (/[.;:]$/.test(t) ? '' : ' …'), '')),
        ...ops.map(([cid, n, cit, y, k, a, t]) => card('op', `<a href="#/case/${esc(cid)}"><i>${esc(n)}</i></a>`, `Key opinion · ${esc(cit)}${y ? ` (${y})` : ''}`, '“' + esc(t) + '”', esc((OPK[k] || OPK.court)(a)))),
      ];
      const open = window.matchMedia('(min-width: 700px)').matches;
      el.innerHTML = `<details class="dc-texts"${open ? ' open' : ''}><summary><b>The text</b><span>${[con.length && 'Constitution', usc.length && 'U.S. Code', ops.length && `key opinion${ops.length > 1 ? 's' : ''}`].filter(Boolean).join(' · ')}</span></summary>
        <div class="dc-tx-grid">${cards.join('')}</div>
        <p class="dc-tx-credit">Passages selected with AI; every quotation is checked word for word against its source. Constitution: National Archives. U.S. Code: Office of the Law Revision Counsel. Opinions: Caselaw Access Project and supremecourt.gov.</p></details>`;
      const fit = () => el.querySelectorAll('.dc-tx').forEach(f => { const q = f.querySelector('blockquote'); f.querySelector('.dc-tx-more').hidden = f.classList.contains('all') || q.scrollHeight <= q.clientHeight + 2; });
      el.querySelector('details').addEventListener('toggle', fit);
      el.addEventListener('click', e => { const b = e.target.closest('.dc-tx-more'); if (!b) return; b.closest('.dc-tx').classList.add('all'); b.hidden = true; });
      fit();
    }).catch(() => {});
  }

  /* How the test changed (data/doctrine-evolution.js, scripts/build_doctrine_evolution.py; picks in doctrine_evolution.py):
     which test replaced which, the standard today, and open questions with competing positions side by side. Summaries
     are Claude's (labelled AI); every quotation is the opinion's own words, checked by the build, with a link that opens
     the opinion at the passage where the reader can verify it. */
  const DV_ST = { origin: 'Starting point', replaced: 'Replaced', abandoned: 'Abandoned', rejected: 'Rejected', foundation: 'Still the foundation',
    narrowed: 'Narrowed', current: 'Current law', applied: 'Applied' };
  const DV_WHO = { court: () => 'Opinion of the Court', plurality: a => `Plurality opinion (${a})`, concurrence: a => `${a}, concurring`,
    dissent: a => `${a}, dissenting`, part: a => `${a}, concurring in part and dissenting in part`,
    own: a => `Opinion of ${a}, joined on this point by no other Justice`, judgment: a => `${a}, concurring in the judgment` };
  // cs: the data file's cases table {id: [name, cite, year, holding, has text]}; a quote row is
  // [case id, opinion kind, author, text, opinion index, opinion id, page, check, pdf] (build_doctrine_evolution.check)
  const dvCaseLink = (cs, id) => `<a href="#/case/${esc(id)}"><i>${esc((cs[id] || [id])[0])}</i></a>`;
  const dvCite = (cs, id, pg) => { const c = cs[id] || []; const m = /^(\d+) U\.S\. (\d+)$/.exec(c[1] || ''); return esc(c[1] || '') + (m && pg && String(pg) !== m[2] ? `, ${esc(pg)}` : '') + (c[2] ? ` (${c[2]})` : ''); };
  const dvQuote = (cs, [id, k, a, t, oi, oid, pg, chk, pdf]) => {
    const read = oi !== null && oi !== undefined ? hashFor('case/' + id, { tab: 'opinion', op: oi, oid, quote: t }) : '';
    return `<figure class="dv-q${k === 'court' ? '' : ' dv-sep'}"><blockquote>“${esc(t)}”</blockquote>
      <figcaption>${dvCaseLink(cs, id)}, ${dvCite(cs, id, pg)} · ${esc((DV_WHO[k] || DV_WHO.court)(a))}${chk === 'block' ? ' <span class="dv-note" title="The scanned text of this case runs all its opinions together; the words are checked against the whole case.">(whole-case text)</span>' : ''}${chk === 'pdf' && /^https:\/\/www\.supremecourt\.gov\//.test(pdf || '') ? ` <span class="dv-note" title="The site’s text of this case is incomplete; the words and the opinion they come from are checked against the Court’s own PDF.">(checked against the Court’s PDF)</span> · <a href="${esc(pdf)}" target="_blank" rel="noopener">Read in the Court’s PDF</a>` : ''}${chk === 'pdf' && /^https:\/\/tile\.loc\.gov\//.test(pdf || '') ? ` <span class="dv-note" title="The words and the opinion they come from are checked against the U.S. Reports, as scanned by the Library of Congress.">(checked against the U.S. Reports)</span> · <a href="${esc(pdf)}" target="_blank" rel="noopener">Read in the U.S. Reports</a>` : ''}${read ? ` · <a href="${esc(read)}">Read in the opinion</a>` : ''}</figcaption></figure>`;
  };
  const dvFlash = el => { if (!el) return; el.scrollIntoView({ behavior: 'smooth', block: 'start' }); el.classList.remove('dc-flash'); void el.offsetWidth; el.classList.add('dc-flash'); };
  function renderEvolution(body, d, params) {
    const tk = location.hash;
    body.innerHTML = '<p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p>';
    loadData('doctrine-evolution', 'DOCTRINE_EVOLUTION').then(X => {
      if (location.hash !== tk) return;
      const r = X.d[d.id];
      if (!r) { body.innerHTML = '<p class="dc-pending">No evolution map for this doctrine yet.</p>'; return; }
      const cs = X.cases, title = id => (r.steps.find(s => s.id === id) || {}).t || '';
      const caseLink = id => dvCaseLink(cs, id), quote = q => dvQuote(cs, q);
      const holdings = ids => ids.map(id => { const c = cs[id] || [id, '', 0, null]; return `<li>${caseLink(id)}${c[1] ? `, ${esc(c[1])}` : ''}${c[2] ? ` (${c[2]})` : ''}${c[3] ? `<span class="dv-hold">${esc(c[3][0])} <small>${esc(c[3][1])}</small></span>` : ''}</li>`; }).join('');
      const step = s => `<li class="dv-step dv-${esc(s.st)}" id="dv-${esc(s.id)}">
        <div class="dv-yr">${esc(s.y)}</div>
        <div class="dv-main">
          <p class="dv-badge"><span>${esc(DV_ST[s.st] || s.st)}</span>${s.by ? ` by <button type="button" class="dv-jump" data-to="dv-${esc(s.by)}">${esc(title(s.by))}</button>` : ''}</p>
          <h3>${esc(s.t)}</h3>
          <p class="dv-sum">${esc(s.s)} ${AI_NOTE}</p>
          ${s.q.map(quote).join('')}
          ${s.c.length ? `<ul class="dv-cases">${holdings(s.c)}</ul>` : ''}
        </div></li>`;
      const pos = p => `<div class="dv-pos"><h4>${esc(p.t)}</h4><p>${esc(p.s)} ${AI_NOTE}</p>${p.q.map(quote).join('') || '<p class="dv-wait">The quotation for this position is waiting for a check against the opinion text.</p>'}</div>`;
      body.innerHTML = `<div class="dv">
        <p class="dc-lede">${esc(r.arc)} ${AI_NOTE}</p>
        <section class="dv-now"><h2>The standard today</h2><p>${esc(r.now)} ${AI_NOTE}</p></section>
        ${ARGMAPS.has(d.id) ? `<p class="dv-see"><a href="${hashFor('doctrines/' + d.id, { by: 'arguments' })}">Argument map</a>: how the Justices argued a landmark case, side by side.</p>` : ''}
        <h2 class="dv-h">How the test changed</h2>
        <ol class="dv-steps">${r.steps.map(step).join('')}</ol>
        ${r.open.length ? `<h2 class="dv-h">Open questions</h2>${r.open.map(o => `<section class="dv-open"><h3>${esc(o.t)}</h3><p class="dv-sum">${esc(o.s)} ${AI_NOTE}</p><div class="dv-grid">${o.pos.map(pos).join('')}</div></section>`).join('')}` : ''}
        <p class="attrib">Summaries, the choice of steps and the open questions are AI-generated and may contain errors; they are not holdings. Quotations are the opinions’ own words, each verified verbatim against the official opinion text${X.pending ? `; ${X.pending} more ${X.pending === 1 ? 'quotation is' : 'quotations are'} awaiting verification and not shown` : ''}. Holdings: supremecourt.gov, or Oyez where the Court’s own line is missing. Updated ${esc(X.generated)}.</p>
      </div>`;
      body.querySelectorAll('.dv-jump').forEach(b => b.addEventListener('click', () => dvFlash(document.getElementById(b.dataset.to))));
      const st = params && params.get('step');
      if (st && /^[a-z0-9-]+$/.test(st)) dvFlash(document.getElementById('dv-' + st));
    }).catch(() => { if (location.hash === tk) body.innerHTML = '<p class="dc-pending">The evolution map could not be loaded. Check your connection and reload.</p>'; });
  }

  /* Argument map (data/argument-maps/<id>.js, scripts/build_argument_maps.py; picks in argument_maps.py and argmaps/): for one landmark
     decision, the competing answers side by side, each side's arguments sorted by kind (text, history, structure,
     precedent, facts, consequences), and which argument answers which. Claims and summaries are Claude's (labelled AI);
     quotations are the opinions' own words, checked by the build, in the same cards as How the test changed. */
  const AM_HUE = ['var(--ck0)', 'var(--ck1)', 'var(--ck2)', 'var(--ink-3)'];
  function renderArguments(body, d, params) {
    const tk = location.hash;
    body.innerHTML = '<p class="dc-pending">Loading…</p>';
    loadData('argument-maps/' + d.id, 'ARGMAP_' + d.id.replace(/-/g, '_')).then(X => {
      if (location.hash !== tk) return;
      const maps = X.maps;
      if (!maps || !maps.length) { body.innerHTML = '<p class="dc-pending">No argument map for this doctrine yet.</p>'; return; }
      const cs = X.cases, kinds = X.kinds, kname = Object.fromEntries(kinds);
      const map = m => {
        const sideOf = {}, argOf = {}, back = {};
        m.sides.forEach((s, i) => s.args.forEach(a => { sideOf[a.id] = i; argOf[a.id] = a; for (const t of a.ans) (back[t] = back[t] || []).push(a.id); }));
        const aid = id => `am-${m.id}-${id}`, hue = i => AM_HUE[i % AM_HUE.length];
        const jump = id => `<button type="button" class="am-jump" data-to="${esc(aid(id))}" style="--am:${hue(sideOf[id])}"><span class="am-dot"></span>${esc(argOf[id].t)}</button>`;
        const card = (a, i) => `<div class="am-arg" id="${esc(aid(a.id))}" style="--am:${hue(i)}">
          <p class="am-who"><span class="am-dot"></span>${esc(m.sides[i].t)}</p>
          <p class="am-claim">${esc(a.t)} ${AI_NOTE}</p>
          ${a.q.map(q => dvQuote(cs, q)).join('') || '<p class="dv-wait">The quotation for this argument is waiting for a check against the opinion text.</p>'}
          ${a.ans.length ? `<p class="am-links"><span>Answers</span>${a.ans.map(jump).join('')}</p>` : ''}
          ${(back[a.id] || []).length ? `<p class="am-links"><span>Answered by</span>${back[a.id].map(jump).join('')}</p>` : ''}
        </div>`;
        const used = kinds.filter(([k]) => m.sides.some(s => s.args.some(a => a.k === k)));
        const rows = used.map(([k, label]) => `<div class="am-row" data-k="${esc(k)}"><h4 class="am-kind">${esc(label)}</h4>
          ${m.sides.map((s, i) => { const as = s.args.filter(a => a.k === k); return `<div class="am-cell${as.length ? '' : ' am-empty'}">${as.map(a => card(a, i)).join('') || '<span aria-hidden="true">·</span>'}</div>`; }).join('')}</div>`).join('');
        const tally = `<table class="am-tally"><thead><tr><th scope="col"><span class="am-sr">Side</span></th>${used.map(([k, l]) => `<th scope="col"><button type="button" class="am-kbtn" data-k="${esc(k)}" title="Show only ${esc(l)}">${esc(l)}</button></th>`).join('')}</tr></thead>
          <tbody>${m.sides.map((s, i) => `<tr style="--am:${hue(i)}"><th scope="row"><span class="am-dot"></span>${esc(s.who)}</th>${used.map(([k]) => { const n = s.args.filter(a => a.k === k).length; return `<td>${n ? `<span class="am-pips" aria-label="${n} argument${n > 1 ? 's' : ''}">${'<i></i>'.repeat(n)}</span>` : ''}</td>`; }).join('')}</tr>`).join('')}</tbody></table>`;
        const c = cs[m.c] || [m.c, '', 0, null];
        const later = m.later ? `<p class="am-later"><b>What came next.</b> ${esc(m.later[2])} ${AI_NOTE}${(m.later[3] || []).length ? ` <span class="am-next">${m.later[3].map(x => dvCaseLink(cs, x) + (cs[x] && cs[x][2] ? ` (${cs[x][2]})` : '')).join(' · ')}</span>` : ''}${m.later[0] ? ` <a href="${hashFor('doctrines/' + d.id, { by: 'evolution', step: m.later[0] })}">How the test changed: ${esc(m.later[1])} →</a>` : ''}</p>` : '';
        return `<article class="am-map" id="am-${esc(m.id)}" style="--n:${m.sides.length}">
          <h2 class="dv-h">${esc(m.t)}</h2>
          <p class="am-case">${dvCaseLink(cs, m.c)}${c[1] ? `, ${esc(c[1])}` : ''}${c[2] ? ` (${c[2]})` : ''}</p>
          <p class="dv-sum">${esc(m.s)} ${AI_NOTE}</p>
          <section class="dv-now am-held"><h3>How the Court answered</h3><p>${esc(m.held)} ${AI_NOTE}</p>${c[3] ? `<p class="dv-hold">${esc(c[3][0])} <small>${esc(c[3][1])}</small></p>` : ''}</section>
          <div class="am-sides">${m.sides.map((s, i) => `<div class="am-side" style="--am:${hue(i)}"><h3>${esc(s.t)}</h3><p class="am-by">${esc(s.who)}</p><p>${esc(s.s)} ${AI_NOTE}</p></div>`).join('')}</div>
          <div class="am-glance"><h3>The arguments at a glance</h3>${tally}<p class="am-filter" hidden>Showing only one kind of argument. <button type="button" class="am-all">Show all</button></p></div>
          <div class="am-grid">${rows}</div>
          ${later}
        </article>`;
      };
      body.innerHTML = `<div class="dv am">
        <p class="dc-lede">An argument map opens one decision and sets its opinions side by side: the answers the Justices gave, the arguments each side made, sorted by kind, and which argument answers which. Use the buttons under an argument to jump to the one it answers or to the replies it drew.</p>
        ${maps.map(map).join('')}
        <p class="attrib">The questions, claims and summaries are AI-generated and may contain errors; they are not holdings. Quotations are the opinions’ own words, each verified verbatim against the opinion text and checked to come from the opinion and Justice named${X.pending ? `; ${X.pending} more ${X.pending === 1 ? 'quotation is' : 'quotations are'} awaiting verification and not shown` : ''}. Holdings: supremecourt.gov, or Oyez where the Court’s own line is missing. Updated ${esc(X.generated)}.</p>
      </div>`;
      body.querySelectorAll('.am-jump').forEach(b => b.addEventListener('click', () => {
        const el = document.getElementById(b.dataset.to); if (!el) return;
        const art = el.closest('.am-map');   // a kind filter may hide the target: show everything first
        if (art && art.dataset.k) setKind(art, '');
        dvFlash(el);
      }));
      const setKind = (art, k) => {
        art.dataset.k = k;
        art.querySelectorAll('.am-row').forEach(r => { r.hidden = !!k && r.dataset.k !== k; });
        art.querySelectorAll('.am-kbtn').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.k === k)));
        art.querySelector('.am-filter').hidden = !k;
      };
      body.querySelectorAll('.am-kbtn').forEach(b => b.addEventListener('click', () => { const art = b.closest('.am-map'); setKind(art, art.dataset.k === b.dataset.k ? '' : b.dataset.k); }));
      body.querySelectorAll('.am-all').forEach(b => b.addEventListener('click', () => setKind(b.closest('.am-map'), '')));
      const mp = params && params.get('map');
      if (mp && /^[a-z0-9-]+$/.test(mp)) dvFlash(document.getElementById('am-' + mp));
    }).catch(() => { if (location.hash === tk) body.innerHTML = '<p class="dc-pending">The argument map could not be loaded. Check your connection and reload.</p>'; });
  }

  /* The Material tab. Its first view is the doctrine's top cases and articles from doctrines.js (the 400 most cited cases and
     300 articles). Newest order, a source filter and "All N" read the doctrine's full lists instead
     (data/doctrine-lists/<id>.js, scripts/build_doctrines.py), loaded on first use. */
  const docListVar = id => 'DOCL_' + id.replace(/[^A-Za-z0-9]/g, '_');
  function renderMaterial(body, D, d, artById, params) {
    const f = +params.get('src') || 0, newest = params.get('sort') === 'new', all = params.get('all') === '1';
    const capped = d.nCases > d.cases.length || d.nArticles > d.articles.length;
    if (!capped || !(f || newest || all)) return drawMaterial(body, D, d, artById, params, null);
    const name = docListVar(d.id);
    if (window[name]) return drawMaterial(body, D, d, artById, params, window[name]);
    body.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading the full lists…</p>';
    const tk = location.hash;
    loadData('doctrine-lists/' + d.id, name)
      .then(L => { if (location.hash === tk && body.isConnected) drawMaterial(body, D, d, artById, params, L); })
      .catch(() => { if (location.hash === tk && body.isConnected) drawMaterial(body, D, d, artById, params, null); });
  }

  function drawMaterial(body, D, d, artById, params, L) {
    const f = +params.get('src') || 0, newest = params.get('sort') === 'new', all = params.get('all') === '1';
    const here = over => hashFor('doctrines/' + d.id, Object.assign({ src: f || '', sort: newest ? 'new' : '', all: all ? '1' : '' }, over));
    const rec = cid => D.cases[cid] || (L && L.r[cid]);
    const caseRows = L ? L.c : d.cases;
    const cases = caseRows.filter(([cid, s]) => (!f || (s & f)) && rec(cid));
    const year = cid => +((rec(cid) || [])[2]) || 0, pr = cid => (rec(cid) || [])[3] || 0;
    const key = f || newest ? [] : cases.filter(([, s]) => s & 1).map(x => x[0]);
    const rest = newest ? cases.slice().sort((a, b) => year(b[0]) - year(a[0]) || pr(b[0]) - pr(a[0])) : cases.filter(([, s]) => f || !(s & 1));
    const artIds = L ? L.a.map(x => x[0]) : d.articles;
    const arts = artIds.map(a => artById.get(a)).filter(Boolean);
    const when = a => (+a.y || 0) * 1e4 + (a.online ? +a.online.slice(5, 7) * 100 + +a.online.slice(8, 10) : 0);
    const cur = newest ? [] : arts.slice(0, d.nCurArt);
    const other = newest ? arts.slice().sort((a, b) => when(b) - when(a) || (b.c || 0) - (a.c || 0)) : arts.slice(d.nCurArt);
    const n = d.nSrc || {};
    const srcChip = (v, t) => `<a class="chip${f === v ? ' on' : ''}" href="${here({ src: v || '' })}">${t}</a>`;
    const extraChips = [32, 64, 128].filter(bit => n[bit]).map(bit => srcChip(bit, SRC[bit])).join('');
    const ord = (k, t) => `<a href="${here({ sort: k })}" class="${(k === 'new') === newest ? 'on' : ''}"${(k === 'new') === newest ? ' aria-current="true"' : ''}>${t}</a>`;
    const state = { cases: 25, arts: 20 };
    const evidence = cid => {
      const leads = d.cited?.[cid];
      if (!leads) return '';
      const links = leads.map(id => `<a href="#/case/${esc(id)}">${esc(rec(id)[0])}</a>`);
      return `<details><summary>Leading cases cited (${links.length})</summary>${links.join(' · ')}</details>`;
    };
    const casesHtml = () => rest.slice(0, state.cases).map(([cid, s]) => caseLi({ cases: { [cid]: rec(cid) } }, cid, ` · <span class="dc-src">${[1, 2, 4, 8, 32, 64, 128].filter(b => s & b).map(b => SRC[b]).join(', ')}</span>${evidence(cid)}`)).join('');
    const listNote = L ? `<p class="muted-line">All ${fmt(cases.length)}${f ? ' from this source' : ''} of ${fmt(d.nCases)} cases${newest ? ', newest first' : ''}.${!newest && !f ? ` <a href="${here({ all: '' })}">Back to the most cited</a>` : ''}</p>`
      : d.nCases > d.cases.length ? `<p class="muted-line">Showing the ${fmt(d.cases.length)} most cited of ${fmt(d.nCases)}. <a class="dc-all" href="${here({ all: '1' })}">All ${fmt(d.nCases)} cases →</a></p>` : '';
    const artNote = L ? `<p class="muted-line">All ${fmt(d.nArticles)} articles${newest ? ', newest first' : ''}.</p>`
      : d.nArticles > d.articles.length ? `<p class="muted-line">Showing ${fmt(d.articles.length)} of ${fmt(d.nArticles)}, most cited first. <a class="dc-all" href="${here({ all: '1' })}">All ${fmt(d.nArticles)} articles →</a></p>` : '';
    body.innerHTML = `<div id="dc-rules" hidden></div><div id="dc-scotus" hidden></div><div id="dc-splits" hidden></div><div id="dc-appeals" hidden></div>
      <div class="dc-by dc-order"><span>Order</span><nav class="seg" aria-label="Order">${ord('', 'Most cited')}${ord('new', 'Newest')}</nav></div>
      <div class="dc-cols">
      <div><h2>Cases</h2>
        <div class="chip-row" data-keep-scroll>${srcChip(0, 'All')}${srcChip(1, d.parent ? 'Leading cases' : 'Guide & leading')}${d.parent ? srcChip(8, 'Named in the summary') : srcChip(2, 'Topic tags (AI)') + srcChip(4, 'Supreme Court Database')}${extraChips}</div>
        ${key.length ? `<h3 class="dc-h3">Key cases</h3><ul class="mini-list">${key.map(cid => caseLi(D, cid)).join('')}</ul>${rest.length ? '<h3 class="dc-h3">More cases, most cited first</h3>' : ''}` : newest && rest.length ? '<h3 class="dc-h3">Newest first</h3>' : ''}
        ${n[128] && (!f || f === 128) ? '<p class="muted-line">Citation matches cite at least two leading cases here. AI checked the available questions and summaries for relevance. A citation can also signal disagreement.</p>' : ''}
        <ul class="mini-list" id="dc-cases">${casesHtml()}</ul>${more('cases', rest.length, state.cases)}
        ${listNote}
      </div>
      <div><h2>Articles</h2>
        ${cur.length ? `<h3 class="dc-h3">Reading list</h3><ul class="mini-list">${cur.map(artLi).join('')}</ul><h3 class="dc-h3">More scholarship, most cited first</h3>` : newest && other.length ? '<h3 class="dc-h3">Newest first</h3>' : ''}
        ${arts.length ? '' : artIds.length && !C.articleList().length ? '<p class="muted-line"><span class="spinner sm"></span> Loading articles…</p>' : '<p class="muted-line">No indexed article names this doctrine in its title or abstract.</p>'}
        <ul class="mini-list" id="dc-arts">${other.slice(0, state.arts).map(artLi).join('')}</ul>${more('arts', other.length, state.arts)}
        ${artNote}
        <p class="muted-line"><a href="${hashFor('search', { q: d.name.replace(/&/g, ' ') })}">Search all articles for “${esc(d.name)}” →</a></p>
      </div></div>
      ${d.parent ? `<p class="attrib">Leading cases are AI-selected; additional cases are matched where their summary (supremecourt.gov holding or Oyez description) names the doctrine, within ${esc((D.d.find(x => x.id === d.parent) || {}).name || '')} or flagged constitutional, ranked by citation PageRank (Caselaw Access Project; CourtListener). ${QP_NOTE} Articles: titles or abstracts naming the doctrine; citation counts from OpenAlex. Updated ${esc(D.generated)}.</p>` : `<p class="attrib">Cases come from the Guide and advanced doctrine lists, AI-assigned topic tags, and the Supreme Court Database issue codes (Spaeth et al.), ranked by citation PageRank (Caselaw Access Project; CourtListener). ${QP_NOTE} Articles come from the Guide's reading lists and articles whose title or abstract names the doctrine; citation counts from OpenAlex. Updated ${esc(D.generated)}.</p>`}`;
    renderRules(document.getElementById('dc-rules'), D, d);
    renderPending(document.getElementById('dc-scotus'), d);
    renderSplits(document.getElementById('dc-splits'), D, d);
    renderAppeals(document.getElementById('dc-appeals'), d);
    body.addEventListener('click', e => {
      const b = e.target.closest('[data-more]'); if (!b) return;
      const step = L ? 50 : 25;
      if (b.dataset.more === 'cases') { state.cases += step; document.getElementById('dc-cases').innerHTML = casesHtml(); b.outerHTML = more('cases', rest.length, state.cases, step); }
      else { state.arts += step; document.getElementById('dc-arts').innerHTML = other.slice(0, state.arts).map(artLi).join(''); b.outerHTML = more('arts', other.length, state.arts, step); }
    });
  }

  /* How courts state the rule: what later opinions say most often of the doctrine's leading cases when they cite them
     (data/doctrine-rules.js, scripts/build_doctrine_rules.py). */
  function renderRules(el, D, d) {
    if (!el) return;
    loadData('doctrine-rules', 'DOCTRINE_RULES').then(R => {
      const rows = (R[d.id] || []).filter(r => D.cases[r[0]]);
      if (!rows.length || !el.isConnected) return;
      el.innerHTML = `<section class="dc-pend dc-rules"><h2>How courts state the rule</h2>
        <p class="dc-pend-intro">What later opinions say most often of the leading cases when they cite them, in those courts’ words.</p>
        <ul class="mini-list">${rows.map(([cid, text, n, from]) => { const c = D.cases[cid]; return `<li><p class="dc-rule">${esc(text)}</p><div class="m"><a href="#/case/${esc(cid)}"><i>${esc(c[0])}</i></a>${c[1] ? `, ${esc(c[1])}` : ''} (${esc(c[2])}) · said in ${fmt(n)} decisions, such as ${esc(from[2] || 'one')} (${esc([from[0], from[1]].filter(Boolean).join(' '))})</div></li>`; }).join('')}</ul>
        <p class="attrib"><a href="${hashFor('authority', { q: d.name.replace(/&/g, ' ') })}">Find authority for another point →</a> Opinions collected by CourtListener. Check that a case is still good law before citing it.</p></section>`;
      el.hidden = false;
    }).catch(() => {});
  }

  /* Circuit splits on the doctrine or a narrower one (data/split-links.js, scripts/build_split_links.py): label matches
     based only on citations. Open splits first, newest first; the rest are a link away. */
  function renderSplits(el, D, d) {
    if (!el) return;
    loadData('split-links', 'SPLIT_LINKS').then(L => {
      const ids = new Set([d.id, ...D.d.filter(x => x.parent === d.id).map(x => x.id)]);
      const direct = r => r[1].some(x => ids.has(x));
      const rows = Object.entries(L.s).filter(([id, r]) => direct(r) || Object.keys(L.cited?.[id] || {}).some(x => ids.has(x)))
        .sort((a, b) => a[1][5] - b[1][5] || String(b[1][4]).localeCompare(String(a[1][4])));
      if (!rows.length || !el.isConnected) return;
      const open = rows.filter(([, r]) => !r[5]).length;
      el.innerHTML = `<section class="dc-pend dc-splits"><h2>Circuit splits</h2>
        <p class="dc-pend-intro">Questions on which the federal courts of appeals disagree, ${open === rows.length ? 'none yet resolved by the Supreme Court' : `${fmt(open)} not yet resolved by the Supreme Court`}. ${AI_NOTE}</p>
        <ul class="mini-list">${rows.slice(0, 6).map(([id, r]) => `<li><a class="t" href="#/split/${esc(id)}">${esc(r[2])}</a><div class="m">${r[5] ? 'Resolved by the Supreme Court' : 'Unresolved'} · circuits split ${esc(r[3])}${r[4] ? ' · latest ' + esc(r[4]) : ''}${direct(r) ? '' : ' · Doctrine suggested by citations'}</div></li>`).join('')}</ul>
        ${rows.length > 6 ? `<a class="link-arrow" href="${hashFor('splits', { d: d.id })}">All ${fmt(rows.length)} splits on ${esc(d.name)} →</a>` : ''}
        <p class="attrib">Splits found in the courts of appeals' published opinions (CourtListener); questions summarized by AI. Matches include narrower doctrines. For a suggested match, open the split to see which Supreme Court cases the circuit courts cited. Updated ${esc(C.fmtDate(L.built))}.</p></section>`;
      el.hidden = false;
    }).catch(() => {});
  }

  /* Pending at the Supreme Court: argued and granted cases, and petitions from a circuit split, that raise this doctrine
     (data/pending.js, scripts/build_pending.py; doctrine matches assigned by Claude from each question presented). */
  const PEND_STAGE = { resp: 'waiting for a response', dist: 'set for conference', conf: 'considered at conference, no action yet' };
  const pendWhen = r => r[2] === 'argued' ? `Argued ${C.fmtDate(r[3])}, awaiting decision` : r[2] === 'granted' ? `Review granted ${C.fmtDate(r[3])}`
    : `Petition filed ${C.fmtDate(r[3])}` + (PEND_STAGE[r[7]] ? ', ' + PEND_STAGE[r[7]] : '');
  const pendHref = l => /^https?:/.test(l) ? `href="${esc(l)}" target="_blank" rel="noopener"` : `href="${esc(l)}"`;
  function renderPending(el, d) {
    if (!el) return;
    loadData('pending', 'PENDING').then(P => {
      const rows = (P.d || {})[d.id] || [];
      if (!rows.length || !el.isConnected) return;
      const li = r => `<li><a class="t" ${pendHref(r[5])}>${esc(r[1])}${/^https?:/.test(r[5]) ? ' <span class="ext">↗</span>' : ''}</a><div class="m">No. ${esc(r[0])} · ${esc(pendWhen(r))}${r[4] ? ` · <a href="#/split/${esc(r[4])}">From a circuit split</a>` : ''}</div></li>`;
      el.innerHTML = `<section class="dc-pend"><h2>Pending at the Supreme Court</h2>
        <p class="dc-pend-intro">Cases the Court has agreed to decide, and petitions asking it to, that raise this doctrine. ${AI_NOTE}</p>
        <ul class="mini-list">${rows.map(li).join('')}</ul>
        <p class="attrib">Dockets and questions presented from supremecourt.gov. Cases are matched to the doctrine automatically using AI from the question presented; petitions appear when they seek review of a decision in a circuit split on this doctrine. Updated ${esc(C.fmtDate(P.updated))}.</p></section>`;
      el.hidden = false;
    }).catch(() => {});
  }

  function renderCamps(body, D, d, artById) {
    const L = d.lab || {}, hasLab = L.c || L.a;
    const imp = cid => (D.cases[cid] || [0, 0, 0, 0])[3];
    const inCamp = (map, k) => Object.entries(map || {}).filter(([, v]) => v === k).map(([x]) => x);
    const card = (cp, i) => {
      const cs = inCamp(L.c, cp.id).sort((a, b) => imp(b) - imp(a)), as = inCamp(L.a, cp.id).map(a => artById.get(a)).filter(Boolean).sort((a, b) => (b.c || 0) - (a.c || 0));
      return `<section class="dc-camp" style="--c:${CAMP_HUE[i]}">
        <h3>${esc(cp.name)}</h3>
        <p>${esc(cp.desc)} ${AI_NOTE}</p>
        ${cp.ops.length ? `<h4>Leading opinions</h4><ul class="mini-list">${cp.ops.map(([cid, note]) => caseLi(D, cid, note ? ` · <i>${esc(note)}</i>` : '')).join('')}</ul>` : ''}
        ${cp.who.length ? `<h4>Associated with</h4><p class="dc-who">${cp.who.map(w => `<a href="${hashFor('search', { q: w })}">${esc(w)}</a>`).join(' · ')}</p>` : ''}
        ${hasLab ? `<h4>Cases sorted here ${AI_NOTE} <span class="n">${cs.length}</span></h4><ul class="mini-list">${cs.slice(0, 8).map(cid => caseLi(D, cid)).join('') || '<li class="muted-line">None</li>'}</ul>
          <h4>Articles sorted here ${AI_NOTE} <span class="n">${as.length}</span></h4><ul class="mini-list">${as.slice(0, 8).map(artLi).join('') || '<li class="muted-line">None</li>'}</ul>` : ''}
      </section>`;
    };
    body.innerHTML = `<p class="dc-lede">The main positions on ${esc(d.name)}. Descriptions are short AI-generated summaries, not holdings; leading opinions are those most often cited for each view, and the specific opinion is noted when it is not the Court's.</p>
      <div class="dc-camps">${d.camps.map(card).join('')}</div>
      ${hasLab ? '' : `<p class="dc-pending">No case or article on this page states a position on these camps clearly enough to classify.</p>`}
      <p class="attrib">Camp descriptions, associated figures, and case/article classifications are AI-generated from opinions and scholarship; items without a clear position are left ungrouped.</p>`;
  }

  function renderMethod(body, D, d, artById) {
    // Two kinds of signal, kept apart: Claude's labels say an article ARGUES FROM original meaning; the site's keyword
    // topics only say what an article DISCUSSES (a critique of originalism carries the Originalism topic too).
    const L = d.lab || {};
    const argues = Object.keys(L.m || {}).filter(a => L.m[a] === 'originalism');
    const disc = k => d.articles.filter(a => (d.method[a] || []).includes(k) && !argues.includes(a));
    const origDisc = disc('originalism'), livDisc = disc('living');
    const col = (ids, h, p, i, ai) => { const as = ids.map(a => artById.get(a)).filter(Boolean).sort((a, b) => (b.c || 0) - (a.c || 0));
      return `<section class="dc-camp" style="--c:${CAMP_HUE[i]}"><h3>${h} <span class="n">${as.length}</span></h3><p>${p}${ai ? ' ' + AI_NOTE : ''}</p><ul class="mini-list">${as.slice(0, 15).map(artLi).join('') || '<li class="muted-line">None listed for this doctrine.</li>'}</ul></section>`; };
    const anyMethod = argues.length || origDisc.length || livDisc.length;
    body.innerHTML = `<p class="dc-lede">The scholarship on ${esc(d.name)} and the interpretive approaches. The first column lists articles that argue from original meaning; the other two list articles that discuss an approach, whichever side they take. See <a href="#/doctrines/interpretation">Constitutional interpretation</a> for the approaches themselves.</p>
      ${anyMethod ? `<div class="dc-camps">${col(argues, 'Argues from original meaning', 'Articles that make an originalist or textualist argument, classified from their abstracts.', 0, true)}${col(origDisc, 'Discusses originalism', 'Articles tagged with the Originalism topic, for or against.', 1)}${col(livDisc, 'Discusses living or common-good constitutionalism', 'Articles tagged with the Living & Common-Good Constitutionalism topic, for or against.', 2)}</div>
      <p class="attrib">First column: AI-classified from the abstracts of the most cited articles. Other columns: article topics assigned from titles, abstracts, and subject keywords.</p>` : '<p class="dc-pending">No articles for this doctrine are tagged with an interpretive approach.</p>'}`;
  }

  function renderJustices(body, D, d) {
    body.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading the votes…</p></div>';
    loadData('votes', 'VOTES').then(V => {
      if (!body.isConnected) return;
      const L = d.lab || {}, camps = d.camps;
      const rows = new Map();
      const get = i => { if (!rows.has(i)) rows.set(i, { i, n: 0, maj: 0, dis: 0, wm: [], wd: [], dissents: [], camp: {} }); return rows.get(i); };
      let nc = 0;
      for (const [cid] of d.cases) {
        const r = V.c[cid]; if (!r) continue; nc++;
        const lab = L.c && L.c[cid], other = lab && camps.length === 2 ? camps.find(c => c.id !== lab).id : null;
        for (const [i, f] of r[2]) { const x = get(i); x.n++; x.maj++; if (f === 1) x.wm.push(cid); if (lab) x.camp[lab] = (x.camp[lab] || 0) + 1; }
        for (const [i, f] of r[3]) { const x = get(i); x.n++; x.dis++; x.dissents.push(cid); if (f === 3) x.wd.push(cid); if (other) x.camp[other] = (x.camp[other] || 0) + 1; }
      }
      const list = [...rows.values()].filter(x => x.n >= 3).sort((a, b) => b.n - a.n);
      const hasCamp = L.c && camps.length === 2;
      const bar = x => { const t = camps.reduce((s, c) => s + (x.camp[c.id] || 0), 0); if (t < 3) return `<span class="muted-line" style="font-size:12px">${t ? t + ' sorted vote' + (t === 1 ? '' : 's') + ', too few' : '–'}</span>`;
        return `<span class="dj-bar-w"><span class="dj-bar" role="img" aria-label="${camps.map(c => `${c.name}: ${x.camp[c.id] || 0}`).join(', ')}">${camps.map((c, k) => `<i style="flex:${x.camp[c.id] || 0};background:${CAMP_HUE[k]}"></i>`).join('')}</span><small>${camps.map(c => x.camp[c.id] || 0).join(' · ')}</small></span>`; };
      const imp = cid => (D.cases[cid] || [0, 0, 0, 0])[3];
      body.innerHTML = `<p class="dc-lede">How each justice voted in this doctrine's ${fmt(nc)} cases with a recorded lineup${hasCamp ? ', and which camp their votes supported' : ''}. Justices with fewer than three votes here are left out. Open a row for the dissents and opinions.</p>
        ${hasCamp ? `<p class="dj-legend">${camps.map((c, k) => `<span><i style="background:${CAMP_HUE[k]}"></i>${esc(c.name)}</span>`).join('')}</p><p class="dj-note">Only cases grouped into a camp count: the leading opinions and AI-classified high-impact cases ${AI_NOTE}. A majority vote counts for the case's camp, a dissent for the other. Shown when a justice has 3 or more.</p>` : ''}
        <div class="dj-table" role="table" aria-label="Justices' votes">
          <div class="dj-row dj-head" role="row"><span role="columnheader">Justice</span><span role="columnheader">Votes</span><span role="columnheader">In dissent</span><span role="columnheader">Wrote</span>${hasCamp ? '<span role="columnheader">Camp</span>' : ''}</div>
          ${list.map(x => { const j = V.j[x.i] || ['?', ''];
            return `<details class="dj-d"><summary class="dj-row" role="row"><span role="cell"><b>${esc(j[0])}</b></span><span role="cell">${x.n}</span><span role="cell">${x.dis} <small>(${Math.round(100 * x.dis / x.n)}%)</small></span><span role="cell">${x.wm.length} for the Court · ${x.wd.length} dissent${x.wd.length === 1 ? '' : 's'}</span>${hasCamp ? `<span role="cell">${bar(x)}</span>` : ''}</summary>
              <div class="dj-more">${j[1] ? `<p><a href="#/justice/${esc(j[1])}">Justice page →</a></p>` : ''}
                ${x.wm.length ? `<h4>Wrote for the Court</h4><ul class="mini-list">${x.wm.sort((a, b) => imp(b) - imp(a)).slice(0, 10).map(c => caseLi(D, c)).join('')}</ul>` : ''}
                ${x.dissents.length ? `<h4>In dissent</h4><ul class="mini-list">${x.dissents.sort((a, b) => imp(b) - imp(a)).slice(0, 10).map(c => caseLi(D, c, x.wd.includes(c) ? ' · wrote the dissent' : '')).join('')}</ul>` : ''}
              </div></details>`; }).join('')}
        </div>
        <p class="attrib">Votes: ${esc(V.src)}.</p>`;
    }).catch(e => { body.innerHTML = `<p class="muted-line">Couldn't load the votes (${esc(e.message)}).</p>`; });
  }

  const CT_LABEL = { ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.', ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  function loadAppealsShard(id) {
    return new Promise((resolve, reject) => {
      window.DOC_APPEALS_D = window.DOC_APPEALS_D || {};
      if (window.DOC_APPEALS_D[id]) return resolve(window.DOC_APPEALS_D[id]);
      const s = document.createElement('script');
      s.src = window.lcUrl(`data/doc-appeals/${encodeURIComponent(id)}.js`);
      s.onload = () => resolve(window.DOC_APPEALS_D[id] || null);
      s.onerror = () => reject(new Error('no shard'));
      document.head.appendChild(s);
    });
  }
  function renderAppeals(el, d) {
    if (!el) return;
    const tk = location.hash;
    loadData('doctrine-appeals', 'DOC_APPEALS').then(idx => {
      const meta = idx && idx.d && idx.d[d.id];
      if (!meta || !meta.n || location.hash !== tk || !el.isConnected) return;
      return loadAppealsShard(d.id).then(sh => {
        if (!sh || !sh.rows || !sh.rows.length || location.hash !== tk || !el.isConnected) return;
        let sort = 'new', ct = '';
        const draw = () => {
          const filtered = sh.rows.filter(r => !ct || r[0] === ct);
          const sorted = filtered.slice().sort((a, b) => sort === 'cited'
            ? (b[6] - a[6] || b[7] - a[7] || String(b[4]).localeCompare(String(a[4])))
            : (String(b[4]).localeCompare(String(a[4])) || b[6] - a[6] || b[7] - a[7]));
          const opts = `<option value="">All circuits</option>` + (meta.ct || []).map(([c, n]) =>
            `<option value="${esc(c)}"${ct === c ? ' selected' : ''}>${esc(CT_LABEL[c] || c)} (${fmt(n)})</option>`
          ).join('');
          el.hidden = false;
          el.innerHTML = `<section class="dc-pend"><h2>Appeals decisions applying this doctrine <small>${fmt(meta.n)}</small></h2>
            <p class="dc-pend-intro">Court of appeals decisions that cite two or more of this doctrine’s Supreme Court cases.</p>
            <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0 10px">
              <div class="seg" role="group" aria-label="Sort appeals decisions">
                <button type="button" class="${sort === 'new' ? 'on' : ''}" data-ap-sort="new">Newest</button>
                <button type="button" class="${sort === 'cited' ? 'on' : ''}" data-ap-sort="cited">Most cited</button>
              </div>
              <select aria-label="Filter by circuit" data-ap-ct>${opts}</select>
            </div>
            <ul class="mini-list">${sorted.slice(0, 12).map(([c, y, id, name, date, cit, cites, nSc]) =>
              `<li><a class="t" href="#/circuit/${esc(c)}/${y}/${esc(id)}">${esc(name)}</a><div class="m">${esc(CT_LABEL[c] || c)} · ${esc(date)}${cit ? ' · ' + esc(cit) : ''} · cites ${nSc} doctrine case${nSc === 1 ? '' : 's'}${cites ? ` · ${fmt(cites)} later citation${cites === 1 ? '' : 's'}` : ''}</div></li>`
            ).join('') || '<li class="muted-line">No decisions in this sample for the selected circuit.</li>'}</ul>
            <p class="attrib">Court of appeals index (CourtListener, public domain).${meta.n > sh.rows.length ? ` Showing a sample of ${fmt(sh.rows.length)} newest and most-cited decisions of ${fmt(meta.n)}.` : ''} Updated ${esc(idx.built)}.</p></section>`;
          el.querySelectorAll('[data-ap-sort]').forEach(b => b.addEventListener('click', () => { sort = b.dataset.apSort; draw(); }));
          el.querySelector('[data-ap-ct]')?.addEventListener('change', e => { ct = e.target.value; draw(); });
        };
        draw();
      });
    }).catch(() => {});
  }

  window.LexDoctrines = { mountHome, viewIndex, view };
})();
