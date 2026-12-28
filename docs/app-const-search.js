/* Search the state constitutions (#/code/constitutions?q=...&st=mi, called by app-code.js): the closest section of each state's
   constitution in its own words, or every matching section of one state. The research assistant uses inState() for a question
   that names a state. Index: scripts/build_const_search.py, searched by LexText.consts (app-search-text.js). */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt, hashFor } = C, PAGE = 10;
  const STATES = { al: 'Alabama', ak: 'Alaska', az: 'Arizona', ar: 'Arkansas', ca: 'California', co: 'Colorado', ct: 'Connecticut', de: 'Delaware', fl: 'Florida', ga: 'Georgia', hi: 'Hawaii', id: 'Idaho', il: 'Illinois', in: 'Indiana', ia: 'Iowa', ks: 'Kansas', ky: 'Kentucky', la: 'Louisiana', me: 'Maine', md: 'Maryland', ma: 'Massachusetts', mi: 'Michigan', mn: 'Minnesota', ms: 'Mississippi', mo: 'Missouri', mt: 'Montana', ne: 'Nebraska', nv: 'Nevada', nh: 'New Hampshire', nj: 'New Jersey', nm: 'New Mexico', ny: 'New York', nc: 'North Carolina', nd: 'North Dakota', oh: 'Ohio', ok: 'Oklahoma', or: 'Oregon', pa: 'Pennsylvania', ri: 'Rhode Island', sc: 'South Carolina', sd: 'South Dakota', tn: 'Tennessee', tx: 'Texas', ut: 'Utah', vt: 'Vermont', va: 'Virginia', wa: 'Washington', wv: 'West Virginia', wi: 'Wisconsin', wy: 'Wyoming' };
  const EXAMPLES = ['right to privacy', 'right to hunt and fish', 'clean and healthful environment', 'equal rights sex', 'victims of crime', 'recall of public officers'];
  // the constitutions' own words for what a reader may call something else: [the reader's words, words to look for as well, ...]
  const ALSO = [[/\b(?:guns?|firearms?|second amendment|weapons?)\b/i, 'bear arms'], [/\babortions?\b/i, 'reproductive freedom'], [/\b(?:marijuana|weed)\b/i, 'cannabis'], [/\bcannabis\b/i, 'marijuana'],
    [/\b(?:gay|same-sex) (?:marriages?|couples?)\b/i, 'marriage one man and one woman'], [/\bfree(?:dom of)? speech\b/i, 'speak write and publish'], [/\b(?:school funding|right to (?:an )?education|public schools?)\b/i, 'efficient system of public schools', 'uniform system of public schools', 'finance educational interests'],
    [/\b(?:religious freedom|freedom of religion|religion)\b/i, 'worship God conscience'], [/\bwarrant(?:s|less)?\b|\bpolice search/i, 'unreasonable searches and seizures'], [/\b(?:gerrymander\w*|redistricting)\b/i, 'legislative districts contiguous compact'],
    [/\b(?:eminent domain|takings?)\b/i, 'private property taken for public use just compensation'], [/\bright to die\b|\bassisted suicide\b/i, 'refuse medical treatment'], [/\b(?:women|gender|sex discrimination)\b/i, 'equality of rights sex'],
    [/\bdeath penalty\b|\bcapital punishment\b/i, 'cruel or unusual punishment death'], [/\bunions?\b/i, 'bargain collectively organize'], [/\bbail\b/i, 'bailable by sufficient sureties'], [/\bself-incrimination\b|\bsilent\b/i, 'evidence against himself']];
  // words that ask the question without saying what it is about
  const FRAME = /\b(?:states?|constitutions?|constitutional(?:ly)?|unconstitutional|provisions?|sections?|articles?|laws?|legal|illegal|supreme|courts?|protect(?:s|ed)?|guarantees?|guaranteed|allow(?:s|ed)?|ban(?:s|ned)?|says?|explicit(?:ly)?|express(?:ly)?|there|under|rights?|have|does|which|what|police)\b/gi;
  const topic = q => { const t = q.replace(FRAME, ' ').replace(/[^\w\s"'’-]/g, ' ').replace(/\s+/g, ' ').trim(); return /[a-z]{3}/i.test(t) ? t : q; };
  const also = q => { const x = ALSO.find(([re]) => re.test(q)); return x ? x.slice(1) : []; };
  const quoted = q => [...q.matchAll(/["“]([^"”]+)["”]/g)].map(m => m[1].toLowerCase().replace(/\s+/g, ' ').trim()).filter(Boolean);
  const href = r => `#/code/${r.st}cons/${encodeURIComponent(r.key)}`;
  const ready = () => C.loadScriptOnce('app-search-text.js').then(() => window.LexText.consts);

  /* {rows: sections best first, words}: one section is listed once, with its best piece. st: that state only; else the best of each state */
  async function find(q, st) {
    const X = await ready(), ph = quoted(q), main = topic(q.replace(/["“”]/g, ' ')), other = ph.length ? [] : also(q);
    const sets = await Promise.all([main, ...other].map(t => X.search(t, { st, each: ph.length ? 4 : 2 })));
    const by = new Map();
    sets.forEach((R, i) => { for (const r of R.list) {
      if (ph.length && !ph.every(p => `${r.head} ${r.text}`.toLowerCase().replace(/’/g, "'").includes(p.replace(/’/g, "'")))) continue;
      // every word of the search counts for more than a few of them; the constitutions' own phrase needs most of its words
      const n = R.words.length, need = i ? .7 : n > 3 ? .5 : n > 1 ? .6 : .99;
      if (r.cov < need) continue;
      const s = r.cov * r.cov * r.raw / Math.max(1, R.list[0].raw) * (i ? .9 : 1) * (1 + .12 * Math.log10(1 + r.n)), k = r.st + '/' + r.key, b = by.get(k);
      if (!b || s > b.s) by.set(k, { ...r, s, words: R.words });
    } });
    let rows = [...by.values()].sort((a, b) => b.s - a.s);
    if (!st) { const seen = new Set(); rows = rows.filter(r => !seen.has(r.st) && seen.add(r.st)); }
    return { rows, also: other.filter((_, i) => rows.some(r => r.words === sets[i + 1].words)) };
  }

  // the words of the search marked, in the part of the section that holds most of them
  function excerpt(r, max = 420) {
    const T = window.LexText, W = new Set(r.words), parts = r.text.split(/([\p{L}\p{N}’'-]+)/u), hit = parts.map((x, i) => i % 2 && T.tokenize(x).some(t => W.has(T.points.stem(t))));
    let a = 0, b = parts.length;
    if (r.text.length > max) {
      let best = -1;
      for (let i = 0; i < parts.length; i++) {
        let len = 0, j = i; const got = new Set();
        for (; j < parts.length && len + parts[j].length <= max; j++) { len += parts[j].length; if (hit[j]) got.add(T.points.stem(T.tokenize(parts[j])[0] || '')); }
        if (got.size > best) { best = got.size; a = i; b = j; }
        if (j >= parts.length) break;
      }
      // begin at a sentence when one starts shortly before
      for (let k = a; k > 0 && a - k < 24; k--) if (/[.;:]\s*$/.test(parts[k - 1])) { a = k; break; }
    }
    return (a ? '… ' : '') + parts.slice(a, b).map((x, i) => hit[a + i] ? `<mark>${esc(x)}</mark>` : esc(x)).join('') + (b < parts.length ? ' …' : '');
  }
  const cites = r => r.n ? ` · <a href="${esc(href(r))}?tab=decisions">${fmt(r.n)} decision${r.n === 1 ? '' : 's'} of its high court</a>` : '';
  const section = r => `<a class="sbs-t" href="${esc(href(r))}">${esc(r.label)}${r.head ? `. ${esc(r.head)}` : ''}</a><p class="sbs-p">${excerpt(r)}</p>`;

  // Bluebook rule 11: "Tex. Const. art. I, § 23", with the states' T10 abbreviations; states not listed here are written out
  const BB = { al: 'Ala.', az: 'Ariz.', ar: 'Ark.', ca: 'Cal.', co: 'Colo.', ct: 'Conn.', de: 'Del.', fl: 'Fla.', ga: 'Ga.', hi: 'Haw.', il: 'Ill.', in: 'Ind.', ks: 'Kan.', ky: 'Ky.', la: 'La.', me: 'Me.', md: 'Md.', ma: 'Mass.', mi: 'Mich.', mn: 'Minn.',
    ms: 'Miss.', mo: 'Mo.', mt: 'Mont.', ne: 'Neb.', nv: 'Nev.', nh: 'N.H.', nj: 'N.J.', nm: 'N.M.', ny: 'N.Y.', nc: 'N.C.', nd: 'N.D.', ok: 'Okla.', or: 'Or.', pa: 'Pa.', ri: 'R.I.', sc: 'S.C.', sd: 'S.D.', tn: 'Tenn.', tx: 'Tex.', vt: 'Vt.', va: 'Va.',
    wa: 'Wash.', wv: 'W. Va.', wi: 'Wis.', wy: 'Wyo.' };
  const part = label => label.replace(/\b(?:Art|Pt|Ch|Amend)\./g, x => x.toLowerCase()).replace(/^Preamble$/, 'pmbl.').replace(/^(Transition )?Schedule\b/, (x, a) => (a ? 'transition ' : '') + 'sched.');
  const cite = (st, label) => [`${BB[st] || STATES[st]} Const.`, part(label)];
  const string = L => { const c = L.map(r => cite(r.st, r.label));
    return { text: c.map(x => x.join(' ')).join('; ') + '.', html: c.map(x => `<span style="font-variant:small-caps">${esc(x[0])}</span> ${esc(x[1])}`).join('; ') + '.' }; };

  let tok = 0;
  function view(params, head) {
    const q = (params.get('q') || '').trim().slice(0, 300), st = STATES[params.get('st')] ? params.get('st') : '', my = ++tok, live = () => my === tok && app.querySelector('#cs-out');
    const H = o => hashFor('code/constitutions', { ...(q ? { q } : {}), ...(st ? { st } : {}), ...o });
    app.innerHTML = `<div class="fade-in">${head('<a href="#/code">Statutes</a><span>/</span><a href="#/code/states">State codes</a><span>/</span><span>State constitutions</span>', 'Search the state constitutions', 'Find what each state’s constitution says on a subject.')}
      <div class="section fap-page"><form class="fap-form cs-form" role="search"><input id="cs-q" class="input" type="search" maxlength="300" aria-label="Words to look for" placeholder="For example: ${esc(EXAMPLES[0])}" value="${esc(q)}">
        <select id="cs-st" class="input" aria-label="State"><option value="">All 50 states</option>${Object.entries(STATES).sort((a, b) => a[1].localeCompare(b[1])).map(([k, n]) => `<option value="${k}"${k === st ? ' selected' : ''}>${n}</option>`).join('')}</select><button class="btn btn-primary">Search</button></form>
      <div id="cs-out" class="sbs" aria-live="polite">${q ? '<p class="muted-line"><span class="spinner sm"></span> Searching…</p>' : `<div class="suggest fap-eg">${EXAMPLES.map(x => `<a class="chip" href="${esc(hashFor('code/constitutions', { q: x }))}">${esc(x)}</a>`).join('')}</div>`}</div>
      <p class="muted-line fap-note">Current constitutions, from the states’ official or public-domain texts. Put exact words in quotation marks. <span data-upd></span></p></div></div>`;
    document.title = 'State constitutions · Lex Constitutio';
    ready().then(X => X.ensure()).then(M => { const el = my === tok && app.querySelector('[data-upd]'); if (el) el.textContent = `Last updated ${C.fmtDate(M.generated)}.`; }).catch(() => {});
    const go = s => { const v = app.querySelector('#cs-q').value.replace(/\s+/g, ' ').trim(); if (v) location.hash = hashFor('code/constitutions', { q: v, ...(s ? { st: s } : {}) }); };
    app.querySelector('.cs-form').onsubmit = e => { e.preventDefault(); go(app.querySelector('#cs-st').value); };
    app.querySelector('#cs-st').onchange = e => go(e.target.value);
    if (!q) return;
    find(q, st).then(({ rows, also }) => {
      const out = live(); if (!out) return;
      const note = also.length ? ` Also looked for ${also.map(x => `<span class="sx-tc">${esc(x)}</span>`).join(', ')}.` : '';
      if (!rows.length) { out.innerHTML = `<p>${st ? `Nothing in the ${STATES[st]} constitution matches.` : 'No state constitution matches.'} Try fewer or plainer words${st ? `, or <a href="${esc(hashFor('code/constitutions', { q }))}">search every state</a>` : ''}.</p>`; return; }
      if (st) {
        out.innerHTML = `<p role="status"><b>${fmt(rows.length)} section${rows.length === 1 ? '' : 's'}</b> of the ${esc(STATES[st])} constitution, closest first.${note}</p><ol class="fap-list"></ol><p><button type="button" class="btn btn-ghost btn-sm">Show more</button></p>
          <p><a class="link-arrow" href="${esc(hashFor('code/constitutions', { q }))}">Every state on this →</a> <a class="link-arrow" href="${esc(hashFor('search', { type: 'stateop', q, st: STATES[st] }))}">${esc(STATES[st])} decisions →</a></p>`;
        const ol = out.querySelector('ol'), b = out.querySelector('button'); let n = 0;
        const more = () => { ol.insertAdjacentHTML('beforeend', rows.slice(n, n += PAGE).map(r => `<li>${section(r)}<div class="sbs-m">${cites(r).slice(3)}</div></li>`).join('')); b.hidden = n >= rows.length; };
        b.onclick = more; more();
        return;
      }
      const none = Object.keys(STATES).filter(k => !rows.some(r => r.st === k)).map(k => STATES[k]).sort(), az = [...rows].sort((a, b) => STATES[a.st].localeCompare(STATES[b.st]));
      out.innerHTML = `<p role="status"><b>${rows.length === 50 ? 'Every state constitution has' : `${rows.length} state constitution${rows.length === 1 ? ' has' : 's have'}`} a section that matches.</b>${note}</p>
        <div class="seg" role="group" aria-label="Order"><button type="button" class="on" aria-pressed="true">Closest first</button><button type="button" aria-pressed="false">By state</button></div> <button type="button" class="btn btn-ghost btn-sm" data-cite></button>
        <ol class="sbs-list lcf-auto"></ol>${none.length ? `<p class="sx-op-source sbs-none"><b>These words aren’t in</b> ${none.map(esc).join(', ')}.</p>` : ''}
        <p><button type="button" class="btn btn-ghost btn-sm" data-csv>Download as a spreadsheet (CSV)</button> <a class="link-arrow" href="${esc(hashFor('search', { type: 'stateop', by: 'state', q }))}">The leading decision of each state →</a></p>`;
      const draw = L => { out.querySelector('.sbs-list').innerHTML = L.map(r => `<li><div class="sbs-st"><h3>${esc(STATES[r.st])}</h3><a href="${esc(H({ st: r.st }))}">More in ${esc(STATES[r.st])}</a></div><div class="sbs-b">${section(r)}<div class="sbs-m">${cites(r).slice(3)}${r.label ? `<label class="cs-in"><input type="checkbox" value="${r.st}"${skip.has(r.st) ? '' : ' checked'}> In the citation</label>` : ''}</div></div></li>`).join(''); };
      // every section listed as one citation sentence for a footnote, less the ones the reader unticks
      const skip = new Set(), cb = out.querySelector('[data-cite]'), listed = () => az.filter(r => r.label && !skip.has(r.st));
      const say = () => { const n = listed().length; cb.textContent = `Copy as a string citation (${n})`; cb.disabled = !n; };
      out.querySelector('.sbs-list').onchange = e => { if (e.target.checked) skip.delete(e.target.value); else skip.add(e.target.value); say(); };
      cb.onclick = () => C.loadScriptOnce('app-bluebook.js').then(() => window.LexCite.copy(string(listed()))).then(ok => { cb.textContent = ok === false ? 'Copying was blocked' : 'Copied'; setTimeout(say, 1600); });
      say(); draw(rows);
      const B = out.querySelectorAll('.seg button');
      B.forEach((b, i) => { b.onclick = () => { B.forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); }); draw(i ? az : rows); }; });
      out.querySelector('[data-csv]').onclick = () => {
        const cell = x => `"${String(x == null ? '' : x).replace(/^([=+@-])/, "'$1").replace(/"/g, '""')}"`;
        const lines = [['State', 'Section', 'Heading', 'Text', 'Decisions of the state’s high court citing it', 'Link'], ...az.map(r => [STATES[r.st], r.label, r.head, r.text, r.n, location.origin + '/' + href(r)])].map(x => x.map(cell).join(','));
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' }));
        a.download = 'state-constitutions.csv'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      };
    }).catch(e => { const out = live(); if (out) out.innerHTML = `<p class="muted-line">The search could not run. ${esc(e.message)}</p>`; });
  }

  // the research assistant's box for a question that names a state: '' when no section fits well
  function inState(name, q) {
    const st = Object.keys(STATES).find(k => STATES[k] === name);
    if (!st) return Promise.resolve('');
    return find(q, st).then(({ rows }) => {
      const L = rows.filter(r => r.s >= .45 * rows[0].s).slice(0, 2);
      return !L.length ? '' : `<section class="ra-states" aria-label="State constitution"><h2>${esc(name)} constitution</h2><ol class="ra-list">${L.map(r => `<li class="ra-item"><div class="ra-body">
        <h3><a href="${esc(href(r))}">${esc(r.label)}${r.head ? `. ${esc(r.head)}` : ''}</a></h3><p class="ra-snip">${excerpt(r)}</p>${r.n ? `<div class="ra-k"><span>${cites(r).slice(3)}</span></div>` : ''}</div></li>`).join('')}</ol>
        <p><a class="link-arrow" href="${esc(hashFor('code/constitutions', { q: topic(q), st }))}">More of the ${esc(name)} constitution →</a> <a class="link-arrow" href="${esc(hashFor('code/constitutions', { q: topic(q) }))}">Every state’s constitution on this →</a></p></section>`;
    }).catch(() => '');
  }
  window.LexConst = { view, find, inState, STATES, BB, part, cite, string, _topic: topic };
})();
