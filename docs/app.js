/* Lex Constitutio: client-side index of constitutional law review articles.
   scripts/site_stats.py builds the home cards and linked readings. Searches and article pages
   load the full article index (window.CL_DATA; site-data/articles/articles.js, built by scripts/build.ps1, served from R2). */
(function () {
  'use strict';

  const app = document.getElementById('app');
  // index.html defines lcUrl; a page cached before it did still needs one
  window.lcUrl ||= p => p + '?v=' + (window.LC_VER || '');
  const preview = window.ARTICLE_PREVIEW;
  if (!preview) {
    app.innerHTML = '<div class="prose"><h1>Could not load the site</h1><button class="btn btn-primary">Reload</button></div>';
    app.querySelector('button').onclick = () => location.reload();
    return;
  }

  /* ------------------------------------------------------------ reference data */
  const ABBR = {
    mlr_mich: 'Mich. L. Rev.', uclrev: 'U. Chi. L. Rev.', clr: 'Cornell L. Rev.', dlj: 'Duke L.J.',
    ndlr: 'Notre Dame L. Rev.', vlr: 'Vand. L. Rev.', mlr_minn: 'Minn. L. Rev.', flr: 'Fordham L. Rev.',
    nulr: 'Nw. U. L. Rev.', elj: 'Emory L.J.', wmlr: 'Wm. & Mary L. Rev.', wlulr: 'Wash. & Lee L. Rev.',
    byulr: 'BYU L. Rev.', concomm: 'Const. Comment.', hclq: 'Hastings Const. L.Q.', wmborj: 'Wm. & Mary Bill Rts. J.',
    nyulr: 'N.Y.U. L. Rev.', tlr: 'Tex. L. Rev.', uclalr: 'UCLA L. Rev.',
    hlr: 'Harv. L. Rev.', ylj: 'Yale L.J.', colr: 'Colum. L. Rev.', valr: 'Va. L. Rev.', calr: 'Calif. L. Rev.',
    pennlr: 'U. Pa. L. Rev.', slr: 'Stan. L. Rev.', glj: 'Geo. L.J.',
    jlr: 'J. L. & Religion', jlc: 'J. L. & Cts.',
    djclpp: 'Duke J. Const. L. & Pub. Pol\'y', ndjleg: 'J. Legis.', ndjlepp: 'Notre Dame J.L. Ethics & Pub. Pol\'y',
    cjlpp: 'Cornell J.L. & Pub. Pol\'y', byujpl: 'BYU J. Pub. L.', mjrl: 'Mich. J. Race & L.', lawineq: 'Law & Ineq.',
    nclr: 'N.C. L. Rev.', uflr: 'Fla. L. Rev.', galr: 'Ga. L. Rev.', indlj: 'Ind. L.J.', mdlr: 'Md. L. Rev.',
    cardlr: 'Cardozo L. Rev.', pepplr: 'Pepp. L. Rev.', cwrlr: 'Case W. Res. L. Rev.', cualr: 'Cath. U. L. Rev.',
    fsulr: 'Fla. St. U. L. Rev.', brklr: 'Brook. L. Rev.', molr: 'Mo. L. Rev.', kylj: 'Ky. L.J.', colr_cu: 'U. Colo. L. Rev.',
    lalr: 'La. L. Rev.', shlr: 'Seton Hall L. Rev.', llalr: 'Loy. L.A. L. Rev.', umialr: 'U. Miami L. Rev.',
    marqlr: 'Marq. L. Rev.', aulr: 'Am. U. L. Rev.', hofslr: 'Hofstra L. Rev.', crcl: 'Harv. C.R.-C.L. L. Rev.',
    hlpr: 'Harv. L. & Pol\'y Rev.', illlr: 'U. Ill. L. Rev.', usclr: 'S. Cal. L. Rev.', scr: 'Sup. Ct. Rev.',
    hjlpp: 'Harv. J.L. & Pub. Pol\'y', uwlr: 'Wash. L. Rev.', utahlr: 'Utah L. Rev.', smulr: 'SMU L. Rev.',
    lcp: 'Law & Contemp. Probs.', jclc: 'J. Crim. L. & Criminology'
  };
  const OPENALEX_JOURNALS = new Set(['hlr', 'ylj', 'colr', 'valr', 'calr', 'pennlr', 'slr', 'glj']);
  const SUGGESTIONS = ['originalism', 'nondelegation', 'qualified immunity', 'Bruen', 'shadow docket', 'Dobbs', 'free exercise', 'Article III standing'];
  const PAGE_SIZE = 20;
  const STOP = new Set('a an and are as at be by for from has have in is it its of on or that the this to was were with v vs law legal constitutional constitution article essay note review court courts rights right state states united american toward towards new after against between over under how why what'.split(' '));

  const journals = preview.journals.filter(j => j.count > 0);
  const journalById = Object.fromEntries(preview.journals.map(j => [j.id, j]));
  const topics = preview.topics;
  const topicById = Object.fromEntries(topics.map(t => [t.id, t]));
  const parents = topics.filter(t => !t.parent);
  const childrenOf = id => topics.filter(t => t.parent === id);

  /* ------------------------------------------------------------ indexes */
  const topicCount = preview.topicCount;
  const byDecade = {};
  let articles = [], minYear = 9999, maxYear = 0;
  const byId = new Map(), authorIndex = new Map();
  // big folders of public-domain files that are too large for GitHub Pages (site-data/ in the repo, scripts/r2_site_data.py)
  const bulkUrl = path => 'https://opinions.lexconstitutio.com/site/' + path;
  const normName = s => s.toLowerCase().replace(/[.,]/g, '').replace(/\s+/g, ' ').trim();
  let haveRefs = false, haveArticles = false;

  // A split reader shares the outer page's in-flight script and data, even if both start on non-article pages.
  async function articleSource(full) {
    try {
      if (window !== window.top && window.top.LexCore) return window.top.LexCore.articleSource(full);
    } catch (e) { /* cross-origin frame */ }
    const useFull = full || !!window.CL_DATA || !!loading.articles;
    const [name, key] = useFull ? ['articles', 'CL_DATA'] : ['article-refs', 'ARTICLE_REFS'];
    const source = await loadData(name, key);
    if (!Array.isArray(useFull ? source?.articles : source)) {
      delete loading[name];
      delete window[key];
      throw new Error('Article data unavailable');
    }
    return source;
  }
  async function ensureArticles(full = true) {
    if (haveArticles || (!full && haveRefs)) return;
    const source = await articleSource(full);
    // Never replace a complete index with a later response containing references only.
    if (haveArticles || (haveRefs && Array.isArray(source))) return;
    full = !Array.isArray(source);
    articles = full ? source.articles : source;
    byId.clear();
    authorIndex.clear();
    for (const a of articles) {
      byId.set(a.id, a);
      for (const n of a.a || []) {
        const k = normName(n);
        if (!authorIndex.has(k)) authorIndex.set(k, { name: n, items: [] });
        authorIndex.get(k).items.push(a);
      }
      if (!full) continue;
      a.a ||= []; a.tp ||= []; a.kw ||= [];
      a._t = a.t.toLowerCase();
      a._a = a.a.join(' ; ').toLowerCase();
      a._ab = (a.ab || '').toLowerCase() + (a.tf ? ' ' + a.tf.toLowerCase() : '');   // tf: the title as published (headings, cases)
      a._kw = a.kw.join(' ; ').toLowerCase();
      if (a.y) {
        if (a.y < minYear) minYear = a.y;
        if (a.y > maxYear) maxYear = a.y;
      }
    }
    haveRefs = true;
    if (!full) return;
    window.CL_DATA = source;
    // impact: citation percentile among articles from the same decade that have citation data
    for (const a of articles) if (a.c != null && a.y) (byDecade[Math.floor(a.y / 10) * 10] ||= []).push(a);
    rankDecades(byDecade);
    haveArticles = true;
  }
  /* Browsing without data/articles.js (11 MB gzipped). data/art-browse.js holds each article's journal, year, topics and
     citations, enough to filter, count and sort all of them; what a card shows comes from data/art-cards/<year>-<n>.js,
     loaded for the articles on screen; data/art-authors.js adds the authors (scripts/build_browse.py). The three views that
     use it (viewSearch, viewAuthor, viewImpact, viewSaved, the article page's Citations tab) read index(), which is the full
     list once that has loaded. data/as/ids.js adds the article ids (clause and unread filters, My list), and a word search
     reads the split index in data/as/ (app-artsearch.js); when that can't answer, the full list is loaded. */
  let browse = null;
  const index = () => haveArticles || !browse ? { articles, minYear, maxYear, byDecade, authorIndex, aliases: window.CL_DATA?.authorAliases || {} } : browse;
  function canBrowse(seg, params) {
    // research alerts compare every article with the saved searches, so My list with alerts on needs the full list
    if (seg === 'saved') return params.get('tab') === 'projects' || !localStorage.getItem('cl-research-alerts-enabled');
    return ['search', 'author', 'impact'].includes(seg);
  }
  async function ensureBrowse(authors) {
    const [B, N] = await Promise.all([loadData('art-browse', 'ART_BROWSE'), authors ? loadData('art-authors', 'ART_AUTHORS') : null]);
    if (!browse) {
      const seen = {}, dec = {}, b = { articles: [], minYear: 9999, maxYear: 0, byDecade: dec, authorIndex: new Map(), aliases: {}, long: new Set(B.long) };
      for (let i = 0; i < B.n; i++) {
        const y = B.y[i], n = seen[y] = (seen[y] ?? -1) + 1;
        const a = { j: B.js[B.j[i]], tp: B.tps[B.tp[i]], _f: y + '-' + Math.floor(n / B.per), _n: n % B.per };
        if (B.c[i] >= 0) a.c = B.c[i];
        if (y) {
          a.y = y;
          if (y < b.minYear) b.minYear = y;
          if (y > b.maxYear) b.maxYear = y;
          if (a.c != null) (dec[Math.floor(y / 10) * 10] ||= []).push(a);
        }
        b.articles.push(a);
      }
      for (const i of B.x) b.articles[i].cx = 1;
      rankDecades(dec);
      browse = b;
    }
    if (N && !browse.authorIndex.size) {
      browse.aliases = N.aliases;
      const keys = N.names.map(normName);
      browse.articles.forEach((a, i) => {
        a.a = N.a[i].map(k => N.names[k]);
        for (const k of N.a[i]) {
          if (!browse.authorIndex.has(keys[k])) browse.authorIndex.set(keys[k], { name: N.names[k], items: [] });
          browse.authorIndex.get(keys[k]).items.push(a);
        }
      });
    }
  }
  async function ensureIds() {
    const [ids] = await Promise.all([loadData('as/ids', 'ART_IDS'), ensureBrowse()]);
    if (browse.byId) return;
    if (ids.length !== browse.articles.length) throw new Error('Article files are from different versions');
    browse.byId = new Map(ids.map((id, i) => { browse.articles[i].id = id; return [id, browse.articles[i]]; }));
  }
  const articleById = id => (index().byId || byId).get(id);
  // word searches answered by the split index: query -> function (place in the list) -> score, 0 for no match
  const wordScores = new Map();
  async function ensureWords(q) {
    const pq = parseQuery(q || '');
    if (!pqActive(pq) || wordScores.has(q)) return;
    // the header search's list and this index are separate files, so check that they number the same articles
    const [score] = await Promise.all([loadScriptOnce('app-artsearch.js').then(() => window.LexArtSearch.prepare(pq)), ensureBrowse()]);
    if (window.AS_INDEX.n !== browse.articles.length) throw new Error('Article files are from different versions');
    wordScores.set(q, score);
  }
  // the title, authors and abstract of the articles about to be shown
  async function ensureCards(list) {
    const need = list.filter(a => a.t == null);
    await Promise.all([...new Set(need.map(a => a._f))].map(f => loadScriptOnce(`data/art-cards/${f}.js`)));
    for (const a of need) {
      const r = window.ART_CARDS[a._f][a._n];
      if (!r || r.j !== a.j) throw new Error('Article files are from different versions');   // the router then loads the full list
      if (a.id && a.id !== r.id) throw new Error('Article files are from different versions');
      Object.assign(a, r);
      a.a ||= [];
      a._t = a.t.toLowerCase();
    }
  }
  /* The records of some articles by id, without the full list: Map of id -> article. With `abstracts`, up to 1,400 characters
     of each abstract rather than the 560 a card holds (data/art-abs/). An id the list doesn't have is left out. */
  async function articlesFor(ids, abstracts) {
    if (haveArticles) return new Map(ids.filter(id => byId.has(id)).map(id => [id, byId.get(id)]));
    await ensureIds();
    const list = ids.map(id => index().byId?.get(id) || byId.get(id)).filter(Boolean);
    const cut = abstracts ? list.filter(a => !a._long && a._f) : [];
    const more = [...new Set(cut.map(a => a._f))].filter(f => browse.long.has(f));
    await Promise.all([ensureCards(list), ...more.map(f => loadScriptOnce(`data/art-abs/${f}.js`))]);
    for (const a of cut) {
      const rest = window.ART_ABS?.[a._f]?.[a._n];
      a._long = rest && a.ab ? a.ab.replace(/…$/, '') + rest : a.ab || ' ';
    }
    return new Map(list.map(a => [a.id, a]));
  }
  /* Loading ahead, unless the reader's browser asks to save data: the cards of the next page once this one is drawn, and
     the small file of an article or case when the pointer rests on its link or a finger touches it. */
  const mayPreload = () => !navigator.connection?.saveData;
  const whenIdle = f => window.requestIdleCallback ? requestIdleCallback(f, { timeout: 2000 }) : setTimeout(f, 300);
  function preloadCards(list) {
    if (haveArticles || !list.length || !mayPreload()) return;
    const token = routeToken;
    whenIdle(() => { if (token === routeToken && !haveArticles) ensureCards(list).catch(() => {}); });
  }
  function preloadLink(e) {
    const m = /^#\/(article|case)\/([^/?]+)$/.exec(e.target.closest?.('a[href^="#/"]')?.getAttribute('href') || '');
    if (!m || !mayPreload()) return;
    const go = () => { try { const k = articleShard(decodeURIComponent(m[2])); (m[1] === 'case' ? loadData('case/' + k, 'CASE_S_' + k) : loadData('art/' + k, 'ART_S_' + k)).catch(() => {}); } catch (x) {} };
    if (e.type === 'touchstart') return go();
    clearTimeout(preloadLink.t);
    preloadLink.t = setTimeout(go, 80);
    e.target.addEventListener('pointerout', () => clearTimeout(preloadLink.t), { once: true });
  }
  document.addEventListener('pointerover', e => { if (e.pointerType === 'mouse') preloadLink(e); }, { passive: true });
  document.addEventListener('touchstart', preloadLink, { passive: true });
  async function prepareBrowse(seg, params) {
    const kind = seg[0], st = readSearchState(params), trends = kind === 'impact' && params.get('view') === 'trends';
    if (kind === 'saved' && params.get('tab') === 'projects') return ensureIds();
    if (kind === 'saved') {
      const mine = params.get('tab') === 'read' ? readList : [...saved];
      // the counts beside saved searches; one that can't be worked out is left blank
      await Promise.all([ensureIds(), ...(params.get('tab') === 'read' ? [] : loadSearches()).map(s => ensureWords(new URLSearchParams(s.h.split('?')[1] || '').get('q')).catch(() => {}))]);
      if (!haveArticles) await ensureCards(mine.map(id => browse.byId.get(id)).filter(Boolean));
      return;
    }
    if (trends) {
      // the first tab shows one page of articles; the others name articles from the whole list, without abstracts
      if (['paper', 'scholar'].some(k => params.get(k)) || params.get('tab') === 'scholars') return ensureArticles(false);
      const [T] = await Promise.all([loadData('scholar-trends', 'SCHOLAR_TRENDS'), ensureIds()]);
      const last = Math.ceil(T.rising.length / 20), page = Math.max(1, Math.min(last, parseInt(params.get('page'), 10) || 1));
      if (!haveArticles && params.get('tab') !== 'years') await ensureCards(T.rising.slice((page - 1) * 20, page * 20).map(([i]) => browse.byId.get(T.ids[i])));
      return;
    }
    await Promise.all([ensureBrowse(kind !== 'search'), ...(kind !== 'search' ? [] : [
      ensureWords(st.q),
      st.clause || (st.unread && readSet.size) ? ensureIds() : null,
      st.clause ? loadData('clause-articles', 'CLAUSE_ARTS') : null])]);
    if (haveArticles) return;
    await ensureCards(kind === 'search' ? searchPage(st).slice
      : kind === 'impact' ? impactPage(params).slice : authorPage(seg.slice(1).join('/'), params).slice);
  }
  function rankDecades(decades) {
    for (const list of Object.values(decades)) {
      list.sort((x, y) => x.c - y.c);
      list.forEach((a, i) => { a._pct = list.length > 1 ? Math.round(100 * i / (list.length - 1)) : 50; });
    }
  }
  function impactLabel(a) {
    if (a._pct == null) return '';
    const top = 100 - a._pct;
    return top <= 1 ? 'Top 1%' : top <= 5 ? 'Top 5%' : top <= 10 ? 'Top 10%' : top <= 25 ? 'Top 25%' : '';
  }

  /* ------------------------------------------------------------ saved list */
  const SAVE_KEY = 'cl-saved';
  let saved = new Set(JSON.parse(localStorage.getItem(SAVE_KEY) || '[]'));
  // saved searches: [{h: hash, t: label, d: ISO date}], newest first
  const SS_KEY = 'cl-searches';
  const loadSearches = () => { try { return JSON.parse(localStorage.getItem(SS_KEY) || '[]'); } catch (e) { return []; } };
  function storeSearches(l) {
    localStorage.setItem(SS_KEY, JSON.stringify(l.slice(0, 50)));
    window.LexAlerts?.refresh();
  }
  function loadResearchAlerts() {
    return loadScriptOnce('app-alerts.js').then(() => LexAlerts.init({
      articles: () => articles, byId, articleHref, esc, fmt, readSearchState,
      prepareArticles: () => window.LexCore?.ensureArticles?.(),
      isRead: id => readSet.has(id),
      match: st => runSearch(st, false).results,
      loadClauses: () => loadData('clause-articles', 'CLAUSE_ARTS')
    }));
  }
  // following doctrines, statutes and circuit splits (app-alerts.js, LexFollow); followed cases also live in app-flags.js
  const followApi = () => loadScriptOnce('app-alerts.js').then(() => window.LexFollow);
  function mountFollow(anchor, kind, id, label) {
    const tk = routeToken;
    followApi().then(F => { if (tk === routeToken && F) F.mount(anchor, kind, id, label); }).catch(() => {});
  }
  if (window.self === window.top) {
    addEventListener('load', () => {
      try {
        const has = k => { const v = JSON.parse(localStorage.getItem(k) || '{}'); return v && Object.keys(v).length; };
        if (has('cl-follow') || has('cl-following')) followApi().then(F => F && F.check()).catch(() => {});
      } catch (e) {}
    }, { once: true });
  }
  if (window.self === window.top) {
    const startAlerts = () => {
      try {
        if (localStorage.getItem('cl-research-alerts-enabled')) loadResearchAlerts().catch(() => {});
      } catch (e) {}
    };
    addEventListener('load', startAlerts, { once: true });
    addEventListener('storage', e => { if (e.key === 'cl-research-alerts-enabled' && e.newValue) startAlerts(); });
  }
  function persistSaved() {
    localStorage.setItem(SAVE_KEY, JSON.stringify([...saved]));
    const el = document.getElementById('saved-count');
    el.textContent = saved.size; el.dataset.zero = saved.size ? '0' : '1';
    const dd = document.getElementById('saved-count-dd');
    if (dd) dd.textContent = saved.size;
  }
  function toggleSave(id) {
    if (saved.has(id)) { saved.delete(id); toast('Removed from your list'); }
    else { saved.add(id); toast('Saved to your list'); }
    persistSaved();
    document.querySelectorAll(`.save-btn[data-id="${CSS.escape(id)}"]`).forEach(b => b.classList.toggle('on', saved.has(id)));
  }

  /* ------------------------------------------------------------ read articles (newest first, in this browser) */
  const READ_KEY = 'cl-read';
  let readList = []; try { readList = JSON.parse(localStorage.getItem(READ_KEY) || '[]'); } catch (e) {}
  let readSet = new Set(readList);
  function persistRead() {
    localStorage.setItem(READ_KEY, JSON.stringify(readList));
    readSet = new Set(readList);
    const el = document.getElementById('read-count');
    if (el) el.textContent = readList.length;
    const sc = document.getElementById('saved-count-dd');
    if (sc) sc.textContent = saved.size;
    window.LexAlerts?.updateReadState();
  }
  function toggleRead(id) {
    if (readSet.has(id)) { readList = readList.filter(x => x !== id); toast('Marked as unread'); }
    else { readList = [id, ...readList]; toast('Marked as read'); }
    persistRead();
    document.querySelectorAll(`.read-btn[data-id="${CSS.escape(id)}"]`).forEach(b => {
      b.classList.toggle('on', readSet.has(id));
      b.title = b.ariaLabel = readSet.has(id) ? 'Mark as unread' : 'Mark as read';
      const c = b.closest('.card'); if (c) c.classList.toggle('read', readSet.has(id));
    });
  }

  /* ------------------------------------------------------------ helpers */
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => n.toLocaleString('en-US');
  // counts quoted in the site's descriptions (data/site-stats.js, written by scripts/site_stats.py)
  const SS = window.SITE_STATS || {};
  const stat = (k, dflt) => (SS[k] != null ? SS[k] : dflt);
  const about = n => n >= 1000 ? fmt(Math.floor(n / 100) * 100) : fmt(n);
  const authorHref = n => '#/author/' + encodeURIComponent(normName(n));
  const articleHref = a => '#/article/' + encodeURIComponent(a.id);
  function toast(msg) {
    const t = document.getElementById('toast');
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), 1800);
  }
  function hashFor(path, params) {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(params || {})) if (v !== undefined && v !== null && v !== '' && !(Array.isArray(v) && !v.length)) p.set(k, Array.isArray(v) ? v.join(',') : v);
    const s = p.toString();
    return '#/' + path + (s ? '?' + s : '');
  }
  function initials(name) {
    const parts = name.replace(/,.*$/, '').split(/\s+/).filter(Boolean);
    return ((parts[0] || '')[0] || '') + ((parts[parts.length - 1] || '')[0] || '');
  }
  function authorList(a, link = true) {
    if (!a.a.length) return '<span class="muted">Author not listed</span>';
    return a.a.map(n => link ? `<a href="${authorHref(n)}">${esc(n)}</a>` : esc(n)).join(', ');
  }
  function citeLine(a) {
    const j = journalById[a.j];
    const parts = [];
    if (a.v) parts.push(`Vol. ${a.v}${a.i ? `, No. ${a.i}` : ''}`);
    if (a.y) parts.push(a.y);
    const il = impactLabel(a);
    const cites = a.c != null ? `<span class="cites" title="Citations recorded by OpenAlex${il ? ' · ' + il + ' of its decade' : ''}">${citeIcon}${fmt(a.c)}${il ? ` <b>${il}</b>` : ''}</span>` : '';
    return `<a class="jn" href="${hashFor('search', { j: a.j })}">${esc(j ? j.name : a.j)}</a>` + parts.map(p => `<span>${esc(p)}</span>`).join('') + cites + (a.rv ? '<span class="rv">Book review</span>' : '');
  }
  const citeIcon = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7h4v4H8c0 2 1 3 3 3v2c-3 0-4-2-4-5zM14 7h4v4h-3c0 2 1 3 3 3v2c-3 0-4-2-4-5z"/></svg>';

  /* ------------------------------------------------------------ search */
  /* Query syntax: words must all match; "quoted phrases" match exactly; a OR b matches either; -word, -"phrase" or
     NOT word leaves out articles that contain it (as a whole word). */
  function parseQuery(q) {
    const phrases = [], ors = [], not = []; let rest = ' ' + String(q || '').replace(/[“”]/g, '"') + ' ';
    const clean = s => s.toLowerCase().replace(/"/g, '').trim();
    rest = rest.replace(/(?:\s-|\sNOT\s+)("[^"]+"|[^\s"]+)/g, (_, w) => { const t = clean(w); if (t) not.push(t); return ' '; });
    rest = rest.replace(/("[^"]+"|[^\s"]+)(?:\s+OR\s+("[^"]+"|[^\s"]+))+/g, m => {
      const alts = m.split(/\s+OR\s+/).map(clean).filter(Boolean);
      if (alts.length) ors.push(alts);
      return ' ';
    });
    rest = rest.replace(/"([^"]+)"/g, (_, p) => { phrases.push(p.toLowerCase().trim()); return ' '; });
    const terms = rest.toLowerCase().split(/[^a-z0-9§'-]+/).map(s => s.replace(/^'+|'+$/g, '')).filter(t => t && (t.length > 1 || /\d/.test(t)));
    const whole = ors.length || not.length ? '' : q.replace(/"/g, '').toLowerCase().trim();
    const notRe = not.map(n => new RegExp('(^|[^a-z0-9])' + n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[^a-z0-9])'));
    return { phrases, terms, ors, not, notRe, whole: terms.length > 1 ? whole : '' };
  }
  const pqActive = pq => !!(pq.terms.length || pq.phrases.length || (pq.ors && pq.ors.length) || (pq.not && pq.not.length));
  function scoreArticle(a, pq) {
    let score = 0;
    for (const re of pq.notRe || []) if (re.test(a._t) || re.test(a._a) || re.test(a._kw) || re.test(a._ab)) return 0;
    for (const alts of pq.ors || []) {
      let best = 0;
      for (const p of alts) {
        let s = 0;
        if (a._t.includes(p)) s += 12;
        if (a._a.includes(p)) s += 10;
        if (a._kw.includes(p)) s += 5;
        if (a._ab.includes(p)) s += 3;
        if (s > best) best = s;
      }
      if (!best) return 0;
      score += best;
    }
    for (const p of pq.phrases) {
      let s = 0;
      if (a._t.includes(p)) s += 12;
      if (a._a.includes(p)) s += 10;
      if (a._kw.includes(p)) s += 5;
      if (a._ab.includes(p)) s += 3;
      if (!s) return 0;
      score += s;
    }
    for (const t of pq.terms) {
      let s = 0;
      if (a._t.includes(t)) s += 6;
      if (a._a.includes(t)) s += 5;
      if (a._kw.includes(t)) s += 3;
      if (a._ab.includes(t)) s += 1;
      if (!s) return 0;
      score += s;
    }
    if (pq.whole) {
      if (a._t.includes(pq.whole)) score += 20;
      else if (a._kw.includes(pq.whole) || a._ab.includes(pq.whole)) score += 6;
    }
    return score || 1;   // a query of exclusions only keeps every article that passed them
  }
  function runSearch(st, orderResults = true) {
    const pq = parseQuery(st.q || '');
    const hasQ = pqActive(pq);
    const jset = st.j.length ? new Set(st.j) : null;
    const isParent = st.topic && !topicById[st.topic]?.parent;
    const tset = st.topic ? new Set(isParent ? [st.topic, ...childrenOf(st.topic).map(c => c.id)] : [st.topic]) : null;
    const cset = st.clause && window.CLAUSE_ARTS ? new Set(window.CLAUSE_ARTS.ids[st.clause] || []) : null;
    const out = [], list = index().articles, words = hasQ && list !== articles ? wordScores.get(st.q) : null;
    if (hasQ && list !== articles && !words) throw new Error('Word search not loaded');
    for (let i = 0; i < list.length; i++) {
      const a = list[i];
      if (st.unread && readSet.has(a.id)) continue;
      if (jset && !jset.has(a.j)) continue;
      if (cset && !cset.has(a.id)) continue;
      if (tset && !a.tp.some(t => tset.has(t))) continue;
      if (st.from && (!a.y || a.y < st.from)) continue;
      if (st.to && (!a.y || a.y > st.to)) continue;
      let s = 1;
      if (hasQ) { s = words ? words(i) : scoreArticle(a, pq); if (!s) continue; }
      out.push({ a, s });
    }
    const sort = st.sort || (hasQ ? 'relevance' : 'newest');
    if (!orderResults) return { results: out.map(o => o.a), pq, sort };
    if (sort === 'relevance') out.sort((x, y) => y.s - x.s || (y.a.y || 0) - (x.a.y || 0));
    else if (sort === 'oldest') out.sort((x, y) => (x.a.y || 9999) - (y.a.y || 9999));
    else if (sort === 'cited') out.sort((x, y) => (y.a.c ?? -1) - (x.a.c ?? -1) || (y.a.y || 0) - (x.a.y || 0));
    else out.sort((x, y) => (y.a.y || 0) - (x.a.y || 0));
    return { results: out.map(o => o.a), pq, sort };
  }
  function highlight(text, pq) {
    let html = esc(text);
    const needles = [...pq.phrases, ...pq.terms, ...(pq.ors || []).flat()].filter(n => n.length > 1).sort((a, b) => b.length - a.length);
    if (!needles.length) return html;
    const re = new RegExp('(' + needles.map(n => esc(n).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'gi');
    return html.replace(re, '<mark>$1</mark>');
  }

  /* ------------------------------------------------------------ components */
  const bookmarkSvg = '<svg viewBox="0 0 24 24"><path d="M6 3h12v18l-6-4-6 4z"/></svg>';
  const checkSvg = '<svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>';
  function card(a, pq) {
    const H = pq ? (s => highlight(s, pq)) : esc;
    const tags = a.tp.map(t => topicById[t] ? `<a class="tag" href="${hashFor('search', { topic: t })}">${esc(topicById[t].name)}</a>` : '').join('');
    const rd = readSet.has(a.id);
    return `<article class="card${rd ? ' read' : ''}">
      <button class="save-btn ${saved.has(a.id) ? 'on' : ''}" data-id="${esc(a.id)}" title="Save to my list" aria-label="Save to my list">${bookmarkSvg}</button>
      <button class="read-btn ${rd ? 'on' : ''}" data-id="${esc(a.id)}" title="${rd ? 'Mark as unread' : 'Mark as read'}" aria-label="${rd ? 'Mark as unread' : 'Mark as read'}">${checkSvg}</button>
      <div class="card-meta">${citeLine(a)}</div>
      <h3><a href="${articleHref(a)}">${H(a.t)}</a></h3>
      <div class="authors">${authorList(a)}</div>
      ${a.ab ? `<p class="abs">${H(a.ab)}</p>` : ''}
      ${tags ? `<div class="tags">${tags}</div>` : ''}
    </article>`;
  }
  function topicCard(p, maxChild) {
    const kids = childrenOf(p.id).sort((x, y) => (topicCount[y.id] || 0) - (topicCount[x.id] || 0));
    return `<section class="topic-card">
      <header><h3><a href="${hashFor('search', { topic: p.id })}">${esc(p.name)}</a></h3><span class="count">${fmt(topicCount[p.id] || 0)} articles</span></header>
      <p>${esc(p.desc || '')}</p>
      <ul class="subtopics">${kids.map(k => `<li><a href="${hashFor('search', { topic: k.id })}"><span style="flex:1">${esc(k.name)}<div class="bar"><i style="width:${Math.round(100 * (topicCount[k.id] || 0) / maxChild)}%"></i></div></span><span class="n">${fmt(topicCount[k.id] || 0)}</span></a></li>`).join('')}</ul>
    </section>`;
  }
  function pager(total, page, mk, size = PAGE_SIZE) {
    const pages = Math.ceil(total / size);
    if (pages <= 1) return '';
    const nums = new Set([1, pages, page, page - 1, page + 1, page - 2, page + 2].filter(n => n >= 1 && n <= pages));
    const sorted = [...nums].sort((a, b) => a - b);
    let html = `<button data-page="${page - 1}" ${page === 1 ? 'disabled' : ''} aria-label="Previous">‹</button>`;
    let prev = 0;
    for (const n of sorted) {
      if (n - prev > 1) html += '<span class="gap">…</span>';
      html += `<button data-page="${n}" class="${n === page ? 'on' : ''}">${n}</button>`;
      prev = n;
    }
    html += `<button data-page="${page + 1}" ${page === pages ? 'disabled' : ''} aria-label="Next">›</button>`;
    return `<nav class="pager" data-mk="${esc(mk)}">${html}</nav>`;
  }

  /* ------------------------------------------------------------ views */
  function homeContinueHtml() {
    let items = [];
    try {
      if (window.LexResearch?.recentItems) items = LexResearch.recentItems().slice(0, 4);
    } catch (e) {}
    if (!items.length) return '';
    return `<section class="section home-continue" aria-label="Recently viewed"><div class="hc-inner">
      <span class="hc-label">Continue reading</span>
      <div class="hc-links">${items.map(x => `<a class="hc-link" href="${esc(x.h)}" title="${esc(x.t)}">${esc(x.t)}</a>`).join('')}</div>
      <a class="hc-all" href="#/saved?tab=recent">All recent →</a>
    </div></section>`;
  }
  /* "On this day": the most-cited decisions handed down on today's date (scripts/build_on_day.py). The Court rests on many
     days, so a day with none shows the three days either side. */
  function mountOnDay(el) {
    const tk = routeToken, today = new Date(), two = n => String(n).padStart(2, '0');
    const around = [0, -1, 1, -2, 2, -3, 3].map(n => { const d = new Date(today.getFullYear(), today.getMonth(), today.getDate() + n); return [two(d.getMonth() + 1), two(d.getDate())]; });
    const months = [...new Set(around.map(x => x[0]))];
    Promise.all(months.map(m => loadScriptOnce(`data/on-day/${m}.js`))).then(() => {
      if (tk !== routeToken || !el.isConnected) return;
      const on = ([m, d]) => ((window.ON_DAY[m] || {})[d] || []).map(r => [...r, m, d]);
      let list = on(around[0]);
      const exact = list.length > 0;
      if (!exact) list = around.flatMap(on).sort((a, b) => b[3] - a[3]);
      list = list.slice(0, 3);
      if (!list.length) return;
      const date = (m, d) => new Date(2000, m - 1, d).toLocaleDateString('en-US', { month: 'long', day: 'numeric' });
      el.hidden = false;
      el.innerHTML = `<div class="section-head"><div><h2>${exact ? 'On this day' : 'Around this day'}</h2><p>${exact ? `Supreme Court decisions handed down on ${date(...around[0])}` : `Supreme Court decisions handed down within three days of ${date(...around[0])}`}, the most cited first.</p></div></div>
        <div class="cards">${list.map(([id, name, year, n, m, d]) => `<article class="card case-card"><div class="card-meta"><span>${date(m, d)}, ${year}</span><span>Cited by ${fmt(n)} later decision${n === 1 ? '' : 's'}</span></div><h3><a class="on-day-name" href="#/case/${esc(id)}" title="${esc(name)}">${esc(name.replace(/ \(\d\)$/, ''))}</a></h3></article>`).join('')}</div>`;
    }).catch(() => {});
  }
  function viewHome() {
    const maxChild = Math.max(...topics.filter(t => t.parent).map(t => topicCount[t.id] || 0), 1);
    const recent = preview.recent;
    const specialists = journals.filter(j => j.specialist);
    const general = journals.filter(j => !j.specialist);
    const portal = (icon, href, title, desc, cta, links) => `<article class="feature feature-portal">
      <a class="feature-head" href="${href}"><span class="f-icon" aria-hidden="true">${icon}</span><b>${title}</b><p>${desc}</p><em>${cta} →</em></a>
      <div class="feature-links">${links.map(([h, l]) => `<a href="${h}">${l}</a>`).join('')}</div>
    </article>`;
    app.innerHTML = `<div class="fade-in">
      <section class="hero"><div class="hero-inner">
        <span class="eyebrow">Constitutional law, from the founding to today</span>
        <h1>The Constitution, its cases and its scholars, <em>in one place.</em></h1>
        <p class="lede">Search ${fmt(preview.count)} law review articles from ${journals.length} journals, read ${fmt(stat('cases', 29000))} Supreme Court decisions with summaries, opinions and argument audio, learn the doctrine topic by topic, and go back to what the founding generation actually said.</p>
        <form class="bigsearch" id="bigsearch" role="search">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
          <input id="bigsearch-input" type="search" placeholder='Try "unitary executive", Roe v. Wade, or 42 U.S.C. 1983' autocomplete="off" aria-label="Search Lex Constitutio">
          <button class="btn btn-primary" type="submit">Search</button>
        </form>
        <div class="suggest"><span>Popular:</span>${SUGGESTIONS.map(s => `<a class="chip" href="${hashFor('search', { q: s })}">${esc(s)}</a>`).join('')}<a class="chip hero-ask-link" href="#/ask">Ask the research assistant →</a></div>
        <div class="stats">
          <div class="stat"><b>${fmt(preview.count)}</b><span>Articles</span></div>
          <div class="stat"><b>${fmt(stat('cases', 0))}</b><span>Supreme Court cases</span></div>
          <div class="stat"><b>${fmt(stat('libraryWorks', 0))}</b><span>Full texts in the library</span></div>
          <div class="stat"><b>${journals.length}</b><span>Law reviews</span></div>
        </div>
      </div></section>

      ${homeContinueHtml()}

      <section class="section">
        <div class="features">
          ${portal('⌕', '#/search', 'Scholarship', `${fmt(preview.count)} articles from ${journals.length} law reviews, tagged by topic and clause, and ${fmt(stat('books', 290))} books on constitutional law, history, and the Court.`, 'Search articles', [
            ['#/impact', 'Most influential'], ['#/impact?view=trends', 'Citation trends'], ['#/topics', 'Topics'], ['#/journals', 'Journals'], ['#/books', 'Books']
          ])}
          ${portal('⚖', '#/scotus', 'Cases', `${fmt(stat('cases', 29000))} Supreme Court decisions since ${stat('firstYear', 1791)}, plus circuit and state courts, oral arguments, briefs, and forecasts.`, 'Browse cases', [
            ['#/docket', 'Current docket'], ['#/emergency', 'Emergency docket'], ['#/petitions', 'Petitions'], ['#/splits', 'Circuit splits'], ['#/circuits', 'Circuit courts'], ['#/state-courts', 'State courts']
          ])}
          ${portal('§', '#/code', 'Statutes', 'The U.S. Code, state codes, federal court rules, regulations, and the Federal Register—linked to the decisions that cite them.', 'Browse statutes', [
            ['#/code', 'U.S. Code'], ['#/code/cfr', 'Regulations'], ['#/code/fedreg', 'Federal Register'], ['#/code/states', 'State codes'], ['#/states', '50-state surveys']
          ])}
          ${portal('❦', '#/corner', "Originalist's Corner", 'Founding-era sources on every part of the Constitution: Convention debates, <i>The Federalist</i>, early statutes, and treatises side by side.', 'Read the sources', [
            ['#/corner/constitution', 'Annotated Constitution'], ['#/corner/constitution?mode=dict', 'Dictionaries'], ['#/words', 'Word search'], ['#/library', 'Library'], ['#/analogues', 'Analogues']
          ])}
          ${portal('✎', '#/learn', 'Learning', `A plain-English guide (${stat('guideTopics', 20)} topics), ${stat('doctrineSections', 50)} advanced doctrine sections, week-by-week course outlines, syllabi, and flashcards.`, 'Start studying', [
            ['#/doctrines', 'Doctrines'], ['#/guide', 'Guide'], ['#/syllabi', 'Course outlines'], ['#/quiz', 'Flashcards'], ['#/rights', 'Your rights']
          ])}
          ${portal('⚒', '#/ask', 'Tools', 'Ask a question, search the full text of opinions, find cases by vote or outcome, draft an article, and check the cases a brief cites.', 'Ask a question', [
            ['#/search?type=mention&court=scotus', 'Opinion search'], ['#/finder', 'Case finder'], ['#/write', 'Article writer'], ['#/check', 'Check a brief'], ['#/pages', 'All pages']
          ])}
        </div>
      </section>

      <section class="section" id="home-doctrines"></section>

      <section class="section" id="home-onday" hidden></section>

      <section class="section">
        <div class="section-head"><div><h2>Most influential</h2><p>The most-cited articles in the index.</p></div><a class="link-arrow" href="#/impact">Full rankings →</a></div>
        <div class="cards">${preview.ranked.map(a => card(a)).join('')}</div>
      </section>

      <section class="section">
        <div class="section-head"><div><h2>Browse by topic</h2><p>A taxonomy of constitutional law. Each article is tagged with up to four topics.</p></div><a class="link-arrow" href="#/topics">All topics →</a></div>
        <div class="topic-grid">${parents.map(p => topicCard(p, maxChild)).join('')}</div>
      </section>

      <section class="section">
        <div class="section-head"><div><h2>Recently published</h2><p>The newest articles in the index.</p></div><a class="link-arrow" href="${hashFor('search', { sort: 'newest' })}">See all →</a></div>
        <div class="cards">${recent.map(a => card(a)).join('')}</div>
      </section>

      <section class="section">
        <div class="section-head"><div><h2>Journals</h2><p>General law reviews and specialist constitutional law journals.</p></div><a class="link-arrow" href="#/journals">Journal directory →</a></div>
        <div class="journal-strip">${[...specialists, ...general].map(j => `<a href="${hashFor('search', { j: j.id })}">${esc(j.name)}<small>${fmt(j.count)}</small></a>`).join('')}</div>
      </section>
    </div>`;
    { const el = document.getElementById('home-doctrines'), tk = routeToken; loadScriptOnce('app-doctrines.js').then(() => { if (tk === routeToken && el.isConnected) LexDoctrines.mountHome(el); }).catch(() => el.remove()); }
    mountOnDay(document.getElementById('home-onday'));
    const f = document.getElementById('bigsearch'), inp = document.getElementById('bigsearch-input');
    f.addEventListener('submit', e => { e.preventDefault(); location.hash = hashFor('search', { q: inp.value.trim() }); });
    if (window.LexSmart?.attachTypeahead) LexSmart.attachTypeahead(inp, f, 'sx-dd-home');
  }

  function viewTopics() {
    const maxChild = Math.max(...topics.filter(t => t.parent).map(t => topicCount[t.id] || 0), 1);
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Topics</span></div>
        <h1>Topics</h1><p>Five areas and ${topics.filter(t => t.parent).length} subtopics. Browse by area, then narrow to a subtopic. An article can appear under more than one. Also see <a href="#/working-papers">new SSRN working papers →</a></p>${articleTabs('topics')}</div>
      <section class="section" style="padding-top:28px"><div class="topic-grid">${parents.map(p => topicCard(p, maxChild)).join('')}</div></section>
    </div>`;
  }

  function readSearchState(params) {
    return {
      q: params.get('q') || '',
      topic: params.get('topic') || '',
      clause: params.get('clause') || '',
      j: (params.get('j') || '').split(',').filter(Boolean),
      from: +params.get('from') || 0,
      to: +params.get('to') || 0,
      sort: params.get('sort') || '',
      unread: params.get('unread') === '1' ? 1 : 0,
      page: Math.max(1, +params.get('page') || 1),
      type: params.get('type') === 'articles' ? 'articles' : ''
    };
  }
  function searchPage(st) {
    const { results, pq, sort } = runSearch(st);
    const page = Math.min(st.page, Math.max(1, Math.ceil(results.length / PAGE_SIZE)));
    return { results, pq, sort, page, slice: results.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE) };
  }
  function viewSearch(params) {
    const st = readSearchState(params);
    const { articles, minYear, maxYear } = index(), HISTO_START = Math.max(minYear, 1950);
    // filtering by a constitutional clause needs the clause tags (loaded on first use)
    if (st.clause && !window.CLAUSE_ARTS) return loadData('clause-articles', 'CLAUSE_ARTS').then(() => viewSearch(params)).catch(() => toast('The clause filter could not be loaded.'));
    const clauseName = st.clause && window.CLAUSE_ARTS ? window.CLAUSE_ARTS.names[st.clause] : '';
    const { results, pq, sort, page, slice } = searchPage(st);
    const go = patch => { location.hash = hashFor('search', Object.assign({}, st, { page: 1 }, patch)); };
    const t = topicById[st.topic];
    const hasQ = pqActive(pq);

    let title = 'Browse the index', sub = `${fmt(articles.length)} constitutional law articles from ${journals.length} law reviews and specialist journals, tagged by topic and clause, with citation counts and links to the full text.`, crumbs = '';
    if (clauseName && !t && !hasQ) {
      title = clauseName; sub = 'Articles about this clause: their title or subject keywords concern it, or their abstract names it.';
      crumbs = `<a href="#/corner/constitution">The Annotated Constitution</a><span>/</span><a href="${hashFor('corner/constitution', { c: st.clause })}">${esc(clauseName)}</a><span>/</span><span>Articles</span>`;
    } else if (t) {
      const par = t.parent ? topicById[t.parent] : null;
      title = t.name;
      sub = t.parent ? `A subtopic of ${par.name}.` : (t.desc || '');
      crumbs = `<a href="#/topics">Topics</a><span>/</span>` + (par ? `<a href="${hashFor('search', { topic: par.id })}">${esc(par.name)}</a><span>/</span>` : '') + `<span>${esc(t.name)}</span>`;
    } else if (hasQ) {
      title = `Results for “${st.q}”`; sub = ''; crumbs = '<span>Search</span>';
    } else if (st.j.length === 1 && journalById[st.j[0]]) {
      title = journalById[st.j[0]].name; sub = 'Constitutional law articles from this journal.'; crumbs = '<a href="#/journals">Journals</a><span>/</span><span>' + esc(title) + '</span>';
    } else crumbs = '<span>Browse</span>';

    // facets: counts reflect every filter except the facet itself
    const jCounts = {};
    for (const a of runSearch(Object.assign({}, st, { j: [] })).results) jCounts[a.j] = (jCounts[a.j] || 0) + 1;
    const tCounts = {};
    for (const a of runSearch(Object.assign({}, st, { topic: '' })).results) {
      const ps = new Set();
      for (const x of a.tp) { tCounts[x] = (tCounts[x] || 0) + 1; const p = topicById[x]?.parent; if (p && !ps.has(p)) { ps.add(p); tCounts[p] = (tCounts[p] || 0) + 1; } }
    }
    const yCounts = {};
    for (const a of runSearch(Object.assign({}, st, { from: 0, to: 0 })).results) if (a.y >= HISTO_START) yCounts[a.y] = (yCounts[a.y] || 0) + 1;
    const yMax = Math.max(1, ...Object.values(yCounts));
    const years = []; for (let y = HISTO_START; y <= maxYear; y++) years.push(y);

    const chips = [];
    if (hasQ) chips.push(`<button class="chip on" data-clear="q">“${esc(st.q)}” <span class="x">✕</span></button>`);
    if (clauseName) chips.push(`<button class="chip on" data-clear="clause">${esc(clauseName)} <span class="x">✕</span></button>`);
    if (t) chips.push(`<button class="chip on" data-clear="topic">${esc(t.name)} <span class="x">✕</span></button>`);
    for (const j of st.j) chips.push(`<button class="chip on" data-clear-j="${esc(j)}">${esc(journalById[j]?.name || j)} <span class="x">✕</span></button>`);
    if (st.unread) chips.push(`<button class="chip on" data-clear="unread">Unread only <span class="x">✕</span></button>`);
    if (st.from || st.to) chips.push(`<button class="chip on" data-clear="years">${st.from || '…'}–${st.to || '…'} <span class="x">✕</span></button>`);
    // saving a search keeps its words and filters (not the page or sort) for My list
    const ssHash = hashFor('search', Object.assign({}, st, { page: 1, sort: '' }));
    const ssLabel = [st.q ? `“${st.q}”` : '', clauseName, t ? t.name : '', ...st.j.map(j => journalById[j]?.name || j),
      st.from || st.to ? `${st.from || '…'}–${st.to || '…'}` : '', st.unread ? 'unread only' : ''].filter(Boolean).join(' · ');
    const ssOn = loadSearches().some(x => x.h === ssHash);
    const ssButton = `<button class="chip ss-save${ssOn ? ' on' : ''}" id="ss-save" aria-pressed="${ssOn}" title="${ssOn ? 'Saved in My list. Click to remove' : 'Keep this search and its filters in My list'}">${ssOn ? '★ Search saved' : '☆ Save this search'}</button>`;

    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span>${crumbs}</div><h1>${esc(title)}</h1>${sub ? `<p>${esc(sub)}</p>` : ''}${articleTabs('all', st.topic)}${st.topic ? `<div data-also="topic:${esc(st.topic)}"></div>` : ''}</div>
      <div class="layout">
        <aside class="sidebar" id="sidebar">
          <div class="side-block"><h2>Search within</h2>
            <form id="refine"><input class="input" id="refine-q" type="search" value="${esc(st.q)}" placeholder="Keywords, author, &quot;phrase&quot;…"></form>
            <p class="search-tip">Use <code>"exact phrase"</code>, <code>OR</code> for either word, and <code>-word</code> to leave a word out.</p>
          </div>
          <div class="side-block"><h2>Topics</h2>
            <ul class="tree">
              <li><a href="${hashFor('search', Object.assign({}, st, { topic: '', page: 1 }))}" class="${!st.topic ? 'on' : ''}"><span>All topics</span></a></li>
              ${parents.map(p => `<li class="parent"><a href="${hashFor('search', Object.assign({}, st, { topic: p.id, page: 1 }))}" class="${st.topic === p.id ? 'on' : ''}"><span>${esc(p.name)}</span><span class="n">${fmt(tCounts[p.id] || 0)}</span></a>
                <ul>${childrenOf(p.id).map(c => `<li><a href="${hashFor('search', Object.assign({}, st, { topic: c.id, page: 1 }))}" class="${st.topic === c.id ? 'on' : ''}"><span>${esc(c.name)}</span><span class="n">${fmt(tCounts[c.id] || 0)}</span></a></li>`).join('')}</ul></li>`).join('')}
            </ul>
          </div>
          <div class="side-block"><h2>Year</h2>
            <div class="histo">${years.map(y => `<i title="${y}: ${yCounts[y] || 0}" class="${(!st.from || y >= st.from) && (!st.to || y <= st.to) ? 'in' : ''}" style="height:${Math.round(100 * Math.sqrt((yCounts[y] || 0) / yMax))}%"></i>`).join('')}</div>
            <div class="histo-axis"><span>${HISTO_START}</span><span>${maxYear}</span></div>
            <div class="row2">
              <input class="input" id="from" type="number" min="${minYear}" max="${maxYear}" placeholder="From" value="${st.from || ''}" aria-label="From year">
              <input class="input" id="to" type="number" min="${minYear}" max="${maxYear}" placeholder="To" value="${st.to || ''}" aria-label="To year">
            </div>
            <div class="suggest" style="margin-top:10px">
              <button class="chip" data-years="${maxYear - 4}-">Last 5 years</button><button class="chip" data-years="2010-">Since 2010</button><button class="chip" data-years="2000-">Since 2000</button>
            </div>
          </div>
          <div class="side-block"><h2>Journals</h2>
            <ul class="tree">${journals.slice().sort((x, y) => (jCounts[y.id] || 0) - (jCounts[x.id] || 0)).map(j => `<li><a href="#" data-j="${j.id}" class="${st.j.includes(j.id) ? 'on' : ''}"><span>${esc(j.name)}</span><span class="n">${fmt(jCounts[j.id] || 0)}</span></a></li>`).join('')}</ul>
          </div>
        </aside>
        <div>
          <div class="toolbar">
            <div class="count"><button class="btn btn-ghost btn-sm filter-toggle" id="filter-toggle">Filters</button> <b>${fmt(results.length)}</b> article${results.length === 1 ? '' : 's'}${results.length > PAGE_SIZE ? ` · page ${page} of ${Math.ceil(results.length / PAGE_SIZE)}` : ''}</div>
            <label class="unread-toggle" title="Hide articles you have marked as read"><input type="checkbox" id="unread-only"${st.unread ? ' checked' : ''}> Unread only${readList.length ? '' : ' <span class="muted-line">(none marked read yet)</span>'}</label>
            <div class="seg" role="group" aria-label="Sort">
              ${hasQ ? `<button data-sort="relevance" class="${sort === 'relevance' ? 'on' : ''}">Relevance</button>` : ''}
              <button data-sort="newest" class="${sort === 'newest' ? 'on' : ''}">Newest</button>
              <button data-sort="oldest" class="${sort === 'oldest' ? 'on' : ''}">Oldest</button>
              <button data-sort="cited" class="${sort === 'cited' ? 'on' : ''}">Most cited</button>
            </div>
          </div>
          ${chips.length ? `<div class="active-filters">${chips.join('')}<a class="chip" href="#/search">Clear all</a>${ssButton}</div>` : ''}
          ${chips.length ? '<div id="review-bar"></div>' : ''}
          ${slice.length ? `<div class="cards">${slice.map(a => card(a, hasQ ? pq : null)).join('')}</div>` : `<div class="empty"><h3>No articles found</h3><p>Try fewer keywords or remove a filter.</p></div>`}
          ${pager(results.length, page, 'search')}
          ${hasQ ? `<p class="muted-line" style="font-size:14px;margin-top:14px">Looking for a phrase inside an article? <a href="${hashFor('search', { q: st.q, type: 'arttext' })}">Search the full texts whose license allows it</a>.</p>` : ''}
        </div>
      </div></div>`;

    document.getElementById('refine').addEventListener('submit', e => { e.preventDefault(); go({ q: document.getElementById('refine-q').value.trim(), sort: '' }); });
    app.querySelectorAll('[data-sort]').forEach(b => b.addEventListener('click', () => go({ sort: b.dataset.sort })));
    app.querySelectorAll('[data-j]').forEach(b => b.addEventListener('click', e => {
      e.preventDefault(); const id = b.dataset.j;
      go({ j: st.j.includes(id) ? st.j.filter(x => x !== id) : [...st.j, id] });
    }));
    app.querySelectorAll('[data-clear]').forEach(b => b.addEventListener('click', () => {
      const k = b.dataset.clear; go(k === 'years' ? { from: 0, to: 0 } : k === 'unread' ? { unread: 0 } : { [k]: '' });
    }));
    app.querySelectorAll('[data-clear-j]').forEach(b => b.addEventListener('click', () => go({ j: st.j.filter(x => x !== b.dataset.clearJ) })));
    if (chips.length) review({ label: 'Articles: ' + ssLabel, total: results.length, rows: slice.map(a => [articleHref(a), a.t]),
      // for a search the reader records: titles of the first 100, ids of up to 1,000
      load: async () => { await ensureIds(); await ensureCards(results.slice(0, 100)); return results.slice(0, 1000).map((a, i) => [articleHref(a), i < 100 ? a.t : '']); } });
    const ssb = document.getElementById('ss-save');
    if (ssb) ssb.addEventListener('click', () => {
      const l = loadSearches(), i = l.findIndex(x => x.h === ssHash);
      if (i >= 0) { l.splice(i, 1); toast('Search removed from My list'); }
      else { const now = new Date(); l.unshift({ h: ssHash, t: ssLabel, n: results.length, d: `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}` }); toast('Search saved to My list'); }
      storeSearches(l);
      const on = i < 0;
      ssb.classList.toggle('on', on); ssb.setAttribute('aria-pressed', on);
      ssb.textContent = on ? '★ Search saved' : '☆ Save this search';
      ssb.title = on ? 'Saved in My list. Click to remove' : 'Keep this search and its filters in My list';
    });
    app.querySelectorAll('[data-years]').forEach(b => b.addEventListener('click', () => { const [f, t2] = b.dataset.years.split('-'); go({ from: +f || 0, to: +t2 || 0 }); }));
    const yr = () => go({ from: +document.getElementById('from').value || 0, to: +document.getElementById('to').value || 0 });
    document.getElementById('from').addEventListener('change', yr);
    document.getElementById('to').addEventListener('change', yr);
    document.getElementById('filter-toggle').addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
    document.getElementById('unread-only').addEventListener('change', e => go({ unread: e.target.checked ? 1 : 0 }));
    bindPager(n => { location.hash = hashFor('search', Object.assign({}, st, { page: n })); });
    preloadCards(results.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE));
    // the word index's own list, ready before the search is typed
    document.getElementById('refine-q').addEventListener('focus', () => { if (!haveArticles) loadScriptOnce('app-artsearch.js').then(() => window.LexArtSearch.warm()).catch(() => {}); }, { once: true });
  }

  // keep or rule out search results in a research project (app-review.js); rows: [[address, title], ...], in order
  const review = o => { const tk = routeToken; loadScriptOnce('app-review.js').then(() => { if (tk === routeToken) window.LexReview.results(o); }).catch(() => {}); };
  function related(a, n = 6) {
    const words = new Set(a._t.split(/[^a-z0-9]+/).filter(w => w.length > 3 && !STOP.has(w)));
    const tp = new Set(a.tp), kw = new Set(a.kw.map(k => k.toLowerCase()));
    const scored = [];
    for (const b of articles) {
      if (b === a) continue;
      let s = 0;
      for (const t of b.tp) if (tp.has(t)) s += 2;
      for (const k of b.kw) if (kw.has(k.toLowerCase())) s += 1.5;
      for (const w of b._t.split(/[^a-z0-9]+/)) if (words.has(w)) s += 2.5;
      if (s >= 4) scored.push([s, b]);
    }
    return scored.sort((x, y) => y[0] - x[0]).slice(0, n).map(x => x[1]);
  }
  function bluebook(a) {
    const au = a.a.length > 2 ? `${a.a[0]} et al.` : a.a.join(' & ');
    const vol = a.v ? a.v + ' ' : '';
    const ab = ABBR[a.j] || journalById[a.j]?.name || '';
    return `${au ? esc(au) + ', ' : ''}<i>${esc(a.t)}</i>, ${esc(vol)}<span style="font-variant:small-caps">${esc(ab)}</span> ${a.fp ? a.fp + ' ' : ''}${a.y ? '(' + a.y + ')' : ''}.`;
  }
  function bibtex(a) {
    const last = (a.a[0] || 'anon').split(/\s+/).pop().toLowerCase().replace(/[^a-z]/g, '');
    const word = (a._t.split(/[^a-z]+/).find(w => w.length > 3 && !STOP.has(w)) || 'article');
    const f = [
      ['author', a.a.join(' and ')], ['title', '{' + a.t + '}'], ['journal', journalById[a.j]?.name],
      ['volume', a.v], ['number', a.i], ['year', a.y], ['url', a.u]
    ].filter(x => x[1]);
    return `@article{${last}${a.y || ''}${word},\n` + f.map(([k, v]) => `  ${k} = {${v}}`).join(',\n') + '\n}';
  }
  function plainCite(a) {
    const au = a.a.length > 2 ? `${a.a[0]} et al.` : a.a.join(' & ');
    return `${au ? au + ', ' : ''}${a.t}, ${a.v ? a.v + ' ' : ''}${ABBR[a.j] || journalById[a.j]?.name || ''} ${a.fp ? a.fp + ' ' : ''}${a.y ? '(' + a.y + ')' : ''}.`.replace(/\s+\./, '.');
  }

  /* Fast first view of an article page. The full page waits for data/articles.js (about 11 MB gzipped, a minute on a slow
     phone connection); a small file, data/art/<xx>.js (scripts/build_article_shards.py), holds the article's own record,
     its citation percentile and more by its first author, so the page is drawn at once. viewArticle draws it again with
     related articles when the list arrives. The file is picked by the FNV-1a hash of the id, as in the build script. */
  /* "Doctrines" on an article page: the research doctrine pages (#/doctrines/<id>) that list the article, grouped by how it
     got there (on the reading list, the title names the doctrine, the abstract does), from data/art-doctrines/<x>.js
     (scripts/build_article_doctrines.py, which turns the doctrine pages' full article lists around; x is the first hex digit
     of the article's shard) and the names in data/doctrines-index.js. Falls back to the article's own "dj" list. */
  const ART_DOC_WHY = [[1, 'Reading list', 'On the doctrine page’s reading list (Guide, Advanced or chosen by hand)'], [2, 'Title names it', 'The article’s title names the doctrine'], [4, 'Abstract names it', 'The abstract names the doctrine, and the article carries one of its topics']];
  function mountArticleDoctrines(el, a) {
    if (!el) return;
    const k = articleShard(a.id)[0];
    Promise.all([loadData('art-doctrines/' + k, 'ART_DOC_' + k).catch(() => null), loadData('doctrines-index', 'DOCTRINES_INDEX')]).then(([R, X]) => {
      if (!el.isConnected) return;
      const rows = (R && R[a.id]) || (a.dj || []).map(id => [id, 1]);
      const byId = new Map(X.d.map(d => [d[0], d]));
      const chip = did => { const d = byId.get(did); return d ? `<a class="tag" href="#/doctrines/${encodeURIComponent(did)}"${d[6] && byId.get(d[6]) ? ` title="Part of ${esc(byId.get(d[6])[1])}"` : ''}>${esc(d[1])}</a>` : ''; };
      const groups = ART_DOC_WHY.map(([bit, label, tip]) => [label, tip, rows.filter(r => (ART_DOC_WHY.find(([b]) => r[1] & b) || [])[0] === bit).map(r => chip(r[0])).filter(Boolean)]).filter(g => g[2].length);
      if (!groups.length) return;
      el.innerHTML = `<h2>Doctrines</h2>${groups.map(([label, tip, chips]) => `<div class="tags art-doc"><span class="art-doc-l" title="${esc(tip)}">${label}</span>${chips.join('')}</div>`).join('')}`;
      el.hidden = false;
    }).catch(() => {});
  }
  const articleShard = id => { let h = 0x811c9dc5; for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0'); };
  // resolves true once the page is drawn from the small file; false sends the router to the full list
  function articlePreview(id, token) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading the article…</p></div>';
    const k = articleShard(id);
    return loadData('art/' + k, 'ART_S_' + k).then(D => {
      const r = D && D[id];
      if (!r || token !== routeToken || haveArticles) return !!r && token !== routeToken;
      const a = Object.assign({ a: [], tp: [], kw: [] }, r);
      a._t = a.t.toLowerCase();
      viewArticle(id, a);
      return !!a._x;   // an older file without related articles: draw again in full when the list arrives
    }).catch(() => false);
  }
  // the related articles worked out ahead of time (scripts/article_related.py), drawn as LexResearch.relatedArticles does
  function relatedFromShard(rel) {
    if (!rel.length) return '';
    return `<h2>Related articles</h2><ul class="mini-list rc-rel">${rel.map(([id, t, au, j, y, c, why]) => `<li><a class="t" href="#/article/${encodeURIComponent(id)}">${esc(t)}</a><div class="m">${esc(au || 'Author not listed')} · ${esc(journalById[j]?.name || '')}${y ? ' · ' + y : ''}${c != null ? ' · ' + fmt(c) + ' citations' : ''}</div><div class="m rc-why">${esc(why)}</div></li>`).join('')}</ul>
        <p class="muted-line" style="font-size:12px">Matched from the articles’ footnotes, shared cases, topics and keywords in this index.</p>`;
  }
  // records replaced under a new id (Dec 21 2026), so old links still open
  const MOVED_ARTICLES = {'ct-93b7bf89': 'conlj-o1064', 'ct-01d2e265': 'mercerlr-o1093', 'ct-12d2e8b7': 'denvlr-o1451', 'ct-bde7627b': 'luclj-o2816', 'ct-bf322b54': 'stjohnlr-o6793', 'ct-2a071f6b': 'clevlr-o3912', 'ct-4db33817': 'clevlr-o1001', 'ct-0e89bb54': 'urichlr-o2876', 'ct-8992270b': 'sclaralr-o1038', 'ct-9c49d529': 'mcgeorgelr-o1205', 'ct-4482d9e0': 'oklr-o1168', 'ct-2bc365e0': 'sdlr-o2759', 'ct-d1330eda': 'mcgeorgelr-o1204', 'ct-ffa4da82': 'stjohnlr-o1206', 'ct-bfa8052c': 'urichlr-o2555', 'ct-f870f0ad': 'valpolr-o1375', 'ct-c16b8600': 'akronlr-o1349', 'ct-b26261f7': 'duqlr-o3330', 'ct-cab555d0': 'sclr-o3500', 'ct-28fa43fa': 'sclaralr-o1300', 'ct-9f976d8a': 'duqlr-o3283', 'ct-2951a775': 'seattlelr-o1640', 'ct-91de5a9f': 'sdlr-o3261', 'ct-294c6fda': 'jmarlr-o1553', 'ct-574de115': 'conlj-o1158', 'ct-dfa35067': 'conlj-o1114', 'ct-5bdd2824': 'seattlelr-o1444', 'ct-06d0a999': 'jmarlr-o1855', 'ct-9760a1a8': 'denvlr-o2371', 'ct-0dd0306c': 'wnelr-o1336', 'ct-da76f439': 'camplr-o1169', 'ct-1e0f3abb': 'camplr-o1112', 'ct-9a044b1d': 'clevlr-o1973', 'ct-8d8cc68a': 'duqlr-o2509', 'ct-4af83792': 'seattlelr-o1197', 'ct-5e244521': 'stmarylj-o1842', 'ct-99607505': 'duqlr-o2230', 'ct-c2a37ff5': 'clevlr-o2206', 'ct-dea661ac': 'urichlr-o1351', 'ct-5e83c4bc': 'clevlr-o2595', 'ct-f613a780': 'nblj-15491', 'ct-0f4e3949': 'duqlr-o1364', 'ct-1543f41f': 'dicklr-o2241', 'ct-91346d17': 'dicklr-o2192', 'ct-6eafff25': 'wvlr-1924', 'ct-fd2c9e7b': 'bclr-1222', 'ct-4cb132c9': 'gwlr-14045', 'ct-f13a7b88': 'gwlr-14058', 'ct-084a3c13': 'gwlr-14085', 'ct-a2f5edcf': 'bclr-1218', 'ct-3fa1e6e1': 'gwlr-14102', 'ct-1255729b': 'bclr-1217', 'ct-2fd7ef31': 'gwlr-14111', 'ct-676ed4be': 'buflr-515', 'ct-bb7b76a4': 'villlr-1585', 'ct-65caab33': 'arklr-2162', 'ct-e24f30c8': 'bulr-0', 'ct-e89b76f7': 'hastlj-190', 'ct-7f9277dc': 'depaullr-692', 'ct-a12ec05b': 'depaullr-709', 'ct-94e8f018': 'neblr-902', 'ct-a4ccc1b7': 'hastlj-38', 'ct-3545764e': 'neblr-957', 'ct-318c9c81': 'hastlj-184', 'ct-9fb24ec5': 'depaullr-589'};
  // the record a page shows, for its title and for reference managers (zoteroMeta in app-research.js)
  function show(k, rec) { window.LexCore.shown = { k, rec }; window.dispatchEvent(new Event('lc:shown')); }
  function viewArticle(id, pre) {
    const a = pre || byId.get(id);
    if (!a) return viewNotFound();
    show('article', a);
    const j = journalById[a.j];
    const rel = pre || a._rel ? [] : related(a);
    const moreBy = pre ? (a._mb || []).map(([bid, t, bj, y]) => ({ id: bid, t, j: bj, y }))
      : a.a.length ? (authorIndex.get(normName(a.a[0]))?.items || []).filter(b => b !== a).slice(0, 4) : [];
    app.innerHTML = `<div class="${pre ? '' : 'fade-in'}"><div class="article"${pre ? ` id="art-preview"${a._x ? '' : ' aria-busy="true"'}` : ''}>
      <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="${hashFor('search', { j: a.j })}">${esc(j?.name)}</a>${a.y ? `<span>/</span><span>${a.y}</span>` : ''}</div>
        <h1>${esc(a.t)}</h1>
        <div class="byline">${authorList(a)}</div>
        <div class="publine"><a href="${hashFor('search', { j: a.j })}">${esc(j?.name)}</a>${a.v ? ` · Volume ${a.v}` : ''}${a.i ? `, Issue ${a.i}` : ''}${a.y ? ` · ${a.y}` : ''}</div>
        <div class="actions">
          ${a.pdf ? `<a class="btn btn-primary" href="${esc(a.pdf)}" target="_blank" rel="noopener">Read the PDF ↗</a>` : ''}
          ${!a.pdf && a.oa ? `<a class="btn btn-primary" href="${esc(a.oa)}" target="_blank" rel="noopener" title="${a.oav === 'publishedVersion' ? 'The published version' : 'An author\'s version (manuscript), which may differ from the published text'}">Free copy at ${esc(a.oa.replace(/^https?:\/\/(www\.)?/, '').split('/')[0])}${a.oav && a.oav !== 'publishedVersion' ? ' (author\'s version)' : ''} ↗</a>` : ''}
          ${/scholar\.google\./.test(a.u || '') ? '' : `<a class="btn ${a.pdf || a.oa ? 'btn-ghost' : 'btn-primary'}" href="${esc(a.u)}" target="_blank" rel="noopener">${/doi\.org\/10\.2307/.test(a.u) ? 'View on JSTOR' : /doi\.org/.test(a.u) ? 'View via DOI' : 'View at ' + esc(j?.name || 'publisher')} ↗</a>`}
          ${a.pub ? `<a class="btn btn-ghost" href="${esc(a.pub)}" target="_blank" rel="noopener">View at ${esc(j?.name || 'the publisher')} ↗</a>` : ''}
          <button class="btn btn-ghost" id="save-article">${saved.has(a.id) ? '★ Saved' : '☆ Save to my list'}</button>
          <button class="btn btn-ghost" id="read-article">${readSet.has(a.id) ? '✓ Read' : 'Mark as read'}</button>
          <a class="btn btn-ghost" href="https://scholar.google.com/scholar?q=${encodeURIComponent('"' + (a.tf || a.t) + '"')}" target="_blank" rel="noopener">Google Scholar ↗</a>
        </div>
        <div class="tabs art-tabs" role="tablist"><button class="on" data-tab="sum" role="tab">Summary</button><button data-tab="cit" role="tab">Citations</button></div>
        <div class="tab-pane" data-pane="sum">
        <h2>${a.abx ? 'Summary' : 'Abstract'}</h2>
        ${a.ab ? `<div class="abstract">${esc(a.ab)}</div>${a.license ? `<p class="attrib">Author abstract from <a href="${esc(a.pub)}" target="_blank" rel="noopener">${esc(j?.name)}</a>. Licensed <a href="${esc(a.license)}" target="_blank" rel="noopener">CC BY 4.0</a>.</p>` : a.abx ? `<p class="attrib" style="color:var(--ink-3);font-size:13px">From the piece's page on ${esc(j?.name || 'the journal')}'s website.</p>` : ''}` : '<p id="no-abs" style="color:var(--ink-3)">No abstract is available for this article. Open the full text at the publisher.</p>'}
        <div id="ab-ai" hidden></div>
        ${a.tp.length ? `<h2>Topics</h2><div class="tags">${a.tp.map(t => `<a class="tag" href="${hashFor('search', { topic: t })}">${esc(topicById[t]?.parent ? topicById[topicById[t].parent].name + ' › ' : '')}${esc(topicById[t]?.name)}</a>`).join('')}</div>` : ''}
        ${a.kw.length ? `<h2>Keywords</h2><div class="tags">${a.kw.map(k => `<a class="tag" href="${hashFor('search', { q: '"' + k + '"' })}">${esc(k)}</a>`).join('')}</div>` : ''}
        <div id="article-doctrines" hidden></div>
        <div id="article-debates" hidden></div>
        <div id="art-ai" hidden></div>
        <div id="art-related">${a._rel ? relatedFromShard(a._rel) : rel.length ? `<h2>Related articles</h2><div class="cards">${rel.map(b => card(b)).join('')}</div>` : ''}</div>
        </div>
        <div class="tab-pane" data-pane="cit" hidden>
        <div id="art-ftcites" hidden></div>
        <div id="art-oarefs" hidden></div>
        <div id="art-nbrs" hidden></div>
        <div id="art-statutes" hidden></div>
          <div id="art-mentions" hidden><h2>Cases and articles mentioned</h2><div class="art-mentions-body"></div></div>
          <p class="muted-line" id="cit-empty" hidden>No citation data is available for this article.</p>
        </div>
      </div>
      <aside>
        <div class="panel"><h4>Details</h4>
          <dl class="kv">
            <dt>Journal</dt><dd>${esc(j?.name)}</dd>
            ${a.v ? `<dt>Volume</dt><dd>${a.v}${a.i ? `, issue ${a.i}` : ''}</dd>` : ''}
            ${a.y ? `<dt>Year</dt><dd>${a.y}</dd>` : ''}
            ${a.online ? `<dt>Published online</dt><dd><time datetime="${esc(a.online)}">${esc(new Date(a.online + 'T00:00:00Z').toLocaleDateString('en-US', { dateStyle: 'long', timeZone: 'UTC' }))}</time></dd>` : ''}
            <dt>Authors</dt><dd>${a.a.length ? a.a.map(esc).join('<br>') : '—'}</dd>
            ${a.tf ? `<dt title="The full heading this note was printed under, with its subject headings and the cases it discusses">Published as</dt><dd class="kv-long">${esc(a.tf)}</dd>` : ''}
            <dt>Citations</dt><dd>${a.c != null ? `<b>${fmt(a.c)}</b>${a._pct != null ? `<div class="impact-meter" title="Citation percentile among ${Math.floor(a.y / 10) * 10}s articles"><i style="width:${a._pct}%"></i></div><small>${a._pct}${a._pct % 100 >= 11 && a._pct % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][a._pct % 10] || 'th'} percentile for the ${Math.floor(a.y / 10) * 10}s${impactLabel(a) ? ' · ' + impactLabel(a) : ''}</small>` : ''}` : (a.rv ? 'Book review (citations belong to the reviewed book)' : '<span style="color:var(--ink-3)">Not tracked</span>')}</dd>
            <dt>Source</dt><dd><a href="${esc(a.u)}" target="_blank" rel="noopener" style="color:var(--accent);word-break:break-all">${esc(new URL(a.u).hostname)}</a></dd>
            ${a.co ? `<dt>Citation source</dt><dd><a href="${esc(a.co)}" target="_blank" rel="noopener">OpenAlex</a></dd>` : ''}
          </dl>
        </div>
        <div class="panel"><h4>Cite</h4>
          <div class="seg cite-tabs"><button class="on" data-cite="bb">Bluebook</button><button data-cite="bib">BibTeX</button></div>
          <div class="cite-box" id="cite-box">${bluebook(a)}</div>
          <button class="btn btn-ghost btn-sm" id="copy-cite">Copy citation</button>
          <button class="btn btn-ghost btn-sm" id="article-csl">Download CSL-JSON</button>
        </div>
        ${moreBy.length ? `<div class="panel"><h4>More by ${esc(a.a[0])}</h4><ul class="mini-list">${moreBy.map(b => `<li><a class="t" href="${articleHref(b)}">${esc(b.t)}</a><div class="m">${esc(journalById[b.j]?.name)}${b.y ? ' · ' + b.y : ''}</div></li>`).join('')}</ul>
          <div style="margin-top:12px"><a class="link-arrow" href="${authorHref(a.a[0])}">All articles →</a></div></div>` : ''}
      </aside>
    </div></div>`;

    mountArticleDoctrines(document.getElementById('article-doctrines'), a);
    // the questions on "Where scholars disagree" this article answers (scripts/build_scholar_debates.py)
    loadData('scholar-debate-links', 'SCHOLAR_DEBATE_LINKS').then(X => {
      const el = document.getElementById('article-debates'), ids = X && X.a[a.id];
      if (!el || !ids) return;
      el.innerHTML = `<h2>Where scholars disagree</h2><ul class="mini-list">${ids.map(id => `<li><a class="t" href="${hashFor('debates/' + id, { a: a.id })}">${esc(X.q[id])}</a><div class="m">This article’s answer beside the others</div></li>`).join('')}</ul>`;
      el.hidden = false;
    }).catch(() => {});
    if (window.LexResearch && !pre && !a._rel) LexResearch.relatedArticles(a, document.getElementById('art-related'));   // shared cases, topics and citers (app-research.js)
    document.getElementById('article-csl').onclick = () => LexResearch.downloadArticles([a]);
    let mode = 'bb';
    app.querySelectorAll('[data-cite]').forEach(b => b.addEventListener('click', () => {
      mode = b.dataset.cite;
      app.querySelectorAll('[data-cite]').forEach(x => x.classList.toggle('on', x === b));
      const box = document.getElementById('cite-box');
      if (mode === 'bb') { box.innerHTML = bluebook(a); box.style.whiteSpace = ''; box.style.fontFamily = ''; }
      else { box.textContent = bibtex(a); box.style.whiteSpace = 'pre-wrap'; box.style.fontFamily = 'ui-monospace, Consolas, monospace'; box.style.fontSize = '12.5px'; }
    }));
    document.getElementById('copy-cite').addEventListener('click', () => {
      // Bluebook copies as rich text too (italic title, small-caps journal) where the browser allows it
      (mode === 'bb' && window.LexCite ? LexCite.copy({ text: plainCite(a), html: bluebook(a) }) : navigator.clipboard.writeText(mode === 'bb' ? plainCite(a) : bibtex(a))).then(() => toast('Citation copied'));
    });
    document.getElementById('save-article').addEventListener('click', e => { toggleSave(a.id); e.currentTarget.textContent = saved.has(a.id) ? '★ Saved' : '☆ Save to my list'; });
    document.getElementById('read-article').addEventListener('click', e => { toggleRead(a.id); e.currentTarget.textContent = readSet.has(a.id) ? '✓ Read' : 'Mark as read'; });
    app.querySelectorAll('.art-tabs [data-tab]').forEach(b => b.addEventListener('click', () => {
      app.querySelectorAll('.art-tabs [data-tab]').forEach(x => { const on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-selected', String(on)); });
      app.querySelectorAll('.article .tab-pane').forEach(x => { x.hidden = x.dataset.pane !== b.dataset.tab; });
      if (b.dataset.tab === 'cit') citations();
    }));
    // articles with no real abstract get a local-model summary (scripts/local_llm_abstracts.py), labelled as such
    // a record from the article's small file (data/art/, _x) carries its AI abstract and enrich entry, so the two
    // site-wide files are not downloaded
    const abAi = () => a._x ? Promise.resolve({ [a.id]: a._ai }) : loadData('ab-ai', 'AB_AI');
    abAi().then(M => {
      const t = M && M[a.id], el = document.getElementById('ab-ai');
      if (!t || !el) return;
      el.innerHTML = `<section class="ai-brief" aria-label="AI-generated summary"><div class="ai-warn" role="note"><b>AI-generated summary</b><span>May contain errors; not the author's abstract. Checked against the article's text. Rely on the article itself.</span></div><p>${esc(t)}</p></section>`;
      el.hidden = false; const n = document.getElementById('no-abs'); if (n) n.hidden = true;
    }).catch(() => {});
    Promise.all([a._x ? { [a.id]: a._en } : loadData('enrich', 'ENRICH'), abAi().catch(() => null)]).then(([E, M]) => {
      const r = E && E[a.id], el = document.getElementById('art-ai');
      if (!r || !el) return;
      // the article's own abstract (or an AI summary above) is shown: only the tags remain here, so the summary isn't repeated
      const real = (!!a.ab && !a.abx && a.ab.length > 400) || !!(M && M[a.id]);
      const tags = r[0].map(t => `<a class="tag" href="${hashFor('search', { q: '"' + t + '"' })}">${esc(t)}</a>`).join('');
      el.innerHTML = real ? (tags ? `<h2>Suggested tags <small>(AI-picked from the article's text)</small></h2><div class="tags">${tags}</div>` : '')
        : `<section class="ai-brief" aria-label="AI-generated summary"><div class="ai-warn" role="note"><b>AI-generated summary</b><span>May contain errors; not the author's abstract. Checked against the article's text. Rely on the article itself.</span></div><h2>What it argues</h2><p>${esc(r[1])}</p><div class="tags">${tags}</div></section>`;
      if (real && !tags) return;
      el.hidden = false;
    }).catch(() => {});
    const tok = routeToken;
    // The Citations tab names other articles and cases, so it needs the list of article titles and the case list. A page drawn
    // from the article's small file (data/art/) loads them only when the tab is opened.
    let citDone = false;
    function citations() {
      if (citDone) return;
      citDone = true;
      const pane = app.querySelector('.article [data-pane="cit"]');
      let wait = null;
      if (!haveArticles && pane) { wait = document.createElement('p'); wait.className = 'muted-line'; wait.setAttribute('role', 'status'); wait.textContent = 'Loading citations…'; pane.prepend(wait); }
      Promise.all([ensureArticles(false), haveArticles ? null : ensureIds()]).catch(() => ensureArticles(true)).then(() => {
        if (wait) wait.remove();
        if (tok !== routeToken) return;
        const A = haveArticles && byId.get(a.id) || a;   // a page drawn from its small file already has the whole record
        // nearest neighbours by shared citations and what they cite (app-scholar-map.js; loads when the Citations tab opens)
        loadScriptOnce('app-scholar-map.js').then(() => tok === routeToken && window.LexScholarMap.mountArticle(document.getElementById('art-nbrs'), A)).catch(() => {});
        // code sections the article's full text cites (scripts/article_statutes.py, rendered by app-code.js)
        const artStat = loadScriptOnce('app-code.js').then(() => tok === routeToken && window.LexCode.mountArticle(document.getElementById('art-statutes'), A)).catch(() => {});
        Promise.all([articleMentions(A), articleWorksCited(A), articleRefLinks(A), artStat]).then(() => {
          if (tok !== routeToken) return;
          const e1 = document.getElementById('art-mentions'), e2 = document.getElementById('art-ftcites'), e3 = document.getElementById('art-statutes'), e4 = document.getElementById('art-oarefs'), em = document.getElementById('cit-empty');
          if (em && !document.querySelector('.code-art-cfr') && e1 && e2 && e1.hidden && e2.hidden && (!e3 || e3.hidden) && (!e4 || e4.hidden)) em.hidden = false;
        });
      }).catch(() => { if (wait) wait.textContent = 'Citations could not load. Open the tab again to retry.'; citDone = false; });
    }
    if (haveArticles) citations();
  }
  // Supreme Court cases and indexed articles named in an article's title, abstract and keywords (the full text sits behind
  // the repositories' download protection, so it is not scanned)
  let artTitleIdx = null, landmarkShort = null;
  // precomputed links between articles and cases (scripts/build_crosslinks.py): one file per journal / per year
  const loadXL = (kind, key) => loadData('xl-index', 'XL_INDEX').catch(() => null)
    .then(ix => ix && (ix[kind] || []).includes(String(key)) ? loadScriptOnce(`data/xl/${kind}/${key}.js`).catch(() => {}) : null)
    .then(r => r === null ? null : (window[kind === 'art' ? 'XL_ART' : 'XL_CASE'] || {}));   // null: no index file to read
  // works cited / cases cited / cited by, read from the articles' footnotes (scripts/fulltext_cites.py): one file per decade
  // for articles (an article's own record also lists the articles citing it), one per year for cases
  const loadFT = (kind, key) => loadData('ft-index', 'FT_INDEX').catch(() => null)
    .then(ix => ix && (ix[kind] || []).includes(String(key)) ? loadScriptOnce(`data/ft/${kind}-${key}.js`).catch(() => {}) : null)
    .then(r => r === null ? null : (window[kind === 'art' ? 'FT_ART' : 'FT_CASE'] || {}));
  /* A list of article cards on the Citations tab: the first six, and a button for the rest. The cards' files
     (ensureCards) are loaded for the articles shown. xs: [article, times cited]. */
  const CIT_SHOWN = 6;
  const citCards = xs => xs.map(([b, n]) => n > 1 ? `<div>${card(b)}<div class="muted-line" style="font-size:12px;margin:4px 2px 0">Cited ${n} times</div></div>` : card(b)).join('');
  const citList = (xs, id) => `<div class="cards">${citCards(xs.slice(0, CIT_SHOWN))}</div><div class="cards" id="${id}-rest" hidden></div>`
    + (xs.length > CIT_SHOWN ? `<p class="muted-line" style="font-size:13px"><button class="btn btn-ghost btn-sm" data-more="${id}">Show ${fmt(xs.length - CIT_SHOWN)} more</button></p>` : '');
  const citReady = (...lists) => haveArticles ? null : ensureCards(lists.flatMap(xs => xs.slice(0, CIT_SHOWN).map(([b]) => b)));
  // lists: { id: xs }; an id not among them already holds its rows
  function bindCitMore(el, lists) {
    el.querySelectorAll('[data-more]').forEach(b => b.addEventListener('click', async () => {
      const x = document.getElementById(b.dataset.more + '-rest'), xs = lists[b.dataset.more]?.slice(CIT_SHOWN);
      if (!x) return;
      if (xs) {
        b.disabled = true;
        try { if (!haveArticles) await ensureCards(xs.map(([a]) => a)); } catch (e) { b.disabled = false; toast('The list could not be loaded. Try again.'); return; }
        x.innerHTML = citCards(xs);
      }
      x.hidden = false; b.closest('p').remove();
    }));
  }
  function articleWorksCited(a) {
    const token = routeToken;
    return Promise.all([loadFT('art', Math.floor((a.y || 0) / 10) * 10), caseNames()]).then(async ([F, S]) => {
      const r = F && F[a.id], el = document.getElementById('art-ftcites');
      if (!r || !el || token !== routeToken) return;
      caseMap(S);
      const cited = (r.a || []).map(([id, n]) => [articleById(id), n]).filter(([b]) => b && b.id !== a.id);
      const cases = (r.c || []).map(([id, n]) => [caseById.get(id), n]).filter(([c]) => c);
      const by = (r.b || []).map(id => articleById(id)).filter(b => b && b.id !== a.id);
      if (!cited.length && !cases.length && !by.length) return;
      const byRows = by.map(b => [b, 0]);
      await citReady(cited, byRows);
      if (token !== routeToken) return;
      const more = (id, n) => n > 0 ? `<p class="muted-line" style="font-size:13px"><button class="btn btn-ghost btn-sm" data-more="${id}">Show ${fmt(n)} more</button></p>` : '';
      el.hidden = false;
      const citationScope = a.license ? '.' : `, of ${fmt(r.n || 0)} law review citation${r.n === 1 ? '' : 's'} in the footnotes.`;
      el.innerHTML = (cited.length ? `<h2>Works cited</h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">${fmt(cited.length)} article${cited.length === 1 ? '' : 's'} in this index${citationScope}</p>${citList(cited, 'ft-cited')}` : '')
        + (cases.length ? `<h2>Cases cited</h2><ul class="mini-list">${cases.slice(0, 15).map(([c]) => precedentItem(c)).join('')}</ul>${cases.length > 15 ? `<div id="ft-cases-rest" hidden><ul class="mini-list">${cases.slice(15).map(([c]) => precedentItem(c)).join('')}</ul></div>${more('ft-cases', cases.length - 15)}` : ''}` : '')
        + (by.length ? `<h2>Cited by</h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">${fmt(by.length)} article${by.length === 1 ? '' : 's'} in this index cite${by.length === 1 ? 's' : ''} this one.</p>${citList(byRows, 'ft-by')}` : '')
        + `<p class="attrib">From the free full texts linked on this site, including footnotes and reference lists.</p>`;
      bindCitMore(el, { 'ft-cited': cited, 'ft-by': byRows });
      if (a.y && !a.rv && !a.cx && by.some(b => b.y >= a.y && !b.rv && !b.cx)) {
        el.insertAdjacentHTML('afterbegin', `<p><a class="link-arrow" href="${hashFor('impact', { view: 'trends', paper: a.id })}">Citations by year →</a></p>`);
      }
      // "Also consider": cases often cited with the ones this article cites (app-research.js)
      if (cases.length && window.LexResearch && LexResearch.alsoForArticle) {
        const d = document.createElement('div'); d.className = 'art-also'; el.appendChild(d);
        LexResearch.alsoForArticle(d, cases.map(([c]) => c.id));
      }
    }).catch(() => {});
  }
  // Citations between articles taken from the reference lists OpenAlex holds (scripts/oa_article_refs.py, data/oa-refs.js:
  // citing article id -> cited article ids). They reach journals with no free full text on the site, which have no
  // footnote links. A link the footnotes already gave (data/ft/) is not listed again.
  let oaCitedBy = null;
  function articleRefLinks(a) {
    const token = routeToken;
    return Promise.all([loadData('oa-refs', 'OA_REFS'), loadFT('art', Math.floor((a.y || 0) / 10) * 10)]).then(async ([O, F]) => {
      const el = document.getElementById('art-oarefs');
      if (token !== routeToken || !el || !O || !O.r) return;
      if (!oaCitedBy) {
        oaCitedBy = new Map();
        for (const [src, dsts] of Object.entries(O.r)) for (const d of dsts) { if (!oaCitedBy.has(d)) oaCitedBy.set(d, []); oaCitedBy.get(d).push(src); }
      }
      const ft = (F && F[a.id]) || {};
      const inFt = new Set([...(ft.a || []).map(x => x[0]), ...(ft.b || [])]);
      const pick = ids => (ids || []).filter(id => !inFt.has(id)).map(id => articleById(id)).filter(b => b && b.id !== a.id);
      const cites = pick(O.r[a.id]).sort((x, y) => (y.c || 0) - (x.c || 0) || (y.y || 0) - (x.y || 0)).map(b => [b, 0]);
      const by = pick(oaCitedBy.get(a.id)).sort((x, y) => (y.y || 0) - (x.y || 0) || (y.c || 0) - (x.c || 0)).map(b => [b, 0]);
      if (!cites.length && !by.length) return;
      await citReady(cites, by);
      if (token !== routeToken) return;
      const also = inFt.size ? ' besides those found in the footnotes' : '';
      el.innerHTML = (cites.length ? `<h2>Cites <small>(from its reference list)</small></h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">${fmt(cites.length)} article${cites.length === 1 ? '' : 's'} in this index${also}.</p>${citList(cites, 'oa-cites')}` : '')
        + (by.length ? `<h2>Cited by <small>(from reference lists)</small></h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">${fmt(by.length)} article${by.length === 1 ? '' : 's'} in this index${also}.</p>${citList(by, 'oa-by')}` : '')
        + `<p class="attrib">From the reference lists that <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a> holds (deposited by publishers and JSTOR)${O.asof ? ', as of ' + esc(O.asof) : ''}, matched to this index by journal, title and year. Many law reviews deposit no reference lists, so these lists are incomplete.</p>`;
      bindCitMore(el, { 'oa-cites': cites, 'oa-by': by });
      el.hidden = false;
    }).catch(() => {});
  }
  const OPINION_KIND = { majority: 'Majority opinion', opinion: 'Opinions (the source does not separate majority and dissent)', concurrence: 'Concurrence', dissent: 'Dissent', separate: 'Separate opinion' };
  const normWords = t => t.toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9 ]+/g, ' ').split(/\s+/).filter(Boolean);
  function articleMentions(a) {
    const token = routeToken;
    const text = [a.t, a.ab || '', (a.kw || []).join('; ')].join(' . ');
    return Promise.all([caseNames(), loadData('case_impact', 'CASE_IMPACT'), loadData('essential', 'ESSENTIAL'), loadXL('art', a.j)]).then(([S, I, E, XA]) => {
      if (token !== routeToken) return;
      caseMap(S);
      const xl = (XA && XA[a.id]) || {};
      const byCite = new Map(S.cases.filter(c => c.cit && !c.sp).map(c => [c.cit, c]));
      const cases = new Map();
      for (const m of text.matchAll(/\b(\d{1,3}) U\.\s?S\. (\d{1,4})\b/g)) { const c = byCite.get(`${m[1]} U.S. ${m[2]}`); if (c) cases.set(c.id, c); }
      citedCases(S, text, null).forEach(c => cases.set(c.id, c));
      // landmark cases are often named by one party alone ("After Dobbs", "post-Bruen")
      if (!landmarkShort) {
        const STOP = new Set('United States State Board City County Department Commission Federal National American New People Bank Company Corporation Ex Parte Re In The Town School Village Trustees Railroad Pennsylvania Virginia California Texas Ohio Florida Georgia Alabama Arizona Kansas Michigan Missouri Nebraska Louisiana Maryland Massachusetts Minnesota Mississippi Montana Nevada Oklahoma Oregon Tennessee Washington Wisconsin Colorado Connecticut Illinois Indiana Iowa Kentucky Carolina Jersey York Hampshire Island Dakota Mexico Arkansas Delaware Hawaii Idaho Maine Utah Vermont Wyoming Alaska Thomas Kennedy Jackson Harlan Marshall Stevens Scalia Roberts Alito Gorsuch Kavanaugh Barrett Sotomayor Kagan Ginsburg Breyer Souter Brennan Rehnquist Burger Warren Black Douglas Frankfurter Holmes Brandeis Taft Story Taney Field Miller Johnson Smith Brown Jones Williams Davis Wilson Allen Martin Moore Hill Lee Young Clark Lewis White Gray Green Hall Wood Ward Ross Morgan'.split(' '));
        const ess = new Set(E);
        const top = S.cases.filter(c => /\sv\.\s/.test(c.n) && (ess.has(c.id) || I.c[c.id])).sort((x, y) => ess.has(y.id) - ess.has(x.id) || (I.c[y.id] || [0, 0, 0])[2] - (I.c[x.id] || [0, 0, 0])[2]).slice(0, ess.size + 200);
        const count = new Map(), pick = new Map();
        for (const c of top) {
          // the petitioner's name, or the respondent's when the petitioner is generic ("New York State Rifle ... v. Bruen")
          const ok = w => w && (w.length >= 4 || w === 'Roe') && !STOP.has(w);
          const [p1, p2] = c.n.replace(/\s*\(\d\)$/, '').split(/\s+v\.\s+/).map(x => (x.replace(/^(?:The|In re|Ex parte)\s+/, '').match(/^([A-Z][a-z’']+)/) || [])[1]);
          const w = ok(p1) ? p1 : ok(p2) && c.n.split(/\s+v\.\s+/)[1].trim().split(/\s+/).length <= 2 ? p2 : null;
          if (!w) continue;
          count.set(w, (count.get(w) || 0) + 1);
          if (!pick.has(w)) pick.set(w, c);
        }
        landmarkShort = [...pick].filter(([w]) => count.get(w) === 1).map(([w, c]) => [new RegExp(String.raw`(?<!Justice |Judge |Professor )\b` + w + String.raw`(?![\w’'-]| v\.)`), c]);
      }
      const authors = (a.a || []).join(' ');
      for (const [rx, c] of landmarkShort) if (!cases.has(c.id) && rx.test(text) && !rx.test(authors)) cases.set(c.id, c);
      if (!artTitleIdx) {
        artTitleIdx = new Map();
        for (const b of articles) {
          const w = normWords(b.t);
          if (w.length < 5 || w.filter(x => !/^(a|an|the|of|and|in|on|to|for|is|as|at|by|or|from|with)$/.test(x)).length < 3) continue;
          const k = w.slice(0, 4).join(' ');
          if (!artTitleIdx.has(k)) artTitleIdx.set(k, []);
          artTitleIdx.get(k).push([w, b]);
        }
      }
      const words = normWords(a.ab || ''), arts = new Map();
      for (let i = 0; i + 4 <= words.length; i++) for (const [w, b] of artTitleIdx.get(words.slice(i, i + 4).join(' ')) || []) if (b.id !== a.id && w.every((x, k) => words[i + k] === x)) arts.set(b.id, b);
      if (XA) { cases.clear(); for (const [cid] of xl.c || []) { const c = caseById.get(cid); if (c) cases.set(c.id, c); } }   // the index (every article was read), strongest first; the regex matching above only when it cannot load
      for (const bid of xl.aa || []) { const b = byId.get(bid); if (b && b.id !== a.id) arts.set(b.id, b); }
      const court = (xl.cb || []).map(([cid, k]) => [caseById.get(cid), k]).filter(([c]) => c);
      const el = document.getElementById('art-mentions');
      if (!el || (!cases.size && !arts.size && !court.length)) return;
      el.hidden = false;
      el.querySelector('.art-mentions-body').innerHTML = (court.length ? `<div class="prec-h">Cited by the Supreme Court</div><ul class="mini-list">${court.map(([c, k]) => `<li><a class="t" href="#/case/${esc(c.id)}">${esc(c.n)}</a><div class="m">${c.cit ? esc(c.cit) + ' · ' : ''}${c.y || ''}${OPINION_KIND[k] ? ' · ' + OPINION_KIND[k] : ''}</div></li>`).join('')}</ul><p class="muted-line" style="font-size:12px;margin:4px 0 10px">Law review citations in the opinions (Caselaw Access Project, to about 2020).</p>` : '')
        + (cases.size ? `<div class="prec-h">Supreme Court cases</div><ul class="mini-list">${[...cases.values()].map(precedentItem).join('')}</ul>` : '')
        + (arts.size ? `<div class="prec-h" style="margin-top:10px">Law review articles</div><ul class="mini-list">${[...arts.values()].map(b => `<li><a class="t" href="${articleHref(b)}">${esc(b.t)}</a><div class="m">${esc(journalById[b.j]?.name || '')}${b.y ? ' · ' + b.y : ''}</div></li>`).join('')}</ul>` : '')
        + (cases.size || arts.size ? `<p class="muted-line" style="font-size:12px;margin:10px 0 0">Found in the ${XA ? 'title, abstract and keywords, strongest first' : 'title and abstract'}.</p>` : '');
    }).catch(() => {});
  }

  function authorPage(key, params) {
    const items = (index().authorIndex.get(decodeURIComponent(key))?.items || []).slice().sort((x, y) => (y.y || 0) - (x.y || 0));
    const page = Math.max(1, +params.get('page') || 1);
    return { items, page, slice: items.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE) };
  }
  function viewAuthor(key, params) {
    const { authorIndex, aliases } = index();
    const entry = authorIndex.get(decodeURIComponent(key));
    if (!entry) {
      /* an old spelling of an author scripts/merge_authors.py folded into one page: send it to the canonical page */
      const to = aliases[decodeURIComponent(key)];
      if (to && authorIndex.has(to)) { location.replace('#/author/' + encodeURIComponent(to) + location.hash.replace(/^[^?]*/, '')); return; }
      return viewNotFound();
    }
    const { items, page, slice } = authorPage(key, params);
    const coauthors = new Map();
    const tcount = {};
    for (const a of items) {
      for (const n of a.a) if (normName(n) !== normName(entry.name)) coauthors.set(normName(n), (coauthors.get(normName(n)) || 0) + 1);
      for (const t of a.tp) tcount[t] = (tcount[t] || 0) + 1;
    }
    const years = items.map(a => a.y).filter(Boolean);
    const jset = [...new Set(items.map(a => a.j))];
    const topT = Object.entries(tcount).sort((x, y) => y[1] - x[1]).slice(0, 5);
    const citeTotal = items.reduce((t, a) => t + (a.rv || a.cx ? 0 : (a.c || 0)), 0);
    app.innerHTML = `<div class="fade-in"><div class="article">
      <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><span>Authors</span></div>
        <div class="panel author-card">
          <div class="author-head"><div class="avatar">${esc(initials(entry.name))}</div>
            <div class="ah-main"><h1 style="margin:0">${esc(entry.name)}</h1>
            <div class="author-aff" id="author-aff"></div>
            <div class="publine" style="margin:4px 0 0">${items.length} article${items.length === 1 ? '' : 's'} in the index${years.length ? ` · ${Math.min(...years)}–${Math.max(...years)}` : ''}${citeTotal ? ` · ${fmt(citeTotal)} citation${citeTotal === 1 ? '' : 's'} to these articles` : ''}</div></div></div>
          ${topT.length ? `<div class="ac-row"><span class="ac-k">Focus areas</span><div class="tags">${topT.map(([t, n]) => `<a class="tag" href="${hashFor('search', { topic: t, q: '"' + entry.name + '"' })}" title="${n} of ${items.length} article${items.length === 1 ? '' : 's'} on the site">${esc(topicById[t]?.name)} · ${n}</a>`).join('')}</div></div>` : ''}
          <div class="ac-row" id="author-oa-topics" hidden></div>
          <div class="ac-row"><a class="link-arrow" href="#/scholarship?f=${encodeURIComponent('s:' + normName(entry.name))}">Scholarship map: who this scholar cites and who cites them →</a></div>
        </div>
        <div id="author-amicus"></div>
        <h2>Articles</h2>
        <div class="cards">${slice.map(a => card(a)).join('')}</div>
        ${pager(items.length, page, 'author')}
      </div>
      <aside>
        <div class="panel"><h4>Published in</h4><ul class="mini-list">${jset.map(j => `<li><a class="t" href="${hashFor('search', { j, q: '"' + entry.name + '"' })}">${esc(journalById[j]?.name)}</a><div class="m">${items.filter(a => a.j === j).length} article(s)</div></li>`).join('')}</ul></div>
        ${coauthors.size ? `<div class="panel"><h4>Co-authors</h4><ul class="mini-list">${[...coauthors.entries()].sort((x, y) => y[1] - x[1]).slice(0, 10).map(([k, n]) => `<li><a class="t" href="#/author/${encodeURIComponent(k)}">${esc(authorIndex.get(k)?.name || k)}</a><div class="m">${n} joint article(s)</div></li>`).join('')}</ul></div>` : ''}
      </aside>
    </div></div>`;
    bindPager(n => { location.hash = '#/author/' + key + '?page=' + n; });
    mountFollow(app.querySelector('.author-card .author-head'), 'a', key, entry.name);
    const token = routeToken;
    loadData('author-info', 'AUTHOR_INFO').then(AI => {
      if (token !== routeToken) return;
      const e = (AI || {})[normName(entry.name)];
      if (!e) return;
      const aff = document.getElementById('author-aff');
      if (aff && e.s) aff.innerHTML = `<span class="aff-name">${esc(e.s)}</span> <span class="aff-src">per <a href="https://openalex.org/${esc(e.o)}" target="_blank" rel="noopener">OpenAlex</a>, ${e.sy}</span>`;
      if (aff && e.o) aff.insertAdjacentHTML('afterend', `<a class="link-arrow" href="${hashFor('impact', { view: 'trends', scholar: e.o })}">Explore scholar citations →</a>`);
      const ot = document.getElementById('author-oa-topics');
      if (ot && e.ot && e.ot.length) { ot.hidden = false; ot.innerHTML = `<span class="ac-k">Topics per OpenAlex</span><div class="tags">${e.ot.map(t => `<span class="tag tag-oa">${esc(t)}</span>`).join('')}</div>`; }
      const am = document.getElementById('author-amicus');
      if (am && e.am && e.am.length) {
        const li = x => `<li><a class="t" href="#/case/${esc(x[0])}">${esc(x[1])}</a><div class="m">OT ${esc(x[2])} · ${x[3] === 'counsel' ? 'counsel of record' : 'named among the amici'}${x[4] ? ' for ' + esc(x[4]) : ''}</div></li>`;
        am.innerHTML = `<h2>Amicus briefs <span class="muted">(${e.am.length})</span></h2><ul class="mini-list author-amici">${e.am.slice(0, 6).map(li).join('')}</ul>${e.am.length > 6 ? `<details class="amici"><summary>${e.am.length - 6} more</summary><ul class="mini-list author-amici">${e.am.slice(6).map(li).join('')}</ul></details>` : ''}<p class="attrib">From the Parties &amp; advocates data on the case pages (counsel of record on amicus briefs, supremecourt.gov dockets, argued and pending cases since the 2004 Term), matched by name where the filer is a law school, clinic, university or group of professors.</p>`;
      }
      const av = document.querySelector('.author-card .avatar');
      if (av && e.p) { av.classList.add('has-photo'); av.innerHTML = `<img src="${esc(e.p[0])}" alt="${esc(entry.name)}" loading="lazy" referrerpolicy="no-referrer">`; }
      if (aff && (e.s || (e.ot && e.ot.length) || e.p)) {
        const src = document.getElementById('author-card-src') || document.createElement('p');
        src.id = 'author-card-src'; src.className = 'attrib';
        src.innerHTML = ((e.s || (e.ot && e.ot.length)) ? 'Affiliation and topics from <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a> (CC0), matched to this author through their articles; they may lag behind a move. Focus areas and counts come from the articles on this site. ' : '')
          + (e.p ? `Photo: ${e.p[2] ? esc(e.p[2]) + ', ' : ''}<a href="${esc(e.p[3])}" target="_blank" rel="noopener">${esc(e.p[1])}</a> via Wikimedia Commons (<a href="https://en.wikipedia.org/wiki/${encodeURIComponent(e.p[4].replace(/ /g, '_'))}" target="_blank" rel="noopener">Wikipedia</a>).` : '');
        (aff || av).closest('.author-card').appendChild(src);
      }
    }).catch(() => {});
  }

  function viewJournals() {
    const spec = journals.filter(j => j.specialist), gen = journals.filter(j => !j.specialist).sort((a, b) => b.count - a.count);
    const jc = j => `<a class="jcard" href="${hashFor('search', { j: j.id })}">
      <div class="abbr">${esc(ABBR[j.id] || '')}${j.specialist ? '<span class="badge">Con law</span>' : ''}</div>
      <h3>${esc(j.name)}</h3>
      <div class="foot"><span>${esc(j.host)}</span><b>${fmt(j.count)}</b></div></a>`;
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/search">Articles</a><span>/</span><span>Journals</span></div>
        <h1>Journal directory</h1><p>${journals.length} law reviews currently indexed. Browse a journal’s constitutional law articles.</p>${articleTabs('journals')}</div>
      <section class="section" style="padding-top:28px">
        <div class="section-head"><div><h2 style="font-size:24px">Specialist constitutional law journals</h2></div></div>
        <div class="jgrid">${spec.map(jc).join('')}</div>
      </section>
      <section class="section" style="padding-top:36px">
        <div class="section-head"><div><h2 style="font-size:24px">General law reviews</h2></div></div>
        <div class="jgrid">${gen.map(jc).join('')}</div>
      </section>
    </div>`;
  }

  function viewSaved(params) {
    if (params?.get('tab') === 'recent' && window.LexResearch) return LexResearch.viewTrail(true);
    if (params && params.get('tab') === 'trail' && window.LexResearch) return LexResearch.viewTrail();
    const tab = params && params.get('tab') === 'read' ? 'read' : 'saved';
    if (params?.get('tab') === 'projects' && window.LexResearch) return LexResearch.viewProjects(params);
    const tabs = window.LexResearch ? LexResearch.trailTabs(tab) : '';
    const head = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>My list</span></div>
        <h1>My list</h1><p>${tab === 'read' ? 'Articles you have marked as read, most recent first.' : 'Your saved articles, searches, projects, casebooks, notes, and reading history.'} Stored privately in this browser only.</p>${tabs}</div>`;
    if (tab === 'read') {
      const items = readList.map(id => articleById(id)).filter(Boolean);
      app.innerHTML = `<div class="fade-in">${head}
        <div class="layout" style="grid-template-columns:1fr"><div>
          ${items.length ? `<div class="toolbar"><div class="count"><b>${items.length}</b> article${items.length === 1 ? '' : 's'} read</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn btn-ghost btn-sm" id="clear-read">Clear read history</button></div></div>
            <div class="cards">${items.map(a => card(a)).join('')}</div>`
          : `<div class="empty"><h3>Nothing marked as read yet</h3><p>Use the check button on any article, or “Mark as read” on its page, to keep track of what you have read. In Articles you can then show only unread ones.</p><p style="margin-top:18px"><a class="btn btn-primary" href="#/search">Browse articles</a></p></div>`}
        </div></div></div>`;
      const c = document.getElementById('clear-read');
      if (c) c.addEventListener('click', () => { if (!confirm('Clear your read history?')) return; readList = []; persistRead(); viewSaved(params); });
      return;
    }
    const items = [...saved].map(id => articleById(id)).filter(Boolean);
    const searches = loadSearches();
    // Live count for the saved filters.
    const ssCount = s => {
      if (/[?&]clause=/.test(s.h) && !window.CLAUSE_ARTS) return '';
      try {
        const n = runSearch(readSearchState(new URLSearchParams(s.h.split('?')[1] || ''))).results.length;
        return `${fmt(n)} article${n === 1 ? '' : 's'}`;
      } catch (e) { return ''; }
    };
    const ssBlock = searches.length ? `<section class="ss-block"><h2>Saved searches</h2><ul class="ss-list">${searches.map((s, i) => {
      const n = ssCount(s);
      return `<li><a href="${esc(s.h)}">${esc(s.t || 'Search')}</a><span class="m">${n ? n + ' · ' : ''}saved ${esc(fmtDate(s.d))}</span><button class="ss-x" data-ssx="${i}" aria-label="Remove this saved search" title="Remove">✕</button></li>`;
    }).join('')}</ul></section>` : '';
    app.innerHTML = `<div class="fade-in">${head}
      <div class="layout" style="grid-template-columns:1fr">
        <div>
          <section class="ss-block research-alerts" id="research-alerts" aria-labelledby="research-alert-heading"></section>
          ${ssBlock}
          ${items.length ? `<div class="toolbar"><div class="count"><b>${items.length}</b> saved article${items.length === 1 ? '' : 's'}</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <button class="btn btn-ghost btn-sm" id="exp-bb">Copy Bluebook list</button>
              <button class="btn btn-ghost btn-sm" id="exp-bib">Download BibTeX</button>
              <button class="btn btn-ghost btn-sm" id="clear-saved">Clear list</button>
            </div></div>
            <div class="cards">${items.map(a => card(a)).join('')}</div>`
          : `<div class="empty"><h3>Your list is empty</h3><p>Use the bookmark button on any article to save it here. You can export the list as Bluebook citations, BibTeX, CSL-JSON, CSV or RIS.</p><p style="margin-top:18px"><a class="btn btn-primary" href="#/search">Browse articles</a></p></div>`}
        </div>
      </div></div>`;
    const alerts = document.getElementById('research-alerts');
    loadResearchAlerts().then(() => {
      if (!alerts.isConnected) return;
      LexAlerts.mount(alerts);
      if (params?.has('alerts')) alerts.querySelector('h2').focus();
    }).catch(() => {
      alerts.textContent = 'Research alerts could not load. Reload to try again.';
    });
    app.querySelectorAll('[data-ssx]').forEach(b => b.addEventListener('click', () => {
      const l = loadSearches(); l.splice(+b.dataset.ssx, 1); storeSearches(l); viewSaved(params);
    }));
    if (!items.length) return;
    const pick = window.LexResearch?.enhanceSaved(items) || (() => items);
    document.getElementById('exp-bb').addEventListener('click', () => navigator.clipboard.writeText(pick().map(plainCite).join('\n\n')).then(() => toast('Citations copied')));
    document.getElementById('exp-bib').addEventListener('click', () => {
      const blob = new Blob([pick().map(bibtex).join('\n\n')], { type: 'application/x-bibtex' });
      const u = URL.createObjectURL(blob); const l = document.createElement('a');
      l.href = u; l.download = 'conlaw-bibliography.bib'; l.click(); URL.revokeObjectURL(u);
    });
    document.getElementById('clear-saved').addEventListener('click', () => {
      if (!confirm('Remove all saved articles from your list?')) return;
      saved = new Set(); persistSaved(); viewSaved(params);
    });
  }

  /* ------------------------------------------------------------ lazy data */
  const loading = {};
  function loadData(name, globalName) {
    if (window[globalName]) return Promise.resolve(window[globalName]);
    if (!loading[name]) loading[name] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = window.lcUrl((name === 'articles' ? bulkUrl('articles/articles') : 'data/' + name) + '.js');
      s.onload = () => res(globalName === 'SCOTUS' ? scdbLinks(window[globalName]) : globalName === 'SCOTUS_LITE' ? liteCases(window[globalName]) : name.startsWith('picks/') ? addPicks(window[globalName]) : window[globalName]); s.onerror = () => { delete loading[name]; rej(new Error(`Couldn't load data/${name}.js`)); };
      document.body.appendChild(s);
    });
    return loading[name];
  }
  // the articles a page names, from data/picks/ (scripts/build_page_picks.py), so the page need not load the article list
  const picked = new Map(), artRec = id => byId.get(id) || picked.get(id);
  function addPicks(P) {
    for (const [id, a] of Object.entries(P.a)) { a.a ||= []; a.tp ||= []; picked.set(id, a); }
    return P;
  }
  // data/scotus-lite.js holds one list per field (scripts/build_case_shards.py); the pages read one record per case
  function liteCases(L) {
    if (L.cases) return L;
    const keys = Object.keys(L.cols);
    L.cases = L.cols.id.map((_, i) => { const c = {}; for (const k of keys) if (L.cols[k][i]) c[k] = L.cols[k][i]; return c; });
    delete L.cols;
    return L;
  }
  // the cases for a page that only names and cites them: the full list if it is here, else the lighter one
  // how a case is cited: the U.S. Reports page when it is known (citUS, scripts/us_cites.py), or both that and the S. Ct. one
  const usCit = c => /^\d+ U\.S\. \d+$/.test(c.citUS || '') ? c.citUS : c.cit || '';
  const bothCits = c => [...new Set([usCit(c), c.cit])].filter(Boolean).join(', ');
  const caseNames = () => window.SCOTUS ? loadData('scotus', 'SCOTUS') : loadData('scotus-lite', 'SCOTUS_LITE');
  /* Cases added from the Supreme Court Database (s: 1, scripts/add_scdb_cases.py) carry only the citation; the
     Library of Congress U.S. Reports PDF (vols. 1-576) and Justia links follow from it, as in build_extras.pl. */
  function scdbLinks(S) {
    for (const c of (S && S.cases) || []) {
      if (c.s !== 1 || !c.cit) continue;
      const m = c.cit.match(/^(\d+) U\.S\. (\d+)$/);
      if (!m) continue;
      const v = +m[1], p = +m[2], k = `usrep${String(v).padStart(3, '0')}${String(p).padStart(3, '0')}`;
      if (v <= 576 && !c.pdf) c.pdf = `https://tile.loc.gov/storage-services/service/ll/usrep/usrep${String(v).padStart(3, '0')}/${k}/${k}.pdf`;
      if (v < 584 && !c.sp) c.ju = `https://supreme.justia.com/cases/federal/us/${v}/${p}/`;   // Justia files newer cases by docket number; sp: the page is another case's there
    }
    return S;
  }
  /* Ratings, vote models and the Statistics tab live in app-stats.js, loaded on first use. */
  let extLoading = null;
  function ext() {
    window.LC_API = window.LC_API || { esc, fmt, hashFor, withData, loadData, scotusTabs };
    if (window.LCX) return Promise.resolve(window.LCX);
    if (!extLoading) extLoading = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = window.lcUrl(`app-stats.js`);
      s.onload = () => res(window.LCX); s.onerror = () => { extLoading = null; rej(new Error("Couldn't load app-stats.js")); };
      document.body.appendChild(s);
    });
    return extLoading;
  }
  let routeToken = 0;
  function withData(specs, fn) {
    const token = routeToken;
    if (!specs.every(([, g]) => window[g])) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all(specs.map(([n, g]) => loadData(n, g)))
      .then(ds => { if (token === routeToken) { fn(...ds); if (pendingScroll != null) { const yy = pendingScroll; pendingScroll = null; requestAnimationFrame(() => window.scrollTo({ top: Math.min(yy, document.documentElement.scrollHeight - innerHeight) })); } } })
      .catch(e => {
        if (token !== routeToken) return;
        app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}. This is usually a temporary network or hosting hiccup.</p><p><button class="btn btn-primary" id="retry-load">Try again</button></p></div>`;
        document.getElementById('retry-load').addEventListener('click', route);
      });
  }
  // Oyez returns HTML; parse it inertly (no scripts, no image loads) and keep only paragraph text
  function htmlParas(html) {
    if (!html) return '';
    const doc = new DOMParser().parseFromString(html, 'text/html');
    const ps = [...doc.querySelectorAll('p')].map(p => p.textContent.trim()).filter(Boolean);
    return (ps.length ? ps : [doc.body.textContent.trim()]).map(t => `<p>${esc(t)}</p>`).join('');
  }
  const fmtDate = iso => iso ? new Date(iso + 'T12:00:00Z').toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : '';
  const fmtTime = s => { s = Math.max(0, Math.floor(s || 0)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
  function topicOptions(selected) {
    return `<option value="">All topics</option>` + parents.map(p => `<optgroup label="${esc(p.name)}"><option value="${p.id}" ${selected === p.id ? 'selected' : ''}>All of ${esc(p.name)}</option>${childrenOf(p.id).map(c => `<option value="${c.id}" ${selected === c.id ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</optgroup>`).join('');
  }
  function topicSet(id) {
    if (!id) return null;
    return new Set(topicById[id]?.parent ? [id] : [id, ...childrenOf(id).map(c => c.id)]);
  }

  /* ------------------------------------------------------------ impact (a view within Articles) */
  // the tab rows of every section come from the site's menu (site-menu.js)
  const menuTabs = (key, active, hrefs) => window.LexMenu ? LexMenu.tabs(key, active, hrefs) : '';
  function articleTabs(active, topic) {
    return menuTabs('search', active, topic ? { all: hashFor('search', { topic }), impact: hashFor('impact', { topic }) } : null);
  }
  function impactPage(params) {
    const topic = params.get('topic') || '', dec = +params.get('dec') || 0, j = params.get('j') || '';
    const page = Math.max(1, +params.get('page') || 1), tset = topicSet(topic);
    const list = index().articles.filter(a => a.c != null && (!dec || Math.floor((a.y || 0) / 10) * 10 === dec) && (!j || a.j === j) && (!tset || a.tp.some(t => tset.has(t))))
      .sort((x, y) => y.c - x.c);
    return { topic, dec, j, page, list, slice: list.slice((page - 1) * 25, page * 25) };
  }
  function viewImpact(params) {
    if (params.get('view') === 'trends') {
      app.innerHTML = `<div class="fade-in"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/search">Articles</a><span>/</span><span>Citation trends</span></div>
        <h1>Citation trends</h1><p>See which articles are gaining citations, follow an article's citations year by year, and find which scholars cite each other.</p>
        ${articleTabs('trends')}</div><div id="scholar-trends" class="wrap" aria-live="polite">Loading citation trends…</div></div>`;
      const el = document.getElementById('scholar-trends');
      Promise.all([loadData('scholar-trends', 'SCHOLAR_TRENDS'), loadScriptOnce('app-scholar-trends.js')]).then(([data]) => {
        if (el.isConnected) window.LexScholarTrends(el, data, params, { esc, fmt, hashFor, articleHref, authorHref, byId: haveRefs ? byId : index().byId, normName, pager, bindPager });
        el.insertAdjacentHTML('beforeend', '<p class="attrib">Counted from the footnotes of the free full texts linked on this site; each citing article counts once. Coverage varies by journal and year. Book reviews are left out.</p>');
      }).catch(() => { el.textContent = 'Citation trends could not load. Refresh the page to try again.'; });
      return;
    }
    const { topic, dec, j, page, list, slice } = impactPage(params), { articles, byDecade } = index();
    const max = list[0]?.c || 1;
    const authorTotals = new Map();
    for (const a of list) for (const n of a.a) { const k = normName(n); const e = authorTotals.get(k) || { name: n, c: 0, n: 0 }; e.c += a.c; e.n++; authorTotals.set(k, e); }
    const topAuthors = [...authorTotals.values()].sort((x, y) => y.c - x.c).slice(0, 12);
    const decades = Object.keys(byDecade).map(Number).filter(d => d >= 1900).sort((a, b) => b - a);
    const go = patch => { location.hash = hashFor('impact', Object.assign({ topic, dec, j }, { page: 1 }, patch)); };
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/search">Articles</a><span>/</span><span>Most influential</span></div>
        <h1>Most influential articles</h1>
        <p>Articles ranked by how often they are cited. The percentile badge compares each article with others from the same decade, so older work doesn't automatically dominate. Book reviews are excluded; for books, see the <a href="${hashFor('books', { sort: 'cited' })}" style="color:var(--accent)">Books</a>. <span style="display:block;margin-top:6px;font-size:13px;color:var(--ink-3)">Citation counts: <a href="https://openalex.org" target="_blank" rel="noopener" style="color:var(--accent)">OpenAlex</a>.</span></p>${articleTabs('impact')}</div>
      <div class="layout">
        <aside class="sidebar">
          <div class="side-block"><h2>Topic</h2><select class="select" id="imp-topic">${topicOptions(topic)}</select></div>
          <div class="side-block"><h2>Decade</h2><div class="suggest" style="margin:0"><button class="chip ${!dec ? 'on' : ''}" data-dec="0">All time</button>${decades.map(d => `<button class="chip ${dec === d ? 'on' : ''}" data-dec="${d}">${d}s</button>`).join('')}</div></div>
          <div class="side-block"><h2>Journal</h2><select class="select" id="imp-j"><option value="">All journals</option>${journals.filter(x => articles.some(a => a.j === x.id && a.c != null)).map(x => `<option value="${x.id}" ${j === x.id ? 'selected' : ''}>${esc(x.name)}</option>`).join('')}</select></div>
          <div class="side-block"><h2>Most cited authors</h2><ul class="mini-list">${topAuthors.map(x => `<li><a class="t" href="${authorHref(x.name)}">${esc(x.name)}</a><div class="m">${fmt(x.c)} citations · ${x.n} article${x.n === 1 ? '' : 's'}</div></li>`).join('') || '<li class="m">No data</li>'}</ul></div>
        </aside>
        <div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> ranked articles</div></div>
          ${slice.length ? `<ol class="rank">${slice.map((a, i) => `<li>
            <span class="rank-n">${(page - 1) * 25 + i + 1}</span>
            <div class="rank-body">
              <a class="rank-t" href="${articleHref(a)}">${esc(a.t)}</a>
              <div class="rank-m">${a.a.length ? a.a.slice(0, 3).map(n => `<a href="${authorHref(n)}">${esc(n)}</a>`).join(', ') + (a.a.length > 3 ? ' et al.' : '') + ' · ' : ''}${esc(journalById[a.j]?.name)}${a.y ? ' · ' + a.y : ''}</div>
              <div class="rank-bar"><i style="width:${Math.max(1, 100 * a.c / max)}%"></i></div>
            </div>
            <div class="rank-c"><b>${fmt(a.c)}</b><span>${impactLabel(a) || (a._pct != null ? a._pct + 'th pct' : '')}</span></div>
          </li>`).join('')}</ol>` : '<div class="empty"><h3>No ranked articles</h3><p>Try a different filter.</p></div>'}
          ${pager(list.length, page, 'impact', 25)}
        </div>
      </div></div>`;
    document.getElementById('imp-topic').addEventListener('change', e => go({ topic: e.target.value }));
    document.getElementById('imp-j').addEventListener('change', e => go({ j: e.target.value }));
    app.querySelectorAll('[data-dec]').forEach(b => b.addEventListener('click', () => go({ dec: +b.dataset.dec })));
    bindPager(n => { location.hash = hashFor('impact', { topic, dec, j, page: n }); });
    preloadCards(list.slice(page * 25, (page + 1) * 25));
  }

  /* ------------------------------------------------------------ supreme court */
  const ERAS = [
    { id: 'roberts', name: 'Roberts Court', from: 2005, to: 9999 },
    { id: 'rehnquist', name: 'Rehnquist Court', from: 1986, to: 2005 },
    { id: 'burger', name: 'Burger Court', from: 1969, to: 1986 },
    { id: 'warren', name: 'Warren Court', from: 1953, to: 1969 },
    { id: 'hughes', name: 'Hughes, Stone & Vinson Courts', from: 1930, to: 1953 },
    { id: 'fuller', name: 'Fuller, White & Taft Courts', from: 1888, to: 1930 },
    { id: 'taney', name: 'Taney, Chase & Waite Courts', from: 1836, to: 1888 },
    { id: 'marshall', name: 'Jay through Marshall Courts', from: 0, to: 1836 },
    { id: 'early', name: 'Before 1953', from: 0, to: 1953, hide: true }   // kept for older links
  ];
  /* caseById: every case by id, from the list the page has (the full scotus.js, or scotus-lite.js on a case page opened
     first); built again when a page brings a different list. */
  let caseById = null, caseByIdOf = null;
  function caseMap(S) {
    if (!caseById || caseByIdOf !== S.cases) { caseById = new Map(S.cases.map(c => [c.id, c])); caseByIdOf = S.cases; }
    return caseById;
  }
  /* Several decisions can begin on one page of the U.S. Reports (sp: 1 marks the ones a bare citation does not mean).
     mainCites sends an opinion's citation links to the decision the citation means. */
  let byPage = null, byPageOf = null;
  function casesAt(cases, c) {
    if (byPageOf !== cases) { byPage = new Map(); byPageOf = cases; for (const x of cases) { const k = usCit(x); if (k && !k.includes('_')) byPage.has(k) ? byPage.get(k).push(x) : byPage.set(k, [x]); } }
    return byPage.get(usCit(c)) || [];
  }
  window.lcMainCites = (d, cases, byId) => {
    for (const o of d.ops) for (const p of o.p) for (const x of p[4] || []) {
      const k = x[2] === 'c' && byId(x[3]);
      if (k && k.sp) x[3] = (casesAt(cases, k).find(y => !y.sp) || k).id;
    }
  };
  // the Cases list with the shorter rulings mixed in by date (off unless the reader ticks the box; app-rulings.js)
  let shortList = null;
  const withShort = S => shortList ? Promise.resolve(shortList) : loadScriptOnce('app-rulings.js').then(() => window.LexRulings.load()).then(R => {
    const L = R.map(r => ({ id: 'r/' + r[0], n: r[2], cit: r[3], dec: r[4], y: +r[4].slice(0, 4), d: r[5], q: [r[7], ...r[6]].join(' '), ru: r }));
    return (shortList = { ...S, cases: [...S.cases, ...L].sort((a, b) => (b.dec || String(b.y)).localeCompare(a.dec || String(a.y))) });
  }).catch(() => S);
  function viewScotus(params) {
    const full = () => withData([['scotus', 'SCOTUS'], ['case_impact', 'CASE_IMPACT']], (S, I) => Promise.all([loadData('case-tags', 'CASE_TAGS').catch(() => ({})), params.get('short') === '1' ? withShort(S) : S]).then(([CT, S2]) => renderScotus(S2, params, I, CT)));
    // the plain list opens from its first page (data/scotus-first.js, scripts/build_browse.py); the whole list follows for filters and paging
    if (window.SCOTUS || [...params].some(([k, v]) => v && !(k === 'page' && v === '1'))) return full();
    const token = routeToken;
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('scotus-first', 'SCOTUS_FIRST').then(F => {
      if (token !== routeToken) return;
      renderScotus({ cases: F.cases }, params, { c: F.imp }, {}, F);
      const net = navigator.connection || {};      // on a slow or metered line the whole list waits until a filter or page needs it
      if (net.saveData || /2g|3g/.test(net.effectiveType || '')) return;
      for (const [n, g] of [['scotus', 'SCOTUS'], ['case_impact', 'CASE_IMPACT'], ['case-tags', 'CASE_TAGS']]) loadData(n, g).catch(() => {});
    }).catch(() => { if (token === routeToken) full(); });
  }
  function renderScotus(S, params, I, CT, first) {   // first: totals for the whole list when S holds only its first page
    CT = CT || {};
    const st = { q: params.get('q') || '', tag: params.get('tag') || '', sub: params.get('sub') || '', era: params.get('era') || '', audio: params.get('audio') === '1', con: params.get('con') === '1', short: params.get('short') === '1', sort: params.get('sort') || 'newest', page: Math.max(1, +params.get('page') || 1) };
    const pq = parseQuery(st.q);
    const era = ERAS.find(e => e.id === st.era);
    const filt = (skipTag) => S.cases.filter(c => {
      if (era && !(c.y >= era.from && c.y < era.to)) return false;
      if (st.audio && !hasArgAudio(c)) return false;
      if (st.con && !c.con) return false;
      if (!skipTag && st.tag && !(c.tg || []).includes(st.tag)) return false;
      if (!skipTag && st.sub && !(CT[c.id] || []).some(x => x[0] === st.sub)) return false;
      if (pq.terms.length || pq.phrases.length) {
        const hay = (c.n + ' ' + (c.q || '') + ' ' + (c.ds || '') + ' ' + (c.h || '') + ' ' + (c.d || '') + ' ' + bothCits(c)).toLowerCase();
        if (!pq.terms.every(t => hay.includes(t)) || !pq.phrases.every(p => hay.includes(p))) return false;
      }
      return true;
    });
    const list = filt(false);
    const imp = id => (I && I.c[id]) || null;
    if (st.sort === 'oldest') list.reverse();
    else if (st.sort === 'cited') list.sort((a, b) => ((imp(b.id) || [0, 0, -1])[2] - (imp(a.id) || [0, 0, -1])[2]) || ((imp(b.id) || [0])[0] - (imp(a.id) || [0])[0]));
    const tagCounts = {}; for (const c of filt(true)) for (const t of c.tg || []) tagCounts[t] = (tagCounts[t] || 0) + 1;
    const subCounts = {}; for (const c of filt(true)) for (const x of CT[c.id] || []) subCounts[x[0]] = (subCounts[x[0]] || 0) + 1;
    if (first) { Object.assign(tagCounts, first.tags); Object.assign(subCounts, first.subs); }
    const total = first ? first.n : list.length;
    const page = Math.min(st.page, Math.max(1, Math.ceil(total / PAGE_SIZE)));
    const slice = list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    const go = patch => { const s = Object.assign({}, st, { page: 1 }, patch); location.hash = hashFor('scotus', { q: s.q, tag: s.tag, sub: s.sub, era: s.era, audio: s.audio ? 1 : '', con: s.con ? 1 : '', short: s.short ? 1 : '', sort: s.sort !== 'newest' ? s.sort : '', page: s.page > 1 ? s.page : '', v: s.v }); };
    const tagName = t => topicById[t]?.name || t;
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Supreme Court</span></div>
        <h1>Supreme Court decisions</h1>
        <p>${fmt(first ? first.n : S.cases.filter(c => !c.ru).length)} decisions since ${stat('firstYear', 1791)}. Search, filter and sort them, then open a case for its summary, opinion, argument audio and the cases it relies on. <span style="display:block;margin-top:6px;font-size:13px;color:var(--ink-3)">Sources: <a href="https://www.oyez.org" target="_blank" rel="noopener" style="color:var(--accent)">Oyez</a>, the <a href="http://scdb.wustl.edu/" target="_blank" rel="noopener" style="color:var(--accent)">Supreme Court Database</a>, supremecourt.gov and the Library of Congress. AI-written case briefs are labeled.</span></p>${scotusTabs('decided')}${st.sub ? `<div data-also="tag:${esc(st.sub)}"></div>` : ''}</div>
      <div class="layout">
        <aside class="sidebar" id="sidebar">
          <div class="side-block"><h2>Search cases</h2><form id="sc-form"><input class="input" id="sc-q" type="search" value="${esc(st.q)}" placeholder="Case name, issue, docket…"></form></div>
          <div class="side-block"><h2>Show</h2>
            <label class="check"><input type="checkbox" id="sc-audio" ${st.audio ? 'checked' : ''}> Argued cases (audio)</label>
            <label class="check"><input type="checkbox" id="sc-con" ${st.con ? 'checked' : ''}> Constitutional questions</label>
            <label class="check" title="Summary rulings, opinions in chambers and dissents from denials"><input type="checkbox" id="sc-short" ${st.short ? 'checked' : ''}> Include <a href="#/rulings">shorter rulings</a></label>
          </div>
          <div class="side-block"><h2>Court</h2><ul class="tree">
            <li><a href="#" data-era="" class="${!st.era ? 'on' : ''}"><span>All eras</span></a></li>
            ${ERAS.filter(e => !e.hide).map(e => `<li><a href="#" data-era="${e.id}" class="${st.era === e.id ? 'on' : ''}"><span>${e.name}</span><span class="n">${e.to === 9999 ? e.from + '–' : e.from ? e.from + '–' + e.to : ''}</span></a></li>`).join('')}
          </ul></div>
          <div class="side-block"><h2>Area</h2><ul class="tree">
            <li><a href="#" data-tag="" class="${!st.tag ? 'on' : ''}"><span>All areas</span></a></li>
            ${Object.entries(tagCounts).sort((a, b) => b[1] - a[1]).map(([t, n]) => `<li><a href="#" data-tag="${t}" class="${st.tag === t ? 'on' : ''}"><span>${esc(tagName(t))}</span><span class="n">${fmt(n)}</span></a></li>`).join('')}
          </ul></div>
          ${Object.keys(subCounts).length ? `<div class="side-block"><h2>Subject <small title="AI-assigned from each case’s summary; may contain errors. Covers cases with multiple confirmed subjects.">(AI-tagged)</small></h2><ul class="tree">
            <li><a href="#" data-sub="" class="${!st.sub ? 'on' : ''}"><span>All subjects</span></a></li>
            ${Object.entries(subCounts).sort((a, b) => b[1] - a[1]).map(([t, n]) => `<li><a href="#" data-sub="${esc(t)}" class="${st.sub === t ? 'on' : ''}"><span>${esc(t)}</span><span class="n">${fmt(n)}</span></a></li>`).join('')}
          </ul></div>` : ''}
        </aside>
        <div>
          <div class="toolbar"><div class="count"><button class="btn btn-ghost btn-sm filter-toggle" id="filter-toggle">Filters</button> <span id="sc-count"><b>${fmt(total)}</b> case${total === 1 ? '' : 's'}${st.short ? ' and rulings' : ''}</span></div>
            <div class="sc-tools"><div class="seg" role="group" aria-label="Sort">
              <button data-sort="newest" class="${st.sort === 'newest' ? 'on' : ''}">Newest</button>
              <button data-sort="oldest" class="${st.sort === 'oldest' ? 'on' : ''}">Oldest</button>
              <button data-sort="cited" class="${st.sort === 'cited' ? 'on' : ''}" title="Cited most often by later Supreme Court opinions">Most cited</button>
            </div></div></div>
          ${st.sort === 'cited' ? '<p class="muted-line" style="margin:-4px 0 12px">Ranked by how many later Supreme Court opinions cite each case (Caselaw Access Project, Harvard Law School Library; its data runs to about 2020). Decisions since October 2019 are counted from <a href="https://www.courtlistener.com/" target="_blank" rel="noopener" style="color:var(--accent)">CourtListener</a> (Free Law Project).</p>' : ''}
          ${slice.length ? `<div class="cards">${slice.map(c => caseCard(c, imp(c.id))).join('')}</div>` : '<div class="empty"><h3>No cases found</h3><p>Try fewer keywords or another era.</p></div>'}
          ${pager(total, page, 'scotus')}
        </div>
      </div></div>`;
    document.getElementById('sc-form').addEventListener('submit', e => { e.preventDefault(); go({ q: document.getElementById('sc-q').value.trim() }); });
    document.getElementById('sc-audio').addEventListener('change', e => go({ audio: e.target.checked }));
    document.getElementById('sc-short').addEventListener('change', e => go({ short: e.target.checked }));
    document.getElementById('sc-con').addEventListener('change', e => go({ con: e.target.checked }));
    app.querySelectorAll('[data-era]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); go({ era: a.dataset.era }); }));
    app.querySelectorAll('[data-tag]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); go({ tag: a.dataset.tag }); }));
    app.querySelectorAll('[data-sub]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); go({ sub: a.dataset.sub }); }));
    document.getElementById('filter-toggle').addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
    app.querySelectorAll('[data-sort]').forEach(b => b.addEventListener('click', () => go({ sort: b.dataset.sort })));
    bindPager(n => go({ page: n }));
  }
  const topPct = m => { const v = Math.max(.01, (1 - m[1]) * 100); return v < 0.1 ? v.toFixed(2) : v.toFixed(1); };
  const impactTitle = m => m[3] ? `Cited in ${fmt(m[2])} later Supreme Court opinion${m[2] === 1 ? '' : 's'} (CourtListener citation data; decided after the Caselaw Access Project's data ends, so no PageRank)` : `Cited in ${fmt(m[2])} later Supreme Court opinion${m[2] === 1 ? '' : 's'}; citation PageRank in the top ${topPct(m)}% of American cases (Caselaw Access Project)`;
  function caseCard(c, m) {
    if (c.ru) return window.LexRulings.card(c.ru);
    const summary = c.ds || c.h || c.q || '';
    return `<article class="card case-card">${window.LexCasebooks ? LexCasebooks.quickBtn(c) : ''}
      <div class="card-meta">${usCit(c) ? `<span class="jn">${esc(usCit(c))}</span>` : ''}${c.dec ? `<span>Decided ${esc(fmtDate(c.dec))}</span>` : `<span>Term ${esc(c.t)}</span>`}${c.d ? `<span>No. ${esc(c.d)}</span>` : ''}${m ? `<span class="cites" title="${esc(impactTitle(m))}">${citeIcon}${fmt(m[2])}</span>` : ''}</div>
      <h3><a href="#/case/${esc(c.id)}">${esc(c.n)}</a></h3>
      ${summary ? `<p class="abs">${esc(summary)}</p>` : ''}
      <div class="tags">${hasArgAudio(c) ? '<span class="tag tag-audio">▶ Argument audio</span>' : ''}${c.pdf ? '<span class="tag">Opinion PDF</span>' : ''}${c.tr ? '<span class="tag">Transcript PDF</span>' : ''}${(c.tg || []).slice(0, 3).map(t => `<a class="tag" href="${hashFor('scotus', { tag: t })}">${esc(topicById[t]?.name || t)}</a>`).join('')}</div>
    </article>`;
  }
  /* ---- current docket */
  /* The tabs on the Cases pages; the circuit pages live in app-circuits.js, the state ones in app-state-courts.js */
  function courtSwitch(active) {   // circuits | splits | compare | watchlist | states | district
    return menuTabs('scotus', active);
  }
  function scotusTabs(active) {
    return menuTabs('scotus', active);
  }
  // Acts of Congress stay hidden until their data is on the statutes mirror (build_acts.py --upload and
  // build_state_acts.py --upload, on the PC); then set this to false. Always on in a local preview.
  window.LEX_ACTS_OFF = false;
  function codeTabs() {
    return menuTabs('code', window.LexMenu?.pageAt('code', window.lcRoute())?.[0]);
  }
  function cornerTabs(active) {
    return menuTabs('corner', active);
  }
  const todayIso = () => new Date().toISOString().slice(0, 10);
  function docketStatus(e) {
    if (e.argued) return { k: 'argued', label: `Argued ${fmtDate(e.argued)} · awaiting decision` };
    if (e.sched) return { k: 'scheduled', label: `Argument scheduled ${fmtDate(e.sched)}` };
    if (e.granted) return { k: 'granted', label: `Granted ${fmtDate(e.granted)} · argument not yet scheduled` };
    return { k: 'pending', label: 'Pending' };
  }
  const BRIEF_LABEL = { petitioner: "Petitioner's merits brief", respondent: "Respondent's merits brief", 'united-states': 'Brief of the United States', reply: 'Reply brief', appendix: 'Joint appendix', petition: 'Petition for certiorari', opposition: 'Brief in opposition' };
  function viewDocket(params) { withData([['docket', 'DOCKET']], K => renderDocket(K, params)); }
  function renderDocket(K, params) {
    const f = params.get('f') || '';
    const today = todayIso();
    const isUp = e => !e.argued && e.sched && e.sched >= today;
    const filters = [['', 'All pending', () => true], ['argued', 'Argued, awaiting decision', e => !!e.argued], ['upcoming', 'Upcoming arguments', isUp], ['granted', 'Granted, not yet scheduled', e => !e.argued && !e.sched]];
    const [, , pred] = filters.find(x => x[0] === f) || filters[0];
    const list = K.cases.filter(pred);
    const byDk = new Map(K.cases.map(e => [e.d, e]));
    const nextDay = K.sittings.flatMap(s => s.days).map(d => d.date).filter(d => d >= today).sort()[0];
    const dayFmt = iso => { const d = new Date(iso + 'T12:00:00Z'); return { wd: d.toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' }), md: d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }) }; };
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Current docket</span></div>
        <h1>The current docket</h1>
        <p>October Term ${K.term}: ${K.cases.length} cases awaiting decision, with the questions presented, the briefs, and argument audio and transcripts once a case has been argued. Updated ${esc(fmtDate(K.updated))}.</p>${scotusTabs('docket')}</div>
      <section class="section" style="padding-top:26px">
        <div class="section-head" style="flex-wrap:wrap"><div><h2 style="font-size:26px">Argument calendar</h2><p>The Court's published sittings for the Term. ${nextDay ? `Next argument day: <b>${esc(fmtDate(nextDay))}</b>.` : ''}</p></div>${K.cases.some(isUp) ? '<button type="button" class="btn btn-ghost btn-sm" style="white-space:nowrap" id="cal-ics" title="Downloads a file your calendar app can open, with a day for each case still to be argued">Add to my calendar</button>' : ''}</div>
        <div class="cal">${K.sittings.map(s => `<div class="cal-sitting">
          <div class="cal-h">${esc(s.label)} sitting</div>
          <div class="cal-days">${s.days.map(d => { const df = dayFmt(d.date); const cls = d.date < today ? 'past' : d.date === nextDay ? 'next' : ''; return `<div class="cal-day ${cls}">
            <div class="cal-date"><span>${df.wd}</span><b>${df.md}</b>${cls === 'next' ? '<em>Next</em>' : ''}</div>
            <ul>${d.cases.map(dk => { const e = byDk.get(dk); return `<li>${e ? `<a href="#/case/${esc(e.id)}">${esc(e.n)}</a><span>No. ${esc(dk)}</span>` : `<span>No. ${esc(dk)}</span>`}</li>`; }).join('')}</ul>
          </div>`; }).join('')}</div>
        </div>`).join('') || '<div class="empty"><h3>No calendar published yet</h3></div>'}</div>
      </section>
      <section class="section" style="padding-top:30px" id="oa-assignments"></section>
      <section class="section" style="padding-top:36px">
        <div class="section-head"><div><h2 style="font-size:26px">Cases</h2></div></div>
        <div class="suggest" style="margin:0 0 18px">${filters.map(([k, label, p]) => `<a class="chip ${f === k ? 'on' : ''}" href="${hashFor('docket', { f: k })}">${label} · ${K.cases.filter(p).length}</a>`).join('')}</div>
        <div class="cards">${list.map(e => { const st = docketStatus(e); const merits = e.briefs.filter(b => ['petitioner', 'respondent', 'united-states', 'reply'].includes(b.k)).length; return `<article class="card case-card">${window.LexCasebooks ? LexCasebooks.quickBtn(e) : ''}
          <div class="card-meta"><span class="status status-${st.k}">${esc(st.label)}</span><span>No. ${esc(e.d)}</span>${e.lower ? `<span>${esc(e.lower)}</span>` : ''}</div>
          <h3><a href="#/case/${esc(e.id)}">${esc(e.n)}</a></h3>
          ${e.q || e.ds ? `<p class="abs">${esc(e.q || e.ds)}</p>` : ''}
          <div class="tags">${e.argued ? '<span class="tag tag-audio">▶ Argument audio</span>' : ''}${e.qp ? '<span class="tag">Questions presented</span>' : ''}${merits ? `<span class="tag">${merits} merits brief${merits === 1 ? '' : 's'}</span>` : ''}${e.amici.length ? `<span class="tag">${e.amici.length} amicus brief${e.amici.length === 1 ? '' : 's'}</span>` : ''}</div>
        </article>`; }).join('') || '<div class="empty"><h3>No cases in this group</h3></div>'}</div>
      </section>
    </div>`;
    mountOpinionAssignments(document.getElementById('oa-assignments'), K, today);
    const ics = document.getElementById('cal-ics');
    if (ics) ics.addEventListener('click', () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([argumentCalendar(K.cases.filter(isUp), K.updated)], { type: 'text/calendar' }));
      a.download = `supreme-court-arguments-${K.term}.ics`;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    });
  }
  /* The argument days still to come as an iCalendar file (RFC 5545): one all-day entry a case. */
  function argumentCalendar(cases, updated) {
    const text = s => String(s).replace(/\\/g, '\\\\').replace(/([,;])/g, '\\$1').replace(/\n/g, '\\n');
    const fold = line => { const out = []; let cur = '', size = 0; for (const ch of line) { const b = new TextEncoder().encode(ch).length; if (size + b > 74) { out.push(cur); cur = ' '; size = 1; } cur += ch; size += b; } out.push(cur); return out.join('\r\n'); };
    const day = d => d.replace(/-/g, ''), after = d => day(new Date(Date.parse(d + 'T12:00:00Z') + 864e5).toISOString().slice(0, 10));
    const stamp = day(updated || todayIso()) + 'T000000Z';
    const events = cases.map(e => ['BEGIN:VEVENT', `UID:argument-${e.d}@lexconstitutio.com`, `DTSTAMP:${stamp}`, `DTSTART;VALUE=DATE:${day(e.sched)}`, `DTEND;VALUE=DATE:${after(e.sched)}`,
      `SUMMARY:${text(`Supreme Court argument: ${e.n} (No. ${e.d})`)}`, `DESCRIPTION:${text(`The Court may change argument dates. https://lexconstitutio.com/#/case/${e.id}`)}`, 'TRANSP:TRANSPARENT', 'END:VEVENT']);
    return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Lex Constitutio//Arguments//EN', 'CALSCALE:GREGORIAN', ...events.flat(), 'END:VCALENDAR', ''].map(fold).join('\r\n');
  }
  function mountOpinionAssignments(el, K, today) {
    if (!el || !K || !K.sittings || !K.sittings.length) return;
    el.innerHTML = `<div class="section-head"><div><h2 style="font-size:26px">Who may be writing each opinion</h2><p>Per-sitting tally of decided majority authors and justices with no majority opinion from that sitting yet.</p></div></div><div class="loading" role="status"><span class="spinner"></span> Checking decided cases and votes…</div>`;
    loadData('term-opinions', 'TERM_OPINIONS').then(({ S, V, J }) => {   // scripts/build_page_picks.py
      if (!el.isConnected) return;
      const byDkPending = new Map((K.cases || []).map(e => [e.d, e]));
      const byDkDecided = new Map((S.cases || []).filter(c => String(c.t) === String(K.term) && c.d).map(c => [c.d, c]));
      const bench = (J.justices || []).filter(x => (x.roles || []).some(r => !r.end));
      const authorOf = c => {
        const vr = V && V.c && V.c[c.id];
        if (!vr || !vr[2]) return null;
        const maj = vr[2].find(([, role]) => role === 1);
        if (!maj || !V.j || !V.j[maj[0]]) return null;
        const [name, slug] = V.j[maj[0]];
        return { name, slug, last: name.split(' ').pop(), vote: (vr[0] || vr[1]) ? `${vr[0]}–${vr[1]}` : '' };
      };
      const cards = K.sittings.map(s => {
        const rows = [];
        s.days.forEach(d => d.cases.forEach(dk => {
          const dec = byDkDecided.get(dk), pend = byDkPending.get(dk);
          const au = dec ? authorOf(dec) : null;
          rows.push({ dk, date: d.date, dec, pend, au, argued: !!dec || !!(pend && pend.argued) || d.date <= today });
        }));
        const started = rows.some(r => r.argued);
        const decidedRows = rows.filter(r => r.dec);
        const authorCounts = new Map();
        decidedRows.forEach(r => { if (r.au) authorCounts.set(r.au.slug, { ...r.au, n: ((authorCounts.get(r.au.slug) || {}).n || 0) + 1 }); });
        const pendingCount = rows.filter(r => !r.dec).length;
        const authorsList = [...authorCounts.values()].sort((a, b) => b.n - a.n || a.last.localeCompare(b.last));
        const noMaj = started ? bench.filter(j => !authorCounts.has(j.id)) : [];
        const badge = !started ? 'Upcoming' : `${rows.length} case${rows.length === 1 ? '' : 's'} · ${decidedRows.length} decided · ${pendingCount} awaiting`;
        return `<div class="panel" style="margin:0 0 16px">
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:10px">
            <h3 style="margin:0">${esc(s.label)} sitting</h3>
            <span style="font-size:13px;color:var(--ink-3)">${esc(badge)}</span>
          </div>
          ${started ? `<div style="display:grid;gap:8px;margin-bottom:12px">
            <div><div style="font-size:12px;color:var(--ink-3);text-transform:uppercase;letter-spacing:.04em;margin-bottom:4px">Majority authors so far</div>
              <div style="display:flex;flex-wrap:wrap;gap:6px">${authorsList.length ? authorsList.map(a => `<a class="chip on" href="#/justice/${encodeURIComponent(a.slug)}" style="white-space:normal">${esc(a.last)} · ${a.n}</a>`).join('') : '<span style="font-size:13px;color:var(--ink-3)">None decided yet</span>'}</div></div>
            <div><div style="font-size:12px;color:var(--ink-3);text-transform:uppercase;letter-spacing:.04em;margin-bottom:4px">No majority opinion from this sitting yet <span style="text-transform:none;letter-spacing:0">(inference)</span></div>
              <div style="display:flex;flex-wrap:wrap;gap:6px">${noMaj.length ? noMaj.map(j => `<a class="chip" href="#/justice/${encodeURIComponent(j.id)}" style="white-space:normal">${esc(j.last || j.name)}</a>`).join('') : '<span style="font-size:13px;color:var(--ink-3)">All sitting justices have written a majority opinion</span>'}</div></div>
          </div>` : ''}
          <div class="st-scroll"><table class="st-table">
            <thead><tr><th style="text-align:left">Case</th><th>Argued</th><th style="text-align:left">Status / Majority author</th></tr></thead>
            <tbody>${rows.map(r => {
              const nm = (r.dec && r.dec.n) || (r.pend && r.pend.n) || `No. ${r.dk}`;
              const href = r.dec ? `#/case/${esc(r.dec.id)}` : (r.pend ? `#/case/${esc(r.pend.id)}` : '');
              const st = r.dec
                ? `Decided ${esc(fmtDate(r.dec.dec))}${r.au ? ` · <a href="#/justice/${encodeURIComponent(r.au.slug)}">${esc(r.au.name)}</a>${r.au.vote ? ` (${esc(r.au.vote)})` : ''}` : ' · per curiam / author not listed'}`
                : (r.argued ? 'Awaiting opinion' : 'Scheduled');
              return `<tr>
                <td style="text-align:left;min-width:180px">${href ? `<a href="${href}"><i>${esc(nm)}</i></a>` : esc(nm)} <span style="font-size:12px;color:var(--ink-3)">No. ${esc(r.dk)}</span></td>
                <td style="white-space:nowrap">${esc(fmtDate(r.date))}</td>
                <td style="text-align:left">${st}</td>
              </tr>`;
            }).join('')}</tbody>
          </table></div>
        </div>`;
      }).join('');
      el.innerHTML = `<div class="section-head"><div><h2 style="font-size:26px">Who may be writing each opinion</h2><p>Per-sitting tally of decided majority opinions and active justices without one yet.</p></div></div>
        <p style="display:block;color:var(--ink-3);font-size:13px;margin:-4px 0 14px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;background:var(--surface-2, var(--bg-2, transparent))"><strong>Inference from usual practice:</strong> The Court does not announce opinion assignments before a decision issues. In most sittings, the Chief Justice (or senior justice in the majority) assigns roughly one majority opinion to each justice before assigning a second, so justices listed as having no majority opinion yet are candidates to be writing one of the sitting’s remaining cases. Recusals, reassignments, per curiam decisions, and uneven sitting sizes mean this is an informal guide, not an official record or prediction.</p>
        ${cards}`;
    }).catch(() => {
      if (el.isConnected) el.innerHTML = `<div class="empty"><h3>Opinion assignments unavailable</h3><p>Could not load decided cases and votes right now.</p></div>`;
    });
  }

  /* ---- precedents: cases named in the Oyez summary, Oyez's related cases, and textual similarity */
  let simIndex = null;
  const SIM_STOP = new Set('whether under does that this with from have which court state states united federal case cases their there were been when what into than only also more such other made because after before against would could should them they same within upon held holds holding question questions decided decide district appeals circuit petitioner respondent petitioners respondents government statute section claim claims rule ruled reversed affirmed lower federal'.split(' '));
  const simTokens = c => new Set(((c.q || '') + ' ' + (c.ds || '') + ' ' + (c.h || '')).toLowerCase().match(/[a-z][a-z-]{3,}/g)?.filter(w => !SIM_STOP.has(w)) || []);
  function similarCases(S, c, n = 6) {
    if (!simIndex || simIndex.of !== S.cases) {
      const docs = S.cases.map(simTokens), df = new Map();
      docs.forEach(s => s.forEach(w => df.set(w, (df.get(w) || 0) + 1)));
      simIndex = { docs, df, N: docs.length, of: S.cases };
    }
    const toks = simTokens(c), tg = new Set(c.tg || guessTags((c.q || '') + ' ' + (c.ds || '')));
    if (!toks.size) return [];
    const { docs, df, N } = simIndex;
    const scored = [];
    S.cases.forEach((x, i) => {
      if (x.id === c.id || !x.dec) return;
      let s = 0; for (const w of docs[i]) if (toks.has(w)) s += Math.log(N / (df.get(w) + 1));
      if (!s) return;
      s = s / Math.sqrt(docs[i].size + 8);
      const shared = (x.tg || []).filter(t => tg.has(t)).length;
      s += 0.6 * shared;
      if (tg.size && x.tg && x.tg.length && !shared) s *= 0.5;   // different area of law
      if (x.con) s += 0.3;
      scored.push([s, x]);
    });
    return scored.sort((a, b) => b[0] - a[0]).slice(0, n).map(x => x[1]);
  }
  // same area tags as the build step (TAGS in scripts/scotus_daily.py, scripts/build_extras.pl), for cases not yet decided
  const CASE_TAGS = [
    ['speech', /first amendment|free speech|freedom of speech|freedom of the press|expressive|\bspeech/i], ['religion', /establishment clause|free exercise|religio/i],
    ['guns', /second amendment|firearm|bear arms|\bguns?\b/i], ['equality', /equal protection|discriminat|\brac(?:es?|ial\w*)\b|segregat|affirmative action|sex-based|gender/i],
    ['dueprocess', /due process|privacy(?![\w ]{0,25}\bact\b)|abortion|marriage|liberty interest|parental/i], ['crimpro', /fourth amendment|fifth amendment|sixth amendment|eighth amendment|\bsearch|seizure|miranda|counsel|\bjury\b|cruel and unusual|death penalty|self-incrimination|confrontation|double jeopardy/i],
    ['federalism', /tenth amendment|sovereign immunity|eleventh amendment|commerce clause|preempt|federalism|state sovereignty/i], ['seppowers', /separation of powers|appointments clause|removal|executive power|president|nondelegation|delegat|congress(?:ional)? power/i],
    ['admin', /\bagency|administrative|chevron|environmental protection agency|federal communications commission|regulation/i], ['article3', /\bstanding\b|article iii|jurisdiction|\bmoot|justiciab/i], ['voting', /voting|election|ballot|redistricting|gerrymander|apportion|campaign/i],
    ['takings', /\btakings?\b|just compensation|eminent domain/i], ['citizenship', /immigra|citizenship|deport|\balien|asylum|tribal|\bindian/i], ['security', /war powers|military|detain|guantanamo|national security/i]];
  const CASE_REMOVAL = /\bremov\w* (?:the |a |an |this |his |her |their )?(?:case|action|suit|claims?|lawsuit|proceeding)s?\b|\bremov\w* (?:it )?(?:to|from) (?:federal|state) court|federal[- ]officer removal|removal statute|notice of removal|28 U\.? ?S\.? ?C\.? §+ ?14(?:41|42|43|45|47|53)/gi;
  const guessTags = text => { const t = text.replace(CASE_REMOVAL, ' '); return CASE_TAGS.filter(([, rx]) => rx.test(t)).map(([t]) => t); };
  let caseByShort = null, caseByShortOf = null;
  function citedCases(S, text, selfId) {
    if (!caseByShort || caseByShortOf !== S.cases) {
      caseByShort = new Map(); caseByShortOf = S.cases;
      for (const x of S.cases) {
        const m = x.n.match(/^(?:The )?([A-Z][\w'.&-]*)[^v]*? v\. (?:The )?([A-Z][\w'.&-]*)/);
        if (!m) continue;
        const k = (m[1] + '|' + m[2]).toLowerCase();
        const prev = caseByShort.get(k);
        if (!prev || (!prev.con && x.con) || (!prev.dec && x.dec)) caseByShort.set(k, x);
      }
    }
    const out = new Map();
    for (const m of text.matchAll(/(?:^|[^A-Za-z])([A-Z][\w'.&-]*)(?: [A-Z][\w'.&-]*){0,4} v\. (?:The )?([A-Z][\w'.&-]*)/g)) {
      const x = caseByShort.get((m[1] + '|' + m[2]).toLowerCase());
      if (x && x.id !== selfId) out.set(x.id, x);
    }
    return [...out.values()];
  }
  function precedentItem(x) {
    return `<li><a class="t" href="#/case/${esc(x.id)}">${esc(x.n)}</a><div class="m">${usCit(x) ? esc(usCit(x)) + ' · ' : ''}${x.y || x.t || ''}</div></li>`;
  }

  function viewCase(id, params, fullList) {
    if (!window.SCOTUS && !fullList) return viewCaseLite(id, params);
    const full = window.SCOTUS && window.DOCKET && window.CASE_IMPACT;
    withData([window.SCOTUS ? ['scotus', 'SCOTUS'] : ['scotus-lite', 'SCOTUS_LITE'], ['docket', 'DOCKET'], ['case_impact', 'CASE_IMPACT']], (S, K, I) => {
      // the Authorities index is optional: the case page renders without it
      const tk = routeToken;
      Promise.all([loadData('auth-index', 'AUTH_INDEX').catch(() => null), loadData('parties-index', 'PARTIES_INDEX').catch(() => null), loadData('op-index', 'OPINION_INDEX').catch(() => null)])
        .then(([AI]) => { if (tk === routeToken) renderCase(S, id, K, I, AI, params); });
    });
    if (!full) casePreview(id, params);
  }
  /* A case page opened before anything loaded the full case list: it draws from data/scotus-lite.js (every case's name,
     citation, dates and areas, about half the size of scotus.js; scripts/build_case_shards.py) and the case's own
     small file, which holds the rest of this case's record and its impact. The full list is fetched only if the page
     needs it (related decisions for a case the citation graph has none for), or by the next page that uses it. */
  function viewCaseLite(id, params) {
    const tk = routeToken, k = caseShard(id);
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    casePreview(id, params);
    const opt = (n, g) => loadData(n, g).catch(() => null);
    Promise.all([loadData('scotus-lite', 'SCOTUS_LITE'), loadData('docket', 'DOCKET'), opt('case/' + k, 'CASE_S_' + k),
      opt('auth-index', 'AUTH_INDEX'), opt('parties-index', 'PARTIES_INDEX'), opt('op-index', 'OPINION_INDEX')])
      .then(([L, K, D, AI]) => {
        if (tk !== routeToken) return;
        if (window.SCOTUS) return viewCase(id, params);   // another page brought the full list meanwhile
        L.lite = true;
        const rec = D && D[id];
        if (rec) {
          const x = caseMap(L).get(id);
          if (x && !x.full) { const { m, ...r } = rec; Object.assign(x, r, { full: true }); if (x.s === 1 && !x.pdf) scdbLinks({ cases: [x] }); }
        }
        const I = window.CASE_IMPACT || { c: rec && rec.m ? { [id]: rec.m } : {} };
        renderCase(L, id, K, I, AI, params);
      })
      .catch(() => {   // no small files: the usual way, with the full list
        if (tk === routeToken) viewCase(id, params, true);
      });
  }
  /* Fast first view of a case page. The full page waits for data/scotus.js (1.4 MB gzipped, some 14 s on a slow phone
     connection); a small file, data/case/<xx>.js (scripts/build_case_shards.py), holds what the header, the Overview and
     the Details box show, so that part is drawn at once. renderCase replaces it when the case list arrives and adds the
     tabs, Precedents, citing decisions and lists. The file is picked by the FNV-1a hash of the case id, as in the build
     script and the preload in index.html. Cases only on the current docket have no entry and keep the spinner. */
  const caseShard = id => { let h = 0x811c9dc5; for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0'); };
  /* One case's row of a site-wide file (votes, case-tags, sc-lower, issues, syllabi) in the shape of that file, from the
     case's own small file data/casex/<xx>.js (scripts/build_case_extras.py). The whole file is used when it is already
     loaded or when the small one can't be. */
  const CASE_PARTS = { votes: ['VOTES', 'v'], 'case-tags': ['CASE_TAGS', 't'], 'sc-lower': ['SC_LOWER', 'w'], issues: ['ISSUES', 'i'], syllabi: ['', 's'], notes: ['', 'n'], defined: ['', 'd'] };
  function casePart(name, id) {
    const [global, key] = CASE_PARTS[name], k = caseShard(id);
    if (global && window[global]) return loadData(name, global);
    return Promise.all([loadData('casex/' + k, 'CASEX_' + k), loadData('casex/t', 'CASEX_T')]).then(([X, T]) => {
      const row = X[id] && X[id][key], rows = row === undefined ? {} : { [id]: row };
      return T[name] ? { ...T[name], c: rows } : rows;
    }).catch(e => { if (!global) throw e; return loadData(name, global); });
  }
  /* The names, cites and dates of a few cases, {cases: [...]} like caseNames(), from their own small files: a page that names a
     handful of cases doesn't need the 600 KB list. The whole list serves when it is loaded already or the cases are many. With full, also each case's holding, summary and opinion link, which
     only the full case list has besides these files. */
  function casesOf(ids, full) {
    ids = [...new Set(ids)].filter(Boolean);
    const S = window.SCOTUS || !full && window.SCOTUS_LITE, ks = [...new Set(ids.map(caseShard))], whole = full ? () => loadData('scotus', 'SCOTUS') : caseNames;
    if (S || ks.length > (full ? 90 : 40)) return whole();
    return Promise.all(ks.map(k => loadData('case/' + k, 'CASE_S_' + k))).then(() => ({
      cases: ids.map(id => { const c = window['CASE_S_' + caseShard(id)][id]; return c && { id, ...c }; }).filter(Boolean) })).catch(whole);
  }
  /* Courts of appeals decisions citing a Supreme Court case, newest first: [["ca6-2026", id], ...] (scripts/build_circuit_sc.py) */
  function circuitCites(id) {
    const k = caseShard(id);
    return loadData('circuit-sc/' + k, 'CSC_' + k).then(X => !X[id] ? [] : X[id].split(';').flatMap(g => { const [c, ids] = g.split(':'); return ids.split(',').map(i => [c, i]); }));
  }
  function casePreview(id, params) {
    const tk = routeToken, k = caseShard(id);
    loadData('case/' + k, 'CASE_S_' + k).then(D => {
      const c0 = D && D[id];
      // stop if the reader moved on, the full page is already drawn, or the case is still pending (its page needs the docket)
      if (!c0 || !c0.dec || tk !== routeToken || document.getElementById('case-article')) return;
      const c = Object.assign({ id }, c0);
      if (c.s === 1) scdbLinks({ cases: [c] });
      const tab = (params && params.get('tab')) || '', m = c.m;
      const era = c.y ? (ERAS.find(e => c.y >= e.from && c.y < e.to) || {}).id : '';
      app.innerHTML = `<div class="fade-in"><div class="article${tab ? ' article-wide' : ''}" id="case-preview" aria-busy="true">
      <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a>${c.y ? `<span>/</span><a href="${hashFor('scotus', { era })}">${c.y}</a>` : ''}</div>
        <h1>${esc(c.n)}</h1>
        <div class="publine">${bothCits(c) ? esc(bothCits(c)) + ' · ' : ''}Decided ${esc(fmtDate(c.dec))}${c.d && c.d !== 'None' ? ' · No. ' + esc(c.d) : ''}</div>
        <div class="case-acts"></div>
        <div class="subtabs case-tabs"><a class="on" aria-current="page">${tab ? 'Loading' : 'Overview'}</a><span class="muted-line" style="font-size:13px;padding:6px 10px"><span class="spinner sm"></span> Loading the rest of the case page…</span></div>
        ${tab ? '' : `${c.ds ? `<div class="abstract plain">${esc(c.ds)}</div>` : ''}
        <div class="actions">
          ${c.pdf ? `<a class="btn btn-primary" href="${esc(c.pdf)}" target="_blank" rel="noopener">Opinion PDF ↗</a>` : ''}
          ${c.tr ? `<a class="btn btn-ghost" href="${esc(c.tr)}" target="_blank" rel="noopener">Transcript at supremecourt.gov ↗</a>` : ''}
          ${c.ju ? `<a class="btn btn-ghost" href="${esc(c.ju)}" target="_blank" rel="noopener">Full text on Justia ↗</a>` : ''}
          ${c.s === 1 ? '' : `<a class="btn btn-ghost" href="https://www.oyez.org/cases/${esc(c.id)}" target="_blank" rel="noopener">Oyez ↗</a>`}
        </div>
        ${c.h ? `<h2>Holding <small>(supremecourt.gov)</small></h2><div class="callout">${esc(c.h)}</div>` : ''}`}
      </div>
      <aside${tab ? ' hidden' : ''}>
        <div class="panel"><h4>Details</h4><dl class="kv">
          ${c.cit ? `<dt>Citation</dt><dd>${esc(bothCits(c))}</dd>` : ''}
          <dt>Term</dt><dd>${esc(c.t)}</dd>
          ${c.d ? `<dt>Docket</dt><dd>${esc(c.d)}</dd>` : ''}
          <dt>Decided</dt><dd>${esc(fmtDate(c.dec))}</dd>
          ${m ? `<dt>Impact</dt><dd title="${esc(impactTitle(m))}"><b>${fmt(m[2])}</b> later Supreme Court citations${m[3] ? '<span class="muted-line" style="font-size:12px">From CourtListener (Free Law Project)</span>' : `<div class="impact-meter"><i style="width:${Math.max(4, Math.round(m[1] * 100))}%"></i></div><span class="muted-line" style="font-size:12px">Top ${topPct(m)}% of American cases by citation PageRank</span>`}</dd>` : ''}
          <dt>Areas</dt><dd>${(c.tg || []).map(t => `<a class="tag" href="${hashFor('scotus', { tag: t })}">${esc(topicById[t]?.name || t)}</a>`).join(' ') || '—'}</dd>
        </dl></div>
      </aside>
    </div></div>`;
    }).catch(() => {});   // no small file: the spinner stays until the full page is drawn
  }
  /* Authorities tab data: one file per docket (scripts/build_authorities.py) */
  const authLoading = {};
  function loadAuth(dk) {
    window.AUTH = window.AUTH || {};
    if (window.AUTH[dk]) return Promise.resolve(window.AUTH[dk]);
    if (!authLoading[dk]) authLoading[dk] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = window.lcUrl(bulkUrl('auth/' + encodeURIComponent(dk)) + '.js');
      s.onload = () => window.AUTH[dk] ? res(window.AUTH[dk]) : rej(new Error('No authorities data'));
      s.onerror = () => { delete authLoading[dk]; rej(new Error(`Couldn't load the authorities for No. ${dk}`)); };
      document.body.appendChild(s);
    });
    return authLoading[dk];
  }
  const BRIEF_SHORT = { petitioner: 'Pet.', respondent: 'Resp.', reply: 'Reply', 'united-states': 'U.S.' };
  const briefName = b => ({ petitioner: "Petitioner's brief", respondent: "Respondent's brief", reply: 'Reply brief', 'united-states': 'Brief of the United States' }[b.k] || 'Brief');
  function briefTiles(briefs) {
    return `<div class="briefs">${briefs.map(b => `<a class="brief" href="${esc(b.url)}" target="_blank" rel="noopener"><b>${esc(BRIEF_LABEL[b.k] || briefName(b))}</b><span>${esc(b.label)}</span><em>${b.date ? esc(fmtDate(b.date)) + ' · ' : ''}${esc(b.fmt || 'PDF')} ↗</em></a>`).join('')}</div>`;
  }
  // where a case's briefs come from: the Supreme Court docket (e-filed, from about 2017) and/or the Solicitor General's archive
  const briefSource = A => {
    const src = A.src || ['docket'];
    const parts = [];
    if (src.includes('docket')) parts.push(`the <a href="https://www.supremecourt.gov/docket/docketfiles/html/public/${esc(A.d)}.html" target="_blank" rel="noopener" style="color:var(--accent)">Supreme Court docket for No. ${esc(A.d)}</a>`);
    if (src.includes('osg')) parts.push(`the <a href="https://www.justice.gov/osg/supreme-court-briefs" target="_blank" rel="noopener" style="color:var(--accent)">Office of the Solicitor General’s brief archive</a>, which holds only the federal government’s briefs, those before about 2004 as OCR text of the printed brief`);
    return parts.join(' and ');
  };
  /* AI-generated case briefs (scripts/build_ai_briefs.py) for cases with no Oyez summary: the one place the site shows
     generated text, always under an unmistakable notice; quotations in them were checked against the opinion. */
  /* The reporter's headnotes from the U.S. Reports (Caselaw Access Project scan), for cases with no Oyez summary. */
  // a syllabus states the facts, then "Held:" and the holding: shown as two parts under their own headings
  const syllabusHtml = t => {
    const para = x => x.split('\n').filter(p => p.trim()).map(p => `<p>${esc(p)}</p>`).join('');
    const m = /\n\W{0,2}Held\b(?=[ :,.;-])/.exec(t);
    if (!m || m.index < 60 || t.length - m.index < 40) return para(t);
    return `<h3>Facts and proceedings</h3>${para(t.slice(0, m.index))}<h3>Holding</h3>${para(t.slice(m.index))}`;
  };
  function headnotes(el, c) {
    const slot = document.createElement('div');
    el.appendChild(slot);
    const y = String(c.y || ''), tk = routeToken;
    // data/headnotes (build_headnotes.py) and data/summaries (case_summaries.py, holes the first left) share the format
    const year = (ixName, ixVar, dir) => loadData(ixName, ixVar).catch(() => []).then(ix => (ix || []).includes(y) ? loadScriptOnce(`data/${dir}/${y}.js`).catch(() => {}) : null);
    Promise.all([year('headnotes-index', 'HEADNOTES_INDEX', 'headnotes'), year('summaries-index', 'SUMMARIES_INDEX', 'summaries')]).then(() => (window.HEADNOTES || {})[c.id]).then(h => {
      if (!h || tk !== routeToken || !slot.isConnected) return;
      if (h.src === 'wiki') {
        slot.innerHTML = `<section class="headnotes" aria-label="Summary from Wikipedia"><h2>Summary <small>from Wikipedia</small></h2>
          <div class="prose-sm">${h.h.split('\n').map(p => `<p>${esc(p)}</p>`).join('')}</div>
          <p class="attrib">The opening of the Wikipedia article “<a href="${esc(h.url)}" target="_blank" rel="noopener">${esc(h.t)}</a>”${h.rev ? ` (<a href="https://en.wikipedia.org/w/index.php?oldid=${esc(h.rev)}" target="_blank" rel="noopener">revision ${esc(h.rev)}</a>)` : ''}, by its contributors, under <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>. Not an official summary: check it against the opinion.</p></section>`;
        return;
      }
      if (h.src === 'gpo') {
        slot.innerHTML = `<section class="headnotes" aria-label="Syllabus"><h2>Syllabus <small>from the United States Reports</small></h2>
          <div class="prose-sm">${syllabusHtml(h.h)}</div>
          <p class="attrib">The syllabus prepared by the Reporter of Decisions and printed with the opinion${h.cite ? ' at ' + esc(h.cite) : ''} (public domain; it is not part of the Court's opinion), from the <a href="${esc(h.url || 'https://www.govinfo.gov/app/collection/usreports')}" target="_blank" rel="noopener">U.S. Reports on GovInfo</a> (U.S. Government Publishing Office).</p></section>`;
        return;
      }
      if (h.src === 'cl') {
        const K = { syllabus: ['Syllabus', 'the syllabus printed with the opinion'], headnotes: ['Headnotes', 'the headnotes printed with the opinion'], summary: ['Summary', 'the case summary'], order: ['Order', 'the whole text of this short order or per curiam'], opening: ['Opening of the opinion', 'the opening of the Court’s opinion (no syllabus or headnote is available)'] }[h.kind] || ['Summary', 'the case text'];
        slot.innerHTML = `<section class="headnotes" aria-label="${esc(K[0])}"><h2>${esc(K[0])} <small>from CourtListener</small></h2>
          <div class="prose-sm">${h.h.split('\n').map(p => `<p>${esc(p)}</p>`).join('')}</div>
          <p class="attrib">${K[1][0].toUpperCase() + K[1].slice(1)}${h.cite ? ' at ' + esc(h.cite) : ''}, from <a href="${esc(h.url || 'https://www.courtlistener.com/')}" target="_blank" rel="noopener">CourtListener</a> (Free Law Project; court opinions are public domain and CourtListener's data is free of known copyright restrictions).${h.kind === 'opening' ? ' Not a summary: read the full opinion.' : ''}</p></section>`;
        return;
      }
      if (h.src === 'order') {
        slot.innerHTML = `<section class="headnotes" aria-label="Text of the order"><h2>Order <small>full text, from the United States Reports</small></h2>
          <div class="prose-sm"><p>${esc(h.h)}</p></div>
          <p class="attrib">The whole text of this short order or per curiam${h.cite ? ' at ' + esc(h.cite) : ''} (public domain; no syllabus was printed), from the <a href="https://case.law/" target="_blank" rel="noopener">Caselaw Access Project</a> (Harvard Law School Library). Read from page scans by OCR, so it may contain scanning errors.</p></section>`;
        return;
      }
      const syl = h.src === 'loc';
      slot.innerHTML = `<section class="headnotes" aria-label="${syl ? 'Syllabus' : "Reporter's headnotes"}"><h2>${syl ? 'Syllabus' : 'Headnotes'} <small>from the United States Reports</small></h2>
        <div class="prose-sm">${syllabusHtml(h.h)}</div>
        ${syl ? `<p class="attrib">The syllabus prepared by the Reporter of Decisions and printed with the opinion${h.cite ? ' at ' + esc(h.cite) : ''} (public domain; it is not part of the Court's opinion), read by OCR from the <a href="${esc(c.pdf || 'https://www.loc.gov/collections/united-states-reports/')}" target="_blank" rel="noopener">Library of Congress scan</a>, so it may contain scanning errors.</p>` : `<p class="attrib">The reporter's headnotes and statement of the case printed with the opinion${h.cite ? ' at ' + esc(h.cite) : ''} (public domain), from the <a href="https://case.law/" target="_blank" rel="noopener">Caselaw Access Project</a> (Harvard Law School Library). The text was read from page scans by OCR and may contain scanning errors.</p>`}</section>`;
    }).catch(() => {});
  }
  /* The official U.S. Reports syllabus beside an Oyez summary (scripts/syllabi_both.py), as a
     collapsed block under the Oyez text, each labelled with its source. */
  function syllabusBeside(el, c) {
    const tk = routeToken;
    casePart('syllabi', c.id).then(S => S[c.id]).then(h => {
      if (!h || tk !== routeToken || !el.isConnected) return;
      const d = document.createElement('details');
      d.className = 'headnotes syl-beside';
      d.innerHTML = `<summary><b>Official syllabus</b> <small>from the United States Reports</small></summary>
        <div class="prose-sm">${syllabusHtml(h.h)}</div>
        <p class="attrib">The syllabus prepared by the Reporter of Decisions and printed with the opinion${h.cite ? ' at ' + esc(h.cite) : ''} (public domain; it is not part of the Court's opinion), read by OCR from the <a href="${esc(c.pdf || 'https://www.loc.gov/collections/united-states-reports/')}" target="_blank" rel="noopener">Library of Congress scan</a>, so it may contain scanning errors. The summary above is Oyez's.</p>`;
      const at = el.querySelector(':scope > .attrib');
      at ? at.before(d) : el.appendChild(d);
    }).catch(() => {});
  }
  /* "In the Court's words" (data/passages/<shard>.js, scripts/build_case_passages.py): the question, an express holding, the
     judgment and the separate opinions as sentences copied from the opinion, each with its page. */
  function courtWords(el, c) {
    const slot = document.createElement('div'), tk = routeToken;
    el.appendChild(slot);
    loadScriptOnce(`data/passages/${caseShard(c.id)}.js`).catch(() => {}).then(() => {
      const b = (window.CASE_PASSAGES || {})[c.id];
      if (!b || tk !== routeToken || !slot.isConnected) return;
      const linked = !!(window.LC_OPINION && window.LC_OPINION.has(c.id));
      const pg = r => !r[3] ? '' : linked ? ` <a class="cw-pg" href="#/case/${esc(c.id)}?tab=opinion&pg=${r[3]}">p. ${r[3]}</a>` : ` <span class="cw-pg">p. ${r[3]}</span>`;
      const quote = r => `<blockquote class="cw-q">${esc(r[0])}${pg(r)}</blockquote>`;
      const part = (h, rows) => rows && rows.length ? `<h3>${h}</h3>${rows.map(quote).join('')}` : '';
      const KIND = { concurrence: 'Concurrence', dissent: 'Dissent', part: 'Concurring and dissenting in part' };
      const who = a => a.replace(/^\W+/, '').replace(/\bMe\. (?=Justice)/, 'Mr. ');
      const sep = (b.s || []).map(([a, k, rows]) => `<li><b>${esc(who(a) || 'A justice')}</b>${/dissent|concur/i.test(a) || !KIND[k] ? '' : ` <span class="cw-kind">${KIND[k]}</span>`}${rows.map(quote).join('')}</li>`).join('');
      slot.innerHTML = `<section class="court-words" aria-label="In the Court’s words"><h2>In the Court’s words <small>quoted from the opinion</small></h2>
        <div class="prose-sm">${part('The question', b.q)}${part('The holding', b.h)}${part('The judgment', (b.j || []).filter((r, i) => !i || !/^It is so ordered/.test(r[0])))}${sep ? `<h3>Separate opinions</h3><ul class="cw-sep">${sep}</ul>` : ''}</div>
        <p class="attrib">Sentences copied word for word from the opinion and chosen automatically; read them in context before relying on them. Text: Caselaw Access Project and supremecourt.gov (public domain).</p></section>`;
    });
  }
  function aiBrief(el, c) {
    const dec = String(Math.floor((c.y || 0) / 10) * 10);
    const tk = routeToken;
    loadData('aibriefs-index', 'AIBRIEFS_INDEX').catch(() => []).then(ix => {
      if (!(ix || []).includes(dec)) return null;
      return loadScriptOnce(`data/aibriefs/${dec}.js`).then(() => (window.AIBRIEFS || {})[c.id]);
    }).then(b => {
      if (!b || tk !== routeToken || !el.isConnected) return;
      const sec = (h, t) => t ? `<h3>${h}</h3><p>${esc(t)}</p>` : '';
      el.insertAdjacentHTML('beforeend', `<section class="ai-brief" aria-label="AI-generated case brief">
        <div class="ai-warn" role="note"><b>AI-generated</b><span>This brief was generated by AI from the Court's opinion, not by Oyez or a legal editor. It may contain errors or omissions: rely on the <a href="${esc(b.src || c.pdf || '#')}" target="_blank" rel="noopener">opinion itself</a>. Quoted words are verified against the opinion text.${b.rv ? ` A second AI model checked it against the opinion on ${esc(b.rv)} and corrected the errors it found.` : ''}</span></div>
        <h2>Case brief <small>(AI-generated)</small>${window.LexFocus ? LexFocus.button() : ''}</h2>
        <div class="prose-sm">${sec('Facts', b.facts)}${sec('Procedural history', b.procedure)}${sec('Question', b.question)}${sec('Holding', b.holding)}${sec('Reasoning', b.reasoning)}${sec('Separate opinions', b.separate)}${sec('Disposition', b.disposition)}</div>
        <p class="attrib">Generated ${esc(b.date || '')} from the opinion PDF. AI-generated content; not legal advice.</p></section>`);
      const sec2 = el.querySelector('.ai-brief:last-of-type'), back = location.hash;
      if (window.LexFocus && sec2) LexFocus.attach(sec2.querySelector('.lf-btn'), { target: sec2, doc: 'case:' + c.id, chLabel: c.n, title: c.n, cite: [c.n, c.cit].filter(Boolean).join(', '), href: () => back });
    }).catch(() => {});
  }
  /* "In the media": podcast and video episodes about the case (starting where the episode turns to it), other videos
     that name it, and newspaper pages printed after the decision (Chronicling America, public domain). */
  function renderMedia(el, M, c) {
    M = M || {};
    M.videos = M.videos || []; M.print = M.print || [];
    const clock = s => { s = Math.floor(s); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
    const ICON_BY_TAG = { speech: 'free-speech', religion: 'religion', guns: 'second-amendment', equality: 'equal-protection', dueprocess: 'due-process', crimpro: 'fourth-amendment', federalism: 'federalism', seppowers: 'separation-of-powers', admin: 'administrative-state', voting: 'voting', security: 'executive-power' };
    const iconKey = ICON_BY_TAG[(c.tg || [])[0]] || 'judicial-review';
    // embedded YouTube videos get the site's thumbnail tile; everything else, podcast audio included, is a compact
    // link to the episode's own page (nothing is played on this site that the publisher has not offered for embedding)
    const embedded = v => !!(v.id && v.embed);
    const tile = v => {
      const meta = [v.date ? fmtDate(v.date) : '', v.start ? `starts at ${clock(v.start)}` : ''].filter(Boolean).join(' · ');
      const thumb = videoThumb({ t: v.t, ch: v.ch, len: v.sec ? clock(v.sec) : '' }, iconKey);
      return `<div class="md-v"><button class="vtile" data-video="${esc(v.id)}" data-title="${esc(v.t)}" data-ch="${esc(v.ch)}" data-start="${v.start || 0}">${thumb}<span class="vm">${esc(meta)}</span></button>${v.topic ? `<p class="md-topic">Chapter: ${esc(v.topic)}</p>` : ''}</div>`;
    };
    const SHOW_HOME = { 'Advisory Opinions': 'https://thedispatch.com/podcast/advisoryopinions/', 'We the People': 'https://constitutioncenter.org/news-debate/podcasts',
      'More Perfect': 'https://www.wnycstudios.org/podcasts/radiolabmoreperfect', '5-4': 'https://www.fivefourpod.com/', 'Strict Scrutiny': 'https://crooked.com/podcast-series/strict-scrutiny/',
      'Divided Argument': 'https://www.dividedargument.com/' };
    const linkOf = v => v.id ? `https://www.youtube.com/watch?v=${encodeURIComponent(v.id)}${v.start ? '&t=' + v.start + 's' : ''}`
      : /^https?:\/\//.test(v.link || '') ? v.link : SHOW_HOME[v.ch] || '';
    const where = v => v.id ? 'YouTube' : /^https?:\/\//.test(v.link || '') ? v.link.replace(/^https?:\/\/(www\.)?/, '').split('/')[0] : SHOW_HOME[v.ch] ? 'the show’s site' : '';
    const row = v => { const L = linkOf(v); return `<li>${L ? `<a href="${esc(L)}" target="_blank" rel="noopener"><b>${esc(v.t)}</b></a>` : `<b>${esc(v.t)}</b>`}
      <span class="md-lm">${esc(v.ch)}${v.date ? ' · ' + esc(fmtDate(v.date)) : ''}${v.start ? ' · discussion starts at ' + clock(v.start) : ''}${v.sec ? ' · ' + clock(v.sec) : ''}${L ? ` · <a href="${esc(L)}" target="_blank" rel="noopener">${esc(where(v))} ↗</a>` : ''}</span>
      ${v.topic ? `<span class="md-topic">${esc(v.topic)}</span>` : ''}</li>`; };
    const isShow = v => v.kind === 'pod' || /Advisory Opinions|SCOTUSblog|Strict Scrutiny|Divided Argument/.test(v.ch || '');
    const shows = M.videos.filter(isShow), others = M.videos.filter(v => !isShow(v));
    const block = (list, h, note) => {
      const em = list.filter(embedded), ln = list.filter(v => !embedded(v)).sort((x, y) => (y.date || '').localeCompare(x.date || ''));
      return list.length ? `<h2>${h}</h2>${em.length ? `<div class="vgrid md-grid">${em.map(tile).join('')}</div>` : ''}${ln.length ? `<ul class="md-links">${ln.map(row).join('')}</ul>` : ''}${note ? `<p class="attrib">${note}</p>` : ''}` : '';
    };
    // reference pages built from the case's citation (Justia, Cornell LII, Oyez, CourtListener, the U.S. Reports at the
    // Library of Congress), plus the Wikipedia article and SCOTUSblog case file when the build found them
    const um = (c.cit || '').match(/^(\d+) U\.S\. (\d+)$/), sct = (c.cit || '').match(/^(\d+) S\. Ct\. (\d+)$/);
    const refs = [];
    if (M.sb) refs.push([M.sb, 'SCOTUSblog case file']);
    if (c.ju) refs.push([c.ju, 'Justia']);
    // LII keys recent cases by docket (its pages by citation stop around 541 U.S., 2004) and older ones by citation
    // (its docket pages before about 2000 are empty)
    const lDk = c.d && /^\d{2}-\d+$/.test(c.d.trim()) ? c.d.trim() : '', lYr = +String(c.y || c.t || c.date || '').slice(0, 4);
    const lii = lDk && (lYr >= 2000 || !um) ? lDk : um ? `${um[1]}/${um[2]}` : '';
    if (lii) refs.push([`https://www.law.cornell.edu/supremecourt/text/${lii}`, 'Cornell LII']);
    if (c.s !== 1 && !c.pending) refs.push([`https://www.oyez.org/cases/${c.id}`, 'Oyez']);
    if (um) refs.push([`https://www.courtlistener.com/c/U.S./${um[1]}/${um[2]}/`, 'CourtListener']);
    else if (sct) refs.push([`https://www.courtlistener.com/c/S.%20Ct./${sct[1]}/${sct[2]}/`, 'CourtListener']);
    if (c.pdf && /loc\.gov/.test(c.pdf)) refs.push([c.pdf, 'U.S. Reports (Library of Congress)']);
    if (M.wiki) refs.push([M.wiki, 'Wikipedia']);
    el.innerHTML = `<section class="md">
      ${block(shows, 'Podcasts and shows', '')}
      ${block(others, 'Videos', 'Videos whose titles name this case: embedded through YouTube’s player when embedding is allowed, otherwise linked.')}
      ${refs.length ? `<h2>Case pages</h2><div class="md-refs">${refs.map(([u, label]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(label)} <span class="md-pw free">Free</span></a>`).join('')}</div>` : ''}
      ${(M.web || []).length ? `<h2>Coverage and commentary</h2>
        <p class="md-legend"><span class="md-pw pw">Paywall</span> subscription needed for most readers (some sites allow a few free articles a month) <span class="md-pw free">Free</span> free to read</p>
        <ul class="md-web">${M.web.map(w => `<li><a href="${esc(w.u)}" target="_blank" rel="noopener nofollow">${esc(w.t)} <span class="ext">↗</span></a><div><span class="md-pw ${w.pw ? 'pw' : 'free'}">${w.pw ? 'Paywall' : 'Free'}</span><b>${esc(w.o)}</b>${w.d ? `<span>${esc(w.d.length === 10 ? fmtDate(w.d) : w.d)}</span>` : ''}</div></li>`).join('')}</ul>
        <p class="attrib">News and analysis cited or linked in the case's ${M.wiki ? `<a href="${esc(M.wiki)}" target="_blank" rel="noopener">Wikipedia article</a>` : 'Wikipedia article'}, and Congressional Research Service reports that discuss the case, linked to the original publishers; nothing is copied. Paywall labels come from a list of outlets that require subscriptions and may not reflect each article.</p>` : ''}
      ${M.print.length ? `<h2>In the newspapers</h2><div class="md-print">${M.print.map(p => `<a class="md-clip" href="${esc(p.url)}" target="_blank" rel="noopener">${p.img ? `<img src="${esc(p.img)}" alt="Page of ${esc(p.paper)}, ${esc(p.date)}" loading="lazy">` : ''}<b>${esc(p.paper)}</b><span>${esc(fmtDate(p.date))}${p.page ? ' · page ' + p.page : ''}</span><em>View the page ↗</em></a>`).join('')}</div>
        <p class="attrib">Newspaper pages printed in the weeks after the decision that name both parties and the Supreme Court, from <a href="https://www.loc.gov/collections/chronicling-america/" target="_blank" rel="noopener">Chronicling America</a> (Library of Congress; public domain). Search the page for the case name to find the story.</p>` : ''}
    </section>`;
  }
  const scriptLoading = {};
  function loadScriptOnce(src) {
    if (!scriptLoading[src]) scriptLoading[src] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = window.lcUrl(src);
      s.onload = res; s.onerror = () => { delete scriptLoading[src]; rej(new Error(`Couldn't load ${src}`)); };
      document.body.appendChild(s);
    });
    return scriptLoading[src];
  }
  /* The Parties & advocates tab: the parties as the docket and Oyez name them, who argued (the transcript's appearances
     page, or Oyez), and counsel of record on the briefs (docket). */
  function renderParties(el, P, d, c, pend) {
    const SIDE = { pet: "Petitioner's side", res: "Respondent's side", other: 'Amici curiae and others' };
    const lab = (x, dflt) => esc(x || dflt);
    const parties = [];
    if (d && (d.first_party || d.second_party)) parties.push(['Oyez', `<dl class="kv pa-kv"><dt>${lab(d.first_party_label, 'Petitioner')}</dt><dd>${esc(d.first_party || '—')}</dd><dt>${lab(d.second_party_label, 'Respondent')}</dt><dd>${esc(d.second_party || '—')}</dd>${d.lower_court && d.lower_court.name ? `<dt>Lower court</dt><dd>${esc(d.lower_court.name)}</dd>` : ''}</dl>`]);
    const title = (P && P.title) || (pend && pend.title);
    const lower = (P && P.lower) || (pend && pend.lower);
    if (title || lower) parties.push(['the Supreme Court docket', `<dl class="kv pa-kv">${title ? `<dt>Case title</dt><dd>${esc(title)}</dd>` : ''}${lower && !(d && d.lower_court) ? `<dt>Lower court</dt><dd>${esc(lower)}</dd>` : ''}</dl>`]);
    const argued = P && P.argued && P.argued.length ? P.argued.map(a => ({ name: a.name, desc: a.desc, side: a.side, src: 'tr' }))
      : ((d && d.advocates) || []).filter(a => a && a.advocate).map(a => ({ name: a.advocate.name, desc: a.advocate_description || '', side: /petitioner|appellant/i.test(a.advocate_description || '') ? 'pet' : /respondent|appellee/i.test(a.advocate_description || '') ? 'res' : 'other', src: 'oyez' }));
    const counsel = (P && P.counsel) || [];
    const bySide = k => counsel.filter(x => x.side === k);
    const person = x => `<li><b>${esc(x.name)}</b>${x.cor ? ' <span class="tag">Counsel of record</span>' : ''}${x.org ? `<span>${esc(x.org)}</span>` : ''}${x.party ? `<em>for ${esc(x.party)}</em>` : ''}</li>`;
    el.innerHTML = `<section class="pa">
      ${parties.length ? `<h2>The parties</h2>${parties.map(([src, h]) => `${h}<p class="attrib">From ${src}.</p>`).join('')}` : ''}
      <h2>Argued by</h2>
      ${argued.length ? `<ul class="pa-argued">${argued.map(a => { const sid = +c.t >= 2004 ? String(a.name || '').replace(/^\s*(?:by|general|mr\.?|ms\.?|mrs\.?|miss|dr\.?|prof\.?|hon\.?)\s+/i, '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') : ''; return `<li class="pa-${esc(a.side)}"><b>${sid ? `<a href="#/advocate/${esc(sid)}">${esc(a.name)}</a>` : esc(a.name)}</b><span>${esc(a.desc)}</span></li>`; }).join('')}</ul>
        <p class="attrib">${argued[0].src === 'tr' ? 'From the appearances page of the official argument transcript (supremecourt.gov).' : `From <a href="https://www.oyez.org/cases/${esc(c.id)}" target="_blank" rel="noopener">Oyez</a>.`}</p>`
        : `<p class="muted-line">${pend && !pend.argued ? 'Not yet argued.' : 'No record of the advocates for this case in the sources used here.'}</p>`}
      ${counsel.length ? `<h2>Counsel on the briefs</h2>
        <div class="pa-cols">${['pet', 'res'].map(k => bySide(k).length ? `<div><h3>${SIDE[k]}</h3><ul class="pa-counsel">${bySide(k).map(person).join('')}</ul></div>` : '').join('')}</div>
        ${bySide('other').length ? `<details class="amici"><summary>${bySide('other').length} lawyer${bySide('other').length === 1 ? '' : 's'} for amici curiae and others</summary><p style="margin:.4rem 0 .6rem;font-size:.86rem"><a class="link-arrow" href="#/amici">Browse frequent amicus filers →</a></p><ul class="pa-counsel">${bySide('other').map(person).join('')}</ul></details>` : ''}
        <p class="attrib">Counsel listed on the <a href="${esc(P.docket)}" target="_blank" rel="noopener">Supreme Court docket for No. ${esc(P.d)}</a>${P.also ? ` (and No. ${P.also.map(esc).join(', ')})` : ''}, with the firm or office the docket gives. Contact details are left out.</p>` : ''}
    </section>`;
    if (bySide('other').length) {
      Promise.all([loadScriptOnce('app-amici.js'), loadData('amici-index', 'AMICI_INDEX')]).then(([, ix]) => {
        if (!el.isConnected || !window.LexAmici || !ix || !ix.list) return;
        const known = new Set(ix.list.map(r => r[0]));
        el.querySelectorAll('.amici .pa-counsel li em').forEach(em => {
          const raw = em.textContent.replace(/^for\s+/i, '').trim();
          const sl = window.LexAmici.slugFromParty(raw);
          if (sl && known.has(sl)) em.innerHTML = `for <a href="#/amicus/${encodeURIComponent(sl)}">${esc(raw)}</a>`;
        });
      }).catch(() => {});
    }
  }
  /* The table of authorities read from the opinion text (app-toa.js), at the top of the Authorities tab */
  function mountTOA(el, c, S, alive) {
    if (!el || !window.LexTOA || !window.LC_OPINION) return;
    const ctx = { loadScriptOnce, loadData };
    LC_OPINION.data(c.id, ctx).then(d => {
      if (!alive()) return;
      return ensureArticles(false).catch(() => {}).then(() => {
        if (!alive()) return;
        const artById = new Map((articles || []).map(a => [a.id, a]));
        LexTOA.render(el, {
          d: (lcMainCites(d, S.cases, id => caseById.get(id)), d), selfId: c.id, cases: S.cases, caseById: id => caseById.get(id), hashFor, statutes: (window.STATUTE_REFS && window.STATUTE_REFS.statutes) || [],
          articleById: id => artById.get(id), loadScript: src => loadScriptOnce(src),
          atHref: (oi, at) => { const m = /^op\d+-([pn])(\d+)$/.exec(at); return `#/case/${c.id}?tab=opinion${oi ? '&op=' + oi : ''}${m ? `&${m[1] === 'p' ? 'para' : 'fn'}=${m[2]}` : ''}`; },
          usc: () => loadScriptOnce('app-code.js').then(() => window.LexCode.caseRefs('sc-' + c.id.split('/')[0], c.id))
        });
      });
    }).catch(e => { if (alive()) el.innerHTML = `<p class="muted-line">${esc(e.message)}.</p>`; });
  }
  /* The Authorities tab: the cases and statutes the opinion and the argument discuss most, each with a short sourced
     summary, then everything the briefs cite (from their Tables of Authorities). */
  function renderAuthorities(el, A, c) {
    const B = A.briefs;
    const items = A.items;
    const shortOf = i => { const b = B[i]; const same = B.filter(x => x.k === b.k); return (BRIEF_SHORT[b.k] || 'Brief') + (same.length > 1 ? ' ' + (same.indexOf(b) + 1) : ''); };
    const sides = it => new Set(Object.keys(it.by).map(i => B[i].side));
    const authLink = (it, inner) => it.id ? `<a href="#/case/${esc(it.id)}">${inner}</a>` : it.code ? `<a href="${hashFor('code/' + it.code.replace(/^([^/]+)\/(.*)$/, (m, t, k) => t + '/' + k.replace(/\//g, '%2F')))}">${inner}</a>` : it.url ? `<a href="${esc(it.url)}" target="_blank" rel="noopener">${inner} <span class="ext">↗</span></a>` : inner;
    const title = it => it.t === 'case' ? `<i>${esc(it.label)}</i>` : esc(it.label + (it.subs && it.subs.length === 1 ? it.subs[0] : ''));
    const meta = it => it.t === 'case' ? [it.cite, it.court ? `${it.court} ${it.y || ''}`.trim() : it.y].filter(Boolean).map(esc).join(' · ') : it.subs && it.subs.length > 1 ? 'Subsections cited: ' + it.subs.slice(0, 8).map(esc).join(', ') + (it.subs.length > 8 ? '…' : '') : '';
    const chips = it => Object.entries(it.by).map(([i, p]) => `<span class="au-chip au-${esc(B[i].side)}" title="${esc(B[i].label || briefName(B[i]))}${p ? `, page${/[,–-]|passim/.test(p) ? 's' : ''} ${esc(p)}` : ''}">${esc(shortOf(i))}</span>`).join('');
    const clauseLinks = it => it.clauses ? `<div class="au-clauses">Annotated Constitution: ${it.clauses.map(([id, name]) => `<a href="${hashFor('corner/constitution', { c: id })}">${esc(name)}</a>`).join(' · ')}</div>` : '';
    const stextHtml = s => `<details class="au-stext"><summary>Text of ${esc(s.head || 'the section')} <small>U.S. Code${s.ed ? ', ' + esc(s.ed) + ' edition' : ''} (govinfo)</small></summary>
      <div class="au-stat">${s.paras.map(([ind, t]) => `<p style="margin-left:${ind * 1.1}em">${esc(t)}</p>`).join('')}${s.more ? '<p class="muted-line">…</p>' : ''}</div>
      <a class="link-arrow" href="${esc(s.src)}" target="_blank" rel="noopener">Full section at govinfo.gov ↗</a></details>`;
    const sumSource = it => { const x = it.sumSrc || ''; return x === 'opinion' ? 'as the Court’s opinion describes it' : x.startsWith('brief:') ? 'as ' + briefName(B[+x.slice(6)] || {}) + ' describes it' : x === 'AI-generated brief' ? 'AI-generated summary' : x.replace(/^Holding \((.+)\)$/, '$1').replace(/ \(U\.S\. Reports\)$/, ', U.S. Reports'); };
    const rel = it => 3 * (it.op || 0) + (it.ar || 0) + 0.5 * Object.keys(it.by).length;
    let top = items.filter(it => (it.op || 0) + (it.ar || 0) > 0 && it.t !== 'reg' && it.t !== 'rule').sort((a, b) => rel(b) - rel(a));
    const byMentions = top.length > 0;
    if (!byMentions) top = items.filter(it => Object.keys(it.by).length >= 2 && (it.t === 'case' || it.t === 'usc' || it.t === 'const')).sort((a, b) => rel(b) - rel(a));
    top = top.slice(0, 30);
    const mention = it => [it.op ? `named ${it.op} time${it.op === 1 ? '' : 's'} in the opinion` : '', it.ar ? `in ${it.ar} exchange${it.ar === 1 ? '' : 's'} at argument` : ''].filter(Boolean).join(' · ');
    const card = (it, i) => {
      const what = it.t === 'usc' ? [it.head, it.tname ? 'Title ' + (it.label.match(/^(\d+)/) || [, ''])[1] + ', ' + it.tname : ''].filter(Boolean).join(' — ') : '';
      return `<article class="au-card${i >= 10 ? ' au-more' : ''}"${i >= 10 ? ' hidden' : ''}>
        <header><h3>${authLink(it, title(it))}</h3><div class="au-meta">${meta(it)}${chips(it)}</div>${mention(it) ? `<div class="au-ment">${esc(mention(it))}</div>` : ''}</header>
        ${it.t === 'const' && it.text ? `<blockquote class="au-const">${esc(it.text)}</blockquote>${clauseLinks(it)}` : ''}
        ${what ? `<p class="au-sum"><span>Pertains to</span>${esc(what)}</p>` : ''}
        ${it.sum ? `<p class="au-sum${it.sumSrc === 'AI-generated brief' ? ' au-ai' : ''}"><span>${it.t === 'case' ? 'Held' : 'Summary'} <em>· ${esc(sumSource(it))}</em></span>${esc(it.sum)}</p>` : ''}
        ${it.stext ? stextHtml(it.stext) : ''}
      </article>`;
    };
    const groups = [['const', 'Constitutional provisions'], ['case', 'Cases'], ['usc', 'Statutes'], ['law', 'Public laws'], ['reg', 'Regulations'], ['rule', 'Federal rules']];
    const sorted = list => list.slice().sort((a, b) => (Object.keys(b.by).length - Object.keys(a.by).length) || (b.sc || 0) - (a.sc || 0) || a.label.localeCompare(b.label, 'en', { numeric: true }));
    const row = it => `<li data-sides="${[...sides(it)].join(' ')}"><div class="au-row-t">${authLink(it, title(it))}</div><div class="au-row-m">${meta(it) ? `<span>${meta(it)}</span>` : ''}${chips(it)}</div>
      ${it.t === 'const' ? clauseLinks(it) : ''}</li>`;
    const nOp = items.filter(it => it.op).length;
    el.innerHTML = `<section class="au">
      <p class="au-intro">${fmt(items.length)} authorities cited in ${B.every(b => b.toa === false) ? '' : 'the Tables of Authorities of '}${B.length} merits brief${B.length === 1 ? '' : 's'}${A.src && !A.src.includes('docket') ? ` of the United States` : ''}${A.opinion ? `; ${nOp} of them named in the Court's opinion` : ''}${A.tr ? '; ranked by how often the opinion and the oral argument discuss them' : ''}.</p>
      <div class="briefs au-briefs">${B.map((b, i) => `<a class="brief" href="${esc(b.url)}" target="_blank" rel="noopener"><b>${esc(briefName(b))}</b><span>${esc(b.label)}</span><em>${b.n ? `${b.n} authorities · ` : ''}${b.date ? esc(fmtDate(b.date)) + ' · ' : ''}${esc(b.fmt || 'PDF')} ↗</em></a>`).join('')}</div>
      ${top.length ? `<h2>Most relevant authorities</h2><p class="muted-line au-sub">${byMentions ? `The cases and statutes ${A.opinion ? 'the Court’s opinion' : ''}${A.opinion && A.tr ? ' and ' : ''}${A.tr ? 'the oral argument' : ''} discuss most` : 'Cited in more than one brief (no opinion or argument transcript yet)'}, with what each case held or what each statute covers.</p>
        <div class="au-cards">${top.map(card).join('')}</div>
        ${top.length > 10 ? `<button class="btn btn-ghost btn-sm" id="au-all">Show ${top.length - 10} more</button>` : ''}` : ''}
      <h2>Cited in the briefs</h2>
      <div class="au-tools"><div class="seg" role="group" aria-label="Side"><button data-side="" class="on">All</button><button data-side="both">Both sides</button><button data-side="pet">Petitioner's side</button><button data-side="res">Respondent's side</button></div>
        <span class="au-legend"><span class="au-chip au-pet">Pet.</span> petitioner <span class="au-chip au-res">Resp.</span> respondent <span class="au-chip au-us">U.S.</span> United States · hover a tag for page numbers</span></div>
      ${groups.map(([t, label]) => { const list = sorted(items.filter(it => it.t === t)); return list.length ? `<div class="au-group"><h3 class="au-gh">${label} <span>${list.length}</span></h3><ul class="au-list">${list.map(row).join('')}</ul></div>` : ''; }).join('')}
      <p class="attrib">Authorities listed in each brief's Table of Authorities${B.some(b => b.toa === false) ? ', or, for a brief printed without one, in the citations in its text (no page references)' : ''}. Briefs from ${briefSource(A)}. Secondary sources and entries that could not be identified with confidence are left out. Mentions: the authority's citation or distinctive party name (or "section <i>n</i>") in the opinion, and the argument exchanges that name it. Summaries: the opinion's own description of a cited case where it gives one ("holding that …"), otherwise the case's holding or summary on this site (supremecourt.gov, Oyez, the U.S. Reports syllabus, or an AI-generated brief, as labelled), otherwise a brief's description; statutes by their U.S. Code section heading. Statutory text: U.S. Code (govinfo.gov, public domain). Case links go to this site's page when the case is here, otherwise to Justia or CourtListener; statutes and court rules open their page in this site's U.S. Code, or Cornell LII for sections no longer in the Code.</p>
    </section>`;
    const all = el.querySelector('#au-all');
    if (all) all.addEventListener('click', () => { el.querySelectorAll('.au-more').forEach(x => { x.hidden = false; }); all.remove(); });
    el.querySelector('.au-tools .seg').addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      b.parentNode.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
      const f = b.dataset.side;
      el.querySelectorAll('.au-list li').forEach(li => {
        const s = li.dataset.sides.split(' ');
        li.hidden = f === 'both' ? !(s.includes('pet') && s.includes('res')) : f ? !s.includes(f) : false;
      });
      el.querySelectorAll('.au-group').forEach(g => { const n = g.querySelectorAll('li:not([hidden])').length; g.hidden = !n; g.querySelector('.au-gh span').textContent = n; });
    });
  }
  /* The Court began recording oral arguments in October 1955 (the 1955 Term); earlier argued cases have no audio. */
  const hasArgAudio = c => !!c.arg && parseInt(String(c.t), 10) >= 1955;

  /* ------------------------------------------------------------ justices */
  const yearOf = d => ((d || '').match(/\d{4}/) || [''])[0];
  const servedLabel = j => `${yearOf(j.roles[0].start)}–${j.roles[j.roles.length - 1].end ? yearOf(j.roles[j.roles.length - 1].end) : 'present'}`;
  const isSitting = j => !j.roles[j.roles.length - 1].end;
  const isChiefNow = j => j.roles.some(r => r.pos === 'Chief Justice' && !r.end);
  function justiceTile(j) {
    return `<a class="justice-tile" href="#/justice/${esc(j.id)}">
      <span class="justice-portrait">${j.img ? `<img src="${esc(j.img)}" alt="${esc(j.name)}" loading="lazy">` : ''}</span>
      <b>${esc(j.name)}</b><span>${j.roles.some(r => r.pos === 'Chief Justice') ? 'Chief Justice · ' : ''}${servedLabel(j)}</span></a>`;
  }
  /* ------------------------------------------------------------ Overruled precedents (#/overruled; scripts/build_overruled.py → data/overruled.js):
     every decision the Supreme Court has overruled, in whole or in part, and the decision that did it, from the Constitution
     Annotated's table and Wikipedia's list, matched to the site's cases and checked against the overruling opinion's text. */
  function ovIndex(O) {
    if (O._ix) return O._ix;
    const ob = new Map(), ov = new Map(), add = (m, k, p) => { if (k) (m.get(k) || m.set(k, []).get(k)).push(p); };
    for (const p of O.pairs) { add(ob, p.o[0], p); add(ov, p.g[0], p); }
    // earliest first: Plessy reads "overruled by Brown (1954)" before the source table's later Bob Jones (1983) entry
    const yr = p => p.y || p.g[3] || 0;
    for (const l of ob.values()) l.sort((a, b) => yr(a) - yr(b));
    return (O._ix = { ob, ov });
  }
  // a pair side [id, name, cite, year] as a link to the case page when the site has it
  function ovCase(x) {
    const k = x[0] && caseById && caseById.get(x[0]);
    const nm = x[0] ? `<a href="#/case/${esc(x[0])}">${esc(k ? k.n : x[1])}</a>` : esc(x[1]);
    return nm + (x[3] ? ` (${esc(x[3])})` : '');
  }
  const OV_V = ['not verified against the opinion text (full opinion text unavailable)', 'listed by the source tables, though the opinion text does not use overruling wording for this case (it may repudiate it in other words)', 'verified: the overruling opinion names this case and states it is overruled'];
  // a pair no source table lists carries the later opinion that states it (via) and its words (q): Collector v. Hubbard, per Eisner v. Macomber
  const ovMark = p => `<span class="ov-v v${p.v}" title="${esc(p.via ? `verified: ${p.via[1]} (${p.via[3]}) states it in so many words: “${p.q}”` : OV_V[p.v])}">${['–', '?', '✓'][p.v]}</span>`;
  // colour key shared with the citator flags (styles-citator.css): red overruled, striped red in part, gray repudiated, not expressly overruled
  const OV_DOT = { r: ['Overruled', 'Overruled by a later Supreme Court decision'], p: ['Overruled in part', 'Overruled in part by a later Supreme Court decision'], d: ['Repudiated, not expressly overruled', 'Later decisions repudiated or abandoned it without expressly overruling it'] };
  const ovDot = k => `<span class="lcf lcf-${k}" role="img" tabindex="0" aria-label="${esc(OV_DOT[k][0])}" title="${esc(OV_DOT[k][1])}"></span>`;
  function viewIssue(key, params) {   // lists of cases by Supreme Court Database issue (chips on case pages; app-citator.js)
    if (/^\d/.test(key)) key = 'i' + key;   // links that search and Compare gave until Dec 28, 2026 had no "i"
    withData([['issues', 'ISSUES'], window.SCOTUS ? ['scotus', 'SCOTUS'] : ['scotus-lite', 'SCOTUS_LITE'], ['case_impact', 'CASE_IMPACT']], (ISS, S, I) => {
      caseMap(S);
      if (window.LexCitator) LexCitator.renderIssue(app, key, params, S, I, ISS, caseById); else viewNotFound();
    });
  }
  function viewOverruled(params) {
    withData([['overruled', 'OVERRULED'], ['overruled-cases', 'OVERRULED_CASES']], (O, S) => {
      caseMap(S);
      renderOverruled(O, params);
    });
  }
  function renderOverruled(O, params) {
    const q = (params.get('q') || '').trim().toLowerCase(), court = params.get('court') || '', area = params.get('area') || '', dec = params.get('dec') || '';
    const part = params.get('part') || '', ver = params.get('ver') === '1', sort = params.get('sort') || 'term';
    const P = O.pairs, gap = p => (p.g[3] && p.o[3]) ? p.g[3] - p.o[3] : null;
    const decs = [...new Set(P.map(p => Math.floor(p.y / 10) * 10))].sort((a, b) => b - a);
    const courts = [...new Set(P.map(p => p.c).filter(Boolean))];
    const courtOrder = ['Jay', 'Rutledge', 'Ellsworth', 'Marshall', 'Taney', 'Chase', 'Waite', 'Fuller', 'White', 'Taft', 'Hughes', 'Stone', 'Vinson', 'Warren', 'Burger', 'Rehnquist', 'Roberts'];
    courts.sort((a, b) => courtOrder.indexOf(a) - courtOrder.indexOf(b));
    const areas = [...new Set(P.map(p => p.a))].sort((a, b) => (O.areas[a] || 'zz').localeCompare(O.areas[b] || 'zz'));
    const nm = x => String(x[1] || '').replace(/^The /, '');
    let list = P.filter(p => (!q || (p.o[1] + ' ' + p.g[1] + ' ' + (p.t || '')).toLowerCase().includes(q)) && (!court || p.c === court) && (!area || String(p.a) === area)
      && (!dec || String(Math.floor(p.y / 10) * 10) === dec) && (!part || (part === 'part') === !!p.p) && (!ver || p.v === 2));
    const cmp = {
      term: (a, b) => b.y - a.y || nm(a.g).localeCompare(nm(b.g)), termasc: (a, b) => a.y - b.y || nm(a.g).localeCompare(nm(b.g)),
      old: (a, b) => (a.o[3] || 0) - (b.o[3] || 0), oldnew: (a, b) => (b.o[3] || 0) - (a.o[3] || 0),
      gap: (a, b) => (gap(b) ?? -1) - (gap(a) ?? -1), az: (a, b) => nm(a.o).localeCompare(nm(b.o)), azg: (a, b) => nm(a.g).localeCompare(nm(b.g))
    }[sort] || ((a, b) => b.y - a.y);
    list = list.slice().sort(cmp);
    const href = o => hashFor('overruled', { q: q || undefined, court: court || undefined, area: area || undefined, dec: dec || undefined, part: part || undefined, ver: ver ? 1 : undefined, sort: sort === 'term' ? undefined : sort, ...o });
    const th = (label, a, b) => `<th><a class="ov-sort${sort === a || sort === b ? ' on' : ''}" href="${esc(href({ sort: sort === a ? b : a }))}">${label}${sort === a ? ' ▾' : sort === b ? ' ▴' : ''}</a></th>`;
    const distinctOld = new Set(P.map(p => p.o[0] || p.o[1])).size, partN = P.filter(p => p.p).length, verN = P.filter(p => p.v === 2).length;
    const sel = (id, label, opts, cur) => `<label class="ov-f"><span>${label}</span><select class="select" id="${id}">${opts.map(([v, t]) => `<option value="${esc(v)}"${String(cur) === String(v) ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`;
    const flagged = O.flag.map(id => caseById.get(id)).filter(Boolean).sort((a, b) => (b.dec || '').localeCompare(a.dec || ''));
    app.innerHTML = `<div class="fade-in"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Overruled precedents</span></div>
        <h1>Overruled precedents</h1>
        <p>${fmt(P.length)} overrulings of ${fmt(distinctOld)} Supreme Court decisions, from the early nineteenth century to the present. Find the decision that was overruled, the decision that overruled it, and whether the opinion says so in its own words. ${fmt(partN)} are overrulings “in part”. Every case that was overruled carries an “Overruled by” note on its page, and the overruling case lists what it overruled. <a href="#/survival">How long precedents stand before they are overruled →</a></p>${scotusTabs('overruled')}</div>
      <section class="section" style="padding-top:18px">
        <form class="stat-search" data-ov-search><input type="search" name="q" value="${esc(params.get('q') || '')}" placeholder="Find a case, e.g. Plessy or Commerce Clause" aria-label="Find an overruled or overruling case"></form>
        <div class="ov-filters">
          ${sel('ov-dec', 'Term of overruling', [['', 'Any decade'], ...decs.map(d => [d, d + 's'])], dec)}
          ${sel('ov-court', 'Court', [['', 'Any Court'], ...courts.map(c => [c, c + ' Court'])], court)}
          ${sel('ov-area', 'Issue area', [['', 'Any issue area'], ...areas.map(a => [a, O.areas[a] || 'Not coded'])], area)}
          ${sel('ov-part', 'Extent', [['', 'Whole or in part'], ['whole', 'Overruled'], ['part', 'Overruled in part']], part)}
          <label class="ov-f ov-chk"><input type="checkbox" id="ov-ver"${ver ? ' checked' : ''}> <span>Checked in the opinion text only</span></label>
        </div>
        <p class="muted-line" id="ov-count">${fmt(list.length)} of ${fmt(P.length)} overrulings shown. ${verN} are verified against the overruling opinion (✓); the rest come from the source tables.</p>
        ${list.length ? `<div class="st-scroll"><table class="st-table ov-table"><thead><tr>${th('Overruled decision', 'old', 'oldnew')}${th('Overruled by', 'azg', 'term')}${th('Term', 'term', 'termasc')}<th>Court</th><th>Issue area</th>${th('Years', 'gap', 'gap')}</tr></thead><tbody>
          ${list.map(p => `<tr><td data-l="Overruled decision">${ovDot(p.p ? 'p' : 'r')}${ovCase(p.o)}${p.p ? ' <span class="ov-part">in part</span>' : ''}</td><td data-l="Overruled by">${ovCase(p.g)} ${ovMark(p)}${p.t ? `<div class="m">${esc(p.t)}</div>` : ''}${p.via ? `<div class="m">Not in the source tables; stated in ${ovCase(p.via)}</div>` : ''}</td><td data-l="Term">${esc(p.y)}</td><td data-l="Court">${esc(p.c)}</td><td data-l="Issue area">${esc(O.areas[p.a] || '')}</td><td data-l="Years">${gap(p) != null ? gap(p) : ''}</td></tr>`).join('')}
        </tbody></table></div>` : '<p class="muted-line">No overrulings match.</p>'}
        <p class="ov-legend ov-key">${ovDot('r')} overruled · ${ovDot('p')} overruled in part · ${ovDot('d')} repudiated or abandoned, never expressly overruled (listed below the table). The same colours mark these cases wherever the site links to them.</p>
        <p class="ov-legend"><b>✓</b> verified: the overruling opinion names the case and states it is overruled. <b>?</b> the opinion’s text was checked but does not use overruling wording for that case (for example, <i>Brown</i> limited itself to public schools rather than expressly overruling <i>Plessy</i>). <b>–</b> full opinion text is unavailable for automated verification. “Years” counts from the overruled decision to the overruling one.</p>
        ${(O.rep || []).length ? `<div class="ov-rep"><h2>Repudiated or abandoned, not formally overruled</h2>
          <p class="muted-line">${O.rep.length} decisions that the Constitution Annotated, or a later opinion of the Court in its own words, describes as repudiated, abandoned, disavowed or no longer good law, without listing them as overruled. Each quotation is from the Constitution Annotated unless a later opinion is named as its source; this is the Court’s treatment as that source describes it, not a ruling on whether the decision can still be cited.</p>
          <ul class="mini-list">${O.rep.map(r => `<li>${r.k.startsWith('Overruled') ? ovDot('r') : ovDot('d')}<span class="ov-rep-k">${esc(r.k)}</span> ${ovCase(r.c)}${r.p ? ' <span class="ov-part">in part</span>' : ''}${r.by.length ? `<div class="m">By ${r.by.map(ovCase).join('; ')}</div>` : ''}<div class="m"><q>${esc(r.q)}</q>${r.s ? ` (${ovCase(r.s)})` : ''}</div></li>`).join('')}</ul></div>` : ''}
        ${flagged.length ? `<details class="ov-flag"><summary>${flagged.length} decisions the Supreme Court Database codes as altering precedent, with no overruled case named in the source tables</summary><ul class="mini-list">${flagged.map(c => `<li><a class="t" href="#/case/${esc(c.id)}">${esc(c.n)}</a><div class="m">${esc(usCit(c))}${c.dec ? ' · ' + esc(c.dec.slice(0, 4)) : ''}</div></li>`).join('')}</ul></details>` : ''}
        <div class="ov-src"><h2>Sources</h2>
          <p>Pairs: the Congress.gov <a href="https://constitution.congress.gov/resources/decisions-overruled/" target="_blank" rel="noopener">Constitution Annotated, Table of Supreme Court Decisions Overruled by Subsequent Decisions</a> (Congressional Research Service, a U.S. government work in the public domain; read from the 2022 GPO edition on <a href="https://www.govinfo.gov/app/collection/conan" target="_blank" rel="noopener">GovInfo</a>, so it runs through June 2022 and covers constitutional decisions only), merged with Wikipedia’s <a href="https://en.wikipedia.org/wiki/List_of_overruled_United_States_Supreme_Court_decisions" target="_blank" rel="noopener">List of overruled United States Supreme Court decisions</a> (<a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>; names, citations and topic headings only), which adds statutory and recent overrulings.</p>
          <p>Cross-check: ${fmt(O.cross.both)} of the overruling decisions are coded “precedent altered” in the <a href="http://scdb.wustl.edu/" target="_blank" rel="noopener">Supreme Court Database</a>; ${fmt(O.cross.flagged)} coded decisions name no overruled case in the source tables, and ${fmt(O.cross.notflag)} overruling decisions are not coded. Opinion text: the Caselaw Access Project (Harvard Law School Library) and the Court’s own opinions. ${O.cross.unmatched} pairs name a decision without a dedicated case page on this site; they are listed as text. Updated ${esc(O.gen)}.</p></div>
      </section></div>`;
    app.querySelector('[data-ov-search]').addEventListener('submit', e => { e.preventDefault(); location.hash = href({ q: e.target.q.value.trim() || undefined }); });
    const wire = (id, key) => app.querySelector('#' + id).addEventListener('change', e => { location.hash = href({ [key]: e.target.value || undefined }); });
    wire('ov-dec', 'dec'); wire('ov-court', 'court'); wire('ov-area', 'area'); wire('ov-part', 'part');
    app.querySelector('#ov-ver').addEventListener('change', e => { location.hash = href({ ver: e.target.checked ? 1 : undefined }); });
  }
  function viewJustices() { withData([['justices', 'JUSTICES']], J => renderJustices(J)); }
  function renderJustices(J) {
    const sitting = J.justices.filter(isSitting).sort((a, b) => isChiefNow(b) - isChiefNow(a));
    const former = J.justices.filter(j => !isSitting(j)).reverse();
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Justices</span></div>
        <h1>The Justices</h1><p>All ${J.justices.length} people who have served on the Supreme Court. Select a justice for a short biography, the most-cited opinions they wrote, their votes doctrine by doctrine, the passages of their opinions later opinions quote most, and liberal–conservative and institutionalism ratings computed from their votes.</p>
        ${scotusTabs('justices')}</div>
      <div class="wrap" style="padding-bottom:48px">
      <h2 class="section-h">The current Court</h2><div class="justice-grid">${sitting.map(justiceTile).join('')}</div>
      <h2 class="section-h">Former justices <span class="muted-line" style="font-size:14px">most recent first</span></h2><div class="justice-grid">${former.map(justiceTile).join('')}</div>
      <p class="attrib" style="margin-top:28px">Portraits from Wikimedia Commons (credited on each justice's page). Names and dates from Wikipedia's list of justices.</p>
    </div></div>`;
  }
  function viewJustice(id) {
    withData([['justices', 'JUSTICES']], J => {
      if (!J.justices.some(j => j.id === id)) {   // a surname alone, as in #/justice/scalia; one that several justices had goes to the list
        const key = x => x.toLowerCase().replace(/ (jr\.?|ii)$/, '').replace(/[^a-z]/g, ''), by = J.justices.filter(j => key(j.last) === key(id));
        return by.length ? location.replace(by.length > 1 ? '#/justices' : '#/justice/' + by[0].id) : viewNotFound();
      }
      withData([['justice-cases/' + id, 'JUSTICE_CASES_' + id]], X => renderJustice(J, X.V, X.S, X.I, id));
    });
  }
  /* appointment, education and career facts (scripts/justices_facts.py: Federal Judicial Center and senate.gov) */
  function apptLine(r) {
    const bits = [r.recess ? `recess appointment ${fmtDate(r.recess)}` : '', r.nom ? `nominated ${fmtDate(r.nom)}` : '',
      r.conf ? `confirmed ${fmtDate(r.conf)}${r.vote ? ` (${r.vote === 'voice vote' ? 'voice vote' : r.vote})` : ''}` : '',
      r.rejected ? `rejected by the Senate ${fmtDate(r.rejected)}${r.vote ? ` (${r.vote})` : ''}` : '', r.comm ? `commissioned ${fmtDate(r.comm)}` : ''].filter(Boolean);
    return bits.length ? `<br><span style="font-size:13px;color:var(--ink-3)">${esc(bits.join(' · ').replace(/^./, c => c.toUpperCase()))}</span>` : '';
  }
  function fjcRows(j) {
    const F = j.fjc;
    if (!F) return '';
    const list = (arr, n) => arr.length > n
      ? `${arr.slice(0, n).map(esc).join('<br>')}<details><summary class="muted-line" style="font-size:13px;cursor:pointer">${arr.length - n} more</summary>${arr.slice(n).map(esc).join('<br>')}</details>`
      : arr.map(esc).join('<br>');
    return (F.edu ? `<dt>Education</dt><dd>${list(F.edu.map(([s, d, y]) => [s, d, y].filter(Boolean).join(', ')), 6)}</dd>` : '')
      + (F.other ? `<dt>Other federal judicial service</dt><dd>${list(F.other, 4)}</dd>` : '')
      + (F.career ? `<dt>Career</dt><dd>${list(F.career, 5)}</dd>` : '')
      + (F.url ? `<dt>Source</dt><dd><a href="${esc(F.url)}" target="_blank" rel="noopener">Federal Judicial Center biography ↗</a><br><span class="muted-line" style="font-size:12px">Senate votes from senate.gov</span></dd>` : '');
  }
  function renderJustice(J, V, S, I, id) {
    const j = J.justices.find(x => x.id === id);
    if (!j) return viewNotFound();
    caseMap(S);
    const mine = new Set(V.j.map((x, i) => (x[1] === id ? i : -1)).filter(i => i >= 0));
    const wrote = { maj: [], dis: [], con: [] };
    for (const [cid, r] of Object.entries(V.c)) {
      for (const [i, f] of r[2]) { if (mine.has(i) && f === 1) wrote.maj.push(cid); else if (mine.has(i) && f === 2) wrote.con.push(cid); }
      for (const [i, f] of r[3]) if (mine.has(i) && f === 3) wrote.dis.push(cid);
    }
    const n = cid => (I.c[cid] || [0, 0, -1])[2];
    const rank = arr => arr.filter(cid => caseById.get(cid)).sort((a, b) => (n(b) - n(a)) || ((I.c[b] || [0])[0] - (I.c[a] || [0])[0]));
    const item = cid => {
      const c = caseById.get(cid), m = I.c[cid];
      return `<li><a class="t" href="#/case/${esc(cid)}">${esc(c.n)}</a><div class="m">${esc(usCit(c))}${c.y ? ' · ' + esc(c.y) : ''}${m ? ` · <span title="${esc(impactTitle(m))}">${fmt(m[2])} later Supreme Court citations</span>` : ''}</div></li>`;
    };
    const maj = rank(wrote.maj), dis = rank(wrote.dis);
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><a href="#/justices">Justices</a><span>/</span><span>${esc(j.name)}</span></div></div>
      <div class="wrap" style="padding-top:22px;padding-bottom:48px">
      <div class="justice-head">
        <figure class="justice-photo">${j.img ? `<img src="${esc(j.img)}" alt="Portrait of ${esc(j.name)}">` : ''}<figcaption>${j.imgPage ? `<a href="${esc(j.imgPage)}" target="_blank" rel="noopener">Portrait</a>` : 'Portrait'}${j.imgLicense ? ' · ' + esc(j.imgLicense) : ''} · Wikimedia Commons</figcaption></figure>
        <div>
          <h1>${esc(j.name)}</h1>
          <p class="justice-years">${esc(j.born || '')}${j.died ? '–' + esc(j.died) : j.born ? ' (born)' : ''}</p>
          <dl class="kv">${j.roles.map(r => `<dt>${esc(r.pos)}</dt><dd>${esc(r.start || '')} – ${esc(r.end || 'present')}${r.appointer ? `<br><span class="muted-line" style="font-size:13px">Appointed by ${esc(r.appointer)}</span>` : ''}${apptLine(r)}</dd>`).join('')}${fjcRows(j)}
            <dt>Opinions written</dt><dd>${fmt(wrote.maj.length)} for the Court · ${fmt(wrote.con.length)} concurrence${wrote.con.length === 1 ? '' : 's'} · ${fmt(wrote.dis.length)} dissent${wrote.dis.length === 1 ? '' : 's'}<br><span class="muted-line" style="font-size:12px">Among the cases indexed on this site</span></dd></dl>
          <div id="j-hearing" hidden></div>
          ${j.bio ? `<div class="prose-sm"><p>${esc(j.bio)}</p></div><p class="attrib">From Wikipedia${j.wiki ? ` (<a href="${esc(j.wiki)}" target="_blank" rel="noopener">full article</a>)` : ''}, licensed <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>.</p>` : ''}
        </div>
      </div>
      <div class="justice-cols">
        <div class="panel"><h4>Most-cited opinions for the Court</h4>${maj.length ? `<ol class="mini-list ranked">${maj.slice(0, 15).map(item).join('')}</ol>` : '<p class="muted-line">No majority opinions among the cases indexed here.</p>'}</div>
        <div class="panel"><h4>Most-cited dissents</h4>${dis.length ? `<ol class="mini-list ranked">${dis.slice(0, 8).map(item).join('')}</ol>` : '<p class="muted-line">No written dissents among the cases indexed here.</p>'}</div>
      </div>
      <p class="attrib">Authorship from the Supreme Court Database (Spaeth et al.) and the Court's opinions. Ranked by later Supreme Court citations from the Caselaw Access Project (Harvard Law School Library), whose data runs to about 2020, and from CourtListener (Free Law Project) for later decisions.</p>
      <div id="justice-doctrines"></div>
      <div id="justice-profile"></div>
      <div id="justice-argument"></div>
      <div id="justice-ratings"><p class="muted-line"><span class="spinner sm"></span> Loading ratings…</p></div>
    </div></div>`;
    const tk = routeToken;
    /* words, questions and cut-ins at oral argument, Term by Term, October Term 2004 on (app-argument.js, data/argstats-terms.js) */
    { const el = document.getElementById('justice-argument'); loadScriptOnce('app-argument.js').then(() => { if (tk === routeToken && el.isConnected) window.LexArgument.mountJustice(el, j); }).catch(() => el.remove()); }
    /* opinions by doctrine (computed live from wrote.maj/wrote.dis and docs/data/doctrines.js so every justice is covered) */
    if (wrote.maj.length || wrote.dis.length) {
      const del = document.getElementById('justice-doctrines');
      const majSet = new Set(wrote.maj), disSet = new Set(wrote.dis);
      loadData('doctrine-cases', 'DOCTRINE_CASES').then(D => {
        if (tk !== routeToken || !del || !del.isConnected) return;
        const count = ids => { const m = new Map(); for (const cid of ids) for (const i of D.c[cid] || []) m.set(i, (m.get(i) || 0) + 1); return [...m].map(([i, n]) => [...D.d[i], n]); };
        const majHits = count(majSet), disHits = count(disSet);
        majHits.sort((a, b) => b[2] - a[2] || a[1].localeCompare(b[1]));
        disHits.sort((a, b) => b[2] - a[2] || a[1].localeCompare(b[1]));
        if (!majHits.length && !disHits.length) return;
        const chips = arr => `<div class="chip-row" style="display:flex;flex-wrap:wrap;gap:6px">${arr.map(([did, dnm, cnt]) => `<a class="chip" style="white-space:normal;max-width:100%;line-height:1.3" href="#/doctrines/${esc(did)}">${esc(dnm)} <span class="muted-line" style="font-size:12px">${fmt(cnt)}</span></a>`).join('')}</div>`;
        del.innerHTML = `<div class="panel"><h4>Opinions by doctrine</h4>
          ${majHits.length ? `<div style="margin-bottom:${disHits.length ? '14px' : '0'}"><div class="muted-line" style="font-size:13px;font-weight:600;margin-bottom:6px">Wrote for the Court (${fmt(majHits.length)} doctrine${majHits.length === 1 ? '' : 's'})</div>${chips(majHits)}</div>` : ''}
          ${disHits.length ? `<div><div class="muted-line" style="font-size:13px;font-weight:600;margin-bottom:6px">Wrote in dissent (${fmt(disHits.length)} doctrine${disHits.length === 1 ? '' : 's'})</div>${chips(disHits)}</div>` : ''}
          <p class="attrib" style="margin:10px 0 0">Matched across the site’s doctrine pages. Select a doctrine to explore its leading cases, scholarship, and competing viewpoints.</p>
        </div>`;
      }).catch(() => {});
    }
    mountFollow(app.querySelector('.justice-head .justice-years'), 'j', j.id, j.name);
    loadData('nomination-hearings', 'NOM_HEARINGS').then(H => {
      const slot = document.getElementById('j-hearing');
      const list = H && H.justices && H.justices[j.id];
      if (tk !== routeToken || !slot || !list || !list.length) return;
      slot.innerHTML = `<p style="display:block;font-size:13.5px;margin:8px 0 12px"><b>Confirmation hearing${list.length === 1 ? '' : 's'}:</b> ${list.map(h => `<a href="${esc(h.url)}" target="_blank" rel="noopener">${esc(h.label)} ↗</a>`).join(' · ')}<br><span style="font-size:12px;color:var(--ink-3)">Official transcript from the <a href="${esc(H.src)}" target="_blank" rel="noopener">GovInfo Supreme Court Nomination Hearings collection</a> (U.S. Government Publishing Office).</span></p>`;
      slot.hidden = false;
    }).catch(() => {});
    /* positions by doctrine, most-quoted passages, later treatment (app-justice-profile.js, data/justice-profiles/) */
    { const el = document.getElementById('justice-profile'); loadScriptOnce('app-justice-profile.js').then(() => { if (tk === routeToken && el.isConnected) window.LexJusticeProfile.mount(el, j, { V, S, I }); }).catch(() => el.remove()); }
    Promise.all([ext(), loadData('ratings', 'RATINGS'), isSitting(j) ? loadData('models', 'MODELS').catch(() => null) : Promise.resolve(null)])
      .then(([X, R, M]) => { const el = document.getElementById('justice-ratings'); if (tk === routeToken && el) X.justiceRatings(el, j, J, R, M); })
      .catch(() => { const el = document.getElementById('justice-ratings'); if (el) el.innerHTML = ''; });
  }

  /* ---- vote split: the number, a dot per justice, and a hover/focus panel naming each side ---- */
  const VOTE_FLAG = ['', 'wrote the opinion', 'concurred', 'wrote a dissent'];
  function voteHtml(v, src) {
    const nm = n => Array.isArray(n) ? (n[1] ? `<a href="#/justice/${esc(n[1])}">${esc(n[0])}</a>` : `<span>${esc(n[0])}</span>`) : `<span>${esc(n)}</span>`;
    const list = arr => arr.map(([n, f]) => `<li>${nm(n)}${f ? `<em>${VOTE_FLAG[f]}</em>` : ''}</li>`).join('');
    const who = v.maj.length > 0 || (v.eq && v.eq.length > 0);
    return `<div class="vote${who ? ' has-pop' : ''}"${who ? ' tabindex="0" aria-describedby="vote-pop"' : ''}>
      <b>${v.m}–${v.n}</b><span class="vote-for">${v.eq ? 'affirmed by an equally divided Court' : v.party ? 'for ' + esc(v.party) : 'decision'}</span>
      ${v.eq && who ? `<span class="vote-dots" aria-hidden="true"><small style="margin-left:0">Hover for the justices</small></span>
      <div class="vote-pop vote-pop-eq" id="vote-pop" role="tooltip"><div><h5>Participating · ${v.eq.length}</h5><ul>${list(v.eq.map(n => [n, 0]))}</ul></div>
        <div><p>When the Court divides evenly, the lower court's judgment stands and the Court does not say how each justice voted.</p></div></div>` : ''}
      ${who && !v.eq ? `<span class="vote-dots" aria-hidden="true">${v.maj.map(() => '<i class="on"></i>').join('')}${v.min.map(() => '<i></i>').join('')}<small>Hover for the justices</small></span>
      <div class="vote-pop" id="vote-pop" role="tooltip">
        <div><h5>Majority · ${v.maj.length}</h5><ul>${list(v.maj)}</ul></div>
        <div><h5>Dissent · ${v.min.length}</h5>${v.min.length ? `<ul>${list(v.min)}</ul>` : '<p>None (unanimous)</p>'}</div>
      </div>` : ''}
    </div><p class="vote-src">Votes: ${src}</p>`;
  }
  function oyezVote(dec) {
    const vs = (dec.votes || []).filter(x => x && x.member);
    const name = x => x.member.name || x.member.last_name;
    const op = x => String(x.opinion_type || '');
    const flag = x => x.vote === 'majority' ? (/majority|plurality/.test(op(x)) ? 1 : /concur/.test(op(x)) ? 2 : 0) : (/dissent/.test(op(x)) ? 3 : 0);
    return { m: dec.majority_vote, n: dec.minority_vote, party: dec.winning_party,
      maj: vs.filter(x => x.vote === 'majority').map(x => [name(x), flag(x)]), min: vs.filter(x => x.vote === 'minority').map(x => [name(x), flag(x)]) };
  }

  /* "Studied in" on a case page: the course outline weeks, Guide topics, doctrine sections and flashcard decks that take up
     the case, from data/learn-links.js (scripts/build_learn_links.py). Hidden when the case is not in Learning. */
  /* "Doctrines" on a case page: the research doctrine pages (#/doctrines/<id>) that list the case, and the side (camp) it
     took where the doctrine page names one, from data/case-doctrines/<x>.js (scripts/build_case_doctrines.py, which turns
     the full case lists in data/doctrine-lists/ around) and the names in data/doctrines-index.js. The case's leading-case rows come
     first; rows that rest only on a topic tag, a Supreme Court Database issue, a name in the summary, the question presented
     (doctrines matched when review was granted) or a broad Advanced doctrine section shared by several pages go under
     "Also listed on". Hidden when no doctrine page lists the case. */
  const DOC_WHY = [[1, 'Leading case'], [8, 'Named in the summary'], [32, 'Question presented (AI)'], [64, 'Question presented names it'], [128, 'Matched by citations'], [16, 'Key case in a broader study section'], [2, 'Topic tag (AI)'], [4, 'Supreme Court Database issue']];
  function mountCaseDoctrines(el, id) {
    if (!el) return;
    const tk = routeToken, k = caseShard(id)[0];
    Promise.all([loadData('case-doctrines/' + k, 'CASE_DOC_' + k), loadData('doctrines-index', 'DOCTRINES_INDEX')]).then(([R, X]) => {
      const rows = R && R[id];
      if (!rows || !rows.length || tk !== routeToken || !el.isConnected) return;
      const byId = new Map(X.d.map(d => [d[0], d]));
      const why = b => (DOC_WHY.find(([bit]) => b & bit) || [0, ''])[1];
      const side = sd => sd.map(([, name, note, kind]) => `${note ? esc(note) : 'Side'}: ${esc(name)}${kind === 'ai' ? ' <span class="dc-ai" title="Camp assigned by AI from the case summary and shown on the doctrine page; may contain errors.">AI</span>' : ''}`).join('; ');
      const li = ([did, b, sd]) => {
        const d = byId.get(did);
        if (!d) return '';
        const parent = d[6] && byId.get(d[6]);
        const m = [why(b), sd ? side(sd) : ''].filter(Boolean).join(' · ');
        return `<li><a class="t" href="#/doctrines/${esc(did)}">${esc(d[1])}</a>${parent ? ` <span class="muted">in ${esc(parent[1])}</span>` : ''}${m ? `<div class="m">${m}</div>` : ''}</li>`;
      };
      const main = rows.filter(r => (r[1] & 1) || r[2]).map(li).filter(Boolean), rest = rows.filter(r => !((r[1] & 1) || r[2])).map(li).filter(Boolean);
      if (!main.length && !rest.length) return;
      el.innerHTML = `<h4 title="Research doctrine pages that list this case, with the side the case took where the page names one">Doctrines</h4>
        ${main.length ? `<ul class="mini-list">${main.join('')}</ul>` : ''}
        ${rest.length ? `<div class="lrn-more"><details${main.length ? '' : ' open'}><summary>${main.length ? 'Also listed on ' : 'Listed on '}${rest.length} doctrine page${rest.length === 1 ? '' : 's'}</summary><ul class="mini-list">${rest.join('')}</ul></details></div>` : ''}`;
      el.hidden = false;
    }).catch(() => {});
  }
  // the shared "Connected" panel (app-connected.js): id is a record's id, or an act's list of Code sections
  const mountConnected = (el, kind, id, opt) => el && loadScriptOnce('app-connected.js').then(() => el.isConnected && (kind === 'act' ? LexConnected.act(el, id, opt) : LexConnected.mount(el, kind, id, opt))).catch(() => {});
  function mountCaseLearn(el, id) {
    if (!el) return;
    const tk = routeToken;
    loadData('learn-links', 'LEARN_LINKS').then(L => {
      const r = L && L.c[id];
      if (!r || tk !== routeToken || !el.isConnected) return;
      const T = L.T, lab = k => T[k] || '';
      const guide = [...new Set([...(r.g || []), ...(r.q || []).map(q => lab('q:' + q))].filter(Boolean))];
      const row = (href, t, m) => `<li><a class="t" href="${esc(href)}">${esc(t)}</a>${m ? `<div class="m">${esc(m)}</div>` : ''}</li>`;
      const more = (items, n) => items.length <= n ? items.join('') : items.slice(0, n).join('') + `<li class="lrn-more"><details><summary>${items.length - n} more</summary><ul class="mini-list">${items.slice(n).join('')}</ul></details></li>`;
      const grp = (h, tip, items, n) => items.length ? `<div class="lrn-grp"><h5 title="${esc(tip)}">${h}</h5><ul class="mini-list">${more(items, n)}</ul></div>` : '';
      const ol = (r.o || []).map(([co, w]) => row(`#/syllabi/${co}/${w}`, `${lab('o:' + co)}, week ${w}`, lab(`w:${co}/${w}`)));
      const gd = guide.map(g => row(`#/guide/${g}`, lab('g:' + g), (r.g || []).includes(g) ? 'A key case in this topic' : 'Named in a Guide flashcard'));
      const dc = (r.s || []).map(([pt, sc]) => row(`#/doctrine/${pt}/${sc}`, lab(`s:${pt}/${sc}`), 'A key case in this section'));
      const fc = (r.f || []).map(([d, n]) => row(`#/quiz/study/${d}`, lab('f:' + d), `${n} card${n === 1 ? '' : 's'} on this case · Study`));
      el.innerHTML = `<h4>Studied in</h4>
        ${grp('Course outlines', 'Weeks of the site’s law school course outlines that assign this case', ol, 3)}
        ${grp('Guide', 'Beginner’s Guide topics that teach this case', gd, 3)}
        ${grp('Advanced doctrine', 'Doctrine sections that list this case as a key case', dc, 3)}
        ${grp('Flashcards', 'Flashcard decks with cards on this case', fc, 2)}`;
      el.hidden = false;
    }).catch(() => {});
  }

  function renderCase(S, id, K, I, AI, params) {
    caseMap(S);
    const dk = (K && K.cases.find(e => e.id === id || id.endsWith('/' + e.d))) || null;
    let c = caseById.get(id);
    if (!c && dk) c = { id: dk.id, n: dk.n, t: dk.t, d: dk.d, q: dk.q, ds: dk.ds, pending: true };
    if (!c) return viewNotFound();
    show('case', c);
    const pend = dk && !c.dec ? dk : null;
    // tabs: the overview (summary, opinions, briefs, audio); the authorities the briefs rely on, ranked by discussion; and,
    // for pending cases, the predicted outcome. Switching tabs does not re-render the page, so argument audio keeps playing.
    const adk = (AI && (AI[c.id] || (pend && AI[pend.id]))) || null;
    const hasParties = c.s !== 1 || ((window.PARTIES_INDEX || []).includes(String(c.t)));
    const hasMedia = true;   // the case pages row is always there; podcasts, coverage and newspapers when found
    // official transcripts name the justice speaking from October Term 2004 on (app-argument.js, build_argument_analysis.py)
    const hasArg = +c.t >= 2004 && !!(c.tr || (pend && pend.tr));
    const hasOp = !!(window.LC_OPINION && window.LC_OPINION.has(c.id));   // integrated opinion text (app-opinion.js)
    const TABS = [['', 'Overview'], hasOp ? ['opinion', 'Opinion'] : null, ['citations', 'Citations'], window.LexNetwork ? ['network', 'Network'] : null, adk || hasOp ? ['authorities', 'Authorities'] : null, hasParties ? ['parties', 'Parties & advocates'] : null, hasArg ? ['argument', 'Oral argument'] : null, hasMedia ? ['media', 'In the media'] : null, pend ? ['prediction', 'Predicted outcome'] : null].filter(Boolean);
    let tab = (params && params.get('tab')) || '';
    if (!TABS.some(t => t[0] === tab)) tab = '';
    const tabHref = k => `#/case/${c.id}${k ? '?tab=' + k : ''}`;
    app.innerHTML = `<div class="fade-in"><div class="article${tab ? ' article-wide' : ''}" id="case-article">
      <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a>${pend ? '<span>/</span><a href="#/docket">Current docket</a>' : c.y ? `<span>/</span><a href="${hashFor('scotus', { era: (ERAS.find(e => c.y >= e.from && c.y < e.to) || {}).id })}">${c.y}</a>` : ''}</div>
        <h1>${esc(c.n)}</h1>
        <div class="publine">${bothCits(c) ? esc(bothCits(c)) + ' · ' : ''}${c.dec ? 'Decided ' + esc(fmtDate(c.dec)) : 'October Term ' + esc(c.t)}${c.d && c.d !== 'None' ? ' · No. ' + esc(c.d) : ''}${pend && pend.lower ? ' · from the ' + esc(pend.lower) : ''}</div>
        ${(X => X.length ? `<p class="case-samepage">Also at ${esc(usCit(c))}: ${X.map(x => `<a href="#/case/${esc(x.id)}">${esc(x.n)}</a>${x.dec && x.dec !== c.dec ? ` (${esc(fmtDate(x.dec))})` : ''}`).join('; ')}</p>` : '')(casesAt(S.cases, c).filter(x => x.id !== c.id))}
        <div class="case-acts"><div id="case-cb" class="cb-case-row"></div><div id="case-cite"></div></div>
        <div id="case-overruled"></div>
        <div id="case-override"></div>
        <div id="case-citator"></div>
        <div id="case-issues" class="cit-issues-row"></div>
        ${pend ? `<div class="pending-banner status-${docketStatus(pend).k}"><b>Pending</b><span>${esc(docketStatus(pend).label)}</span></div>` : ''}
        ${TABS.length > 1 ? `<div class="subtabs case-tabs" role="tablist">${TABS.map(([k, l]) => `<a href="${esc(tabHref(k))}" data-tab="${k}" role="tab" aria-selected="${k === tab}" class="${k === tab ? 'on' : ''}">${l}</a>`).join('')}</div>` : ''}
        ${adk || hasOp ? `<div class="case-panel" data-panel="authorities"${tab === 'authorities' ? '' : ' hidden'}>${hasOp ? '<div id="case-toa"><p class="muted-line"><span class="spinner sm"></span> Reading the opinion’s citations…</p></div>' : ''}${adk ? `<div id="case-au">${hasOp ? '<h2 class="au-h">In the merits briefs</h2>' : ''}<p class="muted-line"><span class="spinner sm"></span> Loading the authorities…</p></div>` : ''}</div>` : ''}
        ${hasMedia ? `<div class="case-panel" data-panel="media"${tab === 'media' ? '' : ' hidden'}><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div>` : ''}
        ${hasParties ? `<div class="case-panel" data-panel="parties"${tab === 'parties' ? '' : ' hidden'}><p class="muted-line"><span class="spinner sm"></span> Loading the parties and advocates…</p></div>` : ''}
        ${hasArg ? `<div class="case-panel" data-panel="argument"${tab === 'argument' ? '' : ' hidden'}></div>` : ''}
        ${pend ? `<div class="case-panel" data-panel="prediction"${tab === 'prediction' ? '' : ' hidden'}><div id="case-prediction"><p class="muted-line"><span class="spinner sm"></span> Loading the prediction…</p></div></div>` : ''}
        ${hasOp ? `<div class="case-panel" data-panel="opinion"${tab === 'opinion' ? '' : ' hidden'}></div>` : ''}
        ${window.LexNetwork ? `<div class="case-panel" data-panel="network"${tab === 'network' ? '' : ' hidden'}></div>` : ''}
        <div class="case-panel" data-panel="citations"${tab === 'citations' ? '' : ' hidden'}>
        <div class="panel" id="case-citing" hidden></div>
        <div class="panel" id="case-precedents"><h4>Precedents</h4>
          <div id="prec-body"><p class="muted-line" style="font-size:13px"><span class="spinner sm"></span> Loading…</p></div>
        </div>
        <div id="case-ftcites"></div>
        <div id="case-circuit"></div>
        <div id="case-together"></div>
        <a class="btn btn-ghost btn-sm cc-compare-link" href="${esc(hashFor('compare', { a: c.id }))}">Compare with another case</a>
        <a class="btn btn-ghost btn-sm cc-compare-link" href="${esc(hashFor('circuits/compare', { case: c.id }))}">Compare circuits citing this case</a>
        <a class="btn btn-ghost btn-sm cc-compare-link" href="#/scholarship?f=${encodeURIComponent('c:' + c.id)}">Scholarship map: articles and scholars on this case</a>
        <div id="case-articles"></div>
        </div>
        <div class="case-panel" data-panel=""${tab ? ' hidden' : ''}>
        ${c.ds ? `<div class="abstract plain">${esc(c.ds)}</div>` : ''}
        ${!pend && adk ? '<div id="case-briefs"></div>' : ''}
        ${pend ? `<h2>Briefs & filings</h2>
          <div class="briefs">
            ${pend.qp ? `<a class="brief brief-qp" href="${esc(pend.qp)}" target="_blank" rel="noopener"><b>Questions presented</b><span>The legal questions the Court agreed to decide</span><em>PDF ↗</em></a>` : ''}
            ${(() => {
              // merits briefs (after cert was granted) first, in filing order; then the cert-stage filings
              const g = pend.granted || '';
              const certStage = b => ['petition', 'opposition'].includes(b.k) || (b.k === 'reply' && g && b.date && b.date < g);
              const ORDER = { petitioner: 1, appendix: 2, 'united-states': 3, respondent: 4, reply: 5 };
              const merits = pend.briefs.filter(b => !certStage(b)).sort((a, b) => (a.date || '').localeCompare(b.date || '') || (ORDER[a.k] || 9) - (ORDER[b.k] || 9));
              const cert = pend.briefs.filter(certStage);
              const tile = (b, label) => `<a class="brief" href="${esc(b.url)}" target="_blank" rel="noopener"><b>${esc(label || BRIEF_LABEL[b.k] || b.k)}</b><span>${esc(b.label)}</span><em>${b.date ? esc(fmtDate(b.date)) + ' · ' : ''}PDF ↗</em></a>`;
              return merits.map(b => tile(b)).join('') + (cert.length ? `</div><div class="brief-sub">Certiorari stage</div><div class="briefs">${cert.map(b => tile(b, b.k === 'reply' ? 'Reply to brief in opposition' : null)).join('')}` : '');
            })()}
          </div>
          ${pend.amici.length ? `<details class="amici"><summary>${pend.amici.length} amicus brief${pend.amici.length === 1 ? '' : 's'}</summary><ul>${pend.amici.map(a => `<li><a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.who)}</a>${a.side ? ` <span>supporting ${esc(a.side)}</span>` : ''}${a.date ? ` <em>${esc(fmtDate(a.date))}</em>` : ''}</li>`).join('')}</ul></details>` : ''}
          <p class="attrib">Filings from the <a href="${esc(pend.docket)}" target="_blank" rel="noopener" style="color:var(--accent)">Supreme Court docket for No. ${esc(pend.d)}</a>.</p>` : ''}
        <div class="actions">
          ${c.pdf ? `<a class="btn btn-primary" href="${esc(c.pdf)}" target="_blank" rel="noopener">Opinion PDF ↗</a>` : ''}
          ${c.tr ? `<a class="btn btn-ghost" href="${esc(c.tr)}" target="_blank" rel="noopener">Transcript at supremecourt.gov ↗</a>` : ''}
          ${!c.tr && pend && pend.tr ? `<a class="btn btn-primary" href="${esc(pend.tr)}" target="_blank" rel="noopener">Transcript at supremecourt.gov ↗</a>` : ''}
          ${pend ? `<a class="btn btn-ghost" href="${esc(pend.docket)}" target="_blank" rel="noopener">Docket ↗</a>` : ''}
          ${c.ju ? `<a class="btn btn-ghost" href="${esc(c.ju)}" target="_blank" rel="noopener">Full text on Justia ↗</a>` : ''}
          ${c.s === 1 ? '' : `<a class="btn btn-ghost" href="https://www.oyez.org/cases/${esc(c.id)}" target="_blank" rel="noopener">Oyez ↗</a>`}
        </div>
        ${c.h ? `<h2>Holding <small>(supremecourt.gov)</small></h2><div class="callout">${esc(c.h)}</div>` : ''}
        <div id="case-described" hidden></div><div id="case-revisions" hidden></div>
        <div id="case-live"><h2>Case summary</h2><p class="muted-line"><span class="spinner sm"></span> Loading facts, question and conclusion from Oyez…</p></div>
        <div id="case-audio"></div>
        <section id="case-connected" hidden></section>
        </div>
      </div>
      <aside id="case-aside"${tab ? ' hidden' : ''}>
        <div class="panel"><h4>Details</h4><dl class="kv">
          ${c.cit ? `<dt>Citation</dt><dd>${esc(bothCits(c))}</dd>` : ''}
          <dt>Term</dt><dd>${esc(c.t)}</dd>
          ${c.d ? `<dt>Docket</dt><dd>${esc(c.d)}</dd>` : ''}
          ${c.dec ? `<dt>Decided</dt><dd>${esc(fmtDate(c.dec))}</dd>` : ''}
          ${(() => { const m = I && I.c[c.id]; return m ? `<dt>Impact</dt><dd title="${esc(impactTitle(m))}"><b>${fmt(m[2])}</b> later Supreme Court citations${m[3] ? '<span class="muted-line" style="font-size:12px">From CourtListener (Free Law Project)</span>' : `<div class="impact-meter"><i style="width:${Math.max(4, Math.round(m[1] * 100))}%"></i></div><span class="muted-line" style="font-size:12px">Top ${topPct(m)}% of American cases by citation PageRank</span>`}</dd>` : ''; })()}
          <dt>Areas</dt><dd>${(c.tg || []).map(t => `<a class="tag" href="${hashFor('scotus', { tag: t })}">${esc(topicById[t]?.name || t)}</a>`).join(' ') || '—'}</dd>
        </dl><div id="case-below" hidden></div><div id="case-usc" hidden></div><div id="case-subj" hidden></div><div id="case-vote"></div></div>
        <div class="panel lrn-panel" id="case-doctrines" hidden></div>
        <div class="panel lrn-panel" id="case-learn" hidden></div>
        <div class="panel" id="case-papers" hidden></div>
        <div class="panel" id="case-opinions" hidden><h4>Opinions</h4><ul class="mini-list"></ul></div>
        <div class="panel"><h4>Find articles</h4><a class="link-arrow" href="${hashFor('search', { q: '"' + c.n.replace(/\s*\(\d\)$/, '') + '"' })}">Search the index for this case →</a></div>
        <div class="panel lrn-panel" id="case-analogues" hidden></div>
      </aside>
    </div></div>`;

    if (window.LexCasebooks) LexCasebooks.mountCase(document.getElementById('case-cb'), c);   // "Add to casebook" (app-casebooks.js)
    // the historical analogue finder's subjects that name this case as a leading case (data/analogue-links.js)
    { const el = document.getElementById('case-analogues'), tk = routeToken;
      loadData('analogue-links', 'ANALOGUE_LINKS').then(X => {
        const ids = X && X.c[c.id];
        if (!ids || tk !== routeToken || !el || !el.isConnected) return;
        el.innerHTML = `<h4 title="Subjects of the historical analogue finder that list this case as a leading case">Historical laws</h4>
          <ul class="mini-list">${ids.filter(k => X.s[k]).map(k => `<li><a class="t" href="${hashFor('analogues', { s: k })}">${esc(X.s[k][0])}</a><div class="m">${fmt(X.s[k][1])} founding-era enactment${X.s[k][1] === 1 ? '' : 's'}</div></li>`).join('')}</ul>
          <p class="muted-line" style="font-size:12px;margin:6px 0 0">From the <a href="#/analogues">historical analogue finder</a>, which sorts the founding-era enactments by subject.</p>`;
        el.hidden = false;
      }).catch(() => {});
    }
    // "Copy citation" in Bluebook form (app-bluebook.js); a selection in the Opinion tab adds a pin cite. When the case list
    // has no U.S. Reports cite yet, the opinion file's cite (preliminary print) is used once it loads.
    let usCite = usCit(c);
    const citeFor = (pin, rep) => window.LexCite && LexCite.scotus(c, { pin, cite: rep || usCite });
    if (window.LexCite) {
      if (window.LexCite.pinSource) LexCite.pinSource = null;
      LexCite.button(document.getElementById('case-cite'), pin => citeFor(pin));
      if (!/^\d+ U\.S\. \d+$/.test(usCite) && hasOp) {
        const tk = routeToken;
        window.LC_OPINION.cite(c.id, { loadScriptOnce }).then(x => {
          if (tk !== routeToken || !/^\d+ U\.S\. \d+$/.test(x)) return;
          usCite = x; LexCite.button(document.getElementById('case-cite'), pin => citeFor(pin));
        }).catch(() => {});
      }
    }
    mountCaseDoctrines(document.getElementById('case-doctrines'), c.id);   // doctrine pages that list the case (data/case-doctrines/)
    mountConnected(document.getElementById('case-connected'), 'case', c.id);   // splits, clauses, reports and opinions that turn on it (data/cx/)
    // how later courts describe the case in the parentheticals of their citations (app-described.js)
    loadScriptOnce('app-described.js').then(() => window.LexDescribed.mount(document.getElementById('case-described'), c.id, 'described')).catch(() => {});
    // the Opinions box: every opinion, its author and first page, opening on the Opinion tab (data/op-who/, build_opinion_authors.py)
    const ownOpinions = !hasOp || !c.y ? Promise.resolve(false) : loadScriptOnce(`data/op-who/${Math.floor(+c.y / 10) * 10}.js`).then(() => {
      const W = (window.OP_WHO || {})[c.id], p = document.getElementById('case-opinions');
      if (!W || !p || !p.isConnected) return false;
      const KIND = { majority: 'Opinion of the Court', joint: 'Joint opinion', plurality: 'Plurality opinion', concurrence: 'Concurrence', dissent: 'Dissent', part: 'Concurring in part, dissenting in part' };
      p.querySelector('ul').innerHTML = W.map(([k, a, pg], i) => `<li><a class="t" href="${esc(tabHref('opinion'))}${i ? '&op=' + i : ''}">${esc(a || KIND[k] || 'Opinion')}</a><div class="m">${[a && k !== 'label' ? esc(KIND[k] || 'Opinion') : '', pg ? `p. ${pg}` : ''].filter(Boolean).join(' · ')}</div></li>`).join('');
      p.hidden = false;
      return true;
    }).catch(() => false);
    mountCaseLearn(document.getElementById('case-learn'), c.id);   // where the case is studied in Learning (data/learn-links.js)
    if (+c.t >= 1970 && +c.t <= 1994) {
      const slot = document.getElementById('case-papers');
      loadData('justice-papers', 'JUSTICE_PAPERS').then(JP => {
        if (!slot || !slot.isConnected || !JP) return;
        const hit = JP.cases && JP.cases[c.id];
        const inBlackmun = +c.t >= 1986 && +c.t <= 1993 && JP.blackmun && JP.blackmun.url;
        if (!hit && !inBlackmun) return;
        const links = [];
        if (hit && hit.powell) links.push(`<li><a href="${esc(hit.powell[0])}" target="_blank" rel="noopener">Powell Papers case file ↗</a><div style="font-size:12px;color:var(--ink-3)">Washington &amp; Lee Univ. School of Law</div></li>`);
        if (inBlackmun) links.push(`<li><a href="${esc(JP.blackmun.url)}" target="_blank" rel="noopener">Blackmun Papers archive (OT1986–1993) ↗</a><div style="font-size:12px;color:var(--ink-3)">Landing page only; legacy per-case PDF index links currently return 404.</div></li>`);
        slot.innerHTML = `<h4>Justices’ papers</h4><ul class="mini-list">${links.join('')}</ul><p style="display:block;color:var(--ink-3);font-size:11.5px;margin:8px 0 0">External links only; neither archive states reuse terms.</p>`;
        slot.hidden = false;
      }).catch(() => {});
    }
    if (+c.t >= 2021 && c.dec) {
      const slot = document.getElementById('case-revisions');
      loadData('opinion-revisions', 'OPINION_REVISIONS').then(records => {
        const r = records[c.id];
        if (!r || !slot.isConnected) return;
        const print = !!r.edits;
        const label = print ? 'Later print · ' + r.edits.length + ' locations' : 'Revised slip opinion · ' + fmtDate(r.date);
        slot.innerHTML = `<details class="callout"><summary style="cursor:pointer"><b>Opinion revisions</b> · ${esc(label)}</summary>
          ${print ? '<ol>' + r.edits.map(line => '<li>' + esc(line) + '</li>').join('') + '</ol>' : '<p>The Court marked changes to the earlier slip opinion in its comparison PDF.</p>'}
          <p><a href="${esc(r.url)}" target="_blank" rel="noopener">${print ? 'Read the Reporter’s Note' : 'View the Court’s redline'} ↗</a></p>
          <small>Selected changes documented by the <a href="https://www.supremecourt.gov/opinions/definitions.aspx" target="_blank" rel="noopener">Supreme Court</a>. Routine formatting changes are omitted.</small></details>`;
        slot.hidden = false;
      }).catch(() => {});
    }
    // the court of appeals decision the Court reviewed (app-circuits.js, data/sc-lower.js)
    { const tk = routeToken; loadScriptOnce('app-circuits.js').then(() => { if (tk === routeToken) window.LexCircuits.mountBelow(document.getElementById('case-below'), c.id); }).catch(() => {}); }
    // U.S. Code sections and federal rules the opinion cites (app-code.js, usc/bycase on the R2 mirror)
    { const tk = routeToken; loadScriptOnce('app-code.js').then(() => { if (tk === routeToken) window.LexCode.mountCase(document.getElementById('case-usc'), 'sc-' + c.id.split('/')[0], c.id); }).catch(() => {}); }
    casePart('case-tags', c.id).catch(() => null).then(CT => {
      const r = CT && CT[c.id], el = document.getElementById('case-subj');
      if (!r || !el) return;
      el.innerHTML = `<div class="subj-note" role="note"><b>AI-tagged</b> subjects from this case's summary; may contain errors.</div>
        <div class="tags">${r.map((x, i) => `<button type="button" class="tag subj" data-i="${i}" aria-expanded="false">${esc(x[0])}</button>`).join('')}</div><p class="subj-why" hidden></p>`;
      el.hidden = false;
      const why = el.querySelector('.subj-why');
      el.querySelectorAll('.subj').forEach(b => b.addEventListener('click', () => {
        const x = r[+b.dataset.i], open = b.getAttribute('aria-expanded') === 'true';
        el.querySelectorAll('.subj').forEach(o => o.setAttribute('aria-expanded', 'false'));
        if (open) { why.hidden = true; return; }
        b.setAttribute('aria-expanded', 'true');
        why.innerHTML = `Picked because the summary says “${esc(x[1])}”. <a href="${hashFor('scotus', { sub: x[0] })}">More cases tagged ${esc(x[0])} →</a>`;
        why.hidden = false;
      }));
      el.querySelectorAll('.subj').forEach((b, i) => b.title = `The summary says: “${r[i][1]}”`);
    });
    const token = routeToken;
    const showScholarship = () => {
      const el = document.getElementById('case-articles');
      el.innerHTML = '<p class="muted-line" role="status">Loading articles…</p>';
      ensureArticles().then(() => {
        if (token !== routeToken) return;
        const caseName = c.n.toLowerCase().replace(/\s*\(\d\)$/, '');
        const relatedArticles = caseName.length < 10 ? [] : articles.filter(a => a._t.includes(caseName) || a._ab.includes(caseName))
          .sort((x, y) => (y.c ?? -1) - (x.c ?? -1)).slice(0, 6);
        el.innerHTML = relatedArticles.length ? `<h2>Secondary sources: law review articles discussing this case</h2><div class="cards">${relatedArticles.map(a => card(a)).join('')}</div>` : '';
        loadXL('case', parseInt(String(c.y || '').slice(0, 4), 10)).then(XC => {
          const x = XC && XC[c.id], el = document.getElementById('case-articles');
          if (!x || token !== routeToken || !el) return;
          const named = (x.a || []).map(([aid]) => byId.get(aid)).filter(Boolean);
          const cited = (x.ct || []).map(([aid, k]) => [byId.get(aid), k]).filter(([b]) => b);
          const groups = {}; for (const [b, k] of cited) (groups[k] = groups[k] || []).push(b);
          el.innerHTML = (cited.length ? `<h2>Law review articles cited by the Court</h2>${['majority', 'opinion', 'concurrence', 'separate', 'dissent'].filter(k => groups[k]).map(k => `<div class="prec-h" style="margin:10px 0 6px">${OPINION_KIND[k]}</div><div class="cards">${groups[k].map(b => card(b)).join('')}</div>`).join('')}<p class="attrib">Citations in the text of the opinions (Caselaw Access Project, Harvard Law School Library).</p>` : '')
            + (named.length ? `<h2>Secondary sources: law review articles discussing this case</h2><div class="cards">${named.slice(0, 6).map(b => card(b)).join('')}</div>${named.length > 6 ? `<p class="muted-line" style="font-size:13px">${fmt(named.length)} articles in the index name this case in the title, abstract or keywords; the strongest matches shown. <a href="${hashFor('search', { q: '"' + c.n.replace(/\s*\(\d\)$/, '') + '"' })}" style="color:var(--accent)">Search them all →</a></p>` : ''}` : el.innerHTML);
        }).catch(() => {});
        loadFT('case', parseInt(String(c.y || '').slice(0, 4), 10)).then(FC => {
          const xs = ((FC && FC[c.id]) || []).map(([aid, n]) => [byId.get(aid), n]).filter(([b]) => b), el = document.getElementById('case-ftcites');
          if (!xs.length || token !== routeToken || !el) return;
          const total = xs.reduce((t, [, n]) => t + n, 0);
          el.innerHTML = `<h2>Secondary sources: cited in law reviews</h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">Cited ${fmt(total)} time${total === 1 ? '' : 's'} across ${fmt(xs.length)} indexed article${xs.length === 1 ? '' : 's'} with full text. Most citations appear first.</p><div class="cards">${xs.slice(0, 6).map(([b]) => card(b)).join('')}</div>`;
        }).catch(() => {});
      }, () => {
        if (token !== routeToken) return;
        el.innerHTML = '<button class="btn btn-ghost">Retry loading articles</button>';
        el.querySelector('button').onclick = showScholarship;
      });
    };
    // Precedents panel (scripts/build_precedents.py, one file per year): what the opinion cites, the later decisions
    // citing it, related decisions (shared citations), overruled by / overrules; Oyez's "discussed" cases are merged in.
    let precRec = null, precLoaded = false, precFull = false, oyezCited = [];
    const precLine = x => { const k = x && caseById.get(x[0]); return k ? precedentItem(k) : `<li><span class="t">${esc(x[1])}</span>${x[2] ? `<div class="m">${esc(x[2])}</div>` : ''}</li>`; };
    let OVX = null;   // data/overruled.js (scripts/build_overruled.py)
    const ovPairs = () => { const ix = OVX ? ovIndex(OVX) : null; return { ob: (ix && ix.ob.get(c.id)) || [], ov: (ix && ix.ov.get(c.id)) || [] }; };
    function drawOvBanner() {
      const flag = document.getElementById('case-overruled');
      loadData('overrides', 'OVERRIDES').then(OV => {
        const el = document.getElementById('case-override');
        const r = OV && OV.cases && OV.cases[c.id];
        if (!el || !r || token !== routeToken) return;
        const [law, cite, dt, url, uscs, summary, scope] = r;
        const uLinks = (uscs || []).map(u => { const [t, k] = u.split('/'); return `<a href="#/code/${esc(t)}/${esc(k)}">${esc(t)} U.S.C. § ${esc(k)}</a>`; }).join(', ');
        el.innerHTML = `<div class="code-hold" role="note" aria-label="Congressional response">
          <h4>${esc(scope)} · <a href="${esc(url)}" target="_blank" rel="noopener">${esc(law)} ↗</a> <small>(${esc(cite)}, enacted ${esc(fmtDate(dt))})</small></h4>
          <p>${esc(summary)}</p>
          <p style="display:block;color:var(--ink-3);font-size:12.5px;margin:4px 0 0;line-height:1.45">${uLinks ? `Affected U.S. Code: ${uLinks} · ` : ''}Source: <a href="${esc(url)}" target="_blank" rel="noopener">GovInfo public law text ↗</a> (seed list: Christiansen &amp; Eskridge, 92 Tex. L. Rev. 1317 (2014)).</p>
        </div>`;
      }).catch(() => {});
      if (!flag || token !== routeToken || !OVX) return;
      const { ob, ov } = ovPairs();
      const more = ' <a class="ov-all" href="#/overruled">All overruled precedents →</a>';
      flag.innerHTML = (ob.length ? `<div class="pending-banner overruled${ob.every(p => p.p) ? ' inpart' : ''}"><b>${ob.every(p => p.p) ? 'Overruled in part' : 'Overruled'}</b><span>Overruled ${ob.map(p => (p.p ? 'in part by ' : 'by ') + ovCase(p.g) + ovMark(p) + (p.via ? `, as ${ovCase(p.via)} states: <q>${esc(p.q)}</q>` : '')).join('; ')}.${more}</span></div>` : '')
        + (ov.length ? `<div class="pending-banner overrules"><b>Overrules</b><span>This decision overruled ${ov.map(p => ovCase(p.o) + (p.p ? ' (in part)' : '') + ovMark(p)).join('; ')}.${ob.length ? '' : more}</span></div>` : '')
        + (OVX.rep || []).filter(r => r.c[0] === c.id).map(r => `<div class="pending-banner repud"><b title="${esc(OV_DOT.d[1])}">Repudiated</b><span>${r.s ? `Repudiated by ${r.by.map(ovCase).join('; ')}, which says so in its own words; never expressly overruled.` : `Repudiated (per Constitution Annotated): ${esc(r.k.toLowerCase())}${r.by.length ? ' by ' + r.by.map(ovCase).join('; ') : ''}.`} <q>${esc(r.q)}</q> <a class="ov-all" href="#/overruled">Details →</a></span></div>`).join('')
        + (!ob.length && !ov.length && OVX.flag.includes(c.id) ? `<div class="pending-banner overrules"><b>Precedent</b><span>The Supreme Court Database codes this decision as altering an earlier precedent, though no specific overruled case is named in the source tables.${more}</span></div>` : '');
    }
    function drawPrecedents() {
      const el = document.getElementById('prec-body');
      if (!el || token !== routeToken || !precLoaded) return;
      const r = precRec || {}, ids = xs => (xs || []).map(i => caseById.get(i)).filter(Boolean);
      const group = (h, items, more) => items.length ? `<div class="prec-group"><div class="prec-h">${h}</div><ul class="mini-list">${items.join('')}</ul>${more ? `<p class="muted-line" style="font-size:12px;margin:4px 0 0">${more}</p>` : ''}</div>` : '';
      const ovp = ovPairs(), relied = ids(r.c), seen = new Set([...relied.map(x => x.id), ...ovp.ob.map(p => p.g[0]), ...ovp.ov.map(p => p.o[0])].filter(Boolean));
      const discussed = oyezCited.filter(x => !seen.has(x.id));
      // ranking related decisions by their words needs the full list; on the lite list it is fetched once the reader comes
      // to this part of the page
      const wait = !r.r && S.lite && !window.SCOTUS;
      if (wait && !el.dataset.wait) {
        el.dataset.wait = 1;
        const go = () => loadData('scotus', 'SCOTUS').catch(() => { precFull = true; }).then(() => drawPrecedents());
        if (window.IntersectionObserver) { const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); go(); } }, { rootMargin: '300px' }); io.observe(el); } else go();
      }
      const related = r.r ? ids(r.r) : S.lite && !window.SCOTUS ? [] : similarCases(window.SCOTUS || S, c).filter(x => !seen.has(x.id)).map(x => caseById.get(x.id) || x);
      el.innerHTML = [
        group('Overruled by', ovp.ob.map(p => precLine(p.g))),
        group('Overrules', ovp.ov.map(p => precLine(p.o))),
        group('Precedents relied on', relied.map(precedentItem), r.cn > relied.length ? `${fmt(r.cn)} Supreme Court decisions cited in all; those most closely related to this case shown.` : ''),
        group(relied.length ? 'Also discussed (Oyez)' : 'Discussed in this case', discussed.slice(0, 8).map(precedentItem)),
        group('Later decisions citing it', ids(r.b).map(precedentItem), r.bn > (r.b || []).length ? `${fmt(r.bn)} later Supreme Court decisions in all; those most closely related to this case shown.` : ''),
        group('Related decisions', related.slice(0, 6).map(precedentItem))
      ].join('') + (wait && !precFull ? '<p class="muted-line" style="font-size:13px"><span class="spinner sm"></span> Finding related decisions…</p>' : '') || '<p class="muted-line" style="font-size:13px">No related decisions found.</p>';
      if (r.c || r.b || r.r) el.insertAdjacentHTML('beforeend', '<p class="attrib" style="font-size:11.5px">From the citation graph of the Caselaw Access Project (Harvard Law School Library); related decisions share cited precedents or are cited together. Overrulings: see <a href="#/overruled">Overruled precedents</a>.</p>');
    }
    {
      const decade = parseInt(String(c.y || '').slice(0, 4), 10);   // one file per year
      loadData('precedents-index', 'PRECEDENTS_INDEX').catch(() => []).then(ix => (ix || []).includes(String(decade)) ? loadScriptOnce(`data/precedents/${decade}.js`).catch(() => {}) : null)
        .then(() => { precRec = (window.PRECEDENTS || {})[c.id] || null; precLoaded = true; drawPrecedents(); });
    }
    loadData('overruled', 'OVERRULED').then(O => { OVX = O; drawOvBanner(); drawPrecedents(); }).catch(() => {});
    if (window.LexCitator) LexCitator.mountCase(c, caseById, () => token === routeToken, topicById);   // treatment flag, citing list, legal-issue chips (app-citator.js)
    if (window.LexFlags) LexFlags.mountCase(c, caseById, () => token === routeToken);   // relies on overruled precedent, follow this case (app-flags.js)
    casePart('votes', c.id).then(V => {
      const ve = document.getElementById('case-vote'); const r = V && V.c[c.id];
      if (token !== routeToken || !ve || !r || ve.dataset.src) return;
      ve.dataset.src = 'scdb';
      ve.innerHTML = voteHtml({ m: r[0], n: r[1], maj: r[2].map(([i, f]) => [V.j[i], f]), min: r[3].map(([i, f]) => [V.j[i], f]), eq: r[5] ? r[5].map(i => V.j[i]) : null },
        r[4] === 2 ? `<a href="https://www.oyez.org/cases/${esc(c.id)}" target="_blank" rel="noopener">Oyez</a>` : r[4] ? `the Court's opinion${c.pdf ? ` (<a href="${esc(c.pdf)}" target="_blank" rel="noopener">PDF</a>)` : ''}` : '<a href="http://scdb.wustl.edu/" target="_blank" rel="noopener">Supreme Court Database</a>');
    }).catch(() => {});
    // Oyez's live record (summary, votes, audio; parties and advocates for the Parties tab)
    const oyezP = c.s === 1 ? Promise.resolve(null) : fetch(`https://api.oyez.org/cases/${c.id}`).then(r => r.ok ? r.json() : null).catch(() => null);
    const loaded = {};
    const showTab = k => {
      app.querySelectorAll('.case-tabs [data-tab]').forEach(a => { const on = a.dataset.tab === k; a.classList.toggle('on', on); a.setAttribute('aria-selected', String(on)); });
      app.querySelectorAll('.case-panel').forEach(p => { p.hidden = p.dataset.panel !== k; });
      document.getElementById('case-article').classList.toggle('article-wide', !!k);
      document.getElementById('case-aside').hidden = !!k;
      if (loaded[k]) return;
      loaded[k] = true;
      if (k === 'citations') {
        showScholarship();
        loadScriptOnce('app-compare.js').then(() => { if (token === routeToken) window.LexCompare.mount(document.getElementById('case-together'), c.id); }).catch(() => {});
        loadScriptOnce('app-circuits.js').then(() => { if (token === routeToken) window.LexCircuits.mountCited(document.getElementById('case-circuit'), c.id); }).catch(() => {});
      }
      if (k === 'network') {
        if (window.LexNetwork) LexNetwork.mountCase(app.querySelector('[data-panel="network"]'), c);
      } else if (k === 'opinion') {
        if (window.LC_OPINION) {
          const panel = app.querySelector('[data-panel="opinion"]');
          panel.innerHTML = '<p class="muted-line">Loading the opinion…</p>';
          // A failed bibliography request should not prevent reading the opinion.
          loadScriptOnce('data/op-articles.js').catch(() => {}).then(() => {   // the articles opinions cite (build_article_shortrefs.py)
            if (token === routeToken) window.LC_OPINION.show(panel, c, { hashFor, cases: S.cases, caseById: id => caseById.get(id), articles: window.ARTICLE_SUB?.op || [], loadScriptOnce, loadData, citeFor, toaHref: tabHref('authorities') });
          });
        }
      } else if (k === 'authorities') {
        if (hasOp) mountTOA(document.getElementById('case-toa'), c, S, () => token === routeToken);
        if (adk) {
          const el = document.getElementById('case-au'), h = hasOp ? '<h2 class="au-h">In the merits briefs</h2>' : '';
          loadAuth(adk).then(A => { if (token === routeToken) { el.innerHTML = h + '<div></div>'; renderAuthorities(el.lastChild, A, c); } })
            .catch(e => { if (token === routeToken) el.innerHTML = `${h}<p class="muted-line">${esc(e.message)}.</p>`; });
        }
      } else if (k === 'media') {
        const el = app.querySelector('[data-panel="media"]');
        // cases in the media index load their term's file; every case gets its case pages row regardless (and a file
        // that fails to load just leaves that row)
        const draw = M => { if (token === routeToken) renderMedia(el, M, c); };
        loadData('media-index', 'MEDIA_INDEX').catch(() => []).then(MI => {
          if (token !== routeToken) return;
          if ((MI || []).includes(c.id)) loadScriptOnce(`data/media/${c.t}.js`).then(() => draw((window.MEDIA || {})[c.id])).catch(() => draw(null));
          else draw(null);
        });
      } else if (k === 'parties') {
        const el = app.querySelector('[data-panel="parties"]');
        const pp = (window.PARTIES_INDEX || []).includes(String(c.t)) ? loadScriptOnce(`data/parties/${c.t}.js`).then(() => (window.PARTIES || {})[c.id] || null).catch(() => null) : Promise.resolve(null);
        Promise.all([pp, oyezP]).then(([P, d]) => { if (token === routeToken) renderParties(el, P, d, c, pend); });
      } else if (k === 'argument') {
        const el = app.querySelector('[data-panel="argument"]');
        loadScriptOnce('app-argument.js').then(() => { if (token === routeToken) window.LexArgument.mountCase(el, c, pend); })
          .catch(() => { if (token === routeToken) el.innerHTML = '<p class="muted-line">The argument analysis could not be loaded.</p>'; });
      } else if (k === 'prediction') {   // pending case: per-justice predicted votes and split odds (app-stats.js, data/models.js)
        Promise.all([ext(), loadData('models', 'MODELS'), loadData('justices', 'JUSTICES')])
          .then(([X, M, J]) => { const el = document.getElementById('case-prediction'); if (token === routeToken && el) { X.casePrediction(el, c.id, M, J); if (!el.innerHTML) el.innerHTML = '<p class="muted-line">The model has no prediction for this case yet (it needs the questions presented and the docket facts).</p>';
            // the forecasts frozen for this case so far (app-forecasts.js, data/forecasts.js)
            loadScriptOnce('app-forecasts.js').then(() => { if (token === routeToken && el.isConnected) window.LexForecasts.caseHistory(el, c.id, J); }).catch(() => {}); } })
          .catch(() => { const el = document.getElementById('case-prediction'); if (el) el.innerHTML = '<p class="muted-line">The prediction could not be loaded.</p>'; });
      }
    };
    app.querySelectorAll('.case-tabs [data-tab]').forEach(a => a.addEventListener('click', e => {
      e.preventDefault();
      history.replaceState(null, '', a.getAttribute('href'));
      lastRoute = { path: location.hash.replace(/^#\/?/, '').split('?')[0], params: new URLSearchParams(a.getAttribute('href').split('?')[1] || '') };
      showTab(a.dataset.tab);
    }));
    showTab(tab);
    if (!pend && adk) loadAuth(adk).then(A => {
      const el = document.getElementById('case-briefs');
      if (token !== routeToken || !el || !A.briefs.length) return;
      el.innerHTML = `<h2>Merits briefs</h2>${briefTiles(A.briefs)}<p class="attrib">From ${briefSource(A)}. What the briefs cite, and the cases and statutes that matter most: <a href="${esc(tabHref('authorities'))}" data-goto-tab="authorities" style="color:var(--accent)">Authorities →</a></p>`;
      el.querySelector('[data-goto-tab]').addEventListener('click', e => { e.preventDefault(); app.querySelector('.case-tabs [data-tab="authorities"]').click(); window.scrollTo({ top: 0 }); });
    }).catch(() => {});
    if (c.s === 1) {   // not in Oyez: listed from the Supreme Court Database or, for the newest Terms, the Court's own list of opinions
      const scdb = '<a href="http://scdb.wustl.edu/" target="_blank" rel="noopener">Supreme Court Database</a> (Spaeth et al.)';
      const where = [c.pdf && `<a href="${esc(c.pdf)}" target="_blank" rel="noopener">in the ${/supremecourt\.gov/.test(c.pdf) ? 'Court’s PDF' : '<i>United States Reports</i>'}</a>`, c.ju && `<a href="${esc(c.ju)}" target="_blank" rel="noopener">on Justia</a>`].filter(Boolean).join(' or ');
      document.getElementById('case-live').innerHTML = `<p class="muted-line">${c.eq ? 'The judgment below was affirmed by an equally divided Court, which sets no precedent. ' : ''}This case is listed from ${/^scdb\//.test(c.id) ? 'the ' + scdb + ', which records its name, citation, date and votes' : 'the <a href="https://www.supremecourt.gov/opinions/opinions.aspx" target="_blank" rel="noopener">Supreme Court’s own list of opinions</a>'}. ${c.h ? '' : 'No summary is available. '}${where ? `Read the opinion ${where}.` : ''}</p>`;
      headnotes(document.getElementById('case-live'), c);
      courtWords(document.getElementById('case-live'), c);
      aiBrief(document.getElementById('case-live'), c);
      if (c.arg && !hasArgAudio(c)) document.getElementById('case-audio').innerHTML = '<p class="muted-line">No argument recording exists: the Court began recording oral arguments in October 1955.</p>';
      else if (hasArgAudio(c)) clAudio();
      return;
    }
    // CourtListener's copies of the Court's argument recordings: used when Oyez's live record has no argument audio or Oyez is unreachable
    function clAudio() {
      loadScriptOnce('data/cl_audio.js').then(() => {
        const recs = (window.CL_AUDIO || {})[c.id], el = document.getElementById('case-audio');
        if (!recs || !recs.length || token !== routeToken || !el) return;
        mountAudio(el, recs.map(r => ({ kind: 'Oral argument', title: fmtDate(r.d) + ' (recording via CourtListener)', direct: r.mp3 })), c);
        el.insertAdjacentHTML('beforeend', `<p class="attrib">Recording by the Supreme Court of the United States, from <a href="${esc(recs[0].url)}" target="_blank" rel="noopener">CourtListener</a> (Free Law Project). No synchronized transcript.</p>`);
      }).catch(() => {});
    }
    oyezP.then(d => { if (!d) throw new Error('no Oyez record');
      if (token !== routeToken) return;
      const live = document.getElementById('case-live');
      live.innerHTML = [
        d.facts_of_the_case ? `<h2>Facts of the case</h2><div class="prose-sm">${htmlParas(d.facts_of_the_case)}</div>` : '',
        d.question ? `<h2>Question</h2><div class="prose-sm">${htmlParas(d.question)}</div>` : '',
        d.conclusion ? `<h2>Conclusion</h2><div class="prose-sm">${htmlParas(d.conclusion)}</div>` : ''
      ].join('') || '<p class="muted-line">Oyez has no written summary for this case.</p>';
      if (!d.facts_of_the_case && !d.conclusion) { headnotes(live, c); courtWords(live, c); aiBrief(live, c); }
      if (d.facts_of_the_case || d.conclusion) { syllabusBeside(live, c); courtWords(live, c); }
      live.insertAdjacentHTML('beforeend', '<p class="attrib">Summary text © Oyez (oyez.org), used under <a href="https://creativecommons.org/licenses/by-nc/4.0/" target="_blank" rel="noopener">CC BY-NC 4.0</a>.</p>');
      statutify([app.querySelector('.article .abstract'), app.querySelector('.article .callout'), live]);
      // precedents named in Oyez's summary, plus Oyez's own related-case links
      const plain = [d.facts_of_the_case, d.question, d.conclusion].map(h => h ? new DOMParser().parseFromString(h, 'text/html').body.textContent : '').join(' ');
      const cited = citedCases(S, plain, c.id);
      for (const r of d.related_cases || []) { const rid = ((r && r.href) || '').match(/\/cases\/(.+)$/); const x = rid && caseById.get(rid[1]); if (x && x.id !== c.id && !cited.includes(x)) cited.push(x); }
      oyezCited = cited; drawPrecedents();
      const dec = (d.decisions || [])[0];
      if (dec && dec.majority_vote != null) {
        const ve = document.getElementById('case-vote');
        if (ve.dataset.src === 'scdb') { const f = ve.querySelector('.vote-for'); if (f && dec.winning_party) f.textContent = 'for ' + dec.winning_party; }
        else { ve.dataset.src = 'oyez'; ve.innerHTML = voteHtml(oyezVote(dec), `<a href="https://www.oyez.org/cases/${esc(c.id)}" target="_blank" rel="noopener">Oyez</a>`); }
      }
      const ops = (d.written_opinion || []).filter(o => o && o.type);
      if (ops.length) ownOpinions.then(own => {
        const p = document.getElementById('case-opinions');
        if (own || !p) return;
        p.hidden = false;
        p.querySelector('ul').innerHTML = ops.map(o => `<li><a class="t" href="${esc(o.justia_opinion_url || c.ju || '#')}" target="_blank" rel="noopener">${esc(o.type.label)}</a><div class="m">${esc(o.judge_full_name || 'Per curiam')}</div></li>`).join('');
      });
      const media = [...(d.oral_argument_audio || []).map(m => ({ ...m, kind: 'Oral argument' })), ...(d.opinion_announcement || []).map(m => ({ ...m, kind: 'Opinion announcement' }))].filter(m => m && m.href && !m.unavailable);
      if (media.length) mountAudio(document.getElementById('case-audio'), media, c);
      else courtAudioFallback();
    }).catch(() => {
      if (token !== routeToken) return;
      document.getElementById('case-live').innerHTML = `${c.q ? `<h2>Question</h2><div class="prose-sm"><p>${esc(c.q)}</p></div>` : ''}<p class="muted-line">${pend ? 'Oyez has not published a summary of this case yet.' : 'Live details from Oyez are unavailable right now.'} <a href="https://www.oyez.org/cases/${esc(c.id)}" target="_blank" rel="noopener">Open on Oyez ↗</a></p>`;
      statutify([app.querySelector('.article .abstract'), app.querySelector('.article .callout'), document.getElementById('case-live')]);
      courtAudioFallback();
    });
    // the Court posts argument audio within days; Oyez's synced versions follow later
    function courtAudioFallback() {
      if (!pend && hasArgAudio(c)) { clAudio(); return; }
      if (!pend && c.arg && !hasArgAudio(c)) { document.getElementById('case-audio').innerHTML = '<p class="muted-line">No argument recording exists: the Court began recording oral arguments in October 1955.</p>'; return; }
      if (!pend || !pend.argued || pend.argued > todayIso()) return;
      mountAudio(document.getElementById('case-audio'), [{ kind: 'Oral argument', title: fmtDate(pend.argued) + ' (supremecourt.gov)', direct: `https://www.supremecourt.gov/media/audio/mp3files/${pend.d}.mp3`, trPdf: pend.tr }], c);
    }
  }
  function mountAudio(el, media, c) {
    el.innerHTML = `<h2>Listen</h2>
      <div class="player">
        <div class="player-tabs">${media.map((m, i) => `<button data-m="${i}" class="${i === 0 ? 'on' : ''}"><small>${esc(m.kind)}</small>${esc((m.title || '').replace(/^(Oral Argument|Opinion Announcement)\s*-\s*/i, ''))}</button>`).join('')}</div>
        <div id="player-body"></div>
      </div>`;
    const tabs = el.querySelectorAll('[data-m]');
    tabs.forEach(b => b.addEventListener('click', () => { tabs.forEach(x => x.classList.toggle('on', x === b)); loadMedia(media[+b.dataset.m]); }));
    loadMedia(media[0]);
    // A second recording on the same announcement day is a justice reading a separate opinion from the bench
    // (usually a dissent). Oyez titles both "Opinion Announcement", so name the speaker and say which it was.
    const seenDay = new Set();
    media.forEach((m, i) => {
      if (m.kind !== 'Opinion announcement' || !m.href) return;
      const day = m.title || '';
      if (!seenDay.has(day)) { seenDay.add(day); return; }
      fetch(m.href).then(r => r.ok ? r.json() : null).then(d => {
        const turns = ((d && d.transcript && d.transcript.sections) || []).flatMap(s => s.turns || []);
        const who = turns.map(t => t.speaker && t.speaker.name).find(Boolean);
        if (!who || !tabs[i]) return;
        const last = who.replace(/,?\s+(Jr|Sr)\.?$/, '').split(' ').pop().toLowerCase();
        return (c ? casePart('votes', c.id) : Promise.resolve(null)).catch(() => null).then(V => {
          const r = V && c && V.c[c.id];
          const inMinority = r && r[3].some(([j]) => (V.j[j][0] || '').toLowerCase().split(' ').pop() === last);
          const label = inMinority ? 'Dissent read from the bench' : 'Statement from the bench';
          tabs[i].querySelector('small').textContent = label;
          m.kind = label;
          tabs[i].lastChild.textContent = `${who.replace(/,?\s+Jr\.?$/, '')} · ${day.replace(/^Opinion Announcement\s*-\s*/i, '')}`;
        });
      }).catch(() => {});
    });
    function loadMedia(m) {
      const body = document.getElementById('player-body');
      const old = body.querySelector('audio'); if (old) old.pause();
      body.innerHTML = '<p class="muted-line" style="padding:18px"><span class="spinner sm"></span> Loading audio and transcript…</p>';
      (m.direct ? Promise.resolve({ media_file: [{ mime: 'audio/mpeg', href: m.direct }] }) : fetch(m.href).then(r => r.json())).then(x => {
        const file = (x.media_file || []).find(f => f && f.mime === 'audio/mpeg') || (x.media_file || []).find(f => f && f.href);
        const turns = [];
        for (const sec of (x.transcript && x.transcript.sections) || []) for (const t of sec.turns || []) {
          const text = (t.text_blocks || []).map(b => b.text).join(' ') || t.text || '';
          if (!text) continue;
          turns.push({ s: t.start, e: t.stop, sp: t.speaker ? t.speaker.name : 'Unknown speaker', j: !!(t.speaker && t.speaker.roles && t.speaker.roles.length), tx: text });
        }
        if (!file) { body.innerHTML = '<p class="muted-line" style="padding:18px">Audio file unavailable.</p>'; return; }
        body.innerHTML = `
          <div class="player-controls">
            <audio controls preload="metadata" src="${esc(file.href)}"></audio>
            <div class="player-opts">
              <div class="seg speed">${[1, 1.25, 1.5, 2].map(s => `<button data-speed="${s}" class="${s === 1 ? 'on' : ''}">${s}×</button>`).join('')}</div>
              ${turns.length ? '<label class="check"><input type="checkbox" id="follow" checked> Follow along</label>' : ''}
              <a class="link-arrow" href="${esc(file.href)}" target="_blank" rel="noopener">Download MP3</a>
            </div>
          </div>
          ${turns.length ? `<div class="transcript" id="transcript" tabindex="0" role="region" aria-label="Transcript">${turns.map((t, i) => `<div class="turn ${t.j ? 'justice' : ''}" data-i="${i}" data-s="${t.s}"><div class="turn-h"><b>${esc(t.sp)}</b><span>${fmtTime(t.s)}</span></div><p>${esc(t.tx)}</p></div>`).join('')}</div>` : `<p class="muted-line" style="padding:0 18px 18px">${m.direct ? 'Audio from supremecourt.gov. A synchronized transcript will appear once Oyez publishes this argument.' : 'No synchronized transcript for this recording.'}${m.trPdf ? ` <a href="${esc(m.trPdf)}" target="_blank" rel="noopener">Read the official transcript (PDF) ↗</a>` : ''}</p>`}`;
        const audio = body.querySelector('audio');
        body.querySelectorAll('[data-speed]').forEach(b => b.addEventListener('click', () => { audio.playbackRate = +b.dataset.speed; body.querySelectorAll('[data-speed]').forEach(x => x.classList.toggle('on', x === b)); }));
        if (!turns.length) return;
        const tr = document.getElementById('transcript');
        const els = [...tr.querySelectorAll('.turn')];
        let cur = -1, seekedAt = 0;
        tr.addEventListener('click', e => { const t = e.target.closest('.turn'); if (!t) return; audio.currentTime = +t.dataset.s + 0.05; audio.play(); });
        audio.addEventListener('seeking', () => { seekedAt = Date.now(); });
        // the turn being spoken: the one whose span holds the current time. Oyez restarts or omits times in some
        // sections and the timestamps are not always in order, so this is a scan, not a binary search; and the transcript
        // never jumps backwards on its own (a speed-changing browser extension or a stray time update would otherwise
        // send it to the top) unless the listener seeked or clicked
        const findTurn = now => {
          let best = -1;
          for (let k = 0; k < turns.length; k++) {
            const t = turns[k];
            if (typeof t.s !== 'number') continue;
            if (t.s <= now && (typeof t.e !== 'number' || now < t.e)) best = k;
          }
          return best;
        };
        audio.addEventListener('timeupdate', () => {
          const idx = findTurn(audio.currentTime);
          if (idx < 0 || idx === cur) return;
          if (idx < cur && Date.now() - seekedAt > 1500) return;
          if (cur >= 0) els[cur].classList.remove('now');
          cur = idx;
          els[cur].classList.add('now');
          if (document.getElementById('follow')?.checked) {
            const top = tr.scrollTop + els[cur].getBoundingClientRect().top - tr.getBoundingClientRect().top - 60;
            tr.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
          }
        });
      }).catch(() => { body.innerHTML = '<p class="muted-line" style="padding:18px">Couldn\'t load this recording from Oyez.</p>'; });
    }
  }

  /* ------------------------------------------------------------ lectures */
  function viewLectures(params) { withData([['lectures', 'LECTURES']], L => renderLectures(L, params)); }
  function renderLectures(L, params) {
    const st = { cat: params.get('cat') || '', ch: params.get('ch') || '', q: params.get('q') || '' };
    const go = patch => { location.hash = hashFor('lectures', Object.assign({}, st, patch)); };
    const pq = parseQuery(st.q);
    const list = L.videos.filter(v => (!st.cat || v.cat.includes(st.cat)) && (!st.ch || v.ch === st.ch) &&
      (!pq.terms.length || pq.terms.every(t => (v.t + ' ' + v.ch).toLowerCase().includes(t))));
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Lectures</span></div>
        <h1>Lecture library</h1>
        <p>${fmt(L.videos.length)} constitutional law lectures, debates and conversations from ${L.channels.length} law schools, universities, think tanks and civic institutions. Click any video to watch it here.</p></div>
      <div class="wrap" style="padding-top:22px">
        <div class="lec-filters">
          <form id="lec-form" class="lec-search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="lec-q" type="search" placeholder="Search lectures…" value="${esc(st.q)}"></form>
          <select class="select" id="lec-ch" style="max-width:280px"><option value="">All institutions</option>${L.channels.map(c => `<option ${st.ch === c.name ? 'selected' : ''} value="${esc(c.name)}">${esc(c.name)} (${c.n})</option>`).join('')}</select>
        </div>
        <div class="suggest" style="margin:14px 0 22px"><button class="chip ${!st.cat ? 'on' : ''}" data-cat="">All</button>${L.categories.map(c => `<button class="chip ${st.cat === c ? 'on' : ''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('')}</div>
        <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> video${list.length === 1 ? '' : 's'}</div></div>
        ${list.length ? `<div class="vgrid">${list.map(v => videoTile(v)).join('')}</div>` : '<div class="empty"><h3>No lectures match</h3></div>'}
      </div></div>`;
    document.getElementById('lec-form').addEventListener('submit', e => { e.preventDefault(); go({ q: document.getElementById('lec-q').value.trim() }); });
    document.getElementById('lec-ch').addEventListener('change', e => go({ ch: e.target.value }));
    app.querySelectorAll('[data-cat]').forEach(b => b.addEventListener('click', () => go({ cat: b.dataset.cat })));
  }
  // Uniform, generated thumbnails (title, creator, length, topic icon) instead of YouTube's images
  const LECTURE_ICON = {
    'Courses & Overviews': 'interpretation', 'Interpretation & Theory': 'interpretation', 'The Supreme Court': 'judicial-review',
    'Constitutional History': 'incorporation', 'Executive Power': 'executive-power', 'Administrative State': 'administrative-state',
    'Free Speech': 'free-speech', 'Federalism': 'federalism', 'Separation of Powers': 'separation-of-powers', 'Criminal Procedure': 'fourth-amendment',
    'Due Process & Privacy': 'due-process', 'Democracy & Elections': 'voting', 'Religious Liberty': 'religion', 'Equal Protection': 'equal-protection',
    'Second Amendment': 'second-amendment'
  };
  const cleanTitle = t => {
    let s = String(t || ''), prev;
    do { prev = s; s = s.replace(/\s*[|–—-]\s*(Constitution 101|US government and civics|Khan Academy|Crash Course[^|]*?#\d+|BRI's Homework Help Series)\s*$/i, '').replace(/:\s*Crash Course [^#]*#\d+$/i, ''); } while (s !== prev);
    return s.trim();
  };
  function videoThumb(v, iconKey, big) {
    const icon = GUIDE_ICONS[iconKey] || '<path d="M9 7.5v9l7.5-4.5z"/><circle cx="12" cy="12" r="9"/>';
    return `<span class="vthumb vthumb-gen${big ? ' big' : ''}">
      <span class="vg-top"><span class="vg-icon"><svg viewBox="0 0 24 24">${icon}</svg></span><span class="vg-brand">Lex <em>Constitutio</em></span></span>
      <span class="vg-title">${esc(cleanTitle(v.t))}</span>
      <span class="vg-ch">${esc(v.ch)}</span>
      ${v.len ? `<span class="vlen">${esc(v.len)}</span>` : ''}<span class="vplay">▶</span>
    </span>`;
  }
  function videoTile(v, iconKey) {
    return `<button class="vtile" data-video="${esc(v.id)}" data-title="${esc(v.t)}" data-ch="${esc(v.ch)}">
      ${videoThumb(v, iconKey || LECTURE_ICON[(v.cat || [])[0]])}
      <span class="vm">${[(v.cat || [])[0], v.v ? compact(v.v) + ' views' : ''].filter(Boolean).map(esc).join(' · ')}</span>
    </button>`;
  }
  // One video at a time with arrows and dots; the poster becomes the player on click
  function mountCarousel(videos, iconKey) {
    const el = document.getElementById('vcarousel');
    if (!el || !videos.length) return;
    const stage = el.querySelector('.vc-stage'), cap = document.querySelector('.vc-cap'), dots = [...document.querySelectorAll('.vc-dots button')];
    let i = 0;
    const show = (n, play) => {
      i = (n + videos.length) % videos.length;
      const v = videos[i];
      stage.innerHTML = play
        ? `<div class="embed"><iframe src="${embedSrc(v.id)}&autoplay=1" title="${esc(v.t)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>`
        : `<button class="vc-poster" aria-label="Play ${esc(v.t)}">${videoThumb(v, iconKey, true)}</button>`;
      cap.innerHTML = `<b>${esc(cleanTitle(v.t))}</b> · ${esc(v.ch)}${v.len ? ' · ' + esc(v.len) : ''}${videos.length > 1 ? `<span class="vc-count">${i + 1} / ${videos.length}</span>` : ''}`;
      dots.forEach((d, k) => d.classList.toggle('on', k === i));
      const poster = stage.querySelector('.vc-poster');
      if (poster) poster.addEventListener('click', () => show(i, true));
    };
    el.querySelector('.vc-prev')?.addEventListener('click', () => show(i - 1));
    el.querySelector('.vc-next')?.addEventListener('click', () => show(i + 1));
    dots.forEach((d, k) => d.addEventListener('click', () => show(k)));
    el.tabIndex = 0;
    el.addEventListener('keydown', e => { if (e.key === 'ArrowLeft') show(i - 1); if (e.key === 'ArrowRight') show(i + 1); });
    show(0);
  }
  const compact = n => n >= 1e6 ? (n / 1e6).toFixed(1).replace(/\.0$/, '') + 'M' : n >= 1e3 ? Math.round(n / 1e3) + 'K' : String(n);
  const embedSrc = id => `https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?rel=0&modestbranding=1`;
  function openVideo(id, title, ch, start) {
    const st = +start > 0 ? `&start=${Math.floor(+start)}` : '';
    const m = document.createElement('div');
    m.className = 'modal';
    m.innerHTML = `<div class="modal-box" role="dialog" aria-label="${esc(title)}">
      <div class="modal-video"><iframe src="${embedSrc(id)}&autoplay=1${st}" title="${esc(title)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
      <div class="modal-foot"><div><b>${esc(title)}</b><span>${esc(ch)}</span></div>
        <div style="display:flex;gap:8px"><a class="btn btn-ghost btn-sm" href="https://www.youtube.com/watch?v=${encodeURIComponent(id)}${st ? `&t=${Math.floor(+start)}s` : ''}" target="_blank" rel="noopener">YouTube ↗</a><button class="btn btn-primary btn-sm" data-close>Close</button></div></div>
    </div>`;
    const close = () => { m.remove(); document.removeEventListener('keydown', onKey); };
    const onKey = e => { if (e.key === 'Escape') close(); };
    m.addEventListener('click', e => { if (e.target === m || e.target.closest('[data-close]')) close(); });
    document.addEventListener('keydown', onKey);
    document.body.appendChild(m);
  }

  /* ------------------------------------------------------------ beginner's guide */
  // Beginner topics -> Originalist's Corner topics and advanced doctrine sections
  const GUIDE_LINKS = {
    'judicial-review': [['judicial-review'], ['supremacy-review', 'political-question']],
    'interpretation': [['common-law', 'natural-rights'], ['interpretation']],
    'incorporation': [['due-process', 'privileges'], ['incorporation', 'p-or-i']],
    'separation-of-powers': [['separation'], ['separation-of-powers', 'youngstown']],
    'executive-power': [['executive', 'removal-appointments'], ['article-two', 'immunity-privilege']],
    'federalism': [['federalism', 'supremacy'], ['commerce', 'sovereign-immunity', 'preemption']],
    'commerce-clause': [['commerce', 'necessary-proper'], ['enumerated', 'commerce', 'dormant-commerce']],
    'standing': [['judicial-review'], ['standing', 'ripeness', 'mootness']],
    'administrative-state': [['separation', 'executive'], ['separation-of-powers']],
    'free-speech': [['speech-press'], ['content', 'forums', 'categories', 'special-contexts']],
    'religion': [['religion'], ['free-exercise', 'establishment', 'religion-interaction']],
    'second-amendment': [['arms', 'war'], ['other-fundamental']],
    'equal-protection': [['slavery', 'citizenship'], ['ep-framework', 'strict', 'intermediate', 'race-remedies']],
    'due-process': [['due-process', 'life-unborn', 'marriage-family'], ['identifying', 'privacy-family', 'pdp-interests', 'mathews']],
    'fourth-amendment': [['search'], ['incorporation']],
    'trial-rights': [['jury', 'criminal-process'], ['incorporation', 'mathews']],
    'punishment': [['punishment'], ['incorporation']],
    'takings': [['property'], ['takings', 'economic-sdp']],
    'voting': [['elections'], ['other-fundamental', 'political-question']],
    'war-powers': [['war', 'treaties'], ['article-two', 'youngstown']],
  };
  const CORNER_NAMES = {
    'judicial-review': 'Judicial Review & the Judiciary', separation: 'Separation of Powers', executive: 'Executive Power', 'removal-appointments': 'Appointments & Removal',
    war: 'War, Militia & Standing Armies', treaties: 'Treaties & Foreign Affairs', commerce: 'Commerce & Trade', taxing: 'Taxation & Spending', 'necessary-proper': 'Necessary & Proper',
    federalism: 'Federalism & State Sovereignty', supremacy: 'Supremacy of Federal Law', religion: 'Religion & Conscience', 'speech-press': 'Speech & Press', arms: 'Right to Bear Arms',
    search: 'Searches & Warrants', jury: 'Trial by Jury', habeas: 'Habeas Corpus', punishment: 'Punishment, Bail & Fines', 'criminal-process': 'Rights of the Accused',
    'due-process': 'Due Process & Law of the Land', property: 'Property & Takings', contracts: 'Contracts & Ex Post Facto', 'life-unborn': 'Life, the Unborn & Homicide',
    'marriage-family': 'Marriage & Family', citizenship: 'Citizenship & Naturalization', slavery: 'Slavery', elections: 'Elections & Representation', impeachment: 'Impeachment',
    amendment: 'Amendment', 'natural-rights': 'Natural Rights', 'common-law': 'Common Law & Precedent', privileges: 'Privileges & Immunities', 'bankruptcy-ip': 'Bankruptcy & IP',
    money: 'Money & Banking', indians: 'Indian Tribes', territories: 'Territories', guarantee: 'Republican Government'
  };
  // Line icons for the beginner topics (24×24 grid, drawn with the shared stroke style)
  const GUIDE_ICONS = {
    'judicial-review': '<path d="M14.5 3.5l6 6M12 6l6 6M10.5 7.5l6 6"/><path d="M13 4.5l-4 4 6.5 6.5 4-4z"/><path d="M11.2 12.8L4 20"/><path d="M3 21h9"/>',
    'interpretation': '<path d="M3 5.5C5.5 4.5 8.5 4.5 12 6.5c3.5-2 6.5-2 9-1v13c-2.5-1-5.5-1-9 1-3.5-2-6.5-2-9-1z"/><path d="M12 6.5v13"/><circle cx="17" cy="11" r="2.6"/><path d="M18.9 12.9l2.1 2.1"/>',
    'incorporation': '<path d="M7 3h7l4 4v8"/><path d="M14 3v4h4"/><path d="M9.5 9h5M9.5 12h3"/><path d="M7 3v12"/><path d="M4 21h16"/><path d="M6 21v-4h12v4"/><path d="M12 15v2"/>',
    'separation-of-powers': '<path d="M3 9l9-5 9 5"/><path d="M4 21h16"/><path d="M5.5 10v8M10 10v8M14 10v8M18.5 10v8"/><path d="M4 18h16"/>',
    'executive-power': '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.2l1.45 2.95 3.25.47-2.35 2.29.56 3.24L12 14.6l-2.91 1.55.56-3.24L7.3 10.62l3.25-.47z"/>',
    'federalism': '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3"/><path d="M12 3.5V9M12 15v5.5M3.5 12H9M15 12h5.5"/>',
    'commerce-clause': '<path d="M3 7.5l4-2.5 4 2.5v5l-4 2.5-4-2.5z"/><path d="M3 7.5l4 2.5 4-2.5M7 10v5"/><path d="M13.5 9.5h6m-2-2l2 2-2 2"/><path d="M20.5 16.5h-6m2 2l-2-2 2-2"/>',
    'standing': '<circle cx="9" cy="5.5" r="2.2"/><path d="M5.5 21v-6.5L4.5 11c0-1.5 1.5-2.6 3-2.6h3c1.5 0 3 1.1 3 2.6l-1 3.5V21"/><path d="M9 14.5V21"/><path d="M15.5 12l2 2 3.5-4"/>',
    'administrative-state': '<path d="M3 21h11"/><path d="M4 21V8l5-4 5 4v13"/><path d="M7 11h4M7 14.5h4M7 18h4"/><circle cx="18" cy="15" r="2.3"/><path d="M18 10.7v1.5M18 17.8v1.5M13.7 15h1.5M20.8 15h1.5M15 12l1 1M20 17l1 1M21 12l-1 1M16 17l-1 1"/>',
    'free-speech': '<path d="M4 5.5h16v10H10l-4.5 3.5v-3.5H4z"/><path d="M8 9.5h8M8 12.5h5"/>',
    'religion': '<path d="M12 3c-2.5 3-4 5.2-4 7.6a4 4 0 0 0 8 0C16 8.2 14.5 6 12 3z"/><path d="M12 9.5c-.9 1.1-1.4 2-1.4 2.9a1.4 1.4 0 0 0 2.8 0c0-.9-.5-1.8-1.4-2.9z"/><path d="M6.5 21h11M8.5 21l1-6.4M15.5 21l-1-6.4"/>',
    'second-amendment': '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.2-7.5 9.5-4.3-1.3-7.5-4.9-7.5-9.5V6z"/><path d="M12 7.5v9M8.2 10.5h7.6"/>',
    'equal-protection': '<circle cx="6.5" cy="6.5" r="2.2"/><circle cx="17.5" cy="6.5" r="2.2"/><path d="M3 15c0-2.6 1.6-4.4 3.5-4.4S10 12.4 10 15M14 15c0-2.6 1.6-4.4 3.5-4.4S21 12.4 21 15"/><path d="M8 18.5h8M8 21h8"/>',
    'due-process': '<path d="M12 3v18M7.5 21h9"/><path d="M4.5 7h15"/><path d="M4.5 7L2 13a2.5 2.5 0 0 0 5 0zM19.5 7L17 13a2.5 2.5 0 0 0 5 0z"/><circle cx="12" cy="4.5" r="1.3"/>',
    'fourth-amendment': '<path d="M3 11l9-7 9 7"/><path d="M5 9.5V20h14V9.5"/><rect x="9.5" y="13" width="5" height="4.5" rx=".8"/><path d="M10.5 13v-1.3a1.5 1.5 0 0 1 3 0V13"/>',
    'trial-rights': '<circle cx="6" cy="8" r="1.9"/><circle cx="12" cy="6.5" r="1.9"/><circle cx="18" cy="8" r="1.9"/><path d="M3 15c.3-2 1.6-3.3 3-3.3s2.7 1.3 3 3.3M9 13.5c.3-2 1.6-3.3 3-3.3s2.7 1.3 3 3.3M15 15c.3-2 1.6-3.3 3-3.3s2.7 1.3 3 3.3"/><path d="M2.5 17.5h19v3.5h-19z"/>',
    'punishment': '<rect x="4" y="3.5" width="16" height="17" rx="2"/><path d="M8.5 3.5v17M12 3.5v17M15.5 3.5v17"/><path d="M4 9.5h16"/>',
    'takings': '<path d="M2.5 12L10 5.5l7.5 6.5"/><path d="M4.5 10.5V20h11v-9.5"/><path d="M8.5 20v-5h3v5"/><circle cx="18.5" cy="17.5" r="3.5"/><path d="M18.5 15.6v3.8M17.4 16.4c.3-.4 2.2-.5 2.2.4s-2.2.6-2.2 1.5 1.9.8 2.2.4"/>',
    'voting': '<path d="M4 12h16v8.5H4z"/><path d="M8.5 15.5h7"/><path d="M8 12V3.5h8V12"/><path d="M10 8l1.6 1.6L14.5 6.5"/>',
    'war-powers': '<path d="M5 21V3.5"/><path d="M5 4.5c4.5-2 7.5 2.5 14 0v8.5c-6.5 2.5-9.5-2-14 0"/><path d="M8.5 7.5l.5 1 1 .2-.75.7.2 1.1-.95-.5-.95.5.2-1.1-.75-.7 1-.2z"/>',
  };
  const guideIcon = id => `<span class="guide-icon" aria-hidden="true"><svg viewBox="0 0 24 24">${GUIDE_ICONS[id] || '<circle cx="12" cy="12" r="8"/>'}</svg></span>`;
  /* ------------------------------------------------------------ Learning (#/learn): a landing page for the Guide, the course outlines and the flashcards */
  const SYL_DONE = 'cl-syl-done', SYL_LAST = 'cl-syl-last';
  const lsJson = k => { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
  // generated covers in the style of the video thumbnails: a dark field, an icon, the title, and a hue of its own
  const LEARN_SVG = {
    syllabi: '<path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19v15H6.5A1.5 1.5 0 0 0 5 19.5z"/><path d="M5 19.5A1.5 1.5 0 0 0 6.5 21H19v-3"/><path d="M9 7.5h6M9 11h4"/>',
    cards: '<rect x="4" y="6" width="13" height="15" rx="2"/><path d="M7 3h13v15"/>',
    classsyl: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h4"/>'
  };
  const COURSE_LOOK = {
    conlaw1: ['separation-of-powers', '194 86 47', '64 92 140'], conlaw2: ['due-process', '46 150 125', '120 70 150'],
    firstam: ['free-speech', '222 158 52', '150 60 60'], crimpro: ['fourth-amendment', '214 92 150', '50 70 120'],
    fedcourts: ['judicial-review', '96 118 214', '160 120 60'], eqprot: ['equal-protection', '156 96 210', '60 130 150'],
    admin: ['administrative-state', '58 156 196', '110 100 130'], election: ['voting', '226 88 80', '74 116 222'],
    comparative: ['interpretation', '62 170 116', '70 90 170'], history: ['incorporation', '200 146 72', '120 70 50'],
    philosophy: ['executive-power', '196 140 56', '66 84 140'],
    compsys: ['federalism', '70 140 170', '170 90 80']
  };
  // the clauses a primary source informed (course outlines that tie readings to the Constitution): site clause links, the
  // Founders' Constitution page for each clause (linked out, never copied: all rights reserved), and the basis of the tie
  const sylClauses = x => {
    if (!x.cl) return '';
    const fc = []; x.cl.forEach(c => { if (c[2] && !fc.some(f => f[2] === c[2])) fc.push(c); });
    return `<p class="syl-pn-cl"><span>Informs</span> ${x.cl.map(c => `<a href="#/corner/constitution?c=${esc(c[0])}">${esc(c[1])}</a>`).join(' · ')}${fc.length ? ` <span class="syl-fcl">${fc.map(c => `<a href="${esc(c[2])}" target="_blank" rel="noopener">Founders’ Constitution: ${esc(c[1].replace(/ Clauses?$/, ''))} ↗</a>`).join(' · ')}</span>` : ''}${x.bs ? `<em>Basis: ${esc(x.bs)}</em>` : ''}</p>`;
  };
  function coverArt(o) {
    const icon = LEARN_SVG[o.icon] || GUIDE_ICONS[o.icon] || '<circle cx="12" cy="12" r="8"/>';
    return `<span class="lcover${o.big ? ' big' : ''}" style="--ca:${o.a};--cb:${o.b}" aria-hidden="true">
      <span class="vg-top"><span class="vg-icon"><svg viewBox="0 0 24 24">${icon}</svg></span><span class="vg-brand">Lex <em>Constitutio</em> · ${esc(o.kicker)}</span></span>
      <span class="lc-title">${esc(o.title)}</span>${o.sub ? `<span class="vg-ch">${esc(o.sub)}</span>` : ''}</span>`;
  }
  const LEVEL = { '1L': 'First year', '1L/2L': 'First or second year', upper: 'Upper level' };
  const levelName = l => LEVEL[l] || l;
  function courseCover(c, big) {
    const L = COURSE_LOOK[c.id] || ['judicial-review', '194 86 47', '64 92 140'];
    const [main, rest] = c.title.split(/:\s*/);
    return coverArt({ icon: L[0], a: L[1], b: L[2], kicker: 'Course outline', title: main, sub: rest || `${levelName(c.level)} · ${c.weeks.length} weeks`, big });
  }
  function viewLearn() {
    withData([['syllabi', 'SYLLABI'], ['class-syllabi', 'CLASS_SYLLABI']], (Y, CS) => {
      const csSchools = new Set(CS.items.map(r => r[1])).size;
      const last = lsJson(SYL_LAST), lc = last && Y.courses.find(c => c.id === last.c), lw = lc && lc.weeks[last.w - 1];
      const weeks = Y.courses.reduce((n, c) => n + c.weeks.length, 0);
      const opt = (href, art, h, p, meta, cta) => `<a class="learn-opt" href="${href}">${art}<span class="lo-body"><span class="lo-meta">${meta}</span><b>${h}</b><span class="lo-p">${p}</span><em>${cta} <span aria-hidden="true">→</span></em></span></a>`;
      app.innerHTML = `<div class="fade-in"><div class="page-head learn-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><span>Learning</span></div>
        <h1>Learn constitutional law, <em>your way.</em></h1>
        <p>Read the Guide topic by topic, follow a structured course week by week, browse real syllabi from law schools, practice with spaced-repetition flashcards, or explore everyday questions about your rights.</p>
        ${lw ? `<a class="learn-resume" href="#/syllabi/${esc(lc.id)}/${last.w}"><span class="lr-k">Continue</span><span class="lr-t"><b>${esc(lc.title.split(':')[0])}</b> · Week ${last.w}: ${esc(lw.t)}</span><span aria-hidden="true">→</span></a>` : ''}
      </div>
      <section class="learn-opts">
        ${opt('#/doctrines', coverArt({ icon: 'equal-protection', a: '37 125 224', b: '106 76 226', kicker: 'Doctrines', title: 'Doctrine map', sub: 'Cases, tests and camps' }), 'Doctrines',
          'Major constitutional doctrines mapped by group, each linking its leading cases, articles, foundational texts, timelines, and competing viewpoints.', 'Explore by topic', 'Browse doctrines')}
        ${opt('#/guide', coverArt({ icon: 'judicial-review', a: '194 86 47', b: '64 92 140', kicker: 'Guide', title: "The beginner's guide", sub: 'Topics and advanced doctrine' }), 'Guide',
          `${stat('guideTopics', 20)} core topics in plain English, each with explainer videos, landmark cases and readings, then ${stat('doctrineSections', 50)} sections of advanced doctrine.`, 'Read at your own pace', 'Open the Guide')}
        ${opt('#/syllabi', coverArt({ icon: 'syllabi', a: '46 150 125', b: '120 70 150', kicker: 'Course outlines', title: 'Law school courses', sub: `${Y.courses.length} courses · ${weeks} weeks` }), 'Course outlines',
          `${Y.courses.length} structured courses laid out week by week: the cases, articles, videos, Guide topics and textbook chapters for each week.`, 'One week at a time', 'Browse courses')}
        ${opt('#/class-syllabi', coverArt({ icon: 'classsyl', a: '96 118 214', b: '160 120 60', kicker: 'Class syllabi', title: 'Real course syllabi', sub: `${CS.items.length} syllabi · ${csSchools} schools` }), 'Class syllabi',
          `${CS.items.length} syllabi that professors at ${csSchools} schools have posted publicly, from Con Law I to Federal Courts, linked to the school's own copy.`, 'See how it is taught', 'Browse syllabi')}
        ${opt('#/quiz', coverArt({ icon: 'cards', a: '222 158 52', b: '150 60 60', kicker: 'Flashcards', title: 'Flashcards and games', sub: 'Spaced repetition' }), 'Flashcards',
          `Cards on ${fmt(stat('flashcards', 1700))} cases and terms that come back just before you would forget them, with games, decks and settings, and your stats.`, 'Study daily', 'Start studying')}
        ${opt('#/rights', coverArt({ icon: 'search', a: '60 120 160', b: '170 80 70', kicker: 'Your rights', title: 'In the Court’s words', sub: 'Everyday questions' }), 'Your rights',
          'Can the police search my phone? Can my school punish me for what I say? Everyday questions answered with the Supreme Court’s own words, with a link to each passage.', 'Know where you stand', 'Read the questions')}
      </section></div>`;
    });
  }
  function learnTabs(active) {
    return menuTabs('quiz', active);
  }

  /* ------------------------------------------------------------ Class syllabi (Learning > Class syllabi; route #/class-syllabi): real syllabi
     that schools post publicly, linked out (never copied), by subject. Built by scripts/build_class_syllabi.py. Not the Course outlines,
     which are this site's own week-by-week courses. */
  const csyState = { q: '', area: '', lvl: '' };
  function viewClassSyllabi() {
    withData([['class-syllabi', 'CLASS_SYLLABI']], CS => {
      const items = CS.items.map(r => ({ url: r[0], school: r[1], course: r[2], who: r[3], term: r[4], book: r[5], area: r[6], univ: r[7], checked: r[8] }));
      const schools = new Set(items.map(r => r.school)).size;
      const last = items.reduce((m, r) => r.checked > m ? r.checked : m, '');
      const isPdf = u => /\.pdf(\?|$)/i.test(u);
      const host = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } };
      app.innerHTML = `<div class="fade-in"><div class="learn-top">${learnTabs('class')}</div>
        <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><span>Class syllabi</span></div>
          <h1>Class syllabi</h1>
          <p>Real syllabi for constitutional law courses, as professors at ${schools} law schools and universities have posted them: ${items.length} in all. Each link opens the original in a new tab. For this site's own week-by-week courses, with the cases and readings built in, see <a class="csy-ol" href="#/syllabi">Course outlines</a>.</p></div>
        <section class="section csy">
          <div class="csy-tools">
            <label class="csy-search"><input type="search" id="csy-q" aria-label="Search syllabi" placeholder="Search by school, professor, course or casebook" value="${esc(csyState.q)}" autocomplete="off"></label>
            <div class="seg" role="group" aria-label="Level" id="csy-lvl">${[['', 'All'], ['law', 'Law school'], ['univ', 'University']].map(([k, t]) => `<button type="button" data-l="${k}" class="${csyState.lvl === k ? 'on' : ''}" aria-pressed="${csyState.lvl === k}"${k === 'univ' ? ' title="Undergraduate and master’s courses in political science and civics"' : ''}>${t}</button>`).join('')}</div>
          </div>
          <div class="csy-areas" id="csy-areas" role="group" aria-label="Subject"></div>
          <div id="csy-list" aria-live="polite"></div>
          <p class="csy-foot">Syllabi belong to their authors and schools, and many are updated each term, so a link may open a newer version than the term shown. Links last checked ${esc(fmtDate(last))}.</p>
        </section></div>`;
      const listEl = document.getElementById('csy-list'), areaEl = document.getElementById('csy-areas');
      const norm = t => (t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
      function draw() {
        const q = norm(csyState.q).split(/\s+/).filter(Boolean);
        const base = items.filter(r => (!csyState.lvl || (csyState.lvl === 'univ') === !!r.univ) && q.every(w => norm(`${r.school} ${r.course} ${r.who} ${r.book} ${r.term}`).includes(w)));
        const cnt = {}; base.forEach(r => { cnt[r.area] = (cnt[r.area] || 0) + 1; });
        if (csyState.area && !cnt[csyState.area]) csyState.area = '';
        areaEl.innerHTML = `<button type="button" class="chip${!csyState.area ? ' on' : ''}" data-a="" aria-pressed="${!csyState.area}">All subjects <span class="n">${base.length}</span></button>` +
          CS.areas.filter(([a]) => cnt[a]).map(([a, n, d, sh]) => `<button type="button" class="chip${csyState.area === a ? ' on' : ''}" data-a="${a}" aria-pressed="${csyState.area === a}" title="${esc(n)}">${esc(sh)} <span class="n">${cnt[a]}</span></button>`).join('');
        const shown = base.filter(r => !csyState.area || r.area === csyState.area);
        if (!shown.length) { listEl.innerHTML = `<p class="csy-empty">No syllabi match. Try fewer words, or clear the filters.</p>`; return; }
        listEl.innerHTML = CS.areas.filter(([a]) => shown.some(r => r.area === a)).map(([a, n, d]) => {
          const rs = shown.filter(r => r.area === a);
          return `<section class="csy-group"><h2>${esc(n)} <span class="csy-n">${rs.length}</span></h2><p class="csy-desc">${esc(d)}</p><ul class="csy-rows">${rs.map(r => `<li><a class="csy-row" href="${esc(r.url)}" target="_blank" rel="noopener" title="Opens ${esc(host(r.url))} in a new tab">
            <span class="csy-c"><b>${esc(r.course)}</b><span class="csy-kind">${isPdf(r.url) ? 'PDF' : 'Page'} ↗</span></span>
            <span class="csy-m"><span class="csy-who">${esc(r.who)}</span><span>${esc(r.term)}</span></span>
            <span class="csy-s">${esc(r.school)}${r.univ ? ' <span class="csy-u">· University course</span>' : ''}</span>
            ${r.book ? `<span class="csy-b">Casebook: ${esc(r.book)}</span>` : ''}</a></li>`).join('')}</ul></section>`;
        }).join('');
      }
      draw();
      let t; document.getElementById('csy-q').addEventListener('input', e => { clearTimeout(t); t = setTimeout(() => { csyState.q = e.target.value; draw(); }, 120); });
      document.getElementById('csy-lvl').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; csyState.lvl = b.dataset.l; e.currentTarget.querySelectorAll('button').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); }); draw(); });
      areaEl.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; csyState.area = b.dataset.a; draw(); });
    });
  }
  /* ------------------------------------------------------------ Course outlines (Learning > Course outlines; route #/syllabi): a course's weeks, one week at a time */
  // The flashcards of one week (inline preview and a Study button) or, for 'review', every week's cards with the games.
  function sylFlash(host, F, course, which) {
    const cardHtml = c => `<details class="fc-peek"><summary><i class="fc-kind ${c.g ? 'gd' : 'cs'}">${c.g ? 'Guide' : 'Case'}</i><span>${c.f}</span></summary><div class="fc-peek-b">${c.b}</div></details>`;
    const counts = arr => { const g = arr.filter(c => c.g).length, k = arr.length - g; return `${k} case card${k === 1 ? '' : 's'} · ${g} Guide card${g === 1 ? '' : 's'}`; };
    const gameLinks = deck => `<div class="fc-games"><b>Games</b>${[['ruling', 'Choose the Ruling'], ['match', 'Match-up'], ['timeline', 'Timeline'], ['guide', 'Guide Quiz']].map(([g, t]) => `<a class="btn btn-ghost btn-sm" href="#/quiz/games/${g}/${deck}">${t}</a>`).join('')}</div>`;
    if (which === 'review') {
      const all = F.dcards['ol-' + course.id];
      host.innerHTML = `<section class="syl-sec"><h2>Review all</h2><p class="syl-note">${counts(all)} across ${course.weeks.length} weeks.</p>
        <div class="syl-cta"><a class="btn btn-primary" href="#/quiz/study/ol-${esc(course.id)}">Study all ${all.length} cards <span aria-hidden="true">→</span></a></div></section>
        <section class="syl-sec"><h2>By week</h2><ol class="syl-weeks">${course.weeks.map((w, i) => { const wk = F.dcards[`ol-${course.id}-${i + 1}`]; return `<li><a href="${wk.length ? `#/quiz/study/ol-${esc(course.id)}-${i + 1}` : `#/syllabi/${esc(course.id)}/${i + 1}`}"><span class="syl-wk">Week ${i + 1}</span><b>${esc(w.t)}</b><span class="syl-cnt">${wk.length ? counts(wk) : 'No flashcards this week'}</span></a></li>`; }).join('')}</ol></section>
        <section class="syl-sec"><h2>Games</h2><p class="syl-note">The games below use this course’s cases and Guide topics. Choose the Ruling, Match-up and Timeline draw on the case cards; the Guide Quiz draws on the Guide.</p>${gameLinks('ol-' + course.id)}</section>`;
      return;
    }
    const deck = F.dcards[`ol-${course.id}-${which}`] || [];
    if (!deck.length) { host.innerHTML = `<h2>Flashcards for this week</h2><p class="syl-note">No flashcards cover this week’s cases or Guide topics yet.</p>`; return; }
    const gs = deck.filter(c => c.g), cs = deck.filter(c => !c.g);
    host.innerHTML = `<h2>Flashcards for this week</h2><p class="syl-note">${counts(deck)}: the case cards for the cases this week cites, and the Guide cards for its Guide topics. Tap a card to see its answer.</p>
      <div class="syl-cta"><a class="btn btn-primary" href="#/quiz/study/ol-${esc(course.id)}-${which}">Study these ${deck.length} cards <span aria-hidden="true">→</span></a><a class="btn btn-ghost" href="#/syllabi/${esc(course.id)}/review">All flashcards for this course</a></div>
      <details class="fc-peeks"><summary>Preview the cards</summary>${gs.length ? `<h3>Guide cards</h3>${gs.map(cardHtml).join('')}` : ''}${cs.length ? `<h3>Case cards</h3>${cs.map(cardHtml).join('')}` : ''}</details>`;
  }
  function viewSyllabi(cid, wk) {
    withData([['syllabi', 'SYLLABI'], ...(cid ? [['picks/outlines', 'PICKS_outlines'], ['guide', 'GUIDE']] : [])], (Y, P, G) => {
      const B = { books: P ? P.b : [] }, caseById = new Map(P ? P.c.map(c => [c.id, c]) : []);   // only what the outlines name
      const course = cid && Y.courses.find(c => c.id === cid);
      const done = lsJson(SYL_DONE) || {};
      const top = `<div class="learn-top">${learnTabs('syllabi')}</div>`;
      const prog = c => { const d = (done[c.id] || []).length; return d ? `<span class="syl-prog" role="img" aria-label="${d} of ${c.weeks.length} weeks done" title="${d} of ${c.weeks.length} weeks done"><i style="width:${Math.round(100 * d / c.weeks.length)}%"></i></span>` : ''; };
      const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
      if (!course) {
        app.innerHTML = `<div class="fade-in">${top}<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><span>Course outlines</span></div>
          <h1>Course outlines</h1><p>Law school courses laid out week by week, the way casebook courses are taught. Each week pairs a theme with the Supreme Court cases to read, law review articles from the index, explainer videos, the matching Guide topics and textbook chapters.</p></div>
          <section class="section syl-list"><div class="syl-grid">${Y.courses.map(c => `<a class="syl-card" href="#/syllabi/${esc(c.id)}">${courseCover(c)}<span class="syl-card-body"><b>${esc(c.title)}</b><span class="syl-blurb">${esc(c.blurb)}</span><span class="syl-meta">${c.weeks.length} weeks · ${esc(levelName(c.level))}${prog(c)}</span></span></a>`).join('')}</div></section></div>`;
        return;
      }
      const rev = wk === 'review';
      const N = course.weeks.length, n = rev ? 0 : Math.min(Math.max(parseInt(wk, 10) || 0, 0), N), id = esc(course.id);
      const dn = new Set(done[course.id] || []);
      const cnt = w => [(w.p || []).length && plural(w.p.length, 'primary source'), w.c.length && plural(w.c.length, 'case'), (w.k || []).length && plural(w.k.length, 'classic reading'), w.a.length && plural(w.a.length, 'article'), w.v.length && plural(w.v.length, 'video')].filter(Boolean).join(' · ');
      const short = course.title.split(':')[0];
      const nav = `<nav class="syl-nav" aria-label="Course navigation">
        <a class="syl-nav-course" href="#/syllabi/${id}"><span>${esc(short)}</span>${prog(course)}</a>
        <a href="#/syllabi/${id}" class="syl-ov${n === 0 && !rev ? ' on' : ''}"${n === 0 && !rev ? ' aria-current="page"' : ''}><span class="syl-wn" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h10"/></svg></span><span class="syl-wt">Course overview</span></a>
        <a href="#/syllabi/${id}/review" class="syl-ov${rev ? ' on' : ''}"${rev ? ' aria-current="page"' : ''}><span class="syl-wn" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="4" y="6" width="13" height="15" rx="2"/><path d="M7 3h13v15"/></svg></span><span class="syl-wt">Flashcard review</span></a>
        <span class="syl-nav-h">Weeks</span>
        <ol>${course.weeks.map((w, i) => `<li><a href="#/syllabi/${id}/${i + 1}" class="${n === i + 1 ? 'on' : ''}${dn.has(i + 1) ? ' done' : ''}"${n === i + 1 ? ' aria-current="page"' : ''} title="Week ${i + 1}: ${esc(w.t)}"><span class="syl-wn">${dn.has(i + 1) ? '✓' : i + 1}</span><span class="syl-wt">${esc(w.t)}</span></a></li>`).join('')}</ol></nav>`;
      const crumbs = `<div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><a href="#/syllabi">Course outlines</a>${n ? `<span>/</span><a href="#/syllabi/${id}">${esc(short)}</a>` : ''}</div>`;
      let main;
      if (rev) {
        main = `${crumbs}<span class="eyebrow">${esc(levelName(course.level))} · ${N} weeks</span><h1 class="syl-h1">Flashcard review</h1><p class="syl-lede">Every flashcard from ${esc(course.title)} in one place: the case cards for the cases the weeks cite, and the Guide cards for the Guide topics they cover.</p>
          <div class="syl-fc" data-fc="review"><p class="syl-note">Loading the cards…</p></div>`;
      } else if (!n) {
        const bks = course.books.map(b => B.books.find(x => x.id === b)).filter(Boolean);
        const tot = k => course.weeks.reduce((s, w) => s + w[k].length, 0);
        const next = course.weeks.findIndex((_, i) => !dn.has(i + 1)) + 1;
        main = `${crumbs}<div class="syl-banner">${courseCover(course, true)}</div>
          <span class="eyebrow">${esc(levelName(course.level))} · ${N} weeks</span><h1 class="syl-h1">${esc(course.title)}</h1><p class="syl-lede">${esc(course.blurb)}</p>
          <div class="syl-cta"><a class="btn btn-primary" href="#/syllabi/${id}/${next || 1}">${!dn.size ? 'Start week 1' : next ? `Continue with week ${next}` : 'Review from week 1'} <span aria-hidden="true">→</span></a><a class="btn btn-ghost" href="#/syllabi/${id}/review">Flashcard review</a>${dn.size ? `<span class="syl-cta-p">${dn.size} of ${N} weeks done</span>` : ''}</div>
          <div class="syl-stats"><div><b>${tot('c')}</b><span>cases</span></div><div><b>${tot('a')}</b><span>articles</span></div><div><b>${tot('v')}</b><span>videos</span></div>${bks.length ? `<div><b>${bks.length}</b><span>textbook${bks.length === 1 ? '' : 's'}</span></div>` : ''}</div>
          <section class="syl-sec"><h2>Course outline</h2><ol class="syl-weeks">${course.weeks.map((w, i) => `<li><a href="#/syllabi/${id}/${i + 1}"><span class="syl-wk">Week ${i + 1}</span><b>${esc(w.t)}</b><span class="syl-cnt">${cnt(w)}</span>${dn.has(i + 1) ? '<span class="syl-chk">✓ Done</span>' : ''}</a></li>`).join('')}</ol></section>
          ${bks.length ? `<section class="syl-sec"><h2>Textbooks</h2><p class="syl-note">Each week names the chapters to read in ${bks.length === 1 ? 'this book' : 'these books'}.</p><div class="syl-books">${bks.map(b => `<a class="syl-book" href="#/book/${esc(b.id)}">${bookCover(b, 'sm')}<span><b>${esc(b.title)}</b><span>${esc(b.authors.join(', '))}</span></span></a>`).join('')}</div></section>` : ''}
          <p class="attrib">${course.id === 'philosophy' ? 'The weeks follow the main lines of political thought the framers drew on, in the order the Constitution’s clauses took them up; the case, article and video selections are drawn from this site’s collection by topic. Primary texts are public domain (Project Gutenberg, Wikisource and the Library of Congress); the clause links and their bases are credited on each week.' : `Week sequences are modelled on published law school syllabi; the case, article and video selections are drawn from this site's collection by topic and are suggestions, not any school's actual assignments. Chapter numbers follow recent editions of each textbook.`}</p>`;
      } else {
        const w = course.weeks[n - 1], icon = w.g[0];
        const cases = w.c.map(x => caseById.get(x)).filter(Boolean), arts = w.a.map(artRec).filter(Boolean), classics = (w.k || []).map(artRec).filter(Boolean);
        const guides = w.g.map(g => G.topics.find(t => t.id === g)).filter(Boolean);
        const reads = (w.r || []).map(r => ({ b: B.books.find(b => b.id === r.b), ch: r.ch })).filter(r => r.b);
        try { localStorage.setItem(SYL_LAST, JSON.stringify({ c: course.id, w: n })); } catch (e) {}
        main = `${crumbs}<span class="eyebrow">Week ${n} of ${N}</span><h1 class="syl-h1">${esc(w.t)}</h1>
          <p class="syl-sum">${[cnt(w), reads.length && plural(reads.length, 'textbook reading'), guides.length && plural(guides.length, 'Guide topic')].filter(Boolean).join(' · ')}</p>
          ${guides.length ? `<section class="syl-sec"><h2>In the Guide</h2><div class="syl-guides">${guides.map(t => `<a class="guide-card" href="#/guide/${esc(t.id)}">${guideIcon(t.id)}<span class="guide-body"><b>${esc(t.title)}</b><span>${esc(t.tagline)}</span></span></a>`).join('')}</div></section>` : ''}
          ${w.v.length ? `<section class="syl-sec"><h2>Watch</h2><div class="vgrid syl-vgrid">${w.v.map(v => `<button class="vtile" data-video="${esc(v.id)}" data-title="${esc(v.t)}" data-ch="${esc(v.ch || '')}" aria-label="Play ${esc(cleanTitle(v.t))}">${videoThumb({ t: v.t, ch: v.ch || '', len: v.len || '' }, icon)}</button>`).join('')}</div></section>` : ''}
          ${reads.length ? `<section class="syl-sec"><h2>Textbook</h2><ul class="syl-reads">${reads.map(r => `<li><a class="syl-rc" href="#/book/${esc(r.b.id)}" tabindex="-1" aria-hidden="true">${bookCover(r.b, 'sm')}</a><div><span class="syl-rk">Read</span><p class="syl-ch">${esc(r.ch)}</p><a class="syl-rb" href="#/book/${esc(r.b.id)}">${esc(r.b.title)}</a><span class="syl-ra">${esc(r.b.authors.join(', '))}</span></div></li>`).join('')}</ul></section>` : ''}
          ${(w.p || []).length ? `<section class="syl-sec"><h2>Primary sources</h2><p class="syl-note">Founding-era and historical texts, each opened in the site’s reader at the assigned section.</p><ol class="syl-cases syl-prims">${w.p.map(x => `<li><a href="#/${esc(x.h)}"><b>${esc(x.t)}</b><span>${esc(x.s)}</span></a>${x.n ? `<p class="syl-pn-note">${esc(x.n)}</p>` : ''}${sylClauses(x)}</li>`).join('')}</ol>${w.p.some(x => x.cl) ? `<p class="attrib">Clause links: “Informs” names the clauses of the Constitution a text is tied to, each with its basis. The tie is drawn from the document listings in <i>The Founders’ Constitution</i> (Philip B. Kurland and Ralph Lerner, eds., University of Chicago Press and Liberty Fund), which is not free to reuse, so it is linked, not copied, and from the public-domain <i>Constitution Annotated</i> (Congressional Research Service).</p>` : ''}</section>` : ''}
          ${cases.length ? `<section class="syl-sec"><h2>Cases</h2><ol class="syl-cases">${cases.map(c => `<li><a href="#/case/${esc(c.id)}"><b>${esc(c.n)}</b><span>${[usCit(c), String(c.y || '').slice(0, 4)].filter(Boolean).map(esc).join(' · ')}</span></a></li>`).join('')}</ol></section>` : ''}
          ${classics.length ? `<section class="syl-sec"><h2>Classic readings</h2><p class="syl-note">Foundational, widely cited articles on this week’s topic.</p><div class="cards">${classics.map(a => card(a)).join('')}</div></section>` : ''}
          ${arts.length ? `<section class="syl-sec"><h2>${classics.length ? 'More articles' : 'Articles'}</h2><div class="cards">${arts.map(a => card(a)).join('')}</div></section>` : ''}
          <section class="syl-sec syl-fc" data-fc="${n}"><h2>Flashcards for this week</h2><p class="syl-note">Loading the cards…</p></section>
          <div class="syl-foot"><button class="btn ${dn.has(n) ? 'btn-ghost syl-isdone' : 'btn-ghost'}" data-done aria-pressed="${dn.has(n)}">${dn.has(n) ? '✓ Week completed' : 'Mark week as complete'}</button>
            <div class="syl-pn">${n > 1 ? `<a class="btn btn-ghost" href="#/syllabi/${id}/${n - 1}"><span aria-hidden="true">←</span> Week ${n - 1}</a>` : `<a class="btn btn-ghost" href="#/syllabi/${id}"><span aria-hidden="true">←</span> Overview</a>`}${n < N ? `<a class="btn btn-primary" href="#/syllabi/${id}/${n + 1}">Week ${n + 1} <span aria-hidden="true">→</span></a>` : `<a class="btn btn-primary" href="#/syllabi/${id}">Course overview</a>`}</div></div>`;
      }
      app.innerHTML = `<div class="fade-in">${top}<div class="syl-layout">${nav}<div class="syl-main">${main}</div></div></div>`;
      const fcHost = app.querySelector('.syl-fc');
      if (fcHost) Promise.all(FC_SRC.map(([a, b]) => loadData(a, b))).then(([F0, GC, Y2]) => { if (fcHost.isConnected) sylFlash(fcHost, fcAugment(F0, GC, Y2), course, fcHost.dataset.fc); }).catch(() => { fcHost.innerHTML = ''; });
      const ol = app.querySelector('.syl-nav ol'), on = ol && ol.querySelector('a.on');
      if (on && innerWidth < 900) ol.scrollLeft = on.parentNode.offsetLeft - ol.clientWidth / 2 + on.offsetWidth / 2;
      app.querySelector('[data-done]')?.addEventListener('click', () => {
        const d = lsJson(SYL_DONE) || {}, s = new Set(d[course.id] || []);
        if (s.has(n)) s.delete(n); else s.add(n);
        d[course.id] = [...s].sort((a, b) => a - b);
        try { localStorage.setItem(SYL_DONE, JSON.stringify(d)); } catch (e) {}
        viewSyllabi(cid, wk);
      });
    });
  }

  function viewGuide() { withData([['guide', 'GUIDE'], ['advanced', 'ADVANCED']], (G, A) => renderGuide(G, A)); }
  function renderGuide(G, A) {
    const groups = [...new Set(G.topics.map(t => t.group))];
    app.innerHTML = `<div class="fade-in">
      <div class="learn-top">${quizTabs('guide')}</div>
      <section class="hero guide-hero"><div class="hero-inner" style="padding:64px 24px 54px">
        <span class="eyebrow">Beginner's Guide</span>
        <h1 style="max-width:18ch">The essential guide to <em>constitutional law.</em></h1>
        <p class="lede">Start with ${G.topics.length} core topics, each with a plain-English overview, short explainer videos and longer lectures from law schools, the landmark cases, and readable articles. Then go deeper in the <a href="#/guide" data-jump="advanced" style="color:var(--accent)">advanced doctrine</a> below: every major doctrine, test and case, with excerpts from the opinions themselves.</p>
        <div class="suggest" style="margin-top:22px"><a class="chip on" href="#/guide" data-jump="beginner">Beginner topics</a><a class="chip" href="#/guide" data-jump="advanced">Advanced doctrine</a><a class="chip" href="#/research-guides">Research guides</a><a class="chip" href="#/corner">Originalist's Corner</a></div>
      </div></section>
      <div id="beginner"></div>
      ${groups.map(g => `<section class="section" style="padding-top:44px">
        <div class="section-head"><div><h2>${esc(g)}</h2></div></div>
        <div class="guide-grid">${G.topics.filter(t => t.group === g).map((t, i) => `<a class="guide-card" href="#/guide/${t.id}">
          ${guideIcon(t.id)}
          <span class="guide-body"><b>${esc(t.title)}</b><span>${esc(t.tagline)}</span>
          <span class="guide-meta">${t.videos.length + (t.lectures || []).length} videos · ${t.cases.length} cases · ${(t.books || []).length} book${(t.books || []).length === 1 ? '' : 's'} · ${t.articles.length} readings</span></span>
        </a>`).join('')}</div>
      </section>`).join('')}
      <section class="section advanced-intro" id="advanced" style="padding-top:70px">
        <div class="adv-banner">
          <span class="eyebrow">Advanced</span>
          <h2>Constitutional law in depth</h2>
          <p>A doctrine-by-doctrine treatment of American constitutional law in ${A.parts.length} parts, organized after the chapter structure of Chemerinsky's <em>Constitutional Law: Principles and Policies</em>. Each section explains the doctrine and sets out the black-letter tests. It links the controlling cases, quotes key passages from the opinions, and includes in-depth commentary from the Library of Congress&rsquo;s <em>Constitution Annotated</em> on how each doctrine developed and has been applied, along with related scholarship and founding-era sources.</p>
        </div>
        <div class="adv-grid">${A.parts.map((p, i) => `<a class="adv-card" href="#/doctrine/${p.id}">
          <span class="adv-num">${esc(p.title.split('.')[0])}</span>
          <span class="adv-body"><b>${esc(p.title.replace(/^[IVXL]+\.\s*/, ''))}</b><span>${esc(p.summary || '')}</span>
          <em>${p.sections.length} section${p.sections.length === 1 ? '' : 's'} · ${p.sections.reduce((n, s) => n + s.cases.length, 0)} cases</em></span>
        </a>`).join('')}</div>
      </section>
    </div>`;
    app.querySelectorAll('[data-jump]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); document.getElementById(a.dataset.jump).scrollIntoView({ behavior: 'smooth' }); }));
  }

  /* ------------------------------------------------------------ advanced doctrine */
  /* Learning to the research doctrine pages (#/doctrines/<id>) that draw on a Guide topic or an Advanced doctrine section:
     data/doctrine-learn.js (scripts/build_doctrine_learn.py, the doctrine pages' own Guide and section lists turned
     around) with names and counts from data/doctrines-index.js. Resolves to [null, null] when either is missing. */
  const doctrineLearn = () => Promise.all([loadData('doctrine-learn', 'DOCTRINE_LEARN'), loadData('doctrines-index', 'DOCTRINES_INDEX')]).catch(() => [null, null]);
  const researchLinks = (ids, X) => (ids || []).map(id => X.d.find(d => d[0] === id)).filter(Boolean)
    .map(d => `<a href="#/doctrines/${esc(d[0])}">${esc(d[1])}</a> <span class="muted">${fmt(d[4])} cases · ${fmt(d[5])} articles</span>`).join(' · ');
  function viewDoctrine(partId, secId) {
    withData([['advanced', 'ADVANCED'], ['quizzes', 'QUIZZES'], ['picks/doctrine', 'PICKS_doctrine']], (A, Q) => A.parts.some(p => p.id === partId)
      ? withData([[`commentary/${partId}`, `COMMENTARY_${partId}`]], C => renderDoctrine(A, partId, secId, Q, C)) : renderDoctrine(A, partId, secId, Q, null));
  }
  // In-depth commentary from the Constitution Annotated (CRS, Library of Congress; public domain)
  function commentaryHtml(C, secId) {
    const essays = (C && C.sections[secId]) || [];
    if (!essays.length) return '';
    const words = e => e.p.reduce((n, p) => n + p.replace(/<[^>]+>/g, '').split(/\s+/).length, 0);
    const total = essays.reduce((n, e) => n + words(e), 0);
    const depth = id => Math.max(0, id.split('.').length - Math.min(...essays.map(x => x.id.split('.').length)));
    return `<div class="doc-block commentary">
      <div class="commentary-h"><div><h3>In depth: how the doctrine has developed</h3>
        <p>${essays.length} essay${essays.length === 1 ? '' : 's'} from the <i>Constitution Annotated</i> tracing the history, the leading cases and how the Court has applied this doctrine (${fmt(Math.round(total / 230))} min read).</p></div>
        <button class="btn btn-ghost btn-sm" data-expand-all>Expand all</button></div>
      ${essays.map((e, i) => `<details class="essay" data-essay="${esc(e.id)}" style="--d:${depth(e.id)}" ${i === 0 ? 'open' : ''}>
        <summary><span class="essay-id">${esc(e.id)}</span><b>${esc(e.title)}</b><em>${Math.max(1, Math.round(words(e) / 230))} min</em></summary>
        <div class="essay-body">${e.p.map(p => `<p>${p}</p>`).join('')}</div>
      </details>`).join('')}
      <p class="attrib">From <i>Constitution of the United States of America: Analysis and Interpretation</i> (the "Constitution Annotated"), prepared by the Congressional Research Service, Library of Congress (2022 ed.). A U.S. government work in the public domain. Footnotes are omitted; the annotated edition with full citations is at <a href="https://constitution.congress.gov/" target="_blank" rel="noopener">constitution.congress.gov</a>. Developments after 2022 are covered in the summaries above.</p>
    </div>`;
  }
  function renderDoctrine(A, partId, secId, Q, C) {
    if (!partId && A.parts[0]) { location.replace('#/doctrine/' + A.parts[0].id); return; }   // bare #/doctrine: open the first part
    const pi = A.parts.findIndex(p => p.id === partId);
    const p = A.parts[pi];
    if (!p) return viewNotFound();
    const prev = A.parts[pi - 1], next = A.parts[pi + 1];
    const excerpt = e => `<figure class="excerpt">
      <blockquote>${esc(e.t)}</blockquote>
      <figcaption>${e.id ? `<a href="#/case/${esc(e.id)}"><i>${esc(e.n)}</i></a>` : `<i>${esc(e.n)}</i>`}${e.cit ? `, ${esc(e.cit)}` : ''} (${e.y}) · <span>${esc(e.src || '')}</span>${e.pdf ? ` · <a href="${esc(e.pdf)}" target="_blank" rel="noopener">PDF ↗</a>` : ''}</figcaption>
    </figure>`;
    app.innerHTML = `<div class="fade-in"><div class="doctrine">
      <aside class="doc-toc">
        <a class="doc-back" href="#/guide">← Beginner's Guide</a>
        <h4>Advanced doctrine</h4>
        <ol>${A.parts.map(x => `<li class="${x.id === p.id ? 'cur' : ''}"><a href="#/doctrine/${x.id}">${esc(x.title)}</a>
          ${x.id === p.id ? `<ul>${x.sections.map(s => `<li><a href="#/doctrine/${x.id}/${s.id}" data-sec="${s.id}">${esc(s.title)}</a></li>`).join('')}</ul>` : ''}</li>`).join('')}</ol>
      </aside>
      <article class="doc-main">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><a href="#/guide">Beginner's Guide</a><span>/</span><a href="#/guide" data-adv>Advanced doctrine</a></div>
        <h1>${esc(p.title)}</h1>
        ${p.summary ? `<p class="guide-tagline">${esc(p.summary)}</p>` : ''}
        ${p.sections.map(s => `<section class="doc-sec" id="sec-${s.id}">
          <h2 class="doc-h">${esc(s.title)}</h2>
          <div class="doc-body">${s.html}</div>
          ${s.cases.length ? `<div class="doc-block"><h3>Key cases</h3><ul class="case-list">${s.cases.map(c => `<li>${c.id ? `<a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a>` : `<i>${esc(c.n)}</i>`}${c.cit ? ` <span class="cit">${esc(c.cit)}</span>` : ''} <span class="yr">(${c.y})</span><div>${esc(c.note || '')}</div></li>`).join('')}</ul></div>` : ''}
          ${s.excerpts.length ? `<div class="doc-block"><h3>From the opinions</h3>${s.excerpts.map(excerpt).join('')}</div>` : ''}
          ${commentaryHtml(C, s.id)}
          ${(s.corner.length || s.articles.length) ? `<div class="doc-block doc-more">
            ${s.corner.length ? `<div><h3>Originalist's Corner</h3><div class="tags">${s.corner.map(c => `<a class="tag corner-tag" href="#/corner/${esc(c)}">${esc(CORNER_NAMES[c] || c)}</a>`).join('')}</div></div>` : ''}
            ${s.articles.length ? `<div><h3>Scholarship</h3><ul class="mini-list">${s.articles.map(artRec).filter(Boolean).map(a => `<li><a class="t" href="${articleHref(a)}">${esc(a.t)}</a><div class="m">${esc(a.a.slice(0, 2).join(', '))}${a.a.length > 2 ? ' et al.' : ''} · ${esc(journalById[a.j]?.name || '')}${a.y ? ' · ' + a.y : ''}${a.c != null ? ' · ' + fmt(a.c) + ' citations' : ''}</div></li>`).join('')}</ul></div>` : ''}
          </div>` : ''}
        </section>`).join('')}
        ${quizHtml('doctrine:' + p.id, Q && Q.doctrine[p.id], 'Socratic review: ' + p.title.replace(/^[IVXL]+\.\s*/, ''), 'Questions in the style of a law school cold call: the facts, holdings and reasoning of the key cases, and how the rules apply to new hypotheticals.')}
        <p class="attrib" style="margin-top:28px">Doctrinal summaries written for Lex Constitutio, following the organization of Erwin Chemerinsky, <i>Constitutional Law: Principles and Policies</i> (7th ed. 2023). They are a study aid, not legal advice, and doctrine changes; check the current Term. Opinion excerpts are public-domain text from the <i>United States Reports</i> (Library of Congress), supremecourt.gov slip opinions, and Wikisource transcriptions. Open casebooks for edited cases and notes: <i>Constitutional Structures</i> (N. Gomez-Velez), <i>Constitutional Law II</i>, and other H2O casebooks at opencasebook.org (CC BY-NC-SA).</p>
        <div class="guide-nav">
          ${prev ? `<a href="#/doctrine/${prev.id}"><small>← Previous</small>${esc(prev.title)}</a>` : '<span></span>'}
          ${next ? `<a href="#/doctrine/${next.id}" style="text-align:right"><small>Next →</small>${esc(next.title)}</a>` : '<span></span>'}
        </div>
      </article>
    </div></div>`;
    const go = id => { const el = document.getElementById('sec-' + id); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
    app.querySelectorAll('[data-sec]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); history.replaceState(null, '', `#/doctrine/${p.id}/${a.dataset.sec}`); go(a.dataset.sec); }));
    // the research doctrine pages that draw on each section (data/doctrine-learn.js, scripts/build_doctrine_learn.py)
    doctrineLearn().then(([DL, X]) => {
      if (!DL || !X) return;
      for (const sec of p.sections) {
        const ids = DL.a[`${p.id}/${sec.id}`], h = ids && app.querySelector(`#sec-${sec.id} .doc-h`);
        if (!h || !h.isConnected || h.nextElementSibling?.classList.contains('doc-research')) continue;
        const links = researchLinks(ids, X);
        if (links) h.insertAdjacentHTML('afterend', `<p class="doc-research">Research page${ids.length > 1 ? 's' : ''}: ${links}</p>`);
      }
    });
    app.querySelector('[data-adv]').addEventListener('click', e => { e.preventDefault(); location.hash = '#/guide'; setTimeout(() => document.getElementById('advanced')?.scrollIntoView(), 300); });
    // case names in the doctrine text link to their case pages, as scripts/build_learn_links.py matched them (data/learn-links.js)
    { const tk = routeToken; loadData('learn-links', 'LEARN_LINKS').then(L => {
      if (tk !== routeToken || !L || !L.d) return;
      for (const s of p.sections) {
        const m = L.d[`${p.id}/${s.id}`], body = m && app.querySelector(`#sec-${s.id} .doc-body`);
        if (!body) continue;
        body.querySelectorAll('em, i').forEach(el => {
          const id = m[el.innerHTML];
          if (!id || el.closest('a')) return;
          const a = document.createElement('a'); a.className = 'doc-case'; a.href = '#/case/' + id;
          el.replaceWith(a); a.appendChild(el);
        });
      }
    }).catch(() => {}); }
    if (Q) mountQuiz(app, 'doctrine:' + p.id, Q.doctrine[p.id] || [], [...p.sections.flatMap(s => [...s.cases.map(c => c.n), ...s.excerpts.map(e => e.n)])]);
    mountDoctrineNarration();
    app.querySelectorAll('[data-expand-all]').forEach(b => b.addEventListener('click', () => {
      const ds = b.closest('.commentary').querySelectorAll('details.essay');
      const open = [...ds].some(d => !d.open);
      ds.forEach(d => { d.open = open; });
      b.textContent = open ? 'Collapse all' : 'Expand all';
    }));
    if (secId) setTimeout(() => go(secId), 60);
  }
  function doctrineHref(A, secId) {
    for (const p of A.parts) if (p.sections.some(s => s.id === secId)) return { href: `#/doctrine/${p.id}/${secId}`, title: p.sections.find(s => s.id === secId).title, part: p.title };
    return null;
  }
  function viewGuideTopic(id) { withData([['guide', 'GUIDE'], ['picks/guide', 'PICKS_guide'], ['advanced', 'ADVANCED'], ['quizzes', 'QUIZZES'], ['foundations', 'FOUNDATIONS']], (G, P, A, Q, F) => renderGuideTopic(G, P, id, A, Q, F)); }
  function renderGuideTopic(G, P, id, A, Q, F) {
    const cases = new Map(scdbLinks({ cases: P.c }).cases.map(c => [c.id, c]));
    const i = G.topics.findIndex(t => t.id === id);
    const t = G.topics[i];
    if (!t) return viewNotFound();
    const prev = G.topics[i - 1], next = G.topics[i + 1];
    const arts = t.articles.map(artRec).filter(Boolean);
    const [main, ...more] = t.videos;
    app.innerHTML = `<div class="fade-in"><div class="article guide-page">
      <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><a href="#/guide">Beginner's Guide</a><span>/</span><span>${esc(t.group)}</span></div>
        <div class="guide-title">${guideIcon(t.id)}<h1>${esc(t.title)}</h1></div>
        <p class="guide-tagline">${esc(t.tagline)}</p>
        ${(() => {
          const f = F && F.topics[t.id];
          if (!f) return '';
          const cls = (f.clauses || []).map(cid => P.k.find(c => c.id === cid)).filter(Boolean);
          const ovClause = cls.find(c => c.conan && c.conan.overview);
          const ov = ovClause && ovClause.conan.overview;
          const [, secIds] = GUIDE_LINKS[t.id] || [[], []];
          const adv = secIds.map(x => doctrineHref(A, x)).filter(Boolean);
          const clip = q => q.length > 420 ? q.slice(0, 420).replace(/\s+\S*$/, '') + '…' : q;
          return `<section class="found glossable">
            ${f.basics.length ? `<h2>The basics</h2>${f.basics.map(sec => `${sec.h ? `<h3>${esc(sec.h)}</h3>` : ''}${sec.paras.map(p => `<p>${esc(p)}</p>`).join('')}`).join('')}
            <p class="attrib">Adapted from OpenStax, <i>American Government 3e</i>: ${f.src.map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a>`).join('; ')}. Licensed CC BY 4.0; access for free at openstax.org.</p>` : ''}
            ${cls.length ? `<h2>In the Constitution</h2><div class="found-clauses">${cls.map(c => `<a class="found-clause" href="#/corner/constitution?c=${esc(c.id)}"><span>${esc(c.loc)} · ${esc(c.name)}</span><q>${esc(clip(c.hl))}</q><em>Open the annotation →</em></a>`).join('')}</div>` : ''}
            ${ov ? `<h2>How the Court has read it</h2>${ov.paras.slice(0, 3).map(p => `<p>${p}</p>`).join('')}
            <p class="attrib">From the <i>Constitution Annotated</i> (Congressional Research Service), “${esc(ov.title)}”; public domain. <a href="#/corner/constitution?c=${esc(ovClause.id)}">Read the full annotation, the leading cases and founding-era commentary →</a></p>` : ''}
            ${adv.length ? `<div class="found-next"><span class="f-icon">§</span><div><b>Ready for more? Continue in the advanced section</b><ul>${adv.map(x => `<li><a href="${x.href}">${esc(x.title)}</a> <span>${esc(x.part || '')}</span></li>`).join('')}</ul></div></div>` : ''}
          </section>`;
        })()}
        ${main ? `<h2>Watch</h2>
          <div class="vcarousel" id="vcarousel">
            <div class="vc-stage"></div>
            ${t.videos.length > 1 ? `<button class="vc-nav vc-prev" aria-label="Previous video">‹</button><button class="vc-nav vc-next" aria-label="Next video">›</button>` : ''}
          </div>
          <div class="vc-foot"><div class="embed-cap vc-cap"></div>${t.videos.length > 1 ? `<div class="vc-dots">${t.videos.map((_, i) => `<button data-vi="${i}" aria-label="Video ${i + 1}"></button>`).join('')}</div>` : ''}</div>` : ''}
        ${(t.lectures || []).length ? `<h2>Lectures and debates</h2>
          <p class="muted-line" style="margin-top:-4px">Longer talks, debates and panels on this topic from law schools, universities and civic institutions.</p>
          <div class="vgrid guide-lectures">${t.lectures.map(v => videoTile(v, t.id)).join('')}</div>` : ''}
        ${(t.books || []).length ? `<h2>Start with a book</h2>
        <div class="guide-books">${t.books.map(bid => P.b.find(x => x.id === bid)).filter(Boolean).map(b => `<a class="guide-book" href="#/book/${esc(b.id)}">
          ${bookCover(b, 'sm')}
          <span><b>${esc(b.title.split(':')[0])}</b><em>${esc(b.authors.join(', '))} · ${b.year}</em><span>${esc(b.note)}</span>
          ${b.gr ? `<small>${stars(b.gr.rating)} ${b.gr.rating.toFixed(2)} on Goodreads</small>` : ''}</span>
        </a>`).join('')}</div>` : ''}
        <h2>Essential cases</h2>
        <div class="cards">${t.cases.map(x => {
          const c = x.id && cases.get(x.id);
          return c ? caseCard(c) : `<article class="card"><h3>${esc(x.n)}</h3><div class="card-meta"><span>${x.y}</span></div></article>`;
        }).join('')}</div>
        <h2>Start reading</h2>
        <p class="muted-line" style="margin-top:-4px">Widely cited, accessible articles from the index on this topic.</p>
        <div class="cards">${arts.map(a => card(a)).join('')}</div>
        ${(() => {
          const [cornerIds, secIds] = GUIDE_LINKS[t.id] || [[], []];
          const secs = secIds.map(s => doctrineHref(A, s)).filter(Boolean);
          if (!cornerIds.length && !secs.length) return '';
          return `<h2>Go deeper</h2>
          <div class="deeper">
            ${cornerIds.length ? `<div class="deeper-col"><div class="deeper-h"><span class="f-icon">❦</span><div><b>Originalist's Corner</b><span>What Blackstone, The Federalist, Story, the Convention debates and early statutes said.</span></div></div>
              <ul class="mini-list">${cornerIds.map(c => `<li><a class="t" href="#/corner/${c}">${esc(CORNER_NAMES[c] || c)}</a><div class="m">Founding-era sources →</div></li>`).join('')}</ul></div>` : ''}
            ${secs.length ? `<div class="deeper-col"><div class="deeper-h"><span class="f-icon">§</span><div><b>Advanced doctrine</b><span>The black-letter tests, the full case law, and excerpts from the opinions.</span></div></div>
              <ul class="mini-list">${secs.map(s => `<li><a class="t" href="${s.href}">${esc(s.title)}</a><div class="m">${esc(s.part)}</div></li>`).join('')}</ul></div>` : ''}
          </div>`;
        })()}
        ${quizHtml('guide:' + t.id, Q && Q.guide[t.id], 'Quiz: ' + t.title, 'Five questions on this page: the overview, the key ideas, and the landmark cases.')}
        <div class="guide-nav">
          ${prev ? `<a href="#/guide/${prev.id}"><small>← Previous</small>${esc(prev.title)}</a>` : '<span></span>'}
          ${next ? `<a href="#/guide/${next.id}" style="text-align:right"><small>Next →</small>${esc(next.title)}</a>` : '<span></span>'}
        </div>
      </div>
      <aside>
        <div class="panel"><h4>Go deeper</h4><ul class="mini-list">
          ${t.topics.map(tp => topicById[tp] ? `<li><a class="t" href="${hashFor('search', { topic: tp })}">${esc(topicById[tp].name)}</a><div class="m">${fmt(topicCount[tp] || 0)} articles in the index</div></li>` : '').join('')}
          <li><a class="t" href="${hashFor('impact', { topic: t.topics[0] })}">Most cited in this area</a><div class="m">Ranked by citations</div></li>
          ${t.wex ? `<li><a class="t" href="${esc(t.wex)}" target="_blank" rel="noopener">Cornell LII Wex entry ↗</a><div class="m">Legal encyclopedia</div></li>` : ''}
        </ul></div>
        <div class="panel" id="guide-doctrines" hidden></div>
        <div class="panel"><h4>All beginner topics</h4><ul class="mini-list toc">${G.topics.map(x => `<li><a class="t ${x.id === id ? 'cur' : ''}" href="#/guide/${x.id}">${esc(x.title)}</a></li>`).join('')}</ul></div>
      </aside>
    </div></div>`;
    if (Q) mountQuiz(app, 'guide:' + t.id, Q.guide[t.id] || [], t.cases.map(c => c.n));
    mountCarousel(t.videos, t.id);
    glossify(app.querySelectorAll('.glossable p, .guide-tagline'));
    mountGuideNarration(id);
    { const el = document.getElementById('guide-doctrines'), tk = routeToken;   // research doctrine pages on this topic
      doctrineLearn().then(([DL, X]) => {
        const ids = DL && X && DL.g[t.id];
        if (!ids || tk !== routeToken || !el || !el.isConnected) return;
        const items = ids.map(id => X.d.find(d => d[0] === id)).filter(Boolean);
        if (!items.length) return;
        el.innerHTML = `<h4>Research page${items.length > 1 ? 's' : ''}</h4><ul class="mini-list">${items.map(d => `<li><a class="t" href="#/doctrines/${esc(d[0])}">${esc(d[1])}</a><div class="m">${fmt(d[4])} cases · ${fmt(d[5])} articles</div></li>`).join('')}</ul>`;
        el.hidden = false;
      });
    }
  }

  /* ------------------------------------------------------------ glossary: hover definitions for legal terms */
  let glossRx = null, glossTerms = null;
  function glossify(nodes) {
    loadData('glossary', 'GLOSSARY').then(GL => {
      if (!glossRx) {
        glossTerms = Object.keys(GL.terms).sort((a, b) => b.length - a.length);
        const pat = glossTerms.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s+')).join('|');
        glossRx = new RegExp('\\b(' + pat + ')(?:s|es)?\\b', 'gi');
      }
      const done = new Set();
      nodes.forEach(node => {
        const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT, { acceptNode: n => n.parentElement.closest('a, .gloss, h1, h2, h3') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
        const texts = [];
        while (walker.nextNode()) texts.push(walker.currentNode);
        for (const tn of texts) {
          const txt = tn.nodeValue;
          let m, frag = null, last = 0;
          glossRx.lastIndex = 0;
          while ((m = glossRx.exec(txt))) {
            const key = glossTerms.find(t => t.toLowerCase() === m[1].toLowerCase().replace(/\s+/g, ' '));
            if (!key || done.has(key)) continue;
            done.add(key);
            frag = frag || document.createDocumentFragment();
            frag.append(txt.slice(last, m.index));
            const sp = document.createElement('span');
            sp.className = 'gloss'; sp.dataset.g = key; sp.tabIndex = 0; sp.textContent = m[0];
            frag.append(sp);
            last = m.index + m[0].length;
          }
          if (frag) { frag.append(txt.slice(last)); tn.replaceWith(frag); }
        }
      });
      let tip = document.getElementById('gloss-tip');
      if (!tip) { tip = document.createElement('div'); tip.id = 'gloss-tip'; tip.className = 'gloss-tip'; tip.hidden = true; document.body.append(tip); }
      let hideT;
      const show = el => {
        const g = GL.terms[el.dataset.g];
        if (!g) return;
        clearTimeout(hideT);
        tip.innerHTML = `<b>${esc(el.dataset.g)}</b><p>${esc(g.s)}</p><a href="${esc(g.url)}" target="_blank" rel="noopener">${g.src === 'wex' ? 'Full entry on Cornell LII Wex' : 'U.S. Courts glossary'} ↗</a><small>${g.src === 'wex' ? 'Wex, Legal Information Institute (CC BY-NC-SA)' : 'United States Courts'}</small>`;
        tip.hidden = false;
        const r = el.getBoundingClientRect();
        tip.style.left = Math.min(Math.max(10, r.left + scrollX), document.documentElement.clientWidth - tip.offsetWidth - 10) + 'px';
        tip.style.top = (r.bottom + scrollY + 6) + 'px';
      };
      const hide = () => { hideT = setTimeout(() => { tip.hidden = true; }, 180); };
      document.querySelectorAll('.gloss').forEach(el => {
        el.addEventListener('mouseenter', () => show(el)); el.addEventListener('focus', () => show(el));
        el.addEventListener('mouseleave', hide); el.addEventListener('blur', hide);
      });
      tip.onmouseenter = () => clearTimeout(hideT);
      tip.onmouseleave = hide;
    }).catch(() => {});
  }


  /* ------------------------------------------------------------ statutes in the Supreme Court */
  const STAT_TAGS = { labor: 'Labor & Employment', business: 'Business & Antitrust', environment: 'Environment & Energy', tax: 'Taxation', benefits: 'Social Welfare Programs',
    education: 'Education', health: 'Health', tech: 'Technology & Communications', ip: 'Intellectual Property' };
  const statTagName = t => STAT_TAGS[t] || topicById[t]?.name || t;
  function viewStatutes(id, params) {
    if (!id) return withData([['statutes', 'STATUTES']], ST => renderStatuteIndex(ST, params));
    id = decodeURIComponent(id);
    withData([['statutes', 'STATUTES']], ST => {
      if (!ST.statutes.some(s => s.id === id)) return viewNotFound();
      withData([['statutes', 'STATUTES'], ['statute-cases/' + id, 'STATUTE_CASES_' + id]], (_, R) => renderStatutePage(ST, id, R, params));
    });
  }
  function renderStatuteIndex(ST, params) {
    const tag = params.get('tag') || '', q = (params.get('q') || '').trim().toLowerCase();
    const tags = [...new Set(ST.statutes.flatMap(s => s.tags))].sort((a, b) => statTagName(a).localeCompare(statTagName(b)));
    const list = ST.statutes.filter(s => (!tag || s.tags.includes(tag)) && (!q || (s.n + ' ' + s.blurb).toLowerCase().includes(q)));
    const sort = params.get('sort') || 'cases';
    if (sort === 'cases') list.sort((a, b) => b.cases.length - a.cases.length);
    app.innerHTML = `<div class="fade-in"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/code">Statutes</a><span>/</span><span>Major federal statutes</span></div>
        <h1>Major federal statutes</h1>
        <p>${ST.statutes.length} federal statutes the Supreme Court has interpreted or reviewed, each with a summary, a link to its text, and the cases on this site that turned on it or discuss it. Hover over a statute's name in a case summary to see a short description. For every section of federal law, with its history and the decisions that cite it, see <a href="#/code">the U.S. Code</a>.</p>${codeTabs()}</div>
      <section class="section" style="padding-top:22px">
        <form class="stat-search" data-stat-search><input type="search" name="q" value="${esc(params.get('q') || '')}" placeholder="Find a statute, e.g. Voting Rights Act" aria-label="Find a statute"></form>
        <div class="suggest" data-keep-scroll style="margin:14px 0 6px"><a class="chip ${!tag ? 'on' : ''}" href="${hashFor('statutes', { sort, q: q || undefined })}">All · ${ST.statutes.length}</a>${tags.map(t => `<a class="chip ${tag === t ? 'on' : ''}" href="${hashFor('statutes', { tag: t, sort, q: q || undefined })}">${esc(statTagName(t))} · ${ST.statutes.filter(s => s.tags.includes(t)).length}</a>`).join('')}</div>
        <div class="seg stat-sort" data-keep-scroll role="group" aria-label="Sort"><a class="${sort === 'cases' ? 'on' : ''}" href="${hashFor('statutes', { tag: tag || undefined, q: q || undefined, sort: 'cases' })}">Most cases</a><a class="${sort === 'az' ? 'on' : ''}" href="${hashFor('statutes', { tag: tag || undefined, q: q || undefined, sort: 'az' })}">A–Z</a></div>
        <div class="stat-grid">${list.map(s => `<a class="stat-card" href="#/statutes/${esc(s.id)}"><b>${esc(s.n)}</b><p>${esc(s.blurb)}</p><span>${s.cases.length ? `${fmt(s.cases.length)} case${s.cases.length === 1 ? '' : 's'}` : 'No indexed cases'} · ${s.tags.map(statTagName).map(esc).join(', ')}</span></a>`).join('') || '<p class="muted-line">No statutes match.</p>'}</div>
        <p class="attrib" style="margin-top:24px">${esc(ST.src)}</p>
      </section></div>`;
    app.querySelector('[data-stat-search]').addEventListener('submit', e => { e.preventDefault(); location.hash = hashFor('statutes', { tag: tag || undefined, sort, q: e.target.q.value.trim() || undefined }); });
  }
  /* A statute's legislative history: the enacting bill, its sponsor, and the key actions with the recorded votes
     (Congress.gov for laws since 1973, the Wikipedia infobox for older ones), and the public law as enacted. */
  function cleanBillRef(bill, url) {
    const m = /^\[(https?:\/\/\S+)\s+(.+)\]$/.exec(String(bill || '').trim());
    if (m) return { label: m[2].trim(), url: url || m[1].trim() };
    return { label: String(bill || '').trim(), url: url || '' };
  }
  function statuteHistory(s) {
    const L = s.leg;
    if (!L || (!L.actions?.length && !L.plaw)) return '';
    const fromCg = L.src === 'congress';
    const b = cleanBillRef(L.bill, L.url);
    const ord = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] || 'th'));
    const head = [b.label && (b.url ? `<a href="${esc(b.url)}" target="_blank" rel="noopener">${esc(b.label)}</a>` : esc(b.label)) + (L.congress ? `, ${ord(L.congress)} Congress` : ''),
      L.sponsor && `sponsored by ${esc(L.sponsor)}`, L.title && fromCg && `“${esc(L.title)}”`].filter(Boolean).join(' · ');
    const rows = (L.actions || []).map(a => `<dt>${esc(fmtDate(a.d))}</dt><dd>${esc(a.t)}${a.v ? ` <b>${esc(a.v)}</b>` : ''}${a.url ? ` · <a href="${esc(a.url)}" target="_blank" rel="noopener">${/govtrack/.test(a.url) ? 'vote' : 'roll call'} ↗</a>` : ''}${a.cr ? ` · <a href="${esc(a.cr.url)}" target="_blank" rel="noopener" title="Congressional Record, daily edition">Cong. Rec. ${esc(a.cr.pages)} ↗</a>` : ''}</dd>`).join('');
    return `<h2>Legislative history</h2>
        ${head ? `<p class="muted-line" style="margin-top:-6px">${head}</p>` : ''}
        ${rows ? `<dl class="kv" style="grid-template-columns:150px 1fr;margin:10px 0 6px">${rows}</dl>` : ''}
        ${L.plaw ? `<p><a href="${esc(L.plaw.url)}" target="_blank" rel="noopener">The law as enacted: ${esc(L.plaw.label)} ↗</a></p>` : ''}
        <p class="attrib">${rows ? (fromCg ? 'Bill, sponsor, key actions and recorded votes from <a href="https://www.congress.gov/" target="_blank" rel="noopener">Congress.gov</a> (Library of Congress); roll calls from the House Clerk and the Senate; Congressional Record pages on GovInfo.' : `Bill, sponsor and votes from the legislative-history box of the Wikipedia article <a href="${esc(s.wiki.url)}" target="_blank" rel="noopener">“${esc(s.wiki.title)}”</a> (CC BY-SA 4.0); Congress.gov has no bill record for laws this old.`) + ' ' : ''}${L.plaw ? 'Enacted text from GovInfo (U.S. Government Publishing Office).' : ''}</p>`;
  }

  function renderStatutePage(ST, id, R, params) {
    const s = ST.statutes.find(x => x.id === id);
    document.title = `${s.n} · Lex Constitutio`;
    const all = params.get('all') === '1';
    const cs = R.c, caseLink = ([cid, n, cit, y]) => `<a href="#/case/${esc(cid)}"><b>${esc(n)}</b> <span>${esc(cit)}${y ? ` (${y})` : ''}</span></a>`;
    const shown = all ? cs : cs.slice(0, 25);
    let lastH = null;
    const body = s.paras.map(p => { const h = p.h && p.h !== lastH ? `<h3>${esc(p.h)}</h3>` : ''; lastH = p.h; return h + `<p>${esc(p.p)}</p>`; }).join('');
    const related = ST.statutes.filter(x => x.id !== s.id && x.tags.some(t => s.tags.includes(t))).sort((a, b) => b.tags.filter(t => s.tags.includes(t)).length - a.tags.filter(t => s.tags.includes(t)).length || b.cases.length - a.cases.length).slice(0, 8);
    app.innerHTML = `<div class="fade-in"><div class="article">
      <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/code">Statutes</a><span>/</span><a href="#/statutes">Major federal statutes</a></div>
        <h1>${esc(s.n)}</h1>
        <div class="publine">${[s.enacted && `Enacted by the ${s.enacted}`, s.publaw && `Pub. L. ${s.publaw.replace(/^Pub\.?\s*L\.?\s*(No\.)?\s*/i, '')}`, s.stat].filter(Boolean).map(esc).join(' · ') || 'Federal statute'}</div>
        <div class="abstract plain">${esc(s.blurb)}</div>
        <div class="actions">${(() => { const m = s.link && /govinfo\.gov\/link\/uscode\/(\w+)\/([\w-]+)/.exec(s.link.url); return m ? `<a class="btn btn-primary" href="#/code/${esc(m[1])}/${esc(m[2])}">Read it in the U.S. Code</a>` : ''; })()}${s.link ? `<a class="btn btn-ghost" href="${esc(s.link.url)}" target="_blank" rel="noopener">Official text ↗</a>` : ''}${s.wiki.url ? `<a class="btn btn-ghost" href="${esc(s.wiki.url)}" target="_blank" rel="noopener">Wikipedia ↗</a>` : ''}</div>
        <h2>About the statute</h2>
        <div class="prose-sm stat-body">${body}</div>
        <p class="attrib">Text adapted from the Wikipedia article <a href="${esc(s.wiki.url)}" target="_blank" rel="noopener">“${esc(s.wiki.title)}”</a>, licensed under <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>.${s.link ? ` Statute text: ${esc(s.link.label)}.` : ''}</p>
        ${statuteHistory(s)}
        <div id="st-landmark-leghist"></div>
        <h2>Notes of decisions <small>(${fmt(cs.length)} Supreme Court cases)</small></h2>
        ${cs.length ? `<p class="muted-line" style="margin-top:-6px">Ranked by later citations. ${s.coded ? `${fmt(s.coded)} turned on this statute according to the Supreme Court Database; the rest name it in their summaries.` : 'Cases whose summaries name this statute.'}</p>
          <ul class="stat-cases">${shown.map(c => `<li>${caseLink(c)}${c[4] ? `<p>${esc(c[4])}</p>` : ''}${c[5] ? `<em>${fmt(c[5])} later citations</em>` : ''}</li>`).join('')}</ul>
          ${!all && cs.length > 25 ? `<a class="btn btn-ghost" href="${hashFor('statutes/' + s.id, { all: 1 })}">Show all ${fmt(cs.length)} cases</a>` : ''}` : '<p class="muted-line">No indexed cases name this statute.</p>'}
        <div id="stat-opn"></div>
      </div>
      <aside>
        <div class="panel"><h4>Details</h4><dl class="kv">
          ${s.enacted ? `<dt>Enacted by</dt><dd>${esc(s.enacted)}</dd>` : ''}
          ${s.publaw ? `<dt>Public law</dt><dd>${esc(s.publaw)}</dd>` : ''}
          ${s.stat ? `<dt>Statutes at Large</dt><dd>${esc(s.stat)}</dd>` : ''}
          ${s.link ? `<dt>Text</dt><dd><a href="${esc(s.link.url)}" target="_blank" rel="noopener">${esc(s.link.label)}</a></dd>` : ''}
          ${s.leg && s.leg.bill ? (() => { const b = cleanBillRef(s.leg.bill, s.leg.url); return `<dt>Bill</dt><dd>${b.url ? `<a href="${esc(b.url)}" target="_blank" rel="noopener">${esc(b.label)}</a>` : esc(b.label)}</dd>`; })() : ''}
          ${s.leg && s.leg.plaw && (!s.link || s.leg.plaw.url !== s.link.url) ? `<dt>As enacted</dt><dd><a href="${esc(s.leg.plaw.url)}" target="_blank" rel="noopener">${esc(s.leg.plaw.label)}</a></dd>` : ''}
          <dt>Areas</dt><dd>${s.tags.map(t => `<a class="tag" href="${hashFor('statutes', { tag: t })}">${esc(statTagName(t))}</a>`).join(' ')}</dd>
        </dl></div>
        ${related.length ? `<div class="panel"><h4>Related statutes</h4><ul class="mini-list">${related.map(x => `<li><a class="t" href="#/statutes/${esc(x.id)}">${esc(x.n)}</a><div class="m">${fmt(x.cases.length)} cases</div></li>`).join('')}</ul></div>` : ''}
        <div class="panel" id="stat-doctrines" hidden></div>
      </aside></div></div>`;
    mountFollow(app.querySelector('.article .actions'), 's', s.id, s.n);
    // Doctrines whose cases construe this statute (docs/data/doctrine-statutes.js, reverse of doctrine pages)
    Promise.all([loadData('doctrine-statutes', 'DOCTRINE_STATUTES'), loadData('doctrines-index', 'DOCTRINES_INDEX')]).then(([DS, DI]) => {
      const host = document.getElementById('stat-doctrines');
      if (!host || !DS || !DS.d || !DI || !DI.d) return;
      const dname = new Map(DI.d.map(r => [r[0], r[1]]));
      const hits = [];
      for (const [did, rows] of Object.entries(DS.d)) {
        const m = rows.find(r => r[0] === s.id);
        if (m && dname.has(did)) hits.push([did, dname.get(did), (m[3] || []).length]);
      }
      if (!hits.length) return;
      hits.sort((a, b) => b[2] - a[2] || a[1].localeCompare(b[1]));
      host.hidden = false;
      host.innerHTML = `<h4>Doctrines</h4><div class="tags" style="margin-bottom:6px">${hits.map(([did, nm]) => `<a class="tag" href="#/doctrines/${esc(did)}">${esc(nm)}</a>`).join('')}</div>
        <p class="attrib" style="margin:6px 0 0">Constitutional doctrines whose landmark cases construe this statute.</p>`;
    }).catch(() => {});
    // more notes of decisions: opinions whose text names the statute (statute-notes.js, found by string matching)
    if (R.o.length) document.getElementById('stat-opn').innerHTML = `<h3>Also naming this statute in the opinion <small>(${fmt(R.n)} more Supreme Court cases)</small></h3>
        <p class="muted-line">Found by reading the opinion text: the majority opinion names the statute at least twice. Ranked by how often it does.</p>
        <ul class="stat-cases">${R.o.map(c => `<li>${caseLink(c)}<em>names it ${c[4]} times</em></li>`).join('')}</ul>`;
    // pre-1994 GovInfo legislative history links (Public Papers, Statutes at Large, Serial Set finding aid)
    loadData('landmark-leghist', 'LANDMARK_LEGHIST').then(LH => {
      const host = document.getElementById('st-landmark-leghist');
      const rec = host && LH && LH.statutes && LH.statutes[s.id];
      if (!rec) return;
      const items = [];
      if (rec.bill && !(s.leg && s.leg.url)) items.push(`<div style="margin:6px 0"><div style="font-size:12px;color:var(--ink-3);text-transform:uppercase;letter-spacing:.04em">Bill</div><div><a href="${esc(rec.bill.url)}" target="_blank" rel="noopener">${esc(rec.bill.label)} ↗</a></div></div>`);
      if (rec.stat && !(s.leg && s.leg.plaw)) items.push(`<div style="margin:6px 0"><div style="font-size:12px;color:var(--ink-3);text-transform:uppercase;letter-spacing:.04em">As enacted</div><div><a href="${esc(rec.stat.url)}" target="_blank" rel="noopener">${esc(rec.stat.label)} ↗</a></div></div>`);
      if (rec.ppp && rec.ppp.length) items.push(`<div style="margin:6px 0"><div style="font-size:12px;color:var(--ink-3);text-transform:uppercase;letter-spacing:.04em">Presidential papers (${rec.yr})</div><div>${rec.ppp.map(p => `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.label)} ↗</a>`).join(' · ')}<div style="font-size:12px;color:var(--ink-3)">Signing and veto statements in the <i>Public Papers of the Presidents</i> (GovInfo).</div></div></div>`);
      items.push(`<div style="margin:6px 0"><div style="font-size:12px;color:var(--ink-3);text-transform:uppercase;letter-spacing:.04em">Committee reports</div><div><a href="https://www.govinfo.gov/app/collection/serialset" target="_blank" rel="noopener">Congressional Serial Set (1817–1998, GovInfo) ↗</a></div></div>`);
      host.innerHTML = `<div class="panel" style="margin:12px 0 18px">
        <h3 style="margin-top:0">Pre-1994 official sources <span style="font-weight:400;font-size:13px;color:var(--ink-3)">(enacted ${rec.yr})</span></h3>
        ${items.join('')}
        <p style="display:block;color:var(--ink-3);font-size:12px;margin:8px 0 0">Links verified against GovInfo official sitemaps (<code>PPP</code>, <code>STATUTE</code>). Bound Congressional Record (<code>CRECB</code>) links are omitted because GovInfo currently indexes 1999–2018 only.</p>
      </div>`;
    }).catch(() => {});
  }
  // hover blurbs: wrap the first mention of each statute in a link to its page with a two-sentence tooltip
  let statRx = null;
  function statutify(nodes) {
    nodes = [...nodes].filter(Boolean);
    if (!nodes.length) return;
    loadData('statute-refs', 'STATUTE_REFS').then(ST => {
      if (!statRx) statRx = ST.statutes.map(s => { try { return [s, new RegExp(s.rx.replace(/\(\?i\)/g, ''), 'g')]; } catch (e) { return null; } }).filter(Boolean);
      const done = new Set();
      nodes.forEach(node => {
        if (!node.isConnected) return;
        const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT, { acceptNode: n => n.parentElement.closest('a, .stat-ref, .gloss, h1, h2, h3, button') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
        const texts = [];
        while (walker.nextNode()) texts.push(walker.currentNode);
        for (const tn of texts) {
          const txt = tn.nodeValue;
          const hits = [];
          for (const [s, rx] of statRx) {
            if (done.has(s.id)) continue;
            rx.lastIndex = 0;
            const m = rx.exec(txt);
            if (m && m[0].length > 2 && !hits.some(h => m.index < h.end && m.index + m[0].length > h.start)) hits.push({ s, start: m.index, end: m.index + m[0].length });
          }
          if (!hits.length) continue;
          hits.sort((a, b) => a.start - b.start);
          const frag = document.createDocumentFragment();
          let last = 0;
          for (const h of hits) {
            done.add(h.s.id);
            frag.append(txt.slice(last, h.start));
            const a = document.createElement('a');
            a.className = 'stat-ref'; a.href = '#/statutes/' + h.s.id; a.dataset.s = h.s.id; a.textContent = txt.slice(h.start, h.end);
            frag.append(a);
            last = h.end;
          }
          frag.append(txt.slice(last));
          tn.replaceWith(frag);
        }
      });
      let tip = document.getElementById('gloss-tip');
      if (!tip) { tip = document.createElement('div'); tip.id = 'gloss-tip'; tip.className = 'gloss-tip'; tip.hidden = true; document.body.append(tip); }
      let hideT;
      const show = el => {
        const s = ST.statutes.find(x => x.id === el.dataset.s);
        if (!s) return;
        clearTimeout(hideT);
        tip.innerHTML = `<b style="text-transform:none">${esc(s.n)}</b><p>${esc(s.blurb)}</p><a href="#/statutes/${esc(s.id)}">Read more and see ${fmt(s.nc)} cases →</a><small>Summary from Wikipedia (CC BY-SA 4.0)</small>`;
        tip.hidden = false;
        const r = el.getBoundingClientRect();
        tip.style.left = Math.min(Math.max(10, r.left + scrollX), document.documentElement.clientWidth - tip.offsetWidth - 10) + 'px';
        tip.style.top = (r.bottom + scrollY + 6) + 'px';
      };
      const hide = () => { hideT = setTimeout(() => { tip.hidden = true; }, 180); };
      nodes.forEach(n => n.querySelectorAll('.stat-ref:not([data-tip])').forEach(el => {
        el.dataset.tip = 1;
        el.addEventListener('mouseenter', () => show(el)); el.addEventListener('focus', () => show(el));
        el.addEventListener('mouseleave', hide); el.addEventListener('blur', hide);
        el.addEventListener('click', () => { tip.hidden = true; });
      }));
      tip.onmouseenter = () => clearTimeout(hideT);
      tip.onmouseleave = hide;
    }).catch(() => {});
  }


  /* ------------------------------------------------------------ narration (Kokoro voice, follow-along highlighting) */
  // mountNarration(key, host, els): a Listen bar inserted after `host`; els[i] is the page element for timing index i
  let narrScrolledAt = 0;   // the page stops following the narration for a few seconds after the reader scrolls
  ['wheel', 'touchmove', 'keydown'].forEach(ev => addEventListener(ev, () => { narrScrolledAt = Date.now(); }, { passive: true }));
  const fmtClock = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;

  /* ------------------------------------------------------------ audio dock: once any audio on the page starts (guide
     narration, Constitution Annotated essays, oral arguments), a bar fixed to the bottom of the window shows what is
     playing with play/pause, a seekable progress bar and the time, so the reader need not scroll back to the player */
  const dock = document.createElement('div');
  dock.className = 'audio-dock';
  dock.hidden = true;
  dock.innerHTML = `<button class="dock-play" aria-label="Pause"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="i-play" d="M8 5v14l11-7z"/><path class="i-pause" d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg></button>
    <div class="dock-main"><div class="dock-title"></div><div class="dock-bar" role="slider" aria-label="Seek" tabindex="0"><i></i></div></div>
    <span class="dock-time">0:00</span>
    <button class="dock-close" aria-label="Stop and close">×</button>`;
  document.body.appendChild(dock);
  let dockAudio = null;
  const dockFill = dock.querySelector('.dock-bar i'), dockTime = dock.querySelector('.dock-time'), dockPlay = dock.querySelector('.dock-play');
  const dockHide = () => { dock.hidden = true; document.body.classList.remove('has-dock'); };
  const dockSync = () => {
    const a = dockAudio;
    if (!a || !a.isConnected) return dockHide();
    const d = isFinite(a.duration) ? a.duration : 0;
    dockFill.style.width = d ? (100 * a.currentTime / d) + '%' : '0';
    dockTime.textContent = fmtClock(a.currentTime) + (d ? ' / ' + fmtClock(d) : '');
    dock.classList.toggle('playing', !a.paused);
    dockPlay.setAttribute('aria-label', a.paused ? 'Play' : 'Pause');
  };
  const dockTitle = a => {
    const narr = a.closest('.narr');
    if (narr) {          // the section the Listen bar belongs to: the essay's title, or the page's heading
      const essay = narr.closest('details.essay');
      const h = essay ? essay.querySelector('summary') : null;
      return (h ? h.textContent : (app.querySelector('h1') || {}).textContent || 'Narration').trim().replace(/\s+/g, ' ');
    }
    if (a.dataset.dockTitle) return a.dataset.dockTitle;   // set by the player that owns it (podcast episodes)
    const tab = app.querySelector('.player-tabs .on');   // an oral argument: the case and the recording
    return [(app.querySelector('h1') || {}).textContent, tab && tab.lastChild.textContent].filter(Boolean).join(' · ').trim().replace(/\s+/g, ' ') || 'Audio';
  };
  document.addEventListener('play', e => {
    if (e.target.tagName !== 'AUDIO') return;
    dockAudio = e.target;
    dock.querySelector('.dock-title').textContent = dockTitle(e.target);
    dock.hidden = false;
    document.body.classList.add('has-dock');
    dockSync();
  }, true);
  ['pause', 'timeupdate', 'durationchange', 'seeked'].forEach(ev => document.addEventListener(ev, e => { if (e.target === dockAudio) dockSync(); }, true));
  document.addEventListener('ended', e => { if (e.target === dockAudio) { dockSync(); dockHide(); } }, true);
  addEventListener('hashchange', () => setTimeout(dockSync, 50));      // a new page removes its players (and stops them)
  dockPlay.addEventListener('click', () => { if (!dockAudio) return; dockAudio.paused ? dockAudio.play() : dockAudio.pause(); });
  dock.querySelector('.dock-close').addEventListener('click', () => { if (dockAudio) dockAudio.pause(); dockHide(); });
  const dockSeek = frac => { if (dockAudio && isFinite(dockAudio.duration)) dockAudio.currentTime = Math.max(0, Math.min(1, frac)) * dockAudio.duration; };
  dock.querySelector('.dock-bar').addEventListener('click', e => { const r = e.currentTarget.getBoundingClientRect(); dockSeek((e.clientX - r.left) / r.width); });
  dock.querySelector('.dock-bar').addEventListener('keydown', e => {
    if (!dockAudio) return;
    if (e.key === 'ArrowRight') dockAudio.currentTime += 10;
    else if (e.key === 'ArrowLeft') dockAudio.currentTime = Math.max(0, dockAudio.currentTime - 10);
    else if (e.key === ' ') { e.preventDefault(); dockPlay.click(); }
  });

  function mountNarration(key, host, els) {
    if (!host) return;
    loadData('narration', 'NARRATION').then(N => {
      const it = N.items[key];
      if (!it || (it.r2 && !N.r2) || !host.isConnected) return;
      const base = (it.r2 ? N.r2.replace(/\/$/, '') + '/' : '') + it.p;
      const bar = document.createElement('div');
      bar.className = 'narr';
      bar.innerHTML = `<button class="narr-play" aria-label="Listen to this section"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="i-play" d="M8 5v14l11-7z"/><path class="i-pause" d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg><span>Listen</span></button>
        <div class="narr-track" hidden><div class="narr-bar"><i></i></div><span class="narr-time">0:00 / ${fmtClock(it.d)}</span><button class="narr-speed" title="Playback speed">1×</button></div>
        <span class="narr-len">${Math.max(1, Math.round(it.d / 60))} min</span>
        <audio preload="none" src="${esc(base)}.mp3"></audio>`;
      host.insertAdjacentElement('afterend', bar);
      const audio = bar.querySelector('audio'), play = bar.querySelector('.narr-play'), track = bar.querySelector('.narr-track');
      const fill = bar.querySelector('.narr-bar i'), time = bar.querySelector('.narr-time'), speedBtn = bar.querySelector('.narr-speed');
      let segs = null, cur = -1;
      const SPEEDS = [1, 1.25, 1.5, 2, 0.75];
      const loadSegs = () => segs ? Promise.resolve(segs) : fetch(base + '.json').then(r => r.json()).then(j => (segs = j.s));
      const mark = i => {
        if (i === cur) return;
        if (cur >= 0 && els[cur]) els[cur].classList.remove('narr-on');
        cur = i;
        const el = els[i];
        if (!el) return;
        el.classList.add('narr-on');
        const r = el.getBoundingClientRect();
        if (Date.now() - narrScrolledAt > 5000 && (r.top < 80 || r.bottom > innerHeight - 40)) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      };
      audio.addEventListener('timeupdate', () => {
        const t = audio.currentTime;
        fill.style.width = (100 * t / (audio.duration || it.d)) + '%';
        time.textContent = `${fmtClock(t)} / ${fmtClock(audio.duration || it.d)}`;
        if (!segs) return;
        let k = segs.findIndex(s => t < s[1]);
        if (k < 0) k = segs.length - 1;
        mark(segs[k][2]);
      });
      audio.addEventListener('play', () => { bar.classList.add('playing'); document.querySelectorAll('audio').forEach(a => a !== audio && a.pause()); });
      audio.addEventListener('pause', () => bar.classList.remove('playing'));
      audio.addEventListener('ended', () => { if (cur >= 0 && els[cur]) els[cur].classList.remove('narr-on'); cur = -1; });
      play.addEventListener('click', () => {
        if (!audio.paused) return audio.pause();
        track.hidden = false; bar.classList.add('started');
        // play inside the click itself (browsers refuse play() once the gesture has passed); the timing file for the
        // highlighting loads alongside, and its absence only turns the highlighting off
        audio.play().catch(() => toast('The audio could not be played.'));
        loadSegs().catch(() => {});
      });
      bar.querySelector('.narr-bar').addEventListener('click', e => {
        const r = e.currentTarget.getBoundingClientRect();
        audio.currentTime = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * (audio.duration || it.d);
      });
      speedBtn.addEventListener('click', () => {
        const nx = SPEEDS[(SPEEDS.indexOf(audio.playbackRate) + 1) % SPEEDS.length];
        audio.playbackRate = nx; speedBtn.textContent = nx + '×';
      });
      // click a paragraph while listening to jump to it
      els.forEach((el, i) => el && el.addEventListener('click', e => {
        if (!bar.classList.contains('started') || !segs || e.target.closest('a, button')) return;
        const s = segs.find(x => x[2] === i);
        if (s) { audio.currentTime = s[0] + 0.01; if (audio.paused) audio.play(); }
      }));
    }).catch(() => {});
  }
  function mountGuideNarration(id) {
    const h1 = app.querySelector('.guide-title h1'), tag = app.querySelector('.guide-tagline');
    const found = app.querySelector('section.found');
    const els = [h1, tag, ...(found ? found.querySelectorAll('h2, h3, p:not(.attrib), .found-clause') : [])];
    mountNarration('guide/' + id, tag || h1, els);
  }
  function mountDoctrineNarration() {
    app.querySelectorAll('section.doc-sec').forEach(sec => {
      const h = sec.querySelector('.doc-h'), body = sec.querySelector('.doc-body');
      mountNarration('doctrine/' + sec.id.replace(/^sec-/, ''), h, [h, ...(body ? body.querySelectorAll('p, li, .testbox-h') : [])]);
    });
    // Constitution Annotated essays (audio on Cloudflare R2): 0 is the essay title, then its paragraphs
    app.querySelectorAll('details.essay[data-essay]').forEach(d => {
      const sum = d.querySelector('summary'), body = d.querySelector('.essay-body');
      mountNarration('conan/' + d.dataset.essay, sum, [sum.querySelector('b'), ...(body ? body.querySelectorAll(':scope > p') : [])]);
    });
  }

  /* ------------------------------------------------------------ books */
  function stars(r) {
    const pct = Math.max(0, Math.min(100, (r / 5) * 100));
    return `<span class="stars" aria-label="${r} out of 5"><span class="stars-fill" style="width:${pct}%">★★★★★</span>★★★★★</span>`;
  }
  function bookCover(b, cls = '') {
    return b.cover ? `<img class="cover ${cls}" loading="lazy" src="${esc(b.cover)}" alt="Cover of ${esc(b.title)}" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'cover cover-fallback ${cls}',textContent:${esc(JSON.stringify(b.title.split(':')[0]))}}))">`
      : `<div class="cover cover-fallback ${cls}">${esc(b.title.split(':')[0])}</div>`;
  }
  function bookTile(b) {
    return `<a class="btile" href="#/book/${esc(b.id)}">
      ${bookCover(b)}
      <span class="bt">${esc(b.title.split(':')[0])}</span>
      <span class="ba">${esc(b.authors.join(', '))} · ${b.year}</span>
      <span class="bm">${b.gr ? `${stars(b.gr.rating)} <b>${b.gr.rating.toFixed(2)}</b>` : ''}${b.nr ? `<span class="brev">${b.nr} review${b.nr === 1 ? '' : 's'}</span>` : ''}</span>
      ${b.cites ? `<span class="bcite" title="Scholarly citations (${esc(b.cites.src)})">${citeIcon}${fmt(b.cites.n)} citations</span>` : ''}
    </a>`;
  }
  function viewBooks(params) { withData([['books-list', 'BOOKS_LIST']], B => renderBooks(B, params)); }
  function renderBooks(B, params) {
    const st = { cat: params.get('cat') || '', sort: params.get('sort') || '', q: params.get('q') || '', set: params.get('set') === 'all' ? 'all' : '' };
    const go = patch => { location.hash = hashFor('books', Object.assign({}, st, patch)); };
    const pq = parseQuery(st.q);
    const pool = st.set === 'all' ? B.books : B.books.filter(b => b.essential !== false);
    // influence: essentials first, then scholarly citations, then Goodreads readership
    const influence = b => (b.essential !== false ? 1e7 : 0) + (b.cites?.n ?? 0) * 50 + Math.min(b.gr?.count ?? 0, 200000) / 20;
    let list = pool.filter(b => (!st.cat || b.cat === st.cat || (st.cat === 'Introductions & Primers' && b.intro)) &&
      (!pq.terms.length || pq.terms.every(t => (b.title + ' ' + b.authors.join(' ') + ' ' + b.note).toLowerCase().includes(t))));
    if (st.sort === 'rating') list = list.slice().sort((a, b) => (b.gr?.rating ?? 0) - (a.gr?.rating ?? 0));
    else if (st.sort === 'popular') list = list.slice().sort((a, b) => (b.gr?.count ?? 0) - (a.gr?.count ?? 0));
    else if (st.sort === 'cited') list = list.slice().sort((a, b) => (b.cites?.n ?? -1) - (a.cites?.n ?? -1));
    else if (st.sort === 'year') list = list.slice().sort((a, b) => a.year - b.year);
    else list = list.slice().sort((a, b) => influence(b) - influence(a));
    const grouped = !st.sort && !st.q && !st.cat;
    const nEss = B.books.filter(b => b.essential !== false).length;
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Books</span></div>
        <h1>${st.set === 'all' ? 'Books' : 'Essential books'}</h1>
        <p>${st.set === 'all' ? `${fmt(B.books.length)} influential books on American constitutional law, including the ${nEss} essentials.` : `${nEss} essential books on American constitutional law, from founding-era classics to today's debates.`} Each book page links to law review book reviews, the publisher, and reader ratings.</p>${articleTabs('books')}</div>
      <div class="wrap" style="padding-top:22px">
        <div class="lec-filters">
          <form id="bk-form" class="lec-search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="bk-q" type="search" placeholder="Search books or authors…" value="${esc(st.q)}"></form>
          <div class="seg" role="group" aria-label="Collection">
            <button data-set="" class="${st.set !== 'all' ? 'on' : ''}">Essential (${nEss})</button>
            <button data-set="all" class="${st.set === 'all' ? 'on' : ''}">All books (${fmt(B.books.length)})</button>
          </div>
          <div class="seg" role="group" aria-label="Sort">
            <button data-sort="" class="${!st.sort ? 'on' : ''}">By topic</button>
            <button data-sort="rating" class="${st.sort === 'rating' ? 'on' : ''}">Top rated</button>
            <button data-sort="cited" class="${st.sort === 'cited' ? 'on' : ''}">Most cited</button>
            <button data-sort="popular" class="${st.sort === 'popular' ? 'on' : ''}">Most read</button>
            <button data-sort="year" class="${st.sort === 'year' ? 'on' : ''}">Chronological</button>
          </div>
        </div>
        <div class="suggest" style="margin:14px 0 26px"><button class="chip ${!st.cat ? 'on' : ''}" data-cat="">All</button>${B.categories.map(c => `<button class="chip ${st.cat === c ? 'on' : ''}" data-cat="${esc(c)}">${c === 'Introductions & Primers' ? '★ Good first reads' : esc(c)}</button>`).join('')}</div>
        ${grouped ? B.categories.map(c => {
          const items = list.filter(b => b.cat === c);
          return items.length ? `<section class="book-sec"><div class="section-head"><div><h2 style="font-size:26px">${esc(c)}</h2></div><a class="link-arrow" data-scroll-top href="${hashFor('books', { cat: c, set: st.set })}">View all ${items.length} →</a></div><div class="bgrid one-row">${items.slice(0, 12).map(bookTile).join('')}</div></section>` : '';
        }).join('') : (list.length ? `<div class="bgrid">${list.map(bookTile).join('')}</div>` : '<div class="empty"><h3>No books match</h3></div>')}
        <p class="attrib" style="margin-top:30px">Covers and metadata from Open Library. Ratings from Goodreads.</p>
      </div></div>`;
    document.getElementById('bk-form').addEventListener('submit', e => { e.preventDefault(); go({ q: document.getElementById('bk-q').value.trim() }); });
    app.querySelectorAll('[data-set]').forEach(b => b.addEventListener('click', () => go({ set: b.dataset.set })));
    app.querySelectorAll('[data-sort]').forEach(b => b.addEventListener('click', () => go({ sort: b.dataset.sort })));
    app.querySelectorAll('[data-cat]').forEach(b => b.addEventListener('click', () => go({ cat: b.dataset.cat })));
  }
  const bookShard = id => { let h = 0; for (const ch of id) h = (h * 31 + ch.codePointAt(0)) & 0xffff; return h % 64; };   // scripts/build_page_picks.py
  function viewBook(id) { const n = bookShard(id || ''); withData([[`book/${n}`, `BOOK_${n}`], ['book/more', 'BOOK_MORE']], (S, M) => S[id] ? renderBook(addPicks(S[id]), M) : viewNotFound()); }
  function renderBook(P, M) {
    const b = P.b;
    show('book', b);
    const revs = b.reviews.map(artRec).filter(Boolean);
    const citing = (b.sc || []).map(artRec).filter(Boolean);
    const related = (M.c[b.cat] || []).filter(x => x.id !== b.id).slice(0, 6);
    const authorLinks = b.authors.map(n => P.by[normName(n)] ? `<a href="${authorHref(n)}">${esc(n)}</a>` : esc(n)).join(', ');
    const inIndex = b.authors.filter(n => P.by[normName(n)]);
    app.innerHTML = `<div class="fade-in"><div class="article book-page">
      <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/books">Books</a><span>/</span><a href="${hashFor('books', { cat: b.cat })}">${esc(b.cat)}</a></div>
        <div class="book-head">
          ${bookCover(b, 'lg')}
          <div>
            <h1>${esc(b.title)}</h1>
            <div class="byline">${authorLinks}</div>
            <div class="publine">${esc(b.publisher)} · ${b.year}${b.pages ? ` · ${b.pages} pages` : ''}${b.isbn ? ` · ISBN ${esc(b.isbn)}` : ''}</div>
            ${b.gr ? `<a class="gr-box" href="${esc(b.gr.url)}" target="_blank" rel="noopener">${stars(b.gr.rating)}<b>${b.gr.rating.toFixed(2)}</b><span>${fmt(b.gr.count)} Goodreads ratings · read reviews ↗</span></a>` : ''}
            ${b.cites ? `<a class="gr-box cite-box-b" href="${esc(b.cites.url)}" target="_blank" rel="noopener"><span class="cites">${citeIcon}</span><b>${fmt(b.cites.n)}</b><span>scholarly citations · #${b.cites.rank} of ${M.n} books here · ${esc(b.cites.src)} ↗</span></a>` : ''}
            <div class="actions" style="margin-top:18px">
              <a class="btn btn-primary" href="${esc(b.amazon)}" target="_blank" rel="noopener">Amazon ↗</a>
              ${b.pubUrl ? `<a class="btn btn-ghost" href="${esc(b.pubUrl)}" target="_blank" rel="noopener">${b.id === 'federalist' ? 'Free full text (Library of Congress)' : esc(b.publisher)} ↗</a>` : ''}
              ${b.gr ? `<a class="btn btn-ghost" href="${esc(b.gr.url)}" target="_blank" rel="noopener">Goodreads ↗</a>` : ''}
              ${b.ol ? `<a class="btn btn-ghost" href="${esc(b.ol)}" target="_blank" rel="noopener">Open Library ↗</a>` : ''}
            </div>
          </div>
        </div>
        ${b.note ? `<h2>Why it matters</h2>
        <div class="callout">${esc(b.note)}</div>` : ''}
        ${b.blurb ? `<h2>About the book</h2><p class="book-blurb">${esc(b.blurb)}</p><p class="attrib">Description via Goodreads (truncated). <a href="${esc(b.gr.url)}" target="_blank" rel="noopener" style="color:var(--accent)">Full description ↗</a></p>` : ''}
        ${citing.length ? `<h2>Cited on Lex Constitutio <span class="muted-line" style="font-weight:400">· ${citing.length} article${citing.length === 1 ? '' : 's'}</span></h2><ul class="mini-list">${citing.slice(0, 25).map(a => `<li><a class="t" href="${articleHref(a)}">${esc(a.t)}</a><div class="m">${esc((a.a || []).slice(0, 3).join(', '))}${a.y ? ' · ' + a.y : ''}</div></li>`).join('')}</ul>${citing.length > 25 ? `<p class="attrib">Showing the 25 most recent of ${citing.length}.</p>` : ''}<p class="attrib">Articles in this index that cite the book, matched through OpenAlex's citation links; articles whose references OpenAlex has not recorded are not included.</p>` : ''}
        <h2>Law review book reviews</h2>
        ${revs.length ? `<div class="cards">${revs.map(a => card(a)).join('')}</div>` : ''}
        ${b.oaReviews ? `${revs.length ? '<h3 style="margin-top:18px">More reviews</h3>' : ''}<ul class="mini-list">${b.oaReviews.map(r => `<li><a class="t" href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.t)}</a><div class="m">${esc((r.a || []).join(', '))}${r.j ? ' · ' + esc(r.j) : ''}${r.y ? ' ' + r.y : ''}</div></li>`).join('')}</ul><p class="attrib">Reviews outside this index, found through OpenAlex; open a link to confirm it is about this book.</p>` : ''}
        ${!revs.length && !b.oaReviews ? '<p class="muted-line">No reviews of this book are in the index. Try the searches below.</p>' : ''}
        <div class="actions" style="margin-top:14px">
          <a class="btn btn-ghost btn-sm" href="${esc(b.scholar)}" target="_blank" rel="noopener">Find reviews on Google Scholar ↗</a>
          <a class="btn btn-ghost btn-sm" href="${esc(b.jstor)}" target="_blank" rel="noopener">Search JSTOR ↗</a>
          <a class="btn btn-ghost btn-sm" href="${hashFor('search', { q: '"' + b.title.split(':')[0] + '"' })}">Search this index</a>
        </div>
        ${related.length ? `<h2>More in ${esc(b.cat)}</h2><div class="bgrid small">${related.map(bookTile).join('')}</div>` : ''}
      </div>
      <aside>
        <div class="panel"><h4>Details</h4><dl class="kv">
          <dt>Author${b.authors.length > 1 ? 's' : ''}</dt><dd>${b.authors.map(esc).join('<br>')}</dd>
          <dt>Published</dt><dd>${b.year}</dd>
          <dt>Publisher</dt><dd>${esc(b.publisher)}</dd>
          ${b.pages ? `<dt>Pages</dt><dd>${b.pages}</dd>` : ''}
          ${b.isbn ? `<dt>ISBN</dt><dd>${esc(b.isbn)}</dd>` : ''}
          <dt>Topic</dt><dd><a class="tag" href="${hashFor('books', { cat: b.cat })}">${esc(b.cat)}</a>${b.intro ? ' <span class="tag tag-audio">Good first read</span>' : ''}</dd>
        </dl></div>
        ${b.guide ? `<div class="panel"><h4>Recommended in the guide</h4><ul class="mini-list">${b.guide.map(g => `<li><a class="t" href="#/guide/${esc(g.id)}">${esc(g.title)}</a></li>`).join('')}</ul></div>` : ''}
        ${inIndex.length ? `<div class="panel"><h4>Articles by the author</h4><ul class="mini-list">${inIndex.map(n => { const [name, k] = P.by[normName(n)]; return `<li><a class="t" href="${authorHref(n)}">${esc(name)}</a><div class="m">${k} article${k === 1 ? '' : 's'} in the index</div></li>`; }).join('')}</ul></div>` : ''}
      </aside>
    </div></div>`;
  }

  /* ------------------------------------------------------------ originalist's corner */
  const SOURCE_ORDER = ['documents', 'madison', 'federalist', 'antifederalist', 'statutes', 'blackstone', 'tucker', 'story', 'rawle', 'kent', 'cooley', 'vattel', 'locke'];
  /* ------------------------------------------------------------ annotated Constitution (Originalist's Corner) */
  const SRC_LABEL = { story: 'Story, Commentaries (1833)', rawle: 'Rawle, View of the Constitution (1829)', tucker: "Tucker's Blackstone (1803)", federalist: 'The Federalist',
    madison: "Madison's Notes of Debates", kent: "Kent's Commentaries", cooley: "Cooley's General Principles", antifederalist: 'The Anti-Federalists', blackstone: "Blackstone's Commentaries",
    documents: 'Founding documents', vattel: "Vattel's Law of Nations", locke: 'Locke, Two Treatises' };
  function viewConstitution(params) {
    withData([['clause-text', 'CLAUSE_TEXT']], K => {
      const id = clauseAt(K, params.get('c') || '').clause;
      if (id) withData([[`clause/${id}`, `CLAUSE_${id}`]], c => renderConstitution(K, addPicks(c), params));   // everything on the clause is in its own file
      else renderConstitution(K, null, params);
    });
  }
  // ?c= also takes a constitution key (a1s8c3, am4, am14s1, or an alias such as a1s1 or am14), as the circuit decision
  // and split pages link (data/clause-xwalk.js): a key with one clause opens that clause; a key with several (Amendment I)
  // scrolls to the text and marks it, so the reader picks the clause
  function clauseAt(K, sel) {
    if (!sel) return {};
    if (K.clauses.some(c => c.id === sel)) return { clause: sel };
    const of = u => K.clauses.filter(c => c.unit === u), al = K.units.find(u => u.alias === sel);
    const key = of(sel).length ? sel : al ? al.id : of(sel + 's1').length ? sel + 's1' : '';
    if (!key) return {};
    return of(key).length === 1 ? { clause: of(key)[0].id } : { unit: key };
  }
  function renderConstitution(K, clause, params) {
    const sel = params.get('c') || '';
    const mode = params.get('mode') === 'dict' ? 'dict' : 'clauses';
    const byUnit = {};
    for (const c of K.clauses) (byUnit[c.unit] = byUnit[c.unit] || []).push(c);
    const hitUnit = clause ? '' : clauseAt(K, sel).unit || '';
    if (clause) document.title = `${clause.name} · The Annotated Constitution · Lex Constitutio`;
    const go = patch => { const p = { c: sel, mode: mode === 'dict' ? 'dict' : '' }; Object.assign(p, patch); location.hash = hashFor('corner/constitution', p); };
    // a unit's text with its clauses marked (or, in dictionary mode, every word clickable)
    const unitHtml = u => {
      const t = u.text;
      if (mode === 'dict') return t.split(/([A-Za-z]+(?:['’][a-z]+)?)/).map((w, i) => i % 2 ? `<span class="ac-w">${w}</span>` : esc(w)).join('');
      const marks = [];
      for (const c of byUnit[u.id] || []) {
        const at = t.indexOf(c.hl);
        if (at >= 0 && !marks.some(m => at < m.end && at + c.hl.length > m.start)) marks.push({ start: at, end: at + c.hl.length, c });
      }
      marks.sort((a, b) => a.start - b.start);
      let out = '', pos = 0;
      for (const m of marks) {
        out += esc(t.slice(pos, m.start)) + `<a class="ac-cl${m.c.id === sel ? ' on' : ''}" href="${hashFor('corner/constitution', { c: m.c.id })}" data-c="${esc(m.c.id)}" title="${esc(m.c.name)}">${esc(t.slice(m.start, m.end))}</a>`;
        pos = m.end;
      }
      return out + esc(t.slice(pos));
    };
    const groups = [];
    for (const u of K.units) { const g = groups[groups.length - 1]; if (!g || g.name !== u.group) groups.push({ name: u.group, units: [u] }); else g.units.push(u); }
    // "Article I, Section 2, Clause 3" -> "Section 2, Clause 3"; "Amendment XIV, Section 1" -> "Section 1"; a lone clause
    // ("Article VII, Clause 1") or a whole amendment ("Amendment I") needs no small label under its heading
    // (u.alias marks a section or article with a single paragraph, which has no clause numbers)
    const shortLabel = u => u.label.replace(/^(Article [IVX]+|Amendment [IVX]+)(?:, ?|$)/, '').replace(/^Preamble$/, '').replace(u.alias ? /(?:, )?Clause 1$/ : /$^/, '');
    const closingHtml = () => {
      const C = K.closing;
      if (!C) return '';
      return `<section class="ac-group ac-closing"><h2>Attestation and signatures</h2>
        ${C.notes.map(n => `<p class="ac-note">${unitHtml({ id: '', text: n })}</p>`).join('')}
        <div class="ac-signers">${C.signers.map(s => `<div class="ac-signer${s.state ? '' : ' pres'}">${s.state ? `<h3>${esc(s.state)}</h3>` : ''}${s.names.map(n => typeof n === 'string' ? `<span>${esc(n)}</span>` : n.full ? `<span>${esc(n.full)}<small>signed “${esc(n.sig)}”</small></span>` : `<span>${esc(n.sig)}</span>`).join('')}${s.role ? `<em>${esc(s.role)}</em>` : ''}</div>`).join('')}</div>
      </section>`;
    };
    const textHtml = groups.map(g => `<section class="ac-group"><h2>${esc(g.name)}</h2>${g.units.map(u => `<div class="ac-unit${u.id === hitUnit ? ' ac-hit' : ''}" id="u-${u.id}">
        ${/^Amendment/.test(u.label) && g.name !== u.label && (!/Section/.test(u.label) || /Section 1$/.test(u.label)) ? `<h3>${esc(u.label.replace(/, Section \d+$/, ''))}</h3>` : ''}
        ${shortLabel(u) ? `<span class="ac-loc">${esc(shortLabel(u))}</span>` : ''}<p>${unitHtml(u)}</p></div>`).join('')}</section>${g.name === 'Article VII' ? closingHtml() : ''}`).join('');
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><span>The Annotated Constitution</span></div>
        <h1>The Annotated Constitution</h1>
        <p>${mode === 'dict' ? 'Read the Constitution with period dictionaries at hand: tap any word to see what it meant when the text was written, in Johnson (1755), Bailey (1755) and Webster (1828), and in the law dictionaries of Bouvier (1856), Burrill (1860) and Black (1891).' : `Select a highlighted clause to read what it means, how its interpretation has changed, the leading cases and scholarship, and what the founding generation wrote about it. ${K.clauses.length} clauses are annotated. <a href="#/incorporation">Which rights apply to the states? →</a>`}</p>
        <div class="ac-tools">
          <div class="seg" role="group" aria-label="Mode"><button data-mode="clauses" class="${mode === 'clauses' ? 'on' : ''}">Clauses</button><button data-mode="dict" class="${mode === 'dict' ? 'on' : ''}">Read with period dictionaries</button></div>
          ${mode === 'clauses' ? `<select id="ac-jump" class="input" aria-label="Jump to a clause"><option value="">Jump to a clause…</option>${K.clauses.map(c => `<option value="${esc(c.id)}" ${c.id === sel ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</select>` : ''}
          ${window.LexFocus ? LexFocus.button() : ''}
        </div>
        ${cornerTabs(mode === 'dict' ? 'dict' : 'constitution')}</div>
      <div class="ac-layout ${clause ? 'open' : ''}">
        <div class="ac-text ${mode === 'dict' ? 'dict' : ''}">${textHtml}<p class="attrib">Text: National Archives transcription, with original spelling and punctuation, checked word for word against Cornell LII and Wikisource's transcription of the 1787 printing. Passages in [brackets] were changed by later amendments. Signatures appear as written on the parchment, with full names from the National Archives' Founding Fathers pages.</p></div>
        ${clause ? `<aside class="ac-panel" id="ac-panel">${clausePanel(clause)}</aside>` : ''}
      </div>
      <div class="ac-pop" id="ac-pop" hidden></div>
    </div>`;
    if (window.LexFocus) LexFocus.attach(app.querySelector('.ac-tools .lf-btn'), { target: app.querySelector('.ac-text'), doc: 'constitution', chLabel: 'The Constitution of the United States', title: 'The Constitution of the United States', cite: 'U.S. Const.', href: () => '#/corner/constitution' });
    app.querySelectorAll('[data-mode]').forEach(b => b.addEventListener('click', () => go({ mode: b.dataset.mode === 'dict' ? 'dict' : '', c: b.dataset.mode === 'dict' ? '' : sel })));
    const jump = document.getElementById('ac-jump');
    if (jump) jump.addEventListener('change', () => { if (jump.value) go({ c: jump.value }); });
    const close = document.getElementById('ac-close');
    if (close) close.addEventListener('click', () => go({ c: '' }));
    if (hitUnit) { const el = document.getElementById('u-' + hitUnit); if (el) setTimeout(() => el.scrollIntoView({ block: 'center' }), 180); }
    if (clause) {
      const el = document.getElementById('u-' + clause.unit);
      if (el) setTimeout(() => { const r = el.getBoundingClientRect(); if (r.top < 120 || r.bottom > innerHeight) el.scrollIntoView({ block: 'center' }); }, 180);   // after the router restores scroll
      app.querySelectorAll('[data-sec]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-' + a.dataset.sec)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); }));
      loadScriptOnce('app-clause-history.js').then(() => window.LexClauseHistory && LexClauseHistory.mount(clause.id)).catch(() => {});   // Drafting history section (1787 Convention)
      loadScriptOnce('app-clause-commentary.js').then(() => window.LexClauseCommentary && LexClauseCommentary.mount(clause.id)).catch(() => {});   // Outside commentary links (Founders' Constitution & NCC)
      loadScriptOnce('app-authority-statements.js').then(() => window.LexAuthorityStatements && LexAuthorityStatements.mount(clause.id)).catch(() => {});   // House constitutional authority statements (since 2011)
      loadScriptOnce('app-proposed-amendments.js').then(() => window.LexProposedAmendments && LexProposedAmendments.mount(clause.id, clause.unit)).catch(() => {});   // Proposed amendments & state ratification dates
      loadScriptOnce('app-state-counterparts.js').then(() => window.LexStateCounterparts && LexStateCounterparts.mount(clause.id)).catch(() => {});   // State constitutions in 1791 & 1868
      loadScriptOnce('app-clause-hub.js').then(() => window.LexClauseHub && LexClauseHub.mount(clause.id)).catch(() => {});   // Connected: doctrines, splits, pending cases, early laws
      mountFollow(app.querySelector('#ac-panel .ac-panel-head'), 'k', clause.id, clause.name);
    }
    if (mode === 'dict') mountWordInspector(K);
  }
  // A clause page's sections come from several files that load side by side: each goes to its own place, whichever arrives first
  const CLAUSE_ORDER = ['overview', 'commentary', 'cases', 'scholarship', 'state-cases', 'connected', 'timeline', 'states-today', 'statecp', 'drafting', 'amendments', 'founding', 'statutes', 'usc', 'congress', 'outside'];
  function clauseSection(panel, id, label, section) {   // section: its HTML or element, with id "acs-<id>"
    const after = CLAUSE_ORDER.slice(CLAUSE_ORDER.indexOf(id) + 1);
    const next = after.map(k => panel.querySelector('#acs-' + k)).find(Boolean);
    if (typeof section !== 'string') panel.insertBefore(section, next || null);
    else if (next) next.insertAdjacentHTML('beforebegin', section); else panel.insertAdjacentHTML('beforeend', section);
    const nav = panel.querySelector('.ac-nav');
    if (!nav) return;
    const a = document.createElement('a'); a.href = '#'; a.dataset.sec = id; a.textContent = label;
    nav.insertBefore(a, after.map(k => nav.querySelector(`[data-sec="${k}"]`)).find(Boolean) || null);
    a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-' + id)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  }
  function clausePanel(c) {
    const jname = id => journalById[id]?.name || '';
    const secs = [];
    if (c.wiki) secs.push(['overview', 'Overview', `${c.wiki.paras.map(p => `<p>${esc(p)}</p>`).join('')}<p class="attrib">From Wikipedia, <a href="${esc(c.wiki.url)}" target="_blank" rel="noopener">${esc(c.wiki.title)}</a> (CC BY-SA 4.0).</p>`]);
    if (c.conan && c.conan.overview) secs.push(['commentary', 'Commentary', `<h5>${esc(c.conan.overview.title)}</h5>${c.conan.overview.paras.map(p => `<p>${p}</p>`).join('')}
      ${c.conan.dev.length ? `<h5 style="margin-top:18px">How interpretation has developed</h5><div class="ac-dev">${c.conan.dev.map(d => `<details><summary>${esc(d.title)}</summary><p>${d.p}</p></details>`).join('')}</div>` : ''}
      <p class="attrib">From the <i>Constitution Annotated</i> (Congressional Research Service, 2022 ed.), essays ${esc(c.conan.overview.id)}${c.conan.dev.length ? ' and following' : ''}; public domain. <a href="#/library/book/conan/e/${encodeURIComponent(c.conan.overview.id)}">Read these essays in full in the library →</a></p>`]);
    if (c.cases.length) secs.push(['cases', `Leading cases <small>${c.nCases > c.cases.length ? `top ${c.cases.length} of ${fmt(c.nCases)}` : ''}</small>`, `<p class="ac-intro">Cases the Supreme Court Database classifies under this provision, ranked by how often later Supreme Court opinions cite them.</p>
      <ol class="mini-list ranked">${c.cr.map(([id, n, cit, y, later]) => { return `<li><a class="t" href="#/case/${esc(id)}">${esc(n)}</a><div class="m">${[cit && esc(cit), y, later && `${fmt(later)} later Supreme Court citations`].filter(Boolean).join(' · ')}</div></li>`; }).join('')}</ol>`]);
    if (c.articles.length) secs.push(['scholarship', `Scholarship <small>${c.nArticles > c.articles.length ? `most cited ${c.articles.length} of ${fmt(c.nArticles)}` : ''}</small>`, `<ol class="mini-list ranked">${c.articles.map(id => { const a = artRec(id); if (!a) return ''; return `<li><a class="t" href="${articleHref(a)}">${esc(a.t)}</a><div class="m">${esc((a.a || []).slice(0, 2).join(', '))}${a.a && a.a.length > 2 ? ' et al.' : ''} · ${esc(jname(a.j))}${a.y ? ' ' + a.y : ''}${a.c != null ? ` · ${fmt(a.c)} citations` : ''}</div></li>`; }).join('')}</ol>
      ${c.nArticles > c.articles.length ? `<a class="btn btn-ghost btn-sm ac-all" href="${hashFor('search', { clause: c.id, sort: 'cited' })}">See all ${fmt(c.nArticles)} articles →</a>` : ''}
      <a class="btn btn-ghost btn-sm ac-all" href="#/scholarship?f=${encodeURIComponent('k:' + c.id)}">Scholarship map →</a>`]);
    if (c.founding.length) secs.push(['founding', 'Founding-era commentary', c.founding.map(p => `<blockquote class="ac-q"><p>${esc(p.t)}</p><footer>${esc(SRC_LABEL[p.s] || p.s)}${p.loc ? ', ' + esc(p.loc) : ''}</footer></blockquote>`).join('')]);
    if (c.statutes.length) secs.push(['statutes', 'Early statutes', `<p class="muted-line" style="margin:0 0 10px">Acts of the first Congresses that put the clause into practice or bear on its early meaning.</p>${c.statutes.map(p => `<blockquote class="ac-q"><p>${esc(p.t)}</p><footer>${esc(p.loc || 'Statutes at Large, vol. 1')}</footer></blockquote>`).join('')}<a class="link-arrow" href="#/library/statutes">All early statutes →</a> <a class="link-arrow" href="#/analogues">Early statutes by subject →</a>`]);
    if ((c.usc || []).length) secs.push(['usc', 'Federal statutes', `<p class="muted-line" style="margin:0 0 10px">Acts of Congress that implement the clause or that the Supreme Court has tested under it.</p><ul>${c.usc.map(s => `<li><a href="#/statutes/${esc(s.id)}">${esc(s.n)}</a></li>`).join('')}</ul>`]);
    return `<div class="ac-panel-head"><div><span class="eyebrow">${esc(c.loc)}</span><h2>${esc(c.name)}</h2></div><button class="icon-btn" id="ac-close" aria-label="Close" title="Close">✕</button></div>
      <blockquote class="ac-clause">“${esc(c.hl)}”</blockquote>
      ${c.lii ? `<a class="ac-lii" href="${esc(c.lii)}" target="_blank" rel="noopener">Read the full Constitution Annotated for this clause at Cornell LII ↗</a>` : ''}
      <nav class="ac-nav">${secs.map(([id, h]) => `<a href="#" data-sec="${id}">${h.replace(/<small>.*<\/small>/, '').trim()}</a>`).join('')}</nav>
      ${secs.map(([id, h, body]) => `<section class="ac-sec" id="acs-${id}"><h4>${h}</h4>${body}</section>`).join('')}`;
  }
  /* The period dictionaries (scripts/build_dictionaries.py): founding-dict.js holds the source list, Johnson, Webster,
     Bouvier and the multi-word terms; founding-dict-more.js adds Bailey, Burrill and Black. Both load together. */
  function loadFoundingDict() {
    return Promise.all([loadData('founding-dict', 'FOUNDING_DICT'), loadData('founding-dict-more', 'FOUNDING_DICT_MORE').catch(() => null)]).then(([D, M]) => {
      if (M && !D._more) {
        for (const [w, v] of Object.entries(M.words || {})) D.words[w] = Object.assign(D.words[w] || {}, v);
        D._more = true;
      }
      return D;
    });
  }
  function mountWordInspector(K) {
    const pop = document.getElementById('ac-pop');
    const text = app.querySelector('.ac-text');
    const hide = () => { pop.hidden = true; text.querySelectorAll('.ac-w.on').forEach(x => x.classList.remove('on')); };
    loadFoundingDict().then(Dct => {
      text.addEventListener('click', e => {
        const w = e.target.closest('.ac-w');
        if (!w) return hide();
        hide(); w.classList.add('on');
        const word = w.textContent.toLowerCase();
        const unit = w.closest('.ac-unit');
        const near = ' ' + (unit ? unit.textContent.toLowerCase() : '').replace(/[^a-z ]+/g, ' ').replace(/\s+/g, ' ') + ' ';
        const sing = s => s.split(' ').map(x => x.length > 4 && /[^s]s$/.test(x) ? x.slice(0, -1) : x).join(' ');
        // the multi-word terms around the word ("letters of marque and reprisal", "letters of marque"), longest first
        const phrases = Object.keys(Dct.phrases).filter(ph => ph.split(' ').some(x => x === word || sing(x) === sing(word)) && (near.includes(' ' + ph + ' ') || sing(near).includes(' ' + sing(ph) + ' '))).sort((a, b) => b.length - a.length);
        const rec = Dct.words[word] || {};
        const M = Dct.meta;
        const block = (label, r, ocr) => r ? `<div class="ac-def"><h5>${esc(label)}${ocr ? ' <small title="Text from OCR of the scanned book, cut at the first unreadable passage">· OCR</small>' : ''}</h5>${r.e.map(e => `<p>${r.hw !== word ? `<b>${esc(r.hw)}</b> ` : ''}${e.pos ? `<i>${esc(e.pos)}</i> ` : ''}${esc(e.t)}</p>`).join('')}</div>` : '';
        const body = phrases.map(ph => Dct.order.map(s => block(`${M[s].label}, ${M[s].year}`, Dct.phrases[ph][s], M[s].ocr)).join('')).join('')
          + Dct.order.map(s => block(`${M[s].label}, ${M[s].year}`, rec[s], M[s].ocr)).join('');
        const used = Dct.order.filter(s => rec[s] || phrases.some(ph => Dct.phrases[ph][s]));
        pop.innerHTML = `<div class="ac-pop-head"><b>${esc(w.textContent)}</b><button class="icon-btn" aria-label="Close">✕</button></div>${body || '<p class="muted-line">No entry in these dictionaries (often a proper name).</p>'}
          <p class="attrib">${used.map(s => esc(M[s].cite)).join('. ')}${used.length ? '.' : ''}</p>`;
        pop.hidden = false;
        const r = w.getBoundingClientRect();
        const left = Math.min(Math.max(12, r.left + scrollX - 40), document.documentElement.clientWidth - pop.offsetWidth - 12);
        pop.style.left = left + 'px';
        pop.style.top = (r.bottom + scrollY + 8) + 'px';
        pop.querySelector('button').addEventListener('click', hide);
      });
    });
  }

  function viewCorner() { withData([['corner-index', 'CORNER_INDEX']], C => renderCorner(C)); }
  function renderCorner(C) {
    if (!window.LIB_INDEX) { loadScriptOnce('data/lib-index.js').then(() => { if (lastRoute.path === 'corner') renderCorner(C); }).catch(() => { window.LIB_INDEX = []; }); }
    const srcs = SOURCE_ORDER.map(id => C.sources.find(s => s.id === id)).filter(Boolean);
    app.innerHTML = `<div class="fade-in">
      <section class="hero corner-hero"><div class="hero-inner" style="padding:52px 24px 50px">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><span>Originalist's Corner</span></div>
        <span class="eyebrow">Originalist's Corner</span>
        <h1 style="max-width:16ch">What the founding generation <em>actually said.</em></h1>
        <p class="lede">Choose a topic and read what Blackstone, the Convention debates, <i>The Federalist</i> and the Anti-Federalists, the acts of the first Congresses, Tucker, Story, Rawle, Kent, Cooley, Vattel and Locke said about it, side by side. The ${fmt(C.n)} passages are drawn from the full texts of ${fmt(C.sources.length)} sources.</p>
        <div class="suggest" style="margin-top:22px"><a class="chip on" href="#/corner/constitution">The Annotated Constitution →</a><a class="chip" href="#/corner/constitution?mode=dict">Read with period dictionaries →</a><a class="chip" href="#/library">Browse the library →</a><a class="chip" href="#/words">Search founding-era words →</a></div>
        ${cornerTabs('corner')}
      </div></section>
      <section class="section" style="padding-top:28px">
        <div class="section-head"><div><h2>Topics</h2><p>Each topic gathers the most relevant passages from every source.</p></div></div>
        <div class="corner-grid">${C.topics.filter(t => t.n).map(t => `<a class="corner-card" href="#/corner/${t.id}">
          <b>${esc(t.name)}</b><span>${esc(t.desc)}</span><em>${t.n} passages · ${Object.keys(C.index[t.id] || {}).length} sources</em></a>`).join('')}</div>
      </section>
      <section class="section">
        <div class="section-head"><div><h2>The sources</h2><p>Public-domain texts, quoted from the original editions, grouped by the part they played. Sources marked “indexed” appear on the topic pages; the others can be read in full in the library.</p></div><a class="link-arrow" href="#/library">Full-text library →</a></div>
        ${SOURCE_SECTIONS.map(([key, name, desc, ids]) => {
          const cards = ids.map(id => {
            if (id.startsWith('lib:')) {
              const b = (window.LIB_INDEX || []).find(x => x.id === id.slice(4));
              return b ? `<div class="jcard src-card">
                <div class="abbr">${esc(b.author)} · ${esc(b.year)}</div>
                <h3>${esc(b.title)}</h3>
                <p class="src-desc">${esc(LIB_DESC[b.id] || '')}</p>
                <div class="foot"><span>Full text · ${fmt(b.chapters)} parts</span><a class="link-arrow" href="#/library/book/${esc(b.id)}">Read →</a></div></div>` : '';
            }
            const s = srcs.find(x => x.id === id);
            return s ? `<div class="jcard src-card">
              <div class="abbr">${esc(s.author)} · ${esc(s.year)}</div>
              <h3>${esc(s.name)}</h3>
              <p class="src-desc">${esc(s.desc)}</p>
              <div class="foot"><span>Indexed · ${fmt(s.n)} paragraphs</span>${libraryLink(s.id)}</div></div>` : '';
          }).filter(Boolean);
          return cards.length ? `<div class="src-group" data-sec="${key}">
            <div class="section-head"><div><h3 class="src-group-h">${esc(name)}</h3><p>${esc(desc)}</p></div>${cards.length > 3 ? `<button class="link-arrow src-more" type="button" data-more="${cards.length}">View all ${cards.length} →</button>` : ''}</div>
            <div class="jgrid${cards.length > 3 ? ' one-row' : ''}">${cards.join('')}</div></div>` : '';
        }).join('')}
      </section>
    </div>`;
    app.querySelectorAll('.src-more').forEach(b => b.addEventListener('click', () => {
      const g = b.closest('.src-group').querySelector('.jgrid'), open = g.classList.toggle('one-row');
      b.textContent = open ? `View all ${b.dataset.more} →` : 'Show fewer ↑';
    }));
    trimMoreButtons();
  }
  // a section whose cards all fit in one row needs no "View all" button
  function trimMoreButtons() {
    app.querySelectorAll('.src-group').forEach(g => {
      const grid = g.querySelector('.jgrid'), b = g.querySelector('.src-more');
      if (b && grid.classList.contains('one-row') && grid.scrollHeight <= grid.clientHeight + 4) { b.remove(); grid.classList.remove('one-row'); }
    });
  }
  // The Corner's sources, grouped. Plain ids are sources indexed for the topic pages (corner.js); "lib:" ids are full texts
  // in the library (lib-index.js), shown with a Read link, so more works can be added without crowding the legal sources.
  const SOURCE_SECTIONS = [
    ['philosophy', 'Philosophical foundations', 'The political philosophy the founders read: natural rights and the social contract, mixed government, the separation of powers and the law of nations.',
      ['locke', 'lib:spirit-of-laws', 'lib:aristotle-politics', 'lib:machiavelli-discourses', 'lib:hobbes-leviathan', 'lib:rousseau-social-contract', 'lib:sidney', 'lib:oceana', 'lib:grotius', 'vattel', 'lib:cato', 'lib:hume-political', 'lib:milton-areopagitica', 'lib:paine-rights', 'lib:religious-liberty', 'lib:cicero-republic', 'lib:bloudy-tenent', 'lib:milton-commonwealth', 'lib:english-toleration', 'lib:dissenters-conscience', 'lib:beccaria', 'lib:burgh-disquisitions', 'lib:burke-reflections']],
    ['precedents', 'English law and colonial precedents', 'The common law, charters and declarations of rights the founders inherited, and the first state constitutions built on them.',
      ['blackstone', 'documents', 'lib:charters-liberty', 'lib:state-constitutions', 'lib:mckechnie-magna-carta', 'lib:hallam-constitutional', 'lib:glanville', 'lib:five-knights', 'lib:penn-mead-trial', 'lib:care-english-liberties', 'lib:jury-tracts', 'lib:sidney-trial', 'lib:sullivan-lectures']],
    ['revolution', 'The Revolutionary argument', 'The pamphlets of the imperial crisis and independence, where the colonists worked out their constitutional claims.',
      ['lib:otis', 'lib:farmer-letters', 'lib:summary-view', 'lib:novanglus', 'lib:common-sense', 'lib:thoughts-government', 'lib:notes-virginia', 'lib:burke-america', 'lib:price-civil-liberty', 'lib:paine-crisis', 'lib:wilson-considerations', 'lib:colonial-rights', 'lib:samuel-adams', 'lib:sharp-militia']],
    ['framing', 'Framing and ratification', 'The Convention’s debates and the public argument over ratification, for and against.',
      ['madison', 'federalist', 'antifederalist', 'lib:brutus', 'lib:antifederalist-letters', 'lib:convention-plans', 'lib:farrand-1-2', 'lib:farrand-3', 'lib:elliot-debates', 'lib:federalist-pamphlets', 'lib:ford-pamphlets', 'lib:ford-essays', 'lib:founding-letters', 'lib:curtis-history']],
    ['practice', 'Early practice and commentary', 'How the first Congresses, the Virginia and Kentucky Resolutions and the early commentators applied and explained the Constitution.',
      ['statutes', 'lib:state-papers', 'lib:early-republic', 'lib:pacificus-helvidius', 'tucker', 'rawle', 'story', 'kent', 'cooley', 'lib:annals-1', 'lib:wilson-lectures', 'lib:annual-messages', 'lib:marshall-washington', 'lib:tucker-slavery', 'lib:early-cases', 'lib:republic-pamphlets', 'lib:founding-antislavery', 'lib:debates-congress', 'lib:presidents-early', 'lib:chipman-sketches', 'lib:pennsylvania-impeachments', 'lib:sedition-act', 'lib:fries-trials']],
  ];
  const LIB_DESC = {
    'spirit-of-laws': 'Montesquieu’s comparative study of laws and governments, the source of the founders’ separation of powers.',
    sidney: 'The republican classic, written against Filmer and published after Sidney’s execution; widely read in the colonies.',
    oceana: 'Harrington’s model commonwealth: balance of property, rotation in office and an empire of laws, not of men.',
    'foreign-constitutions': 'The French Constitution of 1791 and Declaration of 1789, the Weimar Constitution, the Irish Free State and Japanese constitutions, and the Universal Declaration of Human Rights, for comparison with the American model.',
    'aristotle-politics': 'Aristotle on the best constitution, the rule of law and the mixed government of the middle class, the classical root of the founders’ balanced republic.',
    'machiavelli-discourses': 'Machiavelli on the Roman republic: conflict between the few and the many as a source of liberty, and the case for a mixed government.',
    'hobbes-leviathan': 'Hobbes’s social contract and absolute sovereign, the rival to Locke that the founders’ natural-rights theory answered.',
    'rousseau-social-contract': 'Rousseau’s social compact and the general will, with his discourses on inequality and political economy.',
    grotius: 'The founding treatise of the law of nature and nations, on just war, property, contracts and treaties.',
    cato: 'Trenchard and Gordon’s essays on liberty, free speech and the dangers of power, among the most quoted works in America.',
    otis: 'Otis’s argument that Parliament’s power is limited by natural law and the British constitution.',
    'farmer-letters': 'Dickinson’s letters against the Townshend duties: Parliament may regulate trade but not tax the colonies.',
    'summary-view': 'Jefferson’s instructions to Virginia’s delegates, denying Parliament any authority over the colonies.',
    novanglus: 'John Adams and Daniel Leonard’s newspaper debate over Parliament’s authority in America.',
    'common-sense': 'Paine’s case for independence and for republican government.',
    'thoughts-government': 'Adams’s plan for republican state constitutions: bicameralism, an independent judiciary and a separate executive.',
    'notes-virginia': 'Jefferson’s account of Virginia, including his critique of its constitution and his views on religious freedom.',
    'farrand-3': 'The delegates’ later letters, speeches and recollections of the Convention, collected by Max Farrand.',
    'federalist-pamphlets': 'James Wilson’s State House Yard speech, Tench Coxe’s Examination and Alexander Contee Hanson’s Remarks.',
    'state-papers': 'The amendments Congress sent to the states in 1789, the Kentucky Resolutions of 1799 and Madison’s Report of 1800.',
    antifederalists: 'Centinel, the Federal Farmer, the Pennsylvania Minority, Randolph, Mercy Otis Warren and James Monroe.',
    'hume-political': 'Hume’s essays on commerce, public credit, the original contract, parties and the idea of a perfect commonwealth, read closely by Madison.',
    'ford-pamphlets': 'Paul Leicester Ford’s collection of ratification pamphlets for and against: Jay, Noah Webster, Dickinson’s Fabius, Mason’s Objections and Iredell’s reply, the Federal Farmer and more.',
    'ford-essays': 'Ford’s collection of newspaper essays from the ratification debate: Agrippa, Cato, Sydney, Luther Martin, the Landholder, Sherman’s Countryman and others.',
    'milton-areopagitica': 'Milton’s plea to Parliament against licensing the press, the classic English argument for a free press.',
    'paine-rights': 'Paine’s reply to Burke: natural rights, the sovereignty of each generation, and written constitutions as acts of the people.',
    'mckechnie-magna-carta': 'A clause-by-clause commentary on the Great Charter, with the history of “the law of the land,” judgment of peers and the later charters.',
    'hallam-constitutional': 'The constitutional struggles from the Tudors to 1760: the Petition of Right, the Long Parliament, habeas corpus, the Revolution of 1688 and the Bill of Rights.',
    'burke-america': 'Burke’s speeches on American taxation and conciliation, his speech to the electors of Bristol on representation, and his letter on the war.',
    'price-civil-liberty': 'Richard Price’s defence of self-government and of the colonies’ cause, widely reprinted in America in 1776.',
    'paine-crisis': 'Paine’s wartime essays, from “These are the times that try men’s souls” to the peace.',
    'curtis-history': 'The first full history of the Confederation, the Convention and ratification, built on Madison’s notes and Elliot’s Debates.',
    'annual-messages': 'The annual messages of Washington, Adams, Jefferson and Madison to Congress: the early presidents’ own account of the Constitution in practice.',
    'marshall-washington': 'Chief Justice Marshall’s life of Washington; the last volumes cover the Confederation, the Constitution and the first administrations.',
    'tucker-slavery': 'St. George Tucker’s 1796 proposal for gradual abolition in Virginia, by the author of the first American commentary on the Constitution.',
    'farrand-1-2': 'Farrand’s day-by-day record of the Convention, May 14 to September 17, 1787: the Journal with Madison’s, Yates’s, King’s and others’ notes side by side.',
    'elliot-debates': 'The state ratifying conventions of Massachusetts, Connecticut, New Hampshire, New York, Pennsylvania, Maryland, Virginia and the Carolinas, with early congressional debates on constitutional questions.',
    'annals-1': 'The First Congress’s debates, March 1789 to February 1790: Madison’s amendments of June 8 and the House debates of August 1789 that became the Bill of Rights.',
    'charters-liberty': 'Magna Carta, the Petition of Right and the Habeas Corpus Act, with the colonial covenants and the declarations of the Stamp Act and Continental Congresses.',
    'state-constitutions': 'Seven of the first state constitutions, written between independence and 1778, with their declarations of rights.',
    'convention-plans': 'The call for the Convention and the plans put before it: Randolph’s Virginia Plan, Pinckney’s, Paterson’s New Jersey Plan and Hamilton’s.',
    brutus: 'The sixteen essays of Brutus, the ablest Anti-Federalist critique: the extended republic, taxation, and the judicial power.',
    'antifederalist-letters': 'The Federal Farmer’s thirteen additional letters of 1788, on representation, the judiciary, juries and the militia, with two letters of Cato (V and VII).',
    'founding-letters': 'Letters of 1787–1793: Iredell on judicial review and against Mason’s objections, Jefferson and Madison on a bill of rights, and the Justices’ refusal to give Washington advisory opinions.',
    'pacificus-helvidius': 'Hamilton and Madison’s 1793 debate over the Neutrality Proclamation and the extent of the President’s power in foreign affairs.',
    'early-republic': 'Bank opinions, vetoes, statutes and early cases, 1782–1832: Hamilton and Jefferson on the Bank, the Judiciary Act, the Sedition Act, Jackson’s vetoes and nullification.',
    'religious-liberty': 'Locke’s Letter Concerning Toleration, Madison’s Memorial and Remonstrance and Washington’s letter to the Hebrew Congregation at Newport.',
    'wilson-considerations': 'James Wilson’s argument that Parliament has no authority over the colonies, because all lawful government rests on consent.',
    'wilson-lectures': 'Justice James Wilson’s Philadelphia lectures of 1790–91, by a framer and signer: natural law, the Constitution, judicial review, juries and crimes.',
    'cicero-republic': 'Cicero’s dialogue on the best state: a commonwealth as a people joined by law, and the mixed constitution of Rome. The surviving parts, in an American translation of 1829.',
    'bloudy-tenent': 'Roger Williams’s attack on state-enforced religion, answering John Cotton: the civil sword has no power over conscience.',
    'milton-commonwealth': 'Milton’s two republican tracts: that kings hold power in trust from the people, and his last plea for a commonwealth on the eve of the Restoration.',
    'english-toleration': 'William Walwyn’s plea for the Separatists and William Penn’s two arguments that conscience is beyond the magistrate’s power.',
    'dissenters-conscience': 'Elisha Williams, Isaac Backus, Isaac Foster and John Leland: the New England dissenters’ case against religious taxes and established churches.',
    'beccaria': 'The essay that remade criminal law: certain and proportionate punishments, and the case against torture and the death penalty. Quoted by the founders on both.',
    'burgh-disquisitions': 'Burgh’s three volumes on representation, corruption, free speech and standing armies, in the Philadelphia edition the founders subscribed to.',
    'burke-reflections': 'Burke’s defense of inherited rights and settled institutions against revolutionary theory, the book Paine’s Rights of Man answers.',
    'glanville': 'The earliest treatise on the common law: writs, juries of recognition and the king’s courts under Henry II.',
    'five-knights': 'The 1627 habeas corpus arguments over men jailed by the king’s command without a stated cause, which led to the Petition of Right.',
    'penn-mead-trial': 'The 1670 trial for preaching in a London street, where the jury was locked up for refusing to convict and jury independence was won.',
    'care-english-liberties': 'Magna Carta and the liberty statutes explained for ordinary readers; reprinted in the colonies and used by the revolutionaries.',
    'jury-tracts': 'John Hawles’s dialogue on the jury’s right to judge law and fact, and a 1699 guide to a juror’s duties.',
    'sidney-trial': 'The treason trial that used Sidney’s own unpublished writings against him, a case the founders cited on treason and the press.',
    'sullivan-lectures': 'Forty-three Dublin lectures on the feudal origins of English law, ending in a commentary on Magna Carta.',
    'colonial-rights': 'Seven pamphlets from the Stamp Act to independence: Fitch, Hopkins, Dulany, Bland, Quincy and Hamilton for the colonies, and Galloway’s plan of union.',
    'samuel-adams': 'Letters, newspaper essays and state papers, with the 1772 Rights of the Colonists and his doubts about the Constitution. Volume I (1764–1769) is not included.',
    'sharp-militia': 'Granville Sharp on the common-law right of the people to arm and associate in defense of the peace, and against standing armies.',
    'early-cases': 'Judicial review before Marbury: Rutgers v. Waddington, Trevett v. Weeden, Kamper v. Hawkins and VanHorne’s Lessee v. Dorrance, with the 1764 jury case Forsey v. Cunningham.',
    'republic-pamphlets': 'Seven constitutional arguments, 1784–1797: Hamilton on due process, Taylor on the Bank, Madison on war powers, Addison on treaties and Harper on contracts.',
    'founding-antislavery': 'David Cooper, Zephaniah Swift and Noah Webster hold the new nation to the words of the Declaration.',
    'debates-congress': 'Thomas Hart Benton’s abridgment of the debates of the first twelve Congresses, by House, Senate and date.',
    'presidents-early': 'The messages, vetoes and proclamations of the first four presidents, with the Farewell Address and Madison’s war message.',
    'chipman-sketches': 'A Vermont judge’s 1793 treatise on natural rights, equality and the government of the United States.',
    'pennsylvania-impeachments': 'The records of two early impeachments, of Judge Francis Hopkinson and Comptroller-General John Nicholson.',
    'sedition-act': 'Both sides of the free-press debate: George Hay’s essay for an absolute freedom, Alexander Addison’s defense of the Act, and Thomas Cooper’s trial.',
    'fries-trials': 'The two federal treason trials that followed a tax revolt in Pennsylvania, including the rulings that led to Justice Chase’s impeachment.',
    'crandall-trial': 'A doctor is tried in Washington for possessing abolitionist papers. The prosecutor is Francis Scott Key.',
    'spooner-slavery': 'The abolitionist argument that the Constitution, read by its words, never sanctioned slavery.',
    'hanway-trial': 'The largest treason indictment in American history, after resistance to the Fugitive Slave Act at Christiana, Pennsylvania.',
    'parker-defence': 'The defense Theodore Parker prepared after his indictment for speaking against the return of Anthony Burns, on the powers of judges and juries.',
    'mcdougall-fugitive-slaves': 'A documented history of the fugitive slave clause, the statutes that enforced it and the cases that tested it.',
    'peace-conference-1861': 'The debates of the last conference called to avert the Civil War, and the constitutional amendments it proposed.',
    'lieber-code': 'The Union army’s 1863 code of the laws of war, on martial law, prisoners and civilians.',
    'thirty-ninth-congress': 'An 1868 history, with long quotations from the debates, of the Congress that passed the Civil Rights Act of 1866 and the Fourteenth Amendment.',
    'wells-lynching': 'Ida B. Wells’s two investigations of lynching: the facts of the cases, the false justifications and the failure of the law.',
    'smalls-speeches': 'Robert Smalls, once enslaved and later a congressman, speaks against the disfranchisement of Black voters in South Carolina.',
    'race-distinctions': 'A 1910 survey of state laws and decisions on schools, travel, juries, marriage and voting. It reports the law of segregation in the terms of its time.',
    'indian-nullification': 'William Apess and the Mashpee tribe’s case for self-government, with the letters, petitions and press debate of 1833–34.',
    'century-dishonor': 'Helen Hunt Jackson’s indictment of broken treaties, tribe by tribe, with the Ponca habeas case and other documents.',
    'anthony-trial': 'The 1873 prosecution of Susan B. Anthony for voting: the argument for the Fourteenth Amendment, the directed verdict and her reply to the judge.',
    'woman-suffrage-2': 'The movement’s own record of the Reconstruction years: the split over the Fifteenth Amendment, the New Departure and Minor v. Happersett.',
    'senate-suffrage-debate': 'The first full Senate debate and vote on a woman suffrage amendment, with the speeches for and against.',
    'catt-suffrage': 'Why suffragists turned from state referenda to a federal amendment, on the eve of the Nineteenth.',
    'field-electoral-votes': 'David Dudley Field on who counts disputed electoral votes, before and after the Hayes–Tilden contest.',
    'presidents-monroe-jackson': 'The Monroe Doctrine, Jackson’s Bank veto, the Nullification Proclamation and the protest against his censure, in the full run of messages.',
    'presidents-lincoln-johnson': 'Lincoln’s war messages, the suspension of habeas corpus and the Emancipation Proclamation, and Johnson’s vetoes and impeachment.',
    'inaugural-addresses': 'Every inaugural address from Washington’s first to Obama’s second.',
    'jubilee-constitution': 'John Quincy Adams’s address on the fiftieth anniversary of Washington’s inauguration, tying the Constitution to the Declaration.',
    'wilson-congressional': 'Woodrow Wilson’s study of how committees came to govern and how power moved among the branches.',
    'cleveland-problems': 'Grover Cleveland on his fight with the Senate over removals, the Pullman strike and the bond issues.',
    'mill-representative': 'Mill on what representative government is for: voting, minorities, second chambers and the limits of assemblies.',
    'spooner-jury': 'Spooner’s argument from Magna Carta that juries may judge the justice of the law itself.',
    'holmes-common-law': '“The life of the law has not been logic: it has been experience.” Holmes’s history of liability, crime, contract and property.',
    'holmes-path': 'The 1897 address on law as prediction and the separation of law from morals.',
    'right-to-privacy': 'Warren and Brandeis’s 1890 article, the origin of the American right to privacy.',
    'sharswood-ethics': 'The lectures behind the first American codes of legal ethics.',
    'cooley-limitations-1868': 'Selections from the most cited treatise of its day, published the year the Fourteenth Amendment was ratified: due process and unequal laws.',
    'pomeroy-constitutional-1868': 'Selections from an 1868 treatise on whom the Bill of Rights binds and what the Fourteenth Amendment would change.',
    'baldwin-judiciary': 'A Connecticut chief justice’s account of how American courts grew and worked, including judicial review.',
    'thayer-marshall': 'A short life of the Chief Justice by the scholar who argued that courts should strike down only clear mistakes.',
    'corwin-marshall': 'The Marshall Court’s great cases and its conflicts with Jefferson, told by a leading constitutional scholar.',
    'beard-economic': 'The 1913 thesis that the framers’ property interests shaped the Constitution. Influential, and much disputed by later historians.',
    'chafee-speech': 'The 1920 book on the wartime Espionage Act cases that shaped modern First Amendment law.',
  };
  function libraryLink(sid) {
    const fixed = { federalist: '#/library/federalist', documents: '#/library/documents', statutes: '#/library/statutes' }[sid];
    const book = (window.LIB_INDEX || []).find(b => b.corner === sid) || (window.LIB_INDEX || []).find(b => b.id === sid);
    const href = fixed || (book ? `#/library/book/${book.id}` : '');
    return href ? `<a class="link-arrow" href="${href}">Read →</a>` : '';
  }
  /* ------------------------------------------------------------ book reader (full texts from scripts/library_books.py) */
  const libPosKey = id => 'cl-lib-pos:' + id;
  const libPos = id => { try { return JSON.parse(localStorage.getItem(libPosKey(id)) || 'null'); } catch (e) { return null; } };
  const readerSize = () => +(localStorage.getItem('cl-reader-size') || 0);
  function loadLibBook(id) {
    return (window.LIB_BOOKS || {})[id] ? Promise.resolve(window.LIB_BOOKS[id]) : loadScriptOnce(bulkUrl(`lib/${id}.js`)).then(() => (window.LIB_BOOKS || {})[id]);
  }
  function loadLibChapter(id, n) {
    const k = id + '-' + n;
    return (window.LIB_CHS || {})[k] ? Promise.resolve(window.LIB_CHS[k]) : loadScriptOnce(bulkUrl(`lib/${k}.js`)).then(() => (window.LIB_CHS || {})[k]);
  }
  function viewLibBook(id, n) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div></div>';
    const tk = routeToken;
    loadLibBook(id).then(B => {
      if (tk !== routeToken) return;
      if (!B) return viewNotFound();
      if (!n) return renderLibCover(B);
      loadLibChapter(id, n).then(C => { if (tk === routeToken) C ? renderLibChapter(B, C) : viewNotFound(); });
    }).catch(() => viewNotFound());
  }
  // a Constitution Annotated essay by its id: open the part that holds it and scroll to the essay
  function viewLibEssay(id, essay) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div></div>';
    loadLibBook(id).then(B => {
      const n = B && B.essays && B.essays[essay];
      if (!n) return viewNotFound();
      try { sessionStorage.setItem('cl-bk-jump', essay); } catch (e) { /* private mode */ }
      location.replace(`#/library/book/${id}/${n}`);
    }).catch(() => viewNotFound());
  }
  const libCrumbs = B => B.shelf === 'court' ? '<a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><a href="#/library/court">Rules &amp; guides</a>' : B.shelf === 'gov' || LATER_IDS.includes(B.id) ? '<a href="#/">Home</a><span>/</span><a href="#/library">Library</a>' : `<a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><a href="#/library">Library</a>`;
  const fmtWords = w => w >= 1000 ? Math.round(w / 1000) + 'k words' : w + ' words';
  const readMins = w => Math.max(1, Math.round(w / 230));
  function renderLibCover(B) {
    const pos = libPos(B.id), total = B.toc.reduce((s, c) => s + c[1], 0);
    app.innerHTML = `<div class="fade-in"><div class="bk-cover">
      <div class="crumbs">${libCrumbs(B)}<span>/</span><span>${esc(B.title)}</span></div>
      <div class="bk-title"><span class="eyebrow">${esc(B.author)} · ${esc(B.year)}</span><h1>${esc(B.title)}</h1>
        <p class="muted-line">${B.toc.length} part${B.toc.length === 1 ? '' : 's'} · ${fmtWords(total)} · about ${readMins(total) < 90 ? readMins(total) + ' minutes' : Math.round(readMins(total) / 60) + ' hours'} of reading</p>
        <div class="bk-actions">${pos ? `<a class="btn btn-primary" href="#/library/book/${esc(B.id)}/${pos.n}">Continue reading · ${esc((B.toc[pos.n - 1] || [''])[0])}</a><a class="btn btn-ghost" href="#/library/book/${esc(B.id)}/1">Start from the beginning</a>` : `<a class="btn btn-primary" href="#/library/book/${esc(B.id)}/1">Start reading</a>`}</div></div>
      <h2>Contents</h2>
      ${B.toc.length > 40 ? `<form class="lec-search bk-filter" onsubmit="return false"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="bk-filter" type="search" placeholder="Filter the ${B.toc.length} parts…" aria-label="Filter the contents"></form>` : ''}
      <ol class="bk-toc">${B.toc.map(([t, w], i) => `<li class="${pos && pos.n === i + 1 ? 'here' : ''}"><a href="#/library/book/${esc(B.id)}/${i + 1}"><span>${esc(t)}</span><em>${readMins(w)} min</em></a></li>`).join('')}</ol>
      ${window.LexAnnot && LexAnnot.count('book:' + B.id) ? `<h2>Your highlights</h2><div class="bk-hl bk-hl-cover" id="bk-hl-cover">${LexAnnot.listHtml('book:' + B.id, { href: k => `#/library/book/${B.id}/${k}`, title: B.title, author: B.author })}</div>` : ''}
      <p class="attrib">${esc(B.license)}. Source: <a href="${esc(B.src)}" target="_blank" rel="noopener">${esc(B.srcName)}</a>. Headers, page numbers and footnote markers are omitted.</p>
    </div></div>`;
    const flt = document.getElementById('bk-filter');
    if (flt) flt.addEventListener('input', () => { const q = flt.value.trim().toLowerCase(); app.querySelectorAll('.bk-toc li').forEach(li => { li.hidden = !!q && !li.textContent.toLowerCase().includes(q); }); });
    const hl = document.getElementById('bk-hl-cover');
    if (hl) LexAnnot.bindList(hl, 'book:' + B.id, { href: k => `#/library/book/${B.id}/${k}`, title: B.title, author: B.author });
  }
  function renderLibChapter(B, C) {
    const n = C.n, N = B.toc.length;
    const heads = C.b.map((x, i) => x[0] === 'h' ? [i, x[1]] : null).filter(Boolean);
    const words = C.b.reduce((s, x) => s + x[1].split(' ').length, 0);
    const chHref = k => `#/library/book/${B.id}/${k}`;
    app.innerHTML = `<div class="bk-read" style="--bk-size:${readerSize()}">
      <div class="bk-progress"><i id="bk-bar"></i></div>
      <div class="bk-bar">
        <a class="bk-home" href="#/library/book/${esc(B.id)}" title="Book contents"><b>${esc(B.title)}</b><span>${esc(B.author)}</span></a>
        <div class="bk-tools">
          <button class="btn btn-ghost btn-sm" id="bk-toc-btn" aria-expanded="false">Contents</button>
          <button class="btn btn-ghost btn-sm" data-size="-1" title="Smaller text" aria-label="Smaller text">A−</button>
          <button class="btn btn-ghost btn-sm" data-size="1" title="Larger text" aria-label="Larger text">A+</button>
        </div>
      </div>
      <aside class="bk-drawer" id="bk-drawer" hidden><div class="bk-drawer-in">
        <h4>Contents</h4><ol>${B.toc.map(([t, w], i) => `<li class="${i + 1 === n ? 'here' : ''}"><a href="${chHref(i + 1)}"><span>${esc(t)}</span><em>${readMins(w)} min</em></a></li>`).join('')}</ol>
        ${heads.length > 2 ? `<h4>In this part</h4><ol class="bk-sec">${heads.map(([i, t]) => `<li><a href="#" data-jump="${i}">${esc(t.length > 90 ? t.slice(0, 88) + '…' : t)}</a></li>`).join('')}</ol>` : ''}
        ${window.LexAnnot ? '<h4>Your highlights<span data-hl-count></span></h4><div class="bk-hl" data-hl-list></div>' : ''}
      </div></aside>
      <article class="bk-page">
        <div class="bk-chead"><span>Part ${n} of ${N} · ${readMins(words)} min read</span><h1>${esc(C.t)}</h1></div>
        <div class="bk-text">${C.b.map((x, i) => x[0] === 'h' ? `<h3 id="bk-${i}">${esc(x[1])}</h3>` : `<p id="bk-${i}"${x[2] ? ` class="bk-unclear${(C.b[i - 1] || [])[2] ? '' : ' first'}"` : ''}>${esc(x[1])}</p>`).join('')}</div>
        <div id="fc-box" hidden></div>
        <nav class="bk-nav">${n > 1 ? `<a href="${chHref(n - 1)}"><small>← Previous</small>${esc(B.toc[n - 2][0])}</a>` : '<span></span>'}${n < N ? `<a class="next" href="${chHref(n + 1)}"><small>Next →</small>${esc(B.toc[n][0])}</a>` : `<a class="next" href="#/library/book/${esc(B.id)}"><small>The end</small>Back to the contents</a>`}</nav>
        <p class="attrib">${esc(B.license)}. Source: ${C.src ? `<a href="${esc(C.src.url)}" target="_blank" rel="noopener">${esc(C.src.name)}</a> (PDF), ` : ''}<a href="${esc(B.src)}" target="_blank" rel="noopener">${esc(B.srcName)}</a>.</p>
      </article>
    </div>`;
    const root = app.querySelector('.bk-read'), drawer = document.getElementById('bk-drawer'), tb = document.getElementById('bk-toc-btn');
    const hdr = document.querySelector('header'); if (hdr && getComputedStyle(hdr).position === 'sticky') root.style.setProperty('--bk-top', hdr.getBoundingClientRect().height + 'px');
    if (['blackstone', 'story', 'farrand-1-2', 'farrand-3', 'elliot-debates'].includes(B.id)) {
      const fcb = document.getElementById('fc-box');
      loadScriptOnce('app-founding-cites.js').then(() => window.LexFoundingCites && LexFoundingCites.mountBook(fcb, B.id, C.t)).catch(() => {});
    }
    tb.addEventListener('click', () => { drawer.hidden = !drawer.hidden; tb.setAttribute('aria-expanded', String(!drawer.hidden)); });
    drawer.addEventListener('click', e => { const j = e.target.closest('[data-jump]'); if (!j) return; e.preventDefault(); drawer.hidden = true; document.getElementById('bk-' + j.dataset.jump).scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    root.querySelectorAll('[data-size]').forEach(b => b.addEventListener('click', () => {
      const v = Math.max(-2, Math.min(4, readerSize() + +b.dataset.size)); localStorage.setItem('cl-reader-size', v); root.style.setProperty('--bk-size', v);
    }));
    const bkTop = () => (parseFloat(root.style.getPropertyValue('--bk-top')) || 0) + 3 + root.querySelector('.bk-bar').offsetHeight;
    const ann = window.LexAnnot ? LexAnnot.mount({ doc: 'book:' + B.id, ch: String(n), chLabel: C.t, cite: `${B.author}, ${B.title}, ${C.t}`, title: B.title, author: B.author,
      href: k => chHref(k), textEl: root.querySelector('.bk-text'), root, toolsEl: root.querySelector('.bk-tools'), topFn: bkTop, focusWide: true,
      onGo: () => { drawer.hidden = true; tb.setAttribute('aria-expanded', 'false'); } }) : {};
    // progress bar and saved place (part and how far into it)
    const pos = libPos(B.id);
    let essayJump = null; try { essayJump = sessionStorage.getItem('cl-bk-jump'); sessionStorage.removeItem('cl-bk-jump'); } catch (e) { /* private mode */ }
    const essayEl = essayJump && [...root.querySelectorAll('.bk-text h3')].find(h => h.textContent.startsWith(essayJump + ' '));
    if (essayEl) requestAnimationFrame(() => essayEl.scrollIntoView({ block: 'start' }));
    else if (paraJump(bkTop)) { /* opened at the paragraph the link names */ }
    else if (ann.hasJump) { /* scrolled to the chosen highlight */ }
    else if (pos && pos.n === n && pos.f > 0.02) requestAnimationFrame(() => window.scrollTo({ top: pos.f * (document.documentElement.scrollHeight - innerHeight) }));
    else window.scrollTo({ top: 0 });
    const bar = document.getElementById('bk-bar'); let tmr = 0;
    const onScroll = () => {
      if (!document.body.contains(bar)) { window.removeEventListener('scroll', onScroll); document.removeEventListener('keydown', onKey); return; }
      const f = Math.min(1, scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight));
      bar.style.width = (f * 100).toFixed(1) + '%';
      clearTimeout(tmr); tmr = setTimeout(() => localStorage.setItem(libPosKey(B.id), JSON.stringify({ n, f: +f.toFixed(4) })), 250);
    };
    const onKey = e => {
      if (!document.body.contains(bar)) { document.removeEventListener('keydown', onKey); return; }
      if (e.target.closest('input,textarea,[contenteditable]') || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === 'ArrowRight' && n < N) location.hash = chHref(n + 1);
      if (e.key === 'ArrowLeft' && n > 1) location.hash = chHref(n - 1);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    document.addEventListener('keydown', onKey);
    localStorage.setItem(libPosKey(B.id), JSON.stringify({ n, f: pos && pos.n === n ? pos.f : 0 }));
    onScroll();
  }
  function viewCornerTopic(id, params) { withData([['corner-index', 'CORNER_INDEX']], C => C.index[id] ? withData([[`corner/${id}`, `CORNER_${id}`]], ps => renderCornerTopic({ ...C, passages: ps }, id, params)) : viewNotFound()); }
  function renderCornerTopic(C, id, params) {
    const t = C.topics.find(x => x.id === id);
    if (!t) return viewNotFound();
    const only = params.get('s') || '';
    const idx = C.index[id] || {};
    const srcs = ((C.order && C.order[id]) || SOURCE_ORDER).map(sid => C.sources.find(s => s.id === sid)).filter(s => s && idx[s.id]);
    const shown = only ? srcs.filter(s => s.id === only) : srcs;
    const readLink = p => p.fed ? `<a href="#/library/federalist/${p.fed}">Read Federalist No. ${p.fed} →</a>`
      : p.doc ? `<a href="#/library/doc/${esc(p.doc)}">Read the full document →</a>`
      : p.st ? `<a href="#/library/statute/${esc(p.st)}">Read the full act →</a>`
      : p.lib ? `<a href="#/library/book/${esc(p.lib)}/${+p.n || 1}">Read in the library →</a>`
      : p.u ? `<a href="${esc(p.u)}" target="_blank" rel="noopener">Source text ↗</a>` : '';
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><span>${esc(t.name)}</span></div>
        <h1>${esc(t.name)}</h1><p>${esc(t.desc)} ${t.n} passages from ${srcs.length} sources.</p><div data-also="corner:${esc(id)}"></div>
        <div class="suggest" style="margin-top:16px"><a class="chip ${!only ? 'on' : ''}" href="#/corner/${id}">All sources</a>${srcs.map(s => `<a class="chip ${only === s.id ? 'on' : ''}" href="${hashFor('corner/' + id, { s: s.id })}">${esc(s.name.split(',')[0].replace(/^Acts of the First Congresses.*/, 'Early statutes').replace(/Founding Documents.*/, 'Founding documents').replace(/Madison's Notes.*/, "Madison's Notes"))} · ${idx[s.id].length}</a>`).join('')}</div>
      </div>
      <div class="layout">
        <aside class="sidebar"><div class="side-block"><h2>Topics</h2><ul class="tree">${C.topics.filter(x => x.n).map(x => `<li><a href="#/corner/${x.id}" class="${x.id === id ? 'on' : ''}"><span>${esc(x.name)}</span><span class="n">${x.n}</span></a></li>`).join('')}</ul></div></aside>
        <div>
          ${shown.map(s => `<section class="src-sec">
            <div class="src-h"><div><h2>${esc(s.name)}</h2><span>${esc(s.author)} · ${esc(s.year)}</span></div>${libraryLink(s.id)}</div>
            ${idx[s.id].map(pid => C.passages[pid]).filter(Boolean).map(p => `<figure class="passage">
              <figcaption>${esc(p.loc)}</figcaption>
              <blockquote>${esc(p.t)}</blockquote>
              <div class="passage-f">${readLink(p)}</div>
            </figure>`).join('')}
          </section>`).join('') || '<div class="empty"><h3>No passages for this topic</h3></div>'}
          <p class="attrib">Passages are chosen for each topic from the full texts, so read them in context; a few more, picked by hand from the library's convention records, ratification debates and treatises, link to their place in the library. Sources: Lonang Institute (Blackstone, Tucker, Story, Kent, Vattel, Locke), Project Gutenberg (<i>The Federalist</i>), the Avalon Project at Yale Law School (Madison's Notes and founding documents), and Wikisource (<i>U.S. Statutes at Large</i>, vol. 1). All texts are in the public domain.</p>
        </div>
      </div></div>`;
  }

  /* ------------------------------------------------------------ library */
  function viewLibrary(seg, params) {
    const kind = seg[1] || '';
    if (!kind) return renderLibraryHome();
    if (kind === 'crs') {
      const token = routeToken;
      return loadScriptOnce('app-crs.js').then(() => {
        if (token === routeToken) window.LexCRS(seg[2], params);
      }).catch(() => { if (token === routeToken) viewNotFound(); });
    }
    if (kind === 'court') return renderCourtShelf();
    if (kind === 'federalist') return withData([['library-federalist', 'LIB_FEDERALIST']], F => seg[2] ? renderFederalist(F, +seg[2]) : renderLibraryList('federalist', F, params));
    if (kind === 'documents' || kind === 'doc') return withData([['library-documents', 'LIB_DOCUMENTS']], D => seg[2] ? renderLibDoc(D, seg[2]) : renderLibraryList('documents', D, params));
    if (kind === 'statutes' || kind === 'statute') return withData([['library-statutes', 'LIB_STATUTES']], S => seg[2] ? renderStatute(S, seg[2]) : renderLibraryList('statutes', S, params));
    if (kind === 'book' && seg[2] && seg[3] === 'e' && seg[4]) return viewLibEssay(seg[2], decodeURIComponent(seg[4]));
    if (kind === 'book' && seg[2]) return viewLibBook(seg[2], +seg[3] || 0);
    viewNotFound();
  }
  // later-period texts: listed apart from the founding era
  // the later works, grouped like the Corner's sources (library ids; the founding-era groups are SOURCE_SECTIONS)
  const LATER_SECTIONS = [
    ['union', 'Slavery, union and the Civil War', 'Nullification, the fugitive slave cases, the constitutional argument over slavery and the war powers.',
      ['webster-speeches', 'crandall-trial', 'spooner-slavery', 'union-slavery-war', 'hanway-trial', 'douglass-writings', 'parker-defence', 'dred-scott', 'lincoln-douglas', 'lincoln-speeches', 'lincoln-constitution', 'peace-conference-1861', 'lieber-code', 'mcdougall-fugitive-slaves']],
    ['reconstruction', 'Reconstruction and civil rights', 'The Thirteenth, Fourteenth and Fifteenth Amendments, how Congress wrote them and what became of them.',
      ['slavery-reconstruction', 'thirty-ninth-congress', 'reconstruction-congress', 'cooley-limitations-1868', 'pomeroy-constitutional-1868', 'ross-impeachment', 'blaine-congress-2', 'lynch-reconstruction', 'wells-lynching', 'smalls-speeches', 'race-distinctions']],
    ['suffrage', 'Woman suffrage and elections', 'From Susan B. Anthony’s trial to the federal amendment, and the disputed count of 1876.',
      ['anthony-trial', 'woman-suffrage-2', 'senate-suffrage-debate', 'catt-suffrage', 'field-electoral-votes']],
    ['nations', 'Indian nations', 'Treaties, self-government and broken promises.', ['indian-nullification', 'century-dishonor']],
    ['presidents', 'Presidents and Congress', 'Messages, vetoes and addresses, and two presidents’ books on the office and the legislature.',
      ['presidents-monroe-jackson', 'jubilee-constitution', 'presidents-lincoln-johnson', 'inaugural-addresses', 'wilson-congressional', 'cleveland-problems', 'twentieth-century']],
    ['theory', 'Courts, lawyers and constitutional theory', 'Books and essays on judging, juries, liberty and the Constitution, from Tocqueville to the First Amendment cases of 1919.',
      ['tocqueville', 'spooner-jury', 'sharswood-ethics', 'mill-liberty', 'mill-representative', 'bagehot', 'holmes-common-law', 'right-to-privacy', 'holmes-path', 'later-essays', 'thayer-marshall', 'baldwin-judiciary', 'beard-economic', 'corwin-marshall', 'chafee-speech', 'foreign-constitutions']],
  ];
  const LATER_IDS = LATER_SECTIONS.flatMap(g => g[3]);
  // the find box on the library page: matching works in place of the shelves while it holds two letters or more
  function wireLibraryFind(idx, card) {
    const box = document.getElementById('lib-find'), out = document.getElementById('lib-found'), shelves = document.getElementById('lib-shelves');
    const section = {};
    [...SOURCE_SECTIONS, ...LATER_SECTIONS].forEach(([, name, , ids]) => ids.forEach(id => { section[id.replace('lib:', '')] = name; }));
    const plain = t => String(t).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase();
    const all = idx.map(b => ({ b, t: plain(b.title + ' ' + b.author), s: plain([b.title, b.author, b.year, LIB_DESC[b.id] || '', section[b.id] || section[b.corner] || ''].join(' ')) }));
    const run = () => {
      const q = plain(box.value.trim()), words = q.split(/\s+/).filter(Boolean);
      const on = q.length > 1;
      shelves.hidden = on;
      if (!on) { out.innerHTML = ''; return; }
      const hits = all.filter(x => words.every(w => x.s.includes(w))).sort((x, y) => words.every(w => y.t.includes(w)) - words.every(w => x.t.includes(w)));
      out.innerHTML = `<p class="muted-line">${hits.length ? `${fmt(hits.length)} work${hits.length === 1 ? '' : 's'}` : 'No work matches.'} <a class="link-arrow" href="#/words?q=${encodeURIComponent(box.value.trim())}">Find the words inside founding-era texts →</a></p>${hits.length ? `<div class="jgrid">${hits.map(x => card(x.b)).join('')}</div>` : ''}`;
    };
    box.addEventListener('input', run);
  }
  function renderLibraryHome() {
    const idx = window.LIB_INDEX || [], yr = b => +((String(b.year).match(/\d{4}/) || [9999])[0]);
    const card = b => `<a class="jcard" href="#/library/book/${esc(b.id)}"><div class="abbr">${esc(b.author)} · ${esc(b.year)}</div><h3>${esc(b.title)}</h3><div class="foot"><span>${fmt(b.chapters)} part${b.chapters === 1 ? "" : "s"} · ${fmtWords(b.words)}</span><b>Read →</b></div></a>`;
    const fixed = {
      framing: '<a class="jcard" href="#/library/federalist"><div class="abbr">Hamilton, Madison & Jay · 1787–88</div><h3>The Federalist</h3><div class="foot"><span>85 essays</span><b>Read →</b></div></a>',
      precedents: '<a class="jcard" href="#/library/documents"><div class="abbr">1215–1802</div><h3>Founding documents & state constitutions</h3><div class="foot"><span>Magna Carta to the Danbury letter</span><b>Read →</b></div></a>',
      practice: '<a class="jcard" href="#/library/statutes"><div class="abbr">1789–1799</div><h3>Acts of the First Congresses</h3><div class="foot"><span><i>Statutes at Large</i>, vol. 1</span><b>Read →</b></div></a><a class="jcard" href="#/analogues"><div class="abbr">1689–1799 · by subject</div><h3>Historical analogue finder</h3><div class="foot"><span>Early statutes sorted for history-and-tradition tests</span><b>Open →</b></div></a>',
    };
    const gov = idx.filter(b => b.shelf === 'gov'), court = idx.filter(b => b.shelf === 'court').sort((a, b) => COURT_ORDER.indexOf(a.id) - COURT_ORDER.indexOf(b.id)), later = idx.filter(b => LATER_IDS.includes(b.id)).sort((a, b) => yr(a) - yr(b));
    const placed = new Set([...gov, ...court, ...later].map(b => b.id));
    const laterGroups = LATER_SECTIONS.map(([key, name, desc, ids]) => [key, name, desc, later.filter(b => ids.includes(b.id)).map(card)]);
    const groups = SOURCE_SECTIONS.map(([key, name, desc, ids]) => {
      const books = idx.filter(b => !placed.has(b.id) && (ids.includes('lib:' + b.id) || (b.corner && ids.includes(b.corner))));
      books.forEach(b => placed.add(b.id));
      return [key, name, desc, [fixed[key] || '', ...books.sort((a, b) => yr(a) - yr(b)).map(card)].filter(Boolean)];
    });
    const rest = idx.filter(b => !placed.has(b.id));
    if (rest.length) groups.push(['other', 'More founding-era texts', '', rest.map(card)]);
    const group = ([key, name, desc, cards]) => cards.length ? `<div class="src-group" data-sec="${key}">
      <div class="section-head"><div><h3 class="src-group-h">${esc(name)}</h3>${desc ? `<p>${esc(desc)}</p>` : ''}</div>${cards.length > 3 ? `<button class="link-arrow src-more" type="button" data-more="${cards.length}">View all ${cards.length} →</button>` : ''}</div>
      <div class="jgrid${cards.length > 3 ? ' one-row' : ''}">${cards.join('')}</div></div>` : '';
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Library</span></div>
        <h1>The library</h1><p>Full texts you can read here, highlight and take notes on: the founding era’s philosophy, law, pamphlets, debates and early practice; later documents of American constitutional history; the Supreme Court&rsquo;s Rules, practice guides and Year-End Reports; and the Library of Congress&rsquo;s <i>Constitution Annotated</i> and CRS Legal Sidebars. Everything here is in the public domain or freely licensed.</p>${cornerTabs('library')}</div>
      <div class="wrap lib-find"><form class="lec-search" role="search" onsubmit="return false"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="lib-find" type="search" placeholder="Find a work by title, author or subject" aria-label="Find a work in the library"></form><div id="lib-found" aria-live="polite"></div></div>
      <div id="lib-shelves">
      <section class="section" style="padding-top:28px"><div class="section-head"><div><h2>The founding era</h2><p>The sources behind the <a href="#/corner">Originalist's Corner</a> and the works that shaped the founders’ thinking, grouped as on the Corner.</p></div></div>
        ${groups.map(group).join('')}</section>
      ${later.length ? `<section class="section" style="padding-top:8px"><div class="section-head"><div><h2>Later American history</h2><p>Trials, debates, state papers and books from the 1830s on, by subject.</p></div></div>${laterGroups.map(group).join('')}</section>` : ''}
      ${court.length ? `<section class="section" style="padding-top:8px"><div class="section-head"><div><h2>The Supreme Court at work</h2><p>The Court&rsquo;s own Rules, the Clerk&rsquo;s Office guides to filing and arguing a case, the judicial codes of conduct and the Chief Justice&rsquo;s Year-End Reports. Also under <a href="#/library/court">Supreme Court &rsaquo; Rules &amp; guides</a>.</p></div></div><div class="jgrid">${court.map(card).join('')}</div></section>` : ''}
      ${gov.length ? `<section class="section" style="padding-top:8px"><div class="section-head"><div><h2>Congress&rsquo;s legal research</h2><p>U.S. government works from the Congressional Research Service at the Library of Congress: the annotated Constitution, Legal Sidebars and longer reports.</p></div></div><div class="jgrid"><a class="jcard" href="#/library/crs"><div class="abbr">Congressional Research Service</div><h3>CRS legal reports</h3><p>Constitutional law and separation of powers, indexed by doctrine, clause and U.S. Code section.</p></a>${gov.map(card).join('')}</div></section>` : ''}
      </div></div>`;
    wireLibraryFind(idx, card);
    app.querySelectorAll('.src-more').forEach(b => b.addEventListener('click', () => {
      const g = b.closest('.src-group').querySelector('.jgrid'), open = g.classList.toggle('one-row');
      b.textContent = open ? `View all ${b.dataset.more} →` : 'Show fewer ↑';
    }));
    trimMoreButtons();
    if (!window.LIB_INDEX) loadScriptOnce('data/lib-index.js').then(() => { if (lastRoute.path === 'library') renderLibraryHome(); }).catch(() => { window.LIB_INDEX = []; });
  }
  // the Supreme Court's own reference documents (scripts/library_court.py), also a tab of the Supreme Court section
  const COURT_ORDER = ['scotus-rules', 'scotus-guides', 'judicial-conduct', 'year-end-reports'];
  const COURT_BLURB = {
    'scotus-rules': 'The rules that govern every filing: certiorari, original actions, briefs, oral argument, stays and costs.',
    'scotus-guides': 'The Clerk&rsquo;s Office guides for paid and in forma pauperis petitions, amicus briefs, scheduling and arguing a case, and the Court&rsquo;s guide to emergency applications.',
    'judicial-conduct': 'The code the Justices adopted in 2023, with the Judicial Conference&rsquo;s code for lower federal judges.',
    'year-end-reports': 'Each December the Chief Justice reports on the federal courts: their history, their budget and their caseload.',
  };
  function renderCourtShelf() {
    const idx = window.LIB_INDEX;
    if (!idx) {
      app.innerHTML = '<div class="wrap" style="padding:60px 0"><p>Loading…</p></div>';
      loadScriptOnce('data/lib-index.js').then(() => { if (lastRoute.path === 'library/court') renderCourtShelf(); }).catch(() => { window.LIB_INDEX = []; renderCourtShelf(); });
      return;
    }
    const books = idx.filter(b => b.shelf === 'court').sort((a, b) => COURT_ORDER.indexOf(a.id) - COURT_ORDER.indexOf(b.id));
    const card = b => `<a class="jcard" href="#/library/book/${esc(b.id)}"><div class="abbr">${esc(b.author)} · ${esc(b.year)}</div><h3>${esc(b.title)}</h3><p>${COURT_BLURB[b.id] || ''}</p><div class="foot"><span>${fmt(b.chapters)} part${b.chapters === 1 ? '' : 's'} · ${fmtWords(b.words)}</span><b>Read →</b></div></a>`;
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Rules &amp; guides</span></div>
        <h1>Rules &amp; guides</h1>
        <p>How the Supreme Court works, in its own words: the Rules of the Court, the Clerk&rsquo;s Office guides that lawyers use to file and argue a case, the codes of conduct for federal judges and the Chief Justice&rsquo;s Year-End Reports on the federal judiciary. Read them here with highlights and notes, as in the <a href="#/library">library</a>. The Federal Rules of Appellate, Civil and Criminal Procedure and Evidence are under <a href="#/code/28a">Statutes</a>.</p>${scotusTabs('court')}</div>
      <section class="section" style="padding-top:26px">${books.length ? `<div class="jgrid">${books.map(card).join('')}</div>` : '<p>No documents are currently listed.</p>'}
        <p class="attrib" style="margin-top:22px">Works of the federal judiciary are U.S. government works, not subject to copyright. Sources: <a href="https://www.supremecourt.gov/FilingAndRules/Rules_Guidance.aspx" target="_blank" rel="noopener">Supreme Court of the United States</a>, <a href="https://www.uscourts.gov/judges-judgeships/code-conduct-united-states-judges" target="_blank" rel="noopener">uscourts.gov</a>.</p></section>
    </div>`;
  }
  function renderLibraryList(kind, items, params) {
    const q = (params.get('q') || '').toLowerCase();
    const label = { federalist: 'The Federalist', documents: 'Founding documents', statutes: 'Acts of the First Congresses' }[kind];
    const rows = kind === 'federalist' ? items.map(f => ({ href: `#/library/federalist/${f.n}`, t: `No. ${f.n}. ${f.title}`, m: f.author, s: f.title + ' ' + f.author + ' ' + f.n }))
      : kind === 'documents' ? items.map(d => ({ href: `#/library/doc/${d.id}`, t: d.title, m: String(d.year), s: d.title }))
      : items.map(s => ({ href: `#/library/statute/${s.id}`, t: s.title, m: `${ordinal(s.cong)} Congress, ${ordinal(s.sess)} Session, ${s.chap}${s.date ? ' · ' + s.date : ''}`, s: s.title + ' ' + (s.date || '') }));
    const list = q ? rows.filter(r => r.s.toLowerCase().includes(q)) : rows;
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><a href="#/library">Library</a><span>/</span><span>${esc(label)}</span></div>
        <h1>${esc(label)}</h1></div>
      <div class="wrap" style="padding-top:20px">
        <form class="lec-search" id="lib-form" style="max-width:520px"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="lib-q" type="search" placeholder="Filter by title…" value="${esc(q)}"></form>
        ${kind === 'statutes' ? '<p class="muted-line" style="margin-top:10px"><a class="link-arrow" href="#/analogues">See these acts sorted by subject, for history-and-tradition tests →</a></p>' : ''}
        <div class="toolbar" style="margin-top:14px"><div class="count"><b>${fmt(list.length)}</b> items</div></div>
        <ul class="lib-list">${list.map(r => `<li><a href="${r.href}"><b>${esc(r.t)}</b><span>${esc(r.m)}</span></a></li>`).join('')}</ul>
      </div></div>`;
    document.getElementById('lib-form').addEventListener('submit', e => { e.preventDefault(); location.hash = hashFor('library/' + kind, { q: document.getElementById('lib-q').value.trim() }); });
  }
  const ordinal = n => n + (['th', 'st', 'nd', 'rd'][(n % 100 - 20) % 10] || ['th', 'st', 'nd', 'rd'][n % 100] || 'th');
  // ?p=N on a reader route opens the text at paragraph N (id bk-N), marked for a moment: course outlines link sources this way
  function paraJump(topFn) {
    if (!lastRoute.params.has('p')) return false;
    const el = document.getElementById('bk-' + (+lastRoute.params.get('p') || 0));
    if (!el) return false;
    el.classList.add('bk-target');
    const go = () => window.scrollTo({ top: el.getBoundingClientRect().top + scrollY - (topFn ? topFn() : 0) - 12 });
    requestAnimationFrame(go); setTimeout(go, 150);
    return true;
  }
  function readerPage(crumb, title, meta, paras, nav, extra, annot) {
    app.innerHTML = `<div class="fade-in rd-wrap"><div class="reader">
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><a href="#/library">Library</a><span>/</span>${crumb}</div>
      <h1>${esc(title)}</h1>
      <div class="publine">${meta}</div>
      ${annot && window.LexAnnot ? '<div class="rd-tools"><span class="muted-line">Select text to highlight it or quote it into your notes.</span><div class="rd-tools-b"></div></div>' : ''}
      <div class="reader-body">${paras.map((p, i) => `<p id="bk-${i}">${esc(p)}</p>`).join('')}</div>
      ${extra || ''}
      ${nav || ''}
    </div></div>`;
    paraJump(() => { const h = document.querySelector('header'); return h && getComputedStyle(h).position === 'sticky' ? h.getBoundingClientRect().height : 0; });
    if (!annot || !window.LexAnnot) return;
    const root = app.querySelector('.rd-wrap');
    const hdr = document.querySelector('header');
    LexAnnot.mount(Object.assign({ textEl: root.querySelector('.reader-body'), root, toolsEl: root.querySelector('.rd-tools-b'),
      focusEl: root.querySelector('.reader'), focusHide: '.crumbs, .rd-tools',
      topFn: () => hdr && getComputedStyle(hdr).position === 'sticky' ? hdr.getBoundingClientRect().height : 0 }, annot));
  }
  function renderFederalist(F, n) {
    const i = F.findIndex(f => f.n === n); const f = F[i];
    if (!f) return viewNotFound();
    const prev = F[i - 1], next = F[i + 1];
    readerPage('<a href="#/library/federalist">The Federalist</a>', `The Federalist No. ${f.n}`, `${esc(f.title)}${f.author ? ' · ' + esc(f.author) : ''}`, f.paras,
      `<div id="fc-box" hidden></div><div class="guide-nav">${prev ? `<a href="#/library/federalist/${prev.n}"><small>← No. ${prev.n}</small>${esc(prev.title)}</a>` : '<span></span>'}${next ? `<a href="#/library/federalist/${next.n}" style="text-align:right"><small>No. ${next.n} →</small>${esc(next.title)}</a>` : '<span></span>'}</div>`,
      '<p class="attrib">Text: Project Gutenberg eBook #1404 (public domain).</p>',
      { doc: 'federalist', ch: String(f.n), chLabel: `No. ${f.n}. ${f.title}`, cite: `${f.author ? f.author + ', ' : ''}The Federalist No. ${f.n}`, title: 'The Federalist', author: 'Hamilton, Madison & Jay', href: k => `#/library/federalist/${k}` });
    { const fcb = document.getElementById('fc-box'); if (fcb) loadScriptOnce('app-founding-cites.js').then(() => window.LexFoundingCites && LexFoundingCites.mountFederalist(fcb, f.n)).catch(() => {}); }
  }
  function renderLibDoc(D, id) {
    const d = D.find(x => x.id === id);
    if (!d) return viewNotFound();
    readerPage('<a href="#/library/documents">Founding documents</a>', d.title, String(d.year), d.paras, '', '<p class="attrib">Text: the Avalon Project at Yale Law School and Wikisource (public domain).</p>',
      { doc: 'documents', ch: d.id, chLabel: d.title, cite: `${d.title} (${d.year})`, title: 'Founding documents', author: '', href: k => `#/library/doc/${k}` });
  }
  function renderStatute(S, id) {
    const s = S.find(x => x.id === id);
    if (!s) return viewNotFound();
    readerPage('<a href="#/library/statutes">Acts of the First Congresses</a>', s.title, `${ordinal(s.cong)} Congress, ${ordinal(s.sess)} Session, ${esc(s.chap)}${s.date ? ' · ' + esc(s.date) : ''} · 1 Stat.`, s.paras, '',
      `<p class="attrib">Text: <i>United States Statutes at Large</i>, vol. 1, transcribed on Wikisource (public domain).</p>`,
      { doc: 'statutes', ch: s.id, chLabel: s.title, cite: `${s.title}, ${ordinal(s.cong)} Cong., ${ordinal(s.sess)} Sess., ${s.chap}, 1 Stat.`, title: 'Acts of the First Congresses', author: '', href: k => `#/library/statute/${k}` });
  }

  /* ------------------------------------------------------------ quizzes */
  // Multiple-choice quiz: answer each question to see whether you're right and why; best score kept locally.
  function quizHtml(key, qs, title, blurb) {
    if (!qs || !qs.length) return '';
    const best = localStorage.getItem('cl-quiz-' + key);
    return `<section class="quiz" data-quiz="${esc(key)}">
      <div class="quiz-h"><div><span class="eyebrow">Check your understanding</span><h2>${esc(title)}</h2><p>${esc(blurb)}</p></div>
        <div class="quiz-score" aria-live="polite">${best != null ? `Best: ${best}/${qs.length}` : `${qs.length} questions`}</div></div>
      <ol class="quiz-list"></ol>
      <div class="quiz-result" hidden></div>
    </section>`;
  }
  // case names in quiz text are italicized: full names ("Marbury v. Madison") and the short names of the cases the page
  // discusses ("Marbury", "Lopez"), taken from its case list (first party, or the second when the first is a government)
  const GOV_PARTY = /^(?:United States|State|People|Commonwealth|City|County|Board|Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New \w+|North \w+|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South \w+|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming)\b/;
  const caseShortNames = names => [...new Set(names.map(n => {
    const [a, b] = String(n || '').split(/\s+v\.\s+/);
    const pick = b && GOV_PARTY.test(a) ? b : a;
    return (pick || '').replace(/,.*$/, '').replace(/^(?:The|In re)\s+/, '').split(/\s+/).slice(0, 2).join(' ').replace(/\s+(?:of|the|and|for)$/i, '');
  }).filter(x => x && x.length > 3 && !GOV_PARTY.test(x)))];
  const italicCases = (html, shorts) => {
    // "Board of Regents v. Roth", "City of Los Angeles v. Lyons"; a sentence-opening word ("In", "Under") stays upright
    let t = html.replace(/\b[A-Z][\w.'’&-]+(?: (?:of |the |for |and |&amp; )?[A-Z][\w.'’&-]+)* v\. [A-Z][\w.'’&-]+(?: (?:of |the |for |and )?[A-Z][\w.'’&-]+)*/g, m => {
      const lead = (m.match(/^(?:(?:In|Under|After|Before|Unlike|Like|Compare|See|As|Applying|Following|Both|Why|How|When|Does|Did|The|A|An) )+/) || [''])[0];
      return lead + `<i>${m.slice(lead.length)}</i>`;
    });
    if (shorts && shorts.length) {
      const alt = shorts.map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|');
      const rx = new RegExp('(<i>.*?</i>)|\\b(' + alt + ")(?:'s|’s)?\\b", 'g');
      t = t.replace(rx, (m, inI) => inI ? m : `<i>${m}</i>`);
    }
    return t;
  };
  function mountQuiz(root, key, qs, caseNames) {
    const el = root.querySelector(`[data-quiz="${CSS.escape(key)}"]`);
    if (!el) return;
    const shorts = [...new Set([...caseShortNames(caseNames || []), ...((window.QUIZZES || {}).cases || [])])], I = s => italicCases(esc(s), shorts);
    const list = el.querySelector('.quiz-list'), result = el.querySelector('.quiz-result'), scoreEl = el.querySelector('.quiz-score');
    const shuffle = a => { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
    let answered = 0, correct = 0;
    const render = () => {
      answered = 0; correct = 0; result.hidden = true;
      list.innerHTML = qs.map((q, qi) => `<li class="quiz-q" data-q="${qi}">
        <p class="quiz-text">${I(q.q)}</p>
        <div class="quiz-opts">${shuffle(q.o.map((o, i) => [o, i])).map(([o, i]) => `<button class="quiz-opt" data-i="${i}"><span class="quiz-mark"></span>${I(o)}</button>`).join('')}</div>
        <div class="quiz-exp" hidden></div>
      </li>`).join('');
    };
    render();
    list.addEventListener('click', e => {
      const btn = e.target.closest('.quiz-opt'); if (!btn) return;
      const li = btn.closest('.quiz-q'); if (li.classList.contains('done')) return;
      const q = qs[+li.dataset.q], pick = +btn.dataset.i, ok = pick === q.a;
      li.classList.add('done', ok ? 'right' : 'wrong');
      li.querySelectorAll('.quiz-opt').forEach(b => { b.disabled = true; const i = +b.dataset.i; if (i === q.a) b.classList.add('is-correct'); else if (i === pick) b.classList.add('is-wrong'); });
      const exp = li.querySelector('.quiz-exp'); exp.hidden = false;
      exp.innerHTML = `<b>${ok ? 'Correct.' : 'Not quite.'}</b> ${I(q.e || '')}`;
      answered++; if (ok) correct++;
      scoreEl.textContent = `${correct}/${answered} correct`;
      if (answered === qs.length) {
        const prev = +(localStorage.getItem('cl-quiz-' + key) ?? -1);
        if (correct > prev) localStorage.setItem('cl-quiz-' + key, correct);
        const pct = Math.round(100 * correct / qs.length);
        result.hidden = false;
        result.innerHTML = `<div><b>${correct} of ${qs.length}</b> · ${pct}%</div><span>${pct === 100 ? 'Perfect score.' : pct >= 70 ? 'Solid. Review the explanations for the ones you missed.' : 'Worth another read of the section above, then try again.'}</span><button class="btn btn-ghost btn-sm" data-retake>Retake quiz</button>`;
        result.querySelector('[data-retake]').addEventListener('click', () => { render(); scoreEl.textContent = `${qs.length} questions`; el.scrollIntoView({ behavior: 'smooth' }); });
      }
    });
  }

  /* ------------------------------------------------------------ Learning Center (spaced-repetition flashcards and games) */
  // Progress lives in this browser, per named profile: localStorage['cl-fc-profiles'] and ['cl-fc:<profile>'].
  const FC = {
    MIN: 60e3, DAY: 864e5,
    LEARN_STEPS: [1, 10],        // minutes
    RELEARN_STEPS: [10],         // minutes
    GRAD_IVL: 1, EASY_IVL: 4,    // days
    START_EASE: 2.5, MIN_EASE: 1.3,
  };
  const dayKey = (t = Date.now()) => { const d = new Date(t); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
  const startOfDay = (t = Date.now()) => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); };
  function fcProfiles() {
    let p; try { p = JSON.parse(localStorage.getItem('cl-fc-profiles')); } catch (e) {}
    if (!p || !p.list || !p.list.length) p = { current: 'Default', list: ['Default'] };
    return p;
  }
  const fcSaveProfiles = p => localStorage.setItem('cl-fc-profiles', JSON.stringify(p));
  function fcLoad() {
    const prof = fcProfiles().current;
    let s; try { s = JSON.parse(localStorage.getItem('cl-fc:' + prof)); } catch (e) {}
    s = s || {};
    s.settings = Object.assign({ newPerDay: 20, reviewsPerDay: 200 }, s.settings || {});
    s.cards = s.cards || {}; s.log = s.log || [];
    if (!s.day || s.day.date !== dayKey()) s.day = { date: dayKey(), newDone: 0, revDone: 0 };
    s.profile = prof;
    return s;
  }
  const fcSave = s => { const { profile, ...rest } = s; localStorage.setItem('cl-fc:' + profile, JSON.stringify(rest)); };
  function fcState(s, id) { return s.cards[id] || { q: 'new' }; }
  // Anki-style scheduling: returns the next state for a rating 1=Again 2=Hard 3=Good 4=Easy
  function fcSchedule(st, r, now = Date.now()) {
    const n = Object.assign({ ease: FC.START_EASE, ivl: 0, reps: 0, lapses: 0, step: 0 }, st);
    n.reps++;
    const toReview = ivl => { n.q = 'review'; n.ivl = ivl; n.step = 0; n.due = startOfDay(now) + Math.round(ivl) * FC.DAY + 4 * 36e5; };
    if (n.q === 'new' || n.q === 'learn') {
      n.q = 'learn';
      if (r === 1) { n.step = 0; n.due = now + FC.LEARN_STEPS[0] * FC.MIN; }
      else if (r === 2) { n.due = now + (n.step === 0 ? (FC.LEARN_STEPS[0] + FC.LEARN_STEPS[1]) / 2 : FC.LEARN_STEPS[n.step]) * FC.MIN; }
      else if (r === 3) { n.step++; if (n.step >= FC.LEARN_STEPS.length) toReview(FC.GRAD_IVL); else n.due = now + FC.LEARN_STEPS[n.step] * FC.MIN; }
      else toReview(FC.EASY_IVL);
    } else if (n.q === 'relearn') {
      if (r <= 2) n.due = now + FC.RELEARN_STEPS[0] * FC.MIN;
      else toReview(Math.max(1, n.ivl) * (r === 4 ? 1.5 : 1));
    } else {
      if (r === 1) { n.lapses++; n.ease = Math.max(FC.MIN_EASE, n.ease - 0.2); n.q = 'relearn'; n.ivl = Math.max(1, Math.round(n.ivl * 0.2)); n.due = now + FC.RELEARN_STEPS[0] * FC.MIN; }
      else if (r === 2) { n.ease = Math.max(FC.MIN_EASE, n.ease - 0.15); toReview(Math.max(n.ivl + 1, n.ivl * 1.2)); }
      else if (r === 3) toReview(Math.max(n.ivl + 1, n.ivl * n.ease));
      else { n.ease += 0.15; toReview(Math.max(n.ivl + 1, n.ivl * n.ease * 1.3)); }
    }
    return n;
  }
  const fcIvlLabel = (st, now = Date.now()) => {
    const ms = st.due - now;
    if (ms < 3600e3) return Math.max(1, Math.round(ms / FC.MIN)) + 'm';
    if (ms < FC.DAY) return Math.round(ms / 3600e3) + 'h';
    const d = Math.round(st.ivl);
    return d < 30 ? d + 'd' : d < 365 ? (d / 30).toFixed(1).replace(/\.0$/, '') + 'mo' : (d / 365).toFixed(1).replace(/\.0$/, '') + 'y';
  };
  function fcDeckCards(F, deck) {
    if (F.dcards && F.dcards[deck]) return F.dcards[deck];
    return deck === 'all' ? F.cards.filter(c => !c.g) : F.cards.filter(c => c.d.includes(deck));
  }
  // Guide cards (written from the Guide's own text) and the course-outline decks are layered on the case flashcards at load time.
  // Returns a new object so the raw FLASHCARDS (used by stats and the case pages) stays case-only.
  let fcAugCache = null;
  function fcAugment(F, GC, Y) {
    if (fcAugCache && fcAugCache.src === F) return fcAugCache.F;
    const cards = F.cards.concat(GC.cards.map(c => Object.assign({}, c, { c: c.id, g: 1, d: ['guide'] })));
    const byCase = {}, byTopic = {};
    for (const c of cards) { if (c.g) (byTopic[c.t] = byTopic[c.t] || []).push(c); else (byCase[c.c] = byCase[c.c] || []).push(c); }
    const decks = F.decks.slice(), dcards = {}, dtopics = {};
    const sub = arr => { const g = arr.filter(c => c.g).length, k = arr.length - g, cs = new Set(arr.filter(c => !c.g).map(c => c.c)).size; return `${k} case card${k === 1 ? '' : 's'} (${cs} case${cs === 1 ? '' : 's'}) · ${g} Guide card${g === 1 ? '' : 's'}`; };
    const guideAll = GC.cards.map(c => cards.find(x => x.id === c.id));
    dcards.guide = guideAll;
    decks.push({ id: 'guide', group: 'Guide cards', title: 'Guide cards: all topics', cards: guideAll.length, cases: 0, sub: `${guideAll.length} Guide cards · ${Object.keys(byTopic).length} topics` });
    for (const c of Y.courses) {
      const all = [], seen = new Set(), tops = new Set();
      c.weeks.forEach((w, i) => {
        const gs = [], cs = [];
        for (const t of w.g || []) { tops.add(t); (byTopic[t] || []).forEach(x => gs.push(x)); }
        for (const id of w.c || []) (byCase[id] || []).forEach(x => cs.push(x));
        const wk = [];   // interleave Guide and case cards so a week's session mixes both
        for (let k = 0; k < Math.max(gs.length, cs.length); k++) { if (cs[k]) wk.push(cs[k]); if (gs[k]) wk.push(gs[k]); }
        const id = `ol-${c.id}-${i + 1}`;
        dcards[id] = wk; dtopics[id] = new Set(w.g || []);
        decks.push({ id, hide: 1, group: 'Course outlines', title: `${c.title.split(':')[0]}, week ${i + 1}: ${w.t}`, cards: wk.length, cases: 0, sub: sub(wk) });
        for (const x of wk) if (!seen.has(x.id)) { seen.add(x.id); all.push(x); }
      });
      dcards['ol-' + c.id] = all; dtopics['ol-' + c.id] = tops;
      decks.push({ id: 'ol-' + c.id, group: 'Course outlines', title: `Review all: ${c.title.split(':')[0]}`, cards: all.length, cases: 0, sub: sub(all) });
    }
    const out = Object.assign({}, F, { cards, decks, dcards, dtopics, gtopics: GC.topics, aug: 1 });
    fcAugCache = { src: F, F: out };
    return out;
  }
  const FC_SRC = [['flashcards', 'FLASHCARDS'], ['guide-cards', 'GUIDE_CARDS'], ['syllabi', 'SYLLABI']];
  function fcCounts(F, s, deck, now = Date.now()) {
    const endToday = startOfDay(now) + FC.DAY + 4 * 36e5;
    let nw = 0, learn = 0, due = 0;
    for (const c of fcDeckCards(F, deck)) {
      const st = s.cards[c.id];
      if (!st || st.q === 'new') nw++;
      else if (st.q === 'learn' || st.q === 'relearn') { if (st.due <= now + 20 * FC.MIN) learn++; }
      else if (st.due <= endToday) due++;
    }
    return { nw: Math.min(nw, Math.max(0, s.settings.newPerDay - s.day.newDone)), nwTotal: nw, learn, due: Math.min(due, Math.max(0, s.settings.reviewsPerDay - s.day.revDone)) };
  }
  function fcNext(F, s, deck, now = Date.now()) {
    const cards = fcDeckCards(F, deck);
    const endToday = startOfDay(now) + FC.DAY + 4 * 36e5;
    let learn = null, rev = null, nw = null, nwSibling = null;
    const introduced = new Set(s.day.cases || []);   // cases that already had a new card today ("bury siblings")
    for (const c of cards) {
      const st = s.cards[c.id];
      if (!st || st.q === 'new') { if (!introduced.has(c.c)) { if (!nw) nw = c; } else if (!nwSibling) nwSibling = c; continue; }
      if ((st.q === 'learn' || st.q === 'relearn') && st.due <= now && (!learn || st.due < s.cards[learn.id].due)) learn = c;
      else if (st.q === 'review' && st.due <= endToday && (!rev || st.due < s.cards[rev.id].due)) rev = c;
    }
    if (learn) return learn;
    if (!nw && nwSibling && !cards.some(c => !s.cards[c.id] && !introduced.has(c.c))) nw = nwSibling;   // only siblings left in this deck
    const canRev = s.day.revDone < s.settings.reviewsPerDay, canNew = s.day.newDone < s.settings.newPerDay;
    // interleave: one new card after every few reviews
    if (rev && canRev && (!nw || !canNew || s.day.revDone % 4 !== 3)) return rev;
    if (nw && canNew) return nw;
    if (rev && canRev) return rev;
    // learn ahead: a learning card due within 20 minutes
    let soon = null;
    for (const c of cards) { const st = s.cards[c.id]; if (st && (st.q === 'learn' || st.q === 'relearn') && st.due <= now + 20 * FC.MIN && (!soon || st.due < s.cards[soon.id].due)) soon = c; }
    return soon;
  }
  const deckTitle = (F, id) => id === 'all' ? 'All decks' : (F.decks.find(d => d.id === id) || {}).title || id;
  const deckIconHtml = id => id === 'all' ? `<span class="guide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="4" y="6" width="13" height="15" rx="2"/><path d="M7 3h13v15"/></svg></span>`
    : id === 'basics' ? `<span class="guide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/></svg></span>`
    : id === 'guide' ? `<span class="guide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M8 8h8M8 12h6"/></svg></span>`
    : /^ol-/.test(id) ? `<span class="guide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 4h14v17H5z"/><path d="M8 9h8M8 13h8M8 17h5"/></svg></span>`
    : /^ot-/.test(id) ? `<span class="guide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg></span>` : guideIcon(id);
  // the Guide and Course outlines pass their own key; every Flashcards view (study, games, decks, stats) sits under Flashcards
  function quizTabs(active) { return learnTabs(active === 'guide' || active === 'syllabi' ? active : 'flashcards'); }
  function fcTabs(active) {
    return `<nav class="fc-tabs" aria-label="Flashcards">${[['study', '#/quiz', 'Study'], ['games', '#/quiz/games', 'Games'], ['decks', '#/quiz/decks', 'Decks &amp; settings'], ['stats', '#/quiz/stats', 'Stats']]
      .map(([k, h, t]) => `<a href="${h}" class="${active === k ? 'on' : ''}"${active === k ? ' aria-current="page"' : ''}>${t}</a>`).join('')}</nav>`;
  }
  function quizHead(active, sub) {
    const p = fcProfiles();
    return `<div class="learn-top">${learnTabs(/^#\/quiz\/games/.test(location.hash) ? 'games' : 'flashcards')}</div><div class="page-head fc-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><span>Flashcards</span></div>
      <div class="qm-head"><h1>Flashcards</h1><a class="qm-profile" href="#/quiz/decks" title="A profile keeps its own flashcard progress and settings on this device. Tap to switch or add one." aria-label="Flashcard profile: ${esc(p.current)}. Switch or add a profile."><span>Profile:</span><b>${esc(p.current)} ▾</b></a></div>
      ${fcTabs(active)}<p>${sub}</p></div>`;
  }
  function viewQuiz(seg) {
    if (seg[1] === 'games') return viewGames(seg[2] || '', seg[3] || '');
    if (seg[1] === 'study' && /^ot-/.test(seg[2] || '')) return studyTermDeck(seg[2]);
    withData([...FC_SRC, ['fc-terms', 'FC_TERMS']], (F0, GC, Y, T) => {
      const F = fcAugment(F0, GC, Y);
      const sub = seg[1] || '';
      if (sub === 'study') return renderStudy(F, seg[2] || 'all');
      if (sub === 'decks') return renderQuizDecks(F);
      if (sub === 'stats') return renderQuizStats(F0);
      renderQuizHome(F, T);
    });
  }
  function renderQuizHome(F, T) {
    const s = fcLoad();
    const total = fcCounts(F, s, 'all');
    const tile = id => { const c = fcCounts(F, s, id); const d = F.decks.find(x => x.id === id); return `<a class="qm-deck" href="#/quiz/study/${id}">
      ${deckIconHtml(id)}
      <span class="qm-deck-body"><b>${esc(deckTitle(F, id))}</b><span>${id === 'all' ? `${fmt(fcDeckCards(F, 'all').length)} case cards from ${fmt(Object.keys(F.cases).length)} cases` : d.sub || `${d.cards} case cards · ${d.cases} cases`}</span></span>
      <span class="qm-counts"><i class="c-new" title="New">${c.nw}</i><i class="c-learn" title="Learning">${c.learn}</i><i class="c-due" title="Due">${c.due}</i></span>
    </a>`; };
    const groups = [...new Set(F.decks.filter(d => !d.hide).map(d => d.group))];
    app.innerHTML = `<div class="fade-in">${quizHead('study', `Flashcards for ${fmt(Object.keys(F.cases).length)} essential Supreme Court cases, scheduled with spaced repetition: rate each card Again, Hard, Good or Easy, and the cards you find hard come back sooner.`)}
      <section class="section" style="padding-top:24px">
        <div class="qm-today"><div><b>${total.nw + total.learn + total.due}</b><span>cards to study today</span></div><div><b>${s.day.revDone + s.day.newDone}</b><span>studied today</span></div><div class="qm-legend"><i class="c-new"></i>New <i class="c-learn"></i>Learning <i class="c-due"></i>Due</div></div>
        <div class="qm-decks">${tile('all')}</div>
        ${groups.map(g => `<div class="qm-group"><h2>${g === 'The Basics' ? 'Start here: the basics' : esc(g)}</h2><div class="qm-decks">${F.decks.filter(d => d.group === g && !d.hide).map(d => tile(d.id)).join('')}</div></div>`).join('')}
        ${T ? termDeckHtml(T, s) : ''}
      </section></div>`;
  }
  const F0topics = (F, t) => 'Guide: ' + ((F.gtopics || {})[t] || t);
  function renderStudy(F, deck) {
    const s = fcLoad();
    const cardById = new Map(F.cards.map(c => [c.id, c]));
    let card = null, shown = false, startedAt = 0;
    const counts = () => fcCounts(F, s, deck);
    const KIND = { held: 'Case · Holding', which: 'Case · Identify the case', qp: 'Case · Question presented', rule0: 'Case · Rule or principle', ov: 'Guide · Overview', quiz: 'Guide · Question', sec: 'Guide · Reading' };
    const draw = () => {
      card = fcNext(F, s, deck);
      const c = counts();
      if (!card) {
        app.innerHTML = `<div class="fade-in">${quizHead('study', 'Study session')}<div class="qm-study"><div class="qm-done">
          ${deckIconHtml(deck)}<h2>All done for now</h2><p>You've finished today's cards in <b>${esc(deckTitle(F, deck))}</b>${s.day.newDone + s.day.revDone ? ` (${s.day.newDone + s.day.revDone} studied today)` : ''}. Come back tomorrow, raise your daily limits, or study another deck.</p>
          <div class="actions" style="justify-content:center"><a class="btn btn-primary" href="#/quiz">Choose another deck</a><a class="btn btn-ghost" href="#/quiz/stats">See your stats</a><a class="btn btn-ghost" href="#/quiz/decks">Daily limits</a></div></div></div></div>`;
        return;
      }
      shown = false; startedAt = Date.now();
      const st = fcState(s, card.id);
      const info = F.cases[card.c] || {};
      const deckOfCard = deck === 'all' ? card.d[0] : deck;
      app.innerHTML = `<div class="fade-in">${quizHead('study', `Studying <b>${esc(deckTitle(F, deck))}</b>. Press <kbd>Space</kbd> to reveal the answer and <kbd>1</kbd>–<kbd>4</kbd> to grade.`)}
        <div class="qm-study">
          <div class="qm-bar"><a href="#/quiz" class="link-arrow">← Decks</a><span class="qm-counts big"><i class="c-new" title="New">${c.nw}</i><i class="c-learn" title="Learning">${c.learn}</i><i class="c-due" title="Due">${c.due}</i></span></div>
          <div class="qm-card ${st.q === 'new' ? 'is-new' : ''}${card.g ? ' is-guide' : ''}">
            <div class="qm-card-top">${deckIconHtml(deckOfCard)}<span><i class="fc-kind ${card.g ? 'gd' : 'cs'}">${card.g ? 'Guide' : 'Case'}</i>${esc(deckTitle(F, deckOfCard))} · ${esc((KIND[card.k] || 'Card').replace(/^(Guide|Case) · /, ''))}</span>${st.q === 'new' ? '<em>New</em>' : ''}</div>
            <div class="qm-front">${card.f}</div>
            <div class="qm-back" hidden>
              <div class="qm-answer">${card.b}</div>
              ${card.g ? `<div class="qm-gcases" data-gcard="${esc(card.id)}" hidden></div><a class="qm-case" href="#/guide/${esc(card.t)}"><b>${esc(F0topics(F, card.t))}</b><span>From the Guide · Open this topic →</span></a>`
                : `<a class="qm-case" href="#/case/${esc(card.c)}"><b>${esc(info.n || '')}</b><span>${esc(info.cit || '')}${info.y ? ' · ' + info.y : ''} · Open the case page →</span></a>`}
            </div>
          </div>
          <div class="qm-actions">
            <button class="btn btn-primary qm-show">Show answer <kbd>Space</kbd></button>
            <div class="qm-grades" hidden>${[1, 2, 3, 4].map(r => { const nx = fcSchedule(st, r); return `<button class="qm-grade g${r}" data-r="${r}"><b>${['Again', 'Hard', 'Good', 'Easy'][r - 1]}</b><span>${fcIvlLabel(nx)}</span><kbd>${r}</kbd></button>`; }).join('')}</div>
          </div>
          ${card.g ? `<p class="attrib" style="text-align:center">Guide cards use the Guide’s own text: its overviews (adapted from Wikipedia, <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>), quiz questions and explanations, and the OpenStax <i>American Government</i> readings (<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>).</p>` : ''}
          ${card.g ? '' : `<p class="attrib" style="text-align:center">Card text is adapted from Oyez (oyez.org, <a href="https://creativecommons.org/licenses/by-nc/4.0/" target="_blank" rel="noopener">CC BY-NC 4.0</a>), the Court’s official holdings, the <i>Constitution Annotated</i> (public domain), and this site’s doctrine notes.</p>`}
        </div></div>`;
      const gEl = app.querySelector('.qm-gcases');   // the cases a Guide card names, linked to their pages (data/learn-links.js)
      if (gEl) loadData('learn-links', 'LEARN_LINKS').then(L => {
        const ids = (L && L.q[gEl.dataset.gcard]) || [];
        if (!ids.length || !gEl.isConnected) return;
        gEl.innerHTML = `<span class="qm-gk">Case${ids.length === 1 ? '' : 's'} in this card</span>${ids.map(id => `<a href="#/case/${esc(id)}">${esc(L.T['n:' + id] || id)}</a>`).join('')}`;
        gEl.hidden = false;
      }).catch(() => {});
      app.querySelector('.qm-show').addEventListener('click', reveal);
      app.querySelectorAll('.qm-grade').forEach(b => b.addEventListener('click', () => grade(+b.dataset.r)));
    };
    const reveal = () => {
      if (shown || !card) return; shown = true;
      app.querySelector('.qm-back').hidden = false;
      app.querySelector('.qm-show').hidden = true;
      app.querySelector('.qm-grades').hidden = false;
    };
    const grade = r => {
      if (!shown || !card) return;
      const before = fcState(s, card.id);
      const after = fcSchedule(before, r);
      s.cards[card.id] = after;
      if (before.q === 'new') { s.day.newDone++; (s.day.cases = s.day.cases || []).push(card.c); } else if (before.q === 'review') s.day.revDone++;
      s.log.push([Date.now(), card.id, r, before.q === 'new' ? 0 : before.q === 'review' ? 2 : 1, Math.round((Date.now() - startedAt) / 1000)]);
      if (s.log.length > 50000) s.log = s.log.slice(-50000);
      fcSave(s);
      draw();
    };
    const onKey = e => {
      if (!document.querySelector('.qm-study') || /input|textarea|select/i.test(document.activeElement.tagName)) return;
      if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); if (!shown) reveal(); else grade(3); }
      else if (shown && /^[1-4]$/.test(e.key)) grade(+e.key);
    };
    document.addEventListener('keydown', onKey);
    const stop = () => { document.removeEventListener('keydown', onKey); window.removeEventListener('hashchange', stop); };
    window.addEventListener('hashchange', stop);
    draw();
  }
  /* ------------------------------------------------------------ Learning Center: term-by-term decks */
  function termDeckHtml(T, s) {
    return `<section class="qm-group qm-terms"><h2>Every case, term by term</h2>
      <p class="muted-line" style="margin:-4px 0 12px">Flashcards for ${fmt(T.courts.reduce((n, c) => n + c.cases, 0))} more decided cases with a summary, one deck per Term, grouped by Chief Justice. These are kept out of the topic decks and the games.</p>
      ${T.courts.map(c => `<details class="qm-court"><summary><b>${esc(c.name)}</b><span>${esc(c.years)} · ${fmt(c.cases)} cases · ${c.decks.length} term${c.decks.length === 1 ? '' : 's'}</span></summary>
        <div class="qm-term-list">${c.decks.map(d => `<a href="#/quiz/study/${esc(d.id)}"><b>${esc(d.title)}</b><span>${d.cases} case${d.cases === 1 ? '' : 's'} · ${d.cards} cards</span></a>`).join('')}</div></details>`).join('')}
    </section>`;
  }
  function studyTermDeck(deck) {
    withData([['fc-terms', 'FC_TERMS']], T => {
      const court = T.courts.find(c => c.decks.some(d => d.id === deck));
      if (!court) return viewNotFound();
      withData([['fc-court-' + court.id, 'FC_COURT_' + court.id.toUpperCase()]], C => {
        renderStudy({ decks: court.decks.map(d => ({ id: d.id, title: `${d.title} (${court.name})`, group: court.name })), cases: C.cases, cards: C.cards }, deck);
      });
    });
  }

  /* ------------------------------------------------------------ Learning Center: games (essential cases only) */
  const GAME_LIST = [
    ['match', 'Match-up', 'Pair five cases with what they decided. Clear the board in as few misses as you can.'],
    ['ruling', 'Choose the Ruling', 'Read the question the Court faced and pick its actual ruling from four convincing options.'],
    ['overruled', 'Overruled', 'See a precedent and its holding, then name the case that later overruled it.'],
    ['docket', 'Current Events', 'Identify a case on the Court’s current docket from clues revealed one at a time. Fewer clues, more points.'],
    ['author', 'Who Wrote It?', 'Name the justice who wrote the opinion of the Court in a landmark case.'],
    ['timeline', 'Timeline', 'Put four landmark cases in the order they were decided.'],
    ['guide', 'Guide Quiz', 'Ten questions drawn from the Guide, with its explanation after each answer. Open it from a course outline to quiz only that course’s topics.'],
  ];
  // Games opened from a course outline are scoped to that outline's cases and Guide topics: #/quiz/games/<game>/<ol-deck>
  let gScope = null;
  const gPool = (list, caseOf, min) => {
    if (!gScope || !gScope.cs) return list;
    const p = list.filter(x => gScope.cs.has(caseOf(x)));
    if (p.length >= min) return p;
    gScope.fell = true; return list;
  };
  const gIntro = t => gScope && gScope.id ? `${t} <b>${esc(gScope.label)}</b>${gScope.fell ? ': this outline has too few cases for this game, so it draws on all essential cases.' : '.'}` : t;
  const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const gameBest = (g, v) => { let b = {}; try { b = JSON.parse(localStorage.getItem('cl-games') || '{}'); } catch (e) {} if (v != null && v > (b[g] || 0)) { b[g] = v; localStorage.setItem('cl-games', JSON.stringify(b)); } return b[g] || 0; };
  const plainText = h => { const d = document.createElement('div'); d.innerHTML = h || ''; return d.textContent.replace(/\s+/g, ' ').trim(); };
  const caseHolding = c => (c && c.ds || '').replace(/^A case in which the Court (held|decided|ruled|found|concluded|considered|addressed|examined|determined|established)/i, 'The Court $1').replace(/^A case (?:that|in which) the Court (?:that\s+)?(?=(?:the|a|an|he|she|both|[A-Z])\b)/, 'The Court held that ').replace(/^A case (?:that|in which) the Court that\s+/i, 'The Court held that ').replace(/^A case (?:that|in which) (?:the Court )?/i, 'The Court ');
  function viewGames(game, scope) {
    if (!game) { gScope = null; if (!scope) return renderGameHub(); }
    withData([['flashcards', 'FLASHCARDS'], ['picks/games', 'PICKS_games'], ['games', 'GAMES'], ['votes', 'VOTES'], ['docket', 'DOCKET'], ['guide-cards', 'GUIDE_CARDS'], ['syllabi', 'SYLLABI'], ['quizzes', 'QUIZZES']], (F0, P, GM, V, K, GC, Y, Q) => {
      caseMap({ cases: P.c });
      const F = fcAugment(F0, GC, Y);
      gScope = null;
      if (scope && F.dcards[scope]) {
        const d = F.decks.find(x => x.id === scope) || {};
        gScope = { id: scope, label: (d.title || scope).replace(/^Review all: /, ''), cs: new Set(F.dcards[scope].filter(c => !c.g).map(c => c.c)), topics: F.dtopics[scope] };
      }
      if (!game) return renderGameHub();
      const fn = { match: gameMatch, ruling: gameRuling, overruled: gameOverruled, docket: gameDocket, author: gameAuthor, timeline: gameTimeline, guide: gameGuide }[game];
      if (!fn) return viewNotFound();
      fn(F, GM, V, K, Q);
    });
  }
  function gameGuide(F, GM, V, K, Q) {
    const topics = gScope && gScope.topics && gScope.topics.size ? [...gScope.topics] : Object.keys(F.gtopics);
    const pool = [];
    for (const t of topics) (Q.guide[t] || []).forEach(q => pool.push({ t, q }));
    const rounds = shuffle(pool).slice(0, 10).map(({ t, q }) => ({
      prompt: `<p class="game-case"><span class="fc-kind gd">Guide</span> ${esc(F.gtopics[t])}</p><p class="game-q">${esc(q.q)}</p>`,
      options: q.o.map((o, i) => ({ html: esc(o), ok: i === q.a })),
      after: `<p class="muted-line">${esc(q.e)}</p><a class="link-arrow" href="#/guide/${esc(t)}" target="_blank">Read the Guide topic →</a>`,
    }));
    mcGame('guide', 'Guide Quiz', rounds, gIntro('Questions drawn from the Guide, with its explanation after each answer. Topics from'));
  }
  function renderGameHub() {
    app.innerHTML = `<div class="fade-in">${quizHead('games', 'Games for learning the essential cases and the Guide. The case games draw only on the essential-case decks, not the term-by-term decks.')}
      <section class="section" style="padding-top:24px"><div class="game-grid">${GAME_LIST.map(([id, name, desc]) => `<a class="game-card" href="#/quiz/games/${id}"><b>${esc(name)}</b><span>${esc(desc)}</span><em>${gameBest(id) ? `Best: ${gameBest(id)}` : 'Play →'}</em></a>`).join('')}</div></section></div>`;
  }
  // a game of N multiple-choice rounds: round(i) returns {prompt html, options [{html, ok}], after html}
  function mcGame(id, title, rounds, intro) {
    let i = 0, score = 0, streak = 0;
    const draw = () => {
      if (i >= rounds.length) {
        const best = gameBest(id, score);
        app.innerHTML = `<div class="fade-in">${quizHead('games', title)}<div class="qm-study"><div class="qm-done"><h2>${score} / ${rounds.length}</h2><p>${score === best ? 'A new best score.' : `Your best is ${best}.`}</p>
          <div class="actions" style="justify-content:center"><a class="btn btn-primary" href="#/quiz/games/${id}" data-replay>Play again</a><a class="btn btn-ghost" href="#/quiz/games">All games</a></div></div></div></div>`;
        app.querySelector('[data-replay]').addEventListener('click', e => { e.preventDefault(); route(); });
        return;
      }
      const r = rounds[i];
      const opts = shuffle(r.options);
      app.innerHTML = `<div class="fade-in">${quizHead('games', intro)}<div class="qm-study">
        <div class="qm-bar"><a href="#/quiz/games" class="link-arrow">← Games</a><span class="game-score">Round ${i + 1} of ${rounds.length} · Score ${score}${streak > 1 ? ` · Streak ${streak}` : ''}</span></div>
        <div class="qm-card"><div class="qm-card-top"><span>${esc(title)}</span></div><div class="game-prompt">${r.prompt}</div>
          <div class="game-opts">${opts.map((o, k) => `<button class="game-opt" data-k="${k}">${o.html}</button>`).join('')}</div>
          <div class="game-after" hidden>${r.after || ''}<button class="btn btn-primary game-next">${i + 1 < rounds.length ? 'Next' : 'See score'}</button></div></div></div></div>`;
      app.querySelectorAll('.game-opt').forEach(b => b.addEventListener('click', () => {
        if (app.querySelector('.game-opt.done')) return;
        const o = opts[+b.dataset.k];
        app.querySelectorAll('.game-opt').forEach((x, k) => { x.classList.add('done'); if (opts[k].ok) x.classList.add('right'); });
        if (o.ok) { score++; streak++; } else { b.classList.add('wrong'); streak = 0; }
        app.querySelector('.game-after').hidden = false;
      }));
      app.querySelector('.game-next').addEventListener('click', () => { i++; draw(); window.scrollTo(0, 0); });
    };
    draw();
  }
  const caseLabel = id => { const c = caseById.get(id); return c ? `<i>${esc(c.n.replace(/\s*\(\d\)$/, ''))}</i> (${c.y})` : ''; };
  const caseLink = id => `<a class="link-arrow" href="#/case/${esc(id)}" target="_blank">Read about ${caseLabel(id)} →</a>`;
  function gameRuling(F, GM) {
    const rounds = shuffle(gPool(GM.ruling, r => r.c, 4)).slice(0, 10).map(r => ({
      prompt: `<p class="game-case">${caseLabel(r.c)}</p><p class="game-q"><b>The question:</b> ${esc(r.q)}</p><p class="muted-line">What did the Court decide?</p>`,
      options: [{ html: esc(r.a), ok: true }, ...r.d.map(d => ({ html: esc(d), ok: false }))],
      after: caseLink(r.c),
    }));
    mcGame('ruling', 'Choose the Ruling', rounds, gIntro('Read the question the Court faced and choose its actual ruling. Cases from'));
  }
  function gameOverruled(F, GM) {
    const newer = [...new Set(GM.overruled.map(o => o.new))];
    const rounds = shuffle(GM.overruled).slice(0, 10).map(o => {
      const old = caseById.get(o.old), nw = caseById.get(o.new);
      const decoys = shuffle(newer.filter(x => x !== o.new && (caseById.get(x).y || 0) > (old.y || 0))).slice(0, 3);
      while (decoys.length < 3) { const x = shuffle(Object.keys(F.cases)).find(id => id !== o.new && !decoys.includes(id) && (caseById.get(id) || {}).y > old.y); if (!x) break; decoys.push(x); }
      return {
        prompt: `<p class="game-case">${caseLabel(o.old)}</p><p class="game-q">${(h => /^The Court\b/.test(h) ? esc(h) : `<b>Held:</b> ${esc(h)}`)(o.h || caseHolding(old))}</p><p class="muted-line">Which later case overruled it?</p>`,
        options: [{ html: caseLabel(o.new), ok: true }, ...decoys.map(d => ({ html: caseLabel(d), ok: false }))],
        after: `<p>${caseLabel(o.new)} overruled ${caseLabel(o.old)}.</p>${caseLink(o.new)}${o.src ? `<p class="attrib">Holding of ${caseLabel(o.old)} from <a href="${esc(o.src)}" target="_blank" rel="noopener">Wikipedia</a> (CC BY-SA 4.0).</p>` : ''}`,
      };
    });
    mcGame('overruled', 'Overruled', rounds, 'Name the case that overruled the precedent.');
  }
  function gameAuthor(F, GM, V) {
    const pool = Object.keys(F.cases).filter(id => V.c[id] && V.c[id][2].some(([, f]) => f === 1));
    const rounds = shuffle(pool).slice(0, 10).map(id => {
      const r = V.c[id];
      const author = r[2].find(([, f]) => f === 1)[0];
      const others = shuffle([...r[2], ...r[3]].map(([j]) => j).filter(j => j !== author)).slice(0, 3);
      return {
        prompt: `<p class="game-case">${caseLabel(id)}</p><p class="game-q">${esc(caseHolding(caseById.get(id)))}</p><p class="muted-line">Who wrote the opinion of the Court?</p>`,
        options: [{ html: esc(V.j[author][0]), ok: true }, ...others.map(j => ({ html: esc(V.j[j][0]), ok: false }))],
        after: `<p>${esc(V.j[author][0])} wrote for the Court, ${r[0]}–${r[1]}.</p>${caseLink(id)}`,
      };
    });
    mcGame('author', 'Who Wrote It?', rounds, 'Choose the justice who wrote the opinion of the Court.');
  }
  function gameMatch(F) {
    const which = gPool(F.cards.filter(c => c.k === 'which' && !c.g), c => c.c, 5);
    let board = 0, misses = 0, total = 0;
    const draw = () => {
      if (board >= 3) {
        const score = Math.max(0, 15 - misses), best = gameBest('match', score);
        app.innerHTML = `<div class="fade-in">${quizHead('games', 'Match-up')}<div class="qm-study"><div class="qm-done"><h2>${total} matched, ${misses} miss${misses === 1 ? '' : 'es'}</h2><p>Score ${score} of 15. ${score === best ? 'A new best.' : `Your best is ${best}.`}</p>
          <div class="actions" style="justify-content:center"><a class="btn btn-primary" href="#" data-replay>Play again</a><a class="btn btn-ghost" href="#/quiz/games">All games</a></div></div></div></div>`;
        app.querySelector('[data-replay]').addEventListener('click', e => { e.preventDefault(); route(); });
        return;
      }
      const picks = shuffle(which).filter((c, i, a) => a.findIndex(x => x.c === c.c) === i).slice(0, 5);
      const names = shuffle(picks), descs = shuffle(picks);
      app.innerHTML = `<div class="fade-in">${quizHead('games', gIntro('Pair each case with what it decided. Cases from'))}<div class="qm-study wide">
        <div class="qm-bar"><a href="#/quiz/games" class="link-arrow">← Games</a><span class="game-score">Board ${board + 1} of 3 · Misses ${misses}</span></div>
        <div class="match-board"><div class="match-col">${names.map(c => `<button class="match-item" data-c="${esc(c.c)}">${caseLabel(c.c)}</button>`).join('')}</div>
        <div class="match-col">${descs.map(c => `<button class="match-item desc" data-c="${esc(c.c)}">${esc(plainText(c.f).replace(/^Which case\?\s*/, ''))}</button>`).join('')}</div></div></div></div>`;
      let sel = null, left = 5;
      app.querySelectorAll('.match-item').forEach(b => b.addEventListener('click', () => {
        if (b.classList.contains('matched')) return;
        if (!sel || sel.classList.contains('desc') === b.classList.contains('desc')) { app.querySelectorAll('.match-item.sel').forEach(x => x.classList.remove('sel')); sel = b; b.classList.add('sel'); return; }
        if (sel.dataset.c === b.dataset.c) { sel.classList.add('matched'); b.classList.add('matched'); sel.classList.remove('sel'); total++; left--; if (!left) setTimeout(() => { board++; draw(); }, 600); }
        else { misses++; b.classList.add('wrong'); sel.classList.add('wrong'); const a = sel; setTimeout(() => { a.classList.remove('wrong', 'sel'); b.classList.remove('wrong'); }, 500); app.querySelector('.game-score').textContent = `Board ${board + 1} of 3 · Misses ${misses}`; }
        sel = null;
      }));
    };
    draw();
  }
  function gameTimeline(F) {
    const ids = gPool(Object.keys(F.cases).filter(id => caseById.get(id) && caseById.get(id).y), id => id, 8);
    let round = 0, score = 0;
    const draw = () => {
      if (round >= 5) {
        const best = gameBest('timeline', score);
        app.innerHTML = `<div class="fade-in">${quizHead('games', 'Timeline')}<div class="qm-study"><div class="qm-done"><h2>${score} / 5</h2><p>${score === best ? 'A new best.' : `Your best is ${best}.`}</p><div class="actions" style="justify-content:center"><a class="btn btn-primary" href="#" data-replay>Play again</a><a class="btn btn-ghost" href="#/quiz/games">All games</a></div></div></div></div>`;
        app.querySelector('[data-replay]').addEventListener('click', e => { e.preventDefault(); route(); });
        return;
      }
      let four;
      let tries = 0;
      do { four = shuffle(ids).slice(0, 4); } while (new Set(four.map(id => caseById.get(id).y)).size < 4 && ++tries < 200);
      const order = four.slice().sort((a, b) => caseById.get(a).y - caseById.get(b).y);
      const picked = [];
      app.innerHTML = `<div class="fade-in">${quizHead('games', 'Select the cases from earliest to latest.')}<div class="qm-study">
        <div class="qm-bar"><a href="#/quiz/games" class="link-arrow">← Games</a><span class="game-score">Round ${round + 1} of 5 · Score ${score}</span></div>
        <div class="qm-card"><div class="game-opts">${four.map(id => `<button class="game-opt" data-c="${esc(id)}"><span class="tl-n"></span>${esc(caseById.get(id).n.replace(/\s*\(\d\)$/, ''))}</button>`).join('')}</div>
        <div class="game-after" hidden><p class="tl-answer"></p><button class="btn btn-primary game-next">Next</button></div></div></div></div>`;
      app.querySelectorAll('.game-opt').forEach(b => b.addEventListener('click', () => {
        if (picked.includes(b.dataset.c) || picked.length === 4) return;
        picked.push(b.dataset.c); b.querySelector('.tl-n').textContent = picked.length; b.classList.add('sel');
        if (picked.length === 4) {
          const ok = picked.every((id, k) => id === order[k]);
          if (ok) score++;
          app.querySelectorAll('.game-opt').forEach(x => { x.classList.add('done'); x.classList.add(order.indexOf(x.dataset.c) === picked.indexOf(x.dataset.c) ? 'right' : 'wrong'); });
          app.querySelector('.tl-answer').innerHTML = (ok ? 'Correct. ' : 'The order: ') + order.map(id => `${esc(caseById.get(id).n.replace(/\s*\(\d\)$/, ''))} (${caseById.get(id).y})`).join(' → ');
          app.querySelector('.game-after').hidden = false;
        }
      }));
      app.querySelector('.game-next').addEventListener('click', () => { round++; draw(); });
    };
    draw();
  }
  function gameDocket(F, GM, V, K) {
    const pool = K.cases.filter(e => e.q && e.n);
    if (pool.length < 4) { app.innerHTML = `<div class="fade-in">${quizHead('games', 'Current Events')}<div class="qm-study"><p>Not enough cases on the current docket yet.</p></div></div>`; return; }
    let round = 0, score = 0;
    const N = Math.min(8, pool.length);
    const order = shuffle(pool).slice(0, N);
    const maskName = (txt, n) => n.split(/\s+v\.\s+/).flatMap(p => p.match(/[A-Z][a-z][\w'-]{3,}/g) || []).filter(w => !/^(United|States|County|Department|Commission|Board|Corporation|Company)$/.test(w)).reduce((t, w) => t.replace(new RegExp('\\b' + w + '\\b', 'g'), '———'), txt);
    const draw = () => {
      if (round >= N) {
        const best = gameBest('docket', score);
        app.innerHTML = `<div class="fade-in">${quizHead('games', 'Current Events')}<div class="qm-study"><div class="qm-done"><h2>${score} points</h2><p>out of ${N * 3} possible. ${score === best ? 'A new best.' : `Your best is ${best}.`}</p><div class="actions" style="justify-content:center"><a class="btn btn-primary" href="#" data-replay>Play again</a><a class="btn btn-ghost" href="#/docket">See the docket</a></div></div></div></div>`;
        app.querySelector('[data-replay]').addEventListener('click', e => { e.preventDefault(); route(); });
        return;
      }
      const e = order[round];
      const opts = shuffle([e, ...shuffle(pool.filter(x => x !== e)).slice(0, 3)]);
      const initials = e.n.split(/\s+v\.\s+/).map(p => p.replace(/^(The|In re)\s+/, '').split(/\s+/)[0]).map(w => w[0] + '_'.repeat(Math.max(2, Math.min(8, w.length - 1)))).join(' v. ');
      const amici = (e.amici || []).length;
      const clues = [
        `The question: ${esc(maskName(e.q, e.n))}`,
        `Cert granted ${e.granted ? fmtDate(e.granted) : 'this Term'}${e.argued ? `; argued ${fmtDate(e.argued)}` : e.sched ? `; argument set for ${fmtDate(e.sched)}` : '; not yet argued'}. ${amici ? `${amici} amicus brief${amici === 1 ? '' : 's'} filed so far.` : 'No amicus briefs filed yet.'}`,
        `The parties: ${esc(initials)}`,
      ];
      let shown = 1, done = false;
      const paint = () => {
        app.innerHTML = `<div class="fade-in">${quizHead('games', 'Identify the pending case from the clues. A correct guess after one clue earns 3 points, after two 2, after three 1.')}<div class="qm-study">
          <div class="qm-bar"><a href="#/quiz/games" class="link-arrow">← Games</a><span class="game-score">Case ${round + 1} of ${N} · ${score} points</span></div>
          <div class="qm-card"><div class="qm-card-top"><span>Current Events · this Term’s docket</span></div>
            <ol class="dd-clues">${clues.slice(0, shown).map(c => `<li>${c}</li>`).join('')}</ol>
            ${!done && shown < 3 ? '<button class="btn btn-ghost btn-sm dd-more">Reveal another clue</button>' : ''}
            <div class="game-opts">${opts.map((o, k) => `<button class="game-opt ${done ? 'done' : ''} ${done && o === e ? 'right' : ''}" data-k="${k}">${esc(o.n)}</button>`).join('')}</div>
            <div class="game-after" ${done ? '' : 'hidden'}><a class="link-arrow" href="#/case/${esc(e.id)}" target="_blank">Open the case page →</a><button class="btn btn-primary game-next">Next</button></div></div></div></div>`;
        const more = app.querySelector('.dd-more'); if (more) more.addEventListener('click', () => { shown++; paint(); });
        app.querySelectorAll('.game-opt').forEach(b => b.addEventListener('click', () => {
          if (done) return; done = true;
          if (opts[+b.dataset.k] === e) score += 4 - shown; else b.classList.add('wrong');
          const wrong = b.classList.contains('wrong'); paint(); if (wrong) app.querySelectorAll('.game-opt')[+b.dataset.k].classList.add('wrong');
        }));
        const nx = app.querySelector('.game-next'); if (nx) nx.addEventListener('click', () => { round++; draw(); });
      };
      paint();
    };
    draw();
  }

  function renderQuizDecks(F) {
    const s = fcLoad(), p = fcProfiles();
    const now = Date.now();
    const rows = ['all', ...F.decks.filter(d => !d.hide).map(d => d.id)].map(id => {
      let nw = 0, learn = 0, young = 0, mature = 0;
      for (const c of fcDeckCards(F, id)) { const st = s.cards[c.id]; if (!st || st.q === 'new') nw++; else if (st.q !== 'review') learn++; else if (st.ivl >= 21) mature++; else young++; }
      const c = fcCounts(F, s, id, now);
      return `<tr><td><a class="qm-row-deck" href="#/quiz/study/${id}">${deckIconHtml(id)}<span>${esc(deckTitle(F, id))}</span></a></td><td>${fmt(nw)}</td><td>${fmt(learn)}</td><td>${fmt(young)}</td><td>${fmt(mature)}</td><td><b>${c.nw + c.learn + c.due}</b></td><td><a class="btn btn-ghost btn-sm" href="#/quiz/study/${id}">Study</a></td></tr>`;
    }).join('');
    app.innerHTML = `<div class="fade-in">${quizHead('decks', 'Choose a deck, set your daily limits, and manage study profiles.')}
      <section class="section" style="padding-top:24px">
        <div class="qm-settings">
          <div class="panel"><h4>Daily limits (${esc(p.current)})</h4>
            <label class="qm-field"><span>New cards per day</span><input class="input" type="number" min="0" max="500" id="fc-new" value="${s.settings.newPerDay}"></label>
            <label class="qm-field"><span>Maximum reviews per day</span><input class="input" type="number" min="0" max="5000" id="fc-rev" value="${s.settings.reviewsPerDay}"></label>
            <p class="muted-line" style="font-size:13px">Today: ${s.day.newDone} new and ${s.day.revDone} reviews done. Again repeats a card in about 1 minute, and Good on a new card twice graduates it to a 1-day interval. Each correct review then multiplies the interval by the card's ease (about 2.5×).</p>
          </div>
          <div class="panel"><h4>Profiles</h4>
            <p class="muted-line" style="font-size:13px;margin-top:-4px">Progress is stored in this browser. Each person can keep a separate profile, and export moves progress to another device.</p>
            <div class="qm-profiles">${p.list.map(n => `<button class="chip ${n === p.current ? 'on' : ''}" data-profile="${esc(n)}">${esc(n)}</button>`).join('')}</div>
            <div class="qm-profile-actions">
              <button class="btn btn-ghost btn-sm" id="fc-add">New profile</button>
              <button class="btn btn-ghost btn-sm" id="fc-export">Export progress</button>
              <label class="btn btn-ghost btn-sm" style="cursor:pointer">Import progress<input type="file" id="fc-import" accept="application/json" hidden></label>
              <button class="btn btn-ghost btn-sm" id="fc-reset">Reset this profile</button>
              ${p.list.length > 1 ? '<button class="btn btn-ghost btn-sm" id="fc-del">Delete this profile</button>' : ''}
            </div>
          </div>
        </div>
        <div class="section-head" style="margin-top:30px"><div><h2 style="font-size:26px">Decks</h2><p>Card counts by stage: new (never seen), learning (in short steps), young (interval under 21 days) and mature (21 days or more).</p></div></div>
        <div class="qm-table-wrap"><table class="qm-table"><thead><tr><th>Deck</th><th>New</th><th>Learning</th><th>Young</th><th>Mature</th><th>Today</th><th><span class="vh">Actions</span></th></tr></thead><tbody>${rows}</tbody></table></div>
      </section></div>`;
    const saveLimits = () => { const s2 = fcLoad(); s2.settings.newPerDay = Math.max(0, +document.getElementById('fc-new').value || 0); s2.settings.reviewsPerDay = Math.max(0, +document.getElementById('fc-rev').value || 0); fcSave(s2); toast('Daily limits saved'); };
    document.getElementById('fc-new').addEventListener('change', saveLimits);
    document.getElementById('fc-rev').addEventListener('change', saveLimits);
    app.querySelectorAll('[data-profile]').forEach(b => b.addEventListener('click', () => { const pp = fcProfiles(); pp.current = b.dataset.profile; fcSaveProfiles(pp); renderQuizDecks(F); toast('Switched to ' + pp.current); }));
    document.getElementById('fc-add').addEventListener('click', () => {
      const name = (prompt('Name for the new profile:') || '').trim().slice(0, 40);
      if (!name) return; const pp = fcProfiles();
      if (!pp.list.includes(name)) pp.list.push(name);
      pp.current = name; fcSaveProfiles(pp); renderQuizDecks(F); toast('Created profile ' + name);
    });
    document.getElementById('fc-export').addEventListener('click', () => {
      const raw = localStorage.getItem('cl-fc:' + fcProfiles().current) || '{}';
      const blob = new Blob([JSON.stringify({ app: 'lex-constitutio-flashcards', profile: fcProfiles().current, exported: new Date().toISOString(), data: JSON.parse(raw) })], { type: 'application/json' });
      const u = URL.createObjectURL(blob); const l = document.createElement('a'); l.href = u; l.download = `flashcards-${fcProfiles().current.replace(/\W+/g, '-')}.json`; l.click(); URL.revokeObjectURL(u);
    });
    document.getElementById('fc-import').addEventListener('change', e => {
      const f = e.target.files[0]; if (!f) return;
      f.text().then(t => {
        const j = JSON.parse(t);
        if (j.app !== 'lex-constitutio-flashcards' || !j.data) throw new Error('not a flashcard export');
        const pp = fcProfiles(); const name = j.profile || 'Imported';
        if (!pp.list.includes(name)) pp.list.push(name);
        if (!confirm(`Import progress into profile "${name}"? Its current progress will be replaced.`)) return;
        localStorage.setItem('cl-fc:' + name, JSON.stringify(j.data)); pp.current = name; fcSaveProfiles(pp); renderQuizDecks(F); toast('Progress imported');
      }).catch(err => toast('Import failed: ' + err.message));
    });
    document.getElementById('fc-reset').addEventListener('click', () => {
      if (!confirm(`Reset all flashcard progress for "${fcProfiles().current}"? This cannot be undone.`)) return;
      localStorage.removeItem('cl-fc:' + fcProfiles().current); renderQuizDecks(F); toast('Progress reset');
    });
    document.getElementById('fc-del')?.addEventListener('click', () => {
      const pp = fcProfiles(); const name = pp.current;
      if (!confirm(`Delete the profile "${name}" and its progress?`)) return;
      localStorage.removeItem('cl-fc:' + name); pp.list = pp.list.filter(x => x !== name); pp.current = pp.list[0]; fcSaveProfiles(pp); renderQuizDecks(F);
    });
  }
  // Single-series bar chart (SVG) with a hover tooltip on every bar.
  function barChart(items, { h = 170, fmtTip, labelEvery = 1, horizontal = false, valueFmt = v => fmt(v), max } = {}) {
    if (horizontal) {
      const mx = max || Math.max(1, ...items.map(i => i.v));
      return `<div class="hbars">${items.map(i => `<div class="hbar" data-tip="${esc(fmtTip ? fmtTip(i) : i.label + ': ' + valueFmt(i.v))}">
        <span class="hbar-l">${i.icon || ''}${esc(i.label)}</span><span class="hbar-track"><i style="width:${!i.v ? 0 : Math.max(1.5, 100 * i.v / mx)}%"></i></span><span class="hbar-v">${i.v == null ? '—' : valueFmt(i.v)}</span></div>`).join('')}</div>`;
    }
    const W = 640, padL = 34, padB = 22, padT = 8, n = items.length, mx = max || Math.max(1, ...items.map(i => i.v));
    const step = (W - padL) / n, bw = Math.max(3, Math.min(22, step * 0.62));
    const nice = Math.ceil(mx / 4) * 4 || 4;
    const y = v => padT + (h - padT - padB) * (1 - v / nice);
    const grid = [0, nice / 2, nice].map(v => `<line x1="${padL}" x2="${W}" y1="${y(v)}" y2="${y(v)}" class="cg"/><text x="${padL - 6}" y="${y(v) + 4}" class="ct" text-anchor="end">${fmt(v)}</text>`).join('');
    const bars = items.map((i, k) => {
      const x = padL + k * step + (step - bw) / 2, top = y(i.v), base = y(0), hh = Math.max(0, base - top);
      const r = Math.min(4, bw / 2, hh);
      const path = hh > 0 ? `M${x},${base} V${top + r} Q${x},${top} ${x + r},${top} H${x + bw - r} Q${x + bw},${top} ${x + bw},${top + r} V${base} Z` : '';
      return `<g class="cb" data-tip="${esc(fmtTip ? fmtTip(i) : i.label + ': ' + valueFmt(i.v))}"><rect x="${padL + k * step}" y="${padT}" width="${step}" height="${h - padT - padB}" fill="transparent"/>${path ? `<path d="${path}"/>` : ''}${k % labelEvery === 0 ? `<text x="${x + bw / 2}" y="${h - 6}" class="ct" text-anchor="middle">${esc(i.short || i.label)}</text>` : ''}</g>`;
    }).join('');
    return `<svg class="chart" viewBox="0 0 ${W} ${h}" role="img">${grid}${bars}</svg>`;
  }
  function mountTips(root) {
    let tip = document.getElementById('chart-tip');
    if (!tip) { tip = document.createElement('div'); tip.id = 'chart-tip'; tip.className = 'chart-tip'; document.body.appendChild(tip); }
    root.querySelectorAll('[data-tip]').forEach(el => {
      el.addEventListener('mousemove', e => { tip.textContent = el.dataset.tip; tip.style.opacity = 1; const tw = tip.offsetWidth, th = tip.offsetHeight;
        tip.style.left = (e.clientX + 14 + tw > innerWidth - 4 ? Math.max(4, e.clientX - 14 - tw) : e.clientX + 14) + 'px';
        tip.style.top = (e.clientY - 10 + th > innerHeight - 4 ? Math.max(4, e.clientY - th - 14) : e.clientY - 10) + 'px'; el.classList.add('hover'); });
      el.addEventListener('mouseleave', () => { tip.style.opacity = 0; el.classList.remove('hover'); });
    });
  }
  function renderQuizStats(F) {
    const s = fcLoad();
    const cardById = new Map(F.cards.map(c => [c.id, c]));
    const now = Date.now(), today = dayKey();
    const byDay = {};
    for (const [t, id, r] of s.log) { const k = dayKey(t); const d = byDay[k] || (byDay[k] = { n: 0, ok: 0, secs: 0 }); d.n++; if (r > 1) d.ok++; }
    for (const e of s.log) { const d = byDay[dayKey(e[0])]; if (d) d.secs += Math.min(e[4] || 0, 120); }
    const days = []; for (let i = 29; i >= 0; i--) { const t = now - i * FC.DAY; days.push({ k: dayKey(t), d: new Date(t) }); }
    const series = days.map(({ k, d }) => ({ label: d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }), short: String(d.getDate()), v: (byDay[k] || {}).n || 0, ok: (byDay[k] || {}).ok || 0 }));
    let streak = 0; for (let i = 0; ; i++) { const k = dayKey(now - i * FC.DAY); if (byDay[k]) streak++; else if (i === 0) continue; else break; }
    const t = byDay[today] || { n: 0, ok: 0, secs: 0 };
    const total = s.log.length, totalOk = s.log.filter(e => e[2] > 1).length;
    // retention on review cards (excludes first sightings and learning steps)
    const revLog = s.log.filter(e => e[3] === 2), revOk = revLog.filter(e => e[2] > 1).length;
    const deckStats = F.decks.map(d => {
      let n = 0, ok = 0; for (const e of s.log) { const c = cardById.get(e[1]); if (c && c.d.includes(d.id)) { n++; if (e[2] > 1) ok++; } }
      let seen = 0; for (const c of fcDeckCards(F, d.id)) if (s.cards[c.id] && s.cards[c.id].q !== 'new') seen++;
      return { id: d.id, label: d.title, icon: guideIcon(d.id), v: n ? Math.round(100 * ok / n) : null, n, seen, cards: d.cards };
    });
    const forecast = []; for (let i = 0; i < 14; i++) { const a = startOfDay(now) + i * FC.DAY, b = a + FC.DAY; const dd = new Date(a); let n = 0; for (const st of Object.values(s.cards)) if (st.q === 'review' && (i === 0 ? st.due < b : st.due >= a && st.due < b)) n++; forecast.push({ label: i === 0 ? 'Today' : dd.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }), short: i === 0 ? 'Today' : dd.toLocaleDateString('en-US', { weekday: 'narrow' }), v: n }); }
    const hardest = Object.entries(s.cards).filter(([, st]) => st.lapses).sort((a, b) => b[1].lapses - a[1].lapses || a[1].ease - b[1].ease).slice(0, 8).map(([id, st]) => ({ c: cardById.get(id), st })).filter(x => x.c);
    const ratings = [0, 0, 0, 0]; for (const e of s.log) ratings[e[2] - 1]++;
    const seenCases = new Set(Object.keys(s.cards).map(id => id.split('|')[0]));
    const pct = (a, b) => b ? Math.round(100 * a / b) + '%' : '—';
    app.innerHTML = `<div class="fade-in">${quizHead('stats', `Your progress as <b>${esc(s.profile)}</b>, kept in this browser.`)}
      <section class="section" style="padding-top:24px">
        ${!total ? `<div class="empty" style="margin-bottom:24px"><h3>No reviews yet</h3><p>Study a deck and your stats will appear here.</p><p style="margin-top:14px"><a class="btn btn-primary" href="#/quiz">Start studying</a></p></div>` : ''}
        <div class="qm-tiles">
          <div class="qm-tile"><span>Cards today</span><b>${fmt(t.n)}</b><em>${t.n ? pct(t.ok, t.n) + ' correct' : 'none yet'}</em></div>
          <div class="qm-tile"><span>Study streak</span><b>${streak}</b><em>day${streak === 1 ? '' : 's'} in a row</em></div>
          <div class="qm-tile"><span>Retention</span><b>${pct(revOk, revLog.length)}</b><em>on review cards</em></div>
          <div class="qm-tile"><span>Cases started</span><b>${fmt(seenCases.size)}</b><em>of ${fmt(Object.keys(F.cases).length)}</em></div>
          <div class="qm-tile"><span>All reviews</span><b>${fmt(total)}</b><em>${pct(totalOk, total)} correct</em></div>
        </div>
        <div class="qm-charts">
          <div class="panel qm-chart"><h4>Cards reviewed per day · last 30 days</h4>${barChart(series, { labelEvery: 5, fmtTip: i => `${i.label}: ${i.v} card${i.v === 1 ? '' : 's'}${i.v ? `, ${Math.round(100 * i.ok / i.v)}% correct` : ''}` })}</div>
          <div class="panel qm-chart"><h4>Review forecast · next 14 days</h4>${barChart(forecast, { labelEvery: 1, fmtTip: i => `${i.label}: ${i.v} review${i.v === 1 ? '' : 's'} due` })}</div>
        </div>
        <div class="qm-charts">
          <div class="panel"><h4>Accuracy by topic</h4><p class="muted-line" style="font-size:12.5px;margin:-6px 0 10px">Share of answers rated Hard, Good or Easy. Hover a bar for counts.</p>
            ${barChart(deckStats.filter(d => d.n).sort((a, b) => a.v - b.v).concat(deckStats.filter(d => !d.n)), { horizontal: true, max: 100, valueFmt: v => v + '%', fmtTip: i => i.n ? `${i.label}: ${i.v}% correct over ${i.n} answers · ${i.seen}/${i.cards} cards started` : `${i.label}: not studied yet` })}</div>
          <div>
            <div class="panel"><h4>How you rated cards</h4>${barChart(['Again', 'Hard', 'Good', 'Easy'].map((l, k) => ({ label: l, v: ratings[k] })), { horizontal: true, fmtTip: i => `${i.label}: ${i.v} (${pct(i.v, total)})` })}</div>
            <div class="panel"><h4>Cards to work on</h4>${hardest.length ? `<ul class="mini-list">${hardest.map(x => { const info = F.cases[x.c.c] || {}; return `<li><a class="t" href="#/case/${esc(x.c.c)}">${esc(info.n || x.c.c)}</a><div class="m">Forgotten ${x.st.lapses}× · next review ${x.st.due > now ? 'in ' + fcIvlLabel(x.st) : 'now'}</div></li>`; }).join('')}</ul>` : '<p class="muted-line" style="font-size:13px">Cards you forget will be listed here.</p>'}</div>
          </div>
        </div>
      </section></div>`;
    mountTips(app);
  }

  /* An address that leads nowhere: the case its citation names, pages with a similar name, and a search for its words. */
  function viewNotFound() {
    const tk = routeToken, tidy = x => x.replace(/[^\p{L}\p{N}.§&' ]+/gu, ' ').replace(/\s+/g, ' ').trim();
    let path = window.lcRoute().replace(/^#\/?/, '').split('?')[0];
    try { path = decodeURIComponent(path); } catch (e) { /* keep it as typed */ }
    const seg = path.split('/').map(tidy).filter(Boolean), q = seg.slice(seg.length > 1 ? 1 : 0).join(' ');
    const words = seg.join(' ').toLowerCase().split(' ').filter(w => w.length > 2), near = [];
    for (const w of words) for (const x of window.LexMenu ? LexMenu.find(w.replace(/s$/, '')) : []) { const r = near.find(n => n[0] === x.page); if (r) r[1]++; else near.push([x.page, 1]); }
    near.sort((a, b) => b[1] - a[1]);
    app.innerHTML = `<div class="prose fade-in"><h1>Not found</h1><p>Nothing here has the address <b>${esc(path.slice(0, 80))}</b>.</p>
      <div id="nf-case"></div>
      ${q ? `<p><a class="btn btn-primary" href="${esc(hashFor('search', { q }))}">Search for “${esc(q.slice(0, 60))}”</a></p>` : ''}
      ${near.length ? `<h2>Similar pages</h2><ul>${near.slice(0, 5).map(([p]) => `<li><a href="${esc(p[1])}">${esc(p[2])}</a>: ${esc(p[3])}</li>`).join('')}</ul>` : ''}
      <p><a href="#/pages">All pages</a> · <a href="#/">Home</a></p></div>`;
    const m = /(\d{1,3})[^\d]{0,3}u\.?[^\d]?s\.?[^\d]{0,3}(\d{1,4})\b/i.exec(path);
    if (m) caseNames().then(S => {
      const cit = `${+m[1]} U.S. ${+m[2]}`, hits = S.cases.filter(c => c.cit === cit || c.citUS === cit).slice(0, 3), el = document.getElementById('nf-case');
      if (tk === routeToken && el && hits.length) el.innerHTML = `<p>${cit} is ${hits.map(c => `<a href="#/case/${esc(c.id)}">${esc(c.n)}</a>${c.y ? ` (${c.y})` : ''}`).join(' or ')}.</p>`;
    }).catch(() => {});
  }

  // the line under a printed page (styles-print.css): the name of the site, the address and the day
  addEventListener('beforeprint', () => { app.dataset.print = `Lex Constitutio · ${location.origin}/${window.lcRoute()} · printed ${new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}`; });

  function bindPager(fn) {
    app.querySelectorAll('.pager button[data-page]').forEach(b => b.addEventListener('click', () => { if (!b.disabled) fn(+b.dataset.page); }));
  }

  /* ------------------------------------------------------------ router */
  /* Scroll handling: filters, sorts and sub-tabs keep the reader's place; real navigation and paging go to the top. */
  let lastRoute = { path: null, params: new URLSearchParams() }, keepScrollOnce = false, forceTopOnce = false, pendingScroll = null;
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#/"]');
    if (a && a.closest('.subtabs, .seg, .chip-row, .filters, [data-keep-scroll]')) keepScrollOnce = true;
    if (a && a.closest('[data-scroll-top]')) forceTopOnce = true;
  }, true);
  function sameViewToggle(path, params) {
    if (path !== lastRoute.path) return false;
    // moving to another page of results goes to the top; a missing page number means page 1
    return (params.get('page') || '1') === (lastRoute.params.get('page') || '1');
  }
  async function route() {
    // Preserve the sitemap address on load. A hash navigation can change the
    // record without fetching a document, including via Back and Forward.
    const current = window.lcRoute();
    const raw = current.replace(/^#\/?/, '');
    let [path, qs] = raw.split('?');
    // a stray "%" in the address (#/author/50%) would make every decodeURIComponent below, and in the app-*.js views, throw
    try { decodeURIComponent(path); } catch (e) { path = path.replace(/%/g, '%25'); }
    // Legacy links sometimes encode the separator inside a case ID.
    const cleanPath = path.replace(/^(case\/[\w.-]+)%2f/i, '$1/');
    const record = /^(?:case\/[\w.-]+\/[\w.-]+|(?:article|statutes|doctrines)\/[\w.-]+)$/.test(cleanPath);
    const target = record ? '/' + cleanPath + '/' : (path ? null : '/');
    let canonical = document.querySelector('link[rel="canonical"]');
    if (!target) {
      if (canonical) canonical.remove();
    } else {
      if (!canonical) {
        canonical = document.createElement('link');
        canonical.rel = 'canonical';
        document.head.appendChild(canonical);
      }
      canonical.href = 'https://lexconstitutio.com' + target;
    }
    document.title = 'Lex Constitutio · An index of constitutional law scholarship';   // until the page sets its own, or app-research.js takes its heading
    const params = new URLSearchParams(qs || '');
    const keepScroll = !forceTopOnce && (keepScrollOnce || sameViewToggle(path, params));
    forceTopOnce = false;
    const y = window.scrollY;
    keepScrollOnce = false; lastRoute = { path, params };
    const seg = path.split('/');
    if (seg[0] === 'article' && MOVED_ARTICLES[seg[1]]) { location.replace('#/article/' + MOVED_ARTICLES[seg[1]]); return; }
    routeToken++;
    const navKey = { docket: 'scotus', emergency: 'scotus', arguments: 'scotus', petitions: 'scotus', forecasts: 'scotus', justices: 'scotus', justice: 'scotus', stats: 'scotus', overruled: 'scotus', advocates: 'scotus', advocate: 'scotus', amici: 'scotus', amicus: 'scotus', network: 'scotus', analytics: 'scotus', scholarship: 'search', debates: 'search', check: 'tools', finder: 'tools', ask: 'tools', pages: 'tools', 'state-courts': 'scotus', 'state-court': 'scotus', 'district-courts': 'scotus', 'district-court': 'scotus', rulings: 'scotus', ruling: 'scotus', 'federal-claims': 'scotus', 'military-appeals': 'scotus', 'fisa-court': 'scotus', 'trade-court': 'scotus', 'state-constitution': 'code', following: 'saved', circuits: 'scotus', circuit: 'scotus', appeals: 'scotus', splits: 'scotus', split: 'scotus', statutes: 'code', act: 'code', acts: 'code', 'state-law': 'code', 'state-laws': 'code', historic: 'corner', executive: 'corner', states: 'code', incorporation: 'corner', words: 'corner', analogues: 'corner', rights: 'quiz', data: 'tools', impact: 'search', library: 'corner', doctrine: 'quiz', doctrines: 'quiz', guide: 'quiz', 'research-guides': 'quiz', syllabi: 'quiz', 'class-syllabi': 'quiz', learn: 'quiz', case: 'scotus', article: 'search', author: 'search', topics: 'search', journals: 'search', book: 'search', books: 'search', 'working-papers': 'search', notes: 'saved', casebooks: 'saved', write: 'tools' }[seg[0] === 'library' && (seg[1] === 'court' || COURT_ORDER.includes(seg[2])) ? 'docket' : seg[0] === 'search' && params.get('type') === 'mention' ? 'finder' : seg[0]] || seg[0] || 'home';
    document.querySelectorAll('.topbar a[data-nav]').forEach(a => a.classList.toggle('active', a.dataset.nav === navKey));
    syncNavCurrent(location.hash || '#/', navKey);
    document.querySelectorAll('audio').forEach(a => a.pause());
    const top = document.getElementById('topsearch-input');
    if (navKey === 'search') top.value = params.get('q') || ''; else if (navKey !== 'search') top.value = '';
    // the site-wide search (app-search.js) has articles in its own index; only the Articles page needs the full list
    const full = (['search', 'article', 'author', 'impact'].includes(seg[0]) && !(seg[0] === 'search' && window.LexSmart?.wants(params)))
      || (seg[0] === 'saved' && !['trail', 'recent'].includes(params.get('tab')));
    // These pages show bibliographic links or selected cards without searching abstracts.
    // Doctrine pages render immediately and load article-refs.js in the background (app-doctrines.js).
    // an article page draws at once from its own small file and is drawn again in full when the article list arrives
    if (seg[0] === 'article' && !haveArticles) {
      const token = routeToken, id = decodeURIComponent(seg.slice(1).join('/'));
      articlePreview(id, token).then(done => done || ensureArticles(true).then(() => { if (token === routeToken) viewArticle(id); })).catch(() => {
        if (token !== routeToken || document.getElementById('art-preview')) return;
        app.innerHTML = '<div class="prose"><h1>Could not load articles</h1><button class="btn btn-primary" id="retry-load">Try again</button></div>';
        document.getElementById('retry-load').onclick = route;
      });
      return;
    }
    let browsing = false;
    if (full && !haveArticles && canBrowse(seg[0], params)) {
      const token = routeToken;
      if (!browse) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading articles…</p></div>';
      try { await prepareBrowse(seg, params); browsing = true; } catch (e) { browse = null; }   // the full list below still works
      if (token !== routeToken) return;
    }
    if (full && !haveArticles && !browsing) {
      const token = routeToken;
      const preview = target === location.pathname && app.querySelector('#stub');
      if (!preview) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading articles…</p></div>';
      if (!keepScroll) window.scrollTo(0, 0);
      if (seg[0] === 'search' && window.LexSmart?.wants(params)) {
        // Start the search metadata and vocabulary in parallel. LexSmart.view handles errors and retries.
        LexSmart.ensureIndex().catch(() => {});
      }
      try {
        await ensureArticles(full);
      } catch {
        if (token !== routeToken) return;
        const failure = '<div class="prose"><h1>Could not load articles</h1><button class="btn btn-primary" id="retry-load">Try again</button></div>';
        if (preview) {
          preview.querySelector('.loading, .prose')?.remove();
          preview.insertAdjacentHTML('beforeend', failure);
        } else app.innerHTML = failure;
        document.getElementById('retry-load').onclick = route;
        return;
      }
      if (token !== routeToken) return;
    }
    switch (seg[0]) {
      case '': case undefined: viewHome(); break;
      case 'topics': viewTopics(); break;
      case 'working-papers': { const tk = routeToken; loadScriptOnce('app-working-papers.js').then(() => { if (tk === routeToken) window.LexWorkingPapers.view(params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'search': if (window.LexSmart && LexSmart.wants(params)) LexSmart.view(params); else viewSearch(params); break;
      case 'article': viewArticle(decodeURIComponent(seg.slice(1).join('/'))); break;
      case 'author': viewAuthor(seg.slice(1).join('/'), params); break;
      case 'journals': viewJournals(); break;
      case 'saved': viewSaved(params); break;
      case 'casebooks': window.LexCasebooks ? LexCasebooks.view(seg, params) : viewNotFound(); break;
      case 'notes': window.LexAnnot ? LexAnnot.renderNotesPage(app) : viewNotFound(); break;
      case 'write': { const tk = routeToken; loadScriptOnce('app-writer-cite.js').then(() => loadScriptOnce('app-writer.js')).then(() => { if (tk === routeToken) window.LexWriter.view(app, seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load the article writer</h1><p>${esc(e.message)}</p></div>`; }); break; }   // article writer (app-writer.js)
      case 'following': window.LexFlags ? LexFlags.viewFollowing() : viewNotFound(); break;
      case 'finder': { const tk = routeToken; loadScriptOnce('app-finder.js').then(() => { if (tk === routeToken) window.LexFinder.view(params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'impact': viewImpact(params); break;
      case 'scotus': viewScotus(params); break;
      case 'circuits': case 'circuit': case 'splits': case 'split': {
        const tk = routeToken, compare = seg[0] === 'circuits' && seg[1] === 'compare';
        loadScriptOnce(compare ? 'app-circuit-compare.js' : 'app-circuits.js').then(() => {
          if (tk === routeToken) (compare ? window.LexCircuitCompare : window.LexCircuits).view(seg, params);
          // a split's own page gets a follow button once it is drawn (app-alerts.js)
          if (tk === routeToken && seg[0] === 'split' && seg[1]) followApi().then(F => { if (tk === routeToken && F) F.watchSplit(decodeURIComponent(seg[1])); }).catch(() => {});
        }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; });
        break;
      }
      case 'state-constitution': {   // the Illinois Constitution lives in the state code reader (#/code/ilcons); old links land on the same section there
        const m = seg[1] === 'il' && seg[2] === '1970' && /^(\d{1,2})\.(\d{1,2}(?:\.\d)?)$/.exec(seg[3] || '');
        const art = m && ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV'][+m[1]];
        // Transition Schedule sections are "SCH-<n>" in the reader (it falls back to the whole text, or the old "XIV-<n>", until rebuilt)
        const ts = seg[1] === 'il' && seg[2] === '1970' && /^ts\.([1-9]\d?)$/.exec(seg[3] || '');
        location.replace(art ? `#/code/ilcons/${art}-${m[2]}` : ts ? `#/code/ilcons/SCH-${ts[1]}` : !seg[1] || seg[1] === 'il' ? '#/code/ilcons' : '#/code/states');
        return;
      }
      case 'state-courts': case 'state-court': { const tk = routeToken; loadScriptOnce('app-state-courts.js').then(() => { if (tk === routeToken) window.LexStateCourts.view(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'district-courts': case 'district-court': { const tk = routeToken; loadScriptOnce('app-district.js').then(() => { if (tk === routeToken) window.LexDistrict.view(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'federal-claims': { const tk = routeToken; loadScriptOnce('app-agency-text.js').then(() => { if (tk === routeToken) window.LexFederalClaims(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'military-appeals': { const tk = routeToken; loadScriptOnce('app-agency-text.js').then(() => { if (tk === routeToken) window.LexMilitary(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'trade-court': { const tk = routeToken; loadScriptOnce('app-agency-text.js').then(() => { if (tk === routeToken) window.LexTrade(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'fisa-court': { const tk = routeToken; loadScriptOnce('app-agency-text.js').then(() => { if (tk === routeToken) window.LexFisa(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'docket': viewDocket(params); break;
      case 'petitions': { const tk = routeToken; loadScriptOnce('app-petitions.js').then(() => { if (tk === routeToken) window.LexPetitions.view(params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'arguments': { const tk = routeToken; loadScriptOnce('app-argument.js').then(() => { if (tk === routeToken) window.LexArgument.view(params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'advocates': case 'advocate': { const tk = routeToken; loadScriptOnce('app-advocates.js').then(() => { if (tk === routeToken) window.LexAdvocates.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'amici': case 'amicus': { const tk = routeToken; loadScriptOnce('app-amici.js').then(() => { if (tk === routeToken) window.LexAmici.view(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'emergency': { const tk = routeToken; loadScriptOnce('app-emergency.js').then(() => { if (tk === routeToken) window.LexEmergency.view(params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'appeals': { const tk = routeToken; loadScriptOnce('app-older.js').then(() => { if (tk === routeToken) return window.LexOlder.view(seg); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'rulings': case 'ruling': { const tk = routeToken; loadScriptOnce('app-rulings.js').then(() => { if (tk === routeToken) window.LexRulings.view(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'survival': { const tk = routeToken; loadScriptOnce('app-survival.js').then(() => { if (tk === routeToken) window.LexSurvival.view(params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'compare': { const tk = routeToken; loadScriptOnce('app-compare.js').then(() => { if (tk === routeToken) window.LexCompare.view(params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'forecasts': { const tk = routeToken; loadScriptOnce('app-forecasts.js').then(() => { if (tk === routeToken) window.LexForecasts.view(params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'justices': viewJustices(); break;
      case 'elements': { const tk = routeToken; loadScriptOnce('app-elements.js').then(() => { if (tk === routeToken) window.LexElements.view(seg[1]); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'spotter': { const tk = routeToken; loadScriptOnce('app-issues.js').then(() => { if (tk === routeToken) window.LexIssues.view(); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'asof': { const tk = routeToken; loadScriptOnce('app-asof.js').then(() => { if (tk === routeToken) window.LexAsOf.view(params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'authority': { const tk = routeToken; loadScriptOnce('app-authority.js').then(() => { if (tk === routeToken) window.LexAuthority.view(params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'defined': { const tk = routeToken; loadScriptOnce('app-defined.js').then(() => { if (tk === routeToken) window.LexDefined.view(params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'coverage': { const tk = routeToken; loadScriptOnce('app-coverage.js').then(() => { if (tk === routeToken) window.LexCoverage.view(); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'overruled': viewOverruled(params); break;
      case 'incorporation': window.LexResearch ? LexResearch.viewIncorp(params) : viewNotFound(); break;
      case 'rights': { const tk = routeToken; loadScriptOnce('app-rights.js').then(() => { if (tk === routeToken) window.LexRights.view(params); }).catch(() => { app.innerHTML = '<div class="prose"><h1>Couldn\'t load this section</h1><p>Please reload the page.</p></div>'; }); break; }
      case 'analogues': { const tk = routeToken; loadScriptOnce('app-analogues.js').then(() => { if (tk === routeToken) window.LexAnalogues.view(params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'words': { const tk = routeToken; loadScriptOnce('app-words.js').then(() => { if (tk === routeToken) window.LexWords.view(params); }).catch(() => { app.innerHTML = '<div class="prose"><h1>Couldn\'t load this section</h1><p>Please reload the page.</p></div>'; }); break; }
      case 'network': if (window.LexNetwork) LexNetwork.view(app, decodeURIComponent(seg.slice(1).join('/'))); else viewNotFound(); break;
      case 'debates': { const tk = routeToken; loadScriptOnce('app-debates.js').then(() => { if (tk === routeToken) window.LexDebates.view(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'scholarship': loadScriptOnce('app-scholar-map.js').then(() => LexScholarMap.view(app, params)).catch(() => viewNotFound()); break;   // scholarship map (app-scholar-map.js)
      case 'issue': viewIssue(decodeURIComponent(seg[1] || ''), params); break;
      case 'check': window.LexResearch ? LexResearch.viewCheck() : viewNotFound(); break;
      case 'ask': window.LexAsk ? LexAsk.view(params) : viewNotFound(); break;
      case 'pages': window.LexMenu ? LexMenu.viewAll(app, params) : viewNotFound(); break;
      case 'data': window.LexResearch ? LexResearch.viewData() : viewNotFound(); break;
      case 'justice': viewJustice(decodeURIComponent(seg[1] || '')); break;
      case 'statutes': viewStatutes(seg[1], params); break;
      case 'states': { const tk = routeToken; loadScriptOnce('app-states.js').then(() => { if (tk === routeToken) window.LexStates.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'historic': { const tk = routeToken; loadScriptOnce('app-historic.js').then(() => { if (tk === routeToken) window.LexHistoric.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'executive': { const tk = routeToken; loadScriptOnce('app-executive.js').then(() => { if (tk === routeToken) window.LexExecutive.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'state-law': case 'state-laws': { const tk = routeToken; loadScriptOnce('app-state-laws.js').then(() => { if (tk === routeToken) window.LexStateLaws.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }   // state session laws (app-state-laws.js)
      case 'bill': case 'bills': { const tk = routeToken; loadScriptOnce('app-failed-bills.js').then(() => { if (tk === routeToken) window.LexFailedBills.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }   // bills that did not become law (app-failed-bills.js)
      case 'act': case 'acts': { const tk = routeToken; loadScriptOnce('app-acts.js').then(() => { if (tk === routeToken) window.LexActs.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }   // acts of Congress (app-acts.js)
      case 'code': { const tk = routeToken; loadScriptOnce('app-code.js').then(() => { if (tk === routeToken) window.LexCode.view(seg, params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'analytics': { const tk = routeToken; loadScriptOnce('app-analytics.js').then(() => { if (tk === routeToken) window.LexAnalytics.view(app, params, { esc, fmt, hashFor, loadData, scotusTabs }); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'stats': { const tk = routeToken; ext().then(X => { if (tk === routeToken) X.viewStats(params); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'case': viewCase(decodeURIComponent(seg.slice(1).join('/')), params); break;
      case 'lectures': viewLectures(params); break;
      case 'books': viewBooks(params); break;
      case 'book': viewBook(decodeURIComponent(seg[1] || '')); break;
      case 'guide': seg[1] ? viewGuideTopic(seg[1]) : viewGuide(); break;
      case 'research-guides': { const tk = routeToken; loadScriptOnce('app-practice-guides.js').then(() => { if (tk === routeToken) window.LexPracticeGuides.view(seg, params); }).catch(e => { if (tk === routeToken) app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }   // practice research guides; a draft shows only with ?preview=1 (app-practice-guides.js)
      case 'learn': viewLearn(); break;
      case 'syllabi': viewSyllabi(seg[1], seg[2]); break;
      case 'class-syllabi': viewClassSyllabi(); break;
      case 'pdf': viewPdf(params); break;
      case 'doctrine': viewDoctrine(seg[1], seg[2]); break;
      case 'doctrines': { const tk = routeToken; loadScriptOnce('app-doctrines.js').then(() => { if (tk === routeToken) seg[1] ? LexDoctrines.view(decodeURIComponent(seg[1]), params) : LexDoctrines.viewIndex(); }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; }); break; }
      case 'quiz': viewQuiz(seg); break;
      case 'corner': seg[1] === 'constitution' ? viewConstitution(params) : seg[1] ? viewCornerTopic(seg[1], params) : viewCorner(); break;
      case 'library': viewLibrary(seg, params); break;
      case 'about': location.replace('#/'); return;   // About & sources page removed (owner, Dec 6); credits stay on each page
      default: viewNotFound();
    }
    pendingScroll = keepScroll ? y : null;   // applied again by withData once lazily loaded data has rendered
    if (keepScroll) {
      // re-renders replace the page; restore the position now and again once the new content has laid out
      const restore = () => window.scrollTo({ top: Math.min(y, document.documentElement.scrollHeight - innerHeight), behavior: 'instant' in window ? 'instant' : 'auto' });
      restore(); requestAnimationFrame(restore); setTimeout(restore, 120);
    } else window.scrollTo({ top: 0, behavior: 'instant' in window ? 'instant' : 'auto' });
  }

  /* ------------------------------------------------------------ PDF reader (#/pdf?u=…&t=…): a PDF link opens inside the site, side by
     side on wide screens, in the text reader's style. Hosts that allow cross-origin reads are drawn by Mozilla PDF.js (vendor/pdfjs,
     loaded only when a PDF is opened), with a text layer for selecting and searching; hosts that only allow framing are shown in the
     browser's own PDF viewer inside the pane; every other PDF link opens in a new tab as before. Hosts were checked by hand (a ranged
     GET with an Origin header): add one to a list only after checking it. */
  const PDF_CORS = /^(tile\.loc\.gov|harvardlawreview\.org|nyulawreview\.org|journals\.law\.harvard\.edu|virginialawreview\.org|stanfordlawreview\.org|review\.law\.stanford\.edu|texaslawreview\.org|lawcat\.berkeley\.edu)$/;
  const PDF_FRAME = /^(supremecourt\.gov|columbialawreview\.org|law\.georgetown\.edu|publications\.lawschool\.cornell\.edu)$/;
  const pdfHost = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } };
  // supremecourt.gov PDFs copied to the site's bucket (scripts/mirror_pdfs.py; public domain), which PDF.js can read;
  // the list is fetched when the browser is idle
  const loadMirror = () => { if (window.PDF_MIRROR || document.getElementById('pdf-mirror-js')) return; const sc = document.createElement('script'); sc.id = 'pdf-mirror-js'; sc.src = window.lcUrl(`data/pdf_mirror.js`); document.head.appendChild(sc); };
  (window.requestIdleCallback || (f => setTimeout(f, 1500)))(loadMirror);
  function mirrorOf(u) {
    const M = window.PDF_MIRROR, m = /^https?:\/\/(?:www\.)?supremecourt\.gov\/(.+\.pdf)$/i.exec(u || '');
    if (!M || !m) return null;
    if (!M._s) M._s = new Set(M.p);
    return M._s.has(m[1]) ? M.base + m[1] : null;
  }
  function pdfMode(u) {
    if (!/^https?:\/\//.test(u || '') || !/\.pdf($|[?#])/i.test(u)) return null;
    const h = pdfHost(u);
    if (mirrorOf(u)) return 'js';
    if (PDF_CORS.test(h)) return 'js';
    // phones and tablets rarely show a PDF inside a frame: those keep the new tab
    if (PDF_FRAME.test(h) && !matchMedia('(pointer: coarse)').matches) return 'frame';
    return null;
  }
  let pdfLib = null;
  const loadPdfJs = () => pdfLib || (pdfLib = import(window.lcUrl(`./vendor/pdfjs/pdf.min.js`)).then(m => {
    m.GlobalWorkerOptions.workerSrc = window.lcUrl(`vendor/pdfjs/pdf.worker.min.js`);
    return m;
  }).catch(e => { pdfLib = null; throw e; }));
  const PDF_INV = 'cl-pdf-dark';
  function viewPdf(params) {
    const u = params.get('u') || '';
    if (!u || !/^https?:\/\//.test(u)) return viewNotFound();
    if (/^supremecourt\.gov$/.test(pdfHost(u)) && !window.PDF_MIRROR) return withData([['pdf_mirror', 'PDF_MIRROR']], () => viewPdf(params));
    const t = (params.get('t') || '').trim() || 'PDF', mode = pdfMode(u), src = mirrorOf(u) || u;
    const host = pdfHost(u), orig = `<a class="btn btn-ghost btn-sm" href="${esc(u)}" target="_blank" rel="noopener" data-pdf-orig>Original <span aria-hidden="true">↗</span></a>`;
    let invPref = null; try { invPref = localStorage.getItem(PDF_INV); } catch (e) {}
    const dark = document.documentElement.getAttribute('data-theme') === 'dark';
    const inv = invPref == null ? dark : invPref === '1';
    app.innerHTML = `<div class="pdfv${inv ? ' inv' : ''}" id="pdfv">
      <div class="bk-progress"><i id="pdf-prog"></i></div>
      <div class="bk-bar pdf-bar">
        <div class="bk-home"><h1 class="pdf-t" title="${esc(t)}">${esc(t)}</h1><span>PDF · ${esc(host)}</span></div>
        <div class="bk-tools pdf-tools">
          ${mode === 'js' ? `<span class="pdf-grp pdf-pg"><button class="btn btn-ghost btn-sm" data-pg="-1" title="Previous page" aria-label="Previous page">‹</button><input id="pdf-n" type="text" inputmode="numeric" value="1" aria-label="Page number" autocomplete="off"><span id="pdf-of" class="pdf-of">/ …</span><button class="btn btn-ghost btn-sm" data-pg="1" title="Next page" aria-label="Next page">›</button></span>
          <span class="pdf-grp pdf-zoom"><button class="btn btn-ghost btn-sm" data-z="-1" title="Zoom out" aria-label="Zoom out">−</button><button class="btn btn-ghost btn-sm pdf-zl" id="pdf-fit" title="Fit to width" aria-label="Fit to width">Fit</button><button class="btn btn-ghost btn-sm" data-z="1" title="Zoom in" aria-label="Zoom in">+</button></span>
          <button class="btn btn-ghost btn-sm" id="pdf-find-btn" aria-expanded="false" aria-controls="pdf-find" title="Search in this PDF" aria-label="Search in this PDF"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/></svg></button>
          <button class="btn btn-ghost btn-sm" id="pdf-inv" aria-pressed="${inv}" title="Dark pages" aria-label="Dark pages"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor"/></svg></button>` : ''}
          ${window.LexFocus ? LexFocus.button() : ''}${orig}
        </div>
      </div>
      ${mode === 'js' ? `<form class="pdf-find" id="pdf-find" hidden role="search"><input type="search" id="pdf-q" placeholder="Search this PDF" aria-label="Search this PDF" autocomplete="off"><span id="pdf-hits" class="pdf-hits" aria-live="polite"></span><button type="button" class="btn btn-ghost btn-sm" data-f="-1" aria-label="Previous match">↑</button><button type="button" class="btn btn-ghost btn-sm" data-f="1" aria-label="Next match">↓</button><button type="button" class="btn btn-ghost btn-sm" data-f="0" aria-label="Close search">✕</button></form>
        <div class="pdf-pages" id="pdf-pages"><div class="loading" role="status"><div class="spinner"></div><p>Loading the PDF…</p></div></div>`
      : mode === 'frame' ? `<p class="pdf-note">${esc(host)} doesn’t let other sites read its PDFs, so this one is shown in your browser’s own PDF viewer. <a href="${esc(u)}" target="_blank" rel="noopener" data-pdf-orig>Open it in a new tab ↗</a></p>
        <iframe class="pdf-frame" src="${esc(u)}" title="${esc(t)}"></iframe>`
      : `<div class="pdf-pages"><div class="pdf-fail"><b>This PDF can’t be shown inside the site.</b><p>${esc(host)} doesn’t let other sites display its files.</p>${orig.replace('btn-ghost btn-sm', 'btn-primary')}</div></div>`}
    </div>`;
    const root = document.getElementById('pdfv');
    const hdr = document.querySelector('header');
    if (hdr && getComputedStyle(hdr).position === 'sticky' && hdr.offsetHeight) root.style.setProperty('--bk-top', hdr.getBoundingClientRect().height + 'px');
    if (window.LexFocus) LexFocus.attach(root.querySelector('.lf-btn'), { target: root, wide: true, doc: 'pdf:' + u, chLabel: t, title: t, cite: t, href: () => hashFor('pdf', { u, t: params.get('t') || '' }) });
    if (mode === 'frame') {
      const fr = root.querySelector('.pdf-frame'), fit = () => { fr.style.height = Math.max(420, innerHeight - fr.getBoundingClientRect().top - 8) + 'px'; };
      fit(); addEventListener('resize', fit);
      window.addEventListener('hashchange', () => removeEventListener('resize', fit), { once: true });
    }
    if (mode !== 'js') return;
    const tk = routeToken, pagesEl = document.getElementById('pdf-pages'), nIn = document.getElementById('pdf-n');
    const barH = () => (parseFloat(root.style.getPropertyValue('--bk-top')) || 0) + 3 + root.querySelector('.bk-bar').offsetHeight + (root.querySelector('#pdf-find').hidden ? 0 : root.querySelector('#pdf-find').offsetHeight);
    let lib, doc, w1 = 612, h1 = 792, scale = 1, fit = true, cur = 1, q = '', texts = null, hitPages = [], io = null;
    const avail = () => Math.max(240, pagesEl.clientWidth - (innerWidth < 640 ? 16 : 48));
    const fitScale = () => Math.min(avail() / w1, 1.8);
    const zl = document.getElementById('pdf-fit');
    const showZoom = () => { zl.textContent = fit ? 'Fit' : Math.round(scale * 100) + '%'; zl.classList.toggle('on', fit); };
    const fail = err => {
      if (tk !== routeToken) return;
      if (src !== u && !matchMedia('(pointer: coarse)').matches) {
        root.querySelectorAll('.pdf-grp, #pdf-find-btn, #pdf-inv, #pdf-find').forEach(e => e.remove());
        pagesEl.outerHTML = `<p class="pdf-note">The site’s copy of this PDF didn’t load, so the Court’s own file is shown in your browser’s PDF viewer. <a href="${esc(u)}" target="_blank" rel="noopener" data-pdf-orig>Open it in a new tab ↗</a></p><iframe class="pdf-frame" src="${esc(u)}" title="${esc(t)}"></iframe>`;
        const fr = root.querySelector('.pdf-frame'); fr.style.height = Math.max(420, innerHeight - fr.getBoundingClientRect().top - 8) + 'px';
        return;
      }
      pagesEl.innerHTML = `<div class="pdf-fail"><b>This PDF couldn’t be opened here.</b><p>${esc((err && err.message) || 'The file did not load.')}</p>${orig.replace('btn-ghost btn-sm', 'btn-primary')}</div>`;
    };
    function layout(keep) {
      const target = keep ? cur : null;
      pagesEl.querySelectorAll('.pdf-page').forEach(d => {
        const w = (d._w1 || w1) * scale, h = (d._h1 || h1) * scale;
        d.style.width = w + 'px'; d.style.height = h + 'px'; d.style.setProperty('--scale-factor', scale);
        if (d.dataset.r && +d.dataset.r !== scale) { d.dataset.r = ''; d.classList.add('stale'); }
      });
      showZoom();
      if (target) go(target, true);
      if (io) { io.disconnect(); pagesEl.querySelectorAll('.pdf-page').forEach(d => io.observe(d)); }
    }
    async function render(d) {
      if (d.dataset.r && +d.dataset.r === scale) return;
      const s = scale; d.dataset.r = String(s);
      const page = await doc.getPage(+d.dataset.n);
      if (tk !== routeToken || s !== scale) return;
      const base = page.getViewport({ scale: 1 }); d._w1 = base.width; d._h1 = base.height;
      const vp = page.getViewport({ scale: s }), dpr = Math.min(window.devicePixelRatio || 1, 2);
      d.style.width = vp.width + 'px'; d.style.height = vp.height + 'px'; d.style.setProperty('--scale-factor', s);
      const c = document.createElement('canvas');
      c.width = Math.floor(vp.width * dpr); c.height = Math.floor(vp.height * dpr); c.style.width = vp.width + 'px'; c.style.height = vp.height + 'px';
      const tl = document.createElement('div'); tl.className = 'textLayer';
      if (d._task) d._task.cancel();
      d._task = page.render({ canvasContext: c.getContext('2d'), viewport: vp, transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : null });
      try { await d._task.promise; } catch (e) { return; }
      if (tk !== routeToken || s !== scale) return;
      d.replaceChildren(c, tl); d.classList.remove('stale');
      try { await new lib.TextLayer({ textContentSource: page.streamTextContent(), container: tl, viewport: vp }).render(); } catch (e) { return; }
      mark(d);
    }
    function go(n, instant) {
      n = Math.min(Math.max(1, n | 0), doc.numPages);
      const d = pagesEl.querySelector(`.pdf-page[data-n="${n}"]`); if (!d) return;
      window.scrollTo({ top: d.getBoundingClientRect().top + scrollY - barH() - 10, behavior: instant ? 'auto' : 'smooth' });
      cur = n; nIn.value = n;
    }
    function track() {
      if (tk !== routeToken || !doc) return;
      const mid = barH() + (innerHeight - barH()) * .35;
      let best = 1;
      for (const d of pagesEl.children) { if (!d.dataset.n) continue; if (d.getBoundingClientRect().top <= mid) best = +d.dataset.n; else break; }
      if (best !== cur) { cur = best; if (document.activeElement !== nIn) nIn.value = cur; }
      const max = document.documentElement.scrollHeight - innerHeight;
      document.getElementById('pdf-prog').style.width = (max > 0 ? Math.min(100, 100 * scrollY / max) : 100) + '%';
    }
    // search: highlight matches in the text layer, also when a phrase runs across several spans (as scanned pages split it)
    function mark(d) {
      // pieces of a line follow each other directly ("H" + "ARV" in small capitals); a line break (br) counts as a space
      const nodes = [...d.querySelectorAll('.textLayer span:not(.markedContent), .textLayer br')].filter(n => n.tagName === 'BR' || !n.querySelector('span'));
      const sps = nodes.filter(n => n.tagName !== 'BR');
      sps.forEach(sp => { if (sp.dataset.o != null) { sp.textContent = sp.dataset.o; delete sp.dataset.o; } });
      if (!q) return;
      let full = ''; const map = [];
      const push = (ch, j, k) => { if (/\s/.test(ch)) { if (!full || full.endsWith(' ')) return; ch = ' '; } full += ch.toLowerCase(); map.push([j, k]); };
      let j = -1;
      nodes.forEach(n => { if (n.tagName === 'BR') { push(' ', j, -1); return; } j++; const t = n.textContent; for (let k = 0; k < t.length; k++) push(t[k], j, k); });
      const ranges = new Map();
      for (let i = full.indexOf(q); i !== -1; i = full.indexOf(q, i + q.length)) {
        for (let c = i; c < i + q.length; c++) {
          const [j, k] = map[c]; if (k < 0) continue;
          const r = ranges.get(j) || []; const last = r[r.length - 1];
          if (last && last[1] === k) last[1] = k + 1; else r.push([k, k + 1]);
          ranges.set(j, r);
        }
      }
      ranges.forEach((r, j) => {
        const sp = sps[j], txt = sp.textContent; let out = '', at = 0;
        sp.dataset.o = txt;
        r.forEach(([a, b]) => { out += esc(txt.slice(at, a)) + '<mark class="pdf-hit">' + esc(txt.slice(a, b)) + '</mark>'; at = b; });
        sp.innerHTML = out + esc(txt.slice(at));
      });
    }
    async function find(val) {
      const norm = v => v.trim().toLowerCase().replace(/\s+/g, ' ');
      q = norm(val);
      const hits = document.getElementById('pdf-hits');
      if (!q) { hitPages = []; hits.textContent = ''; pagesEl.querySelectorAll('.pdf-page').forEach(mark); return; }
      hits.textContent = 'Searching…';
      if (!texts) {
        const all = [];
        for (let i = 1; i <= doc.numPages; i++) { const p = await doc.getPage(i); const tc = await p.getTextContent(); all.push(tc.items.map(x => x.str + (x.hasEOL ? ' ' : '')).join('').toLowerCase().replace(/\s+/g, ' ')); if (tk !== routeToken) return; }
        texts = all;
      }
      if (q !== norm(val)) return;
      let total = 0; hitPages = [];
      texts.forEach((s, i) => { let k = s.indexOf(q), c = 0; while (k !== -1) { c++; k = s.indexOf(q, k + q.length); } if (c) { hitPages.push(i + 1); total += c; } });
      hits.textContent = total ? `${total} match${total === 1 ? '' : 'es'} · ${hitPages.length} page${hitPages.length === 1 ? '' : 's'}` : 'No matches';
      pagesEl.querySelectorAll('.pdf-page').forEach(mark);
      if (hitPages.length) go(hitPages.find(p => p >= cur) || hitPages[0]);
    }
    function step(dir) {
      if (!hitPages.length) return;
      const n = dir > 0 ? (hitPages.find(p => p > cur) || hitPages[0]) : ([...hitPages].reverse().find(p => p < cur) || hitPages[hitPages.length - 1]);
      go(n);
    }
    loadPdfJs().then(m => { lib = m; return m.getDocument({ url: src, disableRange: true, disableStream: true, isEvalSupported: false }).promise; }).then(async d => {
      if (tk !== routeToken) { d.destroy(); return; }
      doc = d;
      const p1 = await doc.getPage(1), v1 = p1.getViewport({ scale: 1 }); w1 = v1.width; h1 = v1.height;
      if (tk !== routeToken) return;
      scale = fitScale();
      document.getElementById('pdf-of').textContent = '/ ' + doc.numPages;
      pagesEl.innerHTML = Array.from({ length: doc.numPages }, (_, i) => `<div class="pdf-page" data-n="${i + 1}" role="img" aria-label="Page ${i + 1} of ${doc.numPages}"></div>`).join('');
      io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) render(e.target).catch(() => {}); }), { rootMargin: '900px 0px' });
      layout(false);
      const onScroll = () => requestAnimationFrame(track);
      const onResize = () => { if (fit) { const s = fitScale(); if (Math.abs(s - scale) > .01) { scale = s; layout(true); } } };
      addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', onResize);
      window.addEventListener('hashchange', () => { removeEventListener('scroll', onScroll); removeEventListener('resize', onResize); if (io) io.disconnect(); doc.destroy(); }, { once: true });
      track();
      // a link to a page (&pg=, as a project quotation's link carries) opens the PDF there
      const pg0 = parseInt(params.get('pg'), 10);
      if (pg0 > 1) requestAnimationFrame(() => tk === routeToken && go(pg0, true));
    }).catch(fail);
    root.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b || !doc && !b.closest('.pdf-find') && b.id !== 'pdf-inv') return;
      if (b.dataset.pg) go(cur + +b.dataset.pg);
      else if (b.dataset.z) { fit = false; scale = Math.min(4, Math.max(.4, Math.round((scale * (+b.dataset.z > 0 ? 1.2 : 1 / 1.2)) * 100) / 100)); layout(true); }
      else if (b.id === 'pdf-fit') { fit = true; scale = fitScale(); layout(true); }
      else if (b.id === 'pdf-inv') { const on = root.classList.toggle('inv'); b.setAttribute('aria-pressed', on); try { localStorage.setItem(PDF_INV, on ? '1' : '0'); } catch (err) {} }
      else if (b.id === 'pdf-find-btn') { const f = document.getElementById('pdf-find'); f.style.top = ((parseFloat(root.style.getPropertyValue('--bk-top')) || 0) + 3 + root.querySelector('.bk-bar').offsetHeight) + 'px'; f.hidden = !f.hidden; b.setAttribute('aria-expanded', !f.hidden); if (!f.hidden) document.getElementById('pdf-q').focus(); }
      else if (b.dataset.f) { if (b.dataset.f === '0') { document.getElementById('pdf-find').hidden = true; document.getElementById('pdf-find-btn').setAttribute('aria-expanded', 'false'); document.getElementById('pdf-q').value = ''; find(''); } else step(+b.dataset.f); }
    });
    nIn.addEventListener('change', () => { if (doc) go(parseInt(nIn.value, 10) || cur); });
    nIn.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); nIn.blur(); if (doc) go(parseInt(nIn.value, 10) || cur); } });
    let ft = 0;
    const qIn = document.getElementById('pdf-q');
    qIn.addEventListener('input', () => { clearTimeout(ft); ft = setTimeout(() => doc && find(qIn.value), 300); });
    document.getElementById('pdf-find').addEventListener('submit', e => { e.preventDefault(); if (!doc) return; if (qIn.value.trim().toLowerCase().replace(/\s+/g, ' ') === q && q) step(1); else find(qIn.value); });
    qIn.addEventListener('keydown', e => { if (e.key === 'Escape') root.querySelector('[data-f="0"]').click(); });
    // select text on a page: "Copy quote" copies it with its source and page; "+ Project" keeps it, with a link back to the
    // page, in one of the reader's research projects (LexProjects.pick in app-projects.js, loaded when first used)
    const qbar = document.createElement('div');
    qbar.className = 'pdf-qbar'; qbar.hidden = true; qbar.setAttribute('role', 'toolbar'); qbar.setAttribute('aria-label', 'Selected text');
    qbar.innerHTML = '<button type="button" data-q="copy" title="Copy the passage with its source and page">Copy quote</button><button type="button" data-q="proj" title="Keep this passage, with its source, page and a link, in one of your research projects">+ Project</button>';
    document.body.appendChild(qbar);
    let qsel = null, qtm = 0;
    const pdfCite = () => {
      const a = articles.find(x => x.pdf === u || x.oa === u);
      if (a) return plainCite(a).replace(/\.$/, '');
      const c = caseById && [...caseById.values()].find(x => x.pdf === u);
      return c ? [c.n, usCit(c)].filter(Boolean).join(', ') : t;
    };
    function qShow() {
      const sel = getSelection();
      if (tk !== routeToken || !sel || sel.isCollapsed || !sel.rangeCount) { qbar.hidden = true; qsel = null; return; }
      const r = sel.getRangeAt(0), node = r.startContainer.nodeType === 1 ? r.startContainer : r.startContainer.parentElement;
      const pg = node && node.closest('.pdf-page'), txt = sel.toString().replace(/\s+/g, ' ').trim();
      if (!pg || !pagesEl.contains(pg) || txt.length < 2) { qbar.hidden = true; qsel = null; return; }
      qsel = { t: txt.slice(0, 4000), n: +pg.dataset.n };
      qbar.hidden = false;
      // above the selection on desktops, below it on touch screens (the system's own selection menu sits above)
      const b = r.getBoundingClientRect(), w = qbar.offsetWidth, ht = qbar.offsetHeight;
      let top = matchMedia('(pointer: coarse)').matches || b.top - ht - 8 < barH() ? b.bottom + 8 : b.top - ht - 8;
      top = Math.max(8, Math.min(top, innerHeight - ht - 8));
      qbar.style.top = top + scrollY + 'px';
      qbar.style.left = Math.max(8, Math.min(innerWidth - w - 8, b.left + b.width / 2 - w / 2)) + scrollX + 'px';
    }
    const onSel = () => { clearTimeout(qtm); qtm = setTimeout(qShow, matchMedia('(pointer: coarse)').matches ? 350 : 200); };
    document.addEventListener('selectionchange', onSel);
    window.addEventListener('hashchange', () => { document.removeEventListener('selectionchange', onSel); clearTimeout(qtm); qbar.remove(); }, { once: true });
    qbar.addEventListener('mousedown', e => e.preventDefault());
    qbar.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b || !qsel) return;
      const sel = qsel, cite = pdfCite() + ', PDF p. ' + sel.n, h = hashFor('pdf', { u, t: params.get('t') || '', pg: sel.n });
      const rect = qbar.getBoundingClientRect();
      qbar.hidden = true; qsel = null; getSelection().removeAllRanges();
      if (b.dataset.q === 'copy') {
        const txt = `\u201c${sel.t}\u201d\n\u2014 ${cite} \u2014 ${location.origin + location.pathname + h}`;
        (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(() => toast('Quotation copied'), () => toast('Couldn\u2019t copy'));
        return;
      }
      (window.LexProjects ? Promise.resolve() : loadScriptOnce('app-projects.js'))
        .then(() => window.LexProjects.pick({ rect, t: sel.t, c: cite, h }))
        .catch(() => toast('Couldn\u2019t open your research projects'));
    });
  }
  // a click on a PDF link anywhere (this page or a side-by-side frame) opens the reader: beside the page on wide screens
  document.addEventListener('click', e => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.hasAttribute('download') || a.hasAttribute('data-pdf-orig')) return;
    const u = a.href;
    if (!pdfMode(u)) return;
    e.preventDefault(); e.stopPropagation();
    const cardT = a.closest('.card') && a.closest('.card').querySelector('h3');
    // the page's title, plus the link's own label when it names the document (a brief, an exhibit), not just "PDF"
    const sq = v => String(v || '').replace(/\s+/g, ' ').trim();
    const own = sq((a.querySelector('b, strong') || a).textContent.replace(/↗|\bPDF\b/g, ''));
    const generic = own.length < 6 || /^(opinion|read|full text|download|free copy|view|open|slip opinion|the pdf)\b/i.test(own);
    const h1 = sq((document.querySelector('#app h1') || {}).textContent);
    const t = sq(a.dataset.pdfTitle || (cardT && cardT.textContent) || (h1 ? h1 + (generic ? '' : ' · ' + own.slice(0, 80)) : own) || 'PDF').slice(0, 160);
    const route = `pdf?u=${encodeURIComponent(u)}&t=${encodeURIComponent(t)}`;
    const top = window.top;
    try { if (top.LexSplit && top.innerWidth >= 900) { top.LexSplit.open(route); return; } } catch (err) {}
    location.hash = '#/' + route;
  }, true);

  /* ------------------------------------------------------------ global wiring */
  app.addEventListener('click', e => {
    const b = e.target.closest('.save-btn');
    if (b) { e.preventDefault(); toggleSave(b.dataset.id); return; }
    const rb = e.target.closest('.read-btn');
    if (rb) { e.preventDefault(); toggleRead(rb.dataset.id); return; }
    const v = e.target.closest('.vtile');
    if (v && v.tagName !== 'A') { e.preventDefault(); openVideo(v.dataset.video, v.dataset.title, v.dataset.ch, v.dataset.start); }
  });
  // Open Library serves a 1×1 image when it has no cover; swap in the typographic fallback
  document.addEventListener('load', e => {
    const img = e.target;
    if (img.tagName === 'IMG' && img.classList.contains('cover') && img.naturalWidth < 10) img.dispatchEvent(new Event('error'));
  }, true);
  document.getElementById('topsearch').addEventListener('submit', e => {
    e.preventDefault();
    location.hash = hashFor('search', { q: document.getElementById('topsearch-input').value.trim() });
  });
  {
    const tt = document.getElementById('theme-toggle');
    const syncThemeBtn = () => {
      if (!tt) return;
      const dark = document.documentElement.dataset.theme === 'dark';
      tt.setAttribute('aria-pressed', String(dark));
      tt.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
    };
    syncThemeBtn();
    if (tt) tt.addEventListener('click', () => {
      const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = t; localStorage.setItem('cl-theme', t);
      syncThemeBtn();
    });
  }
  {
    const m = String(window.LC_VER || '').match(/^(\d{4})(\d{2})(\d{2})/);
    document.getElementById('footer-updated').textContent = 'Last updated ' + (m ? new Date(+m[1], +m[2] - 1, +m[3]).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : preview.generated);
  }
  /* "Data as of" on every data page. data/asof.js (scripts/build_asof.py, run by stamp.sh) gives the date each main data file
     was last refreshed; once a page has drawn its heading, a line naming that date goes under it, unless the heading already
     says when its data is from (the docket's "Updated", the overruled list's "Built" and the like). */
  {
    const ASOF_ROUTE = { scotus: 'scotus', rulings: 'rulings', ruling: 'rulings', appeals: 'older-meta', case: 'scotus', justices: 'votes', justice: 'votes', stats: 'stats', overruled: 'overruled', survival: 'overruled', compare: 'scotus',
      circuits: 'circuits', circuit: 'circuits', splits: 'splits', split: 'splits', 'state-courts': 'state-courts', 'state-court': 'state-courts', 'district-courts': 'district-courts', 'district-court': 'district-courts', doctrines: 'doctrines', doctrine: 'doctrines',
      search: 'articles', topics: 'articles', journals: 'articles', author: 'articles', impact: 'case_impact', statutes: 'statutes',
      issue: 'issues', states: 'state-issues', data: 'downloads', docket: 'docket', forecasts: 'forecasts', emergency: 'emergency', petitions: 'certwatch', spotter: 'doctrines', elements: 'elements', asof: 'overruled', authority: 'points-meta', defined: 'scotus' };
    const asofKey = () => {
      const seg = location.hash.replace(/^#\/?/, '').split('?')[0].split('/')[0];
      if (seg === 'case' && app.querySelector('.crumbs a[href="#/docket"]')) return 'docket';
      if (seg === 'search' && !/[?&]type=articles\b/.test(location.hash)) return 'sx/meta';   // case, court and record search
      return ASOF_ROUTE[seg];
    };
    let queued = false;
    const addAsof = () => {
      queued = false;
      mountAlso();
      const A = window.AS_OF, k = asofKey(), r = A && k && A[k];
      if (!r || app.querySelector('.asof, [data-asof]')) return;
      const h1 = app.querySelector('h1'), intro = h1 && h1.nextElementSibling && h1.nextElementSibling.tagName === 'P' ? h1.nextElementSibling : h1;
      const ph = app.querySelector('.page-head'), head = (ph && ph.querySelector('h1') ? ph : null) || app.querySelector('#case-article .publine') || intro;
      if (!head || /\b(Updated|Built|as of)\b/.test(head.textContent)) return;
      const p = document.createElement('p'); p.className = 'asof'; p.dataset.asof = k;
      p.textContent = `Data as of ${fmtDate(r.d)}`; p.title = `The day the site last refreshed ${r.what}`;
      if (head.classList.contains('page-head')) {   // under the heading and its intro, above any tabs that follow them
        const t = [...head.querySelectorAll(':scope > .subtabs, :scope > .seg')].find(x => h1 && (h1.compareDocumentPosition(x) & Node.DOCUMENT_POSITION_FOLLOWING));
        t ? head.insertBefore(p, t) : head.contains(intro) ? intro.insertAdjacentElement('afterend', p) : head.appendChild(p); }
      else head.insertAdjacentElement('afterend', p);
    };
    new MutationObserver(() => { if (!queued) { queued = true; requestAnimationFrame(addAsof); } }).observe(app, { childList: true, subtree: true });
  }
  // helpers for the smart search (app-search.js)
  // fills [data-cites="fr/2024-08988"] in a list with how many court decisions cite that record
  function citeCounts(el) {
    if (el && el.querySelector('[data-cites]:empty')) loadScriptOnce(window.lcUrl('app-admin-search.js')).then(() => window.LexAdmin.badges(el)).catch(() => {});
  }
  /* "Also see" links between subjects (data/subject-links.js): fills each [data-also="kind:id"] on the page */
  const mountAlso = () => { if (app.querySelector('[data-also]')) loadScriptOnce('app-also.js').then(() => LexAlso.fill(app)).catch(() => {}); };
  window.LexCore = { mountAlso, usCit, clauseSection, citeCounts, review, articlesFor, casePart, caseShard, circuitCites, mountConnected, bulkUrl, caseNames, casesOf, CORNER_NAMES, journalName: id => (journalById[id] || {}).name, journalAbbr: id => ABBR[id] || '', app, esc, fmt, hashFor, authorIndex, authorHref, articleHref, get articles() { return articles; }, articleSource, ensureArticles, topicById, runSearch, parseQuery, card, loadData, loadScriptOnce, courtSwitch, fmtDate, withData, scotusTabs, codeTabs, cornerTabs, learnTabs, articleTabs, toolTabs: active => menuTabs('tools', active), articleList: () => articles, follow: mountFollow };
  function syncNavCurrent(rawHash, navKey) {
    const h = (rawHash || '#/').replace(/&amp;/g, '&');
    const here = window.LexMenu?.SECTIONS.some(x => x.key === navKey) && LexMenu.menuAt(navKey, h)?.[1] || h;
    document.querySelectorAll('.nav-dd-menu a, .mobile-nav a').forEach(a => {
      const exact = a.getAttribute('href') === here;
      a.classList.toggle('on', exact);
      if (exact) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    document.querySelectorAll('.mobile-nav details[data-mnav]').forEach(d => {
      const match = d.dataset.mnav === navKey;
      d.classList.toggle('on', match);
      d.open = match;
    });
  }
  // Back arrow (top left; hidden on the home page), skip link, accessible dropdown menus, and mobile drawer
  {
    const sl = document.querySelector('.skip-link');
    if (sl) sl.addEventListener('click', e => { e.preventDefault(); app.focus(); app.scrollIntoView({ behavior: 'auto', block: 'start' }); });
    const bb = document.getElementById('back-btn');
    const sync = () => { if (bb) bb.hidden = !/^#\/.+/.test(window.lcRoute()); };
    if (bb) bb.addEventListener('click', () => { if (window.LexSplit && LexSplit.state.on) return LexSplit.back(); if (history.length > 1) history.back(); else location.hash = '#/'; });
    addEventListener('hashchange', sync); sync();

    const dds = [...document.querySelectorAll('.nav-dd')];
    const closeDD = dd => {
      dd.classList.remove('dd-open');
      const btn = dd.querySelector('.nav-dd-toggle');
      if (btn) btn.setAttribute('aria-expanded', 'false');
    };
    const closeAllDD = except => dds.forEach(d => { if (d !== except) closeDD(d); });
    const openDD = dd => {
      closeAllDD(dd);
      dd.classList.remove('dd-shut');
      dd.classList.add('dd-open');
      const btn = dd.querySelector('.nav-dd-toggle');
      if (btn) btn.setAttribute('aria-expanded', 'true');
    };
    dds.forEach(dd => {
      const btn = dd.querySelector('.nav-dd-toggle');
      const items = () => [...dd.querySelectorAll('.nav-dd-menu a')];
      let hoverAt = 0;
      if (btn) {
        btn.addEventListener('click', e => {
          e.preventDefault(); e.stopPropagation();
          if (dd.classList.contains('dd-open') && Date.now() - hoverAt > 250) {
            closeDD(dd);
            dd.classList.add('dd-shut');
            btn.blur();
          } else {
            openDD(dd);
          }
        });
        btn.addEventListener('keydown', e => {
          if (e.key === 'ArrowDown') {
            e.preventDefault(); openDD(dd);
            const first = items()[0]; if (first) first.focus();
          } else if (e.key === 'Escape') {
            closeDD(dd); dd.classList.add('dd-shut'); btn.focus();
          }
        });
      }
      // One menu at a time: it opens and closes with the pointer, with no delay. (A tap uses the arrow button.)
      dd.addEventListener('pointerenter', e => {
        if (e.pointerType !== 'mouse') return;
        hoverAt = Date.now(); dd.classList.remove('dd-shut'); openDD(dd);
      });
      dd.addEventListener('pointerleave', e => {
        if (e.pointerType !== 'mouse') return;
        closeDD(dd); dd.classList.remove('dd-shut');
      });
      dd.addEventListener('focusout', e => { if (!dd.contains(e.relatedTarget)) closeDD(dd); });
      dd.addEventListener('keydown', e => {
        if (e.key === 'Escape') { closeDD(dd); dd.classList.add('dd-shut'); if (btn) btn.focus(); return; }
        if (e.target.closest('.nav-dd-menu') && (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Home' || e.key === 'End')) {
          const list = items(), idx = list.indexOf(document.activeElement);
          if (!list.length) return;
          e.preventDefault();
          if (e.key === 'Home') list[0].focus();
          else if (e.key === 'End') list[list.length - 1].focus();
          else if (idx >= 0) list[(idx + (e.key === 'ArrowDown' ? 1 : -1) + list.length) % list.length].focus();
        }
      });
    });
    addEventListener('hashchange', () => {
      closeAllDD();
      dds.forEach(d => d.classList.add('dd-shut'));
      if (document.activeElement?.closest?.('.nav-dd')) document.activeElement.blur();
    });
    document.addEventListener('click', e => {
      const a = e.target.closest && e.target.closest('.nav-dd a');
      if (a) {
        const dd = a.closest('.nav-dd');
        closeDD(dd);
        dd.classList.add('dd-shut');
        if (document.activeElement) document.activeElement.blur();
        return;
      }
      if (!e.target.closest || !e.target.closest('.nav-dd')) closeAllDD();
    });

    const nt = document.getElementById('nav-toggle'), mn = document.getElementById('mobile-nav');
    const setMobileNav = open => {
      if (!nt || !mn) return;
      mn.classList.toggle('open', open);
      nt.setAttribute('aria-expanded', String(open));
      nt.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    };
    if (nt && mn) {
      nt.addEventListener('click', e => { e.stopPropagation(); setMobileNav(!mn.classList.contains('open')); });
      mn.addEventListener('click', e => { if (e.target.closest('a')) setMobileNav(false); });
      document.addEventListener('keydown', e => { if (e.key === 'Escape' && mn.classList.contains('open')) { setMobileNav(false); nt.focus(); } });
      document.addEventListener('click', e => { if (mn.classList.contains('open') && !mn.contains(e.target) && !nt.contains(e.target)) setMobileNav(false); });
      addEventListener('hashchange', () => setMobileNav(false));
    }
  }
  window.addEventListener('hashchange', route);
  persistSaved();
  persistRead();
  route();
})();
