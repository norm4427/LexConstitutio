/* Cases > Circuit courts (PLANS/circuit-courts.md): the thirteen federal courts of appeals, every published opinion from 2010 on
   (constitutional ones marked cn) plus older decisions the Supreme Court reviewed (rv; PLANS/scotus-lower-courts.md). Loaded on first visit to #/circuits or #/circuit/... by app.js.
   Data (scripts/build_circuits.py, from CourtListener's bulk data): data/circuits.js (counts per court and year),
   data/circuit-index/<court>-<year>.js (one entry per case), opinion text on the R2 mirror (circuit/op/<court>/<year>/<id>.js,
   public-domain federal opinions) shown with the Supreme Court opinion reader (app-opinion.js). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, loadScriptOnce, courtSwitch, fmtDate } = C;
  const R2 = 'https://opinions.lexconstitutio.com/circuit/op/';
  const COURTS = {
    ca1: ['First Circuit', 'Maine, Massachusetts, New Hampshire, Rhode Island, Puerto Rico'],
    ca2: ['Second Circuit', 'Connecticut, New York, Vermont'],
    ca3: ['Third Circuit', 'Delaware, New Jersey, Pennsylvania, Virgin Islands'],
    ca4: ['Fourth Circuit', 'Maryland, North Carolina, South Carolina, Virginia, West Virginia'],
    ca5: ['Fifth Circuit', 'Louisiana, Mississippi, Texas'],
    ca6: ['Sixth Circuit', 'Kentucky, Michigan, Ohio, Tennessee'],
    ca7: ['Seventh Circuit', 'Illinois, Indiana, Wisconsin'],
    ca8: ['Eighth Circuit', 'Arkansas, Iowa, Minnesota, Missouri, Nebraska, North Dakota, South Dakota'],
    ca9: ['Ninth Circuit', 'Alaska, Arizona, California, Hawaii, Idaho, Montana, Nevada, Oregon, Washington, Guam, Northern Mariana Islands'],
    ca10: ['Tenth Circuit', 'Colorado, Kansas, New Mexico, Oklahoma, Utah, Wyoming'],
    ca11: ['Eleventh Circuit', 'Alabama, Florida, Georgia'],
    cadc: ['D.C. Circuit', 'District of Columbia; most challenges to federal agency action'],
    cafc: ['Federal Circuit', 'Nationwide: patents, claims against the United States, veterans, trade']
  };
  const ORDER = Object.keys(COURTS);
  // trial court decisions that CourtListener files as D.C. Circuit (scripts/fix_circuit_courts.py -> data/ddc/<year>.js) keep their
  // address here and carry their own court's name; none is in the lists or counts of the courts of appeals
  const DDC = 'U.S. District Court for the District of Columbia', fileCourt = k => k === 'dcd' ? 'cadc' : k;
  const courtName = k => k === 'dcd' ? DDC : (COURTS[k] || [k])[0];
  // Bluebook court abbreviation for citations: 1st Cir., 2d Cir., D.C. Cir., Fed. Cir.
  const BB = { ca1: '1st', ca2: '2d', ca3: '3d', ca4: '4th', ca5: '5th', ca6: '6th', ca7: '7th', ca8: '8th', ca9: '9th', ca10: '10th', ca11: '11th', cadc: 'D.C.', cafc: 'Fed.' };
  const DIST = { dcd: 'D.D.C.', nysd: 'S.D.N.Y.', cand: 'N.D. Cal.', mad: 'D. Mass.', vaed: 'E.D. Va.', paed: 'E.D. Pa.', mdd: 'D. Md.', njd: 'D.N.J.', ded: 'D. Del.', nyed: 'E.D.N.Y.', nywd: 'W.D.N.Y.', nynd: 'N.D.N.Y.', ilnd: 'N.D. Ill.', pamd: 'M.D. Pa.', pawd: 'W.D. Pa.' };      // the courts of app-district.js
  const bbCourt = k => k === 'dcd' ? 'D.D.C.' : BB[k] ? BB[k] + ' Cir.' : courtName(k);
  // "No. 14-2126"; about a quarter of the docket numbers come with their own "No.", "Docket" or "Case"
  const noOf = no => (/^[A-Za-z]/.test(no) ? '' : 'No. ') + no;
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
  const SRC = '<span style="font-size:13px;color:var(--ink-3)">Source: <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a> (Free Law Project); public domain.</span>';

  /* "N published decisions since 2010 (M turn on a constitutional question), plus K older ones the Supreme Court reviewed." */
  function blurbCounts(CI, court) {
    const o = court ? CI.courts[court] : CI;
    const n = court ? o.n : CI.total, nc = court ? o.nc : CI.con, old = court ? o.no : CI.old;
    const recent = n - (old || 0);
    return `${fmt(recent)} published decisions${court ? '' : ' of the thirteen federal courts of appeals'} since 2010${nc ? `, ${fmt(nc)} of them on a constitutional question (the opinion relies on a constitutional provision or a Supreme Court constitutional decision)` : ''}${old ? `, plus ${fmt(old)} older decisions the Supreme Court reviewed` : ''}.`;
  }
  const DISP = { 1: 'motion granted', 2: 'affirmed', 3: 'reversed', 4: 'reversed and remanded', 5: 'vacated and remanded', 6: 'affirmed in part, reversed in part', 7: 'affirmed in part, reversed in part, and remanded', 8: 'vacated', 9: 'dismissed', 10: 'question certified' };
  const loadCircuits = () => loadData('circuits', 'CIRCUITS').catch(() => null);
  // the daily refresh can list one decision twice (a court posts it once for each judge who wrote): show it once
  const once = L => {
    const at = e => JSON.stringify([e.n, e.d, e.no, e.j, e.a, e.sc]), seen = new Set(L.map(at));
    return L.filter(e => !(/r\d{8}$/.test(e.i) && seen.has(at(e)) && L.some(x => x !== e && x.i === String(e.i).replace(/r\d{8}$/, '') && at(x) === at(e))));
  };
  function loadYear(court, y) {
    const key = `${court}-${y}`;
    window.CIRCUIT_IX = window.CIRCUIT_IX || {};
    if (window.CIRCUIT_IX[key]) return Promise.resolve(window.CIRCUIT_IX[key]);
    return loadScriptOnce(`data/circuit-index/${key}.js`).then(() => (window.CIRCUIT_IX[key] = once(window.CIRCUIT_IX[key] || [])));
  }
  /* Unpublished: a Federal Appendix cite means the court issued the decision as non-precedential. En banc (scripts/build_split_signals.py
     -> data/circuit-flags.js, b: id -> [how, n]): 'c' later opinions on this site cite it "(en banc)", 'k' its caption says so,
     'd' an order denying rehearing en banc with a dissent from the denial. */
  const UNPUB = /\b(?:F\. App'x|Fed\. Appx\.)/;
  const unpub = cite => UNPUB.test(cite || '');
  const loadFlags = () => loadData('circuit-flags', 'CIRCUIT_FLAGS').catch(() => ({ b: {} }));
  const ebOf = id => ((window.CIRCUIT_FLAGS || {}).b || {})[String(id)] || null;
  const UNPUB_T = 'Reported in the Federal Appendix: the court issued it as an unpublished, non-precedential decision';
  const EB_T = f => f[0] === 'd' ? 'An order denying rehearing by the full court, with a dissent from the denial' + (f[1] ? ` (${f[1]} later opinion${f[1] === 1 ? '' : 's'} on this site cite it so)` : '')
    : f[0] === 'k' ? 'Decided by the full court sitting en banc (its caption says so)' : `Decided by the full court sitting en banc (${f[1]} later opinion${f[1] === 1 ? '' : 's'} on this site cite it "(en banc)")`;
  const flagTags = (e, f) => `${unpub(e.c) ? `<span class="tag tag-unpub" title="${UNPUB_T}">Unpublished</span>` : ''}${f ? `<span class="tag tag-eb" title="${esc(EB_T(f))}">${f[0] === 'd' ? 'Rehearing en banc denied, with dissent' : 'En banc'}</span>` : ''}`;
  const years = (CI, court) => Object.keys(((CI && CI.courts[court]) || {}).y || {}).sort().reverse();

  function head(crumbs, title, blurb) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span>${crumbs}</div>
      ${courtSwitch(/^#\/circuits\/watchlist/.test(location.hash) ? 'watchlist' : 'circuits')}<h1>${title}</h1>${blurb ? `<p>${blurb}</p>` : ''}</div>`;
  }
  const caseHref = (court, e) => `#/circuit/${court}/${(e.d || '').slice(0, 4)}/${e.i}`;
  function card(court, e, showCourt) {
    return `<article class="card case-card cc-card">
      <div class="card-meta">${showCourt ? `<span class="jn">${esc(courtName(court))}</span>` : ''}${e.c ? `<span${showCourt ? '' : ' class="jn"'}>${esc(e.c)}</span>` : ''}<span>Decided ${esc(fmtDate(e.d))}</span>${e.no ? `<span>${esc(noOf(e.no))}</span>` : ''}</div>
      <h3><a href="${caseHref(court, e)}">${esc(e.n)}</a></h3>
      ${e.a || e.x ? `<p class="abs">${e.a ? 'Opinion by ' + esc(e.a) + '. ' : ''}${e.x ? esc(e.x) : ''}</p>` : ''}
      <div class="tags">${unpub(e.c) ? `<span class="tag tag-unpub" title="${UNPUB_T}">Unpublished</span>` : ''}${e.rv ? '<span class="tag tag-rv" title="The Supreme Court reviewed this decision">Reviewed by the Supreme Court</span>' : ''}${e.au && e.au.length ? '<span class="tag tag-audio">▶ Argument audio</span>' : ''}${(e.k || []).slice(0, 4).map(k => `<span class="tag">${esc(clause(k))}</span>`).join('')}${(e.op || []).includes('dissent') ? '<span class="tag">Dissent</span>' : ''}${e.sc && e.sc.length ? `<span class="tag" title="Supreme Court decisions this opinion cites">Cites ${e.sc.length} Supreme Court case${e.sc.length === 1 ? '' : 's'}</span>` : ''}</div>
    </article>`;
  }
  function notYet(title) {
    app.innerHTML = `<div class="fade-in">${head('<a href="#/scotus">Cases</a><span>/</span><span>Circuit courts</span>', title,
      'Published federal courts of appeals opinions from 2010 onward (sourced from CourtListener). Coverage expands as additional courts and years are indexed.')}
      <div class="wrap cc-body"><div class="cc-grid">${ORDER.map(k => `<div class="cc-court"><b>${esc(COURTS[k][0])}</b><span>${esc(COURTS[k][1])}</span></div>`).join('')}</div></div></div>`;
  }

  /* #/circuits: the thirteen courts and the latest decisions across them */
  function viewHome() {
    loadCircuits().then(CI => {
      if (!CI || !CI.total) return notYet('Federal courts of appeals');
      const ys = ORDER.map(k => [k, years(CI, k)[0]]).filter(x => x[1]);
      app.innerHTML = `<div class="fade-in">${head('<a href="#/scotus">Cases</a><span>/</span><span>Circuit courts</span>', 'Federal courts of appeals',
        `${blurbCounts(CI, null)} Each has the full opinion, the panel and the Supreme Court cases it cites. <a href="#/circuits/judges">Browse the judges</a> <a href="#/circuits/watchlist">Supreme Court decision watchlist</a>`)}
        <div class="wrap cc-body"><p class="muted-line" style="margin:12px 0 0">${SRC}</p><div class="cc-grid">${ORDER.map(k => { const n = (CI.courts[k] || {}).n || 0; return `<a class="cc-court" href="#/circuit/${k}"><b>${esc(COURTS[k][0])}</b><span>${esc(COURTS[k][1])}</span><em>${n ? fmt(n) + ' decisions' : 'No decisions indexed'}</em></a>`; }).join('')}</div>
        <div class="section-head"><div><h2>Latest decisions</h2></div></div><div id="cc-latest"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div></div></div>`;
      const el = document.getElementById('cc-latest');
      Promise.all(ys.map(([k, y]) => loadYear(k, y).then(L => [k, L]).catch(() => [k, []]))).then(R => {
        if (!el.isConnected) return;
        const all = R.flatMap(([k, L]) => L.slice(0, 12).map(e => [k, e])).sort((a, b) => (b[1].d || '').localeCompare(a[1].d || '')).slice(0, 24);
        if (el) el.innerHTML = all.length ? `<div class="cards">${all.map(([k, e]) => card(k, e, true)).join('')}</div>` : '<p class="muted-line">No decisions loaded.</p>';
      });
    });
  }

  /* #/circuit/<court>?y=&q=&k=: one court, one year at a time */
  function viewCourt(court, params) {
    if (!COURTS[court]) return viewNF();
    loadCircuits().then(CI => {
      const ys = years(CI, court);
      if (!ys.length) return notYet(esc(courtName(court)));
      const y = ys.includes(params.get('y')) ? params.get('y') : ys[0];
      const q = (params.get('q') || '').trim(), kf = params.get('k') || '', con = params.get('con') === '1', rvOnly = params.get('rv') === '1';
      const here = over => hashFor('circuit/' + court, Object.assign({ y: y === ys[0] ? undefined : y, q: q || undefined, k: kf || undefined, con: con ? '1' : undefined, rv: rvOnly ? '1' : undefined }, over));
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/scotus">Cases</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span><span>${esc(courtName(court))}</span>`,
        `Court of Appeals for the ${esc(courtName(court))}`, `${esc(COURTS[court][1])}. ${blurbCounts(CI, court)} <a href="${hashFor('circuits/judges', { c: court })}">Judges of this court</a> ${SRC}`)}
        <div class="wrap cc-body"><div class="cc-tools"><div class="seg cc-years" role="group" aria-label="Year" data-keep-scroll>${ys.map(v => `<a href="${hashFor('circuit/' + court, { y: v === ys[0] ? undefined : v, q: q || undefined, con: con ? '1' : undefined, rv: rvOnly ? '1' : undefined })}" class="${v === y ? 'on' : ''}">${v}</a>`).join('')}</div>
          <form id="cc-form" class="cc-search"><input class="input" id="cc-q" type="search" value="${esc(q)}" placeholder="Case name, judge, docket…" aria-label="Search this year"></form>
          <div class="cc-checks"><label class="check"><input type="checkbox" id="cc-con" ${con ? 'checked' : ''}> Constitutional only</label><label class="check"><input type="checkbox" id="cc-rv" ${rvOnly ? 'checked' : ''}> Reviewed by the Supreme Court</label></div></div>
        <div id="cc-list"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div></div></div>`;
      document.getElementById('cc-form').addEventListener('submit', ev => { ev.preventDefault(); location.hash = here({ q: document.getElementById('cc-q').value.trim() || undefined }); });
      document.getElementById('cc-con').addEventListener('change', ev => { location.hash = here({ con: ev.target.checked ? '1' : undefined }); });
      document.getElementById('cc-rv').addEventListener('change', ev => { location.hash = here({ rv: ev.target.checked ? '1' : undefined }); });
      loadYear(court, y).then(L => {
        const words = q.toLowerCase().split(/\s+/).filter(Boolean);
        const list = L.filter(e => (!con || e.cn) && (!rvOnly || e.rv) && (!kf || (e.k || []).includes(kf)) && words.every(w => [e.n, e.an, e.no, e.j, e.a, e.c, e.x].join(' ').toLowerCase().includes(w)));
        const kc = {}; L.forEach(e => (e.k || []).forEach(k => { kc[k] = (kc[k] || 0) + 1; }));
        const el = document.getElementById('cc-list'); if (!el) return;
        el.innerHTML = `<div class="cc-clauses">${Object.entries(kc).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, n]) => `<a class="tag${k === kf ? ' on' : ''}" href="${here({ k: k === kf ? undefined : k })}">${esc(clause(k))} <span class="n">${fmt(n)}</span></a>`).join('')}</div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> decision${list.length === 1 ? '' : 's'} in ${esc(y)}</div></div>
          ${list.length ? `<div class="cards">${list.map(e => card(court, e)).join('')}</div>` : '<div class="empty"><h3>No decisions found</h3><p>Try another year or fewer words.</p></div>'}`;
      }).catch(e => { const el = document.getElementById('cc-list'); if (el) el.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
    });
  }

  /* #/circuit/<court>/<year>/<id>?tab=opinion|sc */
  /* Good-law status (scripts/build_circuit_citator.py -> site-data/ccit/<court>-<year>.js, read from R2): the Supreme Court's review of the decision
     and what later decisions of the courts of appeals on this site record about it in their own words. f: the reasons, strongest
     first, each [status, in part, label, citing decision [id, court, date, name, cite] or null, quote, source (v review, h history
     note in a later citation, s the same court overruling it), decided by: ['s', Supreme Court id] or ['c', id, court, date, name, cite]];
     l: citing decisions [id, mentions, status?, label?], with each citing decision's [court, date, name, cite] in window.CCIT_G;
     n: how many there are. */
  const CC_COL = { r: 'red', o: 'orange', y: 'yellow', g: 'green' };
  const ccLink = (id, court, date, name) => `<a href="#/circuit/${esc(court)}/${esc((date || '').slice(0, 4))}/${esc(id)}"><i>${esc(name)}</i></a>`;
  const ccWhere = (court, date) => `${esc(bbCourt(court))} ${esc((date || '').slice(0, 4))}`;
  function ccBy(by, byId) {
    if (!by) return '';
    if (by[0] === 's') { const c = byId.get(by[1]); return c ? `<a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a>${c.cit ? ', ' + esc(c.cit) : ''} (${esc((c.dec || c.y || '').toString().slice(0, 4))})` : ''; }
    return by.length > 4 ? `${ccLink(by[1], by[2], by[3], by[4])}${by[5] ? ', ' + esc(by[5]) : ''} (${ccWhere(by[2], by[3])})` : '';
  }
  function ccitFlag(rec, byId, laterHref) {
    if (!rec) return '';
    const f = rec.f || [], top = f[0];
    let st = rec.s || '', head;
    if (top && st) {
      const by = ccBy(top[6], byId);
      if (top[5] === 'v') head = `${esc(top[2])}${by ? ' in ' + by.replace(/<[^>]+>/g, '') : ''}`;
      else if (top[5] === 's' && top[3]) head = `${esc(top[2])} in ${esc(top[3][3])} (${ccWhere(top[3][1], top[3][2])})`;
      else if (top[5] === 'a' && top[3]) head = `${esc(top[2])} in ${esc(top[3][3])} (${ccWhere(top[3][1], top[3][2])})`;
      else head = `${esc(top[2])}${top[6] && by ? ' by ' + by.replace(/<[^>]+>/g, '').replace(/, \d+ (?:U\. ?S\.|F\.\S*) \d+/, '') : ''}`;
      if (f.length > 1) head += ` and ${f.length - 1} more`;
    } else if (rec.n) {
      st = 'n'; head = `No negative history found in ${fmt(rec.n)} later decision${rec.n === 1 ? '' : 's'}`;
    } else return '';
    const why = f.map(x => {
      const by = ccBy(x[6], byId);
      const who = x[5] === 'v' ? `${esc(x[2])}${by ? ' in ' + by : ''}.`
        : x[5] === 's' ? `${esc(x[2])}: ${x[3] ? `${ccLink(x[3][0], x[3][1], x[3][2], x[3][3])} (${ccWhere(x[3][1], x[3][2])})` : ''} says:`
        : x[5] === 'a' ? `${esc(x[2])} in ${x[3] ? `${ccLink(x[3][0], x[3][1], x[3][2], x[3][3])} (${ccWhere(x[3][1], x[3][2])})` : 'a later decision'} <span class="cc-ai" title="Found by a word search and confirmed by an AI model, which can misread a sentence">AI-checked</span>:`
        : `${esc(x[2])}${by ? ' by ' + by : ''}. ${x[3] ? `As noted in ${ccLink(x[3][0], x[3][1], x[3][2], x[3][3])} (${ccWhere(x[3][1], x[3][2])}):` : ''}`;
      return `<p class="cit-why-h"><span class="lcf lcf-${x[0] === 'r' ? (x[1] ? 'p' : 'r') : x[0] === 'o' || x[0] === 'y' ? x[0] : 'g'}"></span> ${who}</p>${x[4] ? `<blockquote class="cit-quote">${/^…/.test(x[4]) ? '' : '“'}${esc(x[4])}${/…$/.test(x[4]) ? '' : '”'}</blockquote>` : ''}`;
    }).join('');
    const part = st === 'r' && rec.p ? ' cit-part' : '';
    return `<div class="cit-flagwrap cc-status"><button type="button" class="cit-flag cit-${CC_COL[st] || 'gray'}${part}" aria-expanded="false" title="Is it still good law? Tap for the decisions behind this status."><i></i>${head}<span class="cit-i" aria-hidden="true">?</span></button>${st !== 'n' && rec.n && rec.l && rec.l.length ? `<a class="cit-depth cc-later" href="${esc(laterHref)}">Cited in ${fmt(rec.n)} later decision${rec.n === 1 ? '' : 's'}</a>` : ''}
      <div class="cit-pop" hidden>${why}<p class="cit-note"><b>How this status is found.</b> Red means a later decision records that this one was reversed, vacated, overruled or abrogated (in part, when it says so), or the Supreme Court reversed or vacated it on review. Orange means a later decision says it was superseded by statute or rule or disapproved, or may have limited it; yellow means a later decision questioned it or declined to follow it. Orange and yellow signals marked AI-checked were found by a word search and confirmed by an AI model, which can misread a sentence. Green means the Supreme Court or a later decision records that it was affirmed. The status is computed from the later decisions' own words in the federal courts of appeals' published opinions on this site and the Supreme Court's review; it does not cover state or district courts. Read the decisions before relying on it.</p></div></div>`;
  }
  function ccitList(rec, id, home, up) {
    const G = window.CCIT_G || {};
    const li = r => {
      const [gid, dep, st, lab] = r, [court, date, name, cite] = G[gid] || [];
      if (!court) return '';
      const same = court === home;
      const auth = up ? `<span class="cit-lab cc-auth" title="This decision is unpublished, so it binds no later panel">${same ? 'Same circuit' : 'Other circuit'}</span>` : `<span class="cit-lab cc-auth${same ? ' cc-auth-same' : ''}" title="${same ? `A later ${esc(courtName(home))} panel, bound by this decision unless the court sitting en banc or the Supreme Court has overruled it` : `Another circuit: this decision is only persuasive there`}">${same ? 'Same circuit' : 'Other circuit'}</span>`;
      return `<li class="cit-row"><div class="cit-row-h"><a class="t" href="#/circuit/${esc(court)}/${esc((date || '').slice(0, 4))}/${esc(gid)}">${esc(name)}</a> ${auth}${lab ? ` <span class="cit-lab cc-lab-${esc(st)}">${esc(lab)}</span>` : ''}
        <span class="cit-dp" title="Times the later decision cites this one">${fmt(dep)} mention${dep === 1 ? '' : 's'}</span></div>
        <div class="cit-cite">${esc([bbCourt(court), cite, fmtDate(date)].filter(Boolean).join(' · '))}</div></li>`;
    };
    return `<p class="muted-line">Later decisions of the federal courts of appeals on this site that cite this one: decisions that record negative history first, then by how often they cite it.${rec.n > rec.l.length ? ` Showing ${fmt(rec.l.length)} of ${fmt(rec.n)}.` : ''} ${up ? 'It is unpublished, so it binds no later panel, in this circuit or any other.' : `Later ${esc(courtName(home))} panels are bound by it; other circuits treat it as persuasive authority.`}</p>
      <ul class="cit-list">${rec.l.map(li).join('')}</ul>
      <p class="muted-line" style="font-size:13px"><a href="https://www.courtlistener.com/?q=${encodeURIComponent('cites:(' + id + ')')}" target="_blank" rel="noopener">Every citing opinion, state and federal, on CourtListener ↗</a></p>`;
  }

  /* an id that is not in the court's list for the year: a decision moved to its right court, or a trial court's */
  function elsewhere(court, y, id, params) {
    loadData('circuit-moved', 'CIRCUIT_MOVED').catch(() => ({})).then(M => {
      if (M[id] && M[id] !== `${court}/${y}/${id}`) { location.replace(`#/circuit/${M[id]}${params.get('tab') ? '?tab=' + params.get('tab') : ''}`); return; }
      if (court !== 'cadc') return viewNF();
      return loadScriptOnce(`data/ddc/${y}.js`).catch(() => {}).then(() => {
        const e = ((window.DDC_IX || {})[y] || []).find(x => String(x.i) === String(id));
        if (!e) return viewNF();
        // a constitutional decision has its own page, with its appeal, among the district court's (app-district.js)
        return loadScriptOnce('app-district.js').then(() => window.LexDistrict.find('dcd', y, id)).catch(() => null).then(d => {
          if (d) { location.replace(`#/district-court/dcd/${y}/${id}${params.get('tab') ? '?tab=' + params.get('tab') : ''}`); return; }
          window.CIRCUIT_IX[`${court}-${y}`] = [...window.CIRCUIT_IX[`${court}-${y}`], { ...e, trial: 1 }];
          viewCase(court, y, id, params);
        });
      });
    });
  }

  /* The panel as links to the judges' pages. A judge sitting by designation has no page here: when the opinion names three judges
     and some have none, those stay as plain names, so the panel is never shown short. */
  const foldName = s => s.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/’/g, "'");
  function panelNames(e, JD, judge) {
    const pi = (e.pi || []).filter(i => JD[i]);
    const seen = new Set(), said = (e.j || '').replace(/\*|,? ?\b(?:Senior |Chief |Associate |Circuit |District )*Judges?\b\.?|,? (?:Jr|Sr|II|III|IV)\b\.?/g, ',').split(/,|;|\band\b/)
      .map(x => x.trim()).filter(x => x && !/^per ?curiam/i.test(x) && !seen.has(foldName(x)) && seen.add(foldName(x)));
    if (!pi.length) return e.j ? esc(e.j) : '';
    const last = i => foldName(JD[i][0]).replace(/ (?:jr\.?|sr\.?|ii|iii|iv)$/, '').split(' ').pop();
    const left = new Set(pi), out = said.map(x => { const i = [...left].find(k => foldName(x).split(' ').pop() === last(k)); if (i !== undefined) left.delete(i); return i === undefined ? [0, esc(x)] : [1, judge(i)]; });
    if (said.length !== 3 || pi.length >= 3 || left.size || /^[A-Z]{2,4}$/.test(said[0])) return pi.map(judge).join(', ');
    return out.map(x => x[1]).join(', ');
  }

  function viewCase(court, y, id, params) {
    if (!COURTS[court]) return viewNF();
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    const ofPage = L => {         // the Supreme Court cases the Overview names
      const e = L.find(x => String(x.i) === String(id)) || {}, r = (window.CCIT || {})[String(id)] || {};
      return [...(e.sc || []), e.rv && e.rv[0], ...(r.f || []).map(x => x[6] && x[6][0] === 's' && x[6][1])];
    };
    const ccit = loadScriptOnce(window.LexCore.bulkUrl(`ccit/${court}-${y}.js`)).catch(() => {});
    Promise.all([loadYear(court, y), Promise.all([loadYear(court, y), ccit]).then(([L]) => C.casesOf(ofPage(L))).catch(() => ({ cases: [] })), loadData('circuit-judges', 'CIRCUIT_JUDGES').catch(() => ({})),
      ccit, loadFlags()]).then(([L, S, JD]) => {
      const e = L.find(x => String(x.i) === String(id));
      if (!e) return elsewhere(court, y, id, params);
      const of = e.trial ? 'dcd' : court;
      const ebf = ebOf(id), up = unpub(e.c), eb = ebf && ebf[0] !== 'd';
      const rec = (window.CCIT || {})[String(id)];
      const byId = new Map(S.cases.map(c => [c.id, c]));
      const judge = i => { const j = JD[i]; return j ? `<a href="${judgeHref(i)}">${esc(j[0])}</a>` : ''; };
      const sc = (e.sc || []).map(i => byId.get(i)).filter(Boolean);
      let tab = params.get('tab') || '';
      const TABS = [['', 'Overview'], ['opinion', 'Opinion'], ...(rec && rec.l && rec.l.length ? [["later", `Cited by <span class="muted">${fmt(rec.n)}</span>`]] : []), ['authorities', 'Authorities']];
      if (tab === 'sc') tab = 'authorities';   // the old "Supreme Court cases cited" tab is part of the table of authorities
      if (!TABS.some(t => t[0] === tab)) tab = '';
      const href = k => `#/circuit/${court}/${y}/${id}${k ? '?tab=' + k : ''}`;
      const cl = `https://www.courtlistener.com/opinion/${encodeURIComponent(id)}/x/`;
      app.innerHTML = `<div class="fade-in"><div class="article${tab ? ' article-wide' : ''}">
        <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span>${e.trial ? esc(DDC) : `<a href="#/circuit/${court}">${esc(courtName(court))}</a><span>/</span><a href="${hashFor('circuit/' + court, { y })}">${esc(y)}</a>`}</div>
        <h1>${esc(e.n)}</h1>
        <div class="publine">${e.c ? esc(e.c) + ' · ' : ''}${esc(courtName(of))} · Decided ${esc(fmtDate(e.d))}${e.no ? ' · ' + esc(noOf(e.no)) : ''}</div>
        ${up || ebf ? `<div class="tags cc-flags">${flagTags(e, ebf)}</div>` : ''}
        <div class="case-acts" id="cc-cite"></div>
        ${ccitFlag(rec, byId, href('later'))}
        <div class="subtabs case-tabs cc-tabs" role="tablist">${TABS.map(([k, l]) => `<a href="${esc(href(k))}" data-tab="${k}" role="tab" aria-selected="${k === tab}" class="${k === tab ? 'on' : ''}">${l}</a>`).join('')}</div>
        <div class="case-panel" data-panel=""${tab ? ' hidden' : ''}>
          <dl class="kv cc-meta">
            ${panelNames(e, JD, judge) ? `<dt>${e.trial ? 'Judge' : 'Panel'}</dt><dd>${panelNames(e, JD, judge)}</dd>` : ''}
            ${e.ai && JD[e.ai] ? `<dt>Opinion by</dt><dd>${judge(e.ai)}</dd>` : e.a ? `<dt>Opinion by</dt><dd>${esc(e.a)}</dd>` : ''}
            <dt>Authority</dt><dd>${e.trial ? 'A trial court decision: persuasive only, and not binding on other judges, even in the same district.' : up ? `Unpublished decision (reported in the Federal Appendix): not binding precedent, even in the ${esc(courtName(court))}. It can be cited (Federal Rule of Appellate Procedure 32.1), and the court's own rules say what weight it carries.` : `${eb ? `Decided by the full court sitting en banc: binding precedent in the ${esc(courtName(court))}` : `Published opinion: binding precedent in the ${esc(courtName(court))}`}${(COURTS[court] || [])[1] && court !== 'cafc' && court !== 'cadc' ? ` (${esc(COURTS[court][1])})` : ''} until ${eb ? 'the Supreme Court or a later en banc court overrules it' : 'the court sitting en banc or the Supreme Court overrules it'}; persuasive in other circuits.`}${ebf && ebf[0] === 'd' ? ' This is an order denying rehearing en banc; the dissent from that denial is not the court\'s holding.' : ''}${rec && rec.s === 'r' ? ' <b>Check its negative history above before relying on it.</b>' : ''}</dd>
            ${e.op && e.op.length ? `<dt>Opinions</dt><dd>${e.op.map(o => esc({ majority: 'Opinion of the court', percuriam: 'Per curiam', plurality: 'Plurality', concurrence: 'Concurrence', part: 'Concurring in part, dissenting in part', dissent: 'Dissent' }[o] || 'Other')).join(', ')}</dd>` : ''}
            ${e.an ? `<dt>Also called</dt><dd>${esc(e.an)}</dd>` : ''}
            ${e.x ? `<dt>Disposition</dt><dd>${esc(e.x)}</dd>` : ''}
            ${e.f ? `<dt>Appeal from</dt><dd>${esc(e.f)}</dd>` : ''}
            ${(e.k || []).length ? `<dt>Constitution</dt><dd>${e.k.map(k => `<a class="tag" href="${esc(hashFor('corner/constitution', { c: k }))}">${esc(clause(k))}</a>`).join(' ')}</dd>` : ''}
            ${e.rv && byId.get(e.rv[0]) ? (() => { const r = byId.get(e.rv[0]); return `<dt>Supreme Court review</dt><dd>${esc(DISP[e.rv[1]] ? DISP[e.rv[1]].charAt(0).toUpperCase() + DISP[e.rv[1]].slice(1) : 'Reviewed')} in <a href="#/case/${esc(r.id)}"><i>${esc(r.n)}</i></a>${r.cit ? ', ' + esc(r.cit) : ''}${r.dec ? ' (' + esc(r.dec.slice(0, 4)) + ')' : ''}<span class="muted-line" style="font-size:12.5px;display:block">Disposition from the Supreme Court Database</span></dd>`; })() : ''}
            ${sc.length ? `<dt>Supreme Court</dt><dd>Cites ${sc.length} Supreme Court decision${sc.length === 1 ? '' : 's'}, among them ${sc.slice(0, 3).map(c => `<a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a>`).join(', ')}</dd>` : ''}
          </dl>
          <div id="cc-described" hidden></div>
          <div id="cc-defines" hidden></div>
          <div id="cc-split" hidden></div>
          <div id="cc-cert" hidden></div>
          <div id="cc-score" hidden></div>
          <div id="cc-doctrines" hidden></div>
          <div id="cc-usc" hidden></div>
          <div id="cc-articles" hidden></div>
          ${e.au && e.au.length ? `<h2 class="cc-h2">Oral argument</h2>${e.au.map(a => `<div class="cc-audio"><audio controls preload="none" src="${esc(a[2])}" title="${esc(e.n)}: oral argument"></audio><span class="muted">${a[1] ? Math.round(a[1] / 60) + ' min · ' : ''}<a href="${esc(a[3])}" target="_blank" rel="noopener">CourtListener ↗</a>${a[4] ? ` · <a href="${esc(a[4])}" target="_blank" rel="noopener">Court's file ↗</a>` : ''}</span></div>`).join('')}<p class="muted-line" style="font-size:13px">Recording made by the court (a federal government work, public domain), as mirrored by CourtListener.</p>` : ''}
          <div class="briefs">
            <a class="brief" href="${esc(href('opinion'))}"><b>Read the opinion</b><span>Full text with the cited Supreme Court cases and constitutional provisions linked</span><em>Opinion</em></a>
            ${e.u ? `<a class="brief" href="${esc(e.u)}" target="_blank" rel="noopener"><b>Court's copy</b><span>The opinion as the court published it</span><em>PDF ↗</em></a>` : ''}
            ${e.src === 'court' ? '' : `<a class="brief" href="${esc(cl)}" target="_blank" rel="noopener"><b>CourtListener</b><span>Docket, citing opinions and related filings</span><em>courtlistener.com ↗</em></a>`}
          </div>
          <p class="muted-line cc-src">${e.src === 'court' ? 'From the court\'s own opinion feed (public-domain PDF).' : SRC}</p>
        </div>
        <div class="case-panel" data-panel="opinion"${tab === 'opinion' ? '' : ' hidden'}></div>
        ${rec && rec.l && rec.l.length ? `<div class="case-panel" data-panel="later"${tab === 'later' ? '' : ' hidden'}><div data-csearch></div>${ccitList(rec, id, court, up)}</div>` : ''}
        <div class="case-panel" data-panel="authorities"${tab === 'authorities' ? '' : ' hidden'}><p class="muted-line"><span class="spinner sm"></span> Reading the opinion’s citations…</p></div>
        </div></div></div>`;
      const fb = app.querySelector('.cc-status .cit-flag');
      if (fb) fb.addEventListener('click', () => { const pop = app.querySelector('.cc-status .cit-pop'); pop.hidden = !pop.hidden; fb.setAttribute('aria-expanded', String(!pop.hidden)); });
      // "Copy citation" in Bluebook form (app-bluebook.js); a selection in the Opinion tab adds a pin cite
      const citeFor = pin => window.LexCite && LexCite.build({ name: e.n, cite: e.c, docket: e.no, date: e.d, court: bbCourt(of), pin });
      if (window.LexCite) { LexCite.pinSource = null; LexCite.button(document.getElementById('cc-cite'), citeFor); }
      loadScriptOnce('app-described.js').then(() => window.LexDescribed.mount(document.getElementById('cc-described'), `${court}/${y}/${id}`, 'described-cir')).catch(() => {});
      if (!e.trial) loadScriptOnce('app-defined.js').then(() => window.LexDefined.mount(document.getElementById('cc-defines'), `${court}/${y}/${id}`)).catch(() => {});
      mountSplit(document.getElementById('cc-split'), id);
      mountCert(document.getElementById('cc-cert'), id);
      if (!e.trial) mountScore(document.getElementById('cc-score'), court, id);
      mountDoctrines(document.getElementById('cc-doctrines'), e.sc || []);
      mountArticles(document.getElementById('cc-articles'), e);
      if (/^\d+$/.test(String(id))) loadScriptOnce('app-code.js').then(() => window.LexCode.mountCase(document.getElementById('cc-usc'), `${court}-${(e.d || '').slice(0, 4)}`, String(id))).catch(() => {});
      const scList = () => sc.length ? `<p class="muted-line">Supreme Court decisions this opinion cites, most cited first.</p><ul class="cc-sclist">${sc.map(c => `<li><a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a> <span class="muted">${esc([c.cit, (c.dec || '').slice(0, 4) || c.y].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>` : '<p class="muted-line">The opinion text is not available.</p>';
      const opCtx = { file: `${R2}${court}/${y}/${id}`, loadScriptOnce, loadData };
      let opShown = false, toaShown = false;
      // the Opinion and Authorities tabs link any case the text names, so they need the whole list of cases
      let every = null;
      const allCases = () => every || (every = C.caseNames().then(A => { S = A; A.cases.forEach(c => byId.set(c.id, c)); }).catch(() => {}));
      const showTab = k => {
        app.querySelectorAll('.case-panel').forEach(p => { p.hidden = p.dataset.panel !== k; });
        app.querySelectorAll('.case-tabs [data-tab]').forEach(a => { const on = a.dataset.tab === k; a.classList.toggle('on', on); a.setAttribute('aria-selected', String(on)); });
        app.querySelector('.article').classList.toggle('article-wide', !!k);
        if (k === 'authorities' && !toaShown) {
          toaShown = true;
          const el = app.querySelector('[data-panel="authorities"]');
          if (!window.LexTOA || !window.LC_OPINION) { el.innerHTML = scList(); return; }
          Promise.all([window.LC_OPINION.data('c/' + id, opCtx), allCases()]).then(([d]) => window.LexTOA.render(el, {
            d, selfId: 'c/' + id, mainLabel: 'Majority opinion', cases: S.cases, caseById: i => byId.get(i), hashFor, statutes: (window.STATUTE_REFS && window.STATUTE_REFS.statutes) || [],
            articleById: aid => (C.articleList ? C.articleList() : []).find(a => a.id === aid), loadScript: src => loadScriptOnce(src),
            atHref: (oi, at) => { const m = /^op\d+-([pn])(\d+)$/.exec(at); return `${href('opinion')}${oi ? '&op=' + oi : ''}${m ? `&${m[1] === 'p' ? 'para' : 'fn'}=${m[2]}` : ''}`; },
            usc: /^\d+$/.test(String(id)) ? () => loadScriptOnce('app-code.js').then(() => window.LexCode.caseRefs(`${court}-${(e.d || '').slice(0, 4)}`, String(id))) : null
          })).catch(() => { el.innerHTML = scList(); });
        }
        if (k === 'opinion' && !opShown && window.LC_OPINION) {
          opShown = true;
          const panel = app.querySelector('[data-panel="opinion"]');
          panel.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading the opinion…</p>';
          allCases().then(() => panel.isConnected && window.LC_OPINION.show(panel, { id: 'c/' + id, n: e.n }, {
            file: `${R2}${court}/${y}/${id}`, toaHref: href('authorities'), cite: e.c || '', paren: `(${bbCourt(of)} ${(e.d || '').slice(0, 4)})`, citeFor, hashFor, cases: S.cases, caseById: i => byId.get(i), articles: C.articleList ? C.articleList() : [], loadScriptOnce, loadData,
            fallback: 'The court\'s copy and CourtListener are linked on the Overview tab.'
          }));
        }
      };
      app.querySelectorAll('.case-tabs [data-tab]').forEach(a => a.addEventListener('click', ev => { ev.preventDefault(); history.replaceState(null, '', a.getAttribute('href')); showTab(a.dataset.tab); }));
      const cs = app.querySelector('[data-csearch]');
      if (cs) loadScriptOnce('app-citing-search.js').then(() => window.LexCitingSearch.mount(cs, { name: e.n, cites: [e.c] })).catch(() => {});
      const lt = app.querySelector('.cc-later');
      if (lt) lt.addEventListener('click', ev => { ev.preventDefault(); history.replaceState(null, '', lt.getAttribute('href')); showTab('later'); });
      if (tab) showTab(tab);
      document.title = `${e.n} (${e.trial ? 'D.D.C.' : courtName(court)} ${y}) · Lex Constitutio`;
    }).catch(() => viewNF());
  }

  /* Circuit splits (PLANS/circuit-courts.md phase 3; scripts/build_splits.py --group -> data/splits.js). Computed, not editorial:
     split language found by a phrase scan, the question and sides read by a local model and checked against the opinion text. */
  const KIND = { constitutional: 'Constitutional', statutory: 'Statutory', procedural: 'Procedural' };
  const short = k => (courtName(k) || k).replace(' Circuit', '');
  // splits.js, plus data/pending.js (scripts/build_pending.py): petitions and grants from the split's decisions, by docket record
  const loadSplits = () => Promise.all([loadData('splits', 'SPLITS'), loadData('pending', 'PENDING').catch(() => null),
    loadData('split-signals', 'SPLIT_SIGNALS').catch(() => null), loadFlags(), loadLinks()]).then(([D]) => D);
  /* Optional split links. Keep doctrine suggestions from cited cases separate from direct tags. */
  const loadLinks = () => Promise.all([loadData('split-links', 'SPLIT_LINKS'), loadData('clause-xwalk', 'CLAUSE_XWALK'),
    loadData('doctrines-index', 'DOCTRINES_INDEX')]).catch(() => null);
  const LK = () => (window.SPLIT_LINKS && window.CLAUSE_XWALK && window.DOCTRINES_INDEX) ? window.SPLIT_LINKS : null;
  const linksOf = x => (LK() && LK().s[x.id]) || null;
  // a clause slug ("free-speech") or, where the text names only the amendment, a constitution key ("am1")
  const clauseLabel = c => { const X = window.CLAUSE_XWALK, r = X && X.c[c]; return r ? r[1] : clause(c); };
  const doctrineName = d => ((window.DOCTRINES_INDEX && window.DOCTRINES_INDEX.d.find(r => r[0] === d)) || [d, d])[1];
  const citedDoctrines = x => LK()?.cited?.[x.id] || {};
  function citationRows(x, byId) {
    const precedent = id => {
      const c = byId.get(id);
      return `<a href="#/case/${esc(id)}"><i>${esc(c?.n || id)}</i>${c?.dec ? ' (' + esc(c.dec.slice(0, 4)) + ')' : ''}</a>`;
    };
    return Object.entries(citedDoctrines(x)).map(([d, cases]) => `<div class="sp-about">
      <span class="sp-about-h">Doctrine suggested by citations</span>
      <a class="tag" href="#/doctrines/${esc(d)}">${esc(doctrineName(d))}</a>
      <span>Cases cited by the circuit courts · ${cases.map(precedent).join(' · ')}</span></div>`).join('');
  }
  function aboutRow(x) {
    const l = linksOf(x);
    if (!l || ![0, 1, 6, 7].some(i => l[i]?.length)) return '';
    return `<div class="sp-about">${l[0].length ? `<span class="sp-about-h">Constitution</span>${l[0].map(c => `<a class="tag" href="${esc(hashFor('corner/constitution', { c }))}">${esc(clauseLabel(c))}</a>`).join('')}` : ''}
      ${l[1].length ? `<span class="sp-about-h">Doctrine</span>${l[1].map(d => `<a class="tag" href="#/doctrines/${esc(d)}">${esc(doctrineName(d))}</a>`).join('')}` : ''}
      ${(l[6] || []).length || (l[7] || []).length ? `<span class="sp-about-h">Statute</span>${(l[6] || []).map(u => `<a class="tag" href="#/code/${esc(u)}">${esc(u.replace('/', ' U.S.C. § '))}</a>`).join('')}${(l[7] || []).filter(a => !(l[6] || []).includes((LK().acts[a] || [])[1])).map(a => `<a class="tag" href="#/statutes/${esc(a)}">${esc((LK().acts[a] || [a])[0])}</a>`).join('')}` : ''}
      <span class="sp-about-src">From the question and sides</span></div>`;
  }
  /* scripts/build_split_signals.py -> data/split-signals.js: s: split id -> {t: each side's test}. */
  const SG = () => window.SPLIT_SIGNALS || null;
  const sigOf = x => (SG() && SG().s[x.id]) || null;
  const pendOf = x => ((window.PENDING || {}).s || {})[x.id] || [];
  const spSt = x => x.sc.length ? 'resolved' : (x.pd || []).length || pendOf(x).some(r => r[2] === 'granted' || r[2] === 'argued') ? 'pending'
    : pendOf(x).some(r => r[2] === 'petition') ? 'petition' : 'open';
  const ST = { resolved: 'Resolved', pending: 'Before the Supreme Court', petition: 'Petition pending', open: 'Open' };
  const badge = (x, open) => { const st = spSt(x); return `<span class="sp-badge${{ resolved: ' res', pending: ' pend', petition: ' pet' }[st] || ''}">${st === 'open' ? open : ST[st]} · ${esc(splitScore(x))}</span>`; };
  const PSTAGE = { resp: 'waiting for a response', dist: 'set for conference', conf: 'considered at conference, no action yet' };
  const pendLink = (r, inner) => /^https?:/.test(r[5]) ? `<a href="${esc(r[5])}" target="_blank" rel="noopener">${inner}</a> <span class="ext">↗</span>` : `<a href="${esc(r[5])}">${inner}</a>`;
  function pendRows(x) {
    const shown = new Set((x.pd || []).map(p => String(p[0]).split('/').pop()));
    const rows = pendOf(x).filter(r => !shown.has(r[0]));
    if (!rows.length) return '';
    const from = r => { const d = x.ds.find(v => String(v[0]) === String(r[4])); return d ? `from <a href="#/circuit/${fileCourt(d[1])}/${esc(String(d[2]).slice(0, 4))}/${esc(String(d[0]))}">the ${d[1] === 'dcd' ? 'District Court' : esc(short(d[1])) + ' Circuit'}'s decision</a>` : ''; };
    const what = r => r[2] === 'argued' ? `Argued ${esc(fmtDate(r[3]))}, awaiting decision` : r[2] === 'granted' ? `Review granted ${esc(fmtDate(r[3]))}`
      : r[2] === 'denied' ? `Review denied ${esc(fmtDate(r[3]))}` : `Petition filed ${esc(fmtDate(r[3]))}${PSTAGE[r[6]] ? ', ' + PSTAGE[r[6]] : ''}`;
    return `<ul class="cc-sclist sp-pend">${rows.map(r => `<li${r[2] === 'denied' ? ' class="muted-row"' : ''}>${pendLink(r, `<i>${esc(r[1])}</i>`)} <span class="muted">No. ${esc(r[0])} · ${what(r)}${from(r) ? ' · ' + from(r) : ''}</span></li>`).join('')}</ul>
      <p class="muted-line sp-pend-note">Petitions asking the Supreme Court to review a decision listed here, from the Court's docket. A petition can raise other questions as well.</p>`;
  }
  const splitScore = x => x.sides.filter(sd => sd.c.length).map(sd => sd.c.length).join(' to ');
  const chips = (sd, i) => sd.c.map(k => `<a class="sp-chip sp-s${i % 4}" href="#/circuit/${k}" title="${esc(courtName(k))}">${esc(short(k))}</a>`).join('');
  const HOW = { k: 'says it took up the question to resolve a split among the courts of appeals, and cites decisions listed here.',
    r: 'reviewed a decision listed here and decided this question.', n: 'decided the same case as a decision listed here.' };
  const NOTICE = '<p class="sp-notice"><b>Automated summary.</b> Each split is identified directly from the opinions\' text and summarized by an AI model, with each quoted sentence verified verbatim against the opinion. Questions and side labels are AI-generated; read the opinions before relying on them.</p>';
  function splitsHead(title, blurb) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Cases</a><span>/</span>${title === 'Circuit splits' ? '<span>Circuit splits</span>' : '<a href="#/splits">Circuit splits</a>'}</div>
      ${courtSwitch('splits')}<h1>${esc(title)}</h1>${blurb ? `<p>${blurb}</p>` : ''}</div>`;
  }

  /* #/splits?q=&kind=&st=&c= */
  function viewSplits(params) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadSplits().then(D => {
      const q = (params.get('q') || '').trim(), kind = params.get('kind') || '', stf = params.get('st') || '', cf = params.get('c') || '';
      // ?d=<doctrine> and ?cl=<clause slug or key>: the splits tagged with it (a doctrine takes in its narrower doctrines;
      // a key takes in the clauses under it), from the doctrine and clause pages
      const df = LK() ? params.get('d') || '' : '', clf = LK() ? params.get('cl') || '' : '', uf = LK() ? params.get('u') || '' : '';
      // ?u=<title>/<section>: splits citing the section, or about a major statute whose page leads with it (as on the Code page)
      const uActs = uf ? Object.keys(LK().acts || {}).filter(a => LK().acts[a][1] === uf) : [];
      const kids = df ? new Set([df, ...window.DOCTRINES_INDEX.d.filter(r => r[6] === df).map(r => r[0])]) : null;
      const X = window.CLAUSE_XWALK, under = clf && X ? new Set([clf, ...(X.u[clf] || []), ...(X.c[clf] ? [X.c[clf][0]] : [])]) : null;
      const direct = r => r[1].some(d => kids.has(d));
      const tagged = x => { const l = linksOf(x); return (!kids || (l && (direct(l) || Object.keys(citedDoctrines(x)).some(d => kids.has(d))))) && (!under || (l && l[0].some(c => under.has(c))))
        && (!uf || (l && ((l[6] || []).includes(uf) || (l[7] || []).some(a => uActs.includes(a))))); };
      const here = over => hashFor('splits', Object.assign({ q: q || undefined, kind: kind || undefined, st: stf || undefined, c: cf || undefined, d: df || undefined, cl: clf || undefined, u: uf || undefined }, over));
      const words = q.toLowerCase().split(/\s+/).filter(Boolean);
      const list = D.s.filter(x => tagged(x) && (!kind || x.kind === kind) && (!stf || spSt(x) === stf) &&
        (!cf || x.sides.some(sd => sd.c.includes(cf))) && words.every(w => [x.q, ...x.sides.map(sd => sd.p), ...x.ds.map(d => d[3])].join(' ').toLowerCase().includes(w)));
      const kc = {}; D.s.forEach(x => { kc[x.kind] = (kc[x.kind] || 0) + 1; });
      const sc = { open: 0, petition: 0, pending: 0, resolved: 0 }; D.s.forEach(x => { sc[spSt(x)]++; });
      app.innerHTML = `<div class="fade-in">${splitsHead('Circuit splits', `${fmt(D.n)} questions on which the federal courts of appeals disagree, found in their published opinions: ${fmt(sc.open + sc.petition)} still open${sc.petition ? ` (${fmt(sc.petition)} with a petition pending)` : ''}, ${sc.pending ? fmt(sc.pending) + ' now before the Supreme Court, ' : ''}${fmt(sc.resolved)} later resolved by the Supreme Court. <a href="#/search?type=mention&by=circuit${q ? `&q=${encodeURIComponent(q)}` : ''}">Compare every circuit on your own question</a>`)}
        <div class="wrap cc-body">${NOTICE}
          <div class="cc-tools"><form id="sp-form" class="cc-search"><input class="input" id="sp-q" type="search" value="${esc(q)}" placeholder="Search the questions, sides and cases…" aria-label="Search the splits"></form>
            <div class="seg" role="group" aria-label="Status">${[['', 'All'], ['open', 'Open'], ['petition', 'Petition pending'], ['pending', 'Before the Court'], ['resolved', 'Resolved']].map(([v, l]) => `<a href="${here({ st: v || undefined })}" class="${v === stf ? 'on' : ''}">${l}</a>`).join('')}</div>
            <select class="input sp-court" id="sp-c" aria-label="Circuit"><option value="">Any circuit</option>${ORDER.map(k => `<option value="${k}"${k === cf ? ' selected' : ''}>${esc(courtName(k))}</option>`).join('')}</select></div>
          ${df || clf || uf ? `<div class="sp-about sp-filter"><span class="sp-about-h">Tagged</span>${df ? `<a class="tag on" href="${here({ d: undefined })}" title="Show all splits">${esc(doctrineName(df))} ✕</a>` : ''}${clf ? `<a class="tag on" href="${here({ cl: undefined })}" title="Show all splits">${esc(clauseLabel(clf))} ✕</a>` : ''}${uf ? `<a class="tag on" href="${here({ u: undefined })}" title="Show all splits">${esc(uf.replace('/', ' U.S.C. § '))} ✕</a>` : ''}<span class="sp-about-src">${df ? 'Doctrine matches can include suggestions from citations' : 'From the question and sides'}</span></div>` : ''}
          <div class="cc-clauses">${Object.keys(KIND).filter(k => kc[k]).map(k => `<a class="tag${k === kind ? ' on' : ''}" href="${here({ kind: k === kind ? undefined : k })}">${KIND[k]} <span class="n">${fmt(kc[k])}</span></a>`).join('')}</div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> split${list.length === 1 ? '' : 's'}</div></div>
          ${list.length ? `<div class="sp-list">${list.slice(0, 200).map(x => `<a class="sp-row" href="#/split/${esc(x.id)}">
              <div class="sp-row-top">${badge(x, 'Open')}<span class="muted">${esc(KIND[x.kind] || '')} · latest ${esc(x.d)} · ${x.ds.length} decision${x.ds.length === 1 ? '' : 's'}${kids && !direct(linksOf(x)) ? ' · Doctrine suggested by citations' : ''}</span></div>
              <b>${esc(x.q)}</b>
              <div class="sp-chips">${x.sides.filter(sd => sd.c.length).map((sd, i) => `<span class="sp-side">${sd.c.map(k => `<span class="sp-chip sp-s${i % 4}">${esc(short(k))}</span>`).join('')}</span>`).join('<span class="sp-vs">vs.</span>')}</div></a>`).join('')}</div>
            ${list.length > 200 ? `<p class="muted-line">Showing the first 200. Search or filter to narrow the list.</p>` : ''}` : '<div class="empty"><h3>No splits found</h3><p>Try fewer words or another filter.</p></div>'}
          <p class="muted-line cc-src">${esc(D.src)}. Updated ${esc(D.updated)}.</p></div></div>`;
      document.getElementById('sp-form').addEventListener('submit', ev => { ev.preventDefault(); location.hash = here({ q: document.getElementById('sp-q').value.trim() || undefined }); });
      document.getElementById('sp-c').addEventListener('change', ev => { location.hash = here({ c: ev.target.value || undefined }); });
      document.title = 'Circuit splits · Lex Constitutio';
    }).catch(() => { app.innerHTML = `<div class="fade-in">${splitsHead('Circuit splits', 'Circuit split data could not be loaded right now. Please try again later.')}</div>`; });
  }

  const decRef = (x, id) => { const d = x.ds.find(v => String(v[0]) === String(id)); return d ? `<a href="#/circuit/${fileCourt(d[1])}/${esc(String(d[2]).slice(0, 4))}/${esc(String(d[0]))}"><i>${esc(d[3])}</i></a> <span class="muted">(${esc(bbCourt(d[1]))} ${esc(String(d[2]).slice(0, 4))})</span>` : ''; };
  /* each side's test, one sentence in a court's own words (checked verbatim against the opinion by the builder) */
  function sideTest(x, i) {
    const t = ((sigOf(x) || {}).t || []).find(r => r[0] === i);
    if (!t) return '';
    return `<div class="sp-test"><span class="sp-test-h">The test, in the court's words</span><blockquote>“${esc(t[2])}”</blockquote>
      <span class="sp-test-src">${decRef(x, t[1])}. Sentence picked automatically from the opinion; read it in context.</span></div>`;
  }
  /* #/split/<id> */
  function viewSplit(id) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadSplits().then(D => {
      const x = D.s.find(v => v.id === id);
      return C.casesOf(x ? [...x.sc, ...Object.values(citedDoctrines(x)).flat()] : []).catch(() => ({ cases: [] })).then(S => [D, S, x]);
    }).then(([D, S, x]) => {
      if (!x) return viewNF();
      const byId = new Map(S.cases.map(c => [c.id, c]));
      const dec = d => `<li><a href="#/circuit/${fileCourt(d[1])}/${esc(String(d[2]).slice(0, 4))}/${esc(String(d[0]))}"><i>${esc(d[3])}</i></a> <span class="muted">${esc([courtName(d[1]), d[4], String(d[2]).slice(0, 4)].filter(Boolean).join(' · '))}</span>${flagTags({ c: d[4] }, ebOf(d[0])) ? ` <span class="tags sp-dflags">${flagTags({ c: d[4] }, ebOf(d[0]))}</span>` : ''}${d[6] ? `<blockquote class="sp-quote">“${esc(d[6])}”</blockquote>` : ''}</li>`;
      const other = x.ds.filter(d => d[5] < 0 || !x.sides[d[5]]);
      const res = x.sc.map(i => byId.get(i)).filter(Boolean), pend = x.pd || [];
      const yrs = x.ds.map(d => String(d[2]).slice(0, 4)).filter(Boolean).sort();
      app.innerHTML = `<div class="fade-in sp-detail">${splitsHead(x.q)}
        <div class="wrap cc-body">
          <div class="sp-row-top">${badge(x, 'Open split')}<span class="muted">${esc(KIND[x.kind] || '')} question · ${yrs.length ? (yrs[0] === yrs.at(-1) ? esc(yrs[0]) : esc(yrs[0]) + '–' + esc(yrs.at(-1))) : ''}</span></div>
          <p class="muted-line sp-note">Questions and side labels are AI-generated from the quoted passages.</p>
          ${aboutRow(x)}
          ${citationRows(x, byId)}
          <div class="sp-sides">${x.sides.map((sd, i) => { const ds = x.ds.filter(d => d[5] === i); return `<section class="sp-col sp-c${i % 4}"><h3>Side ${i + 1}</h3><p class="sp-pos">${esc(sd.p)}</p>
            <div class="sp-chips">${sd.c.length ? chips(sd, i) : '<span class="muted">No circuit named</span>'}</div>
            ${sideTest(x, i)}
            ${ds.length ? `<ul class="cc-sclist">${ds.map(dec).join('')}</ul>` : ''}</section>`; }).join('')}</div>
          ${other.length ? `<h2 class="cc-h2">Also discussing this split</h2><ul class="cc-sclist">${other.map(dec).join('')}</ul>` : ''}
          <h2 class="cc-h2">Supreme Court review</h2>
          <div id="sp-cert"></div>
          ${pend.length ? `<p>${pend.map(p => `The Supreme Court agreed to hear <a href="#/case/${esc(p[0])}"><i>${esc(p[1])}</i></a> on ${esc(fmtDate(p[2]))}. It is the same case as ${x.ds.length === 1 ? 'the decision' : 'a decision'} listed here, and the Court has not decided it yet.`).join(' ')}</p>` : ''}
          ${pendRows(x)}
          ${res.length ? res.map(c => `<p><a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a>${c.cit ? ', ' + esc(c.cit) : ''}${c.dec ? ' (' + esc(c.dec.slice(0, 4)) + ')' : ''} ${HOW[(x.how || {})[c.id]] || HOW.k}</p>`).join('') : pend.length || pendOf(x).length ? '' : '<p class="muted-line">None found. No Supreme Court case reviewed a decision listed here, and no Supreme Court opinion since 2011 says it resolved this split while citing them.</p>'}
          ${NOTICE}<p class="muted-line cc-src">${esc(D.src)}.</p></div></div>`;
      document.title = `Circuit split: ${x.q.slice(0, 70)} · Lex Constitutio`;
      loadCertLinks().then(CL => {
        const el = document.getElementById('sp-cert'), hits = x.ds.filter(d => CL[String(d[0])]);
        if (!el || !hits.length) return;
        el.innerHTML = `<p>Petitions asking the Supreme Court to review a decision listed here:</p><ul class="cc-sclist">${hits.map(d => `<li>${certLine(CL[String(d[0])], `<i>${esc(d[3])}</i>`)}</li>`).join('')}</ul>`;
      }).catch(() => {});
    }).catch(() => viewNF());
  }

  /* Petitions to the Supreme Court (scripts/cert_watch.py -> data/certwatch-links.js: decision id -> [docket, status, chance, date]) */
  const CERT_ST = { P: 'pending', D: 'denied', G: 'granted', R: 'granted and decided without argument', V: 'granted; the judgment was vacated and the case sent back', X: 'dismissed' };
  const certPct = p => p >= 0.995 ? '>99%' : p < 0.005 ? '<1%' : Math.round(p * 100) + '%';
  const certLine = (l, withName) => `${withName ? withName + ': ' : ''}<a href="https://www.supremecourt.gov/docket/docketfiles/html/public/${esc(l[0])}.html" target="_blank" rel="noopener">No. ${esc(l[0])}</a>, ${esc(CERT_ST[l[1]] || '')}${l[1] !== 'P' && l[3] ? ' ' + esc(fmtDate(l[3])) : ''}${l[1] === 'P' && l[2] != null ? ` · <a href="#/petitions">chance of review ${certPct(l[2])}</a>` : ''}`;
  const loadCertLinks = () => loadData('certwatch-links', 'CERTWATCH_LINKS');
  /* Doctrines reached through cited Supreme Court cases (docs/data/doctrines.js, zero extra backend files) */
  function mountDoctrines(el, scIds) {
    if (!el || !scIds.length) return;
    const here = location.hash, set = new Set(scIds);
    loadData('doctrine-cases', 'DOCTRINE_CASES').then(D => {
      if (location.hash !== here || !el.isConnected) return;
      const count = new Map();
      for (const cid of set) for (const i of D.c[cid] || []) count.set(i, (count.get(i) || 0) + 1);
      const hits = [...count].map(([i, n]) => [...D.d[i], n]);
      hits.sort((a, b) => b[2] - a[2] || a[1].localeCompare(b[1]));
      if (!hits.length) return;
      const chip = ([did, dnm, n]) => `<a class="chip" style="white-space:normal;max-width:100%;line-height:1.3" href="#/doctrines/${esc(did)}">${esc(dnm)} <span class="muted-line" style="font-size:12.5px">${fmt(n)}</span></a>`;
      el.hidden = false;
      el.innerHTML = `<h2 class="cc-h2">Doctrines reached</h2>
        <div style="display:flex;flex-wrap:wrap;gap:6px">${hits.slice(0, 12).map(chip).join('')}</div>
        ${hits.length > 12 ? `<details style="margin-top:8px"><summary class="muted-line" style="cursor:pointer;font-size:13px">Show all ${fmt(hits.length)} doctrines</summary><div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:6px">${hits.slice(12).map(chip).join('')}</div></details>` : ''}
        <p class="muted-line" style="font-size:12.5px;margin-top:6px">Through the ${fmt(scIds.length)} Supreme Court decision${scIds.length === 1 ? '' : 's'} this opinion cites.</p>`;
    }).catch(() => {});
  }

  /* Law review articles discussing this decision (shows exact citation matches if articles are already in memory, plus a direct search link; avoids loading articles.js on circuit page load) */
  function mountArticles(el, e) {
    if (!el || !e) return;
    const q = e.c ? String(e.c).split(';')[0].trim() : String(e.n || '').trim();
    if (!q) return;
    const list = C.articleList ? C.articleList() : [];
    const hits = [];
    if (list.length && e.c) {
      const needle = q.toLowerCase();
      for (const a of list) {
        if (((a.t || '') + ' ' + (a.ab || '')).toLowerCase().includes(needle)) {
          hits.push(a);
          if (hits.length >= 6) break;
        }
      }
    }
    el.hidden = false;
    el.innerHTML = `<h2 class="cc-h2">Scholarship</h2>
      ${hits.length ? `<ul class="cc-sclist">${hits.map(a => `<li><a href="#/article/${encodeURIComponent(a.id)}">${esc(a.t)}</a> <span class="muted">${esc((a.a || []).slice(0, 2).join(', '))}${a.y ? ' · ' + esc(a.y) : ''}</span></li>`).join('')}</ul>` : ''}
      <p class="muted-line" style="font-size:13.5px;margin:4px 0 0"><a class="link-arrow" style="white-space:normal" href="${esc(hashFor('search', { q, type: 'articles' }))}">Search law review articles for “${esc(q)}”</a></p>`;
  }

  function mountCert(el, id) {
    if (!el) return;
    loadCertLinks().then(L => {
      const l = L[String(id)];
      if (!l || !el.isConnected) return;
      el.innerHTML = `<div class="panel sp-on-case"><h4>Petition to the Supreme Court</h4><p>${certLine(l)}</p><p class="muted-line" style="font-size:12.5px">From the Supreme Court’s docket. <a href="#/petitions">All petitions</a></p></div>`;
      el.hidden = false;
    }).catch(() => {});
  }

  /* Supreme Court decision watchlist (scripts/build_cert_score.py -> data/cert-score.js): recent published decisions scored on
     opinion and case features, shown as a multiple of the usual rate with the inputs that raise it.
     w: [court, id, date, name, cite, multiple, percentile, [reasons], petition link or 0, constitutional, text read] */
  const loadScore = () => loadData('cert-score', 'CERT_SCORE');
  const multTxt = m => (m >= 10 ? String(Math.round(m)) : (Math.round(m * 10) / 10).toFixed(1).replace(/\.0$/, '')) + '×';
  const pctTxt = n => n >= 100 ? 'the top 1%' : `the top ${Math.max(1, 100 - n)}%`;
  const whyTags = (S, why) => why.map(k => `<span class="tag cs-why">${esc((S.labels || {})[k] || k)}</span>`).join('');
  function scoreMethod(S) {
    const t = S.test, m = t.model, d = t.draft, perK = x => x * 1000 >= 10 ? String(Math.round(x * 1000)) : (x * 1000).toFixed(1);
    const usual = S.model.usual;
    return `<p>The outcome is a linked Supreme Court decision within two years (730 days) of the circuit decision. A grant of certiorari alone does not count. The site may miss decisions it cannot link by reporter citation.</p>
      <p>The model uses the court, parties, panel, constitutional provisions, earlier Supreme Court citations and language in the opinion, including discussion of a circuit split. It excludes the current split directory and petition status. Archived opinions may include later amendments or rehearing text.</p>
      <p>Of ${fmt(S.model.n)} training decisions from ${S.model.trained[0]} to ${S.model.trained[1]}, ${fmt(S.model.hits)} had a linked decision within two years. The model’s recent baseline is about ${perK(usual)} in 1,000. A score of ${multTxt(10)} corresponds to about ${perK(usual * 10)} in 1,000.</p>
      <p>For each test year from ${t.first} to ${t.last}, training used only earlier years with closed windows. The highest-ranked 5% included ${fmt(m.top5)} of ${fmt(t.hits)} linked decisions and the top 10% included ${fmt(m.top10)}, compared with ${fmt(d.top5)} and ${fmt(d.top10)} using constitutional questions and Supreme Court citation counts alone. Ranking quality (AUC) was ${m.auc.toFixed(3)} against ${d.auc.toFixed(3)}.</p>
      <p class="muted">Petitions and their chance of review come from the Supreme Court’s docket (<a href="#/petitions">Petitions</a>); once a petition is filed, that chance is the better guide. Unpublished decisions are left out. ${esc(S.src)}. Updated ${esc(fmtDate(S.updated))}.</p>`;
  }
  /* #/circuits/watchlist?c=&st=&con=1 */
  function viewWatchlist(params) {
    app.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all([loadScore(), loadCircuits()]).then(([S, CI]) => {
      if (!S || !S.w) return notYet('Supreme Court decision watchlist');
      const c = COURTS[params.get('c')] ? params.get('c') : '', st = ['none', 'P', 'G'].includes(params.get('st')) ? params.get('st') : '', con = params.get('con') === '1';
      const here = over => hashFor('circuits/watchlist', Object.assign({ c: c || undefined, st: st || undefined, con: con ? '1' : undefined }, over));
      const stOf = r => r[8] ? r[8][1] : 'none';
      const list = S.w.filter(r => (!c || r[0] === c) && (!st || stOf(r) === st) && (!con || r[9]));
      const n = k => S.w.filter(r => stOf(r) === k).length;
      const row = r => {
        const [court, id, d, name, cite, mult, pct, why, pet] = r;
        const e = { i: id, d, n: name, c: cite };
        return `<article class="card case-card cc-card cs-row">
          <div class="card-meta"><span class="jn">${esc(courtName(court))}</span>${cite ? `<span>${esc(cite)}</span>` : ''}<span>Decided ${esc(fmtDate(d))}</span></div>
          <h3><a href="${caseHref(court, e)}">${esc(name)}</a></h3>
          <p class="cs-line"><b class="cs-mult" title="Estimated chance of a linked Supreme Court decision within two years, as a multiple of the usual rate">${multTxt(mult)}</b> the usual rate · ${pctTxt(pct)} of recent decisions${pet ? ` · ${certLine(pet)}` : ''}</p>
          ${why.length ? `<div class="cs-whys">${whyTags(S, why)}</div>` : ''}</article>`;
      };
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/scotus">Cases</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span><span>Supreme Court decision watchlist</span>`,
        'Supreme Court decision watchlist',
        `The score estimates the relative rate of a linked Supreme Court decision within two years. Petition status is shown separately. This list covers circuit decisions from the last ${Math.round((Date.parse(S.updated) - Date.parse(S.since)) / 864e5 / 30)} months. ${fmt(S.scored)} recent decisions scored; listed here are those at least twice the usual rate, plus any with a petition pending or granted. Computed, not editorial.`)}
        <div class="wrap cc-body"><div class="cc-tools">
          <div class="seg cc-years" role="group" aria-label="Petition" data-keep-scroll><a href="${here({ st: undefined })}" class="${st ? '' : 'on'}">All · ${fmt(S.w.length)}</a><a href="${here({ st: 'none' })}" class="${st === 'none' ? 'on' : ''}">No petition yet · ${fmt(n('none'))}</a><a href="${here({ st: 'P' })}" class="${st === 'P' ? 'on' : ''}">Petition pending · ${fmt(n('P'))}</a><a href="${here({ st: 'G' })}" class="${st === 'G' ? 'on' : ''}">Granted · ${fmt(n('G'))}</a></div>
          <div class="seg cc-years" role="group" aria-label="Court" data-keep-scroll><a href="${here({ c: undefined })}" class="${c ? '' : 'on'}">All courts</a>${ORDER.map(k => `<a href="${here({ c: k })}" class="${k === c ? 'on' : ''}">${esc(courtName(k).replace(' Circuit', ''))}</a>`).join('')}</div>
          <div class="cc-checks"><label class="check"><input type="checkbox" id="cs-con" ${con ? 'checked' : ''}> Constitutional only</label></div></div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> decision${list.length === 1 ? '' : 's'}</div></div>
          ${list.length ? `<div class="cards">${list.map(row).join('')}</div>` : '<div class="empty"><h3>No decisions found</h3><p>Try another court or petition status.</p></div>'}
          <details class="panel cs-method"><summary><h4>How the score works and how well it did</h4></summary>${scoreMethod(S)}</details></div></div>`;
      document.getElementById('cs-con').addEventListener('change', ev => { location.hash = here({ con: ev.target.checked ? '1' : undefined }); });
      document.title = 'Supreme Court decision watchlist · Lex Constitutio';
    }).catch(() => viewNF());
  }
  /* circuit case page: the score, when the decision is on the watchlist */
  function mountScore(el, court, id) {
    if (!el) return;
    loadScore().then(S => {
      const r = S && (S.w || []).find(x => x[0] === court && String(x[1]) === String(id));
      if (!r || !el.isConnected) return;
      el.innerHTML = `<div class="panel sp-on-case"><h4>Supreme Court decision watchlist</h4>
        <p><b class="cs-mult">${multTxt(r[5])}</b> the usual rate of a linked Supreme Court decision within two years, which puts it in ${pctTxt(r[6])} of recent decisions.</p>
        ${r[7].length ? `<div class="cs-whys">${whyTags(S, r[7])}</div>` : ''}
        <p class="muted-line" style="font-size:12.5px">A certiorari grant alone does not count. Most high-scoring cases still have no linked decision. <a href="#/circuits/watchlist">The watchlist</a></p></div>`;
      el.hidden = false;
    }).catch(() => {});
  }

  /* circuit case page, Overview: the splits this decision discusses */
  function mountSplit(el, id) {
    if (!el) return;
    loadData('split-ids', 'SPLIT_IDS').then(I => I.includes(String(id)) ? loadSplits() : { s: [] }).then(D => {
      const xs = D.s.filter(x => x.ds.some(d => String(d[0]) === String(id)));
      if (!xs.length || !el.isConnected) return;
      el.innerHTML = `<div class="panel sp-on-case"><h4>Part of a circuit split</h4>${xs.map(x => `<p><a href="#/split/${esc(x.id)}">${esc(x.q)}</a> <span class="muted">${esc(ST[spSt(x)])} · ${esc(splitScore(x))}</span></p>`).join('')}</div>`;
      el.hidden = false;
    }).catch(() => {});
  }

  /* ---- judges (scripts/build_circuit_judges.py: CourtListener's judge database plus this site's circuit index) ---- */
  const loadJudges = () => loadData('circuit-judges-info', 'CIRCUIT_JUDGE_INFO');
  const JSRC = '<span style="font-size:13px;color:var(--ink-3)">Biographies: Federal Judicial Center, <a href="https://www.fjc.gov/history/judges" target="_blank" rel="noopener">Biographical Directory of Article III Federal Judges</a> (public domain).</span>';
  /* pos rows: [court key, court name, commissioned, terminated, appointing president, senior status, confirmed, Senate vote,
     chief judge years, how service ended] */
  const caPos = r => (r.pos || []).filter(x => COURTS[x[0]]);
  /* where the judge sits (or last sat) and how: active, senior, or former (left the court or died) */
  function judgeStatus(r) {
    const ps = caPos(r), last = ps[ps.length - 1];
    if (!last) return { court: '', st: 'former' };
    const st = last[3] || r.d ? 'former' : last[5] ? 'senior' : 'active';
    return { court: last[0], st, last };
  }
  const yr = d => (d || '').slice(0, 4);
  function judgeLine(r) {
    const { st, last } = judgeStatus(r);
    if (!last) return '';
    const end = last[3] ? yr(last[3]) : r.d ? r.d : '';
    return [st === 'active' ? `Since ${yr(last[2])}` : st === 'senior' ? `${yr(last[2])}–, senior since ${yr(last[5])}` : `${yr(last[2])}–${end}`,
      last[4] ? 'appointed by ' + last[4] : ''].filter(Boolean).join(' · ');
  }
  const judgeHref = id => `#/circuits/judge/${id}`;

  /* #/circuits/judges?c=<court>&q=: every judge with a page, by court; active, then senior, then former */
  function viewJudges(params) {
    loadJudges().then(JI => {
      const J = JI.j, c = COURTS[params.get('c')] ? params.get('c') : '', q = (params.get('q') || '').trim();
      const here = over => hashFor('circuits/judges', Object.assign({ c: c || undefined, q: q || undefined }, over));
      const words = q.toLowerCase().split(/\s+/).filter(Boolean);
      const rows = Object.entries(J).map(([id, r]) => Object.assign({ id, r }, judgeStatus(r)))
        .filter(x => x.court && (!c || x.court === c || caPos(x.r).some(p => p[0] === c)) && words.every(w => x.r.n.toLowerCase().includes(w)));
      const last = n => n.split(' ').filter(w => !/^(Jr\.|Sr\.|II|III|IV)$/.test(w)).pop();
      const byName = (a, b) => last(a.r.n).localeCompare(last(b.r.n)) || a.r.n.localeCompare(b.r.n);
      const tile = x => `<a class="cc-judge" href="${judgeHref(x.id)}"><b>${esc(x.r.n)}</b><span>${esc(judgeLine(x.r))}</span><span>${fmt(x.r.s.a)} opinion${x.r.s.a === 1 ? '' : 's'} · ${fmt(x.r.s.p)} panel${x.r.s.p === 1 ? '' : 's'}</span></a>`;
      const GROUPS = [['active', 'Active'], ['senior', 'Senior status'], ['former', 'Former']];
      const courts = (c ? [c] : ORDER).filter(k => rows.some(x => x.court === k || (c && caPos(x.r).some(p => p[0] === k))));
      const nAct = Object.values(J).filter(r => judgeStatus(r).st === 'active').length;
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/scotus">Cases</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span>${c ? `<a href="#/circuits/judges">Judges</a><span>/</span><span>${esc(courtName(c))}</span>` : '<span>Judges</span>'}`,
        c ? `Judges of the ${esc(courtName(c))}` : 'Circuit judges',
        `${fmt(Object.keys(J).length)} judges of the federal courts of appeals whose decisions are on this site, ${fmt(nAct)} of them in active service. Select a judge for their appointment, the opinions they wrote and the constitutional questions they most often decided. ${JSRC}`)}
        <div class="wrap cc-body"><div class="cc-tools"><div class="seg cc-years" role="group" aria-label="Court" data-keep-scroll><a href="${here({ c: undefined })}" class="${c ? '' : 'on'}">All courts</a>${ORDER.map(k => `<a href="${here({ c: k })}" class="${k === c ? 'on' : ''}">${esc(courtName(k).replace(' Circuit', ''))}</a>`).join('')}</div>
          <form id="cj-form" class="cc-search"><input class="input" id="cj-q" type="search" value="${esc(q)}" placeholder="Judge's name…" aria-label="Find a judge"></form></div>
        ${courts.length ? courts.map(k => {
          const here2 = rows.filter(x => c ? true : x.court === k);
          return `<section class="cc-jcourt">${c ? '' : `<h2><a href="${here({ c: k })}">${esc(courtName(k))}</a></h2>`}${GROUPS.map(([g, l]) => { const L = here2.filter(x => x.st === g).sort(byName); return L.length ? `<div class="cc-jgroup">${l} · ${L.length}</div><div class="cc-jgrid">${L.map(tile).join('')}</div>` : ''; }).join('')}</section>`;
        }).join('') : '<div class="empty"><h3>No judges found</h3><p>Try another court or fewer letters.</p></div>'}
        <p class="muted-line cc-src">A judge is listed under the court where they sit now or sat last. Counts cover the published decisions on this site.</p></div></div>`;
      document.getElementById('cj-form').addEventListener('submit', ev => { ev.preventDefault(); location.hash = here({ q: document.getElementById('cj-q').value.trim() || undefined }); });
      document.title = `${c ? courtName(c) + ' judges' : 'Circuit judges'} · Lex Constitutio`;
    }).catch(() => viewNF());
  }

  /* #/circuits/judge/<personId>?con=1&rv=1: biography, service, counts and every opinion they wrote */
  function viewJudge(id, params) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all([loadJudges(), loadData('circuit-judges', 'CIRCUIT_JUDGES').catch(() => ({}))]).then(([JI, JD]) => {
      const r = JI.j[id];
      if (!r) return viewNF();
      const { court, st } = judgeStatus(r);
      const con = params.get('con') === '1', rvOnly = params.get('rv') === '1';
      const here = over => hashFor('circuits/judge/' + id, Object.assign({ con: con ? '1' : undefined, rv: rvOnly ? '1' : undefined }, over));
      const ENDED = { 'Death': 'died in office', 'Retirement': 'retired', 'Resignation': 'resigned', 'Appointment to Another Judicial Position': 'appointed to another court', 'Elevated': 'appointed to another court' };
      const posRow = x => {
        const nm = x[0] === 'scotus' ? 'Supreme Court of the United States' : COURTS[x[0]] ? `Court of Appeals for the ${courtName(x[0])}` : x[1].replace(/^U\.S\. /, '');
        const title = x[0] === 'scotus' ? (r.sj ? `<a href="#/justice/${esc(r.sj)}">${nm}</a>` : nm) : COURTS[x[0]] ? `<a href="#/circuit/${esc(x[0])}">${esc(nm)}</a>` : esc(nm);
        const end = x[3] ? fmtDate(x[3]) + (ENDED[x[9]] ? ` (${ENDED[x[9]]})` : '') : 'present';
        const bits = [x[4] ? 'Appointed by ' + esc(x[4]) : '', x[6] ? `confirmed ${esc(fmtDate(x[6]))}${x[7] ? ` (${esc(x[7])})` : ''}` : '',
          x[8] ? `chief judge ${esc(x[8])}` : '', x[5] ? `senior status from ${esc(fmtDate(x[5]))}` : ''].filter(Boolean);
        return `<dt>${title}</dt><dd>${x[2] ? esc(fmtDate(x[2])) : ''} – ${end}${bits.length ? `<br><span class="muted-line" style="font-size:13px">${bits.join(' · ').replace(/^./, ch => ch.toUpperCase())}</span>` : ''}</dd>`;
      };
      const list = (arr, n) => arr.length > n
        ? `${arr.slice(0, n).map(esc).join('<br>')}<details><summary class="muted-line" style="font-size:13px;cursor:pointer">${arr.length - n} more</summary>${arr.slice(n).map(esc).join('<br>')}</details>`
        : arr.map(esc).join('<br>');
      const s = r.s, born = r.b ? `Born ${esc(r.b)}${r.bp ? ' in ' + esc(r.bp) : ''}${r.d ? `; died ${esc(r.d)}` : ''}` : r.d ? `Died ${esc(r.d)}` : '';
      const status = { active: 'Active judge', senior: 'Senior judge', former: 'Former judge' }[st] + (court ? ', ' + courtName(court) : '');
      const co = (r.co || []).filter(([j]) => JI.j[j]);
      const cl = (JD[id] || [])[2];
      app.innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span><a href="${hashFor('circuits/judges', { c: court || undefined })}">Judges</a><span>/</span><span>${esc(r.n)}</span></div></div>
        <div class="wrap cc-body"><div class="cc-jhead">
          <h1>${esc(r.n)}</h1>
          <p class="justice-years">${esc(status)}${born ? ' · ' + born : ''}</p>
          <dl class="kv">${(r.pos || []).map(posRow).join('')}
            ${(r.k || []).length ? `<dt>Constitution</dt><dd>${r.k.map(([k, n]) => `<a class="tag" href="${esc(hashFor('corner/constitution', { c: k }))}" title="${fmt(n)} of the opinions they wrote rely on it">${esc(clause(k))} <span class="muted">${fmt(n)}</span></a>`).join(' ')}<br><span class="muted-line" style="font-size:12.5px">Provisions most often relied on in the opinions they wrote</span></dd>` : ''}
            ${co.length ? `<dt>Most frequent colleagues</dt><dd>${co.map(([j, n]) => `<a href="${judgeHref(j)}">${esc(JI.j[j].n)}</a> <span class="muted" title="Panels together">(${fmt(n)})</span>`).join(', ')}</dd>` : ''}
            ${r.edu ? `<dt>Education</dt><dd>${list(r.edu.map(e => e.filter(Boolean).join(', ')), 5)}</dd>` : ''}
            ${r.career ? `<dt>Career</dt><dd>${list(r.career, 4)}</dd>` : ''}
            <dt>Sources</dt><dd>${r.fjc ? `<a href="https://www.fjc.gov/node/${esc(r.fjc)}" target="_blank" rel="noopener">Federal Judicial Center biography ↗</a>` : ''}${r.fjc && cl ? '<br>' : ''}${cl ? `<a href="${esc(cl)}" target="_blank" rel="noopener">CourtListener judge page ↗</a>` : ''}</dd>
          </dl></div>
          <div class="cc-jstats">
            <div><b>${fmt(s.a)}</b><span>opinions for the court</span></div>
            <div><b>${fmt(s.c)}</b><span>of them on a constitutional question</span></div>
            <div><b>${fmt(s.p)}</b><span>panels sat on</span></div>
            <div><b>${fmt(s.r)}</b><span title="Opinions they wrote that the Supreme Court later reviewed">reviewed by the Supreme Court</span></div>
          </div>
          <p class="muted-line" style="font-size:13px">Published decisions on this site${s.y0 ? `, ${esc(s.y0)}${s.y1 && s.y1 !== s.y0 ? '–' + esc(s.y1) : ''}` : ''}. An opinion counts toward a judge only when its author is recorded; per curiam opinions and some courts' recent opinions have none.</p>
          <div class="section-head"><div><h2>Opinions for the court</h2></div></div>
          <div class="cc-tools"><div class="cc-checks"><label class="check"><input type="checkbox" id="cj-con" ${con ? 'checked' : ''}> Constitutional only</label><label class="check"><input type="checkbox" id="cj-rv" ${rvOnly ? 'checked' : ''}> Reviewed by the Supreme Court</label></div></div>
          <div id="cj-list"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div>
          <p class="muted-line cc-src">${JSRC} Opinions and panels: ${SRC.replace(/^<span[^>]*>|<\/span>$/g, '')}</p>
        </div></div>`;
      document.getElementById('cj-con').addEventListener('change', ev => { location.hash = here({ con: ev.target.checked ? '1' : undefined }); });
      document.getElementById('cj-rv').addEventListener('change', ev => { location.hash = here({ rv: ev.target.checked ? '1' : undefined }); });
      document.title = `${r.n} (circuit judge) · Lex Constitutio`;
      const tk = location.hash;
      const show = L => {
        const el = document.getElementById('cj-list');
        if (!el || location.hash !== tk) return;
        const list = L.filter(x => (!con || x[5]) && (!rvOnly || x[6]));
        const multi = new Set(L.map(x => x[0])).size > 1;
        const cardOf = x => card(x[0], { i: x[1], n: x[2], d: x[3], c: x[4], cn: x[5], rv: x[6], k: x[7] }, multi);
        let shown = 40;
        const draw = () => {
          el.innerHTML = `<div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> opinion${list.length === 1 ? '' : 's'}, newest first</div></div>
            ${list.length ? `<div class="cards">${list.slice(0, shown).map(cardOf).join('')}</div>${list.length > shown ? `<div class="cc-more"><button class="btn" id="cj-more">Show ${fmt(Math.min(60, list.length - shown))} more</button></div>` : ''}` : '<div class="empty"><h3>No opinions match</h3><p>Clear a filter to see more.</p></div>'}`;
          const b = document.getElementById('cj-more');
          if (b) b.addEventListener('click', () => { shown += 60; draw(); });
        };
        draw();
      };
      window.CIRCUIT_JUDGE_OPS = window.CIRCUIT_JUDGE_OPS || {};
      if (!s.a) return show([]);
      (window.CIRCUIT_JUDGE_OPS[id] ? Promise.resolve() : loadScriptOnce(`data/circuit-judge/${id}.js`)).then(() => show(window.CIRCUIT_JUDGE_OPS[id] || []))
        .catch(() => { const el = document.getElementById('cj-list'); if (el) el.innerHTML = '<p class="muted-line">The list of opinions could not be loaded.</p>'; });
    }).catch(() => viewNF());
  }

  function viewNF() {
    app.innerHTML = `<div class="prose"><h1>Not found</h1><p>That court of appeals page was not found. <a href="#/circuits">All circuit courts</a></p></div>`;
  }

  /* Supreme Court case page, Citations tab: published constitutional decisions of the courts of appeals that cite the case */
  function mountCited(el, scId) {
    if (!el) return;
    LexCore.circuitCites(scId).then(refs => {
      if (!refs.length || !el.isConnected) return;
      const keys = [...new Set(refs.map(r => r[0]))];
      return Promise.all(keys.map(k => { const i = k.lastIndexOf('-'); return loadYear(k.slice(0, i), k.slice(i + 1)).catch(() => []); })).then(() => {
        const rows = refs.map(([k, id]) => { const e = (window.CIRCUIT_IX[k] || []).find(x => String(x.i) === String(id)); return e && [k.slice(0, k.lastIndexOf('-')), e]; }).filter(Boolean);
        if (!rows.length || !el.isConnected) return;
        const li = ([court, e]) => `<li><a href="${caseHref(court, e)}"><i>${esc(e.n)}</i></a> <span class="muted">${esc([courtName(court), e.c, (e.d || '').slice(0, 4)].filter(Boolean).join(' · '))}</span></li>`;
        el.innerHTML = `<div class="panel cc-cited"><h4>Cited by the federal courts of appeals</h4>
          <p class="muted-line">Published decisions since 2010 that cite this case${refs.length >= 40 ? ' (the 40 most recent)' : ''}. <a href="#/circuits">Circuit courts</a></p>
          <ul class="cc-sclist">${rows.slice(0, 10).map(li).join('')}</ul>
          ${rows.length > 10 ? `<details><summary>${rows.length - 10} more</summary><ul class="cc-sclist">${rows.slice(10).map(li).join('')}</ul></details>` : ''}</div>`;
      });
    }).catch(() => {});
  }

  /* Supreme Court case page, Details panel: the court of appeals decision the Court reviewed (data/sc-lower.js, scripts/scotus_lower.py) */
  function mountBelow(el, scId) {
    if (!el) return;
    // the trial court's decision, under whatever is said of the decision below (data/sc-district.js, scripts/district_supreme.py)
    const trial = loadData('sc-district', 'SC_DISTRICT').catch(() => ({})).then(T => T[scId] || []);
    const addTrial = () => trial.then(L => {
      if (!L.length || !el.isConnected) return;
      const direct = el.hidden && L.every(x => x[6] !== 'u');
      if (el.hidden) el.innerHTML = '<dl class="kv"></dl>';
      el.querySelector('dl').insertAdjacentHTML('beforeend', `<dt>${direct ? 'Decision below' : 'Trial court'}</dt>${L.map(([k, y, id, name, cite, did]) => `<dd><a href="#/district-court/${esc(k)}/${esc(y)}/${esc(id)}"><i>${esc(name)}</i></a>, ${esc(cite)} (${DIST[k] || ''} ${esc(y)})${direct && did ? `<span class="muted-line" style="font-size:12.5px;display:block">${esc(did.charAt(0).toUpperCase() + did.slice(1))}</span>` : ''}</dd>`).join('')}`);
      el.hidden = false;
    });
    LexCore.casePart('sc-lower', scId).then(M => {
      const r = M && M.c[scId];
      if (!el.isConnected) return;
      // a state court's decision: read from the syllabus's closing line (data/sc-state.js, scripts/build_state_citator.py), else the reviewed list
      if (!r) return loadData('sc-state', 'SC_STATE').catch(() => ({})).then(ST => ST[scId] ? { st: ST[scId] } : loadData('sc-below', 'SC_BELOW')).then(rows => {
        if (rows.st) {
          if (!el.isConnected) return;
          el.innerHTML = `<dl class="kv"><dt>Decision below</dt>${rows.st.map(([st, y, id, name, cite, disp]) => `<dd><a href="#/state-court/${esc(st)}/${esc(y)}/${esc(id)}"><i>${esc(name)}</i></a>, ${esc(cite)} (${esc(y)})<span class="muted-line" style="font-size:12.5px;display:block">${esc(disp.charAt(0).toUpperCase() + disp.slice(1))}</span></dd>`).join('')}</dl>`;
          el.hidden = false;
          return;
        }
        if (!el.isConnected || !rows[scId]) return;
        const [court, citation, cluster, local] = rows[scId];
        const url = local || (cluster ? 'https://www.courtlistener.com/opinion/' + cluster + '/'
          : 'https://www.courtlistener.com/?q=' + encodeURIComponent(citation));
        const link = cluster || local ? esc(citation) : 'Search CourtListener';
        el.innerHTML = `<dl class="kv"><dt>Decision below</dt><dd>${esc(court)} · ${cluster || local ? '' : esc(citation) + ' · '}<a href="${esc(url)}">${link}</a></dd></dl>`;
        el.hidden = false;
      });
      const [key, id, cite, disp] = r, i = key.lastIndexOf('-'), court = key.slice(0, i);
      return loadYear(court, key.slice(i + 1)).then(L => {
        const e = L.find(x => String(x.i) === String(id));
        if (!e || !el.isConnected) return;
        el.innerHTML = `<dl class="kv"><dt>Decision below</dt><dd><a href="${caseHref(court, e)}"><i>${esc(e.n)}</i></a>, ${esc(e.c || cite)} (${esc(courtName(court))} ${esc((e.d || '').slice(0, 4))})${DISP[disp] ? `<span class="muted-line" style="font-size:12.5px;display:block">The Court ${esc(DISP[disp])}</span>` : ''}</dd></dl>`;
        el.hidden = false;
      });
    }).catch(() => {}).then(addTrial);
  }

  window.LexCircuits = {
    mountCited,
    mountBelow,
    view(seg, params) {
      if (seg[0] === 'splits') return viewSplits(params);
      if (seg[0] === 'split') return seg[1] ? viewSplit(seg[1]) : viewSplits(params);
      if (seg[0] === 'circuits' && seg[1] === 'judges') return viewJudges(params);
      if (seg[0] === 'circuits' && seg[1] === 'watchlist') return viewWatchlist(params);
      if (seg[0] === 'circuits' && seg[1] === 'judge') return viewJudge(seg[2], params);
      if (seg[0] === 'circuits' || !seg[1]) return viewHome();
      if (seg[3]) return viewCase(seg[1], seg[2], seg[3], params);
      return viewCourt(seg[1], params);
    }
  };
})();
