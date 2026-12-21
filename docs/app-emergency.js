/* Supreme Court > Emergency docket (#/emergency): applications to the Court, or to a single justice, for a stay, an
   injunction or an order vacating one, across October Terms (OT2017 on as published). Loaded on first use by app.js.
   Data: data/emergency-index.js and data/emergency/<term>.js (fallback: data/emergency.js), built by
   scripts/emergency_fetch.py from the Court's docket pages. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, loadScriptOnce, fmtDate } = C;
  const KIND = { stay: 'Stay', injunction: 'Injunction', vacate: 'Vacate an order', bail: 'Bail', other: 'Other' };
  const OUT = {
    pending: ['Pending', ''], granted: ['Granted', 'ok'], partial: ['Granted in part', 'ok'], denied: ['Denied', 'no'],
    withdrawn: ['Withdrawn', ''], dismissed: ['Dismissed', ''], moot: ['Denied as moot', '']
  };
  const FILTERS = [['', 'All'], ['pending', 'Pending'], ['granted', 'Granted'], ['denied', 'Denied'], ['us', 'Federal government applications']];

  function loadTerm(term, idx) {
    if (window.EMERGENCY_TERMS && window.EMERGENCY_TERMS[term]) return Promise.resolve(window.EMERGENCY_TERMS[term]);
    return loadScriptOnce(`data/emergency/${encodeURIComponent(term)}.js`)
      .then(() => (window.EMERGENCY_TERMS || {})[term] || null)
      .catch(() => idx && term === String(idx.current) ? loadData('emergency', 'EMERGENCY') : null);
  }

  function view(params) {
    const here = location.hash, still = () => location.hash === here;
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('emergency-index', 'EMERGENCY_INDEX')
      .catch(() => null)
      .then(idx => {
        if (!still()) return;
        const terms = idx && idx.terms && idx.terms.length ? idx.terms : [];
        const want = (params && params.get && params.get('term')) || (idx ? String(idx.current) : '');
        const chosen = terms.find(t => String(t.term) === want) ? want : (terms.length ? String(terms[0].term) : '');
        const p = chosen ? loadTerm(chosen, idx) : loadData('emergency', 'EMERGENCY');
        return p.then(E => { if (still()) render(E, idx, params); });
      })
      .catch(() => {
        if (still()) app.innerHTML = `<div class="fade-in">${head(null, null)}<section class="section"><div class="empty"><h3>Emergency docket unavailable</h3><p>The emergency docket isn’t available right now. Please try again later.</p></div></section></div>`;
      });
  }

  function head(E, idx) {
    const terms = (idx && idx.terms) || [];
    const cur = E ? String(E.term) : '';
    const sel = terms.length > 1 ? `<div style="margin:.6rem 0 .2rem;display:flex;flex-wrap:wrap;align-items:center;gap:.5rem">
      <label for="em-term-sel" style="font-size:.86rem;color:var(--ink-3)">Term</label>
      <select id="em-term-sel" class="input" style="width:auto">${terms.map(t => `<option value="${esc(String(t.term))}"${String(t.term) === cur ? ' selected' : ''}>October Term ${esc(String(t.term))}</option>`).join('')}</select>
    </div>` : '';
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Emergency docket</span></div>
      <h1>Emergency docket</h1>
      <p>Requests asking the Court, or the justice assigned to a circuit, to pause a lower court’s order, to block a law or policy while a case goes on, or to undo a lower court’s pause. They are decided quickly, usually without argument and often without an explanation.${E ? ` October Term ${E.term}.` : ''}</p>
      ${E ? `<p class="asof">Updated ${esc(fmtDate(E.updated))}, from the Court’s docket pages.</p>` : ''}
      ${sel}
      ${C.scotusTabs ? C.scotusTabs('emergency') : ''}</div>`;
  }

  function tile(n, lab, sub) {
    return `<div class="em-tile"><b>${n}</b><span>${lab}</span>${sub ? `<small>${sub}</small>` : ''}</div>`;
  }

  function trendsBlock(E, idx) {
    const terms = (idx && idx.terms) || [];
    const S = (E && E.summary) || {};
    const dissents = S.dissents || {};
    const dEntries = Object.entries(dissents).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const termRows = terms.length ? terms.map(t => {
      const dec = t.decided != null ? t.decided : ((t.granted || 0) + (t.denied || 0) + (t.other || 0));
      const dTop = Object.entries(t.dissents || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([j, n]) => `${j} (${n})`).join(', ');
      return `<tr>
        <td style="text-align:left"><a href="#/emergency?term=${esc(String(t.term))}">OT${esc(String(t.term))}</a></td>
        <td>${fmt(dec)}</td>
        <td>${fmt(t.granted || 0)}</td>
        <td>${t.usDecided ? `${fmt(t.usGranted || 0)} / ${fmt(t.usDecided)}` : '—'}</td>
        <td style="text-align:left">${esc(dTop || '—')}</td>
      </tr>`;
    }).join('') : '';

    return `<section class="panel" style="margin:0 0 1.2rem">
      <h2 style="margin-top:0">Trends &amp; noted dissents</h2>
      ${dEntries.length ? `<div style="margin-bottom:.8rem">
        <div style="font-size:.86rem;color:var(--ink-3);margin-bottom:.4rem">Noted dissents in October Term ${esc(String(E.term))}</div>
        <div style="display:flex;flex-wrap:wrap;gap:.35rem">${dEntries.map(([j, n]) => `<span class="chip" style="white-space:normal;max-width:100%">${esc(j)} · ${fmt(n)}</span>`).join('')}</div>
      </div>` : ''}
      ${terms.length ? `<div class="st-scroll"><table class="st-table st-num">
        <thead><tr><th style="text-align:left">Term</th><th>Decided</th><th>Granted</th><th>U.S. granted</th><th style="text-align:left">Most noted dissents</th></tr></thead>
        <tbody>${termRows}</tbody>
      </table></div>` : ''}
      ${terms.length < 2 ? `<p style="display:block;color:var(--ink-3);font-size:.84rem;margin:.6rem 0 0">Historical Terms (OT2017–2025) are added one compact file per Term by running <code>python scripts/emergency_fetch.py --terms 2017-2025</code> (respects supremecourt.gov’s 1 req/s crawl delay). Once published, every Term appears in the selector and comparison table above.</p>` : ''}
    </section>`;
  }

  function render(E, idx, params) {
    if (!E) {
      app.innerHTML = `<div class="fade-in">${head(null, idx)}<section class="section"><div class="empty"><h3>No data for this Term</h3><p>Applications for that Term have not been published yet.</p></div></section></div>`;
      return;
    }
    const S = E.summary || {}, f = (params && params.get && params.get('f')) || '';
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
    app.innerHTML = `<div class="fade-in">${head(E, idx)}
      <section class="section em-wrap">
        <div class="em-tiles">
          ${tile(fmt(S.total || 0), 'applications', `not counting ${fmt(S.extensions || 0)} request${S.extensions === 1 ? '' : 's'} for more time or for longer filings`)}
          ${tile(fmt(S.pending || 0), 'pending')}
          ${tile(fmt(S.granted || 0), 'granted', 'in full or in part')}
          ${tile(fmt(S.denied || 0), 'denied')}
          ${tile(S.usDecided ? `${fmt(S.usGranted)} of ${fmt(S.usDecided)}` : '—', 'federal government applications granted', 'of those decided')}
        </div>
        ${trendsBlock(E, idx)}
        <div class="seg em-filter" data-keep-scroll>${FILTERS.map(([k, lab]) => {
          const qs = [idx && idx.terms && idx.terms.length > 1 ? `term=${encodeURIComponent(String(E.term))}` : '', k ? `f=${k}` : ''].filter(Boolean).join('&');
          return `<a href="#/emergency${qs ? '?' + qs : ''}" class="${f === k ? 'on' : ''}">${esc(lab)}</a>`;
        }).join('')}</div>
        ${list.length ? `<ul class="em-list">${list.map(row).join('')}</ul>` : '<div class="empty"><h3>No matching applications</h3><p>Try another filter above.</p></div>'}
        <details class="st-method"><summary>How this list is made</summary>
          <p>Every application on the Court’s docket is read from its docket page on supremecourt.gov. Requests for more time to file a petition, which are most applications, and requests about filings (such as longer briefs) are counted but not listed. “Federal government applicant” means the applicant’s name includes the United States, the President, a federal department or a federal officer; it is read from the case name and can miss some. “Noted disagreement” lists justices the order says dissented or would have ruled the other way; justices can disagree without saying so.</p>
          <p class="attrib">Source: ${esc(E.src || 'supremecourt.gov docket pages')}. Docket entries are public records.</p>
        </details>
      </section></div>`;
    const sel = document.getElementById('em-term-sel');
    if (sel) {
      sel.addEventListener('change', () => {
        const t = sel.value;
        location.hash = `#/emergency?term=${encodeURIComponent(t)}${f ? '&f=' + encodeURIComponent(f) : ''}`;
      });
    }
  }

  window.LexEmergency = { view };
})();
