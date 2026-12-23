/* Footnote citations for the article writer (window.LexWriterCite). Pure functions, no page access, so tests run them in node.
   A source is a small record kept in the draft (st.src): a case {k:'c', id, name, cite, docket, date, year, short} or an article
   {k:'a', id, au:[names], t, v, j, jn (journal abbreviation), fp, y}. The others: a court of appeals decision is a case with ct
     ("3d Cir."), a state decision one with its court ("Tex. Crim. App."; nc 1: the reporter names the court, so the
     parenthetical doesn't; pd 1: a public domain cite, "1999 ME 110"); {k:'s'} a U.S. Code section (tt title, s section, nm act name), a state
     code's (st, cl "Cal. Penal Code", vol, at "§", s, y) or a federal rule (rl 1, cl "Fed. R. Civ. P.", s); {k:'r'} a regulation (tt, s, pt 1 for a whole
     part, y); {k:'u'} the Constitution (loc "art. I, § 8, cl. 3"; a state's has st "tx" and bb "Tex."); {k:'b'} a book (au, t, vol, ed, y); {k:'w'} a web page
     (au, t, site, d, url, seen); {k:'o'} any other source as typed (full, short; *stars* set italics). A citation in a footnote is {s: source key, pin, sig, paren}.
   render() walks the draft's citations in footnote order and picks the Bluebook form for each one:
     - Id. (rule 4.1): the same authority as the citation just before it, in the same footnote, or in the previous footnote
       when that footnote cites only one authority;
     - cases (rule 10.9): the short form "Name, 549 U.S. at 518" when the case was cited in full earlier and is cited in the same
       footnote or one of the five before it; otherwise the full citation again;
     - articles (rule 16.9): "Author, supra note N, at 1900" after the first full citation (with a short title when the same
       author has two cited works);
     - statutes (12.10) and regulations (14.5): the section again without the act's name or the year when cited in the five
       notes before; "Id. § 1983(b)" for another part of the same section; the Constitution (11) only in full or as "Id.";
     - books (15), web pages (18): "Author, supra note N";
     - signals (rule 1.2) in italics, capitalised when they open a citation sentence.
   Output is a list of runs [{t, i (italic), sc (small caps)}] so the editor (HTML), the PDF and the Word export share one result. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const SIGNALS = ['', 'See', 'See also', 'Cf.', 'Compare', 'But see', 'But cf.', 'See generally', 'E.g.,', 'See, e.g.,', 'Accord', 'Contra'];
  const lowerFirst = s => s ? s[0].toLowerCase() + s.slice(1) : s;
  const authorList = au => {
    const a = (au || []).filter(Boolean);
    if (!a.length) return '';
    if (a.length === 1) return a[0];
    if (a.length === 2) return a[0] + ' & ' + a[1];
    return a[0] + ' et al.';
  };
  const surname = n => {
    const s = String(n || '').replace(/,?\s+(Jr\.|Sr\.|II|III|IV)$/, '').trim().split(/\s+/);
    return s[s.length - 1] || '';
  };
  // the name a later citation uses: surnames joined as in the full citation; a student Note keeps "Note"
  function articleShort(x) {
    const a = (x.au || []).filter(Boolean);
    if (!a.length) return '';
    if (/^(Note|Comment|Recent Case|Recent Development)$/i.test(a[0])) return a[0];
    if (a.length === 1) return surname(a[0]);
    if (a.length === 2) return surname(a[0]) + ' & ' + surname(a[1]);
    return surname(a[0]) + ' et al.';
  }
  /* A case's short name (rule 10.9): the first party, unless that party is the United States or another government that
     many cases share, then the other side ("United States v. Texas" -> "Texas"). The writer lets the author change it. */
  const GOV = /^(United States|U\.S\.|State|People|Commonwealth|District of Columbia)$/;
  function caseShort(name) {
    const n = String(name || '').replace(/^In re\s+/i, '').trim();
    const m = /^(.*?)\s+v\.\s+(.*)$/.exec(n);
    if (!m) return n.replace(/,.*$/, '');
    const pick = GOV.test(m[1].trim()) ? m[2] : m[1];
    return pick.replace(/\s+ex rel\..*$/, '').replace(/,.*$/, '').trim();
  }
  // "549 U.S. 497" -> {vol, rep, page}
  const repOf = cite => { const m = /^(\d+) (.+?) (\d+)$/.exec(String(cite || '').trim()); return m ? { vol: m[1], rep: m[2], page: m[3] } : null; };
  const MON = ['Jan.', 'Feb.', 'Mar.', 'Apr.', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'];
  const fullDate = d => { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d || ''); return m ? `${MON[+m[2] - 1]} ${+m[3]}, ${m[1]}` : ''; };

  // runs helpers
  const R = (t, o) => Object.assign({ t }, o || {});
  function tidy(runs) {   // joins neighbours with the same style and drops empty runs
    const out = [];
    for (const r of runs) {
      if (!r.t) continue;
      const p = out[out.length - 1];
      if (p && !!p.i === !!r.i && !!p.sc === !!r.sc) p.t += r.t; else out.push({ t: r.t, i: !!r.i, sc: !!r.sc });
    }
    return out;
  }
  const html = runs => runs.map(r => { let h = esc(r.t); if (r.sc) h = `<span class="sc">${h}</span>`; if (r.i) h = `<i>${h}</i>`; return h; }).join('');
  const text = runs => runs.map(r => r.t).join('');

  // rule 10.3.3: a public domain cite carries its year, and its pin is a paragraph
  const para = pin => pin ? `, ${/^\d/.test(pin) ? (/[-–,]/.test(pin) ? '¶¶ ' : '¶ ') : ''}${pin}` : '';
  // the citation itself, without signal
  function fullCase(x, c) {
    const r = repOf(x.cite), pin = String(c.pin || '').trim();
    const name = x.name || '';
    if (x.pd) return [R(name, { i: true }), R(`, ${x.cite}${para(pin)}`)];
    if (r) return [R(name, { i: true }), R(`, ${r.vol} ${r.rep} ${r.page}${pin && pin !== r.page ? ', ' + pin : ''} (${x.ct && !x.nc ? x.ct + ' ' : ''}${x.year || ''})`)];
    // no reporter yet: the slip-opinion form (rule 10.8.1)
    const dt = fullDate(x.date);
    return [R(name, { i: true }), R(`, ${/^Nos?\. /.test(x.docket || '') ? '' : 'No. '}${x.docket || '___'}${pin ? ', slip op. at ' + pin : ''} (${x.ct || 'U.S.'} ${dt || x.year || ''})`)];
  }
  function shortCase(x, c) {
    const r = repOf(x.cite), pin = String(c.pin || '').trim(), sn = x.short || caseShort(x.name);
    if (x.pd) return [R(sn, { i: true }), R(`, ${x.cite}${para(pin)}`)];
    if (r) return [R(sn, { i: true }), R(`, ${r.vol} ${r.rep} ${pin ? 'at ' + pin : r.page}`)];
    return [R(sn, { i: true }), R(pin ? `, slip op. at ${pin}` : `, No. ${x.docket || '___'}`)];
  }
  function fullArticle(x, c) {
    const pin = String(c.pin || '').trim(), au = authorList(x.au);
    return [R(au ? au + ', ' : ''), R(x.t || '', { i: true }), R(`, ${x.v ? x.v + ' ' : ''}`), R(x.jn || '', { sc: true }),
      R(` ${x.fp || '___'}${pin && String(pin) !== String(x.fp) ? ', ' + pin : ''} (${x.y || ''})`)];
  }
  function shortArticle(x, c, firstNote, withTitle) {
    const pin = String(c.pin || '').trim();
    const t = withTitle ? [R(', '), R(x.t || '', { i: true })] : [];
    return [R(articleShort(x)), ...t, R(', '), R('supra', { i: true }), R(` note ${firstNote}${pin ? ', at ' + pin : ''}`)];
  }

  // statutes and regulations: a pin is a subsection, "(a)(1)"; "b" or "(b)" both work
  const sub = pin => { const p = String(pin || '').trim(); return p && !/^[(,\s]/.test(p) ? `(${p})` : p; };
  const section = (x, c) => `${x.cl ? (x.at || '').replace(/^.*, /, '') : x.pt ? 'pt.' : '§'} ${x.s}${sub(c.pin)}`.trim();
  // state codes and federal rules (rules 12.3, 12.9.3): the name in small caps; a state code's year in the first citation only
  const statute = (x, c, short) => x.cl ? [R((!short && x.nm ? x.nm + ', ' : '') + (x.vol ? x.vol + ' ' : '')), R(x.cl, { sc: true }), R(` ${x.at ? x.at + ' ' : ''}${x.s}${sub(c.pin)}${short || !x.y ? '' : ` (${x.y})`}`)] : [R(`${!short && x.nm ? x.nm + ', ' : ''}${x.tt} U.S.C. ${section(x, c)}`)];
  const regulation = (x, c, short) => [R(`${x.tt} C.F.R. ${section(x, c)}${short || !x.y ? '' : ` (${x.y})`}`)];
  const constitution = x => [R(`${x.bb || 'U.S.'} Const.`, { sc: true }), R(' ' + x.loc)];
  // rule 15: volume, author and title in small caps, the page, then the edition and year
  function fullBook(x, c) {
    const pin = String(c.pin || '').trim(), au = authorList(x.au);
    return [R(x.vol ? x.vol + ' ' : ''), R(au ? au + ', ' : '', { sc: true }), R(x.t || '', { sc: true }), R(pin ? (/^[\d§]/.test(pin) ? ' ' : ', ') + pin : ''),
      R(x.ed || x.y ? ` (${[x.ed, x.y].filter(Boolean).join(' ')})` : '')];
  }
  // rule 18.2: author, page title, site in small caps, date, address; undated pages carry the day they were read
  function fullWeb(x) {
    const au = authorList(x.au);
    return [R(au ? au + ', ' : ''), R(x.t || '', { i: true }), R(x.site ? ', ' : ''), R(x.site || '', { sc: true }), R(x.d ? ` (${x.d})` : ''), R(x.url ? ', ' + x.url : ''),
      R(!x.d && x.seen ? ` (last visited ${x.seen})` : '')];
  }
  // typed text with *italics*
  const starred = t => String(t || '').split('*').map((p, i) => R(p, i % 2 ? { i: true } : null));
  // "Author, supra note 4, at 12" for books, web pages and other typed sources
  function supraForm(x, c, firstNote, withTitle) {
    const pin = String(c.pin || '').trim(), at = pin ? (/^\d/.test(pin) ? ', at ' : ', ') + pin : '';
    const head = x.k === 'o' ? starred(x.short) : (x.au || []).length ? [R(articleShort(x), { sc: x.k === 'b' }), ...(withTitle ? [R(', '), R(x.t || '', x.k === 'b' ? { sc: true } : { i: true })] : [])]
      : [R(x.t || '', x.k === 'b' ? { sc: true } : { i: true })];
    return [...head, R(', '), R('supra', { i: true }), R(` note ${firstNote}${at}`)];
  }
  function fullForm(x, c) {
    switch (x.k) {
      case 'c': return fullCase(x, c);
      case 's': return statute(x, c);
      case 'r': return regulation(x, c);
      case 'u': return constitution(x);
      case 'b': return fullBook(x, c);
      case 'w': return fullWeb(x);
      case 'o': {   // the page goes before a closing "(1963)"
        const at = c.pin ? (/^\d/.test(c.pin) ? ', at ' : ', ') + String(c.pin).trim() : '', m = /^(.*?)(\s*\([^()]*\))$/.exec(x.full || '');
        return at && m ? [...starred(m[1]), R(at), ...starred(m[2])] : [...starred(x.full), R(at)];
      }
      default: return fullArticle(x, c);
    }
  }
  const NEAR = { c: 1, s: 1, r: 1 };   // sources with a short form for the next five notes

  /* render(items, src): items in reading order, each {id (citation id), fn (footnote number), s, pin, sig, paren, cap, dot}.
     cap: true when the citation opens a sentence (start of the footnote, or after a full stop), which sets the case of
     the signal and of "Id.". dot: true when a full stop follows, so "Id." does not end in two. Returns {[id]: {runs, form ('full' | 'short' | 'id' | 'supra'), warn: [...]}}. */
  function render(items, src) {
    const out = {}, firstFull = {}, lastSeen = {};
    const byFn = new Map();
    for (const c of items) { if (!byFn.has(c.fn)) byFn.set(c.fn, []); byFn.get(c.fn).push(c); }
    // authors with more than one cited article need a short title in "supra" forms
    const perAuthor = {};
    for (const c of items) { const x = src[c.s]; if (x && /^[abw]$/.test(x.k) && (x.au || []).length) (perAuthor[articleShort(x)] = perAuthor[articleShort(x)] || new Set()).add(c.s); }
    items.forEach((c, k) => {
      const x = src[c.s];
      if (!x) { out[c.id] = { runs: [R('[source missing]')], form: 'full', warn: ['missing'] }; return; }
      const prev = k ? items[k - 1] : null;
      let form;
      const prevFnCites = byFn.get(c.fn - 1) || [];
      const sameNotePrev = prev && prev.fn === c.fn ? prev : null;
      if (sameNotePrev && sameNotePrev.s === c.s) form = 'id';
      else if (!sameNotePrev && prev && prev.fn === c.fn - 1 && prevFnCites.length === 1 && prevFnCites[0].s === c.s) form = 'id';
      else if (firstFull[c.s] == null) form = 'full';
      else if (x.k === 'u' || (x.k === 'o' && !x.short)) form = 'full';
      else if (NEAR[x.k]) form = lastSeen[c.s] != null && c.fn - lastSeen[c.s] <= 5 ? 'short' : 'full';
      else form = 'supra';
      let body;
      const pin = String(c.pin || '').trim();
      if (form === 'id') {
        const same = String(prev.pin || '').trim() === pin, sr = x.k === 's' || x.k === 'r';
        body = [R(c.cap && !c.sig ? 'Id.' : 'id.', { i: true }), R(sr ? (same ? '' : ' ' + section(x, c)) : x.k === 'u' ? '' : pin ? (/^\d/.test(pin) || x.k === 'c' || x.k === 'a' ? ' at ' : ' ') + pin : '')];
      } else if (form === 'full') body = fullForm(x, c);
      else if (form === 'short') body = x.k === 's' ? statute(x, c, true) : x.k === 'r' ? regulation(x, c, true) : shortCase(x, c);
      else if (x.k !== 'a') body = supraForm(x, c, firstFull[c.s], x.k !== 'o' && perAuthor[articleShort(x)] && perAuthor[articleShort(x)].size > 1);
      else body = shortArticle(x, c, firstFull[c.s], perAuthor[articleShort(x)] && perAuthor[articleShort(x)].size > 1);
      const sig = c.sig ? (c.cap ? c.sig : lowerFirst(c.sig)) : '';
      const runs = tidy([...(sig ? [R(sig, { i: true }), R(sig.endsWith(',') ? ' ' : ' ')] : []), ...body, R(c.paren ? ' ' + String(c.paren).trim() : '')]);
      const last = runs[runs.length - 1];
      if (c.dot && last && /[^.]\.$/.test(last.t)) last.t = last.t.slice(0, -1);
      const warn = [];
      if (x.k === 'a' && !x.fp && form === 'full') warn.push('first-page');
      if (x.k === 'c' && !repOf(x.cite) && !x.docket) warn.push('no-cite');
      out[c.id] = { runs, form, warn };
      if (form === 'full' && firstFull[c.s] == null) firstFull[c.s] = c.fn;
      lastSeen[c.s] = c.fn;
    });
    return out;
  }
  const runsOf = x => tidy(fullForm(x, { pin: '' }));
  // the plain citation used in the research project and the cite check
  function plain(x, pin) {
    if (!x) return '';
    return text(tidy(fullForm(x, { pin })));
  }
  /* "(Roberts, C.J., dissenting)" from an opinion record's author and kind (data/op: "Chief Justice Roberts", "dissent").
     The majority gets none. Older records say "Mr. Justice Holmes"; scanning errors ("Me.", "Mb.") are dropped with the title. */
  // "Mr. Chief Justice ROBERTS, dissenting", "Justice ALITOdelivered the opinion of the Court" -> "Chief Justice Roberts", "Justice Alito"
  function authorName(a) {
    return String(a || '').replace(/^(?:Mr|Me|Mb|MR|Mu)\.\s*/, '').replace(/\s*(?:delivered|announced|filed|took no part|,?\s*with whom)\b.*$/i, '').replace(/([A-Z]{3})(?:delivered|announced|filed)\b.*$/, '$1')
      .replace(/,?\s*(?:concurring|dissenting|joined)\b.*$/i, '').replace(/[,.\s]+$/, '').replace(/\b(O['’]|Mc)?([A-Z])([A-Z]{2,})\b/g, (m, p, x, y) => (p || '') + x + y.toLowerCase()).replace(/\b(chief )?justice\b/gi, m => m.replace(/\b[a-z]/g, c => c.toUpperCase())).trim();
  }
  function opinionParen(a, k) {
    if (!k || k === 'majority') return '';
    const nm = authorName(a);
    const last = surname(nm.replace(/^(?:Chief )?Justice\s+/i, ''));
    if (!last || /^per$/i.test(last)) return '';
    const title = /Chief Justice/i.test(nm) ? 'C.J.' : 'J.';
    const role = { dissent: 'dissenting', concurrence: 'concurring', part: 'concurring in part and dissenting in part' }[k];
    return role ? `(${last}, ${title}, ${role})` : '';
  }
  /* Journal names in Bluebook form (table T13) for the journals the site's ABBR table (app.js) doesn't cover. HAND holds the
     harvested journals, checked against T13; other names (mostly journals of cited works, many already abbreviated, in
     different hands) go through the word table and the spacing rule (6.1(a)): adjacent single capitals close up, except
     that a capital standing for a place or institution stays apart from J., L. and Q. ("B.U. L. Rev.", "Cath. U. L. Rev."). */
  const HAND = {
    pajcl: 'U. Pa. J. Const. L.', falr: 'First Amend. L. Rev.', bclr: 'B.C. L. Rev.', depaullr: 'DePaul L. Rev.', villlr: 'Vill. L. Rev.',
    hastlj: 'Hastings L.J.', neblr: 'Neb. L. Rev.', gwlr: 'Geo. Wash. L. Rev.', wvlr: 'W. Va. L. Rev.', alblr: 'Alb. L. Rev.',
    cplpej: "Cardozo Pub. L. Pol'y & Ethics J.", naalj: "J. Nat'l Ass'n Admin. L. Judges", shlj: 'Seton Hall Legis. J.',
    ajj: 'Am. J. Juris.', slupl: 'St. Louis U. Pub. L. Rev.', pittlr: 'U. Pitt. L. Rev.', buflr: 'Buff. L. Rev.', cinlr: 'U. Cin. L. Rev.',
    trolp: 'Tex. Rev. L. & Pol.', kanlr: 'U. Kan. L. Rev.', arklr: 'Ark. L. Rev.', bulr: 'B.U. L. Rev.', stjlpp: "U. St. Thomas J.L. & Pub. Pol'y",
    houslr: 'Hous. L. Rev.', hjl: 'Harv. J. on Legis.', scer: 'Sup. Ct. Econ. Rev.', connlr: 'Conn. L. Rev.', hamjpl: 'Hamline J. Pub. L.',
    jlpol: 'J.L. & Pol.', adminlr: 'Admin. L. Rev.', gjlpp: "Geo. J.L. & Pub. Pol'y", templr: 'Temp. L. Rev.',
    sdlr: 'San Diego L. Rev.', urichlr: 'U. Rich. L. Rev.', oklr: 'Okla. L. Rev.', tulsalr: 'Tulsa L. Rev.', clevlr: 'Clev. St. L. Rev.',
    sclr: 'S.C. L. Rev.', slulj: 'St. Louis U. L.J.', mercerlr: 'Mercer L. Rev.', wyolr: 'Wyo. L. Rev.', lwlr: 'Land & Water L. Rev.',
    wyolj: 'Wyo. L.J.', sdaklr: 'S.D. L. Rev.', denvlr: 'Denv. L. Rev.', camplr: 'Campbell L. Rev.', umkclr: 'UMKC L. Rev.',
    pslr: 'Penn St. L. Rev.', dicklr: 'Dick. L. Rev.',
    lclr: 'Lewis & Clark L. Rev.', luclj: 'Loy. U. Chi. L.J.', ustlj: 'U. St. Thomas L.J.',
    akronlr: 'Akron L. Rev.', montlr: 'Mont. L. Rev.', seattlelr: 'Seattle U. L. Rev.', sclaralr: 'Santa Clara L. Rev.', mainelr: 'Me. L. Rev.',
    idaholr: 'Idaho L. Rev.', baltlr: 'U. Balt. L. Rev.', pacelr: 'Pace L. Rev.', nevlj: 'Nev. L.J.', gastlr: 'Ga. St. U. L. Rev.',
    chaplr: 'Chap. L. Rev.', ualrlr: 'U. Ark. Little Rock L. Rev.', wislr: 'Wis. L. Rev.', novalr: 'Nova L. Rev.',
    siulj: 'S. Ill. U. L.J.', widlj: 'Widener Commw. L. Rev.', cklr: 'Chi.-Kent L. Rev.', washulr: 'Wash. U. L. Rev.', fiulr: 'FIU L. Rev.', djglp: "Duke J. Gender L. & Pol'y",
    mjgl: 'Mich. J. Gender & L.', jgspl: "Am. U. J. Gender Soc. Pol'y & L.", wmjowl: 'Wm. & Mary J. Race Gender & Soc. Just.',
    bctwlj: 'B.C. Third World L.J.', hwlj: "Hastings Women's L.J.", uclawlj: "UCLA Women's L.J.", valpolr: 'Val. U. L. Rev.',
    cjgl: 'Colum. J. Gender & L.', stjohnlr: "St. John's L. Rev.", usflr: 'U.S.F. L. Rev.', ggulr: 'Golden Gate U. L. Rev.',
    ndaklr: 'N.D. L. Rev.', calwlr: 'Cal. W. L. Rev.', duqlr: 'Duq. L. Rev.', rrgc: 'U. Md. L.J. Race Religion Gender & Class',
    tourolr: 'Touro L. Rev.', cjrl: 'Colum. J. Race & L.', rwulr: 'Roger Williams U. L. Rev.', hrplj: 'Hastings Race & Poverty L.J.',
    bjcl: 'Berkeley J. Crim. L.', wnelr: 'W. New Eng. L. Rev.', aklr: 'Alaska L. Rev.', nblj: "Nat'l Black L.J.", famulr: 'Fla. A&M U. L. Rev.',
    umasslr: 'UMass L. Rev.', stthlr: 'St. Thomas L. Rev.', memlr: 'U. Mem. L. Rev.', barrylr: 'Barry L. Rev.', hamlr: 'Hamline L. Rev.',
    liblr: 'Liberty U. L. Rev.', mclr: 'Miss. Coll. L. Rev.', onulr: 'Ohio N.U. L. Rev.', niulr: 'N. Ill. U. L. Rev.',
    nylsjhr: 'N.Y.L. Sch. J. Hum. Rts.', nccelr: 'N.C. Cent. L. Rev.', daylr: 'U. Dayton L. Rev.', cardwlj: 'Cardozo J. Equal Rts. & Soc. Just.',
    bufwlj: "Buff. J. Gender L. & Soc. Pol'y", wlcrsj: 'Wash. & Lee J.C.R. & Soc. Just.', cunylr: 'CUNY L. Rev.', nylslr: 'N.Y.L. Sch. L. Rev.',
    unhlr: 'U.N.H. L. Rev.', stmarylj: "St. Mary's L.J.", txweslr: 'Tex. Wesleyan L. Rev.', tamulr: 'Tex. A&M L. Rev.', udclr: 'UDC L. Rev.',
    antiochlj: 'Antioch L.J.', conlj: 'Seton Hall Const. L.J.', tennlr: 'Tenn. L. Rev.'
  };
  const WORDS = {
    Law: 'L.', Review: 'Rev.', Journal: 'J.', Quarterly: 'Q.', University: 'U.', American: 'Am.', Political: 'Pol.', Politics: 'Pol.',
    Science: 'Sci.', Social: 'Soc.', Society: "Soc'y", Historical: 'Hist.', History: 'Hist.', Economic: 'Econ.', Economics: 'Econ.',
    Administrative: 'Admin.', Constitutional: 'Const.', Criminal: 'Crim.', Public: 'Pub.', Policy: "Pol'y", International: "Int'l",
    Comparative: 'Compar.', Business: 'Bus.', Technology: 'Tech.', Environmental: "Env't", Human: 'Hum.', Rights: 'Rts.', Civil: 'Civ.',
    Commentary: 'Comment.', Legislation: 'Legis.', Legislative: 'Legis.', Education: 'Educ.', Educational: 'Educ.', Annual: 'Ann.',
    Bulletin: 'Bull.', Labor: 'Lab.', Psychology: 'Psych.', Medical: 'Med.', Research: 'Rsch.', Modern: 'Mod.', State: 'St.', Federal: 'Fed.',
    Jurisprudence: 'Juris.', Association: "Ass'n", National: "Nat'l", Municipal: 'Mun.', Legal: 'Legal', Institute: 'Inst.',
    Boston: 'B.', Michigan: 'Mich.', Columbia: 'Colum.', Chicago: 'Chi.', Pennsylvania: 'Pa.', Virginia: 'Va.', Minnesota: 'Minn.',
    Harvard: 'Harv.', Stanford: 'Stan.', Georgetown: 'Geo.', Nebraska: 'Neb.', Kentucky: 'Ky.', Maryland: 'Md.', Marquette: 'Marq.',
    Villanova: 'Vill.', Buffalo: 'Buff.', Wyoming: 'Wyo.', Pacific: 'Pac.', Texas: 'Tex.', Carolina: 'C.', North: 'N.', South: 'S.',
    West: 'W.', Southern: 'S.', Western: 'W.', Indiana: 'Ind.', Iowa: 'Iowa', Ohio: 'Ohio', Pittsburgh: 'Pitt.', Cincinnati: 'Cin.',
    Washington: 'Wash.', George: 'Geo.', Florida: 'Fla.', Georgia: 'Ga.', California: 'Calif.', Southwestern: 'Sw.', Northwestern: 'Nw.',
    Supreme: 'Sup.', Court: 'Ct.', Catholic: 'Cath.', Missouri: 'Mo.', Louisiana: 'La.', Arkansas: 'Ark.', Kansas: 'Kan.', Albany: 'Alb.',
    Houston: 'Hous.', Temple: 'Temp.', Hastings: 'Hastings'
  };
  const NONENTITY = new Set(['J.', 'L.', 'Q.']);
  function spaceAbbr(s) {
    s = String(s || '').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
    s = s.replace(/\.(?=[A-Z][a-z'])/g, '. ').replace(/\b([A-Z])\.(?=[A-Z]\.)/g, '$1. ');   // "L.Rev." -> "L. Rev."; "U.L." -> "U. L."
    const tk = s.split(' '), out = [];
    for (const t of tk) {
      const p = out[out.length - 1];
      const single = x => /^(?:[A-Z]\.)+$/.test(x);
      if (p && single(t) && single(p)) {
        const pEnt = !NONENTITY.has(p.slice(-2)), tEnt = !NONENTITY.has(t);
        if (pEnt === tEnt) { out[out.length - 1] = p + t; continue; }
      }
      out.push(t);
    }
    return out.join(' ').replace(/ L\. Rev$/, ' L. Rev.');
  }
  /* One journal under successive names: [first volume of the name, name]. A third entry asks the reader to check the name. */
  const BY_VOL = {
    mcgeorgelr: [[47, 'U. Pac. L. Rev.'], [0, 'McGeorge L. Rev.']], wmitlr: [[42, 'Mitchell Hamline L. Rev.'], [0, 'Wm. Mitchell L. Rev.']],
    jmarlr: [[53, 'UIC L. Rev.', 1], [0, 'J. Marshall L. Rev.']]
  };
  function journal(id, name, siteAbbr, vol) {
    if (siteAbbr) return { jn: siteAbbr, warn: '' };
    if (BY_VOL[id]) { const r = BY_VOL[id].find(x => (+vol || 0) >= x[0]); return { jn: r[1], warn: r[2] || !+vol ? 'journal' : '' }; }
    if (HAND[id]) return { jn: HAND[id], warn: '' };
    let n = String(name || '').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
    if (!n) return { jn: '', warn: 'journal' };
    // names that are a repository's or another publication's, not this journal's
    const odd = /Repository|eCommons|bepress|Revista|Ecolog|Physics/i.test(n);
    n = n.replace(/^The /, '').replace(/:.*$/, '');
    // T13 keeps "Law" whole when it opens the name ("Law & Soc'y Rev.")
    const words = n.split(' ').map((w, i) => { const c = w[0] ? w[0].toUpperCase() + w.slice(1) : w; if (i === 0 && c === 'Law') return c; return WORDS[c] || (/^(of|on|and|for|the)$/i.test(w) ? (/^and$/i.test(w) ? '&' : '') : w); }).filter(Boolean);
    return { jn: spaceAbbr(words.join(' ')), warn: odd ? 'journal' : '' };
  }
  window.LexWriterCite = { SIGNALS, render, plain, runs: runsOf, html, text, tidy, caseShort, articleShort, authorList, opinionParen, authorName, repOf, journal, spaceAbbr };
})();
