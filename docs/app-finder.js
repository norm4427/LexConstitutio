/* Case finder (#/finder): every Supreme Court decision on the site, filtered by what the Supreme Court Database records
   about it. The public-data analogue of Westlaw Precision's attributes (outcome, posture, area of law) and of Lexis's
   post-search filters, for the questions a researcher asks of a body of cases: "5-4 decisions striking down a state law on
   free speech since 1990", "unanimous reversals of the Ninth Circuit", "opinions by Justice Brennan that altered precedent".

   Filters (all in the URL, so a search can be saved, shared and put in My list):
     q       words in the case name           from, to  term years
     area    SCDB issue area (1-14)           issue     SCDB issue code
     dir     L liberal, C conservative, U unspecifiable (SCDB decision direction)
     vote    u unanimous, 54 decided 5-4, c close (margin of 2 or less), d divided (any dissent)
     unc     y any law held unconstitutional, f act of Congress, s state law, l local law
     alt     1 altered precedent (SCDB precedentAlteration)
     res     a affirmed, r reversed or vacated (decisions reviewing a federal court of appeals, data/sc-lower.js)
     below   court of appeals reviewed (ca1 ... cafc)
     by      the justice who wrote the opinion of the Court (data/votes.js)
     sort    new (default), old, cited (most cited), vote (closest)       page
   Data: stcases-<decade>.js (build_stats.py), issues.js, case_impact.js, then votes.js and sc-lower.js in the background.
   Everything runs in the browser; nothing is sent anywhere. */
