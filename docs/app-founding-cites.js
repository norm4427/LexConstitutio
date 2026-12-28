/* Supreme Court opinions that cite founding-era library sources (Federalist, Blackstone, Story, Farrand, Elliot).
   Loaded on demand by app.js. Data: docs/data/founding-cites/<work>.js (built by scripts/founding_cites.py). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, fmt, loadScriptOnce } = C;

  function renderBox(el, title, entry, idx) {
    if (!el || !el.isConnected) return;
    if (!entry || !entry.n) return;
    const decs = (entry.dec || []).map(([d, n]) => `<span class="tag" style="white-space:nowrap">${esc(d)}s: ${fmt(n)}</span>`).join('');
    const justs = (entry.j || []).slice(0, 8).map(([j, n]) => `<span class="tag" style="white-space:nowrap">${esc(j)}: ${fmt(n)}</span>`).join('');
    const cites = (entry.c || []).map(([cid, name, cite, yr, j, pin, sent, role]) => `<li>
      <a class="t" href="#/case/${esc(cid)}"><i>${esc(name)}</i></a>
      <div class="m">${[cite, yr, [j, role].filter(Boolean).join(', '), pin ? 'at ' + pin.replace(/^p\.\s*/, '') : ''].filter(Boolean).map(esc).join(' · ')}</div>
      ${sent ? `<blockquote style="margin:4px 0 0;padding-left:10px;border-left:3px solid var(--line-2);font-size:13.5px;color:var(--ink-2);line-height:1.45">“${esc(sent)}”</blockquote>` : ''}
    </li>`).join('');
    el.hidden = false;
    el.innerHTML = `<section class="panel" style="margin-top:24px" aria-label="Cited by the Supreme Court">
      <h4>Cited by the Supreme Court · ${fmt(entry.n)} opinion${entry.n === 1 ? '' : 's'}</h4>
      <p class="muted-line" style="font-size:13px;margin:0 0 10px">${esc(title)}</p>
      ${decs ? `<div style="display:flex;flex-wrap:wrap;align-items:center;gap:5px;margin-bottom:8px"><span class="muted-line" style="font-size:12.5px;font-weight:600;margin-right:4px">By decade</span>${decs}</div>` : ''}
      ${justs ? `<div style="display:flex;flex-wrap:wrap;align-items:center;gap:5px;margin-bottom:12px"><span class="muted-line" style="font-size:12.5px;font-weight:600;margin-right:4px">By author</span>${justs}</div>` : ''}
      <details><summary style="cursor:pointer;font-size:14px;font-weight:600;color:var(--accent)">Show citing opinions (${fmt((entry.c || []).length)})</summary>
        <ul class="mini-list" style="margin-top:8px">${cites}</ul>
      </details>
      <p class="attrib" style="margin:10px 0 0">${esc((idx && idx.src) || 'Matched automatically against Supreme Court opinion texts.')}</p>
    </section>`;
  }

  function mount(el, work, key, title) {
    if (!el || !work || !key) return;
    const here = location.hash;
    Promise.all([
      loadScriptOnce('data/founding-cites/index.js').catch(() => null),
      loadScriptOnce(`data/founding-cites/${work}.js`).catch(() => null),
    ]).then(() => {
      if (location.hash !== here || !el.isConnected) return;
      const data = ((window.FOUNDING_CITES || {})[work] || {})[key];
      if (!data) return;
      renderBox(el, title, data, window.FOUNDING_CITES_INDEX);
    });
  }

  function mountFederalist(el, num) {
    mount(el, 'federalist', String(num), `Opinions citing Federalist No. ${num}.`);
  }

  function mountBook(el, bookId, chTitle) {
    if (!el || !bookId) return;
    let work = '', key = '', label = '';
    const mVol = /\b(?:Vol(?:ume|\.)?\s*)?(I|II|III|IV|V|1|2|3|4|5)\b/i.exec(chTitle || '');
    const rom = { i: '1', ii: '2', iii: '3', iv: '4', v: '5' };
    const vol = mVol ? (rom[mVol[1].toLowerCase()] || mVol[1]) : '1';
    if (bookId === 'blackstone') { work = 'blackstone'; key = 'v' + vol; label = `Opinions citing Blackstone’s Commentaries, Book ${vol}.`; }
    else if (bookId === 'farrand-1-2') { work = 'farrand'; key = 'v' + vol; label = `Opinions citing Farrand’s Records, Volume ${vol}.`; }
    else if (bookId === 'farrand-3') { work = 'farrand'; key = 'v3'; label = 'Opinions citing Farrand’s Records, Volume 3.'; }
    else if (bookId === 'elliot-debates') { work = 'elliot'; key = 'v' + vol; label = `Opinions citing Elliot’s Debates, Volume ${vol}.`; }
    else if (bookId === 'story') {
      const ms = /§§?\s*(\d{1,4})/.exec(chTitle || '');
      if (ms) { work = 'story'; key = 's' + ms[1]; label = `Opinions citing Story’s Commentaries § ${ms[1]}.`; }
    }
    if (work && key) mount(el, work, key, label);
  }

  window.LexFoundingCites = { mount, mountFederalist, mountBook };
})();
