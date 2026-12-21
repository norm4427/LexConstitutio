/* Annotated Constitution > clause panel > "Proposed amendments & ratification":
   - For Amendment clauses (I–XXVII): Congress's proposal date, the ratification date, and a collapsible table of
     every state and the date it ratified (Constitution Annotated, GPO-CONAN-REV-2016, public domain).
   - For all clauses with matching proposals in NARA's Amending America dataset (11,797 proposals, 1787–2014, CC0):
     total count, an inline SVG bar chart of proposals by decade, sample proposals, and any related unratified
     amendments that passed Congress. Matching uses transparent keyword rules and is labelled accordingly.
   Built by scripts/build_proposed_amendments.py -> docs/data/proposed-amendments.js.
   Loaded by renderConstitution in app.js when a clause panel opens. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, fmt, loadData, fmtDate } = C;
  const open = () => new URLSearchParams(location.hash.split('?')[1] || '').get('c') || '';

  function amNumFromUnit(unit) {
    const m = /^am(\d{1,2})/.exec(unit || '');
    return m ? m[1] : null;
  }

  function decadeChart(decs) {
    if (!decs || decs.length < 2) return '';
    const map = new Map(decs);
    const minD = decs[0][0], maxD = decs[decs.length - 1][0];
    const bars = [];
    for (let d = minD; d <= maxD; d += 10) bars.push([d, map.get(d) || 0]);
    const maxV = Math.max(1, ...bars.map(b => b[1]));
    const W = 270, H = 100, padL = 26, padR = 8, padT = 10, padB = 22;
    const iw = W - padL - padR, ih = H - padT - padB;
    const bw = Math.min(26, Math.max(4, iw / bars.length - 2));
    const step = bars.length > 18 ? 5 : Math.ceil(bars.length / 6);
    const rects = bars.map(([d, v], i) => {
      const h = Math.round((v / maxV) * ih);
      const x = padL + i * (iw / bars.length) + 1;
      const y = padT + ih - h;
      const lbl = (i % step === 0)
        ? `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="var(--ink-2)" stroke="none">${d}s</text>`
        : '';
      return `<rect x="${x.toFixed(1)}" y="${y}" width="${bw.toFixed(1)}" height="${Math.max(v ? 2 : 0, h)}" rx="1" fill="var(--accent)" stroke="none"><title>${d}s: ${v} proposal${v === 1 ? '' : 's'}</title></rect>${lbl}`;
    }).join('');
    const yTicks = `<text x="${padL - 4}" y="${padT + 9}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">${maxV}</text>`
      + `<text x="${padL - 4}" y="${padT + ih}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">0</text>`;
    return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;max-width:340px;display:block;margin:8px 0" role="img" aria-label="Proposed amendments by decade">${yTicks}<line x1="${padL}" y1="${padT + ih}" x2="${W - padR}" y2="${padT + ih}" stroke="var(--line)" stroke-width="1"/>${rects}</svg>`;
  }

  function renderRatification(am) {
    if (!am) return '';
    const rows = (am.s || []).map(([st, dt, shown], i) =>
      `<tr><td style="padding:3px 10px 3px 0;color:var(--ink-2)">${i + 1}</td><td style="padding:3px 12px 3px 0">${esc(st)}</td><td style="padding:3px 0">${esc(shown || fmtDate(dt))}</td></tr>`
    ).join('');
    return `<p class="ac-intro">Proposed by Congress <strong>${esc(fmtDate(am.p))}</strong> · Ratified <strong>${esc(fmtDate(am.r))}</strong>${am.s && am.s.length ? ` · ${am.s.length} states` : ''}.</p>`
      + (rows ? `<details style="margin:8px 0 12px"><summary style="cursor:pointer;font-size:.95rem">State-by-state ratification dates (${am.s.length} states)</summary>
          <div style="overflow-x:auto;margin-top:6px"><table style="border-collapse:collapse;font-size:.9rem"><thead><tr><th style="text-align:left;padding:3px 10px 3px 0">#</th><th style="text-align:left;padding:3px 12px 3px 0">State</th><th style="text-align:left;padding:3px 0">Date ratified</th></tr></thead><tbody>${rows}</tbody></table></div></details>` : '');
  }

  function renderSection(id, unit, D) {
    const amNum = amNumFromUnit(unit);
    const am = amNum ? (D.am || {})[amNum] : null;
    const pc = (D.c || {})[id] || null;
    const unrat = (D.unrat || []).filter(u => (u[3] || []).includes(id));
    if (!am && !pc && !unrat.length) return '';

    const parts = [];
    if (am) parts.push(renderRatification(am));
    if (unrat.length) {
      parts.push(`<h5 style="margin:14px 0 4px">Unratified amendments passed by Congress</h5><ul class="mini-list">${unrat.map(([d, name, note]) =>
        `<li><strong>${esc(name)}</strong> <small>(${esc(fmtDate(d))})</small><div class="m">${esc(note)}</div></li>`
      ).join('')}</ul>`);
    }
    if (pc && pc.n) {
      parts.push(`<h5 style="margin:14px 0 4px">Proposed amendments in Congress <small>${fmt(pc.n)} matched, 1787–2014</small></h5>
        ${decadeChart(pc.d)}
        ${pc.e && pc.e.length ? `<details style="margin-top:6px"><summary style="cursor:pointer;font-size:.92rem">Sample proposals (${pc.e.length})</summary>
          <ul class="mini-list" style="margin-top:6px">${pc.e.map(([y, t, r]) =>
            `<li>${y ? `<strong>${y}</strong>` : ''}${r ? ` · ${esc(r)}` : ''}<div class="m">${esc(t)}</div></li>`
          ).join('')}</ul></details>` : ''}`);
    }
    const attrib = `<p class="attrib">Ratification dates: <a href="${esc(D.src.conan)}" target="_blank" rel="noopener">Constitution Annotated, 2016 edition ↗</a>, public domain; later ratifications may be missing. Proposed amendments (${fmt(D.total)}, 1787–2014): <a href="${esc(D.src.nara)}" target="_blank" rel="noopener">National Archives Amending America dataset ↗</a> (CC0). Proposals are matched to clauses by keywords in their descriptions, so some may be off point and others missed.</p>`;
    return `<section class="ac-sec" id="acs-amendments"><h4>Proposed amendments &amp; ratification</h4>${parts.join('')}${attrib}</section>`;
  }

  function mount(id, unit) {
    return loadData('proposed-amendments', 'PROPOSED_AMENDMENTS').then(D => {
      const panel = document.getElementById('ac-panel');
      if (!panel || open() !== id || panel.querySelector('#acs-amendments')) return;
      const html = renderSection(id, unit, D);
      if (!html) return;
      const before = panel.querySelector('#acs-founding, #acs-statutes, #acs-usc');
      if (before) before.insertAdjacentHTML('beforebegin', html); else panel.insertAdjacentHTML('beforeend', html);
      const nav = panel.querySelector('.ac-nav');
      if (nav) {
        const a = document.createElement('a'); a.href = '#'; a.dataset.sec = 'amendments'; a.textContent = 'Ratification & proposals';
        const at = before && nav.querySelector(`[data-sec="${before.id.slice(4)}"]`);
        nav.insertBefore(a, at || null);
        a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-amendments')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      }
    }).catch(() => { /* optional section */ });
  }

  window.LexProposedAmendments = { mount, renderSection };
})();
