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
  /* A state statute or a federal rule, read by the Code pages' own parser (app-code.js, once ready() has loaded it): "Cal. Penal Code
     § 187(a)" -> {k:'s', id: 'capen/187', st: 'ca', cl: 'Cal. Penal Code', at: '§', s: '187', y}, "Fed. R. Civ. P. 12(b)(6)" -> {.., rl: 1}.
     vol is a number before the code's name (18 Pa. Cons. Stat.), at the words between the name and the section. */
  function lawParts(cite) {
    let m = /^(\S+) M\.R\.S\. § (.+)$/.exec(cite);
    if (m) return { cl: 'Me. Stat.', at: `tit. ${m[1]}, §`, s: m[2] };
    if ((m = /^(\d+) Pa\.C\.S\. § (.+)$/.exec(cite))) return { vol: m[1], cl: 'Pa. Cons. Stat.', at: '§', s: m[2] };
    if ((m = /^(\d+) ILCS (.+)$/.exec(cite))) return { vol: m[1], cl: 'Ill. Comp. Stat.', at: '', s: m[2] };
    if ((m = /^KRS (.+)$/.exec(cite))) return { cl: 'Ky. Rev. Stat. Ann.', at: '§', s: m[1] };
    if ((m = /^N\.Y\. C\.P\.L\.R\. (?:§ )?(.+)$/.exec(cite))) return { cl: 'N.Y. C.P.L.R.', at: '', s: m[1] };
    m = /^(.+?),? ((?:(?:tit|ch)\. [^,]+, )?§|art\.) (.+)$/.exec(cite) || /^(Fed\. R\. Civ\. P\. Supp\. (?:Soc\. Sec\. )?R\.)() (.+)$/.exec(cite) || /^(Fed\. R\. .+?)()\s(\d.*)$/.exec(cite);
    return m ? { cl: m[1], at: m[2], s: m[3] } : null;
  }
  // the year of the code a state's copy is: its edition, or the date it is current to
  const lawYear = law => { const m = /\b(20\d\d(?:-\d\d)?),? edition/i.exec(law) || /revised to \w+ \d+, (20\d\d)/.exec(law) || /^(20\d\d)-/.exec(law); return m ? m[1] : (law.match(/\b20\d\d\b/g) || []).sort().pop() || String(thisYear()); };
  // other names courts use for a code, as the Code pages' parser writes them
  const ALIAS = [[/^Me\. Stat\. (?=tit)/, 'Me. Rev. Stat. Ann. '], [/^(?:Mass\. ?)?G\. ?L\. ?(?:Ann\. ?)?c(?:h)?\. ?/, 'Mass. Gen. Laws ch. '], [/^La\. Stat\. Ann\. /, 'La. Rev. Stat. Ann. '], [/^Kan\. Stat\. (?!Ann)/, 'Kan. Stat. Ann. '],
    [/^N\.J\. ?(?:Rev\. Stat\.|S\. ?A\.) (?:§ )?/, 'N.J. Stat. Ann. § '], [/^N\.M\. Stat\. (?!Ann)/, 'N.M. Stat. Ann. '], [/^Mo\. Ann\. Stat\. /, 'Mo. Rev. Stat. ']];
  function otherLaw(q) {
    const L = window.LexCode;
    for (const [re, to] of ALIAS) q = q.replace(re, to);
    if (!L || !L.cite || !/\d|supp.*r(?:ule|\.) ?[a-g]\b/i.test(q) || !/[a-z]{2}|R\.|C\./i.test(q)) return null;
    const m = /^#\/code\/([^/?]+)\/([^/?]+)(?:\/([^?]+))?/.exec(L.parseCite(q) || '');
    if (!m || /cons$/.test(m[1])) return null;
    const t = decodeURIComponent(m[1]), k = decodeURIComponent(m[2]), rl = /^(?:App|Civil|Evid|Crim)-/.test(k), p = lawParts(L.cite(t, k)), J = !rl && (window.USC_STATES || {})[t.slice(0, 2)];
    if (!p || (!rl && !J)) return null;
    return { x: Object.assign({ k: 's', id: `${t}/${k}` }, p, rl ? { rl: 1 } : { st: t.slice(0, 2), y: lawYear([J.through, J.law].filter(Boolean).join(' ')) }), pin: m[3] ? pinOf(decodeURIComponent(m[3])) : '' };
  }
  // a subsection's path as a pin: "a/1" -> "(a)(1)"; Minnesota's "s1/a" -> ", subd. 1(a)"
  const pinOf = p => { const m = /^s(\d+[a-z]?)(?:\/(.+))?$/.exec(p || ''); return m ? `, subd. ${m[1]}${pinOf(m[2])}` : p ? '(' + p.split('/').join(')(') + ')' : ''; };
  const ready = () => window.LexCore.loadScriptOnce('app-code.js').then(() => window.LexCode.ready()).catch(() => null);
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
    const law = otherLaw(q); if (law) return law;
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
    if (x.pt) return { h: `Part ${part}: ${(P.s || []).length} section${(P.s || []).length === 1 ? '' : 's'}` };
    const r = (P.s || []).find(e => e[0] === x.s);
    return r ? { h: String(r[1]).replace(/\.$/, '') } : null;
  }
  /* The subsection of each paragraph of a regulation, read from the labels at its start, which follow one order, (a)(1)(i)(A)(1)(i).
     A label takes the place it can only have; one that could stand at two levels ("(i)" after "(h)(1)") gets null, and so does what
     follows until the next plain letter. -> [[text without its labels, pin]]; pin '' where the section has no labels yet */
  const RN = 'i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx xxi xxii xxiii xxiv xxv xxvi xxvii xxviii xxix xxx'.split(' ');
  const AZ = [...'abcdefghijklmnopqrstuvwxyz'], AA = AZ.concat(AZ.map(c => c + c));
  const RANK = [l => AA.indexOf(l), l => /^\d+$/.test(l) ? l - 1 : -1, l => RN.indexOf(l), l => AA.map(c => c.toUpperCase()).indexOf(l), l => /^\d+$/.test(l) ? l - 1 : -1, l => RN.indexOf(l)];
  function regPins(ps) {
    let path = [], lost = false, seen = false;
    const place = (l, upto) => {
      if (lost) {
        if (!/^[a-hj-uwyz]$/.test(l) || (path[0] && RANK[0](l) <= RANK[0](path[0]))) return;
        lost = false; path = [l]; return;
      }
      const at = RANK.map((r, i) => r(l) >= 0 && (i < path.length ? r(l) === r(path[i]) + 1 : i === path.length && r(l) === 0) ? i : -1).filter(i => i >= 0);
      if (at.length === 1) path = [...path.slice(0, at[0]), upto || l]; else { lost = true; path = path.slice(0, 1); }
    };
    return ps.map(p => {
      let t = p, m, any = false, range = false;
      while ((m = /^\((\w{1,6})\)(?:\s*(?:[-–]|through|and)\s*\((\w{1,6})\))?\s*/.exec(t))) {
        any = seen = true; range = !!m[2]; place(m[1], m[2]); t = t.slice(m[0].length);
        const h = /^[A-Z][^.()]{2,90}(?:\.|—)\s*(?=\((?:1|i|A)\)\s)/.exec(t);      // "(a) Coverage. (1) The ..."
        if (h) t = t.slice(h[0].length);
      }
      return [t, lost || range || (seen && !any) ? null : path.length ? `(${path.join(')(')})` : ''];
    });
  }
  // the text of a regulation's section, as lawText gives a statute's
  async function regText(x) {
    const part = x.s.split('.')[0], h = await cfrHead(x);
    if (!h || x.pt) return h;
    const P = window.CFR_P[`${x.tt}/${part}`], i = P.s.find(e => e[0] === x.s)[2];
    const X = await script(`${HOST}cfr/text/${x.tt}/${part}.${i}.js`, () => (window.CFR_X || {})[`${x.tt}/${part}/${i}`]) || [];
    const is = b => b[0] === 'h' && (/^§+\s*(\d+[a-z]?\.[\w.-]*\w)/.exec(b[1]) || [])[1], from = X.findIndex(b => is(b) === x.s), ps = [];
    for (let j = from + 1; from >= 0 && j < X.length; j++) {
      if (X[j][0] === 'h') { if (is(X[j]) || /^(?:Appendix|Subpart|Part|Subchapter|Supplement|Background|Note|Editorial|Effective|Authority|Source)\b/i.test(X[j][1])) break; continue; }
      const t = X[j][0] === 'p' && typeof X[j][1] === 'string' ? X[j][1].replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim() : '';
      if (/^Appendix\b.{0,30}\bto §/.test(t)) break;
      if (/[a-z]{2}/i.test(t) && !/^Link to an? /.test(t) && !/^\[(?:\d+ FR |[^\]]*\d+ FR \d)|^\((?:Approved by the Office|Sec(?:s?\.|tions?)|Title [IVXL]+, Pub|Information collection|\d+ U\.S\.C)/.test(t)) ps.push(t);
    }
    const r = regPins(ps).filter(p => !/^\[Reserved\]/i.test(p[0]));
    return { h: h.h, t: r.map(p => p[0]), pins: r.map(p => p[1]) };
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
  /* The text of a statute or rule: {h, st, more, t: [paragraphs], pins: [the subsection of each]}. Subsection numbers, the headings run
     into the text and the editors' marks are left out of the paragraphs, so that they can be quoted. null: no such section */
  const words = html => {
    const d = new DOMParser().parseFromString(String(html), 'text/html').body;
    d.querySelectorAll('.usc-num,.usc-sh,.usc-fn').forEach(e => e.remove());
    return d.textContent.replace(/\s+/g, ' ').replace(/\s*\[(?:PL|RR|IB|P&SL) \d{4}[^\]]*\]\.?/g, '').trim();
  };
  /* Which blocks' subsection paths can be a pin: a number printed twice in the section (closing words
     that go with a subsection have its path and no number), one whose last part isn't the number printed at
     the block (and all beneath either), or one after a number the code's reader missed ("(b–1) (1) ...") may be another subsection's. */
  function surePaths(bs) {
    const n = {}, bad = new Set(), out = [];
    for (const b of bs) if (b[1] && /usc-num/.test(b[2])) n[b[1]] = (n[b[1]] || 0) + 1;
    let lost = false;
    for (const b of bs) {
      const p = b[1] || '', nums = [...String(b[2]).matchAll(/class="usc-num">([^<]*)</g)].map(m => m[1].replace(/subd(?:ivision)?\.?|[^\w-]/gi, '').toLowerCase());
      if (!p) { if (/^\((?:\w{1,4}|\w{1,3}[-–]\w{1,3})\)/.test(b[2])) lost = true; out.push(true); continue; }
      if (!p.includes('/')) lost = false;
      const last = p.split('/').pop().toLowerCase().replace(/^s(?=\d)/, '');
      if (n[p] > 1 || (nums.length && nums[nums.length - 1] !== last)) bad.add(p);
      out.push(!lost && !p.split('/').some((x, i, a) => bad.has(a.slice(0, i + 1).join('/'))));
    }
    return out;
  }
  async function lawText(x) {
    await ready();
    const i = x.id.indexOf('/'), s = await window.LexCode.section(x.id.slice(0, i), x.id.slice(i + 1));
    if (!s) return null;
    // some codes print a subsection's letter as words of the text: "A. A person commits ..." (New Jersey's are small letters)
    const label = s.state === 'nj' ? /^([a-z])\.\s+(?=[A-Z“])/ : /^([A-HJ-UWYZ])\.\s+(?=[A-Z“])/;
    const sure = s.state ? surePaths(s.b) : s.b.map(() => true);      // the U.S. Code's come from its official XML
    const ps = s.b.map((b, i) => { const t = words(b[2]), m = !b[1] && s.state && label.exec(t); return m ? [t.slice(m[0].length), `(${m[1]})`] : [t.replace(/^\d{1,2}\.\s+(?=[A-Za-z“])/, ''), sure[i] ? pinOf(b[1]) : null]; }).filter(p => /[a-z]{2}/i.test(p[0]));
    return { h: s.h, st: s.st, more: s.more, old: /^Historical edition/.test(s.law) ? (/\b20\d\d\b/.exec(s.law) || [''])[0] : '', t: ps.map(p => p[0]), pins: ps.map(p => p[1]) };
  }
  // the words of any law the site has, for the quote check
  const textOf = x => x.k === 's' || x.k === 'r' ? (x.k === 's' ? lawText : regText)(x).then(s => (s && s.t) || []) : constText(x);
  async function constText(x) {
    if (x.st) return ((await stateSection(x)) || { t: [] }).t;
    const U = await units();
    return U.filter(u => u.id === x.id || u.alias === x.id || new RegExp('^' + x.id + '[sc]\\d').test(u.id)).map(u => u.text);
  }
  // a lower court's decision is a court of appeals one ("ca9/2013/872635") or a state one ("tx/1998/2453144")
  const isState = x => x.k === 'c' && !!x.ct && !/^ca(?:\d+|dc|fc)\//.test(x.id);
  const href = x => x.k === 'c' ? (x.ct ? isState(x) ? '#/state-court/' : '#/circuit/' : '#/case/') + x.id : x.k === 'a' ? '#/article/' + encodeURIComponent(x.id)
    : x.k === 's' ? '#/code/' + x.id.replace(/\/(.*)$/, (m, k) => '/' + k.replace(/\//g, '%2F')) : x.k === 'r' ? `#/code/cfr/${x.tt}/${x.s.split('.')[0]}${x.pt ? '' : '?s=' + encodeURIComponent(x.s)}`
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
    const out = [];
    if (/\d/.test(q)) await ready();
    const t = typed(q);
    if (t) {
      const x = t.x, r = { x, pin: t.pin, top: true };
      if (x.k === 's') {
        const h = await lawText(x).catch(() => undefined);
        if (h === null) r.note = x.tt ? `Title ${x.tt} has no § ${x.s} on this site. Check the number.` : `${title(x)} isn’t on this site. Check the number.`;
        else if (h) {
          r.meta = h.h; r.text = h.t; r.pins = h.pins;
          if (h.old) r.note = `This site’s copy of the code is from ${h.old}. Check the current code before you cite or quote it.`;
          else if (h.st) r.note = `The ${x.rl ? 'rules list this rule' : 'Code lists this section'} as ${h.st}.`;
          else if (h.more) r.note = 'The code prints more than one version of this section. This is the first; open the section to see the others.';
        }
      } else if (x.k === 'r') {
        x.y = thisYear();
        const h = await regText(x);
        if (h) { r.meta = h.h; if (h.t && h.t.length) { r.text = h.t; r.pins = h.pins; } } else r.note = 'This regulation isn’t on the site. Check the number.';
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
    s: { name: 'Statute', f: [F('cite', 'Citation', { req: 1, ph: '42 U.S.C. § 1983' }), F('nm', 'Name of the act', { ph: 'Civil Rights Act of 1964', hint: 'Shown in the first citation only.' }), F('y', 'Year of the code', { st: 1, sm: 1, hint: 'Add the publisher if your journal wants it: West 2026.' })], pin: 'Subsection' },
    r: { name: 'Regulation', f: [F('cite', 'Citation', { req: 1, ph: '29 C.F.R. § 1910.1' }), F('y', 'Edition year', { sm: 1 })], pin: 'Subsection' },
    u: { name: 'Constitution', f: [F('cite', 'Provision', { req: 1, ph: 'art. I, § 8, cl. 3' })], pin: '' },
    o: { name: 'Other', f: [F('full', 'Citation as it should read', { req: 1, area: 1, hint: 'Put *stars* around words to set them in italics.' }), F('short', 'Short form for later footnotes', { ph: 'H.R. Rep. No. 88-914', hint: 'Later footnotes read “short form, supra note 4”. Leave blank to repeat the citation in full.' })], pin: 'Page' }
  };
  const valueOf = (x, f) => f.n === 'au' ? (x.au || []).join('; ') : f.n === 'cite' ? (x.k === 's' ? title(x) : x.k === 'r' ? `${x.tt} C.F.R. ${x.pt ? 'pt.' : '§'} ${x.s}` : x.st ? inFull(x) : x.loc || '') : x[f.n] || '';
  function fields(k, x) {
    return KINDS[k].f.filter(f => !f.st || (x && x.st)).map(f => `<label class="${f.sm ? 'sm' : ''}">${esc(f.label)}${f.area ? `<textarea name="s_${f.n}" rows="3"${f.req ? ' required' : ''}>${esc(x ? valueOf(x, f) : '')}</textarea>` : `<input name="s_${f.n}" value="${esc(x ? valueOf(x, f) : '')}" placeholder="${esc(f.ph || '')}"${f.req ? ' required' : ''} autocomplete="off">`}${f.hint ? `<small>${esc(f.hint)}</small>` : ''}</label>`).join('');
  }
  let seq = 0;
  // the record the form describes: {x, pin} or {err}
  function read(k, v) {
    const g = n => String(v['s_' + n] || '').trim();
    if (k === 's' || k === 'r' || k === 'u') {
      const t = typed(g('cite'));
      if (!t || t.x.k !== k) return { err: { s: 'Write the section as 42 U.S.C. § 1983, Cal. Penal Code § 187 or Fed. R. Civ. P. 12.', r: 'Write the regulation as 29 C.F.R. § 1910.1.', u: 'Write the provision as art. I, § 8, cl. 3, or amend. XIV, § 1. For a state: Tex. Const. art. I, § 23.' }[k] };
      if (g('nm')) t.x.nm = g('nm');
      if (k === 'r') t.x.y = g('y') || thisYear();
      if (k === 's' && t.x.st && g('y')) t.x.y = g('y');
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
  const kindName = x => x.k === 'u' && x.st ? 'State constitution' : x.k === 's' && x.st ? 'State statute' : x.k === 's' && x.rl ? 'Federal rule' : x.k === 'c' && x.ct ? x.ct : LABEL[x.k] || 'Source';
  const title = x => x.k === 'c' ? x.full || x.name : x.k === 's' ? (x.cl ? [x.vol, x.cl, x.at, x.s].filter(Boolean).join(' ') : `${x.tt} U.S.C. § ${x.s}`) : x.k === 'r' ? `${x.tt} C.F.R. ${x.pt ? 'pt.' : '§'} ${x.s}` : x.k === 'u' ? inFull(x) : x.k === 'o' ? x.short || x.full.replace(/\*/g, '') : x.t;
  window.LexWriterSources = { typed, fromUnit, fromLabel, find, constText, lawText, textOf, regText, regPins, lawParts, surePaths, ready, uscHead, cfrHead, href, KINDS, fields, read, kindName, title, circuitSource, stateSource, isState, treatment, inside };
})();
