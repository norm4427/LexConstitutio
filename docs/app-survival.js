/* Supreme Court > Precedent survival (#/survival): how long Supreme Court decisions stand before the Court overrules,
   repudiates or limits them, as survival curves by Court, subject area and doctrine. Loaded on first use by app.js.
   Data: data/survival.js (scripts/build_survival.py), computed from the overruled list (data/overruled.js) and the
   citator (data/citator/). Kaplan-Meier estimates with right censoring; patterns only, never a verdict on one case.
   Courts of appeals (?court=ca): data/survival-circuits.js (scripts/build_survival_circuits.py), from the circuit citator's
   history notes ("overruled by", "abrogated by"), a court's own words overruling its precedent, and AI-checked limiting
   sentences; published decisions since 2010, in years to two decimals.
   URL: #/survival?court=ca&end=o|od|odl&by=court|area|doc (ca: court|period|clause)&g=<group keys, comma-separated> */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, hashFor } = C;
  const SC = {
    key: 'sc', data: ['survival', 'SURVIVAL'],
    ENDS: [['o', 'Overruled'], ['od', 'Overruled or repudiated'], ['odl', 'Overruled, repudiated or limited']],
    BYS: [['court', 'Court'], ['area', 'Subject area'], ['doc', 'Doctrine']],
    KIND: { r: 'Overruled', p: 'Overruled in part', d: 'Repudiated', l: 'Limited' },
    KIND_IN: { o: 'rp', od: 'rpd', odl: 'rpdl' },
  };
  const CA = {
    key: 'ca', data: ['survival-circuits', 'SURVIVAL_CA'],
    ENDS: [['o', 'Overruled or abrogated'], ['od', 'Overruled, disapproved or superseded'], ['odl', 'Overruled, superseded or limited']],
    BYS: [['court', 'Circuit'], ['period', 'Years decided'], ['clause', 'Constitutional provision']],
    KIND: { r: 'Overruled or abrogated', p: 'Overruled or abrogated in part or on other grounds', d: 'Disapproved', s: 'Superseded by statute or rule', l: 'Possibly limited' },
    KIND_IN: { o: 'rp', od: 'rpds', odl: 'rpdsl' },
  };
  const { ENDS, BYS, KIND, KIND_IN } = SC;
  const CIRCUITS = { ca1: 'First Circuit', ca2: 'Second Circuit', ca3: 'Third Circuit', ca4: 'Fourth Circuit', ca5: 'Fifth Circuit',
    ca6: 'Sixth Circuit', ca7: 'Seventh Circuit', ca8: 'Eighth Circuit', ca9: 'Ninth Circuit', ca10: 'Tenth Circuit',
    ca11: 'Eleventh Circuit', cadc: 'D.C. Circuit', cafc: 'Federal Circuit' };
  const WHO = [['sc', 'The Supreme Court', 'abrogated it, or a court of appeals says its decision did'],
    ['enbanc', 'The same circuit, en banc', 'the note says en banc, or the decision lists six or more judges'],
    ['same', 'The same circuit, not marked en banc', 'usually a panel recognizing an intervening Supreme Court or en banc decision; the Seventh Circuit lets a panel overrule after circulating the opinion to the whole court (Circuit Rule 40(e)); some are en banc decisions the data doesn’t mark'],
    ['other', 'Another circuit', 'in law one circuit cannot overrule another; these are likely misreadings'],
    ['none', 'Not named', 'the note names no decision the site can place, or a statute or rule did it']];
  const WHO_SHORT = { sc: 'by the Supreme Court', enbanc: 'en banc', same: 'by the same circuit', other: 'by another circuit', none: '' };
  const COLORS = ['sv-c0', 'sv-c1', 'sv-c2', 'sv-c3'];
  const MAXSEL = 4, MIN_EV = 3, LIST_N = 60;
  const ai = '<span class="sv-ai" title="Read by the site’s citator and confirmed twice by a local AI model; not reviewed by a person">AI-checked</span>';

  // basis points (hundredths of a percent) to a percentage
  const pc = bp => bp == null ? '—' : (bp / 100).toFixed(bp < 100 ? 2 : 1) + '%';

  function groupName(S, key) {
    const [kind, id] = [key.slice(0, key.indexOf(':')), key.slice(key.indexOf(':') + 1)];
    if (key === 'all') return 'All decisions';
    if (kind === 'court') { const c = S.courts.find(x => x[0] === id); return `${id} Court` + (c ? ` (${c[1]}–${c[2] + 1})` : ''); }
    if (kind === 'area') return S.areas[id] || 'Area ' + id;
    if (kind === 'doc') { const d = S.docs.find(x => x[0] === id); return d ? d[1] : id; }
    return key;
  }
  function groupsFor(S, by) {
    if (by === 'court') return S.courts.map(c => 'court:' + c[0]).filter(k => S.g[k]);
    if (by === 'area') return Object.keys(S.areas).map(a => 'area:' + a).filter(k => S.g[k]);
    return S.docs.map(d => 'doc:' + d[0]).filter(k => S.g[k]);
  }
  // the groups to draw when the reader hasn't picked any: the ones with the most events
  function defaults(S, by, end) {
    return groupsFor(S, by).filter(k => S.g[k][end].k).sort((a, b) => S.g[b][end].e - S.g[a][end].e).slice(0, 3);
  }

  function view(params) {
    if (params.get('court') === 'ca') C.withData([CA.data], S => renderCA(S, params));
    else C.withData([SC.data], S => render(S, params));
  }
  const courtPick = court => `<div><span class="sv-lab">Court</span><div class="seg" role="group" aria-label="Which courts">${[['sc', 'Supreme Court'], ['ca', 'Courts of appeals']].map(([k, l]) => `<a href="${hashFor('survival', { court: k === 'sc' ? undefined : k })}" class="${k === court ? 'on' : ''}" aria-pressed="${k === court}">${l}</a>`).join('')}</div></div>`;

  function render(S, params) {
    const end = ENDS.some(e => e[0] === params.get('end')) ? params.get('end') : 'o';
    const by = BYS.some(b => b[0] === params.get('by')) ? params.get('by') : 'court';
    const keys = groupsFor(S, by);
    let sel = (params.get('g') || '').split(',').filter(k => keys.includes(k)).slice(0, MAXSEL);
    if (!params.has('g')) sel = defaults(S, by, end);
    const href = o => hashFor('survival', { end: end === 'o' ? undefined : end, by: by === 'court' ? undefined : by, g: sel.length ? sel.join(',') : undefined, ...o });
    const toggle = k => { const s = sel.includes(k) ? sel.filter(x => x !== k) : [...sel, k].slice(-MAXSEL); return href({ g: s.join(',') || '' }); };
    const A = S.g.all[end];
    const m = t => A.m.find(x => x[0] === t);
    const endLab = ENDS.find(e => e[0] === end)[1].toLowerCase();

    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Precedent survival</span></div>
        <h1>Precedent survival</h1>
        <p>How long Supreme Court decisions stand before the Court overrules them. Of ${fmt(A.n)} decisions since 1791, ${fmt(A.e)} were later ${esc(endLab)}; by this estimate about ${pc(m(25)[1])} of decisions meet that end within 25 years and ${pc(m(100)[1])} within 100. Among the ones that did, half had stood ${A.q ? A.q[1] : '—'} years or fewer.</p>
        <p class="sv-caveat">These are patterns across many decisions. They say nothing about whether any one decision is still good law: for that, see its page and <a href="#/overruled">Overruled precedents</a>.</p>
        ${C.scotusTabs ? C.scotusTabs('survival') : ''}</div>
      <section class="section sv-wrap">
        <div class="sv-controls">
          ${courtPick('sc')}
          <div><span class="sv-lab">Count as the end</span><div class="seg" role="group" aria-label="Which later treatment counts">${ENDS.map(([k, l]) => `<a href="${hashFor('survival', { end: k === 'o' ? undefined : k, by: by === 'court' ? undefined : by, g: sel.join(',') || undefined })}" class="${k === end ? 'on' : ''}" aria-pressed="${k === end}">${esc(l)}</a>`).join('')}</div></div>
          <div><span class="sv-lab">Compare by</span><div class="seg" role="group" aria-label="Group the decisions by">${BYS.map(([k, l]) => `<a href="${hashFor('survival', { end: end === 'o' ? undefined : end, by: k === 'court' ? undefined : k })}" class="${k === by ? 'on' : ''}" aria-pressed="${k === by}">${esc(l)}</a>`).join('')}</div></div>
        </div>
        ${end === 'odl' ? `<p class="st-note">“Limited” counts the first later opinion whose sentence about the decision the citator reads as limiting or overruling it. Those readings are ${ai}, and the citator has no record yet for decisions of the ${S.notes.citatorGap.length ? S.notes.citatorGap[0] + '–' + S.notes.citatorGap[S.notes.citatorGap.length - 1] : ''} Terms, so this line is a floor.</p>` : ''}
        ${chart(S, end, sel)}
        <h2 class="st-sub">${esc(BYS.find(b => b[0] === by)[1])}: share ${esc(endLab)} within</h2>
        <p class="st-lead">Tick up to ${MAXSEL} rows to draw them. “Middle half” is the spread of how long the ${esc(endLab)} decisions had stood: a quarter fell sooner, a quarter later. A dash means no decision in the group has yet been followed that long.${by === 'doc' ? ' A case counts in a doctrine when a curated reading list, its Supreme Court Database issue code or a reviewed citation puts it there; AI topic tags alone don’t count.' : ''}</p>
        <div class="st-scroll"><table class="st-table st-num sv-table"><thead><tr><th></th><th>${by === 'court' ? 'Court that decided it' : by === 'area' ? 'Subject area' : 'Doctrine'}</th><th>Decisions</th><th>${esc(ENDS.find(e => e[0] === end)[1])}</th>${A.m.map(x => `<th>${x[0]} years</th>`).join('')}<th>Middle half</th></tr></thead><tbody>
          ${row(S, 'all', end, -1, '')}
          ${keys.map(k => row(S, k, end, sel.indexOf(k), toggle(k))).join('')}
        </tbody></table></div>
        ${list(S, end, sel)}
        <details class="st-method"><summary>How this is worked out</summary>
          <p><b>Survival with censoring.</b> Each decision is followed from the year it was decided until the first later decision that ${esc(endLab === 'overruled' ? 'overruled it' : 'did so')}, or until ${S.end} if none has yet. A decision still standing is not counted as one that never will be overruled: it counts for the years it has stood so far and then drops out (“censored”). The curves are Kaplan-Meier estimates of the share that met the end within each number of years; the shaded band is a 95% interval (Greenwood’s method). The figures are computed, not reviewed by a person.</p>
          <p><b>What counts.</b> Overruled: the site’s list of overruled decisions (Constitution Annotated table, Wikipedia’s list and a later opinion’s own words; see <a href="#/overruled">Overruled precedents</a>), in whole or in part, dated by the first overruling decision. Repudiated: decisions that list or a later opinion describes as repudiated or abandoned without being expressly overruled, dated by the later decision it names${S.notes.repNoYear.length ? ` (${S.notes.repNoYear.map(esc).join(', ')} is left out: no later decision is named)` : ''}. Limited: the first later Supreme Court opinion whose sentence about the decision the citator reads as overruling or limiting language, kept only where a local AI model confirmed it twice (${ai}).</p>
          <p><b>Coverage.</b> ${fmt(S.notes.cases)} decisions from the site’s case index. The overruled list follows the Constitution Annotated through June 2022 (constitutional decisions only) and Wikipedia’s list after that, which also adds statutory overrulings. The citator reads later opinions where their text is on the site (${fmt(S.notes.citatorCases)} decisions have a citator record), so “limited” undercounts, most of all for recent decades. Courts are by the Chief Justice of the Term; subject areas are the Supreme Court Database’s. Small groups swing widely: a curve is drawn only for a group with at least ${MIN_EV} events.</p>
          <p class="attrib">Built ${esc(S.gen || '')} from the site’s overruled list and citator (scripts/build_survival.py). Sources: Congressional Research Service, Constitution Annotated; Wikipedia, List of overruled United States Supreme Court decisions (CC BY-SA 4.0); Supreme Court Database (Spaeth et al.).</p>
        </details>
      </section></div>`;
  }

  function row(S, k, end, si, link) {
    const x = S.g[k][end];
    const box = k === 'all' ? '<span class="sv-key sv-base" aria-hidden="true"></span>'
      : x.k ? `<a class="sv-tick${si >= 0 ? ' on ' + COLORS[si] : ''}" href="${link}" role="checkbox" aria-checked="${si >= 0}" aria-label="Draw ${esc(groupName(S, k))}"></a>`
      : `<span class="sv-tick off" title="Fewer than ${MIN_EV} events: no curve"></span>`;
    return `<tr class="${k === 'all' ? 'tot' : ''}${si >= 0 ? ' sv-on' : ''}"><td>${box}</td><td>${esc(groupName(S, k))}</td><td>${fmt(x.n)}</td><td>${fmt(x.e)}</td>${x.m.map(m => `<td>${pc(m[1])}</td>`).join('')}<td>${x.q ? `${x.q[0]}–${x.q[2]} yrs <span class="m">median ${x.q[1]}</span>` : '—'}</td></tr>`;
  }

  /* The chart: share met the end (%) against years since the decision. All decisions as a dashed line, each picked
     group as a step line over its 95% band. */
  function chart(S, end, sel, o) {
    o = o || {};
    const gname = o.name || (k => groupName(S, k)), mAt = o.mAt || 25;
    const lines = [['all', 'sv-base'], ...sel.filter(k => S.g[k][end].k).map((k, i) => [k, COLORS[sel.indexOf(k)]])];
    const W = 640, H = 300, L = 52, R = 14, T = 14, B = 40;
    const maxT = o.maxT || Math.min(200, Math.max(...lines.map(([k]) => S.g[k][end].t || 0), 50));
    const top = Math.max(...lines.map(([k]) => { const c = S.g[k][end].k.filter(p => p[0] <= maxT); return c.length ? Math.max(...c.map(p => k === 'all' ? p[1] : p[3])) : 0; }), 50);
    const yMax = niceMax(top);
    const X = t => L + (W - L - R) * t / maxT, Y = bp => T + (H - T - B) * (1 - bp / yMax);
    const xt = []; for (let t = 0; t <= maxT; t += o.step || (maxT > 120 ? 25 : 10)) xt.push(t);
    const yt = [0, yMax / 4, yMax / 2, 3 * yMax / 4, yMax];
    const path = k => {
      const g = S.g[k][end], lim = Math.min(g.t, maxT);
      let d = `M${X(0).toFixed(1)},${Y(0).toFixed(1)}`, y = 0;
      for (const p of g.k) { if (p[0] > lim) break; d += `H${X(p[0]).toFixed(1)}V${Y(p[1]).toFixed(1)}`; y = p[1]; }
      d += `H${X(lim).toFixed(1)}`;
      return { d, last: [X(lim), Y(y)] };
    };
    // the 95% band: the upper edge forward, the lower edge back, both as steps (no uncertainty before the first event)
    const band = k => {
      const g = S.g[k][end], lim = Math.min(g.t, maxT), pts = g.k.filter(p => p[0] <= lim);
      if (!pts.length) return '';
      const nx = i => X(i + 1 < pts.length ? pts[i + 1][0] : lim).toFixed(1);
      let d = `M${X(pts[0][0]).toFixed(1)},${Y(pts[0][3]).toFixed(1)}`;
      pts.forEach((p, i) => { d += `H${nx(i)}`; if (i + 1 < pts.length) d += `V${Y(pts[i + 1][3]).toFixed(1)}`; });
      d += `V${Y(pts[pts.length - 1][2]).toFixed(1)}`;
      for (let i = pts.length - 1; i >= 0; i--) { d += `H${X(pts[i][0]).toFixed(1)}`; if (i) d += `V${Y(pts[i - 1][2]).toFixed(1)}`; }
      return d + 'Z';
    };
    const label = lines.map(([k]) => `${gname(k)}: ${pc(S.g[k][end].m.find(m => m[0] === mAt)[1])} within ${mAt} years`).join('; ');
    return `<figure class="sv-chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">
      ${yt.map(v => `<line class="st-grid" x1="${L}" x2="${W - R}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/><text class="sv-tl" x="${L - 6}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${pc(v)}</text>`).join('')}
      ${xt.map(t => `<text class="sv-tl" x="${X(t).toFixed(1)}" y="${H - B + 16}" text-anchor="middle">${t}</text>`).join('')}
      <text class="sv-tl" x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle">Years since the decision</text>
      ${lines.slice(1).map(([k, col]) => `<path class="sv-band ${col}" d="${band(k)}"/>`).join('')}
      ${lines.map(([k, col]) => { const p = path(k); return `<path class="sv-line ${col}" d="${p.d}"><title>${esc(gname(k))}</title></path>`; }).join('')}
    </svg><figcaption class="sv-legend">${lines.map(([k, col]) => `<span><i class="sv-key ${col}"></i>${esc(gname(k))}</span>`).join('')}${lines.length > 1 ? '<span class="st-note">Shaded: 95% interval</span>' : ''}</figcaption></figure>`;
  }
  function niceMax(bp) {
    for (const s of [20, 40, 100, 200, 400, 1000, 2000, 4000, 10000]) if (bp <= s) return s;
    return 10000;
  }

  /* The decisions behind the picked groups (or behind all of them), longest-standing first. */
  function list(S, end, sel) {
    const kinds = KIND_IN[end];
    const inSel = e => !sel.length || sel.some(k => {
      const [kind, id] = [k.slice(0, k.indexOf(':')), k.slice(k.indexOf(':') + 1)];
      return kind === 'court' ? e[4] === id : kind === 'area' ? String(e[5]) === id : e[6].includes(id);
    });
    const rows = [];
    for (const e of S.ev) {
      if (!inSel(e)) continue;
      let best = null;
      for (const [k, v] of Object.entries(e[7])) if (kinds.includes(k) && (!best || v[0] < best[1][0])) best = [k, v];
      if (best) rows.push([e, best[0], best[1]]);
    }
    rows.sort((a, b) => (b[2][0] - b[0][3]) - (a[2][0] - a[0][3]) || a[0][3] - b[0][3]);
    if (!rows.length) return '';
    const later = v => {
      if (v[1]) { const b = S.by[v[1]] || ['', '']; return `<a href="#/case/${esc(v[1])}">${esc(b[0] || v[1])}</a>`; }
      return v[2] ? esc(v[2]) : '';
    };
    const li = ([e, k, v]) => `<li><span class="sv-yrs" title="Years it stood">${v[0] - e[3]}</span><div><a class="t" href="#/case/${esc(e[0])}">${esc(e[1])}</a> <span class="m">${esc(e[2] || '')} (${e[3]})</span>
      <div class="m"><span class="sv-kind sv-k-${k}">${KIND[k]}</span>${k === 'l' ? ' ' + ai : ''} ${v[0]}${later(v) ? ' by ' + later(v) : ''}</div></div></li>`;
    const names = sel.map(k => esc(groupName(S, k))).join(', ');
    return `<h2 class="st-sub">The decisions${sel.length ? ' in ' + names : ''}, longest-standing first</h2>
      <p class="st-lead">${fmt(rows.length)} ${rows.length === 1 ? 'decision' : 'decisions'}; the number is how many years each stood. “Limited” rows link to the opinion the citator read.</p>
      <ul class="sv-list">${rows.slice(0, LIST_N).map(li).join('')}</ul>
      ${rows.length > LIST_N ? `<details class="sv-more"><summary>Show the other ${fmt(rows.length - LIST_N)}</summary><ul class="sv-list">${rows.slice(LIST_N).map(li).join('')}</ul></details>` : ''}`;
  }


  /* ---------------------------------------------------------------- courts of appeals (?court=ca) */
  const yr1 = x => (Math.round(x * 10) / 10).toFixed(1);
  function caName(S, key) {
    if (key === 'all') return `All published decisions since ${S.from.slice(0, 4)}`;
    const id = key.slice(key.indexOf(':') + 1);
    if (key.startsWith('court:')) return CIRCUITS[id] || id;
    if (key.startsWith('period:')) { const p = S.periods.find(x => x[0] === id); return p ? `Decided ${p[1]}–${p[2]}` : id; }
    if (key.startsWith('clause:')) { const c = S.clauses.find(x => x[0] === id); return c ? c[1] : id; }
    return key;
  }
  function caGroups(S, by) {
    if (by === 'period') return S.periods.map(p => 'period:' + p[0]).filter(k => S.g[k]);
    if (by === 'clause') return S.clauses.map(c => 'clause:' + c[0]).filter(k => S.g[k]);
    return S.courts.map(c => 'court:' + c).filter(k => S.g[k]);
  }
  function caDefaults(S, by, end) {
    return caGroups(S, by).filter(k => S.g[k][end].k).sort((a, b) => S.g[b][end].e - S.g[a][end].e).slice(0, 3);
  }

  function renderCA(S, params) {
    const end = CA.ENDS.some(e => e[0] === params.get('end')) ? params.get('end') : 'o';
    const by = CA.BYS.some(b => b[0] === params.get('by')) ? params.get('by') : 'court';
    const keys = caGroups(S, by);
    let sel = (params.get('g') || '').split(',').filter(k => keys.includes(k)).slice(0, MAXSEL);
    if (!params.has('g')) sel = caDefaults(S, by, end);
    const href = o => hashFor('survival', { court: 'ca', end: end === 'o' ? undefined : end, by: by === 'court' ? undefined : by, g: sel.length ? sel.join(',') : undefined, ...o });
    const toggle = k => { const s = sel.includes(k) ? sel.filter(x => x !== k) : [...sel, k].slice(-MAXSEL); return href({ g: s.join(',') || '' }); };
    const A = S.g.all[end];
    const m = t => A.m.find(x => x[0] === t);
    const endLab = CA.ENDS.find(e => e[0] === end)[1].toLowerCase();
    const maxT = Math.ceil(Math.max(...[['all'], ...sel.map(k => [k])].map(([k]) => S.g[k][end].t || 0), 1));
    const W = S.who[end], wn = Object.values(W).reduce((a, b) => a + b, 0), D = S.dated[end];
    const fmtDate = d => { const x = new Date(d + 'T00:00:00Z'); return isNaN(x) ? d : x.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }); };

    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/circuits">Courts of appeals</a><span>/</span><span>Precedent survival</span></div>
        ${C.courtSwitch ? C.courtSwitch('casurvival') : ''}<h1>Precedent survival: courts of appeals</h1>
        <p class="asof" data-asof="ccit">Later opinions read through ${esc(fmtDate(S.end))}</p>
        <p>How long published decisions of the federal courts of appeals stand before they are overruled or abrogated, by the Supreme Court or by their own circuit. Of ${fmt(A.n)} published decisions since ${S.from.slice(0, 4)}, ${fmt(A.e)} were later ${esc(endLab)} as far as later opinions on the site show; by this estimate about ${pc(m(5)[1])} meet that end within 5 years and ${pc(m(10)[1])} within 10. Among the ones that did, half had stood ${A.q ? yr1(A.q[1]) : '—'} years or fewer.</p>
        <p class="sv-caveat">These are patterns across many decisions. They say nothing about whether any one decision is still good law: for that, see the decision’s own page and its good-law status.</p></div>
      <section class="section sv-wrap">
        <div class="sv-controls">
          ${courtPick('ca')}
          <div><span class="sv-lab">Count as the end</span><div class="seg" role="group" aria-label="Which later treatment counts">${CA.ENDS.map(([k, l]) => `<a href="${hashFor('survival', { court: 'ca', end: k === 'o' ? undefined : k, by: by === 'court' ? undefined : by, g: sel.join(',') || undefined })}" class="${k === end ? 'on' : ''}" aria-pressed="${k === end}">${esc(l)}</a>`).join('')}</div></div>
          <div><span class="sv-lab">Compare by</span><div class="seg" role="group" aria-label="Group the decisions by">${CA.BYS.map(([k, l]) => `<a href="${hashFor('survival', { court: 'ca', end: end === 'o' ? undefined : end, by: k === 'court' ? undefined : k })}" class="${k === by ? 'on' : ''}" aria-pressed="${k === by}">${esc(l)}</a>`).join('')}</div></div>
        </div>
        ${end === 'odl' ? `<p class="st-note">“Possibly limited” counts the first later opinion of the same circuit whose sentence about the decision the citator reads as overruling or limiting language. Those readings are ${ai}, so this line is a floor.</p>` : ''}
        ${chart(S, end, sel, { name: k => caName(S, k), maxT: Math.max(maxT, 5), step: maxT > 20 ? 5 : 2, mAt: 10 })}
        <h2 class="st-sub">Who did it</h2>
        <p class="st-lead">The first ${esc(endLab)} event of each of the ${fmt(wn)} decisions, by the court the citing opinion names.</p>
        <ul class="sv-whol">${WHO.filter(([k]) => W[k]).map(([k, l, note]) => `<li><b>${esc(l)}</b> <span class="sv-n">${fmt(W[k])}</span> <span class="m">(${wn ? (100 * W[k] / wn).toFixed(0) : 0}%) · ${esc(note)}</span></li>`).join('')}</ul>
        <h2 class="st-sub">${esc(CA.BYS.find(b => b[0] === by)[1])}: share ${esc(endLab)} within</h2>
        <p class="st-lead">Tick up to ${MAXSEL} rows to draw them. “Middle half” is the spread of how long the ${esc(endLab)} decisions had stood: a quarter fell sooner, a quarter later. A dash means no decision in the group has yet been followed that long.${by === 'clause' ? ' A decision counts under a provision when the site’s index of the decision tags it with that provision; one decision can count under several.' : ''}</p>
        <div class="st-scroll"><table class="st-table st-num sv-table"><thead><tr><th></th><th>${by === 'court' ? 'Circuit' : by === 'period' ? 'Years decided' : 'Constitutional provision'}</th><th>Decisions</th><th>${esc(CA.ENDS.find(e => e[0] === end)[1])}</th>${A.m.map(x => `<th>${x[0]} ${x[0] === 1 ? 'year' : 'years'}</th>`).join('')}<th>Middle half</th></tr></thead><tbody>
          ${caRow(S, 'all', end, -1, '')}
          ${keys.map(k => caRow(S, k, end, sel.indexOf(k), toggle(k))).join('')}
        </tbody></table></div>
        ${caList(S, end, sel, fmtDate)}
        <details class="st-method"><summary>How this is worked out</summary>
          <p><b>Survival with censoring.</b> Each published decision is followed from the day it was decided until the first later decision that ${esc(end === 'o' ? 'overruled or abrogated it' : 'did so')}, or until ${esc(fmtDate(S.end))}, the latest decision the circuit citator has read, if none has yet. A decision still standing counts for the time it has stood so far and then drops out (“censored”). The curves are Kaplan-Meier estimates of the share that met the end within each number of years; the shaded band is a 95% interval (Greenwood’s method). The figures are computed, not reviewed by a person.</p>
          <p><b>What counts as overruled.</b> A later court of appeals opinion on the site cites the decision with subsequent history (“…, overruled by”, “abrogated on other grounds by”), or a court of the same circuit says in its own words that it overrules the decision. In part and “on other grounds” count, as they do in the citator. Who did it is read from the note: the Supreme Court (abrogation by an intervening decision), the same circuit en banc, the same circuit otherwise (most often a panel recognizing that an intervening Supreme Court or en banc decision abrogated the precedent; a panel can’t overrule circuit precedent on its own, except that the Seventh Circuit lets one do so after circulating the opinion to the whole court), or not named. <b>Not counted:</b> the Supreme Court reversing or vacating the same case (also when a later note calls that review “abrogated by”), history that only says the case was reversed, vacated (including for rehearing en banc) or affirmed, and a decision replaced within its own appeal (a panel opinion superseded by the en banc opinion in the same case): those end one appeal, not a precedent. Disapproved and superseded by statute or rule (only when the note names a statute, rule, regulation, guideline or amendment) count in the second line; “Possibly limited” (${ai}) in the third, only from the same circuit.</p>
          <p><b>Dates.</b> Of the ${fmt(D.n + D.y + D.b + D.u)} ${esc(endLab)} events, ${fmt(D.n)} are dated by the decision the note names (a court of appeals decision on the site, or a Supreme Court decision by its U.S. Reports cite), ${fmt(D.y)} only by the year the note gives (an S. Ct. volume or a year in parentheses; counted from July 1 of that year), ${fmt(D.b)} by the decision the citator resolved, and ${fmt(D.u)} only by the date of the later opinion that reports them, an upper bound: the overruling came on or before it, so for those the estimates run a little late.</p>
          <p><b>Coverage.</b> ${fmt(S.notes.cases)} published decisions (F.3d and F.4th; unpublished decisions are not precedent and are left out), ${fmt(S.notes.records)} of them with a citator record. The site holds the courts of appeals’ decisions from ${S.from.slice(0, 4)} on; its ${fmt(S.notes.pre)} earlier decisions are ones the Supreme Court reviewed, a sample that says nothing about precedent in general, so they are left out. The citator reads only later opinions whose text is on the site and only a citation that carries the history at the top level of its sentence, so an overruling no later opinion on the site mentions is missed: every line here is a floor. Small groups swing widely: a curve is drawn only for a group with at least ${MIN_EV} events, and follow-up is at most ${yr1(S.g.all[end].t || 0)} years.</p>
          <p class="attrib">Built ${esc(S.gen || '')} from the site’s circuit citator (scripts/build_survival_circuits.py, from scripts/build_circuit_citator.py). Opinions of the federal courts are public domain.</p>
        </details>
      </section></div>`;
  }

  function caRow(S, k, end, si, link) {
    const x = S.g[k][end], name = caName(S, k);
    const box = k === 'all' ? '<span class="sv-key sv-base" aria-hidden="true"></span>'
      : x.k ? `<a class="sv-tick${si >= 0 ? ' on ' + COLORS[si] : ''}" href="${link}" role="checkbox" aria-checked="${si >= 0}" aria-label="Draw ${esc(name)}"></a>`
      : `<span class="sv-tick off" title="Fewer than ${MIN_EV} events: no curve"></span>`;
    return `<tr class="${k === 'all' ? 'tot' : ''}${si >= 0 ? ' sv-on' : ''}"><td>${box}</td><td>${esc(name)}</td><td>${fmt(x.n)}</td><td>${fmt(x.e)}</td>${x.m.map(m => `<td>${pc(m[1])}</td>`).join('')}<td>${x.q ? `${yr1(x.q[0])}–${yr1(x.q[2])} yrs <span class="m">median ${yr1(x.q[1])}</span>` : '—'}</td></tr>`;
  }

  const caHref = (S, ref) => {
    const b = S.by[ref];
    if (!b) return '';
    if (ref[0] === 's') return `#/case/${esc(ref.slice(1))}`;
    return `#/circuit/${esc(b[2])}/${esc(String(b[3]).slice(0, 4))}/${esc(ref.slice(1))}`;
  };
  const caLink = (S, ref) => { const b = S.by[ref]; return b ? `<a href="${caHref(S, ref)}">${esc(b[0] || ref.slice(1))}</a>` : ''; };

  /* The decisions behind the picked groups (or behind all of them), longest-standing first. */
  function caList(S, end, sel, fmtDate) {
    const kinds = CA.KIND_IN[end];
    const span = id => S.periods.find(p => p[0] === id) || ['', '0', '0'];
    const inSel = e => !sel.length || sel.some(k => {
      const id = k.slice(k.indexOf(':') + 1);
      if (k.startsWith('court:')) return e[4] === id;
      if (k.startsWith('period:')) { const p = span(id), y = e[3].slice(0, 4); return y >= p[1] && y <= p[2]; }
      return e[5].includes(id);
    });
    const stood = (e, v) => (new Date(v[0] + 'T00:00:00Z') - new Date(e[3] + 'T00:00:00Z')) / (365.25 * 864e5);
    const rows = [];
    for (const e of S.ev) {
      if (!inSel(e)) continue;
      let best = null;
      for (const [k, v] of Object.entries(e[6])) if (kinds.includes(k) && (!best || v[0] < best[1][0])) best = [k, v];
      if (best) rows.push([e, best[0], best[1], stood(e, best[1])]);
    }
    rows.sort((a, b) => b[3] - a[3] || (a[0][3] < b[0][3] ? -1 : 1));
    if (!rows.length) return '';
    const li = ([e, k, v, t]) => `<li><span class="sv-yrs" title="Years it stood">${yr1(t)}</span><div><a class="t" href="#/circuit/${esc(e[4])}/${esc(e[3].slice(0, 4))}/${esc(e[0])}">${esc(e[1])}</a> <span class="m">${esc(e[2] || '')} (${esc(CIRCUITS[e[4]] || e[4])}, ${esc(fmtDate(e[3]))})</span>
      <div class="m"><span class="sv-kind sv-k-${k === 's' ? 'd' : k}">${CA.KIND[k]}</span>${k === 'l' ? ' ' + ai : ''}${WHO_SHORT[v[1]] && k !== 's' ? ' ' + WHO_SHORT[v[1]] : ''}${v[4] === 'u' ? ' on or before ' + esc(fmtDate(v[0])) : v[4] === 'y' ? ' in ' + esc(v[0].slice(0, 4)) : ', ' + esc(fmtDate(v[0]))}${v[2] && v[2] !== v[3] ? ': ' + caLink(S, v[2]) : ''}${v[3] ? `; ${v[4] === 'u' ? 'reported' : 'noted'} in ${caLink(S, v[3])}` : ''}</div></div></li>`;
    const names = sel.map(k => esc(caName(S, k))).join(', ');
    return `<h2 class="st-sub">The decisions${sel.length ? ' in ' + names : ''}, longest-standing first</h2>
      <p class="st-lead">${fmt(rows.length)} ${rows.length === 1 ? 'decision' : 'decisions'}; the number is how many years each stood. Each row names the later opinion whose citation carries the history, and the decision that did it where the note names one the site has. “On or before” a date means the history note names no decision the site can date.</p>
      <ul class="sv-list">${rows.slice(0, LIST_N).map(li).join('')}</ul>
      ${rows.length > LIST_N ? `<details class="sv-more"><summary>Show the other ${fmt(rows.length - LIST_N)}</summary><ul class="sv-list">${rows.slice(LIST_N).map(li).join('')}</ul></details>` : ''}`;
  }

  window.LexSurvival = { view, _test: { groupName, groupsFor, defaults, chart, list, niceMax, pc, caName, caGroups, caList } };
})();
