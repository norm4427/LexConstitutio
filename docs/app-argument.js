/* Oral argument: the "Oral argument" tab on case pages (counts, the transcript turn by turn, search within it, cases
   named at argument) and the Term overview at #/arguments (the bench, each justice's distinctive words, advocates, and a
   search of everything said at argument that Term). Loaded on first use by app.js. Data: data/argstats-index.js,
   data/argstats/<term>.js, data/argstats-terms.js and the turn texts at TEXT_BASE<term>/<file stem>.js
   (scripts/build_argument_analysis.py, from the Court's official transcripts, October Term 2004 on).
   The owner decided on Dec 18 2026 that the site may use the transcript text (PLANS/duet-oral-argument.md). It is shown
   with credit to the Court and its reporting firm, and every turn links to its page in the official PDF. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, loadScriptOnce, fmtDate } = C;
  const SIDE = ['Petitioner', 'Respondent'];
  // Turn texts are large (about 100 KB an argument). They're built into docs/data/argtext/; if they move to the R2
  // mirror, set window.ARGTEXT_BASE (or this default) to the mirror's argtext/ folder, ending in a slash.
  const TEXT_BASE = () => window.ARGTEXT_BASE || 'data/argtext/';
  const loadText = key => key ? loadScriptOnce(`${TEXT_BASE()}${key}.js`).then(() => (window.ARGTEXT || {})[key] || null) : Promise.resolve(null);
  const CREDIT = 'Transcripts: Supreme Court of the United States, prepared by its official reporters (Heritage Reporting Corporation from October Term 2017, Alderson Reporting before)';

  // styles for this module only, added once
  if (!document.querySelector('link[data-arg-css]')) {
    const l = document.createElement('link');
    l.rel = 'stylesheet'; l.href = `styles-argument.css?v=${window.LC_VER || ''}`; l.dataset.argCss = '1';
    document.head.appendChild(l);
  }

  const cap = w => w.toLowerCase().replace(/(^|[\s'-])([a-z])/g, (m, a, b) => a + b.toUpperCase()).replace(/\bMc([a-z])/g, (m, a) => 'Mc' + a.toUpperCase());
  function who(k) {
    if (k.startsWith('CJ:')) return 'Chief Justice ' + cap(k.slice(3));
    if (k.startsWith('J:')) return 'Justice ' + cap(k.slice(2));
    return k.slice(2);
  }
  const isBench = k => k.startsWith('J:') || k.startsWith('CJ:');
  const pageUrl = (s, p) => `${s.f}#page=${p}`;
  const clock = hm => { if (!hm) return ''; const [h, m] = hm.split(':').map(Number); return `${(h % 12) || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'a.m.' : 'p.m.'}`; };
  const minutes = s => { if (!s.st || !s.en) return null; const t = x => +x.slice(0, 2) * 60 + +x.slice(3); const d = t(s.en) - t(s.st); return d > 0 && d < 400 ? d : null; };
  const pct = (a, b) => b ? Math.round(100 * a / b) : 0;
  const slug = s => String(s || '').replace(/^\s*(?:by|general|mr\.?|ms\.?|mrs\.?|miss|dr\.?|prof\.?|hon\.?)\s+/i, '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const rx = q => new RegExp(q.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+'), 'gi');
  const mark = (text, re) => { re.lastIndex = 0; let out = '', last = 0, m; while ((m = re.exec(text))) { if (!m[0]) { re.lastIndex++; continue; } out += esc(text.slice(last, m.index)) + '<mark>' + esc(m[0]) + '</mark>'; last = m.index + m[0].length; } return out + esc(text.slice(last)); };
  function snippet(text, re, width = 110) {
    re.lastIndex = 0; const m = re.exec(text); if (!m) return esc(text.slice(0, width * 2));
    const a = Math.max(0, m.index - width), b = Math.min(text.length, m.index + m[0].length + width);
    return (a ? '… ' : '') + mark(text.slice(a, b), re) + (b < text.length ? ' …' : '');
  }

  function loadCase(c) {
    return loadData('argstats-index', 'ARGSTATS_INDEX')
      .then(ix => (ix || []).includes(String(c.t)) ? loadScriptOnce(`data/argstats/${c.t}.js`).then(() => (window.ARGSTATS || {})[c.id] || null) : null);
  }

  /* ------------------------------------------------------------ case tab */
  function mountCase(el, c, pend) {
    const tr = c.tr || (pend && pend.tr);
    el.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Counting the argument…</p>';
    loadCase(c).then(V => {
      if (!el.isConnected) return;
      if (!V || !V.length) {
        el.innerHTML = `<p class="muted-line">The argument in this case hasn't been counted yet.${tr ? ` Read the <a href="${esc(tr)}" target="_blank" rel="noopener">official transcript ↗</a>.` : ''}</p>`;
        return;
      }
      el.innerHTML = V.map((s, i) => session(s, c, V.length > 1 ? i + 1 : 0)).join('') + note();
      el.querySelectorAll('.arg-session').forEach((box, i) => wire(box, V[i]));
    }).catch(() => { if (el.isConnected) el.innerHTML = '<p class="muted-line">The argument analysis could not be loaded.</p>'; });
  }

  // filter by speaker, then fill in the turn texts and search within them
  function wire(box, s) {
    const sel = box.querySelector('.arg-turn-filter'), q = box.querySelector('.arg-q'), info = box.querySelector('.arg-q-info');
    const lis = [...box.querySelectorAll('.arg-turns li')];
    let texts = null;
    const apply = () => {
      const v = sel.value, term = (q.value || '').trim(), re = term.length > 1 ? rx(term) : null;
      let n = 0;
      lis.forEach((li, i) => {
        const tx = texts && texts[i] || '', hit = !re || (re.lastIndex = 0, re.test(tx));
        li.hidden = (!!v && li.dataset.sp !== v) || !hit;
        if (texts) li.querySelector('.arg-tx').innerHTML = re && hit ? mark(tx, re) : esc(tx);
        if (!li.hidden) n++;
      });
      box.querySelectorAll('.arg-strip i').forEach((b, i) => b.classList.toggle('dim', (!!v && b.dataset.sp !== v) || (!!re && lis[i] && lis[i].hidden)));
      if (v || re) box.querySelector('.arg-turns-box').open = true;
      info.textContent = re ? `${n} turn${n === 1 ? '' : 's'} match` : '';
    };
    sel.addEventListener('change', apply);
    let tm; q.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(apply, 150); });
    loadText(s.x).then(T => {
      if (!T || !box.isConnected) { q.disabled = true; q.placeholder = 'Transcript text not available'; return; }
      texts = T;
      apply();
      box.querySelectorAll('.arg-first').forEach(d => { const i = +d.dataset.i; d.querySelector('q').textContent = T[i] || ''; });
    }).catch(() => { q.disabled = true; q.placeholder = 'Transcript text not available'; });
  }

  function session(s, c, n) {
    const min = minutes(s), bench = Object.entries(s.j);
    const bw = bench.reduce((a, [, r]) => a + r[0] + r[1], 0);
    const bq = bench.reduce((a, [, r]) => a + r[4] + r[5], 0);
    const bi = bench.reduce((a, [, r]) => a + r[6] + r[7], 0);
    const aw = s.a.reduce((a, x) => a + x[5], 0);
    const audio = +c.t >= 2010 && c.d ? `https://www.supremecourt.gov/oral_arguments/audio/${encodeURIComponent(c.t)}/${encodeURIComponent(c.d)}` : '';
    const head = `<h2>${n ? `Argument ${n}: ` : ''}${s.dt ? esc(fmtDate(s.dt)) : 'Oral argument'}</h2>
      <p class="arg-meta">${s.st ? `${esc(clock(s.st))} to ${esc(clock(s.en))}` : ''}${min ? ` · about ${min} minutes` : ''} · ${s.pg} transcript pages ·
        <a href="${esc(s.f)}" target="_blank" rel="noopener">Official transcript ↗</a>${audio ? ` · <a href="${esc(audio)}" target="_blank" rel="noopener">Audio at supremecourt.gov ↗</a>` : ''}</p>`;
    const tiles = `<div class="em-tiles">
      ${tile(fmt(bw), 'words from the bench', `${pct(bw, bw + aw)}% of all words spoken`)}
      ${tile(fmt(bq), 'question marks from the bench')}
      ${tile(fmt(bi), 'times a justice cut in', 'counsel’s turn ended mid-sentence')}
      ${s.lg ? tile(fmt(s.lg), s.lg === 1 ? 'laugh' : 'laughs', 'marked “(Laughter.)”') : ''}</div>`;

  const advLink = name => { const id = slug(name); return id ? `<a href="#/advocate/${esc(id)}">${esc(name)}</a>` : esc(name); };
  const segRows = s.a.map(a => { const nm = who(s.sp[a[0]]); return `<tr><td>${s.sp[a[0]].startsWith('A:') ? advLink(nm) : esc(nm)}</td><td>${a[1] >= 0 ? SIDE[a[1]] : '—'}</td><td>${a[2] === 'r' ? 'Rebuttal' : 'Argument'}</td>
      <td><a href="${esc(pageUrl(s, a[3]))}" target="_blank" rel="noopener">pp. ${a[3]}${a[4] !== a[3] ? '–' + a[4] : ''}</a></td><td>${fmt(a[5])}</td><td>${fmt(a[6])}</td></tr>`; }).join('');
    const segs = `<h3 class="arg-h">At the lectern</h3>
      <table class="st-table st-num arg-table"><thead><tr><th>Advocate</th><th>Side</th><th></th><th>Pages</th><th>Advocate’s words</th><th>Justices’ turns</th></tr></thead><tbody>${segRows}</tbody></table>`;

    const order = Object.keys(s.j).sort((a, b) => (s.j[b][0] + s.j[b][1]) - (s.j[a][0] + s.j[a][1]));
    const jkey = name => s.sp.find(k => isBench(k) && k.endsWith(':' + name)) || 'J:' + name;
    const benchRows = order.map(name => {
      const r = s.j[name], w = r[0] + r[1], lean = w ? Math.round(100 * r[0] / w) : 50;
      return `<tr><td>${esc(who(jkey(name)))}</td><td>${fmt(w)}</td><td>${fmt(r[2])} / ${fmt(r[3])}</td><td>${fmt(r[4])} / ${fmt(r[5])}</td><td>${fmt(r[6])} / ${fmt(r[7])}</td><td>${r.length > 8 ? fmt(r[8]) : '—'}</td>
        <td><span class="arg-lean" title="${lean}% of this justice’s words came during the petitioner’s side’s time"><i style="width:${lean}%"></i></span></td></tr>`;
    }).join('');
    const silent = s.sp.filter(k => isBench(k) && !s.j[k.split(':')[1]]);
    const benchT = `<h3 class="arg-h">The bench</h3>
      <table class="st-table st-num arg-table"><thead><tr><th>Justice</th><th>Words</th><th>Turns<br><small>pet. / resp.</small></th><th>Question marks<br><small>pet. / resp.</small></th><th>Cut-ins<br><small>pet. / resp.</small></th><th>Hypo&shy;theticals<br><small>turns saying suppose, imagine…</small></th><th>Share of words<br><small>during the petitioner’s side</small></th></tr></thead><tbody>${benchRows}</tbody></table>
      ${silent.length ? `<p class="muted-line">${silent.map(k => esc(who(k))).join(', ')} spoke only to call the case or thank counsel.</p>` : ''}
      <p class="muted-line">A side’s time includes amicus counsel supporting it. Studies of argument find that justices tend to direct more questions and words at the side they go on to vote against (Epstein, Landes &amp; Posner, J. Legal Analysis 2010); the site’s vote models use these counts.</p>`;

    // the first question each advocate faced
    const firsts = s.a.map((a, si) => {
      if (a[2] !== 'o') return '';
      const i = s.t.findIndex(t => t[1] === si && isBench(s.sp[t[0]]) && !(t[4] & 1));
      if (i < 0) return '';
      const t = s.t[i];
      return `<div class="arg-first" data-i="${i}"><b>${esc(who(s.sp[t[0]]))}</b> to ${esc(who(s.sp[a[0]]))} <a href="${esc(pageUrl(s, t[2]))}" target="_blank" rel="noopener">p. ${t[2]}</a><q></q></div>`;
    }).join('');
    const firstQ = firsts ? `<h3 class="arg-h">First questions</h3>${firsts}` : '';
    const named = s.cs && s.cs.length ? `<h3 class="arg-h">Cases named at argument</h3>
      <ul class="arg-cases">${s.cs.map(x => `<li>${esc(x[0])}${x[1] > 1 ? ` <span class="muted">×${x[1]}</span>` : ''} <a href="${esc(pageUrl(s, x[2]))}" target="_blank" rel="noopener">p. ${x[2]}</a></li>`).join('')}</ul>
      <p class="muted-line">Names as spoken (“Smith v. Jones”, “Smith versus Jones”), extracted automatically from the transcript; a name said in passing or garbled in transcription may be missing.</p>` : '';

    // turn strip and list
    const total = s.t.reduce((a, t) => a + Math.max(t[3], 1), 0) || 1;
    const strip = `<div class="arg-strip" aria-hidden="true">${s.t.map(t => {
      const k = s.sp[t[0]];
      return `<i class="${isBench(k) ? 'b' : t[1] >= 0 && s.a[t[1]][1] === 1 ? 'r' : 'p'}" data-sp="${t[0]}" style="width:${(100 * Math.max(t[3], 1) / total).toFixed(3)}%" title="${esc(who(k))}, p. ${t[2]}"></i>`;
    }).join('')}</div>
      <p class="arg-legend"><span class="p"></span>Petitioner’s side <span class="r"></span>Respondent’s side <span class="b"></span>Justices</p>`;
    const opts = s.sp.map((k, i) => [k, i]).sort((x, y) => isBench(y[0]) - isBench(x[0]) || who(x[0]).localeCompare(who(y[0])))
      .map(([k, i]) => `<option value="${i}">${esc(who(k))} (${s.t.filter(t => t[0] === i).length})</option>`).join('');
    const items = s.t.map(t => {
      const k = s.sp[t[0]], seg = t[1] >= 0 ? s.a[t[1]] : null;
      const during = seg ? ` · ${seg[2] === 'r' ? 'rebuttal of' : 'during'} ${esc(who(s.sp[seg[0]]))}` : '';
      return `<li data-sp="${t[0]}"${t[4] & 1 ? ' class="proc"' : ''}><div class="arg-turn-h"><a href="${esc(pageUrl(s, t[2]))}" target="_blank" rel="noopener">p. ${t[2]}</a> <b>${esc(who(k))}</b> · ${fmt(t[3])} word${t[3] === 1 ? '' : 's'}${t[4] & 2 ? ' · cut in' : ''}${during}</div><div class="arg-tx"></div></li>`;
    }).join('');
    const turns = `<h3 class="arg-h">Turn by turn</h3>${strip}
      <div class="arg-controls"><label class="arg-filter">Show turns by <select class="arg-turn-filter"><option value="">everyone (${s.t.length})</option>${opts}</select></label>
      <label class="arg-filter">Search the transcript <input type="search" class="arg-q" placeholder="a word or phrase"></label> <span class="arg-q-info muted"></span></div>
      <details class="arg-turns-box"><summary>The transcript: ${fmt(s.t.length)} turns, each linked to its page of the official PDF</summary><ol class="arg-turns">${items}</ol></details>`;
    return `<section class="arg-session">${head}${tiles}${segs}${benchT}${firstQ}${turns}${named}</section>`;
  }

  function tile(n, lab, sub) {
    return `<div class="em-tile"><b>${n}</b><span>${lab}</span>${sub ? `<small>${sub}</small>` : ''}</div>`;
  }

  function note() {
    return `<p class="attrib">${CREDIT}, as posted on supremecourt.gov. Turns are parsed and counted automatically; line numbers and page headers are omitted, and each turn links to the page of the official PDF where it starts, which is the authoritative text to cite. <a href="#/arguments">All Terms →</a></p>`;
  }

  /* ------------------------------------------------------------ #/arguments */
  function view(params) {
    const here = location.hash, still = () => location.hash === here;
    if (!window.ARGSTATS_TERMS) app.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('argstats-terms', 'ARGSTATS_TERMS').then(T => { if (still()) render(T, params); }).catch(() => {
      if (still()) app.innerHTML = `<div class="fade-in">${headHtml()}<section class="section"><p>The argument statistics aren’t available yet.</p></section></div>`;
    });
  }

  function headHtml(extra) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Oral argument</span></div>
      <h1>Oral argument</h1>
      <p>How much each justice spoke and asked at argument, Term by Term, the words each one used most, and the advocates who argued most often, with a search of everything said at argument. From the Court’s official transcripts, October Term 2004 on (earlier transcripts don’t name the justice speaking). Each case’s own breakdown and transcript is on its page, under Oral argument.</p>
      ${extra || ''}${C.scotusTabs ? C.scotusTabs('arguments') : ''}</div>`;
  }

  function render(T, params) {
    const terms = Object.keys(T).filter(k => /^\d{4}$/.test(k)).sort();
    if (!terms.length) { app.innerHTML = `<div class="fade-in">${headHtml()}<section class="section"><p>The argument statistics aren’t available yet.</p></section></div>`; return; }
    const term = terms.includes(params.get('term')) ? params.get('term') : terms[terms.length - 1];
    const R = T[term], n = R.n;
    const rows = Object.entries(R.j).filter(([, a]) => a[0] > 0)
      .sort((x, y) => y[1][5] - x[1][5] || (y[1][1] / Math.max(y[1][0], 1)) - (x[1][1] / Math.max(x[1][0], 1)));
    const benchWords = rows.reduce((a, [, r]) => a + r[1], 0);
    const per = (v, k) => k ? (v / k).toFixed(1) : '—';
    const table = `<table class="st-table st-num arg-table"><thead><tr><th>Justice</th><th>Spoke in</th><th>Words per argument<br><small>where the justice spoke</small></th><th>Turns per argument</th><th>Question marks per argument</th><th>Cut-ins per argument</th><th>Hypotheticals per argument</th><th>Share of the bench’s words</th></tr></thead><tbody>
      ${rows.map(([name, a]) => `<tr><td>${a[5] ? 'Chief Justice ' : 'Justice '}${esc(cap(name))}</td><td>${fmt(a[0])} of ${fmt(n)}</td><td>${fmt(Math.round(a[1] / Math.max(a[0], 1)))}</td><td>${per(a[2], a[0])}</td><td>${per(a[3], a[0])}</td><td>${per(a[4], a[0])}</td><td>${a.length > 6 ? per(a[6], a[0]) : '—'}</td>
        <td><span class="arg-lean solo" title="${pct(a[1], benchWords)}%"><i style="width:${pct(a[1], benchWords)}%"></i></span> ${pct(a[1], benchWords)}%</td></tr>`).join('')}</tbody></table>
      <p class="muted-line">“Spoke in” counts the arguments where the justice said something beyond calling the case or thanking counsel, so a justice who sat silently (or was recused, or joined the Court mid-Term) has a lower count. Per-argument figures are over the arguments the justice spoke in.</p>`;
    const kw = R.kw && Object.keys(R.kw).length ? `<h2 class="section-h">Words each justice used most, October Term ${esc(term)}</h2>
      <table class="st-table arg-table"><tbody>${rows.filter(([name]) => (R.kw[name] || []).length).map(([name, a]) => `<tr><td>${a[5] ? 'Chief Justice ' : 'Justice '}${esc(cap(name))}</td><td>${R.kw[name].map(w => `<a href="${C.hashFor('arguments', { term, q: w })}">${esc(w)}</a>`).join(', ')}</td></tr>`).join('')}</tbody></table>
      <p class="muted-line">Words a justice said much more often than the rest of the bench that Term (weighted log-odds; Monroe, Colaresi &amp; Quinn 2008), leaving out common words and calling the case. Click a word to see where it was said.</p>` : '';
    const search = `<h2 class="section-h">Search what was said at argument, October Term ${esc(term)}</h2>
      <form id="arg-search" class="arg-controls"><input type="search" id="arg-sq" placeholder="a word or phrase, e.g. original meaning" value="${esc(params.get('q') || '')}"> <label class="arg-filter">Spoken by <select id="arg-sw"><option value="">anyone</option><option value="bench">the justices</option><option value="adv">counsel</option>${rows.map(([name, a]) => `<option value="${esc(name)}">${a[5] ? 'Chief Justice ' : 'Justice '}${esc(cap(name))}</option>`).join('')}</select></label> <button type="submit">Search</button></form>
      <div id="arg-sr"></div>`;
    const advT = (list, withTerms) => `<table class="st-table st-num arg-table"><thead><tr><th>Advocate</th><th>Arguments</th>${withTerms ? '<th>Terms</th>' : ''}</tr></thead><tbody>
      ${list.map(r => `<tr><td><a href="#/advocate/${esc(slug(r[0]))}">${esc(r[0])}</a></td><td>${fmt(r[1])}</td>${withTerms ? `<td>${esc(r[2])}–${esc(r[3])}</td>` : ''}</tr>`).join('')}</tbody></table>`;
    const sel = `<label class="arg-filter">October Term <select id="arg-term">${terms.slice().reverse().map(t => `<option${t === term ? ' selected' : ''}>${t}</option>`).join('')}</select></label>`;
    app.innerHTML = `<div class="fade-in">${headHtml()}<section class="section">${sel}
      <div class="em-tiles">${tile(fmt(n), 'arguments counted')}${tile(fmt(Math.round(benchWords / Math.max(n, 1))), 'words from the bench per argument')}</div>
      ${search}
      <h2 class="section-h">The bench, October Term ${esc(term)}</h2>${table}${kw}
      <h2 class="section-h">Advocates who argued most, October Term ${esc(term)}</h2>${advT(R.adv, false)}
      ${T._adv && T._adv.length ? `<h2 class="section-h">Most arguments since 2004</h2>${advT(T._adv, true)}` : ''}
      <p class="muted-line" style="margin-top:8px"><a class="link-arrow" href="#/advocates">Browse all advocates →</a></p>
      <p class="attrib">${CREDIT}, as posted on supremecourt.gov. Counts are computed automatically; advocates are counted once per argument session and matched by the name printed in the transcript, so a name printed two ways counts twice.</p></section></div>`;
    document.getElementById('arg-term').addEventListener('change', e => { location.hash = C.hashFor('arguments', { term: e.target.value }); });
    const form = document.getElementById('arg-search');
    if (form) {
      form.addEventListener('submit', e => { e.preventDefault(); searchTerm(term, document.getElementById('arg-sq').value, document.getElementById('arg-sw').value, document.getElementById('arg-sr')); });
      if (params.get('q')) searchTerm(term, params.get('q'), '', document.getElementById('arg-sr'));
    }
  }

  /* search every argument of a Term: load the Term's sessions, then their texts a few at a time */
  async function searchTerm(term, q, by, out) {
    q = (q || '').trim();
    if (q.length < 2) { out.innerHTML = '<p class="muted-line">Type at least two letters.</p>'; return; }
    const re = rx(q), token = {}; out._tok = token;
    out.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Searching…</p>';
    try {
      await loadScriptOnce(`data/argstats/${term}.js`);
      const S = window.ARGSTATS || {}, names = new Map();
      try { (await loadData('scotus', 'SCOTUS')).cases.forEach(c => names.set(c.id, c.n)); } catch (e) { /* names are optional */ }
      const sessions = [], seen = new Set();
      Object.keys(S).filter(id => id.startsWith(term + '/')).forEach(id => S[id].forEach(s => { if (s.x && !seen.has(s.x)) { seen.add(s.x); sessions.push([id, s]); } }));
      const hits = []; let done = 0, i = 0;
      const want = k => !by || (by === 'bench' ? isBench(k) : by === 'adv' ? !isBench(k) : isBench(k) && k.split(':')[1] === by);
      const next = async () => {
        while (i < sessions.length && out._tok === token) {
          const [id, s] = sessions[i++];
          const T = await loadText(s.x).catch(() => null);
          done++;
          if (T) s.t.forEach((t, k) => { const tx = T[k] || ''; re.lastIndex = 0; if (!(t[4] & 1) && want(s.sp[t[0]]) && re.test(tx)) hits.push([id, s, t, tx]); });
          if (out._tok === token) out.innerHTML = `<p class="muted-line"><span class="spinner sm"></span> Searched ${done} of ${sessions.length} arguments…</p>`;
        }
      };
      await Promise.all([next(), next(), next(), next()]);
      if (out._tok !== token) return;
      if (!hits.length) { out.innerHTML = `<p class="muted-line">Nothing found in ${sessions.length} arguments.</p>`; return; }
      const byCase = new Map();
      hits.forEach(h => { if (!byCase.has(h[0])) byCase.set(h[0], []); byCase.get(h[0]).push(h); });
      const MAX = 300;
      let shown = 0;
      out.innerHTML = `<p class="muted-line">${fmt(hits.length)} turn${hits.length === 1 ? '' : 's'} in ${fmt(byCase.size)} case${byCase.size === 1 ? '' : 's'}${hits.length > MAX ? `; the first ${MAX} are shown` : ''}.</p>` +
        [...byCase].map(([id, hs]) => {
          if (shown >= MAX) return '';
          const li = hs.slice(0, MAX - shown).map(([, s, t, tx]) => `<li><a href="${esc(pageUrl(s, t[2]))}" target="_blank" rel="noopener">p. ${t[2]}</a> <b>${esc(who(s.sp[t[0]]))}</b>: ${snippet(tx, re)}</li>`);
          shown += li.length;
          return `<div class="arg-hit"><h3><a href="#/case/${esc(id)}?tab=argument">${esc(names.get(id) || 'No. ' + id.split('/')[1])}</a> <span class="muted">${hs.length}</span></h3><ul>${li.join('')}</ul></div>`;
        }).join('');
    } catch (e) {
      if (out._tok === token) out.innerHTML = '<p class="muted-line">The transcripts for this Term could not be loaded.</p>';
    }
  }

  window.LexArgument = { mountCase, view, _test: { session, render, who, clock, minutes, wire, searchTerm, snippet, rx, mark } };
})();
