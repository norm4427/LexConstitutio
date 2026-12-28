/* Cases > State courts (PLANS/duet-state-cases.md): state supreme court decisions on constitutional questions
   (from CourtListener's bulk data). Loaded on first visit to #/state-courts or #/state-court/... by app.js.
   Data (scripts/build_state_cases.py): data/state-courts.js (counts per court and decade), on the R2 mirror: site/state-court-index/<st>-<decade>.js
   (one entry per constitutional decision), state/cite/<st>-<decade>.js on the R2 mirror (citing and cited decisions of the same court),
   opinion text on the R2 mirror (state/op/<st>/<year>/<id>.js) shown with the opinion reader (app-opinion.js). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, loadScriptOnce, courtSwitch, fmtDate } = C;
  const R2 = 'https://opinions.lexconstitutio.com/state/op/';
  const R2CITED = 'https://opinions.lexconstitutio.com/state/cited/';  // decisions of other courts
  const R2CITE = 'https://opinions.lexconstitutio.com/state/cite/';   // citing/cited lists (r2_opinions_sync.py state-cite)
  const SRC = '<span style="font-size:13px;color:var(--ink-3)">Source: <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a> (Free Law Project); the opinions are public domain. Which decisions are constitutional is found by a word search, not by an editor.</span>';
  const ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth', 'Thirteenth',
    'Fourteenth', 'Fifteenth', 'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth', 'Twenty-first', 'Twenty-second', 'Twenty-third',
    'Twenty-fourth', 'Twenty-fifth', 'Twenty-sixth', 'Twenty-seventh'];
  const roman = n => { let r = '', v = +n; for (const [k, s] of [[10, 'X'], [9, 'IX'], [5, 'V'], [4, 'IV'], [1, 'I']]) while (v >= k) { r += s; v -= k; } return r || String(n); };
  // U.S. Constitution clause ids (same scheme as the circuit pages): am14s1, a1s8c3, a6c2
  function clause(id) {
    let m = /^am(\d+)(?:s(\d+))?$/.exec(id);
    if (m) return `${ORD[m[1] - 1] || 'Amendment ' + m[1]} Amendment${m[2] ? ', § ' + m[2] : ''}`;
    m = /^a(\d)s(\d+)(?:c(\d+))?$/.exec(id);
    if (m) return `Art. ${roman(m[1])}, § ${m[2]}${m[3] ? ', cl. ' + m[3] : ''}`;
    m = /^a(\d)c(\d+)$/.exec(id);
    if (m) return m[1] === '6' && m[2] === '2' ? 'Supremacy Clause' : `Art. ${roman(m[1])}, cl. ${m[2]}`;
    return id;
  }
  // State constitution provisions the opinion names: "1970 1.6" -> Ill. Const. 1970, art. I, § 6; "2.9" -> art. II, § 9 (year not stated).
  // States not numbered by article and section come as labels: "pt. 1, art. 14" -> Mass. Const. pt. 1, art. 14. An old constitution's
  // year leads the id: "1902 4.52" -> Va. Const. of 1902, art. IV, § 52 (Illinois writes its year without "of": Ill. Const. 1970).
  function prov(st, p) {
    const m = /^(?:(\d{4}) )?(.+)$/.exec(p);
    if (!m) return p;
    const o = court(st) || {}, bb = o.cbb || o.bb || st.toUpperCase();
    const as = /^(\d+)\.(\d+(?:\.\d+)?(?:-?[A-Za-z])?)$/.exec(m[2]);
    const yr = m[1] ? (st === 'il' ? ` ${m[1]},` : ` of ${m[1]},`) : '';
    return `${bb} Const.${yr} ${as ? `art. ${roman(as[1])}, § ${as[2]}` : m[2]}`;
  }
  // a provision's section in the state code reader (#/code/<st>cons/<key>), from the index of sections the court's decisions cite
  // (data/state-const/index.js, scripts/build_state_const_cites.py). Only the current constitution is in the reader: a provision links
  // when the opinion names that constitution's year, or was decided late enough to mean it and its present section numbers.
  let CIX = {};
  const loadCons = () => loadScriptOnce('data/state-const/index.js').then(() => { CIX = window.STATE_CONST_IX || {}; }).catch(() => {});
  const arab = r => /^\d+$/.test(r) ? +r : [...r].reduce((n, c, i, a) => { const V = { I: 1, V: 5, X: 10, L: 50 }; return n + (V[c] < (V[a[i + 1]] || 0) ? -V[c] : V[c]); }, 0);
  function provKey(st, p) {
    let m;
    if ((m = /^(\d+)\.(\d+(?:\.\d+)?(?:-?[A-Za-z])?)$/.exec(p))) {
      if (st === 'or' && m[1] === '7') return '';      // Article VII (Amended) or (Original): the citation doesn't say
      return `${roman(m[1])}-${st === 'mt' && /^\d+$/.test(m[2]) ? m[2] * 10 : m[2]}`;      // Montana's sections are filed as 170 for § 17
    }
    if ((m = /^§ (\d+[A-Z]?)$/.exec(p))) return st === 'ky' ? m[1] : st === 'al' || st === 'ms' ? '*-' + m[1] : '';      // one run of numbers through the articles
    if ((m = /^Decl\. of Rts\. art\. (\d+)$/.exec(p))) return st === 'md' ? `DR-${m[1]}` : '';
    if ((m = /^Bill of Rts\. § (\d+)$/.exec(p))) return st === 'ks' ? `BR-${m[1]}` : '';
    if ((m = /^art\. (\w+), pt\. (\d), § ([\w-]+)$/.exec(p))) return `${m[1]}P${m[2]}-${m[3]}`;
    if ((m = /^amend\. (\d+)(?:, § (\w+))?$/.exec(p))) return `AM${m[1]}${m[2] ? '-' + m[2] : ''}`;
    if ((m = /^pt\. (\w+), art\. (\d+(?:-[a-z])?)$/.exec(p))) return st === 'ma' ? `P1-${m[2]}` : `${m[1]}-${m[2]}`;
    if ((m = /^pt\. 2, c\. (\d+), § (\d+), art\. (\d+)$/.exec(p))) return `P2C${m[1]}S${m[2]}-${m[3]}`;
    if ((m = /^amend\. art\. (\d+)$/.exec(p))) return `AM-${m[1]}`;
    if ((m = /^ch\. (I|II), (?:art\.|§) (\d+)$/.exec(p))) return `${m[1]}-${m[2]}`;
    if ((m = /^art\. (\w+), (?:§ (\w+), )?¶ (\w+)$/.exec(p))) {
      const s = m[2] || (st === 'nj' && m[1] === 'II' ? '1' : '');
      return s ? `${m[1]}-${arab(s)}.${arab(m[3])}` : `${m[1]}-${arab(m[3])}`;
    }
    return '';
  }
  // the key as the reader spells it: "5.10c" is V-10-c in one state and V-10C in another
  function provFind(K, k) {
    if (!k || K.k[k]) return k;
    if (!K.norm) {
      const n = {};
      for (const x of Object.keys(K.k)) { n[x.toLowerCase().replace(/-/g, '')] = x; n['*' + x.split('-').slice(1).join('').toLowerCase()] = x; }
      Object.defineProperty(K, 'norm', { value: n });
    }
    return K.norm[k.toLowerCase().replace(/-/g, '')] || '';
  }
  function provHref(st, p, d) {
    st = baseOf(st);
    const m = /^(?:(\d{4}) )?(.+)$/.exec(p), K = CIX[st];
    if (!m || !K || (m[1] && m[1] !== K.year && !(K.same || []).includes(m[1]))) return '';
    const k = provFind(K, provKey(st, m[2]));
    if (!k || !K.k[k]) return '';
    if ((d || '') < (K.cut[k] || K.cut[k.split('-')[0]] || (m[1] ? K.from : K.und))) return '';
    return `#/code/${st}cons/${k}`;
  }
  const OPN = { majority: 'Opinion of the court', percuriam: 'Per curiam', plurality: 'Plurality', concurrence: 'Concurrence', part: 'Concurring in part, dissenting in part', dissent: 'Dissent' };

  let SC = null;
  const court = st => SC && SC.courts[st];
  // the state whose constitution and code pages apply: Texas and Oklahoma have two high courts (keys txcr and okcr)
  const baseOf = st => (court(st) || {}).base || st;
  const highest = st => { const o = court(st) || {}, two = Object.values((SC && SC.courts) || {}).some(x => x.base === st && x.level !== 'app');
    return o.base ? "the state's highest court for criminal cases" : two ? "the state's highest court for civil cases" : o.nocon ? "the District's highest court" : "the state's highest court"; };
  const loadCourts = () => loadData('state-courts', 'STATE_COURTS').then(D => (SC = D)).catch(() => null);
  const decOf = y => String(y).slice(0, 3) + '0';
  function loadDecade(st, dec) {
    const key = `${st}-${dec}`;
    window.STATE_IX = window.STATE_IX || {};
    if (window.STATE_IX[key]) return Promise.resolve(window.STATE_IX[key]);
    return loadScriptOnce(`${C.bulkUrl('state-court-index/' + key + '.js')}?v=${window.LC_VER || ''}`).then(() => window.STATE_IX[key] || []);
  }
  function loadCite(st, dec) {
    const key = `${st}-${dec}`;
    window.STATE_CITE = window.STATE_CITE || {};
    if (window.STATE_CITE[key]) return Promise.resolve(window.STATE_CITE[key]);
    return loadScriptOnce(`${R2CITE}${key}.js`).then(() => window.STATE_CITE[key] || {}).catch(() => ({}));
  }
  const decades = st => Object.entries((court(st) || {}).dec || {}).filter(([, v]) => v[1]).map(([d]) => d).sort().reverse();
  // the court's landing page: #/state-courts while only one state is built, else #/state-court/<st>
  const courtBase = st => (SC && Object.keys(SC.courts || {}).length > 1 ? 'state-court/' + st : 'state-courts');
  // Bluebook: the official reporter names the court ("78 Ill. 2d 511 (1979)"); a regional reporter needs it ("700 A.2d 1 (Del. 1997)").
  // Courts built before rep/pd were written default to Illinois's.
  // e: the index entry, for a court that sits in districts (e.x) or was cited by another name before a date (bbold)
  function citeParts(st, cite, e = {}) {
    const o = court(st) || {};
    const rep = o.rep || (st === 'il' ? ['Ill.', 'Ill. 2d'] : []), pd = o.pd ?? (st === 'il' ? 'IL' : '');
    const m = /^\S+ (.+) \S+$/.exec(cite || '');
    const bb = e.x || (o.bbold && (e.d || '9') < o.bbold[0] ? o.bbold[1] : o.bb) || '';
    const rx = x => x.replace(/[.]/g, '\\.');
    const isPd = !!pd && new RegExp(`^\\d{4} ${rx(pd)} \\d+$`).test(cite || '') || !!o.pdrx && new RegExp(`^\\d{4} ${o.pdrx} `).test(cite || '') || !!o.hyphen && new RegExp(`^\\d{4}-${rx(o.hyphen)}-\\d+$`).test(cite || '');
    return { pd: isPd, court: !isPd && m && !rep.includes(m[1]) ? bb : '' };
  }
  const caseHref = (st, e) => `#/state-court/${st}/${(e.d || '').slice(0, 4)}/${e.i}`;

  const PAGE = 100;     // cards shown at a time: some courts have thousands of decisions in a decade
  function head(crumbs, title, blurb) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span>${crumbs}</div>
      ${courtSwitch('states')}<h1>${title}</h1>${blurb ? `<p>${blurb}</p>` : ''}</div>`;
  }
  const listFlag = (st, e) => { const t = ((window.STATE_TREAT || {})[`${st}-${decOf((e.d || '').slice(0, 4))}`] || {})[e.i]; return t && t[0] !== 'g' ? ` <span class="lcf ${TREAT[t[0]][1]}" role="img" aria-label="${esc(t[1])}" title="${esc(t[1])}: open the decision for the later decisions that say so"></span>` : ''; };
  function card(st, e, showCourt) {
    const sc = (e.sc || []).length;
    return `<article class="card case-card cc-card">
      <div class="card-meta">${showCourt ? `<span class="jn">${esc((court(st) || {}).name || st)}</span>` : ''}${e.c ? `<span${showCourt ? '' : ' class="jn"'}>${esc(e.c)}</span>` : ''}<span>Decided ${esc(fmtDate(e.d))}</span>${e.no ? `<span>${/^(?:Nos?\b|Docket|Case|Cause|Civ|Crim|Appeal)/i.test(e.no) ? '' : 'No. '}${esc(e.no)}</span>` : ''}${e.cb ? `<span title="Later constitutional decisions of the same court that cite it">Cited ${fmt(e.cb)}×</span>` : ''}</div>
      <h3><a href="${caseHref(st, e)}">${esc(e.n)}</a>${listFlag(st, e)}</h3>
      ${e.a ? `<p class="abs">${e.a === 'Per curiam' ? 'Per curiam opinion' : 'Opinion by ' + esc(e.a)}.</p>` : ''}
      <div class="tags">${(e.k || []).slice(0, 3).map(k => `<span class="tag">U.S. ${esc(clause(k))}</span>`).join('')}${(e.ik || []).slice(0, 3).map(p => `<span class="tag">${esc(prov(st, p))}</span>`).join('')}${(e.op || []).includes('dissent') ? '<span class="tag">Dissent</span>' : ''}${sc ? `<span class="tag" title="U.S. Supreme Court decisions this opinion cites">Cites ${sc} U.S. Supreme Court case${sc === 1 ? '' : 's'}</span>` : ''}</div>
    </article>`;
  }
  function blurb(st) {
    const o = court(st);
    return `${fmt(o.nc)} of the court's ${fmt(o.n)} decisions from ${esc(o.from)} to ${esc(o.to)} turn on a constitutional question, ${fmt(o.nf)} of them on the U.S. Constitution. Each has the full opinion, the decisions of the same court it cites and the later ones that cite it.`;
  }

  /* #/state-courts: the states covered so far */
  const textHref = p => hashFor('search', Object.assign({ type: 'stateop' }, p));      // the full text of the state decisions (app-search.js)
  function viewHome(params) {
    loadCourts().then(D => {
      const nm = st => D.courts[st].state + (D.courts[st].base ? ' ~' : '');
      const sts = Object.keys((D && D.courts) || {}).sort((a, b) => nm(a).localeCompare(nm(b)));
      const apps = sts.filter(st => D.courts[st].level === 'app');
      const two = st => sts.some(x => D.courts[x].base === st && D.courts[x].level !== 'app');
      const grid = L => `<div class="cc-grid">${L.map(st => { const o = D.courts[st];
        const title = o.level === 'app' ? o.name : o.base ? `${o.state} (criminal cases)` : two(st) ? `${o.state} (civil cases)` : o.state;
        return `<a class="cc-court" href="#/state-court/${st}"><b>${esc(title)}</b><span>${o.level === 'app' ? '' : esc(o.name) + ', '}${esc(o.from)}–${esc(o.to)}</span><em>${fmt(o.nc)} constitutional decisions</em></a>`; }).join('')}</div>`;
      if (sts.length === 1) return viewCourt(sts[0], params || new URLSearchParams(), true);
      app.innerHTML = `<div class="fade-in">${head('<a href="#/scotus">Cases</a><span>/</span><span>State courts</span>', apps.length ? 'State courts' : 'State supreme courts',
        apps.length ? 'Read what state courts have decided on the U.S. Constitution and their own.' : sts.length ? 'Read what each state\'s highest court has decided on the U.S. Constitution and its own.' : 'No state has been added yet.')}
        <div class="wrap cc-body"><form id="sc-text" class="cc-search sc-text"><input class="input" type="search" placeholder="Search the text of every decision" aria-label="Search the text of every state decision"><button class="btn btn-primary" type="submit">Search</button><button class="btn btn-ghost" type="submit" value="state">State by state</button></form><p class="muted-line" style="margin:12px 0 0">${SRC}</p>${grid(sts.filter(st => D.courts[st].level !== 'app'))}${apps.length ? `<h2 class="cc-h2">Intermediate appeals courts</h2>${grid(apps)}` : ''}</div></div>`;
      document.getElementById('sc-text').addEventListener('submit', ev => { ev.preventDefault(); location.hash = textHref({ q: ev.target.querySelector('input').value.trim(), by: ev.submitter && ev.submitter.value || undefined }); });
    });
  }

  /* #/state-court/<st>?d=<decade>&q=&k=&fed=1: one court, one decade at a time */
  function viewCourt(st, params, only) {
    loadCourts().then(() => {
      const o = court(st);
      if (!o) return viewNF();
      const ds = decades(st);
      const d = ds.includes(params.get('d')) ? params.get('d') : ds[0];
      const q = (params.get('q') || '').trim(), kf = params.get('k') || '', fed = params.get('fed') === '1';
      const base = only ? 'state-courts' : 'state-court/' + st;
      const here = over => hashFor(base, Object.assign({ d: d === ds[0] ? undefined : d, q: q || undefined, k: kf || undefined, fed: fed ? '1' : undefined }, over));
      const crumbs = `<a href="#/scotus">Cases</a><span>/</span>${only ? '' : '<a href="#/state-courts">State courts</a><span>/</span>'}<span>${esc(o.state)}</span>`;
      app.innerHTML = `<div class="fade-in">${head(crumbs, esc(o.name), `${blurb(st)} ${SRC}${o.nocon ? '' : ` <a href="#/code/${baseOf(st)}cons">Read the ${esc(o.state)} Constitution →</a>`}`)}
        <div class="wrap cc-body"><div class="cc-tools"><div class="seg cc-years" role="group" aria-label="Decade" data-keep-scroll>${ds.map(v => `<a href="${hashFor(base, { d: v === ds[0] ? undefined : v, q: q || undefined, fed: fed ? '1' : undefined })}" class="${v === d ? 'on' : ''}">${v}s</a>`).join('')}</div>
          <form id="sc-form" class="cc-search"><input class="input" id="sc-q" type="search" value="${esc(q)}" placeholder="Case name, justice, citation…" aria-label="Search this decade"></form>
          <div class="cc-checks"><label class="check"><input type="checkbox" id="sc-fed" ${fed ? 'checked' : ''}> U.S. Constitution only</label></div></div>
        <p class="muted-line" style="margin:0 0 12px"><a href="${esc(textHref({ q: q || undefined, st: o.state }))}">${q ? `Search the text of ${esc(o.state)} decisions for “${esc(q)}”` : `Search the text of ${esc(o.state)} decisions`} →</a></p>
        <div id="sc-list"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div></div></div>`;
      document.getElementById('sc-form').addEventListener('submit', ev => { ev.preventDefault(); location.hash = here({ q: document.getElementById('sc-q').value.trim() || undefined }); });
      document.getElementById('sc-fed').addEventListener('change', ev => { location.hash = here({ fed: ev.target.checked ? '1' : undefined }); });
      Promise.all([loadDecade(st, d), loadTreat(st, d)]).then(([L]) => {
        const words = q.toLowerCase().split(/\s+/).filter(Boolean);
        const list = L.filter(e => (!fed || (e.k || []).length) && (!kf || (e.k || []).includes(kf)) && words.every(w => [e.n, e.no, e.a, e.c].join(' ').toLowerCase().includes(w)));
        const kc = {}; L.forEach(e => (e.k || []).forEach(k => { kc[k] = (kc[k] || 0) + 1; }));
        const el = document.getElementById('sc-list'); if (!el) return;
        el.innerHTML = `<div class="cc-clauses">${Object.entries(kc).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, n]) => `<a class="tag${k === kf ? ' on' : ''}" href="${here({ k: k === kf ? undefined : k })}">U.S. ${esc(clause(k))} <span class="n">${fmt(n)}</span></a>`).join('')}</div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> decision${list.length === 1 ? '' : 's'} in the ${esc(d)}s</div></div>
          ${list.length ? `<div class="cards" id="sc-cards">${list.slice(0, PAGE).map(e => card(st, e)).join('')}</div>${list.length > PAGE ? '<div class="cc-more"><button class="btn" id="sc-more" type="button"></button></div>' : ''}` : '<div class="empty"><h3>No decisions found</h3><p>Try another decade or fewer words.</p></div>'}`;
        const more = document.getElementById('sc-more');
        if (more) {
          let shown = PAGE;
          const label = () => { more.textContent = `Show ${fmt(Math.min(PAGE, list.length - shown))} more of ${fmt(list.length - shown)}`; };
          label();
          more.addEventListener('click', () => {
            document.getElementById('sc-cards').insertAdjacentHTML('beforeend', list.slice(shown, shown + PAGE).map(e => card(st, e)).join(''));
            shown += PAGE;
            if (shown >= list.length) more.parentNode.remove(); else label();
          });
        }
      }).catch(e => { const el = document.getElementById('sc-list'); if (el) el.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
    });
  }

  /* What later state decisions record about a decision's own fate (scripts/build_state_citator.py -> site-data/state-treat/<st>-<decade>.js on R2):
     {id: [flag, label, rows, how many]}; row [h history in a citation / w a high court's own words, flag, label, later decision's id, name, cite,
     date, court key when it is on this site, the history as written, the sentence, [id, name, court, year] of the decision that did it, or 0] */
  function loadTreat(st, dec) {
    const key = `${st}-${dec}`;
    window.STATE_TREAT = window.STATE_TREAT || {};
    if (window.STATE_TREAT[key]) return Promise.resolve(window.STATE_TREAT[key]);
    return loadScriptOnce(`${C.bulkUrl(`state-treat/${key}.js`)}?v=${window.LC_VER || ''}`).then(() => window.STATE_TREAT[key] || {}).catch(() => null);
  }
  const TREAT = { g: ['cit-green', 'lcf-g'], r: ['cit-red', 'lcf-r'], p: ['cit-red cit-part', 'lcf-p'], o: ['cit-orange', 'lcf-o'] };
  function treatFlag(t) {
    if (!t) return '';
    const [flag, label, rows, n] = t, top = rows[0], bb = k => (court(k) || {}).bb || '';
    const usc = r => `<a href="#/case/${esc(r[3])}"><i>${esc(r[4])}</i></a>${r[5] ? ', ' + esc(r[5]) : ''} (${esc(r[6].slice(0, 4))})`;
    const who = r => { const y = r[6].slice(0, 4), w = `${r[5] ? ', ' + esc(r[5]) : ''} (${esc(r[7] ? [bb(r[7]), y].filter(Boolean).join(' ') : y)})`;
      return `${r[7] ? `<a href="#/state-court/${esc(r[7])}/${esc(y)}/${esc(r[3])}">` : `<a href="https://www.courtlistener.com/opinion/${encodeURIComponent(r[3])}/x/" target="_blank" rel="noopener">`}<i>${esc(r[4])}</i></a>${w}`; };
    const by = r => { const b = r[10]; return b ? ` by <a href="${b[2] ? `#/state-court/${esc(b[2])}/${esc(b[3])}/${esc(b[0])}` : `https://www.courtlistener.com/opinion/${encodeURIComponent(b[0])}/x/" target="_blank" rel="noopener`}"><i>${esc(b[1])}</i></a> (${esc([b[4], b[3]].filter(Boolean).join(' '))})` : ''; };
    const head = `${esc(label)}${top[0] === 's' ? ` by the U.S. Supreme Court in ${esc(top[4])} (${esc(top[6].slice(0, 4))})` : top[0] === 'w' ? ` in ${esc(top[4])} (${esc(top[6].slice(0, 4))})` : top[10] ? ` by ${esc(top[10][1])} (${esc(top[10][3])})` : ''}`;
    const why = rows.map(r => `<p class="cit-why-h"><span class="lcf ${TREAT[r[1]][1]}"></span> ${esc(r[2])}${r[0] === 's' ? ` by the U.S. Supreme Court in ${usc(r)}. The U.S. Reports:` : r[0] === 'w' ? `: ${who(r)} says:` : `${by(r)}. As noted in ${who(r)}:`}</p><blockquote class="cit-quote">“${esc(r[9])}”</blockquote>`).join('');
    return `<div class="cit-flagwrap cc-status"><button type="button" class="cit-flag ${TREAT[flag][0]}" aria-expanded="false" title="Is it still good law? Tap for the decisions behind this status."><i></i>${head}<span class="cit-i" aria-hidden="true">?</span></button>
      <div class="cit-pop" hidden>${why}${n > rows.length ? `<p class="muted-line">Showing ${fmt(rows.length)} of ${fmt(n)} later decisions that say so.</p>` : ''}<p class="cit-note"><b>How this status is found.</b> Later state court decisions often record what became of a case when they cite it. Red means the U.S. Supreme Court reversed or vacated it, or a later decision says it was overruled, abrogated, reversed or vacated (striped: in part, or on other grounds). Orange means it was disapproved, superseded, limited or questioned. Green means the U.S. Supreme Court affirmed it. Found by a word search, not by an editor. Read the decisions before relying on it.</p></div></div>`;
  }

  /* decisions of other courts that cite this one (scripts/build_state_cited_by.py, on R2):
     [n, {court: decisions}, [[court, year, id, name, cite, mentions, on this site], ...]] */
  const loadCited = (st, y, id) => { const k = `${st}/${y}-${Number(id) % 4}`;
    return loadScriptOnce(`${R2CITED}${k}.js?v=${window.LC_VER || ''}`).then(() => ((window.STATE_CITED || {})[k] || {})[id] || null).catch(() => null); };
  const FED = c => { const n = (/^ca(\d+)$/.exec(c) || [])[1]; return c === 'us' ? 'U.S. Supreme Court' : c === 'cadc' ? 'D.C. Circuit' : c === 'cafc' ? 'Federal Circuit' : n ? `${{ 1: '1st', 2: '2d', 3: '3d' }[n] || n + 'th'} Circuit` : ''; };
  const courtName = c => FED(c) || (court(c) || {}).name || c;
  const kindOf = (c, st) => c === 'us' ? 0 : FED(c) ? 1 : (court(c) || {}).state === (court(st) || {}).state ? 2 : 3;
  function otherCourts(X, st) {
    const heads = ['U.S. Supreme Court', 'Federal courts of appeals', `Other courts of ${court(st).state}`, 'Other states'], n = [0, 0, 0, 0], G = [[], [], [], []];
    Object.entries(X[1]).forEach(([c, k]) => { n[kindOf(c, st)] += k; });
    X[2].forEach(r => G[kindOf(r[0], st)].push(r));
    const row = ([c, y, i, name, cite, k, on]) => { const url = c === 'us' ? `#/case/${i}` : FED(c) ? `#/circuit/${c}/${y}/${i}` : on ? `#/state-court/${c}/${y}/${i}` : `https://www.courtlistener.com/opinion/${i}/x/`;
      return `<li><a href="${esc(url)}"${on ? '' : ' target="_blank" rel="noopener"'}><i>${esc(name || 'Unnamed decision')}</i>${on ? '' : ' ↗'}</a> <span class="muted">${esc([cite, c === 'us' ? '' : courtName(c), y].filter(Boolean).join(' · '))}${k > 1 ? ` · ${fmt(k)} mentions` : ''}</span></li>`; };
    return heads.map((h, i) => !n[i] ? '' : `<h2 class="cc-h2">${esc(h)} <span class="muted">${fmt(n[i])}</span></h2>${G[i].length ? `<ul class="cc-sclist">${G[i].map(row).join('')}</ul>` : ''}${G[i].length < n[i] ? `<p class="muted-line">Showing ${fmt(G[i].length)} of ${fmt(n[i])}${Object.keys(X[1]).filter(c => kindOf(c, st) === i).length > 1 ? ': ' + Object.entries(X[1]).filter(([c]) => kindOf(c, st) === i).slice(0, 6).map(([c, k]) => `${esc(courtName(c))} ${fmt(k)}`).join(', ') : ''}.</p>` : ''}`).join('');
  }
  const citedSum = (X, st) => { const n = [0, 0, 0, 0]; Object.entries(X[1]).forEach(([c, k]) => { n[kindOf(c, st)] += k; });
    return [n[0] && `${fmt(n[0])} of the U.S. Supreme Court`, n[1] && `${fmt(n[1])} of the federal courts of appeals`, n[2] && `${fmt(n[2])} of other ${court(st).state} courts`, n[3] && `${fmt(n[3])} of other states`].filter(Boolean); };
  /* #/state-court/<st>/<year>/<id>?tab=opinion|cited|authorities */
  function viewCase(st, y, id, params) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    const dec = decOf(y);
    const few = loadDecade(st, dec).then(L => C.casesOf((L.find(x => String(x.i) === String(id)) || {}).sc || [])).catch(() => ({ cases: [] }));
    Promise.all([loadCourts(), loadDecade(st, dec), loadCite(st, dec), few, loadCons(), loadTreat(st, dec), loadCited(st, y, id)]).then(([, L, CT, S, , TR, X]) => {
      const o = court(st), e = L.find(x => String(x.i) === String(id));
      if (!o) return viewNF();
      if (!e) {         // a second copy joined to another record of the same decision
        return loadScriptOnce(`${C.bulkUrl(`state-court-moved/${st}.js`)}?v=${window.LC_VER || ''}`).catch(() => {}).then(() => {
          const to = ((window.STATE_MOVED || {})[st] || {})[id];
          if (to && to !== `${y}/${id}`) location.replace(`#/state-court/${st}/${to}${params.get('tab') ? '?tab=' + params.get('tab') : ''}`); else viewNF();
        });
      }
      const rec = CT[String(id)] || {}, G = CT._g || {};
      const byId = new Map(S.cases.map(c => [c.id, c]));
      const sc = (e.sc || []).map(i => byId.get(i)).filter(Boolean);
      const unchecked = w => !TR ? ` This site has not checked whether later decisions ${w} it.` : TR[String(id)] && TR[String(id)][0] !== 'g' ? '' : ` No later state decision on this site's record says it was ${w}; that is no guarantee, so check before relying on it.`;
      const later = (rec.l || []).filter(r => G[r[0]]), cited = (rec.o || []).filter(i => G[i]);
      const own = later.length ? rec.n || later.length : 0, nCited = own + (X ? X[0] : 0), others = X ? citedSum(X, st) : [];
      let tab = params.get('tab') || '';
      const TABS = [['', 'Overview'], ['opinion', 'Opinion'], ...(nCited ? [['cited', `Cited by <span class="muted">${fmt(nCited)}</span>`]] : []), ['authorities', 'Authorities']];
      if (!TABS.some(t => t[0] === tab)) tab = '';
      const href = k => `#/state-court/${st}/${y}/${id}${k ? '?tab=' + k : ''}`;
      const clUrl = `https://www.courtlistener.com/opinion/${encodeURIComponent(id)}/x/`;
      const gLink = (gid, extra) => { const g = G[gid]; return `<a href="#/state-court/${st}/${esc(g[0])}/${esc(gid)}"><i>${esc(g[1])}</i></a> <span class="muted">${esc([g[2], g[0]].filter(Boolean).join(' · '))}${g[3] ? '' : ' · not on this site yet'}</span>${extra || ''}`; };
      const opNames = [...new Set((e.op || []).map(k => OPN[k] || 'Other'))];
      app.innerHTML = `<div class="fade-in"><div class="article${tab ? ' article-wide' : ''}">
        <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/state-courts">State courts</a><span>/</span><a href="#/${courtBase(st)}">${esc(o.state)}</a><span>/</span><a href="${hashFor(courtBase(st), { d: dec })}">${esc(dec)}s</a></div>
        <h1>${esc(e.n)}</h1>
        <div class="publine">${e.c ? esc(e.c) + ' · ' : ''}${esc(o.name)} · Decided ${esc(fmtDate(e.d))}${e.no ? ' · ' + (/^(?:Nos?\b|Docket|Case|Cause|Civ|Crim|Appeal)/i.test(e.no) ? '' : 'No. ') + esc(e.no) : ''}</div>
        ${treatFlag(TR && TR[String(id)])}
        <div class="case-acts" id="sc-cite"></div>
        <div class="subtabs case-tabs cc-tabs" role="tablist">${TABS.map(([k, l]) => `<a href="${esc(href(k))}" data-tab="${k}" role="tab" aria-selected="${k === tab}" class="${k === tab ? 'on' : ''}">${l}</a>`).join('')}</div>
        <div class="case-panel" data-panel=""${tab ? ' hidden' : ''}>
          <dl class="kv cc-meta">
            ${e.a && e.a !== 'Per curiam' ? `<dt>Opinion by</dt><dd>${esc(e.a)}</dd>` : ''}
            <dt>Authority</dt><dd>${o.level === 'app' ? `Decision of an intermediate appeals court of ${esc(o.state)}: the state's highest court can review it, and other states' courts treat it as persuasive.${unchecked('reversed or overruled')}` : `Decision of ${highest(st)}: binding on the courts of ${o.nocon ? 'the ' : ''}${esc(o.state)} on questions of ${o.nocon ? 'District' : esc(o.state)} law. On the U.S. Constitution it binds only until the U.S. Supreme Court decides otherwise, and other courts treat it as persuasive.${unchecked('overruled')}`}</dd>
            ${opNames.length ? `<dt>Opinions</dt><dd>${opNames.map(esc).join(', ')}</dd>` : ''}
            ${(e.k || []).length ? `<dt>U.S. Constitution</dt><dd>${e.k.map(k => `<a class="tag" href="${esc(hashFor('corner/constitution', { c: k }))}">${esc(clause(k))}</a>`).join(' ')}</dd>` : ''}
            ${(e.ik || []).length ? `<dt>${esc(o.state)} Constitution</dt><dd>${e.ik.map(p => { const h = provHref(st, p, e.d); return h ? `<a class="tag" href="${esc(h)}">${esc(prov(st, p))}</a>` : `<span class="tag">${esc(prov(st, p))}</span>`; }).join(' ')}<span class="muted-line" style="font-size:12px;display:block">Provisions the opinion names, found by a word search</span></dd>` : ''}
            ${sc.length ? `<dt>U.S. Supreme Court</dt><dd>Cites ${sc.length} U.S. Supreme Court decision${sc.length === 1 ? '' : 's'}, among them ${sc.slice(0, 3).map(c => `<a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a>`).join(', ')}</dd>` : ''}
            ${nCited ? `<dt>Cited by</dt><dd><a href="${esc(href('cited'))}" data-go="cited">${fmt(nCited)} later decision${nCited === 1 ? '' : 's'}</a>: ${[own && `${fmt(own)} of the ${esc(o.name)}`, ...others.map(esc)].filter(Boolean).join(', ')}</dd>` : ''}
          </dl>
          <div class="briefs">
            <a class="brief" href="${esc(href('opinion'))}" data-go="opinion"><b>Read the opinion</b><span>Full text with the cited U.S. Supreme Court cases and constitutional provisions linked</span><em>Opinion →</em></a>
            <a class="brief" href="${esc(clUrl)}" target="_blank" rel="noopener"><b>CourtListener</b><span>Docket, citing opinions and the court's own copy where there is one</span><em>courtlistener.com ↗</em></a>
          </div>
          <p class="muted-line cc-src">${SRC} Headnotes, syllabi and summaries are left out: only the court's own opinions are shown. Older opinions were scanned from print, so a word may be misread; check the printed report before quoting.</p>
        </div>
        <div class="case-panel" data-panel="opinion"${tab === 'opinion' ? '' : ' hidden'}></div>
        ${nCited ? `<div class="case-panel" data-panel="cited"${tab === 'cited' ? '' : ' hidden'}><div data-csearch></div>
          ${X ? otherCourts(X, st) : ''}
          ${later.length ? `<h2 class="cc-h2">${esc(o.name)} <span class="muted">${fmt(own)}</span></h2><ul class="cc-sclist">${later.map(r => `<li>${gLink(r[0], r[1] > 1 ? ` <span class="muted">· ${fmt(r[1])} mentions</span>` : '')}</li>`).join('')}</ul>${rec.n > later.length ? `<p class="muted-line">Showing ${fmt(later.length)} of ${fmt(rec.n)}.</p>` : ''}` : ''}
          <p class="muted-line" style="font-size:13px">Constitutional decisions come first, then those that cite it most. A citation does not tell whether the later court followed or questioned the decision.${X && X[2].some(r => !r[6]) ? ' ↗ opens a decision at CourtListener.' : ''}</p></div>` : ''}
        <div class="case-panel" data-panel="authorities"${tab === 'authorities' ? '' : ' hidden'}><div data-toa></div><div data-auth>
          ${sc.length ? `<h2 class="cc-h2">U.S. Supreme Court</h2><ul class="cc-sclist">${sc.map(c => `<li><a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a> <span class="muted">${esc([c.cit, (c.dec || '').slice(0, 4) || c.y].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>` : ''}
          ${cited.length ? `<h2 class="cc-h2">${esc(o.name)}</h2><ul class="cc-sclist">${cited.map(i => `<li>${gLink(i)}</li>`).join('')}</ul>${rec.on > cited.length ? `<p class="muted-line">Showing ${fmt(cited.length)} of ${fmt(rec.on)}.</p>` : ''}` : ''}
          ${sc.length || cited.length ? '' : '<p class="muted-line">No citations to the U.S. Supreme Court or to earlier decisions of this court were found.</p>'}
          <p class="muted-line" style="font-size:13px">Decisions this opinion cites, as CourtListener linked them in the text. Statutes and other courts' decisions are in the opinion text.</p>
        </div></div>
        </div></div></div>`;
      // Bluebook: "People v. X, 78 Ill. 2d 511 (1979)", "Smith v. Jones, 700 A.2d 1 (Del. 1997)"; public-domain citations carry no
      // year: "People v. X, 2015 IL 117000, ¶ 12", "State v. X, 2011 VT 12, ¶ 5"
      const cp = citeParts(st, e.c, e);
      const citeFor = pin => {
        if (!cp.pd) return window.LexCite && LexCite.build({ name: e.n, own: o.state, cite: e.c, date: e.d, court: cp.court, pin });
        const b = window.LexCite && LexCite.build({ name: e.n, own: o.state, cite: '1 Ill. 1', date: e.d, court: '' });
        if (!b) return null;
        const tail = `, ${e.c}${pin ? ', ¶ ' + pin : ''}`;
        return { name: b.name, text: b.name + tail, html: `<i>${esc(b.name)}</i>${esc(tail)}`, hasReporter: true };
      };
      if (window.LexCite) { LexCite.pinSource = null; LexCite.button(document.getElementById('sc-cite'), citeFor); }
      const fb0 = app.querySelector('.cc-status .cit-flag');
      if (fb0) fb0.addEventListener('click', () => { const pop = app.querySelector('.cc-status .cit-pop'); pop.hidden = !pop.hidden; fb0.setAttribute('aria-expanded', String(!pop.hidden)); });
      const cs = app.querySelector('[data-csearch]');
      if (cs) loadScriptOnce('app-citing-search.js').then(() => window.LexCitingSearch.mount(cs, { name: e.n, cites: [e.c], state: 1 })).catch(() => {});
      let opShown = false, toaShown = false;
      const showTab = k => {
        app.querySelectorAll('.case-panel').forEach(p => { p.hidden = p.dataset.panel !== k; });
        app.querySelectorAll('.case-tabs [data-tab]').forEach(a => { const on = a.dataset.tab === k; a.classList.toggle('on', on); a.setAttribute('aria-selected', String(on)); });
        app.querySelector('.article').classList.toggle('article-wide', !!k);
        const file = `${R2}${st}/${y}/${id}`;
        // both tabs can name any Supreme Court case, so they need the whole list
        const ready = () => Promise.all([C.caseNames().then(A => { S = A; A.cases.forEach(c => byId.set(c.id, c)); }).catch(() => {}), window.LC_OPINION ? null : loadScriptOnce('app-opinion.js')]);
        if (k === 'authorities' && !toaShown) {
          toaShown = true;
          const el = app.querySelector('[data-toa]');
          ready().then(() => Promise.all([window.LC_OPINION.data(`s/${st}/${id}`, { file, loadScriptOnce, loadData }), window.LexTOA ? null : loadScriptOnce('app-toa.js')])).then(([d]) => window.LexTOA.render(el, {
            d, selfId: '', selfCites: new Set([e.c, d.cite].filter(Boolean).map(c => c.replace(/[^A-Za-z0-9]/g, ''))), mainLabel: 'Majority opinion', cases: S.cases, caseById: i => byId.get(i), hashFor, statutes: (window.STATUTE_REFS && window.STATUTE_REFS.statutes) || [],
            articleById: aid => (C.articleList ? C.articleList() : []).find(a => a.id === aid), loadScript: src => loadScriptOnce(src),
            atHref: (oi, at) => { const m = /^op\d+-([pn])(\d+)$/.exec(at); return `${href('opinion')}${oi ? '&op=' + oi : ''}${m ? `&${m[1] === 'p' ? 'para' : 'fn'}=${m[2]}` : ''}`; }
          })).then(() => { app.querySelector('[data-auth]').hidden = true; }).catch(() => {});
        }
        if (k === 'opinion' && !opShown) {
          opShown = true;
          const el = app.querySelector('[data-panel="opinion"]');
          const fb = 'The opinion text could not be loaded. CourtListener\'s copy is linked on the Overview tab.';
          const go = () => window.LC_OPINION.show(el, { id: `s/${st}/${id}`, n: e.n }, {
            file, toaHref: href('authorities'), cite: e.c || '', paren: cp.pd ? '' : `(${cp.court ? cp.court + ' ' : ''}${(e.d || '').slice(0, 4)})`, citeFor, hashFor, cases: S.cases, caseById: i => byId.get(i), articles: C.articleList ? C.articleList() : [], loadScriptOnce, loadData, fallback: fb
          });
          el.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading the opinion…</p>';
          ready().then(() => el.isConnected && go()).catch(() => { el.innerHTML = `<p class="muted-line">${esc(fb)}</p>`; });
        }
      };
      app.querySelectorAll('.case-tabs [data-tab], [data-go]').forEach(a => a.addEventListener('click', ev => { ev.preventDefault(); const k = a.dataset.tab ?? a.dataset.go; history.replaceState(null, '', href(k)); showTab(k); }));
      if (tab) showTab(tab);
      document.title = `${e.n} (${o.bb} ${y}) · Lex Constitutio`;
    }).catch(() => viewNF());
  }
  function viewNF() {
    app.innerHTML = `<div class="fade-in">${head('<a href="#/state-courts">State courts</a>', 'Decision not found', 'This decision is not in the state court index. <a href="#/state-courts">Browse the state courts →</a>')}</div>`;
  }

  /* what a citation to a decision needs: its index entry, the court for the parenthetical ('' when the reporter names it),
     whether the cite is a public domain one, and the court's name; "tx/1998/2453144" (app-writer-sources.js) */
  async function cited(to) {
    const [st, y, id] = to.split('/');
    await loadCourts();
    const o = court(st), e = o && (await loadDecade(st, decOf(y))).find(x => String(x.i) === id);
    return e ? { e, ...citeParts(st, e.c, e), bb: e.x || o.bb, name: o.name, state: o.state } : null;
  }
  window.LexStateCourts = {
    cited,
    view(seg, params) {
      if (seg[0] === 'state-courts' || !seg[1]) return viewHome(params);
      if (seg[3]) return viewCase(seg[1], seg[2], seg[3], params);
      return viewCourt(seg[1], params);
    },
    _test: { prov, provHref, citeParts, courtBase, setCourts: D => { SC = D; }, setCons: I => { CIX = I; } }    // tests/state-courts.cjs
  };
})();
