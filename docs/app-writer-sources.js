/* Sources for the article writer beyond Supreme Court cases and articles (window.LexWriterSources; app-writer.js loads it).
   - typed(q): a citation typed in the research pane: "42 U.S.C. § 1983(b)", "29 C.F.R. § 1910.1", "U.S. Const. art. I, § 8, cl. 3",
     "14th Amendment, section 1", "First Amendment". Pure, tested in node (tests/article-writer.cjs).
   - find(q): what the pane adds to its own results: the section or part a typed cite names, with its heading (statute and
     regulation outlines on the statutes host) or its text (data/clause-text.js), and court of appeals decisions, clauses,
     regulations and library books from the site search (LexSmart.search).
   - KINDS, form(), read(): the fields of each kind, for "Add another source" and for the citation's own settings.
   Records are described in app-writer-cite.js. */
(function () {
  'use strict';
  if (window.LexWriterSources) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const HOST = 'https://statutes.lexconstitutio.com/';
  const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII'];
  const ORD = { first: 1, second: 2, third: 3, fourth: 4, fifth: 5, sixth: 6, seventh: 7, eighth: 8, ninth: 9, tenth: 10, eleventh: 11, twelfth: 12, thirteenth: 13, fourteenth: 14, fifteenth: 15, sixteenth: 16,
    seventeenth: 17, eighteenth: 18, nineteenth: 19, twentieth: 20, 'twenty-first': 21, 'twenty-second': 22, 'twenty-third': 23, 'twenty-fourth': 24, 'twenty-fifth': 25, 'twenty-sixth': 26, 'twenty-seventh': 27 };
  const num = s => { s = String(s || '').toLowerCase(); if (ORD[s]) return ORD[s]; const d = /^(\d{1,2})(?:st|nd|rd|th)?$/.exec(s); if (d) return +d[1]; const r = ROMAN.indexOf(s.toUpperCase()); return r > 0 ? r : 0; };

  const constLoc = (kind, n, s, c) => `${kind === 'am' ? 'amend.' : 'art.'} ${ROMAN[n]}${s ? `, § ${s}` : ''}${c ? `, cl. ${c}` : ''}`;
  const constant = (kind, n, s, c) => ({ k: 'u', id: `${kind}${n}${s ? 's' + s : ''}${c ? 'c' + c : ''}`, loc: constLoc(kind, n, s, c) });
  // "a1s8c3" -> the source of that clause
  function fromUnit(id) {
    if (id === 'pre') return { k: 'u', id: 'pre', loc: 'pmbl.' };
    const m = /^(am|a)(\d+)(?:s(\d+))?(?:c(\d+))?$/.exec(id || '');
    return m && ROMAN[+m[2]] ? constant(m[1], +m[2], m[3], m[4]) : null;
  }
  /* A state's constitution: "Tex. Const. art. I, § 23", "Kentucky Constitution § 26A" -> {k:'u', st, bb, id: 'tx/I-23', loc}.
     Section keys are those of the Code pages; Arkansas, Mississippi and Wyoming number their articles in figures. */
  const SC = () => window.LexConst || { STATES: {}, BB: {} };
  const FIGURES = /^(?:ar|ms|wy)$/;
  let stateRe = null;
  const stateName = q => {
    const { STATES, BB } = SC();
    if (!stateRe && STATES.tx) stateRe = Object.keys(STATES).map(st => [st, new RegExp(`^(?:the )?(?:${STATES[st]}|${(BB[st] || STATES[st]).replace(/\./g, '\\.?').replace(/ /g, '\\s?')})\\s*`, 'i')]).sort((a, b) => STATES[b[0]].length - STATES[a[0]].length);
    for (const [st, re] of stateRe || []) { const m = re.exec(q); if (m && /^(?:state )?const(?:itution|\.)?\b/i.test(q.slice(m[0].length))) return { st, rest: q.slice(m[0].length).replace(/^(?:state )?const(?:itution|\.)?[,.]?\s*/i, '') }; }
    return null;
  };
  const stateLaw = (st, key, loc) => ({ k: 'u', id: `${st}/${key}`, st, bb: SC().BB[st] || SC().STATES[st], loc });
  function stateTyped(q) {
    const s = stateName(q); if (!s) return null;
    let m = /^art(?:icle|\.)?\s*([ivxlc]+|\d{1,2})\b,?\s*(?:§+|s\.|sec(?:tion|\.)?)\s*([\d.]+(?:-?[a-z]\d*)?)$/i.exec(s.rest);
    if (m) {
      const n = /^\d/.test(m[1]) ? +m[1] : ROMAN.indexOf(m[1].toUpperCase()), r = ROMAN[n] || m[1].toUpperCase();
      return n === 0 ? null : { x: stateLaw(s.st, `${r}-${m[2].toLowerCase()}`, `art. ${FIGURES.test(s.st) && n > 0 ? n : r}, § ${m[2]}`), pin: '' };
    }
    m = s.st === 'ky' && /^(?:§+|sec(?:tion|\.)?)\s*(\d+[a-z]?)$/i.exec(s.rest);
    return m ? { x: stateLaw('ky', m[1].toUpperCase(), `§ ${m[1].toUpperCase()}`), pin: '' } : null;
  }
  function typed(q) {
    q = String(q || '').replace(/[\u2010-\u2015\u2212]/g, '-').replace(/\s+/g, ' ').trim();
    let m = /^(\d{1,2}a?)\s*U\.?\s?S\.?\s?C\.?(?:\s?A\.?)?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d+[a-z]{0,3}(?:-\d+[a-z]*)*)((?:\s?\(\w{1,6}\))*)$/i.exec(q);
    if (m) return { x: { k: 's', id: m[1].toLowerCase() + '/' + m[2], tt: m[1], s: m[2] }, pin: m[3].replace(/\s/g, '') };
    m = /^(\d{1,2})\s*C\.?\s?F\.?\s?R\.?\s*(?:(pts?\.?|parts?)\s*|§+\s*|sec(?:tion|\.)?\s*)?(\d+[a-z]?)(?:\.(\d[\da-z-]*(?:\.\d+)*))?((?:\s?\(\w{1,6}\))*)$/i.exec(q);
    if (m) {
      const part = !m[4], s = m[3] + (m[4] ? '.' + m[4] : '');
      return { x: Object.assign({ k: 'r', id: m[1] + '/' + s, tt: m[1], s }, part ? { pt: 1 } : {}), pin: part ? '' : m[5].replace(/\s/g, '') };
    }
    if (stateName(q)) return stateTyped(q);
    const c = q.replace(/^(?:the )?(?:U\.?\s?S\.?|United States|federal)?\s*Const(?:itution|\.)?,?\s*/i, '');
    if (/^(?:pmbl\.?|preamble)$/i.test(c)) return { x: fromUnit('pre'), pin: '' };
    const tail = '(?:,?\\s*(?:§+|s\\.?|sec(?:tion|\\.)?)\\s*(\\d{1,2}))?(?:,?\\s*(?:cl(?:ause|\\.)?)\\s*(\\d{1,2}))?$';
    m = new RegExp('^art(?:icle|\\.)?\\s*([ivx]+|\\d)\\b' + tail, 'i').exec(c);
    if (m && num(m[1]) >= 1 && num(m[1]) <= 7) return { x: constant('a', num(m[1]), m[2], m[3]), pin: '' };
    m = new RegExp('^am(?:end(?:ment|\\.)?|dt\\.?)\\s*([ivx]+|\\d{1,2})\\b' + tail, 'i').exec(c) || new RegExp('^(?:the )?([a-z-]+|\\d{1,2}(?:st|nd|rd|th))\\s*am(?:end(?:ment|\\.)?|dt\\.?)' + tail, 'i').exec(c);
    if (m && num(m[1]) >= 1 && num(m[1]) <= 27) return { x: constant('am', num(m[1]), m[2], m[3]), pin: '' };
    return null;
  }
  // "Article I, Section 8, Clause 3" (the site search's label of a clause) -> its source
  const fromLabel = t => { const h = typed(String(t || '').replace(/^Amendment (\w+)/, 'amend. $1')); return h && h.x.k === 'u' ? h.x : null; };

  /* ------------------------------------------------------------ data */
  const C = () => window.LexCore;
  const pend = {};
  function script(url, get) {
    const v = get(); if (v) return Promise.resolve(v);
    return pend[url] || (pend[url] = new Promise(res => {
      const s = document.createElement('script'); s.src = url + '?v=' + (window.LC_VER || '');
      s.onload = () => res(get() || null); s.onerror = () => { delete pend[url]; res(null); };
      document.head.appendChild(s);
    }));
  }
  // the heading of a U.S. Code section: {h: heading, st: 'repealed' and so on}; null when the title has no such section
  async function uscHead(x) {
    const T = await script(`${HOST}usc/data/t${x.tt.toLowerCase()}.js`, () => (window.USC_T || {})[x.tt.toLowerCase()]);
    if (!T) return undefined;
    let hit = null;
    (function walk(l) { for (const e of l || []) { if (hit) return; if (Array.isArray(e[3])) walk(e[3]); if (Array.isArray(e[4])) walk(e[4]); if (typeof e[1] === 'string' && !Array.isArray(e[3]) && String(e[0]).trim().toLowerCase() === x.s.toLowerCase()) hit = e; } })(T.tree);
    return hit ? { h: hit[1], st: hit[2] || '' } : null;
  }
  async function cfrHead(x) {
    const part = x.s.split('.')[0];
    const P = await script(`${HOST}cfr/part/${x.tt}/${part}.js`, () => (window.CFR_P || {})[`${x.tt}/${part}`]);
    if (!P) return null;
    if (x.pt) return { h: `Part ${part}: ${P.n || (P.s || []).length} sections` };
    const r = (P.s || []).find(e => e[0] === x.s);
    return r ? { h: String(r[1]).replace(/\.$/, '') } : null;
  }
  const units = () => C().loadData('clause-text', 'CLAUSE_TEXT').then(D => D.units || []).catch(() => []);
  // the words of a provision: one unit, or every unit it covers (a section with clauses)
  // a section of a state's constitution, from the text the Code pages show: {h: heading, t: [paragraphs]}; null when there is none
  async function stateSection(x) {
    const t = x.st + 'cons', key = x.id.split('/')[1].toLowerCase(), T = await script(`${HOST}usc/data/t${t}.js`, () => (window.USC_T || {})[t]);
    if (!T) return undefined;
    let hit = null;
    (function walk(l) { for (const e of l || []) { if (hit) return; if (Array.isArray(e[3])) walk(e[3]); else if (String(e[0]).toLowerCase() === key) hit = e; } })(T.tree);
    if (!hit) return null;
    const S = await script(`${HOST}usc/text/${t}/${hit[3]}.js`, () => (window.USC_S || {})[`${t}/${hit[3]}`]);
    return { h: hit[1], st: hit[2] || '', t: (((S || {})[hit[0]] || {}).b || []).map(b => new DOMParser().parseFromString(String(b[2]), 'text/html').body.textContent.replace(/[†‡]/g, '').replace(/\s+/g, ' ').trim()).filter(Boolean) };
  }
  async function constText(x) {
    if (x.st) return ((await stateSection(x)) || { t: [] }).t;
    const U = await units();
    return U.filter(u => u.id === x.id || u.alias === x.id || new RegExp('^' + x.id + '[sc]\\d').test(u.id)).map(u => u.text);
  }
  // a lower court's decision is a court of appeals one ("ca9/2013/872635") or a state one ("tx/1998/2453144")
  const isState = x => x.k === 'c' && !!x.ct && !/^ca(?:\d+|dc|fc)\//.test(x.id);
  const href = x => x.k === 'c' ? (x.ct ? isState(x) ? '#/state-court/' : '#/circuit/' : '#/case/') + x.id : x.k === 'a' ? '#/article/' + encodeURIComponent(x.id)
    : x.k === 's' ? '#/code/' + x.id : x.k === 'r' ? `#/code/cfr/${x.tt}/${x.s.split('.')[0]}${x.pt ? '' : '?s=' + encodeURIComponent(x.s)}`
      : x.k === 'u' ? x.st ? `#/code/${x.st}cons/${encodeURIComponent(x.id.split('/')[1])}` : '#/corner/constitution?c=' + x.id : x.k === 'b' && x.id && x.lib ? '#/library/book/' + x.id : x.k === 'w' && /^https?:\/\//i.test(x.url || '') ? x.url : '';
  const thisYear = () => new Date().getFullYear();

  // a circuit result of the site search -> a case source
  function circuitSource(h) {
    const [ct, cite, d] = String(h.meta || '').split(' · ');
    if (!/Cir\./.test(ct || '')) return null;
    const doc = /^Nos?\. /.test(cite || ''), x = { k: 'c', id: h.id, ct, name: window.LexCite ? LexCite.caseName(h.title, '', (d || '').slice(0, 4) >= '2010') : h.title, full: h.title, cite: doc ? '' : cite || '', docket: doc ? cite : '', date: d || '', year: (d || '').slice(0, 4) };
    return x;
  }
  /* A state decision ("tx/1998/2453144") as a source. */
  async function stateSource(to) {
    await C().loadScriptOnce('app-state-courts.js');
    const s = await window.LexStateCourts.cited(to).catch(() => null);
    if (!s) return null;
    const e = s.e, d = e.d || '', x = { k: 'c', id: to, ct: s.bb, name: window.LexCite ? LexCite.caseName(e.n, s.state) : e.n, full: e.n, cite: e.c || '', docket: e.no ? `No. ${e.no}` : '', date: d, year: d.slice(0, 4), short: '' };
    x.short = window.LexWriterCite.caseShort(x.name);
    if (s.pd || /^(?:19|20)\d\d[ -]\D/.test(e.c || '')) x.pd = 1; else if (e.c && !s.court) x.nc = 1;
    return x;
  }
  /* What later decisions did to a lower court's decision, in a few words; '' when nothing negative is known. */
  async function treatment(x) {
    if (x.k !== 'c' || !x.ct) return '';
    if (isState(x)) return C().loadScriptOnce('app-state-cites.js').then(() => LexStateCites.decision(x.id)).then(t => t && t.flag ? t.label : '').catch(() => '');
    const F = await C().loadData('ccit-flags', 'CCIT_FLAGS').catch(() => null), id = x.id.split('/').pop(), on = k => ((F && F[k]) || []).some(i => String(i) === id);
    return on('r') ? 'Reversed, vacated, overruled or abrogated' : on('rp') ? 'Reversed, vacated, overruled or abrogated in part, or on other grounds' : '';
  }
  const treated = async x => { const t = await treatment(x); return t ? `${t}, according to a later decision. Open the case to see which.` : ''; };
  /* inside(where, q): decisions whose text answers the search: where is 'circuit', 'state' (every state) or a state's name.
     -> { rows: [{x, meta, note, snip}], more: the same search on the search page } */
  async function inside(where, q) {
    await C().loadScriptOnce('app-state-survey.js');
    const by = where === 'circuit' ? 'circuit' : 'state', filters = by === 'circuit' ? { court: 'circuit' } : where === 'state' ? {} : { st: where };
    const R = await window.LexSurvey.leaders(by, filters, q, 6);
    const rows = await Promise.all(R.list.map(async h => {
      const x = by === 'circuit' ? circuitSource({ id: h.loc, title: h.title, meta: h.meta }) : await stateSource(h.loc);
      return x && { x, meta: '', snip: h.snip, note: await treated(x) };
    }));
    return { rows: rows.filter(Boolean), more: R.typed ? C().hashFor('search', { type: by === 'circuit' ? 'mention' : 'stateop', q: R.typed, ...filters }) : '' };
  }
  function bookSource(h) {
    const [au, y] = String(h.meta || '').split(' · ');
    const yr = /\d{4}/.exec(y || '');
    return { k: 'b', id: h.id, lib: 1, au: au ? au.split(/,\s+|\s+&\s+/).filter(Boolean) : [], t: h.title, y: yr ? yr[0] : '' };
  }
  /* find(q) -> [{x, meta, note, text, pin, top}]: top rows (a cite the reader typed) go first, the rest after the pane's own */
  async function find(q) {
    const out = [], t = typed(q);
    if (t) {
      const x = t.x, r = { x, pin: t.pin, top: true };
      if (x.k === 's') {
        const h = await uscHead(x);
        if (h === null) r.note = `Title ${x.tt} has no § ${x.s} on this site. Check the number.`;
        else if (h) { r.meta = h.h; if (h.st) r.note = `The Code lists this section as ${h.st}.`; }
      } else if (x.k === 'r') {
        x.y = thisYear();
        const h = await cfrHead(x);
        if (h) r.meta = h.h; else r.note = 'This regulation isn’t on the site. Check the number.';
      } else if (x.st) {
        const h = await stateSection(x);
        if (h === null) r.note = 'This section isn’t in the state’s constitution on this site. Check the number.';
        else if (h) { r.meta = h.h; r.text = h.t; if (h.st) r.note = `The constitution lists this section as ${h.st}.`; }
      } else {
        const ps = await constText(x);
        if (ps.length) r.text = ps; else if (x.id !== 'pre') return out;
      }
      out.push(r);
      return out;
    }
    // "Texas constitution right to bear arms": the closest sections of that state's constitution; "state constitutions privacy": the closest of any
    const sc = stateName(q), many = /\bstate const(?:itutions?|\.)\s*/i;
    if ((sc && sc.rest.length > 2) || many.test(q)) {
      const R = await window.LexConst.find(sc ? sc.rest : q.replace(many, ''), sc ? sc.st : '').catch(() => ({ rows: [] }));
      for (const r of R.rows.filter(r => r.label).slice(0, sc ? 5 : 8)) out.push({ x: stateLaw(r.st, r.key, window.LexConst.part(r.label)), meta: r.head, top: true, text: [r.text.replace(/[†‡]/g, "")] });
      if (out.length) return out;
    }
    // a state decision's cite: "661 S.W.2d 497"
    if (/^\d{1,4}[ -][A-Za-z].*[ -]\d{1,6}$/.test(q.trim()) && !/^\d+\s*(?:U\.?\s?S\.?|F\.?)\s*(?:\d|\w*Supp)/i.test(q.trim())) {
      const hits = await C().loadScriptOnce('app-state-cites.js').then(() => LexStateCites.find(q)).catch(() => []);
      for (const [, to] of hits.slice(0, 3)) { const x = await stateSource(to); if (x) out.push({ x, meta: '', top: true, note: await treated(x) }); }
      if (out.length) return out;
    }
    if (!window.LexSmart) return out;
    const S = await Promise.resolve(LexSmart.ensureIndex && LexSmart.ensureIndex()).then(() => LexSmart.search(q, {})).catch(() => null);
    const G = (S && S.groups) || {};
    for (const h of (G.clause || []).filter(h => h.score > 40).slice(0, 2)) { const x = fromLabel(h.meta); if (x) out.push({ x, meta: h.title, text: await constText(x) }); }
    for (const h of (G.circuit || []).filter(h => h.score > 25).slice(0, 8)) { const x = circuitSource(h); if (x) out.push({ x, meta: '', top: h.score > 80 }); }
    for (const h of (G.cfr || []).filter(h => h.score > 20).slice(0, 3)) { const m = /^#\/code\/cfr\/(\d+)\/([^?]+)/.exec(h.href || ''); if (m) out.push({ x: { k: 'r', id: `${m[1]}/${m[2]}`, tt: m[1], s: m[2], pt: 1, y: thisYear() }, meta: h.title.replace(/^.*?:\s*/, '') }); }
    for (const h of (G.work || []).filter(h => h.score > 20).slice(0, 3)) out.push({ x: bookSource(h), meta: '' });
    return out;
  }

  /* ------------------------------------------------------------ fields */
  const F = (n, label, o) => Object.assign({ n, label }, o || {});
  const KINDS = {
    b: { name: 'Book', f: [F('au', 'Author', { ph: 'Akhil Reed Amar', hint: 'Separate several with semicolons.' }), F('t', 'Title', { req: 1, ph: 'America’s Constitution: A Biography' }), F('vol', 'Volume', { sm: 1 }), F('ed', 'Edition or editor', { ph: '2d ed.', sm: 1 }), F('y', 'Year', { ph: '2005', sm: 1 })], pin: 'Page' },
    w: { name: 'Web page', f: [F('au', 'Author', { hint: 'Separate several with semicolons.' }), F('t', 'Page title', { req: 1 }), F('site', 'Site or newspaper', { ph: 'SCOTUSblog' }), F('d', 'Date on the page', { ph: 'Dec. 5, 2026', hint: 'Leave blank if it has none; the footnote then says when you read it.' }), F('url', 'Address', { req: 1, ph: 'https://' })], pin: '' },
    s: { name: 'Statute', f: [F('cite', 'Citation', { req: 1, ph: '42 U.S.C. § 1983' }), F('nm', 'Name of the act', { ph: 'Civil Rights Act of 1964', hint: 'Shown in the first citation only.' })], pin: 'Subsection' },
    r: { name: 'Regulation', f: [F('cite', 'Citation', { req: 1, ph: '29 C.F.R. § 1910.1' }), F('y', 'Edition year', { sm: 1 })], pin: 'Subsection' },
    u: { name: 'Constitution', f: [F('cite', 'Provision', { req: 1, ph: 'art. I, § 8, cl. 3' })], pin: '' },
    o: { name: 'Other', f: [F('full', 'Citation as it should read', { req: 1, area: 1, hint: 'Put *stars* around words to set them in italics.' }), F('short', 'Short form for later footnotes', { ph: 'H.R. Rep. No. 88-914', hint: 'Later footnotes read “short form, supra note 4”. Leave blank to repeat the citation in full.' })], pin: 'Page' }
  };
  const valueOf = (x, f) => f.n === 'au' ? (x.au || []).join('; ') : f.n === 'cite' ? (x.k === 's' ? `${x.tt} U.S.C. § ${x.s}` : x.k === 'r' ? `${x.tt} C.F.R. ${x.pt ? 'pt.' : '§'} ${x.s}` : x.st ? inFull(x) : x.loc || '') : x[f.n] || '';
  function fields(k, x) {
    return KINDS[k].f.map(f => `<label class="${f.sm ? 'sm' : ''}">${esc(f.label)}${f.area ? `<textarea name="s_${f.n}" rows="3"${f.req ? ' required' : ''}>${esc(x ? valueOf(x, f) : '')}</textarea>` : `<input name="s_${f.n}" value="${esc(x ? valueOf(x, f) : '')}" placeholder="${esc(f.ph || '')}"${f.req ? ' required' : ''} autocomplete="off">`}${f.hint ? `<small>${esc(f.hint)}</small>` : ''}</label>`).join('');
  }
  let seq = 0;
  // the record the form describes: {x, pin} or {err}
  function read(k, v) {
    const g = n => String(v['s_' + n] || '').trim();
    if (k === 's' || k === 'r' || k === 'u') {
      const t = typed(g('cite'));
      if (!t || t.x.k !== k) return { err: { s: 'Write the section as 42 U.S.C. § 1983.', r: 'Write the regulation as 29 C.F.R. § 1910.1.', u: 'Write the provision as art. I, § 8, cl. 3, or amend. XIV, § 1. For a state: Tex. Const. art. I, § 23.' }[k] };
      if (g('nm')) t.x.nm = g('nm');
      if (k === 'r') t.x.y = g('y') || thisYear();
      return t;
    }
    if (k === 'o') return g('full') ? { x: { k, id: 'o' + Date.now().toString(36) + seq++, full: g('full'), short: g('short') }, pin: '' } : { err: 'Type the citation.' };
    if (!g('t')) return { err: 'Give the title.' };
    const x = { k, id: k + Date.now().toString(36) + seq++, au: g('au').split(/\s*;\s*/).filter(Boolean), t: g('t') };
    if (k === 'b') Object.assign(x, { vol: g('vol'), ed: g('ed'), y: g('y') });
    else {
      if (!/^https?:\/\/\S+$/i.test(g('url'))) return { err: 'The address should start with https://.' };
      Object.assign(x, { site: g('site'), d: g('d'), url: g('url'), seen: new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }).replace(/^(January|February|August|September|October|November|December|March|April)/, m => ({ September: 'Sept.' }[m] || m.slice(0, 3) + '.')) });
    }
    return { x, pin: '' };
  }
  const inFull = x => x.k === 'u' ? `${x.bb || 'U.S.'} Const. ${x.loc}` : '';
  const LABEL = { c: 'Supreme Court', a: 'Article', s: 'U.S. Code', r: 'Regulation', u: 'Constitution', b: 'Book', w: 'Web page', o: 'Other source' };
  const kindName = x => x.k === 'u' && x.st ? 'State constitution' : x.k === 'c' && x.ct ? x.ct : LABEL[x.k] || 'Source';
  const title = x => x.k === 'c' ? x.full || x.name : x.k === 's' ? `${x.tt} U.S.C. § ${x.s}` : x.k === 'r' ? `${x.tt} C.F.R. ${x.pt ? 'pt.' : '§'} ${x.s}` : x.k === 'u' ? inFull(x) : x.k === 'o' ? x.short || x.full.replace(/\*/g, '') : x.t;
  window.LexWriterSources = { typed, fromUnit, fromLabel, find, constText, uscHead, cfrHead, href, KINDS, fields, read, kindName, title, circuitSource, stateSource, isState, treatment, inside };
})();
