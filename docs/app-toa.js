/* Table of authorities for a decision, read from its opinion text (the same data/op files as the Opinion tab).
   Lists every Supreme Court case, court of appeals and other reported case, constitutional provision, statute, court rule and
   law review article the opinions cite, with how often and in which opinions, a link to the first citation in the text, and
   a status flag where the site's data says an authority is no longer good law:
     Supreme Court cases   data/citator-flags.js (overruled, overruled in part, limited, questioned; app-flags.js)
     court of appeals      data/ccit-flags.js (reversed, vacated, overruled or abrogated; superseded; questioned)
     U.S. Code sections    the Constitution Annotated's table of laws held unconstitutional (app-code.js, USC_UNCONST)
   Supreme Court cases, clauses, Acts and articles come from the citations build_opinions.py already linked in the text;
   other reported cases are found here by reporter citation, with the case name read from the words just before it;
   U.S. Code sections and federal rules come from app-code.js (usc/bycase on the R2 mirror).
   Hooks: app.js (Supreme Court case pages, Authorities tab) and app-circuits.js (court of appeals case pages) call
   LexTOA.mount(el, opts). Pure helpers are exported as LexTOA._test for tests/toa.cjs. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');

  /* ------------------------------------------------------------ reporters */
  // canonical Bluebook forms, compared with all spaces removed; the circuit-cites file key where the site has the decisions
  const CANON = [['F.', null], ['F.2d', 'f2d'], ['F.3d', 'f3d'], ['F.4th', 'f4th'], ["F. App'x", 'fappx'], ['F. Supp.', null], ['F. Supp. 2d', 'fsupp2d'],
    ['F. Supp. 3d', 'fsupp3d'], ['Fed. Cl.', null], ['Ct. Cl.', null], ['B.R.', null], ['Fed. Cas.', null], ['A.', null], ['A.2d', null], ['A.3d', null],
    ['N.E.', null], ['N.E.2d', null], ['N.E.3d', null], ['N.W.', null], ['N.W.2d', null], ['P.', null], ['P.2d', null], ['P.3d', null], ['S.E.', null],
    ['S.E.2d', null], ['S.W.', null], ['S.W.2d', null], ['S.W.3d', null], ['So.', null], ['So. 2d', null], ['So. 3d', null], ['Cal. Rptr.', null],
    ['Cal. Rptr. 2d', null], ['Cal. Rptr. 3d', null], ['N.Y.S.', null], ['N.Y.S.2d', null], ['N.Y.S.3d', null]];
  const CANON_BY = new Map(CANON.map(([c, k]) => [c.replace(/[\s’]/g, '').replace(/'/g, ''), [c, k]]));
  CANON_BY.set('Atl.', ['A.', null]); CANON_BY.set('Pac.', ['P.', null]);
  const FED = String.raw`F\.\s?Supp\.(?:\s?[23]d)?|F\.\s?App['’]x|F\.\s?(?:2d|3d|4th)|F\.|Fed\.\s?Cl\.|Ct\.\s?Cl\.|B\.\s?R\.|Fed\.\s?Cas\.`;
  const REG = String.raw`Atl\.|Pac\.|A\.(?:\s?[23]d)?|N\.\s?E\.(?:\s?[23]d)?|N\.\s?W\.(?:\s?2d)?|P\.(?:\s?[23]d)?|S\.\s?E\.(?:\s?2d)?|S\.\s?W\.(?:\s?[23]d)?|So\.(?:\s?[23]d)?|Cal\.\s?Rptr\.(?:\s?[23]d)?|N\.\s?Y\.\s?S\.(?:\s?[23]d)?`;
  // official state reports and early nominative reports: only counted when a case name comes right before them
  const STATE = String.raw`Mass\.|Mich\.|Pa\.(?:\s?(?:St|Super)\.)?|N\.\s?Y\.(?:\s?[23]d)?|Cal\.(?:\s?(?:2d|3d|4th|5th))?|Cal\.\s?App\.(?:\s?(?:2d|3d|4th|5th))?|Ill\.(?:\s?(?:2d|App\.))?|Ohio\s?St\.(?:\s?[23]d)?|Ohio|Wis\.(?:\s?2d)?|Minn\.|Iowa|Mo\.|Kan\.|Neb\.|Tex\.(?:\s?Crim\.)?|Va\.|N\.\s?J\.(?:\s?(?:L|Eq)\.)?|N\.\s?C\.|S\.\s?C\.|Ga\.|Ala\.|Miss\.|La\.(?:\s?Ann\.)?|Ky\.|Tenn\.|Md\.|Conn\.|Vt\.|N\.\s?H\.|Me\.|R\.\s?I\.|Del\.|Wash\.(?:\s?2d)?|Ore\.|Or\.|Idaho|Mont\.|Wyo\.|Colo\.|Utah(?:\s?2d)?|Nev\.|Ariz\.|N\.\s?M\.|Okla\.|Ark\.|Ind\.|Fla\.|W\.\s?Va\.|N\.\s?D\.|S\.\s?D\.|Haw\.|Alaska|Johns\.|Wend\.|Pick\.|Metc\.|Cush\.|Gray|Allen|Binn\.|Barb\.|Cow\.|Denio|Serg\.\s?&\s?Rawle`;
  const CITE_RX = new RegExp(String.raw`\b(\d{1,4})\s(${FED}|${REG}|${STATE})\s(\d{1,5})\b(?![.\-]\d)`, 'g');
  const FED_RX = new RegExp(String.raw`^(?:${FED})$`), REG_RX = new RegExp(String.raw`^(?:${REG})$`);
  const kindOf = rep => FED_RX.test(rep) ? 'fed' : REG_RX.test(rep) ? 'reg' : 'state';
  // "F. 3d" -> "F.3d", "N. W. 2d" -> "N.W.2d", "F. Supp. 3d" -> "F. Supp. 3d"; state reports keep their spacing
  function canonRep(rep) {
    const k = rep.replace(/[\s’]/g, '').replace(/'/g, '');
    const c = CANON_BY.get(k);
    return c ? c[0] : rep.replace(/\s+/g, ' ');
  }
  const ccKey = rep => (CANON_BY.get(canonRep(rep).replace(/[\s’]/g, '').replace(/'/g, '')) || [])[1] || null;

  /* ------------------------------------------------------------ case names before a citation */
  const CONN = new Set(['of', 'the', 'and', 'for', '&', 'ex', 'rel.', 'de', 'del', 'la', 'on', 'in', 'to', 'at', 'du', 'van', 'von', 'der', 'a', 'an', 'by', 'upon', 'd’', "d'"]);
  const SIGNAL = /^(?:See|Cf\.|Compare|But|Accord|Contra|Also|Quoting|Citing|With|And|Thus|Accordingly|Similarly|E\.\s?g\.|Id\.)[,:]?$/;
  const ABBR = /^(?:Servs|Comm'n|Comm’n|Univ|Assocs|Indus|Bhd|Envtl|Transp|Prods|Distrib|Gov't|Gov’t|Admin|Educ|Hosps?|Commonw|Petroleum)\.$/;
  // the case name that ends right before position s of t ("Planned Parenthood of Ind. & Ky., Inc. v. Box, " -> that name)
  function nameBefore(t, s) {
    let w = t.slice(Math.max(0, s - 260), s);
    if (!/,\s*$/.test(w)) return '';
    // only the clause this citation belongs to: after the last semicolon or parenthesis
    w = w.replace(/,\s*$/, '').replace(/^[^]*[;()]\s*/, '');
    w = w.replace(/^(?:[^]*?[.;:]\s+)?The\s[^,.]{0,60}?\sin\s(?=[A-Z][^]* v\. )/, '');
    const vi = w.lastIndexOf(' v. ');
    if (vi < 0) {
      const m = /(?:^|[\s(;“"])((?:In re|Ex parte|In the Matter of|Matter of)\s[^;:()“”"]{2,90})$/.exec(w);
      return m ? m[1].trim() : '';
    }
    const p2 = w.slice(vi + 4).replace(/,\s*\d.*$/, '').trim();
    if (!p2 || p2.length > 130 || /[“”"]|\s(?:at|see|and|v\.)\s/.test(p2) || !/^[A-Z0-9]/.test(p2)) return '';
    const toks = w.slice(0, vi).split(/\s+/);
    const out = [];
    for (let i = toks.length - 1; i >= 0 && out.length < 14; i--) {
      const x = toks[i];
      if (!x) break;
      if (/[;:)]$/.test(x) || /[()]/.test(x) || /”$|"$/.test(x)) break;
      if (/^[A-Z0-9“"'‘&]/.test(x) || CONN.has(x)) { out.unshift(x); continue; }
      break;
    }
    // a sentence ends inside the run ("... v. Garceau. See Caro v. Calderon"): keep what follows it
    for (let i = out.length - 2; i >= 0; i--) {
      if (/[?!]$/.test(out[i]) || (/\.$/.test(out[i]) && (SIGNAL.test(out[i + 1]) || (/^[A-Za-z]{6,}\.$/.test(out[i]) && !ABBR.test(out[i]))))) { out.splice(0, i + 1); break; }
    }
    while (out.length && (CONN.has(out[0]) || SIGNAL.test(out[0]) || /^\d+[.,]?$/.test(out[0]))) out.shift();
    const p1 = out.join(' ').replace(/^[“"‘']+/, '');
    if (!p1) return '';
    return (p1 + ' v. ' + p2).replace(/\s+/g, ' ');
  }

  /* ------------------------------------------------------------ the citations in one paragraph */
  // groups parallel cites ("58 Mich. 594, 595–596, 26 N. W. 291") into one citation; the federal or regional cite is the key
  function lowerCites(t) {
    const ms = [...t.matchAll(CITE_RX)].map(m => ({ s: m.index, e: m.index + m[0].length, vol: m[1], rep: m[2], page: m[3], kind: kindOf(m[2]) }));
    const groups = [];
    for (const m of ms) {
      const g = groups[groups.length - 1];
      if (g && /^(?:,\s*\d{1,5}(?:[–-]\d{1,5})?(?:\s*(?:&|and)\s*n\.\s?\d+)?)*[,;]\s*(?:\(\d{4}\)[,;]\s*)?$/.test(t.slice(g.e, m.s))) { g.cites.push(m); g.e = m.e; continue; }
      groups.push({ s: m.s, e: m.e, cites: [m] });
    }
    const out = [];
    for (const g of groups) {
      const name = nameBefore(t, g.s);
      const prim = g.cites.find(c => c.kind === 'fed') || g.cites.find(c => c.kind === 'reg') || g.cites[0];
      if (!name && prim.kind === 'state') continue;
      if (!name && g.s > 0 && /\bv\.\s*$/.test(t.slice(Math.max(0, g.s - 4), g.s))) continue;
      const tail = t.slice(g.e, g.e + 90);
      const pm = /^(?:,\s*[\d,\s–\-&n.]{1,30})?\s*\(([^()]{0,60})\)/.exec(tail);
      const paren = pm ? pm[1].trim() : '';
      const ym = /(\d{4})\s*$/.exec(paren);
      const rep = canonRep(prim.rep);
      out.push({ s: g.s, e: g.e, name, vol: prim.vol, rep, page: prim.page, kind: prim.kind, key: `${prim.vol} ${rep} ${prim.page}`, paren, year: ym ? +ym[1] : null, all: g.cites.map(c => `${c.vol} ${c.rep} ${c.page}`) });
    }
    return out;
  }

  /* ------------------------------------------------------------ collect */
  const MAIN = new Set(['majority', 'plurality', 'percuriam']);
  function collect(d) {
    const m = new Map();
    const sc = /^(\d+) (.+?) (\d+)$/.exec(d.cite || ''), self = sc ? `${sc[1]} ${canonRep(sc[2])} ${sc[3]}` : '';
    const put = (key, base, oi, at) => {
      const e = m.get(key) || Object.assign({ n: 0, ops: new Set(), at }, base);
      e.n++; e.ops.add(oi);
      if (!e.name && base.name) e.name = base.name;
      if (!e.paren && base.paren) e.paren = base.paren;
      if (!e.year && base.year) e.year = base.year;
      m.set(key, e);
    };
    d.ops.forEach((o, oi) => {
      const paras = o.p.map((p, pi) => [p, `op${oi}-p${pi}`]);
      (o.fn || []).forEach((f, fi) => f[1].forEach(q => paras.push([q, `op${oi}-n${fi}`])));
      for (const [p, at] of paras) {
        const t = p[0] || '';
        for (const x of p[4] || []) {
          if (x[2] === 'x') put('x|' + x[3], { t: 'x', g: x[3] }, oi, at);
          else put(x[2] + '|' + x[3], { t: x[2], g: x[3] }, oi, at);
        }
        for (const c of lowerCites(t)) if (c.key !== self) put('l|' + c.key, { t: 'l', g: c.key, name: c.name, vol: c.vol, rep: c.rep, page: c.page, kind: c.kind, paren: c.paren, year: c.year, all: c.all }, oi, at);
      }
    });
    return [...m.values()];
  }

  /* ------------------------------------------------------------ court of appeals decisions on this site */
  const party = s => (String(s || '').toLowerCase().replace(/’/g, "'").split(/\s+v\.?\s+/)[0].match(/[a-z0-9]{3,}/g) || [])
    .filter(w => !['the', 'united', 'states', 'inc', 'corp', 'company', 'america', 'and', 'county', 'city', 'state', 'people', 'matter', 'parte'].includes(w));
  function sameCase(shown, name) {
    if (!shown) return true;
    const a = party(shown).concat(party(shown.split(/\s+v\.?\s+/)[1] || ''));
    const b = new Set(party(name).concat(party((name || '').split(/\s+v\.?\s+/)[1] || '')));
    return !a.length || !b.size || a.some(w => b.has(w));
  }
  function resolveCircuit(items, loadScript) {
    const L = items.filter(x => x.t === 'l' && ccKey(x.rep));
    if (!L.length) return Promise.resolve();
    const keys = [...new Set(L.map(x => ccKey(x.rep)))];
    return Promise.all(keys.map(k => (window.CIRCUIT_CITES || {})[k] ? null : loadScript('data/circuit-cites/' + k + '.js').catch(() => {}))).then(() => {
      const CC = window.CIRCUIT_CITES || {};
      const hits = [];
      for (const x of L) {
        const R = CC[ccKey(x.rep)];
        const hit = R && (R.v[x.vol] || []).find(h => h[0] === +x.page);
        if (hit) hits.push([x, R.f[hit[1]], hit[2]]);
      }
      const files = [...new Set(hits.map(h => h[1]))].slice(0, 60);
      return Promise.all(files.map(fy => (window.CIRCUIT_IX || {})[fy] ? null : loadScript('data/circuit-index/' + fy + '.js').catch(() => {}))).then(() => {
        const IX = window.CIRCUIT_IX || {};
        for (const [x, fy, ei] of hits) {
          const e = (IX[fy] || [])[ei];
          if (!e || !sameCase(x.name, e.n)) continue;
          const [court, year] = fy.split('-');
          x.cc = { court, year: (e.d || '').slice(0, 4) || year, id: String(e.i), n: e.n, d: e.d };
        }
      });
    });
  }

  /* state decisions on this site (app-state-cites.js), with the good-law marks of site/state-treat/ */
  function resolveState(items, loadScript) {
    const C = window.LexCore, L = items.filter(x => x.t === 'l' && x.kind !== 'fed' && x.all);
    if (!L.length || !C || !C.bulkUrl) return Promise.resolve();
    return loadScript('app-state-cites.js').then(() => window.LexStateCites.lookup(L.flatMap(x => x.all).join('; '), 2000)).then(R => {
      const to = new Map(R.filter(r => r[1]).map(([c, d]) => [c.text, d])), T = window.STATE_TREAT = window.STATE_TREAT || {}, files = new Set();
      for (const x of L) {
        const d = x.all.map(c => to.get(c)).find(Boolean);
        if (d) { x.st = d; files.add(d.replace(/^(\w+)\/(\d{3}).*$/, '$1-$20')); }
      }
      return Promise.all([...files].slice(0, 80).map(f => T[f] ? null : loadScript(`${C.bulkUrl(`state-treat/${f}.js`)}?v=${window.LC_VER || ''}`).catch(() => {}))).then(() => {
        for (const x of L) if (x.st) { const [st, y, id] = x.st.split('/'), t = (T[`${st}-${y.slice(0, 3)}0`] || {})[id]; if (t && t[0] !== 'g') x.treat = [t[0], t[1], 'According to a later decision, quoted on the decision’s page']; }
      });
    });
  }

  /* ------------------------------------------------------------ labels */
  const ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth', 'Thirteenth',
    'Fourteenth', 'Fifteenth', 'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth', 'Twenty-first', 'Twenty-second', 'Twenty-third',
    'Twenty-fourth', 'Twenty-fifth', 'Twenty-sixth', 'Twenty-seventh'];
  const ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
  function unitLabel(id) {
    let m = /^am(\d+)(?:s(\d+))?$/.exec(id);
    if (m) return `${ORD[m[1] - 1] || 'Amendment ' + m[1]} Amendment${m[2] ? ', § ' + m[2] : ''}`;
    m = /^a(\d)s(\d+)(?:c(\d+))?$/.exec(id);
    if (m) return `Article ${ROM[m[1]]}, § ${m[2]}${m[3] ? ', cl. ' + m[3] : ''}`;
    m = /^a(\d)c(\d+)$/.exec(id);
    if (m) return `Article ${ROM[m[1]]}, cl. ${m[2]}`;
    return id === 'pre' ? 'Preamble' : id;
  }
  // constitution order: Preamble, Articles I-VII by section and clause, then amendments
  const unitOrder = id => { let m = /^am(\d+)(?:s(\d+))?$/.exec(id); if (m) return 1e6 + m[1] * 100 + (+m[2] || 0); m = /^a(\d)(?:s(\d+))?(?:c(\d+))?$/.exec(id); return m ? m[1] * 1e4 + (+m[2] || 0) * 100 + (+m[3] || 0) : 0; };
  const KIND = { majority: 'Majority', plurality: 'Plurality', percuriam: 'Per curiam', concurrence: 'Concurrence', dissent: 'Dissent', part: 'Concurring/dissenting', other: 'Opinion' };
  // "Justice Breyer, Justice Sotomayor, and Justice Kagan, dissenting" -> Breyer; "Tashima" -> Tashima; "O'SCANNLAIN, Circuit Judge" -> O'Scannlain
  const tcase = w => w === w.toUpperCase() ? w.charAt(0) + w.slice(1).toLowerCase().replace(/(['’\-])([a-z])/g, (m, a, b) => a + b.toUpperCase()) : w;
  const surname = a => {
    a = String(a || '').replace(/^(?:Mr\.|MR\.)\s+/, '');
    const m = /(?:Chief\s+)?(?:Justice|JUSTICE|Judge|JUDGE)\s+([A-Z][A-Za-z'’\-]+)/.exec(a) || /^([A-Z][A-Za-z'’\-]+)(?:,|\s|$)/.exec(a);
    return m && !/^(?:Per|The|Opinion|PER|THE|Chief|CHIEF)$/.test(m[1]) ? tcase(m[1]) : '';
  };
  const clUrl = (vol, rep, page) => `https://www.courtlistener.com/c/${encodeURIComponent(rep)}/${encodeURIComponent(vol)}/${encodeURIComponent(page)}/`;

  /* ------------------------------------------------------------ render */
  /* opts: { d: opinion record, selfId, cases (iterable of the site's Supreme Court cases), caseById(id), hashFor, atHref(oi, at),
             loadScript(src), statutes: [{id, n}], articleById(id), uscGroup, uscId, onReady() } */
  function render(el, opts) {
    const d = opts.d;
    const items = collect(d).filter(x => !(x.t === 'c' && x.g === opts.selfId) && !(opts.selfCites && x.all && x.all.some(c => opts.selfCites.has(c.replace(/[^A-Za-z0-9]/g, '')))));
    const byCite = new Map();
    for (const c of opts.cases || []) if (c.cit && !c.sp) byCite.set(c.cit.replace(/\s+/g, ' ').replace(/U\. S\./, 'U.S.'), c);
    // U.S. Reports cites build_opinions.py could not link: try the site's cases again by citation
    for (const x of items) if (x.t === 'x') { const c = byCite.get(x.g.replace(/\s+/g, ' ')); if (c && c.id !== opts.selfId) { x.t = 'c'; x.g = c.id; } }
    // merge duplicates that the step above created
    const merged = new Map();
    for (const x of items) { const k = x.t + '|' + x.g; const e = merged.get(k); if (!e) merged.set(k, x); else { e.n += x.n; x.ops.forEach(o => e.ops.add(o)); } }
    const all = [...merged.values()];
    const sepOps = d.ops.map((o, i) => !(i === 0 || MAIN.has(o.k)));
    const opsLabel = x => [...new Set([...x.ops].sort((a, b) => a - b).map(oi => { const o = d.ops[oi]; const s = surname(o.a); return sepOps[oi] ? (KIND[o.k] || 'Opinion') + (s ? ` (${s})` : '') : KIND[o.k] && o.k !== 'other' ? KIND[o.k] : 'Majority'; }))];
    const state = { op: '', sort: 'n', flagged: false };
    const F = window.LexFlags;
    let usc = null;

    function rowsOf() {
      const sc = [], cc = [], other = [], cons = [], stat = [], art = [];
      for (const x of all) {
        if (x.t === 'c') {
          const k = opts.caseById(x.g);
          const fl = F && F.flagOf ? F.flagOf(x.g) : '';
          sc.push({ x, name: k ? k.n : x.g, href: '#/case/' + x.g, meta: [k && k.cit, k && ((k.dec || '').slice(0, 4) || k.y)].filter(Boolean).join(' · '), flag: fl && F.FLAG[fl] ? [fl, F.FLAG[fl][0], F.FLAG[fl][1]] : null, sortName: k ? k.n : x.g });
        } else if (x.t === 'x') {
          const m = /^(\d+) (U\.S\.|S\. Ct\.|L\. Ed\.(?: 2d)?) (\d+)$/.exec(x.g);
          sc.push({ x, name: x.g, ext: m ? clUrl(m[1], m[2], m[3]) : '', meta: 'Not on this site', sortName: '~' + x.g });
        } else if (x.t === 'l') {
          const cite = `${x.vol} ${x.rep} ${x.page}`;
          const fl = x.cc && F && F.ccFlagOf ? F.ccFlagOf(x.cc.id) : '';
          const r = { x, name: x.cc ? x.cc.n : x.name || cite, meta: [x.name || x.cc ? cite : '', x.paren].filter(Boolean).join(' · '), sortName: (x.cc ? x.cc.n : x.name) || '~' + cite,
            href: x.cc ? `#/circuit/${x.cc.court}/${x.cc.year}/${x.cc.id}` : x.st ? '#/state-court/' + x.st : '', ext: x.cc || x.st ? '' : clUrl(x.vol, x.rep, x.page), flag: x.treat || (fl && F.CC_FLAG[fl] ? [fl, F.CC_FLAG[fl][0], F.CC_FLAG[fl][1]] : null) };
          (x.cc || (x.kind === 'fed' && /^F\.(?:2d|3d|4th)?$|App/.test(x.rep)) ? cc : other).push(r);
        } else if (x.t === 'k') cons.push({ x, name: unitLabel(x.g), href: opts.hashFor('corner/constitution', { c: x.g }), sortName: String(unitOrder(x.g)).padStart(9, '0') });
        else if (x.t === 's') { const s = (opts.statutes || []).find(y => y.id === x.g); stat.push({ x, name: s ? s.n : x.g, href: '#/statutes/' + x.g, sortName: s ? s.n : x.g, meta: 'Act' }); }
        else if (x.t === 'a') { const a = opts.articleById && opts.articleById(x.g); art.push({ x, name: a ? a.t : 'Law review article', href: '#/article/' + encodeURIComponent(x.g), meta: a ? [(a.a || [])[0], a.y].filter(Boolean).join(', ') : '', sortName: a ? a.t : x.g }); }
      }
      if (usc) for (const [r, n] of usc.rows) {
        const u = usc.unc(r), mine = u && u.find(y => y[1] === opts.selfId), other1 = u && u.find(y => y[1] !== opts.selfId);
        const flag = mine ? ['u', 'Held unconstitutional here', mine[4] || ''] : other1 ? ['u', 'Held unconstitutional', `${other1[0]} (${other1[2]})${other1[4] ? ': ' + other1[4] : ''}`] : null;
        stat.push({ x: { n, ops: null }, name: usc.cite(r), href: usc.href(r), sortName: usc.cite(r).replace(/\d+/g, s => s.padStart(6, '0')), flag, noAt: true });
      }
      return [['sc', 'Supreme Court cases', sc], ['cc', 'Federal courts of appeals', cc], ['other', 'Other courts', other], ['cons', 'Constitution', cons],
        ['stat', 'Statutes and rules', stat], ['art', 'Law review articles', art]];
    }

    const flagHtml = f => f ? ` <span class="lcf lcf-${f[0] === 'u' ? 'r' : esc(f[0])} lcf-text toa-flag" title="${esc(f[2])}">${esc(f[1])}</span>` : '';
    function rowHtml(r) {
      const x = r.x;
      const link = r.href ? `<a href="${esc(r.href)}">${esc(r.name)}</a>` : r.ext ? `<a href="${esc(r.ext)}" target="_blank" rel="noopener">${esc(r.name)} <span class="ext">↗</span></a>` : esc(r.name);
      const by = x.ops ? opsLabel(x) : [];
      const at = !r.noAt && x.at ? `<a class="toa-at" href="${esc(opts.atHref(+x.at.match(/^op(\d+)/)[1], x.at))}" title="Cited ${fmt(x.n)} time${x.n === 1 ? '' : 's'} by citation (mentions by name alone are not counted). Tap to go to the first citation">${fmt(x.n)}×</a>` : `<span class="toa-at" title="Cited ${fmt(x.n)} time${x.n === 1 ? '' : 's'} in the opinions">${fmt(x.n)}×</span>`;
      const main = !x.ops || [...x.ops].some(oi => !sepOps[oi]), sep = !x.ops || [...x.ops].some(oi => sepOps[oi]);
      return `<li data-main="${main ? 1 : 0}" data-sep="${sep ? 1 : 0}" data-flag="${r.flag ? 1 : 0}"><div class="toa-t">${link}${flagHtml(r.flag)}</div>
        <div class="toa-m">${r.meta ? `<span>${esc(r.meta)}</span>` : ''}${by.length && d.ops.length > 1 ? `<span class="toa-by">${by.map(esc).join(', ')}</span>` : ''}${at}</div></li>`;
    }

    function draw() {
      const groups = rowsOf();
      const total = groups.reduce((t, g) => t + g[2].length, 0);
      const flagged = groups.reduce((t, g) => t + g[2].filter(r => r.flag).length, 0);
      const caution = groups.reduce((t, g) => t + g[2].filter(r => r.flag && r.flag[0] === 'a').length, 0), neg = flagged - caution;
      const sorter = state.sort === 'az' ? (a, b) => String(a.sortName).localeCompare(String(b.sortName), 'en', { numeric: true }) : (a, b) => b.x.n - a.x.n || String(a.sortName).localeCompare(String(b.sortName), 'en', { numeric: true });
      const count = (label, n) => n ? `${fmt(n)} ${label}${n === 1 ? '' : 's'}` : '';
      const n = id => (groups.find(g => g[0] === id) || [, , []])[2].length;
      const parts = [count('case', n('sc') + n('cc') + n('other')), n('cons') ? `${fmt(n('cons'))} constitutional provision${n('cons') === 1 ? '' : 's'}` : '', n('stat') ? `${fmt(n('stat'))} statute${n('stat') === 1 ? '' : 's'} and rules` : '', count('law review article', n('art'))].filter(Boolean);
      const hasSep = sepOps.some(Boolean);
      el.innerHTML = `<section class="toa lcf-off">
        <h2>Table of authorities</h2>
        <p class="toa-intro">${total ? `${fmt(total)} authorities cited in ${d.ops.length > 1 ? `the ${d.ops.length} opinions` : 'the opinion'}: ${parts.join(', ')}.` : 'No citations found in the opinion text.'}${neg ? ` <b class="toa-warn">${fmt(neg)} ${neg === 1 ? 'is' : 'are'} flagged as overruled, reversed, limited, questioned or held unconstitutional.</b>` : ''}${caution ? ` ${fmt(caution)} ${caution === 1 ? 'relies' : 'rely'} on a precedent the Court later overruled.` : ''} Tap a count to see the first citation in the text.</p>
        ${total ? `<div class="toa-tools">
          ${hasSep ? `<div class="seg" role="group" aria-label="Opinions"><button type="button" data-op="" class="${state.op === '' ? 'on' : ''}">All opinions</button><button type="button" data-op="main" class="${state.op === 'main' ? 'on' : ''}">${esc(opts.mainLabel || 'Opinion of the Court')}</button><button type="button" data-op="sep" class="${state.op === 'sep' ? 'on' : ''}">Separate opinions</button></div>` : ''}
          <div class="seg" role="group" aria-label="Order"><button type="button" data-sort="n" class="${state.sort === 'n' ? 'on' : ''}">Most cited</button><button type="button" data-sort="az" class="${state.sort === 'az' ? 'on' : ''}">A–Z</button></div>
          ${flagged ? `<label class="toa-only"><input type="checkbox" data-flagged${state.flagged ? ' checked' : ''}> Flagged only</label>` : ''}
        </div>` : ''}
        ${groups.map(([id, label, rows]) => rows.length ? `<div class="toa-group" data-g="${id}"><h3 class="toa-gh">${label} <span>${fmt(rows.length)}</span></h3><ul class="toa-list">${rows.slice().sort(id === 'cons' && state.sort === 'az' ? (a, b) => a.sortName.localeCompare(b.sortName) : sorter).map(rowHtml).join('')}</ul></div>` : '').join('')}
        <p class="attrib">Read from the opinion text on this site. Supreme Court cases, constitutional provisions and Acts are matched by citation; other courts' decisions by their reporter citation and the case name before it, linked to its page here when this site has the decision and otherwise to CourtListener; U.S. Code sections and federal rules as on the Overview tab. Short forms ("<i>id.</i>", "<i>supra</i>") are not counted. Flags: Supreme Court cases overruled, limited or questioned by later decisions (the site's citator); court of appeals and state decisions reversed, vacated, overruled or abrogated; statutes in the Constitution Annotated's table of laws held unconstitutional. Computed from public data; check a commercial citator before relying on a case.</p>
      </section>`;
      apply();
    }
    function apply() {
      el.querySelectorAll('.toa-list li').forEach(li => {
        li.hidden = (state.op === 'main' && li.dataset.main !== '1') || (state.op === 'sep' && li.dataset.sep !== '1') || (state.flagged && li.dataset.flag !== '1');
      });
      el.querySelectorAll('.toa-group').forEach(g => { const k = g.querySelectorAll('li:not([hidden])').length; g.hidden = !k; g.querySelector('.toa-gh span').textContent = fmt(k); });
    }
    el.addEventListener('click', e => {
      const b = e.target.closest('button[data-op], button[data-sort]');
      if (!b) return;
      if (b.dataset.op !== undefined) state.op = b.dataset.op;
      if (b.dataset.sort) state.sort = b.dataset.sort;
      draw();
    });
    el.addEventListener('change', e => { if (e.target.matches('[data-flagged]')) { state.flagged = e.target.checked; apply(); } });

    draw();
    // flags, court of appeals pages and Code sections arrive after the first draw
    const waits = [];
    if (F && F.flags) waits.push(F.flags().catch(() => {}));
    if (F && F.ccFlags) waits.push(F.ccFlags().catch(() => {}));
    waits.push(resolveCircuit(all, opts.loadScript).catch(() => {}), resolveState(all, opts.loadScript).catch(() => {}));
    if (opts.usc) waits.push(opts.usc().then(u => { usc = u; }).catch(() => {}));
    return Promise.all(waits).then(() => { if (el.isConnected) draw(); });
  }

  window.LexTOA = { render, _test: { lowerCites, nameBefore, canonRep, ccKey, collect, unitLabel, sameCase } };
})();
