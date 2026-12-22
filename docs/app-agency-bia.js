/* Statutes > Agency decisions > Immigration: precedent decisions of the Board of Immigration Appeals and the Attorney General
   (I&N Dec., volumes 8 on). Called by app-agency.js.
   Routes: #/code/agency/bia[?v=<volume>&q=<name, citation or headnote words>], #/code/agency/bia/<volume>-<page>[?p=<printed page>]
   Data on the R2 mirror, agency/bia/: index.json, names.json, v/<volume>.json, tx/<id>.json, built by scripts/build_bia.py. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/agency/bia', R2 = 'https://opinions.lexconstitutio.com/agency/bia/', HOME = 'https://www.justice.gov/eoir/ag-bia-decisions';
  const got = {};
  const json = url => got[url] || (got[url] = fetch(url).then(r => { if (!r.ok) throw new Error('missing'); return r.json(); }).catch(e => { delete got[url]; throw e; }));
  const index = () => json(`${R2}index.json`);
  const data = (I, name) => json(`${R2}${name}.json?d=${I.got}`);
  const day = d => C.fmtDate ? C.fmtDate(d) : d;
  const BY = { BIA: 'Board of Immigration Appeals', 'A.G.': 'Attorney General' };
  const who = b => BY[b] || b;
  const cite = id => { const [v, p] = id.replace('b', '').split('-'); return `${v} I&N Dec. ${p}`; };
  const href = (id, p) => `${ROOT}/${id}${p ? '?p=' + p : ''}`;
  const name = n => 'Matter of ' + n;
  const crumbs = (...x) => ['<a href="#/code">Statutes</a>', '<a href="#/code/agency">Agency decisions</a>', ...x].join('<span>/</span>');
  const credit = I => `<p class="attrib">Decisions: <a href="${HOME}" target="_blank" rel="noopener">U.S. Department of Justice, Executive Office for Immigration Review ↗</a> (public domain), as listed on ${esc(day(I.got))}. Later treatment comes only from the headnotes of later precedent decisions here. It doesn't show what a court of appeals or the Supreme Court did, so check before relying on a decision.</p>`;
  const fail = (head, tabs) => { app.innerHTML = `<div class="fade-in">${head(crumbs('<span>Immigration</span>'), 'Immigration decisions', '')}<section class="section">${tabs('bia')}<p>That page couldn't be loaded. The Department of Justice has <a href="${HOME}" target="_blank" rel="noopener">every precedent decision ↗</a>.</p></section></div>`; };

  const cap = s => s[0].toUpperCase() + s.slice(1);
  const later = (t, N) => t.map(([what, id]) => { const n = N[id] || [id, '', '']; return `<li>${esc(cap(what))} by <a href="${href(id)}"><i>${esc(name(n[0]))}</i>, ${esc(cite(id))}</a> (${esc(n[1])} ${esc(n[2])})</li>`; }).join('');
  const BAD = /^(overruled|superseded|vacated|reversed|withdrawn|receded|disapproved|abrogated)/;
  function row(r) {
    const [id, n, by, y, , url, notes, treat, cited, has] = r;
    const all = notes.join(' '), short = all.length > 420 ? all.slice(0, all.lastIndexOf(' ', 400)) + '…' : all;
    const chip = [...new Set(treat.map(t => t[0]))].map(t => `<span class="fr-chip ag-out ${BAD.test(t) ? 'win' : 'mixed'}">${esc(cap(t))}</span>`).join('');
    return `<li class="fr-row"><div class="fr-h"><b class="fr-num">${esc(cite(id))}</b><a href="${has ? href(id) : esc(url)}"${has ? '' : ' target="_blank" rel="noopener"'}>${esc(name(n))}${has ? '' : ' ↗'}</a>${chip}</div>
      <div class="fr-meta">${esc(who(by))} · ${esc(y)}${cited ? ` · cited by ${fmt(cited)} decision${cited === 1 ? '' : 's'} here` : ''}${has ? '' : ' · PDF at justice.gov'}</div>${short ? `<p class="ag-dig">${esc(short)}</p>` : ''}</li>`;
  }

  function viewList(head, tabs, params) {
    index().then(I => {
      const vols = I.vols.slice().sort((a, b) => b[0] - a[0]), q = (params.get('q') || '').trim();
      const v = +params.get('v') || (q ? 0 : vols[0][0]);
      app.innerHTML = `<div class="fade-in">${head(crumbs('<span>Immigration</span>'), 'Immigration decisions',
          `Find and read ${fmt(I.total)} precedent decisions of the Board of Immigration Appeals and the Attorney General, the rulings that bind immigration judges nationwide.`)}
        <section class="section fr-wrap">${tabs('bia')}
          <form class="code-tools fr-tools" id="bia-f"><select class="input" name="v" aria-label="Volume"><option value="">All volumes</option>${vols.map(x => `<option value="${x[0]}"${x[0] === v ? ' selected' : ''}>Volume ${x[0]} (${x[2] === x[3] ? x[2] : x[2] + '–' + x[3]})</option>`).join('')}</select>
            <input type="search" class="input" name="q" value="${esc(q)}" placeholder="A name, 27 I&amp;N Dec. 316, or headnote words" aria-label="Name, citation or headnote words"><button class="btn btn-ghost">Show</button></form>
          <p class="muted-line" id="bia-msg"></p><ul class="fr-list" id="bia-list"><li class="muted-line"><span class="spinner sm"></span> Loading…</li></ul>${credit(I)}</section></div>`;
      const f = document.getElementById('bia-f'), here = location.hash;
      const go = () => { const d = new FormData(f), u = new URLSearchParams(); ['v', 'q'].forEach(k => { const x = (d.get(k) || '').trim(); if (x) u.set(k, x); }); location.hash = ROOT + (u.toString() ? '?' + u : ''); };
      f.addEventListener('submit', e => { e.preventDefault(); go(); });
      f.v.addEventListener('change', go);
      const msg = document.getElementById('bia-msg'), el = document.getElementById('bia-list');
      const m = /(\d{1,2})\s*I\s*&\s*N\.?\s*Dec\.?\s*(\d{1,4})/i.exec(q);
      const want = m ? vols.filter(x => x[0] === +m[1]) : v ? vols.filter(x => x[0] === v) : vols;
      return Promise.all(want.map(x => data(I, 'v/' + x[0]))).then(L => {
        if (location.hash !== here) return;
        let rows = L.flat(), pin = '';
        if (m) {   // a pin cite falls inside the decision that starts at or before it
          const p = +m[2], at = rows.filter(r => +r[0].replace('b', '').split('-')[1] <= p), last = at.length && at[at.length - 1][0].replace('b', '');
          rows = at.filter(r => r[0].replace('b', '') === last);
          if (rows.length === 1 && rows[0][9]) { const st = +last.split('-')[1]; location.replace(href(rows[0][0], p > st ? p : '')); return; }
          pin = rows.length ? `The decision${rows.length === 1 ? '' : 's'} at ${m[1]} I&N Dec. ${m[2]}.` : '';
        } else if (q) {
          const w = q.toLowerCase().replace(/^(matter of|in re)\s+/, '').split(/\s+/).filter(Boolean);
          const score = r => { const n = r[1].toLowerCase(); return w.every(x => n.includes(x)) ? 2 : w.every(x => (n + ' ' + r[6].join(' ').toLowerCase()).includes(x)) ? 1 : 0; };
          rows = rows.map(r => [score(r), r]).filter(x => x[0]).sort((a, b) => b[0] - a[0] || b[1][3] - a[1][3]).map(x => x[1]);
        } else rows = rows.slice().reverse();
        msg.textContent = pin || (rows.length ? `${fmt(rows.length)} decision${rows.length === 1 ? '' : 's'}${q ? ' matching, names first' : v ? ` in volume ${v}, latest first` : ', latest first'}.` : 'Nothing matches. Try fewer words or another volume.');
        let n = 60;
        const draw = () => {
          el.innerHTML = rows.slice(0, n).map(row).join('') + (n < rows.length ? `<li><button class="btn btn-ghost" id="bia-more">Show ${fmt(Math.min(60, rows.length - n))} more</button></li>` : '');
          const b = document.getElementById('bia-more');
          if (b) b.addEventListener('click', () => { n += 60; draw(); });
        };
        draw();
      });
    }).catch(() => fail(head, tabs));
  }

  function target(t) {
    const x = t.slice(2), p = x.split('/').map(encodeURIComponent);
    return t[0] === 'n' ? href(x) : t[0] === 'u' ? '#/case/' + p.join('/') : t[0] === 'c' ? '#/code/' + p.join('/') : `#/code/cfr/${p[0]}/${p[1]}?s=${p[2]}`;
  }
  const say = ps => ps.map(p => typeof p === 'string' ? esc(p) : p[0] === 'i' ? `<i>${esc(p[1])}</i>` : `<a href="${esc(target(p[0]))}">${esc(p[1])}</a>`).join('');
  function body(items) {
    const out = []; let rows = [];
    const flush = () => { if (rows.length) out.push(`<div class="bia-sides">${rows.map(r => `<span>${esc(r[0])}</span><span>${esc(r[1])}</span>`).join('')}</div>`); rows = []; };
    for (const x of items) {
      if (x[0] === 'row') { rows.push(x[1]); continue; }
      flush();
      out.push(x[0] === 'h' ? `<p class="usc-b bia-h">${say(x[1])}</p>`
        : `<p class="usc-b${x[3] ? ' sr-d1' : ''}">${x[2] ? `<span class="bia-pg" id="p-${x[2]}" title="Text on printed page ${x[2]}">[${x[2]}]</span> ` : ''}${say(x[1])}</p>`);
    }
    flush();
    return out.join('');
  }
  function viewOne(id, params, head, tabs) {
    index().then(I => Promise.all([data(I, 'v/' + id.split('-')[0]), data(I, 'names')]).then(([V, N]) => {
      const at = V.findIndex(r => r[0] === id);
      if (at < 0) throw new Error('missing');
      const r = V[at], [, n, by, y, no, url, notes, treat, , has] = r, prev = V[at - 1], next = V[at + 1];
      return (has ? data(I, 'tx/' + id) : Promise.resolve({ p: [], f: [], cites: [], by: [], scan: 0 })).then(T => {
        const li = x => { const k = N[x] || [x, '', '']; return `<li><a href="${href(x)}"><b>${esc(cite(x))}</b> <span>${esc(name(k[0]))}</span></a><em>${esc(k[1])} ${esc(k[2])}</em></li>`; };
        const list = (label, ids) => ids.length ? `<details class="code-node"><summary><span class="h">${label}</span><em>${fmt(ids.length)}</em></summary><div class="code-kids"><ul class="code-leaves">${ids.map(li).join('')}</ul></div></details>` : '';
        app.innerHTML = `<div class="fade-in code-sec">${head(crumbs(`<a href="${ROOT}">Immigration</a>`, `<a href="${ROOT}?v=${id.split('-')[0]}">Volume ${esc(id.split('-')[0])}</a>`, `<span>${esc(cite(id))}</span>`),
            `<span class="code-cite">${esc(cite(id))} (${esc(by)} ${esc(y)})</span>${esc(name(n))}`, '')}
          <section class="section" style="padding-top:20px">
            <p class="muted-line"><span>${esc(who(by))} · ${esc(y)}${no ? ` · Interim Decision ${esc(no)}` : ''} · <a href="${esc(url)}" target="_blank" rel="noopener">Official PDF ↗</a></span></p>
            ${treat.length ? `<div class="bia-later"><b>Later treatment</b><ul>${later(treat, N)}</ul></div>` : ''}
            ${T.scan ? '<p class="muted-line"><span>This text was read by software from a scan of the printed page and has some misread letters. Quote from the official PDF.</span></p>' : ''}
            ${list('Decisions that cite this one', T.by.slice().reverse())}${list('Decisions this one cites', T.cites)}
            <div class="usc-text">${has ? body(T.p) : `${notes.map(x => `<p class="usc-b">${esc(x)}</p>`).join('')}<p class="usc-b"><a href="${esc(url)}" target="_blank" rel="noopener">Read the full decision at justice.gov ↗</a></p>`}
            ${T.f.length ? `<h2 class="cfr-sub">Footnotes</h2>${T.f.map(x => `<p class="usc-b sr-note">${say(x)}</p>`).join('')}` : ''}</div>
            <div class="code-pager">${prev ? `<a class="btn btn-ghost" href="${href(prev[0])}">← ${esc(cite(prev[0]))}</a>` : '<span></span>'}${next ? `<a class="btn btn-ghost" href="${href(next[0])}">${esc(cite(next[0]))} →</a>` : '<span></span>'}</div>
            ${credit(I)}</section></div>`;
        const p = +params.get('p');
        if (p) {
          const h = [...app.querySelectorAll('.bia-pg')].filter(x => +x.id.slice(2) <= p).pop();
          if (h) { const off = (document.querySelector('header') || {}).offsetHeight || 0; window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - off - 12); h.parentNode.classList.add('hit'); }
        }
      });
    })).catch(() => fail(head, tabs));
  }
  window.LexAgencyBIA = (seg, params, head, tabs) => {
    const id = (seg[3] || '').split('?')[0];
    if (id) viewOne(id, params, head, tabs); else viewList(head, tabs, params);
  };
})();
