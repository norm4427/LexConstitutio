/* Statutes > the United States Code (PLANS/statutes.md): every title, chapter and section, with the text, history, notes,
   cross references and the Supreme Court and circuit decisions on this site that cite each section.
   Routes: #/code (titles, search, most cited), #/code/<title> (outline), #/code/<title>/<section>[/<subsection path>]?tab=
   Data: data/usc/titles.js, data/usc/t<title>.js (outline), data/usc/cc.js (citing counts), data/usc/find.js (search index),
   and on the R2 mirror (public-domain government works and court opinions): usc/text/<title>/<shard>.js (section text and
   notes), usc/cites/<title>/<section>.js (citing references), usc/bycase/<group>.js (sections cited by each decision).
   Built by scripts/build_uscode.py and scripts/build_usc_cites.py. Loaded on first visit by app.js. */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, fmtDate } = C;
  const R2 = 'https://statutes.lexconstitutio.com/usc/';   // R2 bucket "statutes", gzip-encoded
  const RULES = { App: ['Fed. R. App. P.', 'Federal Rules of Appellate Procedure', 'frap'], Civil: ['Fed. R. Civ. P.', 'Federal Rules of Civil Procedure', 'frcp'],
    Evid: ['Fed. R. Evid.', 'Federal Rules of Evidence', 'fre'], Crim: ['Fed. R. Crim. P.', 'Federal Rules of Criminal Procedure', 'frcrmp'] };
  const COURTS = { sc: 'Supreme Court', ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.',
    ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  const KIND = { title: 'Title', subtitle: 'Subtitle', chapter: 'Chapter', subchapter: 'Subchapter', part: 'Part', subpart: 'Subpart', division: 'Division',
    book: 'Book', section: 'Section', subsection: 'Subsection', paragraph: 'Paragraph',
    subdivision: 'Subdivision', act: 'Act', article: 'Article', appendix: 'Appendix', amendment: 'Amendment', amendments: '', schedule: '', compiledAct: '', courtRules: '', reorganizationPlans: '' };
  const NOTE_ORDER = ['shortTitle', 'shortTitleOfAmendment', 'amendments', 'effectiveDate', 'effectiveDateOfAmendment', 'codification', 'referencesInText',
    'priorProvisions', 'historicalAndRevision', 'construction', 'definitions', 'savings', 'separability', 'constitutionality', 'transferOfFunctions', 'changeOfName'];
  const CFR = ['', 'General Provisions', 'Federal Financial Assistance', 'The President', 'Accounts', 'Administrative Personnel', 'Domestic Security', 'Agriculture', 'Aliens and Nationality', 'Animals and Animal Products', 'Energy', 'Federal Elections', 'Banks and Banking', 'Business Credit and Assistance', 'Aeronautics and Space', 'Commerce and Foreign Trade', 'Commercial Practices', 'Commodity and Securities Exchanges', 'Conservation of Power and Water Resources', 'Customs Duties', "Employees' Benefits", 'Food and Drugs', 'Foreign Relations', 'Highways', 'Housing and Urban Development', 'Indians', 'Internal Revenue', 'Alcohol, Tobacco Products and Firearms', 'Judicial Administration', 'Labor', 'Mineral Resources', 'Money and Finance: Treasury', 'National Defense', 'Navigation and Navigable Waters', 'Education', 'Panama Canal [Reserved]', 'Parks, Forests, and Public Property', 'Patents, Trademarks, and Copyrights', "Pensions, Bonuses, and Veterans' Relief", 'Postal Service', 'Protection of Environment', 'Public Contracts and Property Management', 'Public Health', 'Public Lands: Interior', 'Emergency Management and Assistance', 'Public Welfare', 'Shipping', 'Telecommunication', 'Federal Acquisition Regulations System', 'Transportation', 'Wildlife and Fisheries'];
  const PER = 50, CHUNK = 400;
  let RP = '';

  /* ------------------------------------------------------------ loading */
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('This statutory resource could not be loaded right now.')); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  const LOCALHOST = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  const local = (name, get) => {
    const q = `${name}.js?v=${window.LC_VER || ''}`;
    return LOCALHOST
      ? script(`data/usc/${q}`, get).catch(() => script(`${R2}data/${q}`, get))
      : script(`${R2}data/${q}`, get);
  };
  const titles = () => local('titles', () => window.USC_TITLES).then(T => { RP = (T.rp || '') + '&b=' + (T.built || ''); return T; });
  const outline = t => local('t' + t, () => (window.USC_T || {})[t]);
  const counts = () => local('cc', () => window.USC_CC).catch(() => ({}));
  const states = () => local('states', () => window.USC_STATES).then(mdCites).catch(() => ({}));
  // Maryland's articles arrive without the name each is cited by (Bluebook table T1.3)
  const MD = { ab: 'Alco. Bev. & Cannabis', ag: 'Agric.', bo: 'Bus. Occ. & Prof.', br: 'Bus. Reg.', ca: 'Corps. & Ass’ns', cj: 'Cts. & Jud. Proc.', cl: 'Com. Law', cp: 'Crim. Proc.', cr: 'Crim. Law', cs: 'Corr. Servs.',
    ec: 'Econ. Dev.', ed: 'Educ.', el: 'Elec. Law', en: 'Env’t', et: 'Est. & Trusts', fi: 'Fin. Inst.', fl: 'Fam. Law', gp: 'Gen. Prov.', hg: 'Health-Gen.', ho: 'Health Occ.', hs: 'Hous. & Cmty. Dev.', hu: 'Hum. Servs.',
    in: 'Ins.', le: 'Lab. & Empl.', lg: 'Local Gov’t', lu: 'Land Use', nr: 'Nat. Res.', ps: 'Pub. Safety', pu: 'Pub. Util.', rp: 'Real Prop.', sf: 'State Fin. & Proc.', sg: 'State Gov’t', sp: 'State Pers. & Pens.',
    tg: 'Tax-Gen.', tp: 'Tax-Prop.', tr: 'Transp.' };
  function mdCites(S) {
    ((S.md || {}).titles || []).forEach(x => { const n = MD[x.t.slice(2)]; if (!x.cite && n) x.cite = `Md. Code Ann., ${n}`; });
    return S;
  }
  const unconst = () => local('unconst', () => window.USC_UNCONST).catch(() => ({}));
  // sections with earlier editions and legislative history on file (scripts/build_usc_history.py, app-usc-history.js, app-leghist.js)
  // one list per title (h<title>.js)
  const histIndex = t => jur(t) || !/^\d+$/.test(t) ? Promise.resolve({ _s: new Set() })
    : local('h' + t, () => (window.USC_H || {})[t])
      .then(ks => ({ _s: new Set(ks.map(k => `${t}/${k}`)) })).catch(() => ({ _s: new Set() }));
  // constitution key "I-7" -> [, article label, section]; Oregon keys carry suffixes: XIF1-3 is Art. XI-F(1), § 3
  function CK(t, k) {
    const c = /^([IVXL]+[A-Z]?\d?)-(.+)$/.exec(k);
    if (!c) return c;
    return [c[0], t === 'orcons' && c[1] === 'VII' ? 'VII (Amended)' : ART(c[1]), c[2]];
  }
  const R2I = r => { let n = 0, p = 0; for (const ch of r.split('').reverse()) { const v = { I: 1, V: 5, X: 10, L: 50 }[ch] || 0; n += v < p ? -v : v; p = Math.max(p, v); } return n; };
  // [label, citation] of a constitution section: N.H. "Pt. I, Art. 15", Vt. "Ch. II, § 28", N.J. "Art. IV, § 7, ¶ 2", Ind./Kan. Arabic articles
  function consRef(J, c) {
    const a = c[1], m = J && J.cmode;
    const k = J && J.key === 'mt' ? c[2].replace(/^(\d+)0$/, '$1') : c[2];      // filed as 170, as the Montana Code numbers § 17
    if (m === 'nh') return [`Pt. ${a}, Art. ${k}`, `pt. ${a}, art. ${k}`];
    if (m === 'vt') return a === 'I' ? [`Ch. I, Art. ${k}`, `ch. I, art. ${k}`] : [`Ch. ${a}, § ${k}`, `ch. ${a}, § ${k}`];
    if (m === 'nj') {
      const q = /^(\d+A?)\.(\d+)$/.exec(k);
      if (q) return [`Art. ${a}, § ${q[1]}, ¶ ${q[2]}`, `art. ${a}, § ${q[1]}, ¶ ${q[2]}`];
      if ((J.cp || []).includes(a)) return [`Art. ${a}, ¶ ${k}`, `art. ${a}, ¶ ${k}`];
    }
    const n = J && J.carab && /^[IVXL]+$/.test(a) ? R2I(a) : J && J.key === 'ca' ? ART(a).replace('-', ' ') : ART(a);
    return [`Art. ${n}, § ${k}`, `art. ${n}, § ${k}`];
  }
  // constitutions added Dec 17 (J.cx): whole articles "III", parts "IVP1-3", amendments "AM80-1", schedules "SCH-3",
  // Kentucky sections "26A" (cmode sec), Massachusetts "P1-12" / "P2C1S1-4" / "AM-48" (cmode ma); [label, citation] or null
  function consX(J, k) {
    let m;
    // Illinois's Transition Schedule (J.sch, tocqueville_adapter.py): "SCH-6" is Transition Schedule, § 6
    if (J && J.sch && (m = /^SCH-(.+)$/.exec(k))) return [`${J.sch}, § ${m[1]}`, `${J.sch.toLowerCase().replace(/schedule$/, 'sched.')} § ${m[1]}`];
    // Kansas's Bill of Rights and Maryland's Declaration of Rights (scripts/cons_rights.py)
    if (J && (m = /^(BR|DR)-(\d+)$/.exec(k))) return m[1] === 'BR' ? [`Bill of Rts. § ${m[2]}`, `Bill of Rts. § ${m[2]}`] : [`Decl. of Rts. Art. ${m[2]}`, `Decl. of Rts. art. ${m[2]}`];
    // articles without sections and schedules, wherever they stand ("III", "SCH-3")
    if (J && (m = /^([IVXL]+)$/.exec(k))) { const a = J.carab ? R2I(k) : k; return [`Art. ${a}`, `art. ${a}`]; }
    if (J && !J.cx && (m = /^SCH-(.+)$/.exec(k))) return /^(mt|nd)$/.test(J.key) ? [`Transition Schedule, § ${m[1]}`, `transition sched. § ${m[1]}`] : [`Schedule, § ${m[1]}`, `sched. § ${m[1]}`];
    if (!J || !J.cx) return null;
    if (J.cmode === 'sec') return /^\d+[A-Z]?$/i.test(k) ? [`§ ${k}`, `§ ${k}`] : (m = /^SCH-(.+)$/.exec(k)) ? [`Schedule, § ${m[1]}`, `sched. § ${m[1]}`] : null;
    if (J.cmode === 'ma') {
      if ((m = /^P1-(\d+)$/.exec(k))) return [`Pt. 1, Art. ${m[1]}`, `pt. 1, art. ${m[1]}`];
      if ((m = /^P2C(\d+)S(\d+)-(\d+)$/.exec(k))) return [`Pt. 2, Ch. ${m[1]}, § ${m[2]}, Art. ${m[3]}`, `pt. 2, c. ${m[1]}, § ${m[2]}, art. ${m[3]}`];
      if ((m = /^P2C(\d+)-(\d+)$/.exec(k))) return [`Pt. 2, Ch. ${m[1]}, Art. ${m[2]}`, `pt. 2, c. ${m[1]}, art. ${m[2]}`];
      if ((m = /^AM-(\d+)$/.exec(k))) return [`Amend. Art. ${m[1]}`, `amend. art. ${m[1]}`];
      return null;
    }
    const n = a => J.carab ? R2I(a) : a === 'VI1' ? 'VI.I' : a;
    if ((m = /^AM(\d+)(?:-(.+))?$/.exec(k))) return m[2] ? [`Amend. ${m[1]}, § ${m[2]}`, `amend. ${m[1]}, § ${m[2]}`] : [`Amend. ${m[1]}`, `amend. ${m[1]}`];
    if ((m = /^SCH-(.+)$/.exec(k))) return [`Schedule, § ${m[1]}`, `sched. § ${m[1]}`];
    if ((m = /^([IVXL]+)P(\d)-(.+)$/.exec(k))) return [`Art. ${n(m[1])}, Pt. ${m[2]}, § ${m[3]}`, `art. ${n(m[1])}, pt. ${m[2]}, § ${m[3]}`];
    if ((m = /^(VI1)-(.+)$/.exec(k))) return [`Art. VI.I, § ${m[2]}`, `art. VI.I, § ${m[2]}`];
    if (k === 'VI1') return ['Art. VI.I', 'art. VI.I'];
    return null;
  }
  function ART(a) {
    let m;
    if (a === 'VIIO') return 'VII (Original)';
    if ((m = /^XII(\d)$/.exec(a))) return m[1] === '0' ? 'XI-I' : `XI-I(${m[1]})`;      // XII0: Maryland's Article XI-I
    if ((m = /^XI([A-HJ-Q])(\d)?$/.exec(a))) return `XI-${m[1]}${m[2] ? `(${m[2]})` : ''}`;
    if ((m = /^([IVXL]*[IVX])([A-H])$/.exec(a))) return `${m[1]}-${m[2]}`;
    return a;
  }
  const UNC = (t, k) => (window.USC_UNCONST || {})[`${t}/${k}`];
  const holdings = () => local('holdings', () => window.USC_HOLD).catch(() => ({}));
  function holdHtml(rows) {
    if (!rows || !rows.length) return '';
    return `<div class="code-hold"><h2>Supreme Court holdings on this section <small>(as stated by the Court, supremecourt.gov)</small></h2>${rows.slice(0, 6).map(r => `<p><a href="#/case/${esc(r[0])}">${esc(r[1])}</a> (${r[2]}): ${esc(r[3])}</p>`).join('')}${rows.length > 6 ? `<p class="muted-line">And ${rows.length - 6} more; see Notes of decisions.</p>` : ''}</div>`;
  }
  function flagHtml(rows) {
    if (!rows || !rows.length) return '';
    return `<div class="code-flag" role="note"><b>⚑ Held unconstitutional in whole or in part by the Supreme Court</b>${rows.map(r => `<p>${r[1] ? `<a href="#/case/${esc(r[1])}">${esc(r[0])}</a>` : esc(r[0])} (${r[2]})${r[5] ? ` · ${esc(r[5])}` : ''}: ${esc(r[4])}</p>`).join('')}<small>From the Constitution Annotated’s Table of Laws Held Unconstitutional in Whole or in Part (Congressional Research Service). The holding may reach only part of the section, and the text shown may have been amended since.</small></div>`;
  }
  const jur = t => {
    const m = /^([a-z]{2})([\w.]+)$/.exec(t || '');
    const J = m && window.USC_STATES && window.USC_STATES[m[1]] ? Object.assign({ key: m[1], num: m[1] === 'me' ? m[2].toUpperCase().replace(/([A-Z])$/, '-$1') : m[2].toUpperCase() }, window.USC_STATES[m[1]]) : null;
    if (J?.key === 'la' && jt(J, t).art) Object.assign(J, { codes: 1, short: 'Louisiana' });
    return J;
  };
  const jt = (J, t) => (J.titles || []).find(x => x.t === t) || {};
  const tlab = (J, t) => J.codes || /cons$/.test(t) ? (jt(J, t).h || J.num) : `${J.tl || 'Title'} ${J.num}`;
  const tname = t => { const J = jur(t); return J ? (J.codes ? (jt(J, t).cite || J.short + ' ' + J.num) : `${J.short} ${J.tl || 'Title'} ${J.num}`) : `Title ${t.replace(/a$/, ' App.')}`; };
  const shard = (t, n) => script(`${R2}text/${t}/${n}.js?rp=${RP}${jur(t) ? '&s=' + (window.LC_VER || '') : ''}`, () => (window.USC_S || {})[`${t}/${n}`])
    .then(S => jur(t) || !S ? S : C.loadScriptOnce('app-code-notes.js').then(() => { Object.values(S).forEach(x => { if (x) { window.LexCodeNotes.lift(x); (x.versions || []).forEach(window.LexCodeNotes.lift); } }); return S; }, () => S));
  const CV = () => window.USC_CV || '';
  // Mirror build_usc_cites.cite_path. Public citations and section URLs stay unchanged.
  const citeFile = k => String(k).split('/').map(x => encodeURIComponent(x.replace(/~/g, '~~').replace(/:/g, '~3A'))).join('/');
  const cites = (t, k) => script(`${R2}cites/${t}/${citeFile(k)}.js?cv=${CV()}`, () => (window.USC_C || {})[`${t}/${k}`]);
  const citeChunk = (t, k, i) => i === 0 ? cites(t, k).then(x => x.sn) : script(`${R2}cites/${t}/${citeFile(k)}.${i}.js?cv=${CV()}`, () => (window.USC_CS || {})[`${t}/${k}/${i}`]);
  const regs = t => local('r' + t, () => (window.USC_R || {})[t]).catch(() => ({}));
  // law review articles that cite each section (scripts/article_statutes.py; data/stat-art/ on the site itself)
  const artIndex = () => script(window.lcUrl(`data/stat-art/index.js`), () => window.STAT_ART_INDEX).catch(() => ({ t: {} }));
  const artCites = t => artIndex().then(I => I.t && I.t[t] ? script(window.lcUrl(`data/stat-art/t-${encodeURIComponent(t)}.js`), () => (window.STAT_ART || {})[t]) : {}).catch(() => ({}));
  // state constitutions: the decisions of the state's high court citing each section (scripts/build_state_const_cites.py; site-data/state-const/, served from R2)
  const isCons = t => /^[a-z]{2}cons$/.test(t);
  const consIndex = t => isCons(t) ? script(window.lcUrl(`data/state-const/index.js`), () => window.STATE_CONST_IX).then(I => I[t.slice(0, 2)] || null).catch(() => null) : Promise.resolve(null);
  const consCites = (t, k) => script(`${C.bulkUrl(`state-const/${t.slice(0, 2)}/${encodeURIComponent(k)}.js`)}?v=${window.LC_VER || ''}`, () => (window.STATE_CONST_CITES || {})[`${t.slice(0, 2)}/${k}`]);
  const byCase = g => script(`${R2}bycase/${encodeURIComponent(g)}.js?cv=${CV()}`, () => (window.USC_BC || {})[g]);
  // acts of Congress: names, act pages and the act each section belongs to (app-acts.js)
  const acts = () => window.LEX_ACTS_OFF ? Promise.reject(new Error('Acts of Congress data is not published yet')) : C.loadScriptOnce('app-acts.js').then(() => window.LexActs);

  /* ------------------------------------------------------------ labels */
  const rule = k => /^(App|Civil|Evid|Crim)-(.+)$/.exec(k);
  // the supplemental rules after Federal Rule of Civil Procedure 87: A to G (admiralty and forfeiture), SS1 to SS8 (Social Security review)
  const supp = r => r[1] === 'Civil' && /^(?:[A-G]|SS\d)$/.test(r[2]);
  function label(t, k) {
    if (/^vt\d+appendix$/.test(t)) return 'Ch. ' + k.replace('/', ', § ');
    const r = rule(k);
    if (r) return supp(r) ? (r[2].startsWith('SS') ? 'Social Security Rule ' : 'Supplemental Rule ') + r[2].replace('SS', '') : 'Rule ' + r[2];
    if (/^plan-/.test(k)) return 'Reorganization Plan ' + k.slice(5);
    if (/^[a-z]{2}cons$/.test(t)) { if (k === 'Preamble') return 'Preamble'; const x = consX(jur(t), k); if (x) return x[0]; const c = CK(t, k); if (c) return consRef(jur(t), c)[0]; }
    { const J = jur(t); if (J && J.codes && jt(J, t).art) return 'Art. ' + k; }
    return '§ ' + k;
  }
  function cite(t, k, sub) {
    const r = rule(k), s = sub ? sub.split('/').map(x => `(${x})`).join('') : '';
    if (r) return `${RULES[r[1]][0]} ${supp(r) ? (r[2].startsWith('SS') ? 'Supp. Soc. Sec. R. ' : 'Supp. R. ') + r[2].replace('SS', '') : r[2]}${s}`;
    const J = jur(t);
    if (/^vt\d+appendix$/.test(t)) return jt(J, t).cite + ' ' + label(t, k) + s;
    if (J?.key === 'me' && !/cons$/.test(t)) return jt(J, t).num + ' M.R.S. \u00a7 ' + k + s;
    if (J && J.codes) {
      const c = CK(t, k), jc = jt(J, t).cite || J.cite;
      const x = /cons$/.test(t) && consX(J, k);
      if (x) return `${jc} ${x[1]}${s}`;
      if (/cons$/.test(t)) return k === 'Preamble' ? `${jc} pmbl.` : c ? `${jc} ${consRef(J, c)[1]}${s}` : `${jc} § ${k}${s}`;
      return `${jc} ${jt(J, t).art ? 'art.' : jt(J, t).bare ? '' : '§'} ${k}${s}`.replace(/ {2,}/g, ' ');
    }
    if (J && J.const && /cons$/.test(t) && k === 'Preamble') return `${J.const} pmbl.`;
    if (J && J.const && /cons$/.test(t)) { const x = consX(J, k); if (x) return `${J.const} ${x[1]}${s}`; const c = CK(t, k); if (c) return `${J.const} ${consRef(J, c)[1]}${s}`; }
    if (J) return `${J.cite} ${k}${s}`;
    return `${t.replace(/a$/i, '')} U.S.C. ${/^plan-/.test(k) ? 'App. ' + k : '§ ' + k}${s}`;
  }
  const hDate = d => /^\d{4}$/.test(d || '') ? d : fmtDate(d);
  const secHref = (t, k, sub, tab) => hashFor(`code/${t}/${String(k).replace(/\//g, '%2F')}` + (sub ? '/' + sub : ''), { tab });
  const refHref = r => { const i = r.indexOf('/'); return secHref(r.slice(0, i), r.slice(i + 1)); };
  const refCite = r => { const i = r.indexOf('/'); return cite(r.slice(0, i), r.slice(i + 1)); };
  const SMALL = new Set('a an and as at by for from in into of on or the to under with nor but per via'.split(' '));
  function tcase(s) {
    if (!s || /[a-z]/.test(s)) return s || '';
    return s.toLowerCase().replace(/[a-z][a-z'’]*/g, (w, i) => (i && SMALL.has(w) ? w : w[0].toUpperCase() + w.slice(1)))
      .replace(/\b(Ii|Iii|Iv|Vi|Vii|Viii|Ix|Xi|Xii|Usc|Fbi|Nasa|Dc)\b/g, w => w.toUpperCase());
  }
  const nodeLabel = n => n[1] ? [KIND[n[0]] || '', n[0] === 'article' ? ART(n[1]) : n[1]].filter(Boolean).join(' ') : '';
  const caseHref = r => r[0] === 'sc' ? `#/case/${r[1]}` : `#/circuit/${r[0]}/${(r[2] || '').slice(0, 4)}/${r[1]}`;
  const depth = m => m >= 10 ? 4 : m >= 4 ? 3 : m >= 2 ? 2 : 1;
  const bars = m => `<span class="usc-depth d${depth(m)}" title="Cited ${m} time${m === 1 ? '' : 's'} in the opinion">${'<i></i>'.repeat(4)}</span>`;
  const subLabel = p => p ? p.split('/').map(x => `(${x})`).join('') : '';
  const fail = () => {
    app.innerHTML = `<div class="ui-error-card">
      <h1>Statutes couldn’t load</h1>
      <p>The data for this page did not load. Check your connection and try again.</p>
      <div class="ui-error-actions">
        <button type="button" class="btn btn-primary" onclick="location.reload()">Try again</button>
        <a class="btn btn-ghost" href="#/statutes">Major federal statutes</a>
        <a class="btn btn-ghost" href="#/">Go home</a>
      </div>
    </div>`;
  };

  // flatten one title's outline: leaves in order, each with its chain of parent nodes
  const flatCache = {};
  function flat(T) {
    if (flatCache[T.t]) return flatCache[T.t];
    const leaves = [], at = {};
    (function walk(nodes, path) {
      for (const n of nodes) {
        if (Array.isArray(n[3])) walk(n[3], path.concat([n]));
        else { at[n[0]] = leaves.length; leaves.push({ k: n[0], h: n[1], st: n[2], sh: n[3], path }); }
      }
    })(T.tree, []);
    return (flatCache[T.t] = { leaves, at });
  }
  const rangeOf = n => {
    const ks = []; (function w(x) { for (const c of x[3]) Array.isArray(c[3]) ? w(c) : ks.push(c[0]); })(n);
    return ks;
  };

  /* ------------------------------------------------------------ #/code */
  function head(crumbs, h1, intro, extra) {
    const tabs = C.codeTabs ? C.codeTabs() : '';
    return `<div class="page-head">
      <div class="crumbs"><a href="#/">Home</a><span>/</span>${crumbs}</div>
      <h1>${h1}</h1>${intro ? `<p>${intro}</p>` : ''}${extra || ''}
      ${tabs}
    </div>`;
  }

  function viewHome(params) {
    Promise.all([titles(), counts(), states()]).then(([T, , ST]) => {
      const q = (params.get('q') || '').trim();
      const tot = T.titles.reduce((a, x) => a + x.live, 0);
      const top = (window.USC_TOP || []).slice(0, 30);
      app.innerHTML = `<div class="fade-in">${head('<span>Statutes</span>', 'United States Code',
        `All ${T.titles.filter(x => !/a$/.test(x.t)).length} titles of federal statutory law, ${fmt(tot)} sections in force, and the Federal Rules of Civil and Criminal Procedure, Appellate Procedure and Evidence, current through Pub. L. ${esc(T.through)}${T.date ? ` (${esc(T.date)})` : ''}. Each section shows its text, its history, the official notes, cross references, and the Supreme Court and circuit decisions on this site that cite it. The Supreme Court&rsquo;s own Rules and filing guides are under <a href="#/library/court">Supreme Court &rsaquo; Rules &amp; guides</a>.`)}
        <section class="section code-home">
          <form class="code-search" data-code-search><input type="search" name="q" class="input" value="${esc(q)}" placeholder="A citation (42 USC 1983, FRCP 12) or words from a heading or an act's name" aria-label="Search the U.S. Code"><button class="btn btn-primary">Search</button></form>
          <div id="code-results"></div>
          <div class="code-cols">
            <div><h2>United States Code titles</h2><div class="code-titles">${T.titles.map(x => `<a class="code-title" href="#/code/${esc(x.t)}"><b>${esc(x.t.replace(/a$/, ' App.'))}</b><span>${esc(tcase(x.h))}</span><em>${fmt(x.live)} section${x.live === 1 ? '' : 's'}${x.pos ? ' · <abbr title="Enacted as positive law: the title itself is the law">positive law</abbr>' : ''}</em></a>`).join('')}</div></div>
            ${top.length ? `<aside><h2>Most cited on this site</h2><ol class="code-top">${top.map(([k, h, sc, ca]) => `<li><a href="${refHref(k)}"><b>${esc(refCite(k))}</b> <span>${esc(h)}</span></a><em>${sc ? `${fmt(sc)} Supreme Court · ` : ''}${fmt(ca)} circuit</em></li>`).join('')}</ol></aside>` : ''}
          </div>
          <p class="attrib">${esc(T.src)} Release point ${esc(T.rp)}. Citing decisions: Supreme Court and federal courts of appeals opinions on this site (Caselaw Access Project, supremecourt.gov, CourtListener bulk data; public domain), matched by citation.</p>
        </section></div>`;
      const f = app.querySelector('[data-code-search]');
      f.addEventListener('submit', e => { e.preventDefault(); const v = f.q.value.trim(); const go = parseCite(v); if (go) location.hash = go; else location.hash = hashFor('code', { q: v || undefined }); });
      if (q) search(q, document.getElementById('code-results'));
    }).catch(fail);
  }

  /* citations typed into the search box: "42 USC 1983", "42 U.S.C. § 2000e-2(a)(1)", "FRCP 12(b)(6)", "Fed. R. Evid. 403", "FRE 403" */
  function parseCite(v) {
    // a public law: its act page (app-acts.js)
    const pl = /^(?:pub(?:lic)?\.?\s*l(?:aw)?\.?|p\.?\s?l\.?)\s*(?:no\.?\s*)?(\d{2,3})\s*[-–‑]\s*(\d{1,4})$/i.exec(String(v || '').trim());
    if (pl && !window.LEX_ACTS_OFF) return `#/act/pl-${+pl[1]}-${+pl[2]}`;
    const cplr = window.USC_STATES?.ny && /^(?:N\.?\s?Y\.?\s*)?C\.?\s?P\.?\s?L\.?\s?R\.?\s*(?:§+|rule|sec(?:tion|\.)?)?\s*(\d{3,5}(?:-[a-z])?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(String(v || '').trim());
    if (cplr) return secHref('nycvp', cplr[1].toUpperCase(), (cplr[2].match(/\w+/g) || []).join('/'));
    let m = /^(\d{1,2}[aA]?)\s*(?:U\.?\s?S\.?\s?C\.?(?:\s?A\.?)?|USC|usc)\s*(?:§+|sec(?:tion|\.)?)?\s*(\d+[a-zA-Z]*(?:[-–]\d+[a-zA-Z]*)*)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (m) return secHref(m[1].toLowerCase(), m[2].replace('–', '-'), (m[3].match(/\w+/g) || []).join('/'));
    const la = /^(?:La\.?|Louisiana)\s*(?:(C\.?\s*C\.?|Civ(?:il)?\.?\s*Code)|(C\.?\s*C\.?\s*P\.?|Code\s*(?:of\s*)?Civ(?:il)?\.?\s*Proc(?:edure)?\.?)|(C\.?\s*Cr\.?\s*P\.?|Code\s*(?:of\s*)?Crim(?:inal)?\.?\s*Proc(?:edure)?\.?)|(C\.?\s*E\.?|Code\s*(?:of\s*)?Evid(?:ence)?\.?)|(Ch\.?\s*C\.?|Child(?:ren['’]s)?\.?\s*Code))(?:\s*Ann\.?)?,?\s*art(?:icle)?s?\.?\s*(201-300|\d+(?:\.\d+)*)(?![\w–‑-]|\.\d)((?:\s?\(\w{1,6}\))*)$/i.exec(v);
    if (la && window.USC_STATES?.la) {
      const t = ['lacc', 'laccp', 'laccrp', 'lace', 'lachc'].find((_, i) => la[i + 1]);
      if (jt(window.USC_STATES.la, t).art) return secHref(t, la[6], (la[7].match(/\w+/g) || []).join('/'));
    }
    let d = /^d\.?\s?c\.?\s?(?:official\s)?code(?:\s?ann\.?)?\s*§*\s*(\d{1,2}[a-z]?)-(\d+(?:\.\d+)*[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('dc' + d[1].toLowerCase(), `${d[1].toUpperCase()}-${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    d = /^(?:va\.?\s?code(?:\s?ann\.?)?|virginia\s+code|code\s+of\s+virginia)\s*§*\s*(\d{1,2}(?:\.\d{1,2}[a-z]?)?)-(\d+(?:\.\d+)*(?::\d+)?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('va' + d[1].toLowerCase(), `${d[1].toUpperCase()}-${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    d = /^(?:mich(?:igan|\.)?\s*comp(?:iled|\.)?\s*laws(?:\s*ann(?:otated|\.)?)?|m\.?c\.?l\.?a?\.?)\s*§*\s*(\d{1,3})\.(\d+[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('mi' + d[1], `${d[1]}.${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    d = /^mich(?:igan|\.)?\s*const(?:itution|\.)?(?:\s*of\s*1963)?,?\s*art(?:icle|\.)?\s*([ivxl]+)\s*,?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d+[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('micons', `${d[1].toUpperCase()}-${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    const UT = window.USC_STATES && window.USC_STATES.ut;
    d = UT && /^(?:utah\s+code(?:\s+ann(?:otated|\.)?)?|u\.\s?c\.\s?a\.)\s*§*\s*(\d{1,2}[a-z]?)-(\d{1,3}[a-z]?)-(\d{1,4}(?:\.\d{1,2})?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('ut' + d[1].toLowerCase(), `${d[1].toUpperCase()}-${d[2].toLowerCase()}-${d[3]}`, (d[4].match(/\w+/g) || []).join('/'));
    d = UT && /^utah\s+const(?:itution|\.)?,?\s+art(?:icle|\.)?\s+([ivxl]+)\s*,?\s*(?:§|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)\s*$/i.exec(v);
    if (d) return secHref('utcons', `${d[1].toUpperCase()}-${d[2].toLowerCase()}`);
    const WA = window.USC_STATES && window.USC_STATES.wa;
    d = WA && /^(?:rcwa?|wash(?:ington|\.)?\s*rev(?:ised|\.)?\s*code(?:\s*ann(?:otated|\.)?)?|revised\s+code\s+of\s+washington)\s*§*\s*(\d{1,2}[a-z]?)\.(\d{1,3}[a-z]?)\.(\d{1,4}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('wa' + d[1].toLowerCase(), `${d[1].toUpperCase()}.${d[2].toUpperCase()}.${d[3].toUpperCase()}`, (d[4].match(/\w+/g) || []).join('/'));
    d = WA && /^wash(?:ington|\.)?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('wacons', `${/^\d/.test(d[1]) ? ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX', 'XXXI', 'XXXII'][+d[1]] || d[1] : d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    const OR = window.USC_STATES && window.USC_STATES.or;
    d = OR && /^(?:ors|or(?:egon|e?\.)?\s*rev(?:ised|\.)?\s*stat(?:utes|\.)?(?:\s*ann(?:otated|\.)?)?)\s*§*\s*(\d{1,3}[a-z]?)\.(\d{3,4}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d && OR.chmap && OR.chmap[d[1].toUpperCase()]) return secHref('or' + OR.chmap[d[1].toUpperCase()], `${d[1].toUpperCase()}.${d[2].toUpperCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    d = OR && /^or(?:egon|e?\.)?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+)(?:-([a-q])(?:\((\d)\))?)?\s*(?:\((amended|original)\))?\s*,?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('orcons', `${d[1].toUpperCase()}${(d[2] || '').toUpperCase()}${d[3] || ''}${/^o/i.test(d[4] || '') ? 'O' : ''}-${d[5].toLowerCase()}`, (d[6].match(/\w+/g) || []).join('/'));
    const FL = window.USC_STATES && window.USC_STATES.fl;
    d = FL && (/^(?:fl(?:orida|a.?)\s*stat(?:utes|\.)?(?:\s*ann(?:otated|\.)?)?|f\.?\s?s\.?(?:\s?a\.?)?)\s*,?\s*(?:§+|sec(?:tion|\.)?|s\.)?\s*(\d{1,4})\.(\d{2,6})((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v) || /^(?:§+|sec(?:tion|\.)?|s\.)?\s*(\d{1,4})\.(\d{2,6})((?:\s?\(\w{1,6}\))*)\s*,?\s*(?:fl(?:orida|a.?)\s*stat(?:utes|\.)?|f\.?\s?s\.?)\s*(?:\(\d{4}\))?$/i.exec(v));
    if (d && FL.chmap && FL.chmap[String(+d[1])]) return secHref('fl' + FL.chmap[String(+d[1])], `${+d[1]}.${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    const FLR = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'];
    d = FL && (/^fl(?:orida|a.?)\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v) || /^art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*,?\s*fl(?:orida|a.?)\s*const(?:itution|\.)?\s*$/i.exec(v));
    if (d) return secHref('flcons', `${/^\d/.test(d[1]) ? FLR[+d[1]] || d[1] : d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    const NC = window.USC_STATES && window.USC_STATES.nc;
    d = NC && /^(?:n\.?\s?c\.?\s?g\.?\s?s\.?(?:\s?a\.?)?|n\.?\s?c\.?\s*gen(?:eral|\.)?\s*stat(?:utes|\.)?(?:\s*ann(?:otated|\.)?)?|g\.\s?s\.)\s*§*\s*(\d{1,3}[a-z]{0,2})-(\d+(?:-\d+)?(?:\.\d+)*[a-z]{0,2})((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('nc' + d[1].toLowerCase(), `${d[1].toUpperCase()}-${d[2].toUpperCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    d = NC && /^n\.?\s?c\.?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+)\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('nccons', `${d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    const WIJ = window.USC_STATES && window.USC_STATES.wi;
    d = WIJ && /^(?:wis(?:consin|\.)?\s*stat(?:utes|s?\.)(?:\s*ann(?:otated|\.)?)?)\s*§*\s*(\d{1,3})\.(\d{2,5})((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('wi' + +d[1], `${+d[1]}.${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    d = WIJ && /^(?:§+|sec(?:tion|\.)?|s\.)?\s*(\d{1,3})\.(\d{2,5})((?:\s?\(\w{1,6}\))*)\s*,?\s*(?:wis(?:consin|\.)?\s*)?stats?\.?\s*$/i.exec(v);
    if (d) return secHref('wi' + +d[1], `${+d[1]}.${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    d = WIJ && /^wis(?:consin|\.)?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+)\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('wicons', `${d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    const NVJ = window.USC_STATES && window.USC_STATES.nv;
    d = NVJ && /^(?:n\.?\s?r\.?\s?s\.?|nev(?:ada|\.)?\s*rev(?:ised|\.)?\s*stat(?:utes|\.)?(?:\s*ann(?:otated|\.)?)?)\s*§*\s*(\d{1,3}[a-z]?)\.(\d{1,10}[a-z]{0,2})((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d && NVJ.chmap && NVJ.chmap[d[1].toUpperCase()]) return secHref('nv' + NVJ.chmap[d[1].toUpperCase()], `${d[1].toUpperCase()}.${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    d = NVJ && /^nev(?:ada|\.)?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('nvcons', `${/^\d/.test(d[1]) ? ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX'][+d[1]] || d[1] : d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    const ROMX = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX'];
    const stateRef = v.replace(/[–‑]/g, '-')
      .replace(/^§\s*([\d.]+(?:-\d+)?(?:\(\w+\))*)\s*,?\s*RSMo\.?$/i, 'RSMo $1');
    d = /^(K\.?\s*R\.?\s*S\.?|(?:Ky\.?|Kentucky)\s*Rev(?:ised|\.)?\s*Stat(?:utes|s?\.?)|RSMo\.?|(?:Mo\.?|Missouri)\s*Rev(?:ised|\.)?\s*Stat(?:utes|s?\.?)|Revised Statutes of Missouri)(?:\s*Ann(?:otated|\.)?)?,?\s*§*\s*(\d+[a-z]?)\.(\d+[a-z]?(?:-\d+[a-z]?)?)(\.\d{1,3})?((?:\s?\(\w{1,6}\))*)$/i.exec(stateRef);
    if (d) {
      const ky = /^k/i.test(d[1]), state = window.USC_STATES?.[ky ? 'ky' : 'mo'];
      const chapter = d[2].toUpperCase(), title = state?.chmap?.[chapter];
      const path = ((d[4] || '') + d[5]).match(/\w+/g) || [];
      if (title && !(ky && d[4])) return secHref(title, chapter + '.' + d[3].toUpperCase(), path.join('/'));
    }
    d = /^(?:wyo(?:ming|\.)?\s*stat(?:utes|s?\.)?(?:\s*ann(?:otated|\.)?)?|w\.?\s*s\.?)\s*§*\s*(\d+(?:\.1)?)-(\d+(?:\.a)?)-(\d+(?:\.\d+)?[a-z]?)((?:\s?\(\w{1,6}\))*)$/i.exec(stateRef);
    if (d && window.USC_STATES?.wy) return secHref('wy' + d[1], [d[1], d[2].toUpperCase(), d[3].toUpperCase()].join('-'), (d[4].match(/\w+/g) || []).join('/'));
    d = /^neb(?:r(?:aska)?)?\.?\s*rev(?:ised|\.)?\s*stat(?:utes|s?\.)?(?:\s*ann(?:otated|\.)?)?\s*§*\s*(\d{1,2})-(\d+(?:,\d{3})?(?:\.\d+)?)((?:\s?\(\w{1,6}\))*)$/i.exec(stateRef);
    if (d && window.USC_STATES?.ne) return secHref('ne' + d[1], d[1] + '-' + d[2], (d[3].match(/\w+/g) || []).join('/'));
    const maineRef = stateRef.replace(/^(?:Me\.?|Maine)\s*Rev(?:ised|\.)?\s*Stat(?:utes|s?\.?)(?:\s*Ann(?:otated|\.)?)?,?\s*tit(?:le|\.)\s*(\d{1,2}(?:-?[a-z])?),?\s*/i, '$1 M.R.S. ');
    d = /^(\d{1,2}(?:-?[a-z])?)\s*(?:m\.?\s?r\.?\s?s\.?(?:\s?a\.?)?|me\.?\s*rev\.?\s*stat\.?(?:\s*ann\.?)?)\s*§*\s*([0-9]+(?:-[a-z0-9]+)*)((?:\s?\([\w-]+\))*)$/i.exec(maineRef);
    if (d && window.USC_STATES?.me) {
      const title = 'me' + d[1].replace('-', '').toLowerCase();
      if (window.USC_STATES.me.titles.some(x => x.t === title)) return secHref(title, d[2].toUpperCase(), (d[3].match(/[\w-]+/g) || []).join('/'));
    }
    const MNJ = window.USC_STATES && window.USC_STATES.mn;
    d = MNJ && /^(?:minn(?:esota|\.)?\s*stat(?:utes|s?\.)?(?:\s*ann(?:otated|\.)?)?|m\.?\s?s\.?\s?a\.?)\s*§*\s*(\d{1,3}[a-z]?)\.(\d{1,5}(?:-\d{1,3})?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d && MNJ.chmap && MNJ.chmap[d[1].toUpperCase()]) return secHref(MNJ.chmap[d[1].toUpperCase()], `${d[1].toUpperCase()}.${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    d = MNJ && /^minn(?:esota|\.)?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('mncons', `${/^\d/.test(d[1]) ? ROMX[+d[1]] || d[1] : d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    const CTJ = window.USC_STATES && window.USC_STATES.ct;
    d = CTJ && /^(?:conn(?:ecticut|\.)?\s*gen(?:eral|\.)?\s*stat(?:utes|s?\.)?(?:\s*ann(?:otated|\.)?)?|c\.\s?g\.\s?s\.(?:\s?a\.?)?|general\s+statutes)\s*§*\s*(\d{1,3}[a-z]{0,2})-(\d{1,4}[a-z]{0,2})((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('ct' + d[1].toLowerCase(), `${d[1].toLowerCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    d = CTJ && /^conn(?:ecticut|\.)?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2})((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('ctcons', `${/^\d/.test(d[1]) ? ROMX[+d[1]] || d[1] : d[1].toUpperCase()}-${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    const PAJ = window.USC_STATES && window.USC_STATES.pa;
    d = PAJ && /^(\d{1,2})\s*pa\.?\s?(?:c\.\s?s\.|cons\.\s?stat\.)(?:\s?a(?:nn)?\.?)?\s*§*\s*(\d{1,5}(?:\.\d{1,3})?[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('pa' + +d[1], d[2].toUpperCase(), (d[3].match(/\w+/g) || []).join('/'));
    d = PAJ && /^pa\.?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)\s*(\d{1,2}(?:\.\d)?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d) return secHref('pacons', `${/^\d/.test(d[1]) ? ROMX[+d[1]] || d[1] : d[1].toUpperCase()}-${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
    const IA = window.USC_STATES && window.USC_STATES.ia;
    d = IA && /^(?:iowa\s+code(?:\s+ann(?:otated|\.)?)?|i\.\s?c\.\s?a\.)\s*§*\s*(\d{1,3}[a-z]{0,2})\.(\d{1,4}[a-z]{0,2})((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
    if (d && IA.chmap && IA.chmap[d[1].toUpperCase()]) return secHref('ia' + IA.chmap[d[1].toUpperCase()], `${d[1].toUpperCase()}.${d[2].toUpperCase()}`, (d[3].match(/\w+/g) || []).join('/'));
    const CA = window.USC_STATES && window.USC_STATES.ca;
    if (CA) {
      d = /^cal(?:ifornia|\.)?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+(?:\s?[a-d])?)\s*,?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d+(?:\.\d+)?[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
      if (d) return secHref('cacons', `${d[1].replace(/\s/g, '').toUpperCase()}-${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
      d = /^(?:cal(?:ifornia|\.)?\s*)?(.*?code.*?|code of civil procedure|code civ\.? proc\.?)\s*(?:ann\.?)?\s*(?:§+|sec(?:tion|\.)?)\s*(\d+(?:\.\d+)*[a-z]?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
      if (d) {
        const norm = x => x.toLowerCase().replace(/^cal(ifornia|\.)?\s*/, '').replace(/&/g, ' and ').replace(/[^a-z ]/g, ' ').split(/\s+/).filter(w => w.length > 1 && w !== 'code' && w !== 'of' && w !== 'ann' && w !== 'and');
        const want = norm(d[1]);
        const hit = want.length && CA.titles.find(x => [x.h, x.cite || ''].some(n => { const have = norm(n); return have.length === want.length && have.every((w, i) => w.startsWith(want[i]) || want[i].startsWith(w)); }));
        if (hit) return secHref(hit.t, d[2], (d[3].match(/\w+/g) || []).join('/'));
      }
    }
    const TXJ = window.USC_STATES && window.USC_STATES.tx;
    if (TXJ) {
      d = /^tex(?:as|\.)?\s*const(?:itution|\.)?(?:\s?ann\.?)?,?\s*art(?:icle|\.)?\s*([ivxl]+|\d{1,2})\s*,?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d{1,3}(?:-?[a-z](?:-\d)?)?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
      if (d) { const R = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII']; return secHref('txcons', `${/^\d/.test(d[1]) ? R[+d[1]] || d[1] : d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/')); }
      d = /^(?:tex(?:as|\.)?\s*|v\.?\s?t\.?\s?c\.?\s?a\.?,?\s*|vernon['’]s\s+(?:ann(?:otated|\.)?\s*)?(?:tex(?:as|\.)?\s*)?)(.*?code.*?)\s*(?:ann\.?)?\s*(?:§+|sec(?:tion|\.)?|art(?:icle|\.)?)?\s*(\d+[a-z]{0,2})\.(\d+[a-z]?(?:-\d+)?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
      if (d) {
        const normT = x => x.toLowerCase().replace(/^(?:tex(?:as|\.)?|v\.?\s?t\.?\s?c\.?\s?a\.?,?)\s*/, '').replace(/&/g, ' and ').replace(/[^a-z ]/g, ' ').split(/\s+/).filter(w => w.length > 1 && w !== 'code' && w !== 'of' && w !== 'ann' && w !== 'and');
        const want = normT(d[1]);
        const hit = want.length && TXJ.titles.find(x => x.t !== 'txcons' && [x.h, x.cite || ''].some(n => { const have = normT(n); return have.length === want.length && have.every((w, i) => w.startsWith(want[i]) || want[i].startsWith(w)); }));
        if (hit) return secHref(hit.t, `${d[2].toUpperCase()}.${d[3].toLowerCase()}`, (d[4].match(/\w+/g) || []).join('/'));
      }
    }
    const NYJ = window.USC_STATES && window.USC_STATES.ny;
    if (NYJ) {
      const nysub = x => (x.match(/\w+/g) || []).join('/');
      d = /^n\.?\s?y\.?\s*const(?:itution|\.)?,?\s*art(?:icle|\.)?\s*([ivxl]+)\s*,?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d{1,2}(?:-[a-z])?)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
      if (d) return secHref('nycons', `${d[1].toUpperCase()}-${d[2].toLowerCase()}`, nysub(d[3]));
      d = /^(?:n\.?\s?y\.?\s*)?(?:mckinney['’]?s\s*)?(.+?)\s*(?:§+|sec(?:tion|\.)?|rule)?\s*(\d[0-9A-Za-z.\-]*)((?:\s?\(\w{1,6}\))*)\s*$/i.exec(v);
      if (d) {
        const STOP = new Set(['law', 'laws', 'act', 'and', 'of', 'the', 'ny', 'new', 'york', 'mckinneys', 'consolidated']);
        const normN = x => x.toLowerCase().replace(/[.'’]/g, '').replace(/&/g, ' and ').replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(w => w && !STOP.has(w));
        const want = normN(d[1]);
        const hit = want.length && NYJ.titles.find(x => x.t !== 'nycons' && [x.h, x.cite || ''].some(n => { const have = normN(n); return have.length === want.length && have.every((w, i) => w.startsWith(want[i]) || want[i].startsWith(w)); }));
        if (hit) return secHref(hit.t, d[2].toLowerCase(), nysub(d[3]));
      }
    }
    // al ak de hi id in ks la md ma mt nh nj nm nd oh ok ri sc sd vt wv il: statute forms through each state's chmap; constitutions by article
    {
      const S = window.USC_STATES || {}, sb = '((?:\\s?\\(\\w{1,6}\\))*)\\s*$', sp = '\\s*,?\\s*(?:§+|sec(?:tion|\\.)?)?\\s*', H = '[-\u2013]';
      // The Legislature prints "24 App. V.S.A." while the reader also
      // accepts "24 V.S.A. App." and the annotated-code citation.
      const appendix = /^(?:Vt\.?\s*Stat\.?\s*Ann\.?,?\s*tit(?:le|\.)?\s*)?(10|16|24)\s*(?:V\.?\s*S\.?\s*A\.?\s*)?App(?:endix|\.)?\s*(?:V\.?\s*S\.?\s*A\.?)?,?\s*ch(?:apter|\.)?\s*(\d+[a-z]?),?\s*§{0,2}\s*([\w.-]+)((?:\s*\(\w{1,6}\))*)$/i.exec(v);
      if (appendix && S.vt) {
        const chapter = appendix[2].toUpperCase().replace(/^0+(?=\d)/, '');
        const path = (appendix[4].match(/\w+/g) || []).join('/');
        return secHref('vt' + appendix[1] + 'appendix', chapter + '/' + appendix[3], path);
      }
      const TQ = [
        ['az', 'a\\.?\\s?r\\.?\\s?s\\.?|ariz(?:ona|\\.)?\\s*rev(?:ised|\\.)?\\s*stat(?:utes|\\.)?(?:\\s*ann\\.?)?', '(?<k>(?<p>\\d{1,2})' + H + '\\d{1,4}(?:\\.\\d{1,2}){0,2})', 'U'],
        ['co', 'colo(?:rado|\\.)?\\s*rev(?:ised|\\.)?\\s*stat(?:utes|\\.)?|c\\.?r\\.?s\\.?', '(?<k>(?<p>\\d{1,2}(?:\\.\\d)?)' + H + '\\d+(?:\\.\\d+)?' + H + '\\d+(?:\\.\\d+)?)', 'U'],
        ['ga', '(?:ga\\.?|georgia)\\s*code(?:\\s*ann(?:otated|\\.)?)?|o\\.?c\\.?g\\.?a\\.?', '(?<k>(?<p>\\d+)' + H + '\\d+[a-z]?' + H + '\\d+(?:\\.\\d+)?[a-z]?)', 'U'],
        ['ar', 'ark(?:ansas|\\.)?\\s*code(?:\\s*ann(?:otated|\\.)?)?', '(?<k>(?<p>\\d+)' + H + '\\d+[a-z]?' + H + '\\d+(?:\\.\\d+)*[a-z]?)', 'U'],
        ['ms', 'miss(?:issippi|\\.)?\\s*code(?:\\s*ann(?:otated|\\.)?)?', '(?<k>(?<p>\\d+[a-z]?)' + H + '\\d+[a-z]?' + H + '\\d+(?:\\.\\d+)*[a-z]?)', 'U'],
        ['tn', 'tenn(?:essee|\\.)?\\s*code(?:\\s*ann(?:otated|\\.)?)?|t\\.?c\\.?a\\.?', '(?<k>(?<p>\\d+)' + H + '\\d+[a-z]?' + H + '\\d+(?:\\.\\d+)*[a-z]?)', 'U'],
        ['al', 'ala(?:bama|\\.)?\\s*code(?:\\s*ann\\.?)?(?:\\s*(?:of\\s*)?1975)?|code\\s+of\\s+alabama', '(?<k>(?<p>\\d{1,2}[a-z]?)' + H + '\\d{1,3}[a-z]?' + H + '\\d{1,4}(?:\\.\\d+)?[a-z]?)', 'U'],
        ['ak', 'alaska\\s+stat(?:utes|\\.)?(?:\\s*ann\\.?)?|a\\.?\\s?s\\.', '(?<k>(?<p>\\d{1,2})\\.\\d{2}\\.\\d{3}(?:\\.\\d+)?)', 'U'],
        ['de', '(?<p>\\d{1,2})\\s*del\\.?\\s*c(?:ode)?\\.?(?:\\s*ann\\.?)?|del(?:aware|\\.)?\\s*code(?:\\s*ann\\.?)?,?\\s*tit(?:le|\\.)?\\s*(?<p2>\\d{1,2})', '(?<k>\\d{1,5}[a-z]{0,2})', 'U'],
        ['hi', "haw(?:ai[‘’ʻ']?i|\\.)?\\s*rev(?:ised|\\.)?\\s*stat(?:utes|s?\\.)?(?:\\s*ann\\.?)?|h\\.?\\s?r\\.?\\s?s\\.?", '(?<k>(?<p>\\d{1,3}[a-z]?)(?::\\d{1,2}[a-z]?|' + H + '\\d{1,2})?' + H + '\\d{1,4}(?:\\.\\d+)?[a-z]?)', 'U'],
        ['id', 'idaho\\s+code(?:\\s*ann\\.?)?|i\\.\\s?c\\.', '(?<k>(?<p>\\d{1,2}[a-z]?)' + H + '\\d{1,4}[a-z]{0,2}(?:' + H + '\\d{1,3}[a-z]?)?)', 'U'],
        ['in', 'ind(?:iana|\\.)?\\s*code(?:\\s*ann\\.?)?|i\\.\\s?c\\.', '(?<k>(?<p>\\d{1,2})' + H + '\\d{1,2}[a-z]?' + H + '\\d{1,3}(?:\\.\\d{1,2})?' + H + '\\d{1,3}(?:\\.\\d{1,3})?)', 'U'],
        ['ks', 'k\\.?\\s?s\\.?\\s?a\\.?|kan(?:sas|\\.)?\\s*stat(?:utes|\\.)?\\s*ann\\.?', '(?<k>(?<p>\\d{1,2}[a-z]?)' + H + '(?:\\d{1,3}[a-z]?' + H + ')?\\d{1,5}(?:[a-z]{1,2}\\d{1,3}|,\\d{3})?[a-z]{0,2})', 'L'],
        ['la', 'la(?:ouisiana|\\.)?\\s*(?:rev(?:ised|\\.)?\\s*stat(?:utes|\\.)?|r\\.\\s?s\\.)(?:\\s*ann\\.?)?', '(?<k>(?<p>\\d{1,2}):\\d{1,5}(?:\\.\\d{1,3})?[a-z]?)', 'U1'],
        ['md', 'md\\.?\\s*(?:ann\\.?\\s*)?code(?:\\s*ann\\.?)?,?\\s*(?<p>[a-z][a-z &,.\\-]{1,40}?)', '(?<k>\\d{1,2}[a-z]?' + H + '\\d{1,4}(?:\\.\\d{1,2})?[a-z]?)', 'U'],
        ['ma', '(?:mass(?:achusetts|\\.)?\\s*gen(?:eral|\\.)?\\s*laws(?:\\s*ann\\.?)?|m\\.?\\s?g\\.?\\s?l\\.?(?:\\s?a\\.?)?|g\\.\\s?l\\.),?\\s*c(?:h(?:apter|\\.)|\\.)\\s*(?<p>\\d{1,3}[a-z]{0,2}(?:\\s?(?:1[/⁄]2|½))?)', '(?<k>\\d{1,4}[a-z]{0,8}(?:\\s?(?:[13][/⁄][24]|7[/⁄]8|[½¼¾⅞])|[-–‑]\\d{1,4}[a-z]?|\\.\\d{1,3})?(?:,\\s*\\d+[a-z]*(?:-\\d+|1/2)?)?)', 'U'],
        ['mt', 'mont(?:ana|\\.)?\\s*code(?:\\s*ann(?:otated|\\.)?)?|m\\.?\\s?c\\.?\\s?a\\.?', '(?<k>(?<p>\\d{1,2})' + H + '\\d{1,3}[a-z]?' + H + '\\d{1,4}(?:\\.\\d+)?[a-z]?)', 'U'],
        ['nh', 'n\\.?\\s?h\\.?\\s*rev(?:ised|\\.)?\\s*stat(?:utes|\\.)?(?:\\s*ann\\.?)?|r\\.?s\\.?a\\.?|new\\s+hampshire\\s+revised\\s+statutes(?:\\s+annotated)?', '(?<k>(?<p>\\d{1,3}(?:-[a-z]{1,2})?):\\d{1,4}[a-z]?(?:-[a-z0-9]{1,4})?)', 'L'],
        ['nj', 'n\\.?\\s?j\\.?\\s?s\\.?(?:\\s?a\\.?)?|n\\.?\\s?j\\.?\\s*stat(?:utes|\\.)?(?:\\s*ann\\.?)?', '(?<k>(?<p>\\d{1,2}[a-z]?|app\\.a):\\d[\\w.]{0,8}' + H + '\\d\\w*(?:\\.\\d\\w*)*)(?:\\.(?<para>[a-z]))?', 'U'],
        ['nm', 'n\\.?\\s?m\\.?\\s*stat(?:utes|\\.)?\\s*ann\\.?(?:\\s*1978)?|nmsa(?:\\s*1978)?', '(?<k>(?<p>\\d{1,2}[a-z]?)' + H + '\\d{1,3}[a-z]?' + H + '\\d{1,3}(?:\\.\\d{1,3})?[a-z]?)', 'U'],
        ['nd', 'n\\.?\\s?d\\.?\\s*cent(?:ury|\\.)?\\s*code(?:\\s*ann\\.?)?|n\\.?d\\.?c\\.?c\\.?', '(?<k>(?<p>\\d{1,2}(?:\\.\\d)?)' + H + '\\d{1,3}(?:\\.\\d)?' + H + '\\d{1,3}(?:\\.\\d{1,3})?)', 'U'],
        ['oh', 'ohio\\s+rev(?:ised|\\.)?\\s*code(?:\\s*ann\\.?)?|r\\.?\\s?c\\.', '(?<k>(?<p>\\d{3,4})\\.\\d{2,3}(?:\\.\\d{1,3})?)', 'U'],
        ['ok', '(?<p>\\d{1,2}[a-z]?)\\s*(?:o\\.?\\s?s\\.?|okla\\.?\\s*stat\\.?)(?:\\s*ann\\.?)?|okla(?:homa|\\.)?\\s*stat(?:utes|\\.)?(?:\\s*ann\\.?)?,?\\s*tit(?:le|\\.)?\\s*(?<p2>\\d{1,2}[a-z]?)', '(?<k>\\d{1,4}[a-z]?(?:[-.]\\d{1,3}[a-z]?)?)', 'L'],
        ['ri', 'r\\.?\\s?i\\.?\\s*gen(?:eral|\\.)?\\s*laws(?:\\s*ann\\.?)?|g\\.\\s?l\\.\\s*1956', '(?<k>(?<p>\\d{1,2}(?:[a-z]|\\.\\d+)?)' + H + '\\d+[a-z]?(?:\\.\\d+)*' + H + '\\.?\\d+(?:\\.\\d+)*[a-z]?)', 'U'],
        ['sc', 's\\.?\\s?c\\.?\\s*code(?:\\s*ann\\.?)?(?:\\s*laws)?', '(?<k>(?<p>\\d{1,2}[a-z]?)' + H + '\\d{1,3}(?:\\.\\d{1,2})?' + H + '\\d{1,4}(?:\\.\\d{1,2})?)', 'U'],
        ['sd', 's\\.?\\s?d\\.?\\s*codified\\s+laws(?:\\s*ann\\.?)?|sdcl', '(?<k>(?<p>\\d{1,2}[a-z]?)' + H + '\\d{1,3}[a-z]?(?:\\.\\d{1,2})?' + H + '\\d{1,3}(?:\\.\\d{1,3})?[a-z]?)', 'U'],
        ['vt', '(?<p>\\d{1,2}[a-z]?)\\s*v\\.?\\s?s\\.?\\s?a\\.?|vt\\.?\\s*stat(?:utes|\\.)?\\s*ann\\.?,?\\s*tit(?:le|\\.)?\\s*(?<p2>\\d{1,2}[a-z]?)', '(?<k>\\d{1,5}[a-z]{0,2}(?:' + H + '\\d{1,4}[a-z]?)?)', 'L'],
        ['wv', 'w\\.?\\s?va\\.?\\s*code(?:\\s*ann\\.?)?|west\\s+virginia\\s+code', '(?<k>(?<p>\\d{1,2}[a-z]?)' + H + '\\d{1,3}[a-z]?' + H + '\\d{1,3}[a-z]?)', 'U'],
        ['il', '(?<p>\\d{1,3})\\s*(?:ilcs|ill\\.?\\s*comp\\.?\\s*stat\\.?(?:\\s*ann\\.?)?)', '(?<k>\\d{1,4}/\\d{1,4}[a-z]?(?:[-.]\\d{1,4}(?:\\.\\d{1,3})?[a-z]?)?)', 'U']];
      for (const [st, pre, num, cs] of TQ) {
        const J = S[st];
        if (!J) continue;
        d = new RegExp('^(?:' + pre + ')' + sp + num + sb, 'i').exec(v);
        if (!d) continue;
        const g = d.groups, sub = (d[d.length - 1].match(/\w+/g) || []).join('/');
        let key = g.k.replace(/\u2013/g, '-'), tok = (g.p || g.p2 || '').toUpperCase();
        if (st === 'nj') {
          if (g.para && J.chmap[tok]) return secHref(J.chmap[tok], key, [g.para.toLowerCase(), sub].filter(Boolean).join('/'));
          // These parentheses are part of a section number, before any subsection.
          const first = sub.split('/')[0], numbered = key + '(' + first + ')';
          if (/^(?:14:(?:8-22|11-16)\([12]\)|40:103-5\((?:71|97)\)|40:141-1\(1\))$/.test(numbered))
            return secHref(J.chmap[tok], numbered, sub.split('/').slice(1).join('/'));
        } else if (cs === 'U') key = key.toUpperCase(); else key = key.toLowerCase();
        if (st === 'ma') {
          const number = x => x.replace(/\s+/g, '').replace(/⁄/g, '/').replace(/‑/g, '-')
            .replace(/½/g, '1/2').replace(/¼/g, '1/4').replace(/¾/g, '3/4').replace(/⅞/g, '7/8');
          tok = number(tok);
          key = number(key);
          if (tok === '118E' && key === '10H1/2') key = '10H.5';
        }
        if (st === 'md') tok = tok.replace(/&/g, ' AND ').replace(/\b(?:ARTICLE|ART)\b/g, ' ').replace(/[^A-Z ]/g, ' ').replace(/\s+/g, ' ').trim();
        if (st === 'ak') tok = tok.replace(/^0+/, '');
        const title = (J.chmap || {})[tok];
        if (title) return secHref(title, key, sub);
      }
      const ROM = n => ROMX_TQ[n] || String(n);
      const ROMX_TQ = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX', 'XXXI', 'XXXII'];
      const CN = { al: 'ala(?:bama|\\.)?', ak: 'alaska', de: 'del(?:aware|\\.)?', hi: 'haw(?:aii|\\.)?', id: 'idaho', in: 'ind(?:iana|\\.)?', ks: 'kan(?:sas|\\.)?', la: 'la(?:ouisiana|\\.)?', md: 'md\\.?|maryland', mt: 'mont(?:ana|\\.)?', nm: 'n\\.?\\s?m\\.?|new\\s+mexico', nd: 'n\\.?\\s?d\\.?|north\\s+dakota', oh: 'ohio', ok: 'okla(?:homa|\\.)?', ri: 'r\\.?\\s?i\\.?|rhode\\s+island', sc: 's\\.?\\s?c\\.?|south\\s+carolina', sd: 's\\.?\\s?d\\.?|south\\s+dakota', wv: 'w\\.?\\s?va\\.?|west\\s+virginia', il: 'ill(?:inois|\\.)?', ma: '$^' };
      for (const st in CN) {
        if (!S[st]) continue;
        d = new RegExp('^(?:' + CN[st] + ')\\s*const(?:itution|\\.)?,?\\s*(?:of\\s*\\d{4},?\\s*)?art(?:icle|\\.)?\\s*([ivxl]+|\\d{1,2})\\s*,?\\s*(?:§+|sec(?:tion|\\.)?)?\\s*(\\d{1,3}(?:\\.\\d{1,2})?[a-z]?)' + sb, 'i').exec(v);
        if (d) return secHref(st + 'cons', `${/^\d/.test(d[1]) ? ROM(+d[1]) : d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
      }
      // constitutions added Dec 17: article/part/section, amendments, Kentucky sections, Georgia paragraphs, Massachusetts parts
      const CX = { ar: 'ark(?:ansas|\\.)?', az: 'ariz(?:ona|\\.)?', co: 'colo(?:rado|\\.)?', ga: 'ga\\.?|georgia', ia: 'iowa', ky: 'ky\\.?|kentucky', ma: 'mass(?:achusetts|\\.)?',
        me: 'me\\.?|maine', mo: 'mo\\.?|missouri', ms: 'miss(?:issippi|\\.)?', ne: 'neb(?:raska|\\.)?', tn: 'tenn(?:essee|\\.)?', va: 'va\\.?|virginia', wy: 'wyo(?:ming|\\.)?' };
      const R = x => /^\d/.test(x) ? ROM(+x) : x.toUpperCase(), I = x => /^\d/.test(x) ? String(+x) : String(R2I(x.toUpperCase()));
      for (const st in CX) {
        if (!S[st] || !S[st].cx) continue;
        const pre = '^(?:' + CX[st] + ')\\s*const(?:itution|\\.)?,?\\s*', ss = '\\s*,?\\s*(?:§+|sec(?:tion|\\.)?)\\s*';
        const A = '([ivxl]+|\\d{1,2})', SEC = '(\\d{1,3}(?:\\.\\d{1,2})?[a-z]?)';
        if (st === 'ky') { d = new RegExp(pre + '(?:§+|sec(?:tion|\\.)?)\\s*(\\d{1,3}[a-z]?)' + sb, 'i').exec(v); if (d) return secHref('kycons', d[1].toUpperCase(), (d[2].match(/\w+/g) || []).join('/')); continue; }
        if (st === 'ma') {
          d = new RegExp(pre + 'pt\\.?\\s*(?:1|i|first)\\s*,?\\s*art(?:icle|\\.)?\\s*' + A + sb, 'i').exec(v);
          if (d) return secHref('macons', 'P1-' + I(d[1]), (d[2].match(/\w+/g) || []).join('/'));
          d = new RegExp(pre + 'amend(?:ment|s|\\.)?,?\\s*art(?:icle|\\.)?\\s*' + A + sb, 'i').exec(v);
          if (d) return secHref('macons', 'AM-' + I(d[1]), (d[2].match(/\w+/g) || []).join('/'));
          d = new RegExp(pre + 'pt\\.?\\s*(?:2|ii|second)\\s*,?\\s*c(?:h(?:apter|\\.)?|\\.)\\s*' + A + '(?:' + ss + A + ')?\\s*,?\\s*art(?:icle|\\.)?\\s*' + A + sb, 'i').exec(v);
          if (d) return secHref('macons', `P2C${I(d[1])}${d[2] ? 'S' + I(d[2]) : ''}-${I(d[3])}`, (d[4].match(/\w+/g) || []).join('/'));
          continue;
        }
        if (st === 'ga') {
          d = new RegExp(pre + 'art(?:icle|\\.)?\\s*' + A + ss + A + '\\s*,?\\s*(?:¶|para(?:graph|\\.)?|par\\.)\\s*' + A + sb, 'i').exec(v);
          if (d) return secHref('gacons', `${R(d[1])}-${I(d[2])}.${I(d[3])}`, (d[4].match(/\w+/g) || []).join('/'));
          continue;
        }
        d = new RegExp(pre + 'amend(?:ment|\\.)?\\s*(\\d{1,3})(?:' + ss + SEC + ')?' + sb, 'i').exec(v);
        if (d) return secHref(st + 'cons', 'AM' + d[1] + (d[2] ? '-' + d[2].toLowerCase() : ''), (d[3].match(/\w+/g) || []).join('/'));
        d = new RegExp(pre + 'art(?:icle|\\.)?\\s*' + A + '\\s*,?\\s*(?:pt\\.?|part)\\s*(\\d)' + ss + SEC + sb, 'i').exec(v);
        if (d) return secHref(st + 'cons', `${R(d[1])}P${d[2]}-${d[3].toLowerCase()}`, (d[4].match(/\w+/g) || []).join('/'));
        d = new RegExp(pre + 'art(?:icle|\\.)?\\s*' + A + ss + SEC + sb, 'i').exec(v);
        if (d) return secHref(st + 'cons', `${R(d[1])}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
        d = new RegExp(pre + 'art(?:icle|\\.)?\\s*' + A + '\\s*$', 'i').exec(v);
        if (d) return secHref(st + 'cons', R(d[1]));
      }
      d = S.nh && new RegExp('^n\\.?\\s?h\\.?\\s*const(?:itution|\\.)?,?\\s*pt\\.?\\s*(i{1,2}|[12])\\s*,?\\s*art(?:icle|\\.)?\\s*(\\d{1,2}(?:-[a-z])?)' + sb, 'i').exec(v);
      if (d) return secHref('nhcons', `${/^\d/.test(d[1]) ? ROM(+d[1]) : d[1].toUpperCase()}-${d[2].toLowerCase()}`, (d[3].match(/\w+/g) || []).join('/'));
      d = S.vt && new RegExp('^vt\\.?\\s*const(?:itution|\\.)?,?\\s*ch(?:apter|\\.)?\\s*(i{1,2}|[12])\\s*,?\\s*(?:art(?:icle|\\.)?|§+|sec(?:tion|\\.)?)\\s*(\\d{1,2})' + sb, 'i').exec(v);
      if (d) return secHref('vtcons', `${/^\d/.test(d[1]) ? ROM(+d[1]) : d[1].toUpperCase()}-${d[2]}`, (d[3].match(/\w+/g) || []).join('/'));
      d = S.nj && new RegExp('^n\\.?\\s?j\\.?\\s*const(?:itution|\\.)?,?\\s*art(?:icle|\\.)?\\s*([ivxl]+|\\d{1,2})\\s*,?\\s*(?:(?:§+|sec(?:tion|\\.)?)\\s*(\\d{1,2})\\s*,?\\s*)?(?:¶|para(?:graph|\\.)?|par\\.)\\s*(\\d{1,2})' + sb, 'i').exec(v);
      if (d) return secHref('njcons', `${/^\d/.test(d[1]) ? ROM(+d[1]) : d[1].toUpperCase()}-${d[2] ? d[2] + '.' : ''}${d[3]}`, (d[4].match(/\w+/g) || []).join('/'));
    }
    m = /^(?:fed\.?\s?r\.?\s?|federal rules? of\s+)?(civ|crim|evid|app|frcp|frcrp|fre|frap)\.?(?:\s?p\.?|il procedure|inal procedure|ence|ellate procedure)?\s*(?:rule\s*)?(\d+(?:\.\d+)?)((?:\s?\(\w{1,4}\))*)\s*$/i.exec(v);
    if (m) {
      const s = { civ: 'Civil', frcp: 'Civil', crim: 'Crim', frcrp: 'Crim', evid: 'Evid', fre: 'Evid', app: 'App', frap: 'App' }[m[1].toLowerCase()];
      return secHref(s === 'Crim' ? '18a' : '28a', `${s}-${m[2]}`, (m[3].match(/\w+/g) || []).join('/'));
    }
    // "Supp. R. G(2)" or "Supplemental Rule C(6)": the admiralty and forfeiture rules after Federal Rule of Civil Procedure 87
    m = /^(?:fed\.?\s?r\.?\s?civ\.?\s?p\.?,?\s*)?supp(?:lemental|\.)?\s?(adm(?:iralty|\.)?\s?|soc(?:ial|\.)\s?sec(?:urity|\.)\s?)?r(?:ule|\.)?\s?([a-g]|\d)\b((?:\s?\(\w{1,4}\))*)\s*$/i.exec(v);
    if (m && /\d/.test(m[2]) === /^soc/i.test(m[1] || '')) return secHref('28a', 'Civil-' + (/\d/.test(m[2]) ? 'SS' + m[2] : m[2].toUpperCase()), (m[3].match(/\w+/g) || []).join('/'));
    return null;
  }

  function search(q, host) {
    host.innerHTML = '<p class="muted-line">Searching…</p>';
    Promise.all([local('find', () => window.USC_FIND), acts().then(A => A.lookup(q, 12)).catch(() => [])]).then(([F, AC]) => {
      const words = q.toLowerCase().split(/\s+/).filter(Boolean);
      const bare = /^§?\s*(\d+[a-z]*(?:-\d+[a-z]*)*)$/i.exec(q.trim());
      const names = [], heads = [], nums = [];
      for (const r of F) {
        const h = r[0].toLowerCase();
        if (bare && r[3] === 0 && r[2].toLowerCase() === bare[1].toLowerCase()) nums.push(r);
        if (words.every(w => h.includes(w))) (r[3] ? names : heads).push(r);
      }
      const cc = window.USC_CC || {};
      const score = r => { const c = cc[`${r[1]}/${r[2]}`]; return c ? c[0] * 5 + c[1] : 0; };
      names.sort((a, b) => a[3] - b[3] || score(b) - score(a));
      heads.sort((a, b) => score(b) - score(a));
      const row = r => { const c = cc[`${r[1]}/${r[2]}`]; return `<li><a href="${secHref(r[1], r[2])}"><b>${esc(cite(r[1], r[2]))}</b> <span>${esc(r[0])}</span></a>${c ? `<em>cited by ${fmt(c[0] + c[1])}</em>` : ''}</li>`; };
      const acRows = AC.filter(a => a.exact || a.score >= 55);
      host.innerHTML = (acRows.length ? `<h3>Acts of Congress <small>(${fmt(acRows.length)})</small></h3><p class="muted-line">By short title, popular name or initials; the act's page shows every section it put in the Code. <a href="#/acts?q=${encodeURIComponent(q)}">More acts</a></p><ul class="code-hits">${acRows.slice(0, 8).map(a => `<li><a href="${a.href}"><b>${esc(a.name)}</b> <span>${esc(a.meta)}</span></a></li>`).join('')}</ul>` : '')
        + (nums.length ? `<h3>Sections numbered ${esc(bare[1])}</h3><ul class="code-hits">${nums.slice(0, 60).map(row).join('')}</ul>` : '')
        + (names.length ? `<h3>Acts by name <small>(${fmt(names.length)})</small></h3><p class="muted-line">From the Code's "Short title" notes; the link goes to the section where the note sits, usually the act's first section.</p><ul class="code-hits">${names.slice(0, 40).map(row).join('')}</ul>` : '')
        + (heads.length ? `<h3>Section headings <small>(${fmt(heads.length)})</small></h3><ul class="code-hits">${heads.slice(0, 100).map(row).join('')}</ul>${heads.length > 100 ? '<p class="muted-line">Showing the 100 most cited; add a word to narrow the search.</p>' : ''}` : '')
        || '<p class="muted-line">Nothing matches. Try fewer words, or a citation such as 42 USC 1983.</p>';
    }).catch(e => { host.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
  }

  // Tile map of the states (one square each, roughly where the state sits), as in many newsroom maps.
  const USMAP = [
    ['AK', 'Alaska', 0, 0], ['ME', 'Maine', 11, 0],
    ['VT', 'Vermont', 10, 1], ['NH', 'New Hampshire', 11, 1],
    ['WA', 'Washington', 1, 2], ['ID', 'Idaho', 2, 2], ['MT', 'Montana', 3, 2], ['ND', 'North Dakota', 4, 2], ['MN', 'Minnesota', 5, 2], ['IL', 'Illinois', 6, 2], ['WI', 'Wisconsin', 7, 2], ['MI', 'Michigan', 8, 2], ['NY', 'New York', 9, 2], ['RI', 'Rhode Island', 10, 2], ['MA', 'Massachusetts', 11, 2],
    ['OR', 'Oregon', 1, 3], ['NV', 'Nevada', 2, 3], ['WY', 'Wyoming', 3, 3], ['SD', 'South Dakota', 4, 3], ['IA', 'Iowa', 5, 3], ['IN', 'Indiana', 6, 3], ['OH', 'Ohio', 7, 3], ['PA', 'Pennsylvania', 8, 3], ['NJ', 'New Jersey', 9, 3], ['CT', 'Connecticut', 10, 3],
    ['CA', 'California', 1, 4], ['UT', 'Utah', 2, 4], ['CO', 'Colorado', 3, 4], ['NE', 'Nebraska', 4, 4], ['MO', 'Missouri', 5, 4], ['KY', 'Kentucky', 6, 4], ['WV', 'West Virginia', 7, 4], ['VA', 'Virginia', 8, 4], ['MD', 'Maryland', 9, 4], ['DE', 'Delaware', 10, 4],
    ['AZ', 'Arizona', 2, 5], ['NM', 'New Mexico', 3, 5], ['KS', 'Kansas', 4, 5], ['AR', 'Arkansas', 5, 5], ['TN', 'Tennessee', 6, 5], ['NC', 'North Carolina', 7, 5], ['SC', 'South Carolina', 8, 5], ['DC', 'District of Columbia', 9, 5],
    ['OK', 'Oklahoma', 4, 6], ['LA', 'Louisiana', 5, 6], ['MS', 'Mississippi', 6, 6], ['AL', 'Alabama', 7, 6], ['GA', 'Georgia', 8, 6],
    ['HI', 'Hawaii', 0, 7], ['TX', 'Texas', 4, 7], ['FL', 'Florida', 9, 7],
  ];
  const STATE_NAME = Object.fromEntries(USMAP.map(([a, n]) => [a.toLowerCase(), n]));

  function stateMap(ST) {
    const n = Object.keys(ST).length;
    return `<div class="code-map" role="group" aria-label="Map of the states: pick a state to open its code">${USMAP.map(([a, nm, x, y]) => {
      const j = a.toLowerCase(), J = ST[j], st = `grid-column:${x + 1};grid-row:${y + 1}`;
      return J ? `<a class="code-map-st" href="#/code/${j}" style="${st}" title="${esc(nm)}: ${esc(J.name)}" aria-label="${esc(nm)}">${a}</a>`
        : `<span class="code-map-st off" style="${st}" title="${esc(nm)}: not on the site yet" aria-label="${esc(nm)}, not on the site yet">${a}</span>`;
    }).join('')}</div><p class="muted-line code-map-key"><span class="code-map-sw"></span> ${n} on the site <span class="code-map-sw off"></span> not yet</p>`;
  }

  function viewStates() {
    states().then(ST => {
      const E = Object.entries(ST);
      const tot = E.reduce((a, [, J]) => a + J.titles.reduce((b, x) => b + x.live, 0), 0);
      app.innerHTML = `<div class="fade-in">${head('<a href="#/code">Statutes</a><span>/</span><span>State codes</span>', 'State codes',
        `${E.length} state and local codes with ${fmt(tot)} sections across the displayed editions. Coverage of constitutions, history and citing decisions varies by state.`)}
        <section class="section code-home">
          <form class="code-search" data-code-search><input type="search" name="q" class="input" placeholder="A citation (Tex. Penal Code 19.02, N.Y. Const. art. I, § 12, NRS 200.010)" aria-label="Find a state statute by citation"><button class="btn btn-primary">Go</button></form>
          <p class="code-miss muted-line" hidden></p>
          <p><a class="link-arrow" href="#/code/constitutions">Search all 50 state constitutions</a></p>
          ${stateMap(ST)}
          <div class="code-states"><h2>All state codes, A to Z</h2><div class="code-titles">${E.slice().sort((a, b) => (STATE_NAME[a[0]] || a[1].name).localeCompare(STATE_NAME[b[0]] || b[1].name)).map(([j, J]) => `<a class="code-title" href="#/code/${esc(j)}"><b>${esc(j.toUpperCase())}</b><span>${esc(J.name)}</span><em>${fmt(J.titles.reduce((a, x) => a + x.live, 0))} sections · ${J.titles.length} ${J.tl === 'Chapter' ? 'chapters' : 'titles'}</em></a>`).join('')}</div><p class="muted-line">Historical editions are dated. Check the state publication for later changes.</p></div>
        </section></div>`;
      const f = app.querySelector('[data-code-search]');
      f.addEventListener('submit', e => { e.preventDefault(); const go = parseCite(f.q.value.trim()); const miss = app.querySelector('.code-miss'); if (go) location.hash = go; else { miss.hidden = false; miss.textContent = 'That citation wasn\u2019t recognized. Open the state below and search its headings.'; } });
    });
  }

  const materialsIndex = () => script(window.lcUrl('data/state-materials/index.js'), () => window.STATE_MATERIALS);
  const materialsReader = () => script(window.lcUrl('app-state-materials.js'), () => window.LexStateMaterials);

  // state administrative codes (app-state-regs.js, #/code/regs)
  const stateRegs = () => script(window.lcUrl('app-state-regs.js'), () => window.LexStateRegs);
  const regsIndex = () => fetch(window.lcUrl('data/state-regs.json')).then(r => r.ok ? r.json() : {}).catch(() => ({}));

  function viewJur(j, params) {
    Promise.all([titles(), states(), counts()]).then(([T, ST]) => {
      const J = ST[j];
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><a href="#/code/states">State codes</a><span>/</span><span>${esc(J.short)}</span>`, esc(J.name),
        `${fmt(J.titles.reduce((a, x) => a + x.live, 0))} sections${J.textOnly ? '' : ' in force'}${J.through ? `, current through ${esc(fmtDate(J.through))}` : ''}${J.law ? ` (${esc(J.law)})` : ''}. ${J.textOnly ? 'Search by citation or heading. Check the official source for updates and notes.' : 'Browse section text and available history, notes and citing decisions.'}`)}
        <section class="section code-home"><form class="code-search" data-code-search><input type="search" name="q" class="input" placeholder="A citation (${esc(J.cite)} ${esc(J.ex || '')}) or words from a heading" aria-label="Search"><button class="btn btn-primary">Search</button></form>
        <div class="code-titles" style="margin-top:18px">${J.titles.map(x => `<a class="code-title" href="#/code/${esc(x.t)}"><b${String(x.num).length > 3 && !/cons$/.test(x.t) ? ' class="code-num-long"' : ''}>${/cons$/.test(x.t) ? '<svg class="code-quill" viewBox="0 0 24 24" aria-label="Constitution" role="img"><path d="M12.67 19a2 2 0 0 0 1.416-.588l6.154-6.172a6 6 0 0 0-8.49-8.49L5.586 9.914A2 2 0 0 0 5 11.328V18a1 1 0 0 0 1 1z"/><path d="M16 8 2 22"/><path d="M17.5 15H9"/></svg>' : esc(x.num)}</b><span>${esc(x.h)}</span><em>${fmt(x.live)} section${x.live === 1 ? '' : 's'}</em></a>`).join('')}</div>
        <p class="attrib">${esc(J.src)} <a href="${esc(J.home)}" target="_blank" rel="noopener">Source site ↗</a></p></section></div>`;
      const f = app.querySelector('[data-code-search]');
      materialsIndex().then(index => {
        if (index[j]) return materialsReader().then(reader => reader.mount(f, j, index[j]));
      }).catch(() => {});
      regsIndex().then(X => {
        const I = X[j];
        const grid = f.parentElement && f.parentElement.querySelector('.code-titles[style]');
        if (I && grid) grid.insertAdjacentHTML('beforebegin', `<div class="code-titles" style="margin-top:18px"><a class="code-title" href="#/code/regs/${j}"><b>${j.toUpperCase()}</b><span>${esc(I.name)}</span><em>${fmt(I.live)} sections</em></a></div>`);
      });
      f.addEventListener('submit', e => { e.preventDefault(); const v = f.q.value.trim(); location.hash = parseCite(v) || hashFor('code', { q: v || undefined }); });
    }).catch(fail);
  }

  /* ------------------------------------------------------------ #/code/<title> */
  function viewTitle(t, params) {
    Promise.all([titles(), outline(t), counts(), states(), unconst(), consIndex(t)]).then(([T, O, cc, , , SI]) => {
      const J = jur(t);
      const meta = J ? (J.titles.find(x => x.t === t) || { h: O.h, live: 0, n: 0 }) : (T.titles.find(x => x.t === t) || { h: O.h, live: 0 });
      const f = flat(O);
      const nodeHtml = (n, path) => {
        const ks = rangeOf(n), live = ks.length;
        const first = ks[0], last = ks[ks.length - 1];
        const cites = ks.reduce((a, k) => { const c = cc[`${t}/${k}`]; return a + (c ? c[0] + c[1] : 0) + (SI && SI.k[k] || 0); }, 0);
        return `<details class="code-node" data-path="${esc(path)}"><summary><span class="k">${esc(nodeLabel(n))}</span> <span class="h">${esc(tcase(n[2]))}</span><em>${first ? esc(label(t, first)) + (last !== first ? '–' + esc(label(t, last).replace(/^(§|Rule) /, '')) : '') : ''} · ${fmt(live)}${cites ? ` · cited ${fmt(cites)}` : ''}</em></summary><div class="code-kids"></div></details>`;
      };
      const leafHtml = n => { const sn = SI && SI.k[n[0]] || 0, c = cc[`${t}/${n[0]}`] || (sn ? [0, 0] : null); return `<li class="${n[2] ? 'gone' : ''}"><a href="${secHref(t, n[0])}"><b>${esc(label(t, n[0]))}</b> <span>${esc(n[1])}</span>${UNC(t, n[0]) ? ' <i class="code-flagdot" title="Held unconstitutional in whole or in part by the Supreme Court">⚑</i>' : ''}</a>${c ? `<em title="${SI ? `${fmt(sn)} ${esc(SI.court)}, ${c[0]} U.S. Supreme Court` : `${c[0]} Supreme Court`}, ${c[1]} circuit">${fmt(c[0] + c[1] + sn)}</em>` : ''}</li>`; };
      const kids = (nodes, path) => {
        const parts = [], leaves = [];
        nodes.forEach((n, i) => { if (Array.isArray(n[3])) parts.push(nodeHtml(n, path + '.' + i)); else leaves.push(leafHtml(n)); });
        return (leaves.length ? `<ul class="code-leaves">${leaves.join('')}</ul>` : '') + parts.join('');
      };
      const nodeAt = path => path.split('.').slice(1).reduce((n, i) => n[3][+i], ['', '', '', O.tree]);
      app.innerHTML = `<div class="fade-in">${head(J ? `<a href="#/code">Statutes</a><span>/</span><a href="#/code/${esc(J.key)}">${esc(J.short)}</a><span>/</span><span>${esc(tlab(J, t))}</span>` : `<a href="#/code">U.S. Code</a><span>/</span><span>Title ${esc(t.replace(/a$/, ' App.'))}</span>`,
        J ? (J.codes ? esc((meta.h || '').startsWith(J.short) ? meta.h : J.short + ' ' + meta.h) : /cons$/.test(t) ? esc(meta.h) : `${esc(J.short)} ${esc(J.tl || 'Title')} ${esc(J.num)}: ${esc(meta.h)}`) : `Title ${esc(t.replace(/a$/, ' Appendix'))}: ${esc(tcase(/a$/.test(t) ? meta.h.replace(/^Appendix: ?/i, '') : meta.h))}`, J?.textOnly ? `${fmt(meta.n)} entries. ${esc(J.law || '')}` : `${fmt(meta.live)} sections in force${meta.n > meta.live ? `, plus ${fmt(meta.n - meta.live)} repealed, transferred or omitted` : ''}. ${J ? '' : meta.pos ? 'This title has been enacted as positive law: its text is the law itself.' : 'This title is not positive law: it is prima facie evidence of the law, whose authority is the Statutes at Large.'}`)}
        <section class="section code-body">
          <div class="code-tools"><input type="search" class="input" id="code-filter" placeholder="Filter this title by heading or number" aria-label="Filter sections"><button class="btn btn-ghost" id="code-expand">Expand all</button></div>
          <div id="code-tree">${kids(O.tree, '')}</div>
          <p class="attrib">${esc(J ? J.src : T.src)}</p>
        </section></div>`;
      const tree = document.getElementById('code-tree');
      tree.addEventListener('toggle', e => {
        const d = e.target; if (!d.matches || !d.matches('details.code-node') || !d.open) return;
        const k = d.querySelector(':scope > .code-kids'); if (k.dataset.done) return;
        k.innerHTML = kids(nodeAt(d.dataset.path)[3], d.dataset.path); k.dataset.done = 1;
      }, true);
      document.getElementById('code-expand').addEventListener('click', () => {
        // open two levels (a whole title can hold thousands of sections)
        tree.querySelectorAll(':scope > details.code-node').forEach(d => { d.open = true; });
        setTimeout(() => tree.querySelectorAll(':scope > details.code-node > .code-kids > details.code-node').forEach(d => { d.open = true; }), 0);
      });
      const fi = document.getElementById('code-filter'), orig = tree.innerHTML;
      let tm = 0;
      fi.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => {
        const v = fi.value.trim().toLowerCase();
        if (v.length < 2) { tree.innerHTML = orig; return; }
        const hits = f.leaves.filter(l => (l.k.toLowerCase() === v.replace(/^§\s*/, '')) || l.h.toLowerCase().includes(v)).slice(0, 400);
        tree.innerHTML = hits.length ? `<ul class="code-leaves">${hits.map(l => leafHtml([l.k, l.h, l.st])).join('')}</ul>` : '<p class="muted-line">No section in this title matches.</p>';
      }, 150); });
      if (params.get('open')) { const d = tree.querySelector(`details[data-path="${CSS.escape(params.get('open'))}"]`); if (d) d.open = true; }
    }).catch(fail);
  }

  /* ------------------------------------------------------------ #/code/<title>/<section>[/<sub>] */
  function viewSection(t, k, sub, params) {
    if (t === 'ri21' && k === '21-28-12-5.5') {
      location.replace(secHref(t, '21-28.12-5.5'));
      return;
    }
    // Old links to this excerpt belong to the section that quotes it.
    if (t === 'id66' && k === '18-214') {
      location.replace(secHref(t, '66-337', '4'));
      return;
    }
    const tab = params.get('tab') || 'text';
    titles().then(T => Promise.all([T, outline(t), counts(), states().then(() => jur(t) ? {} : regs(t)), unconst(), holdings(), artCites(t), histIndex(t), consIndex(t), states().then(() => jur(t) && !/cons$/.test(t) ? stateRegs().then(X => X.under(t, k)) : null).catch(() => null)])).then(([T, O, cc, RG, , , AC, HI, SI, SR]) => {
      const f = flat(O);
      if ((t.startsWith('ks') || /^vt\d+appendix$/.test(t)) && Object.hasOwn(O.aliases || {}, k)) {
        location.replace(secHref(t, O.aliases[k], sub, params.get('tab')));
        return;
      }
      if (f.at[k] === undefined && /^(?:ar|ms|tn|co|ga|vt|nj)/.test(t)) {
        const matches = f.leaves.filter(x => x.k.toLowerCase() === k.toLowerCase());
        if (matches.length === 1) k = matches[0].k;
      }
      // Illinois Transition Schedule: once rebuilt as "SCH-<n>", old "XIV-5" ... "XIV-10" links find it; before, "SCH-<n>" finds the old key
      if (t === 'ilcons' && f.at[k] === undefined) {
        const m = /^(?:XIV-(\d+)|SCH-(\d+))$/.exec(k), n = m && +(m[1] || m[2]);
        const alt = !m ? '' : m[1] ? (n > 4 ? 'SCH-' + n : '') : n > 4 && f.at['XIV-' + n] !== undefined ? 'XIV-' + n : '';
        if (alt && f.at[alt] !== undefined) { location.replace(secHref(t, alt, sub, params.get('tab'))); return; }
        if (m && m[2]) { location.replace('#/code/ilcons'); return; }
      }
      const i = f.at[k];
      if (i === undefined) return notFound(t, k, T);
      const J = jur(t);
      const L = f.leaves[i], meta = J ? Object.assign({ jur: J }, J.titles.find(x => x.t === t) || {}) : (T.titles.find(x => x.t === t) || {});
      app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
      return shard(t, L.sh).then(S => {
        const s = S[k];
        if (!s) return notFound(t, k, T);
        s._regs = (RG || {})[k] || '';
        s._sregs = SR;
        s._arts = (AC || {})[k] || [];
        s._st = SI && SI.k[k] ? { n: SI.k[k], court: [SI.court, ...(SI.more || [])].join(' and the '), one: !SI.more, cut: SI.cut[k] || SI.cut[k.split('-')[0]] || '', und: SI.from > '1850' ? SI.und : '', year: SI.year } : null;
        s._hist = !jur(t) && !rule(k) && HI._s.has(`${t}/${k}`);
        renderSection(T, meta, O, f, i, s, cc[`${t}/${k}`] || [0, 0], sub, tab, params);
      });
    }).catch(fail);
  }

  function notFound(t, k, T) {
    app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">U.S. Code</a>`, esc(cite(t, k)), '')}<section class="section"><p>This section is not in the current Code (release point ${esc(T.rp)}). It may be a former section number: Congress or the Law Revision Counsel often renumber or transfer sections, and old opinions cite the old numbers. The section's notes elsewhere in the Code ("formerly classified to …") say where it went.</p><p><a class="btn btn-ghost" href="${hashFor('code', { q: k })}">Find sections numbered ${esc(k)}</a> <a class="btn btn-ghost" href="#/code/${esc(t)}">Title ${esc(t)}</a></p></section></div>`;
  }

  const hasStatusNote = st => st && st !== '';
  function renderSection(T, meta, O, f, i, s, cnt, sub, tab, params) {
    const L = f.leaves[i], t = O.t, k = L.k;
    const prev = f.leaves[i - 1], next = f.leaves[i + 1];
    const cr = rule(k);
    const J = meta.jur;
    const crumbs = (J ? `<a href="#/code">Statutes</a><span>/</span><a href="#/code/${esc(J.key)}">${esc(J.short)}</a><span>/</span><a href="#/code/${esc(t)}">${esc(tlab(J, t))}</a>` : `<a href="#/code">U.S. Code</a><span>/</span><a href="#/code/${esc(t)}">Title ${esc(t.replace(/a$/, ' App.'))}</a>`) + L.path.map((n, j) => `<span>/</span><a href="${hashFor('code/' + t, { open: '.' + pathIdx(O, L.path.slice(0, j + 1)) })}">${esc(nodeLabel(n) || tcase(n[2]))}</a>`).join('');
    const hist = s.hist || [];
    const HL = !!(J && J.histLast);   // the source gives only the latest action on each section
    const enacted = hist.length && !HL ? hist[0] : null, lastAm = HL ? (hist[hist.length - 1] || null) : hist.length > 1 ? hist[hist.length - 1] : null;
    const ncite = cnt[0] + cnt[1];
    const notesN = (s.notes || []).length, xN = (s.xo || []).length + (s.xn || []).length + (s.xi || []).length;
    const tabs = [['text', 'Text'], ['notes-of-decisions', 'Notes of decisions'], ['citing', `Citing references${ncite ? ` <small>${fmt(ncite)}</small>` : ''}`], ...(s._st ? [['state-decisions', `State court decisions <small>${fmt(s._st.n)}</small>`]] : []), ['history', `History & notes${notesN ? ` <small>${notesN}</small>` : ''}`], ['xref', `Cross references${xN ? ` <small>${xN}</small>` : ''}`], ...(s._arts.length ? [['articles', `Law review articles <small>${fmt(s._arts.length)}</small>`]] : []), ...(s._regs ? [['regs', `Regulations <small>${s._regs.split(/[,;]/).length}</small>`]] : []), ...(s._sregs ? [['regs', `Regulations <small>${fmt(s._sregs[1].length)}</small>`]] : []), ...(s._hist ? [['versions', 'Earlier versions'], ['leghist', 'Legislative history']] : []), ...(tab === 'enacted' && !J && !cr ? [['enacted', 'As enacted']] : [])];
    const lii = J ? '' : cr ? `https://www.law.cornell.edu/rules/${RULES[cr[1]][2]}/rule_${cr[2]}` : `https://www.law.cornell.edu/uscode/text/${t}/${k}`;
    const gov = cr || J ? '' : `https://www.govinfo.gov/link/uscode/${t}/${k}`;
    const statPage = (window.STATUTES ? window.STATUTES.statutes : []).find(x => x.link && x.link.url === gov);
    app.innerHTML = `<div class="fade-in">${tocShell(J, t, meta)}<div class="article code-sec">
      <div>
        <div class="crumbs"><button type="button" class="code-toc-btn" id="code-toc-btn" aria-controls="code-toc" aria-expanded="false" title="Browse nearby sections">☰ Contents</button>${crumbs}</div>
        <h1><span class="code-cite">${esc(cite(t, k))}</span> ${esc(s.h)}</h1>
        ${cr ? '' : '<div class="code-act-line muted-line" id="code-act-line" hidden></div>'}
        ${J?.historical ? `<div class="code-status">Historical edition · ${esc(J.edition)}. Check the current state code for later changes.</div>` : J?.key === 'co' ? `<div class="muted-line">${esc(J.law)}</div>` : ''}
        ${s.editionNote ? `<p class="muted-line">${esc(s.editionNote)}</p>` : ''}
        ${s.versions?.length ? '<p class="muted-line">Compare the versions below and check their effective dates.</p>' : ''}
        ${s.st ? `<div class="code-status">${esc({ repealed: 'Repealed', transferred: 'Transferred', omitted: 'Omitted', renumbered: 'Renumbered', reserved: 'Reserved', vacant: 'Vacant' }[s.st] || s.st)}${s.st === 'transferred' || s.st === 'renumbered' ? ': see the note below for where it went' : ''}</div>` : ''}
        ${flagHtml(UNC(t, k))}
        <div id="code-overrides"></div>
        ${tab === 'text' ? holdHtml((window.USC_HOLD || {})[`${t}/${k}`]) : ''}
        <div id="code-curated"></div>
        <div class="publine">${[cr ? RULES[cr[1]][1] : J ? (J.codes ? ((meta.h || '').startsWith(J.short) ? meta.h : J.short + ' ' + (meta.h || '')) : /cons$/.test(t) ? (meta.h || '') : `${J.name}, ${J.tl || 'Title'} ${J.num}, ${meta.h || ''}`) : `Title ${t}, ${tcase(meta.h || '')}`, enacted && enacted[1] && `enacted ${hDate(enacted[1])}`, lastAm && lastAm[1] && `${HL ? 'latest action' : 'last amended'} ${hDate(lastAm[1])}`].filter(Boolean).map(esc).join(' · ')}${tab === 'text' && window.LexFocus ? LexFocus.button() : ''}</div>
        <div class="seg code-tabs" role="tablist">${tabs.map(([id, lab]) => `<a role="tab" aria-selected="${tab === id}" class="${tab === id ? 'on' : ''}" href="${secHref(t, k, sub, id === 'text' ? undefined : id)}">${lab}</a>`).join('')}</div>
        <div id="code-pane"></div>
        ${J || cr || tab !== 'text' ? '' : '<section id="code-connected" hidden></section><div id="code-guidance" hidden></div>'}
        <div class="code-pn">${prev ? `<a class="btn btn-ghost" href="${secHref(t, prev.k)}">← ${esc(label(t, prev.k))}</a>` : '<span></span>'}${next ? `<a class="btn btn-ghost" href="${secHref(t, next.k)}">${esc(label(t, next.k))}</a>` : ''}</div>
      </div>
      <aside>
        <div class="panel"><h4>Details</h4><dl class="kv">
          <dt>Citation</dt><dd>${esc(cite(t, k))} <button class="linkish" id="code-copy" title="Copy the citation">copy</button></dd>
          <dt>${J && J.codes ? 'Code' : J && J.tl ? J.tl : 'Title'}</dt><dd><a href="#/code/${esc(t)}">${J && J.codes ? esc(meta.h || '') : `${J ? esc(J.num) : esc(t.replace(/a$/, ' App.'))}, ${esc(tcase(meta.h || ''))}`}</a></dd>
          ${L.path.length ? `<dt>Within</dt><dd>${L.path.filter(n => n[2]).map(n => esc((nodeLabel(n) ? nodeLabel(n) + ', ' : '') + tcase(n[2]))).join('<br>')}</dd>` : ''}
          ${s.st ? `<dt>Status</dt><dd>${esc(s.st)}</dd>` : ''}
          ${enacted ? `<dt>${meta.jur ? 'Earliest source' : 'Enacted'}</dt><dd>${enacted[3] ? `<a href="${esc(enacted[3])}" target="_blank" rel="noopener">${esc(enacted[0])}</a>` : esc(enacted[0])}${enacted[1] ? `, ${esc(hDate(enacted[1]))}` : ''}</dd>` : ''}
          ${lastAm ? `<dt>${HL ? 'Latest action' : 'Last amended'}</dt><dd>${lastAm[3] ? `<a href="${esc(lastAm[3])}" target="_blank" rel="noopener">${esc(lastAm[0])}</a>` : esc(lastAm[0])}${lastAm[1] ? `, ${esc(hDate(lastAm[1]))}` : ''}</dd>` : ''}
          ${hist.length > 1 && !HL ? `<dt>Amendments</dt><dd>${hist.length - 1} <a href="${secHref(t, k, '', 'history')}">history</a></dd>` : ''}
          <dt>Cited by</dt><dd>${ncite ? `<a href="${secHref(t, k, '', 'citing')}">${cnt[0] ? `${fmt(cnt[0])} Supreme Court` : ''}${cnt[0] && cnt[1] ? ', ' : ''}${cnt[1] ? `${fmt(cnt[1])} circuit` : ''} decision${ncite === 1 ? '' : 's'}</a>` : s._st ? '' : 'No decision on this site'}${s._st ? `${ncite ? '<br>' : ''}<a href="${secHref(t, k, '', 'state-decisions')}">${fmt(s._st.n)} decision${s._st.n === 1 ? '' : 's'} of the ${esc(s._st.court)}</a>` : ''}${s._arts.length ? `<br><a href="${secHref(t, k, '', 'articles')}">${fmt(s._arts.length)} law review article${s._arts.length === 1 ? '' : 's'}</a>` : ''}</dd>
          ${meta.pos !== undefined && !cr && !J ? `<dt>Positive law</dt><dd>${meta.pos ? 'Yes' : 'No'}</dd>` : ''}
        </dl></div>
        ${J || cr ? '' : '<div class="panel code-act" id="code-act" hidden></div>'}
        <div class="panel"><h4>Elsewhere</h4><ul class="mini-list">
          ${statPage ? `<li><a class="t" href="#/statutes/${esc(statPage.id)}">${esc(statPage.n)}: summary and Supreme Court cases</a></li>` : ''}
          ${gov ? `<li><a class="t" href="${esc(gov)}" target="_blank" rel="noopener">Official text at GovInfo ↗</a></li>` : ''}
          ${J ? `<li><a class="t" href="${esc(!/cons$/.test(t) && (jt(J, t).sec || J.sec) ? (jt(J, t).sec || J.sec).replace('{k}', jt(J, t).secKeys?.[k] || encodeURIComponent(k)).replace('{K}', encodeURIComponent(k.toUpperCase())) : J.home)}" target="_blank" rel="noopener">Source (${esc(J.short)}) ↗</a></li>` : `<li><a class="t" href="${esc(lii)}" target="_blank" rel="noopener">Cornell LII ↗</a></li>`}
          ${s._regs ? `<li><a class="t" href="${secHref(t, k, '', 'regs')}">Regulations issued under it (${s._regs.split(/[,;]/).length} CFR parts)</a></li>` : ''}
          ${cr || J ? '' : `<li><a class="t" href="https://www.ecfr.gov/search?search%5Bquery%5D=${encodeURIComponent(t + ' U.S.C. ' + k)}" target="_blank" rel="noopener">Search the eCFR for it ↗</a></li>`}
        </ul></div>
        ${J || cr ? '' : '<div class="panel code-splits" id="code-splits" hidden></div>'}
        ${statPage && !J && !cr ? '<div class="panel" id="code-doctrines" hidden></div>' : ''}
      </aside></div></div>`;
    if (!J && !cr) mountSplits(document.getElementById('code-splits'), t, k);
    if (C.mountConnected) C.mountConnected(document.getElementById('code-connected'), 'usc', `${t}/${k}`, { skip: ['split'] });   // the splits have their own panel
    if (document.getElementById('code-guidance')) guidance().then(G => G.mountRef(document.getElementById('code-guidance'), `u:${t}:${k}`)).catch(() => {});
    if (statPage && !J && !cr) mountDoctrines(document.getElementById('code-doctrines'), statPage.id);
    // the act this section is part of, and the law that added it (app-acts.js, scripts/build_acts.py)
    if (!J && !cr) acts().then(A => A.mountSection(document.getElementById('code-act'), t, k, s, document.getElementById('code-act-line'))).catch(() => {});
    // a state section: the session law that enacted it and the named state act it is part of (app-state-laws.js)
    if (J && !cr && !J.historical && !window.LEX_ACTS_OFF) Promise.all([C.loadScriptOnce('app-state-laws.js'), acts().catch(() => null)])
      .then(() => window.LexStateLaws.mountSection(document.getElementById('code-act-line'), J.key, t, k, s, '.' + pathIdx(O, L.path))).catch(() => {});
    // on a phone the tab row scrolls sideways: bring the open tab into view
    { const row = app.querySelector('.code-tabs'), on = row && row.querySelector('.on'); if (on && on.offsetLeft + on.offsetWidth > row.clientWidth) row.scrollLeft = on.offsetLeft - 24; }
    document.getElementById('code-copy').addEventListener('click', e => { navigator.clipboard && navigator.clipboard.writeText(cite(t, k, sub)); e.target.textContent = 'copied'; });
    mountCurated(t, k, gov, cr, J);
    if (!cr && !J) {
      const ovEl = document.getElementById('code-overrides'), ovHere = location.hash;
      C.loadData('overrides', 'OVERRIDES').then(OV => {
        if (location.hash !== ovHere || !ovEl || !ovEl.isConnected || !OV || !OV.usc) return;
        const cids = OV.usc[`${t}/${k}`];
        if (!cids || !cids.length) return;
        ovEl.innerHTML = `<div class="code-hold" role="note" aria-label="Congressional overrides">
          <h4>Congressional response${cids.length === 1 ? '' : 's'} affecting this section</h4>
          <ul style="margin:6px 0 0;padding-left:18px;font-size:13.5px;line-height:1.5">${cids.map(cid => {
            const r = OV.cases[cid]; if (!r) return '';
            return `<li><a href="#/case/${esc(cid)}"><i>${esc(r[7])}</i></a> (${esc(r[8])}, ${esc(r[9])}) — <b>${esc(r[6])}</b> by <a href="${esc(r[3])}" target="_blank" rel="noopener">${esc(r[0])} ↗</a> (${esc(r[1])})</li>`;
          }).join('')}</ul>
          <p style="display:block;color:var(--ink-3);font-size:12.5px;margin:6px 0 0;line-height:1.45">Verified against GovInfo public law texts (seed list: Christiansen &amp; Eskridge, 92 Tex. L. Rev. 1317 (2014)).</p>
        </div>`;
      }).catch(() => {});
    }
    mountToc(O, f, t, k, L);
    if (tab === 'text' && window.LexFocus) {
      const col = app.querySelector('.code-sec > div');
      LexFocus.attach(col.querySelector('.publine .lf-btn'), { target: col, hide: '.crumbs, .code-tabs, #code-nod-preview', doc: 'code:' + (J ? J.key + ':' : '') + t, ch: k,
        chLabel: `${cite(t, k)} ${s.h || ''}`.trim(), title: J ? `${J.short}, ${tlab(J, t)}` : `Title ${t.replace(/a$/, ' App.')}, U.S. Code`, cite: cite(t, k), href: kk => secHref(t, kk) });
    }
    const pane = document.getElementById('code-pane');
    // the words Congress first enacted (app-usc-enacted.js): the tab appears where they are on file
    if (!J && !cr && !window.LEX_ACTS_OFF) {
      const en = C.loadScriptOnce('app-usc-enacted.js').then(() => window.LexUSCEnacted);
      if (tab === 'enacted') return en.then(E => { if (pane.isConnected) return E.mount(pane, t, k, s, params, cite(t, k)); }).catch(e => { pane.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
      en.then(E => E.has(t, k)).then(y => {
        const row = y && pane.isConnected && app.querySelector('.code-tabs');
        if (row) row.insertAdjacentHTML('beforeend', `<a role="tab" aria-selected="false" href="${secHref(t, k, sub, 'enacted')}">As enacted</a>`);
      }).catch(() => {});
    }
    if (tab === 'citing' || tab === 'notes-of-decisions') return paneCites(pane, t, k, s, cnt, tab, params);
    if (tab === 'history') {
      if (!jur(t) && !window.LexActs) acts().then(() => { if (pane.isConnected) paneHistory(pane, t, k, s); }).catch(() => {});
      if (jur(t) && !window.LexStateLaws && !window.LEX_ACTS_OFF) C.loadScriptOnce('app-state-laws.js').then(() => window.LexStateLaws.ready()).then(() => { if (pane.isConnected) paneHistory(pane, t, k, s); }).catch(() => {});
      return paneHistory(pane, t, k, s);
    }
    if (tab === 'xref') return paneXref(pane, t, k, s);
    if (tab === 'regs') return s._sregs ? window.LexStateRegs.pane(pane, cite(t, k), s._sregs) : paneRegs(pane, t, k, s);
    if (tab === 'state-decisions') return paneState(pane, t, k, s, params);
    if (tab === 'articles') return paneArticles(pane, t, k, s, params);
    if ((tab === 'versions' || tab === 'leghist') && s._hist) {
      const tk = location.hash;
      return C.loadScriptOnce(tab === 'versions' ? 'app-usc-history.js' : 'app-leghist.js')
        .then(() => { if (location.hash === tk) (tab === 'versions' ? window.LexUSCHistory : window.LexLegHist).mount(pane, t, k, params, { cite: cite(t, k) }); })
        .catch(e => { pane.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
    }
    paneText(pane, t, k, s, sub, cnt);
  }
  /* Circuit splits about this section (data/split-links.js, scripts/build_split_links.py): splits whose question or sides
     cite the section ("28 U.S.C. § 2254", "§ 1983"), and splits about a major statute (#/statutes) whose page leads with
     this section ("Title IX" on 20 U.S.C. § 1681). Unresolved first, newest first; the rest are a link away. */
  function mountDoctrines(el, sid) {
    if (!el || !sid) return;
    const here = location.hash;
    Promise.all([C.loadData('doctrine-statutes', 'DOCTRINE_STATUTES'), C.loadData('doctrines-index', 'DOCTRINES_INDEX')]).then(([DS, DI]) => {
      if (location.hash !== here || !el.isConnected || !DS || !DS.d || !DI || !DI.d) return;
      const dname = new Map(DI.d.map(r => [r[0], r[1]]));
      const hits = [];
      for (const [did, rows] of Object.entries(DS.d)) {
        const m = rows.find(r => r[0] === sid);
        if (m && dname.has(did)) hits.push([did, dname.get(did), (m[3] || []).length]);
      }
      if (!hits.length) return;
      hits.sort((a, b) => b[2] - a[2] || a[1].localeCompare(b[1]));
      el.hidden = false;
      el.innerHTML = `<h4>Doctrines</h4><div class="tags" style="margin-bottom:6px">${hits.map(([did, nm]) => `<a class="tag" href="#/doctrines/${esc(did)}">${esc(nm)}</a>`).join('')}</div>
        <p class="attrib" style="margin:6px 0 0">Constitutional doctrines whose landmark cases construe this statute.</p>`;
    }).catch(() => {});
  }
  function mountSplits(el, t, k) {
    if (!el) return;
    const key = `${t}/${k}`;
    C.loadData('split-links', 'SPLIT_LINKS').then(L => {
      const acts = Object.keys(L.acts || {}).filter(a => L.acts[a][1] === key);
      const rows = Object.entries(L.s).filter(([, r]) => (r[6] || []).includes(key) || (r[7] || []).some(a => acts.includes(a)))
        .sort((a, b) => a[1][5] - b[1][5] || String(b[1][4]).localeCompare(String(a[1][4])));
      if (!rows.length || !el.isConnected) return;
      const why = r => (r[6] || []).includes(key) ? '' : ` · about the ${esc(L.acts[(r[7] || []).find(a => acts.includes(a))][0])}`;
      el.innerHTML = `<h4>Circuit splits</h4><ul class="mini-list">${rows.slice(0, 5).map(([id, r]) => `<li><a class="t" href="#/split/${esc(id)}">${esc(r[2])}</a><div class="m">${r[5] ? 'Resolved by the Supreme Court' : 'Unresolved'} · circuits split ${esc(r[3])}${why(r)}</div></li>`).join('')}</ul>
        ${rows.length > 5 ? `<a class="link-arrow" href="${hashFor('splits', { u: key })}">All ${fmt(rows.length)}</a>` : ''}
        <p class="muted-line code-splits-src">Courts of appeals that disagree on a question ${acts.length ? 'citing this section or about the Act it begins' : 'citing this section'}, from their published opinions; questions summarized by AI.</p>`;
      el.hidden = false;
    }).catch(() => {});
  }
  function mountCurated(t, k, gov, cr, J) {
    if (cr || J || !gov) return;
    const host = document.getElementById('code-curated');
    if (!host) return;
    const here = location.hash;
    C.loadData('statute-refs', 'STATUTE_REFS').then(ST => {
      const sp = ST.statutes.find(x => x.u === gov);
      return sp && C.loadData('statute-cases/' + sp.id, 'STATUTE_CASES_' + sp.id).catch(() => ({ c: [] })).then(({ c: rows }) => {
        if (location.hash !== here || !host.isConnected) return;
        const top = rows.slice(0, 8).map(r => `<li><a href="#/case/${esc(r[0])}">${esc(r[1])}</a>${r[2] ? ` <span class="muted-line">${esc(r[2])}${r[3] ? ` (${esc(r[3])})` : ''}</span>` : ''}</li>`).join('');
        const src = sp.w[0] ? `Summary from Wikipedia (<a href="${esc(sp.w[0])}" target="_blank" rel="noopener">${esc(sp.w[1] || sp.n)}</a>, CC BY-SA 4.0). ` : '';
        host.innerHTML = `<section class="code-curated panel" aria-label="About this statute">
          <h2>${esc(sp.n)} · Overview &amp; landmark cases</h2>
          ${sp.blurb ? `<p class="code-curated-blurb">${esc(sp.blurb)}</p>` : ''}
          ${rows.length ? `<details class="code-curated-cases"><summary>Landmark Supreme Court cases (${fmt(rows.length)})</summary><ul>${top}</ul>${rows.length > 8 ? `<p class="muted-line" style="margin:6px 0 0"><a href="#/statutes/${esc(sp.id)}">See all ${fmt(rows.length)} cases</a></p>` : ''}</details>` : ''}
          <p class="attrib" style="margin:8px 0 0">${src}<a href="#/statutes/${esc(sp.id)}">Page on this statute</a></p>
        </section>`;
      });
    }).catch(() => {});
  }
  /* Contents side panel on section pages: the title's outline, opened at the current section. Open/closed is remembered;
     on wide screens it sits beside the page (the page shifts right), on narrow ones it slides over it. */
  const TOC_KEY = 'lc-code-toc';
  function tocShell(J, t, meta) {
    const name = J ? `${J.short} · ${tlab(J, t)}${!J.codes && !/cons$/.test(t) && meta.h ? ', ' + tcase(meta.h) : ''}` : `Title ${t.replace(/a$/, ' App.')}, ${tcase(meta.h || '')}`;
    return `<aside class="code-toc" id="code-toc" aria-label="Contents"><div class="code-toc-top"><div class="code-toc-h"><a href="#/code/${esc(t)}">${esc(name)}</a><button type="button" class="code-toc-x" id="code-toc-x" title="Close contents" aria-label="Close contents">×</button></div>
      <input class="code-toc-q" id="code-toc-q" type="search" placeholder="Filter this ${J && J.codes ? 'code' : 'title'} by number or words" aria-label="Filter sections"></div>
      <div class="code-toc-list" id="code-toc-list"></div></aside><div class="code-toc-shade" id="code-toc-shade"></div>`;
  }
  function mountToc(O, f, t, k, L) {
    // the page fades in with a transform, which would pin a fixed panel to the page instead of the window: move it to <body>
    document.querySelectorAll('body > .code-toc, body > .code-toc-shade').forEach(x => x.remove());
    const box = document.getElementById('code-toc'), list = document.getElementById('code-toc-list');
    if (!box) return;
    document.body.append(box, document.getElementById('code-toc-shade'));
    const hdr = document.querySelector('header');
    document.documentElement.style.setProperty('--code-toc-top', (hdr ? Math.max(0, hdr.getBoundingClientRect().bottom) : 0) + 'px');
    const onPath = new Set(L.path);
    const leaf = c => `<a class="code-toc-s${c[0] === k ? ' on' : ''}${c[2] ? ' gone' : ''}" href="${secHref(t, c[0])}"${c[0] === k ? ' aria-current="page"' : ''}><b>${esc(label(t, c[0]))}</b> ${esc(c[1] || '')}</a>`;
    const kids = nodes => nodes.map(c => Array.isArray(c[3])
      ? `<details class="code-toc-n"${onPath.has(c) ? ' open' : ''}><summary>${esc([nodeLabel(c), tcase(c[2] || '')].filter(Boolean).join('. '))}</summary><div data-i="${nodeId(c)}">${onPath.has(c) ? kids(c[3]) : ''}</div></details>`
      : leaf(c)).join('');
    // children of a closed node are drawn when it is first opened (a title can hold thousands of sections)
    const ids = new Map(); let seq = 0;
    function nodeId(c) { if (!ids.has(c)) ids.set(c, String(seq++)); return ids.get(c); }
    const byId = () => { const m = {}; ids.forEach((v, c) => { m[v] = c; }); return m; };
    const tree = () => { list.innerHTML = kids(O.tree); };
    tree();
    list.addEventListener('toggle', e => {
      const d = e.target; if (!d.open) return;
      const host = d.querySelector(':scope > div');
      if (host && !host.innerHTML) host.innerHTML = kids(byId()[host.dataset.i][3]);
    }, true);
    const q = document.getElementById('code-toc-q');
    q.addEventListener('input', () => {
      const v = q.value.trim().toLowerCase();
      if (!v) return tree();
      const words = v.split(/\s+/);
      const hits = f.leaves.filter(x => { const h = (label(t, x.k) + ' ' + (x.h || '')).toLowerCase(); return words.every(w => h.includes(w)); });
      list.innerHTML = hits.length ? hits.slice(0, 300).map(x => leaf([x.k, x.h, x.st])).join('') + (hits.length > 300 ? `<p class="muted-line">${fmt(hits.length - 300)} more; narrow the filter.</p>` : '') : '<p class="muted-line">No section matches.</p>';
    });
    const set = (open, remember = true) => {
      document.body.classList.toggle('code-toc-open', open);
      const tbtn = document.getElementById('code-toc-btn');
      if (tbtn) tbtn.setAttribute('aria-expanded', String(open));
      if (remember) {
        try { localStorage.setItem(TOC_KEY, open ? '1' : '0'); } catch (e) {}
      }
      if (open) { const cur = list.querySelector('.on'); if (cur) cur.scrollIntoView({ block: 'center' }); }
    };
    let saved = null; try { saved = localStorage.getItem(TOC_KEY); } catch (e) {}
    // Below 1280px the contents drawer overlays the statute. Only open it on request.
    set(window.innerWidth >= 1280 && saved !== '0', false);
    document.getElementById('code-toc-btn').addEventListener('click', () => set(!document.body.classList.contains('code-toc-open')));
    document.getElementById('code-toc-x').addEventListener('click', () => { set(false); const b = document.getElementById('code-toc-btn'); if (b) b.focus(); });
    document.getElementById('code-toc-shade').addEventListener('click', () => set(false));
    box.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('code-toc-open')) { set(false); const b = document.getElementById('code-toc-btn'); if (b) b.focus(); } });
    // leaving the section pages closes the panel's page shift (including CFR, Federal Register, materials and states)
    const off = () => { if (!/^#\/code\/(?!cfr(?:\/|$)|fedreg(?:\/|$)|materials(?:\/|$)|regs(?:\/|$)|states(?:\/|$))[^/]+\/./.test(location.hash)) { document.body.classList.remove('code-toc-open'); document.querySelectorAll('body > .code-toc, body > .code-toc-shade').forEach(x => x.remove()); } };
    if (!window._lcTocOff) { window._lcTocOff = 1; window.addEventListener('hashchange', off); }
  }
  function pathIdx(O, chain) {
    const out = []; let nodes = O.tree;
    for (const n of chain) { const j = nodes.indexOf(n); out.push(j); nodes = n[3]; }
    return out.join('.');
  }

  function statuteBlock(x, sub) {
    if (typeof x[2] === 'string' && x[2].startsWith('<table class="usc-statute-table">'))
      return '<div class="usc-b usc-table-wrap" tabindex="0">' + x[2] + '</div>';
    const hit = sub && (x[1] === sub || x[1].startsWith(sub + '/'));
    const anchor = sub !== undefined && x[1] ? ` data-a="${esc(x[1])}"` : '';
    return `<p class="usc-b d${Math.min(x[0], 6)}${hit ? ' hit' : ''}"${anchor}>${x[2]}</p>`;
  }

  function paneText(pane, t, k, s, sub, cnt) {
    const b = s.b || [];
    const versions = (s.versions || []).map(v => `<details class="code-version"><summary>Also printed under this number · ${esc(v.h || v.n)}${v.st ? ' (' + esc(v.st) + ')' : ''}</summary>
      ${v.editionNote ? `<p class="muted-line">${esc(v.editionNote)}</p>` : ''}
      <div class="usc-text">${v.b.map(x => statuteBlock(x)).join('')}</div>
      ${v.src ? `<p class="usc-src">${v.src}</p>` : ''}</details>`).join('');
    const statusNote = (s.notes || []).find(n => /removalDescription|codification|transfer/i.test(n[0]));
    pane.innerHTML = (b.length ? `<div class="usc-text">${b.map(x => statuteBlock(x, sub || '')).join('')}</div>` : '')
      + (!b.length && statusNote ? `<div class="usc-text"><p>${statusNote[2].replace(/^<p>|<\/p>$/g, '')}</p></div>` : '')
      + (s.fn && s.fn.length ? window.LexCodeNotes.listHtml(s) : '')
      + (s.src ? `<p class="usc-src"><b>Source:</b> ${s.src}</p>` : '')
      + versions + `<div id="code-terms"></div><div id="code-st-preview"></div><div id="code-nod-preview"></div>`
      + `<p class="attrib">${jur(t) ? esc(jur(t).src) : `Text: United States Code (Office of the Law Revision Counsel), release point ${esc(RP.split('&')[0])}; public domain.`} Click a subsection's number for a link to it.</p>`;
    pane.querySelectorAll('.usc-b[data-a] .usc-num').forEach(n => {
      n.title = 'Link to this subsection'; n.style.cursor = 'pointer';
      n.addEventListener('click', () => { const a = n.closest('.usc-b').dataset.a; location.hash = secHref(t, k, a); });
    });
    if (s.fn && s.fn.length) window.LexCodeNotes.wire(pane);
    const hit = pane.querySelector('.usc-b.hit');
    if (hit) setTimeout(() => hit.scrollIntoView({ block: 'center' }), 50);
    // links to the section's own parts (app-code-refs.js), before the terms are marked
    const inner = jur(t) ? Promise.resolve() : C.loadScriptOnce('app-code-refs.js').then(() => { if (pane.isConnected) window.LexCodeRefs.link(pane.querySelector('.usc-text') || pane, a => secHref(t, k, a)); }).catch(() => {});
    if (!jur(t)) Promise.all([acts(), inner]).then(([A]) => { A.relinkLaws(pane); A.markTerms(pane, `${t}/${k}`, s.src); }).catch(() => {});
    // words opinions have defined while citing this section (scripts/build_defined_words.py)
    if (!jur(t)) C.loadData('defined/usc', 'DEFINED_USC').then(D => {
      const W = D[`${t}/${k}`], host = pane.querySelector('#code-terms');
      if (W && host) host.innerHTML = `<h2>How courts define its terms</h2><div class="suggest">${W.map(([w, n]) => `<a class="chip" href="${hashFor('defined', { w })}">${esc(w)}${n > 1 ? ` <small>${n}</small>` : ''}</a>`).join('')}</div>
        <p class="muted-line">Words that opinions define while citing this section. The number is how many do.</p>`;
    }).catch(() => {});
    if (s._st) consCites(t, k).then(R => {
      const host = document.getElementById('code-st-preview'); if (!host) return;
      host.innerHTML = `<h2>${esc(s._st.court)} decisions citing ${esc(label(t, k))}</h2>${stateList(t, R.slice(0, 5))}<p><a class="btn btn-ghost" href="${secHref(t, k, '', 'state-decisions')}">${R.length > 5 ? `All ${fmt(R.length)} state court decisions` : 'State court decisions'}</a></p>`;
    }).catch(() => {});
    if (cnt[0] + cnt[1]) cites(t, k).then(D => {
      const host = document.getElementById('code-nod-preview'); if (!host) return;
      const rows = D.rows.map((r, i) => [r, i]).slice(0, 5);
      host.innerHTML = `<h2>Leading decisions citing ${esc(label(t, k))}</h2>${citeList(rows, D.sn, t, k)}<p><a class="btn btn-ghost" href="${secHref(t, k, '', 'citing')}">All ${fmt(D.rows.length)} citing decisions</a> <a class="btn btn-ghost" href="${secHref(t, k, '', 'notes-of-decisions')}">Notes of decisions</a></p>`;
    }).catch(() => {});
  }

  function citeList(rows, sn, t, k, chunks) {
    return `<ul class="usc-cites">${rows.map(([r, i]) => {
      const snip = (chunks ? (chunks[Math.floor(i / CHUNK)] || [])[i % CHUNK] : sn[i]) || '';
      return `<li>${bars(r[5])}<div><a href="${caseHref(r)}"><b>${esc(r[3] || 'Untitled')}</b></a> <span class="m">${esc(r[0] === 'cadc' && /F\. Supp|F\.R\.D/.test(r[4] || '') ? 'D.D.C.' : COURTS[r[0]] || r[0])}${r[2] ? ' · ' + esc(fmtDate(r[2])) : ''}${r[4] ? ' · ' + esc(r[4]) : ''}${r[8] ? ' · <span class="usc-cn" title="Flagged as a constitutional case">constitutional</span>' : ''}${r[7] && !(r[7] & 1) ? ` · in a ${r[7] & 4 ? 'dissent' : 'concurrence'}` : ''}</span>
        <div class="m2">Cited ${r[5]} time${r[5] === 1 ? '' : 's'}${r[6].length ? ' · ' + r[6].map(p => `<a href="${secHref(t, k, p)}">${esc(subLabel(p))}</a>`).join(', ') : ''}</div>
        ${snip ? `<blockquote class="usc-snip">${esc(snip)}</blockquote>` : ''}</div></li>`;
    }).join('')}</ul>`;
  }

  // notes of decisions by issue (scripts/build_issue_notes.py), for sections whose subsections do not separate the cases
  const ISSUE_WIDE = { '28/1331': 'federal question and supplemental jurisdiction', '28/1332': 'diversity jurisdiction', '28/1257': 'review of state court judgments', '28/1291': 'which orders can be appealed', '5/552': 'the Freedom of Information Act', '42/12112': 'the Americans with Disabilities Act and the Rehabilitation Act', '35/101': 'patent law', '28a/Civil-23': 'class actions', '9/2': 'the Federal Arbitration Act', '15/78j': 'section 10(b) and Rule 10b-5', '28/2680': 'the Federal Tort Claims Act', '29/207': 'the Fair Labor Standards Act', '42/1988': 'attorney’s fees for the prevailing party', '18/1341': 'mail and wire fraud', '29/158': 'unfair labor practices and the National Labor Relations Act', '29/1132': 'ERISA', '5/706': 'the Administrative Procedure Act’s review provisions', '15/1': 'the Sherman Act and related antitrust law', '52/10301': 'the Voting Rights Act' };
  const BY_ISSUE = ['5/552', '5/706', '8/1227', '9/2', '11/523', '15/1', '15/78j', '15/1125', '17/106', '18/924', '18/1341', '18/1962', '28/1257', '28/1291', '28/1331', '28/1332', '28/1441', '28/2241', '28/2254', '28/2255', '28/2680', '28a/Civil-12', '28a/Civil-23', '28a/Civil-56', '29/158', '29/207', '29/623', '29/1132', '35/101', '42/1981', '42/1983', '42/1988', '42/2000e-2', '42/4332', '42/12112', '45/51', '52/10301'];
  const issueSeg = (t, k, on) => `<div class="seg usc-ndseg"><a class="${on ? 'on' : ''}" href="${hashFor(`code/${t}/${k}`, { tab: 'notes-of-decisions' })}">By issue</a><a class="${on ? '' : 'on'}" href="${hashFor(`code/${t}/${k}`, { tab: 'notes-of-decisions', nd: 'sub' })}">All courts, by subsection</a></div>`;
  function paneIssues(pane, t, k, params) {
    const f = `${t}_${k}`;
    pane.innerHTML = '<p class="muted-line">Loading notes of decisions…</p>';
    return script(window.lcUrl(`data/usc-issues/${f}.js`), () => (window.USC_ISS || {})[`${t}/${k}`]).then(D => {
      const row = r => `<li><a href="#/case/${esc(r[0])}"><b>${esc(r[1])}</b></a> <span class="m">${[esc(r[3]), esc(r[2])].filter(Boolean).join(' · ')}</span>${r[4] ? `<blockquote class="usc-snip">${esc(r[4])}${r[5] ? ` <a class="usc-pg" href="#/case/${esc(r[0])}?tab=opinion&pg=${esc(r[5])}">${r[6] ? `${esc(r[6])} at` : 'page'} ${esc(r[5])}</a>` : ''}</blockquote>` : ''}</li>`;
      pane.innerHTML = `${issueSeg(t, k, true)}
        <p class="muted-line">${fmt(new Set(D.t.flatMap(x => x[1].map(r => r[0]))).size)} Supreme Court decisions ${ISSUE_WIDE[`${t}/${k}`] ? 'on ' + ISSUE_WIDE[`${t}/${k}`] : 'under ' + esc(cite(t, k))}, by the issues they spend the most time on. Each quotation is from the Court’s own opinion.</p>
        <nav class="usc-iss" aria-label="Issues">${D.t.map((x, i) => `<button type="button" class="chip" data-iss="${i}">${esc(x[0])} <small>${fmt(x[1].length)}</small></button>`).join('')}</nav>
        ${D.t.map((x, i) => `<section class="usc-nod" id="iss-${i}"><h3 tabindex="-1">${esc(x[0])} <small>${fmt(x[1].length)}</small></h3><ul class="usc-ilist">${x[1].slice(0, 5).map(row).join('')}</ul>${x[1].length > 5 ? `<details><summary>${fmt(x[1].length - 5)} more</summary><ul class="usc-ilist" data-more="${i}"></ul></details>` : ''}</section>`).join('')}
        <p class="attrib">Sorted by a word search of the opinions, so a case can be missing or under an issue it treats only in part. Opinions: Caselaw Access Project (Harvard Law School Library), CourtListener (Free Law Project) and supremecourt.gov. Public domain.</p>`;
      pane.querySelectorAll('[data-iss]').forEach(b => { b.onclick = () => { const h = pane.querySelector(`#iss-${b.dataset.iss} h3`); h.scrollIntoView({ block: 'start' }); h.focus({ preventScroll: true }); }; });
      pane.querySelectorAll('.usc-nod details').forEach(d => d.addEventListener('toggle', () => { const u = d.querySelector('[data-more]'); if (d.open && !u.firstChild) u.innerHTML = D.t[+u.dataset.more][1].slice(5).map(row).join(''); }));
      const at = params.get('iss'), go = at && pane.querySelector(`[data-iss="${CSS.escape(at)}"]`);   // from a search or a case page
      if (go) setTimeout(() => go.click(), 60);
    });
  }

  function paneCites(pane, t, k, s, cnt, tab, params) {
    if (tab === 'notes-of-decisions' && BY_ISSUE.includes(`${t}/${k}`) && params.get('nd') !== 'sub') { paneIssues(pane, t, k, params).catch(() => { params.set('nd', 'sub'); paneCites(pane, t, k, s, cnt, tab, params); }); return; }
    if (!(cnt[0] + cnt[1])) { pane.innerHTML = '<p class="muted-line" style="margin-top:18px">No Supreme Court or circuit decision on this site cites this section.</p>'; return; }
    pane.innerHTML = '<p class="muted-line">Loading citing decisions…</p>';
    cites(t, k).then(D => {
      const all = D.rows.map((r, i) => [r, i]);
      const court = params.get('court') || '', cn = params.get('cn') === '1', deep = params.get('deep') === '1' || tab === 'notes-of-decisions';
      const subq = params.get('sub') || '', sort = params.get('sort') || 'depth', page = Math.max(0, +(params.get('p') || 0)), q = (params.get('q') || '').toLowerCase();
      const courts = {}; all.forEach(([r]) => { courts[r[0]] = (courts[r[0]] || 0) + 1; });
      const tops = {}; all.forEach(([r]) => new Set(r[6].map(p => p.split('/')[0])).forEach(x => { tops[x] = (tops[x] || 0) + 1; }));
      let rows = all.filter(([r]) => (!court || r[0] === court) && (!cn || r[8]) && (!subq || r[6].some(p => p === subq || p.startsWith(subq + '/'))) && (!q || (r[3] || '').toLowerCase().includes(q)));
      const H = (o) => hashFor(`code/${t}/${k}`, Object.assign({ tab, court: court || undefined, cn: cn ? 1 : undefined, nd: params.get('nd') || undefined, sub: subq || undefined, sort: sort === 'depth' ? undefined : sort, q: q || undefined }, o));
      const filters = `<div class="code-filters" data-keep-scroll>
        <div class="suggest"><a class="chip ${!court ? 'on' : ''}" href="${H({ court: undefined, p: undefined })}">All courts · ${fmt(all.length)}</a>${Object.keys(COURTS).filter(c => courts[c]).map(c => `<a class="chip ${court === c ? 'on' : ''}" href="${H({ court: c, p: undefined })}">${esc(COURTS[c])} · ${fmt(courts[c])}</a>`).join('')}</div>
        ${Object.keys(tops).length > 1 ? `<div class="suggest"><a class="chip ${!subq ? 'on' : ''}" href="${H({ sub: undefined, p: undefined })}">Any subsection</a>${Object.keys(tops).sort((a, b) => tops[b] - tops[a]).slice(0, 16).map(x => `<a class="chip ${subq === x ? 'on' : ''}" href="${H({ sub: x, p: undefined })}">(${esc(x)}) · ${fmt(tops[x])}</a>`).join('')}</div>` : ''}
        <div class="code-frow"><a class="chip ${cn ? 'on' : ''}" href="${H({ cn: cn ? undefined : 1, p: undefined })}">Constitutional cases only</a>
        ${tab === 'citing' ? `<div class="seg"><a class="${sort === 'depth' ? 'on' : ''}" href="${H({ sort: undefined, p: undefined })}">Most discussed</a><a class="${sort === 'new' ? 'on' : ''}" href="${H({ sort: 'new', p: undefined })}">Newest</a><a class="${sort === 'old' ? 'on' : ''}" href="${H({ sort: 'old', p: undefined })}">Oldest</a></div>` : ''}
        <form data-cq><input type="search" class="input" name="q" value="${esc(q)}" placeholder="Filter by case name" aria-label="Filter by case name"></form></div></div>`;
      const loadChunks = need => Promise.all([...need].map(c => citeChunk(t, k, c).then(x => [c, x]).catch(() => [c, []]))).then(xs => { const o = {}; xs.forEach(([c, x]) => { o[c] = x; }); return o; });
      if (tab === 'notes-of-decisions') {
        // decisions that discuss the section (cited 3 or more times), grouped by the top-level subsection they cite
        const disc = rows.filter(([r]) => r[5] >= 3);
        const groups = {};
        disc.forEach(x => { const ts = [...new Set(x[0][6].map(p => p.split('/')[0]))]; (ts.length ? ts : ['']).forEach(g => (groups[g] = groups[g] || []).push(x)); });
        const order = Object.keys(groups).sort((a, b) => (a === '') - (b === '') || a.localeCompare(b, undefined, { numeric: true }));
        const open = params.get('g');
        const shownBy = g => (open === g ? groups[g] : groups[g].slice(0, 6));
        const need = new Set(); order.forEach(g => shownBy(g).forEach(([, i]) => need.add(Math.floor(i / CHUNK))));
        pane.innerHTML = '<p class="muted-line">Loading quotations…</p>';
        return loadChunks(need).then(ch => {
          pane.innerHTML = `${BY_ISSUE.includes(`${t}/${k}`) ? issueSeg(t, k, false) : ''}${filters}<p class="muted-line">Decisions on this site that discuss ${esc(cite(t, k))} at some length (they cite it three or more times), grouped by the subsection they cite, Supreme Court first, then by how often the opinion cites it. Each note quotes the sentence where the opinion first cites the section; nothing is paraphrased. ${fmt(disc.length)} of ${fmt(rows.length)} citing decisions.</p>`
            + (order.length ? order.map(g => `<section class="usc-nod"><h3>${g ? `${esc(label(t, k))}(${esc(g)})` : 'The section as a whole'} <small>${fmt(groups[g].length)}</small></h3>${citeList(shownBy(g), null, t, k, ch)}${groups[g].length > 6 && open !== g ? `<a class="link-arrow" href="${H({ g })}">All ${fmt(groups[g].length)}</a>` : ''}</section>`).join('') : '<p class="muted-line">No decision here cites this section three or more times. See all citing references.</p>');
          wire(pane, H);
        });
      }
      if (sort === 'new') rows.sort((a, b) => (b[0][2] || '').localeCompare(a[0][2] || ''));
      else if (sort === 'old') rows.sort((a, b) => (a[0][2] || '').localeCompare(b[0][2] || ''));
      const pages = Math.max(1, Math.ceil(rows.length / PER)), pg = Math.min(page, pages - 1);
      const shown = rows.slice(pg * PER, pg * PER + PER);
      const need = new Set(shown.map(([, i]) => Math.floor(i / CHUNK)));
      pane.innerHTML = '<p class="muted-line">Loading quotations…</p>';
      loadChunks(need).then(ch => {
        pane.innerHTML = `${filters}<p class="muted-line">${fmt(rows.length)} decision${rows.length === 1 ? '' : 's'}${rows.length !== all.length ? ` of ${fmt(all.length)}` : ''}. The bars show how much the opinion relies on the section (how often it cites it: once, 2–3, 4–9, 10 or more times). Subsections listed are the ones the opinion cites.</p>
          ${citeList(shown, null, t, k, ch)}
          ${pages > 1 ? `<div class="code-pager" data-keep-scroll>${pg > 0 ? `<a class="btn btn-ghost" href="${H({ p: pg - 1 || undefined })}">Previous</a>` : ''}<span>Page ${pg + 1} of ${fmt(pages)}</span>${pg < pages - 1 ? `<a class="btn btn-ghost" href="${H({ p: pg + 1 })}">Next</a>` : ''}</div>` : ''}
          <p class="attrib">Found by reading the opinions on this site for citations of this section ("${esc(cite(t, k))}", and the short form "${esc(label(t, k))}" in an opinion that also gives the full citation). Supreme Court opinions: Caselaw Access Project and supremecourt.gov; circuit opinions: CourtListener bulk data (Free Law Project). Public domain.</p>`;
        wire(pane, H);
      });
    }).catch(e => { pane.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
  }
  // the state high court's decisions citing a section of its constitution: [id, date, name, citation, times cited, opinions (1 court's,
  // 2 concurrence, 4 dissent), times the decision is cited, the citing passage, the court's key when it is the state's other high court]
  function stateList(t, rows) {
    const st = t.slice(0, 2);
    return `<ul class="usc-cites">${rows.map(r => `<li>${bars(r[4])}<div><a href="#/state-court/${esc(r[8] || st)}/${esc(r[1].slice(0, 4))}/${esc(r[0])}"><b>${esc(r[2])}</b></a> <span class="m">${[esc(fmtDate(r[1])), esc(r[3]), r[5] & 1 ? '' : `in a ${r[5] & 4 ? 'dissent' : 'concurrence'}`].filter(Boolean).join(' · ')}</span>
        <div class="m2">Cites it ${r[4]} time${r[4] === 1 ? '' : 's'}${r[6] ? ` · later cited by ${fmt(r[6])} of the court's constitutional decisions` : ''}</div>
        ${r[7] ? `<blockquote class="usc-snip">${esc(r[7])}</blockquote>` : ''}</div></li>`).join('')}</ul>`;
  }
  function paneState(pane, t, k, s, params) {
    if (!s._st) { pane.innerHTML = '<p class="muted-line" style="margin-top:18px">No state court decision on this site cites this section.</p>'; return; }
    pane.innerHTML = '<p class="muted-line">Loading decisions…</p>';
    consCites(t, k).then(all => {
      const sort = params.get('sort') || 'depth', q = (params.get('q') || '').toLowerCase(), page = Math.max(0, +(params.get('p') || 0));
      const H = o => hashFor(`code/${t}/${k}`, Object.assign({ tab: 'state-decisions', sort: sort === 'depth' ? undefined : sort, q: q || undefined }, o));
      const rows = all.filter(r => !q || r[2].toLowerCase().includes(q) || (r[3] || '').toLowerCase().includes(q));
      if (sort === 'cited') rows.sort((a, b) => b[6] - a[6]);
      else if (sort === 'new') rows.sort((a, b) => b[1].localeCompare(a[1]));
      else if (sort === 'old') rows.sort((a, b) => a[1].localeCompare(b[1]));
      const pages = Math.max(1, Math.ceil(rows.length / PER)), pg = Math.min(page, pages - 1);
      pane.innerHTML = `<div class="code-filters" data-keep-scroll><div class="code-frow">
          <div class="seg">${[['depth', 'Most discussed'], ['cited', 'Most cited'], ['new', 'Newest'], ['old', 'Oldest']].map(([v, l]) => `<a class="${sort === v ? 'on' : ''}" href="${H({ sort: v === 'depth' ? undefined : v, p: undefined })}">${l}</a>`).join('')}</div>
          <form data-cq><input type="search" class="input" name="q" value="${esc(q)}" placeholder="Filter by case name" aria-label="Filter by case name"></form></div></div>
        <p class="muted-line">${fmt(rows.length)} decision${rows.length === 1 ? '' : 's'}${rows.length !== all.length ? ` of ${fmt(all.length)}` : ''} of the ${esc(s._st.court)}. The bars show how often the opinion cites the section.${s._st.cut ? ` Decisions before ${esc(s._st.cut.slice(0, 4))} are left out, because this section had another number or wording until shortly before then.` : s._st.und ? ` Decisions before ${esc(s._st.und.slice(0, 4))} are listed only if they name the ${esc(s._st.year)} constitution.` : ''}</p>
        ${rows.length ? stateList(t, rows.slice(pg * PER, pg * PER + PER)) : '<p class="muted-line">No case name matches.</p>'}
        ${pages > 1 ? `<div class="code-pager" data-keep-scroll>${pg > 0 ? `<a class="btn btn-ghost" href="${H({ p: pg - 1 || undefined })}">Previous</a>` : ''}<span>Page ${pg + 1} of ${fmt(pages)}</span>${pg < pages - 1 ? `<a class="btn btn-ghost" href="${H({ p: pg + 1 })}">Next</a>` : ''}</div>` : ''}
        <p class="attrib">Found by a word search of the court's constitutional decisions, so some citations may be missed. Opinions: CourtListener (Free Law Project), public domain.</p>`;
      wire(pane, H);
    }).catch(e => { pane.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
  }
  function wire(pane, H) {
    const f = pane.querySelector('[data-cq]');
    if (f) f.addEventListener('submit', e => { e.preventDefault(); location.hash = H({ q: f.q.value.trim() || undefined, p: undefined }); });
  }

  // a state's history line with its session laws linked (app-state-laws.js), once that file is loaded
  const SL = (t, html) => window.LexStateLaws && jur(t) ? window.LexStateLaws.linkHist(jur(t).key, html) : html;
  function paneHistory(pane, t, k, s) {
    const hist = s.hist || [];
    const notes = (s.notes || []).slice().sort((a, b) => { const ia = NOTE_ORDER.indexOf(a[0]), ib = NOTE_ORDER.indexOf(b[0]); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); });
    const HLp = !!(jur(t) && jur(t).histLast);
    pane.innerHTML = `<h2>${HLp ? 'Latest action' : 'Enactment and amendments'}</h2>
      ${hist.length ? `<div class="usc-table-wrap" tabindex="0"><table class="usc-hist"><thead><tr><th>Date</th><th>Law</th>${jur(t) ? '' : '<th>Statutes at Large</th>'}</tr></thead><tbody>${hist.map((h, j) => `<tr><td>${h[1] ? esc(hDate(h[1])) : '—'}</td><td>${h[3] ? `<a href="${esc(h[3])}" target="_blank" rel="noopener">${esc(h[0])} ↗</a>` : SL(t, esc(h[0]))}${j === 0 && !HLp ? ` <span class="tag">${jur(t) ? 'earliest' : 'enacted'}</span>` : ''}</td>${jur(t) ? '' : `<td>${h[2] ? `<a href="https://www.govinfo.gov/link/statute/${esc(h[2].replace(/\s*Stat\.\s*/, '/'))}" target="_blank" rel="noopener">${esc(h[2])} ↗</a>` : '—'}</td>`}</tr>`).join('')}</tbody></table></div>` : '<p class="muted-line">No source credit.</p>'}
      ${s.src ? `<p class="usc-src"><b>Source credit, as printed:</b> ${jur(t) ? SL(t, s.src) : !window.LexActs ? s.src : LexActs.linkLaws(s.src)}</p>` : ''}
      ${jur(t) && window.LexStateLaws ? `<p class="muted-line"><span>Each session law in the line links to a page of the sections it changed (<a href="#/state-laws/${esc(jur(t).key)}">all ${esc(jur(t).short || '')} session laws</a>).</span></p>` : ''}
      ${notes.length ? `<h2>Notes</h2><p class="muted-line">${jur(t) ? 'The official notes published with the code.' : "The Law Revision Counsel's editorial and statutory notes: amendments, effective dates, short titles, codification and related provisions."}</p>${notes.map(n => `<details class="usc-note"${/amendments|shortTitle$|effectiveDate$/.test(n[0]) ? ' open' : ''}><summary>${esc(n[1] || n[0])}</summary><div>${jur(t) || !window.LexActs ? n[2] : LexActs.linkLaws(n[2])}</div></details>`).join('')}` : ''}
      ${s._hist ? `<p class="ush-links"><a class="link-arrow" href="${secHref(t, k, '', 'versions')}">Earlier versions and compare</a> <a class="link-arrow" href="${secHref(t, k, '', 'leghist')}">Legislative history of each law</a></p>` : ''}
      <p class="attrib">${jur(t) ? esc(jur(t).src) : 'Source credits and notes: United States Code (Office of the Law Revision Counsel); public laws and the Statutes at Large on GovInfo (U.S. Government Publishing Office). Public domain.'}</p>`;
  }

  function paneXref(pane, t, k, s) {
    const xh = s.xh || {};
    const list = (arr, empty) => arr && arr.length ? `<ul class="code-hits">${arr.map(r => `<li><a href="${refHref(r)}"><b>${esc(refCite(r))}</b> <span>${esc(xh[r] || 'former section number (not in the current Code)')}</span></a></li>`).join('')}</ul>` : `<p class="muted-line">${empty}</p>`;
    pane.innerHTML = `<h2>Sections this section refers to</h2>${list(s.xo, 'The text refers to no other section by number.')}
      ${(s.xn || []).length ? `<h3>Also named in its notes</h3>${list(s.xn, '')}` : ''}
      <h2>Sections that refer to this one <small>${fmt(s.xiN || (s.xi || []).length)}</small></h2>${list(s.xi, 'No other section of the Code refers to this one by number.')}${s.xiN ? `<p class="muted-line">Showing the first 300 of ${fmt(s.xiN)}.</p>` : ''}
      <p class="attrib">From the links the Law Revision Counsel marks in the Code's text and notes.</p>`;
  }

  function paneArticles(pane, t, k, s, params) {
    pane.innerHTML = '<p class="muted-line">Loading articles…</p>';
    C.ensureArticles(false).then(() => {
      const byId = new Map(C.articleList().map(a => [a.id, a]));
      const subq = params.get('sub') || '', page = Math.max(0, +(params.get('p') || 0)), many = params.get('many') === '1';
      const all = s._arts.filter(r => byId.has(r[0]));
      const tops = {}; all.forEach(r => new Set(r[2].map(p => p.split('/')[0])).forEach(x => { tops[x] = (tops[x] || 0) + 1; }));
      const rows = all.filter(r => (!subq || r[2].some(p => p === subq || p.startsWith(subq + '/'))) && (!many || r[1] >= 3));
      const H = o => hashFor(`code/${t}/${k}`, Object.assign({ tab: 'articles', sub: subq || undefined, many: many ? 1 : undefined }, o));
      const pages = Math.max(1, Math.ceil(rows.length / PER)), pg = Math.min(page, pages - 1);
      const shown = rows.slice(pg * PER, pg * PER + PER);
      const nMany = all.filter(r => r[1] >= 3).length;
      pane.innerHTML = `<div class="code-filters" data-keep-scroll>
          ${Object.keys(tops).length > 1 ? `<div class="suggest"><a class="chip ${!subq ? 'on' : ''}" href="${H({ sub: undefined, p: undefined })}">Any subsection</a>${Object.keys(tops).sort((a, b) => tops[b] - tops[a]).slice(0, 16).map(x => `<a class="chip ${subq === x ? 'on' : ''}" href="${H({ sub: x, p: undefined })}">(${esc(x)}) · ${fmt(tops[x])}</a>`).join('')}</div>` : ''}
          ${nMany && nMany < all.length ? `<div class="code-frow"><a class="chip ${many ? 'on' : ''}" href="${H({ many: many ? undefined : 1, p: undefined })}" title="Articles that cite the section three or more times">Cited 3+ times · ${fmt(nMany)}</a></div>` : ''}</div>
        <p class="muted-line">${fmt(rows.length)} article${rows.length === 1 ? '' : 's'}${rows.length !== all.length ? ` of ${fmt(all.length)}` : ''} on this site that cite${rows.length === 1 ? 's' : ''} ${esc(cite(t, k))}, the ones that cite it most first. The bars show how often each article cites it (once, 2–3, 4–9, 10 or more times).</p>
        <ul class="usc-cites">${shown.map(([id, n, subs]) => { const a = byId.get(id); return `<li><span class="usc-depth d${depth(n)}" title="Cited ${n} time${n === 1 ? '' : 's'} in the article">${'<i></i>'.repeat(4)}</span><div><a href="#/article/${encodeURIComponent(id)}"><b>${esc(a.t)}</b></a> <span class="m">${esc((a.a || []).slice(0, 3).join(', ') + ((a.a || []).length > 3 ? ' et al.' : ''))}${a.a && a.a.length ? ' · ' : ''}${esc(C.journalName(a.j) || '')}${a.y ? ' · ' + a.y : ''}</span>
          <div class="m2">Cited ${n} time${n === 1 ? '' : 's'}${subs.length ? ' · ' + subs.map(p => `<a href="${secHref(t, k, p)}">${esc(subLabel(p))}</a>`).join(', ') : ''}</div></div></li>`; }).join('')}</ul>
        ${pages > 1 ? `<div class="code-pager" data-keep-scroll>${pg > 0 ? `<a class="btn btn-ghost" href="${H({ p: pg - 1 || undefined })}">Previous</a>` : ''}<span>Page ${pg + 1} of ${fmt(pages)}</span>${pg < pages - 1 ? `<a class="btn btn-ghost" href="${H({ p: pg + 1 })}">Next</a>` : ''}</div>` : ''}
        <p class="attrib">Found by reading the free full texts of the articles on this site (from CORE) for citations of this section, with the same rules as for the opinions ("${esc(cite(t, k))}", and the short form "${esc(label(t, k))}" in an article that also gives the full citation). Articles with no free full text are not included.</p>`;
    }).catch(e => { pane.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
  }

  function paneRegs(pane, t, k, s) {
    const groups = s._regs.split(';').map(g => { const [ct, ps] = g.split(':'); return [ct, ps.split(',')]; });
    pane.innerHTML = `<h2>Related regulations</h2><p class="muted-line">Parts of the Code of Federal Regulations that name ${esc(cite(t, k))} as their rulemaking authority, or as a statute they interpret or apply, in the agencies' own authority citations. Read a part in <a href="#/code/cfr">Federal regulations</a> or open the current eCFR directly (↗).</p>
      ${groups.map(([ct, ps]) => `<h3 class="code-regs-h">Title ${esc(ct)} CFR <small>${esc(CFR[+ct] || '')}</small></h3><div class="code-regs">${ps.map(p => `<span class="tag"><a href="#/code/cfr/${esc(ct)}/${esc(p)}">${esc(ct)} CFR Part ${esc(p)}</a> <a href="https://www.ecfr.gov/current/title-${esc(ct)}/part-${esc(p)}" target="_blank" rel="noopener" aria-label="Open ${esc(ct)} CFR Part ${esc(p)} on eCFR">↗</a></span>`).join(' ')}</div>`).join('')}
      <p class="attrib">From the Parallel Table of Authorities and Rules (Office of the Federal Register, CFR Index and Finding Aids, revised as of January 1, ${esc((window.USC_R || {})._ed || '')}; GovInfo, public domain). Agencies supply these citations, so a few may be out of date or very broad. Regulation text: eCFR (ecfr.gov).</p>`;
  }

  /* ------------------------------------------------------------ on case pages: the Code sections a decision cites */
  /* The sections a decision is about: cited 3+ times in its opinions and at least a quarter as often as its most-cited section
     (6+ for the routine jurisdiction and procedure sections), plus any section the Court's holding names or that the
     Constitution Annotated lists as held unconstitutional in this decision. At most 6. */
  const ROUTINE = new Set(['28/1254', '28/1257', '28/2101', '28/1291', '28/1331', '28/1253', '28/2403', '28/1651', '28/1292', '28/1294']);
  function atIssue(rows, id, UN, HO) {
    const top = Math.max(0, ...rows.map(r => r[1]));
    const why = {};
    rows.forEach(([r, m]) => { if (m >= (ROUTINE.has(r) ? 6 : 3) && m >= 0.25 * top) why[r] = { m }; });
    const mOf = r => (rows.find(x => x[0] === r) || [, 0])[1];
    Object.entries(HO || {}).forEach(([r, xs]) => { if (xs.some(x => x[0] === id)) (why[r] = why[r] || { m: mOf(r) }).hold = 1; });
    Object.entries(UN || {}).forEach(([r, xs]) => { const u = xs.find(x => x[1] === id); if (u) (why[r] = why[r] || { m: mOf(r) }).unc = u; });
    return Object.entries(why).sort((a, b) => !!b[1].unc - !!a[1].unc || !!b[1].hold - !!a[1].hold || b[1].m - a[1].m).slice(0, 6);
  }
  function mountCase(el, group, id) {
    if (!el) return;
    const sc = group.startsWith('sc-');
    cfrCited(el, sc ? id : `${group.slice(0, group.lastIndexOf('-'))}/${id}`);
    titles().then(() => Promise.all([byCase(group), sc ? unconst() : {}, sc ? holdings() : {}])).then(([M, UN, HO]) => {
      const rows = M[id] || [];
      const issue = atIssue(rows, id, UN, HO);
      if (!rows.length && !issue.length) return;
      // the list of state codes only for a decision that cites one; the citing counts only where a section shows them
      const state = [...rows, ...issue].some(x => !/^\d+a?\//.test(x[0]));
      return Promise.all([rows, issue, issue.length ? counts() : {}, C.loadData('act-names', 'ACT_NAMES').catch(() => null), state ? states() : null]);
    }).then(x => {
      if (!x) return;
      const [rows, issue, cc, AN] = x;
      el.hidden = false;
      const chip = ([r, m]) => `<a class="tag" href="${refHref(r)}" title="Cited ${m} time${m === 1 ? '' : 's'}">${esc(refCite(r))}${m > 1 ? ` <span class="n">×${m}</span>` : ''}</a>`;
      const shown = rows.slice(0, 12);
      // the act a section belongs to, as a lawyer would name it (scripts/build_act_names.py)
      const actOf = r => { const i = r.indexOf('/'), x = AN && (AN.s[r.slice(0, i)] || {})[r.slice(i + 1)]; return x == null ? null : AN.n[x]; };
      const actLink = a => !a[1] ? `<span class="code-act">${esc(a[0])}</span>` : `<a class="code-act" href="#/act/${encodeURIComponent(a[1])}${a[2] ? '/' + encodeURIComponent(a[2]) : ''}">${esc(a[0])}</a>`;
      // chips grouped under their act, in the order the acts first come up; sections of no named act last
      const chips = list => {
        const g = new Map();
        for (const x of list) { const a = actOf(x[0]), k = a ? a.join('|') : ''; if (!g.has(k)) g.set(k, { a, rows: [] }); g.get(k).rows.push(x); }
        if (![...g.keys()].some(Boolean)) return list.map(chip).join(' ');
        const none = g.get(''); g.delete('');
        return [...g.values()].map(x => `<div class="code-actg">${actLink(x.a)} ${x.rows.map(chip).join(' ')}</div>`).join('') + (none ? `<div class="code-actg">${none.rows.map(chip).join(' ')}</div>` : '');
      };
      el.innerHTML = (issue.length ? `<h3 class="code-case-h">Statutes at issue</h3><ul class="code-issue">${issue.map(([r, w]) => {
          const n = cc[r] ? cc[r][0] + cc[r][1] - (w.m ? 1 : 0) : 0, i = r.indexOf('/');
          return `<li data-r="${esc(r)}"><a href="${refHref(r)}"><b>${esc(refCite(r))}</b> <span class="code-issue-h"></span></a>
            <div class="m">${actOf(r) ? actLink(actOf(r)) : ''}${w.unc ? `<span class="code-issue-unc" title="${esc(w.unc[4])}">⚑ Held unconstitutional here${w.unc[5] ? ' · ' + esc(w.unc[5]) : ''}</span>` : ''}${w.hold && !w.unc ? '<span class="code-issue-hold">Named in the holding</span>' : ''}${w.m ? `<span>Cited ${w.m} time${w.m === 1 ? '' : 's'} in the opinions</span>` : ''}${n > 0 ? `<a href="${secHref(r.slice(0, i), r.slice(i + 1), '', 'citing')}">${fmt(n)} other decision${n === 1 ? " cites" : "s cite"} it</a>` : ''}</div></li>`; }).join('')}</ul>` : '')
        + (rows.length ? `<h3 class="code-case-h">${issue.length ? 'All statutes and rules cited' : 'Statutes and rules cited'} <small>${fmt(rows.length)}</small></h3><div class="code-case">${chips(shown)}${rows.length > 12 ? ` <button class="linkish" data-more>and ${rows.length - 12} more</button>` : ''}</div>` : '');
      const b = el.querySelector('[data-more]');
      if (b) b.addEventListener('click', () => { el.querySelector('.code-case').innerHTML = chips(rows); });
      // section headings from each title's outline
      issue.forEach(([r]) => { const i = r.indexOf('/'), t = r.slice(0, i), k = r.slice(i + 1);
        outline(t).then(O => { const L = flat(O).leaves[flat(O).at[k]]; const x = el.querySelector(`li[data-r="${CSS.escape(r)}"] .code-issue-h`); if (L && x) x.textContent = !L.st ? tcase(L.h) : /^\w+$/.test(L.h || '') ? `(${L.st} since)` : `${tcase(L.h)} (${L.st})`; }).catch(() => {}); });
    }).catch(() => {});
  }

  // CFR citing lists (scripts/build_cfr_links.py, about 10 MB with the circuits) are served from the R2 mirror
  // (build_cfr_links.py --upload -> opinions/cfr/cites/, the bucket with a CORS rule); the other CFR data files stay in docs/data/cfr/.
  const cfrData = name => /^cfr\/cites\//.test(name) ? `https://opinions.lexconstitutio.com/${name}.json` : `data/${name}.json`;
  /* the CFR parts a decision cites (scripts/build_cfr_links.py -> docs/data/cfr/bycase/<xx>.json, one small file for each
     group of cases, picked like data/case/<xx>.js), in a block of its own after the statutes. id: a Supreme Court case's id,
     or <court>/<id> for a court of appeals decision */
  function cfrCited(el, id) {
    fetch(window.lcUrl(`data/cfr/bycase/${C.caseShard(id)}.json`)).then(r => r.ok ? r.json() : {}).catch(() => ({})).then(B => {
      const rows = B[id];
      if (!rows || !rows.length || !el.isConnected || el.parentNode.querySelector('.code-case-cfr')) return;
      const chip = ([t, p, m, secs]) => secs && secs.length
        ? secs.map(x => `<a class="tag" href="#/code/cfr/${esc(t)}/${encodeURIComponent(p)}?s=${encodeURIComponent(x)}">${esc(t)} CFR § ${esc(x)}</a>`).join(' ')
        : `<a class="tag" href="#/code/cfr/${esc(t)}/${encodeURIComponent(p)}" title="Cited ${m} time${m === 1 ? '' : 's'}">${esc(t)} CFR Part ${esc(p)}${m > 1 ? ` <span class="n">×${m}</span>` : ''}</a>`;
      const box = document.createElement('div');
      box.className = 'code-case-cfr';
      box.innerHTML = `<h3 class="code-case-h">Federal regulations cited <small>${fmt(rows.length)}</small></h3><div class="code-case">${rows.map(chip).join(' ')}</div>`;
      el.insertAdjacentElement('afterend', box);
    });
  }

  /* ------------------------------------------------------------ on article pages: the code sections an article cites */
  /* the federal regulations an article cites, in a block after its statutes (scripts/article_statutes.py cfr) */
  function regChips(el, rows) {
    if (!el.isConnected || el.parentNode.querySelector('.code-art-cfr')) return;
    const chips = rows.flatMap(([k, m, secs]) => { const [t, p] = k.split('/'), to = `#/code/cfr/${esc(t)}/${encodeURIComponent(p)}`; return secs.length
      ? secs.map(s => `<a class="tag" href="${to}?s=${encodeURIComponent(s)}">${esc(t)} CFR § ${esc(s)}</a>`)
      : [`<a class="tag" href="${to}" title="Cited ${m} time${m === 1 ? '' : 's'} in the article">${esc(t)} CFR Part ${esc(p)}</a>`]; });
    const box = document.createElement(el.tagName);
    box.className = `${el.className} code-art-cfr`;
    box.innerHTML = `<h2>Federal regulations cited</h2><div class="code-case">${chips.slice(0, 20).join(' ')}${chips.length > 20 ? ` <button class="linkish" data-more>and ${chips.length - 20} more</button>` : ''}</div><p class="attrib">From the article's free full text (CORE). Each opens today's version of the regulation, which may have changed since the article was written.</p>`;
    el.insertAdjacentElement('afterend', box);
    const b = box.querySelector('[data-more]');
    if (b) b.addEventListener('click', () => { box.querySelector('.code-case').innerHTML = chips.join(' '); });
  }
  function mountArticle(el, a) {
    if (!el) return Promise.resolve();
    const regs = fetch(window.lcUrl('data/stat-art/c-articles.json')).then(r => r.ok ? r.json() : {}).then(M => M[a.id] || []).catch(() => []);
    return artIndex().then(I => (I.j || []).includes(a.j) ? script(window.lcUrl(`data/stat-art/a-${encodeURIComponent(a.j)}.js`), () => (window.STAT_ART_A || {})[a.j]).then(J => J[a.id] || []) : [])
      .catch(() => [])
      .then(rows => (rows && rows.length ? Promise.all([titles(), states()]).then(() => rows) : []))
      .then(rows => regs.then(R => [rows, R]))
      .then(([rows, R]) => {
        if (R.length) regChips(el, R);
        if (!rows.length) return;
        const chip = ([r, m]) => `<a class="tag" href="${refHref(r)}" title="Cited ${m} time${m === 1 ? '' : 's'} in the article">${esc(refCite(r))}${m > 1 ? ` <span class="n">×${m}</span>` : ''}</a>`;
        el.hidden = false;
        el.innerHTML = `<h2>Statutes and rules cited</h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">${fmt(rows.length)} section${rows.length === 1 ? '' : 's'} of the codes on this site, most cited first.</p><div class="code-case">${rows.slice(0, 20).map(chip).join(' ')}${rows.length > 20 ? ` <button class="linkish" data-more>and ${rows.length - 20} more</button>` : ''}</div>
          <p class="attrib">From the article's free full text (CORE). Each opens the section, with the decisions and articles that cite it.</p>`;
        const b = el.querySelector('[data-more]');
        if (b) b.addEventListener('click', () => { el.querySelector('.code-case').innerHTML = rows.map(chip).join(' '); });
      }).catch(() => {});
  }

  const guidance = () => script(window.lcUrl('app-guidance.js'), () => window.LexGuidance);
  function view(seg, params) {
    const t = (seg[1] || '').toLowerCase();
    if (t === 'cfr') {
      const hash = location.hash;
      return script(window.lcUrl('app-cfr.js'), () => window.LexCFR)
        .then(viewCFR => location.hash === hash && viewCFR(seg, CFR, head, name =>
          fetch(cfrData(name) + '?v=' + window.LC_VER).then(r => r.json())))
        .catch(() => { if (location.hash === hash) app.innerHTML = '<p class="prose">Reader unavailable. <a href="https://www.ecfr.gov/current">Browse the eCFR ↗</a></p>'; });
    }
    if (t === 'regs') {
      const hash = location.hash;
      return stateRegs().then(X => location.hash === hash && X.view(seg, params, head)).catch(e => { if (location.hash === hash) fail(e); });
    }
    if (t === 'fedreg') {
      const hash = location.hash;
      return script(window.lcUrl('app-fedreg.js'), () => window.LexFedReg)
        .then(viewFR => location.hash === hash && viewFR(seg, head))
        .catch(() => { if (location.hash === hash) app.innerHTML = '<p class="prose">The Federal Register section couldn\'t be loaded. <a href="https://www.federalregister.gov/">Open federalregister.gov ↗</a></p>'; });
    }
    if (t === 'agency') {
      const hash = location.hash;
      return script(window.lcUrl('app-agency.js'), () => window.LexAgency)
        .then(viewAG => location.hash === hash && viewAG(seg, head))
        .catch(() => { if (location.hash === hash) app.innerHTML = '<p class="prose">Agency decisions couldn\'t be loaded. <a href="https://www.gao.gov/legal">Open GAO\'s legal decisions ↗</a></p>'; });
    }
    if (t === 'local-rules' || t === 'jury') {
      const hash = location.hash;
      return script(window.lcUrl('app-fed-rules.js'), () => window.LexFedRules)
        .then(viewFR => location.hash === hash && viewFR(seg, params, head))
        .catch(e => { if (location.hash === hash) fail(e); });
    }
    if (t === 'state-agency') {
      const hash = location.hash, at = (seg[2] || '').split('?')[0] || 'nytax';
      return script(window.lcUrl('app-agency-text.js'), () => window.LexAgencyText)
        .then(f => location.hash === hash && f(at, seg, params, head))
        .catch(() => { if (location.hash === hash) app.innerHTML = '<p class="prose">State agency decisions couldn\'t be loaded. Try again in a moment.</p>'; });
    }
    if (t === 'guidance') {
      const hash = location.hash;
      return guidance().then(G => location.hash === hash && G.view(seg, head))
        .catch(() => { if (location.hash === hash) app.innerHTML = '<p class="prose">Agency guidance couldn\'t be loaded. <a href="https://www.federalregister.gov/">Open federalregister.gov ↗</a></p>'; });
    }
    if (t === 'admin') {
      const hash = location.hash;
      return script(window.lcUrl('app-admin-search.js'), () => window.LexAdmin)
        .then(X => location.hash === hash && X.view(seg, params, head)).catch(e => { if (location.hash === hash) fail(e); });
    }
    if (t === 'constitutions') {
      const hash = location.hash;
      return C.loadScriptOnce('app-const-search.js').then(() => location.hash === hash && window.LexConst.view(params, head)).catch(e => { if (location.hash === hash) fail(e); });
    }
    if (!t) return viewHome(params);
    if (t === 'states' && !seg[2]) return viewStates();
    if (t === 'materials') {
      const route = location.hash;
      return Promise.all([materialsIndex(), materialsReader()]).then(([index, reader]) =>
        reader.view(seg, index, STATE_NAME, script, parseCite, route)
      ).catch(err => { if (route === location.hash) fail(err); });
    }
    if (!seg[2] && /^[a-z]{2}$/.test(t)) return states().then(ST => ST[t] ? viewJur(t, params) : viewHome(params));
    if (!seg[2]) return viewTitle(t, params);
    viewSection(t, decodeURIComponent(seg[2]), seg.slice(3).map(decodeURIComponent).join('/'), params);
  }
  /* the Code sections and rules a decision cites, for the table of authorities (app-toa.js) */
  function caseRefs(group, id) {
    return Promise.all([titles(), states()]).then(() => Promise.all([byCase(group).catch(() => ({})), unconst()]))
      .then(([M, UN]) => ({ rows: (M && M[id]) || [], href: refHref, cite: refCite, unc: r => (UN || {})[r] || null }));
  }
  /* A section for other pages (the article writer): {t, k, cite, h heading, st status, law (what the state's copy is current to),
     state, b: its blocks [depth, subsection path, html], more: other versions printed under the same number}; null when there is none */
  async function section(t, k) {
    await Promise.all([titles(), states()]);
    const J = jur(t), f = flat(await outline(t));
    let i = f.at[k];
    if (i === undefined) i = f.leaves.findIndex(l => l.k.toLowerCase() === String(k).toLowerCase());
    const L = f.leaves[i];
    if (!L) return null;
    const s = (await shard(t, L.sh))[L.k] || {};
    return { t, k: L.k, cite: cite(t, L.k), h: L.h, st: L.st || '', law: J ? [J.through, J.law].filter(Boolean).join(' ') : '', state: J ? J.key : '', b: s.b || [], more: (s.versions || []).length };
  }
  // the lists parseCite needs for state codes
  const ready = () => Promise.all([titles(), states()]);
  window.LexCode = { view, mountCase, mountArticle, parseCite, caseRefs, section, ready, cite, mountDoctrines };
})();
