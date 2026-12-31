/* Cases > District courts (PLANS/district-courts.md): constitutional decisions of federal trial courts, linked to their appeals: the District of
   Columbia's, the Southern District of New York's, the Northern District of California's, the District of Massachusetts's, the Eastern District of Virginia's, the Eastern District of Pennsylvania's, the District of Maryland's, the District of New Jersey's, the District of Delaware's, the Eastern, Western and Northern Districts of New York's, the Northern District of Illinois's and the Middle and Western Districts of Pennsylvania's. Loaded on first visit to #/district-courts or #/district-court/... by app.js.
   Data (scripts/district_courts.py): data/district-courts.js (counts); on the R2 mirror site/district/<court>-<decade>.js (one entry per decision),
   site/district-cite/<court>-<decade>.js (the court's own citing and cited decisions) and district/op/<court>/<year>/<id>.js (the opinion,
   shown with app-opinion.js). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, loadScriptOnce, courtSwitch, fmtDate } = C;
  const R2 = 'https://opinions.lexconstitutio.com/district/op/';
  const SRC = '<span style="font-size:13px;color:var(--ink-3)">Source: <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a> (Free Law Project); the opinions are public domain. Which decisions are constitutional is found by a word search, not by an editor.</span>';
  const ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth', 'Thirteenth',
    'Fourteenth', 'Fifteenth', 'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth', 'Twenty-first', 'Twenty-second', 'Twenty-third',
    'Twenty-fourth', 'Twenty-fifth', 'Twenty-sixth', 'Twenty-seventh'];
  const ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
  function clause(id) {
    let m = /^am(\d+)(?:s(\d+))?$/.exec(id);
    if (m) return `${ORD[m[1] - 1] || 'Amendment ' + m[1]} Amendment${m[2] ? ', § ' + m[2] : ''}`;
    m = /^a(\d)s(\d+)(?:c(\d+))?$/.exec(id);
    if (m) return `Art. ${ROM[m[1]]}, § ${m[2]}${m[3] ? ', cl. ' + m[3] : ''}`;
    m = /^a(\d)c(\d+)$/.exec(id);
    if (m) return m[1] === '6' && m[2] === '2' ? 'Supremacy Clause' : `Art. ${ROM[m[1]]}, cl. ${m[2]}`;
    return id;
  }
  let DC = null, NOW = null;      // NOW: the court on the page
  const up = () => ({ up: 'cadc', upn: 'D.C. Circuit', upbb: 'D.C. Cir.', ...NOW });   // the D.C. entry may lack these
  const court = k => DC && DC.courts[k];
  const loadCourts = () => loadData('district-courts', 'DISTRICT_COURTS').then(D => (DC = D));
  const decOf = y => String(y).slice(0, 3) + '0';
  function loadPart(folder, glob, k, dec) {
    const key = `${k}-${dec}`;
    window[glob] = window[glob] || {};
    if (window[glob][key]) return Promise.resolve(window[glob][key]);
    return loadScriptOnce(`${C.bulkUrl(`${folder}/${key}.js`)}?v=${window.LC_VER || ''}`).then(() => window[glob][key]);
  }
  const loadDecade = (k, dec) => loadPart('district', 'DISTRICT_IX', k, dec).then(L => L || []);
  const loadCite = (k, dec) => loadPart('district-cite', 'DISTRICT_CITE', k, dec).then(X => X || {}).catch(() => ({}));
  const decades = k => Object.entries(court(k).dec).filter(([, v]) => v[1]).map(([d]) => d).sort().reverse();
  const caseHref = (k, e) => `#/district-court/${k}/${e.d.slice(0, 4)}/${e.i}`;
  const noOf = no => (/^[A-Za-z]/.test(no) ? '' : 'No. ') + no;
  // printed in the Federal Supplement (or Federal Rules Decisions), the courts' own choice of what to publish
  const printed = e => /\bF\. Supp\.|\bF\.R\.D\.|\bF\.(?:2d)? \d/.test(e.c || '');
  const kindTag = e => e.w === '3' ? '<span class="tag" title="Decided by three judges; appeals from such courts go straight to the Supreme Court">Three-judge court</span>'
    : e.w === 'm' ? '<span class="tag" title="Written by a magistrate judge, whose rulings and recommendations a district judge can review">Magistrate judge</span>' : '';
  const bench = e => / and /.test(e.j) ? 'Judges' : 'Judge';
  const cap = s => s ? s[0].toUpperCase() + s.slice(1) : '';
  // appeals: [id, date, name, cite, outcome, 'n' same case number | 'c' cites this decision, on this site, year, status]
  const appealTag = e => { const L = e.ap || []; if (!L.length) return ''; const o = L[L.length - 1][4]; return `<span class="tag" title="The ${esc(up().upn)} decided an appeal in this case">Appealed${o && L.length === 1 ? ': ' + esc(o) : ''}</span>`; };

  // Supreme Court review: [case id or 'ruling/<id>', name, cite, date, what it did, 'u' the appeals court's judgment was before it, else this court's]
  const reviewTag = e => { const L = e.su || []; if (!L.length) return ''; const o = L.length === 1 ? L[0][4] : ''; return `<span class="tag" title="The Supreme Court reviewed this case">Supreme Court${o ? ': ' + esc(o) : ' review'}</span>`; };

  const PAGE = 100;
  function head(crumbs, title, blurb) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Cases</a><span>/</span>${crumbs}</div>
      ${courtSwitch('district')}<h1>${title}</h1>${blurb ? `<p>${blurb}</p>` : ''}</div>`;
  }
  function card(k, e) {
    const sc = (e.sc || []).length;
    return `<article class="card case-card cc-card">
      <div class="card-meta">${e.c ? `<span class="jn">${esc(e.c)}</span>` : ''}<span>Decided ${esc(fmtDate(e.d))}</span>${e.no ? `<span>${esc(noOf(e.no))}</span>` : ''}${e.cb ? `<span title="Later decisions of the same court that cite this one">Cited by ${fmt(e.cb)}</span>` : ''}</div>
      <h3><a href="${caseHref(k, e)}">${esc(e.n)}</a></h3>
      ${e.j ? `<p class="abs">${bench(e)} ${esc(e.j)}.</p>` : ''}
      <div class="tags">${reviewTag(e)}${appealTag(e)}${kindTag(e)}${(e.k || []).slice(0, 3).map(c => `<span class="tag">${esc(clause(c))}</span>`).join('')}${sc ? `<span class="tag" title="Supreme Court decisions this opinion cites">Cites ${sc}${sc >= 25 ? ' or more' : ''} Supreme Court case${sc === 1 ? '' : 's'}</span>` : ''}</div>
    </article>`;
  }

  /* #/district-courts (and #/district-court/<court>): ?c=<court>&d=<decade>&q=&k=&ap=1&pr=1 */
  function viewCourt(k, params) {
    loadCourts().then(() => {
      k = params.get('c') || k;
      const o = NOW = court(k), all = Object.entries(DC.courts), first = all[0][0];
      if (!o) return viewNF();
      const ds = decades(k), d = ds.includes(params.get('d')) ? params.get('d') : ds[0];
      const q = (params.get('q') || '').trim(), kf = params.get('k') || '', ap = params.get('ap') === '1', pr = params.get('pr') === '1';
      const here = over => hashFor('district-courts', Object.assign({ c: k === first ? undefined : k, d: d === ds[0] ? undefined : d, q: q || undefined, k: kf || undefined, ap: ap ? '1' : undefined, pr: pr ? '1' : undefined }, over));
      app.innerHTML = `<div class="fade-in">${head('<span>District courts</span>', 'District court decisions',
        `Read what federal trial courts have decided on constitutional questions, and what became of each case on appeal. ${esc(o.short)}: ${fmt(o.nc)} decisions, ${esc(o.from)} to ${esc(o.to)}. ${SRC}`)}
        <div class="wrap cc-body"><p class="muted-line" style="margin:0 0 12px">A district court's decision settles its own case. It is not binding on other judges, even in the same district.${o.gap ? ' ' + esc(o.gap) : ''}</p>
        ${all.length > 1 ? `<div class="seg" role="group" aria-label="Court" data-keep-scroll style="margin:0 0 12px">${all.map(([i, x]) => `<a href="${hashFor('district-courts', { c: i === first ? undefined : i })}" class="${i === k ? 'on' : ''}">${esc(x.short)}</a>`).join('')}</div>` : ''}
        <div class="cc-tools"><div class="seg cc-years" role="group" aria-label="Decade" data-keep-scroll>${ds.map(v => `<a href="${here({ d: v === ds[0] ? undefined : v, k: undefined })}" class="${v === d ? 'on' : ''}">${v}s</a>`).join('')}</div>
          <form id="dc-form" class="cc-search"><input class="input" id="dc-q" type="search" value="${esc(q)}" placeholder="Case name, judge, number, citation…" aria-label="Search this decade"></form>
          <div class="cc-checks"><label class="check"><input type="checkbox" id="dc-ap" ${ap ? 'checked' : ''}> Appealed or reviewed</label><label class="check" title="Printed in the Federal Supplement or a similar reporter"><input type="checkbox" id="dc-pr" ${pr ? 'checked' : ''}> In a printed reporter</label></div></div>
        <div id="dc-list"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div></div></div>`;
      document.getElementById('dc-form').addEventListener('submit', ev => { ev.preventDefault(); location.hash = here({ q: document.getElementById('dc-q').value.trim() || undefined }); });
      document.getElementById('dc-ap').addEventListener('change', ev => { location.hash = here({ ap: ev.target.checked ? '1' : undefined }); });
      document.getElementById('dc-pr').addEventListener('change', ev => { location.hash = here({ pr: ev.target.checked ? '1' : undefined }); });
      loadDecade(k, d).then(L => {
        const ws = q.toLowerCase().split(/\s+/).filter(Boolean);
        const list = L.filter(e => (!ap || e.ap || e.su) && (!pr || printed(e)) && (!kf || (e.k || []).includes(kf)) && ws.every(w => [e.n, e.no, e.j, e.c].join(' ').toLowerCase().includes(w)));
        const kc = {}; L.forEach(e => (e.k || []).forEach(c => { kc[c] = (kc[c] || 0) + 1; }));
        const el = document.getElementById('dc-list'); if (!el) return;
        el.innerHTML = `<div class="cc-clauses">${Object.entries(kc).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([c, n]) => `<a class="tag${c === kf ? ' on' : ''}" href="${here({ k: c === kf ? undefined : c })}">${esc(clause(c))} <span class="n">${fmt(n)}</span></a>`).join('')}</div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> decision${list.length === 1 ? '' : 's'} in the ${esc(d)}s</div></div>
          ${list.length ? `<div class="cards" id="dc-cards">${list.slice(0, PAGE).map(e => card(k, e)).join('')}</div>${list.length > PAGE ? '<div class="cc-more"><button class="btn" id="dc-more" type="button"></button></div>' : ''}` : '<div class="empty"><h3>No decisions found</h3><p>Try another decade or fewer words.</p></div>'}`;
        const more = document.getElementById('dc-more');
        if (more) {
          let shown = PAGE;
          const label = () => { more.textContent = `Show ${fmt(Math.min(PAGE, list.length - shown))} more of ${fmt(list.length - shown)}`; };
          label();
          more.addEventListener('click', () => {
            document.getElementById('dc-cards').insertAdjacentHTML('beforeend', list.slice(shown, shown + PAGE).map(e => card(k, e)).join(''));
            shown += PAGE;
            if (shown >= list.length) more.parentNode.remove(); else label();
          });
        }
      }).catch(e => { const el = document.getElementById('dc-list'); if (el) el.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
    }).catch(() => viewNF());
  }

  function authority(e) {
    const by = e.w === '3' ? 'Decision of a three-judge district court. An appeal from one goes straight to the Supreme Court.'
      : e.w === 'm' ? 'Decision or recommendation of a magistrate judge, which a district judge can review.' : 'A trial court decision.';
    return `${by} It is persuasive only, and not binding on other judges, even in the same district.${printed(e) ? '' : ' It has no printed reporter citation on this site’s record; cite it by its number and date.'}${(e.ap || []).length || (e.su || []).length ? '' : e.w === '3' ? ' Check whether the Supreme Court reviewed it before relying on it.' : ` This site has not found a ${up().upn} decision in the case. That is no guarantee, so check for later history before relying on it.`}`;
  }
  function appeals(e) {
    const L = e.ap || [];
    if (!L.length) return '';
    const li = ([id, date, name, cite, out, how, on, y, st]) => `<li><a href="${on ? `#/circuit/${esc(up().up)}/${esc(y)}/${esc(id)}` : `https://www.courtlistener.com/opinion/${encodeURIComponent(id)}/x/" target="_blank" rel="noopener`}"><i>${esc(name)}</i>${on ? '' : ' ↗'}</a> <span class="muted">${esc([cite, up().upbb, fmtDate(date)].filter(Boolean).join(' · '))}</span>
      <div class="muted-line" style="margin:2px 0 0">${out ? `<b>${esc(cap(out))}.</b> ` : ''}${how === 'c' ? 'The opinion cites this decision.' : 'Same case, by its number.'}</div></li>`;
    return `<h2 class="cc-h2">On appeal</h2><ul class="cc-sclist">${L.map(li).join('')}</ul>
      <p class="muted-line" style="font-size:13px">Decisions of the ${esc(up().upn)} in this case. A case can have several rulings and appeals, so the appeal may concern a ruling other than this one. The outcome is read from the appeals opinion's closing words, and is left out where they are not plain.${L.some(x => !x[6]) ? ' ↗ opens a decision at CourtListener.' : ''}</p>`;
  }

  function review(e) {
    const L = e.su || [];
    if (!L.length) return '';
    const li = ([id, name, cite, date, did, how]) => `<li><a href="#/${id.startsWith('ruling/') ? '' : 'case/'}${esc(id)}"><i>${esc(name)}</i></a> <span class="muted">${esc([cite, date.length > 4 ? fmtDate(date) : date].filter(Boolean).join(' · '))}</span>
      <div class="muted-line" style="margin:2px 0 0">${did ? `<b>${esc(cap(did))}.</b> ` : ''}${how === 'u' ? `The Court reviewed the ${esc(up().upn)}’s judgment in the case.` : 'The Court reviewed this court’s judgment directly.'}</div></li>`;
    return `<h2 class="cc-h2">Supreme Court review</h2><ul class="cc-sclist">${L.map(li).join('')}</ul>`;
  }

  /* #/district-court/<court>/<year>/<id>?tab=opinion|cited|authorities */
  function viewCase(k, y, id, params) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    const dec = decOf(y);
    const few = loadDecade(k, dec).then(L => C.casesOf((L.find(x => String(x.i) === String(id)) || {}).sc || [])).catch(() => ({ cases: [] }));
    Promise.all([loadCourts(), loadDecade(k, dec), loadCite(k, dec), few]).then(([, L, CT, S]) => {
      const o = NOW = court(k), e = L.find(x => String(x.i) === String(id));
      if (!o) return viewNF();
      if (!e) {
        return loadScriptOnce(`${C.bulkUrl(`district/moved-${k}.js`)}?v=${window.LC_VER || ''}`).catch(() => {}).then(() => {
          const to = ((window.DISTRICT_MOVED || {})[k] || {})[id];
          if (to && to !== `${y}/${id}`) location.replace(`#/district-court/${k}/${to}${params.get('tab') ? '?tab=' + params.get('tab') : ''}`); else viewNF();
        });
      }
      const rec = CT[String(id)] || {}, G = CT._g || {}, byId = new Map(S.cases.map(c => [c.id, c]));
      const sc = (e.sc || []).map(i => byId.get(i)).filter(Boolean);
      const later = (rec.l || []).filter(r => G[r[0]]), cited = (rec.o || []).filter(i => G[i]);
      let tab = params.get('tab') || '';
      const TABS = [['', 'Overview'], ['opinion', 'Opinion'], ...(later.length ? [['cited', `Cited by <span class="muted">${fmt(rec.n)}</span>`]] : []), ['authorities', 'Authorities']];
      if (!TABS.some(t => t[0] === tab)) tab = '';
      const href = t => `#/district-court/${k}/${y}/${id}${t ? '?tab=' + t : ''}`;
      const gLink = (gid, extra) => { const g = G[gid]; return `<a href="${g[3] ? `#/district-court/${k}/${esc(g[0])}/${esc(gid)}` : `https://www.courtlistener.com/opinion/${encodeURIComponent(gid)}/x/" target="_blank" rel="noopener`}"><i>${esc(g[1])}</i>${g[3] ? '' : ' ↗'}</a> <span class="muted">${esc([g[2], g[0]].filter(Boolean).join(' · '))}</span>${extra || ''}`; };
      app.innerHTML = `<div class="fade-in"><div class="article${tab ? ' article-wide' : ''}">
        <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/district-courts">District courts</a><span>/</span><a href="${hashFor('district-courts', { c: k === Object.keys(DC.courts)[0] ? undefined : k, d: dec })}">${esc(o.short)}, ${esc(dec)}s</a></div>
        <h1>${esc(e.n)}</h1>
        <div class="publine">${e.c ? esc(e.c) + ' · ' : ''}${esc(o.name)} · Decided ${esc(fmtDate(e.d))}${e.no ? ' · ' + esc(noOf(e.no)) : ''}</div>
        ${e.w || e.ap || e.su ? `<div class="tags cc-flags">${reviewTag(e)}${appealTag(e)}${kindTag(e)}</div>` : ''}
        <div class="case-acts" id="dc-cite"></div>
        <div class="subtabs case-tabs cc-tabs" role="tablist">${TABS.map(([t, l]) => `<a href="${esc(href(t))}" data-tab="${t}" role="tab" aria-selected="${t === tab}" class="${t === tab ? 'on' : ''}">${l}</a>`).join('')}</div>
        <div class="case-panel" data-panel=""${tab ? ' hidden' : ''}>
          <dl class="kv cc-meta">
            ${e.j ? `<dt>${bench(e)}</dt><dd>${esc(e.j)}</dd>` : ''}
            <dt>Authority</dt><dd>${authority(e)}</dd>
            ${(e.k || []).length ? `<dt>Constitution</dt><dd>${e.k.map(c => `<a class="tag" href="${esc(hashFor('corner/constitution', { c }))}">${esc(clause(c))}</a>`).join(' ')}</dd>` : ''}
            ${sc.length ? `<dt>Precedents</dt><dd>Cites ${sc.length}${sc.length >= 25 ? ' or more' : ''} Supreme Court decision${sc.length === 1 ? '' : 's'}, among them ${sc.slice(0, 3).map(c => `<a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a>`).join(', ')}</dd>` : ''}
            ${later.length ? `<dt>Cited by</dt><dd><a href="${esc(href('cited'))}" data-go="cited">${fmt(rec.n)} later decision${rec.n === 1 ? '' : 's'}</a> of this court</dd>` : ''}
          </dl>
          ${review(e)}${appeals(e)}
          <div class="briefs">
            <a class="brief" href="${esc(href('opinion'))}" data-go="opinion"><b>Read the opinion</b><span>Full text with the cited Supreme Court cases and constitutional provisions linked</span><em>Opinion</em></a>
            <a class="brief" href="https://www.courtlistener.com/opinion/${encodeURIComponent(id)}/x/" target="_blank" rel="noopener"><b>CourtListener</b><span>Citing opinions and the court's own copy where there is one</span><em>courtlistener.com ↗</em></a>
            ${e.dk ? `<a class="brief" href="https://www.courtlistener.com/docket/${encodeURIComponent(e.dk)}/x/" target="_blank" rel="noopener"><b>The case's docket</b><span>Other rulings and filings in the case, where CourtListener has them</span><em>courtlistener.com ↗</em></a>` : ''}
          </div>
          <p class="muted-line cc-src">${SRC}</p>
        </div>
        <div class="case-panel" data-panel="opinion"${tab === 'opinion' ? '' : ' hidden'}></div>
        ${later.length ? `<div class="case-panel" data-panel="cited"${tab === 'cited' ? '' : ' hidden'}><p class="muted-line">Later decisions of the same court that cite this one, constitutional decisions first.</p><ul class="cc-sclist">${later.map(r => `<li>${gLink(r[0], r[1] > 1 ? ` <span class="muted">· ${fmt(r[1])} mentions</span>` : '')}</li>`).join('')}</ul>${rec.n > later.length ? `<p class="muted-line">Showing ${fmt(later.length)} of ${fmt(rec.n)}.</p>` : ''}
          <p class="muted-line" style="font-size:13px">A citation does not tell whether the later decision followed or questioned this one.${later.some(r => !G[r[0]][3]) ? ' ↗ opens a decision at CourtListener.' : ''}</p></div>` : ''}
        <div class="case-panel" data-panel="authorities"${tab === 'authorities' ? '' : ' hidden'}><div data-toa></div><div data-auth>
          ${sc.length ? `<h2 class="cc-h2">Supreme Court</h2><ul class="cc-sclist">${sc.map(c => `<li><a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a> <span class="muted">${esc([c.cit, (c.dec || '').slice(0, 4) || c.y].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>` : ''}</div>
          ${cited.length ? `<h2 class="cc-h2">Decisions of this court it cites</h2><ul class="cc-sclist">${cited.map(i => `<li>${gLink(i)}</li>`).join('')}</ul>${rec.on > cited.length ? `<p class="muted-line">Showing ${fmt(cited.length)} of ${fmt(rec.on)}.</p>` : ''}` : ''}
        </div>
        </div></div></div>`;
      const citeFor = pin => window.LexCite && LexCite.build({ name: e.n, cite: e.c, docket: e.no, date: e.d, court: o.bb, pin });
      if (window.LexCite) { LexCite.pinSource = null; LexCite.button(document.getElementById('dc-cite'), citeFor); }
      let opShown = false, toaShown = false;
      const showTab = t => {
        app.querySelectorAll('.case-panel').forEach(p => { p.hidden = p.dataset.panel !== t; });
        app.querySelectorAll('.case-tabs [data-tab]').forEach(a => { const on = a.dataset.tab === t; a.classList.toggle('on', on); a.setAttribute('aria-selected', String(on)); });
        app.querySelector('.article').classList.toggle('article-wide', !!t);
        const file = `${R2}${k}/${y}/${id}`, oid = `d/${k}/${id}`;
        // both tabs can name any Supreme Court case, so they need the whole list
        const ready = () => Promise.all([C.caseNames().then(A => { S = A; A.cases.forEach(c => byId.set(c.id, c)); }).catch(() => {}), window.LC_OPINION ? null : loadScriptOnce('app-opinion.js')]);
        if (t === 'authorities' && !toaShown) {
          toaShown = true;
          ready().then(() => Promise.all([window.LC_OPINION.data(oid, { file, loadScriptOnce, loadData }), window.LexTOA ? null : loadScriptOnce('app-toa.js')])).then(([d]) => window.LexTOA.render(app.querySelector('[data-toa]'), {
            d, selfId: '', selfCites: new Set([e.c].filter(Boolean).map(c => c.replace(/[^A-Za-z0-9]/g, ''))), mainLabel: 'Opinion', cases: S.cases, caseById: i => byId.get(i), hashFor, statutes: (window.STATUTE_REFS && window.STATUTE_REFS.statutes) || [],
            articleById: aid => (C.articleList ? C.articleList() : []).find(a => a.id === aid), loadScript: src => loadScriptOnce(src),
            atHref: (oi, at) => { const m = /^op\d+-([pn])(\d+)$/.exec(at); return `${href('opinion')}${oi ? '&op=' + oi : ''}${m ? `&${m[1] === 'p' ? 'para' : 'fn'}=${m[2]}` : ''}`; }
          })).then(() => { app.querySelector('[data-auth]').hidden = true; }).catch(() => {});
        }
        if (t === 'opinion' && !opShown) {
          opShown = true;
          const el = app.querySelector('[data-panel="opinion"]'), fb = 'The opinion text could not be loaded. CourtListener\'s copy is linked on the Overview tab.';
          el.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading the opinion…</p>';
          ready().then(() => el.isConnected && window.LC_OPINION.show(el, { id: oid, n: e.n }, {
            file, toaHref: href('authorities'), cite: e.c || '', paren: `(${o.bb} ${e.d.slice(0, 4)})`, citeFor, hashFor, cases: S.cases, caseById: i => byId.get(i), articles: C.articleList ? C.articleList() : [], loadScriptOnce, loadData, fallback: fb
          })).catch(() => { el.innerHTML = `<p class="muted-line">${esc(fb)}</p>`; });
        }
      };
      app.querySelectorAll('.case-tabs [data-tab], [data-go]').forEach(a => a.addEventListener('click', ev => { ev.preventDefault(); const t = a.dataset.tab ?? a.dataset.go; history.replaceState(null, '', href(t)); showTab(t); }));
      if (tab) showTab(tab);
      document.title = `${e.n} (${o.bb} ${y}) · Lex Constitutio`;
    }).catch(() => viewNF());
  }
  function viewNF() {
    app.innerHTML = `<div class="fade-in">${head('<a href="#/district-courts">District courts</a>', 'Decision not found', 'This decision is not in the list. <a href="#/district-courts">Browse district court decisions</a>')}</div>`;
  }
  window.LexDistrict = {
    _test: { clause, printed, bench, authority, appeals, review, noOf },
    view(seg, params) { return seg[0] === 'district-court' && seg[3] ? viewCase(seg[1], seg[2], seg[3], params) : viewCourt(seg[1] || 'dcd', params); },
    find: (k, y, id) => loadDecade(k, decOf(y)).then(L => L.find(e => String(e.i) === String(id)))
  };
})();