(function () {
  'use strict';
  const core = () => window.LexCore;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const PER = 50;
  const DECS = [1790, 1800, 1810, 1820, 1830, 1840, 1850, 1860, 1870, 1880, 1890, 1900, 1910, 1920, 1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020];
  const DIR = { L: 'Liberal', C: 'Conservative', U: 'Unspecifiable' };
  const UNC = { 2: 'an act of Congress', 3: 'a state law', 4: 'a local law' };
  const COURTS = { ca1: '1st Circuit', ca2: '2d Circuit', ca3: '3d Circuit', ca4: '4th Circuit', ca5: '5th Circuit', ca6: '6th Circuit', ca7: '7th Circuit', ca8: '8th Circuit', ca9: '9th Circuit', ca10: '10th Circuit', ca11: '11th Circuit', cadc: 'D.C. Circuit', cafc: 'Federal Circuit' };
  const AFFIRM = new Set(['2']), REVERSE = new Set(['3', '4', '5', '6', '7', '8']);
  const fold = t => String(t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

  let DB = null, dbP = null, extraP = null;
  // rows: { t term, id, n name, cit, d date, mj, mn votes, dir, alt, unc, area, code, cites, k folded name }
  function load() {
    if (dbP) return dbP;
    const L = core().loadData;
    dbP = Promise.all([...DECS.map(d => L('stcases-' + d, 'STCASES_' + d).catch(() => [])), L('issues', 'ISSUES').catch(() => null), L('case_impact', 'CASE_IMPACT').catch(() => null)])
      .then(all => {
        const ISS = all[DECS.length], IMP = all[DECS.length + 1];
        const rows = [];
        for (const list of all.slice(0, DECS.length)) for (const r of list || []) {
          if (!r[1]) continue;
          const ic = ISS && ISS.c && ISS.c[r[1]];
          rows.push({ t: r[0], id: r[1], n: r[2], cit: r[3], d: r[4], mj: r[5] || 0, mn: r[6] || 0, dir: r[7] || 'U', alt: r[9] ? 1 : 0, unc: r[10] || 0,
            area: ic ? String(ic[0]) : String(r[11] || ''), code: ic ? String(ic[1]) : '', cites: IMP && IMP.c && IMP.c[r[1]] ? IMP.c[r[1]][0] : 0, k: fold(r[2]) });
        }
        rows.sort((a, b) => (b.d || '').localeCompare(a.d || ''));
        DB = { rows, ISS, author: null, lower: null, J: null, DISP: null };
        return DB;
      });
    return dbP;
  }
  // the opinion writers and the decisions below load after the first results are on screen
  function loadExtra() {
    if (extraP) return extraP;
    const L = core().loadData;
    extraP = Promise.all([L('votes', 'VOTES').catch(() => null), L('sc-lower', 'SC_LOWER').catch(() => null)]).then(([V, LO]) => {
      const author = new Map();
      if (V && V.c) for (const [id, r] of Object.entries(V.c)) { const w = (r[2] || []).find(x => x[1] === 1); if (w) author.set(id, w[0]); }
      const lower = new Map();
      if (LO && LO.c) for (const [id, r] of Object.entries(LO.c)) { const k = String(r[0] || ''); lower.set(id, { court: k.slice(0, k.lastIndexOf('-')), disp: String(r[3] || '') }); }
      DB.author = author; DB.lower = lower; DB.J = V ? V.j : []; DB.DISP = LO ? LO.disp : {};
      return DB;
    });
    return extraP;
  }

  function readState(params) {
    const g = k => (params.get(k) || '').trim();
    return { q: g('q'), from: parseInt(g('from'), 10) || 0, to: parseInt(g('to'), 10) || 0, area: g('area'), issue: g('issue'), dir: g('dir'), vote: g('vote'), unc: g('unc'),
      alt: g('alt'), res: g('res'), below: g('below'), by: g('by'), sort: g('sort') || 'new', page: Math.max(1, parseInt(g('page'), 10) || 1) };
  }
  function toHash(st, over) {
    const s = Object.assign({}, st, over || {}), p = new URLSearchParams();
    for (const k of ['q', 'from', 'to', 'area', 'issue', 'dir', 'vote', 'unc', 'alt', 'res', 'below', 'by']) if (s[k]) p.set(k, s[k]);
    if (s.sort && s.sort !== 'new') p.set('sort', s.sort);
    if (s.page > 1) p.set('page', s.page);
    const q = p.toString();
    return '#/finder' + (q ? '?' + q : '');
  }

  // the filter itself; DB.author / DB.lower may still be loading, in which case their filters match nothing yet
  function run(db, st) {
    const words = fold(st.q).split(/\s+/).filter(Boolean);
    const out = db.rows.filter(r => {
      if (st.from && r.t < st.from) return false;
      if (st.to && r.t > st.to) return false;
      if (st.area && r.area !== st.area) return false;
      if (st.issue && r.code !== st.issue) return false;
      if (st.dir && r.dir !== st.dir) return false;
      if (st.vote) {
        const tot = r.mj + r.mn;
        if (st.vote === 'u' && !(r.mn === 0 && tot > 0)) return false;
        if (st.vote === '54' && !(r.mj === 5 && r.mn === 4)) return false;
        if (st.vote === 'c' && !(r.mn > 0 && r.mj - r.mn <= 2)) return false;
        if (st.vote === 'd' && !(r.mn > 0)) return false;
      }
      if (st.unc) {
        if (st.unc === 'y' && !r.unc) return false;
        if (st.unc === 'f' && r.unc !== 2) return false;
        if (st.unc === 's' && r.unc !== 3) return false;
        if (st.unc === 'l' && r.unc !== 4) return false;
      }
      if (st.alt && !r.alt) return false;
      if (st.res || st.below) {
        const lo = db.lower && db.lower.get(r.id);
        if (!lo) return false;
        if (st.below && lo.court !== st.below) return false;
        if (st.res === 'a' && !AFFIRM.has(lo.disp)) return false;
        if (st.res === 'r' && !REVERSE.has(lo.disp)) return false;
      }
      if (st.by && !(db.author && String(db.author.get(r.id)) === st.by)) return false;
      if (words.length && !words.every(w => r.k.includes(w))) return false;
      return true;
    });
    const cmp = { old: (a, b) => (a.d || '').localeCompare(b.d || ''), cited: (a, b) => b.cites - a.cites || (b.d || '').localeCompare(a.d || ''),
      vote: (a, b) => ((a.mn ? a.mj - a.mn : 99) - (b.mn ? b.mj - b.mn : 99)) || (b.d || '').localeCompare(a.d || '') }[st.sort];
    if (cmp) out.sort(cmp);
    return out;
  }

  // counts per issue area for the current filters except the area itself: the facet beside the results
  function areaCounts(db, st) {
    const m = new Map();
    for (const r of run(db, Object.assign({}, st, { area: '', issue: '', sort: 'new' }))) m.set(r.area, (m.get(r.area) || 0) + 1);
    return m;
  }

  function opts(list, cur, none) {
    return `<option value="">${esc(none)}</option>` + list.map(([v, l]) => `<option value="${esc(v)}"${String(cur) === String(v) ? ' selected' : ''}>${esc(l)}</option>`).join('');
  }
  const cap1 = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;

  function formHtml(db, st) {
    const ISS = db.ISS || { a: {}, i: {} };
    const areas = Object.entries(ISS.a || {}).sort((a, b) => a[1].localeCompare(b[1]));
    // issue codes of the chosen area: SCDB numbers each issue as area × 10000 + n (10010 … 140080)
    const issues = st.area ? Object.entries(ISS.i || {}).filter(([k]) => String(Math.floor(+k / 10000)) === st.area).sort((a, b) => a[1].localeCompare(b[1])) : [];
    const justices = db.J ? [...new Set([...db.author.values()])].map(i => [String(i), db.J[i][0]]).sort((a, b) => a[1].split(' ').pop().localeCompare(b[1].split(' ').pop())) : [];
    const ready = !!db.author;
    return `<form class="fi-form" id="fi-form" autocomplete="off">
      <label class="fi-wide"><span>Words in the case name</span><input class="input" name="q" value="${esc(st.q)}" placeholder="e.g. Board of Education"></label>
      <label><span>Terms from</span><input class="input" type="number" name="from" min="1791" max="2030" value="${st.from || ''}" placeholder="1791"></label>
      <label><span>to</span><input class="input" type="number" name="to" min="1791" max="2030" value="${st.to || ''}" placeholder="${new Date().getFullYear()}"></label>
      <label><span>Issue area</span><select class="input" name="area">${opts(areas, st.area, 'Any area')}</select></label>
      ${st.area ? `<label class="fi-wide"><span>Issue</span><select class="input" name="issue">${opts(issues.map(([k, v]) => [k, cap1(v)]), st.issue, 'Any issue in this area')}</select></label>` : ''}
      <label><span>Vote</span><select class="input" name="vote">${opts([['u', 'Unanimous'], ['d', 'Any dissent'], ['c', 'Close (margin of 2 or less)'], ['54', '5–4']], st.vote, 'Any vote')}</select></label>
      <label><span>Opinion of the Court by</span><select class="input" name="by"${ready ? '' : ' disabled'}>${opts(justices, st.by, ready ? 'Any justice' : 'Loading…')}</select></label>
      <details class="fi-more"${st.unc || st.alt || st.dir || st.below || st.res ? ' open' : ''}><summary>More filters</summary><div>
        <label><span>Held unconstitutional</span><select class="input" name="unc">${opts([['y', 'Any law'], ['f', 'An act of Congress'], ['s', 'A state law'], ['l', 'A local law']], st.unc, 'Not a filter')}</select></label>
        <label><span>Precedent</span><select class="input" name="alt">${opts([['1', 'Altered precedent']], st.alt, 'Not a filter')}</select></label>
        <label><span>Direction</span><select class="input" name="dir">${opts(Object.entries(DIR), st.dir, 'Any direction')}</select></label>
        <label><span>Court of appeals below</span><select class="input" name="below"${ready ? '' : ' disabled'}>${opts(Object.entries(COURTS), st.below, 'Any court')}</select></label>
        <label><span>Result below</span><select class="input" name="res"${ready ? '' : ' disabled'}>${opts([['a', 'Affirmed'], ['r', 'Reversed or vacated']], st.res, 'Any result')}</select></label>
      </div></details>
      <label><span>Sort</span><select class="input" name="sort">${opts([['old', 'Oldest first'], ['cited', 'Most cited'], ['vote', 'Closest vote']], st.sort === 'new' ? '' : st.sort, 'Newest first')}</select></label>
      <div class="fi-btns"><button class="btn btn-primary btn-sm" type="submit">Find cases</button> <a class="btn btn-ghost btn-sm" href="#/finder">Clear</a></div>
    </form>`;
  }

  function describe(db, st) {
    const bits = [];
    if (st.vote) bits.push({ u: 'unanimous', d: 'with a dissent', c: 'decided by 2 votes or fewer', 54: 'decided 5–4' }[st.vote]);
    if (st.unc) bits.push('holding ' + ({ y: 'a law', f: 'an act of Congress', s: 'a state law', l: 'a local law' }[st.unc]) + ' unconstitutional');
    if (st.alt) bits.push('altering precedent');
    if (st.dir) bits.push(DIR[st.dir].toLowerCase() + ' in direction');
    if (st.area && db.ISS) bits.push('in ' + (db.ISS.a[st.area] || 'area ' + st.area) + (st.issue && db.ISS.i[st.issue] ? ': ' + db.ISS.i[st.issue] : ''));
    if (st.by && db.J) bits.push('opinion by ' + (db.J[+st.by] || [st.by])[0]);
    if (st.below) bits.push('reviewing the ' + COURTS[st.below]);
    if (st.res) bits.push(st.res === 'a' ? 'affirming' : 'reversing or vacating');
    if (st.from || st.to) bits.push(st.from && st.to ? `terms ${st.from}–${st.to}` : st.from ? `since the ${st.from} term` : `through the ${st.to} term`);
    if (st.q) bits.push(`named “${st.q}”`);
    return bits.join(', ');
  }

  function rowHtml(db, r) {
    const tags = [];
    if (r.mj || r.mn) tags.push(r.mn ? `${r.mj}–${r.mn}` : `${r.mj}–0`);
    if (r.unc) tags.push('Held ' + UNC[r.unc] + ' unconstitutional');
    if (r.alt) tags.push('Altered precedent');
    const lo = db.lower && db.lower.get(r.id);
    if (lo && COURTS[lo.court]) tags.push(`${(db.DISP && db.DISP[lo.disp]) ? cap1(db.DISP[lo.disp]) : 'Reviewed'}: ${COURTS[lo.court]}`);
    if (db.author && db.J && db.author.has(r.id)) tags.push('Opinion: ' + db.J[db.author.get(r.id)][0].split(' ').pop());
    if (db.ISS && db.ISS.i[r.code]) tags.push(cap1(db.ISS.i[r.code]));
    return `<li><a class="t" href="#/case/${esc(r.id)}">${esc(r.n)}</a><div class="m">${esc(r.cit || '')}${r.d ? ' · ' + esc(r.d.slice(0, 4)) : ''}${r.cites ? ` · cited ${fmt(r.cites)} times` : ''}</div>
      <div class="fi-tags">${tags.map(t => `<span>${esc(t)}</span>`).join('')}</div></li>`;
  }

  function csv(db, list) {
    const cell = v => /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v == null ? '' : v);
    return '﻿case,citation,decided,term,majority votes,minority votes,direction,held unconstitutional,altered precedent,issue area,issue,opinion by,court below,result below,citations\n' +
      list.map(r => {
        const lo = db.lower && db.lower.get(r.id);
        return [r.n, r.cit || '', r.d || '', r.t, r.mj, r.mn, DIR[r.dir] || '', r.unc ? UNC[r.unc] : '', r.alt ? 'yes' : '', db.ISS ? db.ISS.a[r.area] || '' : '', db.ISS ? db.ISS.i[r.code] || '' : '',
          db.author && db.J && db.author.has(r.id) ? db.J[db.author.get(r.id)][0] : '', lo ? COURTS[lo.court] || lo.court : '', lo && db.DISP ? db.DISP[lo.disp] || '' : '', r.cites || ''].map(cell).join(',');
      }).join('\n') + '\n';
  }

  function render(params) {
    const app = core().app;
    const st = readState(params);
    const head = `<div class="page-head">${core().toolTabs ? core().toolTabs('finder') : ''}<h1>Case finder</h1>
      <p>Find Supreme Court decisions by what they decided: the vote, the issue, whether a law fell, whether precedent changed, who wrote the opinion and what happened to the decision below. Codes from the Supreme Court Database.</p></div>`;
    if (!DB) app.innerHTML = `<div class="fade-in">${head}<div class="loading" role="status"><div class="spinner"></div><p>Loading every decision…</p></div></div>`;
    load().then(db => {
      if (location.hash.split('?')[0] !== '#/finder') return;
      const list = run(db, st);
      const pages = Math.max(1, Math.ceil(list.length / PER)), page = Math.min(st.page, pages);
      const shown = list.slice((page - 1) * PER, page * PER);
      const ac = areaCounts(db, st);
      const desc = describe(db, st);
      const pager = pages > 1 ? `<nav class="pager fi-pager" aria-label="Pages">${page > 1 ? `<a class="btn btn-ghost btn-sm" href="${toHash(st, { page: page - 1 })}">← Previous</a>` : ''}<span>Page ${page} of ${fmt(pages)}</span>${page < pages ? `<a class="btn btn-ghost btn-sm" href="${toHash(st, { page: page + 1 })}">Next →</a>` : ''}</nav>` : '';
      app.innerHTML = `<div class="fade-in">${head}
        <div class="wrap fi-layout"><aside class="fi-side">${formHtml(db, st)}
          ${!st.area ? `<div class="fi-facet"><h4>By issue area</h4><ul>${[...ac].filter(([a]) => a && db.ISS && db.ISS.a[a]).sort((a, b) => b[1] - a[1]).map(([a, n]) => `<li><a href="${toHash(st, { area: a, issue: '', page: 1 })}">${esc(db.ISS.a[a])}</a> <small>${fmt(n)}</small></li>`).join('')}</ul></div>` : ''}
        </aside>
        <section class="fi-main" aria-live="polite">
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> decision${list.length === 1 ? '' : 's'}${desc ? ' ' + esc(desc) : ''}</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">${list.length ? '<button class="btn btn-ghost btn-sm" id="fi-csv">Download CSV</button>' : ''}<button class="btn btn-ghost btn-sm" id="fi-copy">Copy link to this search</button></div></div>
          ${list.length ? `<ul class="mini-list fi-list">${shown.map(r => rowHtml(db, r)).join('')}</ul>${pager}` : `<div class="empty"><h3>No decision matches every filter</h3><p>Remove a filter, or widen the years.${(st.by || st.below || st.res) && !db.author ? ' The opinion writers and decisions below are still loading.' : ''}</p></div>`}
          <p class="attrib">Votes, direction, holdings of unconstitutionality, alteration of precedent and issue codes: the Supreme Court Database (Spaeth et al.), as coded there, terms 1791–present. Decisions below: federal courts of appeals decisions the Court reviewed, matched from CourtListener. Opinion writers: the Supreme Court Database and the Court’s opinions. Citation counts: the site’s citation data.</p>
        </section></div></div>`;
      const form = document.getElementById('fi-form');
      form.addEventListener('submit', e => {
        e.preventDefault();
        const f = new FormData(form), s = {};
        for (const [k, v] of f.entries()) s[k] = String(v).trim();
        if (s.area !== st.area) s.issue = '';
        location.hash = toHash(Object.assign(readState(new URLSearchParams()), s, { from: parseInt(s.from, 10) || 0, to: parseInt(s.to, 10) || 0, page: 1 }));
      });
      // a change of a select runs the search at once; typing waits for Enter or the button
      form.querySelectorAll('select').forEach(x => x.addEventListener('change', () => form.requestSubmit ? form.requestSubmit() : form.dispatchEvent(new Event('submit', { cancelable: true }))));
      const c = document.getElementById('fi-csv');
      if (c) c.addEventListener('click', () => {
        const a = document.createElement('a');
        a.href = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv(db, list)); a.download = 'case-finder.csv';
        document.body.appendChild(a); a.click(); a.remove();
      });
      document.getElementById('fi-copy').addEventListener('click', e => {
        const url = location.href.split('#')[0] + toHash(st, { page: 1 });
        (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => { e.target.textContent = 'Link copied'; }).catch(() => { prompt('Copy this link', url); });
      });
      if (!db.author) { const at = location.hash; loadExtra().then(() => { if (location.hash === at) render(params); }); }
    }).catch(e => { app.innerHTML = `<div class="fade-in">${head}<p class="muted-line">Couldn’t load the decisions (${esc(e.message)}). Check your connection and reload.</p></div>`; });
  }

  window.LexFinder = { view: render, _test: { load, loadExtra, run, readState, toHash, csv, describe } };
})();
