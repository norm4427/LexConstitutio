/* The site's menu, in one list. It draws the header menus, the phone menu, the tab rows at the top of each section's
   pages, the list at the foot of every page, and the All pages page (#/pages). To add a page to the site, add one line to a group below; nothing in
   index.html needs to change.
   A new page appears as a tab beside the others in its group, on All pages, at the foot of the page and in the header
   search. The dropdowns stay short on purpose: `menu` lists what they show, by page id, with a shorter name if needed
   and '-' for a line. Add a page there only if readers will go straight to it; at most seven items.

   Section: { key (index.html data-nav), label, href, about, menu, groups }
   Group:   { label, short (its tab, when the label is long), pages }
   Page:    [id, address, label, what it is for, options]
     options.count   id of the element app.js and others fill with a number
     options.tab     shorter label for the tab row
     options.on      pattern for addresses that belong to this page
     options.words   other words people may type for it on All pages and in the header search

   Keep a group to about six pages. Tools: used across several sections. My list: kept in the reader's browser. */
(function () {
  'use strict';
  const SECTIONS = [
    { key: 'search', label: 'Scholarship', href: '#/search', about: 'Law review articles and books on constitutional law',
      menu: ['all', 'impact', 'topics', 'journals', 'books'],
      groups: [
      { label: 'Articles', pages: [
        ['all', '#/search', 'All articles', 'Search and filter law review articles', { words: 'law review journal scholarship' }],
        ['impact', '#/impact', 'Most influential', 'Articles ranked by citations', { words: 'most cited' }],
        ['trends', '#/impact?view=trends', 'Citation trends', 'How citations to articles and scholars change over time'],
        ['debates', '#/debates', 'Where scholars disagree', 'Open questions, with the answers named articles give', { tab: 'Disagreements', on: /^#\/debates(\/|\?|$)/, words: 'debate competing positions scholars arguments both sides' }],
        ['working', '#/working-papers', 'Working papers', 'New papers on SSRN', { words: 'ssrn drafts' }]] },
      { label: 'Browse by', pages: [
        ['topics', '#/topics', 'Topics', 'Articles by subject'],
        ['journals', '#/journals', 'Journals', 'Articles by law review']] },
      { label: 'Books', pages: [
        ['books', '#/books', 'Books', 'Books on constitutional law, history and the Court', { on: /^#\/books?(\/|\?|$)/ }]] }] },

    { key: 'scotus', label: 'Cases', href: '#/scotus', about: 'The Supreme Court, the lower federal courts and state courts',
      menu: [['decided', 'Supreme Court decisions'], ['docket', 'Docket & petitions'], ['justices', 'Justices & statistics'], '-', ['circuits', 'Circuit courts'], 'splits', ['states', 'State courts']],
      groups: [
      { label: 'Supreme Court', short: 'Decisions', pages: [
        ['decided', '#/scotus', 'Decided cases', 'Every Supreme Court decision, with summaries and opinions', { words: 'supreme court scotus opinions' }],
        ['rulings', '#/rulings', 'Shorter rulings', 'Summary rulings, opinions in chambers and dissents from denials', { on: /^#\/rulings?(\/|\?|$)/, words: 'summary affirmance in chambers denied statement respecting orders' }],
        ['overruled', '#/overruled', 'Overruled precedents', 'Decisions the Court has overruled', { tab: 'Overruled' }],
        ['survival', '#/survival', 'Precedent survival', 'How long decisions stand before being overruled', { tab: 'Survival', words: 'lifespan overruled limited' }],
        ['pair', '#/compare', 'Compare two cases', 'Two decisions side by side, and the later ones that cite both', { tab: 'Compare', words: 'side by side versus' }]] },
      { label: 'Before the Court', pages: [
        ['docket', '#/docket', 'Current docket', 'Cases waiting for a decision this Term', { words: 'pending argument calendar' }],
        ['emergency', '#/emergency', 'Emergency docket', 'Applications for stays and injunctions', { words: 'shadow docket' }],
        ['petitions', '#/petitions', 'Petitions', 'Requests for the Court to take a case', { words: 'certiorari cert' }],
        ['forecasts', '#/forecasts', 'Forecast record', 'Predictions of pending cases and how they turned out', { words: 'predictions' }]] },
      { label: 'About the Court', pages: [
        ['justices', '#/justices', 'Justices', 'Everyone who has served, with votes and opinions'],
        ['stats', '#/stats', 'Statistics', 'Votes, alignments and outcomes by Term', { on: /^#\/(stats|analytics)/, words: 'trends voting' }],
        ['arguments', '#/arguments', 'Oral argument', 'Who spoke, what they asked, and a transcript search', { words: 'transcripts audio' }],
        ['advocates', '#/advocates', 'Advocates', 'Lawyers who have argued before the Court', { on: /^#\/advocates?(\/|\?|$)/ }],
        ['amici', '#/amici', 'Amicus filers', 'Groups that file friend-of-the-court briefs', { on: /^#\/amic(i|us)/, words: 'briefs' }],
        ['court', '#/library/court', 'Rules & guides', 'The Court’s rules, filing guides and reports']] },
      { label: 'Courts of appeals', short: 'Circuit courts', pages: [
        ['circuits', '#/circuits', 'Circuit decisions', 'Federal appeals decisions by circuit', { tab: 'Decisions', words: 'circuit courts appeals' }],
        ['splits', '#/splits', 'Circuit splits', 'Questions the circuits answer differently'],
        ['compare', '#/circuits/compare', 'Compare circuits', 'Two circuits on the same question'],
        ['watchlist', '#/circuits/watchlist', 'Decision watchlist', 'Circuit decisions likely to reach the Supreme Court'],
        ['casurvival', '#/survival?court=ca', 'Precedent survival', 'How long circuit precedents stand before being overruled', { tab: 'Survival', on: /^#\/survival\?(.*&)?court=ca(&|$)/, words: 'lifespan overruled abrogated en banc' }],
        ['military', '#/military-appeals', 'Military appeals', 'The highest court for courts-martial', { tab: 'Military', words: 'caaf court of appeals for the armed forces court of military appeals court-martial ucmj' }]] },
      { label: 'Trial courts', pages: [
        ['district', '#/district-courts', 'District court decisions', 'Trial courts in D.C. and nine states, New York to California', { tab: 'District courts', on: /^#\/district-courts?(\/|\?|$)/, words: 'ddc d.d.c. sdny s.d.n.y. southern district new york n.d. cal. northern district california san francisco d. mass. district massachusetts boston e.d. va. edva eastern district virginia alexandria richmond norfolk e.d. pa. edpa eastern district pennsylvania philadelphia d. md. dmd district maryland baltimore greenbelt d.n.j. dnj district new jersey newark camden trenton d. del. ded district delaware wilmington e.d.n.y. edny eastern district new york brooklyn queens staten island long island central islip w.d.n.y. wdny western district new york buffalo rochester n.d.n.y. ndny northern district new york albany syracuse utica binghamton n.d. ill. ndil northern district illinois chicago rockford m.d. pa. mdpa middle district pennsylvania harrisburg scranton williamsport w.d. pa. wdpa western district pennsylvania pittsburgh erie johnstown federal trial court f. supp. injunction' }],
        ['claims', '#/federal-claims', 'Court of Federal Claims', 'Takings and other money claims against the United States', { words: 'cofc tucker act bid protest inverse condemnation' }],
        ['trade', '#/trade-court', 'Court of International Trade', 'Tariffs, dumping cases and customs duties', { tab: 'Trade court', words: 'cit tariff ieepa section 232 section 301 antidumping countervailing customs court' }],
        ['fisa', '#/fisa-court', 'Foreign intelligence court', 'Rulings on national security surveillance', { tab: 'FISA court', words: 'fisc fiscr foreign intelligence surveillance court nsa section 702 section 215 wiretap' }]] },
      { label: 'State courts', pages: [
        ['states', '#/state-courts', 'State court decisions', 'State appellate decisions by court']] }] },

    { key: 'code', label: 'Statutes', href: '#/code', about: 'Federal and state statutes, regulations and court rules',
      menu: ['usc', ['rules', 'Federal court rules'], ['cfr', 'Federal regulations'], ['fedreg', 'Federal Register'], '-', ['state', 'State codes'], 'regs', 'surveys'],
      groups: [
      { label: 'Federal statutes', pages: [
        ['usc', '#/code', 'U.S. Code', 'Every title and section, with the decisions that cite it', { on: /^#\/code(\?|$|\/\d+(\/|\?|$))/, words: 'usc united states code' }],
        ['acts', '#/acts', 'Acts of Congress', 'Federal laws by name, with where they are in the Code', { on: /^#\/acts?(\/|\?|$)/ }],
        ['bills', '#/bills', 'Bills that did not pass', 'Proposals that never became law, since 2003', { on: /^#\/bills?(\/|\?|$)/, words: 'failed bills proposals legislation congress' }],
        ['major', '#/statutes', 'Major statutes', 'Key federal statutes and the cases on them', { on: /^#\/statutes/ }],
        ['asof', '#/asof', 'The law on a date', 'What a statute said, and which cases were good law, on any day', { on: /^#\/asof/, words: 'as of effective in force then point in time' }]] },
      { label: 'Court rules', pages: [
        ['rules', '#/code/28a', 'Federal court rules', 'Civil, criminal and appellate procedure, and evidence', { on: /^#\/code\/(28a|18a)/, words: 'frcp frcrp evidence' }],
        ['localrules', '#/code/local-rules', 'Federal local rules', 'Local rules of every federal circuit and district', { tab: 'Local rules', on: /^#\/code\/local-rules/, words: 'district court circuit rules eleventh tenth sixth' }],
        ['jury', '#/code/jury', 'Federal jury instructions', 'Pattern instructions for civil and criminal trials', { tab: 'Jury instructions', on: /^#\/code\/jury/, words: 'pattern model charge eleventh circuit' }]] },
      { label: 'Federal agencies', pages: [
        ['admin', '#/code/admin', 'Search administrative law', 'Regulations, rules, guidance and agency decisions in one search', { tab: 'Search all', on: /^#\/code\/admin/, words: 'agency regulation rulemaking decisions cited by' }],
        ['cfr', '#/code/cfr', 'Regulations (CFR)', 'The Code of Federal Regulations', { on: /^#\/code\/cfr/, words: 'federal regulations' }],
        ['fedreg', '#/code/fedreg', 'Federal Register', 'Presidential documents, rules and notices', { on: /^#\/code\/fedreg/, words: 'executive orders' }],
        ['agency', '#/code/agency', 'Agency decisions', 'Decisions of federal agencies', { on: /^#\/code\/agency/, words: 'gao immigration bia labor nlrb' }],
        ['guidance', '#/code/guidance', 'Agency guidance', 'How agencies read the law, marked binding or not', { tab: 'Guidance', on: /^#\/code\/guidance/, words: 'policy statement interpretive rule circular bulletin social security ruling fda vacated set aside in court' }]] },
      { label: 'State law', pages: [
        ['state', '#/code/states', 'State codes & constitutions', 'Statutes and constitutions by state', { tab: 'Codes & constitutions', on: /^#\/(code\/(states|(?!cfr|fedreg|admin|agency|guidance|materials|regs|local-rules|jury|state-agency|constitutions)[a-z]{2})|state-(laws?|constitution))/ }],
        ['constsearch', '#/code/constitutions', 'Search state constitutions', 'What each state’s constitution says on a subject', { tab: 'Constitution search', on: /^#\/code\/constitutions/, words: 'privacy arms education environment bill of rights compare' }],
        ['regs', '#/code/regs', 'State regulations', 'State administrative codes', { tab: 'Regulations', on: /^#\/code\/regs/ }],
        ['stateagency', '#/code/state-agency', 'State agency decisions', 'Decisions of state boards and agencies', { tab: 'Agency decisions', on: /^#\/code\/state-agency/, words: 'west virginia grievance board public employees new york tax appeals tribunal california perb public employment relations labor north carolina administrative law judges hearings oah contested case oregon luba land use board of appeals zoning connecticut freedom of information commission public records foi meetings pennsylvania environmental hearing board ehb permits mining california water rights board swrcb quality california tax appeals ota board of equalization franchise tax illinois pollution control board ipcb pcb landfill siting variance' }],
        ['materials', '#/code/materials', 'State rules & AG opinions', 'State court rules and attorney general opinions', { tab: 'Rules & AG opinions', on: /^#\/code\/materials/ }],
        ['surveys', '#/states', '50-state surveys', 'One issue compared across every state', { on: /^#\/states/ }]] }] },

    { key: 'corner', label: 'Originalist’s Corner', href: '#/corner', about: 'Founding-era sources, the annotated Constitution and the library',
      menu: ['corner', 'constitution', 'library', ['words', 'Word search & dictionaries'], ['historic', 'History & practice']],
      groups: [
      { label: 'Sources', pages: [
        ['corner', '#/corner', 'Topics & sources', 'Founding-era sources on each part of the Constitution', { words: 'originalism founding' }],
        ['constitution', '#/corner/constitution', 'Annotated Constitution', 'The text clause by clause, with sources and cases'],
        ['library', '#/library', 'Library', 'Full texts to read, highlight and take notes on', { words: 'federalist blackstone documents' }]] },
      { label: 'Words', pages: [
        ['dict', '#/corner/constitution?mode=dict', 'Period dictionaries', 'What a word meant when the text was written'],
        ['words', '#/words', 'Word search', 'Every use of a word in founding-era texts', { words: 'corpus linguistics' }]] },
      { label: 'History and practice', pages: [
        ['historic', '#/historic', 'Early state constitutions', 'Historical state constitutions and colonial charters', { words: 'historical state constitutions thorpe' }],
        ['executive', '#/executive', 'Executive opinions', 'Attorney General and Office of Legal Counsel opinions', { words: 'olc' }],
        ['analogues', '#/analogues', 'Historical analogues', 'Early laws by subject, for history-and-tradition tests', { words: 'bruen' }],
        ['incorp', '#/incorporation', 'Incorporation chart', 'Which rights apply to the states, and since when']] }] },

    { key: 'quiz', label: 'Learning', href: '#/learn', about: 'Guides, doctrines, courses and practice',
      menu: ['home', 'guide', 'doctrines', 'rights', '-', 'syllabi', 'class', ['flashcards', 'Flashcards & games']],
      groups: [
      { label: 'Read', pages: [
        ['home', '#/learn', 'Learning home', 'Where to start, and where you left off'],
        ['guide', '#/guide', 'Guide', 'Constitutional law in plain English'],
        ['doctrines', '#/doctrines', 'Doctrines', 'Each doctrine’s cases, articles and competing views'],
        ['elements', '#/elements', 'Elements & standards', 'What each legal test requires, in the Court’s words', { tab: 'Elements', on: /^#\/elements/, words: 'legal test prongs factors standard of review burden preliminary injunction section 1983' }],
        ['rights', '#/rights', 'Your rights', 'Everyday questions, answered from the Court’s opinions'],
        ['research-guides', '#/research-guides', 'Research guides', 'Checklists for suits, appeals, exhaustion and preserving issues', { tab: 'Research guides', words: 'practice litigation appeal exhaustion preservation checklist how to' }]] },
      { label: 'Courses', pages: [
        ['syllabi', '#/syllabi', 'Course outlines', 'Law school courses week by week'],
        ['class', '#/class-syllabi', 'Class syllabi', 'Syllabi that professors have posted']] },
      { label: 'Practice', pages: [
        ['flashcards', '#/quiz', 'Flashcards', 'Cases and terms, repeated when you need them'],
        ['games', '#/quiz/games', 'Games', 'Quick games on cases and doctrine']] }] },

    { key: 'tools', label: 'Tools', href: '#/ask', about: 'Research and writing tools that work across the site',
      menu: ['ask', 'opinion-search', 'finder', '-', 'write', 'check', '-', 'pages'],
      groups: [
      { label: 'Find', pages: [
        ['ask', '#/ask', 'Research assistant', 'Ask a question and get passages that answer it', { words: 'ai question' }],
        ['spotter', '#/spotter', 'Issue spotter', 'Paste facts and see the doctrines they may raise', { words: 'fact pattern exam problem hypothetical issues' }],
        ['opinion-search', '#/search?type=mention&court=scotus', 'Opinion search', 'Search the full text of opinions', { words: 'full text' }],
        ['authority', '#/authority', 'Find authority', 'State a legal point and get the cases courts cite for it', { words: 'proposition support parenthetical holding that cases for' }],
        ['defined', '#/defined', 'Words defined', 'How the courts have defined a word or phrase', { words: 'definition meaning words and phrases dictionary term interpret' }],
        ['finder', '#/finder', 'Case finder', 'Find cases by vote, issue, author or outcome', { words: 'advanced search' }]] },
      { label: 'Write', pages: [
        ['write', '#/write', 'Article writer', 'Draft with citations from the site', { words: 'editor paper footnotes' }],
        ['check', '#/check', 'Check a brief', 'List the cases a text cites and flag the overruled ones', { words: 'table of authorities' }]] },
      { label: 'The site', pages: [
        ['coverage', '#/coverage', 'What’s covered', 'How much of each court and journal is here, by decade', { words: 'coverage gaps scope completeness years' }],
        ['data', '#/data', 'Data & feeds', 'Downloads and feeds of new cases and articles', { words: 'rss download' }],
        ['pages', '#/pages', 'All pages', 'Everything on the site, in one list', { words: 'site map index' }]] }] },

    { key: 'saved', label: 'My list', href: '#/saved', about: 'What you save and follow, kept in this browser',
      menu: ['saved', 'projects', 'casebooks', 'notes', '-', 'recent', 'following', 'alerts'],
      groups: [
      { label: 'Items', pages: [
        ['saved', '#/saved', 'Saved', 'Articles, cases and other items you saved', { count: 'saved-count-dd' }],
        ['read', '#/saved?tab=read', 'Read', 'Items you marked as read', { count: 'read-count' }],
        ['recent', '#/saved?tab=recent', 'Recently viewed', 'Pages you opened lately']] },
      { label: 'Your work', pages: [
        ['projects', '#/saved?tab=projects', 'Projects', 'Research grouped by project', { words: 'research projects tags' }],
        ['casebooks', '#/casebooks', 'Casebooks', 'Casebooks you put together', { count: 'casebooks-count' }],
        ['notes', '#/notes', 'Notes', 'Your notes and highlights', { count: 'notes-count' }]] },
      { label: 'Updates', pages: [
        ['following', '#/following', 'Following', 'Changes in the cases and topics you follow', { count: 'follow-count' }],
        ['alerts', '#/saved?alerts=1', 'Research alerts', 'New results for searches you saved', { count: 'research-alert-count' }],
        ['trail', '#/saved?tab=trail', 'Research trail', 'The path you took through the site', { count: 'trail-count' }]] }] }
  ];

  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
  const section = key => SECTIONS.find(s => s.key === key);
  const shown = p => !(p[0] === 'acts' && window.LEX_ACTS_OFF);
  const all = () => SECTIONS.flatMap(s => s.groups.flatMap(g => g.pages.filter(shown).map(p => ({ section: s, group: g, page: p }))));

  // The page an address belongs to: the same address, or a page's own pattern.
  function pageAt(key, hash) {
    const h = (hash || '#/').replace(/&amp;/g, '&'), pages = section(key).groups.flatMap(g => g.pages);
    return pages.find(p => p[1] === h) || pages.find(p => p[4]?.on?.test(h)) || null;
  }

  const link = (p, attrs, counts) => `<a${attrs} href="${esc(p[1])}">${esc(p[2])}${counts && p[4]?.count ? ` <span id="${p[4].count}"></span>` : ''}</a>`;
  // The dropdown: one short column. A page that is not in it is a tab beside one that is.
  const menu = (s, attrs, counts) => s.menu.map(m => {
    if (m === '-') return '<div class="menu-sep" role="separator"></div>';
    const [id, label] = [].concat(m), p = s.groups.flatMap(g => g.pages).find(x => x[0] === id);
    return link(label ? [id, p[1], label, p[3], p[4]] : p, attrs, counts);
  }).join('');
  // The dropdown item to mark for an address: its page, or the first one from the same group.
  function menuAt(key, hash) {
    const s = section(key), p = s && pageAt(key, hash), ids = s ? s.menu.map(m => [].concat(m)[0]) : [];
    if (!p || ids.includes(p[0])) return p;
    return s.groups.find(g => g.pages.includes(p)).pages.find(x => ids.includes(x[0])) || null;
  }

  /* The tab rows at the top of a section's pages. Up to eight pages make one row. A larger section shows its groups,
     then the pages of the group you are in. `hrefs` replaces a page's address, to keep the reader's filter. */
  function tabs(key, active, hrefs) {
    const s = section(key), n = s.groups.reduce((a, g) => a + g.pages.filter(shown).length, 0);
    const row = pages => `<nav class="subtabs" aria-label="${esc(s.label)}">${pages.filter(shown).map(p => {
      const on = p[0] === active;
      return `<a href="${esc(hrefs?.[p[0]] || p[1])}"${on ? ' class="on" aria-current="page"' : ''} title="${esc(p[3])}">${esc(n > 8 && p[4]?.tab || p[2])}</a>`;
    }).join('')}</nav>`;
    if (n <= 8) return row(s.groups.flatMap(g => g.pages));
    const cur = s.groups.find(g => g.pages.some(p => p[0] === active));
    return `<nav class="seg sec-groups" aria-label="${esc(s.label)} sections">${s.groups.map(g =>
      `<a href="${esc(g.pages[0][1])}"${g === cur ? ' class="on" aria-current="true"' : ''}>${esc(g.short || g.label)}</a>`).join('')}</nav>`
      + (cur && cur.pages.filter(shown).length > 1 ? row(cur.pages) : '');
  }

  // Every word typed must start a word of the page's label, group, section, description or extra words.
  const text = x => ` ${x.page[2]} ${x.page[3]} ${x.page[4]?.words || ''} ${x.group.label} ${x.section.label}`.toLowerCase().replace(/’/g, "'");
  function find(q, inLabel) {
    const words = q.toLowerCase().replace(/’/g, "'").split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return all().filter(x => {
      const t = inLabel ? ` ${x.page[2]} ${x.page[4]?.words || ''}`.toLowerCase() : text(x);
      return words.every(w => t.includes(' ' + w) || t.includes('(' + w));
    });
  }

  function viewAll(app, params) {
    const q = params.get('q') || '';
    app.innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>All pages</span></div>
      <h1>All pages</h1><p>Every page on the site. Type a word to narrow the list.</p>
      <input type="search" class="input allp-q" id="allp-q" value="${esc(q)}" placeholder="Find a page, such as petitions or regulations" aria-label="Find a page" autocomplete="off">
      <p class="muted-line" id="allp-n" role="status"></p></div>
      <div class="wrap allp" id="allp"></div></div>`;
    const input = document.getElementById('allp-q'), out = document.getElementById('allp'), count = document.getElementById('allp-n');
    const draw = () => {
      const v = input.value.trim(), hits = new Set((v ? find(v) : all()).map(x => x.page));
      count.textContent = v ? `${hits.size} page${hits.size === 1 ? '' : 's'}` : '';
      out.innerHTML = SECTIONS.map(s => {
        const groups = s.groups.map(g => [g, g.pages.filter(p => hits.has(p))]).filter(x => x[1].length);
        return groups.length ? `<section class="allp-s"><h2>${esc(s.label)}</h2>${groups.map(([g, pages]) =>
          `<h3>${esc(g.label)}</h3><ul>${pages.map(p => `<li><a href="${esc(p[1])}"><b>${esc(p[2])}</b><span>${esc(p[3])}</span></a></li>`).join('')}</ul>`).join('')}</section>` : '';
      }).join('') || '<p>No page matches. Try another word, or use the search at the top for cases, articles and statutes.</p>';
    };
    input.addEventListener('input', draw);
    draw();
  }

  window.LexMenu = { SECTIONS, all, find, pageAt, tabs, viewAll, menu, menuAt };

  if (typeof document === 'undefined' || !document.querySelectorAll) return;
  document.querySelectorAll('.nav-dd-menu[data-menu]').forEach(el => { el.innerHTML = menu(section(el.dataset.menu), '', true); });
  const map = document.getElementById('sitemap');
  if (map) map.innerHTML = SECTIONS.map(s => `<div class="sm-col"><h2>${esc(s.label)}</h2><ul>${s.groups.flatMap(g => g.pages).filter(shown).map(p => `<li>${link(p, '')}</li>`).join('')}</ul></div>`).join('');
  const mobile = document.getElementById('mobile-nav-list');
  if (mobile) mobile.innerHTML = SECTIONS.map(s => `<details data-mnav="${s.key}"><summary>${esc(s.label)}</summary><div class="mnav-links">${menu(s, '')}</div></details>`).join('')
    + '<a href="#/pages">All pages</a>';

  // On a narrow screen a tab row scrolls sideways: bring the current tab into view when a page is drawn.
  const app = document.getElementById('app');
  let queued = false;
  if (app && window.MutationObserver) new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      app.querySelectorAll('.subtabs:not([data-seen])').forEach(row => {
        const on = row.querySelector('.on');
        if (!on || !row.clientWidth) return;
        row.dataset.seen = '';
        if (on.offsetLeft + on.offsetWidth > row.clientWidth - 28) row.scrollLeft = on.offsetLeft - (row.clientWidth - on.offsetWidth) / 2;
      });
    });
  }).observe(app, { childList: true, subtree: true });
})();
