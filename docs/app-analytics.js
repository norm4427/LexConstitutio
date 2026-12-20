/* Lex Constitutio: opinion length and citation patterns by Term and by justice (#/analytics).
   Loaded on demand by app.js. Data: data/analytics.js (scripts/build_analytics.py). Styles: styles-analytics.css (linked here).
   Charts follow the site's chart rules: one axis each, explicit label fill, 12px text drawn at the real pixel width (the SVG
   is re-drawn on resize, never scaled), a tooltip beside the pointer that flips at the edges, keyboard and tap support. */
(function () {
  'use strict';
  let H = null;           // helpers from app.js: esc, fmt, hashFor, loadData, scotusTabs
  const SVGNS = 'http://www.w3.org/2000/svg';

  function css() {
    if (document.querySelector('link[data-an-css]')) return;
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.setAttribute('data-an-css', '1');
    l.href = `styles-analytics.css?v=${window.LC_VER || ''}`; document.head.appendChild(l);
  }
  const num = (v, d = 1) => v == null ? '—' : (Math.round(v * 10 ** d) / 10 ** d).toLocaleString('en-US', { maximumFractionDigits: d });
  const pg = v => v == null ? '—' : `${num(v)} ${v === 1 ? 'page' : 'pages'}`;

  // rows -> objects, by the field list the build script writes
  function rowsOf(D, key) { const f = D.fields[key]; return D[key].map(r => Object.fromEntries(f.map((k, i) => [k, r[i]]))); }

  /* ---------------------------------------------------------------- tooltip placement
     Beside the pointer (right, else left), never over it; below it on narrow charts where neither side fits. Same rule as
     window.LexPlaceTip in app-stats.js, which isn't loaded on this page. */
  function place(tip, wrap, px, py) {
    const wr = wrap.getBoundingClientRect(), tw = tip.offsetWidth, th = tip.offsetHeight, gap = 14;
    let left, top;
    if (px + gap + tw <= wr.right) left = px + gap - wr.left;
    else if (px - gap - tw >= wr.left) left = px - gap - tw - wr.left;
    if (left != null) top = Math.max(0, Math.min(py - wr.top - 16, wr.height - th));
    else {
      left = Math.max(0, Math.min(wr.width - tw, px - wr.left - tw / 2));
      top = py + gap + th > window.innerHeight && py - gap - th > 0 ? py - wr.top - gap - th : py - wr.top + gap;
    }
    tip.style.left = left + 'px'; tip.style.top = top + 'px';
  }

  /* ---------------------------------------------------------------- line chart over Terms
     series: [{key, label, cls, get(t) -> value|null, band?(t) -> [lo, hi]}]; tipOf(t) -> HTML for that Term.
     Missing values break the line rather than bridge the gap. */
  function lineChart(wrap, terms, series, opt) {
    const w = Math.max(280, Math.round(wrap.clientWidth)), narrow = w < 520;
    const h = opt.h || (narrow ? 200 : 240), L = 40, R = narrow ? 12 : 96, T = 12, B = 26;
    const pw = w - L - R, ph = h - T - B;
    const x0 = terms[0].term, x1 = terms[terms.length - 1].term;
    const vals = [];
    for (const s of series) for (const t of terms) { const v = s.get(t); if (v != null) vals.push(v); if (s.band) { const b = s.band(t); if (b && b[0] != null) vals.push(b[0], b[1]); } }
    if (!vals.length) { wrap.innerHTML = '<p class="an-empty">No Term in this range has enough data for this chart.</p>'; return; }
    const top = niceMax(Math.max(...vals));
    const X = v => L + pw * (v - x0) / ((x1 - x0) || 1), Y = v => T + ph * (1 - v / top);
    const yt = [0, top / 2, top];
    const span = x1 - x0, want = Math.max(2, Math.floor(pw / 64));
    const step = [1, 2, 5, 10, 20, 25, 50, 100].find(s => span / s <= want) || 100;
    const xt = []; for (let v = Math.ceil(x0 / step) * step; v <= x1; v += step) xt.push(v);
    const pathOf = get => { let d = '', pen = false; for (const t of terms) { const v = get(t); if (v == null) { pen = false; continue; } d += (pen ? 'L' : 'M') + X(t.term).toFixed(1) + ',' + Y(v).toFixed(1); pen = true; } return d; };
    const bandOf = s => {
      let out = '', run = [];
      const flush = () => { if (run.length > 1) out += `<path class="an-band" d="M${run.map(([t, b]) => X(t).toFixed(1) + ',' + Y(b[1]).toFixed(1)).join('L')}L${run.slice().reverse().map(([t, b]) => X(t).toFixed(1) + ',' + Y(b[0]).toFixed(1)).join('L')}Z"/>`; run = []; };
      for (const t of terms) { const b = s.band(t); if (b && b[0] != null) run.push([t.term, b]); else flush(); }
      flush(); return out;
    };
    // direct labels at the right end of each series (desktop); a legend above the chart carries identity on phones
    const ends = [];
    if (!narrow) for (const s of series) { const last = [...terms].reverse().find(t => s.get(t) != null); if (last) ends.push({ s, y: Y(s.get(last)), x: X(last.term) }); }
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 15) ends[i].y = ends[i - 1].y + 15;
    wrap.innerHTML = `${series.length > 1 || narrow ? `<div class="an-legend">${series.map(s => `<span><i class="an-key ${s.cls}"></i>${H.esc(s.label)}</span>`).join('')}${opt.bandLabel ? `<span><i class="an-key an-key-band"></i>${H.esc(opt.bandLabel)}</span>` : ''}</div>` : ''}
      <div class="an-plot"><svg class="an-svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${H.esc(opt.label)}">
        ${yt.map(v => `<line class="an-grid" x1="${L}" x2="${L + pw}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/><text class="an-lab" x="${L - 6}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${num(v)}</text>`).join('')}
        ${xt.map(v => `<text class="an-lab" x="${X(v).toFixed(1)}" y="${h - 7}" text-anchor="middle">${v}</text>`).join('')}
        ${series.filter(s => s.band).map(bandOf).join('')}
        ${series.map(s => `<path class="an-line ${s.cls}" d="${pathOf(s.get)}"/>`).join('')}
        ${ends.map(e => `<text class="an-end" x="${(e.x + 6).toFixed(1)}" y="${(e.y + 4).toFixed(1)}">${H.esc(e.s.short || e.s.label)}</text>`).join('')}
        <line class="an-cross" x1="0" x2="0" y1="${T}" y2="${T + ph}" visibility="hidden"/>
        <g class="an-dots"></g>
        <rect class="an-hit" x="${L}" y="${T}" width="${pw}" height="${ph}" tabindex="0" aria-label="${H.esc(opt.label)}: use the arrow keys to step through the Terms"/>
      </svg><div class="an-tip" role="tooltip" hidden></div></div>`;
    const svg = wrap.querySelector('svg'), hit = svg.querySelector('.an-hit'), cross = svg.querySelector('.an-cross'), dots = svg.querySelector('.an-dots'), tip = wrap.querySelector('.an-tip'), plot = wrap.querySelector('.an-plot');
    let cur = -1, pinned = false;
    const show = (i, px, py) => {
      cur = Math.max(0, Math.min(terms.length - 1, i)); const t = terms[cur], cx = X(t.term);
      cross.setAttribute('x1', cx); cross.setAttribute('x2', cx); cross.setAttribute('visibility', 'visible');
      dots.innerHTML = series.map(s => { const v = s.get(t); return v == null ? '' : `<circle class="an-dot ${s.cls}" cx="${cx.toFixed(1)}" cy="${Y(v).toFixed(1)}" r="4"/>`; }).join('');
      tip.innerHTML = opt.tipOf(t); tip.hidden = false;
      const r = svg.getBoundingClientRect();
      place(tip, plot, px != null ? px : r.left + cx, py != null ? py : r.top + T + ph / 3);
    };
    const hide = () => { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); dots.innerHTML = ''; pinned = false; };
    const idxAt = clientX => { const r = svg.getBoundingClientRect(), term = x0 + (clientX - r.left - L) / pw * (x1 - x0); let best = 0; terms.forEach((t, i) => { if (Math.abs(t.term - term) < Math.abs(terms[best].term - term)) best = i; }); return best; };
    hit.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' && !pinned) show(idxAt(e.clientX), e.clientX, e.clientY); });
    hit.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && !pinned) hide(); });
    hit.addEventListener('click', e => { pinned = true; show(idxAt(e.clientX), e.clientX, e.clientY); });
    hit.addEventListener('focus', () => show(cur < 0 ? terms.length - 1 : cur));
    hit.addEventListener('blur', hide);
    hit.addEventListener('keydown', e => {
      const k = { ArrowRight: 1, ArrowLeft: -1, ArrowUp: 10, ArrowDown: -10 }[e.key];
      if (k) { e.preventDefault(); show(cur + k); }
      else if (e.key === 'Home') { e.preventDefault(); show(0); } else if (e.key === 'End') { e.preventDefault(); show(terms.length - 1); }
      else if (e.key === 'Escape') hide();
    });
    wrap._anHide = hide;
  }
  function niceMax(v) {
    if (v <= 0) return 1;
    const p = 10 ** Math.floor(Math.log10(v)), m = v / p;
    return ([1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find(s => s >= m) || 10) * p;
  }
  document.addEventListener('pointerdown', e => { document.querySelectorAll('.an-chart').forEach(w => { if (!w.contains(e.target) && w._anHide) w._anHide(); }); });

  /* ---------------------------------------------------------------- the page */
  const RANGES = [['all', 'All Terms', 0], ['1900', 'Since 1900', 1900], ['1946', 'Since 1946', 1946]];
  const JMETRICS = {
    pagesMed: { label: 'Median length of the decisions they wrote for the Court', unit: 'pages', n: 'pagesN', med: true },
    soloMed: { label: 'Median length when no justice wrote separately', unit: 'pages', n: 'soloN', med: true },
    citesMed: { label: 'Median Supreme Court precedents cited', unit: 'precedents', n: 'citesN', med: true },
    citedByMed: { label: 'Median later Supreme Court decisions citing them', unit: 'later decisions', n: 'citedByN', med: true },
    majOpinions: { label: 'Opinions of the Court written', unit: 'opinions' },
    diss: { label: 'Dissents written', unit: 'dissents' },
    conc: { label: 'Concurrences written', unit: 'concurrences' }
  };

  function view(app, params, helpers) {
    H = helpers; css();
    const tk = Symbol(); view.tk = tk;
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    H.loadData('analytics', 'ANALYTICS').then(D => { if (view.tk === tk) render(app, D, params); })
      .catch(e => { if (view.tk === tk) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${H.esc(e.message)}. Refresh the page to try again.</p></div>`; });
  }

  function render(app, D, params) {
    const all = rowsOf(D, 't'), J = rowsOf(D, 'j');
    const range = RANGES.find(r => r[0] === params.get('from')) || RANGES[0];
    const terms = all.filter(t => t.term >= range[2]);
    const metric = JMETRICS[params.get('m')] ? params.get('m') : 'pagesMed';
    const minN = [10, 25, 50, 100].includes(+params.get('min')) ? +params.get('min') : 25;
    const sort = params.get('sort') === 'value' ? 'value' : 'time';
    const go = patch => { location.hash = H.hashFor('analytics', Object.assign({ from: range[0] === 'all' ? '' : range[0], m: metric === 'pagesMed' ? '' : metric, min: minN === 25 ? '' : minN, sort: sort === 'time' ? '' : sort }, patch)); };
    const tot = D.tot, cover = Math.round(D.minCover * 100);
    // headline: the last Term with every measure, against the same Term fifty years earlier
    const full = all.filter(t => t.pagesMed != null && t.citesMed != null);
    const now = full[full.length - 1], then = full.slice().reverse().find(t => t.term <= now.term - 50);
    const rate = (t, k) => t.n ? t[k] / t.n : null;

    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><a href="#/stats">Statistics</a><span>/</span><span>Opinion length and citations</span></div>
        <h1>Opinion length and citations</h1><p>How long the Court's decisions run and how much they cite, Term by Term from ${all[0].term} to ${all[all.length - 1].term} and justice by justice, over the ${H.fmt(tot.n)} decisions the Supreme Court Database counts as decided with a full opinion.</p>
        ${H.scotusTabs('stats')}
        <div class="seg st-views" role="group" aria-label="Statistics view"><a href="#/stats">By Term</a><a href="${H.hashFor('stats', { view: 'trends' })}">Trends across Terms</a><a class="on" href="#/analytics">Length and citations</a></div></div>
      <div class="wrap an-page">
        ${now && then ? `<div class="st-kpis st-kpis-wide an-kpis">
          <div><b>${num(now.pagesMed)}</b><span>median pages per decision in the ${now.term} Term, against ${num(then.pagesMed)} in ${then.term}</span></div>
          <div><b>${num(now.citesMed)}</b><span>median Supreme Court precedents cited per decision in ${now.term}, against ${num(then.citesMed)} in ${then.term}</span></div>
          <div><b>${num(rate(now, 'conc') + rate(now, 'diss'), 2)}</b><span>separate opinions per decision in ${now.term}, against ${num(rate(then, 'conc') + rate(then, 'diss'), 2)} in ${then.term}</span></div>
        </div>
        <p class="an-note">${now.term} is the latest Term with both length and citation data; later Terms are still waiting for U.S. Reports page numbers or citation data, as the charts show.</p>` : ''}
        <div class="an-filters"><div class="seg" role="group" aria-label="Terms shown">${RANGES.map(r => `<a href="#" data-from="${r[0]}" class="${r === range ? 'on' : ''}" aria-pressed="${r === range}">${r[1]}</a>`).join('')}</div>
          <span class="an-note">Hover, tap or focus a chart and use the arrow keys for each Term's numbers.</span></div>

        <h2 class="section-h">Length</h2>
        <p class="an-note">Pages in the U.S. Reports, from a decision's first page to the next decision's. That covers the whole decision: syllabus, every opinion and any appendix. The shaded band is the middle half of the Term's decisions. The dashed line counts only decisions where no justice wrote separately, so it is the opinion of the Court on its own. A Term is plotted only when at least ${cover}% of its decisions have a page count.</p>
        <div class="an-chart" id="an-len"></div>

        <h2 class="section-h">Separate opinions</h2>
        <p class="an-note">Concurrences and dissents written, per decision. The database records at most one opinion per justice in a decision.</p>
        <div class="an-chart" id="an-sep"></div>

        <h2 class="section-h">Precedents cited</h2>
        <p class="an-note">Earlier Supreme Court decisions that a decision cites, in any of its opinions (median per decision). Plotted when at least ${cover}% of a Term's decisions are matched in the citation data.</p>
        <div class="an-chart" id="an-cites"></div>

        <h2 class="section-h">Cited by later decisions</h2>
        <p class="an-note">Later Supreme Court decisions that cite a decision (median per decision; one-line orders left out). Recent decisions have had less time to be cited, so the line falls toward the present for that reason alone.</p>
        <div class="an-chart" id="an-citedby"></div>

        <details class="an-table-wrap"><summary>Numbers by Term</summary>${termTable(terms)}</details>

        <h2 class="section-h" id="an-justices">By justice</h2>
        <p class="an-note">Lengths and citation counts are for the decisions each justice wrote for the Court, so they include any concurrences and dissents in those decisions; the “no justice wrote separately” measure leaves those out. Concurrences and dissents are every one the justice wrote. Each bar opens the justice's page.</p>
        <div class="an-filters an-jfilters">
          <label>Measure <select id="an-m">${Object.entries(JMETRICS).map(([k, m]) => `<option value="${k}" ${k === metric ? 'selected' : ''}>${H.esc(m.label)}</option>`).join('')}</select></label>
          ${JMETRICS[metric].med ? `<label>Justices with at least <select id="an-min">${[10, 25, 50, 100].map(v => `<option value="${v}" ${v === minN ? 'selected' : ''}>${v}</option>`).join('')}</select> measured decisions</label>` : ''}
          <div class="seg" role="group" aria-label="Order"><a href="#" data-sort="time" class="${sort === 'time' ? 'on' : ''}" aria-pressed="${sort === 'time'}">By first Term</a><a href="#" data-sort="value" class="${sort === 'value' ? 'on' : ''}" aria-pressed="${sort === 'value'}">By value</a></div>
        </div>
        <div id="an-jbars"></div>
        <details class="an-table-wrap"><summary>Numbers by justice</summary>${justiceTable(J)}</details>

        <details class="st-method"><summary>How these numbers are worked out</summary>
          <p><b>Decisions counted.</b> Every case the ${'<a href="http://scdb.wustl.edu/" target="_blank" rel="noopener">Supreme Court Database</a>'} (Spaeth et al., 2026 Release 01 and Legacy Release 07) codes as decided with a full opinion: ${H.fmt(tot.n)} decisions, the same set as the Statistics tab. Counts of opinions of the Court, concurrences and dissents are the Statistics tab's own, so the two pages agree. Which justice wrote for the Court in each decision, and whether anyone wrote separately, comes from the vote data behind the justice pages; it names a different writer from the database's tables for ${H.fmt(tot.attDiff)} of ${H.fmt(tot.attributed)} opinions (${num(100 * tot.attDiff / tot.attributed)}%), almost all in the 1800s.</p>
          <p><b>Length.</b> The gap between a decision's first page in the U.S. Reports and the next decision's first page in the same volume, for ${H.fmt(tot.pages)} decisions. Not measured for the last decision in a volume, for a decision followed by more than ${D.gap} pages before the next entry that isn't a full-opinion decision (the orders printed at the back of a volume), or where the decision has no U.S. Reports page yet (recent Terms). Checked against the page breaks of the ${H.fmt(D.val.checked)} opinions in the site's opinion reader that have them: ${H.fmt(D.val.within1)} (${Math.round(100 * D.val.within1 / D.val.checked)}%) agree within one page. Early volumes often print the lawyers' arguments along with the decision, so lengths from the 1800s are not directly comparable with modern ones.</p>
          <p><b>Citations.</b> From the citation graph behind each case page's Precedents panel: the Caselaw Access Project's lists of cases each opinion cites (Harvard Law School Library, public domain), with CourtListener for decisions from October 2019. ${H.fmt(tot.cites)} decisions are matched. Cases cited only in a concurrence or dissent count toward the decision. Coverage of the newest Terms is still incomplete, so their points are left off.</p>
          <p><b>Medians.</b> Every figure is a median, so one very long decision doesn't move a Term or a justice. The band is the first to third quartile. The same per-decision records feed the Term charts and the justice bars, and the build checks that the counts add up both ways before it writes the data.</p>
          <p class="an-note">Computed from the Supreme Court Database and citation records listed above.</p>
        </details>
      </div></div>`;

    const lenS = [
      { key: 'all', label: 'All decisions (median)', short: 'All decisions', cls: 'an-s1', get: t => t.pagesMed, band: t => [t.pagesQ1, t.pagesQ3] },
      { key: 'solo', label: 'No justice wrote separately (median)', short: 'No separate opinion', cls: 'an-s2', get: t => t.soloMed }
    ];
    const sepS = [
      { key: 'diss', label: 'Dissents per decision', short: 'Dissents', cls: 'an-s1', get: t => t.n ? t.diss / t.n : null },
      { key: 'conc', label: 'Concurrences per decision', short: 'Concurrences', cls: 'an-s2', get: t => t.n ? t.conc / t.n : null }
    ];
    const head = t => `<b>October Term ${t.term}</b><span class="m">${H.fmt(t.n)} ${t.n === 1 ? 'decision' : 'decisions'}</span>`;
    const charts = [
      ['an-len', lenS, { label: 'Median pages per decision by Term', bandLabel: 'Middle half of decisions', tipOf: t => `${head(t)}<div>All decisions: <b>${pg(t.pagesMed)}</b>${t.pagesQ1 != null ? ` <span class="m">(middle half ${num(t.pagesQ1)}–${num(t.pagesQ3)})</span>` : ''}</div><div>No separate opinion: <b>${pg(t.soloMed)}</b> <span class="m">(${H.fmt(t.soloN)} ${t.soloN === 1 ? 'decision' : 'decisions'})</span></div><div class="m">${H.fmt(t.pagesN)} of ${H.fmt(t.n)} ${t.n === 1 ? 'decision has' : 'decisions have'} a page count</div>` }],
      ['an-sep', sepS, { label: 'Concurrences and dissents written per decision by Term', tipOf: t => `${head(t)}<div>Dissents: <b>${num(sepS[0].get(t), 2)}</b> per decision <span class="m">(${H.fmt(t.diss)})</span></div><div>Concurrences: <b>${num(sepS[1].get(t), 2)}</b> per decision <span class="m">(${H.fmt(t.conc)})</span></div>` }],
      ['an-cites', [{ key: 'c', label: 'Precedents cited (median)', short: 'Precedents cited', cls: 'an-s1', get: t => t.citesMed }], { label: 'Median Supreme Court precedents cited per decision by Term', tipOf: t => `${head(t)}<div>Median precedents cited: <b>${num(t.citesMed)}</b></div><div class="m">${H.fmt(t.citesN)} of ${H.fmt(t.n)} decisions matched</div>` }],
      ['an-citedby', [{ key: 'b', label: 'Later decisions citing (median)', short: 'Later citing', cls: 'an-s1', get: t => t.citedByMed }], { label: 'Median later Supreme Court decisions citing each decision by Term', tipOf: t => `${head(t)}<div>Median later decisions citing: <b>${num(t.citedByMed)}</b></div><div class="m">${H.fmt(t.citedByN)} of ${H.fmt(t.n)} decisions matched</div>` }]
    ];
    const draw = () => { for (const [id, s, o] of charts) { const el = document.getElementById(id); if (el) lineChart(el, terms, s, o); } };
    draw();
    const ro = new ResizeObserver(() => { clearTimeout(ro.t); ro.t = setTimeout(() => { if (!document.getElementById('an-len')) { ro.disconnect(); return; } draw(); }, 120); });
    ro.observe(app.querySelector('.an-page'));

    // justice bars
    const M = JMETRICS[metric];
    let js = J.filter(j => j[metric] != null && (M.med ? j[M.n] >= minN : j[metric] > 0));
    js = sort === 'value' ? js.sort((a, b) => b[metric] - a[metric] || a.firstTerm - b.firstTerm) : js.sort((a, b) => a.firstTerm - b.firstTerm);
    const max = niceMax(Math.max(1, ...js.map(j => j[metric])));
    const tipJ = j => `<b>${H.esc(j.name)}</b><span class="m">Terms ${j.firstTerm}–${j.lastTerm}</span><div>${H.esc(M.label)}: <b>${num(j[metric])}</b>${M.med ? ` <span class="m">(${H.fmt(j[M.n])} decisions)</span>` : ''}</div><div class="m">${H.fmt(j.majOpinions)} opinions of the Court · ${H.fmt(j.conc)} concurrences · ${H.fmt(j.diss)} dissents</div>`;
    document.getElementById('an-jbars').innerHTML = js.length ? `<div class="an-bars an-chart" role="list">${js.map(j => `<a class="an-bar" role="listitem" href="#/justice/${H.esc(j.slug)}" data-tip="${H.esc(tipJ(j))}" aria-label="${H.esc(`${j.name}: ${num(j[metric])} ${M.unit}`)}">
        <span class="an-bl">${H.esc(j.name)} <span class="m">${j.firstTerm}–${j.lastTerm}</span></span><span class="an-bt"><i style="width:${Math.max(0.5, 100 * j[metric] / max).toFixed(1)}%"></i></span><span class="an-bv">${num(j[metric])}</span></a>`).join('')}<div class="an-tip" role="tooltip" hidden></div></div>
      <p class="an-note">${js.length} justices shown${M.med ? `, each with at least ${minN} measured decisions` : ''}.</p>` : '<p class="an-empty">No justice meets this minimum.</p>';
    const bw = document.querySelector('#an-jbars .an-bars');
    if (bw) {
      const tip = bw.querySelector('.an-tip');
      const show = (a, e) => { tip.innerHTML = a.dataset.tip; tip.hidden = false; const r = a.getBoundingClientRect(); place(tip, bw, e && e.clientX != null ? e.clientX : r.left + r.width / 2, e && e.clientY != null ? e.clientY : r.top + r.height / 2); };
      bw.addEventListener('pointermove', e => { const a = e.target.closest('.an-bar'); if (a && e.pointerType === 'mouse') show(a, e); });
      bw.addEventListener('pointerleave', () => { tip.hidden = true; });
      bw.addEventListener('focusin', e => { const a = e.target.closest('.an-bar'); if (a) show(a); });
      bw.addEventListener('focusout', () => { tip.hidden = true; });
      bw._anHide = () => { tip.hidden = true; };
    }

    app.querySelectorAll('[data-from]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); go({ from: a.dataset.from === 'all' ? '' : a.dataset.from }); }));
    app.querySelectorAll('[data-sort]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); go({ sort: a.dataset.sort === 'time' ? '' : a.dataset.sort }); }));
    const ms = document.getElementById('an-m'); if (ms) ms.addEventListener('change', () => go({ m: ms.value === 'pagesMed' ? '' : ms.value }));
    const mn = document.getElementById('an-min'); if (mn) mn.addEventListener('change', () => go({ min: +mn.value === 25 ? '' : mn.value }));
    if (params.get('m') || params.get('min') || params.get('sort')) requestAnimationFrame(() => { const h = document.getElementById('an-justices'); if (h && h.scrollIntoView) h.scrollIntoView(); });
  }

  function termTable(terms) {
    return `<div class="st-scroll"><table class="st-table st-num an-ttable"><thead><tr><th>Term</th><th>Decisions</th><th>Median pages</th><th>Middle half</th><th>Measured</th><th>No separate opinion: median pages</th><th>Median precedents cited</th><th>Matched</th><th>Median later citing</th><th>Concurrences</th><th>Dissents</th></tr></thead><tbody>
      ${terms.slice().reverse().map(t => `<tr><td><a href="${H.hashFor('stats', { t: t.term })}">${t.term}</a></td><td>${H.fmt(t.n)}</td><td>${num(t.pagesMed)}</td><td>${t.pagesQ1 != null ? num(t.pagesQ1) + '–' + num(t.pagesQ3) : '—'}</td><td>${H.fmt(t.pagesN)}</td><td>${num(t.soloMed)}${t.soloMed != null ? ` <span class="m">(${t.soloN})</span>` : ''}</td><td>${num(t.citesMed)}</td><td>${H.fmt(t.citesN)}</td><td>${num(t.citedByMed)}</td><td>${H.fmt(t.conc)}</td><td>${H.fmt(t.diss)}</td></tr>`).join('')}
    </tbody></table></div>`;
  }
  function justiceTable(J) {
    return `<div class="st-scroll"><table class="st-table st-num an-jtable"><thead><tr><th>Justice</th><th>Terms</th><th>Opinions of the Court</th><th>Median pages</th><th>No separate opinion: median pages</th><th>Median precedents cited</th><th>Median later citing</th><th>Concurrences</th><th>Dissents</th></tr></thead><tbody>
      ${J.map(j => `<tr><td><a href="#/justice/${H.esc(j.slug)}">${H.esc(j.name)}</a></td><td>${j.firstTerm}–${j.lastTerm}</td><td>${H.fmt(j.majOpinions)}</td><td>${num(j.pagesMed)} <span class="m">(${j.pagesN})</span></td><td>${num(j.soloMed)} <span class="m">(${j.soloN})</span></td><td>${num(j.citesMed)} <span class="m">(${j.citesN})</span></td><td>${num(j.citedByMed)} <span class="m">(${j.citedByN})</span></td><td>${H.fmt(j.conc)}</td><td>${H.fmt(j.diss)}</td></tr>`).join('')}
    </tbody></table></div><p class="an-note">Numbers in brackets: decisions with that measure.</p>`;
  }

  window.LexAnalytics = { view };
})();
