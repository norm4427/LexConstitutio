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
    C.withData([['forecasts', 'FORECASTS'], ['docket', 'DOCKET'], ['models', 'MODELS']], F => render(F));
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
        ${yourPicks(F, pending)}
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
    wirePicks(app, () => render(F));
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
    if (el.querySelector('.st-pred')) casePick(el, id);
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

  /* ---------------------------------------------------------------- readers' own picks (predict-the-Court game)
     Kept only in this browser (localStorage cl-picks): {case id: {s: 'rev'|'aff', m: votes on the winning side (5-9),
     t: when picked, mp: the model's chance of reversal then, mr: the model's likeliest split then (votes to reverse)}}.
     A pick can change until the Court decides; scored against the result in data/forecasts.js and against the model's own
     forecast at the moment of the pick. */
  const PK = 'cl-picks';
  const picks = () => { try { return JSON.parse(localStorage.getItem(PK)) || {}; } catch (e) { return {}; } };
  const savePicks = P => { try { localStorage.setItem(PK, JSON.stringify(P)); } catch (e) { /* storage full or blocked */ } };
  const MARGINS = [9, 8, 7, 6, 5];
  const pickLab = k => k ? `${k.s === 'rev' ? 'Reverse' : 'Affirm'} ${k.m}–${9 - k.m}` : '';
  function modelNow(id) {
    const M = window.MODELS, c = M && M.cases.find(x => x.id === id);
    return c && c.pRev != null ? { mp: c.pRev, mr: c.top ? c.top[0] : null } : {};
  }
  function picker(id, k, compact) {
    return `<div class="pk-box${compact ? ' pk-compact' : ''}" data-pk="${esc(id)}">
      <div class="seg pk-side" role="group" aria-label="Winner">${[['rev', 'Reverse'], ['aff', 'Affirm']].map(([v, l]) => `<button type="button" data-s="${v}" class="${k && k.s === v ? 'on' : ''}" aria-pressed="${!!(k && k.s === v)}">${l}</button>`).join('')}</div>
      <div class="seg pk-margin" role="group" aria-label="Vote">${MARGINS.map(m => `<button type="button" data-m="${m}" class="${k && k.m === m ? 'on' : ''}" aria-pressed="${!!(k && k.m === m)}">${m}–${9 - m}</button>`).join('')}</div>
      ${k ? `<button type="button" class="btn btn-ghost btn-sm pk-clear" title="Remove this pick">Clear</button>` : ''}</div>`;
  }
  // score one decided pick: [winner right, exact split right], or null when the case can't be scored
  function scorePick(k, o) {
    if (!k || !o || o.kind === 'dig' || o.kind === 'mixed' || o.r == null || !o.n) return null;
    const win = o.kind === 'rev' ? 'rev' : 'aff', wv = win === 'rev' ? o.r : o.n - o.r;
    const mine = [k.s === win, k.s === win && k.m === wv && o.n === 9];
    const ms = k.mp == null ? null : (k.mp >= 0.5 ? 'rev' : 'aff');
    const model = ms == null ? null : [ms === win, k.mr != null && k.mr === o.r && o.n === 9];   // its likelier winner; its likeliest split
    return { mine, model };
  }
  function yourPicks(F, pending) {
    const P = picks(), ids = Object.keys(P);
    const byId = new Map(F.cases.map(c => [c.id, c]));
    const scored = ids.map(id => ({ id, c: byId.get(id), k: P[id] })).filter(x => x.c && x.c.out).map(x => ({ ...x, r: scorePick(x.k, x.c.out) })).filter(x => x.r);
    const tot = (f) => scored.reduce((a, x) => a + (f(x) ? 1 : 0), 0);
    const withModel = scored.filter(x => x.r.model);
    const D = window.DOCKET, done = new Set(F.cases.filter(c => c.dec).map(c => c.id));
    const open = D && D.cases ? D.cases.filter(c => !done.has(c.id)).sort((a, b) => (a.argued || a.sched || '9').localeCompare(b.argued || b.sched || '9') || a.n.localeCompare(b.n)) : pending;
    return `<h2 id="pk">Your picks</h2>
      <p class="st-lead">Pick the winner and the vote in each pending case, then see how you do against the Court and against this site’s model. Your picks stay in this browser only: nothing is sent anywhere, and there is no account. You can change a pick until the Court decides.</p>
      ${scored.length ? `<div class="st-scroll"><table class="st-table st-num pk-board"><thead><tr><th></th><th>Winner right</th><th>Exact vote right</th></tr></thead><tbody>
        <tr class="tot"><td>You <div class="m">${fmt(scored.length)} decided ${scored.length === 1 ? 'case' : 'cases'}</div></td><td>${tot(x => x.r.mine[0])} of ${scored.length}</td><td>${tot(x => x.r.mine[1])} of ${scored.length}</td></tr>
        ${withModel.length ? `<tr><td>The model <div class="m">its forecast when you picked</div></td><td>${tot(x => x.r.model && x.r.model[0])} of ${withModel.length}</td><td>${tot(x => x.r.model && x.r.model[1])} of ${withModel.length}</td></tr>` : ''}
      </tbody></table></div>
      <ul class="fc-list pk-done">${scored.map(x => `<li class="fc-row"><div class="fc-h"><a href="#/case/${esc(x.id)}">${esc(x.c.n)}</a><span class="muted-line">You picked ${esc(pickLab(x.k))}</span><span class="st-pill ${x.c.out.kind === 'aff' ? 'aff' : 'rev'}">${esc(winnerTxt(x.c.out))} ${x.c.out.kind === 'aff' ? `${x.c.out.n - x.c.out.r}–${x.c.out.r}` : `${x.c.out.r}–${x.c.out.n - x.c.out.r}`}</span><span class="fc-mark ${x.r.mine[0] ? 'ok' : 'miss'}">${x.r.mine[1] ? 'Exact' : x.r.mine[0] ? 'Right winner' : 'Missed'}</span></div></li>`).join('')}</ul>` : ''}
      ${open.length ? `<ul class="pk-list">${open.map(c => `<li><div class="pk-case"><a href="#/case/${esc(c.id)}">${esc(c.n)}</a>${P[c.id] ? ` <span class="muted-line">Your pick: ${esc(pickLab(P[c.id]))}</span>` : ''}</div>${picker(c.id, P[c.id], true)}</li>`).join('')}</ul>` : '<p class="muted-line">No pending cases to pick right now.</p>'}
      ${ids.length ? `<p class="muted-line">${fmt(ids.length)} ${ids.length === 1 ? 'pick' : 'picks'} saved in this browser. <button type="button" class="btn btn-ghost btn-sm" id="pk-copy">Copy my picks</button></p>` : ''}`;
  }
  function wirePicks(root, redraw) {
    root.querySelectorAll('.pk-box').forEach(box => {
      const id = box.dataset.pk;
      box.addEventListener('click', e => {
        const b = e.target.closest('button'); if (!b) return;
        const P = picks(), k = P[id] || null;
        if (b.classList.contains('pk-clear')) { delete P[id]; savePicks(P); redraw(); return; }
        const n = { ...(k || { s: null, m: null }), t: new Date().toISOString().slice(0, 10), ...modelNow(id) };
        if (b.dataset.s) n.s = b.dataset.s;
        if (b.dataset.m) n.m = +b.dataset.m;
        if (!n.s) n.s = 'rev';          // a vote picked first defaults to reversal; the reader can switch sides
        if (!n.m) n.m = 9;
        P[id] = n; savePicks(P); redraw();
      });
    });
    const cp = root.querySelector('#pk-copy');
    if (cp) cp.onclick = () => { const P = picks(); const F = window.FORECASTS; const nm = id => ((F && F.cases.find(c => c.id === id)) || {}).n || id;
      navigator.clipboard.writeText(Object.keys(P).map(id => `${nm(id)}: ${pickLab(P[id])} (picked ${P[id].t})`).join('\n')).then(() => { const t = document.getElementById('toast'); if (t) { t.textContent = 'Picks copied'; t.classList.add('show'); setTimeout(() => t.classList.remove('show'), 1600); } }); };
  }
  // the pick box on a pending case's Predicted outcome tab, at the top so readers can pick before reading the model
  function casePick(el, id, name) {
    const draw = () => {
      const old = el.querySelector('#pk-case'); const k = picks()[id];
      const html = `<section class="pk-case-box" id="pk-case"><div class="st-sub">Your pick</div>
        <p class="st-note">Who wins, and by what vote? Saved in this browser only; scored when the Court decides, on the <a href="#/forecasts">Forecast record</a> page.</p>
        ${picker(id, k)}${k ? `<p class="st-note">You picked <b>${esc(pickLab(k))}</b> on ${esc(fmtDate(k.t))}.</p>` : ''}</section>`;
      if (old) old.outerHTML = html; else el.insertAdjacentHTML('afterbegin', html);
      wirePicks(el.querySelector('#pk-case'), draw);
    };
    draw();
  }

  window.LexForecasts = { view, caseHistory, casePick };
})();
