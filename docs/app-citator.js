/* Citator-style features for case pages (scripts/build_citator.py, build_issues.py).
   - A treatment flag (red / orange / yellow / green) computed from later Supreme Court majority opinions, with the citing
     sentence quoted verbatim as the reason. It is computed, not editorial, and says so.
   - A "Later decisions citing this case" list, sortable by depth of discussion or date, with each citation's treatment label,
     filters by treatment, depth band, years and words, a grid of citing decisions by court and decade, and a CSV download.
   - "Legal issues" chips from the Supreme Court Database issue codes, linking to #/issue/<code> lists of cases.
   Hooks: app.js calls LexCitator.mountCase() from renderCase and LexCitator.renderIssue() from the #/issue route. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const scripts = {};
  const loadScript = src => scripts[src] || (scripts[src] = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = src; s.onload = () => res(); s.onerror = () => { delete scripts[src]; rej(new Error('load ' + src)); };
    document.body.appendChild(s);
  }));
  const data = (name, glob) => window[glob] ? Promise.resolve(window[glob]) : loadScript(window.lcUrl(`data/${name}.js`)).then(() => window[glob]);
  const LABELS = { o: 'Overruling language', l: 'Limited or superseded', q: 'Questioned', d: 'Distinguished', f: 'Followed or reaffirmed', c: 'Cited' };
  const STATUS = { r: ['red', 'Overruled'], o: ['orange', 'Limited'], y: ['yellow', 'Questioned'], g: ['green', 'Cited positively'] };
  const cap1 = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
  const nameOf = (byId, id) => { const k = byId.get(id); return k ? k.n : ''; };
  const link = (byId, id) => { const k = byId.get(id); return k ? `<a href="#/case/${esc(id)}">${esc(k.n)}</a>` : esc(id); };

  function loadCitator(year) {
    return data('citator-index', 'CITATOR_INDEX').catch(() => []).then(ix => (ix || []).includes(String(year)) ? loadScript(window.lcUrl(`data/citator/${year}.js`)).catch(() => {}) : null)
      .then(() => (window.CITATOR || {}));
  }

  // which opinion of the later decision cites the case: {case id: {citing id: letters}} (scripts/build_citing_parts.py)
  function loadParts(year) {
    return loadScript(window.lcUrl(`data/citator-parts/${year}.js`)).catch(() => {}).then(() => window.CITATOR_PARTS || {});
  }

  function loadCsc(year) {
    return data('csc-index', 'CSC_INDEX').catch(() => null).then(ix => ix && (ix.years || []).includes(String(year)) ? loadScript(window.lcUrl(window.LexCore.bulkUrl(`csc/${year}.js`))).catch(() => {}) : null)
      .then(() => (window.CSC || {}));
  }

  // state decisions citing the case (scripts/build_state_sc_cites.py): how many, then the lists by state once they are opened
  const STS_PARTS = 8;
  const sts = f => loadScript(window.lcUrl(window.LexCore.bulkUrl(`sts/${f}.js`)));
  const loadStsN = year => sts('n' + year).catch(() => {}).then(() => window.STS_N || {});
  const loadSts = (year, id) => sts(`${year}-${[...id].reduce((a, x) => a + x.charCodeAt(0), 0) % STS_PARTS}`).then(() => (window.STS || {})[id] || null);

  function quote(q) { return q ? `<blockquote class="cit-quote">${/^…/.test(q) ? '' : '“'}${esc(q)}${/…$/.test(q) ? '' : '”'}</blockquote>` : ''; }

  // the later decisions a green flag quotes, and all those the flag names
  const leading = rec => (rec.l || []).filter(r => r[3] === 'f' && r[4]).sort((a, b) => b[2] - a[2] || b[1] - a[1]).slice(0, 2);
  const flagIds = rec => rec ? [...(rec.f || []).map(f => f[1]), ...leading(rec).map(r => r[0])] : [];
  function flagHtml(c, rec, byId, O) {
    // earliest overruling first, so the flag names the decision that did it (Plessy: Brown 1954, not Bob Jones 1983)
    const pairs = ((O && O.pairs) || []).filter(p => p.o[0] === c.id).sort((a, b) => (a.y || a.g[3] || 0) - (b.y || b.g[3] || 0));
    let st = rec && rec.s || '', head = '', reasons = '';
    // a green "followed" flag beside a sourced "Repudiated" banner (e.g. Dred Scott) misleads: drop it
    if (st === 'g' && ((O && O.rep) || []).some(r => r.c && r.c[0] === c.id)) st = 'rep';
    const first = rec && rec.f && rec.f[0];
    const cite = (id, y) => `${link(byId, id)} (${esc(y)})`;
    if (st === 'r' && pairs.length) {
      const p = pairs[0];
      head = `${p.p ? 'Overruled in part' : 'Overruled'} by ${p.g[1]} (${p.g[3] || p.y})${pairs.length > 1 ? ` and ${pairs.length - 1} more` : ''}`;
      const q = (rec.l || []).find(r => r[0] === p.g[0] && r[3] === 'o' && r[4]);
      reasons = `<p class="cit-why">${pairs.map(x => `${x.p ? 'In part' : 'In full'}: ${x.g[0] ? `<a href="#/case/${esc(x.g[0])}">${esc(x.g[1])}</a>` : esc(x.g[1])} (${esc(x.g[3] || x.y)})`).join('; ')}. This status comes from the verified overruled-precedents list (<a href="#/overruled">see the list and its sources</a>).</p>` + (q ? `<p class="cit-why-h">The overruling opinion says:</p>${quote(q[4])}` : '');
    } else if (st === 'o' || st === 'y') {
      const lab = { o: 'Possible overruling language in', l: 'Possible limiting treatment in', q: 'Possible criticism in' }[first[0]] || 'Questioned in';
      head = `${lab} ${nameOf(byId, first[1])} (${first[2]})${rec.f.length > 1 ? ` and ${rec.f.length - 1} more` : ''}`;
      reasons = rec.f.map(f => `<p class="cit-why-h">${esc(LABELS[f[0]])} — ${cite(f[1], f[2])}, majority opinion:</p>${quote(f[3])}`).join('');
    } else if (st === 'g') {
      head = `Followed or reaffirmed in ${fmt(rec.p)} later decision${rec.p === 1 ? '' : 's'}`;
      reasons = leading(rec).map(r => `<p class="cit-why-h">${cite(r[0], r[1])}, majority opinion:</p>${quote(r[4])}`).join('');
    } else if (st === 'rep') {
      head = 'Later treatment (see the Repudiated note above)';
      st = 'n';
    } else if (rec && rec.n) {
      head = 'No treatment signal found';
      st = 'n';
    } else return '';
    const depth = rec && rec.dp ? `<span class="cit-depth" title="Later decisions that mention this case in four or more sentences">Discussed in depth in ${fmt(rec.dp)} later decision${rec.dp === 1 ? '' : 's'}</span>` : '';
    const col = (STATUS[st] || ['gray'])[0];
    return `<div class="cit-flagwrap"><button type="button" class="cit-flag cit-${col}" aria-expanded="false" title="Automated citator signal from later Supreme Court opinions. Click for the passage behind it."><i></i>${esc(head)}<span class="cit-i" aria-hidden="true">?</span></button>${depth}
      <div class="cit-pop" hidden>${reasons || ''}<p class="cit-note"><b>Automated citator signal.</b> This flag is generated by scanning available majority opinions (1791–2025) for treatment terms (such as overruled, limited, questioned, followed, or reaffirmed) near a citation to this case, then checked by an AI model, which can misread a sentence: orange and yellow flags are marked “possible,” so read the quoted passage before relying on one. Red indicates a verified overruling. Green indicates a later majority cited the case positively, not that it remains wholly good law. We withhold automated labels when we locate the citation only in separate opinions. We can miss citations or misidentify the speaker, especially where text is incomplete. This is a research aid, not a substitute for KeyCite or Shepard’s.${asOf('citator-flags') ? ` Flags last rebuilt ${esc(asOf('citator-flags'))}.` : ''}</p></div></div>`;
  }

  // depth bands of a citing decision, by the sentences that mention the case (Westlaw's depth bars, Shepard's depth filter)
  const BANDS = [['x', 'In depth', '4 or more sentences', r => r[2] >= 4], ['d', 'Discussed', '2 or 3 sentences', r => r[2] >= 2 && r[2] < 4], ['m', 'Mentioned', '1 sentence', r => r[2] < 2]];
  // treatment groups for the filter: negative (overruling, limiting, questioning language), distinguished, followed, cited
  const TGROUPS = [['neg', 'Negative', r => 'olq'.includes(r[3])], ['d', 'Distinguished', r => r[3] === 'd'], ['f', 'Followed', r => r[3] === 'f'], ['c', 'Cited', r => r[3] === 'c']];
  // where the citation is, for Supreme Court decisions: letters m, c, d, x (partly concurring, partly dissenting); '' when not known
  const PARTS = [['m', 'Opinion of the Court', 'The opinion of the Court or a plurality cites it'], ['c', 'Concurrence', 'A concurring opinion cites it'], ['d', 'Dissent', 'A dissenting opinion cites it'], ['u', 'Unknown', 'The opinion containing the citation could not be identified']];
  const inPart = (r, k) => { const v = r[8] || ''; return k === 'u' ? !v : v.includes(k) || (k !== 'm' && v.includes('x')); };
  const partLabel = r => { const v = r[8] || ''; if (!v) return r[9] === 'scotus' && r[3] !== 'c' ? 'Opinion unknown' : ''; return v.includes('m') ? '' : v === 'c' ? 'In a concurrence only' : v === 'd' ? 'In a dissent only' : 'In separate opinions only'; };
  const fold = t => String(t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

  // st: { sort, tr: Set of treatment groups, band: Set of depth bands, from, to, q }
  function filterRows(rows, byId, st) {
    const words = fold(st.q).split(/\s+/).filter(Boolean);
    return rows.filter(r => {
      if (st.tr.size && !TGROUPS.some(([k, , f]) => st.tr.has(k) && f(r))) return false;
      if (st.band.size && !BANDS.some(([k, , , f]) => st.band.has(k) && f(r))) return false;
      if (st.part && st.part.size && !PARTS.some(([k]) => st.part.has(k) && inPart(r, k))) return false;
      if (st.court && r[9] !== st.court) return false;
      if (st.from && r[1] < st.from) return false;
      if (st.to && r[1] > st.to) return false;
      if (words.length) { const hay = fold(r[5] + ' ' + (r[4] || '')); if (!words.every(w => hay.includes(w))) return false; }
      return true;
    });
  }

  // unified rows: [key, year, depth, label, passage, name, cite line, href, parts, court]
  function scRows(rec, byId, P) {
    return ((rec && rec.l) || []).filter(r => byId.has(r[0])).map(r => { const k = byId.get(r[0]); return [r[0], r[1], r[2], r[3], r[4], k.n, `${k.cit || ''}${r[1] ? ` (${r[1]})` : ''}`, `#/case/${r[0]}`, (P && P[r[0]]) || '', 'scotus']; });
  }
  function caRows(cr) {
    return ((cr && cr.l) || []).map(r => [r[0] + '/' + r[2], r[1], r[3], r[4], r[5], r[6], `${r[7] ? r[7] + ' ' : ''}(${CIRCUIT_NAMES[r[0]] || r[0]} ${r[1]})`, `#/circuit/${r[0]}/${r[1]}/${r[2]}`, '', r[0]]);
  }
  const CA_LABELS = Object.assign({}, LABELS, { f: 'Followed or applied', q: 'Possibly questioned (AI-checked)', l: 'Possibly limited (AI-checked)' });

  // what the list covers and when it was last rebuilt (data/asof.js); a missing label is not a clean bill of health
  const asOf = k => { const a = (window.AS_OF || {})[k]; return a && a.d ? new Date(a.d + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : ''; };
  function coverNote(ca) {
    const d = asOf(ca ? 'csc-index' : 'citator-flags');
    return `<p class="cit-cover"><b>Coverage${d ? ` (checked ${esc(d)})` : ''}.</b> ${ca
      ? 'Published court of appeals opinions on this site that cite this case'
      : 'Available Supreme Court opinions, including separate opinions. The Court filter includes pluralities. We look for treatment in the opinion of the Court'}. State decisions are listed without labels; district courts and later statutes are not read, so no label or flag does not mean the case is still good law.</p>`;
  }
  const scopeSeg = (on, n, nSc, nCa, nSt) => nCa || nSt ? `<div class="seg cit-scope" role="group" aria-label="Citing court"><button type="button" data-scope="sc" class="${on === 'sc' ? 'on' : ''}"${nSc ? '' : ' disabled'}>Supreme Court <small>${fmt(n)}</small></button><button type="button" data-scope="ca" class="${on === 'ca' ? 'on' : ''}"${nCa ? '' : ' disabled'}>Courts of appeals <small>${fmt(nCa)}</small></button>${nSt ? `<button type="button" data-scope="st" class="${on === 'st' ? 'on' : ''}">State courts <small>${fmt(nSt)}</small></button>` : ''}</div>` : '';
  // state decisions: [court, year, id, name, cite, later decisions of its court citing it] of X = [n, {state: [n, {decade: n}, rows]}]
  function stateRows(X, st) {
    const words = fold(st.q).split(/\s+/).filter(Boolean);
    return (st.court ? (X[1][st.court] || [0, 0, []])[2] : Object.values(X[1]).flatMap(v => v[2]))
      .filter(r => (!st.from || r[1] >= st.from) && (!st.to || r[1] <= st.to) && words.every(w => fold(r[3]).includes(w)))
      .sort(st.sort === 'date' ? (a, b) => b[1] - a[1] || b[5] - a[5] : st.sort === 'old' ? (a, b) => a[1] - b[1] || b[5] - a[5] : (a, b) => (b[6] || 0) - (a[6] || 0) || b[5] - a[5] || b[1] - a[1]);   // r[6]: how leading it is under a clause
  }
  const where = L => { const n = L.filter(x => x !== 'District of Columbia').length, dc = n < L.length;
    return L.length === 1 ? `${L[0] === 'District of Columbia' ? 'the ' : ''}${esc(L[0])} courts` : `the courts of ${n === 1 ? 'one state' : `${n} states`}${dc ? ' and D.C.' : ''}`; };
  function stateHtml(rec, cr, byId, st) {
    return `<h4>Later decisions citing this case</h4>${scopeSeg('st', rec ? rec.n : 0, scRows(rec, byId).length, cr ? cr.n : 0, st.nSt)}${stateBody(st, n => `cite${n === 1 ? 's' : ''} this case`, 'A citation does not tell whether the state court followed or distinguished the case.')}`;
  }
  // the list itself, with its filters: also on the clause pages (app-clause-hub.js). st: { X, sort, court (a state), from, to, q, view, all }
  function stateBody(st, verb, note) {
    const X = st.X;
    if (!X) return `<p class="muted-line" role="status">${X === null ? 'The state decisions could not be loaded.' : '<span class="spinner sm"></span> Loading the state decisions…'}</p>`;
    const states = Object.entries(X[1]), rows = stateRows(X, st), max = st.all ? rows.length : st.few || 40, shown = rows.slice(0, max);
    const n = st.court ? X[1][st.court][0] : X[0], held = (st.court ? X[1][st.court][2] : states.flatMap(([, v]) => v[2])).length;
    const btn = (k, l) => `<button type="button" data-sort="${k}" class="${st.sort === k || k === 'depth' && !['date', 'old'].includes(st.sort) ? 'on' : ''}">${l}</button>`;
    const SC = window.STATE_COURTS && window.STATE_COURTS.courts || {};
    return `<p class="muted-line" style="font-size:12.5px;margin:0 0 8px">${fmt(n)} constitutional decision${n === 1 ? '' : 's'} of ${st.court ? `${esc(st.court)} courts` : where(states.map(x => x[0]))} ${verb(n)}${held < n ? `; the ${st.court ? `${fmt(held)} ${st.few ? 'leading ones' : 'most cited'} are` : `${st.few ? 'leading ones' : 'most cited'} of each state are`} listed` : ''}.</p>
      <div class="cit-filters" role="group" aria-label="Filter the citing decisions">
        ${states.length > 1 ? `<div class="cit-sort"><span>State</span><select class="select cit-court" data-court aria-label="State"><option value="">All states</option>${states.map(([k, v]) => `<option${st.court === k ? ' selected' : ''} value="${esc(k)}">${esc(k)} (${fmt(v[0])})</option>`).join('')}</select></div>` : ''}
        <div class="cit-sort cit-range"><span>Years</span><input type="number" inputmode="numeric" class="input" data-yr="from" value="${st.from || ''}" aria-label="From year"><span>to</span><input type="number" inputmode="numeric" class="input" data-yr="to" value="${st.to || ''}" aria-label="To year">
          <input type="search" class="input cit-q" data-q placeholder="Words in the case name" value="${esc(st.q || '')}" aria-label="Words in the case name"></div>
      </div>
      <div class="cit-sort"><span>Sort by</span>${btn('depth', st.few ? 'Leading' : 'Most cited')}${btn('date', 'Newest')}${btn('old', 'Oldest')}
        <span class="cit-tools"><button type="button" class="btn btn-ghost btn-sm" data-view="grid" aria-expanded="${st.view === 'grid'}">${st.view === 'grid' ? 'Hide grid' : 'Grid by state and decade'}</button></span></div>
      <div class="cit-grid-box"${st.view === 'grid' ? '' : ' hidden'}>${st.view === 'grid' ? stateGrid(X) : ''}</div>
      <p class="cit-count" role="status">${st.court || st.from || st.to || st.q ? `${fmt(rows.length)} listed decision${rows.length === 1 ? '' : 's'} match${rows.length === 1 ? 'es' : ''}. <button type="button" class="linklike" data-clear>Clear filters</button>` : ''}</p>
      <ul class="cit-list">${shown.map(r => `<li class="cit-row"><div class="cit-row-h"><a class="t" href="#/state-court/${esc(r[0])}/${r[1]}/${esc(r[2])}">${esc(r[3])}</a> <span class="cit-cite">${esc([r[4], `(${[(SC[r[0]] || {}).bb, r[1]].filter(Boolean).join(' ')})`].filter(Boolean).join(' '))}</span>${r[5] ? `<span class="cit-dp">cited by ${fmt(r[5])} of its court</span>` : ''}</div></li>`).join('')}</ul>
      ${rows.length > max ? `<button type="button" class="btn btn-ghost btn-sm" data-all>Show all ${fmt(rows.length)}</button>` : ''}
      <p class="cit-cover muted-line" style="font-size:12.5px;margin-top:10px">Decisions on constitutional questions by each state’s highest court and its appeals courts. ${note}</p>`;
  }
  function bindState(el, st, draw) {
    const on = (q, ev, f) => el.querySelectorAll(q).forEach(x => x.addEventListener(ev, () => f(x)));
    on('[data-sort]', 'click', x => { st.sort = x.dataset.sort; draw(); });
    on('[data-court]', 'change', x => { st.court = x.value; draw(); });
    on('[data-yr]', 'change', x => { st[x.dataset.yr] = parseInt(x.value, 10) || 0; draw(); });
    on('[data-q]', 'change', x => { st.q = x.value; draw(); });
    on('[data-clear]', 'click', () => { st.court = st.q = ''; st.from = st.to = 0; draw(); });
    on('[data-view]', 'click', () => { st.view = st.view ? '' : 'grid'; draw(); });
    on('[data-all]', 'click', () => { st.all = true; draw(); });
  }
  // the state decisions filed under a unit of the Constitution ("am4"), drawn into el; false when there are none
  function mountClauseStates(el, unit) {
    const st = { sort: 'depth', court: '', from: 0, to: 0, q: '', view: '', all: false, few: 10 };
    return Promise.all([sts('c-' + unit), data('state-courts', 'STATE_COURTS').catch(() => {})]).then(() => {
      st.X = (window.STS_C || {})[unit];
      if (!st.X) return false;
      const draw = () => { el.innerHTML = stateBody(st, n => n === 1 ? 'turns on or discusses it' : 'turn on or discuss it', 'A decision counts where its opinion names or applies the provision. The leading ones are those later decisions of the same court cite most and that rest on U.S. Supreme Court cases about the provision.'); bindState(el, st, draw); };
      draw();
      return true;
    }).catch(() => false);
  }
  function stateGrid(X) {
    const G = { courts: Object.keys(X[1]), rowsOf: new Map(Object.entries(X[1]).map(([k, v]) => [k, new Map(Object.entries(v[1]).map(([d, n]) => [+d, n]))])) };
    G.decs = [...new Set([...G.rowsOf.values()].flatMap(m => [...m.keys()]))].sort((a, b) => a - b);
    return gridHtml(G, true, 'State');
  }
  function citingHtml(c, rec, cr, byId, st) {
    const ca = st.scope === 'ca';
    const rows = ca ? caRows(cr) : scRows(rec, byId, st.parts);
    const nSc = scRows(rec, byId).length, nCa = cr ? cr.n : 0;
    if (!nSc && !nCa) return '';
    const L = ca ? CA_LABELS : LABELS;
    const sort = st.sort;
    const cmp = sort === 'date' ? (a, b) => b[1] - a[1] || b[2] - a[2] : sort === 'old' ? (a, b) => a[1] - b[1] || b[2] - a[2] : (a, b) => b[2] - a[2] || b[1] - a[1];
    const shown = filterRows(rows, byId, st).sort(cmp);
    const btn = (k, l) => `<button type="button" data-sort="${k}" class="${sort === k ? 'on' : ''}">${l}</button>`;
    const chip = (grp, k, l, n, title) => `<button type="button" data-${grp}="${k}" class="${st[grp].has(k) ? 'on' : ''}"${title ? ` title="${esc(title)}"` : ''}${n ? '' : ' disabled'}>${l} <small>${n}</small></button>`;
    const years = rows.map(r => r[1]).filter(Boolean), y0 = years.length ? Math.min(...years) : '', y1 = years.length ? Math.max(...years) : '';
    const known = ca ? 0 : rows.filter(r => r[8]).length;
    const courts = !ca ? [] : Object.keys(CIRCUIT_NAMES).map(k => [k, rows.filter(r => r[9] === k).length]).filter(x => x[1]);
    const filtered = st.tr.size || st.band.size || st.part.size || st.court || st.from || st.to || st.q;
    const scope = scopeSeg(st.scope, rec ? rec.n : 0, nSc, nCa, st.nSt);
    const tcount = ca && cr.t ? ['f', 'd', 'q', 'l'].filter(k => cr.t[k]).map(k => `${fmt(cr.t[k])} ${L[k].replace(/ \(AI-checked\)$/, '').toLowerCase()}`).join(', ') : '';
    const intro = ca
      ? `${fmt(cr.n)} court of appeals decision${cr.n === 1 ? '' : 's'} on this site cite${cr.n === 1 ? 's' : ''} this case${rows.length < cr.n ? `; the ${fmt(rows.length)} listed are the deepest discussions, every one that distinguishes or questions it, then the newest` : ''}. ${tcount ? 'In all: ' + tcount + '. ' : ''}Depth is the number of sentences that mention it. Automated treatment labels are uncertain. Read the majority opinion before relying on one.`
      : `${fmt(rec.n)} later Supreme Court decision${rec.n === 1 ? '' : 's'} cite${rec.n === 1 ? 's' : ''} this case${rows.length < rec.n ? `; the ${fmt(rows.length)} that discuss it most (and any with a treatment flag) are listed` : ''}. Depth counts sentences across all opinions. Automated treatment labels are uncertain. Check the passage and the holding. The opinion filter shows who cited the case. A passage may come from another opinion in the same decision.`;
    return `<h4>Later decisions citing this case</h4>${scope}
      <p class="muted-line" style="font-size:12.5px;margin:0 0 8px">${intro}</p>
      <div class="cit-filters" role="group" aria-label="Filter the citing decisions">
        <div class="cit-sort"><span>Treatment</span>${TGROUPS.map(([k, l, f]) => chip('tr', k, l, rows.filter(f).length)).join('')}</div>
        <div class="cit-sort"><span>Depth</span>${BANDS.map(([k, l, t, f]) => chip('band', k, l, rows.filter(f).length, t)).join('')}</div>
        ${!ca && rows.length ? `<div class="cit-sort"><span>Cited in</span>${PARTS.filter(([k]) => k !== 'u' || known < rows.length).map(([k, l, t]) => chip('part', k, l, rows.filter(r => inPart(r, k)).length, t)).join('')}</div>` : ''}
        ${ca && courts.length > 1 ? `<div class="cit-sort"><span>Court</span><select class="select cit-court" data-court aria-label="Court"><option value="">All courts</option>${courts.map(([k, n]) => `<option value="${k}"${st.court === k ? ' selected' : ''}>${esc(CIRCUIT_NAMES[k] || k)} (${fmt(n)})</option>`).join('')}</select></div>` : ''}
        <div class="cit-sort cit-range"><span>Years</span><input type="number" inputmode="numeric" class="input" data-yr="from" min="${y0}" max="${y1}" placeholder="${y0}" value="${st.from || ''}" aria-label="From year"><span>to</span><input type="number" inputmode="numeric" class="input" data-yr="to" min="${y0}" max="${y1}" placeholder="${y1}" value="${st.to || ''}" aria-label="To year">
          <input type="search" class="input cit-q" data-q placeholder="Words in the case name or passage" value="${esc(st.q || '')}" aria-label="Words in the case name or passage"></div>
      </div>
      <div class="cit-sort"><span>Sort by</span>${btn('depth', 'Depth of discussion')}${btn('date', 'Newest')}${btn('old', 'Oldest')}
        <span class="cit-tools"><button type="button" class="btn btn-ghost btn-sm" data-view="grid" aria-expanded="${st.view === 'grid'}">${st.view === 'grid' ? 'Hide grid' : 'Grid by court and decade'}</button><button type="button" class="btn btn-ghost btn-sm" data-csv>Download CSV</button></span></div>
      <div class="cit-grid-box"${st.view === 'grid' ? '' : ' hidden'}></div>
      <p class="cit-count" role="status">${filtered ? `${fmt(shown.length)} of ${fmt(rows.length)} listed decisions match. <button type="button" class="linklike" data-clear>Clear filters</button>` : ''}</p>
      <ul class="cit-list">${shown.map(r => {
        const band = BANDS.find(b => b[3](r));
        return `<li class="cit-row"><div class="cit-row-h"><a class="t" href="${esc(r[7])}">${esc(r[5])}</a> <span class="cit-cite">${esc(r[6])}</span><span class="cit-lab cit-l-${r[3]}">${L[r[3]]}</span>${partLabel(r) ? `<span class="cit-lab cit-part">${partLabel(r)}</span>` : ''}<span class="cit-dp cit-band-${band[0]}" title="${esc(band[2])} mention this case"><i aria-hidden="true"></i>${band[1]} · ${r[2]} mention${r[2] === 1 ? '' : 's'}</span></div>${r[4] ? `<details class="cit-det"><summary>Show passage</summary>${quote(r[4])}</details>` : ''}</li>`;
      }).join('')}</ul>${coverNote(ca)}${ca ? '<p class="attrib">Courts of appeals opinions: public-domain federal opinions. Treatment labels are automated.</p>' : ''}`;
  }

  function citingCsv(c, rec, cr, byId, st) {
    const ca = st.scope === 'ca', L = ca ? CA_LABELS : LABELS;
    const rows = filterRows(ca ? caRows(cr) : scRows(rec, byId, st.parts), byId, st);
    const cell = v => /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v == null ? '' : v);
    return '﻿citing case,citation,year,treatment,cited in,sentences mentioning,depth,passage,court,treatment confidence\n' + rows.map(r =>
      [r[5], r[6], r[1], L[r[3]], ca ? '' : PARTS.filter(([k]) => inPart(r, k)).map(x => x[1]).join('; '), r[2], BANDS.find(b => b[3](r))[1], r[4] || '', r[9], r[3] === 'c' ? 'citation only' : 'uncertain'].map(cell).join(',')).join('\n') + '\n';
  }

  // Grid view (Shepard's Grid View, Graphical KeyCite): citing decisions by court and decade. Supreme Court rows come from
  // the citing list above; the courts of appeals from data/circuit-sc/ (published decisions since 2010, the 40 most recent).
  const CIRCUIT_NAMES = { ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.', ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  function gridData(rec, byId, circ, cr) {
    const rowsOf = new Map();
    if (cr && cr.g) for (const [court, m] of Object.entries(cr.g)) rowsOf.set(court, new Map(Object.entries(m).map(([d, n]) => [+d, n])));
    const add = (court, year) => { if (!year) return; const d = Math.floor(year / 10) * 10; const m = rowsOf.get(court) || new Map(); m.set(d, (m.get(d) || 0) + 1); rowsOf.set(court, m); };
    for (const r of (rec && rec.l) || []) if (byId.has(r[0])) add('scotus', r[1]);
    if (!(cr && cr.g)) for (const [k] of circ || []) { const i = k.lastIndexOf('-'); add(k.slice(0, i), +k.slice(i + 1)); }
    const decs = [...new Set([...rowsOf.values()].flatMap(m => [...m.keys()]))].sort((a, b) => a - b);
    const order = ['scotus', ...Object.keys(CIRCUIT_NAMES)];
    const courts = [...rowsOf.keys()].sort((a, b) => (order.indexOf(a) + 1 || 99) - (order.indexOf(b) + 1 || 99));
    return { decs, courts, rowsOf };
  }
  function gridHtml(G, full, head) {
    if (!G.courts.length) return '<p class="muted-line">No citing decisions to chart.</p>';
    const max = Math.max(1, ...[...G.rowsOf.values()].flatMap(m => [...m.values()]));
    const cell = n => n ? `<td class="cit-gc${n / max < 0.45 ? ' cit-lo' : ''}" style="--a:${(0.12 + 0.88 * n / max).toFixed(2)}" title="${n}">${n}</td>` : '<td class="cit-gc cit-g0"></td>';
    return `<div class="table-wrap"><table class="cit-grid"><thead><tr><th scope="col">${head || 'Court'}</th>${G.decs.map(d => `<th scope="col">${d}s</th>`).join('')}<th scope="col">All</th></tr></thead><tbody>
      ${G.courts.map(c => { const m = G.rowsOf.get(c); const tot = [...m.values()].reduce((a, b) => a + b, 0);
        return `<tr><th scope="row">${c === 'scotus' ? 'Supreme Court' : esc(CIRCUIT_NAMES[c] || c)}</th>${G.decs.map(d => cell(m.get(d) || 0)).join('')}<td class="num">${tot}</td></tr>`; }).join('')}</tbody></table></div>
      ${head ? '' : `<p class="muted-line" style="font-size:12.5px">Supreme Court: the decisions in the list above (the deepest discussions and any with a treatment label). ${full ? 'Courts of appeals: every decision on this site that cites this case.' : 'Courts of appeals: published decisions since 2010 that cite this case, the 40 most recent (CourtListener).'}</p>`}`;
  }

  function issuesHtml(c, ISS, topicById) {
    const r = ISS && ISS.c[c.id];
    const chips = [];
    if (r) {
      chips.push(`<a class="cit-chip area" href="#/issue/a${r[0]}" title="Supreme Court Database issue area">${esc(ISS.a[r[0]])}</a>`);
      chips.push(`<a class="cit-chip" href="#/issue/i${r[1]}" title="Supreme Court Database issue code ${r[1]}">${esc(cap1(ISS.i[r[1]]))}</a>`);
    }
    (c.tg || []).forEach(t => chips.push(`<a class="cit-chip topic" href="#/scotus?tag=${encodeURIComponent(t)}" title="Site topic">${esc((topicById && topicById[t] && topicById[t].name) || t)}</a>`));
    return chips.length ? `<span class="cit-issues-h">Legal issues</span>${chips.join('')}` : '';
  }

  // c: the case; byId: Map of site cases; alive(): false once the user has left the page
  // named(ids) resolves when byId holds those cases, named() when it holds every case (app.js renderCase)
  function mountCase(c, byId, alive, topicById, named) {
    const year = parseInt(String(c.y || '').slice(0, 4), 10);
    const get = id => document.getElementById(id);
    window.LexCore.casePart('issues', c.id).then(ISS => { const el = get('case-issues'); if (el && alive()) el.innerHTML = issuesHtml(c, ISS, topicById); }).catch(() => {
      const el = get('case-issues'); if (el && alive()) el.innerHTML = issuesHtml(c, null, topicById);
    });
    if (!year) return;
    Promise.all([loadCitator(year), data('overruled', 'OVERRULED').catch(() => null), loadCsc(year).catch(() => ({})), loadParts(year), loadStsN(year)]).then(([CT, O, CSC, PT, SN]) => {
      if (!alive()) return;
      const rec = CT[c.id] || null;
      named(flagIds(rec)).then(() => {
        const fl = get('case-citator');
        if (!fl || !alive()) return;
        fl.innerHTML = flagHtml(c, rec, byId, O);
        const b = fl.querySelector('.cit-flag'), pop = fl.querySelector('.cit-pop');
        if (b) b.addEventListener('click', () => { const open = pop.hidden; pop.hidden = !open; b.setAttribute('aria-expanded', String(open)); });
      });
      named().then(() => true, () => false).then(all => { if (all && alive()) drawCiting(rec, CSC, PT, SN); });
    });
    const drawCiting = (rec, CSC, PT, SN) => {
      const el = get('case-citing');
      const cr = (CSC && CSC[c.id]) || null;
      const nSt = SN[c.id] || 0;
      if (el && (rec || cr || nSt)) {
        const hasSc = !!(rec && rec.l && rec.l.some(r => byId.has(r[0])));
        const st = { sort: 'depth', tr: new Set(), band: new Set(), part: new Set(), court: '', parts: PT[c.id] || null, from: 0, to: 0, q: '', view: '', scope: hasSc ? 'sc' : cr ? 'ca' : 'st', nSt, X: undefined, all: false };
        let circ = null;
        const drawGrid = () => {
          const box = el.querySelector('.cit-grid-box');
          if (!box || st.view !== 'grid') return;
          if (circ || (cr && cr.g)) { box.innerHTML = gridHtml(gridData(rec, byId, circ, cr), !!(cr && cr.g)); return; }
          box.innerHTML = '<p class="muted-line">Loading the courts of appeals…</p>';
          window.LexCore.circuitCites(c.id).then(L => { circ = L; }).catch(() => { circ = []; }).then(() => { if (alive()) drawGrid(); });
        };
        const draw = keepFocus => {
          const focus = keepFocus && document.activeElement && el.contains(document.activeElement) ? [document.activeElement.dataset.yr || (document.activeElement.hasAttribute('data-q') ? 'q' : ''), document.activeElement.selectionStart] : null;
          el.innerHTML = st.scope === 'st' ? stateHtml(rec, cr, byId, st) : citingHtml(c, rec, cr, byId, st);
          if (st.scope === 'st' && st.X === undefined && !st.wait) {
            st.wait = Promise.all([loadSts(year, c.id), data('state-courts', 'STATE_COURTS').catch(() => {})]).then(([X]) => { st.X = X; }).catch(() => { st.X = null; }).then(() => { if (alive() && st.scope === 'st') draw(); });
          }
          const all = el.querySelector('[data-all]'); if (all) all.addEventListener('click', () => { st.all = true; draw(); });
          el.querySelectorAll('[data-scope]').forEach(x => x.addEventListener('click', () => { if (st.scope === x.dataset.scope) return; st.scope = x.dataset.scope; st.tr.clear(); st.band.clear(); st.part.clear(); st.court = ''; st.from = st.to = 0; st.q = ''; st.all = false; draw(); }));
          el.querySelectorAll('[data-sort]').forEach(x => x.addEventListener('click', () => { st.sort = x.dataset.sort; draw(); }));
          el.querySelectorAll('[data-tr]').forEach(x => x.addEventListener('click', () => { const k = x.dataset.tr; st.tr.has(k) ? st.tr.delete(k) : st.tr.add(k); draw(); }));
          el.querySelectorAll('[data-band]').forEach(x => x.addEventListener('click', () => { const k = x.dataset.band; st.band.has(k) ? st.band.delete(k) : st.band.add(k); draw(); }));
          el.querySelectorAll('[data-part]').forEach(x => x.addEventListener('click', () => { const k = x.dataset.part; st.part.has(k) ? st.part.delete(k) : st.part.add(k); draw(); }));
          const crt = el.querySelector('[data-court]'); if (crt) crt.addEventListener('change', () => { st.court = crt.value; draw(); });
          el.querySelectorAll('[data-yr]').forEach(x => x.addEventListener('change', () => { st[x.dataset.yr] = parseInt(x.value, 10) || 0; draw(true); }));
          const q = el.querySelector('[data-q]');
          if (q) { let t; q.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { st.q = q.value; draw(true); }, 200); }); }
          const clr = el.querySelector('[data-clear]');
          if (clr) clr.addEventListener('click', () => { st.tr.clear(); st.band.clear(); st.part.clear(); st.court = ''; st.from = st.to = 0; st.q = ''; draw(); });
          const vw = el.querySelector('[data-view]'); if (vw) vw.addEventListener('click', () => { st.view = st.view === 'grid' ? '' : 'grid'; draw(); });
          const cv = el.querySelector('[data-csv]'); if (cv) cv.addEventListener('click', () => {
            const a = document.createElement('a');
            a.href = 'data:text/csv;charset=utf-8,' + encodeURIComponent(citingCsv(c, rec, cr, byId, st));
            a.download = 'citing-' + String(c.id).replace(/[^\w-]+/g, '-') + '.csv';
            document.body.appendChild(a); a.click(); a.remove();
          });
          if (st.scope !== 'st') drawGrid();
          if (focus && focus[0]) {
            const f = focus[0] === 'q' ? el.querySelector('[data-q]') : el.querySelector(`[data-yr="${focus[0]}"]`);
            if (f) { f.focus(); try { if (focus[0] === 'q') f.setSelectionRange(focus[1], focus[1]); } catch (e) { /* number inputs */ } }
          }
        };
        draw();
        if (!document.getElementById('case-csearch')) {
          el.insertAdjacentHTML('beforebegin', '<div id="case-csearch"></div>');
          window.LexCore.loadScriptOnce('app-citing-search.js').then(() => { const box = get('case-csearch'); if (alive() && box) window.LexCitingSearch.mount(box, { name: c.n, cites: [window.LexCore.usCit(c), c.cit] }); if (box && !box.firstChild) box.remove(); }).catch(() => get('case-csearch')?.remove());
        }
        el.hidden = !(hasSc || nSt || (cr && cr.l && cr.l.length));
      }
    };
  }

  // #/issue/i<code> or #/issue/a<area>: cases coded with that issue, most-cited first
  function renderIssue(app, key, params, S, I, ISS, byId) {
    const kind = key[0], code = key.slice(1);
    const note = kind === 'i' && ISS.n && ISS.n[code];   // the Database's note on what the code covers (build_issues.py)
    const label = kind === 'a' ? ISS.a[code] : cap1(ISS.i[code]);
    if (!label) { app.innerHTML = '<div class="prose"><h1>Issue not found</h1><p><a href="#/scotus">Back to the Supreme Court</a></p></div>'; return; }
    const ids = Object.keys(ISS.c).filter(id => kind === 'a' ? String(ISS.c[id][0]) === code : String(ISS.c[id][1]) === code && byId.has(id));
    const cases = ids.map(id => byId.get(id)).filter(Boolean).sort((a, b) => ((I.c[b.id] || [0, 0, 0])[2]) - ((I.c[a.id] || [0, 0, 0])[2]) || (b.y || 0) - (a.y || 0));
    const per = 50, page = Math.max(1, parseInt(params.get('page') || '1', 10)), shown = cases.slice(0, page * per);
    let subs = '';
    if (kind === 'a') {
      const cnt = {}; ids.forEach(id => { const i = ISS.c[id][1]; cnt[i] = (cnt[i] || 0) + 1; });
      subs = `<h2>Issues in this area</h2><div class="cit-subs">${Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a]).map(i => `<a class="cit-chip" href="#/issue/i${i}">${esc(cap1(ISS.i[i]))} <small>${fmt(cnt[i])}</small></a>`).join('')}</div>`;
    }
    const area = kind === 'i' && cases[0] ? ISS.c[cases[0].id][0] : null;
    app.innerHTML = `<div class="fade-in"><div class="article"><div>
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a>${area ? `<span>/</span><a href="#/issue/a${area}">${esc(ISS.a[area])}</a>` : ''}</div>
      <h1>${esc(label)}</h1>
      ${note ? `<p class="issue-note">${esc(note)}</p>` : ''}
      <div class="publine">${kind === 'a' ? 'Issue area' : 'Legal issue'} · ${fmt(cases.length)} Supreme Court case${cases.length === 1 ? '' : 's'}</div>
      <p class="muted-line">Cases the Supreme Court Database codes with this ${kind === 'a' ? 'issue area' : 'issue'}, most cited by later decisions first. These are the Database’s own categories (an open analogue of headnote topics), not West Key Numbers.</p>
      ${kind === 'i' ? `<div data-also="issue:${esc(code)}"></div>` : ''}
      ${subs}
      <h2>Cases</h2>
      <ul class="stat-cases">${shown.map(c => { const m = I.c[c.id]; return `<li><a href="#/case/${esc(c.id)}"><b>${esc(c.n)}</b> <span>${esc(c.cit || '')}${c.y ? ` (${c.y})` : ''}</span></a>${c.ds ? `<p>${esc(c.ds.length > 220 ? c.ds.slice(0, 220).replace(/\s+\S*$/, '') + '…' : c.ds)}</p>` : ''}${m ? `<em>${fmt(m[2])} later citations</em>` : ''}</li>`; }).join('')}</ul>
      ${shown.length < cases.length ? `<a class="btn btn-ghost" href="#/issue/${esc(key)}?page=${page + 1}">Show ${fmt(Math.min(per, cases.length - shown.length))} more</a>` : ''}
      <p class="attrib">Source: ${esc(ISS.src)}.</p>
    </div></div></div>`;
  }

  window.LexCitator = { mountCase, mountClauseStates, renderIssue, _test: { filterRows, citingHtml, citingCsv, gridData, scRows, caRows, stateRows, BANDS, TGROUPS } };
})();
