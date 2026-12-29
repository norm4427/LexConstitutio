/* Brief checker, third pass (window.LexBriefMore; app-research.js loads it after app-briefcheck.js on #/check):
   1) quotations followed by a court of appeals cite, by the Constitution, by a statute, court rule or regulation, or by "Id.", compared with that source's text
      ("Id." is the authority cited last before the quotation);
   2) U.S. Code sections and regulations looked up: the heading when the section exists, a warning when it doesn't or when the
      Code lists it as repealed, omitted or renumbered;
      Sections of state codes and federal rules too, with the text the article writer reads (app-writer-sources.js);
   3) state supreme court cites, looked up with app-state-cites.js: name, year and good-law mark compared.
   Everything runs in the browser; the pasted text is not sent anywhere. Pure helpers are exported as _test. */
(function () {
  'use strict';
  if (window.LexBriefMore) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = s => String(s).replace(/\s+/g, ' ').trim();
  const T = () => window.LexBriefCheck._test, SRC = () => window.LexWriterSources;
  const cut = s => esc(s.length > 160 ? s.slice(0, 157) + '…' : s);

  /* ------------------------------------------------------------ what the text cites, in order */
  const FED = /\b(\d{1,4})\s+(F\.\s?App['’]x|F\.\s?(?:2d|3d|4th))(?:\s+(\d{1,5})\b(?:,\s*(\d{1,5})\b(?!\s+(?:U\.|S\.\s?Ct\.|F\.)))?|,?\s+at\s+(\d{1,5})\b)(?:\s*[–—-]\s*(\d{1,5})\b)?(?:\s*\(([^)]{3,40})\))?/g;
  const CONST = /\bU\.\s?S\.\s+Const\.\s+((?:art|amend)\.\s*[IVXL]+(?:,\s*§\s*\d+)?(?:,\s*cl\.\s*\d+)?|pmbl\.)/gi;
  const ID = /\b[Ii]d\.(?:\s+at\s+(\d{1,5})\b(?:\s*[–—-]\s*(\d{1,5})\b)?|\s+§+\s*([\w:-]+(?:\.\w+)*)((?:\(\w{1,5}\))*))?/g;
  // These references can interrupt a chain even though they do not supply a usable opinion.
  const BREAK = /\b(?:[Ss]upra\b|\d+\s+(?:S\.\s?Ct\.|L\.\s?Ed\.|F\.\s?Supp\.|(?:N\.?[EW]|S\.?[EW]|A|P|So)\.\s?(?:2d|3d)?\s*\d|(?:[A-Z][a-z]*\.\s*){1,4}L\.\s?Rev\.))|§/;
  /* Statutes, rules and regulations: each candidate is read by the article writer's parser (typed), so only a cite it knows counts.
     "§ 922(g)" on its own stands for the section of that number cited before it. */
  const SEC = "\\d+[A-Za-z]{0,3}(?:[-.:/–]\\d+[A-Za-z]{0,3})*(?:\\s?\\((?:\\d{1,3}|[a-zA-Z]{1,5})\\))*";
  const STATE = "(?:Ala|Alaska|Ariz|Ark|Cal|Colo|Conn|Del|D\\. ?C|Fla|Ga|Haw|Idaho|Ill|Ind|Iowa|Kan|Ky|La|Me|Md|Mass|Mich|Minn|Miss|Mo|Mont|Neb|Nev|N\\. ?H|N\\. ?J|N\\. ?M|N\\. ?Y|N\\. ?C|N\\. ?D|Ohio|Okla|Or|Pa|R\\. ?I|S\\. ?C|S\\. ?D|Tenn|Tex|Utah|Vt|W\\. ?Va|Va|Wash|Wis|Wyo)\\.?";
  const LAWS = [new RegExp(`\\b\\d{1,2}\\s+C\\.?\\s?F\\.?\\s?R\\.?\\s*(?:§+\\s*)?\\d+[a-z]?\\.${SEC}`, 'g'),
    new RegExp(`\\bFed\\.\\s?R\\.\\s?(?:(?:Civ|Crim|App)\\.\\s?P\\.|Evid\\.)\\s*${SEC}`, 'g'), new RegExp(`\\b\\d{1,3}\\s+(?:ILCS|Ill\\. Comp\\. Stat\\.)\\s+(?:Ann\\. )?${SEC}`, 'g'),
    new RegExp(`(?:\\b\\d{1,2}\\s+(?=Pa))?\\b${STATE}\\s?(?:[A-Z&][\\w.,&'’\\- ]{0,70}?)?(?:tit\\. ?[\\w-]+, ?|ch?\\. ?\\w+, ?)?(?:§+|\\bart\\.)\\s*${SEC}`, 'g'), new RegExp(`\\b(?:N\\.\\s?Y\\.\\s?)?C\\.?P\\.?L\\.?R\\.?\\s*(?:§+\\s*)?${SEC}`, 'g')];
  function lawCites(text, typed) {
    const out = [], by = new Map();
    for (const re of [T().USC_RX, ...LAWS]) for (const m of text.matchAll(re)) {
      if (out.some(c => m.index < c.end && c.at < m.index + m[0].length)) continue;
      const t = typed(norm(m[0]).replace(/§+\s*/, '§ ')); if (!t || !/^[sr]$/.test(t.x.k)) continue;
      out.push({ at: m.index, end: m.index + m[0].length, k: 'law', x: t.x, sub: t.pin, cite: norm(m[0]) });
    }
    out.sort((a, b) => a.at - b.at);
    const short = [];
    let i = 0;
    for (const m of text.matchAll(new RegExp(`§\\s*(${SEC})`, 'g'))) {
      // A bare section number shared by multiple titles does not identify a source.
      while (i < out.length && out[i].end <= m.index) {
        const c = out[i++], num = c.x.s.toLowerCase();
        by.set(num, by.has(num) && by.get(num)?.x.id !== c.x.id ? null : c);
      }
      if ((i < out.length && out[i].at <= m.index) || text[m.index - 1] === '§') continue;
      const num = m[1].replace(/\s?\(.*$/, '').replace(/–/g, '-').toLowerCase(), of = by.get(num);
      if (of) short.push({ at: m.index, end: m.index + m[0].length, k: 'law', x: of.x, sub: m[1].slice(m[1].search(/\s?\(|$/)).trim(), cite: norm(m[0]) });
    }
    return out.concat(short).sort((a, b) => a.at - b.at);
  }
  function cites(text, typed, I) {
    const out = T().usCites(text, I).concat(typed ? lawCites(text, typed) : []);
    for (const m of text.matchAll(FED)) {
      const pin = m[4] || m[5] ? +(m[4] || m[5]) : null;
      out.push({ at: m.index, end: m.index + m[0].length, k: 'fed', vol: m[1], rep: norm(m[2]), page: m[3] ? +m[3] : null,
        pin, lastPage: T().expandEnd(pin, m[6]), paren: m[7] || '', cite: norm(m[0]) });
    }
    for (const m of text.matchAll(CONST)) out.push({ at: m.index, end: m.index + m[0].length, k: 'const', prov: norm(m[1]), cite: norm(m[0]) });
    for (const m of text.matchAll(ID)) out.push({ at: m.index, end: m.index + m[0].length, k: 'id', pin: m[1] ? +m[1] : null,
      lastPage: T().expandEnd(+m[1], m[2]), section: m[3], sub: m[4] || '', cite: norm(m[0]) });
    out.sort((a, b) => a.at - b.at);
    // A short form needs a unique earlier authority. Do not carry an unresolved reference into the next Id.
    let last = null, end = 0;
    const full = new Map();
    for (const c of out) {
      if (c.k === 'id') {
        const next = last?.k === 'us' && I ? I.vol.get(last.vol)?.find(([p]) => p > last.page) : null;
        if (BREAK.test(text.slice(end, c.at)) || (c.section && (last?.k !== 'law' || last.x.s !== c.section))
            || (c.pin != null && last?.page != null && c.pin < last.page)
            || (next && (c.lastPage ?? c.pin) >= next[0])
            || (c.lastPage != null && c.lastPage < c.pin)
            || (c.pin == null && /^\s+at\b/.test(text.slice(c.end, c.end + 12)))) last = null;
        c.of = last;
      } else if (c.k === 'fed') {
        const key = c.vol + ' ' + c.rep.replace(/\s/g, '').replace(/’/g, "'");
        const pages = full.get(key) || new Map();
        if (c.page != null) { pages.set(c.page, c); full.set(key, pages); }
        else {
          const possible = [...pages.values()].filter(p => p.page <= c.pin);
          c.of = possible.length === 1 ? possible[0] : null;
        }
      }
      if (c.k !== 'id') last = 'of' in c ? c.of : c;
      if (c.k === 'us' && c.of && (c.pin < c.of.page || I?.vol.get(c.vol)?.some(([p]) => p > c.of.page && p <= c.pin))) last = null;
      end = c.end;
    }
    return out;
  }
  // each quotation and the cite that follows it within 250 characters, before the next quotation
  function quotes(text, C, unresolved) {
    const qs = [...text.matchAll(/[“"]([^“”"]{20,1500}?)[”"]/g)], out = [];
    qs.forEach((m, k) => {
      const end = m.index + m[0].length, stop = Math.min(end + 250, k + 1 < qs.length ? qs[k + 1].index : text.length);
      const c = C.find(x => x.at >= end && x.at < stop); if (!c || !T().fragments(m[1]).length) return;
      if (BREAK.test(text.slice(end, c.at))) return;
      const src = 'of' in c ? c.of : c;
      if (!src && unresolved) unresolved.push(c.cite);
      if (!src || c.k === 'us') return;   // U.S. Reports cites are checked in app-briefcheck.js
      out.push({ q: norm(m[1]), c, src, pin: c.pin, sig: T().signal(text, m.index, c.end) });
    });
    return out;
  }
  const CFR = /\b(\d{1,2})\s+C\.?\s?F\.?\s?R\.?\s*(?:§§?|pts?\.|parts?)?\s*(\d+[a-z]?(?:\.\d+[a-z]?(?:-\d+)*)?)/gi;
  function regs(text) { const m = new Map(); for (const x of text.matchAll(CFR)) { const k = x[1] + '/' + x[2]; const r = m.get(k) || { tt: x[1], s: x[2], n: 0 }; r.n++; m.set(k, r); } return [...m.values()]; }
  // the case name in front of a citation, and whether it is the decision's: one distinctive word in common, or initials
  const TN = (t, at) => { const f = window.LexTOA && LexTOA._test.nameBefore; return f ? f(t, at) : ''; };
  const COMMON = new Set(['state', 'people', 'commonwealth', 'city', 'county', 'board', 'town', 'village', 'department', 'dept', 'matter', 'parte', 'estate', 'united', 'states', 'company', 'corp', 'inc', 'the', 'and', 'school', 'district', 'commission', 'association', 'insurance']);
  function sameName(a, b) {
    const w = s => String(s).toLowerCase().replace(/['’]/g, '').match(/[a-z]{3,}/g) || [], B = w(b), A = w(a).filter(x => !COMMON.has(x));
    return !A.length || A.some(x => B.some(y => x === y || x.length > 3 && y.length > 3 && (y.startsWith(x.slice(0, 5)) || x.startsWith(y.slice(0, 5)))));
  }

  /* ------------------------------------------------------------ drawing */
  async function fedCase(src) {
    const p = T().parseLower({ cite: `${src.vol} ${src.rep} ${src.page} (${src.paren})`, shown: '' }); if (!p || !p.key) return null;
    const load = f => window.LexCore.loadScriptOnce(f).catch(() => null);
    await load('data/circuit-cites/' + p.key + '.js');
    const h = T().lookupLower(p, window.CIRCUIT_CITES || {});
    if (h && h.ambiguous) return { name: src.cite, ambiguous: true, href: '' };
    if (!h || !h.exact) return null;
    await load('data/circuit-index/' + h.fy + '.js');
    const e = ((window.CIRCUIT_IX || {})[h.fy] || [])[h.ei]; if (!e) return null;
    const id = `${h.fy.split('-')[0]}/${(e.d || '').slice(0, 4)}/${e.i}`;
    await load('https://opinions.lexconstitutio.com/circuit/op/' + id + '.js');
    const d = (window.OPINIONS || {})['c/' + e.i] || null;
    return { name: e.n, href: '#/circuit/' + id + '?tab=opinion', d, failed: !d };
  }
  async function usCase(src, I) {
    let e = src.page != null ? I.byCite.get(`${src.vol} U.S. ${src.page}`) : null;
    if (!e) return null;
    const ix = await window.LexCore.loadData('op-index', 'OPINION_INDEX').catch(() => null) || {}, id = e[0], file = id.replace('/', '_') + '.js';
    const f = (ix.ids || []).includes(id) ? 'data/op/' + file : (ix.r2 || []).includes(id) ? ix.base + file : '';
    if (f) await window.LexCore.loadScriptOnce(f).catch(() => null);
    const d = (window.OPINIONS || {})[id] || null;
    return { name: e[1], href: '#/case/' + id + '?tab=opinion', d, failed: !!f && !d };
  }
  /* a quotation from a statute, rule or regulation: the paragraphs stand as an opinion's do, each "paged" by its subsection, and once
     more in one piece for a quotation that runs over several */
  async function lawRow(x) {
    const L = await (x.src.x.k === 'r' ? SRC().regText : SRC().lawText)(x.src.x).catch(() => undefined), name = x.c.k === 'law' && !/^§/.test(x.c.cite) ? x.c.cite : SRC().title(x.src.x), href = SRC().href(x.src.x);
    if (!L || !L.t || !L.t.length) return { x, r: { status: L === undefined ? 'failed' : 'none' }, name, href };
    const d = { ops: [{ p: L.t.map((t, i) => [t, [[0, L.pins[i] || '']]]).concat([[L.t.join(' '), [[0, '']]]]) }] };
    let r = T().matchQuote(d, x.q);
    if (r.status !== 'found') { const bare = T().matchQuote(d, x.q.replace(/\((?:\d{1,3}|[a-z]{1,5}|[A-Z]{1,2})\)\s/g, '')); if (bare.status === 'found') r = bare; }
    const cited = (x.c.k === 'law' || x.c.k === 'id' ? x.c.sub : '').replace(/\s/g, ''), at = r.status === 'found' ? r.page || '' : '';
    // the words may stand in several subsections: only a cite to one that lacks them is off
    const has = () => L.t.some((t, i) => (L.pins[i] === null || (L.pins[i] || '').startsWith(cited) || cited.startsWith(L.pins[i] || '-')) && T().matchQuote({ ops: [{ p: [[t, []]] }] }, x.q).status === 'found');
    return { x, r: { status: r.status, of: r.of, found: r.found, law: 1, at, sub: at && cited && !has() ? cited : '' }, name, href, old: L.old };
  }
  async function quoteRows(Q, I) {
    const rows = [];
    for (const x of Q) {
      if (x.src.k === 'law') { rows.push(await lawRow(x)); continue; }
      if (x.src.k === 'const') {
        const t = SRC().typed('U.S. Const. ' + x.src.prov), ps = t ? await SRC().constText(t.x) : [];
        const r = ps.length ? T().matchQuote({ ops: [{ p: ps.map(p => [p]) }] }, x.q) : { status: 'none' };
        rows.push({ x, r, name: 'U.S. Const. ' + x.src.prov, href: t ? SRC().href(t.x) : '' }); continue;
      }
      const c = await (x.src.k === 'fed' ? fedCase(x.src) : usCase(x.src, I)).catch(() => null);
      if (!c || c.ambiguous) { rows.push({ x, r: { status: 'unresolved' }, name: x.src.cite, href: '' }); continue; }
      const r = c.d && c.d.ops && c.d.ops.length ? T().matchQuote(c.d, x.q, x.sig) : { status: c.failed ? 'failed' : 'none' };
      r.label = T().mislabeled(r, x.sig);
      // the page is compared only when the opinion is paged like the cite
      const paged = r.page && x.src.page != null && +r.page >= x.src.page && +r.page < x.src.page + 400;
      if (!paged) r.page = null;
      if (r.status === 'found' && paged && x.pin != null && !r.note && (+r.page < x.pin || +r.page > (x.c.lastPage ?? x.pin))) r.off = true;
      rows.push({ x, r, name: c.name, href: c.href });
    }
    return rows;
  }
  const say = ({ x, r }) => r.law && r.status === 'found' ? (r.sub ? `<b class="bc-warn">Found in subsection ${esc(r.at)}, but cited to ${esc(r.sub)}.</b>` : `Found${r.at ? ` in subsection ${esc(r.at)}` : ''}.`)
    : r.status === 'unresolved' ? 'Could not identify a single decision. Check this quotation in the source.'
    : r.status === 'found' ? (r.off ? `<b class="bc-warn">Found on page ${esc(r.page)}, but cited at ${x.pin}.</b>` : `Found${r.note ? ' in footnote ' + esc(r.note) : r.page ? ' on page ' + esc(r.page) : ''}${r.k && !r.label && T().partOf(r) ? `, in ${esc(T().partOf(r))}` : ''}.${r.label ? ` <b class="bc-warn">${esc(r.label)}</b>` : ''}`)
    : r.status === 'partial' ? `<b class="bc-warn">Only ${r.found} of ${r.of} parts match.</b> Check the wording between the ellipses or brackets.`
      : r.status === 'missing' ? '<b class="bc-bad-t">Not found there.</b> The wording may differ, or it may come from another source.' : r.status === 'failed' ? '<b class="bc-warn">Not checked: the opinion didn’t load.</b> Check the brief again.' : 'The text isn’t on this site, so check this one yourself.';

  async function mount(el, text, I, ctx) {
    await window.LexCore.loadScriptOnce('app-const-search.js').catch(() => null);
    await SRC().ready();
    if (!ctx.alive()) return;
    const typed = SRC().typed, C = cites(text, typed, I), unresolved = [], Q = quotes(text, C, unresolved), U = T().uscCites(text), R = regs(text);
    el.innerHTML = '<div id="bm-q"></div><div id="bm-st"></div><div id="bm-l"></div><div id="bm-r"></div>';
    const q = s => el.querySelector(s);
    if (unresolved.length) q('#bm-q').insertAdjacentHTML('beforebegin', `<h2 class="rc-h">Unresolved quotations</h2>
      <p class="muted-line">These short citations could not be tied to a single earlier source. Check the quotations by hand.</p>
      <ul class="mini-list rc-un bc-list">${unresolved.map(c => `<li>${esc(c)}</li>`).join('')}</ul>`);
    if (Q.length) {
      q('#bm-q').innerHTML = `<h2 class="rc-h">Quotations from other sources</h2><p class="muted-line">Checking ${Q.length}…</p>`;
      quoteRows(Q, I).then(rows => {
        if (!ctx.alive()) return;
        const bad = r => r.status === 'missing' || r.status === 'partial' || r.off || r.label || r.sub, n = rows.filter(x => bad(x.r)).length, unchecked = rows.filter(x => !['found', 'partial', 'missing'].includes(x.r.status)).length;
        q('#bm-q').innerHTML = `<h2 class="rc-h">Quotations from other sources</h2><p class="muted-line">Quotations followed by a court of appeals cite, the Constitution, a statute, rule or regulation, or “Id.” ${n ? `<b>${n}</b> ${n === 1 ? 'needs' : 'need'} a look.` : unchecked ? '' : 'No problems found.'} ${unchecked ? `${unchecked} could not be checked.` : ''}</p>
          <ul class="mini-list rc-un bc-list">${rows.map(w => `<li class="${bad(w.r) ? 'bc-bad' : ''}"><span class="t">“${cut(w.x.q)}”</span><div class="m">${w.href ? `<a href="${esc(w.href)}">${esc(w.name)}</a>` : esc(w.name)}${w.name === w.x.c.cite ? '' : ', ' + esc(w.x.c.k === 'id' ? 'cited as “' + w.x.c.cite + (/\.$/.test(w.x.c.cite) ? '”' : '.”') : w.x.c.cite + (/\.$/.test(w.x.c.cite) ? '' : '.'))}${w.name === w.x.c.cite ? '.' : ''} ${say(w)}</div></li>`).join('')}</ul>`;
      });
    }
    // state codes and federal rules: the heading, or a warning
    const LS = new Map();
    for (const c of C) if (c.k === 'law' && c.x.cl) { const e = LS.get(c.x.id) || { x: c.x, n: 0 }; e.n++; LS.set(c.x.id, e); }
    if (LS.size) Promise.all([...LS.values()].slice(0, 60).map(e => SRC().lawText(e.x).catch(() => undefined).then(h => [e, h]))).then(rows => {
      if (!ctx.alive()) return;
      const off = h => h === null || (h && h.st), bad = rows.filter(([, h]) => off(h)).length;
      q('#bm-l').innerHTML = `<h2 class="rc-h">State statutes and federal rules</h2><p class="muted-line">${bad ? `<b>${bad}</b> to check. ` : ''}Linked to the text on this site. Check the version in force on the date that matters.</p>
        <ul class="mini-list rc-un bc-list">${rows.map(([e, h]) => `<li class="${off(h) ? 'bc-bad' : ''}"><a class="t" href="${esc(SRC().href(e.x))}">${esc(SRC().title(e.x))}</a>${e.n > 1 ? ` <span class="m">×${e.n}</span>` : ''}
          <div class="m">${h === null ? '<b class="bc-warn">Not in the code on this site.</b> Check the number.' : h ? (h.st ? `<b class="bc-warn">Listed as ${esc(h.st)}.</b> ` : '') + (h.old ? `<b class="bc-warn">This site’s copy is from ${esc(h.old)}.</b> ` : '') + esc(h.h) : ''}</div></li>`).join('')}</ul>`;
    });
    // sections: the U.S. Code list app-briefcheck.js drew is redrawn with headings
    if (U.length) Promise.all(U.map((u, i) => i >= 80 ? [u, undefined] : SRC().uscHead({ tt: u.title, s: u.sec }).catch(() => undefined).then(h => [u, h]))).then(rows => {
      const box = document.getElementById('bc-usc'); if (!ctx.alive() || !box) return;
      const bad = rows.filter(([, h]) => h === null || (h && h.st)).length;
      box.innerHTML = `<h2 class="rc-h">U.S. Code sections</h2><p class="muted-line">${bad ? `<b>${bad}</b> to check. ` : ''}Linked to the code reader on this site. Check the version in force on the date that matters. ${U.length > 80 ? 'Only the first 80 sections were looked up.' : ''}</p>
        <ul class="mini-list rc-un bc-list">${rows.map(([u, h], i) => `<li class="${h === null || (h && h.st) ? 'bc-bad' : ''}"><a class="t" href="#/code/${esc(u.title)}/${esc(u.sec)}">${esc(u.title)} U.S.C. § ${esc(u.sec)}</a>${u.n > 1 ? ` <span class="m">×${u.n}</span>` : ''}
          <div class="m">${h === null ? `<b class="bc-warn">Section not found in this site’s copy of title ${esc(u.title)}.</b> Check the number.` : h ? (h.st ? `<b class="bc-warn">The Code lists this section as ${esc(h.st)}.</b> ` : '') + esc(h.h) : i >= 80 ? 'Not checked.' : 'Title did not load. Check this section in the source.'}</div></li>`).join('')}</ul>`;
    });
    if (R.length) Promise.all(R.slice(0, 60).map(r => SRC().cfrHead({ tt: r.tt, s: r.s, pt: /\./.test(r.s) ? 0 : 1 }).catch(() => null).then(h => [r, h]))).then(rows => {
      if (!ctx.alive()) return;
      const bad = rows.filter(([, h]) => !h).length;
      q('#bm-r').innerHTML = `<h2 class="rc-h">Regulations</h2><p class="muted-line">${bad ? `<b>${bad}</b> could not be confirmed. Check the number and the source.` : 'All checked references appear in this site’s copy of the Code of Federal Regulations.'} ${R.length > 60 ? 'Only the first 60 references are shown.' : ''}</p>
        <ul class="mini-list rc-un bc-list">${rows.map(([r, h]) => { const sec = /\./.test(r.s); return `<li class="${h ? '' : 'bc-bad'}"><a class="t" href="${esc(SRC().href({ k: 'r', tt: r.tt, s: r.s, pt: sec ? 0 : 1 }))}">${esc(r.tt)} C.F.R. ${sec ? '§' : 'pt.'} ${esc(r.s)}</a>${r.n > 1 ? ` <span class="m">×${r.n}</span>` : ''}<div class="m">${h ? esc(h.h) : '<b class="bc-warn">Reference missing or text unavailable.</b>'}</div></li>`; }).join('')}</ul>`;
    });
    window.LexCore.loadScriptOnce('app-state-cites.js').then(() => LexStateCites.lookup(text, 150)).then(async L => {
      const seen = new Map();          // a citation once; parallel citations of one decision together
      for (const [c, to] of L) {
        const k = to || c.file + c.key, name = TN(text, c.at), y = /\(\d{4}\),?\s*$/.test(text.slice(0, c.at)) ? null : /^[^();]{0,60}\((?:[^)]{0,30}?)(\d{4})\)/.exec(text.slice(c.end, c.end + 110));
        const x = seen.get(k) || { to, cites: new Set(), name: '', year: 0 };
        x.cites.add(c.text); x.name = x.name || name; x.year = x.year || (y ? +y[1] : 0);
        seen.set(k, x);
      }
      const rows = [...seen.values()].slice(0, 60);
      if (!rows.length) return;
      await Promise.all(rows.map(async r => { r.e = r.to ? await LexStateCites.decision(r.to).catch(() => null) : null; }));
      if (!ctx.alive()) return;
      const n = rows.filter(r => r.e).length, other = r => r.name && !sameName(r.name, r.e.n), late = r => r.year && Math.abs(+r.e.d.slice(0, 4) - r.year) > 1;
      const bad = r => r.e && (r.e.flag || other(r) || late(r)), nb = rows.filter(bad).length;
      q('#bm-st').innerHTML = `<h2 class="rc-h">State court cases</h2><p class="muted-line">${n} of ${rows.length} found among the state court decisions here.${nb ? ` <b>${nb}</b> need a look.` : ''} The site holds decisions on constitutional questions, so one it lacks may still be right.</p>
        <ul class="mini-list rc-un bc-list">${rows.map(r => `<li class="${bad(r) ? 'bc-bad' : ''}"><span class="t">${esc([...r.cites].join(', '))}</span><div class="m">${r.e ? `<a href="${esc(r.e.href)}">${esc(r.e.n)}</a> · ${esc(r.e.court)} · ${esc(r.e.d.slice(0, 4))}${other(r) ? ` <b class="bc-warn">Cited as ${esc(r.name)}.</b>` : ''}${late(r) ? ` <b class="bc-warn">Cited as ${r.year}.</b>` : ''}${r.e.flag ? ` <b class="bc-warn">${esc(r.e.label)}.</b> The decision’s page quotes the later court.` : ''}` : 'Not among the decisions on this site.'}</div></li>`).join('')}</ul>`;
    }).catch(() => {});
  }
  window.LexBriefMore = { mount, _test: { cites, quotes, regs, sameName, lawCites } };
})();
