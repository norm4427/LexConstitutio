/* Supreme Court > Petitions (#/petitions): every petition for certiorari on the Court's docket this Term and last, what the
   Court did with it, the cert-stage signals for pending ones, and a backtested chance of full review. Loaded on first use by
   app.js. Data: data/certwatch.js, data/certwatch-<year>.js (scripts/cert_watch.py, from the Court's docket pages and order
   lists). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, fmtDate } = C;
  const DOCKET = d => `https://www.supremecourt.gov/docket/docketfiles/html/public/${d}.html`;
  const ST = { P: ['Pending', ''], D: ['Denied', 'no'], G: ['Granted', 'ok'], R: ['Decided without argument', 'ok'], V: ['Sent back (GVR)', ''], X: ['Dismissed', ''] };
  const STAGE = { resp: 'Waiting for a response', dist: 'Set for conference', conf: 'Considered at conference, no action yet' };
  const COURT = { ca1: 'First Circuit', ca2: 'Second Circuit', ca3: 'Third Circuit', ca4: 'Fourth Circuit', ca5: 'Fifth Circuit', ca6: 'Sixth Circuit',
    ca7: 'Seventh Circuit', ca8: 'Eighth Circuit', ca9: 'Ninth Circuit', ca10: 'Tenth Circuit', ca11: 'Eleventh Circuit', cadc: 'D.C. Circuit', cafc: 'Federal Circuit' };
  const OUTCOMES = [['', 'Any outcome'], ['P', 'Pending'], ['G', 'Granted'], ['D', 'Denied'], ['V', 'Sent back'], ['X', 'Dismissed']];
  // a value from the address is used only when it is one the page offers: it goes into links on the page
  const oneOf = (v, allowed, other) => allowed.includes(v) ? v : other;
  const VIEWS = [['', 'Watch list'], ['granted', 'Granted'], ['orders', 'Order days'], ['all', 'All petitions']];
  const pct = p => p >= 0.995 ? '>99%' : p < 0.005 ? '<1%' : Math.round(p * 100) + '%';
  const TIP = {
    rl: 'Times the justices considered the petition at a conference without acting on it: relisted for a closer look, or held for a related case. Most granted petitions are relisted at least once first.',
    cv: 'The Court asked the Solicitor General for the federal government’s views. The Court grants these petitions far more often than others.',
    rq: 'The respondent first waived a response; the Court then asked for one. That happens when at least one justice wants a closer look.',
    am: 'Friend-of-the-court briefs filed while the petition was pending.',
    us: 'The federal government (the Solicitor General) filed the petition. The Court grants a large share of these.',
    cap: 'A capital case: the petitioner is under a death sentence.',
    sp: 'The decision below is part of a disagreement among the federal courts of appeals found on this site.',
    p: 'Estimated chance the Court grants full review (or decides the case summarily), from these signals, fitted to the petitions it acted on in earlier Terms. Shown once a petition has been to conference.'
  };

  function view(params) {
    const here = location.hash, still = () => location.hash === here;
    if (!window.CERTWATCH) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('certwatch', 'CERTWATCH').then(W => { if (still()) render(W, params, still); }).catch(() => {
      if (still()) app.innerHTML = `<div class="fade-in">${head(null)}<section class="section"><p>The petitions list isn’t available right now. Please try again later.</p></section></div>`;
    });
  }

  function head(W) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Petitions</span></div>
      <h1>Petitions</h1>
      <p>Every request asking the Supreme Court to hear a case, this Term and last: which ones the Court took, which it turned down, and which pending petitions show the signs that usually come before a grant.</p>
      ${W ? `<p class="asof">Updated ${esc(fmtDate(W.updated))}, from the Court’s docket pages and order lists.</p>` : ''}
      ${C.scotusTabs ? C.scotusTabs('petitions') : ''}</div>`;
  }

  const tile = (n, lab, sub) => `<div class="em-tile"><b>${n}</b><span>${lab}</span>${sub ? `<small>${sub}</small>` : ''}</div>`;
  const chip = (cls, txt, tip) => `<span class="em-chip ${cls}"${tip ? ` title="${esc(tip)}" tabindex="0"` : ''}>${txt}</span>`;

  function lowerCourt(x) {
    if (x.cx) {
      const [key, id] = x.cx.split('/'), i = key.lastIndexOf('-');
      return `<a href="#/circuit/${esc(key.slice(0, i))}/${esc(key.slice(i + 1))}/${esc(id)}">${esc(COURT[x.cc] || x.cc)} decision</a>`;
    }
    return x.cc ? esc(COURT[x.cc]) : x.lc ? esc(x.lc) : '';
  }

  function signalChips(x) {
    const out = [];
    if (x.rl) out.push(chip('sig', `Relisted ${x.rl}×`, TIP.rl));
    if (x.cv) out.push(chip('sig', `Solicitor General’s views invited${x.sgb ? ', brief filed' : ''}`, TIP.cv));
    if (x.rq) out.push(chip('sig', 'Response requested', TIP.rq));
    if (x.am) out.push(chip('', `${x.am} amicus brief${x.am === 1 ? '' : 's'}`, TIP.am));
    if (x.us) out.push(chip('', 'Federal government petitioner', TIP.us));
    if (x.cap) out.push(chip('', 'Capital case', TIP.cap));
    if (x.sp) out.push(`<a class="em-chip" href="#/split/${esc(x.sp)}" title="${esc(TIP.sp)}">Circuit split</a>`);
    return out.join('');
  }

  function row(x, W) {
    const [lab, cls] = ST[x.st] || [x.st, ''];
    const ol = x.ol != null && W.orders[x.ol] ? W.orders[x.ol] : null;
    const lc = lowerCourt(x);
    const bits = [
      [lc ? `From the ${lc}` : '', x.kd ? `docketed ${esc(fmtDate(x.kd))}` : '', x.i ? 'filed in forma pauperis' : ''].filter(Boolean).join(' · '),
      x.st === 'P' ? [STAGE[x.stage] || '', x.nx ? `next conference ${esc(fmtDate(x.nx))}` : ''].filter(Boolean).join(' · ') : '',
      x.st !== 'P' && x.sd ? `${esc(lab)} ${esc(fmtDate(x.sd))}${ol ? ` · <a href="${esc(ol[1])}" target="_blank" rel="noopener">${ol[2] ? 'order list' : 'order'}</a>` : ''}` : '',
      x.js ? `Noted disagreement: ${esc(x.js.join(', '))}` : ''
    ].filter(Boolean);
    return `<li class="em-row">
      <div class="em-h"><a href="${esc(DOCKET(x.d))}" target="_blank" rel="noopener">${esc(x.n || x.d)}</a> <span class="muted-line">No. ${esc(x.d)}</span>
        ${chip(cls, esc(lab))}${x.p != null ? `<span class="pt-p" title="${esc(TIP.p)}" tabindex="0">Chance of review <b>${pct(x.p)}</b></span>` : ''}</div>
      ${signalChips(x) ? `<div class="pt-sigs">${signalChips(x)}</div>` : ''}
      <ul class="em-meta">${bits.map(b => `<li>${b}</li>`).join('')}</ul></li>`;
  }

  function render(W, params, still) {
    const v = oneOf(params.get('v'), VIEWS.map(([k]) => k), ''), terms = Object.keys(W.terms).sort(), cur = terms[terms.length - 1];
    const T = W.terms[cur] || {};
    const seg = VIEWS.map(([k, lab]) => `<a href="#/petitions${k ? '?v=' + k : ''}" class="${v === k ? 'on' : ''}">${esc(lab)}</a>`).join('');
    const top = `<div class="em-tiles">
        ${tile(fmt(T.n || 0), 'petitions', `October Term ${esc(cur)} so far, ${fmt(T.paid || 0)} paid`)}
        ${tile(fmt((T.G || 0) + (T.R || 0)), 'granted', T.R ? `${fmt(T.R)} decided without argument` : '')}
        ${tile(fmt(T.D || 0), 'denied')}
        ${tile(fmt(T.V || 0), 'sent back', 'granted, vacated and remanded')}
        ${tile(fmt(T.P || 0), 'pending')}
        ${tile(fmt(T.relisted || 0), 'relisted', `${fmt(T.cvsg || 0)} with the Solicitor General’s views invited`)}
      </div><div class="seg em-filter" data-keep-scroll>${seg}</div>`;
    const shell = body => `<div class="fade-in">${head(W)}<section class="section em-wrap">${top}${body}${method(W)}</section></div>`;
    if (v === 'all' || v === 'orders') {
      const t = oneOf(params.get('t'), terms, cur);
      app.innerHTML = shell('<div class="loading" role="status"><div class="spinner"></div></div>');
      loadData('certwatch-' + t, 'CERTWATCH_' + t).then(L => { if (still()) app.innerHTML = shell(v === 'all' ? allView(W, L, params, t, terms) : ordersView(W, L, params, t, terms)); bindSearch(params); })
        .catch(() => { if (still()) app.innerHTML = shell('<p class="muted-line">This list isn’t available right now.</p>'); });
      return;
    }
    let list, intro;
    if (v === 'granted') {
      list = W.p.filter(x => 'GRV'.includes(x.st)).sort((a, b) => (b.sd || '').localeCompare(a.sd || ''));
      intro = 'Petitions the Court granted this Term and last, newest first, with the cases it sent back for another look in light of a recent decision (GVR).';
    } else {
      list = W.p.filter(x => x.st === 'P' && (x.p != null || x.rq || x.cv || x.am || x.cx || x.us)).sort((a, b) => (b.p ?? -1) - (a.p ?? -1) || (b.am || 0) - (a.am || 0) || (a.d < b.d ? 1 : -1));
      intro = `Pending petitions with at least one signal, ranked by the estimated chance of review. Petitions that have not been to conference yet come after, without a figure.`;
    }
    const n = +(params.get('n') || 150);
    app.innerHTML = shell(`<p class="muted-line pt-intro">${intro}</p>
      ${list.length ? `<ul class="em-list">${list.slice(0, n).map(x => row(x, W)).join('')}</ul>${list.length > n ? `<p><a href="#/petitions?${v ? 'v=' + v + '&' : ''}n=${n + 300}" data-keep-scroll>Show more (${fmt(list.length - n)} left)</a></p>` : ''}` : '<p class="muted-line">None right now.</p>'}`);
    document.title = 'Petitions · Supreme Court · Lex Constitutio';
  }

  function termPicker(base, t, terms) {
    return `<div class="seg pt-terms">${terms.map(x => `<a href="${base}&t=${x}" class="${x === t ? 'on' : ''}">OT ${esc(x)}</a>`).join('')}</div>`;
  }

  function allView(W, L, params, t, terms) {
    const q = (params.get('q') || '').toLowerCase().trim(), st = oneOf(params.get('st'), OUTCOMES.map(([k]) => k), ''), words = q.split(/\s+/).filter(Boolean);
    const list = L.filter(x => (!st || x.st === st || (st === 'G' && x.st === 'R')) && words.every(w => [x.n, x.d, COURT[x.cc], x.lc].join(' ').toLowerCase().includes(w)))
      .sort((a, b) => (b.sd || b.kd || '').localeCompare(a.sd || a.kd || ''));
    const n = +(params.get('n') || 200);
    const stSeg = OUTCOMES
      .map(([k, lab]) => `<a href="#/petitions?v=all&t=${t}${k ? '&st=' + k : ''}${q ? '&q=' + encodeURIComponent(q) : ''}" class="${st === k ? 'on' : ''}">${lab}</a>`).join('');
    return `${termPicker('#/petitions?v=all', t, terms)}
      <form class="pt-search" data-base="#/petitions?v=all&t=${t}${st ? '&st=' + st : ''}"><input type="search" name="q" value="${esc(q)}" placeholder="Search by party, docket number or lower court" aria-label="Search petitions"></form>
      <div class="seg em-filter">${stSeg}</div>
      <p class="muted-line">${fmt(list.length)} petition${list.length === 1 ? '' : 's'}${list.length > n ? `, showing ${fmt(n)}` : ''}.</p>
      <ul class="em-list">${list.slice(0, n).map(x => row(x, W)).join('')}</ul>
      ${list.length > n ? `<p><a href="#/petitions?v=all&t=${t}${st ? '&st=' + st : ''}${q ? '&q=' + encodeURIComponent(q) : ''}&n=${n + 500}" data-keep-scroll>Show more</a></p>` : ''}`;
  }

  function ordersView(W, L, params, t, terms) {
    const open = params.get('d') || '';
    const byOl = new Map();
    L.forEach(x => { if (x.ol != null && W.orders[x.ol]) { if (!byOl.has(x.ol)) byOl.set(x.ol, []); byOl.get(x.ol).push(x); } });
    const items = [...byOl.keys()].sort((a, b) => (W.orders[b][0]).localeCompare(W.orders[a][0]));
    return `${termPicker('#/petitions?v=orders', t, terms)}
      <p class="muted-line pt-intro">Each day the Court issued orders on petitions docketed in October Term ${esc(t)}, with what it decided. Open a day to see every petition, denials included.</p>
      <ul class="pt-days">${items.map(i => {
        const o = W.orders[i], xs = byOl.get(i), c = k => xs.filter(x => k.includes(x.st)).length;
        const isOpen = open === String(i);
        return `<li class="pt-day${isOpen ? ' open' : ''}"><div class="pt-day-h"><a href="#/petitions?v=orders&t=${t}${isOpen ? '' : '&d=' + i}" data-keep-scroll><b>${esc(fmtDate(o[0]))}</b></a>
          <span class="muted-line">${[c('GR') ? `${c('GR')} granted` : '', c('D') ? `${fmt(c('D'))} denied` : '', c('V') ? `${c('V')} sent back` : '', c('X') ? `${c('X')} dismissed` : ''].filter(Boolean).join(' · ')}</span>
          <a class="em-doc" href="${esc(o[1])}" target="_blank" rel="noopener">${o[2] ? 'Order list' : 'Order'} (PDF)</a></div>
          ${isOpen ? `<ul class="em-list">${xs.sort((a, b) => 'GRVXD'.indexOf(a.st) - 'GRVXD'.indexOf(b.st) || a.d.localeCompare(b.d, undefined, { numeric: true })).map(x => row(x, W)).join('')}</ul>` : ''}</li>`;
      }).join('')}</ul>`;
  }

  function bindSearch(params) {
    const f = document.querySelector('.pt-search');
    if (!f) return;
    f.addEventListener('submit', e => { e.preventDefault(); const q = f.q.value.trim(); location.hash = f.dataset.base + (q ? '&q=' + encodeURIComponent(q) : ''); });
    void params;
  }

  function method(W) {
    const M = W.model || {}, bt = (M.backtest || []).slice(-1)[0];
    return `<details class="st-method"><summary>How this is made</summary>
      <p>Every petition on the Court’s docket is read from its docket page on supremecourt.gov, and each order list is read to see which petitions the Court acted on that day. “Relisted” counts the conferences at which the justices considered a petition without acting on it. Amicus briefs are those filed while the petition was pending. Federal government parties are recognized from the Solicitor General’s office in the attorney list. A petition is linked to a court of appeals decision on this site when the docket’s case number and decision date match one.</p>
      <p>The chance of review is a logistic regression on these signals (paid or in forma pauperis, who filed, response filed or requested, the Solicitor General’s views, amicus briefs, relists, the lower court, and whether the decision below is part of a circuit split), fitted to ${fmt(M.n || 0)} petitions the Court acted on after at least one conference, each read as it stood the day before the Court acted. It counts plenary grants and summary decisions as review; a petition sent back in light of another decision (GVR) is not counted.${bt ? ` Tested on October Term ${esc(bt.term)}, which the fit did not see: of its ${fmt(bt.n)} petitions decided after conference, ${fmt(bt.granted)} were granted, and the ${fmt(bt.granted)} petitions with the highest estimates included ${fmt(bt.topk)} of them (ranking accuracy, AUC, ${bt.auc}).` : ''} It is a statistical estimate, not a prediction about any one case.</p>
      <p class="attrib">Source: ${esc(W.src)}. Docket entries and orders are public records.</p></details>`;
  }

  window.LexPetitions = { view };
})();
