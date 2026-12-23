/* Statutes > Bills that did not become law (Storyboard: New feature ideas 3; PLANS/duet-failed-bills.md).
   Every bill and joint resolution of the 108th to 119th Congresses (2003-2026) that never became law, each shown as a
   proposal: what it would have done (the Congressional Research Service's summary), how far it got, its text versions,
   the amendments offered to it, committee reports, the printed committee hearings that name it (GovInfo's hearing
   records, PLANS/duet-bill-hearings.md), CBO cost estimates, the constitutional authority its sponsor cited, and the
   enacted law where CRS marks a related or identical bill that did pass. Built by scripts/build_failed_bills.py
   from GovInfo's BILLSTATUS bulk data; nothing here is the site's own judgment.
   Routes: #/bills[?c=<congress|all>&st=<min stage>&pa=<policy area>&cl=<clause id>&sj=<subject>&hg=1&q=<words>&s=<sort>]
           (hg=1: only bills named on the cover of a printed hearing)
           #/bill/<congress>/<type>/<number>      e.g. #/bill/118/hr/21
   Data: docs/data/failed-bills.js (LC_BILLS_SUM, counts; "live" turns the pages on once the PC has uploaded the rest)
   and, on the statutes R2 mirror next to the Code (gzip-encoded), usc/bills/idx/<c>.js (one row per bill),
   usc/bills/rec/<c>/<n>.js (the records; a bill is in file fnv1a(id) % 64) and usc/bills/bylaw/<n>.js (bills
   related to each enacted law, for the panel on act pages, docs/app-acts.js). */
