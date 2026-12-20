/* Supreme Court > Emergency docket (#/emergency): applications to the Court, or to a single justice, for a stay, an
   injunction or an order vacating one, this Term. Loaded on first use by app.js. Data: data/emergency.js
   (scripts/emergency_fetch.py, from the Court's docket pages). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, fmtDate } = C;
  const KIND = { stay: 'Stay', injunction: 'Injunction', vacate: 'Vacate an order', bail: 'Bail', other: 'Other' };
  const OUT = {
    pending: ['Pending', ''], granted: ['Granted', 'ok'], partial: ['Granted in part', 'ok'], denied: ['Denied', 'no'],
    withdrawn: ['Withdrawn', ''], dismissed: ['Dismissed', ''], moot: ['Denied as moot', '']
  };
  const FILTERS = [['', 'All'], ['pending', 'Pending'], ['granted', 'Granted'], ['denied', 'Denied'], ['us', 'Federal government applications']];

  function view(params) {
    const here = location.hash, still = () => location.hash === here;   // don't draw over a page the reader has moved on to
    if (!window.EMERGENCY) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('emergency', 'EMERGENCY').then(E => { if (still()) render(E, params); }).catch(() => {
      if (still()) app.innerHTML = `<div class="fade-in">${head(null)}<section class="section"><p>The emergency docket isn’t available right now. Please try again later.</p></section></div>`;
    });
  }

  function head(E) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Emergency docket</span></div>
      <h1>Emergency docket</h1>
      <p>Requests asking the Court, or the justice assigned to a circuit, to pause a lower court’s order, to block a law or policy while a case goes on, or to undo a lower court’s pause. They are decided quickly, usually without argument and often without an explanation.${E ? ` October Term ${E.term}.` : ''}</p>
      ${E ? `<p class="asof">Updated ${esc(fmtDate(E.updated))}, from the Court’s docket pages.</p>` : ''}
      ${C.scotusTabs ? C.scotusTabs('emergency') : ''}</div>`;
  }

  function tile(n, lab, sub) {
    return `<div class="em-tile"><b>${n}</b><span>${lab}</span>${sub ? `<small>${sub}</small>` : ''}</div>`;
  }

  function render(E, params) {
    const S = E.summary || {}, f = params.get('f') || '';
    const list = E.apps.filter(a => !f ? true : f === 'us' ? a.us : f === 'granted' ? a.outcome === 'granted' || a.outcome === 'partial' : a.outcome === f);
    const names = xs => xs.join(', ');
    const row = a => {
      const [lab, cls] = OUT[a.outcome] || [a.outcome, ''];
      const who = a.by === 'court' ? 'by the full Court' : a.by === 'justice' && a.cj ? `by Justice ${esc(a.cj)}` : '';
      const bits = [
        `${esc(KIND[a.kind] || 'Other')}${a.lower ? ` · from the ${esc(a.lower)}` : ''}`,
        `Filed ${esc(fmtDate(a.filed))}${a.cj ? ` with Justice ${esc(a.cj)}` : ''}${a.referred ? `, referred to the full Court ${esc(fmtDate(a.referred))}` : ''}`,
        a.adminStay ? `Temporary pause while the Court decides (administrative stay), ${esc(fmtDate(a.adminStay))}` : '',
        a.decided ? `${esc(lab)} ${who} ${esc(fmtDate(a.decided))}${a.days != null ? ` · ${fmt(a.days)} day${a.days === 1 ? '' : 's'} after filing` : ''}` : '',
        a.dissent && a.dissent.length ? `Noted disagreement: ${esc(names(a.dissent))}` : ''
      ].filter(Boolean);
      return `<li class="em-row">
        <div class="em-h"><a href="${esc(a.docket)}" target="_blank" rel="noopener">${esc(a.n || a.d)}</a> <span class="muted-line">No. ${esc(a.d)}</span>
          <span class="em-chip ${cls}">${esc(lab)}</span>${a.us ? '<span class="em-chip us">Federal government applicant</span>' : ''}</div>
        <div class="em-ask">${esc(a.ask || '')}</div>
        <ul class="em-meta">${bits.map(b => `<li>${b}</li>`).join('')}</ul>
        ${a.order ? `<a class="em-doc" href="${esc(a.order)}" target="_blank" rel="noopener">The order</a>` : ''}</li>`;
    };
    app.innerHTML = `<div class="fade-in">${head(E)}
      <section class="section em-wrap">
        <div class="em-tiles">
          ${tile(fmt(S.total || 0), 'applications', `not counting ${fmt(S.extensions || 0)} request${S.extensions === 1 ? '' : 's'} for more time or for longer filings`)}
          ${tile(fmt(S.pending || 0), 'pending')}
          ${tile(fmt(S.granted || 0), 'granted', 'in full or in part')}
          ${tile(fmt(S.denied || 0), 'denied')}
          ${tile(S.usDecided ? `${fmt(S.usGranted)} of ${fmt(S.usDecided)}` : '—', 'federal government applications granted', 'of those decided')}
        </div>
        <div class="seg em-filter" data-keep-scroll>${FILTERS.map(([k, lab]) => `<a href="#/emergency${k ? '?f=' + k : ''}" class="${f === k ? 'on' : ''}">${esc(lab)}</a>`).join('')}</div>
        ${list.length ? `<ul class="em-list">${list.map(row).join('')}</ul>` : '<p class="muted-line">No applications match.</p>'}
        <details class="st-method"><summary>How this list is made</summary>
          <p>Every application on the Court’s docket this Term is read from its docket page on supremecourt.gov. Requests for more time to file a petition, which are most applications, and requests about filings (such as longer briefs) are counted but not listed. “Federal government applicant” means the applicant’s name includes the United States, the President, a federal department or a federal officer; it is read from the case name and can miss some. “Noted disagreement” lists justices the order says dissented or would have ruled the other way; justices can disagree without saying so.</p>
          <p class="attrib">Source: ${esc(E.src || 'supremecourt.gov docket pages')}. Docket entries are public records.</p>
        </details>
      </section></div>`;
  }

  window.LexEmergency = { view };
})();
