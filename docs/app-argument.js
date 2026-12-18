/* Oral argument analysis: the "Oral argument" tab on case pages and the Term overview at #/arguments. Loaded on first
   use by app.js. Data: data/argstats-index.js, data/argstats/<term>.js, data/argstats-terms.js
   (scripts/build_argument_analysis.py, from the Court's official transcripts, October Term 2004 on).
   Only counts and page numbers are shown, never the transcript's words: the transcripts are prepared for the Court by a
   reporting firm and their reuse terms are unsettled (PLANS/duet-oral-argument.md). Each turn links to its page in the
   official PDF instead. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, loadScriptOnce, fmtDate } = C;
  const SIDE = ['Petitioner', 'Respondent'];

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
      el.querySelectorAll('.arg-turn-filter').forEach(sel => sel.addEventListener('change', () => {
        const box = sel.closest('.arg-session'), v = sel.value;
        box.querySelectorAll('.arg-turns li').forEach(li => { li.hidden = !!v && li.dataset.sp !== v; });
        box.querySelectorAll('.arg-strip i').forEach(b => b.classList.toggle('dim', !!v && b.dataset.sp !== v));
        if (v) box.querySelector('.arg-turns-box').open = true;
      }));
    }).catch(() => { if (el.isConnected) el.innerHTML = '<p class="muted-line">The argument analysis could not be loaded.</p>'; });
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

    const segRows = s.a.map(a => `<tr><td>${esc(who(s.sp[a[0]]))}</td><td>${a[1] >= 0 ? SIDE[a[1]] : '—'}</td><td>${a[2] === 'r' ? 'Rebuttal' : 'Argument'}</td>
      <td><a href="${esc(pageUrl(s, a[3]))}" target="_blank" rel="noopener">pp. ${a[3]}${a[4] !== a[3] ? '–' + a[4] : ''}</a></td><td>${fmt(a[5])}</td><td>${fmt(a[6])}</td></tr>`).join('');
    const segs = `<h3 class="arg-h">At the lectern</h3>
      <table class="st-table st-num arg-table"><thead><tr><th>Advocate</th><th>Side</th><th></th><th>Pages</th><th>Advocate’s words</th><th>Justices’ turns</th></tr></thead><tbody>${segRows}</tbody></table>`;

    const order = Object.keys(s.j).sort((a, b) => (s.j[b][0] + s.j[b][1]) - (s.j[a][0] + s.j[a][1]));
    const jkey = name => s.sp.find(k => isBench(k) && k.endsWith(':' + name)) || 'J:' + name;
    const benchRows = order.map(name => {
      const r = s.j[name], w = r[0] + r[1], lean = w ? Math.round(100 * r[0] / w) : 50;
      return `<tr><td>${esc(who(jkey(name)))}</td><td>${fmt(w)}</td><td>${fmt(r[2])} / ${fmt(r[3])}</td><td>${fmt(r[4])} / ${fmt(r[5])}</td><td>${fmt(r[6])} / ${fmt(r[7])}</td>
        <td><span class="arg-lean" title="${lean}% of this justice’s words came during the petitioner’s side’s time"><i style="width:${lean}%"></i></span></td></tr>`;
    }).join('');
    const silent = s.sp.filter(k => isBench(k) && !s.j[k.split(':')[1]]);
    const benchT = `<h3 class="arg-h">The bench</h3>
      <table class="st-table st-num arg-table"><thead><tr><th>Justice</th><th>Words</th><th>Turns<br><small>pet. / resp.</small></th><th>Question marks<br><small>pet. / resp.</small></th><th>Cut-ins<br><small>pet. / resp.</small></th><th>Share of words<br><small>during the petitioner’s side</small></th></tr></thead><tbody>${benchRows}</tbody></table>
      ${silent.length ? `<p class="muted-line">${silent.map(k => esc(who(k))).join(', ')} spoke only to call the case or thank counsel.</p>` : ''}
      <p class="muted-line">A side’s time includes amicus counsel supporting it. Studies of argument find that justices tend to direct more questions and words at the side they go on to vote against (Epstein, Landes &amp; Posner, J. Legal Analysis 2010); the site’s vote models use these counts.</p>`;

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
      return `<li data-sp="${t[0]}"${t[4] & 1 ? ' class="proc"' : ''}><a href="${esc(pageUrl(s, t[2]))}" target="_blank" rel="noopener">p. ${t[2]}</a> <b>${esc(who(k))}</b> · ${fmt(t[3])} word${t[3] === 1 ? '' : 's'}${t[4] & 2 ? ' · cut in' : ''}${during}</li>`;
    }).join('');
    const turns = `<h3 class="arg-h">Turn by turn</h3>${strip}
      <label class="arg-filter">Show turns by <select class="arg-turn-filter"><option value="">everyone (${s.t.length})</option>${opts}</select></label>
      <details class="arg-turns-box"><summary>${fmt(s.t.length)} turns, each linked to its page of the transcript</summary><ol class="arg-turns">${items}</ol></details>`;
    return `<section class="arg-session">${head}${tiles}${segs}${benchT}${turns}</section>`;
  }

  function tile(n, lab, sub) {
    return `<div class="em-tile"><b>${n}</b><span>${lab}</span>${sub ? `<small>${sub}</small>` : ''}</div>`;
  }

  function note() {
    return `<p class="attrib">Counted from the Court’s official transcript (prepared by its reporting firm) by the site’s own script: turns, words and question marks per speaker, and the page each turn starts on. The transcript’s words aren’t reproduced here; open the official PDF at any page to read them. <a href="#/arguments">All Terms →</a></p>`;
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
      <p>How much each justice spoke and asked at argument, Term by Term, and the advocates who argued most often. Counted from the Court’s official transcripts, October Term 2004 on (earlier transcripts don’t name the justice speaking). Each case’s own breakdown is on its page, under Oral argument.</p>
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
    const table = `<table class="st-table st-num arg-table"><thead><tr><th>Justice</th><th>Spoke in</th><th>Words per argument<br><small>where the justice spoke</small></th><th>Turns per argument</th><th>Question marks per argument</th><th>Cut-ins per argument</th><th>Share of the bench’s words</th></tr></thead><tbody>
      ${rows.map(([name, a]) => `<tr><td>${a[5] ? 'Chief Justice ' : 'Justice '}${esc(cap(name))}</td><td>${fmt(a[0])} of ${fmt(n)}</td><td>${fmt(Math.round(a[1] / Math.max(a[0], 1)))}</td><td>${per(a[2], a[0])}</td><td>${per(a[3], a[0])}</td><td>${per(a[4], a[0])}</td>
        <td><span class="arg-lean solo" title="${pct(a[1], benchWords)}%"><i style="width:${pct(a[1], benchWords)}%"></i></span> ${pct(a[1], benchWords)}%</td></tr>`).join('')}</tbody></table>
      <p class="muted-line">“Spoke in” counts the arguments where the justice said something beyond calling the case or thanking counsel, so a justice who sat silently (or was recused, or joined the Court mid-Term) has a lower count. Per-argument figures are over the arguments the justice spoke in.</p>`;
    const advT = (list, withTerms) => `<table class="st-table st-num arg-table"><thead><tr><th>Advocate</th><th>Arguments</th>${withTerms ? '<th>Terms</th>' : ''}</tr></thead><tbody>
      ${list.map(r => `<tr><td>${esc(r[0])}</td><td>${fmt(r[1])}</td>${withTerms ? `<td>${esc(r[2])}–${esc(r[3])}</td>` : ''}</tr>`).join('')}</tbody></table>`;
    const sel = `<label class="arg-filter">October Term <select id="arg-term">${terms.slice().reverse().map(t => `<option${t === term ? ' selected' : ''}>${t}</option>`).join('')}</select></label>`;
    app.innerHTML = `<div class="fade-in">${headHtml()}<section class="section">${sel}
      <div class="em-tiles">${tile(fmt(n), 'arguments counted')}${tile(fmt(Math.round(benchWords / Math.max(n, 1))), 'words from the bench per argument')}</div>
      <h2 class="section-h">The bench, October Term ${esc(term)}</h2>${table}
      <h2 class="section-h">Advocates who argued most, October Term ${esc(term)}</h2>${advT(R.adv, false)}
      ${T._adv && T._adv.length ? `<h2 class="section-h">Most arguments since 2004</h2>${advT(T._adv, true)}` : ''}
      <p class="attrib">Counted by the site’s own script from the official transcripts on supremecourt.gov; advocates are counted once per argument session and matched by the name printed in the transcript, so a name printed two ways counts twice. Transcript words aren’t reproduced.</p></section></div>`;
    document.getElementById('arg-term').addEventListener('change', e => { location.hash = C.hashFor('arguments', { term: e.target.value }); });
  }

  window.LexArgument = { mountCase, view, _test: { session, render, who, clock, minutes } };
})();
