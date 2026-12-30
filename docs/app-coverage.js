/* What's covered (#/coverage): what each collection holds, by court and decade, so a reader can tell "there is none" from "it isn't
   here". Loaded by app.js on first visit. Data: data/coverage.js (scripts/build_coverage.py) and the dates in data/asof.js. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt } = C;
  const CIR = { ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.', ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  const when = k => { const a = (window.AS_OF || {})[k]; return a && a.d ? new Date(a.d + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : ''; };
  const pct = (n, of) => of ? (n === of ? 100 : Math.min(99, Math.round(100 * n / of))) : 0;
  const bar = (n, of) => `<td class="cv-bar"><span class="cv-track" aria-hidden="true"><i style="width:${pct(n, of)}%"></i></span><span>${pct(n, of)}%</span></td>`;

  function view() {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div></div>';
    const h = location.hash;
    C.loadData('coverage', 'COVERAGE').then(D => { if (location.hash === h) draw(D); })
      .catch(e => { if (location.hash === h) app.innerHTML = `<div class="prose"><h1>Couldn’t load this page</h1><p>${esc(e.message)}</p></div>`; });
  }
  function draw(D) {
    const sum = (o, i) => Object.values(o).reduce((a, v) => a + v[i], 0);
    const N = sum(D.sc, 0), T = sum(D.sc, 1), decs = [...new Set(Object.values(D.ca).flatMap(m => Object.keys(m)))].sort();
    const tot = m => Object.values(m).reduce((a, b) => a + b, 0), caN = Object.values(D.ca).reduce((a, m) => a + tot(m), 0);
    const max = Math.max(...Object.values(D.ca).flatMap(m => Object.values(m)));
    const first = decs.findIndex(d => +d >= 1950), early = decs.slice(0, first), late = decs.slice(first);
    const cell = n => `<td class="cv-c${n ? '' : ' cv-0'}" style="--a:${n ? (0.06 + 0.5 * Math.sqrt(n / max)).toFixed(2) : 0}">${n ? fmt(n) : '–'}</td>`;
    const A = sum(D.ar, 0), aN = Object.keys(D.ar).filter(d => +d < 1950).reduce((a, d) => [a[0] + D.ar[d][0], a[1] + D.ar[d][1]], [0, 0]);
    app.innerHTML = `<div class="fade-in"><div class="page-head">
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/ask">Tools</a><span>/</span><span>What’s covered</span></div>
      <h1>What’s covered</h1>
      <p>How much of each court, code and journal is here, by decade. Check it before you treat an empty search as proof that nothing exists.</p></div>
      <section class="section cv">
        <h2>Supreme Court</h2>
        <p class="muted-line">${fmt(N)} decisions. ${fmt(T)} have the full opinion, which is what <a href="#/search?type=mention&court=scotus">opinion search</a> reads; the rest have their votes, outcome and links to the opinion elsewhere.${when('scotus') ? ` Updated ${esc(when('scotus'))}.` : ''}</p>
        <div class="table-wrap" tabindex="0"><table class="cv-t"><thead><tr><th scope="col">Decade</th><th scope="col" class="num">Decisions</th><th scope="col" class="num">Full opinion</th><th scope="col">Share</th></tr></thead><tbody>
          ${Object.entries(D.sc).reverse().map(([d, [n, t]]) => `<tr><th scope="row">${d}s</th><td class="num">${fmt(n)}</td><td class="num">${fmt(t)}</td>${bar(t, n)}</tr>`).join('')}</tbody></table></div>

        <h2>Federal courts of appeals</h2>
        <p class="muted-line">${fmt(caN)} published decisions, all with the full opinion. Coverage is near complete from 2010; earlier years hold the decisions the Supreme Court reviewed and a selection of others.${when('circuits') ? ` Updated ${esc(when('circuits'))}.` : ''}</p>
        <div class="table-wrap" tabindex="0" role="region" aria-label="Courts of appeals decisions by decade"><table class="cv-t cv-grid"><thead><tr><th scope="col">Court</th>${early.length ? '<th scope="col" class="num">Before 1950</th>' : ''}${late.map(d => `<th scope="col" class="num">${d}s</th>`).join('')}<th scope="col" class="num">All</th></tr></thead><tbody>
          ${Object.keys(CIR).filter(k => D.ca[k]).map(k => { const m = D.ca[k]; return `<tr><th scope="row"><a href="#/circuits/${k}">${CIR[k]}</a></th>${early.length ? cell(early.reduce((a, d) => a + (m[d] || 0), 0)) : ''}${late.map(d => cell(m[d] || 0)).join('')}<td class="num"><b>${fmt(tot(m))}</b></td></tr>`; }).join('')}</tbody></table></div>

        <h2>Federal district courts</h2>
        <p class="muted-line">${D.dc.map(([k, n, all, nc, a, z, ap, gap], i) => `${esc(n)}: ${fmt(all)} decisions from ${a} to ${z} were read, and the <a href="#/district-courts${i ? `?c=${k}` : ''}">${fmt(nc)} on a constitutional question</a> are here. ${fmt(ap)} are linked to an appeal.${gap ? ' ' + esc(gap) : ''}`).join(' ')} Orders that were never posted as opinions are missing, and years before the 1990s hold mostly decisions printed in the Federal Supplement. No other district court has been added yet.</p>

        <h2>Court of Federal Claims</h2>
        <p class="muted-line">Every <a href="#/federal-claims">opinion in a civil case</a> since 2014, and most of those published before then, back to the Court of Claims in 1863. Vaccine injury cases and one-line orders are left out. Before 2014, subjects are marked only for takings, tax and tribal cases.</p>

        <h2>Military appeals</h2>
        <p class="muted-line">Most <a href="#/military-appeals">opinions of the highest military court</a> since 1951. One-paragraph orders are left out, and so are the courts-martial themselves and the four courts of criminal appeals below. Children and people described as victims appear by their initials.</p>

        <h2>Court of International Trade</h2>
        <p class="muted-line">Nearly every <a href="#/trade-court">opinion on tariffs, dumping, subsidies and customs duties</a> since 2007, the published ones back to 1980, and the fuller opinions of the Customs Court that came before it, from 1938. Judgments without an opinion and rulings that only recorded the parties’ agreement are left out.</p>

        <h2>Foreign intelligence surveillance court</h2>
        <p class="muted-line">The substantive <a href="#/fisa-court">public opinions and orders</a> on the court’s own site, and the older ones printed in the reports, back to 2002. Scheduling orders are left out, and so are most opinions on Section 702, which the intelligence agencies publish on their own sites.</p>

        <h2>State courts</h2>
        <p class="muted-line">${D.st.length} courts. Every decision was read, and those on a constitutional question are here.${when('state-courts') ? ` Updated ${esc(when('state-courts'))}.` : ''}</p>
        <div class="table-wrap" tabindex="0"><table class="cv-t"><thead><tr><th scope="col">Court</th><th scope="col">Years</th><th scope="col" class="num">Read</th><th scope="col" class="num">Here</th></tr></thead><tbody>
          ${D.st.map(([k, n, all, nc, a, z]) => `<tr><th scope="row"><a href="#/state-court/${esc(k)}">${esc(n)}</a></th><td>${a}–${z}</td><td class="num">${fmt(all)}</td><td class="num">${fmt(nc)}</td></tr>`).join('')}</tbody></table></div>

        <h2>Law review articles</h2>
        <p class="muted-line">${fmt(A)} articles from ${fmt(D.jn)} journals. Search reads titles, authors and abstracts, and the <a href="#/search?type=arttext">full text of ${fmt(D.n.arttext)}</a> whose license allows it.${when('articles') ? ` Updated ${esc(when('articles'))}.` : ''}</p>
        <div class="table-wrap" tabindex="0"><table class="cv-t"><thead><tr><th scope="col">Decade</th><th scope="col" class="num">Articles</th><th scope="col" class="num">With an abstract</th><th scope="col">Share</th></tr></thead><tbody>
          ${Object.entries(D.ar).filter(([d]) => +d >= 1950).reverse().map(([d, [n, t]]) => `<tr><th scope="row">${d}s</th><td class="num">${fmt(n)}</td><td class="num">${fmt(t)}</td>${bar(t, n)}</tr>`).join('')}
          ${aN[0] ? `<tr><th scope="row">Before 1950</th><td class="num">${fmt(aN[0])}</td><td class="num">${fmt(aN[1])}</td>${bar(aN[1], aN[0])}</tr>` : ''}</tbody></table></div>

        <h2>Statutes, regulations and agencies</h2>
        <ul class="cv-l">
          <li><a href="#/code">U.S. Code</a><span>All titles: ${fmt(D.n.usc)} sections, with earlier versions.</span></li>
          <li><a href="#/code/local-rules">Court rules</a><span>The national rules, links to every federal court’s local rules, and the Sixth, Tenth and Eleventh Circuits’ rules, and the Eleventh’s <a href="#/code/jury">jury instructions</a>.</span></li>
          <li><a href="#/code/cfr">Code of Federal Regulations</a><span>All titles, current text.</span></li>
          <li><a href="#/code/regs">State regulations</a><span>${D.n.regs.map(r => esc(r[1])).join(', ')}. ${fmt(D.n.regs.reduce((a, r) => a + r[2], 0))} rules.</span></li>
          <li><a href="#/code/guidance">Agency guidance</a><span>${fmt(D.n.guidance)} documents announced in the Federal Register since 1994, and a hand-read list of <a href="#/code/guidance/court">court rulings that set guidance aside</a>. Also <a href="#/code/guidance/lists">the lists five agencies keep</a> on their own websites.</span></li>
          <li><a href="#/code/agency/all">Agency decisions</a><span>Which agencies are here, and which are not.</span></li>
        </ul>
        <p class="muted-line"><a href="data/manifest.json" download="lex-constitutio-coverage.json">Download the list of collections</a>, with the number of files and records in each (JSON).</p>
      </section></div>`;
  }
  window.LexCoverage = { view };
})();