(function () {
  'use strict';
  const C = window.LexCore;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const R2 = 'https://statutes.lexconstitutio.com/usc/bills/';
  const base = () => window.LC_BILLS_BASE || R2;
  const NB = 64;
  const GI = 'https://www.govinfo.gov/';
  const CITE = { hr: 'H.R.', s: 'S.', hjres: 'H.J.Res.', sjres: 'S.J.Res.', hres: 'H.Res.', sres: 'S.Res.', hconres: 'H.Con.Res.', sconres: 'S.Con.Res.' };
  const CG = { hr: 'house-bill', s: 'senate-bill', hjres: 'house-joint-resolution', sjres: 'senate-joint-resolution', hres: 'house-resolution', sres: 'senate-resolution', hconres: 'house-concurrent-resolution', sconres: 'senate-concurrent-resolution' };
  const OWN = new Set(['hr', 's', 'hjres', 'sjres']);
  const STAGE_LONG = ['Introduced and referred to committee; went no further', 'A committee acted on it (hearing, markup or report)', 'The House or the Senate passed it, but not both', 'Not in the same form, or not signed', 'The President vetoed it after both chambers passed it'];
  const STAGE_TAG = ['Introduced', 'Committee action', 'Passed one chamber', 'Passed both chambers', 'Vetoed'];
  const MIN_STAGE = [['', 'Any stage'], ['1', 'At least committee action'], ['2', 'Passed at least one chamber'], ['3', 'Passed both chambers'], ['4', 'Vetoed']];
  const ord = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
  const years = c => `${1787 + 2 * c}–${1788 + 2 * c}`;
  const ended = c => `${fmtDate(`${1789 + 2 * c}-01-03`)}`;
  const fmtDate = d => d ? (C.fmtDate ? C.fmtDate(d.slice(0, 10)) : d.slice(0, 10)) : '';

  /* ------------------------------------------------------------ loading */
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('The bill records could not be loaded right now.')); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  const V = () => 'v=' + (window.LC_VER || '');
  function fnv(s) {
    let h = 0x811c9dc5;
    for (const b of new TextEncoder().encode(s)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
    return h >>> 0;
  }
  const bucketOf = key => fnv(key) % NB;
  const summary = () => window.LC_BILLS_SUM ? Promise.resolve(window.LC_BILLS_SUM) : C.loadData('failed-bills', 'LC_BILLS_SUM');
  const isLive = S => !!(S && (S.live || window.LC_BILLS_BASE));
  const index = c => script(`${base()}idx/${c}.js?${V()}`, () => (window.LC_BILLS_IDX || {})[String(c)]);
  const record = id => { const c = id.split('-')[0], b = bucketOf(id); return script(`${base()}rec/${c}/${b}.js?${V()}`, () => (window.LC_BILLS || {})[`${c}/${b}`]).then(B => B[id] || null); };
  const byLaw = law => script(`${base()}bylaw/${bucketOf(law)}.js?${V()}`, () => (window.LC_BILLS_BYLAW || {})[String(bucketOf(law))]).then(B => B[law] || []);

  /* ------------------------------------------------------------ links */
  const billHref = (c, tn) => { const [t, n] = tn.split('-'); return `#/bill/${c}/${t}/${n}`; };
  const billCite = (c, tn) => { const [t, n] = tn.split('-'); return `${CITE[t] || t.toUpperCase()} ${n}`; };
  const cgUrl = (c, t, n) => CG[t] ? `https://www.congress.gov/bill/${ord(+c)}-congress/${CG[t]}/${n}` : '';
  const actHref = law => `#/act/${encodeURIComponent(law)}`;
  const plText = law => { const m = /^(pl|pvtl)-(\d+)-(\d+)$/.exec(law); return m ? `${m[1] === 'pl' ? 'Pub. L.' : 'Priv. L.'} ${m[2]}–${m[3]}` : law; };
  const plUrl = law => { const m = /^(pl|pvtl)-(\d+)-(\d+)$/.exec(law); return m ? `${GI}link/plaw/${m[2]}/${m[1] === 'pl' ? 'public' : 'private'}/${m[3]}?link-type=html` : ''; };
  function reportUrl(cite) {
    const m = /^([HS])\.\s*Rept\.\s*(\d+)-(\d+)(?:\s*,?\s*Part\s*(\d+))?/i.exec(cite || '');
    return m && +m[2] >= 104 ? `${GI}app/details/CRPT-${m[2]}${m[1].toLowerCase()}rpt${m[3]}${m[4] ? '-pt' + m[4] : ''}` : '';
  }
  const amdtUrl = (c, t, n) => ({ hamdt: 'house-amendment', samdt: 'senate-amendment' }[t]) ? `https://www.congress.gov/amendment/${ord(+c)}-congress/${{ hamdt: 'house-amendment', samdt: 'senate-amendment' }[t]}/${n}` : '';
  const amdtCite = (t, n) => `${{ hamdt: 'H.Amdt.', samdt: 'S.Amdt.', suamdt: 'S.UP.Amdt.' }[t] || t.toUpperCase()} ${n}`;
  const ext = (href, label) => `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(label)} ↗</a>`;
  const listHref = p => { const u = new URLSearchParams(); for (const [k, v] of Object.entries(p)) if (v !== '' && v != null) u.set(k, v); const s = u.toString(); return '#/bills' + (s ? '?' + s : ''); };

  function head(crumbs, h1, intro) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/code">Statutes</a><span>/</span>${crumbs}</div><h1>${h1}</h1>${intro ? `<p>${intro}</p>` : ''}${C.codeTabs ? C.codeTabs() : ''}</div>`;
  }
  function notYet() {
    C.app.innerHTML = `<div class="fade-in">${head('<span>Bills that did not become law</span>', 'Bills that did not become law',
      'Every bill and joint resolution introduced in Congress since 2003 that never became law, each with what it would have done and how far it got.')}
      <section class="section"><p class="muted-line">This collection is being loaded onto the site and is not ready yet. Meanwhile, the <a href="#/acts">Acts of Congress</a> pages cover the laws that did pass.</p></section></div>`;
  }
  function failed(e) {
    C.app.innerHTML = `<div class="ui-error-card"><h1>The bills couldn’t load</h1><p>${esc((e && e.message) || 'Please try again.')}</p><div class="ui-error-actions"><button type="button" class="btn btn-primary" onclick="location.reload()">Try again</button><a class="btn btn-ghost" href="#/bills">Bills that did not become law</a></div></div>`;
  }

  const hearUrl = pkg => `${GI}app/details/${encodeURIComponent(pkg)}`;
  const hearPdf = pkg => `${GI}content/pkg/${encodeURIComponent(pkg)}/pdf/${encodeURIComponent(pkg)}.pdf`;
  const hasHearings = S => !!(S && S.hsrc);

  /* ------------------------------------------------------------ #/bills */
  // an index row: [type-n, title, stage, policy area #, introduced, sponsor, cosponsors, [clause ids], [subject #s], flags]
  // flags, one letter each: a proposed constitutional amendment, v a failed vote, o a failed veto override, h named on
  // the cover of a printed hearing, s counted as committee action only because of that hearing
  function matches(row, I, f) {
    if (f.st && row[2] < f.st) return false;
    if (f.hg && !(row[9] || '').includes('h')) return false;
    if (f.pa && I.pa[row[3]] !== f.pa) return false;
    if (f.cl && !row[7].includes(f.cl)) return false;
    if (f.sj) { const want = f.sj.toLowerCase(); if (!row[8].some(i => I.sj[i].toLowerCase() === want)) return false; }
    if (f.words.length) {
      const hay = `${row[1]} ${billCite(0, row[0])} ${row[0].replace('-', ' ')} ${row[5]}`.toLowerCase();
      if (!f.words.every(w => hay.includes(w))) return false;
    }
    return true;
  }
  const SORTS = { new: (a, b) => (b.r[4] || '').localeCompare(a.r[4] || ''), far: (a, b) => b.r[2] - a.r[2] || b.r[6] - a.r[6], cosp: (a, b) => b.r[6] - a.r[6] || b.r[2] - a.r[2] };

  function viewList(params) {
    const app = C.app;
    summary().then(S => {
      if (!isLive(S)) return notYet();
      const cs = S.congress.map(x => x.c), last = cs[cs.length - 1];
      const cParam = params.get('c') || '';
      const f = { c: cParam === 'all' ? 'all' : cs.includes(+cParam) ? +cParam : (cs.includes(last - 1) ? last - 1 : last), st: +(params.get('st') || 0), pa: params.get('pa') || '', cl: params.get('cl') || '', sj: params.get('sj') || '', hg: params.get('hg') === '1' && hasHearings(S) ? 1 : 0, q: (params.get('q') || '').trim(), s: SORTS[params.get('s')] ? params.get('s') : 'far' };
      f.words = f.q.toLowerCase().split(/\s+/).filter(Boolean);
      const total = S.congress.reduce((a, x) => a + x.failed, 0);
      const table = `<div class="fb-table-wrap"><table class="fb-table"><thead><tr><th>Congress</th><th>Introduced</th><th>Became law</th><th>Did not</th><th title="Reached at least committee action">Committee</th><th title="Passed at least one chamber">One chamber</th><th>Both</th><th>Vetoed</th>${hasHearings(S) ? '<th title="Did not become law, and named on the cover of a printed hearing">Hearing</th>' : ''}</tr></thead><tbody>${S.congress.slice().reverse().map(x => `<tr class="${x.c === f.c ? 'on' : ''}"><td><a href="${listHref({ c: x.c })}">${ord(x.c)}</a> <span class="m">${years(x.c)}</span></td><td>${fmt(x.all)}</td><td>${fmt(x.enacted)}</td><td><b>${fmt(x.failed)}</b></td><td>${fmt(x.stage[1])}</td><td>${fmt(x.stage[2])}</td><td>${fmt(x.stage[3])}</td><td>${fmt(x.stage[4])}</td>${hasHearings(S) ? `<td>${x.heard == null ? '' : `<a href="${listHref({ c: x.c, hg: 1 })}">${fmt(x.heard)}</a>`}</td>` : ''}</tr>`).join('')}</tbody></table></div>`;
      const clauses = Object.keys(S.clause).slice(0, 40);
      const paOpts = Object.keys(S.pa).sort();
      app.innerHTML = `<div class="fade-in">${head('<span>Bills that did not become law</span>', 'Bills that did not become law',
        `Every bill and joint resolution introduced in the 108th through 119th Congresses (${years(108).slice(0, 4)}–${years(119).slice(5)}) that never became law: ${fmt(total)} proposals. See what each would have done, how far it got, and the law a related bill became. These are proposals, not law.`)}
        <section class="section">
          <form class="code-search fb-form" data-fb-search>
            <input type="search" name="q" class="input" value="${esc(f.q)}" placeholder="Words in the title, a bill number (H.R. 21) or a sponsor" aria-label="Search bills">
            <button class="btn btn-primary">Search</button>
            <div class="fb-filters">
              <select class="input" name="c" aria-label="Congress"><option value="all"${f.c === 'all' ? ' selected' : ''}>All Congresses</option>${cs.slice().reverse().map(c => `<option value="${c}"${c === f.c ? ' selected' : ''}>${ord(c)} Congress (${years(c)})</option>`).join('')}</select>
              <select class="input" name="st" aria-label="How far it got">${MIN_STAGE.map(([v, l]) => `<option value="${v}"${String(f.st || '') === v ? ' selected' : ''}>${l}</option>`).join('')}</select>
              ${hasHearings(S) ? `<select class="input" name="hg" aria-label="Hearings"><option value="">With or without a hearing</option><option value="1"${f.hg ? ' selected' : ''}>Had a printed hearing</option></select>` : ''}
              <select class="input" name="pa" aria-label="Policy area"><option value="">Any policy area</option>${paOpts.map(p => `<option${p === f.pa ? ' selected' : ''}>${esc(p)}</option>`).join('')}</select>
              <select class="input" name="cl" aria-label="Constitutional authority cited"><option value="">Any constitutional authority</option>${clauses.map(cl => `<option value="${esc(cl)}"${cl === f.cl ? ' selected' : ''}>${esc(S.names[cl] || cl)}</option>`).join('')}</select>
              <select class="input" name="s" aria-label="Order"><option value="far"${f.s === 'far' ? ' selected' : ''}>Furthest along first</option><option value="new"${f.s === 'new' ? ' selected' : ''}>Newest first</option><option value="cosp"${f.s === 'cosp' ? ' selected' : ''}>Most cosponsors first</option></select>
              ${f.sj ? `<input type="hidden" name="sj" value="${esc(f.sj)}"><a class="chip on" href="${listHref({ c: f.c, st: f.st || '', pa: f.pa, cl: f.cl, hg: f.hg || '', q: f.q, s: f.s === 'far' ? '' : f.s })}" title="Remove this subject">Subject: ${esc(f.sj)} ✕</a>` : ''}
            </div>
          </form>
          <div id="fb-results"><p class="muted-line">Loading the ${f.c === 'all' ? 'bills of every Congress' : ord(f.c) + ' Congress'}…</p></div>
          <details class="fb-about"><summary>Bills by Congress</summary>${table}<p class="muted-line">Bills (H.R., S.) and joint resolutions (H.J.Res., S.J.Res.) only: simple and concurrent resolutions never go to the President. "Became law" counts public and private laws. The ${ord(S.current)} Congress is still sitting until ${ended(S.current)}, so its bills may yet pass. Constitutional authority statements are required of House bills since 2011 (112th Congress); the clause filter reads them.${hasHearings(S) ? ' "Hearing" counts the bills that GovInfo\'s record of a printed hearing or markup names on its cover. Committees print many hearings months or years later, and some never, so recent Congresses have fewer.' : ''}</p></details>
          <p class="attrib">Bill status, text versions and actions: GovInfo bulk data (U.S. Government Publishing Office) from the Library of Congress; summaries, policy areas and subject terms by the Congressional Research Service; cost estimates by the Congressional Budget Office${hasHearings(S) ? '; printed hearings: GovInfo\'s Congressional Hearings collection (U.S. Government Publishing Office)' : ''}. Public domain. Built ${esc(fmtDate(S.built))}.</p>
        </section></div>`;
      const form = app.querySelector('[data-fb-search]');
      const go = () => { const d = new FormData(form); location.hash = listHref({ c: d.get('c'), st: d.get('st'), pa: d.get('pa'), cl: d.get('cl'), sj: d.get('sj') || '', hg: d.get('hg') || '', q: (d.get('q') || '').trim(), s: d.get('s') === 'far' ? '' : d.get('s') }); };
      form.addEventListener('submit', e => { e.preventDefault(); go(); });
      form.querySelectorAll('select').forEach(s => s.addEventListener('change', go));
      const tk = location.hash;
      const list = f.c === 'all' ? cs : [f.c];
      const out = document.getElementById('fb-results');
      const hits = [];
      let done = 0;
      const step = () => {
        if (location.hash !== tk) return;
        if (done >= list.length) return show();
        const c = list[done];
        index(c).then(I => {
          for (const r of I.rows) if (matches(r, I, f)) hits.push({ c, r, I });
          done++;
          if (list.length > 1 && out) out.innerHTML = `<p class="muted-line">Searching… ${done} of ${list.length} Congresses, ${fmt(hits.length)} found so far.</p>`;
          step();
        }).catch(e => { if (out) out.innerHTML = `<p class="muted-line">${esc(e.message)} <a href="javascript:location.reload()">Try again</a>.</p>`; });
      };
      let shown = 200;
      const show = () => {
        if (location.hash !== tk || !out) return;
        hits.sort(SORTS[f.s]);
        const n = hits.length;
        out.innerHTML = n ? `<h2>${fmt(n)} bill${n === 1 ? '' : 's'} <small>${f.c === 'all' ? 'all Congresses' : ord(f.c) + ' Congress'}</small></h2>
          <ul class="code-hits fb-hits">${hits.slice(0, shown).map(rowHtml).join('')}</ul>
          ${n > shown ? `<p><button type="button" class="btn btn-ghost" data-fb-more>Show ${fmt(Math.min(200, n - shown))} more</button></p>` : ''}`
          : `<p class="muted-line">No bill that did not become law matches. Try fewer words${f.c === 'all' ? '' : `, <a href="${listHref({ c: 'all', st: f.st || '', pa: f.pa, cl: f.cl, sj: f.sj, hg: f.hg || '', q: f.q })}">every Congress</a>`} or another filter.</p>`;
        const more = out.querySelector('[data-fb-more]');
        if (more) more.addEventListener('click', () => { shown += 200; show(); });
      };
      step();
    }).catch(failed);
  }

  function rowHtml(h) {
    const { c, r, I } = h;
    const flags = r[9] || '';
    return `<li><div><a href="${billHref(c, r[0])}"><b>${esc(billCite(c, r[0]))}</b> ${esc(r[1])}</a>
      <div class="m">${ord(c)} Congress · ${esc(r[5] || 'no sponsor listed')}${r[4] ? ' · introduced ' + esc(fmtDate(r[4])) : ''}${r[6] ? ` · ${fmt(r[6])} cosponsor${r[6] === 1 ? '' : 's'}` : ''}${I.pa[r[3]] ? ' · ' + esc(I.pa[r[3]]) : ''}</div></div>
      <em><span class="tag fb-st fb-st${r[2]}">${STAGE_TAG[r[2]]}</span>${flags.includes('h') ? ' <span class="tag">Hearing</span>' : ''}${flags.includes('a') ? ' <span class="tag">Constitutional amendment</span>' : ''}</em></li>`;
  }

  /* ------------------------------------------------------------ #/bill/<c>/<type>/<n> */
  function viewBill(seg) {
    const c = +seg[1], t = String(seg[2] || '').toLowerCase(), n = String(seg[3] || '').replace(/\D/g, '');
    const id = `${c}-${t}-${n}`;
    C.app.innerHTML = '<p class="muted-line">Loading the bill…</p>';
    summary().then(S => {
      if (!isLive(S)) return notYet();
      if (!OWN.has(t) || !S.congress.some(x => x.c === c) || !n) return missing(c, t, n);
      return record(id).then(R => R ? render(R, S) : missing(c, t, n));
    }).catch(failed);
  }

  function missing(c, t, n) {
    const cite = `${CITE[t] || t.toUpperCase()} ${n}`;
    const cg = cgUrl(c, t, n);
    C.app.innerHTML = `<div class="fade-in prose"><div class="crumbs"><a href="#/code">Statutes</a><span>/</span><a href="#/bills">Bills that did not become law</a></div><h1>${esc(cite)}, ${ord(c)} Congress</h1>
      <p>This bill is not in the collection. It may have become law (find it among the <a href="#/acts?q=${encodeURIComponent(cite)}">Acts of Congress</a>), or it may be a resolution or from a Congress before 2003.${cg ? ` Congress.gov has every bill: ${ext(cg, cite + ' at Congress.gov')}.` : ''}</p>
      <p><a class="btn btn-ghost" href="#/bills">Find a bill</a></p></div>`;
  }

  function render(R, S) {
    const app = C.app, c = R.c;
    document.title = `${R.cite} (${ord(c)} Congress): ${R.short || R.title} · Lex Constitutio`;
    const enacted = (R.rel || []).filter(r => r[4]);
    const pending = c === S.current;
    const fate = pending
      ? `It has not become law so far. The ${ord(c)} Congress sits until ${ended(c)}; a bill not passed by then dies.`
      : `It died when the ${ord(c)} Congress ended on ${ended(c)}.`;
    const status = `<div class="fb-status"><p><b>A proposal, not law.</b> ${esc(fate)} How far it got: <span class="tag fb-st fb-st${R.stage}">${STAGE_TAG[R.stage]}</span> ${esc(STAGE_LONG[R.stage])}.</p>
      ${R.latest && R.latest[1] ? `<p class="m">Last action${R.latest[0] ? ', ' + esc(fmtDate(R.latest[0])) : ''}: ${esc(R.latest[1])}</p>` : ''}
      ${(R.flags || []).includes('amend') ? '<p class="m">A proposed amendment to the Constitution. Had two-thirds of each House approved it, it would have gone to the states for ratification, not to the President.</p>' : ''}
      ${(R.flags || []).includes('vote') ? '<p class="m">The record shows a vote on it or on a motion about it that failed; see the steps below.</p>' : ''}</div>`;
    const sections = [];
    if (enacted.length) sections.push(`<h2>A related bill became law</h2><p class="muted-line">The Congressional Research Service marks ${enacted.length === 1 ? 'this bill' : 'these bills'} as related to this one, and ${enacted.length === 1 ? 'it' : 'they'} became law. "Identical bill" means the same text was introduced in the other chamber; "related bill" can mean anything from shared provisions to a later version, so compare the texts before relying on it.</p>
      <ul class="mini-list">${enacted.map(r => `<li><a class="t" href="${actHref(r[4])}">${esc(plText(r[4]))}</a> <span class="m">from ${esc(billCite(r[0], r[1]))}, ${ord(r[0])} Congress: ${esc(r[2])} · ${esc(r[3] || 'related')} · ${ext(plUrl(r[4]), 'text at GovInfo')}</span></li>`).join('')}</ul>`);
    if (R.summary) sections.push(`<h2>What it would have done</h2><p class="m">Summary by the Congressional Research Service${R.summary.v ? `, of the version ${esc(R.summary.v.toLowerCase())}` : ''}${R.summary.d ? ` (${esc(fmtDate(R.summary.d))})` : ''}.</p><div class="fb-summary">${esc(R.summary.t)}</div>`);
    else sections.push(`<h2>What it would have done</h2><p class="muted-line">The Congressional Research Service wrote no summary of this bill. Its title: ${esc(R.official || R.title)}</p>`);
    if (R.text && R.text.length) sections.push(`<h2>Text <small>${fmt(R.text.length)} version${R.text.length === 1 ? '' : 's'}</small></h2><ul class="mini-list">${R.text.map(v => `<li>${ext(`${GI}app/details/BILLS-${v[2]}`, v[0])}${v[1] ? ` <span class="m">${esc(fmtDate(v[1]))}</span>` : ''}</li>`).join('')}</ul>`);
    const H = R.hear || {};
    if (H.on && H.on.length) sections.push(`<h2>Hearings on it <small>${fmt(H.on.length)}</small></h2><p class="muted-line">Printed hearings and markups whose cover names this bill, as GovInfo's record of each one reads it. A hearing may have taken up other bills too.${H.on.some(h => R.intro && (h[5] || h[2]) && (h[5] || h[2]) < R.intro) ? ' Some were held before the bill was introduced.' : ''}${(R.flags || []).includes('stage-from-hearing') ? ' The bill status record lists no committee step, so the hearing is what counts it as committee action here.' : ''}</p><ul class="mini-list fb-hear">${H.on.map(hearHtml).join('')}</ul>`);
    if (H.nin) sections.push(`<h2>Mentioned in other hearings <small>${fmt(H.nin)}</small></h2><details class="lh-more"${H.nin <= 3 && !(H.on && H.on.length) ? ' open' : ''}><summary>Show the hearings</summary><p class="muted-line">Printed hearings that give this bill's number and title in their text, not on the cover. ${H.nin > H.in.length ? `The first ${fmt(H.in.length)} by date. ` : ''}Nomination hearings are left out.</p><ul class="mini-list fb-hear">${H.in.map(hearHtml).join('')}</ul></details>`);
    if (R.actions && R.actions.length) sections.push(`<h2>Steps it took <small>${fmt(R.nact || R.actions.length)}</small></h2><ul class="lh-list fb-actions">${R.actions.map(a => `<li><b>${esc(fmtDate(a[0]))}</b> ${esc(a[1])}</li>`).join('')}</ul>${R.nact > R.actions.length ? `<p class="m">The last ${fmt(R.actions.length)} steps; Congress.gov lists them all.</p>` : ''}`);
    if (R.amdt && R.amdt.length) sections.push(`<h2>Amendments offered <small>${fmt(R.amdt.length)}</small></h2><details class="lh-more"${R.amdt.length <= 8 ? ' open' : ''}><summary>Show the amendments</summary><ul class="mini-list fb-amdt">${R.amdt.map(a => { const u = amdtUrl(c, a[0], a[1]); return `<li>${u ? ext(u, amdtCite(a[0], a[1])) : esc(amdtCite(a[0], a[1]))}${a[3] ? ` <span class="m">${esc(a[3])}</span>` : ''}<div>${esc(a[2] || '')}</div>${a[5] ? `<div class="m">${a[4] ? esc(fmtDate(a[4])) + ': ' : ''}${esc(a[5])}</div>` : ''}</li>`; }).join('')}</ul></details>`);
    if (R.reports && R.reports.length) sections.push(`<h2>Committee reports</h2><ul class="mini-list">${R.reports.map(r => { const u = reportUrl(r); return `<li>${u ? ext(u, r) : esc(r)}</li>`; }).join('')}</ul>`);
    if (R.cbo && R.cbo.length) sections.push(`<h2>Cost estimates</h2><ul class="mini-list">${R.cbo.map(x => `<li>${ext(x[1], 'Congressional Budget Office' + (x[0] ? ', ' + fmtDate(x[0]) : ''))}${x[2] ? `<div class="m">${esc(x[2])}</div>` : ''}</li>`).join('')}</ul>`);
    if (R.stmt) sections.push(`<h2>Constitutional authority</h2><p class="muted-line">The sponsor's statement of the power Congress would use, as printed in the Congressional Record.${R.clauses && R.clauses.length ? ' The clauses it names are linked; matching is by the article, section and clause numbers in the statement.' : ''}</p><blockquote class="fb-stmt">${esc(R.stmt)}</blockquote>${R.clauses && R.clauses.length ? `<p>${R.clauses.map(cl => `<a class="chip" href="#/corner/constitution?c=${encodeURIComponent(cl)}">${esc(S.names[cl] || cl)}</a> <a class="m" href="${listHref({ c, cl })}">other bills citing it</a>`).join(' · ')}</p>` : ''}`);
    const rel = (R.rel || []).filter(r => !r[4]);
    if (rel.length) sections.push(`<h2>Related bills <small>${fmt(rel.length)}</small></h2><details class="lh-more"${rel.length <= 6 ? ' open' : ''}><summary>Show the related bills</summary><ul class="mini-list">${rel.map(r => { const tp = r[1].split('-')[0], nn = r[1].split('-')[1]; const href = OWN.has(tp) && S.congress.some(x => x.c === r[0]) ? billHref(r[0], r[1]) : ''; const lab = `${billCite(r[0], r[1])}${r[0] !== c ? ', ' + ord(r[0]) + ' Congress' : ''}`; return `<li>${href ? `<a class="t" href="${href}">${esc(lab)}</a>` : cgUrl(r[0], tp, nn) ? ext(cgUrl(r[0], tp, nn), lab) : esc(lab)} <span class="m">${esc(r[3] || 'related')}</span><div>${esc(r[2])}</div></li>`; }).join('')}</ul></details>`);
    const cg = cgUrl(c, R.type, R.n);
    app.innerHTML = `<div class="fade-in"><div class="article act-page fb-page">
      <div>
        <div class="crumbs"><a href="#/code">Statutes</a><span>/</span><a href="#/bills">Bills that did not become law</a><span>/</span><a href="${listHref({ c })}">${ord(c)} Congress</a></div>
        <h1>${esc(R.short || R.title)}</h1>
        <div class="publine">${esc(R.cite)} · ${ord(c)} Congress (${years(c)})${R.intro ? ' · introduced ' + esc(fmtDate(R.intro)) : ''}</div>
        ${R.short && R.title !== R.short ? `<p class="m">${esc(R.title)}</p>` : ''}
        ${status}
        ${sections.join('')}
        <p class="attrib">Bill status, actions and text versions: GovInfo bulk data (U.S. Government Publishing Office) from the Library of Congress; summary, policy area and subjects by the Congressional Research Service; cost estimates by the Congressional Budget Office.${R.hear ? ' Hearings: GovInfo\'s Congressional Hearings collection, matched by the bill numbers GovInfo records for each printed hearing.' : ''} Public domain. Stages are read from the recorded actions${(R.flags || []).includes('stage-from-hearing') ? ' and the hearings' : ''}; Congress.gov has the full record.</p>
      </div>
      <aside>
        <div class="panel"><h4>Details</h4><dl class="kv">
          <dt>Bill</dt><dd>${esc(R.cite)}, ${ord(c)} Congress</dd>
          ${R.sponsor ? `<dt>Sponsor</dt><dd>${esc(R.sponsor)}</dd>` : ''}
          <dt>Cosponsors</dt><dd>${fmt(R.cosp)}</dd>
          ${R.intro ? `<dt>Introduced</dt><dd>${esc(fmtDate(R.intro))}</dd>` : ''}
          ${R.committees && R.committees.length ? `<dt>Committees</dt><dd>${R.committees.map(esc).join('; ')}</dd>` : ''}
          ${R.pa ? `<dt>Policy area</dt><dd><a href="${listHref({ c, pa: R.pa })}">${esc(R.pa)}</a></dd>` : ''}
        </dl></div>
        ${R.subj && R.subj.length ? `<div class="panel"><h4>Subjects</h4><p class="fb-subj">${R.subj.map(s => `<a class="chip" href="${listHref({ c, sj: s })}">${esc(s)}</a>`).join(' ')}</p><p class="m">Terms assigned by the Congressional Research Service. Each one lists the other bills of this Congress with that subject that did not become law.</p></div>` : ''}
        <div class="panel"><h4>Sources</h4><ul class="mini-list">
          ${cg ? `<li>${ext(cg, 'Congress.gov')}<div class="m">the full record, with every action and cosponsor</div></li>` : ''}
          <li>${ext(`${GI}bulkdata/BILLSTATUS/${c}/${R.type}/BILLSTATUS-${c}${R.type}${R.n}.xml`, 'GovInfo bill status (XML)')}<div class="m">the data this page is built from</div></li>
        </ul></div>
      </aside></div></div>`;
  }

  // a hearing: [GovInfo package, title, first day held, committees, pages, last day held if another]
  function hearHtml(h) {
    const [pkg, title, d, cm, pg, d2] = h;
    return `<li>${ext(hearUrl(pkg), title || pkg)}<div class="m">${[d ? 'held ' + esc(fmtDate(d)) + (d2 ? ' to ' + esc(fmtDate(d2)) : '') : '', esc(cm || ''), pg ? fmt(pg) + ' pages' : ''].filter(Boolean).join(' · ')} · ${ext(hearPdf(pkg), 'PDF')}</div></li>`;
  }

  /* ------------------------------------------------------------ the panel on an act page */
  // mount(el, law id): the bills CRS marks as related or identical to the bill that became this law and that did not
  // pass themselves. Shows nothing until the collection is live, and nothing for a law with no such bills.
  function actPanel(el, law) {
    if (!el || !/^pl-\d+-\d+$/.test(law)) return;
    const c = +law.split('-')[1];
    summary().then(S => {
      if (!isLive(S) || !S.congress.some(x => x.c === c || x.c === c - 1)) return;
      return byLaw(law).then(rows => {
        if (!rows.length || !el.isConnected) return;
        const top = rows.slice(0, 8);
        el.innerHTML = `<div class="panel fb-act"><h4>Bills that did not pass <small>${fmt(rows.length)}</small></h4>
          <p class="m">Proposals the Congressional Research Service marks as related or identical to the bill that became this law, which did not become law themselves.</p>
          <ul class="mini-list">${top.map(r => `<li><a class="t" href="${billHref(r[0], r[1])}">${esc(billCite(r[0], r[1]))}${r[0] !== c ? ` (${ord(r[0])})` : ''}: ${esc(r[2])}</a><div class="m">${esc(r[3] || 'related')} · ${STAGE_TAG[r[4]] || ''}</div></li>`).join('')}</ul>
          ${rows.length > top.length ? `<details class="lh-more"><summary>All ${fmt(rows.length)}</summary><ul class="mini-list">${rows.slice(top.length).map(r => `<li><a class="t" href="${billHref(r[0], r[1])}">${esc(billCite(r[0], r[1]))}: ${esc(r[2])}</a><div class="m">${esc(r[3] || 'related')} · ${STAGE_TAG[r[4]] || ''}</div></li>`).join('')}</ul></details>` : ''}
          <p class="m"><a href="#/bills">All bills that did not become law →</a></p></div>`;
      });
    }).catch(() => {});
  }

  function view(seg, params) {
    if (seg[0] === 'bill' && seg[1]) return viewBill(seg);
    return viewList(params);
  }

  window.LexFailedBills = { view, actPanel, _test: { bucketOf, matches, hearUrl, hearPdf, reportUrl, amdtUrl, cgUrl, plText, plUrl, listHref, years, ended } };
})();
