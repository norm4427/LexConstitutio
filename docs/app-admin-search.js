/* Statutes > Search administrative law, called by app-code.js for #/code/admin, and the citation lists other pages show.
   Routes: #/code/admin[?q=<words>&in=<collection>&k=<kind>&from=<year>&to=<year>&sort=new|cited]
           #/code/admin/cited/<key>     every court opinion, agency decision and state regulation on the site that cites one record;
                                        keys as in scripts/build_admin_cites.py: ag/bia/27-316, fr/2024-08988, cfr/40/98, usc/42/7411, case/<id>
           #/code/admin/validity        regulations that courts struck down or upheld (app-reg-treatment.js)
   Data on the R2 mirror, adminlaw/: latest.json names the newest build's folder, which has x/<index>/ (word indexes,
   scripts/build_admin_search.py) and c/ (citation lists, scripts/build_admin_cites.py). The ranking is the opinion search's
   (app-search-text.js, LexText.engine). The U.S. Code, court opinions and articles come from the site's own searches.
   LexAdmin.cited(key) gives one record's lists; LexAdmin.counts('fr'|'nlrb'|'gao') how many court decisions cite each record. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/admin', BASE = () => window.ADMIN_BASE || 'https://opinions.lexconstitutio.com/adminlaw/';
  const OPS = 'https://opinions.lexconstitutio.com/';
  const enc = encodeURIComponent, day = d => /^\d{4}-\d\d-\d\d$/.test(d || '') ? C.fmtDate(d) : d || '';
  const got = new Map();
  function json(url) {
    if (!got.has(url)) {
      const p = fetch(url).then(r => { if (!r.ok) throw new Error('That part of the index could not be loaded.'); return r.json(); });
      p.catch(() => got.delete(url));
      got.set(url, p);
    }
    return got.get(url);
  }
  const latest = () => Promise.all([json(BASE() + 'latest.json'), json(window.lcUrl('data/state-regs.json')).catch(() => ({}))]).then(([L, S]) => { STATES = S; return L; });
  const file = name => latest().then(L => json(`${BASE()}${L.dir}/${name}.json`));
  const engine = () => (window.LexText && window.LexText.engine ? Promise.resolve() : C.loadScriptOnce(window.lcUrl('app-search-text.js'))).then(() => window.LexText.engine);

  /* ------------------------------------------------------------ the collections */
  const AG = { bia: 'Immigration', mspb: 'Federal jobs', oshrc: 'Workplace safety', eab: 'Environment', ptab: 'Patents', gao: 'Comptroller General (GAO)', nlrb: 'Labor board (NLRB)',
    wvgb: 'West Virginia public employees', nytax: 'New York tax appeals', caperb: 'California public employment', ncoah: 'North Carolina administrative judges', orluba: 'Oregon land use', ilpcb: 'Illinois environment', ctfoi: 'Connecticut public records', paehb: 'Pennsylvania environment', cawater: 'California water', caota: 'California tax appeals' };
  const STATE = ['wvgb', 'nytax', 'caperb', 'ncoah', 'orluba', 'ctfoi', 'paehb', 'cawater', 'caota', 'ilpcb'];
  const agHref = (set, id) => `#/code/${STATE.includes(set) ? 'state-agency' : 'agency'}/${set}/${enc(id)}`;
  const FORCE = { n: 'Not binding', p: 'Partly binding', s: 'Binds agency staff', t: 'Not binding by type', u: 'Force not stated', x: 'Withdrawal notice' };
  let STATES = {};      // from data/state-regs.json, loaded with latest.json
  const stateName = st => (STATES[st] || {}).state || st.toUpperCase();
  // id: [label, heading, the index and kinds it reads, how a kind is named, can be sorted or limited by date]
  const COL = {
    cfr: { label: 'Federal regulations', ix: 'cfr', kind: k => 'Title ' + k, all: 'All titles' },
    rules: { label: 'Rules & proposals', ix: 'rules', kind: k => k === 'R' ? 'Final rules' : 'Proposed rules', all: 'Final and proposed', dates: 1 },
    guidance: { label: 'Guidance', ix: 'docs', only: 'g', dates: 1 },
    orders: { label: 'Presidential documents', ix: 'docs', only: 'p', dates: 1 },
    decisions: { label: 'Agency decisions', ix: 'dec', kind: k => AG[k], all: 'All agencies', dates: 1 },
    nlrb: { label: 'Labor board', ix: 'nlrb', dates: 1 },
    regs: { label: 'State regulations', ix: 'regs', kind: stateName, all: 'All states' },
    usc: { label: 'U.S. Code', own: 1 }, opinions: { label: 'Court opinions', own: 1 }, articles: { label: 'Articles', own: 1 }
  };
  const ORDER = ['cfr', 'usc', 'decisions', 'opinions', 'rules', 'guidance', 'orders', 'regs', 'nlrb', 'articles'];

  /* one word index, in the shape rank() reads */
  const IX = {};
  function index(name) {
    if (!IX[name]) {
      const words = new Map(), shards = new Map();
      IX[name] = latest().then(L => ({ FT: L.x[name], words,
        list(t) {
          if (words.has(t)) return words.get(t);
          const sh = shards.get(E.fnv(t) % L.x[name].shards), e = sh && Object.hasOwn(sh, t) && sh[t], v = e ? E.decode(e) : null;
          words.set(t, v);
          return v;
        },
        load: ts => Promise.all([...new Set(ts.map(t => E.fnv(t) % L.x[name].shards))].filter(n => !shards.has(n)).map(n => file(`x/${name}/p-${n}`).then(J => shards.set(n, J)))),
        rows: ds => Promise.all([...new Set(ds.map(d => Math.floor(d / L.x[name].block)))].map(b => file(`x/${name}/d-${b}`).then(J => [b, J]))).then(P => {
          const M = new Map(P);
          return ds.map(d => M.get(Math.floor(d / L.x[name].block))[d % L.x[name].block]);
        }) }));
      IX[name].catch(() => delete IX[name]);
    }
    return IX[name];
  }
  let E = null;

  // the record numbers a kind and a span of years cover: kinds stand together and run oldest first
  function spans(F, kinds, from, to) {
    return kinds.filter(k => F.ranges[k]).map(k => {
      let [a, b] = F.ranges[k];
      const Y = F.years[k] || [];
      if (from) { const y = Y.find(x => x[0] >= from); a = y ? Math.max(a, y[1]) : b; }
      if (to) { const y = Y.find(x => x[0] > to); if (y) b = Math.min(b, y[1]); }
      return [a, b];
    });
  }
  /* {n, whole, next(count)}: the matches of one collection, best first (or newest, or most cited, among the best 600) */
  async function find(id, q, o) {
    const c = COL[id], P = E.parse(q), X = await index(c.ix);
    if (!P.words.length) return { n: 0, whole: true, next: async () => [] };
    await X.load(P.words.concat(P.bis));
    const R = E.rank(P, X), sp = spans(X.FT, c.only ? [c.only] : o.k ? [o.k] : Object.keys(X.FT.ranges), o.from, o.to);
    // every word must be there; a word whose list is cut can't say no, so those come after the sure ones
    let list = R.list.filter(x => x.all && sp.some(([a, b]) => x.d >= a && x.d < b));
    const known = R.W.filter(x => !x.none);
    if (!list.length && known.length > 1 && !P.tests.length) list = R.list.filter(x => x.cov > 0.6 && sp.some(([a, b]) => x.d >= a && x.d < b));
    const whole = R.W.every(x => x.none || !x.cut), n = list.length;
    // in another order than best first, weak matches would come out on top: only the closer ones are sorted
    const top = list.slice(0, 600).filter(x => !o.sort || x.score >= list[0].score * 0.45);
    let rows = null, at = 0;
    async function order() {
      const D = await X.rows(top.map(x => x.d));
      rows = top.map((x, i) => ({ id, row: D[i], score: x.score * (1 + 0.5 * (D[i][5] || 0)), at: x.at || Object.values(x.refs)[0]?.split('/')[0] || '' }));
      if (o.sort === 'new') rows.sort((a, b) => String(b.row[3]).localeCompare(String(a.row[3])));
      else if (o.sort === 'cited') rows.sort((a, b) => b.row[6] - a.row[6] || b.score - a.score);
      else rows.sort((a, b) => b.score - a.score);
    }
    return { n, whole, P, sorted: top.length, left: () => (rows || top).length - at, async next(count) {
      if (!rows) {
        if (!o.sort) top.splice(o.few ? 24 : Math.max(120, count * 4));       // enough to re-rank with how often each is cited
        await order();
      }
      const out = [];
      while (out.length < count && at < rows.length) {
        const part = rows.slice(at, at + count - out.length);
        at += part.length;
        out.push(...(await Promise.all(part.map(r => passage(r, P, X)))).filter(Boolean));
      }
      return out;
    } };
  }

  /* ------------------------------------------------------------ the passage that matches */
  const flat = ps => ps.map(p => typeof p === 'string' ? p : p[1]).join('');
  async function paragraphs(id, row) {
    const [, kind, rid, , , , , more] = row;
    if (id === 'decisions' && kind !== 'gao') {
      let T;
      try { T = await json(`${OPS}agency/${kind}/tx/${enc(rid)}.json`); } catch (e) { if (more) return [{ t: more }]; throw e; }   // listed without its text: the agency's summary
      let page = 0;
      return T.p.map((x, i) => { if (x[2]) page = x[2]; return { t: x[0] === 'row' ? x[1].join(' ') : flat(x[1]), page, i }; }).concat((T.f || []).map(x => ({ t: Array.isArray(x) ? flat(x) : String(x) })));
    }
    if (id === 'cfr') {
      const X = await cfr(), [p] = more, M = await X.partMeta(kind, p), s = M.s.find(x => x[0] === rid);
      const items = await X.chunk(kind, p, s ? s[2] : 0), rx = /^§+\s*(\d[\w.\-–]*\w)/, out = [];
      let on = !s;
      for (const [k, v] of items) {
        const m = k === 'h' && typeof v === 'string' && rx.exec(v);
        if (m && M.s.some(x => x[0] === m[1])) { if (on && s) break; on = m[1] === rid; continue; }
        if (on && typeof v === 'string') out.push({ t: v });
      }
      return out;
    }
    if (id === 'regs') {
      const [c, pg] = more, T = await json(`${OPS}regs/${kind}/tx/${enc(c.replace(/:/g, '-'))}.${pg}.json`), x = T.find(y => y[0] === rid);
      return x ? x[2].filter(y => y[0] === 'p' || y[0] === 'h').map(y => ({ t: y[0] === 'p' ? flat(y[1]) : String(y[1]) })) : [];
    }
    if (id === 'decisions') return [{ t: more || '' }];
    return id === 'nlrb' ? [] : [{ t: more[0] || '' }];
  }
  let cfrP = null;
  const cfr = () => window.LexCFR ? Promise.resolve(window.LexCFR) : cfrP || (cfrP = C.loadScriptOnce(window.lcUrl('app-cfr.js')).then(() => window.LexCFR));
  // the row with its best passage; null when a quoted phrase isn't in it
  async function passage(r, P, X) {
    const idf = w => { const L = X.list(w); return L ? Math.log(1 + (X.FT.N - L.df + 0.5) / (L.df + 0.5)) : 1; };
    let us = [];
    try { us = await paragraphs(r.id, r.row); } catch { r.failed = true; }
    const best = E.pickUnit(us, P, idf) || null;
    if (best) { r.snip = E.snippetHtml(best.u.t, best.marks, P.tests.length); r.page = best.u.page; }
    else if (P.tests.length) { if (r.failed) return r; return E.pickUnit([{ t: r.row[0] }], P, idf) ? r : null; }
    else if (us[0] && r.id !== 'cfr' && r.id !== 'regs' && r.id !== 'decisions') r.snip = esc(us[0].t.slice(0, 260)) + (us[0].t.length > 260 ? '…' : '');
    return r;
  }

  /* ------------------------------------------------------------ rows */
  const frLink = d => `https://www.federalregister.gov/d/${enc(d)}`;
  const citedHref = key => `${ROOT}/cited/${key.split('/').map(enc).join('/')}`;
  const chip = (t, cls) => `<span class="fr-chip${cls ? ' ' + cls : ''}">${esc(t)}</span>`;
  const nth = (n, one, many) => `${fmt(n)} ${n === 1 ? one : many}`;
  function draw(r) {
    const [title, kind, rid, date, cite, , courts, more] = r.row;
    let href = '', key = '', out = false, chips = '', meta = [], num = cite;
    if (r.id === 'decisions') {
      key = `ag/${kind}/${rid}`;
      href = kind === 'gao' ? `#/code/agency?b=${enc(cite.split(', ')[0])}` : `${agHref(kind, rid)}${r.page ? '?p=' + r.page : ''}`;
      meta = [AG[kind], day(date)];
    } else if (r.id === 'nlrb') {
      key = 'ag/nlrb/' + rid; out = true;
      href = more[1] ? `https://apps.nlrb.gov/link/document.aspx/${enc(more[1])}` : 'https://www.nlrb.gov/cases-decisions/decisions/board-decisions';
      meta = [day(date), more[0].join(', ')];
    } else if (r.id === 'cfr') {
      const [p, ph] = more;
      href = `#/code/cfr/${kind}/${enc(p)}${rid === p ? '' : '?s=' + enc(rid)}`;
      meta = [rid === p ? '' : `Part ${p}, ${ph}`];
    } else if (r.id === 'regs') {
      href = `#/code/regs/${kind}/${enc(more[0])}?s=${enc(rid)}`;
      meta = [stateName(kind), more[2]];
    } else {
      key = 'fr/' + rid; out = true; href = frLink(rid);
      if (r.id === 'rules') {
        const [, agency, parts, rin, action] = more;
        chips = kind === 'P' ? chip('Proposed rule: not law', 'prop') : chip('Final rule', 'final');
        meta = [agency, day(date), kind === 'R' && /interim|direct|temporary|delay|correct|withdraw|interpret/i.test(action) ? action.replace(/\.$/, '') : ''];
        r.links = [...(rin.length ? [`<a href="#/code/fedreg/rin/${enc(rin[0])}">Rulemaking history</a>`] : []), ...parts.slice(0, 2).map(x => { const [t, p] = x.split('/'); return `<a href="#/code/cfr/${t}/${enc(p)}">${esc(t)} CFR Part ${esc(p)}</a>`; })];
      } else if (r.id === 'guidance') {
        const [, agency, , stage, force] = more;
        chips = chip(FORCE[force] || '', force === 's' ? 'final' : '') + (stage === 'd' ? chip('Draft or proposed', 'prop') : '');
        meta = [agency, day(date)];
        href = `#/code/guidance?d=${enc(rid)}`; out = false;
      } else {
        const [, name, type, n, who] = more;
        num = type === 'eo' ? 'EO ' + n : name;
        if (type === 'eo') { href = `#/code/fedreg?eo=${enc(n)}`; out = false; }
        meta = [who.replace(/\b[a-z]/g, x => x.toUpperCase()), day(date), cite];
      }
    }
    const foot = [courts ? `<a href="${citedHref(key || `cfr/${kind}/${more[0]}`)}">${r.id === 'cfr' ? 'Part cited' : 'Cited'} in ${nth(courts, 'court decision', 'court decisions')}</a>` : '', ...(r.links || [])].filter(Boolean);
    return `<li class="fr-row"><div class="fr-h">${num ? `<b class="fr-num">${esc(num)}</b>` : ''}<a href="${esc(href)}"${out ? ' target="_blank" rel="noopener"' : ''}>${esc(title || 'Untitled')}${out ? ' ↗' : ''}</a>${chips}</div>
      <div class="fr-meta">${meta.filter(Boolean).map(esc).join(' · ')}</div>${r.snip ? `<p class="ag-dig adm-snip">${r.snip}</p>` : ''}${foot.length ? `<div class="fr-meta adm-foot">${foot.join(' · ')}</div>` : ''}</li>`;
  }

  /* ------------------------------------------------------------ the site's other searches */
  const plainRow = (href, title, meta, snip, num) => `<li class="fr-row"><div class="fr-h">${num ? `<b class="fr-num">${esc(num)}</b>` : ''}<a href="${esc(href)}">${esc(title)}</a></div>${meta ? `<div class="fr-meta">${esc(meta)}</div>` : ''}${snip ? `<p class="ag-dig adm-snip">${snip}</p>` : ''}</li>`;
  async function other(id, q, n) {
    if (id === 'articles') {
      if (!window.LexSmart) return null;
      const R = await window.LexSmart.search(q, { type: 'article' }), L = (R.groups && R.groups.article) || [];
      return { n: (R.counts && R.counts.article) || L.length, html: L.slice(0, n).map(x => plainRow(x.href, x.title, x.meta || x.sub || '')).join(''), more: C.hashFor('search', { q, type: 'articles' }) };
    }
    const T = id === 'usc' ? window.LexText.code : window.LexText, S = await T.search(q, { limit: n });
    await T.snippets(S.list, q, { n });
    // the Code index names a section "42 U.S.C. § 7411" and keeps its heading in meta
    return { n: S.total, html: S.list.map(x => id === 'usc' ? plainRow(x.href, String(x.meta).split(' · ')[0] || x.title, String(x.meta).split(' · ').slice(1).join(' · '), x.snip, x.title) : plainRow(x.href, x.title, x.meta, x.snip)).join(''),
      more: `#/search?q=${enc(q)}&type=${id === 'usc' ? 'code' : 'mention'}` };
  }

  /* ------------------------------------------------------------ a citation typed into the box */
  function goTo(q) {
    const s = q.trim(), out = [];
    let m;
    if ((m = /^(\d{1,2})\s*C\.?\s*F\.?\s*R\.?\s*(?:§+|parts?|pt\.?)?\s*(\d{1,4}[a-z]?)(?:\.(\d[\w.-]*))?/i.exec(s))) out.push([`#/code/cfr/${m[1]}/${m[2]}${m[3] ? '?s=' + enc(m[2] + '.' + m[3]) : ''}`, `${m[1]} CFR ${m[3] ? '§ ' + m[2] + '.' + m[3] : 'Part ' + m[2]}`]);
    if ((m = /^(\d{1,2})\s*U\.?\s*S\.?\s*C\.?(?:A\.?)?\s*(?:§+|sec(?:tion|\.)?)?\s*(\d+[a-z]*(?:-\d+[a-z]*)?)/i.exec(s))) out.push([`#/code/${m[1]}/${m[2]}`, `${m[1]} U.S.C. § ${m[2]}`]);
    for (const [set, rx] of [['bia', /^\d{1,2}\s*I\.?\s*&\s*N\.?\s*Dec\.?\s*(?:at\s*)?\d{1,4}/i], ['eab', /^\d{1,2}\s*E\.?\s?A\.?\s?D\.?\s*\d{1,4}/i], ['mspb', /^\d{1,4}\s*M\.?\s?S\.?\s?P\.?\s?[RB]\.?\s*\d{1,4}/i], ['nlrb', /^\d{1,3}\s*N\.?\s?L\.?\s?R\.?\s?B\.?\s*(?:No\.?\s*)?\d{1,4}/i]])
      if ((m = rx.exec(s))) out.push([`#/code/agency/${set}?q=${enc(m[0])}`, m[0]]);
    if ((m = /\b(\d{4}-[A-Z]{2}\d{2})\b/i.exec(s))) out.push([`#/code/fedreg/rin/${m[1].toUpperCase()}`, `Rulemaking RIN ${m[1].toUpperCase()}`]);
    if ((m = /^(?:docket\s*(?:id|no\.?)?\s*)?([A-Z][A-Z0-9_]*(?:-[A-Z0-9_]+)*-(?:19|20)\d{2}-[A-Z]*-?\d{3,5})$/i.exec(s))) out.push([`#/code/fedreg/docket/${m[1].toUpperCase()}`, `Docket ${m[1].toUpperCase()}`]);
    if ((m = /^(?:wc|gn|cc|cg|mb|mm|wt|ib|et|ps|ws)\s+docket\s*(?:no\.?)?\s*(\d\d-\d{1,3})$/i.exec(s))) out.push([`#/code/fedreg/docket/${m[1]}`, `Docket ${m[1]}`]);
    if ((m = /^(?:E\.?\s?O\.?|exec(?:utive|\.)\s*order)\s*(?:no\.?\s*)?(1[2-9],?\d{3})$/i.exec(s))) out.push([`#/code/fedreg?eo=${m[1].replace(',', '')}`, `Executive Order ${m[1].replace(',', '')}`]);
    if ((m = /^(B-\d{6}(?:\.\d+)?)$/i.exec(s))) out.push([`#/code/agency?b=${m[1].toUpperCase()}`, `Comptroller General ${m[1].toUpperCase()}`]);
    return out;
  }

  /* ------------------------------------------------------------ #/code/admin */
  const crumbs = x => `<a href="#/code">Statutes</a><span>/</span>${x}`;
  const TRY = ['whistleblower retaliation', '"major questions"', 'waters of the united states', 'net neutrality', 'hazard communication', 'asylum "particular social group"', 'overtime exemption', '40 CFR 122.26'];
  let turn = 0;
  function viewSearch(params, head) {
    const o = { q: (params.get('q') || '').trim(), in: COL[params.get('in')] ? params.get('in') : '', k: params.get('k') || '', from: +params.get('from') || 0, to: +params.get('to') || 0, sort: params.get('sort') || '' };
    const href = x => { const u = new URLSearchParams(); Object.entries({ q: o.q, in: o.in, k: o.k, from: o.from, to: o.to, sort: o.sort, ...x }).forEach(([k, v]) => { if (v) u.set(k, v); }); const s = u.toString(); return ROOT + (s ? '?' + s : ''); };
    const me = ++turn, hash = location.hash, still = () => me === turn && location.hash === hash;
    app.innerHTML = `<div class="fade-in">${head(crumbs('<span>Search administrative law</span>'), 'Search administrative law',
        'One search across federal and state regulations, rulemaking, agency guidance and decisions, the U.S. Code, court opinions and articles.')}
      <section class="section fr-wrap">
        <form class="code-tools fr-tools adm-form" id="adm-f" role="search"><input type="search" class="input" name="q" value="${esc(o.q)}" placeholder="Words, a &quot;phrase&quot;, 8 CFR 1003.1, a RIN or a docket" aria-label="Search administrative law" autocomplete="off"><button class="btn">Search</button></form>
        ${o.q ? `<nav class="adm-in" aria-label="Collections">${[['', 'Everything'], ...ORDER.map(k => [k, COL[k].label])].map(([k, l]) => `<a href="${href({ in: k, k: '', from: 0, to: 0, sort: '' })}"${k === o.in ? ' class="on" aria-current="page"' : ''} data-in="${k}">${esc(l)}</a>`).join('')}</nav>` : ''}
        <div id="adm-go"></div><div id="adm-out"></div></section></div>`;
    const f = document.getElementById('adm-f'), el = document.getElementById('adm-out');
    f.addEventListener('submit', e => { e.preventDefault(); const q = f.q.value.trim(), h = href({ q }); if (h === location.hash) viewSearch(params, head); else location.hash = h; });
    if (!o.q) {
      if (window.matchMedia && matchMedia('(min-width: 800px)').matches) f.q.focus();
      el.innerHTML = `<p class="muted-line"><span>Try ${TRY.map(t => `<a href="${ROOT}?q=${enc(t)}">${esc(t)}</a>`).join(' · ')}</span></p><div class="adm-cards" id="adm-cards"></div>`;
      latest().then(L => {
        const c = document.getElementById('adm-cards'), n = (i, k) => { const F = L.x[i]; return k ? F.ranges[k][1] - F.ranges[k][0] : F.N; };
        if (!c || !still()) return;
        c.innerHTML = [['#/code/cfr', 'Federal regulations', n('cfr'), 'sections'], ['#/code/fedreg/rules', 'Rules and proposed rules', n('rules'), 'since 1994'], ['#/code/agency', 'Agency decisions', n('dec') + n('nlrb'), `federal and state, ${Object.keys(L.x.dec.ranges).length + 1} agencies`],
          ['#/code/guidance', 'Agency guidance', n('docs', 'g'), 'documents'], ['#/code/fedreg', 'Presidential documents', n('docs', 'p'), 'since 1994'], ['#/code/regs', 'State regulations', n('regs'), `sections, ${Object.keys(L.x.regs.ranges).length} states`]]
          .map(([h, t, k, w]) => `<a class="code-title" href="${h}"><b>${fmt(k)}</b><span>${esc(t)}</span><em>${esc(w)}</em></a>`).join('');
        el.insertAdjacentHTML('beforeend', `<p><a class="link-arrow" href="${ROOT}/validity">Regulations that courts struck down or upheld</a></p>${credit(L)}`);
      }).catch(() => {});
      return;
    }
    const go = goTo(o.q);
    if (go.length) document.getElementById('adm-go').innerHTML = `<p class="adm-go">Go to ${go.map(([h, l]) => `<a href="${esc(h)}"><b>${esc(l)}</b></a>`).join(' or ')}</p>`;
    engine().then(x => { E = x; return latest(); }).then(L => { if (still()) return o.in ? one(L) : every(L); })
      .catch(e => { if (still()) el.innerHTML = `<div class="empty"><h3>The search could not run</h3><p>${esc(e.message)}</p></div>`; });

    const count = (n, whole) => n ? fmt(n) + (whole ? '' : '+') : '0';
    function tally(id, n, whole) { const a = app.querySelector(`.adm-in [data-in="${id}"]`); if (a && still()) { a.innerHTML = `${esc(COL[id].label)} <small>${count(n, whole)}</small>`; a.classList.toggle('none', !n); } }
    const box = id => el.querySelector(`[data-box="${id}"]`);
    async function every(L) {
      el.innerHTML = ORDER.map(id => `<section class="adm-g" data-box="${id}"><h2>${esc(COL[id].label)}</h2><p class="muted-line"><span class="spinner sm"></span> Searching…</p></section>`).join('') + credit(L);
      let any = 0, left = ORDER.length;
      await Promise.all(ORDER.map(async id => {
        let html = '', n = 0, whole = true, more = href({ in: id });
        try {
          if (COL[id].own) { const R = await other(id, o.q, 3); if (R) { n = R.n; html = R.html; more = R.more; whole = id === 'articles'; } }
          else { const R = await find(id, o.q, { few: 1 }), rows = await R.next(3); n = rows.length ? R.n : 0; whole = R.whole && !(R.P && R.P.tests.length); html = rows.map(draw).join(''); }
        } catch (e) { html = `<li class="muted-line">${esc(COL[id].label)} could not be searched just now.</li>`; }
        const b = box(id);
        left--;
        if (!b || !still()) return;
        tally(id, n, whole);
        if (html) { any++; b.innerHTML = `<h2>${esc(COL[id].label)} <small>${count(n, whole)}</small></h2><ul class="fr-list">${html}</ul>${n > 3 ? `<p><a class="link-arrow" href="${esc(more)}">More from ${esc(COL[id].label.toLowerCase().replace('u.s. code', 'the U.S. Code'))}</a></p>` : ''}`; }
        else b.remove();
        if (!left && !any) el.insertAdjacentHTML('afterbegin', '<div class="empty"><h3>Nothing matches</h3><p>Try fewer words, or take the quotation marks off.</p></div>');
      }));
    }
    async function one(L) {
      const c = COL[o.in];
      if (c.own) {
        const R = await other(o.in, o.q, 20);
        if (!still()) return;
        tally(o.in, R ? R.n : 0, false);
        el.innerHTML = `<ul class="fr-list">${(R && R.html) || '<li class="muted-line">Nothing matches.</li>'}</ul>${R && R.n > 20 ? `<p><a class="link-arrow" href="${esc(R.more)}">All results</a></p>` : ''}`;
        return;
      }
      const F = L.x[c.ix], kinds = c.kind ? Object.keys(F.ranges).sort((a, b) => o.in === 'cfr' ? a - b : c.kind(a).localeCompare(c.kind(b))) : [];
      el.innerHTML = `<form class="code-tools fr-tools" id="adm-n">
          ${kinds.length ? `<select class="input" name="k" aria-label="Narrow">${[['', c.all], ...kinds.map(k => [k, c.kind(k)])].map(([v, t]) => `<option value="${esc(v)}"${v === o.k ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>` : ''}
          ${c.dates ? `<label class="adm-y">Years <input class="input" name="from" inputmode="numeric" maxlength="4" placeholder="from" aria-label="From year" value="${o.from || ''}"> to <input class="input" name="to" inputmode="numeric" maxlength="4" placeholder="to" aria-label="To year" value="${o.to || ''}"></label>` : ''}
          ${o.in === 'regs' ? '' : `<select class="input" name="sort" aria-label="Order">${[['', 'Best match'], ...(c.dates ? [['new', 'Newest']] : []), ['cited', 'Most cited by courts']].map(([v, t]) => `<option value="${v}"${v === o.sort ? ' selected' : ''}>${t}</option>`).join('')}</select>`}
        </form><p class="muted-line" id="adm-msg" role="status"><span class="spinner sm"></span> Searching…</p><ul class="fr-list" id="adm-list"></ul><p id="adm-more" hidden><button class="btn btn-ghost">Show more</button></p>${credit(L)}`;
      const n = document.getElementById('adm-n'), apply = () => { const d = new FormData(n); location.hash = href({ k: d.get('k') || '', from: +d.get('from') || 0, to: +d.get('to') || 0, sort: d.get('sort') || '' }); };
      n.addEventListener('submit', e => { e.preventDefault(); apply(); });
      n.addEventListener('change', apply);
      const R = await find(o.in, o.q, o), list = document.getElementById('adm-list'), more = document.getElementById('adm-more'), msg = document.getElementById('adm-msg');
      const step = async () => {
        const b = more.querySelector('button'); b.disabled = true;
        const rows = await R.next(20);
        if (!still()) return;
        list.insertAdjacentHTML('beforeend', rows.map(draw).join(''));
        b.disabled = false; more.hidden = !R.left();
        return rows.length;
      };
      const first = await step();
      if (!still()) return;
      tally(o.in, first ? R.n : 0, R.whole && !R.P?.tests.length);
      const phrase = R.P && R.P.tests.length;
      msg.textContent = !first ? 'Nothing matches. Try fewer words, other years, or take the quotation marks off.'
        : phrase ? 'Every result shown has the exact phrase.' : `${R.whole ? '' : 'At least '}${fmt(R.n)} match${R.n === 1 ? 'es' : ''}${o.sort && R.n > R.sorted ? `; the closest ${fmt(R.sorted)}, ${o.sort === 'new' ? 'newest' : 'most cited'} first` : ''}.`;
    }
  }
  const credit = L => `<p class="attrib">Regulations, rules, guidance and decisions are government works, each linked to its official source. Search index and citation lists built ${esc(day(L.built))}. Labor board decisions can be found by name and number, not by their text.</p>`;

  /* ------------------------------------------------------------ who cites one record */
  const cited = key => latest().then(L => engine().then(x => { E = x; return file(`c/${E.fnv(key) % L.c.shards}`); })).then(J => J[key] || null);
  const counts = name => file('c/n-' + name);
  // C.citeCounts: "Cited in 12 court decisions" beside each row of another page's list
  function badges(el) {
    const by = {};
    el.querySelectorAll('[data-cites]:empty').forEach(x => { const m = /^(fr|ag\/nlrb|ag\/gao)\/(.+)$/.exec(x.dataset.cites); if (m) (by[m[1]] = by[m[1]] || []).push([x, m[2]]); });
    return Promise.all(Object.entries(by).map(([set, list]) => counts(set.replace('ag/', '')).then(N => list.forEach(([x, id]) => {
      if (Object.hasOwn(N, id) && !x.firstChild) x.innerHTML = ` · <a href="${citedHref(x.dataset.cites)}">Cited in ${nth(N[id], 'court decision', 'court decisions')}</a>`;
    }))));
  }
  const COURT = { sc: 'Supreme Court', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  const court = c => COURT[c] || (/^ca\d+$/.test(c) ? c.slice(2).replace(/^(\d+)$/, n => n + (n === '1' ? 'st' : n === '2' ? 'd' : n === '3' ? 'd' : 'th')) + ' Cir.' : c);
  const caseHref = r => r[0] === 'sc' ? `#/case/${r[1]}` : `#/circuit/${r[0]}/${r[2].slice(0, 4)}/${r[1]}`;
  const BITS = b => b & 1 ? '' : b & 4 ? 'in dissent' : b & 2 ? 'in a concurrence' : '';
  const courtRow = r => `<li class="fr-row"><div class="fr-h"><a href="${esc(caseHref(r))}">${esc(r[3])}</a></div>
    <div class="fr-meta">${[court(r[0]), r[4], day(r[2]), r[5] > 1 ? `cites it ${fmt(r[5])} times` : '', BITS(r[6])].filter(Boolean).map(esc).join(' · ')}</div>${r[7] ? `<p class="ag-dig adm-snip">“${esc(r[7])}”</p>` : ''}</li>`;
  const agRow = r => `<li class="fr-row"><div class="fr-h"><b class="fr-num">${esc(r[4])}</b><a href="${agHref(r[0], r[1])}">${esc(r[0] === 'bia' ? 'Matter of ' + r[3] : r[3])}</a></div>
    <div class="fr-meta">${[AG[r[0]], day(r[2]), r[5] > 1 ? `cites it ${fmt(r[5])} times` : '', r[6] && r[6].length ? '§ ' + r[6].slice(0, 4).join(', ') : ''].filter(Boolean).map(esc).join(' · ')}</div></li>`;
  const regRow = r => `<li class="fr-row"><div class="fr-h"><b class="fr-num">${esc(stateName(r[0]))} ${esc(r[2])}</b><a href="#/code/regs/${r[0]}/${enc(r[1])}?s=${enc(r[2])}">${esc(r[3])}</a></div></li>`;
  const artRow = r => `<li class="fr-row"><div class="fr-h"><a href="#/article/${enc(r[0])}">${esc(r[3])}</a></div><div class="fr-meta">${esc([r[4], [r[5], r[2]].filter(Boolean).join(' ')].filter(Boolean).join(' · '))} · cited ${nth(r[1], 'time', 'times')}</div></li>`;
  /* the law review articles that cite a CFR part, added to its lists (scripts/article_statutes.py cfr) */
  const withArticles = (key, R) => {
    const [set, t, p] = key.split('/');
    return set !== 'cfr' ? Promise.resolve(R) : fetch(window.lcUrl(`data/stat-art/c-${enc(t)}.json`)).then(r => r.ok ? r.json() : null).then(X => {
      const rows = X && Object.hasOwn(X.p, p) && X.p[p].map(([id, n]) => { const a = X.a[id] || ['', '', '', '']; return [id, n, a[3], a[0], a[1], a[2]]; });
      return rows ? { ...(R || {}), j: { n: rows.length, rows } } : R;
    }).catch(() => R);
  };
  const GROUPS = [['c', 'Court decisions', courtRow], ['a', 'Agency decisions', agRow], ['s', 'State regulations', regRow], ['j', 'Law review articles', artRow]];

  /* what the key names: {name, sub, href, out} */
  async function about(key, R) {
    const [t, a, ...b] = key.split('/'), id = b.join('/'), i = R && R.i;
    if (t === 'cfr') { let h = ''; try { h = (await (await cfr()).partMeta(a, id)).h || ''; } catch { /* the number is enough */ } return { name: `${a} CFR Part ${id}`, sub: h, href: `#/code/cfr/${a}/${enc(id)}` }; }
    if (t === 'usc') return { name: `${a} U.S.C. § ${id}`, sub: '', href: `#/code/${a}/${enc(id)}` };
    if (t === 'case') { const cid = [a, ...b].join('/'); let n = ''; try { const X = await C.loadData('caseindex', 'CASE_INDEX'); n = (X.n.find(x => x[0] === cid) || [])[1] || ''; } catch { /* the link still works */ } return { name: n || 'This case', sub: 'Supreme Court', href: `#/case/${cid}` }; }
    if (!i) return { name: key, sub: '', href: '' };
    const [name, date, cite, kind, more] = i, sub = [cite, day(date)].filter(Boolean).join(' · ');
    if (t === 'ag') return { name: kind === 'bia' ? 'Matter of ' + name : name, sub: `${AG[a]} · ${sub}`, href: a === 'nlrb' ? (more ? `https://apps.nlrb.gov/link/document.aspx/${enc(more)}` : '') : a === 'gao' ? `#/code/agency?b=${enc(more)}` : agHref(a, id), out: a === 'nlrb' };
    const label = { R: 'Final rule', P: 'Proposed rule: not law', g: 'Agency guidance', p: 'Presidential document' }[kind] || '';
    return { name, sub: `${label} · ${sub}`, href: frLink(a), out: true, extra: more && /^\d/.test(more) ? `<a href="#/code/fedreg/rin/${enc(more)}">Rulemaking history</a>` : /^EO /.test(more) ? `<a href="#/code/fedreg?eo=${more.slice(3)}">Later orders that change it</a>` : kind === 'g' ? `<a href="#/code/guidance?d=${enc(a)}">What it says about its own force</a>` : '' };
  }
  function viewCited(key, params, head) {
    const hash = location.hash;
    app.innerHTML = `<div class="fade-in">${head(crumbs(`<a href="${ROOT}">Administrative law</a><span>/</span><span>Cited by</span>`), 'Cited by', '')}<section class="section fr-wrap" id="adm-c"><p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p></section></div>`;
    const el = document.getElementById('adm-c');
    Promise.all([cited(key).then(R => withArticles(key, R)), latest()]).then(async ([R, L]) => {
      const A = await about(key, R);
      if (location.hash !== hash || !el.isConnected) return;
      const gs = GROUPS.filter(([k]) => R && R[k]), on = gs.find(g => g[0] === params.get('g')) || gs[0];
      const top = `<h2 class="adm-h">${A.href ? `<a href="${esc(A.href)}"${A.out ? ' target="_blank" rel="noopener"' : ''}>${esc(A.name)}${A.out ? ' ↗' : ''}</a>` : esc(A.name)}</h2><p class="muted-line"><span>${esc(A.sub)}${A.extra ? ' · ' + A.extra : ''}</span></p>`;
      if (!on) { el.innerHTML = `${top}<div class="empty"><h3>No citing decision here</h3><p>None of the ${fmt(L.c.opinions)} opinions on this site cites it by its number.</p></div>`; return; }
      const [k, label, row] = on, G = R[k];
      el.innerHTML = `${top}${gs.length > 1 ? `<div class="seg" role="group" aria-label="Kind of record">${gs.map(([g, l]) => `<a href="${citedHref(key)}?g=${g}" class="${g === k ? 'on' : ''}"${g === k ? ' aria-current="true"' : ''}>${l} ${fmt(R[g].n)}</a>`).join('')}</div>` : `<p><b>${fmt(G.n)} ${label.toLowerCase()}</b></p>`}
        ${G.by ? `<p class="muted-line"><span>${G.by.map(([st, n]) => `${esc(stateName(st))} ${fmt(n)}`).join(' · ')}</span></p>` : ''}
        ${G.rows.length > 8 ? `<div class="code-tools fr-tools"><input type="search" class="input" id="adm-w" placeholder="Words in a name or passage" aria-label="Filter the list">${k === 'c' ? `<select class="input" id="adm-o" aria-label="Order"><option value="">Supreme Court, then most citing</option><option value="new">Newest</option></select>` : ''}</div>` : ''}
        <p class="muted-line" id="adm-cn" role="status"></p><ul class="fr-list" id="adm-cl"></ul>
        <p class="attrib">From citations printed in ${fmt(L.c.opinions)} court opinions, the agency decisions and the state regulations on this site, matched by volume, page or number on ${esc(day(L.c.built))}${R.j ? ', and in the free full texts of law review articles (CORE)' : ''}. A citation is not an approval: read how each one uses it.</p>`;
      let shown = 40;
      const go = () => {
        const w = ((document.getElementById('adm-w') || {}).value || '').toLowerCase().split(/\s+/).filter(Boolean), o = (document.getElementById('adm-o') || {}).value;
        let rows = G.rows.filter(r => w.every(x => r.join(' ').toLowerCase().includes(x)));
        if (o) rows = rows.slice().sort((a, b) => String(b[2]).localeCompare(String(a[2])));
        document.getElementById('adm-cn').textContent = w.length ? `${fmt(rows.length)} match.` : G.n > G.rows.length ? `The ${fmt(G.rows.length)} that ${k === 's' ? 'come first' : 'cite it most'}, of ${fmt(G.n)}.` : '';
        const ul = document.getElementById('adm-cl');
        ul.innerHTML = rows.slice(0, shown).map(row).join('') + (rows.length > shown ? `<li><button class="btn btn-ghost" id="adm-cm">Show ${fmt(Math.min(40, rows.length - shown))} more</button></li>` : '');
        const b = document.getElementById('adm-cm'); if (b) b.onclick = () => { shown += 40; go(); };
      };
      ['adm-w', 'adm-o'].forEach(i => { const x = document.getElementById(i); if (x) x.addEventListener('input', () => { shown = 40; go(); }); });
      go();
    }).catch(e => { if (el.isConnected) el.innerHTML = `<div class="empty"><h3>The list could not be loaded</h3><p>${esc(e.message)}</p></div>`; });
  }

  /* the court decisions that cite an agency decision, folded, for its own page */
  function mount(el, key) {
    if (!el) return Promise.resolve();
    return cited(key).then(R => {
      if (!el.isConnected || !R || !R.c) return;
      el.hidden = false;
      el.innerHTML = `<details class="code-node"><summary><span class="h">Court decisions that cite this one</span><em>${fmt(R.c.n)}</em></summary><div class="code-kids"><ul class="fr-list">${R.c.rows.slice(0, 8).map(courtRow).join('')}</ul>${R.c.n > 8 ? `<p><a class="link-arrow" href="${citedHref(key)}">All ${fmt(R.c.n)}</a></p>` : ''}</div></details>`;
    }).catch(() => {});
  }
  /* rows for the Connected panel (app-connected.js): [address, label, note] */
  const connected = key => cited(key).then(R => R && {
    agency: R.a && R.a.rows.map(r => [agHref(r[0], r[1]), `${r[0] === 'bia' ? 'Matter of ' + r[3] : r[3]}, ${r[4]}`, [AG[r[0]], day(r[2]), r[5] > 1 ? `cites it ${r[5]} times` : ''].filter(Boolean).join(' · ')]), n_agency: R.a && R.a.n,
    sregs: R.s && R.s.rows.map(r => [`#/code/regs/${r[0]}/${enc(r[1])}?s=${enc(r[2])}`, `${stateName(r[0])} ${r[2]}`, r[3]]), n_sregs: R.s && R.s.n, all: citedHref(key) }).catch(() => null);

  function view(seg, params, head) {
    if (seg[2] === 'cited' && seg[3]) viewCited(seg.slice(3).map(decodeURIComponent).join('/').split('?')[0], params, head);
    else if ((seg[2] || '').split('?')[0] === 'validity') C.loadScriptOnce(window.lcUrl('app-reg-treatment.js')).then(() => window.LexRegTreatment.view(params, head));
    else viewSearch(params, head);
  }
  window.LexAdmin = { view, cited, counts, badges, mount, connected, citedHref, _test: { goTo, spans, draw, courtRow, court, COL } };
})();
