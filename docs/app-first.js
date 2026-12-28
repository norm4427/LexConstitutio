/* The first view of the home page, a case and an article, drawn while the other scripts load. Made by scripts/build_first.py
   from the "first view" parts of app.js and app-research.js: change those, not this file. */
(function () {
  'use strict';
  const app = document.getElementById('app'), preview = window.ARTICLE_PREVIEW;
  if (!app || !preview) return window.lcRest();
  const store = {
    get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };
  const TK = 'cl-trail', TOFF = 'cl-trail-off', TMAX = 150;
  function documentKey(h) {
    if (typeof h !== "string") return null;
    const path = h.split('?')[0];
    // Supreme Court IDs include both the term and docket number.
    if (/^#\/(?:case|article)\/.+/.test(path)) return path.replace(/%2f/ig, '/');
    if (/^#\/(?:book|statutes)\/[^/]+$/.test(path)) return path;
    if (/^#\/circuit\/[^/]+\/[^/]+\/[^/]+$/.test(path)) return path;
    if (/^#\/code\/materials\//.test(path)) return /^#\/code\/materials\/[^/]+\/[^/]+\/[^/]+$/.test(path) ? path : null;
    if (/^#\/code\/cfr\//.test(path)) return /^#\/code\/cfr\/[^/]+\/[^/]+$/.test(path) ? path : null;
    return path.match(/^#\/(?:library\/(?:book|statute)|code\/[^/]+)\/[^/]+/)?.[0];
  }
  function recentItems() {
    const seen = new Set();
    return store.get(TK, []).filter(x => {
      const key = documentKey(x.h);
      if (!key || seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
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
  const SUGGESTIONS = ['originalism', 'nondelegation', 'qualified immunity', 'Bruen', 'shadow docket', 'Dobbs', 'free exercise', 'Article III standing'];
  const journals = preview.journals.filter(j => j.count > 0);
  const journalById = Object.fromEntries(preview.journals.map(j => [j.id, j]));
  const topics = preview.topics;
  const topicById = Object.fromEntries(topics.map(t => [t.id, t]));
  const parents = topics.filter(t => !t.parent);
  const childrenOf = id => topics.filter(t => t.parent === id);

  /* ------------------------------------------------------------ indexes */
  const topicCount = preview.topicCount;
  const normName = s => s.toLowerCase().replace(/[.,]/g, '').replace(/\s+/g, ' ').trim();
  function impactLabel(a) {
    if (a._pct == null) return '';
    const top = 100 - a._pct;
    return top <= 1 ? 'Top 1%' : top <= 5 ? 'Top 5%' : top <= 10 ? 'Top 10%' : top <= 25 ? 'Top 25%' : '';
  }
  const SAVE_KEY = 'cl-saved';
  let saved = new Set(JSON.parse(localStorage.getItem(SAVE_KEY) || '[]'));
  const READ_KEY = 'cl-read';
  let readList = []; try { readList = JSON.parse(localStorage.getItem(READ_KEY) || '[]'); } catch (e) {}
  let readSet = new Set(readList);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => n.toLocaleString('en-US');
  // counts quoted in the site's descriptions (data/site-stats.js, written by scripts/site_stats.py)
  const SS = window.SITE_STATS || {};
  const stat = (k, dflt) => (SS[k] != null ? SS[k] : dflt);
  const about = n => n >= 1000 ? fmt(Math.floor(n / 100) * 100) : fmt(n);
  const authorHref = n => '#/author/' + encodeURIComponent(normName(n));
  const articleHref = a => '#/article/' + encodeURIComponent(a.id);
  function hashFor(path, params) {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(params || {})) if (v !== undefined && v !== null && v !== '' && !(Array.isArray(v) && !v.length)) p.set(k, Array.isArray(v) ? v.join(',') : v);
    const s = p.toString();
    return '#/' + path + (s ? '?' + s : '');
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
    const cites = a.c != null ? `<span class="cites" title="Citations recorded by OpenAlex${il ? ' · ' + il + ' of its decade' : ''}">${fmt(a.c)} citation${a.c === 1 ? '' : 's'}${il ? ` <b>${il}</b>` : ''}</span>` : '';
    return `<a class="jn" href="${hashFor('search', { j: a.j })}">${esc(j ? j.name : a.j)}</a>` + parts.map(p => `<span>${esc(p)}</span>`).join('') + cites + (a.rv ? '<span class="rv">Book review</span>' : '');
  }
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
  function topicCard(p, maxChild, brief) {
    const kids = childrenOf(p.id).sort((x, y) => (topicCount[y.id] || 0) - (topicCount[x.id] || 0));
    return `<section class="topic-card">
      <header><h3><a href="${hashFor('search', { topic: p.id })}">${esc(p.name)}</a></h3><span class="count">${fmt(topicCount[p.id] || 0)} articles</span></header>
      ${brief ? '' : `<p>${esc(p.desc || '')}</p>`}
      <ul class="subtopics">${kids.map(k => `<li><a href="${hashFor('search', { topic: k.id })}"><span style="flex:1">${esc(k.name)}<div class="bar"><i style="width:${Math.round(100 * (topicCount[k.id] || 0) / maxChild)}%"></i></div></span><span class="n">${fmt(topicCount[k.id] || 0)}</span></a></li>`).join('')}</ul>
    </section>`;
  }
  function homeContinueHtml(items) {
    items = items.slice(0, 4);
    if (!items.length) return '';
    return `<section class="section home-continue" aria-label="Recently viewed"><div class="hc-inner">
      <span class="hc-label">Recently viewed</span>
      <div class="hc-links">${items.map(x => `<a class="hc-link" href="${esc(x.h)}" title="${esc(x.t)}">${esc(x.t)}</a>`).join('')}</div>
      <a class="hc-all" href="#/saved?tab=recent">All recent pages</a>
    </div></section>`;
  }
  // the home page, with the pages the reader opened lately (LexResearch.recentItems)
  function homeHtml(recent) {
    const maxChild = Math.max(...topics.filter(t => t.parent).map(t => topicCount[t.id] || 0), 1);
    const sections = [
      ['#/search', 'Scholarship', 'Search articles', '<path d="M4 5.5C6.5 4 9.5 4 12 5.5 14.5 4 17.5 4 20 5.500V19c-2.5-1.5-5.5-1.5-8 0-2.5-1.5-5.5-1.5-8 0z"/><path d="M12 5.500V19"/>', [['#/impact', 'Most influential'], ['#/impact?view=trends', 'Citation trends'], ['#/topics', 'Topics'], ['#/journals', 'Journals'], ['#/books', 'Books']]],
      ['#/scotus', 'Cases', 'Browse cases', '<path d="M12 4v16M8 20h8M5 7h14M5 7l-2.5 6h5zM19 7l-2.5 6h5z"/><path d="M2.5 13a2.5 2.5 0 0 0 5 0M16.5 13a2.5 2.5 0 0 0 5 0"/>', [['#/docket', 'Current docket'], ['#/emergency', 'Emergency docket'], ['#/petitions', 'Petitions'], ['#/splits', 'Circuit splits'], ['#/circuits', 'Circuit courts'], ['#/state-courts', 'State courts']]],
      ['#/code', 'Statutes', 'Browse statutes', '<path d="M15.5 6.500C15 5 13.7 4 12 4c-2 0-3.5 1.2-3.5 2.9 0 3.6 7.5 3.3 7.5 7 0 1.5-1.2 2.6-3 2.6"/><path d="M8.5 17.500C9 19 10.3 20 12 20c2 0 3.5-1.2 3.5-2.9 0-3.6-7.5-3.3-7.5-7 0-1.5 1.2-2.6 3-2.6"/>', [['#/code', 'U.S. Code'], ['#/code/cfr', 'Regulations'], ['#/code/fedreg', 'Federal Register'], ['#/code/states', 'State codes'], ['#/states', '50-state surveys']]],
      ['#/corner', 'Originalist’s Corner', 'Read the sources', '<path d="M20 4c-7 .5-11.5 4.5-13 12l-2 4"/><path d="M7 16c6 .5 11-3 13-12M9.5 11.500h5"/>', [['#/corner/constitution', 'Annotated Constitution'], ['#/corner/constitution?mode=dict', 'Dictionaries'], ['#/words', 'Word search'], ['#/library', 'Library'], ['#/analogues', 'Analogues']]],
      ['#/learn', 'Learning', 'Start studying', '<path d="M2.5 9 12 5l9.5 4L12 13z"/><path d="M6.5 11v5c3 2.3 8 2.3 11 0v-5M21.5 9v6"/>', [['#/doctrines', 'Doctrines'], ['#/guide', 'Guide'], ['#/syllabi', 'Course outlines'], ['#/quiz', 'Flashcards'], ['#/rights', 'Your rights']]],
      ['#/ask', 'Tools', 'Ask a question', '<circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5.5 5.500M8 10.500h5M10.5 8v5"/>', [['#/search?type=mention&court=scotus', 'Opinion search'], ['#/finder', 'Case finder'], ['#/write', 'Article writer'], ['#/check', 'Check a brief'], ['#/pages', 'All pages']]]
    ];
    const count = (n, what) => `<div><b>${fmt(n)}</b><span>${what}</span></div>`;
    return `<div class="home">
      <div class="home-top">
        <svg class="home-grid" aria-hidden="true"><defs><pattern id="home-grid-p" width="56" height="56" patternUnits="userSpaceOnUse"><path d="M56 0H0V56" fill="none" stroke="currentColor"/></pattern></defs><rect width="100%" height="100%" fill="url(#home-grid-p)"/></svg>
        <div class="home-top-in">
          <div class="home-main">
            <h1 class="vh">Lex Constitutio</h1>
            <form class="bigsearch" id="bigsearch" role="search">
              <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
              <input id="bigsearch-input" type="search" placeholder="Case, citation, statute, author or subject" autocomplete="off" aria-label="Search Lex Constitutio">
              <button class="btn btn-primary" type="submit">Search</button>
            </form>
            <div class="suggest"><span>Popular</span>${SUGGESTIONS.map(s => `<a href="${hashFor('search', { q: s })}">${esc(s)}</a>`).join('')}<a class="home-ask" href="#/ask">Ask the research assistant</a></div>
          </div>
          <aside class="home-side"><div id="home-court"></div></aside>
          <div class="home-counts">${count(preview.count, 'Articles')}${count(stat('cases', 29000), 'Supreme Court cases')}${count(stat('libraryWorks', 0), 'Full texts in the library')}${count(journals.length, 'Law reviews')}</div>
        </div>
      </div>

      ${homeContinueHtml(recent)}

      <div class="section home-secs">${sections.map(([href, name, act, icon, links]) => `<section>
        <a class="home-sec-h" href="${href}"><span class="home-icon"><svg viewBox="0 0 24 24" aria-hidden="true">${icon}</svg></span><h2>${name}</h2><em>${act}</em></a>
        <div class="home-links">${links.map(([h, l]) => `<a href="${h}">${l}</a>`).join('')}</div></section>`).join('')}</div>

      <section class="section" id="home-doctrines"></section>

      <section class="section" id="home-onday" hidden></section>

      <section class="section">
        <div class="section-head"><h2>Most influential articles</h2><a class="link-arrow" href="#/impact">Full rankings</a></div>
        <div class="cards">${preview.ranked.map(a => card(a)).join('')}</div>
      </section>

      <section class="section">
        <div class="section-head"><h2>Topics</h2><a class="link-arrow" href="#/topics">All topics</a></div>
        <div class="topic-grid">${parents.map(p => topicCard(p, maxChild, true)).join('')}</div>
      </section>

      <section class="section">
        <div class="section-head"><h2>Recently published articles</h2><a class="link-arrow" href="${hashFor('search', { sort: 'newest' })}">All articles, newest first</a></div>
        <div class="cards">${preview.recent.map(a => card(a)).join('')}</div>
      </section>

      <section class="section">
        <div class="section-head"><h2>Journals</h2><a class="link-arrow" href="#/journals">Journal directory</a></div>
        <div class="journal-strip">${[...journals.filter(j => j.specialist), ...journals.filter(j => !j.specialist)].map(j => `<a href="${hashFor('search', { j: j.id })}">${esc(j.name)}<small>${fmt(j.count)}</small></a>`).join('')}</div>
      </section>
    </div>`;
  }
  function bluebook(a) {
    const au = a.a.length > 2 ? `${a.a[0]} et al.` : a.a.join(' & ');
    const vol = a.v ? a.v + ' ' : '';
    const ab = ABBR[a.j] || journalById[a.j]?.name || '';
    return `${au ? esc(au) + ', ' : ''}<i>${esc(a.t)}</i>, ${esc(vol)}<span style="font-variant:small-caps">${esc(ab)}</span> ${a.fp ? a.fp + ' ' : ''}${a.y ? '(' + a.y + ')' : ''}.`;
  }
  const articleShard = id => { let h = 0x811c9dc5; for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0'); };
  // an article as its small file holds it
  function shardArticle(r) {
    const a = Object.assign({ a: [], tp: [], kw: [] }, r);
    a._t = a.t.toLowerCase();
    return a;
  }
  // the related articles worked out ahead of time (scripts/article_related.py), drawn as LexResearch.relatedArticles does
  function relatedFromShard(rel) {
    if (!rel.length) return '';
    return `<h2>Related articles</h2><ul class="mini-list rc-rel">${rel.map(([id, t, au, j, y, c, why]) => `<li><a class="t" href="#/article/${encodeURIComponent(id)}">${esc(t)}</a><div class="m">${esc(au || 'Author not listed')} · ${esc(journalById[j]?.name || '')}${y ? ' · ' + y : ''}${c != null ? ' · ' + fmt(c) + ' citations' : ''}</div><div class="m rc-why">${esc(why)}</div></li>`).join('')}</ul>
        <p class="muted-line" style="font-size:12.5px">Matched from the articles’ footnotes, shared cases, topics and keywords in this index.</p>`;
  }
  // an article's page; pre: drawn from its small file, which names more by its first author (_mb) and the related articles (_rel)
  function articleHtml(a, pre, rel, moreBy) {
    const j = journalById[a.j];
    if (pre) moreBy = (a._mb || []).map(([bid, t, bj, y]) => ({ id: bid, t, j: bj, y }));
    return `<div class="${pre ? '' : 'fade-in'}"><div class="article"${pre ? ` id="art-preview"${a._x ? '' : ' aria-busy="true"'}` : ''}>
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
          <button class="btn btn-ghost" id="save-article">${saved.has(a.id) ? '★ Saved' : 'Save to my list'}</button>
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
          <div style="margin-top:12px"><a class="link-arrow" href="${authorHref(a.a[0])}">All articles</a></div></div>` : ''}
      </aside>
    </div></div>`;
  }
  const usCit = c => /^\d+ U\.S\. \d+$/.test(c.citUS || '') ? c.citUS : c.cit || '';
  const bothCits = c => [...new Set([usCit(c), c.cit])].filter(Boolean).join(', ');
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
  const fmtDate = iso => iso ? new Date(iso + 'T12:00:00Z').toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : '';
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
  const topPct = m => { const v = Math.max(.01, (1 - m[1]) * 100); return v < 0.1 ? v.toFixed(2) : v.toFixed(1); };
  const impactTitle = m => m[3] ? `Cited in ${fmt(m[2])} later Supreme Court opinion${m[2] === 1 ? '' : 's'} (CourtListener citation data; decided after the Caselaw Access Project's data ends, so no PageRank)` : `Cited in ${fmt(m[2])} later Supreme Court opinion${m[2] === 1 ? '' : 's'}; citation PageRank in the top ${topPct(m)}% of American cases (Caselaw Access Project)`;
  const caseShard = id => { let h = 0x811c9dc5; for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0'); };
  function casePreviewHtml(id, c0, tab) {
    const c = Object.assign({ id }, c0), m = c.m;
    if (c.s === 1) scdbLinks({ cases: [c] });
    const era = c.y ? (ERAS.find(e => c.y >= e.from && c.y < e.to) || {}).id : '';
    return `<div class="fade-in"><div class="article${tab ? ' article-wide' : ''}" id="case-preview" aria-busy="true">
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
          ${m ? `<dt>Impact</dt><dd title="${esc(impactTitle(m))}"><b>${fmt(m[2])}</b> later Supreme Court citations${m[3] ? '<span class="muted-line" style="font-size:12.5px">From CourtListener (Free Law Project)</span>' : `<div class="impact-meter"><i style="width:${Math.max(4, Math.round(m[1] * 100))}%"></i></div><span class="muted-line" style="font-size:12.5px">Top ${topPct(m)}% of American cases by citation PageRank</span>`}</dd>` : ''}
          <dt>Areas</dt><dd>${(c.tg || []).map(t => `<a class="tag" href="${hashFor('scotus', { tag: t })}">${esc(topicById[t]?.name || t)}</a>`).join(' ') || '—'}</dd>
        </dl></div>
      </aside>
    </div></div>`;
  }

  /* ------------------------------------------------------------ drawing, and handing over to app.js */
  const own = window.lcOwn;   // the case's or article's small file, which index.html asked for
  let over = false;
  const F = window.LexFirst = {
    html: null, route: null, pressed: null,
    // app.js takes over: is what the address asks for on the screen?
    stop() {
      over = true;
      removeEventListener('hashchange', moved);
      document.removeEventListener('click', press, true);
      return F.html != null && F.route === window.lcRoute();
    }
  };
  function draw() {
    if (over || F.html != null) return;
    const r = window.lcFirstPage();
    try {
      let html = null;
      if (r && r.kind === 'home') html = homeHtml(recentItems());
      else if (r) {
        const D = window[(r.kind === 'case' ? 'CASE_S_' : 'ART_S_') + caseShard(r.id)], x = D && D[r.id];
        if (!D && own && !own.done) return;   // its load event comes here again
        if (x && r.kind === 'article') html = articleHtml(shardArticle(x), true, []);
        else if (x && x.dec) html = casePreviewHtml(r.id, x, r.tab);
      }
      if (html != null) { app.innerHTML = html; F.html = html; F.route = window.lcRoute(); }
    } catch (e) { /* app.js draws it */ }
    window.lcRest();
  }
  // a link followed before app.js is there: say that the page is coming
  function moved() {
    F.html = null; over = true;
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    scrollTo(0, 0);
    window.lcRest();
  }
  // the last button pressed: app.js presses it again once it can answer
  function press(e) { const b = e.target.closest('#app button, .topbar button'); F.pressed = b && b.type !== 'submit' ? b : null; }
  addEventListener('hashchange', moved);
  document.addEventListener('click', press, true);
  if (own) for (const t of ['load', 'error']) own.addEventListener(t, draw);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', draw); else draw();
})();
