/* Statutes > Federal regulations: a part's history, versions and links (storyboard: administrative law, items 2 to 4).
   Loaded on demand by app-cfr.js.
   - LexCFRMore.part(t, p, local): on a part page, the statutes the part is issued under, the decisions citing it, a
     link to its history page and the "Follow this regulation" box (app-alerts.js).
   - LexCFRMore.history(t, p, params, head, local): #/code/cfr/<title>/<part>/history[?a=<date>&b=<date>&s=<section>
     &from=<date>&to=<date>&all=1]
       1. changes since January 2017, from the eCFR's version history (fetched live; the eCFR API allows it), by the date
          each change took effect (and the day the eCFR posted it, when that differs), filters and "compare with the
          day before";
       2. a comparison of the part (or one section) on any two dates since January 3, 2017 (the eCFR's point-in-time
          text, fetched live), section by section with words added and removed;
       3. the annual editions on GovInfo since 1996 (docs/data/cfr/editions/<title>.json, scripts/build_cfr_editions.py),
          with each volume's "revised as of" date and links to the part's PDF and XML that year.
   Data on the site: docs/data/cfr/auth/<title>.json (statutes, scripts/build_cfr_links.py --statutes) and
   docs/data/cfr/cites/<title>.json (decisions, --cases). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/cfr';
  const API = 'https://www.ecfr.gov/api/versioner/v1/';
  const FIRST = '2017-01-03';        // the eCFR's point-in-time text starts here
  const BIG = 600;                   // sections: past this, compare one section at a time
  const GI = 'https://www.govinfo.gov/';
  const fd = x => esc(x ? (C.fmtDate ? C.fmtDate(x) : x) : '');
  const today = () => new Date().toISOString().slice(0, 10);
  const dayBefore = d => new Date(Date.parse(d + 'T12:00:00Z') - 864e5).toISOString().slice(0, 10);
  const partHref = (t, p, s) => `${ROOT}/${t}/${encodeURIComponent(p)}${s ? '?s=' + encodeURIComponent(s) : ''}`;
  const histHref = (t, p, q) => `${ROOT}/${t}/${encodeURIComponent(p)}/history${q ? '?' + new URLSearchParams(Object.entries(q).filter(([, v]) => v)).toString() : ''}`;
  const pn = p => { const m = /^\d+/.exec(p); return m ? +m[0] : null; };
  const memo = {};
  const once = (k, f) => memo[k] || (memo[k] = f().catch(e => { delete memo[k]; throw e; }));
  let local = null;
  const data = name => once('d:' + name, () => local ? Promise.resolve().then(() => local(name)) : Promise.reject(new Error('no data')));

  /* ------------------------------------------------------------ the eCFR, live */
  function getJSON(url, ms) {
    const ctl = window.AbortController ? new AbortController() : null, tm = setTimeout(() => ctl && ctl.abort(), ms || 20000);
    return fetch(url, ctl ? { signal: ctl.signal } : {}).then(r => { clearTimeout(tm); if (!r.ok) throw new Error(r.status === 404 ? 'not found' : 'eCFR ' + r.status); return r; });
  }
  const versions = (t, p) => once(`v:${t}/${p}`, () => getJSON(`${API}versions/title-${t}.json?part=${encodeURIComponent(p)}`).then(r => r.json()).then(J => J.content_versions || []));
  const ecfrTitles = () => once('titles', () => getJSON(`${API}titles.json`).then(r => r.json()).then(J => J.titles || []));
  const latest = t => ecfrTitles().then(T => ((T.find(x => String(x.number) === String(t)) || {}).up_to_date_as_of) || today()).catch(() => today());
  const fullText = (t, p, date, s) => once(`x:${t}/${p}/${date}/${s || ''}`, () => getJSON(`${API}full/${date}/title-${t}.xml?part=${encodeURIComponent(p)}${s ? '&section=' + encodeURIComponent(s) : ''}`, 60000).then(r => r.text()));
  const ecfrOn = (t, p, date) => `https://www.ecfr.gov/on/${date}/title-${t}/part-${encodeURIComponent(p)}`;

  /* changes grouped by the date they took effect (the eCFR's "amendment date"); the first version of each section is the
     text in force when the eCFR's history begins, with the date it was last amended before that */
  function changes(vs) {
    const by = new Map(), base = { secs: new Set(), last: '' };
    const seen = new Set();
    [...vs].sort((a, b) => (a.amendment_date || a.date).localeCompare(b.amendment_date || b.date)).forEach(v => {
      const d = v.amendment_date || v.date, id = v.identifier;
      if (!seen.has(id) && d < FIRST) { seen.add(id); base.secs.add(id); if (d > base.last) base.last = d; return; }
      seen.add(id);
      if (!by.has(d)) by.set(d, { d, issue: v.issue_date || '', secs: new Map(), subst: false, removed: 0 });
      const g = by.get(d);
      if (v.issue_date && (!g.issue || v.issue_date < g.issue)) g.issue = v.issue_date;
      g.secs.set(id, v.name || id);
      if (v.substantive) g.subst = true;
      if (v.removed) g.removed++;
    });
    return { base, rows: [...by.values()].sort((a, b) => b.d.localeCompare(a.d)) };
  }

  /* ------------------------------------------------------------ comparing two versions */
  const clean = s => String(s || '').replace(/\s+/g, ' ').trim();
  // eCFR XML -> [{id, h, paras}] in document order; Authority and Source as their own entries. The eCFR marks an
  // amendment published but not yet in effect with a note ("Link to an amendment published at 89 FR 16380 ...") and
  // shows a section that amendment will add as a placeholder ("§ 50.20 xxx"): the notes go to out.pending, and a
  // placeholder is left out (the section doesn't exist yet on that date).
  function sectionsOf(xml) {
    const doc = new DOMParser().parseFromString(xml, 'text/xml');
    if (doc.getElementsByTagName('parsererror').length) throw new Error("The eCFR's answer couldn't be read");
    const out = [];
    for (const tag of ['AUTH', 'SOURCE']) {
      const el = doc.getElementsByTagName(tag)[0];
      if (el) out.push({ id: tag === 'AUTH' ? 'Authority' : 'Source', h: tag === 'AUTH' ? 'Authority' : 'Source', paras: [clean(el.textContent).replace(/^(Authority|Source):\s*/, '')] });
    }
    const divs = [...doc.getElementsByTagName('*')].filter(e => /^DIV[6-9]$/.test(e.tagName) && /^(SECTION|APPENDIX)$/.test(e.getAttribute('TYPE') || ''));
    out.pending = [...new Set([...doc.getElementsByTagName('XREF')].map(x => clean(x.textContent)).filter(x => /amendment published/i.test(x)))];
    for (const d of divs) {
      const head = d.getElementsByTagName('HEAD')[0];
      const paras = [];
      for (const ch of d.children) {
        if (ch.tagName === 'HEAD' || ch.tagName === 'XREF' || /^DIV\d$/.test(ch.tagName)) continue;
        if (ch.tagName === 'GPOTABLE' || ch.tagName === 'TABLE') {
          [...ch.getElementsByTagName('ROW'), ...ch.getElementsByTagName('TR')].forEach(r => paras.push(clean([...r.children].map(c => c.textContent).join(' | '))));
          continue;
        }
        const tx = clean(ch.textContent);
        if (tx) paras.push(tx);
      }
      const h = clean(head && head.textContent);
      if (/\bxxx\b/i.test(h) && !paras.length) continue;
      out.push({ id: d.getAttribute('N') || h, h, paras });
    }
    return out;
  }
  // longest common subsequence over two token lists -> [['=', x] | ['-', x] | ['+', x]]
  function lcs(a, b) {
    const n = a.length, m = b.length;
    if (n * m > 4e6) return [...a.map(x => ['-', x]), ...b.map(x => ['+', x])];
    const L = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = a[i] === b[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
    const out = [];
    let i = 0, j = 0;
    while (i < n && j < m) {
      if (a[i] === b[j]) { out.push(['=', a[i]]); i++; j++; }
      else if (L[i + 1][j] >= L[i][j + 1]) out.push(['-', a[i++]]);
      else out.push(['+', b[j++]]);
    }
    while (i < n) out.push(['-', a[i++]]);
    while (j < m) out.push(['+', b[j++]]);
    return out;
  }
  function wordDiff(x, y) {
    const ops = lcs(x.split(' '), y.split(' '));
    return ops.map(([k, w]) => k === '=' ? esc(w) : k === '-' ? `<del>${esc(w)}</del>` : `<ins>${esc(w)}</ins>`).join(' ').replace(/<\/del> <del>/g, ' ').replace(/<\/ins> <ins>/g, ' ');
  }
  // two paragraphs are marked word by word only when at least half their words are shared; otherwise old and new are
  // shown whole, which reads better than a scatter of marks
  function alike(x, y) {
    if (x.length > 6000 || y.length > 6000) return false;
    const a = x.split(' '), b = y.split(' ');
    return 2 * lcs(a, b).filter(o => o[0] === '=').length >= Math.max(a.length, b.length);
  }
  // paragraphs of one section, old -> new: unchanged paragraphs are folded, a removed paragraph followed by an added one
  // is shown as one paragraph with its words marked
  function paraDiff(a, b) {
    const ops = lcs(a, b), out = [];
    let same = 0;
    const fold = () => { if (same) { out.push(`<p class="cfrh-same">${same} unchanged paragraph${same === 1 ? '' : 's'}</p>`); same = 0; } };
    for (let i = 0; i < ops.length; i++) {
      const [k, x] = ops[i];
      if (k === '=') { same++; continue; }
      fold();
      if (k === '-' && ops[i + 1] && ops[i + 1][0] === '+' && alike(x, ops[i + 1][1])) { out.push(`<p>${wordDiff(x, ops[i + 1][1])}</p>`); i++; }
      else out.push(k === '-' ? `<p class="cfrh-del"><del>${esc(x)}</del></p>` : `<p class="cfrh-ins"><ins>${esc(x)}</ins></p>`);
    }
    fold();
    return out.join('');
  }
  function compare(A, B) {
    const a = new Map(A.map(s => [s.id, s])), b = new Map(B.map(s => [s.id, s]));
    const order = [...B.map(s => s.id), ...A.filter(s => !b.has(s.id)).map(s => s.id)];
    const rows = [];
    for (const id of order) {
      const x = a.get(id), y = b.get(id);
      if (x && y && x.h === y.h && x.paras.join('\n') === y.paras.join('\n')) continue;
      rows.push({ id, k: !x ? 'added' : !y ? 'removed' : 'changed', x, y });
    }
    return { rows, same: order.length - rows.length, pending: [(A.pending || []), (B.pending || [])] };
  }

  /* ------------------------------------------------------------ annual editions (GovInfo) */
  const NOMINAL = t => (+t <= 16 ? '01-01' : +t <= 27 ? '04-01' : +t <= 41 ? '07-01' : '10-01');
  const NOMINAL_TXT = t => ({ '01-01': 'January 1', '04-01': 'April 1', '07-01': 'July 1', '10-01': 'October 1' })[NOMINAL(t)];
  function editionRows(E, t, p) {
    const n = pn(p), rows = [];
    if (n === null) return rows;
    for (const [y, vols] of Object.entries(E.y || {})) {
      const hit = vols.filter(v => (v[2] || []).some(([lo, hi]) => lo <= n && n <= hi));
      if (hit.length) rows.push({ y, vols: hit });
    }
    return rows.sort((a, b) => b.y - a.y);
  }
  const pkg = (t, y, v) => `CFR-${y}-title${t}-vol${v}`;

  /* ------------------------------------------------------------ on the part page */
  function statutesBlock(t, p) {
    return data(`cfr/auth/${t}`).then(A => {
      const rows = (A.p || {})[p];
      if (!rows || !rows.length) return '';
      const n = rows.reduce((a, r) => a + r[1].length, 0);
      const chip = (ut, s) => `<a class="tag" href="#/code/${esc(ut)}/${esc(s)}">${esc(ut)} U.S.C. § ${esc(s)}</a>`;
      return `<div class="cfrh-block"><h2>Statutes it is issued under</h2>
        <p class="muted-line">The U.S. Code sections the agency names as authority for this part, or as statutes it carries out (${fmt(n)} section${n === 1 ? '' : 's'}). Each section's page lists every part issued under it.</p>
        ${rows.map(([ut, secs]) => `<div class="code-regs">${secs.slice(0, 12).map(s => chip(ut, s)).join(' ')}${secs.length > 12 ? ` <button class="linkish" data-more-auth="${esc(ut)}">and ${fmt(secs.length - 12)} more in Title ${esc(ut)}</button>` : ''}</div>`).join('')}
        <p class="attrib">From the Parallel Table of Authorities and Rules (Office of the Federal Register, CFR Index and Finding Aids${A.ed ? `, ${esc(A.ed)}` : ''}; GovInfo, public domain), read the other way round. The part's own Authority note, above its text, is the agency's current statement.</p></div>`;
    }).catch(() => '');
  }
  const COURT = c => c === 'sc' ? 'U.S. Supreme Court' : /^ca\d+$/.test(c) ? `${c.slice(2)}${({ 1: 'st', 2: 'nd', 3: 'rd' }[c.slice(2)] || 'th')} Cir.` : c === 'cadc' ? 'D.C. Cir.' : c === 'cafc' ? 'Fed. Cir.' : c.toUpperCase();
  const caseHref = r => r[0] === 'sc' ? `#/case/${r[1]}` : `#/circuit/${r[0]}/${(r[2] || '').slice(0, 4)}/${r[1]}`;
  const caseLi = (t, p) => r => `<li><a class="t" href="${esc(caseHref(r))}">${esc(r[3])}</a><div class="m">${esc(r[4] ? r[4] + ' · ' : '')}${esc(COURT(r[0]))}${r[2] ? ' · ' + fd(r[2]) : ''} · cited ${fmt(r[5])} time${r[5] === 1 ? '' : 's'}${r[7] && !(r[7] & 1) ? (r[7] & 4 ? ' · in a dissent' : ' · in a concurrence') : ''}</div>
        ${r[6] && r[6].length ? `<div class="code-regs">${r[6].map(s => `<a class="tag" href="${partHref(t, p, s)}">§ ${esc(s)}</a>`).join(' ')}</div>` : ''}
        ${r[8] ? `<details class="cfrh-sn"><summary>The citing sentence</summary><p>${esc(r[8])}</p></details>` : ''}</li>`;
  const SHOW_CASES = 6;
  function casesBlock(t, p) {
    return data(`cfr/cites/${t}`).then(X => {
      const rows = (X.p || {})[p];
      if (!rows || !rows.length) return '';
      const circ = Object.values(X.p || {}).some(rs => rs.some(r => r[0] !== 'sc'));
      return `<div class="cfrh-block"><h2>Decisions citing it <small>${fmt(rows.length)}</small></h2>
        <p class="muted-line">Decisions on this site that cite ${esc(t)} CFR Part ${esc(p)}, most citations first. An older decision may cite an earlier version of the part.</p>
        <ul class="mini-list cfrh-cases">${rows.slice(0, SHOW_CASES).map(caseLi(t, p)).join('')}</ul>${rows.length > SHOW_CASES ? `<button class="linkish" data-more-cases>Show all ${fmt(rows.length)}</button>` : ''}
        <p class="attrib">Citations found in the opinions' text (Supreme Court opinions since 1936${circ ? ' and courts of appeals decisions' : ''}); a section is listed only when today's part still has it.</p></div>`;
    }).catch(() => '');
  }
  function part(t, p, loc) {
    local = loc;
    const here = location.hash, still = () => location.hash === here;
    const top = document.getElementById('cfr-more');
    if (top && still()) {
      top.innerHTML = `<p class="muted-line cfrh-hist-link"><a href="${histHref(t, p)}">History, earlier versions and annual editions of this part →</a></p>`;
      if (C.follow) C.follow(top.querySelector('.cfrh-hist-link'), 'r', `${t}/${p}`, `${t} CFR Part ${p}`);
    }
    Promise.all([statutesBlock(t, p), casesBlock(t, p)]).then(([s, c]) => {
      const el = document.getElementById('cfr-links');
      if (!el || !still() || !(s || c)) return;
      el.innerHTML = s + c;
      el.querySelectorAll('[data-more-auth]').forEach(b => b.addEventListener('click', () => data(`cfr/auth/${t}`).then(A => {
        const ut = b.dataset.moreAuth, secs = ((A.p[p] || []).find(r => r[0] === ut) || [, []])[1];
        b.parentNode.innerHTML = secs.map(s => `<a class="tag" href="#/code/${esc(ut)}/${esc(s)}">${esc(ut)} U.S.C. § ${esc(s)}</a>`).join(' ');
      })));
      const mc = el.querySelector('[data-more-cases]');
      if (mc) mc.addEventListener('click', () => data(`cfr/cites/${t}`).then(X => {
        el.querySelector('.cfrh-cases').innerHTML = (X.p[p] || []).map(caseLi(t, p)).join('');
        mc.remove();
      }));
    });
  }

  /* ------------------------------------------------------------ #/code/cfr/<title>/<part>/history */
  function history(t, p, params, head, loc) {
    local = loc;
    const here = location.hash, still = () => location.hash === here;
    const a0 = params.get('a') || '', b0 = params.get('b') || '', s0 = params.get('s') || '';
    const from = params.get('from') || '', to = params.get('to') || '', all = params.get('all') === '1';
    app.innerHTML = `<div class="fade-in code-sec">${head(`<a href="#/code">Statutes</a><span>/</span><a href="${ROOT}">Federal regulations</a><span>/</span><a href="${ROOT}/${esc(t)}">Title ${esc(t)}</a><span>/</span><a href="${partHref(t, p)}">Part ${esc(p)}</a>`,
        `<span class="code-cite">${esc(t)} CFR Part ${esc(p)}</span>History and versions`, '')}
      <section class="section">
        <p class="muted-line"><a href="${partHref(t, p)}">← Back to the text of the part</a></p>
        <details class="cfrh-dates"><summary>Which date is which</summary>
          <ul><li><b>Effective</b>: the day a change took, or takes, legal effect. The eCFR calls it the amendment date, and its history is kept by that date.</li>
          <li><b>Published</b>: the day the Federal Register printed the rule, often weeks before it takes effect. For significant rules, the part's page lists both dates under "Rulemaking in the Federal Register"; every rule's Federal Register page has them. Below, "posted" is the day the eCFR itself added a version, shown when it differs from the effective date.</li>
          <li><b>Compliance</b> dates, when a rule gives regulated parties extra time, are set in the rule's own preamble in the Federal Register and are not recorded here.</li>
          <li><b>Revised as of</b>: the date an annual printed edition states its text as of (January 1 for titles 1 to 16, April 1 for 17 to 27, July 1 for 28 to 41, October 1 for 42 to 50).</li></ul></details>
        <div class="cfrh-block" id="cfrh-changes"><h2>Changes since January 2017</h2><p class="muted-line">Asking the eCFR…</p></div>
        <div class="cfrh-block" id="cfrh-compare"><h2>Compare two versions</h2>
          <p class="muted-line">Pick any two dates from January 3, 2017 on. The eCFR's text for each date is fetched and compared section by section.</p>
          <form class="code-tools cfrh-form" id="cfrh-form">
            <label>Earlier <input type="date" class="input" name="a" min="${FIRST}" value="${esc(a0)}" required></label>
            <label>Later <input type="date" class="input" name="b" min="${FIRST}" value="${esc(b0)}" required></label>
            <label>Section <input type="text" class="input" name="s" placeholder="all, or e.g. ${esc(p)}.1" value="${esc(s0)}" size="10"></label>
            <button class="btn btn-ghost">Compare</button></form>
          <div id="cfrh-diff"></div></div>
        <div class="cfrh-block" id="cfrh-editions"><h2>Annual editions, 1996 on</h2><p class="muted-line">Loading…</p></div>
        <p class="attrib">Change history and dated text: the eCFR's version history (ecfr.gov, Office of the Federal Register; an editorial compilation, not the official edition), fetched when you open this page. Annual editions: the official Code of Federal Regulations on GovInfo (Office of the Federal Register and Government Publishing Office; public domain). Between two annual editions a part may have changed several times; between January 2017 and today the eCFR shows every change, but nothing here shows the text on a date before 2017 except the annual editions.</p>
      </section></div>`;

    /* 1. change history */
    Promise.all([versions(t, p), latest(t)]).then(([vs, up]) => {
      const el = document.getElementById('cfrh-changes');
      if (!el || !still()) return;
      const { base, rows } = changes(vs);
      const now = today();
      const draw = () => {
        const f = el.querySelector('[name=from]').value, tt = el.querySelector('[name=to]').value, any = el.querySelector('[name=all]').checked;
        const shown = rows.filter(r => (!f || r.d >= f) && (!tt || r.d <= tt) && (any || r.subst));
        const list = el.querySelector('.cfrh-list');
        list.innerHTML = shown.map(r => {
          const secs = [...r.secs.keys()];
          const future = r.d > now;
          return `<li class="${future ? 'cfrh-future' : ''}"><div class="cfrh-when"><b>${future ? 'Takes effect' : 'Effective'} ${fd(r.d)}</b>${r.issue && r.issue !== r.d ? ` <span>posted to the eCFR ${fd(r.issue)}</span>` : ''}${r.subst ? '' : ' <span class="fr-chip end">editorial</span>'}${r.removed ? ` <span class="fr-chip end">${fmt(r.removed)} removed</span>` : ''}</div>
            <div class="m">${fmt(secs.length)} section${secs.length === 1 ? '' : 's'}: ${secs.slice(0, 10).map(s => /^\d/.test(s) ? `<a href="${partHref(t, p, s)}">§ ${esc(s)}</a>` : esc(s)).join(', ')}${secs.length > 10 ? `, and ${fmt(secs.length - 10)} more` : ''}</div>
            <div class="m">${r.d > FIRST && !future ? `<a href="${histHref(t, p, { a: dayBefore(r.d), b: r.d <= up ? r.d : up, s: secs.length === 1 && /^\d/.test(secs[0]) ? secs[0] : '' })}" data-cmp>Compare with the day before</a> · ` : ''}<a href="${ecfrOn(t, p, r.d <= up ? r.d : up)}" target="_blank" rel="noopener">This version on ecfr.gov ↗</a></div></li>`;
        }).join('') || '<li class="muted-line">No change matches these filters.</li>';
        el.querySelector('.cfrh-count').textContent = `${fmt(shown.length)} of ${fmt(rows.length)} change dates`;
        list.querySelectorAll('[data-cmp]').forEach(a => a.addEventListener('click', () => setTimeout(() => document.getElementById('cfrh-compare')?.scrollIntoView(), 50)));
      };
      const fut = rows.filter(r => r.d > now);
      el.innerHTML = `<h2>Changes since January 2017</h2>
        <p class="muted-line">${rows.length ? `The eCFR records ${fmt(rows.length)} date${rows.length === 1 ? '' : 's'} on which this part changed since its history began on January 3, 2017${rows[0] ? `, most recently effective ${fd(rows.find(r => r.d <= now)?.d || rows[0].d)}` : ''}.` : 'The eCFR records no change to this part since its history began on January 3, 2017.'}
        ${base.secs.size ? ` Before then, only the latest change to each section is recorded: the text in force on January 3, 2017 was last amended ${base.last ? 'on or before ' + fd(base.last) : 'earlier'}.` : ''} The eCFR is current to ${fd(up)}.</p>
        ${fut.length ? `<p class="code-hold">${fmt(fut.length)} change${fut.length === 1 ? ' has' : 's have'} been published but ${fut.length === 1 ? 'does' : 'do'} not take effect until ${fd(fut[fut.length - 1].d)}${fut.length > 1 ? ' or later' : ''}. The text on the part's page does not include ${fut.length === 1 ? 'it' : 'them'}.</p>` : ''}
        <form class="code-tools cfrh-filter" onsubmit="return false">
          <label>Effective from <input type="date" class="input" name="from" value="${esc(from)}"></label>
          <label>to <input type="date" class="input" name="to" value="${esc(to)}"></label>
          <label class="cfrh-check"><input type="checkbox" name="all"${all ? ' checked' : ''}> Include editorial changes</label>
          <span class="muted-line cfrh-count"></span></form>
        <ul class="mini-list cfrh-list"></ul>`;
      el.querySelectorAll('.cfrh-filter input').forEach(i => i.addEventListener('change', () => {
        draw();
        const f = el.querySelector('[name=from]').value, tt = el.querySelector('[name=to]').value, any = el.querySelector('[name=all]').checked;
        const q = new URLSearchParams((location.hash.split('?')[1]) || '');
        [['from', f], ['to', tt], ['all', any ? '1' : '']].forEach(([k, v]) => v ? q.set(k, v) : q.delete(k));
        history_replace(`${histHref(t, p)}${q.toString() ? '?' + q : ''}`);
      }));
      draw();
      const form = document.getElementById('cfrh-form');
      if (form) {
        const { a, b } = form.elements, last = rows.find(r => r.d <= up && r.d > FIRST);
        a.max = b.max = up;
        if (!b.value) b.value = up;
        if (!a.value) a.value = last ? dayBefore(last.d) : FIRST;
      }
    }).catch(e => {
      const el = document.getElementById('cfrh-changes');
      if (el && still()) el.innerHTML = `<h2>Changes since January 2017</h2><p class="muted-line">${e.message === 'not found' ? "The eCFR has no history for this part (it may have been added or renumbered recently)." : "Couldn't reach the eCFR just now."} <a href="https://www.ecfr.gov/recent-changes?search%5Btitle%5D=${esc(t)}" target="_blank" rel="noopener">Recent changes on ecfr.gov ↗</a></p>`;
    });

    /* 2. compare */
    const runCompare = (a, b, s) => {
      const out = document.getElementById('cfrh-diff');
      if (!out) return;
      if (!a || !b) { out.innerHTML = ''; return; }
      if (a < FIRST || b < FIRST) { out.innerHTML = '<p class="code-status">The eCFR has dated text from January 3, 2017 on. For earlier years, use the annual editions below.</p>'; return; }
      if (a > b) [a, b] = [b, a];
      out.innerHTML = '<p class="muted-line">Fetching both versions from the eCFR…</p>';
      // a very long part (26 CFR Part 1, 40 CFR Part 52 ...) is compared one section at a time
      const size = s ? Promise.resolve(0) : versions(t, p).then(vs => new Set(vs.map(v => v.identifier)).size).catch(() => 0);
      size.then(n => {
        if (n > BIG) throw new Error('big');
        return Promise.all([fullText(t, p, a, s), fullText(t, p, b, s)]);
      }).then(([xa, xb]) => {
        if (!still()) return;
        if (xa.length + xb.length > 9e6) { out.innerHTML = `<p class="code-status">This part is too long to compare whole in the browser. Type a section number and compare again.</p>`; return; }
        const { rows, same, pending } = compare(sectionsOf(xa), sectionsOf(xb));
        const frLink = x => esc(x).replace(/(\d+) FR (\d+)/, (m, v, pg) => `<a href="https://www.govinfo.gov/link/fr/${v}/${pg}" target="_blank" rel="noopener">${m}</a>`);
        const note = (d, xs) => xs.length ? `<p class="code-hold">On ${fd(d)} the eCFR noted ${xs.length === 1 ? 'an amendment' : 'amendments'} not yet in effect: ${xs.map(x => frLink(x.replace(/^Link to an? /i, '').replace(/\.$/, ''))).join('; ')}.</p>` : '';
        const lab = { added: 'Added', removed: 'Removed', changed: 'Changed' };
        out.innerHTML = `<p class="muted-line"><b>${fd(a)}</b> to <b>${fd(b)}</b>${s ? `, § ${esc(s)}` : ''}: ${rows.length ? `${fmt(rows.filter(r => r.k === 'changed').length)} changed, ${fmt(rows.filter(r => r.k === 'added').length)} added, ${fmt(rows.filter(r => r.k === 'removed').length)} removed` : 'no difference in the text'}${same ? `; ${fmt(same)} unchanged` : ''}. <a href="https://www.ecfr.gov/compare/${esc(b)}/to/${esc(a)}/title-${esc(t)}/${s ? 'section-' + encodeURIComponent(s) : 'part-' + encodeURIComponent(p)}" target="_blank" rel="noopener">The same comparison on ecfr.gov ↗</a></p>
          ${note(a, pending[0])}${note(b, pending[1])}
          ${rows.map(r => `<div class="cfrh-sec cfrh-${r.k}"><h3><span class="fr-chip ${r.k === 'changed' ? 'final' : 'end'}">${lab[r.k]}</span> ${esc((r.y || r.x).h || r.id)}</h3>
            ${r.k === 'changed' ? (r.x.h !== r.y.h ? `<p class="cfrh-head">Heading: ${wordDiff(r.x.h, r.y.h)}</p>` : '') + paraDiff(r.x.paras, r.y.paras)
              : r.k === 'added' ? r.y.paras.slice(0, 40).map(x => `<p class="cfrh-ins"><ins>${esc(x)}</ins></p>`).join('') + (r.y.paras.length > 40 ? `<p class="cfrh-same">and ${fmt(r.y.paras.length - 40)} more paragraphs</p>` : '')
              : `<p class="muted-line">Not in the part on ${fd(b)}.</p>`}</div>`).join('')}
          <p class="attrib">Tables are compared row by row; figures and formulas appear only on ecfr.gov.</p>`;
      }).catch(e => { if (still()) out.innerHTML = e.message === 'big' ? '<p class="code-status">This part has too many sections to compare whole in the browser. Type a section number and compare again.</p>' : `<p class="code-status">${e.message === 'not found' ? `The eCFR has no text for ${s ? '§ ' + esc(s) : 'this part'} on one of those dates.` : "Couldn't get the text from the eCFR just now. Try again, or use ecfr.gov's own comparison."}</p>`; });
    };
    document.getElementById('cfrh-form').addEventListener('submit', e => {
      e.preventDefault();
      const f = e.target.elements, q = new URLSearchParams((location.hash.split('?')[1]) || ''), sec = f.s.value.trim().replace(/^§\s*/, '');
      [['a', f.a.value], ['b', f.b.value], ['s', sec]].forEach(([k, v]) => v ? q.set(k, v) : q.delete(k));
      history_replace(`${histHref(t, p)}?${q}`);
      runCompare(f.a.value, f.b.value, sec);
    });
    // links from the change list set ?a=&b= and land here again: compare at once
    if (a0 && b0) runCompare(a0, b0, s0);

    /* 3. annual editions */
    data(`cfr/editions/${t}`).then(E => {
      const el = document.getElementById('cfrh-editions');
      if (!el || !still()) return;
      const rows = editionRows(E, t, p), years = Object.keys(E.y || {});
      const li = r => {
        const reprint = r.vols.every(v => v[3] && v[3].slice(0, 4) < r.y);
        const rev = r.vols.map(v => v[3]).filter(Boolean).sort().pop() || '';
        return `<li><div class="cfrh-when"><b>${esc(r.y)} edition</b> <span>revised as of ${rev ? fd(rev) : esc(NOMINAL_TXT(t) + ', ' + r.y)}</span>${reprint ? ` <span class="fr-chip end">reprint of the ${esc(rev.slice(0, 4))} text</span>` : ''}</div>
          <div class="m">${r.vols.map(v => `${r.vols.length > 1 ? `Volume ${esc(v[0])} (${esc(v[1].replace(/\s+/g, ' '))}): ` : ''}<a href="${GI}content/pkg/${pkg(t, r.y, v[0])}/pdf/${pkg(t, r.y, v[0])}-part${encodeURIComponent(p)}.pdf" target="_blank" rel="noopener">PDF ↗</a> · <a href="${GI}content/pkg/${pkg(t, r.y, v[0])}/xml/${pkg(t, r.y, v[0])}-part${encodeURIComponent(p)}.xml" target="_blank" rel="noopener">XML ↗</a> · <a href="${GI}app/details/${pkg(t, r.y, v[0])}/${pkg(t, r.y, v[0])}-part${encodeURIComponent(p)}" target="_blank" rel="noopener">GovInfo page ↗</a>`).join('<br>')}</div></li>`;
      };
      const missing = years.length ? [] : ['all'];
      const SHOW = 12;
      el.innerHTML = `<h2>Annual editions, ${esc(years[0] || '1996')} on</h2>
        <p class="muted-line">${rows.length ? `The official printed CFR, revised once a year as of ${esc(NOMINAL_TXT(t))} for Title ${esc(t)}. ${fmt(rows.length)} edition${rows.length === 1 ? '' : 's'} on GovInfo hold this part. When nobody amended a volume during a year, the next edition reprints it with the old date; those are marked.` : `GovInfo's annual editions don't show which volume holds Part ${esc(p)}${missing.length ? '' : ` (Title ${esc(t)} is on GovInfo for ${esc(years[0])} to ${esc(years[years.length - 1])})`}. <a href="${GI}app/collection/cfr" target="_blank" rel="noopener">Browse the editions on GovInfo ↗</a>`}</p>
        ${rows.length ? `<ul class="mini-list cfrh-list">${rows.slice(0, SHOW).map(li).join('')}</ul>${rows.length > SHOW ? `<button class="linkish" data-more-ed>Show all ${fmt(rows.length)} editions</button>` : ''}` : ''}
        ${rows.length && years[0] === '1996' && !rows.some(r => r.y === '1996') ? `<p class="muted-line">GovInfo's 1996 edition covers only some titles.</p>` : ''}
        ${rows.length && years[years.length - 1] < String(new Date().getFullYear()) ? `<p class="muted-line">The ${new Date().getFullYear()} edition of Title ${esc(t)} is not on GovInfo yet; the changes list above covers the time since.</p>` : ''}
        <p class="attrib">Volumes and their "revised as of" dates from GovInfo's CFR bulk data, read ${fd(E.built)}. A part's page in an older edition may carry a different heading if the part was renumbered since.</p>`;
      const m = el.querySelector('[data-more-ed]');
      if (m) m.addEventListener('click', () => { el.querySelector('.cfrh-list').innerHTML = rows.map(li).join(''); m.remove(); });
    }).catch(() => {
      const el = document.getElementById('cfrh-editions');
      if (el && still()) el.innerHTML = `<h2>Annual editions</h2><p class="muted-line">The list of annual editions isn't available. <a href="${GI}app/collection/cfr" target="_blank" rel="noopener">Browse them on GovInfo ↗</a></p>`;
    });
  }
  // keep the page's address in step with the filters without reloading the view
  function history_replace(h) { try { window.history.replaceState(null, '', h); } catch (e) { /* file:// or sandboxed */ } }

  /* ------------------------------------------------------------ for the follow box (app-alerts.js): a part's signature */
  // [latest effective date, latest published date, number of change dates] from the eCFR; null if the eCFR can't be reached
  function signature(id) {
    const [t, p] = String(id).split('/');
    return versions(t, p).then(vs => {
      const { rows } = changes(vs);
      const issued = vs.map(v => v.issue_date || '').sort().pop() || '';
      return [rows[0] ? rows[0].d : '', issued, rows.length];
    });
  }

  window.LexCFRMore = { part, history, signature, _test: { changes, sectionsOf, compare, lcs, wordDiff, paraDiff, editionRows } };
})();
