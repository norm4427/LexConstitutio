/* State constitutions (PLANS/duet-illinois-constitution.md): a state's constitution, section by section, with the decisions of
   the state supreme court that cite each section. Illinois so far. Loaded on first visit to #/state-constitution by app.js.
     #/state-constitution                       the states (one so far: goes straight to it)
     #/state-constitution/<st>                  the current constitution, whole, with a count of citing decisions per section
     #/state-constitution/<st>/<year>/<a>.<s>   one section: its text and the decisions that cite it
     #/state-constitution/<st>/<year>           an earlier constitution (no text yet): the sections decisions cite
   Data (scripts/build_state_constitution.py): data/state-const/<st>-<year>.js (window.STATE_CONST), and once the state court
   index is built, data/state-const/<st>-cites.js (window.STATE_CONST_CITES: year -> "art.sec" -> [[id, date, name, cite]]). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, loadScriptOnce, fmtDate } = C;
  const STATES = { il: { name: 'Illinois', cur: '1970' } };
  const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX'];
  const SHOW = 40;   // decisions listed on a section page before "Show all"

  function loadCon(st, y) {
    const key = `${st}-${y}`;
    window.STATE_CONST = window.STATE_CONST || {};
    if (window.STATE_CONST[key]) return Promise.resolve(window.STATE_CONST[key]);
    return loadScriptOnce(`data/state-const/${key}.js`).then(() => window.STATE_CONST[key]);
  }
  // the decisions citing each section, or null when the state court index has not been built yet
  function loadCites(st) {
    window.STATE_CONST_CITES = window.STATE_CONST_CITES || {};
    if (window.STATE_CONST_CITES[st]) return Promise.resolve(window.STATE_CONST_CITES[st]);
    return loadScriptOnce(`data/state-const/${st}-cites.js`).then(() => window.STATE_CONST_CITES[st] || null).catch(() => null);
  }
  const unitHref = (st, y, id) => `#/state-constitution/${st}/${y}/${id}`;
  const caseHref = (st, r) => `#/state-court/${st}/${(r[1] || '').slice(0, 4)}/${r[0]}`;
  // "1.6" -> the key the decisions use ("art.sec"); sections such as Article I, Section 8.1 are cited as "1.8" by the word search
  const citeKey = id => id.split('.').slice(0, 2).join('.');
  const nCites = (CI, y, id) => (CI && CI[y] && CI[y][citeKey(id)] || []).length;
  // Bluebook rule 12.9.3 / T1: the constitution in force is cited without a year; an earlier one with "of <year>" and when it was superseded
  function bluebook(K, y, a, s) {
    const loc = a === 'pre' ? 'pmbl.' : a === 'ts' ? `sched., § ${s}` : `art. ${ROMAN[+a] || a}, § ${s}`;
    if (!K || y === K.year) return `${(K && K.bb) || 'Ill.'} Const. ${loc}`;
    const next = (K.cons || []).find(c => c[0] > y);
    return `${K.bb} Const. of ${y}, ${loc}${next ? ` (superseded ${next[0]})` : ''}`;
  }

  function head(crumbs, title, blurb) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span>${crumbs}</div><h1>${title}</h1>${blurb ? `<p>${blurb}</p>` : ''}</div>`;
  }
  const loading = () => { app.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading…</p></div>'; };
  const credit = K => `Text: <a href="${esc(K.home)}" target="_blank" rel="noopener">${esc(K.credit)}</a>, the official copy as amended (state constitutions are public law, free to reuse). Section titles are the bureau's. Decisions that cite a section are found by a word search of the opinions, not by an editor.`;

  /* #/state-constitution/<st>: the whole text */
  function viewText(st, params) {
    const S = STATES[st];
    if (!S) return viewNF();
    loading();
    Promise.all([loadCon(st, S.cur), loadCites(st)]).then(([K, CI]) => {
      if (!K) return viewNF();
      const q = (params.get('q') || '').trim().toLowerCase();
      const groups = [['pre', 'Preamble']].concat(K.arts.map(a => [String(a.n), `Article ${a.r} · ${a.t}`]), [['ts', 'Transition Schedule']]);
      const match = u => !q || [u.title, ...(u.p || [])].join(' ').toLowerCase().includes(q);
      const unit = u => {
        const n = nCites(CI, K.year, u.id);
        return `<div class="ac-unit sk-unit" id="sk-${esc(u.id.replace(/\./g, '-'))}"><h3><a href="${unitHref(st, K.year, u.id)}">${esc(u.a === 'pre' ? u.label : u.label.replace(/^Article [IVX]+, /, ''))}${u.title && u.a !== 'pre' ? ` · ${esc(u.title)}` : ''}</a>${n ? ` <a class="sk-n" href="${unitHref(st, K.year, u.id)}" title="Decisions of the Illinois Supreme Court that cite this section">${fmt(n)} decision${n === 1 ? '' : 's'}</a>` : ''}${/^Amendment/.test(u.src) ? ` <span class="sk-am" title="${esc(u.src)}">Amended ${esc((u.src.match(/\d{4}/) || [''])[0])}</span>` : ''}</h3>${u.p.map(p => `<p>${esc(p)}</p>`).join('')}</div>`;
      };
      K.units.forEach(u => { u.a = u.art; });
      const body = groups.map(([g, label]) => {
        const us = K.units.filter(u => u.art === g && match(u));
        return us.length ? `<section class="ac-group"><h2 id="sk-g-${g}">${esc(label)}</h2>${us.map(unit).join('')}</section>` : '';
      }).join('');
      const earlier = (K.cons || []).filter(c => c[0] !== K.year);
      const nEarlier = y => CI && CI[y] ? Object.values(CI[y]).reduce((t, v) => t + v.length, 0) : 0;
      const am = K.amend || [];
      app.innerHTML = `<div class="fade-in">${head('<a href="#/state-courts">State courts</a><span>/</span><span>' + esc(K.state) + ' Constitution</span>', esc(K.title),
        `${esc(K.adopted)}. The text in force today, with the amendments the voters have approved since 1970${CI ? ', and the decisions of the Illinois Supreme Court that cite each section' : ''}. <a href="#/state-court/${st}">${esc(K.state)} Supreme Court decisions →</a>`)}
        <div class="ac-layout sk-layout"><div>
          <div class="sk-tools"><form id="sk-form" class="cc-search"><input class="input" id="sk-q" type="search" value="${esc(params.get('q') || '')}" placeholder="Search the constitution…" aria-label="Search the constitution"></form>
            <nav class="sk-jump" aria-label="Articles"><a href="#sk-g-pre" data-jump>Preamble</a>${K.arts.map(a => `<a href="#sk-g-${a.n}" data-jump title="${esc(a.t)}">${a.r}</a>`).join('')}<a href="#sk-g-ts" data-jump>Schedule</a></nav></div>
          ${CI ? '' : `<p class="muted-line sk-note">The Illinois Supreme Court decisions that cite each section appear here once the state court data is built.</p>`}
          <div class="ac-text">${body || '<div class="empty"><h3>No section matches</h3><p>Try other words.</p></div>'}</div>
          <section class="sk-more">
            <h2>Amendments proposed since 1970</h2>
            <p class="muted-line">A proposed amendment passes with three-fifths of those voting on it or a majority of all those voting in the election. ${fmt(am.filter(r => r[2] === 'Approved').length)} of ${fmt(am.length)} passed.</p>
            <div class="sk-table-wrap"><table class="sk-table"><thead><tr><th>Year</th><th>Proposal</th><th>Result</th><th class="num">For</th><th class="num">Against</th></tr></thead><tbody>
              ${am.map(r => `<tr><td>${r[0]}</td><td>${esc(r[1])}</td><td class="${r[2] === 'Approved' ? 'sk-ok' : 'sk-no'}">${esc(r[2])}</td><td class="num">${fmt(r[4])}</td><td class="num">${fmt(r[5])}</td></tr>`).join('')}
            </tbody></table></div>
            <h2>Earlier constitutions</h2>
            <p class="muted-line">Illinois has had four constitutions. The text of the earlier three is not on this site yet${CI ? '; the decisions that cite their sections are' : ''}.</p>
            <ul class="cc-sclist">${earlier.map(c => `<li>${CI && nEarlier(c[0]) ? `<a href="#/state-constitution/${st}/${c[0]}">Constitution of ${c[0]}</a>` : `Constitution of ${c[0]}`} <span class="muted">· in force ${esc(fmtDate(c[1]))}${nEarlier(c[0]) ? ` · cited in ${fmt(nEarlier(c[0]))} decision${nEarlier(c[0]) === 1 ? '' : 's'}` : ''}</span></li>`).join('')}</ul>
            <p class="muted-line cc-src">${credit(K)}</p>
          </section>
        </div></div></div>`;
      document.getElementById('sk-form').addEventListener('submit', ev => { ev.preventDefault(); const v = document.getElementById('sk-q').value.trim(); location.hash = C.hashFor(`state-constitution/${st}`, { q: v || undefined }); });
      app.querySelectorAll('[data-jump]').forEach(a => a.addEventListener('click', ev => { ev.preventDefault(); const el = document.getElementById(a.getAttribute('href').slice(1)); if (el) el.scrollIntoView({ behavior: 'smooth' }); }));
      document.title = `${K.title} · Lex Constitutio`;
    }).catch(() => viewNF());
  }

  /* #/state-constitution/<st>/<year>/<id>: one section */
  function viewUnit(st, y, id, params) {
    const S = STATES[st];
    if (!S) return viewNF();
    loading();
    const hasText = y === S.cur;
    Promise.all([loadCon(st, S.cur), loadCites(st)]).then(([K, CI]) => {
      if (!K) return viewNF();
      const u = hasText ? K.units.find(x => x.id === id) : null;
      const m = /^(\d+)\.(\d+)$/.exec(id);
      if (hasText && !u) return viewNF();
      if (!hasText && (!m || !(K.cons || []).some(c => c[0] === y))) return viewNF();
      const a = u ? u.art : m[1], s = u ? u.sec : m[2];
      const rows = (CI && CI[y] && CI[y][citeKey(id)]) || [];
      const all = params.get('all') === '1';
      const label = u ? u.label : `Article ${ROMAN[+a] || a}, Section ${s}`;
      const cite = bluebook(K, y, a, s);
      const i = u ? K.units.indexOf(u) : -1, prev = i > 0 ? K.units[i - 1] : null, next = i >= 0 && i < K.units.length - 1 ? K.units[i + 1] : null;
      const nav = u => u ? `<a href="${unitHref(st, y, u.id)}">${esc(u.label.replace(/^Article ([IVX]+), Section/, 'Art. $1, §').replace(/^Transition Schedule, Section/, 'Schedule, §'))}</a>` : '<span></span>';
      const shown = all ? rows : rows.slice(0, SHOW);
      app.innerHTML = `<div class="fade-in"><div class="article"><div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/state-constitution/${st}">${esc(K.state)} Constitution</a>${y !== K.year ? `<span>/</span><span>Constitution of ${esc(y)}</span>` : ''}</div>
        <h1>${esc(label)}${u && u.title && u.art !== 'pre' ? `<span class="sk-title">${esc(u.title)}</span>` : ''}</h1>
        <div class="publine">${y === K.year ? esc(K.title) : `${esc(K.state)} Constitution of ${esc(y)}`} · <span class="sk-cite">${esc(cite)}</span> <button class="btn btn-sm sk-copy" type="button" data-copy="${esc(cite)}">Copy citation</button></div>
        ${u ? `<div class="ac-text sk-text">${u.p.map(p => `<p>${esc(p)}</p>`).join('')}</div>
          <p class="muted-line">${/^Amendment/.test(u.src) ? `${esc(u.src.replace(/\.$/, ''))}; the text above is the section as amended.` : 'Unchanged since the constitution was adopted in 1970.'} <a href="${esc(u.url)}" target="_blank" rel="noopener">Official copy ↗</a></p>
          <div class="sk-pn">${nav(prev)}${nav(next)}</div>`
        : `<p class="muted-line">The text of the ${esc(y)} constitution is not on this site yet. ${y < K.year ? `It was replaced by the constitution of ${esc((K.cons.find(c => c[0] > y) || [])[0] || '')}; ` : ''}the decisions below cite this section of it.</p>`}
        <h2 class="cc-h2">Decisions that cite this section</h2>
        ${CI ? (rows.length ? `<p class="muted-line">Constitutional decisions of the Illinois Supreme Court that name ${esc(cite.replace(/ \(superseded \d+\)$/, ''))}, newest first. Found by a word search of the opinions: a decision may mention the section without deciding a question under it. ${u && K.units.some(x => x.id !== u.id && citeKey(x.id) === citeKey(u.id)) ? `The word search reads "§ ${esc(s.split('.')[0])}.1" as § ${esc(s.split('.')[0])}, so decisions citing either section are listed on both. ` : ''}When an opinion does not say which constitution it means, the one in force on the decision date is assumed.</p>
          <ul class="cc-sclist">${shown.map(r => `<li><a href="${caseHref(st, r)}"><i>${esc(r[2])}</i></a> <span class="muted">${esc([r[3], fmtDate(r[1])].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>
          ${rows.length > shown.length ? `<p><a class="btn btn-sm" href="${C.hashFor(`state-constitution/${st}/${y}/${id}`, { all: '1' })}">Show all ${fmt(rows.length)}</a></p>` : ''}`
          : '<p class="muted-line">No decision in the state court index names this section.</p>')
        : '<p class="muted-line">The Illinois Supreme Court decisions that cite this section appear here once the state court data is built.</p>'}
        <p class="muted-line cc-src">${credit(K)}</p>
      </div></div></div>`;
      const b = app.querySelector('.sk-copy');
      if (b) b.addEventListener('click', () => { (navigator.clipboard ? navigator.clipboard.writeText(b.dataset.copy) : Promise.reject()).then(() => { b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy citation'; }, 1500); }).catch(() => {}); });
      document.title = `${cite} · Lex Constitutio`;
    }).catch(() => viewNF());
  }

  /* #/state-constitution/<st>/<year> for an earlier constitution: the sections decisions cite */
  function viewEarlier(st, y) {
    const S = STATES[st];
    if (!S) return viewNF();
    if (y === S.cur) { location.replace(`#/state-constitution/${st}`); return; }
    loading();
    Promise.all([loadCon(st, S.cur), loadCites(st)]).then(([K, CI]) => {
      if (!K || !(K.cons || []).some(c => c[0] === y)) return viewNF();
      const secs = Object.entries((CI && CI[y]) || {}).map(([k, v]) => [k.split('.').map(Number), k, v.length]).sort((p, q) => p[0][0] - q[0][0] || p[0][1] - q[0][1]);
      const c = K.cons.find(x => x[0] === y), nx = K.cons.find(x => x[0] > y);
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/state-constitution/${st}">${esc(K.state)} Constitution</a><span>/</span><span>Constitution of ${esc(y)}</span>`, `${esc(K.state)} Constitution of ${esc(y)}`,
        `In force from ${esc(fmtDate(c[1]))}${nx ? ` until the constitution of ${esc(nx[0])} replaced it` : ''}. Its text is not on this site yet; these are the sections that Illinois Supreme Court decisions cite, with the decisions.`)}
        <div class="wrap cc-body">${CI ? (secs.length ? `<ul class="cc-sclist">${secs.map(([n, k, cnt]) => `<li><a href="${unitHref(st, y, k)}">Article ${ROMAN[n[0]] || n[0]}, Section ${n[1]}</a> <span class="muted">· ${fmt(cnt)} decision${cnt === 1 ? '' : 's'}</span></li>`).join('')}</ul>` : '<p class="muted-line">No decision in the state court index cites a section of this constitution.</p>')
          : '<p class="muted-line">The decisions appear here once the state court data is built.</p>'}</div></div>`;
      document.title = `${K.state} Constitution of ${y} · Lex Constitutio`;
    }).catch(() => viewNF());
  }

  function viewNF() {
    app.innerHTML = `<div class="fade-in">${head('<a href="#/state-constitution/il">State constitutions</a>', 'Not found', 'This part of a state constitution is not on the site. <a href="#/state-constitution/il">Read the Illinois Constitution →</a>')}</div>`;
  }

  window.LexStateConst = {
    view(seg, params) {
      const st = seg[1] || Object.keys(STATES)[0];
      if (seg[3]) return viewUnit(st, seg[2], seg[3], params);
      if (seg[2]) return viewEarlier(st, seg[2]);
      return viewText(st, params);
    }
  };
})();
