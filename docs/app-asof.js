/* The law on a date (#/asof?c=<citation>&on=YYYY-MM-DD): one U.S. Code section, federal regulation or Supreme Court case as it
   stood on a day. Each kind of date is named and kept apart: when an edition is current through, when a law was approved, when a
   decision came down. A law's effective date can differ from its approval, and the page says so.
     statute    the text of the edition current that day (app-usc-history.js), laws approved since it, decisions citing it by then
     case       whether it had been decided, overruled (data/overruled.js) or changed by statute (data/overrides.js) by that day
     regulation links to the official text for that day: ecfr.gov from January 2017, GovInfo's annual editions before
   Loaded by app.js on first visit. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt, hashFor, fmtDate } = C;
  const ECFR = '2017-01-03', EXAMPLES = [['42 U.S.C. § 2000e', '1996-03-01'], ['410 U.S. 113', '2022-06-23'], ['8 CFR § 103.3', '2019-05-01']];
  const COURTS = { sc: 'Supreme Court', ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.',
    ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  const caseHref = r => r[0] === 'sc' ? `#/case/${r[1]}` : `#/circuit/${r[0]}/${(r[2] || '').slice(0, 4)}/${r[1]}`;
  let tok = 0;

  // what a citation names: {k: 'usc', t, s} | {k: 'cfr', t, p, s} | {k: 'case', c} | null
  function read(v, cases) {
    v = String(v || '').replace(/\s+/g, ' ').trim();
    let m = /^(\d{1,2}a?)\s*U\.?\s?S\.?\s?C\.?(?:\s?A\.?)?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d+[a-z]*(?:[-–]\d+[a-z]*)*)/i.exec(v);
    if (m) return { k: 'usc', t: m[1].toLowerCase(), s: m[2].replace(/–/g, '-') };
    m = /^(\d{1,2})\s*C\.?\s?F\.?\s?R\.?\s*(?:§+|part|pt\.?|sec(?:tion|\.)?)?\s*(\d+)(?:\.(\d+[a-z0-9-]*))?/i.exec(v);
    if (m) return { k: 'cfr', t: m[1], p: m[2], s: m[3] || '' };
    m = /(\d{1,3})\s*U\.?\s?S\.?\s*(\d{1,4})/i.exec(v);
    const plain = s => s.toLowerCase().replace(/[’']/g, "'").replace(/\bvs?\.? /g, 'v. ').replace(/[^a-z0-9 ]/g, '').trim();
    const c = m ? cases.find(x => !x.sp && new RegExp(`^${m[1]} U\\.S\\. ${m[2]}$`).test(C.usCit(x) || x.cit || ''))
      : plain(v).length > 5 ? cases.filter(x => plain(x.n) === plain(v)).pop() || cases.filter(x => plain(x.n).startsWith(plain(v)))[0] : null;
    return c ? { k: 'case', c } : null;
  }

  // what later happened to a Supreme Court case, each with its own date: [{id, name, on, part, how}]
  function later(id, byId, O, V) {
    const out = O.pairs.filter(p => p.o[0] === id).map(p => { const g = byId.get(p.g[0]); return { id: p.g[0], name: p.g[1], on: (g && g.dec) || `${p.g[3]}-12-31`, yr: !(g && g.dec), part: !!p.p, how: 'overruled' }; });
    const x = V.cases[id];
    if (x) out.push({ law: x[3], name: `${x[0]} (${x[1]})`, on: x[2], how: x[6].toLowerCase().replace(/ by statute$/, '') });
    return out.sort((a, b) => a.on.localeCompare(b.on));
  }
  const say = e => `${e.how}${e.part ? ' in part' : ''}${e.law ? '' : ' by'} ${e.law ? `by the <a href="${esc(e.law)}" target="_blank" rel="noopener">${esc(e.name)}</a>` : `<a href="#/case/${esc(e.id)}"><i>${esc(e.name)}</i></a>`}, ${e.yr ? esc(e.on.slice(0, 4)) : esc(fmtDate(e.on))}`;
  function status(id, on, byId, O, V) {
    const ev = later(id, byId, O, V), done = ev.filter(e => e.on <= on), next = ev.filter(e => e.on > on);
    return (done.length ? `<div class="m2 ao-bad">Already ${done.map(say).join('; ')}</div>` : '') + (next.length ? `<div class="m2">Not yet: ${next.map(say).join('; ')}</div>` : '');
  }

  function dates(rows) {
    return `<dl class="ao-dates">${rows.filter(Boolean).map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl>`;
  }

  async function statute(x, on, X) {
    const U = window.LexUSCHistory, cite = `${x.t} U.S.C. § ${x.s}`, href = hashFor(`code/${x.t}/${x.s}`, { tab: 'versions', on });
    const [H, D] = await Promise.all([U.load(x.t, x.s).catch(() => null), U.loadCites(x.t, x.s).catch(() => null)]);
    if (!H && !D) return `<p>No earlier editions or citing decisions are on file for ${esc(cite)}. <a href="#/code/${esc(x.t)}/${esc(x.s)}">Open the current section</a></p>`;
    let text = '<p class="muted-line">No earlier edition of this section is on file.</p>';
    const at = H && U.versionAt(H, on);
    if (at) {
      const laws = at.laws.map(L => `${esc(U.plCite(L[0]))}${L[1] ? `, approved ${esc(fmtDate(L[1]))}` : ''}`).join('; ');
      const words = at.v.p.reduce((n, p) => n + p[1].split(/\s+/).length, 0);
      text = `<p>${at.before ? `This day is before the earliest edition on GovInfo. Below is that earliest text (${esc(U.edLabel(at.v))}).` : `The text in the ${esc(U.edLabel(at.v))}.`}${at.v.st ? ` The edition lists the section as ${esc(at.v.st)}.` : ''}</p>
        ${dates([['Edition current through', esc(fmtDate(U.ct2iso(at.ct)))], laws && [at.before ? 'Later laws already in that text' : 'Laws approved after it, by this day', laws], at.after && ['After the last edition on file', 'The current text on the section’s page is newer.']])}
        ${laws ? '<p class="muted-line">A law can take effect on another day than the one it was approved. Its effective-date note, on the section’s History &amp; notes tab, says when.</p>' : ''}
        <details class="ao-text"${words < 350 ? ' open' : ''}><summary>The text · ${fmt(words)} words</summary><div class="usc-text">${U.paras(at.v)}</div></details>
        <p><a class="link-arrow" href="${href}">All versions and comparison →</a></p>`;
    }
    const all = (D ? D.rows : []).filter(r => r[2]), then = all.filter(r => r[2] <= on), since = all.filter(r => r[2] > on);
    const row = r => `<li><a href="${caseHref(r)}"><b>${esc(r[3] || 'Untitled')}</b></a> <span class="m">${esc(COURTS[r[0]] || r[0])} · decided ${esc(fmtDate(r[2]))}</span>${r[0] === 'sc' ? status(r[1], on, X.byId, X.O, X.V) : ''}</li>`;
    const pick = (rows, n, m) => rows.filter(r => r[0] === 'sc').sort((a, b) => b[5] - a[5]).slice(0, n).concat(rows.filter(r => r[0] !== 'sc').sort((a, b) => b[5] - a[5]).slice(0, m));
    const list = (rows, n, m) => rows.length ? `<ul class="usc-ilist">${pick(rows, n, m).map(row).join('')}</ul>` : '<p class="muted-line">None on this site.</p>';
    return `<section><h2>The text</h2>${text}</section>
      <section><h2>Decisions by this day <small>${fmt(then.length)}</small></h2>${then.length > 13 ? '<p class="muted-line">The ones that discuss the section most, Supreme Court first.</p>' : ''}${list(then, 10, 3)}</section>
      <section><h2>Decided since <small>${fmt(since.length)}</small></h2>${since.length ? '<p class="muted-line">Not yet law on this day.</p>' : ''}${list(since, 6, 2)}</section>
      <p><a class="link-arrow" href="${hashFor(`code/${x.t}/${x.s}`, { tab: 'citing' })}">All citing decisions →</a></p>`;
  }

  function regulation(x, on) {
    const cite = `${x.t} CFR ${x.s ? `§ ${x.p}.${x.s}` : `part ${x.p}`}`, y = +on.slice(0, 4), today = new Date().toISOString().slice(0, 10);
    const hist = `<p><a class="link-arrow" href="#/code/cfr/${x.t}/${x.p}/history">History of part ${esc(x.p)}, and comparison of two dates →</a></p>`;
    if (on >= ECFR) return `<section><h2>The text</h2><p><a class="btn" href="https://www.ecfr.gov/on/${esc(on)}/title-${x.t}/${x.s ? `section-${x.p}.${esc(x.s)}` : `part-${x.p}`}" target="_blank" rel="noopener">${esc(cite)} on ${esc(fmtDate(on))}, on ecfr.gov ↗</a></p>
      <p class="muted-line">The eCFR shows the rules in effect that day. A rule published in the Federal Register earlier may have taken effect later.</p>
      <p><a class="link-arrow" href="${hashFor(`code/cfr/${x.t}/${x.p}/history`, { a: on, b: today, s: x.s ? `${x.p}.${x.s}` : undefined })}">Compare that day with today →</a></p>${hist}</section>`;
    if (y < 1996) return `<section><p>Text from before 1996 is not online at GovInfo or ecfr.gov.</p>${hist}</section>`;
    // each title is revised once a year: titles 1-16 on January 1, 17-27 April 1, 28-41 July 1, 42-50 October 1
    const rev = +x.t <= 16 ? '01-01' : +x.t <= 27 ? '04-01' : +x.t <= 41 ? '07-01' : '10-01', ed = on.slice(5) >= rev ? y : y - 1;
    if (ed < 1996) return `<section><p>The edition for this day is not online: GovInfo’s annual editions begin in 1996.</p>${hist}</section>`;
    return `<section><h2>The text</h2><p><a class="btn" href="https://www.govinfo.gov/link/cfr/${x.t}/${x.p}?${x.s ? `sectionnum=${encodeURIComponent(x.s)}&` : ''}year=${ed}" target="_blank" rel="noopener">${esc(cite)}, ${ed} edition, on GovInfo ↗</a></p>
      ${dates([['Edition revised as of', esc(fmtDate(`${ed}-${rev}`))]])}<p class="muted-line">Rules that took effect between that date and ${esc(fmtDate(on))} are in the Federal Register, not in this edition.</p>${hist}</section>`;
  }

  function oneCase(x, on, X) {
    const c = x.c, ev = later(c.id, X.byId, X.O, X.V), done = ev.filter(e => e.on <= on), next = ev.filter(e => e.on > on), out = !c.dec || c.dec > on;
    const lead = out ? 'Not yet decided on this day.' : done.some(e => !e.part && e.how === 'overruled') ? 'Already overruled on this day.' : done.length ? 'Decided, and already changed in part or by statute on this day.' : 'Decided, with no overruling on record by this day.';
    return `<section><h2><a href="#/case/${esc(c.id)}">${esc(c.n)}</a> <small>${esc(C.usCit(c) || c.cit || '')}</small></h2><p><b>${lead}</b></p>
      ${dates([['Decided', c.dec ? esc(fmtDate(c.dec)) : 'Date not on file'], ...done.map(e => ['By this day', say(e)]), ...next.map(e => ['Later', say(e)])])}
      <p class="muted-line">Covers overrulings the Court has stated and Congress’s responses on file. A case can also be limited or questioned without being overruled.</p>
      <p><a class="link-arrow" href="${hashFor(`case/${c.id}`, { tab: 'citations' })}">Later decisions citing it →</a></p></section>`;
  }

  function view(params) {
    const c = params.get('c') || '', on = /^\d{4}-\d{2}-\d{2}$/.test(params.get('on') || '') ? params.get('on') : '', my = ++tok;
    app.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/code">Statutes</a><span>/</span><span>The law on a date</span></div>
      <h1>The law on a date</h1><p>See what a statute said, which decisions had come down, and whether a case was still good law on any day.</p></div>
      <div class="wrap ao-body"><form class="ao-form"><label>Citation <input class="input" name="c" value="${esc(c)}" placeholder="42 U.S.C. § 1983" required autocomplete="off"></label>
        <label>Date <input class="input" type="date" name="on" value="${esc(on)}" min="1789-03-04" max="2100-12-31" required></label><button class="btn" type="submit">Show</button></form>
      <p class="muted-line ao-ex">Try ${EXAMPLES.map(([a, b]) => `<a href="${hashFor('asof', { c: a, on: b })}">${esc(a)} on ${esc(fmtDate(b))}</a>`).join(' · ')}</p>
      <div id="ao-out" aria-live="polite"></div></div>`;
    const f = app.querySelector('.ao-form'), out = app.querySelector('#ao-out');
    f.onsubmit = e => { e.preventDefault(); location.hash = hashFor('asof', { c: f.c.value.trim(), on: f.on.value }); };
    if (!c || !on) return;
    out.innerHTML = '<p class="muted-line">Loading…</p>';
    Promise.all([C.caseNames(), C.loadData('overruled', 'OVERRULED'), C.loadData('overrides', 'OVERRIDES'), C.loadScriptOnce('app-usc-history.js')]).then(async ([S, O, V]) => {
      const x = read(c, S.cases), X = { byId: new Map(S.cases.map(q => [q.id, q])), O, V };
      if (!x) return '<p>That citation was not recognized. Use a form such as 42 U.S.C. § 1983, 8 CFR § 103.3 or 410 U.S. 113.</p>';
      const name = x.k === 'usc' ? `${x.t} U.S.C. § ${x.s}` : x.k === 'cfr' ? `${x.t} CFR ${x.s ? `§ ${x.p}.${x.s}` : `part ${x.p}`}` : '';
      return `${name ? `<p class="ao-what"><b>${esc(name)}</b> on ${esc(fmtDate(on))}</p>` : `<p class="ao-what">On ${esc(fmtDate(on))}</p>`}${x.k === 'usc' ? await statute(x, on, X) : x.k === 'cfr' ? regulation(x, on) : oneCase(x, on, X)}
        <p class="attrib">Annual editions of the U.S. Code: Office of the Law Revision Counsel, on GovInfo. Overrulings: Constitution Annotated, checked against opinions where marked. Public domain. Dates are what each source records; confirm before relying on them.</p>`;
    }).then(h => { if (my === tok && out.isConnected) out.innerHTML = h; }).catch(() => { if (my === tok) out.innerHTML = '<p class="muted-line">This could not load. Check the connection and try again.</p>'; });
  }

  window.LexAsOf = { view, _test: { read, later } };
})();
