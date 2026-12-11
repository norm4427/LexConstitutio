/* Supreme Court > Forecast record (#/forecasts): every forecast of the vote model, frozen at fixed points in each case and
   scored when the Court decides. Loaded on first use by app.js. Data: data/forecasts.js (scripts/forecasts.py), built from
   the git history of data/models.js, so each frozen forecast links to the public commit it was read from. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, fmtDate } = C;
  const REPO = 'https://github.com/norm4427/LexConstitutio';
  const pct = (x, d = 0) => x == null ? '—' : (100 * x).toFixed(d) + '%';
  const f3 = x => x == null ? '—' : x.toFixed(3);
  const splitLab = (r, n = 9) => r == null ? '—' : r * 2 > n ? `Reverse ${r}–${n - r}` : `Affirm ${n - r}–${r}`;
  const STAGE = F => Object.fromEntries(F.stages);
  const commitLink = s => s && s.commit ? `<a href="${REPO}/blob/${esc(s.commit)}/docs/data/models.js" target="_blank" rel="noopener" title="The model file as published in this commit">${esc(s.commit.slice(0, 7))}</a>` : '';
  const winnerTxt = o => o.kind === 'rev' ? 'Reversed or vacated' : o.kind === 'aff' ? 'Affirmed' : o.kind === 'mixed' ? 'Affirmed in part, reversed or vacated in part' : 'Dismissed';
  const latestStage = (F, c) => [...F.stages].reverse().map(s => s[0]).find(k => c.snaps[k]);

  /* ---------------------------------------------------------------- the page */
  function view() {
    C.withData([['forecasts', 'FORECASTS']], F => render(F));
  }
  function render(F) {
    const S = F.score || {}, L = S.latest || { n: 0 }, ST = STAGE(F);
    const decided = F.cases.filter(c => c.out && c.out.kind !== 'dig').sort((a, b) => (b.dec || '').localeCompare(a.dec || ''));
    const pending = F.cases.filter(c => !c.dec).sort((a, b) => a.n.localeCompare(b.n));
    const waiting = F.cases.filter(c => c.dec && !c.out).sort((a, b) => (b.dec || '').localeCompare(a.dec || ''));
    const few = L.n < 30;
    const row = (lab, note, z, cls) => `<tr class="${cls || ''}"><td>${lab}${note ? `<div class="m">${note}</div>` : ''}</td><td>${pct(z.win)}</td><td>${f3(z.brier)}</td><td>${pct(z.split)}</td><td>${pct(z.pSplit)}</td><td>${pct(z.votes)}</td></tr>`;
    const B = L.base || {};
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Forecast record</span></div>
        <h1>Forecast record</h1>
        <p>Every forecast on this site is frozen at up to five points in a case: when the Court grants review, when the merits briefs are in, the day before argument, the first forecast after argument, and the day before the decision. When the Court decides, each frozen forecast is scored. The forecasts are kept in the site’s public code history, so you can check that none was changed afterwards.</p>
        <p class="asof">Updated ${esc(fmtDate(F.updated))}. Forecasts begin with the first published model, ${esc(fmtDate(F.firstModel))}; earlier stages of this Term’s cases have no frozen forecast.</p>
        ${C.scotusTabs ? C.scotusTabs('forecasts') : ''}</div>
      <section class="section fc-wrap">
        <h2>How the forecasts have done</h2>
        ${L.n ? `<p class="st-lead">Scored on the ${fmt(L.n)} decided ${L.n === 1 ? 'case' : 'cases'} with a frozen forecast, using each case’s last forecast before the decision.${few ? ` <b>With so few cases, these numbers can swing widely.</b> Published research on Supreme Court forecasting judges a model over hundreds of cases.` : ''}</p>
        <div class="st-scroll"><table class="st-table st-num fc-board"><thead><tr><th>Forecast</th><th>Winner right</th><th>Brier score <span class="fc-hint">(lower is better)</span></th><th>Exact split right</th><th>Chance given to the actual split</th><th>Justices’ votes right</th></tr></thead><tbody>
          ${row('This site’s model', `${fmt(L.n)} ${L.n === 1 ? 'case' : 'cases'}, ${fmt(L.nVotes || 0)} votes`, L, 'tot')}
          ${B.reverse ? row('Always reverse', 'the Court reverses or vacates in about two thirds of argued cases', { win: B.reverse.win, brier: B.reverse.brier }) : ''}
          ${B.past ? row(`Past splits: always ${esc(splitLab(B.past.guess))}`, 'the most common split in recent Terms, and how often each split occurred', { split: B.past.split, pSplit: B.past.pSplit }) : ''}
        </tbody></table></div>
        <h3 class="st-sub">Were the probabilities honest?</h3>
        <p class="st-lead">Of the cases the model gave, say, a 70–80% chance of going one way, about 70–80% should have gone that way. Points on the dotted line are well calibrated; points below it mean the model was too sure.</p>
        ${calibChart(F.calib)}
        <h3 class="st-sub">By stage</h3>
        <div class="st-scroll"><table class="st-table st-num"><thead><tr><th>Frozen</th><th>Cases scored</th><th>Winner right</th><th>Brier score</th><th>Exact split right</th></tr></thead><tbody>
          ${F.stages.map(([k, lab]) => { const z = S[k] || { n: 0 }; return `<tr><td>${esc(lab)}</td><td>${fmt(z.n)}</td><td>${pct(z.win)}</td><td>${f3(z.brier)}</td><td>${pct(z.split)}</td></tr>`; }).join('')}
        </tbody></table></div>`
        : `<p class="st-verdict">No case with a frozen forecast has been decided yet. The scorecard fills in as the Court decides this Term’s cases; the forecasts below are already locked.</p>`}
        ${decided.length ? `<h2>Decided cases</h2><ul class="fc-list">${decided.map(c => caseRow(F, c, ST)).join('')}</ul>` : ''}
        ${waiting.length ? `<h2>Decided, not yet scored</h2><p class="st-lead">The Court has decided ${waiting.length === 1 ? 'this case' : 'these cases'}; ${waiting.length === 1 ? 'it is' : 'they are'} scored once the result and each justice’s vote are recorded.</p><ul class="fc-list">${waiting.map(c => caseRow(F, c, ST)).join('')}</ul>` : ''}
        <h2>Pending cases: forecasts locked so far</h2>
        ${pending.length ? `<ul class="fc-list">${pending.map(c => caseRow(F, c, ST)).join('')}</ul>` : '<p class="muted-line">No pending case has a frozen forecast yet.</p>'}
        <details class="st-method"><summary>How the record is kept</summary>
          <p>The vote model’s forecasts are published in the file <code>data/models.js</code>, and every published version stays in the site’s <a href="${REPO}/commits/main/docs/data/models.js" target="_blank" rel="noopener">public history on GitHub</a>. For each stage of a case, the frozen forecast is the version published on or before that day. Each snapshot is written once to a log in which every line carries a fingerprint of the line before it, so a changed or deleted entry would show. Anyone can check a snapshot by opening its commit.</p>
          <p><b>Scores.</b> “Winner right” counts a forecast as right when it gave the winning side more than 50%. The Brier score is the average squared gap between the forecast chance of reversal and what happened (1 or 0): 0.25 is what a coin flip earns, and lower is better. “Exact split right” asks whether the single likeliest split (such as 6–3 to reverse) was the actual one. Partial reversals count as wins for the petitioner, as in the Supreme Court Database; dismissed cases are not scored.</p>
          <p><b>Outcomes</b> come from the Supreme Court Database once a release covers the case, and until then from the judgment line of the Court’s slip opinion; each justice’s vote comes from the opinion’s lineup.</p>
          <p class="attrib">${esc(F.src)} A statistical estimate, not anyone’s forecast and not legal advice.</p>
        </details>
      </section></div>`;
  }
  function caseRow(F, c, ST) {
    const o = c.out, last = latestStage(F, c), s = c.snaps[last];
    const right = o && s && s.pRev != null ? ((s.pRev >= 0.5) === (o.kind !== 'aff')) : null;
    const chips = F.stages.filter(([k]) => c.snaps[k]).map(([k, lab]) => { const x = c.snaps[k];
      return `<span class="fc-chip" title="${esc(lab)}: frozen from the model published ${esc(fmtDate(x.asOf))} (commit ${esc(x.commit.slice(0, 7))})"><b>${esc(lab)}</b>${x.pRev != null ? `${pct(x.pRev)} reverse` : esc(splitLab(x.top && x.top[0]))}</span>`; }).join('');
    return `<li class="fc-row"><div class="fc-h"><a href="#/case/${esc(c.id)}">${esc(c.n)}</a><span class="muted-line">No. ${esc(c.d)}${c.dec ? ' · decided ' + esc(fmtDate(c.dec)) : ''}</span>
      ${o ? `<span class="st-pill ${o.kind === 'aff' ? 'aff' : 'rev'}">${esc(winnerTxt(o))}${o.r != null && o.n ? ' ' + (o.kind === 'aff' ? `${o.n - o.r}–${o.r}` : `${o.r}–${o.n - o.r}`) : ''}</span>${right != null ? `<span class="fc-mark ${right ? 'ok' : 'miss'}">${right ? 'Called it' : 'Missed'}</span>` : ''}` : ''}</div>
      <div class="fc-chips">${chips}</div></li>`;
  }
  // Calibration: x = the chance the model gave its favoured side (50–100%), y = how often that side won. Small viewBox so
  // labels stay at least 11px at phone width; colours from the theme variables.
  function calibChart(bins) {
    if (!bins || !bins.length) return '<p class="muted-line">No decided cases to chart yet.</p>';
    const W = 360, H = 262, L = 62, R = 16, T = 26, B = 40;   // T leaves room for the count above a dot at 100%
    const X = v => L + (W - L - R) * (v - 0.5) / 0.5, Y = v => T + (H - T - B) * (1 - v);
    const maxN = Math.max(...bins.map(b => b[2]));
    const xt = [0.5, 0.6, 0.7, 0.8, 0.9, 1], yt = [0, 0.25, 0.5, 0.75, 1];
    return `<figure class="fc-cal"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Calibration: ${bins.map(b => `${pct(b[3])} forecast, ${pct(b[4])} right, ${b[2]} cases`).join('; ')}">
      ${yt.map(t => `<line class="st-grid" x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}"/><text class="fc-lab" x="${L - 6}" y="${Y(t) + 4}" text-anchor="end">${pct(t)}</text>`).join('')}
      ${xt.map(t => `<text class="fc-lab" x="${X(t)}" y="${H - B + 16}" text-anchor="middle">${pct(t)}</text>`).join('')}
      <text class="fc-lab" x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle">Chance the model gave its pick</text>
      <text class="fc-lab" transform="translate(14 ${(T + H - B) / 2}) rotate(-90)" text-anchor="middle">Share it got right</text>
      <line class="st-ref" x1="${X(0.5)}" y1="${Y(0.5)}" x2="${X(1)}" y2="${Y(1)}"/>
      ${bins.map(b => `<circle class="fc-dot" cx="${X(b[3]).toFixed(1)}" cy="${Y(b[4]).toFixed(1)}" r="${(4 + 6 * Math.sqrt(b[2] / maxN)).toFixed(1)}"><title>${pct(b[0])}–${pct(b[1])} forecasts: ${b[2]} ${b[2] === 1 ? 'case' : 'cases'}, average forecast ${pct(b[3])}, right ${pct(b[4])}</title></circle>
        <text class="fc-lab fc-n" x="${X(b[3]).toFixed(1)}" y="${(Y(b[4]) - 12 - 6 * Math.sqrt(b[2] / maxN)).toFixed(1)}" text-anchor="middle">${b[2]}</text>`).join('')}
    </svg><figcaption class="st-note">Each dot is a band of forecasts; the number above it is how many cases fall in that band.</figcaption></figure>`;
  }

  /* ---------------------------------------------------------------- case page: the forecast's history */
  /* Which justices' predicted votes moved between the last forecast before argument and the first after it (or, if the
     case has no pair, between its earliest and latest frozen forecasts): moves of 10 points or more, or across 50%. */
  function moved(c, J) {
    const S = c.snaps, pre = S.preArg || S.briefs || S.grant, post = S.postArg || S.final;
    if (!pre || !post || pre === post || !pre.votes || !post.votes) return '';
    const name = jid => { const j = (J && J.justices || []).find(x => x.id === jid); return esc(j ? (j.last || j.name) : jid); };
    const side = p => p >= 0.5 ? 'reverse' : 'affirm';
    const rows = Object.keys(post.votes).filter(k => pre.votes[k] != null).map(k => ({ k, a: pre.votes[k], b: post.votes[k] }))
      .filter(r => Math.abs(r.b - r.a) >= 0.1 || side(r.a) !== side(r.b)).sort((x, y) => Math.abs(y.b - y.a) - Math.abs(x.b - x.a));
    const what = S.preArg && S.postArg ? 'after oral argument' : 'since the first frozen forecast';
    if (!rows.length) return `<p class="st-note">No justice’s predicted vote moved by 10 points or more ${what}.</p>`;
    return `<div class="st-sub">Justices whose predicted vote moved ${what}</div><ul class="fc-moved">${rows.map(r =>
      `<li><b>${name(r.k)}</b>: ${pct(r.a)} → ${pct(r.b)} chance of voting to reverse${side(r.a) !== side(r.b) ? ` <span class="st-pill ${r.b >= 0.5 ? 'rev' : 'aff'}">now leans ${side(r.b)}</span>` : ''}</li>`).join('')}</ul>`;
  }

  function caseHistory(el, id, J) {
    return loadData('forecasts', 'FORECASTS').then(F => {
      const c = F.cases.find(x => x.id === id);
      if (!c || !Object.keys(c.snaps).length) return;
      const rows = F.stages.filter(([k]) => c.snaps[k]).map(([k, lab]) => { const s = c.snaps[k];
        return `<tr><td>${esc(lab)}<div class="m">${esc(fmtDate(s.trigger))}</div></td><td>${pct(s.pRev)}</td><td>${esc(splitLab(s.top && s.top[0]))}${s.top && s.top[1] != null ? ` <span class="muted-line">(${pct(s.top[1])})</span>` : ''}</td><td>${esc(fmtDate(s.asOf))} · ${commitLink(s)}</td></tr>`; }).join('');
      const o = c.out;
      el.insertAdjacentHTML('beforeend', `<section class="fc-case" id="fc-case"><div class="st-sub">How this forecast has changed</div>
        <div class="st-scroll"><table class="st-table st-num"><thead><tr><th>Frozen</th><th>Chance of reversal</th><th>Likeliest split</th><th>Model published</th></tr></thead><tbody>${rows}
        ${o ? `<tr class="tot"><td>Decision</td><td colspan="3">${esc(winnerTxt(o))}${o.r != null && o.n ? ', ' + (o.kind === 'aff' ? `${o.n - o.r}–${o.r}` : `${o.r}–${o.n - o.r}`) : ''} <span class="muted-line">(${esc(o.src)})</span></td></tr>` : ''}</tbody></table></div>
        ${moved(c, J)}
        <p class="st-note">Each row is the forecast the site had published on that day, kept unchanged. <a href="#/forecasts">The full forecast record →</a></p></section>`);
    }).catch(() => {});
  }

  window.LexForecasts = { view, caseHistory };
})();
